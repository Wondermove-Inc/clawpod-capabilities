#!/usr/bin/env python3
"""Develop photos like a raw editor, on any pod size: light, colour cast, contrast, or match them all to one picture.

  develop.py photo.jpg@41,63 --shadows 30 --out photo_v1.jpg
  develop.py a.jpg@22,40 b.jpg@80,15 --match hero.jpg@52,70 --out matched/

@41,63: something white or grey lies 41 % from the left and 63 % from the top.

Works in linear light with an edge-aware mask, so whites do not clip and lifted shadows get no halo.
Needs numpy and ImageMagick (`convert`). Writes sRGB without EXIF/GPS.
"""
import argparse
import os
import re
import subprocess
from pathlib import Path

import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
ICC = next((p for p in ("/usr/share/color/icc/ghostscript/srgb.icc", "/usr/share/color/icc/colord/sRGB.icc") if os.path.exists(p)), None)
STRIP = 256  # rows worked on at once: keeps a 50 MP photo under 1 GB


def linear(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _encode(v):
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055).astype(np.float32)


TABLE = _encode(np.linspace(0, 1, 16385) ** 2)  # looked up, because a power per pixel takes most of the time


def encode(v):
    return TABLE[(np.sqrt(np.clip(v, 0, 1)) * 16384 + 0.5).astype(np.uint16)]


def norm(rgb):
    """How bright a pixel is for the tone curve: its luminance, but the strongest channel for a pure colour, so that red and yellow never bleach."""
    top, low = rgb.max(-1), rgb.min(-1)
    pure = (1 - encode(low) / np.maximum(encode(top), 1e-4)) ** 3
    return (rgb @ LUMA) * (1 - pure) + top * pure, pure


def read(path):
    """8-bit sRGB pixels, upright, and the transparency or None; an embedded profile (iPhone Display P3) is converted, not dropped."""
    source = f"{path}[0]"
    has_icc = subprocess.run(["identify", "-format", "%[profile:icc]", source], capture_output=True).stdout.strip()
    colour = ["-profile", ICC] if has_icc and ICC else ["-colorspace", "sRGB"]
    raw = subprocess.run(["convert", source, "-auto-orient", *colour, "-print", "%w %h\n", "-depth", "8", "rgba:-"], stdout=subprocess.PIPE).stdout
    if not raw:
        raise SystemExit(f"{path}: ImageMagick cannot read it. iPhone HEIC: see references/real-photos.md")
    size, raw = raw.split(b"\n", 1)
    width, height = map(int, size.split())
    pixels = np.frombuffer(raw, np.uint8).reshape(height, width, 4)
    alpha = pixels[..., 3]
    return pixels[..., :3], None if alpha.min() == 255 else alpha


def write(path, pixels, alpha=None):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    height, width, _ = pixels.shape
    kind, tail = "rgb:-", ["-type", "TrueColor"]
    if alpha is not None:
        pixels, kind, tail = np.dstack((pixels, alpha)), "rgba:-", ["-type", "TrueColorMatte"]
        if Path(path).suffix.lower() in (".jpg", ".jpeg"):
            tail = ["-background", "white", "-alpha", "remove", "-type", "TrueColor"]
    profile = ["-profile", ICC] if ICC else []
    done = subprocess.run(["convert", "-size", f"{width}x{height}", "-depth", "8", kind, *profile, *tail, "-units", "PixelsPerInch", "-density", "72", "-sampling-factor", "4:4:4", "-quality", "93", str(path)], input=pixels.tobytes())
    if done.returncode:
        raise SystemExit(f"{path}: could not be written")


def small(pixels, longest=900):
    """Averaged copy in linear light, for measuring and for the mask."""
    step = max(1, min(-(-max(pixels.shape[:2]) // longest), *pixels.shape[:2]))
    height, width = (n // step * step for n in pixels.shape[:2])
    rows = [linear(pixels[y:y + step, :width] / np.float32(255)).reshape(step, -1, step, 3).mean((0, 2)) for y in range(0, height, step)]
    return np.stack(rows)


def opaque(alpha, view):
    """The part of the small copy that can be seen, as a mask; everything when nothing is transparent."""
    if alpha is None:
        return np.ones(view.shape[:2], bool)
    y, x = (np.arange(n) * full // n for n, full in zip(view.shape[:2], alpha.shape))
    seen = alpha[np.ix_(y, x)] > 127
    return seen if seen.any() else ~seen


def box(a, r):
    """Mean over a (2r+1) square, edges repeated."""
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode="edge").astype(np.float64), axis)
        n = a.shape[axis]
        a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, range(n), axis)) / (2 * r + 1)
    return a.astype(np.float32)


def resize(a, height, width, y0, y1):
    """Rows y0..y1 of `a` enlarged to height x width, bilinear."""
    y = np.clip((np.arange(y0, y1) + 0.5) * a.shape[0] / height - 0.5, 0, a.shape[0] - 1)
    x = np.clip((np.arange(width) + 0.5) * a.shape[1] / width - 0.5, 0, a.shape[1] - 1)
    yi, xi = np.minimum(y.astype(int), max(a.shape[0] - 2, 0)), np.minimum(x.astype(int), max(a.shape[1] - 2, 0))
    fy, fx = (y - yi)[:, None].astype(np.float32), (x - xi)[None, :].astype(np.float32)
    yn, xn = np.minimum(yi + 1, a.shape[0] - 1), np.minimum(xi + 1, a.shape[1] - 1)
    top = a[yi][:, xi] * (1 - fx) + a[yi][:, xn] * fx
    low = a[yn][:, xi] * (1 - fx) + a[yn][:, xn] * fx
    return top * (1 - fy) + low * fy


def light(view, spot, seen):
    """Colour of the light (r, g, b around 1) and how bright a white thing is: at the spot, else guessed from the least colourful part."""
    if spot:
        x, y = (min(int(v / 100 * n), n - 1) for v, n in zip(spot, view.shape[1::-1]))
        r = max(1, view.shape[1] // 150)
        white = np.median(view[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3), 0)
        return white / max(white @ LUMA, 1e-6), float(white @ LUMA)
    flat = view[seen]
    level = flat @ LUMA
    bright = float(np.percentile(level, 75))
    flat = flat[(level >= np.percentile(level, 20)) & (flat.max(1) < 0.95) & (level > 1e-4)]
    white = np.ones(3)
    for _ in range(12 if len(flat) else 0):  # nothing but black or burnt-out white: no colour to find
        balanced = flat / white
        colourful = np.ptp(balanced, axis=1) / (balanced.max(1) + 1e-6)
        grey = np.median(flat[colourful <= np.percentile(colourful, 25)], 0)
        white = (white + grey / (grey @ LUMA)) / 2
    return white / (white @ LUMA), bright


def measure(name, view, spot, seen):
    white, level = light(view, spot, seen)
    said = "no spot given, light guessed"
    if spot:
        shown = encode(white * level) * 255
        said = "spot is rgb({:.0f}, {:.0f}, {:.0f})".format(*shown)
        if level < 0.1 or max(white[0], white[2]) > 2.2 * white[1] or white.max() > 7 * white.min():  # lamps make white yellow, never red
            said, spot = said + ": too dark or coloured to be white or grey, light guessed instead; pick another spot", None
            white, level = light(view, None, seen)
        elif np.ptp(shown) > 0.25 * shown.max():
            said += ": strongly coloured. Right for something white in lamp light; if the rest turns blue, pick another spot"
    print(f"{name}: {said}")
    return dict(white=white, level=level, spot=spot, **spread(view[seen]))


def spread(flat):
    shown = encode(flat)
    return dict(contrast=float((shown @ LUMA).std()), colour=float(np.percentile(np.ptp(shown, axis=-1), 70)) + 0.02)


def balance(rgb, gain):
    blown = ((rgb.min(-1, keepdims=True) - 0.6) / 0.3).clip(0, 1)  # a white window stays white
    return rgb * (gain * (1 - blown) + blown)


def expose(level, scale):
    """Plain light, as if the lamp were stronger or weaker: middle tones and skin move with the white; only the top bends, so that white stays white."""
    if scale <= 1:
        return level * scale
    room = (scale - 0.8) / 0.2
    top = ((level * scale - 0.8) / (scale - 0.8)).clip(0, 1)
    return np.where(level * scale > 0.8, 0.8 + 0.2 * room * top / (1 + (room - 1) * top), level * scale)


def plan(name, view, spot, a, hero, seen):
    """Everything decided once, on a small copy."""
    now = measure(name, view, spot, seen)
    spot = now["spot"]
    gain, scale, contrast, saturation = np.ones(3), 1.0, a.contrast, 1.0
    part = a.strength / 100 * (1 if hero and spot and hero["spot"] else 0.6)
    if hero:
        gain = np.clip(hero["white"] / np.maximum(now["white"], 1e-6), 0.25, 4) ** part
        stops = np.log2(max(hero["level"], 0.005) / max(now["level"], 0.005))
        scale = 2.0 ** (float(np.clip(stops, -2 if part == a.strength / 100 else -0.3, 2)) * part)  # a guess must not darken people in front of a bright street
    elif spot:
        gain = 1 / np.maximum(now["white"], 1e-6)
    gain = gain * 2.0 ** (np.array([1, 0, -1]) * a.warmth / 100 + np.array([0.5, -0.5, 0.5]) * a.tint / 100)
    gain = (gain / (gain @ LUMA)).astype(np.float32)
    view = balance(view, gain)
    level = expose(norm(view)[0], scale)
    if hero:
        now = spread((view * (level / np.maximum(norm(view)[0], 1e-5))[..., None])[seen])
        contrast += float(np.clip(hero["contrast"] / (now["contrast"] + 1e-3) - 1, -0.3, 0.3)) * 50 * part
        saturation = float(np.clip(hero["colour"] / now["colour"], 0.88, 1.12)) ** part
        print(f"  light {np.log2(scale):+.1f}, contrast {contrast:+.0f}, colour x{saturation:.2f}")
    level = encode(level)
    low, high = np.percentile(level[seen], (0.5, 99.5))
    ends = ([0, low, high, 1], [0, low + (0.02 - low) * a.stretch / 100, high + (0.97 - high) * a.stretch / 100, 1])
    if a.stretch:
        level = np.interp(level, *ends).astype(np.float32)
    # guided filter: slope * level + offset is a blur that stops at edges, also when enlarged
    r = max(4, max(level.shape) // 40)
    mean = box(level, r)
    slope = (box(level * level, r) - mean * mean).clip(0)
    slope = slope / (slope + 0.012)
    return dict(gain=gain, scale=scale, ends=ends, contrast=contrast / 100, saturation=saturation, slope=box(slope, r), offset=box(mean * (1 - slope), r))


def develop(name, pixels, spot, a, hero=None, alpha=None):
    height, width, _ = pixels.shape
    view = small(pixels)
    p = plan(name, view, spot, a, hero, opaque(alpha, view))
    out = np.empty_like(pixels)
    for y in range(0, height, STRIP):
        rgb = balance(linear(pixels[y:y + STRIP] / np.float32(255)), p["gain"])
        was, pure = norm(rgb)
        was = was.clip(1e-5)
        level = encode(expose(was, p["scale"]))
        if a.stretch:
            level = np.interp(level, *p["ends"]).astype(np.float32)
        base = (resize(p["slope"], height, width, y, y + len(rgb)) * level + resize(p["offset"], height, width, y, y + len(rgb))).clip(0, 1)
        new = linear(level)
        stops = 2.2 * a.shadows / 100 * (1 - base).clip(0, 1) ** 2.2 * np.minimum(1, level * 12 + 0.25)
        stops += 1.6 * a.highlights / 100 * base ** 2.5
        gain = 2.0 ** (a.exposure + stops)
        new = np.where(gain > 1, gain * new / (1 + (gain - 1) * new), gain * new)  # brighter without ever passing white
        level = encode(new)
        level = level + 1.6 * p["contrast"] * level * (1 - level) * (level - 0.45)
        new = linear(level)
        ratio = new / was
        rgb = rgb * ratio[..., None]
        grey = (rgb @ LUMA)[..., None]
        softer = np.maximum(ratio / p["scale"], 1) ** (-0.2 * (1 - pure))  # lifted middle colours would look too strong; pure ones stay
        rgb = grey + (rgb - grey) * softer[..., None]
        if a.vibrance or p["saturation"] != 1:
            v = encode(rgb)
            grey = (v @ LUMA)[..., None]
            spread = np.ptp(v, axis=-1)
            skin = (v[..., 0] > v[..., 1]) & (v[..., 1] > v[..., 2]) & (spread > 0.05) & (spread < 0.45)
            boost = a.vibrance / 100 * (1 - spread).clip(0, 1) * np.where(skin, 0.5, 1)
            rgb = linear((grey + (v - grey) * (p["saturation"] * (1 + boost))[..., None]).clip(0, None))
        over = rgb.max(-1)
        grey = np.minimum(rgb @ LUMA, 1)
        keep = np.where(over > 1, (1 - grey) / (over - grey + 1e-6), 1)[..., None]  # out of range: less colour, same brightness
        rgb = grey[..., None] + (rgb - grey[..., None]) * keep
        out[y:y + STRIP] = (encode(rgb) * 255 + 0.5).astype(np.uint8)
    return out


def spotted(text):
    """photo.jpg@41,63 -> the file, and the place of something white or grey in it, in percent from the top left"""
    number = r"(\d+(?:\.\d+)?)%?"
    found = None if Path(text).exists() else re.fullmatch(rf"(.+)@{number},{number}", text)
    name, spot = (found[1], (float(found[2]), float(found[3]))) if found else (text, None)
    if spot and max(spot) > 100:
        raise SystemExit(f"{text}: the spot is in percent of width and height, 0..100")
    if not Path(name).is_file():
        hint = " A white spot is written photo.jpg@41,63: percent from the left and from the top." if "@" in name else ""
        raise SystemExit(f"{name}: no such file.{hint}")
    return name, spot


def free(target, taken):
    """The wished name, or name-2, name-3 ... when that is one of the originals or was written a moment ago."""
    first, n = target, 2
    while target.exists() and any(target.samefile(p) for p in taken):
        target, n = first.with_name(f"{first.stem}-{n}{first.suffix}"), n + 1
    return target


def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("photos", nargs="+", help="photo.jpg, or photo.jpg@X,Y: where something white or grey is, in percent of width and height")
    q.add_argument("--out", required=True, help="a file (photo_v1.jpg) or a folder (matched); originals are never written over")
    for name, note in (("exposure", "stops: 1 = twice the light"), ("shadows", "+ opens dark areas"), ("highlights", "- calms bright areas"), ("contrast", ""), ("stretch", "0..100: takes grey haze off"), ("warmth", "- cooler, + warmer"), ("tint", "- greener, + pinker"), ("vibrance", "colour, gentle on skin")):
        q.add_argument(f"--{name}", type=float, default=0, help=note)
    q.add_argument("--match", metavar="HERO[@X,Y]", help="picture whose light and colour the others take")
    q.add_argument("--strength", type=float, default=100, help="of --match, 0..100")
    a = q.parse_args()
    photos = [spotted(photo) for photo in a.photos]
    taken = [name for name, _ in photos]
    hero = None
    if a.match:
        name, spot = spotted(a.match)
        taken.append(name)
        pixels, alpha = read(name)
        view = small(pixels)
        hero = measure(name, view, spot, opaque(alpha, view))
    out = Path(a.out)
    if len(photos) > 1 and not out.is_dir():
        out = out.with_suffix("")
    folder = len(photos) > 1 or out.is_dir() or not out.suffix
    for name, spot in photos:
        pixels, alpha = read(name)
        target = free(out / (Path(name).stem + (".jpg" if alpha is None else ".png")) if folder else out, taken)
        write(target, develop(name, pixels, spot, a, hero, alpha), alpha)
        taken.append(target)
        print(f"  -> {target}")


if __name__ == "__main__":
    main()
