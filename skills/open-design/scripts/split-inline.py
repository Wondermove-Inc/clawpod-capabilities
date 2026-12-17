#!/usr/bin/env python3
"""Move a page's inline <style> and <script> blocks into <name>.css / <name>.js beside it.

    python3 scripts/split-inline.py deck.html      (rewrites deck.html, writes deck.css and deck.js)

For previews served with a Content-Security-Policy that allows 'self' and data: but not 'unsafe-inline':
inline CSS/JS is refused there and the page renders unstyled, while same-origin files and data: fonts load.
Upload all three files. style="..." attributes are refused too; the count printed tells you how many to move into classes.
"""
import re
import sys
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit(__doc__)
page = Path(sys.argv[1])
src = page.read_text(encoding="utf-8")
css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", src, re.S))
js = "\n".join(re.findall(r"<script>(.*?)</script>", src, re.S))   # only plain inline scripts; src= and JSON blocks stay
src = re.sub(r"<style[^>]*>.*?</style>", "", src, flags=re.S)
src = re.sub(r"<script>.*?</script>", "", src, flags=re.S)
src = src.replace("</head>", f'<link rel="stylesheet" href="{page.stem}.css">\n</head>', 1)
src = src.replace("</body>", f'<script src="{page.stem}.js"></script>\n</body>', 1)
(page.parent / f"{page.stem}.css").write_text(css, encoding="utf-8")
(page.parent / f"{page.stem}.js").write_text(js, encoding="utf-8")
page.write_text(src, encoding="utf-8")
print(f"{page.name}: {len(css) // 1024} KB -> {page.stem}.css, {len(js) // 1024} KB -> {page.stem}.js; style= attributes left: {len(re.findall(r' style=', src))}")
