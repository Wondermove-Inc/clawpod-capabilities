#!/usr/bin/env python3
"""Advisory layout and Korean-typography check for a Frontend Slides deck (never a gate).

    python3 scripts/check-deck.py deck.html

Renders the deck once in headless Chromium in its print state (the deck's @media print rules, no animation; what
the PDF shows) and reports:
  ISSUE OVERFLOW        text or media outside the 1920x1080 slide, or text cut off by a clipping ancestor or the slide edge
  ISSUE HIDDEN_TEXT     text invisible in print (a keyframe animation left the base style hidden, or the print
                        rules of viewport-base.css are missing so other slides stay hidden)
  ISSUE BLURRED_TEXT    text that prints under a blur() filter
  ISSUE LANG            Hangul on the page but <html lang> is not "ko"
  ISSUE KEEP_ALL        Hangul text without word-break: keep-all (breaks inside words)
  ISSUE MONO_HANGUL     Hangul set in a monospace font
  ISSUE HANGUL_FALLBACK the element's first font has no Hangul, so Hangul and Latin/digits render in two fonts
  WARN  FONT_MISSING    the first declared font did not load (offline CDN, typo, CSP), so a fallback renders
Decorative elements marked aria-hidden="true" are exempt from OVERFLOW, HIDDEN_TEXT and BLURRED_TEXT.
Always exits 0: findings are advice, and "NOT CHECKED" just means the check could not run. Export and deliver either way.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CAPTURE_JS = r"""
(() => {
  const H = /[가-힣ㄱ-ㆎ]/;
  const slides = [...document.querySelectorAll('.slide')];
  const ctx = document.createElement('canvas').getContext('2d');
  const w = (font, t) => { ctx.font = font; return ctx.measureText(t).width; };
  const inRange = (range, cp) => range.split(',').some(tok => {
    tok = tok.trim().replace(/^U\+/i, ''); let [lo, hi] = tok.includes('-') ? tok.split('-') : [tok.replace(/\?/g, '0'), tok.replace(/\?/g, 'F')];
    return cp >= parseInt(lo, 16) && cp <= parseInt(hi || lo, 16); });
  const KOREAN_NAME = /KR|CJK|Korean|Pretendard|Nanum|Malgun|Gothic|Myeongjo|Batang|Dotum|Gulim|Apple SD|Spoqa|SUIT|Gowun|IBM Plex Sans KR/i;
  const covers = (fam, t) => {   // does the element's first font itself draw this Hangul?
    if (/^(sans-serif|serif|system-ui|ui-sans-serif|ui-serif|cursive|fantasy)$/.test(fam)) return true;
    const faces = [...document.fonts].filter(f => f.family.replace(/["']/g, '') === fam);
    const ranged = faces.filter(f => f.unicodeRange && !/^U\+0+-10FFFF$/i.test(f.unicodeRange.trim()));
    if (ranged.length) return ranged.some(f => inRange(f.unicodeRange, t.codePointAt(0)));
    if (Math.abs(w(`100px "${fam}"`, t) - w(`100px "__no_such_font__"`, t)) >= 0.5) return true;
    return KOREAN_NAME.test(fam);   // same width as the fallback: either it is the fallback font or it has no Hangul
  };
  const missing = fam => {   // the first font is not available at all: both generic fallbacks show through unchanged
    if (/^(sans-serif|serif|monospace|system-ui|ui-sans-serif|ui-serif|ui-monospace|cursive|fantasy)$/.test(fam)) return false;
    const t = 'Hamburgefonstiv 0123456789', m = w('100px monospace', t), s = w('100px serif', t);
    return Math.abs(m - s) >= 0.5 && Math.abs(w(`100px "${fam}", monospace`, t) - m) < 0.5 && Math.abs(w(`100px "${fam}", serif`, t) - s) < 0.5;
  };
  // Measure the print state the PDF shows: apply the deck's own @media print rules on screen.
  const printCss = [];
  for (const sheet of document.styleSheets) { let rules; try { rules = sheet.cssRules; } catch (e) { continue; }
    for (const r of rules) if (r instanceof CSSMediaRule && /\bprint\b/.test(r.media.mediaText)) for (const x of r.cssRules) printCss.push(x.cssText); }
  const printStyle = document.createElement('style'); printStyle.textContent = printCss.join('\n'); document.head.appendChild(printStyle);
  const out = { lang: document.documentElement.lang || '', slides: [] };
  const own = el => [...el.childNodes].filter(c => c.nodeType === 3).map(c => c.textContent).join('').replace(/\s+/g, ' ').trim();
  slides.forEach((slide, i) => {
    // No class toggling: in print only the slide that was current has .active/.visible, so the print rules must reveal the rest.
    const base = slide.getBoundingClientRect(); const k = base.width / 1920 || 1;
    const items = [];
    for (const el of slide.querySelectorAll('*')) {
      const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1 || cs.display === 'none') continue;
      const text = own(el); const media = el.matches('img,svg,canvas,video');
      if (!text && !media) continue;
      const fam = cs.fontFamily.split(',')[0].replace(/["']/g, '').trim();
      let cut = 0, alpha = 1, blur = false;   // text cut by any clipping ancestor up to and including the slide; opacity and blur it prints with
      if (cs.visibility === 'hidden') alpha = 0;
      for (let p = el; p && p !== slide.parentElement; p = p.parentElement) { const pc = getComputedStyle(p); alpha *= parseFloat(pc.opacity); blur = blur || /blur\((?!0(px)?\))/.test(pc.filter); }
      if (text) { const rg = document.createRange(); rg.selectNodeContents(el); const q = rg.getBoundingClientRect(); const fy = 0.3 * parseFloat(cs.fontSize) * k;
        for (let p = el; p && p !== slide.parentElement; p = p.parentElement) { const pc = getComputedStyle(p); if (pc.overflowX === 'visible' && pc.overflowY === 'visible') continue;
          const ar = p.getBoundingClientRect(); cut = Math.max(cut, ar.left - q.left, q.right - ar.right, ar.top - q.top - fy, q.bottom - ar.bottom - fy); } }
      const hangul = (text.match(new RegExp(H.source, 'g')) || []).slice(0, 12).join('');
      items.push({ tag: el.tagName.toLowerCase(), text: text.slice(0, 60), media,
        box: [(r.left - base.left) / k, (r.top - base.top) / k, r.width / k, r.height / k].map(v => Math.round(v)),
        px: parseFloat(cs.fontSize), fam, generic: cs.fontFamily,
        clip: cs.overflowX !== 'visible' || cs.overflowY !== 'visible',
        scroll: [el.scrollWidth - el.clientWidth, el.scrollHeight - el.clientHeight],
        cut: Math.round(cut / k), alpha, blur, missing: text ? missing(fam) : false,
        // Only positioned decoration strictly inside a slide is exempt; aria-hidden on a slide or content wrapper must not switch the check off.
        decor: (() => { const d = el.closest('[aria-hidden="true"]'); return !!d && d !== slide && slide.contains(d) && /absolute|fixed/.test(getComputedStyle(d).position); })(),
        note: !!el.closest('small,figcaption,footer,.source,.note,.label,.eyebrow,.kicker'),
        hangul: !!hangul, keepAll: cs.wordBreak === 'keep-all',
        covers: hangul ? covers(fam, hangul) : covers(fam, '가나다라마'),
        latinish: /[0-9A-Za-z]/.test(text) });
    }
    out.slides.push({ index: i + 1, items });
  });
  const holder = document.createElement('script'); holder.type = 'application/json'; holder.id = '__deck_check__';
  holder.textContent = JSON.stringify(out); document.documentElement.appendChild(holder);
})();
"""
# Animations and transitions off, as in print; the deck's own @media print rules are applied in the page (CAPTURE_JS).
FREEZE = "<style>.slide,.slide *,.slide *::before,.slide *::after{animation:none!important;transition:none!important}</style>"


def capture(deck: Path, chrome: str) -> dict:
    src = deck.read_text(encoding="utf-8", errors="replace")
    tag = FREEZE + "<script>window.addEventListener('load',()=>document.fonts.ready.then(()=>setTimeout(()=>{" + CAPTURE_JS + "},300)));</script>"
    src = src.replace("</body>", tag + "</body>", 1) if "</body>" in src else src + tag
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=deck.parent, delete=False, encoding="utf-8") as f:
        f.write(src)   # same folder so relative assets and fonts resolve
    try:
        argv = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1920,1080",
                "--virtual-time-budget=10000", "--run-all-compositor-stages-before-draw", "--dump-dom", Path(f.name).as_uri()]
        dom = subprocess.run(argv, capture_output=True, text=True, timeout=120, errors="replace").stdout
    finally:
        os.unlink(f.name)
    m = re.search(r'<script type="application/json" id="__deck_check__">(.*?)</script>', dom, re.S)
    if not m:
        raise RuntimeError("capture script did not run (deck blocks scripts, or fonts/load took longer than the time budget)")
    return json.loads(html.unescape(m.group(1)))


def judge(data: dict) -> list[tuple[str, int, str, str]]:
    found: list[tuple[str, int, str, str]] = []
    korean = any(i["hangul"] for s in data["slides"] for i in s["items"])
    if korean and not data["lang"].lower().startswith("ko"):
        found.append(("ISSUE", 0, "LANG", f'<html lang="{data["lang"]}"> on a Korean deck; use lang="ko"'))
    missing_fonts: set[str] = set()
    for s in data["slides"]:
        n = s["index"]
        for i in s["items"]:
            name = f'<{i["tag"]}> "{i["text"][:30]}"' if i["text"] else f'<{i["tag"]}>'
            x, y, w, h = i["box"]
            decor = i.get("decor", False)   # aria-hidden ornaments may bleed off the slide, fade or blur
            outside = not decor and (x < -2 or y < -2 or x + w > 1922 or y + h > 1082)
            own_clip = i["clip"] and (i["scroll"][0] > 1 or i["scroll"][1] > 1)
            if outside:
                found.append(("ISSUE", n, "OVERFLOW", f"{name} extends outside the slide ({x},{y},{w}x{h})"))
            if own_clip:
                found.append(("ISSUE", n, "OVERFLOW", f"{name} is cut off by its box ({i['scroll'][0]}px x {i['scroll'][1]}px hidden)"))
            if i.get("cut", 0) > 2 and not (outside or own_clip or decor):
                found.append(("ISSUE", n, "OVERFLOW", f"{name} is cut off by a clipping box or the slide edge ({i['cut']}px hidden)"))
            if i["text"] and not decor and i.get("alpha", 1) < 0.05:
                found.append(("ISSUE", n, "HIDDEN_TEXT", f"{name} is invisible in print (opacity {i['alpha']:.2g} or visibility hidden): start animations from hidden, keep the base style visible, include viewport-base.css print rules"))
            if i["text"] and not decor and i.get("blur"):
                found.append(("ISSUE", n, "BLURRED_TEXT", f"{name} prints blurred (a filter: blur() reveal without filter: none in @media print)"))
            if i.get("missing") and i["fam"] not in missing_fonts:
                missing_fonts.add(i["fam"])
                found.append(("WARN", n, "FONT_MISSING", f"first font '{i['fam']}' did not load (offline, typo, or blocked); text uses a fallback"))
            if not i["media"] and i["hangul"]:
                if not i["keepAll"]:
                    found.append(("ISSUE", n, "KEEP_ALL", f"{name} lacks word-break: keep-all"))
                if re.search(r"mono|code|courier|consol", i["fam"], re.I) or i["fam"] == "monospace":
                    found.append(("ISSUE", n, "MONO_HANGUL", f"{name} sets Hangul in monospace '{i['fam']}'"))
                elif not i["covers"]:
                    found.append(("ISSUE", n, "HANGUL_FALLBACK", f"{name}: first font '{i['fam']}' has no Hangul, so Hangul and digits/Latin render in two fonts"))
    return found


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("deck")
    p.add_argument("--chromium")
    a = p.parse_args(argv)
    deck = Path(a.deck).resolve()
    chrome = a.chromium or next((shutil.which(c) for c in ("chromium", "chromium-browser", "google-chrome") if shutil.which(c)), None)
    if not deck.is_file() or not chrome:
        print(f"NOT CHECKED: {'deck not found' if not deck.is_file() else 'Chromium not found'}"); return 0
    try:
        data = capture(deck, chrome)
    except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        print(f"NOT CHECKED: {e}"); return 0
    if not data["slides"]:
        print("NOT CHECKED: no .slide elements"); return 0
    found = judge(data)
    shown: dict[str, int] = {}
    for level, n, code, msg in found:
        shown[code] = shown.get(code, 0) + 1
        if shown[code] <= 12:   # the same fix usually clears the rest; the count says how many
            print(f"{level} {'deck' if n == 0 else f'slide {n}'} {code}: {msg}")
    for code, count in shown.items():
        if count > 12:
            print(f"... {code}: {count - 12} more")
    issues = sum(1 for f in found if f[0] == "ISSUE")
    print(f"{len(data['slides'])} slides: {issues} ISSUE, {len(found) - issues} WARN (advisory; export and deliver either way)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
