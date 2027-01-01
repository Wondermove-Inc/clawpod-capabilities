#!/usr/bin/env python3
"""Turns the frames of a film into the finished video: fades, title card, sound.
python3 finish.py frames/ out.mp4 --fps 24 --title "제목" --sub "작은 글" --cuts 3.8,5.5,8.1 --hits 19.9 --mood dark
--drop 138-204,342-389 leaves out weak shots without drawing anything again; --cuts and --hits then count in the shorter film. Own music: --music file.wav. --mood dark (low drone, wind, heavy hits), calm (soft chord), drive (pulse) or none. Needs numpy, Pillow and ffmpeg (uv run --with numpy --with pillow --with imageio-ffmpeg finish.py …)."""
import argparse, glob, os, shutil, subprocess, sys, tempfile, wave
try: import numpy as np
except ImportError: np = None      # only the sound needs it
from PIL import Image, ImageDraw, ImageFilter, ImageFont
RATE = 48000
def ffmpeg():
    if shutil.which("ffmpeg"): return "ffmpeg"
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: sys.exit("ffmpeg is missing: install it, or run this with `uv run --with numpy --with pillow --with imageio-ffmpeg`")
def noise(n, seed, low, high):
    """Noise between two frequencies."""
    r = np.random.default_rng(seed); f = np.fft.rfft(r.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / RATE); f *= (q > low) * (q < high) / np.maximum(q, 20) ** .5; x = np.fft.irfft(f, n); return x / (np.abs(x).max() + 1e-9)
def tone(n, hz, voices=4, seed=0, bright=.35):
    """A thick held note."""
    r = np.random.default_rng(seed); t = np.arange(n) / RATE; x = np.zeros(n)
    for _ in range(voices):
        d = hz * (1 + r.uniform(-.004, .004)); p = r.uniform(0, 6.28)
        for k in range(1, 9): x += np.sin(2 * np.pi * d * k * t + p * k) * bright ** (k - 1)
    return x / (np.abs(x).max() + 1e-9)
def put(mix, x, at, gain, pan=0):
    i = int(at * RATE); x = x[:max(0, mix.shape[1] - i)]
    if i >= 0 and len(x) > 480: x = x.copy(); x[:480] *= np.linspace(0, 1, 480)      # no click at the start
    if i >= 0 and len(x): mix[0, i:i + len(x)] += x * gain * (1 - max(0, pan)); mix[1, i:i + len(x)] += x * gain * (1 + min(0, pan))
def swell(n, up, down): t = np.arange(n) / RATE; L = n / RATE; return np.minimum(np.clip(t / max(up, 1e-3), 0, 1), np.clip((L - t) / max(down, 1e-3), 0, 1)) ** 1.5
def boom(sec=3.2, hz=46): n = int(sec * RATE); t = np.arange(n) / RATE; return np.sin(2 * np.pi * (hz * t + 26 * (1 - np.exp(-t * 7)) / 7 * 2)) * np.exp(-t * 1.7) + noise(n, 3, 60, 1800) * np.exp(-t * 9) * .7
def braam(hz, sec=2.4, seed=1): n = int(sec * RATE); return (tone(n, hz, 6, seed, .62) + .5 * tone(n, hz * 1.5, 4, seed + 1, .5)) * swell(n, .04, sec * .8)
def room(x, sec=2.2, wet=.28):
    n = int(sec * RATE); t = np.arange(n) / RATE; out = x.copy(); L = x.shape[1]; m = 1 << (L + n - 1).bit_length()
    for c in (0, 1): h = noise(n, 20 + c, 120, 7000) * np.exp(-t * 3.2); y = np.fft.irfft(np.fft.rfft(x[c], m) * np.fft.rfft(h, m), m)[:L]; out[c] += y / (np.abs(y).max() + 1e-9) * np.abs(x[c]).max() * wet
    return out
def score(length, cuts, hits, title, mood):
    if np is None: sys.exit("the sound needs numpy: uv run --with numpy --with pillow --with imageio-ffmpeg finish.py …, or --mood none")
    n = int(length * RATE); m = np.zeros((2, n)); end = title if title else length
    if mood == "dark":
        for c in (0, 1): w = noise(n, 5 + c, 150, 900) * (.6 + .4 * np.sin(2 * np.pi * np.arange(n) / RATE * .11 + c * 1.7)); m[c] += w * .16 * swell(n, 1.5, 2)
        d = (tone(n, 36.7, 5, 2, .4) + .6 * tone(n, 55, 4, 3, .3)); put(m, d * (np.linspace(.35, 1, n) ** 1.4) * swell(n, 2, 1.5), 0, .26)
        for i, c in enumerate(cuts): put(m, braam((36.7, 34.6, 32.7, 41.2)[i % 4]) if i % 2 else boom(2.4, 40), c, .2 + .25 * (c / end) ** 2, .15 * (-1) ** i)
        for h in hits: r = int(1.6 * RATE); put(m, noise(r, 9, 300, 6000) * np.linspace(0, 1, r) ** 4, h - 1.6, .34); put(m, boom(), h, 1.0); put(m, braam(27.5, 3.2, 7), h, .55)
        if title: put(m, boom(4, 38), title, .9); put(m, braam(36.7, 3.4, 11), title, .4)
    elif mood == "drive":
        k = .46; t = 0
        while t < length - .5: put(m, boom(.5, 52), t, .5); put(m, noise(int(.08 * RATE), int(t * 99), 5000, 14000) * np.linspace(1, 0, int(.08 * RATE)) ** 2, t + k / 2, .16); put(m, tone(int(.2 * RATE), (55, 55, 65.4, 49)[int(t / k / 8) % 4], 3, 1, .5) * swell(int(.2 * RATE), .005, .15), t + k / 4, .3); t += k
        for h in list(cuts[1::2]) + list(hits): put(m, boom(2.2, 44), h, .6)
    elif mood == "calm":
        for i, c in enumerate(((130.8, 196, 246.9), (110, 164.8, 220), (87.3, 174.6, 261.6), (98, 196, 293.7)) * int(length / 16 + 1)): [put(m, tone(int(5 * RATE), f, 3, i * 5 + k, .22) * swell(int(5 * RATE), 1.4, 2.4), i * 4, .2, .3 * (k - 1)) for k, f in enumerate(c)]
    m = room(m); m = np.tanh(m / (np.percentile(np.abs(m), 99.8) + 1e-9) * .95) * .84; f = int(.8 * RATE); m[:, -f:] *= np.linspace(1, 0, f); return m
def font(size, serif=True):
    """A face with Korean letters, wherever this computer keeps one."""
    here = [os.path.expanduser(d) for d in ("~/.local/share/fonts", "~/.fonts", "/usr/share/fonts", "/usr/local/share/fonts", "/System/Library/Fonts", "/Library/Fonts", "~/Library/Fonts", "C:/Windows/Fonts")]
    for n in (["NotoSerifCJK*Bold*", "NotoSerifKR*Bold*", "NanumMyeongjo*Bold*", "AppleMyungjo*", "batang*"] if serif else []) + ["NotoSansCJK*Bold*", "NotoSansKR*Bold*", "NanumGothic*Bold*", "Pretendard*Bold*", "AppleSDGothicNeo*", "malgunbd*", "NotoSerifCJK*", "NanumMyeongjo*"]:
        for d in here:
            for p in sorted(glob.glob(os.path.join(d, "**", n), recursive=True)):
                if p.lower().endswith((".ttf", ".ttc", ".otf")): return ImageFont.truetype(p, size)
    print("no font with Korean letters found: the title uses the built-in one"); return ImageFont.load_default(size)
def card(size, title, sub, serif):
    """White letters, set wide, with a faint warm glow."""
    W, H = size; im = Image.new("RGB", size); s = int(H * .135); f, g = font(s, serif), font(int(H * .032), False); d = ImageDraw.Draw(im); gap = s * .22
    def line(t, f, y, gap, fill): w = sum(d.textlength(c, font=f) for c in t) + gap * (len(t) - 1); x = (W - w) / 2; [(d.text((x + sum(d.textlength(c, font=f) + gap for c in t[:i]), y), c, font=f, fill=fill)) for i, c in enumerate(t)]
    line(title, f, H * .5 - s * .75, gap, (236, 230, 220)); glow = im.filter(ImageFilter.GaussianBlur(H * .03)); im = Image.blend(im, Image.eval(glow, lambda v: min(255, int(v * 1.5))), .25); d = ImageDraw.Draw(im)
    if sub: line(sub, g, H * .5 + s * .62, H * .012, (150, 146, 140))
    return im
def heard(f):
    """Any sound file as two rows of numbers."""
    return np.frombuffer(subprocess.run([ffmpeg(), "-loglevel", "error", "-i", os.path.expanduser(f), "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4").reshape(-1, 2).T.astype(float)
def speak(m, lines):
    """Lays recorded lines over the music, which steps back while somebody speaks."""
    for f, at in lines:
        x = heard(f.strip()).mean(0); x *= .8 / max(1e-3, abs(x).max()); i = int(float(at) * RATE); x = x[:max(0, m.shape[1] - i)]; t = np.arange(m.shape[1]) / RATE; a, z = i / RATE, (i + len(x)) / RATE; m = m * (1 - .7 * np.clip(np.minimum((t - a + .4) / .4, (z + .6 - t) / .6), 0, 1)); m[:, i:i + len(x)] += x
    return np.clip(m, -1, 1)
def main():
    a = argparse.ArgumentParser(); a.add_argument("frames"); a.add_argument("out"); a.add_argument("--fps", type=float, default=24); a.add_argument("--title", default=""); a.add_argument("--sub", default=""); a.add_argument("--card", type=float, default=3.4); a.add_argument("--cuts", default=""); a.add_argument("--hits", default=""); a.add_argument("--mood", default="dark", choices=("dark", "calm", "drive", "none")); a.add_argument("--voice", default="", help="what is said and when: file.wav@second,file.wav@second"); a.add_argument("--music"); a.add_argument("--sans", action="store_true"); a.add_argument("--drop", default="", help="frames of weak shots to leave out: first-last,first-last"); o = a.parse_args(); nums = lambda s: [float(x) for x in s.split(",") if x.strip()]
    F = sorted(glob.glob(os.path.join(o.frames, "*.png")))
    if not F: sys.exit("no frames in " + o.frames)
    out = [(int(x.split("-")[0]), int(x.split("-")[-1])) for x in o.drop.split(",") if x.strip()]; F = [x for i, x in enumerate(F) if not any(p <= i <= q for p, q in out)]
    size = Image.open(F[0]).size; body = len(F) / o.fps; length = body + (o.card if o.title else 0)
    with tempfile.TemporaryDirectory() as t:
        with open(t + "/f.txt", "w") as w: w.write("".join(f"file '{os.path.abspath(x)}'\nduration {1 / o.fps}\n" for x in F))
        cmd = [ffmpeg(), "-y", "-loglevel", "error", "-r", str(o.fps), "-f", "concat", "-safe", "0", "-i", t + "/f.txt"]; v = f"[0:v]fps={o.fps},format=yuv444p,fade=t=in:d=0.6[a]"
        if o.title: card(size, o.title, o.sub, not o.sans).save(t + "/c.png"); cmd += ["-loop", "1", "-t", str(o.card), "-r", str(o.fps), "-i", t + "/c.png"]; v += f";[1:v]format=yuv444p,fade=t=in:st=0.25:d=0.9,fade=t=out:st={o.card - .7}:d=0.7[b];[a][b]concat=n=2:v=1[v]"
        else: v += f";[a]fade=t=out:st={max(0, body - .7)}:d=0.7[v]"
        k = 2 if o.title else 1; snd = []
        if o.music and not o.voice: cmd += ["-i", o.music]; snd = ["-map", f"{k}:a", "-af", f"afade=t=out:st={max(0, length - 1.2)}:d=1.2", "-shortest"]
        elif o.mood != "none" or o.voice:
            n = int(length * RATE); q = heard(o.music)[:, :n] * .7 if o.music else None; m = np.pad(q, ((0, 0), (0, n - q.shape[1]))) if o.music else score(length, nums(o.cuts), nums(o.hits), body if o.title else 0, o.mood) if o.mood != "none" else np.zeros((2, n))
            m = speak(m, [x.rsplit("@", 1) for x in o.voice.split(",") if x.strip()])
            with wave.open(t + "/s.wav", "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((m.T * 32767).astype("<i2").tobytes())
            cmd += ["-i", t + "/s.wav"]; snd = ["-map", f"{k}:a"]
        subprocess.run(cmd + ["-filter_complex", v, "-map", "[v]", *snd, "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", o.out], check=True)
    print(o.out, f"{length:.1f} s", size)
if __name__ == "__main__": main()
