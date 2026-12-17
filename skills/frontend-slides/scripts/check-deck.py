#!/usr/bin/env python3
"""Layout and Korean-typography gate for a Frontend Slides deck.

    python3 scripts/check-deck.py deck.html [--body-px 24] [--label-px 18] [--max-sizes 6]

Renders the deck once in headless Chromium with every slide in its final (revealed) state and checks:
  FAIL  OVERFLOW        text or media outside the 1920x1080 slide, or cut off by a clipping box
  FAIL  BODY_TOO_SMALL  running text (20+ characters) under --body-px; labels, and sources or footnotes in
                        <small>, <figcaption>, <footer>, .source or .note, under --label-px
  FAIL  LANG            Hangul on the page but <html lang> is not "ko"
  FAIL  KEEP_ALL        Hangul text without word-break: keep-all (breaks inside words)
  FAIL  MONO_HANGUL     Hangul set in a monospace font
  FAIL  HANGUL_FALLBACK the element's first font has no Hangul, so Hangul and Latin/digits render in two fonts
  WARN  LATIN_FONT      a Korean deck sets numbers or Latin in a font without Hangul (use the Korean family)
  WARN  SIZE_SPRAWL     more than --max-sizes distinct font sizes in the deck
  WARN  BOTTOM_EMPTY    content ends above 62% of the slide height: move it to the optical centre or fill the space
Exit 0 = no FAIL, 1 = FAIL found, 2 = could not check (no Chromium, no slides, capture did not run).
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
  const out = { lang: document.documentElement.lang || '', slides: [] };
  const own = el => [...el.childNodes].filter(c => c.nodeType === 3).map(c => c.textContent).join('').replace(/\s+/g, ' ').trim();
  slides.forEach((slide, i) => {
    slides.forEach(s => s.classList.remove('active', 'visible'));
    slide.classList.add('active', 'visible');
    const base = slide.getBoundingClientRect(); const k = base.width / 1920 || 1;
    const items = [];
    for (const el of slide.querySelectorAll('*')) {
      const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1 || cs.visibility === 'hidden' || cs.display === 'none') continue;
      const text = own(el); const media = el.matches('img,svg,canvas,video');
      if (!text && !media) continue;
      const fam = cs.fontFamily.split(',')[0].replace(/["']/g, '').trim();
      const hangul = (text.match(new RegExp(H.source, 'g')) || []).slice(0, 12).join('');
      items.push({ tag: el.tagName.toLowerCase(), text: text.slice(0, 60), media,
        box: [(r.left - base.left) / k, (r.top - base.top) / k, r.width / k, r.height / k].map(v => Math.round(v)),
        px: parseFloat(cs.fontSize), fam, generic: cs.fontFamily,
        clip: cs.overflowX !== 'visible' || cs.overflowY !== 'visible',
        scroll: [el.scrollWidth - el.clientWidth, el.scrollHeight - el.clientHeight],
        note: !!el.closest('small,figcaption,footer,.source,.note'),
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
FREEZE = "<style>*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}.reveal{opacity:1!important;transform:none!important}</style>"


def capture(deck: Path, chrome: str) -> dict:
    src = deck.read_text(encoding="utf-8", errors="replace")
    tag = FREEZE + "<script>window.addEventListener('load',()=>document.fonts.ready.then(()=>setTimeout(()=>{" + CAPTURE_JS + "},300)));</script>"
    src = src.replace("</body>", tag + "</body>", 1) if "</body>" in src else src + tag
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=deck.parent, delete=False, encoding="utf-8") as f:
        f.write(src)   # same folder so relative assets and fonts resolve
    try:
        argv = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1920,1080",
                "--virtual-time-budget=10000", "--run-all-compositor-stages-before-draw", "--dump-dom", Path(f.name).as_uri()]
        if os.geteuid() == 0:
            argv.insert(1, "--no-sandbox")
        dom = subprocess.run(argv, capture_output=True, text=True, timeout=120, errors="replace").stdout
    finally:
        os.unlink(f.name)
    m = re.search(r'<script type="application/json" id="__deck_check__">(.*?)</script>', dom, re.S)
    if not m:
        raise RuntimeError("capture script did not run (deck blocks scripts, or fonts/load took longer than the time budget)")
    return json.loads(html.unescape(m.group(1)))


def judge(data: dict, body_px: float, label_px: float, max_sizes: int) -> list[tuple[str, int, str, str]]:
    found: list[tuple[str, int, str, str]] = []
    korean = any(i["hangul"] for s in data["slides"] for i in s["items"])
    if korean and not data["lang"].lower().startswith("ko"):
        found.append(("FAIL", 0, "LANG", f'<html lang="{data["lang"]}"> on a Korean deck; use lang="ko"'))
    sizes = set()
    for s in data["slides"]:
        n = s["index"]; content = []
        for i in s["items"]:
            name = f'<{i["tag"]}> "{i["text"][:30]}"' if i["text"] else f'<{i["tag"]}>'
            x, y, w, h = i["box"]
            if x < -2 or y < -2 or x + w > 1922 or y + h > 1082:
                found.append(("FAIL", n, "OVERFLOW", f"{name} extends outside the slide ({x},{y},{w}x{h})"))
            if i["clip"] and (i["scroll"][0] > 1 or i["scroll"][1] > 1):
                found.append(("FAIL", n, "OVERFLOW", f"{name} is cut off by its box ({i['scroll'][0]}px x {i['scroll'][1]}px hidden)"))
            if i["media"]:
                content.append(i); continue
            sizes.add(round(i["px"]))
            floor = body_px if len(i["text"]) >= 20 and not i["note"] else label_px
            if i["px"] < floor - 0.1:
                found.append(("FAIL", n, "BODY_TOO_SMALL", f'{name} is {i["px"]:g}px (floor {floor:g}px)'))
            if i["hangul"]:
                if not i["keepAll"]:
                    found.append(("FAIL", n, "KEEP_ALL", f"{name} lacks word-break: keep-all"))
                if re.search(r"mono|code|courier|consol", i["fam"], re.I) or i["fam"] == "monospace":
                    found.append(("FAIL", n, "MONO_HANGUL", f"{name} sets Hangul in monospace '{i['fam']}'"))
                elif not i["covers"]:
                    found.append(("FAIL", n, "HANGUL_FALLBACK", f"{name}: first font '{i['fam']}' has no Hangul, so Hangul and digits/Latin render in two fonts"))
            elif korean and i["latinish"] and not i["covers"] and not re.search(r"mono|code", i["fam"], re.I):
                found.append(("WARN", n, "LATIN_FONT", f"{name} uses '{i['fam']}' (no Hangul); set numbers in the deck's Korean family"))
            content.append(i)
        body = [i for i in content if not (i["box"][1] + i["box"][3] <= 140 or i["box"][1] >= 940)]   # ignore header/footer chrome
        if body:
            top = min(i["box"][1] for i in body); bottom = max(i["box"][1] + i["box"][3] for i in body)
            if bottom < 0.62 * 1080 and top < 0.4 * 1080:
                found.append(("WARN", n, "BOTTOM_EMPTY", f"content spans y={top}..{bottom}; the lower {round(100 - bottom / 10.8)}% of the slide is empty"))
    if len(sizes) > max_sizes:
        found.append(("WARN", 0, "SIZE_SPRAWL", f"{len(sizes)} font sizes ({', '.join(str(v) for v in sorted(sizes))}); keep {max_sizes} or fewer"))
    return found


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("deck")
    p.add_argument("--body-px", type=float, default=24)
    p.add_argument("--label-px", type=float, default=18)
    p.add_argument("--max-sizes", type=int, default=6)
    p.add_argument("--chromium")
    a = p.parse_args(argv)
    deck = Path(a.deck).resolve()
    chrome = a.chromium or next((shutil.which(c) for c in ("chromium", "chromium-browser", "google-chrome") if shutil.which(c)), None)
    if not deck.is_file() or not chrome:
        print(f"NOT CHECKED: {'deck not found' if not deck.is_file() else 'Chromium not found'}"); return 2
    try:
        data = capture(deck, chrome)
    except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        print(f"NOT CHECKED: {e}"); return 2
    if not data["slides"]:
        print("NOT CHECKED: no .slide elements"); return 2
    found = judge(data, a.body_px, a.label_px, a.max_sizes)
    shown: dict[str, int] = {}
    for level, n, code, msg in found:
        shown[code] = shown.get(code, 0) + 1
        if shown[code] <= 12:   # the same fix usually clears the rest; the count says how many
            print(f"{level} {'deck' if n == 0 else f'slide {n}'} {code}: {msg}")
    for code, count in shown.items():
        if count > 12:
            print(f"... {code}: {count - 12} more")
    fails = sum(1 for f in found if f[0] == "FAIL")
    print(f"{len(data['slides'])} slides: {fails} FAIL, {len(found) - fails} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
