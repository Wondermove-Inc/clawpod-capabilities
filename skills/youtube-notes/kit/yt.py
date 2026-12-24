#!/usr/bin/env python3
"""Everything a note about a video needs, from just its link: details, transcript, pictures. One folder per video, kept, so nothing is asked twice.

    python3 yt.py get 링크 [링크…]              제목·목차·링크·대본 → yt/<ID>/  (유튜브, 다른 영상 사이트, 영상·음성 파일)
        --transcript 파일                       사용자가 준 대본, 브라우저에서 옮긴 스크립트 (txt srt vtt json docx)
        --listen [--fast]                       자막 대신 소리를 받아 적는다. 자막이 없으면 저절로 한다 (--no-listen: 하지 않는다)
        --lang en                               원래 말과 다른 언어의 자막
        --cookies 파일|chromium:프로필폴더      로그인해야 보이는 영상
        --again                                 저장해 둔 것을 버리고 새로
    python3 yt.py list 채널|재생목록|"ytsearch10:찾는 말" [--n 30]    영상 고르기: 날짜, 길이, 제목
    python3 yt.py sheet yt/<ID>                 영상 전체를 한눈에: 서로 다른 장면만 시각과 함께 → sheet.jpg
    python3 yt.py frames yt/<ID> 12:30 15:02    고른 장면을 큰 그림으로 → frames/12m30s.jpg
        --crop 28,7,98,95                      그림에서 슬라이드 자리만 (왼쪽,위,오른쪽,아래 %)
    python3 yt.py find yt/<ID> "말한 문장"      그 말이 나오는 시각과 앞뒤
    python3 yt.py check 문서 yt/<ID>… [--show]  시간 링크, 따옴표 속 인용, 다루지 않은 구간. --show: 링크마다 그때 나온 말

Needs the network only for `get`, `list`, `sheet` and `frames`. Python packages are installed when they are first needed.
"""
import argparse, difflib, html, importlib, io, json, os, re, shutil, subprocess, sys, time, unicodedata, urllib.parse, urllib.request, zipfile
from pathlib import Path

VERSION = "0.2.0"
MEDIA = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".wmv", ".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac", ".opus"}
LANG = {"ko": "한국어", "en": "영어", "ja": "일본어", "zh": "중국어", "de": "독일어", "fr": "프랑스어", "es": "스페인어", "vi": "베트남어", "id": "인도네시아어", "ru": "러시아어", "pt": "포르투갈어"}


# ------------------------------------------------------------------ small tools
def clock(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def seconds(x):
    """'1:02:03', '12:30', '750', '12m30s' -> seconds"""
    if m := re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?", str(x).strip()):
        return int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)
    t = 0.0
    for p in str(x).strip().replace(",", ".").split(":"):
        t = t * 60 + float(p)
    return t


def lang_name(code):
    return LANG.get((code or "").split("-")[0], code or "언어 모름")


def need(module, package=None):
    """Import a package, installing it on first use."""
    try:
        return importlib.import_module(module)
    except ImportError:
        pip_install(package or module)
        importlib.invalidate_caches()
        import site
        if (home := site.getusersitepackages()) not in sys.path:
            sys.path.append(home)
        return importlib.import_module(module)


def pip_install(*packages):
    print(f"준비: {' '.join(packages)} 설치", file=sys.stderr)
    for extra in ([], ["--user", "--break-system-packages"]):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", *extra, *packages], capture_output=True, text=True)
        if r.returncode == 0:
            return
    raise RuntimeError(f"{packages[0]} 설치 실패: {(r.stderr.strip().splitlines() or ['?'])[-1][:160]}")


GONE = ("비공개", "채널 회원", "나이 제한", "이 나라", "아직 시작", "없거나 지워진", "녹화가 없는")  # no other route helps


def why(e):
    """One plain Korean line for what a video site or a tool answered."""
    text = str(e) if isinstance(e, (str, RuntimeError)) else f"{type(e).__name__} {e}"
    for pattern, said in [
        (r"429|Too Many Requests", "사이트가 요청이 많다며 잠시 막음(429). 30분쯤 뒤 같은 명령을 다시 하면 받은 데까지는 그대로 두고 이어서 함"),
        (r"not a bot|IpBlocked|RequestBlocked|PoTokenRequired|blocking requests", "유튜브가 이 서버의 접속을 막음(봇 의심)"),
        (r"[Pp]rivate video|비공개", "비공개 영상"), (r"[Mm]embers[- ]only|join this channel", "채널 회원 전용 영상"),
        (r"confirm your age|AgeRestricted|age.restricted", "나이 제한 영상(로그인 필요)"),
        (r"not available in your country|available in your country|geo", "이 나라에서는 볼 수 없는 영상"),
        (r"[Pp]remieres? (?:in|shortly)|live event will (?:begin|start)|is upcoming", "아직 시작하지 않은 방송"), (r"live stream recording is not available", "녹화가 없는 방송(지금은 볼 수 없음)"),
        (r"TranscriptsDisabled|NoTranscriptFound|Subtitles are disabled", "자막 없음"),
        (r"VideoUnavailable|[Vv]ideo unavailable|is unavailable|been removed|been terminated|does not exist|Incomplete YouTube ID|HTTP Error 400", "없거나 지워진 영상(주소 확인)"),
        (r"Unsupported URL", "영상이 아닌 주소"), (r"404|Not Found", "없는 주소(404)"), (r"403|Forbidden", "영상 서버가 내려받기를 거절함(403)"),
        (r"resolve|timed? ?out|Connection|Network|urlopen", "인터넷에 닿지 못함")]:
        if re.search(pattern, text):
            return said
    lines = [x for x in text.strip().splitlines() if x.strip()]
    return re.sub(r"^(?:ERROR: )?(?:\[[^\]]+\] )?(?:[\w-]{11}: )?", "", lines[-1])[:200] if lines else "이유를 알 수 없음"


def dlp(*args, cookies=None, timeout=900):
    """Run yt-dlp; a failure after which a newer version could help is tried once more with the newest one."""
    try:
        importlib.import_module("yt_dlp")
    except ImportError:
        pip_install("yt-dlp[default]")
    cmd = [sys.executable, "-m", "yt_dlp", "--no-warnings", "--no-progress", "--retries", "2"]
    if shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    if cookies:
        cmd += ["--cookies", cookies] if Path(cookies).is_file() else ["--cookies-from-browser", cookies]
    for again in (False, True):
        r = subprocess.run([*cmd, *map(str, args)], capture_output=True, text=True, timeout=timeout)
        if r.returncode == 0:
            return r.stdout
        if again or not re.search(r"nsig|Signature|[Uu]nable to extract|no such option|Requested format is not available|No video formats", r.stderr):
            break
        pip_install("yt-dlp[default]")
    raise RuntimeError(r.stderr or f"yt-dlp가 이유 없이 멈춤({r.returncode})")


def http(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko,en"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def load(folder, name, default=None):
    p = Path(folder) / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def youtube_id(s):
    s = str(s).strip()
    if re.fullmatch(r"[\w-]{11}", s) and not Path(s).exists():
        return s
    m = re.search(r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch\?(?:[^#\s]*&)?v=|shorts/|embed/|live/|v/))([\w-]{11})(?![\w-])", s)
    return m[1] if m else None


# ------------------------------------------------------------------ details
def links_in(text):
    """Links of the description with the words in front of them."""
    out = {}
    for line in (text or "").splitlines():
        for m in re.finditer(r"https?://[^\s<>\"')\]]+", line):
            url = m[0].rstrip(".,;")
            label = re.sub(r"https?://\S+", "", line[:m.start()]).strip(" :-–—|►▶•·*[]()")
            out.setdefault(url, label if len(label) <= 60 else "")
    return [{"url": u, "label": t} for u, t in out.items()]


def details(info):
    day, chapters = info.get("upload_date") or "", info.get("chapters") or []
    if not chapters:  # a list of times in the description that YouTube did not turn into chapters
        found = [(seconds(m[1]), m[2].strip()) for m in re.finditer(r"^\W*(\d{1,2}(?::\d{2}){1,2})\W+(.{2,90})$", info.get("description") or "", re.M)]
        if len(found) >= 3 and found == sorted(found):
            chapters = [{"start_time": t, "title": name} for t, name in found]
    return {"title": info.get("title"), "channel": info.get("channel") or info.get("uploader"), "date": f"{day[:4]}-{day[4:6]}-{day[6:]}" if len(day) == 8 else None,
            "length": round(info["duration"]) if info.get("duration") else None, "language": info.get("language"), "license": info.get("license"), "views": info.get("view_count"),
            "live": info.get("live_status") if info.get("live_status") not in (None, "not_live") else None,
            "chapters": [{"t": round(c["start_time"]), "title": c["title"]} for c in chapters if c.get("title") and not c["title"].startswith("<Untitled")],
            "links": links_in(info.get("description")), "description": info.get("description")}


# ------------------------------------------------------------------ transcript: reading every shape it comes in
def clean(t):
    t = html.unescape(re.sub(r"<[^>]+>|\{\\[^}]*\}", "", t)).replace("\u200b", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()


STAMP = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"


def parse(text):
    """srt, vtt, json (json3, segments, whisper), YouTube's transcript panel, Zoom, Teams, ClovaNote, '[12:30] …' or plain text -> [{t, d, text}]"""
    text = text.lstrip("\ufeff")
    if text.lstrip()[:1] in "[{" and not re.match(rf"\s*\[{STAMP}\]", text):
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if data is not None:
            if isinstance(data, dict) and "events" in data:
                rows = [{"t": e["tStartMs"] / 1000, "d": e.get("dDurationMs", 0) / 1000, "text": "".join(s.get("utf8", "") for s in e["segs"])} for e in data["events"] if e.get("segs") and "tStartMs" in e]
            else:
                rows = data if isinstance(data, list) else next((v for k in ("segments", "transcript", "items", "results") if isinstance(v := data.get(k), list)), [])
                sec = lambda v: v if isinstance(v, (int, float)) else seconds(v) if v else 0
                rows = [{"t": sec(r.get("t", r.get("start", r.get("offset")))), "d": sec(r.get("d", r.get("duration"))) or max(0, sec(r.get("end")) - sec(r.get("t", r.get("start", 0)))), "text": str(r.get("text", ""))} for r in rows if isinstance(r, dict)]
            return tidy(rows)
    rows, cue = [], re.compile(rf"^\s*({STAMP})\s*-->\s*({STAMP})")
    lines = text.splitlines()
    if any(cue.match(x) for x in lines):
        cur = None
        for i, line in enumerate(lines):
            if m := cue.match(line):
                a, b = seconds(m[1]), seconds(m[2])
                cur = {"t": a, "d": max(0, b - a), "text": ""}
                rows.append(cur)
            elif cur and line.strip() and not (line.strip().isdigit() and i + 1 < len(lines) and cue.match(lines[i + 1])):
                cur.setdefault("lines", []).append(clean(re.sub(r"<v\s+([^>]+)>", r"\1: ", line)))
        out, shown, end = [], [], -1  # automatic captions roll: each cue shows the last line of the one before once more
        for r in rows:
            now = [x for x in r.pop("lines", []) if x]
            new = list(now)
            if r["t"] <= end + 0.05:
                while new and new[0] in shown:
                    new.pop(0)
                if new and shown and new[0].startswith(shown[-1] + " "):
                    new[0] = new[0][len(shown[-1]):].strip()
            shown, end = now or shown, r["t"] + r["d"]
            out.append({**r, "text": " ".join(new)})
        return tidy(out)
    # a time on a line of its own (YouTube's panel, Teams, ClovaNote with the speaker beside it) or at the start of the line
    alone, head = re.compile(rf"^\s*(?:(.{{1,30}}?)\s+)?[\[(]?({STAMP})[\])]?\s*$"), re.compile(rf"^\s*[\[(]?({STAMP})[\])]?\s*(?:[-–|]\s*)?(\S.*)$")
    beside = re.compile(rf"^\s*(.{{1,30}}?)\s+({STAMP})\s+(\S.*)$")  # 이름 0:03 말, all on one line
    if not any(alone.match(x) or head.match(x) for x in lines) and sum(bool(beside.match(x)) for x in lines) * 2 > sum(bool(x.strip()) for x in lines):
        lines = [beside.sub(r"\1 \2\n\3", x) for x in lines]
        lines = "\n".join(lines).splitlines()
    for line in lines:
        spoken = re.match(r"^\s*(?:\d+\s*(?:분|시간|초|minutes?|hours?|seconds?),?\s*)+$", line)  # what the panel reads aloud beside each time
        if spoken or not line.strip() or re.match(r"^\s*(?:Chapter|챕터)\s*\d+\s*:", line):
            continue
        if m := alone.match(line):
            rows.append({"t": seconds(m[2]), "d": 0, "text": f"{m[1].strip()}: " if m[1] else ""})
        elif m := head.match(line):
            rows.append({"t": seconds(m[1]), "d": 0, "text": m[2]})
        elif rows:
            rows[-1]["text"] += " " + line
        else:
            rows.append({"t": None, "d": 0, "text": line})
    if sum(r["t"] is not None for r in rows) < 2:
        return [{"t": None, "d": 0, "text": clean(x)} for x in re.split(r"\n\s*\n|\n", text) if clean(x)]
    return tidy([r for r in rows if r["t"] is not None])


def tidy(rows):
    rows = sorted(({"t": round(float(r["t"]), 2), "d": round(float(r["d"] or 0), 2), "text": clean(r["text"])} for r in rows), key=lambda r: r["t"])
    rows = [r for r in rows if r["text"] and not re.fullmatch(r"[\[(]?(음악|Music|music)[\])]?|♪+", r["text"])]
    for a, b in zip(rows, rows[1:]):  # captions stay on the screen after the next one starts
        if not a["d"] or a["t"] + a["d"] > b["t"]:
            a["d"] = round(max(0.1, b["t"] - a["t"]), 2)
    return rows


def read_transcript(path):
    p = Path(path)
    if p.suffix.lower() == ".docx":
        return parse(subprocess.run(["pandoc", "-t", "plain", "--wrap=none", p], capture_output=True, text=True, check=True).stdout)
    data = p.read_bytes()
    for enc in ("utf-8-sig", "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "cp949"):
        try:
            return parse(data.decode(enc))
        except UnicodeDecodeError:
            pass
    return parse(data.decode("utf-8", "replace"))


# ------------------------------------------------------------------ transcript: getting it
def by_api(vid, v, want):
    """youtube-transcript-api: made by hand before automatic, in the language that is spoken."""
    api = need("youtube_transcript_api", "youtube-transcript-api")
    tracks = list(api.YouTubeTranscriptApi().list(vid))
    track, extra = choose([(t.language_code, not t.is_generated, t) for t in tracks], want or v.get("language"), bool(want))
    get = lambda t: tidy([{"t": s.start, "d": s.duration, "text": s.text} for s in t.fetch()])
    return get(track[2]), track[0], "사람이 올린 자막" if track[1] else "자동 자막", (extra[0], get(extra[2])) if extra else None


def by_dlp(folder, v, want):
    info = load(folder, "info.json") or {}
    of = lambda key, manual: [(code, manual, next((f for f in fs if f.get("ext") == "json3"), fs[0])) for code, fs in (info.get(key) or {}).items() if fs and code != "live_chat"]
    # automatic tracks also hold every machine translation; only the "-orig" ones were heard
    auto = [(c[:-5], m, f) for c, m, f in of("automatic_captions", False) if c.endswith("-orig")]
    tracks = of("subtitles", True) + auto
    if not tracks:
        raise RuntimeError("TranscriptsDisabled")
    track, _ = choose(tracks, want or v.get("language"), bool(want))
    return parse(http(track[2]["url"])), track[0], "사람이 올린 자막" if track[1] else "자동 자막", None


def by_browser(vid, v):
    """What a visitor sees when pressing 스크립트 표시."""
    if not shutil.which("node"):
        raise RuntimeError("node 없음")
    for _ in range(2):  # the page is sometimes slower than its button
        r = subprocess.run(["node", Path(__file__).with_name("panel.js"), vid], capture_output=True, text=True, timeout=90)
        if not r.returncode:
            break
    if r.returncode:
        raise RuntimeError(r.stderr or "스크립트 칸이 열리지 않음")
    return parse(r.stdout), None, "자막(스크립트 칸)", None


def choose(tracks, lang, asked=False):
    """The track to quote from, and a hand-made Korean one beside it when the video speaks another language.
    A dubbed video has an automatic track for every voice, so the language of the video decides, not the order."""
    base = lambda c: c.split("-")[0]
    autos = [t for t in tracks if not t[1]]
    if not lang:
        lang = autos[0][0] if len(autos) == 1 else next((c for c in ("ko", "en") if any(base(t[0]) == c for t in tracks)), tracks[0][0])
    same = [t for t in tracks if base(t[0]) == base(lang)]
    if asked and not same:
        names = sorted({lang_name(t[0]) for t in tracks}, key=lambda x: (x.isascii(), x))
        raise RuntimeError(f"{lang_name(lang)} 자막 없음. 있는 것: {', '.join(names[:12])}" + (f" 외 {len(names) - 12}개" if len(names) > 12 else ""))
    pick = sorted(same or tracks, key=lambda t: (not t[1], t[0] != lang))[0]
    extra = next((t for t in tracks if t[1] and base(t[0]) == "ko" and base(pick[0]) != "ko"), None)
    return pick, extra


def sound(folder, v, cookies=None):
    """The smallest audio track in the language spoken; for a file, the file itself."""
    if v.get("file"):
        return Path(v["file"])
    if old := [p for p in folder.glob("audio.*") if p.suffix != ".part"]:
        return old[0]
    lang = v.get("language")
    form = f"wa[language={lang}]/wa[language^={lang.split('-')[0]}]/wa/w" if lang else "wa/w"
    dlp("-f", form, "-o", folder / "audio.%(ext)s", v["url"], cookies=cookies)
    return next(p for p in folder.glob("audio.*"))


def cpus():
    """CPUs this process may really use; a container sees all of the machine's but gets a share."""
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        n = min(n, max(1, round(int(quota) / int(period))))
    except (OSError, ValueError):
        pass
    return min(n, 8)


def listen(folder, v, fast=False, lang=None, cookies=None):
    """Speech recognition on this machine, ten minutes at a time; finished pieces are kept, so a stopped run goes on where it was."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg가 없어 소리를 받아 적지 못함")
    src, np = sound(folder, v, cookies), need("numpy")
    fw = need("faster_whisper", "faster-whisper")
    try:
        free = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1e6
        limit = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        free = min(free, int(limit) / 1e9) if limit.isdigit() else free
    except (OSError, TypeError):
        free = 8
    name = "small" if fast or free < 2.6 else "large-v3-turbo"
    done = load(folder, "listen.json", {"model": name, "to": 0, "rows": []})
    if done["model"] != name:
        done = {"model": name, "to": 0, "rows": []}
    total, model, began, first = v.get("length") or length_of(src), None, time.time(), done["to"]
    lang = (lang or done.get("lang") or v.get("language") or "").split("-")[0] or None
    while done["to"] < total - 0.5:
        a = done["to"]
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", "600", "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
        if not pcm.stdout:
            if a == 0:
                raise RuntimeError(f"소리를 읽지 못함: {why(pcm.stderr.decode('utf-8', 'replace'))}")
            break
        model = model or fw.WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=cpus())
        # decoded by ffmpeg, not by the library: its own reader breaks with some PyAV versions
        heard, about = model.transcribe(np.frombuffer(pcm.stdout, np.int16).astype(np.float32) / 32768, language=lang, vad_filter=True, beam_size=1, condition_on_previous_text=False)
        rows, whole = [{"t": round(a + s.start, 2), "d": round(s.end - s.start, 2), "text": s.text.strip()} for s in heard], len(pcm.stdout) / 32000
        lang = lang or about.language
        last = a + whole >= total - 1 or whole < 599
        if not last and len(rows) > 1:  # the last sentence may be cut off: hear it again at the start of the next piece
            done["to"] = rows.pop()["t"]
        else:
            done["to"] = total if last else a + whole
        done["rows"] += rows
        done["lang"] = lang
        save(folder / "listen.json", done)
        left = (total - done["to"]) * (time.time() - began) / max(1, done["to"] - first)
        print(f"받아 적기 {clock(done['to'])} / {clock(total)}" + (f", 약 {left / 60:.0f}분 남음" if left > 30 else ""), flush=True)
    if not done["rows"]:
        raise RuntimeError("말소리를 찾지 못함")
    return tidy(done["rows"]), lang, "음성 인식", None


def length_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return float(out) if re.match(r"[\d.]+$", out) else 0


# ------------------------------------------------------------------ transcript: writing it for reading
def paragraphs(rows, chapters=()):
    starts, out, cur = [c["t"] for c in chapters], [], None
    for r in rows:
        new = cur is None or r["t"] is None
        if not new:
            long, gap = r["t"] - cur["t"], r["t"] - cur["end"]
            new = long > 90 or long > 40 and (gap > 1.5 or re.search(r"[.?!。]$|[다요까죠]$", cur["text"])) or any(cur["t"] < s <= r["t"] + 1 for s in starts) or re.match(r">>|[^:.!?]{1,25}: ", r["text"])
        if new:
            cur = {"t": r["t"], "text": r["text"], "end": 0}
            out.append(cur)
        else:
            cur["text"] += " " + r["text"]
        cur["end"] = (r["t"] or 0) + r["d"]
    return out


def write_transcript(folder, v, rows, name="transcript"):
    save(folder / f"{name}.json", rows)
    paras, chapters, lines, sizes = paragraphs(rows, v.get("chapters") or []), list(v.get("chapters") or []), [], []
    for p in paras:
        block = ""
        while chapters and p["t"] is not None and chapters[0]["t"] <= p["t"] + 2:
            c = chapters.pop(0)
            block += f"\n## {c['title']} ({clock(c['t'])})\n\n"
        lines.append((p, block + (f"[{clock(p['t'])}] " if p["t"] is not None else "") + p["text"] + "\n"))
    head = f"# {v.get('title')}\n\n{v.get('channel') or '채널 모름'} · {v.get('date') or '날짜 모름'} · {v['caption']['kind']}, {lang_name(v['caption']['lang'])}\n\n"
    save(folder / f"{name}.md", head + "\n".join(x for _, x in lines))
    for old in folder.glob("part-*.md"):
        old.unlink()
    if name != "transcript" or sum(len(x) for _, x in lines) < 16000:
        return []
    size = lambda x: len(x) + sum(ord(c) > 0x1100 for c in x)  # Hangul weighs twice
    total = sum(size(x) for _, x in lines)
    want, parts, cur, n = total / max(2, round(total / 14000)), [], [], 0
    for p, x in lines:
        cur.append((p, x))
        n += size(x)
        if n >= want:
            parts.append(cur)
            cur, n = [], 0
    if cur:
        parts.append(cur) if n > want * 0.3 or not parts else parts[-1].extend(cur)
    for i, part in enumerate(parts, 1):
        a, b = part[0][0]["t"], part[-1][0]["end"]
        f = folder / f"part-{i:02d}.md"
        save(f, "\n".join(x for _, x in part))
        sizes.append({"file": f.name, "from": a, "to": b})
    return sizes


AD = r"유료\s?광고|협찬|광고입니다|제공\s?받아|제공받은|파트너스|할인\s?코드|쿠폰\s?코드|지원을 받아 제작|sponsored? by|(?:to|today'?s|our) sponsors?|affiliate|paid (?:promotion|partnership)|promo code|use (?:my |the )?code|discount code"


def sponsors(rows, description):
    said = []
    for a, b in zip(rows, rows[1:] + [{"text": "", "t": 0}]):
        if re.search(AD, a["text"], re.I) or (re.search(AD, a["text"] + " " + b["text"], re.I) and not re.search(AD, b["text"], re.I)):
            said.append({"t": a["t"], "text": a["text"][:80]})
    return said + [{"t": None, "text": x.strip()[:120]} for x in (description or "").splitlines() if re.search(AD, x, re.I)][:5]


# ------------------------------------------------------------------ get
def get(target, a):
    path, vid = Path(os.path.expanduser(target)), youtube_id(target)
    if not vid and path.is_file():
        name = re.sub(r"[^\w가-힣-]+", "-", path.stem).strip("-")[:40] or "file"
        v = {"id": name, "url": None, "file": str(path.resolve()), "source": str(path.resolve()), "title": path.stem, "length": round(length_of(path)) if path.suffix.lower() in MEDIA else None, "chapters": [], "links": []}
        if path.suffix.lower() not in MEDIA:  # a transcript without its video
            a.transcript, v["file"] = str(path), None
    elif vid:
        v = {"id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "link": f"https://youtu.be/{vid}?t="}
    elif re.match(r"https?://", target):
        if re.search(r"youtube\.com/(@|c/|channel/|user/|playlist)", target):
            return listing(target, 30, a.cookies)
        v = {"id": None, "url": target}
    else:
        raise RuntimeError("링크도 파일도 아님")
    base, tried = Path(a.dir), []
    if v.get("source"):  # 회의.txt and 회의.docx, or files of one name from two folders, are different things
        for name in [v["id"], f"{v['id']}-{path.suffix[1:].lower()}", *(f"{v['id']}-{n}" for n in range(2, 99))]:
            if (load(base / name, "video.json") or {}).get("source", v["source"]) == v["source"]:
                v["id"] = name
                break
    folder = base / v["id"] if v["id"] else None
    if folder and (folder / "video.json").exists() and not a.again:
        old = load(folder, "video.json")
        if (folder / "transcript.json").exists() and not (a.transcript or a.listen or a.lang):
            print("(저장해 둔 것)")
            return report(folder, old)
        v = {**v, **old}
    if not v.get("title") or v.get("partial"):
        v.pop("partial", None)
        try:
            info = json.loads(dlp("-J", "--no-playlist", v["url"], cookies=a.cookies, timeout=90))
            if info.get("_type") == "playlist":
                return listing(target, 30, a.cookies)
            if not vid:
                v["id"] = re.sub(r"[^\w-]+", "-", f"{info.get('extractor_key', 'video')}-{info['id']}")
                v["link"] = f"{info.get('webpage_url') or target}#t=" if "vimeo" in target else None
                folder = base / v["id"]
            folder.mkdir(parents=True, exist_ok=True)
            save(folder / "info.json", info)
            v.update(details(info))
        except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
            tried.append(f"영상 정보: {why(e)}")
            v["partial"] = True  # asked again next time
            if not vid:
                raise
            try:  # the title and the channel at least
                o = json.loads(http("https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(v["url"], safe="")))
                v.update(title=o["title"], channel=o["author_name"], chapters=[], links=[], length=None)
            except Exception:
                pass  # the reason above says enough
    folder.mkdir(parents=True, exist_ok=True)
    if v.get("live") in ("is_live", "is_upcoming") and not a.transcript:
        v["partial"] = True
        save(folder / "video.json", v)
        print(f"{v['title']}\n{v.get('channel') or ''}\n" + ("지금 방송 중. 끝난 뒤에 같은 명령을 --again과 함께" if v["live"] == "is_live" else "아직 시작하지 않은 방송. 끝난 뒤에 같은 명령을") + " (자막은 끝나고 몇 시간 뒤에 붙는다)")
        return 1
    save(folder / "video.json", v)

    routes = []
    if a.transcript:
        routes = [("받은 대본", lambda: (read_transcript(a.transcript), a.lang or v.get("language"), "사용자가 준 대본", None))]
    else:
        if not a.listen and vid:
            routes.append(("youtube-transcript-api", lambda: by_api(vid, v, a.lang)))
        if not a.listen and not v.get("file"):
            routes.append(("yt-dlp", lambda: by_dlp(folder, v, a.lang)))
        if not a.listen and vid and not a.lang:
            routes.append(("브라우저의 스크립트 칸", lambda: by_browser(vid, v)))
        if not a.listen and v.get("file"):
            routes.append(("파일 옆이나 안의 자막", lambda: (beside(v["file"]), a.lang, "파일의 자막", None)))
        if a.listen or not (a.no_listen or a.lang and not v.get("file")):
            routes.append(("음성 인식", lambda: listen(folder, v, a.fast, a.lang, a.cookies)))
    got = None
    for name, route in routes:
        if any(g in t for t in tried for g in GONE):
            break
        if name == "브라우저의 스크립트 칸" and all("자막 없음" in t for t in tried if "youtube" in t or "yt-dlp" in t):
            continue  # the services agree that there is none
        if name == "음성 인식" and not a.listen:
            minutes = (v.get("length") or 0) / 60
            refused = [t for t in tried if "자막 없음" not in t and not t.startswith(("영상 정보", "제목"))]
            print(("자막을 받지 못해(있는지는 모름) 소리를 받아 적음" if refused else "자막이 없어 소리를 받아 적음") + (f": {minutes:.0f}분짜리, 이 컴퓨터에서 {max(1, minutes / (5 if a.fast else 2) / min(cpus(), 4)):.0f}분쯤. 멈춰도 다시 하면 이어서 함" if minutes else ""), flush=True)
        try:
            rows, lang, kind, extra = route()
            if not rows:
                raise RuntimeError("빈 자막")
            got = (name, rows, lang, kind, extra)
            break
        except Exception as e:  # any route may fail in its own way; the next one is tried
            tried.append(f"{name}: {why(e)}")
    if not got:
        v["tried"] = tried
        save(folder / "video.json", v)
        print(f"{v.get('title') or target}\n대본을 얻지 못함\n" + "\n".join(f"  - {t}" for t in tried))
        if any(g in t for t in tried for g in ("나이 제한", "채널 회원", "비공개")):
            print("다음 방법: 이 영상을 볼 수 있는 계정으로 로그인한 브라우저의 --cookies (references/getting.md)")
        elif a.lang and any("있는 것:" in t for t in tried):
            print("다음 방법: --lang 없이 원래 말의 자막을 받아 옮긴다")
        elif not any(g in t for t in tried for g in GONE):
            print("다음 방법: 브라우저에서 영상의 '스크립트 표시'를 열어 글을 옮겨 저장하고 --transcript 파일 (references/getting.md)")
        return 1
    name, rows, lang, kind, extra = got
    v["title"] = v.get("title") or v["id"]
    if not v.get("length") and rows[-1]["t"] is not None:
        v["length"] = round(rows[-1]["t"] + rows[-1]["d"])
    if not lang:  # by its letters
        text = "".join(r["text"] for r in rows[:200])
        lang = "ko" if len(re.findall("[가-힣]", text)) > len(text) * 0.2 else "ja" if re.search("[ぁ-ん]", text) else "en"
    v["caption"] = {"kind": kind, "lang": lang, "route": name}
    v["language"] = v.get("language") or lang
    v["tried"] = tried
    v["sponsor"] = sponsors(rows, v.get("description"))
    v["parts"] = write_transcript(folder, v, rows)
    if extra:
        v["korean"] = "transcript.ko.md"
        write_transcript(folder, {**v, "caption": {"kind": "사람이 올린 자막", "lang": extra[0]}}, extra[1], "transcript.ko")
    save(folder / "video.json", v)
    return report(folder, v)


def beside(file):
    p = Path(file)
    for ext in (".srt", ".vtt", ".txt"):
        for c in (p.with_suffix(ext), *p.parent.glob(p.stem + ".*" + ext)):
            if c.exists():
                return read_transcript(c)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:s:0", "-f", "srt", "-"], capture_output=True, text=True)
    if not r.stdout.strip():
        raise RuntimeError("자막 없음")
    return parse(r.stdout)


def report(folder, v):
    rows = load(folder, "transcript.json", [])
    c, chars = v["caption"], sum(len(r["text"]) for r in rows)
    print(f"{v['title']}\n{v.get('channel') or '채널 모름'} · {v.get('date') or '날짜 모름'} · {clock(v['length']) if v.get('length') else '길이 모름'}" + (f" · 라이선스: {v['license']}" if v.get("license") else ""))
    print(f"대본: {c['kind']}, {lang_name(c['lang'])}, {chars:,}자 ({c['route']})")
    for t in v.get("tried") or []:
        print(f"  안 된 길: {t}")
    if rows and rows[-1]["t"] is not None and v.get("length") and v["length"] - rows[-1]["t"] - rows[-1]["d"] > max(60, v["length"] * 0.05):
        print(f"  대본이 {clock(rows[-1]['t'])}에서 끝남(영상은 {clock(v['length'])})")
    if v.get("korean"):
        print("한국어 자막도 있음(사람이 올림): transcript.ko.md. 번역할 때 견줄 것")
    if v.get("chapters"):
        print("목차: " + " / ".join(f"{clock(x['t'])} {x['title']}" for x in v["chapters"][:20]))
    for s in (v.get("sponsor") or [])[:6]:
        print(f"광고·협찬으로 보이는 말: {clock(s['t']) if s['t'] is not None else '설명란'} “{s['text']}”")
    if v.get("links"):
        print("설명란 링크: " + ", ".join((f"{x['label']} " if x["label"] else "") + x["url"] for x in v["links"][:8]) + (f" 외 {len(v['links']) - 8}개" if len(v["links"]) > 8 else ""))
    if v.get("parts"):
        print(f"길어서 {len(v['parts'])}부로 나눔. 마지막 부까지 읽을 것:")
        for p in v["parts"]:
            print(f"  {folder / p['file']}  " + (f"{clock(p['from'])}~{clock(p['to'])}" if p["from"] is not None else ""))
    else:
        print(f"읽을 것: {folder / 'transcript.md'}")
    return 0


def listing(target, n, cookies=None):
    """Newest first for a channel. YouTube hands out translated titles, so the real ones are asked for separately."""
    from concurrent.futures import ThreadPoolExecutor
    out = dlp("--extractor-args", "youtubetab:approximate_date", "--flat-playlist", "--playlist-end", n, "-J", target if not re.search(r"youtube\.com/(?:@|c/|channel/|user/)[^/]+/?$", target) else target.rstrip("/") + "/videos", cookies=cookies)
    data = json.loads(out)
    entries = [e for e in data.get("entries") or [] if e.get("id")]

    def title(e):
        try:
            return json.loads(http(f"https://www.youtube.com/oembed?format=json&url=https://youtu.be/{e['id']}"))["title"]
        except Exception:
            return e.get("title") or "(제목 모름)"

    with ThreadPoolExecutor(6) as pool:
        names = list(pool.map(title, entries))
    def day(e):  # YouTube only says "2 weeks ago", "5 years ago"
        if not e.get("timestamp"):
            return "날짜 모름"
        old = (time.time() - e["timestamp"]) / 86400
        return time.strftime("%Y-%m-%d" if old < 25 else "%Y-%m쯤" if old < 360 else "%Y년쯤", time.gmtime(e["timestamp"]))

    print(f"{data.get('title') or target}: {len(entries)}개" + (", 새것부터" if re.search(r"/videos/?$|youtube\.com/@", str(data.get("webpage_url") or target)) else "") + ". 정확한 날짜는 get에서")
    for e, name in zip(entries, names):
        views, state = e.get("view_count"), {"is_live": "방송 중", "is_upcoming": "예정"}.get(e.get("live_status"))
        print("  ".join(x for x in (e["id"], f"{state or (clock(e['duration']) if e.get('duration') else '-'):>8}", day(e), f"조회 {views:>9,}" if views is not None else "", name, f"({e['channel']})" if e.get("channel") and e["channel"] != data.get("channel") else "") if x))
    print("고른 것만: python3 yt.py get ID ID …")
    return 0


# ------------------------------------------------------------------ pictures
def tiles(folder, v, cookies=None):
    """Small pictures of the whole video, evenly spaced: YouTube's own preview strip (about 1 MB an hour), or made from the file."""
    Image = need("PIL.Image", "Pillow")
    info = load(folder, "info.json") or {}
    strip = sorted((f for f in info.get("formats") or [] if f.get("format_note") == "storyboard" and f.get("fps") and (f.get("width") or 0) >= 100), key=lambda f: -f["width"])
    if strip:
        f, pics, i = strip[0], [], 0
        cache = folder / "strip"
        cache.mkdir(exist_ok=True)
        for i, part in enumerate(f["fragments"]):
            p = cache / f"{i:03d}.jpg"
            if not p.exists():
                req = urllib.request.Request(part["url"], headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    p.write_bytes(r.read())
            im = Image.open(p).convert("RGB")
            for y in range(0, im.height - f["height"] + 1, f["height"]):
                for x in range(0, im.width - f["width"] + 1, f["width"]):
                    pics.append(im.crop((x, y, x + f["width"], y + f["height"])))
        step = 1 / f["fps"]
        # yt-dlp divides the length by the number of pictures; the real distance is a round number just above that, and the error adds up to ten seconds an hour
        step = next((n for n in (1, 2, 5, 10, 15, 20, 30, 60) if step <= n < step * 1.1), step)
        return [(n * step, p) for n, p in enumerate(pics) if n * step < (v.get("length") or 1e9)], step
    src = whole(folder, v, cookies)
    step = max(2, (v.get("length") or length_of(src)) / 400)
    out = folder / "strip"
    if not list(out.glob("*.jpg")):
        out.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-skip_frame", "nokey" if step >= 6 else "default", "-i", src, "-vf", f"fps=1/{step}:round=down,scale=320:-2", "-q:v", "4", out / "%04d.jpg"], check=True)
    return [(n * step, Image.open(p).convert("RGB")) for n, p in enumerate(sorted(out.glob("*.jpg")))], step


def whole(folder, v, cookies=None):
    """The video itself in a small size; only when its pieces can't be had one by one."""
    if v.get("file"):
        return Path(v["file"])
    if old := [p for p in folder.glob("video.*") if p.suffix not in (".json", ".part")]:
        return old[0]
    dlp("-f", "bv*[height<=720][height>=360]/bv*/b", "-S", "+size", "-o", folder / "video.%(ext)s", v["url"], cookies=cookies)
    return next(p for p in folder.glob("video.*") if p.suffix not in (".json", ".part"))


def pick_scenes(pics, chapters=(), most=72):
    """Different pictures only: from each unbroken shot its last tile, because slides fill up line by line; a shot seen before is left out."""
    from PIL import Image, ImageChops
    grey = [im.convert("L").resize((128, 72), 4) for _, im in pics]
    small = [im.resize((16, 9), 4) for _, im in pics]
    blocks = lambda a, b: ImageChops.difference(grey[a], grey[b]).resize((16, 9), 4).tobytes()
    # A slide stands still from one tile to the next, a speaker does not. Where both pictures stand still, a few changed blocks
    # are another slide, even a white one with other words; elsewhere the picture as a whole has to change.
    near = [blocks(i, i + 1) for i in range(len(pics) - 1)]
    still = [[i > 0 and near[i - 1][b] < 3 or i < len(near) and near[i][b] < 3 for b in range(144)] for i in range(len(pics))]

    def apart(i, j):
        whole = sum(ImageChops.difference(small[i], small[j]).tobytes()) / 432 / 11
        d = blocks(i, j)
        parts = sorted((d[b] for b in range(144) if still[i][b] and still[j][b]), reverse=True)
        n = max(6, len(parts) // 8)
        return max(whole, sum(parts[:n]) / n / 16) if len(parts) >= 60 else whole

    lit = [i for i, g in enumerate(grey) if g.getextrema()[1] - g.getextrema()[0] > 60]  # not black or empty
    runs = []
    for i in lit:
        if runs and apart(runs[-1][-1], i) < 0.8:
            runs[-1].append(i)
        else:
            runs.append([i])

    def fade(a, b, c):  # one picture melting into the next
        return any(sum(ImageChops.difference(Image.blend(small[a], small[c], k), small[b]).tobytes()) / 432 < 6 for k in (0.25, 0.5, 0.75))

    runs = [r for n, r in enumerate(runs) if len(r) > 1 or not 0 < n < len(runs) - 1 or not fade(runs[n - 1][-1], r[0], runs[n + 1][0])]
    limit = 1
    while True:
        kept = []
        for r in runs:
            if all(apart(r[-1], k) > limit for k in kept):
                kept.append(r[-1])
        if len(kept) <= most:
            break
        limit *= 1.15
    for c in chapters:  # the first good picture of every chapter
        after = next((i for i in lit if c["t"] + 2 <= pics[i][0] <= c["t"] + 60), None)
        if after is not None and all(abs(pics[after][0] - pics[k][0]) > 25 and apart(after, k) > 0.5 for k in kept):
            kept.append(after)
    if lit and all(apart(lit[-1], k) > 0.5 for k in kept):  # the closing card: who paid, whose footage
        kept.append(lit[-1])
    return [pics[i] for i in sorted(kept)]


def sheet(folder, cookies=None):
    folder = Path(folder)
    v = load(folder, "video.json")
    need("PIL", "Pillow")
    from PIL import Image, ImageDraw, ImageFont
    pics, step = tiles(folder, v, cookies)
    scenes, names = pick_scenes(pics, v.get("chapters") or []), []
    font = ImageFont.load_default(20)
    for old in folder.glob("sheet*.jpg"):
        old.unlink()
    for n in range(0, len(scenes), 30):
        some = scenes[n:n + 30]
        w, h = 320, round(320 * some[0][1].height / some[0][1].width)
        im = Image.new("RGB", (5 * (w + 8) + 8, -(-len(some) // 5) * (h + 36) + 8), "white")
        d = ImageDraw.Draw(im)
        for i, (t, p) in enumerate(some):
            x, y = 8 + i % 5 * (w + 8), 8 + i // 5 * (h + 36)
            im.paste(p.resize((w, h)), (x, y))
            d.text((x + 2, y + h + 3), clock(t), fill="black", font=font)
        name = folder / ("sheet.jpg" if len(scenes) <= 30 else f"sheet-{n // 30 + 1}.jpg")
        im.save(name, quality=82)
        names.append(str(name))
    print(f"{len(pics)}장 가운데 서로 다른 장면 {len(scenes)}개: {' '.join(names)}\n그림을 보고 고른 시각을 준다: python3 yt.py frames {folder} " + " ".join(clock(t) for t, _ in scenes[:3]))
    return 0


def trim(im):
    """Cut the flat black frame around a slide, a little outside its edge."""
    from PIL import ImageChops
    r, g, b = im.split()
    lit = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda p: 255 if p > 40 else 0)
    w, h = im.size
    xs, ys = ([i for i, p in enumerate(line.tobytes()) if p > 2] for line in (lit.resize((w, 1), 4), lit.resize((1, h), 4)))
    if not xs or not ys:
        return im
    m = round(h * 0.012)
    l, t, r, b = max(0, xs[0] - m), max(0, ys[0] - m), min(w, xs[-1] + 1 + m), min(h, ys[-1] + 1 + m)
    return im.crop((l, t, r, b)) if 0.3 < (r - l) * (b - t) / (w * h) < 0.95 else im


def frames(folder, times, cookies=None, full=False, crop=None):
    folder = Path(folder)
    v, out = load(folder, "video.json"), folder / "frames"
    need("PIL", "Pillow")
    from PIL import Image
    out.mkdir(exist_ok=True)
    failed = []
    want = [seconds(t) for t in times]
    jobs = [(t, out / f"{clock(t).replace(':', 'm') if t < 3600 else clock(t).replace(':', 'h', 1).replace(':', 'm')}s.jpg") for t in want]
    if crop:  # the same part of every picture, asked for again
        for _, p in jobs:
            p.unlink(missing_ok=True)
    if all(p.exists() for _, p in jobs):
        print("\n".join(f"{clock(t)}  {p}" for t, p in jobs))
        return 0

    def streams():
        if v.get("file"):
            yield v["file"], []
            return
        info = load(folder, "info.json") or {}
        for fresh in (False, True):
            good = [f for f in info.get("formats") or [] if f.get("vcodec") not in (None, "none") and str(f.get("protocol", "")).startswith("http") and 360 <= (f.get("height") or 0) <= 1080]
            live = [f for f in good if int((re.search(r"[?&/]expire[=/](\d+)", f["url"]) or [0, 9e12])[1]) > time.time() + 120]
            for f in sorted(live, key=lambda f: (-f["height"], not str(f["vcodec"]).startswith("avc1")))[:3]:
                yield f["url"], ["-user_agent", (f.get("http_headers") or {}).get("User-Agent", "Mozilla/5.0")]
            if not fresh:
                info = json.loads(dlp("-J", "--no-playlist", v["url"], cookies=cookies))
                save(folder / "info.json", info)
        yield str(whole(folder, v, cookies)), []

    supply, current, errors = streams(), None, []

    def grab(t):
        nonlocal current
        while True:
            if current is None:
                try:
                    current = next(supply)
                except StopIteration:
                    return None
                except Exception as e:
                    errors.append(why(e))
                    return None
            src, opts = current
            r = subprocess.run(["ffmpeg", "-v", "error", *opts, "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, timeout=120)
            if r.stdout:
                return Image.open(io.BytesIO(r.stdout)).convert("RGB")
            errors.append(why(r.stderr.decode("utf-8", "replace")))
            if not r.stderr.strip():
                return None  # past the end of the video
            current = None

    for t, p in jobs:
        if p.exists():
            print(f"{clock(t)}  {p}")
            continue
        if v.get("length") and t > v["length"]:
            print(f"{clock(t)}  영상 길이 {clock(v['length'])}를 넘음")
            continue
        im = None
        if shutil.which("ffmpeg"):
            try:
                im = grab(t)
            except subprocess.TimeoutExpired:
                errors.append("영상 서버가 답하지 않음")
        if im is None:  # better a small picture than none
            try:
                pics, step = tiles(folder, v, cookies)
                im = min(pics, key=lambda x: abs(x[0] - t))[1]
                failed.append(clock(t))
            except Exception as e:
                errors.append(why(e))
                print(f"{clock(t)}  그림을 얻지 못함: {errors[-1]}")
                continue
        if crop:
            l, t0, r, b = (float(x) / 100 for x in crop.split(","))
            im = im.crop((round(im.width * l), round(im.height * t0), round(im.width * r), round(im.height * b)))
        im = im if full or crop else trim(im)
        im.save(p, quality=88)
        print(f"{clock(t)}  {p}  {im.width}×{im.height}")
    if failed:
        print(f"참고: {', '.join(failed)}은 작은 미리보기 그림({errors[-1] if errors else 'ffmpeg 없음'}). 글씨가 안 읽히면 그림 없이 쓴다")
    return 0


# ------------------------------------------------------------------ find and check
def words(t):
    """The words of a sentence without marks and spoken fillers, so that a quotation may leave those out. A number stays what it is: 5.3% is not 53%."""
    t = re.sub(r"(?<![^\W_])(어|음|아|에|예|그|뭐|좀|이제|인제|저|이|uh|um|er|ah)(?![^\W_])", " ", unicodedata.normalize("NFKC", t), flags=re.I)
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)
    t = re.sub(r"(?<=\d)\.(?=\d)", "点", t)
    t = re.sub(r"\s*(?:%|퍼센트|per\s?cent\b)", "pct ", t, flags=re.I)
    t = re.sub(r"(?<![\w)])[-−–](?=\d)", "neg", t)
    return re.findall(r"[^\W_]+", t.lower())


def norm(t):
    return "".join(words(t))


class Speech:
    """The whole transcript as one string of letters and digits that still knows the time of each character and where words begin."""
    def __init__(self, rows):
        self.rows, self.text, self.at, self.heads = rows, "", [], set()
        for i, r in enumerate(rows):
            w = words(r["text"])
            size, j = max(1, sum(map(len, w))), 0
            for x in w:
                self.heads.add(len(self.text))
                self.text += x
                self.at += [(i, (j + k) / size) for k in range(len(x))]
                j += len(x)

    def time(self, pos):
        i, part = self.at[pos]
        r = self.rows[i]
        return None if r["t"] is None else r["t"] + r["d"] * part

    def places(self, bit, start, end=None):
        """Where these letters stand, not counting the 3 in 13 or the art in part. (Korean captions space words freely, so there any syllable may begin.)"""
        latin = re.compile(r"[a-z0-9点]")
        p = self.text.find(bit, start, end)
        while p >= 0:
            q = p + len(bit)
            if (p in self.heads or not latin.match(bit[0])) and (q == len(self.text) or q in self.heads or not (latin.match(bit[-1]) and latin.match(self.text[q]))):
                yield p
            p = self.text.find(bit, p + 1, end)

    def exact(self, quote):
        """(start, end, mended) of every place where the quote is said. … leaves words out; [ ] holds a correction: mended lists it with what the transcript has there."""
        parts = [x for x in re.split(r"(…|\.\.\.|\[[^\]]*\])", quote) if x.strip()]
        bits, seps = [], [[]]
        for x in parts:
            if re.fullmatch(r"…|\.\.\.|\[[^\]]*\]", x):
                seps[-1].append(x)
            elif norm(x):
                bits.append(norm(x))
                seps.append([])
        found = []
        for p in self.places(bits[0], 0) if bits else ():
            end, mended = p + len(bits[0]), []
            for b, sep in zip(bits[1:], seps[1:]):
                far = 700 if any(x[0] != "[" for x in sep) else 40 + len(b)
                q = next(self.places(b, end, end + far + len(b)), None)
                if q is None:
                    break
                mended += [(x[1:-1], self.text[end:q]) for x in sep if x[0] == "["]
                end = q + len(b)
            else:
                before = self.text[max((h for h in self.heads if h < p), default=p):p]
                after = self.text[end:min((h for h in self.heads if h > end), default=len(self.text))] if seps[-1] and end < len(self.text) else ""
                mended = [(x[1:-1], before) for x in seps[0] if x[0] == "["] + mended + ([(x[1:-1], after) for x in seps[-1] if x[0] == "["] if len(seps) > 1 else [])
                found.append((self.time(p), self.time(end - 1), [(a, b) for a, b in mended if norm(a) and norm(a) != b]))
        return found

    def close(self, quote, n=3):
        """Places that sound alike, for a sentence remembered roughly."""
        q, size = norm(quote), max(8, len(norm(quote)))
        grams, scores = {q[i:i + 3] for i in range(len(q) - 2)}, []
        for i in range(0, max(1, len(self.text) - size), max(1, size // 3)):
            w = self.text[i:i + round(size * 1.3)]
            scores.append((sum(w[j:j + 3] in grams for j in range(len(w) - 2)) / max(1, len(grams)), i))
        out = []
        for s, i in sorted(scores, reverse=True)[:12]:
            if s > 0.25 and all(abs(i - k) > size for _, k in out):
                out.append((difflib.SequenceMatcher(None, q, self.text[i:i + round(size * 1.3)], False).ratio(), i))
            if len(out) == n:
                break
        return [(self.time(i), r) for r, i in sorted(out, reverse=True)]


def around(rows, t, before=1, after=2):
    if t is None:
        return ""
    i = max((k for k, r in enumerate(rows) if r["t"] <= t + 0.01), default=0)
    return " ".join(r["text"] for r in rows[max(0, i - before):i + after + 1])


def find(folder, words):
    v, rows = load(folder, "video.json"), load(folder, "transcript.json")
    s = Speech(rows)
    if hits := s.exact(words):
        for a, b, _ in hits[:8]:
            print("시간이 없는 대본에 있음" if a is None else f"{clock(a)}~{clock(b)}  {(v.get('link') or '') and v['link'] + str(int(a))}\n    {around(rows, a)}")
        return 0
    near = s.close(words)
    print("그대로는 없음." + (" 비슷한 곳:" if near else ""))
    for t, r in near:
        print(f"{clock(t) if t is not None else '-'}  {around(rows, t, 0, 3)}")
    return 0


MARK = rf"\[(?:[^\[\]\d][^\[\]]{{0,20}} )?({STAMP})(?:\s*[-~–]\s*{STAMP})?\]"  # [12:30], [7월 12:30], [12:30–13:10]


def pieces(path):
    """(text, [(url, label)]) of every paragraph or row of a docx, xlsx, md, html or txt. In the text a time reads [12:30], a mark for an outside source [@]."""
    p = Path(path)
    if p.suffix.lower() == ".docx":
        z = zipfile.ZipFile(p)
        rel = {}
        for x in re.findall(r"<Relationship [^>]*>", z.read("word/_rels/document.xml.rels").decode()):
            a = dict(re.findall(r'(\w+)="([^"]*)"', x))
            rel[a.get("Id")] = html.unescape(a.get("Target", ""))
        xml = z.read("word/document.xml").decode("utf-8")
        said = lambda x: html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", x)))

        def run(m):  # the tinted chip the kit makes of [12:30]
            t = said(m[0]).strip("\u00a0 ")
            return f"<w:t>[{html.escape(t)}]</w:t>" if "<w:shd " in m[0] and re.fullmatch(MARK, f"[{t}]".replace("\u00a0", " ")) else m[0]
        for x in re.findall(r"<w:tr[ >](?:(?!<w:tr[ >]).)*?</w:tr>|<w:p[ >].*?</w:p>", xml, re.S):
            links = [(rel.get(i, ""), said(t)) for i, t in re.findall(r'<w:hyperlink [^>]*r:id="([^"]+)"[^>]*>(.*?)</w:hyperlink>', x, re.S)]
            x = re.sub(r'<w:hyperlink [^>]*w:anchor="src_.*?</w:hyperlink>', "<w:t>[@]</w:t>", x, flags=re.S)
            x = re.sub(r"<w:r>.*?</w:r>|<w:r .*?</w:r>", run, x, flags=re.S)
            yield " ".join(said(q).replace("\u00a0", " ") for q in re.findall(r"<w:p[ >].*?</w:p>", x, re.S)), links
    elif p.suffix.lower() == ".xlsx":
        def stamp(v):  # a cell in the format m:ss comes back as a time of day or a duration
            return (v.hour * 3600 + v.minute * 60 + v.second) if hasattr(v, "hour") and not hasattr(v, "year") else v.total_seconds() if hasattr(v, "total_seconds") else None

        for ws in need("openpyxl").load_workbook(p):
            for row in ws.iter_rows():
                start = None if any(c.hyperlink and "t=" not in (c.hyperlink.target or "") for c in row) else next((c for c in row if stamp(c.value) is not None), None)
                yield " ".join(str(c.value) for c in row if isinstance(c.value, str)) + (f" [{clock(stamp(start.value))}]" if start else ""), [(c.hyperlink.target or "", clock(stamp(c.value)) if stamp(c.value) is not None else "") for c in row if c.hyperlink]
    else:
        text = p.read_text(encoding="utf-8")
        if p.suffix.lower() in (".html", ".htm"):
            text = re.sub(r"<a [^>]*href=[\"']([^\"']+)[^>]*>(.*?)</a>", lambda m: f"[{m[2]}]({m[1]})", text, flags=re.S)
            text = html.unescape(re.sub(r"<[^>]+>", " ", text))
        for line in text.splitlines():
            links = [(m[2], m[1]) for m in re.finditer(r"\[([^\]]*)\]\((https?://[^\s)]+)\)", line)]
            bare = [(u, "") for u in re.findall(r"(?<!\()https?://[^\s)\"'>]+", line)]
            yield re.sub(r"\[([^\]]*)\]\((https?://[^\s)]+)\)", lambda m: f"[{m[1]}]" if re.search(r"[?&#]t=", m[2]) else f"{m[1]}[@]", line), links + bare


def check(doc, folders, show=False):
    """Second look at a finished note. It only tells; the writer decides."""
    videos, notes, mended = {}, [], []
    for f in folders:
        v = load(f, "video.json")
        videos[v["id"]] = {**v, "speech": Speech(load(f, "transcript.json", [])), "used": []}
    short = lambda t: t if len(t) <= 40 else t[:38] + "…"
    links = marks = quotes = good = translated = outside = 0
    for text, urls in pieces(doc):
        here, entry = [], False
        for u, label in urls:
            vid = youtube_id(u) or next((k for k, v in videos.items() if v.get("link") and u.startswith(v["link"])), None)
            t = re.search(r"[?&#]t=(\w+)", u)
            if not vid or not t:
                entry = True
                continue
            links += 1
            s = seconds(t[1])
            if (m := re.search(STAMP, label)) and abs(seconds(m[0]) - s) > 1:
                notes.append(f"글자는 {m[0]}인데 링크는 {clock(s)}: {u}")
            if vid not in videos:
                notes.append(f"다른 영상의 링크: {u}")
                continue
            here.append((vid, s))
        for m in re.finditer(MARK, text):  # times without a link: notes about a file, or a link left out
            s = seconds(m[1])
            if all(abs(s - x) > 1 for _, x in here):
                marks += 1
                here += [(k, s) for k in videos] if len(videos) == 1 else []
        for vid, s in here:
            videos[vid]["used"].append(s)
            if videos[vid].get("length") and s > videos[vid]["length"]:
                notes.append(f"영상 길이({clock(videos[vid]['length'])})를 넘는 시각: {clock(s)}")
        if show and here:  # the note beside what is said at that moment
            print(f"\n· {text.strip()[:150]}")
            for vid, s in here:
                print(f"    {clock(s)} {around(videos[vid]['speech'].rows, s, 0, 3)[:170]}")
        if entry:  # a line of the source list: what stands in 「 」 is a title
            text = re.sub(r"「[^」]*」", lambda m: " " * len(m[0]), text)
        found = [(m.end(), m[1]) for m in re.finditer(r"“([^“”]+)”", text)]
        rest = re.sub(r"“[^“”]+”", lambda m: " " * len(m[0]), text)
        found += [(m.end(), m[1]) for m in re.finditer(r'"([^"]+)"', rest)]
        found += [(m.end(), m[1]) for m in re.finditer(r"‘([^‘]{12,}?)’(?!\w)", rest)]
        found += [(m.end(), m[1]) for m in re.finditer(r"「([^「」]{12,})」", rest)]
        for end, q in found:
            if len(norm(q)) < 6 or any(norm(q) == norm(v["title"] or "") for v in videos.values()):
                continue
            pool = [videos[k] for k in dict.fromkeys(k for k, _ in here)] or list(videos.values())
            hits = [(v["id"], *h) for v in pool for h in v["speech"].exact(q)]
            mark = re.search(r"\[@\]|" + MARK, text[end:])
            if not hits and (mark and mark[0] == "[@]" or entry and not here):
                outside += 1
                continue
            if not hits and re.search("[가-힣]", q) and all((v["caption"]["lang"] or "")[:2] != "ko" for v in pool if v.get("caption")):
                translated += 1
                continue
            quotes += 1
            if not hits:
                near = pool[0]["speech"].close(q, 1)
                notes.append(f"대본에 없는 인용(밖의 자료나 내 말이면 무시): “{short(q)}”" + (f" 비슷한 곳 {clock(near[0][0])}: {around(pool[0]['speech'].rows, near[0][0], 0, 1)[:90]}" if near and near[0][0] is not None and near[0][1] > 0.5 else ""))
                continue
            right = [h for h in hits if h[1] is None or not here or any(k == h[0] and h[1] - 20 <= s <= h[2] + 5 for k, s in here)]
            if not right:
                notes.append(f"시각이 다른 인용: “{short(q)}”은 {clock(hits[0][1])}")
            else:
                good += 1
            mended += [f"[{a}] ← " + (f"대본은 ‘{b}’" if b else "대본에 없이 끼워 넣음") for a, b in (right or hits)[0][3]]
    print(f"시각 {links + marks}개" + (f"(링크 없는 것 {marks}개)" if marks else "") + f", 대본에서 찾은 인용 {good}/{quotes}개" + (f", 번역해 따옴표에 넣은 문장 {translated}개(원문과 견줘 볼 것)" if translated else "") + (f", 밖의 출처가 붙은 인용 {outside}개(보지 않음)" if outside else ""))
    if mended:
        print("인용에서 고친 말: " + " / ".join(dict.fromkeys(mended)))
    for v in videos.values():
        if not v["used"] or not v.get("length") or str(doc).endswith(".xlsx"):
            continue
        points = [0, *sorted(v["used"]), v["length"]]
        gaps = [(a, b) for a, b in zip(points, points[1:]) if b - a > max(420, v["length"] * 0.14)]
        if gaps:
            notes.append(f"{short(v['title'])}: 가리키는 시각이 없는 구간 {', '.join(f'{clock(a)}~{clock(b)}' for a, b in gaps)}. 뺄 만해서 뺀 것인지 볼 것")
    if not links + marks + quotes:
        print("참고: 대본과 견줄 시각도 인용도 없음. 확인된 것이 없다는 뜻")
    else:
        print("\n".join(f"참고: {n}" for n in dict.fromkeys(notes)) or "시각과 인용에 걸리는 것 없음")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = {n: sub.add_parser(n) for n in ("get", "list", "sheet", "frames", "find", "check")}
    s["get"].add_argument("target", nargs="+")
    s["get"].add_argument("--dir", default="yt")
    for o in ("--transcript", "--lang"):
        s["get"].add_argument(o)
    for o in ("--listen", "--no-listen", "--fast", "--again"):
        s["get"].add_argument(o, action="store_true")
    s["list"].add_argument("target")
    s["list"].add_argument("--n", type=int, default=30)
    s["sheet"].add_argument("folder")
    s["frames"].add_argument("folder")
    s["frames"].add_argument("times", nargs="+")
    s["frames"].add_argument("--full", action="store_true", help="검은 테두리를 자르지 않는다")
    s["frames"].add_argument("--crop", help="왼쪽,위,오른쪽,아래를 퍼센트로")
    for n in ("get", "list", "sheet", "frames"):
        s[n].add_argument("--cookies")
    s["find"].add_argument("folder")
    s["find"].add_argument("words")
    s["check"].add_argument("doc")
    s["check"].add_argument("folders", nargs="+")
    s["check"].add_argument("--show", action="store_true", help="링크마다 그때 나온 말을 나란히 보여 준다")
    a = p.parse_args()
    try:
        if a.cmd == "get":
            bad = 0
            for i, t in enumerate(a.target):
                if i:
                    print()
                try:
                    bad |= get(t, argparse.Namespace(**vars(a))) or 0
                except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                    bad = 1
                    print(f"{t}: {why(e)}")
            return bad
        return {"list": lambda: listing(a.target, a.n, a.cookies), "sheet": lambda: sheet(a.folder, a.cookies), "frames": lambda: frames(a.folder, a.times, a.cookies, a.full, a.crop),
                "find": lambda: find(a.folder, a.words), "check": lambda: check(a.doc, a.folders, a.show)}[a.cmd]()
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        print(f"{why(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
