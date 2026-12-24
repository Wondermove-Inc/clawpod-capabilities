#!/usr/bin/env python3
"""Make colours match and keep them in .cube files that every editor reads. Needs ffmpeg and numpy.

    grade.py match hero.mp4@12.3 clip-a.mp4@4 clip-b.mp4@1.5 -o grade [--same 610,400,60,60 220,380,50,50 300,410,50,50] [--look "FILTERS"] [--strength 0.8]
        -> grade/clip-a.cube, grade/clip-b.cube and grade/sheet.jpg: hero, then every clip before and after
    grade.py bake "eq=contrast=1.05,colorbalance=rs=.04:bs=-.05" look.cube
        -> any ffmpeg colour chain as a .cube
    grade.py sheet film.mp4@3 film.mp4@9 ... -o sheet.jpg        -> frames side by side
    grade.py read frame.png 610,400,60,60 [...]                  -> light, colour and colour strength of a spot

@ is the second to look at. --same: a spot that is the same thing in the hero and in each clip (skin, a white shirt, a wall):
x,y,width,height in pixels, the hero's first. Several things: repeat --same.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
from cut import probe  # noqa: E402

SIZE = 33


def ffmpeg(*args, data=None):
    done = subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], input=data, capture_output=True)
    if done.returncode:
        sys.exit("ffmpeg failed: " + done.stderr.decode("utf-8", "replace")[-700:])
    return done.stdout


def split(spec):
    m = re.fullmatch(r"(.+)@([\d.]+)", spec)
    return (m[1], float(m[2])) if m else (spec, 0.0)


def pixels(spec, vf="null", width=None):
    """One frame as numbers from 0 to 1."""
    file, at = split(spec)
    info = probe(file)
    w, h = info["size"]
    at = max(0, min(at, info["length"] - 0.1))
    if width:
        w, h = width, round(h * width / w / 2) * 2
    raw = ffmpeg("-ss", at, "-i", file, "-frames:v", 1, "-vf", f"{info['plain']}{vf},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-")
    return np.frombuffer(raw, np.uint8).reshape(-1, w, 3).astype(np.float64) / 255


def linear(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def shown(v):
    v = np.clip(v, 0, None)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def lab(rgb):
    xyz = linear(rgb) @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def unlab(v):
    fy = (v[..., 0] + 16) / 116
    f = np.stack([fy + v[..., 1] / 500, fy, fy - v[..., 2] / 200], -1)
    xyz = np.where(f > 0.206893, f ** 3, (f - 16 / 116) / 7.787) * [0.9505, 1, 1.089]
    return np.clip(shown(xyz @ np.array([[3.2406, -0.9689, 0.0557], [-1.5372, 1.8758, -0.2040], [-0.4986, 0.0415, 1.0570]])), 0, 1)


def spot(image, box):
    x, y, w, h = map(int, box.split(","))
    part = image[y:y + h, x:x + w].reshape(-1, 3)
    if not len(part):
        sys.exit(f"the spot {box} lies outside the picture of {image.shape[1]}x{image.shape[0]}")
    return np.median(part, 0)


def describe(rgb):
    L, a, b = lab(np.asarray(rgb))
    return f"light {L:3.0f}  colour {np.degrees(np.arctan2(b, a)) % 360:3.0f}°  strength {np.hypot(a, b):3.0f}  rgb {' '.join(str(round(v * 255)) for v in rgb)}"


def neutrals(image):
    """The colour of what is grey in the picture, and whether anything grey was really found."""
    v = lab(image.reshape(-1, 3))
    v = v[(v[:, 0] > 22) & (v[:, 0] < 94)]
    if len(v) < 50:
        return np.zeros(2), False
    away = np.hypot(v[:, 1], v[:, 2])
    if (away < 6).mean() > 0.02:  # real greys are there: the camera was right, and wood or a sunset is meant to be warm
        return np.median(v[away < 6, 1:], 0), True
    centre = np.median(v[:, 1:], 0) * 0.5
    away = np.hypot(*(v[:, 1:] - centre).T)
    return np.median(v[away <= np.percentile(away, 33), 1:], 0), False


def match(hero, clip, spots, strength, name=""):
    """A function from the clip's colours to the hero's."""
    if spots:
        want, have = (np.array([s[i] for s in spots]) for i in (0, 1))
        gain = np.exp(np.mean(np.log((linear(want) + 0.002) / (linear(have) + 0.002)), 0))
        power = np.ones(3)
        light = have.mean(1)
        if len(spots) > 1 and np.ptp(light) > 0.15:  # a dark and a light thing: contrast can be matched too
            x, y = np.log(linear(have) + 0.002), np.log(linear(want) + 0.002)
            slope = np.array([np.polyfit(x[:, c], y[:, c], 1)[0] for c in range(3)])
            power = np.clip(slope, 0.7, 1.4)
            gain = np.exp(np.mean(y - power * x, 0))
        change = lambda rgb: shown(gain ** strength * linear(rgb) ** (1 + (power - 1) * strength))
    else:
        h, c = lab(hero.reshape(-1, 3)), lab(clip.reshape(-1, 3))
        steps = [2, 25, 50, 75, 98]
        x, y = np.percentile(c[:, 0], steps), np.percentile(h[:, 0], steps)
        y = x + np.clip(y - x, -18, 18) * strength * 0.3  # another place may well be brighter; --same is the way to match light
        for i in range(1, 5):  # never flatter than half, never steeper than double: no banding, no crushed blacks
            y[i] = np.clip(y[i], y[i - 1] + (x[i] - x[i - 1]) * 0.5, y[i - 1] + (x[i] - x[i - 1]) * 2)
        x, y = np.r_[0, x, 100] + np.arange(7) * 1e-6, np.r_[0, np.clip(y, 0, 100), 100]
        (grey, _), (tint, sure) = neutrals(hero), neutrals(clip)
        gap = grey - tint
        cast = np.clip(gap, -16, 16) * strength * 0.8
        if not sure and np.abs(gap).max() > 8:
            print(f"{name}: nothing grey in the picture, so the colour cast is a guess" + (", and a large one" if np.abs(gap).max() > 16 else "") + ". A room with warm wood or coloured light may lose its own colour: look at the sheet, use --same with a white or grey thing, or a lower --strength")
        chroma = lambda v: np.hypot(v[:, 1], v[:, 2]).mean() + 3
        colour = np.clip(chroma(h - np.r_[0, grey]) / chroma(c - np.r_[0, tint]), 0.8, 1.25) ** (strength * 0.4)

        def change(rgb):
            v = lab(rgb)
            shift = np.minimum(1, np.minimum(v[..., 0], 100 - v[..., 0]) / 12)[..., None]  # black stays black, white stays white
            return unlab(np.concatenate([np.interp(v[..., 0], x, y)[..., None], v[..., 1:] * colour + cast * shift], -1))
    peak = float(np.max(change(np.ones((1, 3)))))
    if peak <= 1.001:
        return lambda rgb: np.clip(change(rgb), 0, 1)
    knee = 0.75  # made brighter: highlights bend towards white instead of being cut off
    roll = lambda v: np.where(v > knee, knee + (1 - knee) * np.tanh((v - knee) / (1 - knee)) / np.tanh((peak - knee) / (1 - knee)), v)
    return lambda rgb: np.clip(roll(change(rgb)), 0, 1)


def lattice():
    axis = np.linspace(0, 1, SIZE)
    b, g, r = np.meshgrid(axis, axis, axis, indexing="ij")  # red changes fastest, as .cube wants it
    return np.stack([r, g, b], -1).reshape(-1, 3)


def through(filters, table):
    """Colours sent through an ffmpeg chain."""
    if not filters:
        return table
    data = (np.clip(table, 0, 1) * 65535).round().astype("<u2")
    raw = ffmpeg("-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{SIZE * SIZE}x{SIZE}", "-i", "-", "-vf", f"{filters},format=rgb48le", "-frames:v", 1, "-f", "rawvideo", "-pix_fmt", "rgb48le", "-", data=data.tobytes())
    out = np.frombuffer(raw, "<u2").reshape(-1, 3) / 65535
    if len(out) != len(table):
        sys.exit("only filters that change colour can go into a .cube, none that change size")
    return out


def cube(path, table):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'TITLE "{path.stem}"\nLUT_3D_SIZE {SIZE}\n' + "".join("%.6f %.6f %.6f\n" % tuple(v) for v in table))


def sheet(cells, out, columns, width=640):
    """Pictures with a word under each. cells: (file@second, a .cube or None, word)"""
    with tempfile.TemporaryDirectory() as tmp:
        names = []
        for i, (spec, look, word) in enumerate(cells):
            file, at = split(spec)
            at, vf = max(0, min(at, probe(file)["length"] - 0.1)), "null"
            if look:  # a short name: file names may hold spaces and quotes
                vf = f"lut3d=file={shutil.copy(look, Path(tmp, f'{i}.cube'))}:interp=tetrahedral"
            Path(tmp, f"{i}.txt").write_text(word, encoding="utf-8")
            ffmpeg("-ss", at, "-i", file, "-frames:v", 1, "-vf", f"{probe(file)['plain']}{vf},scale={width}:-2,setsar=1,pad=iw:ih+44:0:0:0x202020,drawtext=textfile={tmp}/{i}.txt:font='Noto Sans CJK KR':fontsize=24:fontcolor=white:x=12:y=h-34", Path(tmp, f"{i}.png"))
            names.append(Path(tmp, f"{i}.png"))
        rows = []
        for i in range(0, len(names), columns):
            row = names[i:i + columns]
            chain = f"hstack=inputs={len(row)}:shortest=0," if len(row) > 1 else ""
            sizes = "".join(f"[{k}:v]scale=-2:{round(width * 9 / 16) + 44},pad={width}:ih:(ow-iw)/2:0:0x202020[s{k}];" if len({pixels(str(n)).shape for n in names}) > 1 else f"[{k}:v]null[s{k}];" for k in range(len(row)))
            ffmpeg(*sum((["-i", n] for n in row), []), "-filter_complex", sizes + "".join(f"[s{k}]" for k in range(len(row))) + f"{chain}pad={width * columns}:ih:0:0:0x202020", Path(tmp, f"row{i}.png"))
            rows.append(Path(tmp, f"row{i}.png"))
        stack = f"vstack=inputs={len(rows)}" if len(rows) > 1 else "null"
        ffmpeg(*sum((["-i", r] for r in rows), []), "-filter_complex", stack, "-q:v", 3, out)
    print(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="what", required=True)
    p = sub.add_parser("match")
    p.add_argument("hero")
    p.add_argument("clips", nargs="+")
    p.add_argument("-o", "--out", default="grade")
    p.add_argument("--same", nargs="+", action="append", default=[])
    p.add_argument("--look", default="", help="an ffmpeg colour chain that goes over everything, the hero too")
    p.add_argument("--strength", type=float, default=0.8)
    p = sub.add_parser("bake")
    p.add_argument("filters")
    p.add_argument("out")
    p = sub.add_parser("sheet")
    p.add_argument("frames", nargs="+")
    p.add_argument("-o", "--out", default="sheet.jpg")
    p = sub.add_parser("read")
    p.add_argument("frame")
    p.add_argument("spots", nargs="+")
    args = parser.parse_args()

    if args.what == "bake":
        cube(args.out, through(args.filters, lattice()))
        print(args.out)
    elif args.what == "sheet":
        sheet([(f, None, f"{Path(split(f)[0]).stem}  {split(f)[1]:g}s") for f in args.frames], args.out, min(4, len(args.frames)), 480)
    elif args.what == "read":
        image = pixels(args.frame)
        for box in args.spots:
            print(box, describe(spot(image, box)))
    else:
        out = Path(args.out)
        full = lambda f: pixels(f) if args.same else None
        for row in args.same:
            if len(row) != 1 + len(args.clips):
                sys.exit(f"--same needs one spot for the hero and one for each of the {len(args.clips)} clips; - where the thing is not to be seen")
        small, hero = pixels(args.hero, width=320), full(args.hero)
        cells = [(args.hero, None, "맞출 그림")]
        if args.look:
            cube(out / "hero.cube", through(args.look, lattice()))
            cells.append((args.hero, out / "hero.cube", "맞출 그림 + 룩"))
        else:
            cells.append((args.hero, None, ""))
        for i, clip in enumerate(args.clips):
            big = full(clip)
            spots = [(spot(hero, row[0]), spot(big, row[i + 1])) for row in args.same if "-" not in (row[0], row[i + 1])]
            stem = Path(split(clip)[0]).stem
            if [Path(split(c)[0]).stem for c in args.clips].count(stem) > 1:
                stem += f"-{split(clip)[1]:g}"  # two moments of one file
            change = match(small, pixels(clip, width=320), spots, 1.0 if spots and args.strength == 0.8 else args.strength, stem)
            cube(out / f"{stem}.cube", through(args.look, change(lattice())))
            for a, b in spots:
                (_, ha, hb), (_, ca, cb) = lab(a), lab(b)
                turn = abs((np.degrees(np.arctan2(hb, ha) - np.arctan2(cb, ca)) + 180) % 360 - 180)
                if turn > 45 and min(np.hypot(ha, hb), np.hypot(ca, cb)) > 6:
                    print(f"  {stem}: these two spots differ by {turn:.0f}° in colour. Is it really the same thing? Look at the spots at full size.")
                print(f"{stem}\n  hero    {describe(a)}\n  before  {describe(b)}\n  after   {describe(change(b[None])[0])}")
            cells += [(clip, None, f"{stem} 전"), (clip, out / f"{stem}.cube", f"{stem} 후")]
        sheet(cells, out / "sheet.jpg", 2)


if __name__ == "__main__":
    main()
