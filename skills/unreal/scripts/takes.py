#!/usr/bin/env python3
"""Every take of every shot on numbered sheets, to choose by eye: python3 takes.py frames/ 0,72,150,… 6 sheet      (first frames of the takes and the end, takes of one shot, name of the sheets). A row is one take: first, middle, last picture. Needs Pillow."""
import os, re, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from finish import font as face
d, S, n, out = sys.argv[1], [int(x) for x in sys.argv[2].split(",")], int(sys.argv[3]), sys.argv[4]; F = sorted(int(m[1]) for m in (re.match(r"(\d+)\.png$", x) for x in os.listdir(d)) if m); f = face(22, True); W = 420; per = 2 * n
near = lambda a, b, t: min((k for k in F if a <= k < b), key=lambda k: abs(k - t)); T = list(zip(S, S[1:]))
for p in range(0, len(T), per):
    rows = T[p:p + per]; im = Image.open(os.path.join(d, f"{near(*rows[0], rows[0][0]):05}.png")); H = round(W * im.height / im.width); s = Image.new("RGB", (2 * (3 * W + 60), (len(rows) + 1) // 2 * (H + 4)), "#111"); g = ImageDraw.Draw(s)
    for i, (a, b) in enumerate(rows):
        x, y = i % 2 * (3 * W + 60), i // 2 * (H + 4); g.text((x + 6, y + 8), str(p + i), fill="white", font=f)
        for j, t in enumerate((a, (a + b) // 2, b - 1)): s.paste(Image.open(os.path.join(d, f"{near(a, b, t):05}.png")).convert("RGB").resize((W - 3, H)), (x + 50 + j * W, y))
    s.save(f"{out}_{p // per + 1}.jpg", quality=86); print(f"{out}_{p // per + 1}.jpg", f"takes {p}-{p + len(rows) - 1}")
