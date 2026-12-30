#!/usr/bin/env python3
"""Neon signs and lit shop boards as pictures for w.sign(): python3 neon.py "라멘" out.png --colour "#FF3B6B" [--second "#39E6FF"] [--sub "OPEN 24H"] [--vertical] [--frame] [--board "#14060A"] [--box]
Neon: glass tubes with a white core and glow. --box: a lit plastic board with cut letters. --shop store|bar|boutique: what one sees through a misted shop window at night (for Street.shops). Prints width / height. Needs Pillow; Korean letters come from the fonts of this computer."""
import argparse, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import font
def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def lay(text, f, vertical):
    """Letters as a mask, side by side or below each other."""
    if not vertical: b = f.getbbox(text); m = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(m).text((-b[0], -b[1]), text, font=f, fill=255); return m
    c = [lay(x, f, False) for x in text if x.strip()]; g = f.size // 7; m = Image.new("L", (max(x.width for x in c), sum(x.height for x in c) + g * (len(c) - 1))); y = 0
    for x in c: m.paste(x, ((m.width - x.width) // 2, y)); y += x.height + g
    return m
def tube(m, w):
    """The outline of letters as a glass tube of width w."""
    a = m.filter(ImageFilter.GaussianBlur(w / 3)).point(lambda v: 255 if v > 96 else 0); return ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(w | 1))).filter(ImageFilter.GaussianBlur(w / 6))
def glow(im, mask, col, w):
    black = Image.new("RGB", im.size)
    for r, k in ((w * 7, .35), (w * 2.6, .6), (w * .9, 1)): im = ImageChops.add(im, Image.composite(Image.new("RGB", im.size, tuple(int(c * k) for c in col)), black, mask.filter(ImageFilter.GaussianBlur(r)).point(lambda v, r=r: min(255, int(v * (1.6 if r > w else 1))))))
    core = mask.filter(ImageFilter.MinFilter(3)).point(lambda v: int(v * .85)); return Image.composite(Image.new("RGB", im.size, tuple(int(255 - (255 - c) * .25) for c in col)), im, core)
def shop(kind, seed, W=1500, H=1000):
    """Shelves, lamps, goods and guests behind misted glass."""
    import random
    r = random.Random(seed); hue = {"store": (232, 240, 255), "bar": (255, 186, 104), "boutique": (255, 226, 196)}[kind]; im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H): k = .42 + .5 * (1 - y / H) ** 1.3; d.line((0, y, W, y), fill=tuple(int(c * k) for c in hue))
    tone = lambda k: tuple(int(c * k) for c in hue)
    if kind == "store":
        for x in range(60, W, 420): d.rectangle((x, 40, x + 300, 66), fill=(255, 255, 255))
        for row in range(5):
            y = 300 + row * 130; d.rectangle((0, y, W, y + 14), fill=tone(.25)); x = 0
            while x < W: w, h = r.randint(16, 46), r.randint(46, 104); c = r.choice(((214, 60, 52), (240, 196, 60), (60, 130, 200), (70, 170, 110), (240, 240, 235), (230, 120, 50), (150, 90, 170))); n = r.randint(2, 6); [d.rectangle((x + i * (w + 3), y - h, x + i * (w + 3) + w, y), fill=tuple(int(v * r.uniform(.75, .95)) for v in c)) for i in range(n)]; x += n * (w + 3) + r.randint(4, 24)
    elif kind == "bar":
        d.rectangle((0, 250, W, 640), fill=(96, 48, 24)); [d.rectangle((x, 262, x + 58, 262 + r.randint(110, 190)), fill=(236, 214, 170)) for x in range(40, W, 96)]
        for x in range(120, W, 300): d.line((x, 0, x, 150), fill=(40, 20, 12), width=5); d.ellipse((x - 62, 130, x + 62, 290), fill=(255, 226, 160))
        d.rectangle((0, 690, W, 740), fill=(120, 66, 32)); d.rectangle((0, 740, W, H), fill=(44, 22, 12))
    else:
        d.rectangle((0, 170, W, 182), fill=(70, 56, 46)); x = 60
        while x < W - 60: w = r.randint(34, 70); c = r.choice(((40, 44, 60), (190, 170, 150), (120, 40, 44), (230, 226, 218), (74, 92, 84), (28, 28, 30))); d.polygon(((x, 190), (x + w, 190), (x + w + 14, 190 + r.randint(330, 470)), (x - 10, 190 + r.randint(330, 470))), fill=c); x += w + r.randint(4, 40)
        d.rectangle((W * .55, 700, W * .92, H), fill=(150, 118, 90))
    for _ in range(r.randint(1, 3)): x, h = r.randint(150, W - 150), r.randint(560, 680); s_ = h / 7; c = tuple(int(v * .1) for v in hue); d.ellipse((x - s_ * .5, H - h, x + s_ * .5, H - h + s_ * 1.2), fill=c); d.rounded_rectangle((x - s_ * 1.05, H - h + s_ * 1.3, x + s_ * 1.05, H + 60), int(s_ * .7), fill=c)
    fog = im.filter(ImageFilter.GaussianBlur(13)); m = Image.new("L", (W, H), 120); dm = ImageDraw.Draw(m); [dm.line((x, r.randint(0, H // 2), x + r.randint(-8, 8), H), fill=20, width=r.randint(5, 16)) for x in (r.randint(0, W) for _ in range(26))]; m = m.filter(ImageFilter.GaussianBlur(7)); return Image.composite(im.filter(ImageFilter.GaussianBlur(26)), fog, m)
def main():
    a = argparse.ArgumentParser(); a.add_argument("text"); a.add_argument("out"); a.add_argument("--colour", default="#FF3B6B"); a.add_argument("--second", default="#39E6FF"); a.add_argument("--sub", default=""); a.add_argument("--vertical", action="store_true"); a.add_argument("--frame", action="store_true"); a.add_argument("--board", default="#050407"); a.add_argument("--box", action="store_true"); a.add_argument("--serif", action="store_true"); a.add_argument("--shop", choices=("store", "bar", "boutique")); a.add_argument("--seed", type=int, default=1); o = a.parse_args()
    if o.shop: im = shop(o.shop, o.seed); im.save(o.out); print(o.out, im.size); return
    S = 300; w = 17; m = lay(o.text, font(S, o.serif), o.vertical); s = lay(o.sub, font(S // 3, False), o.vertical) if o.sub else None; pad = 120; side = o.vertical and s
    W = m.width + 2 * pad + (s.width + 50 if side else 0); H = m.height + 2 * pad + (s.height + 60 if s and not side else 0); W = max(W, (s.width if s and not side else 0) + 2 * pad); im = Image.new("RGB", (W, H), rgb(o.board)); x = pad if side else (W - m.width) // 2; M = Image.new("L", (W, H)); M.paste(m, (x, pad))
    T = Image.new("L", (W, H)); T.paste(s, (x + m.width + 50, (H - s.height) // 2) if side else ((W - s.width) // 2, pad + m.height + 60)) if s else None
    if o.box:
        im = Image.composite(Image.new("RGB", (W, H), rgb(o.board)), Image.new("RGB", (W, H), rgb(o.colour)), ImageChops.lighter(M, T)); e = Image.new("L", (W, H), 255); ImageDraw.Draw(e).rectangle((22, 22, W - 22, H - 22), fill=0); im = Image.composite(Image.new("RGB", (W, H), tuple(c // 3 for c in rgb(o.colour))), im, e.filter(ImageFilter.GaussianBlur(26)))
    else:
        im = glow(im, tube(M, w), rgb(o.colour), w)
        if s: im = glow(im, T, rgb(o.second), 5)
        if o.frame: e = Image.new("L", (W, H)); [ImageDraw.Draw(e).rounded_rectangle((34 + k, 34 + k, W - 34 - k, H - 34 - k), 46, outline=255, width=9) for k in (0,)]; im = glow(im, e, rgb(o.second), 9)
    im.save(o.out); print(o.out, im.size, f"width/height {W / H:.3f}")
if __name__ == "__main__": main()
