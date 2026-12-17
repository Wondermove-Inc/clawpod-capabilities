#!/usr/bin/env python3
"""Put a deck's web fonts inside the HTML so they travel with the file.

    python3 scripts/embed-fonts.py deck.html [out.html]      (default: overwrite deck.html)

Every <link rel="stylesheet"> to fonts.googleapis.com, api.fontshare.com or cdn.jsdelivr.net is fetched and
replaced by an inline <style> whose font files are base64 data: URLs. Google Fonts is asked only for the
characters the deck uses (`text=`), and @font-face blocks whose unicode-range misses every character in the
deck are dropped, so a Korean deck stays small. Text typed later in edit mode may use glyphs that were not
embedded; run this again before re-sharing.
"""
from __future__ import annotations

import base64
import html
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HOSTS = ("fonts.googleapis.com", "api.fontshare.com", "cdn.jsdelivr.net")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0 Safari/537.36"}   # modern UA -> woff2
MIME = {"woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf", "otf": "font/otf"}


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def in_range(spec: str, cps: set[int]) -> bool:
    for tok in spec.replace("U+", "").replace("u+", "").split(","):
        tok = tok.strip()
        lo, hi = tok.split("-") if "-" in tok else (tok.replace("?", "0"), tok.replace("?", "F"))
        lo, hi = int(lo, 16), int(hi, 16)
        if any(lo <= c <= hi for c in cps):
            return True
    return False


def inline_css(href: str, chars: str) -> str:
    if "fonts.googleapis.com" in href and "text=" not in href:
        href += ("&" if "?" in href else "?") + "text=" + urllib.parse.quote(chars)
    css = get(href).decode("utf-8")
    cps = {ord(c) for c in chars}
    out = []
    for block in re.findall(r"@font-face\s*{[^}]*}", css):
        rng = re.search(r"unicode-range:\s*([^;}]+)", block)
        if rng and not in_range(rng.group(1), cps):
            continue
        def data_url(m: re.Match) -> str:
            url = urllib.parse.urljoin(href, m.group(1).strip("'\""))
            ext = url.split("?")[0].rsplit(".", 1)[-1].lower()
            return f"url(data:{MIME.get(ext, 'font/woff2')};base64,{base64.b64encode(get(url)).decode()})"
        def first_source(m: re.Match) -> str:   # one format is enough for Chromium; embedding woff+ttf+eot multiplied the size
            first = re.search(r"url\([^)]+\)(\s*format\([^)]*\))?", m.group(1))
            return f"src: {first.group(0)}" if first else m.group(0)
        block = re.sub(r"src:\s*([^;}]+)", first_source, block)
        out.append(re.sub(r"url\(([^)]+)\)", data_url, block))
    if not out:
        raise RuntimeError(f"no @font-face kept from {href}")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__); return 2
    src = Path(argv[0]); dst = Path(argv[1]) if len(argv) > 1 else src
    page = src.read_text(encoding="utf-8")
    visible = re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", page, flags=re.S | re.I)
    generated = "".join(re.findall(r"content:\s*[\"']([^\"']*)[\"']", page))   # CSS ::before/::after glyphs (dash bullets, arrows)
    chars = "".join(sorted(set(html.unescape(visible) + generated) | {chr(c) for c in range(0x20, 0x7F)} - {"\n", "\t"}))
    links = [m for m in re.finditer(r"<link\b[^>]*>", page, re.I)
             if re.search(r"stylesheet", m.group(0), re.I) and any(h in m.group(0) for h in HOSTS)]
    if not links:
        print("no font stylesheet links found; nothing to embed"); return 0
    for m in reversed(links):
        href = html.unescape(re.search(r'href="([^"]+)"', m.group(0)).group(1))
        page = page[:m.start()] + "<style>/* embedded from " + href.split("?")[0] + " */\n" + inline_css(href, chars) + "\n</style>" + page[m.end():]
    page = re.sub(r'<link\b[^>]*rel="preconnect"[^>]*(googleapis|gstatic|fontshare|jsdelivr)[^>]*>\s*', "", page)
    dst.write_text(page, encoding="utf-8")
    print(f"embedded {len(links)} font stylesheet(s); {dst} is {dst.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
