#!/usr/bin/env python3
"""Credential-free deterministic enterprise newsletter renderer and release binder."""
from __future__ import annotations

import argparse, datetime, hashlib, html, json, os, re, stat, sys, tempfile
from pathlib import Path
from typing import Any

VERSION = "0.2.0"
TEMPLATE = "enterprise-light-v1"
MAX_INPUT = 256_000
PROFILES = {"brief": (1, 4, 2, 8), "newsletter": (2, 6, 3, 12), "capability-catalog": (1, 6, 4, 24)}
HEX = re.compile(r"^[0-9a-f]{64}$")
COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
LEAF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
EMAIL = re.compile(r"^[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+$")
SECRET = re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?\S+|bearer\s+\S+|(?:api[_-]?key|token|secret)\s*[:=]\s*\S+)")

class Error(Exception):
    def __init__(self, code: str, message: str): super().__init__(message); self.code = code

def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()

def digest(value: Any) -> str: return hashlib.sha256(canonical(value)).hexdigest()

def clean_message(value: str) -> str: return SECRET.sub("[REDACTED]", value)[:500]

def result(command: str, ok: bool, data: Any = None, error: Error | None = None) -> dict:
    out = {"schemaVersion": 1, "ok": ok, "command": command, "effects": [], "version": VERSION}
    if data is not None: out["data"] = data
    if error: out["error"] = {"code": error.code, "message": clean_message(str(error))}
    return out

def root(raw: str) -> Path:
    p = Path(raw)
    if not p.is_absolute(): raise Error("unsafe_path", "root must be absolute")
    if not p.exists() or not p.is_dir() or p.is_symlink(): raise Error("unsafe_path", "root must be an existing non-symlink directory")
    resolved = p.resolve(strict=True)
    if resolved != p: raise Error("unsafe_path", "root must not contain symlink indirection")
    s = p.stat()
    if s.st_uid != os.getuid() or stat.S_IMODE(s.st_mode) & 0o077: raise Error("unsafe_path", "root must be owner-only")
    return p

def leaf(raw: str) -> str:
    if not LEAF.fullmatch(raw) or raw in {".", ".."}: raise Error("unsafe_path", "file name must be a bounded relative leaf")
    return raw

def input_path(root_raw: str, name: str) -> Path:
    p = root(root_raw) / leaf(name)
    if p.is_symlink() or not p.is_file(): raise Error("unsafe_path", "input must be a regular non-symlink file")
    if p.stat().st_size > MAX_INPUT: raise Error("input_too_large", "input exceeds 256000 bytes")
    return p

def output_path(root_raw: str, name: str) -> Path:
    p = root(root_raw) / leaf(name)
    if p.exists() or p.is_symlink(): raise Error("clobber_rejected", "output already exists")
    return p

def atomic(path: Path, content: bytes) -> None:
    fd, tmp = tempfile.mkstemp(prefix=".enterprise-newsletter-", dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as f: f.write(content); f.flush(); os.fsync(f.fileno())
        if path.exists() or path.is_symlink(): raise Error("clobber_rejected", "output already exists")
        os.link(tmp, path); os.unlink(tmp)
    finally:
        try: os.unlink(tmp)
        except FileNotFoundError: pass

def text(v: Any, field: str, lo: int = 1, hi: int = 2000) -> str:
    if not isinstance(v, str) or not lo <= len(v) <= hi or "\x00" in v: raise Error("invalid_newsletter", f"{field} must be text of length {lo}-{hi}")
    return v

def https(v: Any, field: str) -> str:
    value = text(v, field, 8, 2048)
    if not re.fullmatch(r"https://[^\s<>'\"]+", value, re.I): raise Error("unsafe_link", f"{field} must be an https URL")
    return value

def arr(v: Any, field: str, lo: int, hi: int) -> list:
    if not isinstance(v, list) or not lo <= len(v) <= hi: raise Error("invalid_newsletter", f"{field} must contain {lo}-{hi} items")
    return v

def validate(doc: Any) -> dict:
    required = {"schemaVersion","profile","brand","edition","headline","preheader","executiveLead","atAGlance","keyNumbers","sections","synthesis","methodology","footer","sources"}
    if not isinstance(doc, dict) or not required <= set(doc) <= required | {"locale"}: raise Error("invalid_newsletter", "newsletter fields do not match the contract")
    if doc.get("locale", "en") not in LABELS: raise Error("invalid_newsletter", "locale must be one of: " + ", ".join(sorted(LABELS)))
    if doc["schemaVersion"] != 1 or isinstance(doc["schemaVersion"], bool): raise Error("invalid_newsletter", "schemaVersion must be number 1")
    profile = doc["profile"]
    if profile not in PROFILES: raise Error("unsupported_profile", "profile is unsupported")
    if not isinstance(doc["brand"], dict) or not {"name","primaryColor"} <= set(doc["brand"]) <= {"name","primaryColor","tagline"}: raise Error("invalid_newsletter", "brand fields are invalid")
    text(doc["brand"]["name"], "brand.name", 1, 80)
    if not isinstance(doc["brand"]["primaryColor"], str) or not COLOR.fullmatch(doc["brand"]["primaryColor"]): raise Error("invalid_newsletter", "brand.primaryColor must be strict #RRGGBB")
    if "tagline" in doc["brand"]: text(doc["brand"]["tagline"], "brand.tagline", 1, 160)
    if not isinstance(doc["edition"], dict) or set(doc["edition"]) != {"label","date"}: raise Error("invalid_newsletter", "edition fields are invalid")
    text(doc["edition"]["label"], "edition.label", 1, 80)
    try: datetime.date.fromisoformat(doc["edition"]["date"])
    except (TypeError, ValueError): raise Error("invalid_newsletter", "edition.date must be ISO date")
    for f, hi in (("headline",180),("preheader",220),("executiveLead",2000),("methodology",2000)): text(doc[f], f, 1, hi)
    glance = arr(doc["atAGlance"], "atAGlance", 2, 6)
    for i, x in enumerate(glance):
        if not isinstance(x, dict) or not {"title","summary"} <= set(x) <= {"title","summary","signal"}: raise Error("invalid_newsletter", f"atAGlance[{i}] fields are invalid")
        text(x["title"], "glance.title", 1, 100); text(x["summary"], "glance.summary", 1, 300)
        if "signal" in x: text(x["signal"], "glance.signal", 1, 160)
    number_refs=[]
    for x in arr(doc["keyNumbers"], "keyNumbers", 2, 4):
        if not isinstance(x, dict) or set(x) != {"value","label","sourceIds"}: raise Error("invalid_newsletter", "keyNumbers fields are invalid")
        text(x["value"], "keyNumbers.value", 1, 30); text(x["label"], "keyNumbers.label", 1, 100)
        number_refs.append(arr(x["sourceIds"], "keyNumbers.sourceIds", 1, 8))
    sources = arr(doc["sources"], "sources", 1, 40); ids = set()
    for s in sources:
        if not isinstance(s, dict) or set(s) != {"id","title","url","publisher","publishedAt"}: raise Error("invalid_newsletter", "source fields are invalid")
        sid = text(s["id"], "source.id", 1, 40)
        if sid in ids or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", sid): raise Error("invalid_newsletter", "source ids must be unique safe tokens")
        ids.add(sid); text(s["title"], "source.title", 1, 200); text(s["publisher"], "source.publisher", 1, 120); https(s["url"], "source.url")
        try: datetime.date.fromisoformat(s["publishedAt"])
        except (TypeError, ValueError): raise Error("invalid_newsletter", "source.publishedAt must be ISO date")
    if any(any(not isinstance(x,str) or x not in ids for x in refs) for refs in number_refs): raise Error("evidence_missing", "key number has missing or unknown source metadata")
    sec_lo, sec_hi, card_lo, card_hi = PROFILES[profile]; sections = arr(doc["sections"], "sections", sec_lo, sec_hi); cards = 0
    for si, s in enumerate(sections):
        if not isinstance(s, dict) or set(s) != {"title","cards"}: raise Error("invalid_newsletter", f"sections[{si}] fields are invalid")
        text(s["title"], "section.title", 1, 120)
        for c in arr(s["cards"], "section.cards", 1, 12):
            cards += 1
            if not isinstance(c, dict) or not {"title","facts","whyItMatters","cta"} <= set(c) <= {"title","facts","whyItMatters","cta","imageAlt","imageUrl"}: raise Error("invalid_newsletter", "card fields are invalid")
            text(c["title"], "card.title", 1, 180); text(c["whyItMatters"], "card.whyItMatters", 1, 1000)
            if "imageAlt" in c: text(c["imageAlt"], "card.imageAlt", 1, 240)
            if "imageUrl" in c:
                https(c["imageUrl"], "card.imageUrl")
                if "imageAlt" not in c: raise Error("invalid_newsletter", "card.imageUrl needs card.imageAlt")
            if not isinstance(c["cta"], dict) or set(c["cta"]) != {"label","url"}: raise Error("invalid_newsletter", "cta fields are invalid")
            text(c["cta"]["label"], "cta.label", 1, 80); https(c["cta"]["url"], "cta.url")
            for fact in arr(c["facts"], "card.facts", 1, 8):
                if not isinstance(fact, dict) or set(fact) != {"text","evidenceRequired","sourceIds"} or not isinstance(fact["evidenceRequired"], bool): raise Error("invalid_newsletter", "fact fields are invalid")
                text(fact["text"], "fact.text", 1, 600); refs = arr(fact["sourceIds"], "fact.sourceIds", 0, 8)
                if any(not isinstance(x, str) or x not in ids for x in refs): raise Error("invalid_newsletter", "fact references an unknown source")
                if fact["evidenceRequired"] and not refs: raise Error("evidence_missing", "evidence-required fact has no source metadata")
    if not card_lo <= cards <= card_hi: raise Error("profile_mismatch", f"{profile} requires {card_lo}-{card_hi} cards")
    for x in arr(doc["synthesis"], "synthesis", 1, 6): text(x, "synthesis", 1, 500)
    if not isinstance(doc["footer"], dict) or not {"text","tagline"} <= set(doc["footer"]) <= {"text","tagline","unsubscribeUrl"}: raise Error("invalid_newsletter", "footer fields are invalid")
    text(doc["footer"]["text"], "footer.text", 1, 500)
    text(doc["footer"]["tagline"], "footer.tagline", 1, 160)
    if "unsubscribeUrl" in doc["footer"]: https(doc["footer"]["unsubscribeUrl"], "footer.unsubscribeUrl")
    return doc

def load_newsletter(root_raw: str, name: str) -> dict:
    try: value = json.loads(input_path(root_raw, name).read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc: raise Error("malformed_json", f"invalid JSON: {exc}")
    return validate(value)

def esc(v: str) -> str: return html.escape(v, quote=True)

LABELS = {
    "en": {"lead":"Executive summary","glance":"At a glance","numbers":"Key numbers","section":"Section","facts":"Facts","why":"Why it matters","synthesis":"Synthesis","method":"Methodology","sources":"Sources","unsubscribe":"Unsubscribe","image":"Image"},
    "ko": {"lead":"핵심 요약","glance":"한눈에 보기","numbers":"주요 수치","section":"섹션","facts":"주요 사실","why":"왜 중요한가","synthesis":"종합","method":"작성 기준","sources":"출처","unsubscribe":"수신 거부","image":"이미지"},
}
FONT = 'Pretendard,\'Apple SD Gothic Neo\',\'Malgun Gothic\',\'Noto Sans KR\',\'Noto Sans CJK KR\',Arial,sans-serif'
PAGE, CARD, INK, MUTED, LINE, TINT = "#F3F5F8", "#FFFFFF", "#1F2933", "#52606D", "#DDE3EA", "#F5F8FC"

def _lum(c: str) -> float:
    def ch(v: int) -> float: v = v / 255; return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(c[i:i+2], 16) for i in (1, 3, 5)); return 0.2126*ch(r) + 0.7152*ch(g) + 0.0722*ch(b)

def contrast(a: str, b: str) -> float:
    x, y = sorted((_lum(a), _lum(b)), reverse=True); return (x + 0.05) / (y + 0.05)

def readable(color: str, backgrounds: tuple = (CARD, PAGE, TINT)) -> str:
    """Darken the brand colour until it reads as text at 4.5:1 or more on every background it sits on."""
    c = color.upper(); r, g, b = (int(c[i:i+2], 16) for i in (1, 3, 5)); k = 1.0
    while min(contrast(c, bg) for bg in backgrounds) < 4.5:
        k -= 0.05; c = "#%02X%02X%02X" % (int(r*k), int(g*k), int(b*k))
    return c

def render_html(d: dict) -> str:
    L = LABELS[d.get("locale", "en")]; lang = d.get("locale", "en")
    brand = d["brand"]["primaryColor"].upper(); accent = readable(brand)
    # buttons: white on the darkened accent; only a truly light brand keeps its own fill with black text
    button, on_brand = (brand, "#000000") if contrast("#000000", brand) >= 10 else (accent, "#FFFFFF")
    base = f"font-family:{FONT};word-break:keep-all;overflow-wrap:anywhere;"
    p = f"margin:0 0 12px;font-size:16px;line-height:1.6;color:{INK};{base}"
    eyebrow = lambda t: f'<div style="margin:0 0 10px;font-size:13px;line-height:1.4;font-weight:700;color:{accent};{base}">{esc(t)}</div>'
    link = f"color:{accent};text-decoration:underline;"
    def box(inner: str, bg: str = CARD, border: str = LINE) -> str:
        return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 16px;border-collapse:separate;background:{bg};border:1px solid {border};border-radius:8px"><tr><td style="padding:22px 22px 12px;{base}">{inner}</td></tr></table>'
    numbers = {x["id"]: i for i, x in enumerate(d["sources"], 1)}
    glance = "".join(f'<tr><td valign="top" style="width:28px;padding:10px 0;border-top:1px solid {LINE};font-size:15px;font-weight:700;color:{accent};{base}">{i}</td><td valign="top" style="padding:10px 8px 10px 0;border-top:1px solid {LINE};font-size:15px;line-height:1.55;color:{INK};{base}"><strong>{esc(x["title"])}</strong><br>{esc(x["summary"])}</td><td valign="top" align="right" style="padding:10px 0;border-top:1px solid {LINE};width:30%;font-size:13px;line-height:1.4;color:{MUTED};{base}">{esc(x.get("signal",""))}</td></tr>' for i, x in enumerate(d["atAGlance"], 1))
    cells = [f'<td valign="top" width="50%" style="width:50%;padding:16px;background:{TINT};border:4px solid {CARD};{base}"><div style="font-size:26px;line-height:1.2;font-weight:800;color:{INK};{base}">{esc(x["value"])}</div><div style="margin-top:6px;font-size:14px;line-height:1.45;color:{MUTED};{base}">{esc(x["label"])}</div></td>' for x in d["keyNumbers"]]
    if len(cells) % 2: cells.append(f'<td width="50%" style="width:50%;border:4px solid {CARD}"></td>')
    tiles = "".join(f"<tr>{cells[i]}{cells[i+1]}</tr>" for i in range(0, len(cells), 2))
    sections = []
    for si, sec in enumerate(d["sections"], 1):
        cards = []
        for c in sec["cards"]:
            facts = "".join(f'<li style="margin:0 0 8px;font-size:16px;line-height:1.6;color:{INK};{base}">{esc(f["text"])}' + "".join(f' <a href="{esc(next(s["url"] for s in d["sources"] if s["id"] == x))}" style="{link}font-size:13px">[{numbers[x]}]</a>' for x in f["sourceIds"]) + "</li>" for f in c["facts"])
            image = f'<img src="{esc(c["imageUrl"])}" alt="{esc(c["imageAlt"])}" width="554" style="display:block;width:100%;max-width:554px;height:auto;border:0;margin:0 0 16px;border-radius:6px">' if "imageUrl" in c else ""
            cards.append(box(f'{image}<h3 style="margin:0 0 12px;font-size:19px;line-height:1.35;color:{INK};{base}">{esc(c["title"])}</h3>{eyebrow(L["facts"])}<ul style="margin:0 0 14px;padding:0 0 0 20px">{facts}</ul>{eyebrow(L["why"])}<p style="margin:0 0 16px;padding:12px 14px;background:{TINT};border-left:3px solid {brand};font-size:16px;line-height:1.6;color:{INK};{base}">{esc(c["whyItMatters"])}</p><p style="margin:0 0 12px"><a href="{esc(c["cta"]["url"])}" style="display:inline-block;padding:11px 18px;background:{button};color:{on_brand};font-size:15px;font-weight:700;text-decoration:none;border-radius:6px;{base}">{esc(c["cta"]["label"])}</a></p>'))
        sections.append(f'<div style="margin:30px 0 14px;padding:0 0 8px;border-bottom:2px solid {brand}"><div style="font-size:13px;font-weight:700;color:{accent};{base}">{esc(L["section"])} {si:02d}</div><h2 style="margin:4px 0 0;font-size:22px;line-height:1.3;color:{INK};{base}">{esc(sec["title"])}</h2></div>{"".join(cards)}')
    synth = "".join(f'<p style="{p}">{esc(x)}</p>' for x in d["synthesis"])
    sources = "".join(f'<li style="margin:0 0 6px;font-size:14px;line-height:1.5;color:{MUTED};{base}"><a href="{esc(x["url"])}" style="{link}">{esc(x["title"])}</a> · {esc(x["publisher"])} · {esc(x["publishedAt"])}</li>' for x in d["sources"])
    unsub = f' · <a href="{esc(d["footer"]["unsubscribeUrl"])}" style="color:{MUTED};text-decoration:underline">{esc(L["unsubscribe"])}</a>' if "unsubscribeUrl" in d["footer"] else ""
    tagline = f'<div style="margin-top:4px;font-size:14px;line-height:1.5;color:{MUTED};{base}">{esc(d["brand"]["tagline"])}</div>' if "tagline" in d["brand"] else ""
    body = (f'<div style="height:4px;background:{brand};border-radius:2px"></div>'
            f'<div style="padding:26px 0 8px"><div style="font-size:15px;font-weight:800;color:{accent};{base}">{esc(d["brand"]["name"])}</div>{tagline}'
            f'<div style="margin-top:14px;font-size:14px;color:{MUTED};{base}">{esc(d["edition"]["label"])} · {esc(d["edition"]["date"])}</div>'
            f'<h1 style="margin:8px 0 18px;font-size:28px;line-height:1.3;color:{INK};{base}">{esc(d["headline"])}</h1></div>'
            + box(eyebrow(L["lead"]) + f'<p style="{p}">{esc(d["executiveLead"])}</p>')
            + box(eyebrow(L["glance"]) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 10px">{glance}</table>')
            + box(eyebrow(L["numbers"]) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 10px;border-collapse:collapse">{tiles}</table>')
            + "".join(sections)
            + box(eyebrow(L["synthesis"]) + synth, TINT)
            + box(eyebrow(L["method"]) + f'<p style="{p}color:{MUTED};font-size:15px">{esc(d["methodology"])}</p>')
            + box(eyebrow(L["sources"]) + f'<ol style="margin:0 0 12px;padding:0 0 0 20px">{sources}</ol>')
            + f'<div style="padding:18px 0 8px;text-align:center;font-size:13px;line-height:1.6;color:{MUTED};{base}">{esc(d["footer"]["tagline"])}<br>{esc(d["footer"]["text"])}{unsub}</div>')
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="enterprise-newsletter-template" content="{TEMPLATE}"><title>{esc(d["headline"])}</title></head>'
            f'<body style="margin:0;padding:0;background:{PAGE}">'
            f'<div style="display:none;max-height:0;overflow:hidden;opacity:0">{esc(d["preheader"])}</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{PAGE}" style="background:{PAGE}"><tr><td align="center" style="padding:24px 12px">'
            f'<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px"><tr><td style="{base}">{body}</td></tr></table>'
            f'</td></tr></table></body></html>\n')

def render_text(d: dict) -> str:
    L=LABELS[d.get("locale","en")]; numbers={x["id"]:i for i,x in enumerate(d["sources"],1)}
    lines=[d["brand"]["name"]]+([d["brand"]["tagline"]] if "tagline" in d["brand"] else [])+[f'{d["edition"]["label"]} · {d["edition"]["date"]}',d["headline"],"",L["lead"].upper(),d["executiveLead"],"",L["glance"].upper()]
    for i,x in enumerate(d["atAGlance"],1): lines.append(f'{i}. {x["title"]}: {x["summary"]}' + (f' — {x["signal"]}' if x.get("signal") else ""))
    lines += ["",L["numbers"].upper()] + [f'{x["value"]} — {x["label"]}' for x in d["keyNumbers"]]
    for si,s in enumerate(d["sections"],1):
        lines += ["",f'{L["section"]} {si:02d}. {s["title"]}']
        for c in s["cards"]:
            lines += ["",c["title"]]+([f'[{L["image"]}: {c["imageAlt"]}]'] if "imageUrl" in c else [])+[f'{L["facts"]}:']+[f'- {f["text"]}' + ("".join(f' [{numbers[x]}]' for x in f["sourceIds"])) for f in c["facts"]]+[f'{L["why"]}: {c["whyItMatters"]}',f'{c["cta"]["label"]}: {c["cta"]["url"]}']
    lines += ["",L["synthesis"].upper()]+[f'- {x}' for x in d["synthesis"]]+["",L["method"].upper(),d["methodology"],"",L["sources"].upper()]+[f'[{i}] {x["title"]} ({x["publisher"]}, {x["publishedAt"]}): {x["url"]}' for i,x in enumerate(d["sources"],1)]+["",d["footer"]["tagline"],d["footer"]["text"]]
    if "unsubscribeUrl" in d["footer"]: lines.append(f'{L["unsubscribe"]}: '+d["footer"]["unsubscribeUrl"])
    return "\n".join(lines)+"\n"

def recipients(raw: str) -> tuple[str,int]:
    try: values=json.loads(raw)
    except json.JSONDecodeError: raise Error("invalid_recipients", "recipients must be a JSON array")
    if not isinstance(values,list) or not 1 <= len(values) <= 5000: raise Error("invalid_recipients", "recipients must contain 1-5000 addresses")
    normalized=[]
    for v in values:
        if not isinstance(v,str) or not EMAIL.fullmatch(v.strip()): raise Error("invalid_recipients", "recipient address is invalid")
        normalized.append(v.strip().lower())
    unique=sorted(set(normalized)); return digest(unique),len(unique)

def parity(d: dict, rendered_html: str, rendered_text: str) -> dict:
    """Check required semantic content in both representations; never infer success."""
    def both(value: str) -> bool:
        return esc(value) in rendered_html and value in rendered_text
    checks={
        "headline":both(d["headline"]),
        "cards":all(both(c["title"]) for s in d["sections"] for c in s["cards"]),
        "ctaLinks":all(both(c["cta"]["url"]) for s in d["sections"] for c in s["cards"]),
        "sourceLinks":all(both(s["url"]) for s in d["sources"]),
        "footer":both(d["footer"]["tagline"]) and both(d["footer"]["text"]),
    }
    checks["passed"]=all(checks.values())
    return checks

def schema() -> dict:
    def string(hi: int, lo: int=1, pattern: str|None=None) -> dict:
        out={"type":"string","minLength":lo,"maxLength":hi}
        if pattern: out["pattern"]=pattern
        return out
    def obj(required: list[str], properties: dict) -> dict:
        return {"type":"object","required":required,"properties":properties,"additionalProperties":False}
    sid=string(40,1,r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    ids={"type":"array","minItems":0,"maxItems":8,"items":sid}
    fact=obj(["text","evidenceRequired","sourceIds"],{"text":string(600),"evidenceRequired":{"type":"boolean"},"sourceIds":ids})
    card=obj(["title","facts","whyItMatters","cta"],{"title":string(180),"facts":{"type":"array","minItems":1,"maxItems":8,"items":fact},"whyItMatters":string(1000),"cta":obj(["label","url"],{"label":string(80),"url":string(2048,8,r"^https://[^\\s<>'\"]+$")}),"imageAlt":string(240),"imageUrl":string(2048,8,r"^https://[^\\s<>'\"]+$")})
    props={
      "schemaVersion":{"type":"number","const":1},"profile":{"type":"string","enum":sorted(PROFILES)},"locale":{"type":"string","enum":sorted(LABELS),"default":"en"},
      "brand":obj(["name","primaryColor"],{"name":string(80),"primaryColor":{"type":"string","pattern":r"^#[0-9A-Fa-f]{6}$"},"tagline":string(160)}),
      "edition":obj(["label","date"],{"label":string(80),"date":{"type":"string","format":"date"}}),
      "headline":string(180),"preheader":string(220),"executiveLead":string(2000),
      "atAGlance":{"type":"array","minItems":2,"maxItems":6,"items":obj(["title","summary"],{"title":string(100),"summary":string(300),"signal":string(160)})},
      "keyNumbers":{"type":"array","minItems":2,"maxItems":4,"items":obj(["value","label","sourceIds"],{"value":string(30),"label":string(100),"sourceIds":{"type":"array","minItems":1,"maxItems":8,"items":sid}})},
      "sections":{"type":"array","minItems":1,"maxItems":6,"items":obj(["title","cards"],{"title":string(120),"cards":{"type":"array","minItems":1,"maxItems":12,"items":card}})},
      "synthesis":{"type":"array","minItems":1,"maxItems":6,"items":string(500)},"methodology":string(2000),
      "footer":obj(["text","tagline"],{"text":string(500),"tagline":string(160),"unsubscribeUrl":string(2048,8,r"^https://[^\\s<>'\"]+$")}),
      "sources":{"type":"array","minItems":1,"maxItems":40,"items":obj(["id","title","url","publisher","publishedAt"],{"id":sid,"title":string(200),"url":string(2048,8,r"^https://[^\\s<>'\"]+$"),"publisher":string(120),"publishedAt":{"type":"string","format":"date"}})}
    }
    return {"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:clawpod:enterprise-newsletter:1","title":"Enterprise Newsletter","type":"object","required":[k for k in props if k!="locale"],"properties":props,"additionalProperties":False,"x-template":TEMPLATE,"x-profileSectionBounds":{"brief":[1,4],"newsletter":[2,6],"capability-catalog":[1,6]},"x-profileCardBounds":{"brief":[2,8],"newsletter":[3,12],"capability-catalog":[4,24]}}

def execute(a) -> dict:
    c=a.command
    if c=="status": return result(c,True,{"ready":True,"credentialRequired":False,"gatewayCalls":False,"emailSending":False,"profiles":sorted(PROFILES),"templates":[TEMPLATE]})
    if c=="schema":
        value=schema()
        if a.output_root: atomic(output_path(a.output_root,a.output), canonical(value))
        return result(c,True,{"schema":value,"written":bool(a.output_root)})
    if c=="inspect":
        p=input_path(a.input_root,a.input); raw=p.read_bytes(); decoded=raw.decode("utf-8")
        return result(c,True,{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"kind":"html" if decoded.lstrip().lower().startswith("<!doctype html") else "text","hasTemplateMarker":TEMPLATE in decoded,"containsScript":bool(re.search(r"<script\b",decoded,re.I))})
    d=load_newsletter(a.input_root,a.input); cd=digest(d)
    if c=="validate": return result(c,True,{"valid":True,"profile":d["profile"],"contentDigest":cd,"sections":len(d["sections"]),"cards":sum(len(x["cards"]) for x in d["sections"])})
    if c=="render":
        if a.template not in (TEMPLATE, "enterprise-dark-v1"): raise Error("unsupported_template", f"template is unsupported; use {TEMPLATE}")  # dark-v1: old name, renders the light template
        hp=output_path(a.output_root,a.html); tp=output_path(a.output_root,a.text)
        if hp==tp: raise Error("unsafe_path", "HTML and text outputs must differ")
        rendered_html=render_html(d); rendered_text=render_text(d); parity_result=parity(d,rendered_html,rendered_text)
        if not parity_result["passed"]: raise Error("parity_failed", "HTML and plain-text required content parity failed")
        hb=rendered_html.encode(); tb=rendered_text.encode(); atomic(hp,hb)
        try: atomic(tp,tb)
        except Exception:
            try: hp.unlink()
            except OSError: pass
            raise
        return result(c,True,{"contentDigest":cd,"template":TEMPLATE,"html":{"file":hp.name,"sha256":hashlib.sha256(hb).hexdigest(),"bytes":len(hb)},"text":{"file":tp.name,"sha256":hashlib.sha256(tb).hexdigest(),"bytes":len(tb)},"parity":parity_result})
    rd,count=recipients(a.recipients)
    if c=="release.prepare":
        if not HEX.fullmatch(a.approved_content_digest or "") or a.approved_content_digest != cd: raise Error("approval_invalid", "approved content digest does not match current content")
        manifest={"schemaVersion":1,"kind":"enterprise-newsletter.release.v1","contentDigest":cd,"recipientSetDigest":rd,"recipientCount":count,"template":TEMPLATE,"profile":d["profile"]}
        manifest["releaseDigest"]=digest(manifest); p=output_path(a.output_root,a.manifest); atomic(p,canonical(manifest))
        return result(c,True,{"manifest":p.name,**manifest})
    if c=="release.verify":
        try: m=json.loads(input_path(a.manifest_root,a.manifest).read_text())
        except json.JSONDecodeError: raise Error("manifest_invalid", "manifest is malformed")
        if not isinstance(m,dict) or set(m)!={"schemaVersion","kind","contentDigest","recipientSetDigest","recipientCount","template","profile","releaseDigest"} or m.get("schemaVersion") != 1 or isinstance(m.get("schemaVersion"),bool) or not all(isinstance(m.get(x),str) for x in ("kind","contentDigest","recipientSetDigest","template","profile","releaseDigest")) or not isinstance(m.get("recipientCount"),int) or isinstance(m.get("recipientCount"),bool): raise Error("manifest_invalid", "manifest does not match the release schema")
        expected={"schemaVersion":1,"kind":"enterprise-newsletter.release.v1","contentDigest":cd,"recipientSetDigest":rd,"recipientCount":count,"template":TEMPLATE,"profile":d["profile"]}
        expected["releaseDigest"]=digest(expected)
        if m != expected: raise Error("release_changed", "content, recipients, or manifest changed after approval")
        return result(c,True,{"verified":True,"contentDigest":cd,"recipientSetDigest":rd,"recipientCount":count,"releaseDigest":expected["releaseDigest"],"readyForApprovedHandoff":True,"deliveryConfirmed":False})
    raise Error("invalid_command", "unsupported command")

class JsonParser(argparse.ArgumentParser):
    def error(self,message): raise Error("invalid_input",message)

def parser():
    p=JsonParser(); sub=p.add_subparsers(dest="command",required=True,parser_class=JsonParser)
    sub.add_parser("status")
    s=sub.add_parser("schema"); s.add_argument("--output-root"); s.add_argument("--output",default="newsletter.schema.json")
    for name in ("validate","render","release.prepare","release.verify"):
        x=sub.add_parser(name); x.add_argument("--input-root",required=True); x.add_argument("--input",required=True)
        if name=="render": x.add_argument("--output-root",required=True); x.add_argument("--html",default="newsletter.html"); x.add_argument("--text",default="newsletter.txt"); x.add_argument("--template",default=TEMPLATE)
        elif name=="release.prepare": x.add_argument("--recipients",required=True); x.add_argument("--approved-content-digest",required=True); x.add_argument("--output-root",required=True); x.add_argument("--manifest",default="release.json")
        elif name=="release.verify": x.add_argument("--recipients",required=True); x.add_argument("--manifest-root",required=True); x.add_argument("--manifest",default="release.json")
    x=sub.add_parser("inspect"); x.add_argument("--input-root",required=True); x.add_argument("--input",required=True)
    return p

def main() -> int:
    command="unknown"
    try:
        a=parser().parse_args(); command=a.command; out=execute(a)
    except Error as exc: out=result(command,False,error=exc)
    except Exception as exc: out=result(command,False,error=Error("internal_error",str(exc)))
    print(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(",",":"))); return 0 if out["ok"] else 1
if __name__=="__main__": raise SystemExit(main())
