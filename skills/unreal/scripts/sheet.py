#!/usr/bin/env python3
"""Previews of Fab (or any) listings on numbered sheets, to choose by eye: python3 sheet.py found.json sheet.jpg
found.json: what fab.job(…) of searches answered, or a list of its results (thumbnailUrl, title, …). Needs Pillow."""
import concurrent.futures as cf, io, json, os, sys, urllib.request
from PIL import Image, ImageDraw
def get(r):
    try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(r["thumbnailUrl"], headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read())).convert("RGB")
    except Exception: return None
rows = json.load(open(sys.argv[1], encoding="utf-8")); rows = rows if isinstance(rows, list) else list({r["listingId"]: r for v in rows.values() for r in v.get("results", [])}.values()); out = sys.argv[2]; W, H, C, N = 380, 270, 5, 35
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from finish import font as face; font = face(15, False)
with cf.ThreadPoolExecutor(12) as p: pics = list(p.map(get, rows))
for k in range(0, len(rows), N):
    part = list(zip(rows, pics))[k:k + N]; s = Image.new("RGB", (C * W, -(-len(part) // C) * H), "white"); d = ImageDraw.Draw(s)
    for i, (r, im) in enumerate(part):
        x, y = i % C * W, i // C * H
        if im: im = im.resize((W - 8, round(im.height * (W - 8) / im.width)), Image.LANCZOS).crop((0, 0, W - 8, H - 50)); s.paste(im, (x, y))
        d.text((x + 3, y + H - 46), f"{k + i}  {r['title'][:38]}", fill="black", font=font); d.text((x + 3, y + H - 26), f"{'free' if r.get('free') else 'PAID'}  {r.get('rating') or '-'} ({r.get('ratingCount') or 0})  {'/'.join((r.get('assetFormats') or [])[:3])}", fill="#b00" if not r.get("free") else "#060", font=font)
    name = out if len(rows) <= N else f"{out.rsplit('.', 1)[0]}_{k // N + 1}.{out.rsplit('.', 1)[1]}"; s.save(name, quality=88); print(name, s.size)
