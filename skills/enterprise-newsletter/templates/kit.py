"""Newsletter e-mail kit. Python standard library only; ImageMagick (convert) and chromium do images and previews.

    from kit import Mail
    m = Mail("staff", subject="…", preheader="…", brand="#0b6b4f")
    m.masthead("…"); m.hero("…"); m.section("…"); m.dates([...]); m.footer("…")
    m.save()          # out/<name>/newsletter.html, .txt, .eml, images/, preview/

Every block writes the HTML and the plain text together. A block without content writes nothing, and so does a
section title with no block after it. Block list: references/kit.md.
"""
from __future__ import annotations

import calendar as _calendar
import html
import math
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import parse_qs, quote as _q

SANS = "Pretendard,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR',sans-serif"
SERIF = "'Noto Serif KR','Noto Serif CJK KR','Nanum Myeongjo',AppleMyungjo,Batang,serif"
LATIN = {SANS: "'Helvetica Neue',Arial,'Apple SD Gothic Neo','Malgun Gothic',sans-serif", SERIF: "Georgia,'Times New Roman','Noto Serif KR',serif"}

# the few words the kit writes itself; lang="ko" or anything else = English
WORDS = {
    "ko": dict(none="자료 없음", unit="단위", unsubscribe="수신 거부", vote="[투표]", answer="답장", source="출처", picture="그림", photo="사진", tiny="1% 미만", days="일월화수목금토",
               month="{y}년 {m}월", day="{m}월 {d}일", reply="{to} 로 답장", replysub="{to} 로 답장(제목: {subject})"),
    "en": dict(none="no data", unit="Unit", unsubscribe="Unsubscribe", vote="[Vote]", answer="Reply to", source="Sources", picture="Picture", photo="Photo", tiny="under 1%", days="SMTWTFS",
               month="{name} {y}", day="{name} {d}", reply="reply to {to}", replysub="reply to {to} (subject: {subject})"),
}

# ---------------------------------------------------------------- themes
# brand is the only colour you normally change. page/card/tint/deep/spot accept a hex or "brand"; None = mixed from brand.
BASE = dict(brand="#1f5fbf", page="#eef0f2", card="#ffffff", ink="#17191c", tint=None, deep=None, spot=None,
            head=SANS, body=SANS, hw=800, size=16, lh=1.7, h0=40, h1=27, h2=20, small=13.5, ls="-0.02em",
            width=640, pad=40, gap=38, radius=0, section="rule", mast="line", align="left", btn="solid", between="line",
            kicker="plain")
THEMES = {
    # 직원 소식지: 둥글고 다정한 고딕, 노란 면
    "staff": dict(brand="#0f6b4c", spot="#ffdf6b", page="#e9efe9", tint="#eef5ee", h0=42, size=16.5, section="big", mast="plate",
                  radius=10, between="space", kicker="pill"),
    # 편지: 본문까지 명조, 좁은 폭, 색은 거의 없음
    "letter": dict(brand="#7a2e2a", page="#ffffff", card="#ffffff", tint="#f5f4f2", head=SERIF, body=SERIF, hw=700, size=17, lh=1.95,
                   h0=34, h1=24, h2=18, width=600, pad=34, gap=40, section="hair", mast="mark", btn="text", ls="-0.01em"),
    # 경영진 브리핑: 작은 글자, 굵은 검정 줄, 빽빽함
    "board": dict(brand="#b3261e", page="#ffffff", card="#ffffff", ink="#111111", tint="#f4f4f2", size=15.5, lh=1.62, h0=33, h1=22, h2=17,
                  gap=30, pad=36, section="side", mast="line", btn="square"),
    # 매장: 색면과 큰 글자
    "market": dict(brand="#f07d00", deep="#17402a", ink="#1d1a14", page="#fff3e0", tint="#fff3e0", h0=50, h1=30, h2=20, gap=44,
                   section="big", mast="band", btn="solid", between="space"),
    # 출시: 어두운 무대, 가운데 정렬, 얇은 글자
    "stage": dict(brand="#c8641b", page="#241c22", card="#fbf7f1", ink="#2a2026", tint="#f3e9dc", deep="#241c22", hw=500, h0=44, h1=28, h2=19,
                  gap=52, section="center", mast="mark", align="center", btn="outline", between="space", ls="-0.03em"),
    # 행사 포스터: 원색 바탕에 검정 큰 글자
    "poster": dict(brand="#ffd21f", page="brand", card="#ffffff", ink="#0e0e0e", tint="#fff6cf", deep="#0e0e0e", hw=900, h0=76, h1=30, h2=20,
                   gap=40, section="tab", mast="line", btn="square", ls="-0.04em"),
    # 학술·리서치: 명조 제목, 왼쪽 곁제목, 가는 줄
    "journal": dict(brand="#1c4e63", page="#f3f4f1", card="#ffffff", ink="#1a1f22", tint="#eef2f1", head=SERIF, hw=700, size=16, lh=1.75, h0=36,
                    h1=24, h2=18, gap=36, section="side", mast="plate", btn="text", kicker="plain"),
    # 제품 소식: 회백 바탕, 꼬리표, 둥근 화면
    "product": dict(brand="#0a7d6c", page="#f4f6f6", card="#ffffff", ink="#13201f", tint="#eaf4f2", deep="#0f2624", h0=38, h1=24, h2=18, size=15.5,
                    lh=1.65, radius=8, gap=40, section="hair", mast="line", between="space", kicker="pill"),
    # 공공 소식지: 큰 글자, 강한 대비
    "public": dict(brand="#0b4ea2", spot="#ffe27a", page="#ffffff", card="#ffffff", ink="#101418", tint="#eaf1fa", size=18, lh=1.75, small=16,
                   h0=38, h1=28, h2=22, pad=36, gap=44, section="tab", mast="band", btn="solid"),
    # 후원·비영리: 사진과 명조, 짙은 자연색
    "field": dict(brand="#3f5b2a", page="#ffffff", card="#ffffff", ink="#22241d", tint="#f0f1e8", deep="#1f2a19", head=SERIF, hw=700, size=16.5, lh=1.85,
                  h0=40, h1=27, h2=19, gap=48, section="big", mast="mark", btn="solid", between="space"),
}


# ---------------------------------------------------------------- colour
def _rgb(c): c = c.lstrip("#"); c = c if len(c) == 6 else "".join(x * 2 for x in c); return [int(c[i:i + 2], 16) for i in (0, 2, 4)]
def _mix(a, b, t): return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(_rgb(a), _rgb(b)))
def _lum(c): return sum(k * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), (x / 255 for x in _rgb(c))))
def contrast(a, b): a, b = sorted((_lum(a), _lum(b))); return (b + .05) / (a + .05)


def readable(c, bg, ratio=4.5):
    """c, moved toward black or white only as far as needed to read on bg."""
    end = "#000000" if _lum(bg) > .18 else "#ffffff"
    for i in range(51):
        r = _mix(c, end, i / 50)
        if contrast(r, bg) >= ratio: return r
    return end


def _solid(brand, ink):
    """(fill, text on it): white text when the colour carries it with a slight darkening, otherwise dark text."""
    if contrast(brand, "#ffffff") >= 2.9: return readable(brand, "#ffffff"), "#ffffff"
    return brand, ink if contrast(ink, brand) >= 4.5 else "#000000"


def _tone(c, bg, target):
    """c faded toward bg until it stands out from it by just the given contrast: muted bars and shades that never rival the highlight."""
    for i in range(50, -1, -1):
        r = _mix(c, bg, i / 50)
        if contrast(r, bg) >= target: return r
    return c


NAMES = dict(red="#c8102e", orange="#e8710a", yellow="#ffc400", green="#1a7f37", blue="#1f5fbf", navy="#14284b", purple="#6b3fa0", pink="#d6336c", brown="#7a4a2b", gray="#5f6368", grey="#5f6368", black="#111111", white="#ffffff", teal="#0a7d6c")


def _hex(c):
    """A colour as #rrggbb, or None when it is not one."""
    c = str(c).strip().lower(); c = NAMES.get(c, c); m = re.fullmatch(r"rgb\((\d+)[,\s]+(\d+)[,\s]+(\d+)\)", c)
    if m: return "#%02x%02x%02x" % tuple(min(255, int(x)) for x in m.groups())
    c = c.lstrip("#"); c = "".join(x * 2 for x in c) if len(c) == 3 else c
    return "#" + c if re.fullmatch(r"[0-9a-f]{6}", c) else None


def _lit(brand):
    """The brand colour for dark ground; black and dark greys become white there, not a grey that looks switched off."""
    return "#eceef0" if max(_rgb(brand)) - min(_rgb(brand)) < 24 and _lum(brand) < .3 else brand


def _palette(bg, ink, brand, live=False):
    dark = _lum(bg) < .18
    if dark: brand = _lit(brand)
    faint = contrast(brand, bg) < 1.9                      # e.g. yellow on white: use ink, keep the colour for surfaces
    fill, on = _solid(brand, ink)
    if dark:
        fill = readable(brand, bg, 4)
        while max(contrast("#ffffff", fill), contrast("#111111", fill)) < 4.5: fill = _mix(fill, "#ffffff", .04)
        on = "#ffffff" if contrast("#ffffff", fill) >= 4.5 else "#111111"
    elif faint or contrast(fill, bg) < 1.9: fill, on = ink, bg
    for target in (1.6, 1.5, 1.35, 1.22):
        soft = _tone(_mix(brand, ink, .72), bg, target)
        if contrast(fill, soft) >= 1.55: break
    return dict(bg=bg, ink=ink, sub=readable(_mix(ink, bg, .36), bg), acc=ink if faint else readable(brand, bg), line=_mix(ink, bg, .84),
                soft=soft, fill=fill, on=on, live=live)


# ---------------------------------------------------------------- text
def em(s):
    """Rough width of a line in em, for fitting titles and columns."""
    return sum(.92 if ord(c) > 0x2e80 else .28 if c in " .,·:;'!|il()" else .72 if c.isupper() or c in "%&@W—" else .58 for c in s)


def _longest(s): return max((em(l) for l in str(s).split("\n")), default=0) or 1


def _has(v): return v is not None and str(v).strip() != ""            # 0 is content
def _str(v): return str(v).strip() if _has(v) else ""


def _norm(url):
    """The address as a link, or "": www.… and mail addresses are completed, anything else is not guessed."""
    u = _str(url)
    if re.fullmatch(r"(https?://|mailto:|tel:)\S+", u, re.I): return u
    if re.fullmatch(r"www\.[^\s/]+\.\S+", u, re.I): return "https://" + u
    return "mailto:" + u if re.fullmatch(r"[^\s@/:]+@[^\s@/]+\.[^\s@/]+", u) else ""


def _list(v): return [] if not v else list(v) if isinstance(v, (list, tuple)) else [v]
def _tup(x, n): x = tuple(x) if isinstance(x, (list, tuple)) else (x,); return x + ("",) * (n - len(x))
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
def _linkish(u): return bool(_norm(u) or re.search(r"[./@:]", u))      # "[필독](공지)" is just text


def _num(v):
    """A number given as 12, "1,234" or "−3.5"; None when it is not one."""
    if isinstance(v, bool) or not _has(v): return None
    try: n = float(re.sub(r"[,\s]", "", str(v)).replace("−", "-")) if isinstance(v, str) else v; return n if math.isfinite(n) else None
    except (TypeError, ValueError): return None


def _places(v):
    """Decimals worth printing: those given, up to 3; a longer tail (1/3) is cut to 2, tiny values keep 2 digits."""
    s = f"{abs(v):.10f}".rstrip("0"); n = len(s.split(".")[1]) if "." in s else 0
    return n if n <= 3 else 2 if abs(v) >= .01 else min(10, 1 - math.floor(math.log10(abs(v))))


class Mail:
    def __init__(self, theme, subject, preheader="", brand=None, name=None, image_base=None, lang="ko", **options):
        """options override any BASE key, e.g. spot="#ffe08a", section="rule", h0=44."""
        if theme not in THEMES: raise SystemExit(f"theme {theme!r}: choose one of {', '.join(THEMES)}")
        t = self.t = {**BASE, **THEMES[theme]}; self.warnings = []; self.todo = []
        for k in ("brand", "page", "card", "ink", "tint", "deep", "spot"):
            v = brand if k == "brand" else options.get(k)
            if not v or v == "brand" and k != "brand": continue
            c = _hex(v)
            if not c: self.warnings.append(f"{k} {v!r} is not a colour (use hex, like \"#c8102e\"); the theme's own is used"); options.pop(k, None)
            elif k != "brand": options[k] = c
            if k == "brand": brand = c
        if brand and brand.lower() != t["brand"]:           # a new brand colour re-mixes the coloured surfaces of the theme
            t.update(brand=brand, tint=None, deep=None, spot=None, **({} if theme in ("stage", "poster") else {"page": BASE["page"] if t["page"] != "#ffffff" else "#ffffff"}))
            if theme == "stage": t.update(page=_mix(brand, "#17131a", .92), deep=_mix(brand, "#17131a", .92))
        t.update(options)
        b, ink = t["brand"], t["ink"]
        pick = lambda v, d: b if v == "brand" else v or d
        t["page"] = pick(t["page"], BASE["page"])
        white = "#ffffff"
        solid, on = _solid(b, ink)
        deep = pick(t["deep"], _mix(b, "#0d1013", .86)); tint = pick(t["tint"], _mix(b, white, .9))
        self.pal = {"card": _palette(t["card"], ink, b, True), "tint": _palette(tint, ink, b, True), "page": _palette(t["page"], ink if _lum(t["page"]) > .18 else white, b, True),
                    "deep": _palette(deep, white, b), "spot": _palette(pick(t["spot"], _mix(b, white, .78)), ink, b),
                    "brand": dict(bg=solid, ink=on, sub=readable(_mix(on, solid, .18), solid), acc=on, line=_mix(on, solid, .62), soft=_tone(on, solid, 1.6), fill=on, on=solid, live=False)}
        dc = _mix(b, "#16181b", .94); dt = _mix(b, "#24282c", .9)
        self.dark = dict(page="#0c0d0f", card=dc, tint=dt, ink="#eceef0", sub="#b3b9bf", acc=readable(_lit(b), dt), line="#3a3f45", soft=_tone("#8a929b", dt, 1.6))
        self.dark["on"] = "#111111" if contrast("#111111", self.dark["acc"]) >= 4.5 else white
        self.subject, self.preheader, self.lang, self.name = subject, preheader, lang, name or Path(sys.argv[0]).stem or "newsletter"
        self.image_base = (image_base or "").rstrip("/")
        self.W = t["width"]; self.on_ = "card"; self.rows = []; self.texts = []; self.pending = None; self.sidehead = None; self.last = ""
        self.phone = set(); self.cited = []; self.say = WORDS.get(lang, WORDS["en"]); self.images = {}; self.clear = set()
        self.tmp = Path(tempfile.mkdtemp(prefix="newsletter-"))

    # ------------------------------------------------------------ low level
    @property
    def p(self): return self.pal[self.on_]

    @contextmanager
    def on(self, surface):
        """with m.on("brand"): … blocks inside sit on a full-width field: card, tint, brand, deep, spot."""
        old, self.on_ = self.on_, surface
        side, self.sidehead = self.sidehead, None
        try: yield self
        finally: self.on_ = old; self.sidehead = side

    def _cls(self, *c): c = [x for x in c if x and (self.p["live"] or len(x) > 1)]; return f' class="{" ".join(c)}"' if c else ""

    def _gap(self): return "e2" if self.on_ == "tint" else "e"      # borders that must vanish into the surface

    def _fmt(self, s):
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(_str(s), quote=True))
        def link(m):
            u = html.unescape(m[2])
            if not _linkish(u): return m[0]
            u = self._url(u, html.unescape(m[1])); return self._a(m[1], html.escape(u, quote=True), raw=True) if u else m[1]
        s = LINK.sub(link, s)
        s = re.sub(r"(?<!\])\[(\d{1,2})\](?!\()", lambda m: f'<a{self._cls("a")} href="\x01{m[1]}\x02" target="_blank" style="color:{self.p["acc"]};text-decoration:none">[{m[1]}]</a>', s)   # resolved in html()
        return s.replace("\n", " <br>")

    def _say(self, url):
        """A link as words for the plain text: an address, a number, or "a@b 로 답장(제목: …)"."""
        u = _norm(url)
        if u.lower().startswith("tel:"): return u[4:]
        if not u.lower().startswith("mailto:"): return u
        to, _, q = u[7:].partition("?"); subject = parse_qs(q).get("subject", [""])[0]
        return self.say["replysub"].format(to=to, subject=subject) if subject else to

    def _plain(self, s):
        def link(m):
            if not _linkish(m[2]): return m[0]
            said = self._say(m[2]); digits = lambda x: re.sub(r"\D", "", x)
            return m[1] if not said or m[1] in said or m[2].startswith("tel:") and digits(said) == digits(m[1]) else f"{m[1]} ({said})"
        return re.sub(r"\*\*(.+?)\*\*", r"\1", LINK.sub(link, _str(s)))

    def _flat(self, s): return re.sub(r"\s*\n\s*", " ", self._plain(s))

    def _a(self, label, url, raw=False, style=None, cls="a"):
        lab = label if raw else re.sub(r"</?a\b[^>]*>", "", self._fmt(label)); u = url if raw else html.escape(url, quote=True)
        return f'<a{self._cls(cls)} href="{u}" target="_blank" style="{style or "color:%s;text-decoration:underline" % self.p["acc"]}">{lab}</a>'

    def _url(self, url, label):
        """A usable link, or "" and a line in the report. Links are never made up."""
        if _norm(url): return _norm(url)
        url = _str(url); self.todo.append(f"link missing, left out: {self._flat(label)}" + (f" (got {url!r})" if url else "")); return ""

    def tx(self, s, size=None, role="ink", w=400, lh=None, mb=0, tag="p", font=None, align=None, phone=None, ls=None, html_=None):
        """One styled text element."""
        t = self.t; size = size or t["size"]; lh = lh or t["lh"]; font = font or (t["head"] if tag[0] == "h" else t["body"])
        cls = {"ink": "i", "sub": "s", "acc": "a"}.get(role, "")
        ph = ""
        if phone and phone < size: self.phone.add(phone); ph = f"p{phone}"
        body = html_ if html_ is not None else self._fmt(s)
        if ph and tag[0] == "h": body = body.replace(" <br>", ' <br class="hb">') if _longest(s) * phone > 350 else body
        st = f"margin:0 0 {mb}px;font-family:{font};font-size:{size}px;line-height:{lh};color:{self.p.get(role, role)}"
        if w != 400: st += f";font-weight:{w}"
        if align and align != "left": st += f";text-align:{align}"
        if ls or tag[0] == "h": st += f";letter-spacing:{ls or t['ls']}"
        if tag[0] == "h": st += ";text-wrap:balance"
        return f'<{tag}{self._cls(cls, ph)} style="{st}">{body}</{tag}>'

    def _title(self, s, size, width, mb=12, tag="h2", role="ink", w=None, align=None, lh=None):
        """A heading that shrinks a little when a written line (\\n) would not fit, on desktop and on a phone."""
        if not _has(s): return ""
        s = _str(s); L = _longest(s) * 1.03; many = "\n" in s
        if not many and L * size > 2.6 * width: size = max(round(size * .55), round(2.6 * width / L))      # a long sentence: about three lines
        if many or L * size < width * 1.12: size = max(round(size * .7), min(size, int(width / L)))
        ph = min(size, max(38, round(self.t["h0"] * .6))); fit = int(346 / L)
        if many or fit >= ph * .8: ph = max(24 if size >= 24 else size, min(ph, fit))
        return self.tx(s, size, role, w or self.t["hw"], lh or (1.22 if size >= 40 else 1.32), mb, tag, align=align, phone=ph if ph < size else None)

    def _body(self, s, size=None, role="ink", align=None, mb=14, w=400):
        """Paragraphs split by blank lines; lines that start with "- " become a list."""
        out = []
        for para in re.split(r"\n\s*\n", _str(s)):
            lines = para.split("\n")
            if para and all(l.lstrip().startswith("- ") for l in lines):
                rows = "".join(f'<tr><td valign="top" width="16" style="padding:0">{self.tx("·", size, "acc", 700)}</td><td valign="top" style="padding:0 0 6px">{self.tx(l.lstrip()[2:], size, role)}</td></tr>' for l in lines)
                out.append(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 {mb - 6}px">{rows}</table>')
            elif para: out.append(self.tx(para, size, role, w, mb=mb, align=align))
        if out: out[-1] = re.sub(r"margin:0 0 \d+px", "margin:0", out[-1], count=1)
        return "".join(out)

    def _box(self, inner, pad="0", bg=None, cls="", extra="", width="100%", align=""):
        b = f' bgcolor="{bg}"' if bg else ""; s = f"background-color:{bg};" if bg else ""
        return f'<table role="presentation" width="{width}" cellpadding="0" cellspacing="0" border="0"{f" align={align!r}" if align else ""}><tr><td{self._cls(*cls.split())}{b} style="{s}padding:{pad};{extra}">{inner}</td></tr></table>'

    def _rule(self, px=1, role="line", mb=0, width=None, align="left"):
        c = self.p[role]; k = {"line": "l", "ink": "k", "acc": "b"}[role]
        w = f'width="{width}"' if width else 'width="100%"'
        return (f'<table role="presentation" {w} align="{align}" cellpadding="0" cellspacing="0" border="0"><tr><td{self._cls(k)} height="{px}" bgcolor="{c}" style="height:{px}px;line-height:{px}px;font-size:0;background-color:{c}">&nbsp;</td></tr></table>'
                + (f'<div style="height:{mb}px;line-height:{mb}px;font-size:0;clear:both">&nbsp;</div>' if mb else ""))

    def _cols(self, cells, widths, gap=24, vb=20, valign="top", stack=True, cls="col"):
        """Columns that sit side by side when there is room and stack when there is not, media queries or not (ghost table for Outlook)."""
        o = '<!--[if mso]><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><![endif]-->'
        for i, (c, w) in enumerate(zip(cells, widths)):
            g = gap if i < len(cells) - 1 else 0
            o += (f'<!--[if mso]><td width="{w + g}" valign="{valign}" style="padding:0 {g}px {vb}px 0"><![endif]-->'
                  f'<div class="{cls}" style="display:inline-block;width:100%;max-width:{w + g}px;vertical-align:{valign}"><div class="cg" style="padding:0 {g}px {vb}px 0">{c}</div></div><!--[if mso]></td><![endif]-->')
        return f'<div style="font-size:0;text-align:left">{o}<!--[if mso]></tr></table><![endif]--></div>'

    def _grid(self, cells, n, w, gap=24, vb=24):
        cw = (w - gap * (n - 1)) // n; out = ""
        for i in range(0, len(cells), n): out += self._cols(cells[i:i + n], [cw] * len(cells[i:i + n]), gap, vb)
        return out

    def _fixed(self, cells, gap=12, valign="top"):
        """Cells that stay side by side on a phone."""
        n = len(cells); o = ""
        for i, c in enumerate(cells):
            o += f'<td width="{100 // n}%" valign="{valign}" style="padding:0 {round(gap * (n - 1 - i) / n)}px 0 {round(gap * i / n)}px">{c}</td>'
        return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="table-layout:fixed"><tr>{o}</tr></table>'

    def _grid_fixed(self, cells, n): return '<div style="height:24px;line-height:24px;font-size:0">&nbsp;</div>'.join(self._fixed((cells[i:i + n] + [""] * n)[:n], 18) for i in range(0, len(cells), n))

    # ------------------------------------------------------------ images
    def _img(self, src, w, alt="", ratio=None, focus="center", url="", radius=None, full=True):
        if not src: return ""
        url = self._url(url, alt or src) if url else ""
        if not alt: self.warnings.append(f"no alt text: {src}")
        h = 0
        if re.match(r"https?://", str(src)): ref = html.escape(src, quote=True)
        else:
            made = self._asset(str(src), w, ratio, focus)
            if not made: return ""
            ref, h = made
        r = self.t["radius"] if radius is None else radius
        p = self.pal["tint"] if self.p["live"] else self.p
        solid = "" if ref in self.clear else f'background-color:{p["bg"]};'
        tag = (f'<img{self._cls("u" if solid else "", "i")} src="{ref}" width="{w}"{f" height={chr(34)}{h}{chr(34)}" if h else ""} alt="{html.escape(alt, quote=True)}" border="0" '
               f'style="display:block;width:100%;{"" if full else f"max-width:{w}px;"}height:auto;border:0;{solid}color:{p["ink"]};font-family:{SANS};font-size:14px;line-height:1.5{f";border-radius:{r}px" if r else ""}">')
        return f'<a href="{html.escape(url, quote=True)}" target="_blank" style="text-decoration:none">{tag}</a>' if url else tag

    def _asset(self, src, w, ratio, focus):
        """Resize to 2x, crop to ratio ("3:2") around focus (north, south, east, west…), compress. SVG becomes a picture; {{brand}} {{on}} {{ink}} {{tint}} {{deep}} in it follow the mail's colours."""
        path = Path(src)
        if not path.is_file(): path = Path(sys.argv[0]).resolve().parent / src
        if not path.is_file(): self.warnings.append(f"image not found, left out: {src}"); return None
        key = (str(path), w, str(ratio), focus)
        if key in self.images: return "images/" + self.images[key][0].name, self.images[key][1]
        stem = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-") or "image"
        out = self.tmp / f"{len(self.images) + 1:02d}-{stem}"
        if path.suffix.lower() == ".svg":
            draw = path.read_text(encoding="utf-8"); vb = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', draw)
            for k, v in dict(brand=self.pal["brand"]["bg"], on=self.pal["brand"]["ink"], ink=self.t["ink"], tint=self.pal["tint"]["bg"], deep=self.pal["deep"]["bg"]).items(): draw = draw.replace("{{%s}}" % k, v)
            if not vb: self.warnings.append(f"SVG needs a viewBox, left out: {src}"); return None
            ph = round(w * float(vb[2]) / float(vb[1])); page = self.tmp / "svg.html"; (self.tmp / "drawing.svg").write_text(draw, encoding="utf-8")
            page.write_text(f'<body style="margin:0"><img src="drawing.svg" style="display:block;width:{w}px;height:{ph}px">')
            png = out.with_suffix(".png")
            if not _chrome(page, png, w, ph, scale=2, clear=True): self.warnings.append(f"chromium could not draw {src}, left out"); return None
            path = png
        if path.suffix.lower() == ".gif" or not shutil.which("convert"):
            if path.suffix.lower() != ".png": final = out.with_suffix(path.suffix.lower()); shutil.copyfile(path, final)
            else: final = path if path.parent == self.tmp else shutil.copyfile(path, out.with_suffix(".png"))
            self.images[key] = (Path(final), 0); return "images/" + Path(final).name, 0
        cmd = ["convert", str(path) + "[0]", "-auto-orient", "-colorspace", "sRGB"]
        if ratio:
            a, b = (float(x) for x in (str(ratio).split(":") + ["1"])[:2]); cw, ch = w * 2, round(w * 2 * b / a)
            iw, ih = (int(x) for x in subprocess.run(["convert", str(path) + "[0]", "-auto-orient", "-format", "%w %h", "info:"], capture_output=True, text=True).stdout.split())
            k = min(1, iw / cw, ih / ch); cw, ch = max(1, round(cw * k)), max(1, round(ch * k))
            cmd += ["-resize", f"{cw}x{ch}^", "-gravity", focus, "-extent", f"{cw}x{ch}"]
        else: cmd += ["-resize", f"{w * 2}x>"]
        cmd += ["-strip"]
        clear = subprocess.run(["convert", str(path) + "[0]", "-format", "%[opaque]", "info:"], capture_output=True, text=True).stdout.strip().lower() == "false"
        jpg, png = out.with_suffix(".jpg"), self.tmp / (out.name + "-s.png")
        if not clear: subprocess.run(cmd + ["-interlace", "Plane", "-sampling-factor", "4:2:0", "-quality", "78", str(jpg)])
        if clear or path.suffix.lower() == ".png": subprocess.run(cmd + ["-dither", "None", "-colors", "255", "PNG8:" + str(png)] if not clear else cmd + [str(png)])
        made = sorted((f for f in (jpg, png) if f.is_file()), key=lambda f: f.stat().st_size)
        if not made: self.warnings.append(f"ImageMagick could not read {src}, left out"); return None
        final = made[0]
        iw, ih = (int(x) for x in subprocess.run(["convert", str(final), "-format", "%w %h", "info:"], capture_output=True, text=True).stdout.split())
        if iw < w * 1.2: self.warnings.append(f"{src} is only {iw}px wide for a {w}px slot, it will look soft")
        if clear: self.clear.add("images/" + final.name)                                         # see-through pictures get no backing colour
        self.images[key] = (final, round(w * ih / iw)); return "images/" + final.name, round(w * ih / iw)

    # ------------------------------------------------------------ rows
    def w(self, wide=False):
        full = self.W - 2 * self.t["pad"]
        return full if wide or not self._sided() else full - 150

    def _lined(self): return self.pending is not None and self.t["section"] in ("side", "hair", "tab", "rule")

    def _sided(self): return self.t["section"] == "side" and (self.sidehead is not None or self.pending is not None)

    def _put(self, inner, text="", bleed=False, wide=False, kind="", top=None, trim=0):
        if not inner: return
        gap = self.t["gap"]; p = self.p; side = self._sided() and not wide and not bleed
        same = self.rows and self.rows[-1]["on"] == self.on_
        pend, self.pending = self.pending, None
        if pend: text = f"■ {self._flat(pend[0])}\n" + (f"{self._plain(pend[1])}\n" if pend[1] else "") + text
        if pend and not side: self._section(*pend); top = 18 if top is None else top; same = True
        if top is None: top = gap
        if side:
            title = pend[0] if pend else ""
            left = (self._rule(3, "ink", 10) if pend else "") + (self.tx(title, 15, w=800, lh=1.45, font=self.t["head"], tag="h2") + (self.tx(pend[1], 13, "sub", lh=1.55) if pend[1] else "") + '<div class="sg" style="height:4px;font-size:0;line-height:4px">&nbsp;</div>' if pend else '<div style="font-size:1px;line-height:1px">&nbsp;</div>')
            right = ('<div class="hb">' + self._rule(1, "ink", 14) + "</div>" if pend else "") + inner
            inner = self._cols([left, right], [126, self.w(True) - 150], 24, 0); self.sidehead = title or self.sidehead or ""
            if not pend: top = min(top, 26)
        elif not pend and same and kind and kind == self.last and self.t["between"] == "line":
            inner = self._rule(1, "line", round(gap * .7)) + inner; top = round(gap * .7)
        if self.rows and same: top = max(0, top - self.rows[-1]["trim"])
        self.last = kind
        self.rows.append(dict(on=self.on_, html=inner, bleed=bleed, top=0 if bleed and (not same or self.rows[-1]["bleed"]) else top, trim=trim, end=0))
        if text: self.texts.append(text)

    def _section(self, title, note=""):
        s, p, t = self.t["section"], self.p, self.t; w = self.w(True); al = t["align"]
        if s == "side": s = "hair"
        sub = self.tx(note, t["small"] + .5, "sub", lh=1.6, align=al) if note else ""
        if s == "rule": h = self._rule(3, "ink", 14) + self._title(title, t["h1"], w, 4) + sub
        elif s == "hair": h = self._rule(1, "ink", 12) + self.tx(title, max(15, t["size"]), "acc", 700, 1.45, 2, "h2") + sub
        elif s == "center": h = self._title(title, t["h1"], w, 8, align="center") + (self.tx(note, t["small"] + .5, "sub", lh=1.6, align="center") if note else "")
        elif s == "tab":
            h = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td{self._cls("k")} bgcolor="{p["ink"]}" style="background-color:{p["ink"]};padding:7px 14px 8px">'
                 f'{self.tx(title, t["h2"], p["bg"], 800, 1.35, 0, "h2").replace("<h2", "<h2" + (" class=o2" if p["live"] else ""))}</td></tr></table>' + self._rule(2, "ink", 8 if note else 0) + sub)
        else: h = self._title(title, t["h1"], w, 4) + sub
        gap = self.t["gap"] + 10; same = self.rows and self.rows[-1]["on"] == self.on_
        self.rows.append(dict(on=self.on_, html=h, bleed=False, top=max(0, gap - (self.rows[-1]["trim"] if same else 0)), trim=0, end=0))

    # ------------------------------------------------------------ blocks: opening
    def masthead(self, name, issue="", date="", tagline="", style=None, logo=None, url=""):
        """style: line | plate | band | mark. logo = image instead of the name (name stays as alt text)."""
        t = self.t; s = style or t["mast"]; meta = " · ".join(x for x in (issue, date) if x); wide = self.w(True)
        old = self.on_
        if s == "band": self.on_ = "brand"
        p = self.p
        size = {"line": 19, "plate": 46, "band": 34, "mark": 19}[s]
        size = max(17, min(size, int(wide * (.62 if s in ("line", "band") and meta else 1) / (em(name) * 1.04))))
        title = self._img(logo, min(220, wide), name, url=url, radius=0, full=False) if logo else self.tx(name, size, w=t["hw"] if s != "line" else 800, lh=1.25, font=t["head"], ls="-0.03em", align="center" if s == "mark" else None, phone=max(17, min(size, int((215 if s in ("line", "band") and meta else 340) / (em(name) * 1.04)))))
        if url and not logo and self._url(url, name): title = re.sub(r">([^<]+)</p>", lambda m: f' >{self._a(m[1], html.escape(_norm(url), quote=True), raw=True, style=f"color:{p['ink']};text-decoration:none", cls="i")}</p>', title, count=1)
        small = lambda x, al="left", role="sub": self.tx(x, 13, role, lh=1.5, align=al) if x else ""
        if s == "mark":
            h = self._box(title + (f'<div style="height:6px;line-height:6px;font-size:0">&nbsp;</div>' + small(" · ".join(x for x in (tagline, meta) if x), "center") if tagline or meta else ""))
        elif s == "plate":
            h = title + '<div style="height:10px;line-height:10px;font-size:0">&nbsp;</div>' + self._rule(3, "ink", 8) + (self._pair(small(tagline or issue), small(meta if tagline else date, "right"), 55) if tagline or meta else "") + self._rule(1, "line")
        else:
            h = self._pair(title + (small(tagline) if tagline else ""), small(meta.replace(" · ", "\n") if s == "band" else meta, "right"), 64) + ("" if s == "band" else '<div style="height:12px;line-height:12px;font-size:0">&nbsp;</div>' + self._rule(3 if t["section"] in ("side", "rule") else 1, "ink"))
        self._put(h, self._join(name, tagline, meta), wide=True, top=26 if s != "mark" else 34)
        if s == "band": self.rows[-1]["end"] = 24
        self.on_ = old

    def _pair(self, a, b, left=50, valign="bottom"):
        return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td valign="{valign}" width="{left}%">{a}</td><td valign="{valign}" align="right" style="padding:0 0 3px 12px">{b}</td></tr></table>'

    def _kick(self, s, align=None, mb=10):
        if not s: return ""
        if self.t["kicker"] == "pill":
            p = self.p
            return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"{" align=center" if align == "center" else ""}><tr><td{self._cls("b")} bgcolor="{p["fill"]}" style="background-color:{p["fill"]};border-radius:12px;padding:3px 11px 4px">'
                    f'<span{self._cls("o")} style="font-family:{SANS};font-size:12.5px;line-height:1.5;font-weight:700;color:{p["on"]}">{self._fmt(s)}</span></td></tr></table><div style="height:{mb}px;line-height:{mb}px;font-size:0">&nbsp;</div>')
        return self.tx(s, 13.5, "acc", 700, 1.5, mb - 2, align=align, font=SANS)

    def _btn(self, button, align=None, mt=20, full=False):
        """Padding on the cell for Outlook, on the link everywhere else, so the whole button is clickable."""
        if not button: return ""
        label, url = _tup(button, 2)[:2]; url = self._url(url, label)
        if not url: return ""
        p, s = self.p, self.t["btn"]; gap = f'<div style="height:{mt}px;line-height:{mt}px;font-size:0">&nbsp;</div>' if mt else ""
        al = f' align="{align}"' if align == "center" else ""
        if s == "text":
            return gap + self.tx("", 16, "acc", 700, 1.5, align=align, font=SANS, html_=self._a(label + " →", url, style=f"color:{p['acc']};text-decoration:none;border-bottom:2px solid {p['acc']}"))
        r = {"solid": self.t["radius"] or 4, "outline": 24, "square": 0}[s]
        if s == "outline": bg, fg, bd, c = "", p["ink"], f"border:1.5px solid {p['ink']};", ("n",)
        else: bg, fg, bd, c = p["fill"], p["on"], "", ("b",)
        return gap + (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"{al}{" width=100%" if full else ""}><tr><td align="center"{self._cls(*c)}{f" bgcolor={chr(34)}{bg}{chr(34)}" if bg else ""} style="{f"background-color:{bg};" if bg else ""}{bd}border-radius:{r}px;mso-padding-alt:14px 28px">'
                      f'<a{self._cls("i" if s == "outline" else "o")} href="{html.escape(url, quote=True)}" target="_blank" style="display:inline-block;padding:14px 28px;font-family:{SANS};font-size:16px;line-height:1.3;font-weight:700;color:{fg};text-decoration:none">{self._fmt(label)}</a></td></tr></table>')

    def _btxt(self, button):
        label, url = _tup(button or "", 2)[:2]; return f"{self._flat(label)}: {self._say(url)}" if _norm(url) else ""

    def _join(self, *parts): return "\n".join(self._plain(x) for x in parts if _has(x))

    def hero(self, title, text="", image=None, alt="", kicker="", button=None, layout="top", ratio=None, focus="center", align=None, size=None, url=""):
        """layout: top (picture first) | bottom (words first) | inset (picture inside the margins) | split (side by side). No picture: words only."""
        if not any(map(_has, (title, text, kicker, image, button))): return
        t = self.t; w = self.w(True); al = align or t["align"]; first = "h1" if not any("<h1" in r["html"] for r in self.rows) else "h2"
        def words(width, a=al, cut=1): return self._kick(kicker, a) + self._title(title, round((size or t["h0"]) * cut), width, 14 if text else 0, first, align=a) + self._body(text, t["size"] + 1, align=a) + self._btn(button, a)
        txt = self._join(kicker, self._flat(title), text, self._btxt(button))
        if image and layout == "split":
            iw = round(w * .46); im = self._img(image, iw, alt, ratio, focus, url)
            if im: return self._put(self._cols([words(w - iw - 28, None, .8), im], [w - iw - 28, iw], 28, 12, "middle"), txt, wide=True, trim=12)
        im = self._img(image, w if layout == "inset" else self.W, alt, ratio, focus, url, radius=None if layout == "inset" else 0) if image else ""
        if im and not (txt or button): return self._put(im, f"[{self.say['picture']}: {alt}]" if alt else "", bleed=layout != "inset", wide=True)
        if not im: return self._put(words(w), txt, wide=True)
        if layout == "bottom":
            self._put(words(w), txt, wide=True); self._put(im, bleed=True); self.rows[-1]["top"] = round(t["gap"] * .8)
        elif layout == "inset": self._put(im, wide=True, top=24); self._put(words(w), txt, wide=True, top=24)
        else: self._put(im, bleed=True); self._put(words(w), txt, wide=True, top=round(t["gap"] * .9))

    # ------------------------------------------------------------ blocks: reading
    def section(self, title, note=""):
        """Title for the blocks that follow. Written only when a block follows; section("") ends a side title."""
        self._leave(); self.pending = (title, note) if title else None; self.sidehead = None

    def _leave(self):
        """A title nothing followed: its note is content and stays, a bare title goes and is reported."""
        if self.pending and self.pending[1]: note = self.pending[1]; self.pending = (self.pending[0], ""); self._put(self._body(note), self._join(note))
        elif self.pending: self.warnings.append(f"section title without content, left out: {self._flat(self.pending[0])}")
        self.pending = None

    def text(self, body, lead=False, align=None):
        t = self.t
        self._put(self._body(body, t["size"] + (3 if lead else 0), align=align, mb=16), self._join(body), top=20 if self.last in ("text", "hero") else None, kind="")
        self.last = "text"

    def article(self, title, body="", image=None, alt="", kicker="", link=None, byline="", size="m", ratio=None, focus="center", caption=""):
        """size: l | m | s."""
        if not (_has(title) or _has(body)): return self.picture(image, alt, caption, ratio=ratio, focus=focus) if image else None
        t, w = self.t, self.w(); url = _norm(_tup(link, 2)[1]) if link else ""
        im = self._img(image, w, alt, ratio, focus, url)
        h = (im + (self.tx(caption, 13, "sub", lh=1.5) if caption and im else "") + '<div style="height:18px;line-height:18px;font-size:0">&nbsp;</div>' if im else "") + self._kick(kicker)
        h += self._title(title, {"l": t["h1"] + 5, "m": t["h1"] - 2, "s": t["h2"]}[size], w, 10, "h3") + self._body(body, t["size"]) + (self.tx(byline, 13.5, "sub", mb=0, lh=2.4) if byline else "") + self._more(link)
        self._put(h, self._join(kicker, self._flat(title), body, byline, self._btxt(link)), kind="article")

    def _more(self, link, mt=10):
        if not link: return ""
        label, url = _tup(link, 2)[:2]; url = self._url(url, label)
        return f'<div style="height:{mt}px;line-height:{mt}px;font-size:0">&nbsp;</div>' + self.tx("", 15.5, "acc", 700, 1.5, font=SANS, html_=self._a(label, url)) if url else ""

    def side(self, title, body="", image=None, alt="", kicker="", link=None, flip=False, ratio="1:1", focus="center", share=.4):
        """Picture beside words; flip puts the picture on the left."""
        im = None; w = self.w(); iw = round(w * share)
        if image and not (_has(title) or _has(body)): return self.picture(image, alt)
        if image: im = self._img(image, iw, alt, ratio, focus)
        if not im: return self.article(title, body, kicker=kicker, link=link)
        tw = w - iw - 26
        words = self._kick(kicker) + self._title(title, self.t["h2"] + 3, tw, 8, "h3") + self._body(body, self.t["size"] - .5) + self._more(link)
        c = [(im, iw), (words, tw)]; c = c if flip else c[::-1]
        self._put(self._cols([x[0] for x in c], [x[1] for x in c], 26, 14, "top"), self._join(kicker, self._flat(title), body, self._btxt(link)), kind="side", trim=14)

    def stories(self, items, cols=None, ratio="3:2"):
        """Small stories: dicts with title, text, image, alt, kicker, link. Any number; with an odd number the first one leads."""
        items = [x for x in _list(items) if any(_has(x.get(k)) for k in ("title", "text", "image", "link"))]
        if not items: return
        w = self.w(); n = cols or (1 if len(items) == 1 or self._sided() and w < 440 else 3 if len(items) == 3 and not any(x.get("image") for x in items) else 2)
        if len(items) > 1 and len(items) % n == 1 and n == 2:
            a = items.pop(0); (self.side(a.get("title", ""), a.get("text", ""), a["image"], a.get("alt", ""), a.get("kicker", ""), a.get("link"), ratio="4:3", share=.5) if a.get("image") else self.article(a.get("title", ""), a.get("text", ""), kicker=a.get("kicker", ""), link=a.get("link")))
        cw = (w - 26 * (n - 1)) // n; cells = []
        for x in items:
            im = self._img(x.get("image"), cw, x.get("alt", ""), ratio, x.get("focus", "center"))
            cells.append((im + '<div style="height:14px;line-height:14px;font-size:0">&nbsp;</div>' if im else "" if n == 1 or self._lined() else self._rule(2, "ink", 12)) + self._kick(x.get("kicker"), mb=8)
                         + self._title(x.get("title"), self.t["h2"], cw, 6, "h3") + self._body(x.get("text"), self.t["size"] - 1) + self._more(x.get("link"), 6))
        self._put(self._grid(cells, n, w, 26), "\n\n".join(self._join(x.get("kicker"), self._flat(x.get("title", "")), x.get("text"), self._btxt(x.get("link"))) for x in items), trim=24)

    def quote(self, text, who="", image=None, alt="", big=True):
        if not _has(text): return
        t = self.t; w = self.w(True); al = t["align"]
        im = self._img(image, 120, alt or who, "1:1", full=False) if image else ""
        words = self.tx(f"“{str(text).strip()}”", t["h1"] if big else t["h2"], w=t["hw"] if t["head"] == SERIF else 700, lh=1.5, font=t["head"], ls="-0.01em", align=al, phone=22 if big and t["h1"] > 22 else None) + (self.tx(who, 14.5, "sub", lh=1.6, align=al, html_='<span style="line-height:2.6">' + self._fmt(who) + "</span>") if who else "")
        self._put(self._cols([im, words], [120, w - 148], 28, 12) if im else words, f"“{self._plain(text)}”" + (f"\n{who}" if who else ""), wide=True, trim=12 if im else 0)

    def note(self, text, title=""):
        """Tinted aside. One per mail is enough."""
        if not (_has(text) or _has(title)): return
        p = self.pal["tint"] if self.on_ != "tint" else self.pal["card"]; keep = self.p
        old, self.on_ = self.on_, "tint" if self.on_ != "tint" else "card"
        h = self._box((self.tx(title, self.t["size"], w=700, mb=4) if title else "") + self._body(text, self.t["size"] - .5), "20px 22px", p["bg"], "u" if self.on_ == "tint" else "c", f"border-radius:{self.t['radius']}px" if self.t["radius"] else "")
        self.on_ = old; self._put(h, self._join(title, text))

    def picture(self, image, alt="", caption="", bleed=False, ratio=None, focus="center", url=""):
        w = self.W if bleed else self.w(); im = self._img(image, w, alt, ratio, focus, url, radius=0 if bleed else None)
        if im and bleed: self._put(im, f"[{self.say['picture']}: {alt}]" if alt else "", bleed=True); caption and self._put(self.tx(caption, 13, "sub", lh=1.55), caption, top=10)
        elif im: self._put(im + (self.tx(caption, 13, "sub", lh=2.2) if caption else ""), self._join(f"[{self.say['picture']}: {alt}]" if alt else "", caption))

    def gallery(self, pics, ratio=None, captions=True):
        """[(image, alt, caption)], 1 to 9. Rows are built from the count; all stay side by side on a phone."""
        pics = [_tup(x, 3) for x in _list(pics)]
        rows = {1: [1], 2: [2], 3: [1, 2], 4: [2, 2], 5: [2, 3], 6: [3, 3], 7: [1, 3, 3], 8: [2, 3, 3], 9: [3, 3, 3]}.get(len(pics), [3] * -(-len(pics) // 3)); w = self.w(); h = ""; txt = []
        for n in rows:
            part, pics = pics[:n], pics[n:]; cells = []
            for src, alt, cap in part:
                im = self._img(src, (w - 12 * (n - 1)) // n, alt, ratio or {1: "16:9", 2: "4:3", 3: "1:1"}[n])
                if im: cells.append(im + (self.tx(cap, 13, "sub", lh=1.5) if cap and captions else "")); txt.append(cap or alt)
            if cells: h += self._fixed(cells) + '<div style="height:12px;line-height:12px;font-size:0">&nbsp;</div>'
        self._put(h, "\n".join(f"[{self.say['photo']}] {x}" for x in txt if x), trim=12)

    # ------------------------------------------------------------ blocks: lists
    def dates(self, items, style="list", hl=()):
        """[(when, title, text, url)]: deadlines, programme, steps, releases. style: list | big | tag. hl = rows to stress."""
        items = [_tup(x, 4) for x in _list(items) if any(map(_has, _tup(x, 3)[:3]))]
        if not items: return
        t, p = self.t, self.p; hl = _list(hl) if not isinstance(hl, int) else [hl]
        size = {"list": t["size"], "big": 24, "tag": 13}[style]; lab = any(_has(x[0]) for x in items); lined = self._lined()
        cw = min(round(self.w() * .34), max(round(max(_longest(x[0]) for x in items) * size * 1.12) + 22, 46)); rows = ""
        for i, (when, title, text, url) in enumerate(items):
            url = self._url(url, title) if url else ""; bold = i in hl
            top = "" if lined and not i else f"border-top:1px solid {p['line'] if i or style == 'big' else p['ink']};"; pt = 2 if lined and not i and not bold else 13
            weak = style == "tag" and hl and not bold
            a = self.tx(when, size, "acc" if style != "tag" or weak else p["on"], 700 if style != "big" else t["hw"], 1.4 if style != "list" else 1.55, font=t["head"] if style == "big" else SANS) if when else ""
            if style == "tag" and when: a = f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td{self._cls("u" if weak else "b")} bgcolor="{self.pal["tint"]["bg"] if weak else p["fill"]}" style="background-color:{self.pal["tint"]["bg"] if weak else p["fill"]};padding:2px 8px 3px;border-radius:{min(4, t["radius"])}px">{a.replace("<p", "<p class=o" if p["live"] and not weak else "<p", 1)}</td></tr></table>'
            b = self.tx(title, t["size"] + (1.5 if style == "big" else .5), w=700, lh=1.5, html_=self._a(title, url) if url else None) + (self._body(text, t["size"] - 1, "sub" if not bold else "ink", mb=6) if text else "")
            bg = f"background-color:{self.pal['tint']['bg']};" if bold and self.on_ == "card" and style != "tag" else ""
            rows += (f"<tr>" + (f'<td{self._cls("l", "u" if bg else "")} valign="top" width="{cw}" style="{top}{bg}padding:{pt}px 14px 14px {10 if bg else 0}px">{a}</td>' if lab else "")
                     + f'<td{self._cls("l", "u" if bg else "")} valign="top" style="{top}{bg}padding:{pt}px {10 if bg else 0}px 14px 0">{b}</td></tr>')
        self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>',
                  "\n".join("- " + " | ".join(x for x in (self._flat(a), self._flat(b)) if x) + (f"\n  {self._flat(c)}" if _has(c) else "") + (f"\n  {self._say(u)}" if _norm(u) else "") for a, b, c, u in items), trim=10)

    def facts(self, items):
        """[(label, value)]: when, where, price, contact."""
        items = [x for x in (_tup(x, 2)[:2] for x in _list(items)) if _has(x[1])]; t = self.t
        if not items: return
        cw = min(150, round(max(em(str(x[0])) for x in items) * 15) + 26)
        lined = self._lined(); bt = lambda i: "" if lined and not i else f'border-top:1px solid {self.p["line"]};'
        rows = "".join(f'<tr><td{self._cls("l")} valign="top" width="{cw}" style="{bt(i)}padding:11px 12px 12px 0">{self.tx(a, 14.5 if t["size"] < 18 else 17, "sub", 700, 1.7, font=SANS)}</td><td{self._cls("l")} valign="top" style="{bt(i)}padding:11px 0 12px">{self.tx(b, lh=1.6)}</td></tr>' for i, (a, b) in enumerate(items))
        self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>', "\n".join(f"{a}: {self._flat(b)}" for a, b in items), trim=10)

    def people(self, items):
        """[(name, role, text, image)]. Everyone has a picture: a grid. Some or none: names lead, pictures sit at the right."""
        items = [_tup(x, 4) for x in _list(items) if any(map(_has, _tup(x, 4)))]
        if not items: return
        t, w = self.t, self.w(); short = max(em(f"{x[1]}{x[2]}") for x in items) <= 16
        every = all(x[3] for x in items) and (len(items) % 2 == 0 or len(items) % 3 == 0 and short); n = 1 if len(items) == 1 or w < 440 and not every else 2 if len(items) % 2 == 0 or not every else 3
        def words(x): return (self.tx(x[0], t["h2"], w=t["hw"], lh=1.4, font=t["head"]) if _has(x[0]) else "") + (self.tx(x[1], 14, "sub", lh=1.5, mb=6) if x[1] else "") + self._body(x[2], t["size"] - 1)
        if every and len(items) > 1:
            cw = (w - 24 * (n - 1)) // n; cells = [self._img(x[3], cw, x[0], "1:1") + '<div style="height:12px;line-height:12px;font-size:0">&nbsp;</div>' + words(x) for x in items]
        elif any(x[3] for x in items):
            n = 1; cells = [self._rule(1, "line", 14) + (self._pair(words(x), self._img(x[3], 88, x[0], "1:1", full=False), 80, "top") if x[3] else words(x)) for x in items]
        else: cells = [self._rule(1, "line", 12) + words(x) for x in items]
        grid = self._grid_fixed(cells, n) if every and len(items) > 1 else self._grid(cells, n, w, 24, 20)
        self._put(grid, "\n".join("- " + ", ".join(filter(None, map(self._flat, x[:2]))) + (f"\n  {self._flat(x[2])}" if x[2] else "") for x in items), trim=20)

    def products(self, items, ratio="1:1"):
        """[(name, price, text, image, url)]. With pictures: cards of picture and price; without: a price list like a menu."""
        items = [_tup(x, 5) for x in _list(items) if any(map(_has, _tup(x, 5)[:4]))]
        if not items: return
        t, w = self.t, self.w(); every = all(x[3] for x in items)
        txt = "\n".join("- " + " | ".join(filter(None, map(self._flat, x[:2]))) + (f"\n  {self._flat(x[2])}" if x[2] else "") + (f"\n  {self._say(x[4])}" if _norm(x[4]) else "") for x in items)
        def words(x, size=t["h2"]):
            u = self._url(x[4], x[0]) if x[4] else ""
            return self.tx(x[0], size, w=t["hw"], lh=1.4, font=t["head"], html_=self._a(x[0], u, style=f"color:{self.p['ink']};text-decoration:none", cls="i") if u else None) + (self.tx(x[1], size, "acc", 700, 1.5) if _has(x[1]) else "") + self._body(x[2], t["size"] - 1, "sub")
        if every:
            h = ""
            if len(items) % 2:
                x = items[0]; iw = round(w * .55); h = self._cols([self._img(x[3], iw, x[0], "4:3", url=x[4]), words(x, t["h2"] + 4)], [iw, w - iw - 26], 26, 24, "middle"); items = items[1:]
            cw = (w - 24) // 2; cells = [self._img(x[3], cw, x[0], ratio, url=x[4]) + '<div style="height:12px;line-height:12px;font-size:0">&nbsp;</div>' + words(x) for x in items]
            h += '<div style="height:26px;line-height:26px;font-size:0">&nbsp;</div>'.join(self._fixed(cells[i:i + 2], 20) for i in range(0, len(cells), 2))
            return self._put(h, txt, trim=0 if cells else 24)
        rows = ""
        for x in items:
            u = self._url(x[4], x[0]) if x[4] else ""; said = self.tx(x[0], t["size"] + 1, w=700, lh=1.5, html_=self._a(x[0], u) if u else None) + self._body(x[2], t["size"] - 1, "sub")
            if x[3]: said = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td width="100" valign="top" style="padding:0 14px 0 0">{self._img(x[3], 86, x[0], ratio, url=x[4], full=False)}</td><td valign="top">{said}</td></tr></table>'
            rows += f'<tr><td{self._cls("l")} valign="top" style="border-top:1px solid {self.p["line"]};padding:12px 12px 13px 0">{said}</td><td{self._cls("l")} valign="top" align="right" style="border-top:1px solid {self.p["line"]};padding:12px 0 13px;white-space:nowrap">{self.tx(x[1], t["size"] + 1, "acc", 700, 1.5, align="right")}</td></tr>'
        self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>', txt, trim=10)

    # ------------------------------------------------------------ blocks: numbers
    def _big(self, value, size, role="ink", align=None, phone=None):
        """Digits large, the unit after them smaller."""
        m = re.match(r"^([^\d]{0,2}[\d][\d.,:/~-]*)(.*)$", str(value).strip(), re.S)
        body = f'{html.escape(m[1])}<span style="font-size:{max(15, round(size * .48))}px;letter-spacing:0">{html.escape(m[2])}</span>' if m and m[2] else html.escape(str(value))
        return self.tx(value, size, role, self.t["hw"] if self.t["head"] == SANS else 700, 1.15, 4, font=self.t["head"], ls="-0.03em", align=align, phone=phone, html_=body)

    def numbers(self, items, style="row", hl=None):
        """[(value, label, note)]. style: row (2-4 across) | list (number left, meaning right) | one (a single huge number)."""
        items = [_tup(x, 3) for x in _list(items) if _has(_tup(x, 1)[0])]
        items = [(self._val(v, "", None) if isinstance(v, (int, float)) and _num(v) is not None else v, l, n) for v, l, n in items]
        if not items: return
        t, w = self.t, self.w(); txt = "\n".join(f"- {self._flat(l)}: {v}" + (f" ({self._flat(n)})" if n else "") if l else f"- {v}" for v, l, n in items)
        width = lambda v, s: sum(em(x) * (s if i == 0 else max(15, s * .48)) for i, x in enumerate(re.match(r"^([^\d]{0,2}[\d.,:/~-]*)(.*)$", str(v).strip(), re.S).groups()))
        def fit(v, s, room): return max(20, int(s * min(1, room / max(1, width(v, s) * 1.06))))
        words = lambda l, n, a=None: self.tx(l, t["size"] - .5, w=700, lh=1.5, align=a) + (self.tx(n, t["small"], "sub", lh=1.55, align=a) if n else "")
        if style == "one":
            v, l, n = items[0]; s = fit(v, 104, 340); self._put(self._big(v, s, "acc", t["align"]) + self.tx(l, t["h2"], w=700, lh=1.5, align=t["align"]) + (self.tx(n, t["small"] + 1, "sub", lh=1.6, align=t["align"]) if n else ""), txt.split("\n")[0]); return self.numbers(items[1:])
        n = len(items) if len(items) <= 4 else 3; cw = (w - 20 * (n - 1)) // n
        if style == "list" or any(width(v, 20) > min(cw, 156) for v, _, _ in items):              # numbers too long to stand in a row
            s = min(fit(v, 38, 140) for v, _, _ in items)
            rows = "".join(f'<tr><td{self._cls("l")} valign="top" width="38%" style="border-top:1px solid {self.p["line"]};padding:12px 14px 12px 0;white-space:nowrap">{self._big(v, s, "acc" if i == hl else "ink")}</td><td{self._cls("l")} valign="middle" style="border-top:1px solid {self.p["line"]};padding:12px 0">{words(l, n)}</td></tr>' for i, (v, l, n) in enumerate(items))
            return self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>', txt, trim=8)
        s = min(fit(v, 40, cw) for v, _, _ in items)
        cells = [self._rule(2, "acc" if i == hl else "ink", 12) + self._big(v, s, "acc" if i == hl else "ink") + words(l, m) for i, (v, l, m) in enumerate(items)]
        self._put(self._fixed(cells, 20) if n <= 2 else "".join(self._cols(cells[i:i + n], [cw] * len(cells[i:i + n]), 20, 18, cls="col" if n == 3 else "col half") for i in range(0, len(cells), n)), txt, trim=18 if n > 2 else 0)

    def _val(self, v, unit, digits): return self.say["none"] if v is None else f"{v:,.{_places(v) if digits is None else digits}f}".replace("-", "−") + unit

    def _data(self, kind, title, items):
        """[(label, number or None, words shown instead of a number)] and the numbers alone."""
        out = []
        for x in _list(items):
            l, v = _tup(x, 2)[:2]; n = _num(v); out.append((_str(l), n, "" if n is not None or not _has(v) else str(v)))
            if n is None and _has(v): self.warnings.append(f"{kind} {self._flat(title)!r}: {v!r} is not a number, shown as text without a bar")
        nums = [n for _, n, _ in out if n is not None]
        if out and not nums: self.warnings.append(f"{kind} {self._flat(title)!r}: no numbers, nothing to draw")
        return out, nums

    def _undrawn(self, title, sub, note, source):
        """A chart without rows: what was written around it still goes out."""
        if _has(note) or _has(source): self._put(self._chart_head(title, sub) + self._chart_foot(note, source), self._join(title, sub, note, source))

    def _chart_head(self, title, sub): return (self.tx(title, self.t["size"] + .5, w=700, lh=1.5) if title else "") + (self.tx(sub, 13.5, "sub", lh=1.5) if sub else "") + '<div style="height:12px;line-height:12px;font-size:0">&nbsp;</div>'
    def _chart_foot(self, note, source): return (self.tx(note, self.t["size"] - .5, lh=1.65) if note else "") + (self.tx(source, 13, "sub", lh=1.9) if source else "")

    def bars(self, title, items, unit="", hl=None, sub="", note="", source="", digits=None):
        """Horizontal bars in plain HTML: nothing to load. [(label, value)]; None = "no figure", never 0; numbers as text ("1,234") are fine; negatives go left of the axis."""
        items, nums = self._data("bars", title, items)
        if not items: return self._undrawn(title, sub, note, source)
        words = [w for _, _, w in items]; items = [(l, v) for l, v, _ in items]
        t, p, w = self.t, self.p, self.w(); hl = hl if isinstance(hl, (list, tuple)) else [hl]
        lo, hi = min(0, 0, *nums), max(0, 0, *nums); span = (hi - lo) or 1; vals = [o or self._val(v, unit, digits) for (_, v), o in zip(items, words)]
        stackd = max(em(l) for l, _ in items) * 15 > w * .3 or max(em(l) for l, _ in items) > 7.4
        vw = min(45, 100 * (max(em(v) for v in vals) * 15.5 + 12) / (340 if stackd else 255)); track = 100 - vw                        # % of the track kept for the value
        rows = ""
        for i, ((l, v), s) in enumerate(zip(items, vals)):
            on = i in hl; c = p["fill"] if on or not any(h is not None for h in hl) else p["soft"]; k = "b" if c == p["fill"] else "m"
            z = -lo / span * track; b = abs(v or 0) / span * track; seg = []
            if lo < 0: seg = [(z - b if v and v < 0 else z, None), (b if v and v < 0 else 0, c)]
            if not v or v > 0: seg += [(b if v else 0, c)]
            used = sum(x for x, _ in seg)
            cells = "".join(f'<td{self._cls(k) if cc else ""} width="{x:.1f}%"{f" bgcolor={chr(34)}{cc}{chr(34)}" if cc else ""} style="width:{x:.1f}%;{f"background-color:{cc};" if cc else ""}height:20px;font-size:0;line-height:20px">&nbsp;</td>' for x, cc in seg if x >= .4)
            axis = f"border-left:1px solid {p['sub']};" if lo < 0 and v is not None and v <= 0 else ""
            cells += f'<td style="{axis}padding:0 0 0 8px;white-space:nowrap">{self.tx(s, 15, "ink" if v is not None else "sub", 700 if on else 400, 1.35, font=SANS)}</td>'
            bar = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>{cells}</tr></table>'; lab = self.tx(l, 15, w=700 if on else 400, lh=1.4, font=SANS)
            rows += f'<tr><td style="padding:0 0 {3 if stackd else 9}px">{lab}</td></tr><tr><td style="padding:0 0 12px">{bar}</td></tr>' if stackd else f'<tr><td width="24%" valign="middle" style="padding:0 10px 9px 0">{lab}</td><td valign="middle" style="padding:0 0 9px">{bar}</td></tr>'
        self._put(self._chart_head(title, sub) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>' + self._chart_foot(note, source),
                  self._join(title, sub) + "\n" + "\n".join(f"- {self._flat(a)}: {b}" for (a, _), b in zip(items, vals)) + "\n" + self._join(note, source))

    def columns(self, title, items, unit="", hl=None, sub="", note="", source="", digits=None, height=130):
        """Upright bars over time in plain HTML, 3 to 12 of them. Same data rules as bars."""
        if not any(_num(_tup(x, 2)[1]) is not None for x in _list(items)): return self.bars(title, items, unit, hl, sub, note, source, digits)
        items, nums = self._data("columns", title, items); words = [w for _, _, w in items]; items = [(l, v) for l, v, _ in items]
        p = self.p; hl = hl if isinstance(hl, (list, tuple)) else [hl]; lo, hi = min(0, *nums), max(0, *nums); span = (hi - lo) or 1; n = len(items); up = dn = xs = ""
        brief = n <= 4 or n <= 7 and em(unit.strip()) <= 1                                       # the unit fits beside each value
        if unit.strip() and not brief and unit.strip() not in sub: sub = ", ".join(x for x in (sub, f"{self.say['unit']}: {unit.strip()}") if x)
        wide = n > 7 and max(em(self._val(v, "", digits)) for v in nums) * 12.5 > 340 / n        # labels would not fit: say the stressed value in the subtitle
        for i, (l, v) in enumerate(items):
            on = i in hl; c = p["fill"] if on or not any(h is not None for h in hl) else p["soft"]; k = "b" if c == p["fill"] else "m"; h = round(abs(v or 0) / span * height)
            show = not wide and (n <= 7 or on or i in (0, n - 1) or v in (hi, lo)); s = self._val(v, unit if brief else "", digits) if v is not None else words[i] or "–"
            val = self.tx(s if show else "", 14 if n <= 7 else 12.5, "ink" if on else "sub", 700 if on else 400, 1.5, align="center", font=SANS) if show else ""
            bar = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td{self._cls(k)} height="{h}" bgcolor="{c}" style="height:{h}px;line-height:{min(h, 4)}px;font-size:0;background-color:{c}">&nbsp;</td></tr></table>' if h else ""
            pad = 3 if n > 7 else 6 if n > 4 else 12
            up += f'<td valign="bottom" align="center" style="padding:0 {pad}px">{val + bar if v is None or v >= 0 else ""}</td>'
            dn += f'<td valign="top" align="center" style="padding:0 {pad}px">{bar + val if v is not None and v < 0 else ""}</td>'
            xs += f'<td valign="top" align="center" style="padding:6px 1px 0">{self.tx(l if n <= 14 or on or not i % math.ceil(n / 10) else "", 13.5 if n <= 7 else 12.5, "ink" if on else "sub", 700 if on else 400, 1.4, align="center", font=SANS)}</td>'
        if wide: sub = " · ".join(x for x in (sub, *(f"{self._flat(items[i][0])} {self._val(items[i][1], unit, digits)}" for i in range(n) if i in hl and items[i][1] is not None)) if x)
        base = f'<tr><td{self._cls("k")} colspan="{n}" height="1" bgcolor="{p["ink"]}" style="height:1px;line-height:1px;font-size:0;background-color:{p["ink"]}">&nbsp;</td></tr>'
        self._put(self._chart_head(title, sub) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="table-layout:fixed"><tr>{up}</tr>{base}{f"<tr>{dn}</tr>" if lo < 0 else ""}<tr>{xs}</tr></table>' + '<div style="height:12px;line-height:12px;font-size:0">&nbsp;</div>' + self._chart_foot(note, source),
                  self._join(title, sub) + "\n" + "\n".join(f"- {self._flat(a)}: {o or self._val(b, unit, digits)}" for (a, b), o in zip(items, words)) + "\n" + self._join(note, source))

    def share(self, title, items, unit="%", hl=0, sub="", note="", source=""):
        """One bar split into parts, with the parts listed under it. [(label, value)]; shown as % of the total when unit is "%"."""
        items, nums = self._data("share", title, items)
        if not items: return self._undrawn(title, sub, note, source)
        if len(nums) < len(items) or min(nums) < 0 or not sum(nums):                    # not parts of a whole: say so instead of drawing 100%
            self.warnings.append(f"share {self._flat(title)!r}: a missing, negative or all-zero part, drawn as bars with the given values")
            return self.bars(title, [(l, w or v) for l, v, w in items], "" if unit == "%" else unit, hl, sub, note, source)
        items = [(l, v) for l, v, _ in items]; total = sum(nums); exact = [v / total * 100 for v in nums]; whole = [math.floor(x) for x in exact]
        for i in sorted(range(len(exact)), key=lambda i: whole[i] - exact[i])[:100 - sum(whole)]: whole[i] += 1      # rounded so that they add up to 100
        p = self.p; shades = [_tone(p["ink"], p["bg"], x) for x in (2.3, 1.85, 1.55, 1.33, 1.18)]; seg = rows = ""; k = 0; lines = []
        for i, (l, v) in enumerate(items):
            c, cl = (p["fill"], "b") if i == hl else (shades[min(k, 4)], f"m{min(k, 4)}"); k += i != hl; pc = exact[i]
            val = (self.say["tiny"] if v and not whole[i] else f"{whole[i]}%") if unit == "%" else self._val(v, unit, None); lines.append(f"- {self._flat(l)}: {val}")
            if v: seg += f'<td{self._cls(cl, self._gap())} width="{pc:.1f}%" bgcolor="{c}" style="width:{pc:.1f}%;height:34px;font-size:0;line-height:34px;background-color:{c};border-right:{2 if i < len(items) - 1 else 0}px solid {p["bg"]}">&nbsp;</td>'
            rows += f'<tr><td width="22" valign="middle" style="padding:7px 0"><table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td{self._cls(cl)} width="12" height="12" bgcolor="{c}" style="width:12px;height:12px;font-size:0;line-height:12px;background-color:{c}">&nbsp;</td></tr></table></td><td style="padding:5px 10px 5px 0">{self.tx(l, 15.5, w=700 if i == hl else 400, lh=1.5)}</td><td align="right" style="padding:5px 0">{self.tx(val, 15.5, w=700, lh=1.5, align="right")}</td></tr>'
        self._put(self._chart_head(title, sub) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="table-layout:fixed"><tr>{seg}</tr></table><div style="height:10px;line-height:10px;font-size:0">&nbsp;</div><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>' + ('<div style="height:10px;line-height:10px;font-size:0">&nbsp;</div>' if note or source else "") + self._chart_foot(note, source),
                  self._join(title, sub) + "\n" + "\n".join(lines) + "\n" + self._join(note, source))

    def table(self, head, rows, hl=None, hl_col=None, title="", note="", total=False):
        """Rows of text or numbers; number columns align right. Keep to 4 columns so it fits a phone. hl/hl_col = the row/column that matters."""
        rows = [list(r) for r in _list(rows)]
        if not rows: return
        p, t = self.p, self.t; n = max(len(r) for r in rows); s = t["size"] - 1.5
        num = [all(re.match(r"^[−\-+▲▼]?[\d.,]+\s?\D{0,5}$|^[-–]?$", str(r[c] if c < len(r) else "")) for r in rows) for c in range(n)]; num[0] = False
        def row(r, i, th=False):
            o = ""
            for c in range(n):
                v = r[c] if c < len(r) else ""; mark = i == hl or (c == hl_col and hl_col is not None); last = total and i == len(rows) - 1
                bg = f"background-color:{self.pal['tint']['bg']};" if mark and self.on_ == "card" else ""; side = 10 if bg or hl is not None or hl_col is not None else 0
                bd = f"border-top:{2 if last else 1}px solid {p['ink'] if last or i == 0 else p['line']};" if not th else ""
                tag = "th" if th else "td"
                o += f'<{tag}{self._cls("l", "u" if bg else "")} valign="{"bottom" if th else "top"}" align="{"right" if num[c] else "left"}" style="{bd}{bg}padding:9px {side if c == n - 1 else 10}px 10px {side if c == 0 else 6}px;font-weight:400{";white-space:nowrap" if em(_str(v)) <= 5.6 and not th else ""}">{self.tx("" if v is None else v, s - (1 if th else 0), "sub" if th else "ink", 700 if th or mark or last or c == 0 else 400, 1.5, align="right" if num[c] else None, font=SANS)}</{tag}>'
            return f"<tr>{o}</tr>"
        self._put((self.tx(title, t["size"] + .5, w=700, mb=8, lh=1.5) if title else "") + f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse">{row(head, -1, True) if head else ""}{"".join(row(r, i) for i, r in enumerate(rows))}</table>' + (self.tx(note, 13, "sub", lh=2) if note else ""),
                  self._join(title) + ("\n" if title else "") + "\n".join("- " + ", ".join((f"{self._flat(h)} {self._flat(v)}" if i and _has(h) else self._flat(v)) for i, (h, v) in enumerate(zip((list(head) if head else []) + [""] * n, r)) if _has(v)) for r in rows) + (f"\n{note}" if note else ""))

    def strip(self, cols, rows, note=""):
        """Months, weekdays or hours as a row of cells: rows = [(label, [0,1,2,…])], 0 empty, 1 light, 2 strong."""
        rows = _list(rows); p = self.p
        if not rows: return
        colour = {1: (p["soft"], "m"), 2: (p["fill"], "b")}; n = len(cols); lw = min(30, max(17, round(max(em(r[0]) for r in rows) * 15 / 3.1) + 2))
        def cell(v): c, k = colour.get(min(v or 0, 2), (None, "")); return f'<td{self._cls(self._gap(), k)}{f" bgcolor={chr(34)}{c}{chr(34)}" if c else ""} style="{f"background-color:{c};" if c else ""}border:2px solid {p["bg"]};height:22px;font-size:0;line-height:22px">&nbsp;</td>'
        h = f'<tr><td width="{lw}%"></td>' + "".join(f'<td align="center" style="padding:0 0 4px">{self.tx(c, 12.5, "sub", lh=1.4, align="center", font=SANS)}</td>' for c in cols) + "</tr>"
        h += "".join(f'<tr><td style="padding:2px 6px 2px 0">{self.tx(l, 15, w=700, lh=1.4, font=SANS)}</td>{"".join(cell(v) for v in vs)}</tr>' for l, vs in rows)
        self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="table-layout:fixed">{h}</table>' + (self.tx(note, 13.5, "sub", lh=2.2) if note else ""),
                  "\n".join(f"- {l}: " + (", ".join(c for c, v in zip(cols, vs) if v == 2) or ", ".join(c for c, v in zip(cols, vs) if v)) for l, vs in rows) + (f"\n{note}" if note else ""))

    def calendar(self, year, month, marks=None, closed=()):
        """A month with the marked days filled. marks = {day: "행사"}; the list of what happens belongs in dates()."""
        p = self.p; marks = marks or {}; days = self.say["days"]; big = self.t["size"] >= 18; s = 18 if big else 16; name = _calendar.month_name[month]
        for d in marks:
            if d not in range(1, _calendar.monthrange(year, month)[1] + 1): self.warnings.append(f"calendar {year}-{month:02d} has no day {d}: {marks[d]}")
        h = "<tr>" + "".join(f'<td align="center" style="padding:0 0 6px">{self.tx(d, 13.5, "sub", 700, 1.4, align="center", font=SANS)}</td>' for d in days) + "</tr>"
        for wk in _calendar.Calendar(6).monthdayscalendar(year, month):
            h += "<tr>"
            for d in wk:
                on = d in marks; c = p["fill"]
                txt = self.tx(d if d else "", s, p["on"] if on else "sub" if d in closed else "ink", 700 if on else 400, 1.3, align="center", font=SANS)
                if on: txt = txt.replace("<p", "<p class=o" if p["live"] else "<p", 1)
                if on and marks[d]: txt += self.tx(marks[d], 14 if big else 12, p["on"], lh=1.25, align="center", font=SANS, ls="-0.04em").replace("<p", "<p class=o" if p["live"] else "<p", 1)
                if d in closed and not on: txt = txt.replace("font-weight", "text-decoration:line-through;font-weight").replace(";text-align", ";text-decoration:line-through;text-align")
                h += f'<td{self._cls(self._gap(), "b" if on else "u" if d else "")} align="center" valign="top" height="54"{f" bgcolor={chr(34)}{c}{chr(34)}" if on else ""} style="height:54px;padding:7px 1px 4px;border:2px solid {p["bg"]}{f";background-color:{c}" if on else f";background-color:{self.pal['tint']['bg']}" if d and self.on_ == "card" else ""}">{txt if d else "&nbsp;"}</td>'
            h += "</tr>"
        self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="table-layout:fixed">{h}</table>', self.say["month"].format(y=year, m=month, name=name) + "\n" + "\n".join("- " + self.say["day"].format(m=month, d=d, name=name) + f": {self._flat(v)}" for d, v in sorted(marks.items()) if v))

    # ------------------------------------------------------------ blocks: asking and closing
    def button(self, label, url, align=None): self._put(self._btn((label, url), align or self.t["align"], 0), self._btxt((label, url)), top=24)

    def ask(self, title, text="", due="", button=None, kicker=""):
        """The one thing the reader has to do or decide."""
        if not any(map(_has, (title, text, due, button))): return
        t = self.t; w = self.w(); al = t["align"]
        self._put(self._kick(kicker, al) + self._title(title, t["h1"], w, 10, align=al) + self._body(text, t["size"], align=al) + (self.tx(due, t["size"] + 1, "acc", 700, 1.6, align=al) if due else "") + self._btn(button, al), self._join(kicker, self._flat(title), text, due, self._btxt(button)), wide=not self._sided())

    def poll(self, question, options, to="", text=""):
        """Works without a survey tool: options are texts (tapping one opens a mail to `to`) or (text, link)."""
        opts = []
        for o in _list(options):
            label, url = _tup(o, 2)[:2]
            if not url and to: url = f"mailto:{to}?subject={_q(self.say['vote'] + ' ' + self._flat(question))}&body={_q(label)}"
            opts.append((label, self._url(url, label)))
        if not (_has(question) or _has(text) or opts): return
        p = self.p; loose = "\n".join(f"- {l}" for l, u in opts if not u)                 # no way to answer yet: words, not a dead button
        rows = "".join(f'<tr><td{self._cls("n")} style="border:1.5px solid {p["ink"]};border-radius:{self.t["radius"]}px;mso-padding-alt:13px 18px"><a{self._cls("i")} href="{html.escape(u, quote=True)}" target="_blank" style="display:block;padding:13px 18px;font-family:{SANS};font-size:16px;line-height:1.4;font-weight:700;color:{p["ink"]};text-decoration:none">{self._fmt(l)}</a></td></tr><tr><td height="8" style="height:8px;font-size:0;line-height:8px">&nbsp;</td></tr>' for l, u in opts if u)
        self._put(self._title(question, self.t["h2"] + 3, self.w(), 8, "h3") + (self._body(text, self.t["size"] - .5, "sub") if text else "") + f'<div style="height:14px;line-height:14px;font-size:0">&nbsp;</div>' + (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>' if rows else "") + self._body(loose),
                  self._join(self._flat(question), text) + "\n" + "\n".join(f"- {self._flat(l)}" + ("" if u.startswith("mailto:") or not u else f": {self._say(u)}") for l, u in opts) + (f"\n{self.say['answer']}: {to}" if to else ""), trim=8)

    def sign(self, name, role="", image=None):
        """Signature of a letter."""
        im = self._img(image, 150, name, radius=0, full=False) if image else ""
        self._put((self.tx(role, 14.5, "sub", lh=1.7) if role else "") + (im or (self.tx(name, self.t["h2"] + 4, w=700, lh=1.5, font=self.t["head"]) if _has(name) else "")), self._join(role, name), top=26)

    def sources(self, items, title=""):
        """Only sources the user gave you or you opened yourself. [(text, url)] or texts; numbered from 1."""
        items = [(a if _has(a) else u, self._url(u, a or "source") if _has(u) else "") for a, u in (_tup(x, 2)[:2] for x in _list(items)) if _has(a) or _has(u)]
        if not items: return
        self.cited = [u for _, u in items]
        rows = "".join(f'<tr><td valign="top" width="26" style="padding:0">{self.tx(i, 13.5, "sub", 700, 1.6, font=SANS)}</td><td style="padding:0 0 6px">{self.tx(a, 13.5, "sub", lh=1.6, font=SANS, html_=self._a(a, u) if u else None)}</td></tr>' for i, (a, u) in enumerate(items, 1))
        self.section(title or self.say["source"]); self._put(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{rows}</table>', "\n".join(f"{i}. {self._plain(a)}" + (f"\n   {self._say(u)}" if u else "") for i, (a, u) in enumerate(items, 1)))

    def footer(self, org="", lines=(), links=(), unsubscribe="", why=""):
        """lines: address, phone, reply address. links: [(label, url)]. unsubscribe: link or mailto:, for mail that leaves the company."""
        self._leave(); old, self.on_ = self.on_, "page"; side, self.sidehead = self.sidehead, None
        sm = max(13, self.t["small"] - .5); al = "center" if self.t["align"] == "center" or self.t["mast"] == "mark" else None
        links = [(a, self._url(b, a)) for a, b in (_tup(x, 2)[:2] for x in _list(links))]
        if unsubscribe: out = self.say["unsubscribe"]; links.append((out, self._url(unsubscribe if ":" in unsubscribe or "@" not in unsubscribe else "mailto:" + unsubscribe + "?subject=" + _q(out), out)))
        links = [x for x in links if x[1]]
        h = (self.tx(org, sm + 1.5, w=700, lh=1.6, mb=4, align=al) if org else "") + "".join(self.tx(x, sm, "sub", lh=1.7, align=al) for x in _list(lines) if _has(x)) + (self.tx(why, sm, "sub", lh=1.7, align=al) if why else "")
        if links: h += self.tx("", sm, "sub", lh=2.4, align=al, html_=" &nbsp; ".join(self._a(a, b, style=f"color:{self.p['sub']};text-decoration:underline", cls="s") for a, b in links))
        self._put(h, self._join(org, *_list(lines), why, *(f"{a}: {self._say(b)}" for a, b in links)), wide=True, top=26); self.on_ = old; self.sidehead = side

    def raw(self, html_text, text, bleed=False):
        """Your own table for an idea the blocks do not cover. Inline styles, tables, colours from m.p["acc"] and friends."""
        self._put(html_text, text, bleed=bleed)

    # ------------------------------------------------------------ output
    def _css(self):
        d = self.dark; shades = [_tone(d["ink"], d["tint"], x) for x in (2.3, 1.85, 1.55, 1.33, 1.18)]
        rules = dict(g=("b", d["page"]), c=("b", d["card"]), u=("b", d["tint"]), i=("c", d["ink"]), s=("c", d["sub"]), a=("c", d["acc"]), l=("l", d["line"]), k=("b", d["ink"]), m=("b", d["soft"]),
                     b=("b", d["acc"]), o=("c", d["on"]), o2=("c", d["card"]), n=("l", d["ink"]), e=("l", d["card"]), e2=("l", d["tint"]), **{f"m{i}": ("b", x) for i, x in enumerate(shades)})
        prop = {"b": "background-color:%s!important", "c": "color:%s!important", "l": "border-color:%s!important"}
        dark = "".join(f".{k}{{{prop[t] % v}}}" for k, (t, v) in rules.items()) + f"td.l[height]{{background-color:{d['line']}!important}}"
        ogs = "".join(f"[data-ogs{'c' if t == 'c' else 'b'}] .{k}{{{prop[t] % v}}}" for k, (t, v) in rules.items() if t != "l")
        phone = "".join(f".p{s}{{font-size:{s}px!important}}" for s in sorted(self.phone))
        return ("<style>body{margin:0;padding:0;-webkit-text-size-adjust:100%}table{border-spacing:0}a{text-decoration-thickness:1px;text-underline-offset:3px}\n"
                "@media only screen and (max-width:640px){.px{padding-left:22px!important;padding-right:22px!important}.pg{padding-top:0!important}.col{display:block!important;max-width:100%!important}.half{display:inline-block!important;width:50%!important}"
                ".cg{padding-right:0!important}.half .cg{padding-right:12px!important}.hb{display:none!important}.sg{height:14px!important}" + phone + "}</style>\n"
                f"<style>:root{{color-scheme:light dark;supported-color-schemes:light dark}}@media (prefers-color-scheme:dark){{{dark}}}</style>\n<style>{ogs}</style>")

    def html(self, images="images/"):
        t = self.t; g = self.pal["page"]["bg"]; code = {"card": "c", "tint": "u", "page": "g"}; rows = ""; base = self.image_base + "/" if self.image_base and images == "images/" else images
        for i, r in enumerate(self.rows):
            p = self.pal[r["on"]]; end = i == len(self.rows) - 1 or self.rows[i + 1]["on"] != r["on"]; c = code.get(r["on"], "")
            bottom = r["end"] or (0 if r["bleed"] or not end else max(10, t["gap"] - r["trim"]))
            side = 0 if r["bleed"] else t["pad"]; cls = " ".join(x for x in ("" if r["bleed"] else "px", c) if x)
            rows += f'<tr><td{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} bgcolor="{p["bg"]}" style="background-color:{p["bg"]};padding:{r["top"]}px {side}px {bottom}px;word-break:keep-all;overflow-wrap:anywhere;text-align:left">{r["html"]}</td></tr>\n'
        pre = f'<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;line-height:1px;color:{g}">{html.escape(self.preheader)}{"&#847;&zwnj;&nbsp;&#8199;" * 40}</div>' if self.preheader else ""
        def cite(m):
            n = int(m[1]); u = self.cited[n - 1] if 0 < n <= len(self.cited) else ""
            if not 0 < n <= len(self.cited): self.warnings.append(f"[{n}] in the text has no source number {n} in sources()")
            return m[0].replace(f"\x01{m[1]}\x02", html.escape(u, quote=True)) if u else m[2]
        rows = re.sub(r'<a\b[^>]*href="\x01(\d+)\x02"[^>]*>(.*?)</a>', cite, rows)
        gap = 0 if g == self.pal["card"]["bg"] else 28; outlook = '"Malgun Gothic"' if self.lang == "ko" else "Arial"
        doc = (f'<!doctype html>\n<html lang="{self.lang}" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
               '<meta name="x-apple-disable-message-reformatting">\n<meta name="format-detection" content="telephone=no,date=no,address=no,email=no,url=no">\n<meta name="color-scheme" content="light dark">\n<meta name="supported-color-schemes" content="light dark">\n'
               f'<title>{html.escape(self.subject)}</title>\n<!--[if mso]><xml><o:OfficeDocumentSettings><o:AllowPNG/><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings></xml>\n<style>table{{border-collapse:collapse}}td,th,p,h1,h2,h3,a,span{{font-family:{outlook},sans-serif !important;mso-line-height-rule:exactly}}</style><![endif]-->\n'
               f'{self._css()}\n</head>\n<body class="g" style="margin:0;padding:0;background-color:{g}">\n{pre}\n'
               f'<table role="presentation" class="g" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{g}" style="background-color:{g}"><tr><td class="pg" align="center" style="padding:{gap}px 0">\n'
               f'<!--[if mso]><table role="presentation" width="{self.W}" align="center" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->\n<table role="presentation" width="100%" align="center" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:{self.W}px;margin:0 auto">\n'
               f'{rows}</table>\n<!--[if mso]></td></tr></table><![endif]-->\n</td></tr></table>\n</body>\n</html>\n')
        if self.lang != "ko":
            for k, v in LATIN.items(): doc = doc.replace(k, v)
        return doc.replace('src="images/', f'src="{html.escape(base, quote=True)}')

    def plain(self): return re.sub(r"\n{3,}", "\n\n", "\n\n".join(x.strip() for x in self.texts if x.strip())) + "\n"

    def save(self, out=None, preview=True):
        """Write everything to out/<name>/ (or the folder given here or with --out) and print a short report. Warnings never stop the build."""
        self._leave(); own = Path(f"out/{self.name}"); arg = sys.argv[sys.argv.index("--out") + 1:][:1] if "--out" in sys.argv else []
        out = Path(out or (arg[0] if arg else own)); out.mkdir(parents=True, exist_ok=True)
        if out == own:                                               # only here is everything ours to clear away; elsewhere files are added or replaced
            for d in ("images", "preview"): shutil.rmtree(out / d, ignore_errors=True)
        files = [f for f, _ in self.images.values()]
        if files:
            (out / "images").mkdir(exist_ok=True)
            for f in files: shutil.copyfile(f, out / "images" / f.name)
        doc = self.html(); (out / "newsletter.html").write_text(doc, encoding="utf-8"); (out / "newsletter.txt").write_text(self.plain(), encoding="utf-8")
        msg = EmailMessage(); msg["Subject"] = self.subject; msg["X-Unsent"] = "1"; msg.set_content(self.plain(), cte="base64"); msg.add_alternative(self.html("cid:"), subtype="html", cte="base64")
        for f in files: msg.get_payload()[1].add_related(f.read_bytes(), "image", {"jpg": "jpeg"}.get(f.suffix[1:], f.suffix[1:]), cid=f"<{f.name}>", filename=f.name, disposition="inline")
        (out / "newsletter.eml").write_bytes(msg.as_bytes())
        size, weight = len(doc.encode()) / 1024, sum(f.stat().st_size for f in files) / 1024
        if size > 100: self.warnings.append(f"HTML is {size:.0f} KB; Gmail hides everything after 102 KB behind a link. Shorten or link out")
        if weight > 1500: self.warnings.append(f"pictures weigh {weight:.0f} KB together; phones load slowly over about 1 MB")
        if len(self.subject) > 45: self.warnings.append(f"subject has {len(self.subject)} characters; phones show about 25 to 30")
        if files and not self.image_base: self.warnings.append("pictures are local files: resend-email and the .eml carry them inside the mail, so keep images/ next to newsletter.html; for any other mail service upload images/ and set image_base")
        if preview: self._preview(out)
        shutil.rmtree(self.tmp, ignore_errors=True)
        print(f"{out}/newsletter.html ({size:.0f} KB), .txt, .eml" + (f", {len(files)} images ({weight:.0f} KB)" if files else ", no images") + (f", preview/ desktop phone dark noimage all" if preview and (out / "preview").is_dir() else ""))
        for x in dict.fromkeys(self.todo): print("  to fill:", x)
        for x in dict.fromkeys(self.warnings): print("  note:", x)

    def _preview(self, out):
        """desktop, phone, dark (phone) and noimage (phone, pictures and <style> gone: the plainest client) as PNG, and all of them side by side."""
        doc = self.html("../images/").replace(self.image_base + "/", "../images/") if self.image_base else self.html("../images/")
        pv = out / "preview"; pv.mkdir(exist_ok=True)
        cases = {"desktop": (760, doc), "phone": (390, doc), "dark": (390, doc.replace("(prefers-color-scheme:dark)", "all")), "noimage": (390, re.sub(r"<style>.*?</style>", "", re.sub(r'src="[^"]*"', 'src="x:"', doc), flags=re.S))}
        for k, (_, d) in cases.items(): (pv / f"{k}.html").write_text(d, encoding="utf-8")
        frames = "".join(f'<iframe src="{k}.html" style="border:0;width:{w}px;height:15000px;position:absolute;top:0;left:{x}px" scrolling="no"></iframe>' for (k, (w, _)), x in zip(cases.items(), (0, 780, 1190, 1600)))
        (pv / "all.html").write_text(f'<body style="margin:0;background:#8b8f94">{frames}</body>')
        if _chrome(pv / "all.html", pv / "all.png", 1990, 15000) and shutil.which("convert"):
            for (k, (w, _)), x in zip(cases.items(), (0, 780, 1190, 1600)):
                f = str(pv / f"{k}.png"); subprocess.run(["convert", str(pv / "all.png"), "-crop", f"{w}x15000+{x}+0", "+repage", f])
                box = re.match(r"\d+x(\d+)\+\d+\+(\d+)", subprocess.run(["convert", f, "-format", "%@", "info:"], capture_output=True, text=True).stdout)
                if box and int(box[1]) + int(box[2]) >= 14990: self.warnings.append(f"preview {k}.png stops at 15,000 px; the mail itself is complete, but that long few will read it")
                if box: subprocess.run(["convert", f, "-crop", f"{w}x{int(box[1]) + int(box[2]) + 24}+0+0", "+repage", f])
            subprocess.run(["convert", *(str(pv / f"{k}.png") for k in cases), "-bordercolor", "#8b8f94", "-border", "10", "-background", "#8b8f94", "-gravity", "north", "+append", str(pv / "all.png")])
        else: self.warnings.append("no preview: chromium or ImageMagick is missing")
        for k in (*cases, "all"): (pv / f"{k}.html").unlink(missing_ok=True)


def _chrome(page, png, w, h, scale=1, clear=False):
    exe = next((x for x in map(shutil.which, ("chromium", "chromium-browser", "google-chrome", "chrome")) if x), None)
    if not exe: return False
    with tempfile.TemporaryDirectory(prefix="chrome-", ignore_cleanup_errors=True) as prof:        # own profile: parallel runs do not block each other
        subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}", "--allow-file-access-from-files", f"--force-device-scale-factor={scale}", f"--window-size={w},{h}",
                        *(["--default-background-color=00000000"] if clear else []), f"--screenshot={Path(png).resolve()}", Path(page).resolve().as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    return Path(png).is_file()
