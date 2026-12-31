#!/usr/bin/env python3
"""Before and after of every layer of work on one sheet: python3 layers.py layers/ sheet.jpg      (pictures 01_name.png, 02_name.png … of Layer). Needs Pillow."""
import os, re, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from finish import font as face
d, out = sys.argv[1], sys.argv[2]; P = sorted(x for x in os.listdir(d) if re.match(r"\d\d_.*\.(png|jpg)$", x)); W = 760; f = face(20, True)
if len(P) < 2: sys.exit("two layers at least")
A = [Image.open(os.path.join(d, x)).convert("RGB") for x in P]; H = round(W * A[0].height / A[0].width); s = Image.new("RGB", (2 * W + 6, (len(P) - 1) * (H + 34)), "#111"); g = ImageDraw.Draw(s)
for i, (a, b) in enumerate(zip(A, A[1:])):
    y = i * (H + 34)
    for x, im, n in ((0, a, P[i]), (W + 6, b, P[i + 1])): s.paste(im.resize((W, H), Image.LANCZOS), (x, y + 30)); g.text((x + 8, y + 3), n[3:-4], fill="white", font=f)
s.save(out, quality=90); print(out, f"{len(P)} layers")
