#!/usr/bin/env python3
"""Cut a film from what people say. Needs ffmpeg and numpy; `words` fetches faster-whisper, `clean` sherpa-onnx.

    cut.py words talk.mp4 [--lang ko] [--names "모락, 김하늘"] [--model small]
        -> words/talk.json (every word with its time) and words/talk.md (the paper edit with everything in it)
    cut.py sync cam-a.mp4 cam-b.mp4 recorder.wav
        -> where each file starts in the first one; a sound file also as sound/recorder-on-cam-a.wav
    cut.py clean cam-a.mp4 [--keep 0.1] [--clear]
        -> sound/cam-a-clean.wav: the voice without hum, hiss and room noise, and what it measured before and after
    cut.py film paper.md out [--shape 9:16] [--draft] [--no-captions] [--lufs -14] [--pause 0.6] [--media C:/Users/me/Videos/talk]
        -> out/film.mp4, captions.srt, chapters.txt, edit.jsonl for FilmCraft

The paper edit is explained in references/own-footage.md.
"""
import argparse
import difflib
import importlib
import json
import os
import posixpath
import re
import shutil
import site
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

try:
    import numpy as np
except ImportError:  # reading and writing the paper edit works without it
    np = None

RATE = 48000
TICKS = 254016000000
STEP = 0.01  # the loudness curve has one value every 10 ms


def run(*args, **kw):
    done = subprocess.run([str(a) for a in args], capture_output=True, **kw)
    if done.returncode:
        sys.exit(f"{args[0]} failed: {done.stderr.decode('utf-8', 'replace')[-900:]}")
    return done.stdout


def need(module, package):
    """Import it, and fetch it first where it is missing."""
    try:
        return importlib.import_module(module)
    except ImportError:
        got = subprocess.run([sys.executable, "-m", "pip", "install", "-q", package], capture_output=True, text=True)
        if got.returncode:
            raise RuntimeError(f"{package} cannot be fetched: {(got.stderr.strip().splitlines() or ['pip failed'])[-1][:160]}")
        site.addsitedir(site.getusersitepackages())  # a folder made just now is not on the path yet
        importlib.invalidate_caches()
        return importlib.import_module(module)


def probe(path):
    info = json.loads(run("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,avg_frame_rate,color_transfer,color_space,pix_fmt:stream_disposition=attached_pic:stream_side_data=rotation:format=duration,format_name", "-of", "json", path))
    video = next((s for s in info["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    still = bool(re.search(r"image2|_pipe", info["format"].get("format_name", "")))
    out = {"length": float(info["format"].get("duration") or 0), "sound": any(s["codec_type"] == "audio" for s in info["streams"]), "still": still}
    if video:
        a, b = map(int, video["avg_frame_rate"].split("/"))
        w, h = video["width"], video["height"]
        if any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in video.get("side_data_list", [])):
            w, h = h, w
        # Everything is brought to the colours of HD video first. Phones film in HDR, photos and slides are RGB, old files say nothing.
        rgb, space = re.match(r"(rgb|bgr|gbr|pal|argb|abgr|gray)", video.get("pix_fmt", "")), video.get("color_space", "unknown")
        if video.get("color_transfer") in ("arib-std-b67", "smpte2084"):
            plain = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.6:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
        elif space == "bt709" and not rgb and "yuvj" not in video.get("pix_fmt", ""):
            plain = ""
        else:
            old = "" if rgb or space not in ("unknown", "reserved") else f"in_color_matrix={'bt709' if min(w, h) >= 720 else 'bt601'}:"
            plain = f"scale={old}out_color_matrix=bt709:out_range=tv,format=yuv420p,"
        out.update(size=(w, h), fps=a / b if a and b else 30, plain=plain)
    return out


def clock(t):
    return f"{int(t // 60)}:{t % 60:04.1f}" if t < 3600 else f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:04.1f}"


def seconds(text):
    """1:03.5, 63.5, 1:03,5, 63.5초, 1분 3초"""
    plain_text = re.sub(r"\s+", "", re.sub(r"초$", "", re.sub(r"(분|시간)\s*", ":", text.strip()))).replace(",", ".")
    if not re.fullmatch(r"(\d+:){0,2}\d*\.?\d*", plain_text) or not re.search(r"\d", plain_text):
        raise ValueError(f"`{text}` is not a time; write 1:03.5 or 63.5")
    t = 0.0
    for part in plain_text.split(":"):
        t = t * 60 + float(part or 0)
    return t


# ------------------------------------------------------------------ words
def cpus():
    """The CPUs this container really gets; the machine may show many more."""
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        n = min(n, max(1, round(int(quota) / int(period))))
    except (OSError, ValueError):
        pass
    return min(n, 8)


INVENTED = r"(시청해|구독|좋아요와|알림 ?설정|자막 ?제공|다음 ?(영상|시간)에|한글자막|Thank you for watching|Subtitles by)"  # what the recogniser writes into silence


def words(args):
    try:
        WhisperModel = need("faster_whisper", "faster-whisper").WhisperModel
    except (RuntimeError, ImportError) as why:
        sys.exit(f"No speech recognition here: {why}. Without the network, words with times cannot be made; ask the user for the captions file (srt) or a transcript with times.")
    folder, model = Path("words"), None
    folder.mkdir(exist_ok=True)
    # A model that has just read "음, 어" writes them down; otherwise it leaves them out without a sign.
    prompt = {"ko": "음, 그러니까 어, 그게 이제 저, 저희가 그, 뭐랄까. ", "en": "Um, so, uh, I, I mean, you know, like, er. "}.get(args.lang)

    def listen(pcm, start, gate=True):
        nonlocal model
        if model is None:
            try:
                model = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=cpus())
            except Exception as why:
                sys.exit(f"The speech model `{args.model}` cannot be loaded or fetched ({str(why)[:160]}). It needs the network once.")
        heard, _ = model.transcribe(pcm, language=args.lang, word_timestamps=True, vad_filter=gate, beam_size=args.beam, condition_on_previous_text=False,
                                    **({"initial_prompt": prompt, "hotwords": args.names or None} if gate else {"temperature": 0.0, "max_new_tokens": 200}))  # in noise, a prompt comes back as if it had been said
        new = []
        for piece in heard:
            if not gate and (piece.no_speech_prob > 0.6 or piece.avg_logprob < -0.9 or piece.compression_ratio > 2 or re.search(INVENTED, piece.text)):
                continue
            for w in piece.words:
                joins = new and w.start - new[-1][1] < 0.3 and (not w.word.startswith(" ") or re.fullmatch(r"(을|를|은|는|의|에|에서|로|으로|들|습니다|입니다|죠|요)[.,?!]?", w.word.strip()))
                if joins:  # " 시작한", " 건", " 을": a part of a word belongs to the one before
                    new[-1] = [new[-1][0], round(start + w.end, 2), new[-1][2] + w.word.strip(), new[-1][3]]
                else:
                    new.append([round(start + w.start, 2), round(start + w.end, 2), w.word.strip(), round(w.probability, 2)])
        return new

    for file in map(Path, args.files):
        store, info = folder / f"{file.stem}.json", probe(file)
        if not info["sound"]:
            print(f"{file} has no sound")
            continue
        length = info["length"]
        state = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {"file": str(file), "to": 0, "words": []}

        def load(start, long):
            return np.frombuffer(run("ffmpeg", "-v", "error", "-ss", start, "-t", long, "-i", file, "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", 1, "-ar", 16000, "-f", "s16le", "-"), np.int16).astype(np.float32) / 32768

        def save():
            store.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        while state["to"] < length - 0.3:
            start = state["to"]
            pcm = load(start, 600)
            if not len(pcm):
                break
            new, whole = listen(pcm, start), start + len(pcm) / 16000
            if whole < length - 1 and len(new) > 20:  # the last words may be cut in half: hear them again with the next ten minutes
                edge = max(range(len(new) - 15, len(new)), key=lambda i: new[i][0] - new[i - 1][1])
                state["to"], new = new[edge][0] - 0.1, new[:edge]
            else:
                state["to"] = whole
            state["words"] += new
            save()
            print(f"{file.name}: {clock(state['to'])} of {clock(length)}", flush=True)
        sound = Sound(file)
        if not state.get("again"):  # somebody far from the microphone: hear the gaps that are not silent once more, louder
            edges = [0.0] + [t for w in state["words"] for t in w[:2]] + [length]
            gaps = [(a, min(b, a + 24)) for a, b in zip(edges[::2], edges[1::2]) if b - a > 1.2 and sound.audible(a + 0.1, b - 0.1)]
            found = []
            while gaps:  # as many as fit into the half minute the recogniser hears at once
                tape, where, at = [], [], 0.0
                while gaps and at + gaps[0][1] - gaps[0][0] < 28:
                    a, b = gaps.pop(0)
                    pcm = load(a, b - a)
                    tape += [pcm * min(40, 0.5 / (np.abs(pcm).max() + 1e-6)) if len(pcm) else pcm, np.zeros(9600, np.float32)]
                    where.append((at, a, b))
                    at += len(pcm) / 16000 + 0.6
                new = listen(np.concatenate(tape), 0, gate=False)
                for begin, a, b in where:
                    here = [[round(w[0] - begin + a, 2), round(w[1] - begin + a, 2), *w[2:]] for w in new if a <= (w[0] + w[1]) / 2 - begin + a <= b]
                    beside = {plain(w[2]) for w in state["words"] if a - 1 < w[1] and w[0] < b + 1}
                    here = [w for w in here if plain(w[2]) not in beside]
                    said = [plain(w[2]) for w in here]
                    if len("".join(dict.fromkeys(said))) > 3 and len(set(said)) * 2 > len(said) and np.mean([w[3] for w in here]) > 0.5:
                        found += here
            state["words"], state["again"] = sound.placed(sorted(state["words"] + found)), True
            save()
            if found:
                print(f"{len(found)} more words in quiet places: {' '.join(w[2] for w in found)[:120]}")
        page = folder / f"{file.stem}.md"
        if page.exists():
            print(f"{page} is there already and stays as it is")
        else:
            page.write_text(paper(file, state["words"], sound), encoding="utf-8")
        print(f"{store}  {page}  {len(state['words'])} words")


def sentences(found):
    """One row per sentence; a sentence that runs on is parted where the speaker breathes."""
    rows, row = [], []
    for i, w in enumerate(found):
        row.append(w)
        gap = found[i + 1][0] - w[1] if i + 1 < len(found) else 9
        done = re.search(r"[.?!…]$|(니다|[어아예에해세네군까거든래]요|죠)[,.]?$", w[2]) and w[1] - row[0][0] > 1.2
        if done or gap > 1.5:
            rows.append(row)
            row = []
    rows += [row] if row else []
    out = []
    while rows:
        row = rows.pop(0)
        if row[-1][1] - row[0][0] > 14 and len(row) > 5:
            def good(i):
                near = abs((row[i][1] - row[0][0]) / (row[-1][1] - row[0][0]) - 0.5)
                return min(1, row[i + 1][0] - row[i][1]) + 0.5 * bool(re.search(r"(,|고|는데|은데|지만|니까|때문에|면서|려고)$", row[i][2])) - near * 1.2
            cut = max(range(1, len(row) - 2), key=good) + 1
            rows[:0] = [row[:cut], row[cut:]]
        else:
            out.append(row)
    return out


def paper(file, found, sound):
    out = [f"# {file.stem}", "", "| 이름 | 파일 | 맞춤 | 얼굴 | 색 |", "|---|---|---|---|---|", f"| A | {file} | | | |", "",
           "## 전체", "", "| 순서 | 파일 | 처음 | 끝 | 말 | 화면 |", "|---|---|---|---|---|---|"]
    last = 0
    for n, row in enumerate(sentences(found), 1):
        text = []
        for i, (a, b, word, sure) in enumerate(row):
            gap = a - (row[i - 1][1] if i else last)
            if 0.7 < gap < 30:
                text.append(f"({'소리' if sound.audible(a - gap + 0.1, a - 0.1) else '쉼'} {gap:.1f})")
            text.append(word + ("(?)" if sure < 0.35 else ""))
        last = row[-1][1]
        out.append(f"| {n} | A | {clock(row[0][0])} | {clock(row[-1][1])} | {' '.join(text)} | |")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ sound
class Sound:
    """One file's sound at 48 kHz stereo, on disk, with a loudness curve to find the quiet places in."""

    def __init__(self, path):
        self.tmp = tempfile.NamedTemporaryFile(prefix="cut-", suffix=".pcm")
        run("ffmpeg", "-y", "-v", "error", "-i", path, "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", 2, "-ar", RATE, "-f", "s16le", self.tmp.name)
        size = os.path.getsize(self.tmp.name) // 4
        self.pcm = np.memmap(self.tmp.name, np.int16, "r", shape=(size, 2)) if size else np.zeros((1, 2), np.int16)
        ends = [float(np.abs(self.pcm[::97, c].astype(np.float32)).mean()) + 1e-3 for c in (0, 1)]
        self.side = None if max(ends) < 5 * min(ends) else ends.index(max(ends))  # a microphone on one side only: use it for both ears
        hop = int(RATE * STEP)
        n = max(1, len(self.pcm) // hop)
        power = np.empty(n, np.float32)
        for i in range(0, n, 6000):  # a minute at a time
            block = self.piece(i * STEP, min(6000 * hop, max(hop, len(self.pcm) - i * hop))).mean(1)
            block = np.diff(block, prepend=block[:1])  # takes hum and rumble out of the measurement
            block = np.pad(block, (0, -len(block) % hop)).reshape(-1, hop)
            power[i:i + len(block)] = (block ** 2).mean(1)[:n - i]
        self.db = 10 * np.log10(power + 1e-3)
        real = self.db[self.db > 5] if (self.db > 5).sum() > 50 else self.db  # digital silence says nothing about the room
        self.floor, self.loud = np.percentile(real, 5), np.percentile(real, 95)
        self.voice = self.floor + max(6, (self.loud - self.floor) * 0.35)

    def at(self, a, b):
        i = int(max(0, a) / STEP)
        return self.db[i:max(i + 1, int(b / STEP))]

    def audible(self, a, b):
        """Something is there, even if it is far quieter than the main voice."""
        if not hasattr(self, "slow"):  # over a sixth of a second the noise of a room is even, and a far voice stands out of it
            self.slow = 10 * np.log10(np.convolve(10 ** (self.db / 10), np.ones(15) / 15, "same") + 1e-3)
            real = self.slow[self.slow > 5]
            self.calm = np.percentile(real, 5) if len(real) else 0.0
        return b > a and (self.slow[int(max(0, a) / STEP):int(b / STEP)] > self.calm + 4).sum() * STEP > 0.4

    def placed(self, words):
        """Words moved to where something is really heard: before a pause the recogniser likes to put a word into the silence."""
        for k, w in enumerate(words):
            there = np.flatnonzero(self.at(w[0], w[1]) > self.floor + 9)
            after = words[k + 1][0] if k + 1 < len(words) else len(self.db) * STEP
            if len(there) > 4 and ((there[-1] - there[0]) * STEP > 0.14 or after - w[1] < 0.3):
                first, last = w[0] + there[0] * STEP, w[0] + (there[-1] + 1) * STEP
                w[0], w[1] = round(first - 0.03, 2) if first - w[0] > 0.1 else w[0], round(last + 0.03, 2) if w[1] - last > 0.1 else w[1]
            elif after - w[1] > 0.3:
                later = np.flatnonzero(self.at(w[1], after) > self.floor + 9)
                if len(later) and after - (w[1] + later[0] * STEP) < 1.5:
                    w[0], w[1] = round(w[1] + later[0] * STEP - 0.03, 2), round(after, 2)
        return words

    def seam(self, left, right):
        """Where to cut between two words, and whether there is a pause to cut in. The recogniser's border is right to about 0.03 s;
        dips further away are mostly consonants inside a word, so only a real pause may draw the cut there."""
        t = (left[1] + right[0]) / 2
        lo, hi = max(t - 0.12, sum(left[:2]) / 2), min(t + 0.2, sum(right[:2]) / 2)
        first = int(lo / STEP)
        low, best, k = self.at(lo, hi) < self.voice, None, 0
        while k < len(low):
            end = k
            while end < len(low) and low[end]:
                end += 1
            if (end - k) * STEP >= 0.1:
                a, b = (first + k) * STEP, (first + end) * STEP
                away = max(0, a - t, t - b)
                if best is None or away < best[0]:
                    best = away, min(max(t, a + 0.03), b - 0.03)
            k = max(end, k + 1)
        if best:
            return best[1], True
        near = (np.arange(-2, 3) * STEP) + t
        return float(min(near, key=lambda x: self.at(x, x + STEP)[0] + 50 * abs(x - t))), False

    def tail(self, t, limit):
        """Where the voice has really died away after t."""
        for i in range(int(t / STEP), min(len(self.db), int(limit / STEP))):
            if (self.db[i:i + 5] < self.voice).all():
                return i * STEP
        return max(t, min(limit, t + 0.15))

    def head(self, t, limit):
        """Where the voice really begins before t."""
        for i in range(min(len(self.db) - 1, int(t / STEP)), max(0, int(limit / STEP)), -1):
            if (self.db[max(0, i - 5):i] < self.voice).all():
                return i * STEP
        return max(0, limit, t - 0.12)

    def piece(self, a, frames):
        i, want = round(a * RATE), frames
        out = np.zeros((want, 2), np.float32)
        lo, hi = max(0, i), min(len(self.pcm), i + want)
        if hi > lo:
            part = self.pcm[lo:hi]
            out[lo - i:hi - i] = part if self.side is None else part[:, [self.side] * 2]
        return out

    def room(self, frames):
        """The sound of the empty room, as long as wanted."""
        n = min(80, max(20, len(self.db) // 4))
        if len(self.db) <= n:
            return np.zeros((frames, 2), np.float32)
        windows = np.lib.stride_tricks.sliding_window_view(self.db, n).max(1)
        windows = np.where(windows < 5, 999, windows)  # digital silence is not a room
        tone = self.piece(windows.argmin() * STEP, int(n * STEP * RATE))
        fade = int(0.1 * RATE)
        up = np.sqrt(np.linspace(0, 1, fade))[:, None]
        out = np.zeros((frames + 2 * len(tone), 2), np.float32)
        for k, at in enumerate(range(0, frames + fade, len(tone) - fade)):
            part = tone[::-1].copy() if k % 2 else tone.copy()
            part[:fade] *= up
            part[-fade:] *= up[::-1]
            out[at:at + len(part)] += part
        return out[fade:fade + frames]


def channels(path):
    return int(run("ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path).split()[0])


def lufs(*source):
    """How loud it is to the ear."""
    told = subprocess.run([str(v) for v in ("ffmpeg", "-hide_banner", *source, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-")], capture_output=True, text=True).stderr
    heard = json.loads(told[told.rindex("{"):told.rindex("}") + 1])["input_i"]
    return -70.0 if heard == "-inf" else float(heard)


MODEL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speech-enhancement-models/dpdfnet2_48khz_hr.onnx"  # DPDFNet, Apache-2.0


CLEAR = "highpass=f=75,equalizer=f=260:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=0.9:g=2.5,acompressor=threshold=0.09:ratio=2.2:attack=12:release=180:makeup=1.3,alimiter=limit=0.89:level=0"


def clean(args):
    """Takes the noise away with a small speech model, a minute at a time, and leaves a little of the room. A good recording is left alone."""
    Path("sound").mkdir(exist_ok=True)
    engine = None

    def load_engine():
        sherpa = need("sherpa_onnx", "sherpa-onnx")
        model = Path.home() / ".cache" / "clawpod-video-studio" / MODEL.rsplit("/", 1)[1]
        if not model.exists():
            model.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(MODEL, f"{model}.part")
            os.replace(f"{model}.part", model)
        kind = sherpa.OfflineSpeechDenoiserDpdfNetModelConfig(model=str(model))
        return sherpa.OfflineSpeechDenoiser(sherpa.OfflineSpeechDenoiserConfig(model=sherpa.OfflineSpeechDenoiserModelConfig(dpdfnet=kind, num_threads=cpus())))

    for file in map(Path, args.files):
        if not probe(file)["sound"]:
            print(f"{file} has no sound")
            continue
        before, out = Sound(file), Path("sound", f"{file.stem}-clean.wav")
        gap = lambda s: s.loud - s.floor
        if args.clear or gap(before) >= 33:
            if not args.clear:
                print(f"{file}: the voice stands {gap(before):.0f} dB above the pauses, that is clean already. Nothing was taken out; use the file as it is, or `clean --clear` for a little more presence.")
                continue
            out = Path("sound", f"{file.stem}-clear.wav")
            run("ffmpeg", "-y", "-v", "error", "-i", file, "-vn", "-af", f"aresample=async=1:first_pts=0,{'pan=mono|c0=c%d' % before.side if before.side is not None else 'pan=mono|c0=0.5*c0+0.5*c1' if len(before.pcm.shape) > 1 and channels(file) > 1 else 'anull'},{CLEAR}", "-ac", 1, "-ar", RATE, out)
            print(f"{out}: less boom, more presence, loud and soft words closer together; 맞춤 `A +0`")
            continue
        if engine is None:
            try:
                engine = load_engine()
            except Exception as why:
                engine = False
                print(f"THE SPEECH MODEL IS MISSING ({str(why)[:160]}). ffmpeg's own filters did the work, which helps far less. Run it again when the network is there.")
        # the last step holds loud and soft words a little closer together
        finish = "highpass=f=75,acompressor=threshold=0.09:ratio=2.2:attack=12:release=180:makeup=1.3,alimiter=limit=0.89:level=0"
        if engine is False:
            hum = "".join(f"bandreject=f={f}:width_type=h:w=5," for f in (60, 120, 180, 240))  # Korean mains run at 60 Hz
            run("ffmpeg", "-y", "-v", "error", "-i", file, "-vn", "-af", f"{hum}afftdn=nr=18:nf=-38:tn=1,{finish}", "-ac", 1, "-ar", RATE, out)
        else:
            sink = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-af", finish, "-ar", str(RATE), str(out)], stdin=subprocess.PIPE)
            minute, lap, tail = 60 * RATE, RATE // 2, None
            for i in range(0, len(before.pcm), minute):
                x = before.piece(i / RATE, min(minute + lap, len(before.pcm) - i)).mean(1) / 32768
                y = np.asarray(engine.run(x, RATE).samples, np.float32)
                y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)] * (1 - args.keep) + x * args.keep
                if tail is not None:  # neighbouring minutes flow into each other
                    n = min(len(tail), len(y))
                    up = np.linspace(0, 1, n, dtype=np.float32)
                    y[:n] = y[:n] * up + tail[:n] * (1 - up)
                y, tail = y[:minute], y[minute:]
                sink.stdin.write(y.astype(np.float32).tobytes())
            sink.stdin.close()
            sink.wait()
        after = Sound(out)
        if gap(after) < gap(before) + 2:
            out.unlink()
            print(f"{file}: it did not get better ({gap(before):.0f} dB above the pauses before, {gap(after):.0f} after). Nothing was written; use the original, or `clean --clear`.")
        else:
            print(f"{out}: voice {gap(before):.0f} dB above the pauses before, {gap(after):.0f} dB after; 맞춤 `A +0`")


def envelope(sound, a=0.0, b=None):
    """Changes in loudness, 100 a second: the same in every microphone in the room."""
    db = sound.db[int(a / STEP):None if b is None else int(b / STEP)]
    db = np.clip(db, sound.floor, None)
    rise = np.diff(db, prepend=db[:1])
    return (rise - rise.mean()) / (rise.std() + 1e-6)


def shift(x, y):
    """How far y has to move right to lie on x, and how clearly."""
    n = 1 << (len(x) + len(y)).bit_length()
    c = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(y, n)), n)
    best = int(c.argmax())
    peak = c[best]
    c[max(0, best - 30):best + 30] = 0
    return best - n if best > n // 2 else best, peak / (np.abs(c).max() + 1e-9)


def sync(args):
    for file in args.files:
        if not probe(file)["sound"]:
            sys.exit(f"{file} has no sound, so it cannot be placed by sound. Find the same movement in both pictures and write the seconds into 맞춤.")
    base = Path(args.files[0])
    a = Sound(base)
    whole = envelope(a)
    for file in map(Path, args.files[1:]):
        b = Sound(file)
        lag, clear = shift(whole, envelope(b))
        start = lag * STEP

        def fine(t):
            """The offset around second t of b, to a thousandth of a second."""
            x = a.piece(start + t - 0.5, RATE * 11).mean(1)
            y = b.piece(t, RATE * 10).mean(1)
            x, y = (np.diff(np.abs(np.convolve(v, np.ones(24) / 24, "same")[::12]), prepend=0) for v in (x, y))
            k, sure = shift(x, y)
            return start - 0.5 + k * 12 / RATE, sure
        lo, hi = max(0, -start), min(len(b.db) * STEP, len(a.db) * STEP - start)
        spots = [(t, *fine(t)) for t in np.linspace(lo + 1, max(lo + 1, hi - 11), 9)]
        good = [(t, o) for t, o, sure in spots if sure > 1.1 and abs(o - start) < 0.4]
        drift, offset = 0.0, start
        if len(good) > 1:
            t, o = map(np.array, zip(*good))
            keep = np.abs(o - np.median(o)) < 0.15
            if keep.sum() > 2 and np.ptp(t[keep]) > 120:
                drift, offset = np.polyfit(t[keep], o[keep], 1)
            else:
                offset = float(np.median(o))
        note = "" if clear > 1.3 else "  NOT SURE: look at a clap or a mouth before trusting it"
        print(f"{file}: starts at {base.name} {offset:+.3f} s, runs apart by {drift * 3600 * 1000:.0f} ms an hour{note}")
        if "size" not in probe(file):
            Path("sound").mkdir(exist_ok=True)
            out = f"sound/{file.stem}-on-{base.stem}.wav"
            place = f"adelay={round(offset * 1000)}:all=1" if offset >= 0 else f"atrim=start={-offset:.4f},asetpts=PTS-STARTPTS"
            tempo = f"aresample={RATE},asetrate={RATE / (1 + drift):.4f},aresample={RATE}," if abs(drift) > 2e-6 else ""
            run("ffmpeg", "-y", "-v", "error", "-i", file, "-af", f"{tempo}{place},apad", "-t", probe(base)["length"], "-ar", RATE, out)
            print(f"  {out}: as long as {base.name}, 맞춤 `A +0`")


# ------------------------------------------------------------------ the paper edit
def cell(text):
    """Table text as people and editors write it: <del> and ~one~ are strikes too, **bold** is only bold."""
    text = re.sub(r"</?(?:del|s|strike)>", "~~", text.strip())
    text = re.sub(r"(?<![~\w%])~(?=[^\s~])([^~|]*[^\s~])~(?![~\w])", r"~~\1~~", text)
    return re.sub(r"~~\s*~~", " ", text).replace("\\|", "|")


def bare(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def read_paper(path):
    tables, chapter, head = {"sources": [], "rows": [], "board": {}}, None, None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("## "):
            chapter, head = line[3:].strip(), None
        if not line.lstrip().startswith("|"):
            head = None if not line.strip() else head
            continue
        cells = [cell(c) for c in re.split(r"(?<!\\)\|", re.sub(r"^\||\|$", "", line.strip()))]
        if head is None:
            head = [bare(c) for c in cells]
            if head[0] == "판짜기" and len(cells) > 1 and cells[1]:
                sys.exit(f"{path}: the table 판짜기 starts with the line `| 판짜기 | |`")
        elif not all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            row = dict(zip(head, cells + [""] * len(head)))
            if head[0] == "판짜기":
                tables["board"][bare(cells[0])] = cells[1] if len(cells) > 1 else ""
            elif "처음" in head:
                row = {k: v if k == "자막" else bare(v) for k, v in row.items()}
                row["label"], row["chapter"], chapter = row.get("순서") or str(len(tables["rows"]) + 1), chapter, None
                tables["rows"].append(row)
            elif "이름" in head and "파일" in head:
                tables["sources"].append({k: bare(v) for k, v in row.items()})
    if not tables["rows"] or not tables["sources"]:
        sys.exit(f"{path}: needs a table with 이름 | 파일 and one with 파일 | 처음 | 끝 | 말 | 화면")
    return tables


def plain(text):
    return re.sub(r"[\W_]+", "", text).lower()


def marks_off(text):
    """Without the notes the transcript carries: (쉼 1.2), (소리 0.9), (?)"""
    return re.sub(r"\((?:쉼|소리) [\d.]+\)|\(\?\)", " ", text)


def spoken(text, found):
    """What stays of the words that were heard, the written words with their times, written words nobody said, and how much of the two is alike."""
    tokens = []
    for i, part in enumerate(re.split(r"~~(.+?)~~", marks_off(text))):
        tokens += [(t, bool(i % 2)) for t in part.split() if plain(t) or not i % 2]
    letters = [(c, k) for k, (t, _) in enumerate(tokens) for c in plain(t)]
    heard = [(c, k) for k, w in enumerate(found) for c in plain(w[2])]
    match = difflib.SequenceMatcher(None, [c for c, _ in heard], [c for c, _ in letters], autojunk=False)
    votes, times = [[] for _ in found], [[] for _ in tokens]
    for kind, a, b, c, d in match.get_opcodes():
        for n in range(a, b):
            j = c + (n - a) * (d - c) // max(1, b - a)
            k = letters[j][1] if d > c else None
            votes[heard[n][1]].append(k is not None and not tokens[k][1])
            if k is not None:
                times[k].append(heard[n][1])
    keep = [sum(v) * 2 > len(v) if v else True for v in votes]
    shown, extra = [], []
    for k, (t, struck) in enumerate(tokens):
        if struck:
            continue
        hits = [w for w in times[k] if keep[w]]
        if plain(t) and not hits:
            extra.append(t)
        if hits:
            shown.append([found[hits[0]][0], found[hits[-1]][1], t])
        elif plain(t):
            shown.append([None, None, t])
        elif shown:
            shown[-1][2] += " " + t
    if not any(w[0] is not None for w in shown):
        return keep, [], extra, match.ratio()
    # words the recogniser missed share the time of the word before them, the first ones that of the word after
    k = 0
    while k < len(shown):
        end = k + 1
        while end < len(shown) and shown[end][0] is None:
            end += 1
        if shown[k][0] is None:  # only at the very start
            a, b, end = shown[end][0], shown[end][1], end + 1
        else:
            a, b = shown[k][0], shown[k][1]
        size = sum(len(w[2]) for w in shown[k:end])
        for w in shown[k:end]:
            w[0], w[1], a = round(a, 3), round(a + (b - a) * len(w[2]) / size, 3), a + (b - a) * len(w[2]) / size
            size -= len(w[2])
        k = end
    return keep, shown, extra, match.ratio()


def spans(found, keep, sound, pause):
    """Stretches of the recording to play, cut in the quiet between words, long pauses taken down; and the places where there was no quiet."""
    out, rough, n = [], [], len(found)

    def seam(i):
        t, quiet = sound.seam(found[i], found[i + 1])
        if not quiet:
            rough.append((t, f"{found[i][2]} | {found[i + 1][2]}"))
        return t
    for i in range(n):
        if not keep[i]:
            continue
        a, b = found[i][:2]
        before = found[i - 1] if i and found[i - 1][1] <= a + 0.05 else None
        after = found[i + 1] if i + 1 < n else None
        if i == 0 or not keep[i - 1]:
            if before and a - before[1] < 0.35:
                a = seam(i - 1)
            else:
                a = sound.head(a + 0.05, max(before[1] if before else a - 0.5, a - 0.4)) - 0.09
            out.append([max(0, a), None])
        if i == n - 1 or not keep[i + 1]:
            if after and after[0] - b < 0.35:
                out[-1][1] = seam(i)
            else:
                limit = after[0] if after else b + 0.6
                out[-1][1] = min(sound.tail(b - 0.05, min(limit, b + 0.5)) + 0.16, max(limit, b))
        elif after and after[0] - b > pause:
            stop, go = sound.tail(b - 0.05, min(after[0], b + 0.5)) + 0.16, sound.head(after[0], max(b, after[0] - 0.4)) - 0.12
            if go - stop > 0.15:
                out[-1][1] = stop
                out.append([go, None])
    return [s for s in out if s[1] and s[1] - s[0] > 0.05], rough


def screen(text, sources):
    """`B`, `115%`, `매장 3.0`, `매장 3.0-5.5`, `S+A`, `얼굴 60 30`, `이름: 김하늘 / 모락 대표`, `제목: …`, several with commas"""
    out = {"scale": None, "cover": None, "file": None, "name": None, "title": None, "beside": None, "face": None}
    parts = []
    for part in filter(None, (p.strip() for p in text.split(","))):
        known = re.match(r"(이름|제목)\s*:|얼굴 ", part) or re.fullmatch(r"\d+\s*%", part) or re.split(r"[\s+]", part)[0] in sources
        if parts and not known and re.match(r"(이름|제목)\s*:", parts[-1]):
            parts[-1] += ", " + part  # a comma inside a title
        else:
            parts.append(part)
    for part in parts:
        if m := re.match(r"(이름|제목)\s*:\s*(.+)", part):
            out["name" if m[1] == "이름" else "title"] = [t.strip() for t in m[2].split(" / ")]
            continue
        if m := re.match(r"얼굴\s+([\d.]+)\D+([\d.]+)", part):
            out["face"] = (float(m[1]) / 100, float(m[2]) / 100)
            continue
        if m := re.search(r"(\d+)\s*%", part):
            out["scale"], part = int(m[1]) / 100, part.replace(m[0], "").strip()
        if "+" in part and all(p.strip() in sources for p in part.split("+")):
            out["file"], out["beside"] = (p.strip() for p in part.split("+"))
        elif part in sources and not sources[part]["free"]:
            out["file"] = part
        elif m := re.fullmatch(r"(.+?)(?:\s+(\d[\d:.,]*)(?:\s*[-–~]\s*(\d[\d:.,]*))?)?", part):
            if m[1] in sources:
                out["cover"] = (m[1], seconds(m[2] or "0"), seconds(m[3]) if m[3] else None)
            elif part:
                raise ValueError(f"화면 `{part}`: no file is called `{m[1]}`; names are {', '.join(sources)}")
    return out


# ------------------------------------------------------------------ captions
def wide(text):
    """How wide a line is, counted in Korean letters."""
    return sum(1 if ord(c) > 0x2000 else 0.32 if c in " .,'!:;|·" else 0.6 for c in text)


ENDED = r"([.?!…][\"”’')]*|(?:니다|[어아예에해세네군까거든래]요|죠)[,\"”’')]*)$"
NEVER = 40  # a border inside one thought
AFTER_ONE = "이 그 저 이런 그런 저런 어떤 어느 무슨 모든 각 새 헌 첫 한 두 세 네 석 넉 다섯 여섯 일곱 여덟 아홉 열 몇 여러 약 총 제 내 네 우리 저희 맨 매 온".split()
BEFORE_VERB = "안 못 잘 더 덜 너무 너무너무 정말 진짜 참 제일 가장 아주 매우 많이 꼭 다시 또 되게 엄청 굉장히 훨씬 좀 조금 막 딱 그냥 이미 아직 벌써 계속 자주 항상 늘 바로 직접 서로 함께 같이 거의".split()
OPENS = "뭐 아 어 음 자 그래서 그리고 그런데 근데 하지만 그러니까 그러면 그럼 왜냐하면 특히 그때 그러나 반면 대신 또한 사실 만약".split()
SMALL = "a an the of to in on at for with and or my your his her our their its this that these those is was are were be been i we you he she it not no very so as by from into who which when".split()


def letter_end(word):
    """The closing consonant of the last Korean letter: 4 is ㄴ, 8 is ㄹ."""
    return (ord(word[-1]) - 0xAC00) % 28 if word and "가" <= word[-1] <= "힣" else -1


def border(a, b):
    """What it costs to part these two neighbouring words. Low after a sentence, a clause, a particle; high inside a phrase."""
    if re.search(ENDED, a):
        return -8
    if re.fullmatch(r"\W*(뭐|아|어|음|막|그|네|자)\W*", a):
        return 14  # a small sound leads into what follows
    if re.search(r"[,:;][\"”’')]*$", a):
        return 0
    x, y = re.sub(r"[^\w%]", "", a), re.sub(r"^\W+", "", b)
    if not x or not y:
        return 8
    if re.match(r"[\"“‘']", b):
        return 0
    if re.search(r"[\"”’']$", a) and re.match(r"(라고|이라고|라는|이라는|하고|하는)", y):
        return NEVER
    if re.search(r"[A-Za-z]$", x) and re.match(r"[A-Za-z]", y):
        return 16 if x.lower() in SMALL else 2 if y.lower() in ("and", "but", "that", "when", "who", "because", "which", "so") else 5 if y.lower() in SMALL else 9
    be = r"(하|해|했|할|한|합|되|돼|됐|될|된|됩)"
    tight = [
        (r"고$", r"(싶|있|계[시신셨]|말[았겠]|나[서면니]|났|봤|보니)"),
        (r"[아어여해워와려겨켜져혀쳐춰줘봐써러라가내대배]$", r"(보[고았면니세려는]|봤|봐|볼|본|주[고시세신셨는면]|줬|줘|줄|준|버[리렸려린]|놓|놨|두[고었]|뒀|있[는었습어고을]|드[리렸려린]|내[고었]|냈|낸|졌|지[고는]|왔|오[고는]|갔|가[고는])"),
        (r"야$", be), (r"게$", r"(되|돼|됐|된|될|됩|하[고는시세]|해|했|한|할|만들|보[이였])"), (r"지[는도를]?$", r"(않|못|말|마[세시])"),
        (r"(려고|고자|기로|뻔|척|체|듯|[다라자냐]고)$", be), (r"기$", r"(때문|위|전|시작|좋|쉽|힘들|어렵|싫|바라)"),
        (r"^(수|적)[이가도는밖에]*$", r"(있|없)"), (r"^(줄|줄은|줄도)$", r"(알|몰|아[는시])"), (r"(것|거|게|건)$", r"(같|아니|이)"),
        (r"^\d[\d,.]*$", r"\w"), (r"\d$", r"(번|개|명|분|년|월|일|시|초|원|만|억|천|퍼센트|기|회|살|배|장|편|주|곳)"), (r"(하고|이랑|랑|와|과)$", r"(같이|함께)"), (r"[도만]$", r"(안|못|없)"), (r".", r"(그런지|그런가|그런데도)$"),
    ]
    if any(re.search(p, x) and re.match(q, y) for p, q in tight):
        return NEVER
    modifies = re.search(r"(하는|되는|있는|없는|가는|오는|보는|주는|받는|쓰는|만드는|나는|드는|아는|사는|먹는|같은|좋은|많은|높은|낮은|작은|짧은|젊은|싶은|받은|찾은|얻은|읽은|들은|앉은|깊은|넓은|남은|적은|않은|던|의)$", x)
    closes = letter_end(x)
    if (modifies or closes in (4, 8)) and x[-1] not in "을를" and re.match(r"(수[가는도를밖]?|것|거|게|건|걸|겁|줄|때|데|적|만큼|대로|뿐|채|척|체|듯|뻔|지|동안|중|덕분|때문|정도|다음|분|쪽|바|셈|리|김에|텐|터|차)([가-힣]{0,5})$", y):
        return NEVER
    if x in ("안", "못"):
        return NEVER
    if x in ("제가", "저는", "저도", "내가", "나는", "나도", "저희가", "저희는", "저희도", "저로서는", "저로서도", "우리가", "우리는", "이게", "그게", "이거", "그거"):
        return 12  # a small subject belongs to what it does
    if re.search(r"(번도|하나도|아무도|전혀|별로|절대|절대로)$", x):
        return 18
    if re.search(r"^(때|뒤에?|후에?|전에|동안|다음에?|아니라|만에)$", x):
        return 2
    if re.search(r"(에|에서|로|으로)$", x) and re.match(r"(가[서고는]|간|갔|갈|오[고는]|와서|왔|온|있[는었고]|앉|나와|나가|들어)", y):
        return 14
    if x in AFTER_ONE:
        return 24
    if x in BEFORE_VERB:
        return 18
    if x.endswith("의"):
        return 14
    if modifies:
        return 13 if x in ("같은", "좋은", "많은", "높은", "낮은", "작은", "짧은", "젊은", "깊은", "넓은") else 8
    if y in OPENS:  # a new thought
        return -2
    if re.search(r"(에서|에게|한테|께서|으로|까지|부터|보다|처럼|마다|밖에|이나|이랑|하고)$", x):
        return 4
    if re.search(r"(고|며|면|서|니까|데|지만|려고|도록|거나|다가|자마자|든지|더니|요)$", x) and len(x) > 1:
        return 1
    if x[-1] in "을를":
        return 12 if re.search(r"[는은던]$", y) else 7
    if len(x) > 1 and x[-1] in "은는":
        return 4
    if len(x) > 1 and x[-1] in "이가에도만와과로께":
        return 5
    if re.match(be + r"[가-힣]|(아니|아닌|가는|간|갈|오는|온|나는|난|날|드린|드릴)", y):
        return 20
    if closes == 8 and x not in ("오늘", "내일", "서울", "매일", "사실", "정말"):
        return 14
    return 10


def laid(words, room, lines):
    """The words in one line, or in two that are each a phrase: (cost, text), or None when they do not fit."""
    text = " ".join(words)
    if wide(text) <= room or len(words) == 1:
        return 0, text
    best = None
    if lines > 1:
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:])
            if max(wide(a), wide(b)) <= room:
                cost = max(0, border(words[k - 1], words[k])) + abs(wide(a) - wide(b)) / room * 8 + (4 if min(wide(a), wide(b)) < 3.5 else 0)
                if best is None or cost < best[0]:
                    best = cost, f"{a}\n{b}"
    return best


def caption_lines(shown, room, lines=1):
    """Captions that are each a phrase, long enough to read. shown: [[from, to, word], …]"""
    n = len(shown)
    best = [(0, 0, "")] + [(1e9, 0, "")] * n
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            words = [w[2] for w in shown[i:j]]
            fits = laid(words, room, lines)
            if fits is None:
                break
            cost = best[i][0] + 5 + fits[0] + 14 * sum(bool(re.search(ENDED, w)) for w in words[:-1])
            lasts = (shown[j][0] if j < n else shown[j - 1][1] + 0.3) - shown[i][0]
            if lasts < 1.1:
                cost += 14 + 40 * (1.1 - lasts)
            cost += max(0, lasts - 6) * 4 + max(0, 0.4 - wide(" ".join(words)) / room) * 25
            if j < n:
                cost += border(words[-1], shown[j][2]) * 1.6 - min(0.6, shown[j][0] - shown[j - 1][1]) * 14
            if cost < best[j][0]:
                best[j] = cost, i, fits[1]
    out, j = [], n
    while j:
        cost, i, text = best[j]
        out.insert(0, [shown[i][0], shown[j - 1][1], text])
        j = i
    return out


# ------------------------------------------------------------------ where things stand
def layout(W, H, board, slide=None):
    """Places for picture, headline, band, name and captions, in pixels. Upright: apps cover the top 230 and the bottom 430 of 1920."""
    u, phone = min(W, H) / 1080, H / W > 1.5
    place = {"u": u, "phone": phone, "colour": "#14161C", "accent": "#FFD23F", "band": None, "head": [], "pic": (0, 0, W, H), "corner": board.get("이름 자리") or "왼쪽 아래"}
    colours = lambda key: re.findall(r"#[0-9a-fA-F]{6}", board.get(key, ""))
    place["colour"], place["accent"] = (colours("바탕") or [place["colour"]])[0], (colours("강조색") or [place["accent"]])[0]
    place["em"], place["room"], place["lines"] = (78, 11.8, 2) if phone else (60, 15, 2) if W <= H * 1.2 else (54, 27, 1)
    foot = 430 if phone else 64
    if board.get("머리글"):
        lines = [(bare(t).strip(), "**" in t) for t in board["머리글"].split(" / ")]
        size = min(fitted(t, (100 if phone else 76) * u, W * 0.86) for t, _ in lines)
        top = (230 if phone else 46) * u
        place["head"] = [(t, bright, top + (k + 0.5) * size * 1.22, size) for k, (t, bright) in enumerate(lines)]
        start = round((top + len(lines) * size * 1.22 + 34 * u) / 2) * 2
        place["pic"] = (0, start, W, round((1290 * u - start) / 2) * 2 if phone else H - start)
        if phone:
            foot, place["room"] = 370, 11  # two lines of captions right under the picture
            if slide:  # slide, captions, speaker: from top to bottom
                high = round(W * slide / 2) * 2
                place["pic"], place["rest"] = (0, start, W, high), start + high + round(place["em"] * u * 3.3 / 2) * 2
                foot = (H - place["rest"]) / u + place["em"] * 0.3
    if m := re.search(r"(\d+)\s*%", board.get("띠", "")):
        x, y, w, h = place["pic"]
        high = round(h * int(m[1]) / 100)
        place["band"] = (x, y + h - high, w, high, (colours("띠") or [place["colour"]])[0], (colours("띠") + [None, None])[1])
        if not place["head"] or not phone:
            foot = max(foot, (H - y - h + (high - place["em"] * u * 1.35 * place["lines"]) / 2) / u)
    if m := re.search(r"\d+", board.get("자막 크기", "")):
        place["em"], place["room"] = place["em"] * int(m[0]) / 100, place["room"] * 100 / int(m[0])
    place["foot"] = foot * u
    bottom = place["band"][1] if place["band"] else place["pic"][1] + place["pic"][3]
    over = H - place["foot"] - place["em"] * u * 1.4 * place["lines"]  # the upper edge of the captions
    place["name"] = (place["pic"][1] + 60 * u, min(bottom, over) - 40 * u)
    return place


def boxes(p, sources, W, H, place):
    """What one piece shows and where: (file, second in it, box, closer, face)"""
    def inside(s, t):
        return t - (s["offset"] if s["base"] != s["name"] else 0)
    if p["colour"]:
        return []
    if p["cover"]:
        s = sources[p["cover"][0]]
        return [(s, p["cover"][1], place["pic"], p["scale"] if p["scale"] > 1.2 else 1, None)]
    s = sources[p["file"] or p["source"]]
    if "size" not in s:
        sys.exit(f"row {p['row']}: {s['name']} is only sound; give the row a picture in 화면")
    x, y, w, h = place["pic"]
    if not p["beside"]:
        return [(s, inside(s, p["in"]), place["pic"], p["scale"], p["face"])]
    o, shape = sources[p["beside"]], s["region"][3] / s["region"][2]
    if place["phone"]:  # slide above, the speaker below it down to the edge
        slide = (x, y, w, round(w * shape / 2) * 2)
        low = place.get("rest", y + slide[3])
        rest = (0, low, W, H - low)
    else:
        w1 = round(w * (0.76 if w > h * 1.2 else 1) / 2) * 2
        h1 = min(h, round(w1 * shape / 2) * 2)
        slide = (x, y + (h - h1) // 2 if w1 < w else y, w1, h1)
        rest = (x + w1, slide[1], w - w1, h1) if w1 < w else (x, y + h1, w, h - h1)
    return [(s, inside(s, p["in"]), slide, 1, None), (o, inside(o, p["in"]), rest, 1, p["face"])]


def view(s, box, scale, face):
    """The part of the original picture, in its own pixels, that fills the box."""
    cx, cy, cw, ch = s["region"]
    k = max(box[2] / cw, box[3] / ch) * scale
    vw, vh = box[2] / k, box[3] / k
    fx, fy = face or s["face"]
    x = min(max(fx * s["real"][0] - vw / 2, cx), cx + cw - vw)
    loose = scale > 1 or ch * k > box[3] * 1.2
    y = min(max(fy * s["real"][1] - vh * 0.38, cy), cy + ch - vh) if loose else cy + (ch - vh) / 2
    return x, y, vw, vh


def fitted(text, size, room):
    """The letter height that keeps a title inside the frame."""
    return min(size, room / max(1, wide(text)))


# ------------------------------------------------------------------ the film
def setup(tables, root):
    """The files of the first table: size, place in time, crop, colour."""
    sources, music = {}, None
    for row in tables["sources"]:
        name, path = row["이름"], root / row["파일"]
        if not path.exists():
            sys.exit(f"{name}: there is no file {path}")
        info = probe(path)
        info.update(path=path, rel=row["파일"], name=name, base=name, offset=0.0, lut=root / row["색"] if row.get("색") else None, free=True)
        if info["lut"] and not info["lut"].exists():
            sys.exit(f"{name}: there is no file {info['lut']}")
        if "size" in info:
            info["real"] = info["size"]
            if m := re.match(r"(\d+)\s*[x×]\s*(\d+)", row.get("크기", "")):
                info["real"] = (int(m[1]), int(m[2]))
            crop = [float(v) / 100 for v in re.findall(r"[\d.]+", row.get("자르기", ""))]
            crop = crop if len(crop) == 4 and crop[2] and crop[3] else [0, 0, 1, 1]
            w, h = info["real"]
            info["region"] = (crop[0] * w, crop[1] * h, min(crop[2], 1 - crop[0]) * w, min(crop[3], 1 - crop[1]) * h)
            face = [float(v) / 100 for v in re.findall(r"[\d.]+", row.get("얼굴", ""))]
            info["face"] = (face + [crop[0] + crop[2] / 2, crop[1] + crop[3] * 0.38][len(face):])[:2]
        fit = row.get("맞춤", "")
        if fit == "전체":
            music = info
        elif m := re.match(r"(\S+)\s*([+-][\d.]+)$", fit):
            info.update(base=m[1], offset=float(m[2]), free=False)
        elif fit:
            sys.exit(f"{name}: 맞춤 is a name and seconds, `A +12.48`, or `전체` for music, not `{fit}`")
        sources[name] = info
    voices = {}
    for s in list(sources.values()):
        if s["base"] != s["name"]:
            if s["base"] not in sources:
                sys.exit(f"맞춤 of {s['name']}: there is no file {s['base']}")
            sources[s["base"]]["free"] = False
            if "size" not in s:
                voices[s["base"]] = s  # a sound file takes the place of the camera's sound
    return sources, voices, music


def film(args):
    page, out = Path(args.paper), Path(args.out)
    root, tables = page.parent, read_paper(page)
    out.mkdir(parents=True, exist_ok=True)
    board = tables["board"]
    sources, voices, music = setup(tables, root)
    pictures = [s for s in sources.values() if "size" in s]
    used = {r["파일"] for r in tables["rows"]}
    fps = next((s["fps"] for s in pictures if s["name"] in used and not s["still"]), 30)
    fps = min((23.976, 24, 25, 29.97, 30, 50, 59.94, 60), key=lambda f: abs(f - fps))
    fps = fps / 2 if fps > 31 else fps
    rate = {23.976: 24000 / 1001, 29.97: 30000 / 1001}.get(round(fps, 3), fps)
    shape = args.shape or board.get("모양")
    if shape:
        a, b = (int(v) for v in re.findall(r"\d+", shape)[:2])
        W, H = (1080, round(1080 * b / a / 2) * 2) if a <= b else (round(1080 * a / b / 2) * 2, 1080)
    else:
        w, h = next((s["region"][2:] for s in pictures if s["name"] in used), pictures[0]["region"][2:] if pictures else (1920, 1080))
        k = max(1080 / min(w, h), 1) if min(w, h) < 1080 else 1  # titles and captions need a full-size frame
        k = min(k, 1920 / max(w, h))
        W, H = round(w * k / 2) * 2, round(h * k / 2) * 2
    beside = [re.split(r"[+,]", r["화면"])[0].strip() for r in tables["rows"] if re.match(r"[^,:]+\+", r.get("화면", ""))]
    slide = next((s["region"][3] / s["region"][2] for s in pictures if s["name"] in beside), None)
    place = layout(W, H, board, slide)
    if args.letters:
        place["room"] = args.letters

    sounds, heard, notes = {}, {}, []

    def sound_of(name):
        s = voices.get(name, sources[name])
        if name not in sounds:
            sounds[name] = Sound(s["path"])
        return sounds[name], (s["offset"] if name in voices else 0.0)

    def has_sound(name):
        return name in voices or sources[name]["sound"]

    def words_of(name):
        if name not in heard:
            names = [sources[name]["path"].stem] + ([voices[name]["path"].stem] if name in voices else [])
            for folder in (root / "words", root, Path("words")):
                for stem in names:
                    if (folder / f"{stem}.json").exists():
                        move = voices[name]["offset"] if name in voices and stem == names[-1] else 0
                        heard[name] = [[a + move, b + move, w, p] for a, b, w, p in json.loads((folder / f"{stem}.json").read_text(encoding="utf-8"))["words"]]
                        return heard[name]
            raise ValueError(f"no words for {name}: run `cut.py words {sources[name]['rel']}` first")
        return heard[name]

    # Pieces: what plays when. Lengths are whole frames, so picture and sound never drift apart.
    pieces, captions, chapters, texts, jumps, busy, rough, taken = [], [], [], [], [], [], [], []
    now, punched, since = 0, False, 0

    def cut_row(row):
        """The stretches one row plays, the words to show, what is on screen."""
        name, note, label = row["파일"], screen(row.get("화면", ""), sources), row["label"]
        colour = bool(re.fullmatch(r"#[0-9a-fA-F]{6}", name))
        if not colour and name not in sources:
            raise ValueError(f"no file is called `{name}`; names are {', '.join(sources)}")
        a, b = seconds(row["처음"] or "0"), seconds(row["끝"])
        if b <= a:
            raise ValueError(f"끝 ({row['끝']}) does not come after 처음 ({row['처음']})")
        if colour:
            return name, note, True, [[a, b]], []
        long = sources[name]["length"]
        if a >= long and not sources[name].get("still"):
            raise ValueError(f"{name} is only {clock(long)} long")
        if b > long + 0.3 and not sources[name].get("still"):
            notes.append(f"row {label}: {name} ends at {clock(long)}, before {row['끝']}")
            b = long
        text = row.get("말", "")
        if not plain(marks_off(text)):
            return name, note, False, [[a, b]], []
        if not has_sound(name):
            raise ValueError(f"{name} has no sound to cut words from; add its recorder with 맞춤 `{name} +0`, or leave 말 empty")
        every = words_of(name)
        inside = [i for i, w in enumerate(every) if a - 0.15 <= (w[0] + w[1]) / 2 <= b + 0.15]
        found = every[inside[0]:inside[-1] + 1] if inside else []
        if not found:
            raise ValueError(f"no words were heard in {name} between {row['처음']} and {row['끝']}")
        keep, shown, extra, alike = spoken(text, found)
        if not any(keep) or not shown:
            notes.append(f"row {label}: everything in it is struck, so it is left out")
            return name, note, False, [], []
        if alike < 0.5:
            notes.append(f"row {label}: CHECK THE TIMES. The text says \"{bare(text)[:40]}\", but at {row['처음']}–{row['끝']} this was heard: \"{' '.join(w[2] for w in found)[:60]}\"")
        elif extra:
            notes.append(f"row {label}: {', '.join(extra)}: the recogniser did not hear this there. A corrected spelling takes the place of the heard word; only what is really said belongs in 말")
        sound, move = sound_of(name)
        around = every[max(0, inside[0] - 1):inside[-1] + 2]  # the words next to the row, so that nothing of them is left in
        keep = [False] * (inside[0] > 0) + keep + [False] * (inside[-1] + 1 < len(every))
        parts, loud = spans([[w[0] - move, w[1] - move] + w[2:] for w in around], keep, sound, args.pause)
        rough.extend((label, t + move, words) for t, words in loud)
        parts = [[x + move, y + move] for x, y in parts]
        if parts and re.search(ENDED, shown[-1][2]):  # a breath after a sentence
            after = every[inside[-1] + 1][0] - 0.05 if inside[-1] + 1 < len(every) else b + 1
            parts[-1][1] = max(parts[-1][1], min(parts[-1][1] + 0.3, after))
        return name, note, False, parts, shown

    for row in tables["rows"]:
        try:
            name, note, colour, parts, shown = cut_row(row)
        except ValueError as why:
            sys.exit(f"row {row['label']}: {why}")
        if row["chapter"]:
            chapters.append((now, row["chapter"]))
        if not parts:
            continue
        for x, y in parts if shown else []:
            for was, r1, r2, other in taken:
                if was == name and min(y, r2) - max(x, r1) > 0.6:
                    notes.append(f"row {row['label']}: {min(y, r2) - max(x, r1):.1f} s of it are heard in row {other} too")
            taken.append((name, x, y, row["label"]))
        begin, row_pieces = now, []
        for x, y in parts:
            frames = max(1, round((y - x) * rate))
            row_pieces.append({"row": row["label"], "source": name, "colour": colour, "in": x, "frames": frames, "at": now, "spoken": bool(shown),
                               "who": row.get("누구") or name, "file": note["file"], "beside": note["beside"], "face": note["face"], "scale": 1.0, "cover": None})
            now += frames

        def film_time(t):
            for p in row_pieces:
                if t < p["in"] + p["frames"] / rate:
                    return p["at"] / rate + max(0, t - p["in"])
            return now / rate
        placed = [[film_time(x), film_time(y), t] for x, y, t in shown]
        busy += [(x, y) for x, y, _ in placed]
        lines = []
        if row.get("자막"):
            say = [t.strip() for t in row["자막"].split(" / ")]
            size, x = sum(len(t) + 4 for t in say), begin / rate + 0.05
            for t in say:
                y = x + (now - begin) / rate * (len(t) + 4) / size
                words = t.split()
                step = (y - x) / max(1, sum(map(len, words)))
                at = [x + step * sum(map(len, words[:k])) for k in range(len(words) + 1)]
                fits = laid(words, place["room"], place["lines"])
                lines += [[x, y, fits[1]]] if fits else caption_lines([[at[k], at[k + 1], w] for k, w in enumerate(words)], place["room"], place["lines"])
                x = y
        elif placed:
            lines = caption_lines(placed, place["room"], place["lines"])
        for i, c in enumerate(lines):  # stays until the next one comes, or a moment longer, but not over the next row
            ahead = lines[i + 1][0] if i + 1 < len(lines) else now / rate
            c[1] = ahead if ahead - c[1] < 0.6 else c[1] + 0.35
        captions += lines
        if note["cover"]:
            who, x, y = note["cover"]
            left = round((y - x) * rate) if y else now - begin
            split = []
            for p in row_pieces:
                if left <= 0:
                    split.append(p)
                    continue
                take = min(left, p["frames"])
                split.append({**p, "frames": take, "cover": (who, x)})
                if take < p["frames"]:
                    split.append({**p, "in": p["in"] + take / rate, "at": p["at"] + take, "frames": p["frames"] - take, "joined": True})
                x, left = x + take / rate, left - take
            row_pieces = split
        for p in row_pieces:
            seen, last = p["cover"] is None and not p["colour"], pieces[-1] if pieces else None
            if note["scale"]:
                p["scale"], punched, since = note["scale"], note["scale"] > 1.05, p["at"]
            elif seen and last and p["beside"] is None and p["file"] is None:
                same = last["cover"] is None and last["source"] == p["source"] and last["file"] == p["file"]
                if same and abs(last["in"] + last["frames"] / rate - p["in"]) > 0.08:
                    if (p["at"] - since) / rate >= 1.6:
                        punched, since = not punched, p["at"]
                    else:
                        jumps.append((p["at"] / rate, row["label"]))
                elif not same:
                    punched, since = False, p["at"]
                p["scale"] = 1.14 if punched else 1.0
            pieces.append(p)
        if note["name"]:
            texts.append(("name", begin / rate + 0.5, min(begin / rate + 5, max(now / rate, begin / rate + 3.5)), note["name"]))
        if note["title"]:
            texts.append(("title", begin / rate + 0.15, max(now / rate - 0.1, begin / rate + 1.6) if not shown else begin / rate + 3.2, note["title"]))
    if not pieces:
        sys.exit("nothing is left to play")
    total = now / rate
    texts = [(kind, a, min(b, total), parts) for kind, a, b, parts in texts]
    captions = [[a, min(b, total), t] for a, b, t in captions]

    stamp = lambda t, mark: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}{mark}{int(t * 1000 % 1000):03d}"
    (out / "captions.srt").write_text("".join(f"{i}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}\n\n" for i, (a, b, t) in enumerate(captions, 1)), encoding="utf-8")
    if chapters:
        mark = lambda t: f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}" if total >= 3600 else f"{int(t // 60)}:{int(t % 60):02d}"
        (out / "chapters.txt").write_text("".join(f"{mark(at / rate)} {title}\n" for at, title in chapters), encoding="utf-8")

    # Sound: every voice at the same level, short fades at the cuts, the room under silent pictures, music that steps back for speech.
    groups = {}
    for p in pieces:
        if p["spoken"]:
            groups.setdefault((p["source"], p["who"]), []).append(p)
    gains = {}
    for key, group in groups.items():
        sound, move = sound_of(key[0])
        with tempfile.NamedTemporaryFile(suffix=".pcm") as said:
            for p in group:
                (sound.piece(p["in"] - move, round(p["frames"] / rate * RATE)) / 32768).tofile(said)
            said.flush()
            gains[key] = max(-15, min(30, -20 - lufs("-f", "f32le", "-ar", RATE, "-ac", 2, "-i", said.name)))

    def gain_of(p):  # a row without words goes along with the voices of its file
        return gains.get((p["source"], p["who"]), next((g for (name, _), g in gains.items() if name == p["source"]), 0.0))
    edge = lambda f: round(f / rate * RATE)
    track = np.zeros((edge(now), 2), np.float32)
    fade = int(0.012 * RATE)
    ramp = np.sin(np.linspace(0, np.pi / 2, 2 * fade))[:, None].astype(np.float32)
    joined, last = [], None
    for p in pieces:
        if last and p.get("joined"):
            last["frames"] += p["frames"]
        else:
            last = dict(p)
            joined.append(last)
    speaker = next((p for p in joined if p["spoken"]), None)
    for p in joined:
        lo, hi = edge(p["at"]), edge(p["at"] + p["frames"])
        n = hi - lo + 2 * fade  # a little longer on both sides: neighbours cross-fade
        if p["colour"] or not has_sound(p["source"]):
            part = sound_of(speaker["source"])[0].room(n) * 10 ** (gain_of(speaker) / 20) if speaker and not music else np.zeros((n, 2), np.float32)
        else:
            sound, move = sound_of(p["source"])
            part = sound.piece(p["in"] - move - fade / RATE, n) * 10 ** (gain_of(p) / 20)
        part[:2 * fade] *= ramp
        part[-2 * fade:] *= ramp[::-1]
        a, b = max(0, lo - fade), min(len(track), hi + fade)
        track[a:b] += part[a - (lo - fade):b - (lo - fade)]
    with tempfile.TemporaryDirectory(dir=out) as tmp, tempfile.TemporaryDirectory(prefix="cut-") as near:
        raw = Path(tmp, "track.pcm")
        source = ["-f", "f32le", "-ar", RATE, "-ac", 2, "-i", raw]
        (track / 32768).tofile(raw)
        music_db = 0.0
        if music:
            tune, voice = Sound(music["path"]), lufs(*source) if busy else -23.0
            music_db = voice - lufs("-i", music["path"]) - 8  # alone 8 dB under the voice, 20 dB while somebody speaks
            here = np.zeros(int(total / STEP) + 2, np.float32)
            for x, y in busy:
                here[int(max(0, x - 0.35) / STEP):int((y + 1.1) / STEP)] = 1  # holds through the pauses inside a sentence
            gain = 10 ** ((music_db - 12 * np.convolve(here, np.ones(50) / 50, "same")) / 20)
            n = len(track)
            track += np.resize(tune.piece(0, min(n, len(tune.pcm))), (n, 2)) * np.interp(np.arange(n) / RATE / STEP, np.arange(len(gain)), gain)[:, None].astype(np.float32)
            if not busy or busy[-1][1] < total - 2:
                end = min(n, 2 * RATE)
                track[-end:] *= np.linspace(1, 0, end)[:, None].astype(np.float32) ** 2
            (track / 32768).tofile(raw)
        lift = args.lufs - lufs(*source)
        run("ffmpeg", "-y", "-v", "error", *source, "-af", f"volume={lift:.2f}dB,alimiter=limit=0.84:level=0:attack=3:release=60", "-ar", RATE, out / "sound.wav")

        script(out, args, sources, voices, music, pieces, joined, gain_of, music_db, texts, chapters, rate, (W, H), total, place, lift)
        if not args.no_film:
            k = 640 / max(W, H) if args.draft else 1
            size, listing = (round(W * k / 2) * 2, round(H * k / 2) * 2), []
            # short names without spaces or quotes for the filters
            titles = Path(near, "titles.ass")
            titles.write_text(ass(W, H, [] if args.no_captions else captions, texts, place, pieces, rate), encoding="utf-8")
            for i, s in enumerate(sources.values()):
                if s["lut"]:
                    s["near"] = shutil.copy(s["lut"], Path(near, f"{i}.cube"))
            for i, p in enumerate(pieces):
                seg = Path(tmp, f"{i:05d}.mp4")
                picture(p, boxes(p, sources, W, H, place), k, size, rate, place["colour"], titles, seg, args.draft)
                listing.append(f"file '{seg.name}'\n")
                if i % 20 == 19:
                    print(f"  {i + 1} of {len(pieces)} pieces", flush=True)
            Path(tmp, "list.txt").write_text("".join(listing))
            run("ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", Path(tmp, "list.txt"), "-i", out / "sound.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out / "film.mp4")
    print(json.dumps({"seconds": round(total, 1), "pieces": len(joined), "captions": len(captions), "chapters": len(chapters), "size": [W, H], "fps": round(rate, 3)}))
    for line in notes:
        print(line)
    twice = [t for _, t, _ in rough]
    rough = [x for x in rough if twice.count(x[1]) < 2]  # two rows that play straight on: nothing is cut there
    if rough:
        print("Cuts inside running speech, where a sound may be clipped or left over: " + ", ".join(f"row {r} at {clock(t)} ({w})" for r, t, w in rough[:30]) + ". Better: strike up to the next pause, or keep the word.")
    if jumps:
        print("The picture still jumps at (seconds in the film, row): " + ", ".join(f"{t:.1f} (row {r})" for t, r in jumps[:30]) + ". Cover them, or strike less there.")


FROM_709 = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"


def picture(p, layers, k, size, rate, ground, titles, seg, draft):
    """One piece of picture, coloured, in the film's shape, with the words that fall on it."""
    W, H = size
    start = p["at"] / rate
    inputs, graph, chain = [], [], ""
    even = lambda v: max(2, round(v / 2) * 2)
    for s, t, box, scale, face in layers:
        x, y, w, h = view(s, box, scale, face)
        small = s["size"][0] / s["real"][0]  # the file here may be a smaller copy
        bw, bh = even(box[2] * k), even(box[3] * k)
        paint = f",lut3d=file={s['near']}:interp=tetrahedral,{FROM_709}" if s["lut"] else ""
        graph.append(f"[{len(graph)}:v]{s['plain']}crop={even(w * small)}:{even(h * small)}:{x * small:.0f}:{y * small:.0f},scale={bw}:{bh}:flags=lanczos{paint},fps={rate:.5f},setsar=1,tpad=stop_mode=clone:stop_duration=3,setpts=PTS-STARTPTS[l{len(graph)}]")
        inputs += ["-loop", 1, "-framerate", f"{rate:.5f}", "-i", s["path"]] if s["still"] else ["-ss", f"{max(0, min(t, s['length'] - 0.05)):.4f}", "-i", s["path"]]
    if len(layers) == 1 and (even(layers[0][2][2] * k), even(layers[0][2][3] * k)) == (W, H):
        chain = "[l0]null"
    else:
        colour = (p["source"] if p["colour"] else ground)[1:]
        inputs += ["-f", "lavfi", "-i", f"color=0x{colour}:s={W}x{H}:r={rate:.5f}"]
        graph.append(f"[{len(graph)}:v]format=gbrp,{FROM_709}[g]")
        chain = "[g]"
        for i, (_, _, box, _, _) in enumerate(layers):
            chain += f"[l{i}]overlay={round(box[0] * k)}:{round(box[1] * k)}" + (f"[o{i}];[o{i}]" if i + 1 < len(layers) else "")
        chain += "" if layers else "null"
    graph.append(f"{chain},setpts=PTS-STARTPTS+{start:.5f}/TB,ass={titles},setpts=PTS-STARTPTS,format=yuv420p[v]")
    run("ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(graph), "-map", "[v]", "-frames:v", p["frames"], "-c:v", "libx264", "-preset", "ultrafast" if draft else "veryfast", "-crf", 28 if draft else 18,
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-video_track_timescale", 90000, seg)


def pictured(pieces, rate):
    """Where the film shows pictures and no colour card: from, to."""
    out = []
    for p in pieces:
        if not p["colour"]:
            a, b = p["at"] / rate, (p["at"] + p["frames"]) / rate
            if out and abs(out[-1][1] - a) < 1e-6:
                out[-1][1] = b
            else:
                out.append([a, b])
    return out


LINE = 1.448  # the typeface's line height: a size in the title file is this much larger than the letters


def ass(W, H, captions, texts, place, pieces, rate):
    u, em = place["u"], place["em"] * place["u"]
    stamp = lambda t: f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    clean = lambda t: t.replace("{", "(").replace("}", ")").replace("\n", "\\N")
    bgr = lambda c: f"&H{c[5:7]}{c[3:5]}{c[1:3]}&"
    style = lambda name, size, outline, align, side, foot: f"Style: {name},Noto Sans CJK KR,{size * LINE:.0f},&H00FFFFFF,&H00FFFFFF,&H00141414,&H78000000,-1,0,0,0,100,100,0,0,1,{outline * u:.1f},0,{align},{side:.0f},{side:.0f},{foot:.0f},1"
    out = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "", "[V4+ Styles]",
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
           style("Caption", em, 4 if place["phone"] else 3, 2, 40 * u, place["foot"]), style("Text", 60 * u, 0, 5, 0, 0), "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    line = lambda layer, a, b, s, t: out.append(f"Dialogue: {layer},{stamp(a)},{stamp(b)},{s},,0,0,0,,{t}")
    dark = f"\\bord{9 * u:.0f}\\blur{12 * u:.0f}\\3c&H000000&\\3a&H50&\\1a&HFF&"  # a blurred dark copy underneath keeps words readable on any picture
    for a, b in pictured(pieces, rate):
        if place["band"]:
            x, y, w, h, colour, edge = place["band"]
            line(0, a, b, "Text", f"{{\\an7\\pos({x},{y})\\1c{bgr(colour)}\\p1}}m 0 0 l {w} 0 {w} {h} 0 {h}{{\\p0}}")
            if edge:
                line(1, a, b, "Text", f"{{\\an7\\pos({x},{y})\\1c{bgr(edge)}\\p1}}m 0 0 l {w} 0 {w} {5 * u:.0f} 0 {5 * u:.0f}{{\\p0}}")
        for text, bright, y, size in place["head"]:
            line(5, a, b, "Text", f"{{\\an5\\pos({W / 2:.0f},{y:.0f})\\fs{size * LINE:.0f}\\1c{bgr(place['accent'] if bright else '#FFFFFF')}}}{clean(text)}")
    for a, b, t in captions:
        line(2, a, b, "Caption", f"{{\\bord{8 * u:.0f}\\blur{9 * u:.0f}\\3c&H000000&\\3a&H60&\\1a&HFF&}}" + clean(t))
        line(3, a, b, "Caption", clean(t))
    for kind, a, b, parts in texts:
        if kind == "name":
            right, up = "오른쪽" in place["corner"], "위" in place["corner"]
            big, small = 58 * u, 36 * u
            spot = f"\\an{(9 if up else 3) if right else (7 if up else 1)}\\pos({W - 84 * u if right else 84 * u:.0f},{place['name'][0 if up else 1]:.0f})"
        else:
            big, small = fitted(parts[0], (100 if place["phone"] else 91) * u, W * 0.88), 42 * u
            spot = f"\\an{8 if place['phone'] else 5}\\pos({W / 2:.0f},{300 * u if place['phone'] and not place['head'] else (place['pic'][1] + 60 * u if place['phone'] else H / 2):.0f})"
        words = clean(parts[0]) + "".join(f"\\N{{\\fs{small * LINE:.0f}\\b0}}{clean(t)}" for t in parts[1:])
        line(6, a, b, "Text", f"{{{spot}\\fs{big * LINE:.0f}\\fad(250,250){dark}}}{words}")
        line(7, a, b, "Text", f"{{{spot}\\fs{big * LINE:.0f}\\fad(250,250)}}{words}")
    return "\n".join(out) + "\n"


def script(out, args, sources, voices, music, pieces, joined, gain_of, music_db, texts, chapters, rate, size, total, place, lift):
    """The same film as FilmCraft commands. FilmCraft numbers everything in one row: tracks, the sequence, files, colour cards, clips."""
    W, H = size
    u, S = place["u"], lambda f: round(f / rate, 4)
    root = (args.media or str(Path(args.paper).parent.resolve())).replace("\\", "/").rstrip("/")
    shown = [boxes(p, sources, W, H, place) for p in pieces]
    used = [s for s in sources.values() if any(s is layer[0] for layers in shown for layer in layers) or s["name"] in {p["source"] for p in joined}]
    used += [v for v in voices.values() if v not in used] + ([music] if music else [])
    ground = any(len(layers) != 1 or tuple(layers[0][2]) != (0, 0, W, H) for layers in shown if layers)
    deep = ground + max((len(layers) for layers in shown), default=1)  # tracks for pictures
    words = deep + bool(place["band"]) + bool(place["band"] and place["band"][5]) + 1  # the first track for words
    tracks = words + 1 + len(place["head"])
    spans_ = pictured(pieces, rate)
    cards = [(p["source"], p["at"] / rate, p["frames"] / rate, ground + 1, None) for p in pieces if p["colour"]]
    for a, b in spans_:
        cards += [(place["colour"], a, b - a, 1, None)] if ground else []
        if place["band"]:
            x, y, w, h, colour, edge = place["band"]
            cards.append((colour, a, b - a, deep + 1, {"top": y / H * 100, "bottom": (H - y - h) / H * 100}))
            if edge:
                cards.append((edge, a, b - a, deep + 2, {"top": y / H * 100, "bottom": (1 - (y + 5 * u) / H) * 100}))
    first = tracks + 3 + 2  # three sound tracks, the sequence, then the first file
    item, lines, paint, count = {}, [], [], 0
    add = lambda command, /, **params: lines.append(json.dumps({"id": command, "params": params}, ensure_ascii=False))
    add("file.newSequence", name=Path(args.paper).stem, width=W, height=H, fps=round(rate, 3), video=tracks, audio=3)
    for s in used:
        item.setdefault(s["name"], first + len(item))
    add("file.import", paths=[posixpath.normpath(f"{root}/{s['rel']}") for s in used])
    for colour, _, long, _, _ in cards:
        add("file.newColorMatte", color=colour, seconds=round(long, 4))
    count = first + len(used) + len(cards)
    for i, (_, at, long, track, crop) in enumerate(cards):
        add("timeline.place", item=first + len(used) + i, track=f"V{track}", seconds=round(at, 4), duration={"seconds": round(long, 4)})
        if crop:
            add("effects.apply", clips=[count], effect="crop")
            for side, value in crop.items():
                add("effects.setParam", clip=count, effect="crop", param=side, value=round(value, 2))
        count += 1
    for p, layers in zip(pieces, shown):
        for i, (s, t, box, scale, face) in enumerate(layers):
            x, y, w, h = view(s, box, scale, face)
            k, (rw, rh) = box[2] / w, s["real"]
            add("timeline.place", item=item[s["name"]], track=f"V{ground + 1 + i}", seconds=S(p["at"]), audio=False, sourceIn={"seconds": round(max(0, t), 4)}, duration={"seconds": S(p["frames"])})
            add("effects.setParam", clip=count, effect="motion", param="scale", value=round(k * 100, 2))
            add("effects.setParam", clip=count, effect="motion", param="position", value=[round(box[0] + box[2] / 2 + (rw / 2 - x - w / 2) * k), round(box[1] + box[3] / 2 + (rh / 2 - y - h / 2) * k)])
            if (box[2], box[3]) != (W, H):
                add("effects.apply", clips=[count], effect="crop")
                for side, value in (("left", x / rw), ("top", y / rh), ("right", 1 - (x + w) / rw), ("bottom", 1 - (y + h) / rh)):
                    add("effects.setParam", clip=count, effect="crop", param=side, value=round(max(0, value) * 100, 2))
            if s["lut"]:
                paint.append(dict(clip=count, path=posixpath.normpath(f"{root}/{os.path.relpath(s['lut'], Path(args.paper).parent)}".replace("\\", "/"))))
            count += 1
    sounds = []
    for p in joined:
        s = voices.get(p["source"], sources.get(p["source"]))
        if s and (s["sound"] or p["source"] in voices):
            add("timeline.place", item=item[s["name"]], track="A1", seconds=S(p["at"]), video=False, sourceIn={"seconds": round(max(0, p["in"] - (s["offset"] if p["source"] in voices else 0)), 4)}, duration={"seconds": S(p["frames"])})
            sounds.append((count, p))
            add("clip.audioGain", clips=[count], mode="set", db=round(gain_of(p) + lift, 1))
            count += 1
    add("mixer.addInsert", strip="Mix", effect="hard_limiter")
    add("mixer.setInsert", strip="Mix", slot=0, params={"max": -2.5})
    if music:
        tunes, at = [], 0.0
        while at < total - 0.05:
            long = min(total - at, music["length"])
            add("timeline.place", item=item[music["name"]], track="A3", seconds=round(at, 3), video=False, duration={"seconds": round(long, 3)})
            tunes.append(count)
            count, at = count + 1, at + long
        add("clip.audioGain", clips=tunes, mode="set", db=round(music_db + lift, 1))
        if any(p["spoken"] for _, p in sounds):
            add("essentialSound.setType", clips=[c for c, p in sounds if p["spoken"]], type="dialogue")
            add("essentialSound.setType", clips=tunes, type="music")
            add("essentialSound.set", clips=tunes, key="ducking.reduceDb", value=12)
            add("essentialSound.generateDucking", clips=tunes)
    for (clip, p), (_, q) in zip(sounds, sounds[1:]):
        if p["at"] + p["frames"] == q["at"]:
            add("sequence.applyAudioTransition", clip=clip, effect="constant_power", frames=2, edge="out")
    for look in paint:  # last, since a .cube takes a number too
        add("lumetri.setInputLut", **look)
    font = {"font": "Noto Sans CJK KR", "fontStyle": "Bold"} if not args.media else {"font": "Malgun Gothic", "fontStyle": "Bold"} if re.match(r"[A-Za-z]:", root) else {"font": "Apple SD Gothic Neo", "fontStyle": "Bold"}

    def write(text, a, b, x, y, big, track, align="center", colour="#FFFFFF", shadow=True):
        add("graphics.newText", text=text, position=[round(x), round(y)], size=round(big), seconds=round(b - a, 3), track=track - 1, newClip=True, **font)
        add("graphics.set", props={"align": align, "fill_color": colour, **({"shadow": True, "shadow_opacity": 70, "shadow_blur": 24} if shadow else {})})
    for a, b in spans_:
        for k, (text, bright, y, big) in enumerate(place["head"]):
            add("playhead.set", seconds=round(a, 3))
            write(text, a, b, W / 2, y + big * 0.36, big, words + 2 + k, colour=place["accent"] if bright else "#FFFFFF", shadow=False)
    for kind, a, b, parts in texts:
        add("playhead.set", seconds=round(a, 3))
        if kind == "name":
            right, up, big, small = "오른쪽" in place["corner"], "위" in place["corner"], 58 * u, 36 * u
            x, align = (W - 84 * u, "right") if right else (84 * u, "left")
            y = place["name"][0] + big if up else place["name"][1] - small * 0.35 - (small * 1.5 if len(parts) > 1 else 0)
        else:
            big, small, x, align = fitted(parts[0], 96 * u, W * 0.88), 42 * u, W / 2, "center"
            y = (300 * u if not place["head"] else place["pic"][1] + 60 * u) + big if place["phone"] else H / 2
        write(parts[0], a, b, x, y, big, words, align)
        if len(parts) > 1:
            write(" · ".join(parts[1:]), a, b, x, y + small * (1.5 if kind == "name" else 1.7), small, words + 1, align)
    for at, title in chapters:
        add("markers.addChapter", time=round(at / rate * TICKS), name=title)
    add("captions.import", path=f"{root}/captions.srt" if args.media else str((out / "captions.srt").resolve()))
    add("captions.setStyle", track="C1", **font, size=round(place["em"] * u * 1080 / H, 1), background=False, outline=round(5 * u * 1080 / H, 1), outlineColor="#141414", margin=round(min(0.45, place["foot"] / H), 3))
    done = root if args.media else str(out.resolve())
    add("file.saveAs", path=f"{done}/film.fcproj")
    preset = {"preset": "YouTube Shorts 1080×1920"} if (W, H) == (1080, 1920) else {"preset": "YouTube 1080p Full HD"} if (W, H) == (1920, 1080) else {"format": "h264", "width": W, "height": H, "fps": round(rate, 3), "bitrateMode": "crf", "crf": 18}
    add("file.exportMedia", path=f"{done}/film-filmcraft.mp4", **preset, burnCaptions=not args.no_captions, loudnessLufs=args.lufs)
    (out / "edit.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="what", required=True)
    p = sub.add_parser("words")
    p.add_argument("files", nargs="+")
    p.add_argument("--lang", default="ko")
    p.add_argument("--names", default="", help="names and terms, spelled right")
    p.add_argument("--model", default="large-v3-turbo", help="small is faster and spells worse")
    p.add_argument("--beam", type=int, default=2)
    p.set_defaults(do=words)
    p = sub.add_parser("sync")
    p.add_argument("files", nargs="+")
    p.set_defaults(do=sync)
    p = sub.add_parser("clean")
    p.add_argument("files", nargs="+")
    p.add_argument("--keep", type=float, default=0.1, help="how much of the original stays; more sounds more natural, less is quieter")
    p.add_argument("--clear", action="store_true", help="for a good recording: only presence and even loudness")
    p.set_defaults(do=clean)
    p = sub.add_parser("film")
    p.add_argument("paper")
    p.add_argument("out")
    p.add_argument("--shape", help="9:16, 1:1, 4:5; without it the shape of the first file")
    p.add_argument("--draft", action="store_true", help="small and quick, to look at")
    p.add_argument("--no-film", action="store_true", help="only sound.wav, captions, chapters and edit.jsonl")
    p.add_argument("--no-captions", action="store_true", help="captions.srt only, none in the picture")
    p.add_argument("--letters", type=int, help="longest caption line, in Korean letters")
    p.add_argument("--lufs", type=float, default=-14)
    p.add_argument("--pause", type=float, default=0.6, help="pauses longer than this are shortened; 9 leaves all of them")
    p.add_argument("--media", help="the project folder on the user's computer, for edit.jsonl")
    p.set_defaults(do=film)
    args = parser.parse_args()
    if np is None:
        sys.exit("numpy is missing: python3 -m pip install numpy")
    args.do(args)


if __name__ == "__main__":
    main()
