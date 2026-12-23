"""Reading: find the sheet in a photo, turn and flatten it, read every line with two engines, put the lines in order.
Used by ocr.py. RapidOCR (PP-OCRv5 Korean) reads, Tesseract is the independent second reading."""
import difflib, glob, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("OCR_HOME") or ("/workspace/.ocr" if os.access("/workspace", os.W_OK) else Path.home() / ".cache/clawpod-ocr"))
sys.path.insert(0, str(HOME / "py"))
try:
    import cv2, numpy as np, rapidocr  # noqa: F401
except ImportError:
    subprocess.run(["bash", str(HERE / "setup.sh")])
    try:
        import cv2, numpy as np, rapidocr  # noqa: F401
    except ImportError:
        sys.exit("엔진을 설치하지 못했습니다(네트워크 확인). 그림은 직접 열어 읽을 수 있습니다: convert 사진.jpg -auto-orient -crop 900x500+0+0 +repage -resize 200% 조각.png")
cv2.setNumThreads(1)
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".heic", ".heif", ".avif"}
MARK = r"(?:\d{1,4}[./-]\d{1,2}(?:[./-]\d{1,2})?\s|제\s?\d+\s?[조장절항]|[①-⑳]|\d{1,2}[.)]\s|\(\d{1,2}\)|[가-하][.)]\s|[-·•※○●□■◦☐☑▪]|\[|<|붙임|시행\s|접수\s|입금\s?계좌|[A-Z]\.\s)"


# ── tesseract ────────────────────────────────────────────────────────────────────────────────────────────
def tesseract():
    """(command, environment, arguments) or None. The copy under HOME survives a pod restart, the one in /usr does not."""
    own = HOME / "tess/usr"
    if (own / "bin/tesseract").exists():
        env = {**os.environ, "OMP_THREAD_LIMIT": "1", "LD_LIBRARY_PATH": ":".join(glob.glob(str(own / "lib/*-linux-gnu")))}
        cmd, data = str(own / "bin/tesseract"), next(iter(glob.glob(str(own / "share/tesseract-ocr/*/tessdata"))), None)
    elif shutil.which("tesseract"):
        env, cmd, data = {**os.environ, "OMP_THREAD_LIMIT": "1"}, "tesseract", None
    else:
        return None
    args = ["--tessdata-dir", data] if data else []
    have = subprocess.run([cmd, *args, "--list-langs"], env=env, capture_output=True, text=True).stdout.split()
    lang = next((l for l in ("Hangul", "script/Hangul", "kor+eng", "kor") if all(p in have for p in l.split("+"))), None)
    return (cmd, env, [*args, "-l", lang]) if lang else None


def second_opinion(crops, texts, tess):
    """Line crops on white pages with a fixed line height, read in one go: no layout analysis to go wrong.
    Bare numbers and codes go on pages of their own, several to a line, with only their characters allowed: alone on a line Tesseract drops them."""
    H, PAD = 48, 22
    tiles = []
    for c in crops:
        s = H / c.shape[0]
        g = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA).astype(np.float32)
        lo, hi = np.percentile(g, 2), np.percentile(g, 85)
        g = np.clip((g - lo) * 255 / max(20, hi - lo), 0, 255).astype(np.uint8)
        tiles.append(g)
    bare = [i for i, t in enumerate(texts) if re.fullmatch(r"[-△▲(]?[\d.,:/\- ]*\d[\d.,:/\- ]*[)%]?", t)]
    code = [i for i, t in enumerate(texts) if re.search(r"[A-Z]", t) and re.search(r"\d", t) and re.fullmatch(r"[A-Z0-9 /.-]+", t)]
    other = sorted(set(range(len(crops))) - set(bare) - set(code))
    allow = "tessedit_char_whitelist=0123456789.,:/-"
    args = tess[2][:-1]
    have_eng = glob.glob(args[1] + "/eng.traineddata") if len(args) > 1 and args[0] == "--tessdata-dir" else True
    out = [""] * len(crops)
    for group, width, extra in ((other, 1, tess[2]), (bare, 1500, [*args, "eng", "-c", allow + "()%"] if have_eng else tess[2]),
                                (code, 1500, [*args, "eng", "-c", allow + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"] if have_eng else tess[2])):
        rows = []  # [(x, index)] per line
        for i in group:
            w = tiles[i].shape[1]
            if not rows or rows[-1][-1][0] + tiles[rows[-1][-1][1]].shape[1] + 110 + w > width:
                rows.append([(40, i)])
            else:
                rows[-1].append((rows[-1][-1][0] + tiles[rows[-1][-1][1]].shape[1] + 110, i))
        for a in range(0, len(rows), 60):  # shortcut: 60 lines a sheet keeps the sheet below Tesseract's 32767 px
            part = rows[a:a + 60]
            page = np.full((len(part) * (H + PAD) + 2 * PAD, max(r[-1][0] + tiles[r[-1][1]].shape[1] for r in part) + 40), 255, np.uint8)
            for n, r in enumerate(part):
                for x, i in r:
                    page[PAD + n * (H + PAD):PAD + n * (H + PAD) + H, x:x + tiles[i].shape[1]] = tiles[i]
            p = subprocess.run([tess[0], "-", "-", *extra, "--psm", "6", "--dpi", "300", "-c", f"preserve_interword_spaces={int(width == 1)}", "-c", "tessedit_create_tsv=1"],
                               input=cv2.imencode(".png", page)[1].tobytes(), env=tess[1], capture_output=True)
            for l in p.stdout.decode("utf-8", "replace").split("\n")[1:]:
                c = l.split("\t")
                if len(c) == 12 and c[0] == "5" and c[11].strip():
                    n, x = int((int(c[7]) + int(c[9]) / 2 - PAD / 2) // (H + PAD)), int(c[6]) + int(c[8]) / 2
                    if 0 <= n < len(part):
                        i = next((i for x0, i in reversed(part[n]) if x >= x0 - 55), part[n][0][1])
                        out[i] += (" " if out[i] else "") + c[11]
    return out


# ── page picture: find the sheet, turn it upright, straighten ───────────────────────────────────────────
def load(path):
    if Path(path).suffix.lower() in (".heic", ".heif", ".avif", ".gif", ".webp"):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["convert", f"{path}[0]", "-auto-orient", f"{t}/a.png"], check=True, capture_output=True)
            return cv2.imread(f"{t}/a.png")
    im = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    if im is not None and im.ndim == 3 and im.shape[2] == 4:  # transparent screenshots: put them on white
        a = im[..., 3:] / 255.0
        return (im[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
    im = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)  # applies the camera's EXIF rotation
    if im is None:
        raise ValueError(f"{path}: 그림으로 열 수 없습니다")
    return im


def engine(threads, seek=1600):
    """seek: longest side of the picture in which text lines are searched. Letters are always read from the full picture."""
    import logging
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR
    logging.disable(logging.WARNING)
    # use_cls off: its per-line 180 degree guess turned good Korean lines upside down; upright() decides once per page
    return RapidOCR(params={"Rec.lang_type": LangRec.KOREAN, "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.MOBILE,
                            "Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.MOBILE,
                            "Global.use_cls": False, "Global.text_score": 0.0, "Global.max_side_len": 5000,
                            "Det.limit_type": "max", "Det.limit_side_len": seek, "Rec.rec_batch_num": 1,  # a batch is padded to its longest line: slower
                            "EngineConfig.onnxruntime.intra_op_num_threads": threads})


def numbers_engine(threads=1):
    """PP-OCRv6 (Latin, digits, Chinese): the third reader, for numbers and codes only. It knows no Hangul."""
    from rapidocr import RapidOCR
    return RapidOCR(params={"Rec.rec_batch_num": 1, "Global.use_cls": False, "Global.text_score": 0.0, "EngineConfig.onnxruntime.intra_op_num_threads": threads})


MIRROR = "https://huggingface.co/ml-resources/RapidOCR/resolve/main/onnx/"  # same files; RapidOCR checks their SHA-256 itself


def fetch():
    """Load every model once, so that the files are there before workers start or the network goes away."""
    import urllib.request
    line = np.full((48, 200, 3), 255, np.uint8)
    for make, det in ((engine, True), (engine, False), (numbers_engine, False)):
        for attempt in range(4):
            try:
                e = make(1)
                run(e, cv2.resize(line, None, fx=2, fy=4) if det else line, det=det, rec=not det)
                break
            except Exception as x:
                m = re.search(r"https?://\S+?/onnx/(\S+\.onnx)", str(x) + str(x.__cause__ or ""))
                if not m or attempt == 3:
                    raise
                dst = Path(sys.modules["rapidocr"].__file__).parent / "models" / Path(m[1]).name
                print(f"모델을 다른 곳에서 받습니다: {dst.name}", flush=True)
                with urllib.request.urlopen(MIRROR + m[1], timeout=60) as r:
                    data = r.read()
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)


def run(eng, im, det=True, rec=True):
    """Every switch each time: the engine remembers the last call's."""
    return eng(im, use_det=det, use_cls=False, use_rec=rec, return_word_box=det and rec, return_single_char_box=det and rec, text_score=0.0)


def ordered(q):
    """Corners clockwise, starting so that the first edge points right."""
    q = np.float32(q)
    c = q.mean(0)
    q = q[np.argsort(np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]))]
    e = np.roll(q, -1, 0) - q
    return np.roll(q, -int(np.argmax(e[:, 0] / (np.linalg.norm(e, axis=1) + 1e-6))), 0)


def quads(eng, im):
    r = run(eng, im, rec=False)
    b = getattr(r, "boxes", None)
    return np.float32([ordered(q) for q in b]) if b is not None and len(b) else np.zeros((0, 4, 2), np.float32)


def side(q):
    return (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2, (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2


def cut(im, q, pad=0.0):
    """The quad as an upright rectangle, and the matrix that maps page points into it."""
    w, h = side(q)
    w, h = max(8, int(round(w))), max(8, int(round(h)))
    p = pad * h
    M = cv2.getPerspectiveTransform(np.float32(q), np.float32([[p, p], [w + p, p], [w + p, h + p], [p, h + p]]))
    return cv2.warpPerspective(im, M, (int(w + 2 * p), int(h + 2 * p)), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), M


def sheet(im, boxes):
    """Corners of the paper on its background, or None."""
    h, w = im.shape[:2]
    s = 700 / max(h, w)
    small = cv2.GaussianBlur(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), (0, 0), 2.5)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    best = None
    masks = [cv2.threshold(ch, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1] for ch in (small[..., 0], hsv[..., 2], 255 - hsv[..., 1])]
    masks.append(~cv2.dilate(cv2.Canny(hsv[..., 2], 12, 40), np.ones((3, 3), np.uint8)))
    for m in masks:
        m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            area = cv2.contourArea(c)
            if area < 0.15 * m.size:
                continue
            hull = cv2.convexHull(c)
            q = next((a for e in (.015, .02, .03, .04, .06) if len(a := cv2.approxPolyDP(hull, e * cv2.arcLength(hull, True), True)) == 4), None)
            if q is None or cv2.contourArea(q) > .93 * m.size or area < .93 * cv2.contourArea(q):
                continue
            q = q.reshape(4, 2).astype(np.float32) / s
            inside = np.mean([cv2.pointPolygonTest(q.reshape(-1, 1, 2), tuple(map(float, b.mean(0))), False) >= 0 for b in boxes]) if len(boxes) else 0
            if inside > .97 and (best is None or cv2.contourArea(q) > cv2.contourArea(best)):
                best = q
    if best is None:
        return None
    c = best.mean(0)
    q = np.float32(sorted(best, key=lambda p: np.arctan2(p[1] - c[1], p[0] - c[0])))
    return np.roll(q, -int(np.argmin(q.sum(1))), 0)


def upright(eng, im, boxes):
    """Quarter turns clockwise that make the text read normally: read the longest lines each way and keep the most confident."""
    long_ = sorted(boxes, key=lambda q: -max(side(q)))[:8]
    if not long_:
        return 0, 0
    tall = sum(max(side(q)) * (1 if side(q)[1] > side(q)[0] else -1) for q in long_) > 0
    best = (-1, 0)
    for k in ((1, 3) if tall else (0, 2)):
        score = []
        for q in long_[:6]:
            c = np.rot90(cut(im, q)[0], -k)
            r = run(eng, np.ascontiguousarray(c), det=False)
            t = "".join(r.txts or ())
            score.append(r.scores[0] * min(1, len(t) * c.shape[0] / c.shape[1] / .8) if t else 0)
        best = max(best, (float(np.mean(score)), k))
        if best[0] > .9:
            break  # upside-down Korean never reads this surely
    return best[1], best[0]


def flatten(eng, im):
    """-> straight page picture, 3x3 matrix original -> straight, curve that was ironed out (or None), remark, line height"""
    h, w = im.shape[:2]
    s = min(1, 1280 / max(h, w))
    boxes = quads(eng, cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im) / s
    M, note, line = np.eye(3), "", 99.0
    q = sheet(im, boxes)
    if q is not None:
        W, H = (int(max(np.linalg.norm(q[a] - q[b]), np.linalg.norm(q[c] - q[d]))) for a, b, c, d in ((0, 1, 3, 2), (0, 3, 1, 2)))
        M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [W, 0], [W, H], [0, H]])).astype(float)
        w, h, note = W, H, "사진에서 종이만 잘라 폈음"
    if len(boxes):
        boxes = cv2.perspectiveTransform(boxes.reshape(-1, 1, 2), M).reshape(-1, 4, 2).astype(np.float32)
        now = cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_AREA) if q is not None else im
        k, sure = upright(eng, now, boxes)
        if k:
            R = {1: [[0, -1, h], [1, 0, 0], [0, 0, 1]], 2: [[-1, 0, w], [0, -1, h], [0, 0, 1]], 3: [[0, 1, 0], [-1, 0, w], [0, 0, 1]]}[k]
            M = np.float64(R) @ M
            boxes = cv2.perspectiveTransform(boxes.reshape(-1, 1, 2), np.float64(R)).reshape(-1, 4, 2).astype(np.float32)
            w, h = (h, w) if k % 2 else (w, h)
            note += ("; " if note else "") + {1: "오른쪽으로 90도 돌림", 2: "위아래를 바로잡음", 3: "왼쪽으로 90도 돌림"}[k]
        if sure < .5:
            note += ("; " if note else "") + "글자 방향이 확실하지 않음(세로쓰기이거나 매우 흐림)"
        # what is left of the tilt, from the text lines
        e = []
        for b in boxes:
            o = ordered(b)
            d = (o[1] + o[2] - o[0] - o[3])
            if d[0] > 0:
                e.append((np.degrees(np.arctan2(d[1], d[0])), d[0]))
        e.sort()
        acc, half, angle = 0, sum(x for _, x in e) / 2, 0
        for a, x in e:
            acc += x
            if acc >= half:
                angle = a
                break
        line = float(np.median([min(side(b)) for b in boxes]))
        zoom = float(np.clip(34 / max(line, 1), 1, 2.5)) if max(h, w) < 2600 else 1.0  # tiny text reads better enlarged
        if abs(angle) > .15 or zoom > 1.05:
            R = np.vstack([cv2.getRotationMatrix2D((w / 2, h / 2), angle, zoom), [0, 0, 1]])
            t = np.radians(abs(angle))
            W, H = int((w * np.cos(t) + h * np.sin(t)) * zoom), int((h * np.cos(t) + w * np.sin(t)) * zoom)
            R[0, 2] += (W - w) / 2
            R[1, 2] += (H - h) / 2
            M, w, h, line = R @ M, W, H, line * zoom
        boxes = cv2.perspectiveTransform(boxes.reshape(-1, 1, 2), R if abs(angle) > .15 or zoom > 1.05 else np.eye(3)).reshape(-1, 4, 2)
    page = im if np.allclose(M, np.eye(3)) else cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    page = daylight(no_desk(page))
    flat = iron(page, boxes)
    if flat:
        return flat[0], M, flat[1], note + (("; " if note else "") + "휜 종이를 폈음" if flat[2] else ""), line
    return page, M, None, note, line


TERMS = [(1, 0), (2, 0), (3, 0), (4, 0), (1, 1), (2, 1), (3, 1)]  # powers of x and y: a bent page sheds its curve with these


def bend(coef, x, y, w, h):
    X, Y = x / w - .5, y / h - .5
    return sum(c * X ** a * Y ** b for c, (a, b) in zip(coef, TERMS)) * h


def iron(im, boxes):
    """Straighten lines that curve (book spine, curled receipt). Fits one smooth surface to all text lines; None when the page is flat."""
    h, w = im.shape[:2]
    em = float(np.median([min(side(b)) for b in boxes])) if len(boxes) else 0
    if em < 6:
        return None
    s = 14 / em
    g = cv2.cvtColor(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    H, W = g.shape
    ink = ((cv2.blur(cv2.dilate(g, np.ones((15, 15), np.uint8)), (15, 15)).astype(int) - g) > 45).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((1, 19), np.uint8)))
    A, y, wt, k = [], [], [], 0
    for i in range(1, n):
        a, b, cw, ch, area = st[i]
        if cw < 100 or ch > 14 + .12 * cw or area < 3 * cw:
            continue
        m = (lab[b:b + ch, a:a + cw] == i) & (ink[b:b + ch, a:a + cw] > 0)
        pts = []
        for x in range(0, cw - 11, 12):
            r = np.where(m[:, max(0, x - 12):x + 24].any(1))[0]
            if len(r) > 5:
                pts.append((a + x + 6, b + (r[0] + r[-1]) / 2))
        if len(pts) > 6:
            for x, v in pts:
                A.append((k, x, v))
            k += 1
    if k < 4:
        return None
    A = np.array(A)
    X, Y = A[:, 1] / W - .5, A[:, 2] / H - .5
    D = np.zeros((len(A), k + len(TERMS)))
    D[np.arange(len(A)), A[:, 0].astype(int)] = 1
    for j, (p, q) in enumerate(TERMS):
        D[:, k + j] = X ** p * Y ** q
    use = np.ones(len(A), bool)
    for _ in range(3):  # drop points the fit cannot explain: ruled lines, stamps
        R = np.vstack([D[use], np.hstack([np.zeros((len(TERMS), k)), np.eye(len(TERMS)) * .02])])
        z = np.linalg.lstsq(R, np.concatenate([Y[use], np.zeros(len(TERMS))]), rcond=None)[0]
        e = np.abs(D @ z - Y)
        use = e < max(2.5 * np.median(e), 1.5 / H)
    coef = z[k:]
    gx, gy = np.meshgrid(np.linspace(A[:, 1].min(), A[:, 1].max(), 20), np.linspace(A[:, 2].min(), A[:, 2].max(), 20))
    d = bend(coef, gx, gy, W, H)
    if np.ptp(d, axis=1).max() < 3.5 or np.median(e) * H > 1.6 or use.mean() < .6:
        return None
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    curved = [c if a > 1 else 0 for c, (a, _) in zip(coef, TERMS)]  # without the plain slant, which every scan has
    return cv2.remap(im, xx, (yy + bend(coef, xx, yy, w, h)).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), [float(c) for c in coef], bool(np.ptp(bend(curved, gx, gy, W, H), axis=1).max() > 5)


def no_desk(im):
    """Slivers of dark desk or scanner lid left along the edge of the page become paper. Printed bands with writing in them stay."""
    H, W = im.shape[:2]
    s = 700 / max(H, W)
    small = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    g = small.max(2)
    if np.median(g) < 60 and np.percentile(g, 99) > 3 * np.median(g):
        return im  # a dark screen
    paper = cv2.blur(cv2.morphologyEx(cv2.copyMakeBorder(g, 45, 45, 45, 45, cv2.BORDER_REFLECT), cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)), (31, 31))[45:-45, 45:-45]
    dark = cv2.morphologyEx(cv2.copyMakeBorder((g < .66 * np.maximum(paper, np.median(g) * .6)).astype(np.uint8), 4, 4, 4, 4, cv2.BORDER_REPLICATE), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))[4:-4, 4:-4]
    n, lab, st, _ = cv2.connectedComponentsWithStats(dark, connectivity=8)
    h, w = g.shape
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    out = np.zeros_like(dark)
    for i in edge[edge > 0]:
        m = (lab == i).astype(np.uint8)
        y, x = np.where(m)
        depth = np.percentile(np.minimum.reduce([y, x, h - 1 - y, w - 1 - x]), 98)
        inside = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).sum() - m.sum()
        if depth < .07 * max(h, w) and inside < .06 * m.sum() + 40:
            out |= m
    if not out.any():
        return im
    mask = cv2.resize(cv2.dilate(out, np.ones((7, 7), np.uint8)), (W, H), interpolation=cv2.INTER_NEAREST) > 0
    colour = np.median(small[(out == 0) & (g > .8 * paper)], axis=0) if ((out == 0) & (g > .8 * paper)).any() else np.array([245, 245, 245])
    level = cv2.resize(np.where(out > 0, paper, np.maximum(paper, 1)).astype(np.float32), (W, H)) / max(1.0, float(colour.max()))
    im = im.copy()
    im[mask] = np.clip(colour[None] * level[mask][:, None], 0, 255).astype(np.uint8)
    return im


def daylight(im):
    """Even out shadows and dim light, so that paper is white. Dark screens stay dark."""
    g = im.max(2)  # the brightest channel, so that coloured paper keeps its colour
    s = 300 / max(g.shape)
    small = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    bg = cv2.GaussianBlur(cv2.medianBlur(cv2.dilate(small, np.ones((9, 9), np.uint8)), 15), (0, 0), 5)
    strokes = small.astype(int) - cv2.medianBlur(small, 31)
    if np.median(small) < 110 and np.percentile(strokes, 99) > -np.percentile(strokes, 1) or np.percentile(bg, 10) > 215:
        return im
    bg = np.maximum(cv2.resize(bg, g.shape[::-1], interpolation=cv2.INTER_CUBIC), 25).astype(np.float32)
    return np.clip(im * (246 / bg)[..., None], 0, 255).astype(np.uint8)


# ── one line: spaces, symbols, words ─────────────────────────────────────────────────────────────────────
def ink_of(crop):
    """Line crop -> 64 px high, dark text on light, and its ink mask."""
    s = 64 / crop.shape[0]
    c = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    m = np.median(c)
    if m < 128 and np.percentile(c, 98) - m > m - np.percentile(c, 2):
        c = 255 - c
    bg = cv2.blur(cv2.dilate(c, np.ones((15, 15), np.uint8)), (41, 41))
    d = bg.astype(int) - c
    return c, d > max(25, .35 * np.percentile(d, 97))


def kind(c):
    return "K" if "가" <= c <= "힣" else "D" if c.isdigit() else "A" if c.isalpha() else c


def limit(a, b, base):
    """Widest blank (in line heights) that still belongs to one word. Measured on 13,000 letter pairs in seven fonts."""
    p = kind(a) + kind(b)
    if a in "([-*“" or b in ")]-*,.”’!?%:":
        return 9
    if "/" in (a, b):
        return .2
    if "×" in (a, b) and (a + b).strip("×").isdigit():
        return .3
    if p == "DD" or a == ":":
        return .25 if a == ":" else .33
    if a in ".,":
        return {"D": .25, "A": .3}.get(p[1], .12)
    return base + (.02 if p in ("DK", "KA", "AK", "DA") or b == "(" else 0)


def respace(chars, ink, other=""):
    """[(char, centre x in 64 px units, space after?)] -> set the spaces the engine dropped, from the blank columns between letters."""
    col = ink[6:58].any(0)
    gap = []
    for (a, x, *_), (b, y, *_) in zip(chars, chars[1:]):
        best = run = 0
        for v in col[int(x):int(y) + 1]:
            run = 0 if v else run + 1
            best = max(best, run)
        gap.append(best / 64)
    kk = sorted(g for g, a, b in zip(gap, chars, chars[1:]) if kind(a[0]) + kind(b[0]) == "KK")
    usual = kk[len(kk) // 3] if len(kk) > 2 else .06
    base = max(.185, usual + .115)  # letter-spaced titles: 사 업 자 등 록 증 stays one word unless a gap stands out
    out = []
    for i, c in enumerate(chars):
        sp = bool(c[2])
        if not sp and i < len(gap):
            t = limit(c[0], chars[i + 1][0], base)
            sp = gap[i] >= t
            if abs(gap[i] - t) < .045 and not chars[i + 1][0] in ".,":  # too close to call: ask the second engine
                l, r = "".join(x[0] for x in chars[max(0, i - 1):i + 1]), "".join(x[0] for x in chars[i + 1:i + 3])
                sp = True if f"{l} {r}" in other else False if l + r in other else sp
        out.append((c[0], c[1], sp, c[3]))
    return out


def symbols(chars, ink):
    """Check boxes, circles and triangles the engine cannot spell, and ink it left out ([?])."""
    n, _, st, ce = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    col = ink.any(0)
    add = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not (22 <= h <= 60 and 20 <= w <= 64 and .78 <= w / h <= 1.32) or y < 1 or y + h > 63:
            continue
        m = (ink[y:y + h, x:x + w]).astype(np.uint8)
        tri = m[:h // 4].any(0).mean() < .5 and m[-max(3, h // 6):].any(0).mean() > .8 and .4 < cv2.contourArea(max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)) / (w * h) < .68
        free = lambda n: not col[max(0, x - n):max(0, x - 1)].any() and not col[x + w + 1:x + w + n].any()
        if not free(5) and not tri:
            continue  # touches a neighbour: part of a syllable
        c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
        fill = cv2.contourArea(c) / (w * h)
        inner = m[h // 4:h - h // 4, w // 4:w - w // 4].mean()
        frame = np.mean([m[:max(3, h // 7)].max(0).mean(), m[-max(3, h // 7):].max(0).mean(), m[:, :max(3, w // 7)].max(1).mean(), m[:, -max(3, w // 7):].max(1).mean()])
        old = [c for c in chars if x - 2 <= c[1] <= x + w + 2]
        spelled = "".join(o[0] for o in old)
        if frame > .9 and fill > .82 and free(9):
            if re.fullmatch(r"[가-힣0-9A-Z]", spelled) and spelled not in "ㅁ0OVD" and old[0][3] > .8:
                continue
            new = "☑" if inner > .10 else "☐"
        elif .72 < fill < .86 and frame < .75 and free(12) and (spelled in ("", "O", "0", "o", "ㅇ", "이", "●", "•") or len(old) == 1 and old[0][3] < .6) and h >= 24:
            new = "●" if inner > .6 else "○"
            if inner > .10 and new == "○":
                continue  # something written inside: ①, Ⓡ, a stamp
        elif tri and (not spelled or spelled in "△▲A4스"):
            nxt = next((c for c in chars if c[1] > x + w), None)
            if not (nxt and nxt[0].isdigit()):
                continue
            new = "▲" if inner > .85 else "△"
        else:
            continue
        add.append((x, x + w, new))
    for x0, x1, new in add:
        chars = [c for c in chars if not x0 - 2 <= c[1] <= x1 + 2] + [(new, (x0 + x1) / 2, False if new in "△▲" else True, .9)]
        chars.sort(key=lambda c: c[1])
        i = next(i for i, c in enumerate(chars) if c[1] == (x0 + x1) / 2)
        if i and new not in "△▲":
            chars[i - 1] = (*chars[i - 1][:2], True, chars[i - 1][3])
    return chars


def left_out(chars, ink):
    """Runs of ink no recognised letter explains, as (x0, x1)."""
    col, runs, x = ink[4:60].sum(0) > 0, [], 0
    while x < len(col):
        if not col[x]:
            x += 1
            continue
        e = x
        while e < len(col) and col[e:e + 6].any():
            e += 1
        runs.append((x, e))
        x = e
    out = []
    for a, b in runs:
        body = ink[4:60, a:b]
        tall = body.any(1).sum()
        if b - a >= 22 and tall >= 26 and .08 < body.mean() < .7 and not any(a - 14 <= c[1] <= b + 14 for c in chars) and a > 2 and b < len(col) - 2:
            out.append((a, b))
    return out


def squared(chars, ink, other=""):
    """84.62m with a small raised 2 the engine skipped or put on the line."""
    out = []
    for i, c in enumerate(chars):
        if out and out[-1][0] == "㎡" and c[0] == "2" and c[1] - out[-1][1] < 40:
            continue
        if c[0] == "m" and i and chars[i - 1][0].isdigit() and not (i + 1 < len(chars) and re.match("[A-Za-z]", chars[i + 1][0])):
            end = next((x[1] - 14 for x in chars[i + 1:] if x[0] != "2"), ink.shape[1])
            x0 = int(c[1]) + 14
            part = ink[:, x0:max(x0, min(int(end), x0 + 40))].astype(np.uint8)
            n, _, st, _ = cv2.connectedComponentsWithStats(part, connectivity=8) if part.shape[1] > 6 else (0, 0, [], 0)
            small = [b for b in st[1:] if 5 <= b[2] <= 26 and 9 <= b[3] <= 30 and b[1] + b[3] < 40 and b[1] > 1]  # a small figure in the upper half
            if small and not re.search(re.escape(chars[i - 1][0]) + r"\s?m(?![²2a-z㎡])", other):
                c = ("㎡", *c[1:])
        out.append(c)
    return out


def tidy(t, other=""):
    if re.fullmatch(r"[-△₩]?\d{1,3}(?:,\d{3})+원?", flat := re.sub(r"\s", "", t)):
        return flat  # wide printer type: 1 1, 400
    t = re.sub(r"(?<![A-Za-z0-9가-힣])[Ww￦](?=\s?\d{1,3}(?:,\d{3})+)", "₩", t)
    t = re.sub(r"(?<=\d)\s?°C", "℃", t.replace("∆", "△"))
    t = re.sub(r"(?<=[A-Za-z0-9.])[–—−](?=[A-Za-z0-9])|^[–—−](?=[\d₩$])", "-", t)
    t = re.sub(r"3\.3\s?m(?=당)", "3.3㎡", t)
    t = re.sub(r"\bN0(?=[.:])", "No" if "No" in other else "NO", re.sub(r"\bP0S\b", "POS", re.sub(r"(?<=\d) ?m²", "㎡", t)))
    t = re.sub(r'["“”]([^"“”]{1,200})["“”]', r"“\1”", t.replace("㎡2", "㎡"))
    t = re.sub(r"(\d{4}[./-]\d\d[./-]\d\d|(?<![\d.])\d{1,2}[./-]\d\d)(?=(?:[01]\d|2[0-3]):[0-5]\d(?!\d))", r"\1 ", t)  # 12.0118:40
    t = re.sub(r"(?<=\d),(?=\d{1,2}[층호동번가실])", ", ", t)  # 235,7층
    for a, b in re.findall(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(?!\d)", t):  # 1. 20. printed with blanks, says the second engine
        if f"{a}. {b}." in other:
            t = t.replace(f"{a}.{b}.", f"{a}. {b}.")
    return t + "." if re.search(r"[다요음임함]$", t) and re.search(re.escape(t[-1]) + r"\s?\.$", other) else t  # the full stop at the edge of the box


def respell(words, text):
    """The words of a line as its tidied text spells them: tables and the search layer are built from words, not from the text."""
    new = text.split()
    if len(new) == len(words) or not words:
        return [[t, *w[1:]] for t, w in zip(new, words)]
    at = [(u + (v - u) * k / len(t), u + (v - u) * (k + 1) / len(t)) for t, u, v in words for k in range(len(t))]  # where each letter stands
    n, out, i = sum(map(len, new)), [], 0
    for t in new:
        a, z = at[min(len(at) - 1, i * len(at) // n)], at[min(len(at) - 1, (i + len(t) - 1) * len(at) // n)]
        out.append([t, round(a[0], 4), round(z[1], 4)])
        i += len(t)
    return out


def unruled(g, em):
    """The page without table rules, for the second engine and for measuring blanks."""
    if np.median(g) < 110:
        g = 255 - g
    dark = (cv2.blur(cv2.dilate(g, np.ones((15, 15), np.uint8)), (31, 31)).astype(int) - g > 40).astype(np.uint8)
    m = np.zeros_like(dark)
    for k in ((1, int(3.5 * em)), (int(2.4 * em), 1)):
        m |= cv2.morphologyEx(cv2.dilate(dark, np.ones((3, 1) if k[0] == 1 else (1, 3), np.uint8)), cv2.MORPH_OPEN, np.ones(k, np.uint8))
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    return np.where(m > 0, cv2.dilate(g, np.ones((13, 13), np.uint8)), g)


def cropped(g, quad):
    """{index: wider area} for boxes with a letter-sized piece of ink right beside them that no box covers."""
    known = np.zeros_like(g)
    for q in quad:
        cv2.fillPoly(known, [np.int32(q)], 1)
    ink = ((cv2.blur(cv2.dilate(g, np.ones((15, 15), np.uint8)), (31, 31)).astype(int) - g) > 60) & (known == 0)
    out, (H, W) = {}, g.shape
    for i, q in enumerate(quad):
        (x0, y0), (x1, y1) = q.min(0), q.max(0)
        h = side(q)[1]
        if x1 - x0 < h * .8 or y1 - y0 > 1.6 * h or h < 8:
            continue
        a, b = int(y0 + .25 * h), int(y1 - .25 * h)
        look = lambda s, e: ink[a:b, max(0, int(s)):max(0, int(e))]
        left, right = look(x0 - .55 * h, x0), look(x1, x1 + .55 * h)
        near_l, near_r = look(x0 - .2 * h, x0), look(x1, x1 + .2 * h)
        l, r = (n.any() and s.any(1).sum() > .3 * h and s.any(0).sum() > .2 * h for s, n in ((left, near_l), (right, near_r)))
        if l or r:
            out[i] = tuple(int(v) for v in (max(0, x0 - (1.2 if l else .1) * h), max(0, y0 - .2 * h), min(W, x1 + (1.2 if r else .1) * h), min(H, y1 + .2 * h)))
    return out


_FINE = None


def lines_of(eng, im, tess, em=99, nums=None):
    long_ = max(im.shape[:2])
    if em * 1600 / long_ < 14 and long_ > 1700:  # small print on a large sheet: search at full size
        global _FINE
        _FINE = _FINE or engine(1, 3200)
        eng = _FINE
    r = run(eng, im)
    if not r.txts:
        return []
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    per = r.word_results if r.word_results and len(r.word_results) == len(r.txts) else [None] * len(r.txts)
    per = list(per)
    quad = np.float32(r.boxes)
    gray = unruled(gray, max(12, float(np.median([min(side(q)) for q in quad]))))
    txts, scores = list(r.txts), list(r.scores)
    for i, (x0, y0, x1, y1) in cropped(gray, quad).items():  # the box lost a letter at its edge: 5,50|0, △|9.1%
        again = run(eng, im[y0:y1, x0:x1])
        best = max(zip(again.boxes, again.txts, again.scores, again.word_results), key=lambda a: len(a[1]), default=None) if again.txts and len(again.word_results or ()) == len(again.txts) else None
        if best and len(re.sub(r"\s", "", best[1])) >= len(re.sub(r"\s", "", txts[i])) and difflib.SequenceMatcher(None, best[1], txts[i]).ratio() > .5:
            off = np.float32([x0, y0])
            wide = np.float32(best[0]) + off
            wide[[0, 3], 0], wide[[1, 2], 0] = np.minimum(wide[[0, 3], 0], x0 + 4), np.maximum(wide[[1, 2], 0], x1 - 4)
            quad[i], txts[i], scores[i] = wide, best[1], best[2]
            per[i] = [(c, p, (np.float32(q) + off).tolist()) for c, p, q in best[3]]
    cuts = [cut(gray, q, .2 if side(q)[0] < 1.6 * side(q)[1] else 0) for q in quad]
    inks = [ink_of(c) for c, _ in cuts]
    seconds = second_opinion([c for c, _ in inks], txts, tess) if tess else [None] * len(quad)
    out = []
    for box, txt, score, cw, (crop, M), (_, ink), other in zip(quad, txts, scores, per, cuts, inks, seconds):
        w, h = side(box)
        s = 64 / crop.shape[0]
        missing, plain = [], [c for c in txt if not c.isspace()]
        if cw and len(cw) == len(plain) and h <= 1.5 * w:
            gaps, k = [False] * len(plain), -1
            for c in txt:
                if c.isspace():
                    gaps[max(k, 0)] = True
                else:
                    k += 1
            xs = [float(cv2.perspectiveTransform(np.float32([q]), M)[0][:, 0].mean()) * s for _, _, q in cw]
            chars = respace([(c, x, g, float(p)) for (c, p, _), x, g in zip(cw, xs, gaps)], ink, other or "")
            chars = squared(symbols(chars, ink), ink, other or "")
            missing = left_out(chars, ink)
            chars = sorted(chars + [("[?]", (a + b) / 2, True, 0.0) for a, b in missing], key=lambda c: c[1])
        else:  # a vertical strip or no letter positions: keep the engine's text as it is
            n = max(1, len(txt))
            chars = [(c, (i + .5) * ink.shape[1] / n, txt[i + 1:i + 2] == " ", float(score)) for i, c in enumerate(txt) if c != " "]
        for i in range(len(chars) - 2):  # one narrow sign, not three letters
            if [c[0] for c in chars[i:i + 3]] == ["(", "주", ")"] and chars[i + 2][1] - chars[i][1] < 45:
                chars[i:i + 3] = [("㈜", chars[i + 1][1], chars[i + 2][2], min(c[3] for c in chars[i:i + 3]))]
                break
        apart, said, steady = [], [], None
        colour = cut(im, box, .2 if w < 1.6 * h else 0)[0] if nums else None
        for i, c in enumerate(chars) if nums else ():  # 甲 and 乙: the Korean engine has no Chinese characters, the third one has
            if c[0] == "[?]" or c[0] == "Z" and not any(re.match("[A-Za-z0-9]", x[0]) for x in chars[max(0, i - 1):i] + chars[i + 1:i + 2]):
                k = colour.shape[1] / ink.shape[1]
                part = colour[:, max(0, int((c[1] - 38) * k)):int((c[1] + 38) * k)]
                r2 = run(nums, part, det=False) if part.shape[1] > 8 else None
                m = re.search("[甲乙丙丁]", (r2.txts or ("",))[0]) if r2 else None
                if m:
                    missing = missing[1:] if c[0] == "[?]" else missing
                    chars[i] = (m[0], *c[1:3], max(c[3], .9))
        if nums and runs(chars):
            chars, apart, said = third(nums, colour, chars, ink.shape[1])
            line = "".join(c[0] for c in chars)
            if not apart and digits(re.sub(r"[①-⑳]", "", line)) != digits(other or ""):  # two against one: does the first engine say it again on a smaller, shifted picture?
                p = cv2.copyMakeBorder(colour, int(h * .12), int(h * .08), int(h * .3), int(h * .3), cv2.BORDER_REPLICATE)
                r2 = run(eng, cv2.resize(p, None, fx=.8, fy=.8, interpolation=cv2.INTER_AREA), det=False)
                steady = digits((r2.txts or ("",))[0]) == digits(re.sub(r"\[\?\]", "", line)) and len(digits(other or "")) <= len(digits(line))
        if missing and nums:  # foreign print: what the third engine makes of the whole line (駅, 円, café)
            r2 = run(nums, colour, det=False)
            said.append((r2.txts or ("",))[0])
        words, cur = [], []
        for i, c in enumerate(chars):
            cur.append(c)
            if c[2] or i == len(chars) - 1:
                a = i - len(cur)
                lo = max((chars[a][1] + cur[0][1]) / 2 if a >= 0 else 0, cur[0][1] - 34)
                hi = min((c[1] + chars[i + 1][1]) / 2 if i + 1 < len(chars) else ink.shape[1], c[1] + 34)
                words.append(["".join(x[0] for x in cur), round(max(0, lo) / ink.shape[1], 4), round(min(1, hi / ink.shape[1]), 4)])
                cur = []
        if words and words[0][0] == "[?]" and (m := re.match(r"[(〔]?([1-9])[)〕]?\s", other or "")):
            words[0][0] = chr(0x245F + int(m[1]))  # a ringed number one engine skipped and the other read as (3; stays marked
        text = tidy(" ".join(w[0] for w in words), other or "")
        words = respell(words, text)
        weak = sorted({c[0] for c in chars if c[3] < .55 and c[0].isalnum() and c[0] in text})
        out.append({"box": [[round(float(x), 1), round(float(y), 1)] for x, y in box], "text": text, "words": words, "score": round(float(score), 3), "second": other, "weak": weak, "missing": len(missing),
                    "third": "  ".join(filter(None, said)), "apart": apart, "steady": steady, "faint": [[c[0], round(c[3], 2)] for c in chars if "가" <= c[0] <= "힣" and c[3] < .88]})
    return out


def canon(t):
    """A number or code without what the readers write differently for the same print."""
    t = unicodedata.normalize("NFKC", re.sub(r"[\s\"'“”‘’`´]", "", t))
    t = re.sub(r"[–—−‐]", "-", t).translate(str.maketrans("，。：（）∆▲Δ×✕＊∗ΦφØø⌀", ",.:()△△△xx**ΦΦΦΦΦ")).casefold()
    t = re.sub(r"[^0-9a-zà-ÿ.,:/%()\-+*#@&=△$_~φ°]", "", t)
    return t.strip(".,:;()[]~_=")


def runs(chars):
    """Stretches of a line without Hangul that hold a number or a code: [(first, last)]."""
    out, cur = [], []
    for i, c in enumerate(chars + [("가", 0, 0, 0)]):
        if c[0] == "[?]" or "가" <= c[0] <= "힣" or "①" <= c[0] <= "⑳":
            t = "".join(chars[k][0] for k in cur)
            if re.search(r"\d|[A-Za-z]{2}", t):
                while not chars[cur[0]][0].strip("()[],.:;\"'“”·/~"):
                    cur.pop(0)
                while not chars[cur[-1]][0].strip("()[],.:;\"'“”·/~"):
                    cur.pop()
                out.append((cur[0], cur[-1]))
            cur = []
        else:
            cur.append(i)
    return out


GROUPED = re.compile(r"[-△]?[₩$]?\d{1,3}(?:,\d{3})+(?:\.\d+)?")


def third(eng, crop, chars, width):
    """Read the numbers and codes of one line again with the third engine. -> (chars, [(mine, other)] that differ, all readings)"""
    apart, said = [], []
    k = crop.shape[1] / width
    for a, b in runs(chars):
        lo = max(0, chars[a][1] - 40, (chars[a - 1][1] + chars[a][1]) / 2 + 3 if a else 0)
        hi = min(width, chars[b][1] + 40, (chars[b][1] + chars[b + 1][1]) / 2 - 3 if b + 1 < len(chars) else width)
        part = crop[:, int(lo * k):max(int(lo * k) + 8, int(hi * k))]
        r = run(eng, cv2.copyMakeBorder(part, 2, 2, 6, 6, cv2.BORDER_REPLICATE), det=False)
        t = (r.txts or ("",))[0].strip()
        said.append(t)
        if a == b and re.fullmatch("[①-⑳]", t) and unicodedata.normalize("NFKC", t) == chars[a][0]:  # 2 읽은 자리에 ②
            chars = chars[:a] + [(t, *chars[a][1:2], True, chars[a][3])] + chars[a + 1:]
            continue
        mine = "".join(c[0] for c in chars[a:b + 1])
        if canon(mine) == canon(t):
            continue
        if digits(mine) == digits(t) and re.fullmatch(r"[-△]?[\d.,]+", mine) and GROUPED.fullmatch(c := canon(t)) and "." not in c and (mine[0] in "-△") == (c[0] in "-△") and c[0] not in "₩$":  # 27.500 or 27500, printed 27,500
            sep, out = [i for i, x in enumerate(c) if x == ","], []
            old = [x for x in chars[a:b + 1] if x[0].isdigit() or x[0] in "-△"]
            n = 0
            for i, x in enumerate(c):
                out.append((",", old[n - 1][1] + 8, False, .9) if i in sep else old[n])
                n += i not in sep
            chars = chars[:a] + out[:-1] + [(*out[-1][:2], chars[b][2], out[-1][3])] + chars[b + 1:]
            return third(eng, crop, chars, width)
        apart.append((mine, t))
    return chars, apart, said


def overlooked(im, L):
    """Places that look like a line of text but were not read: [(x0, y0, x1, y1)]."""
    if not L:
        return []
    em = float(np.median([min(side(np.float32(l["box"]))) for l in L]))
    s = 16 / max(em, 4)
    g = cv2.cvtColor(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    if np.median(g) < 110:
        g = 255 - g
    ink = ((cv2.blur(cv2.dilate(g, np.ones((15, 15), np.uint8)), (15, 15)).astype(int) - g) > 60).astype(np.uint8)
    for k in ((1, 60), (45, 1)):  # rules and frames are not text
        ink[cv2.dilate(cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones(k, np.uint8)), np.ones((3, 3), np.uint8)) > 0] = 0
    known = np.zeros_like(ink)
    for l in L:
        cv2.fillPoly(known, [np.int32(np.float32(l["box"]) * s)], 1)
    ink[cv2.dilate(known, np.ones((5, 5), np.uint8)) > 0] = 0
    n, _, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((1, 13), np.uint8)))
    out = []
    for x, y, w, h, a in st[1:]:
        fill = ink[y:y + h, x:x + w]
        parts = cv2.connectedComponents(fill)[0] - 1
        if w >= 22 and 8 <= h <= 34 and w > 1.6 * h and .12 < fill.mean() < .6 and parts >= 3 and x > 3 and y > 3 and x + w < g.shape[1] - 3 and y + h < g.shape[0] - 3:
            out.append([round(float(v / s), 1) for v in (x - 3, y - 3, x + w + 3, y + h + 3)])
    return out[:40]


# ── reading order and paragraphs ─────────────────────────────────────────────────────────────────────────
def box(l):
    q = l["box"]
    return min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)


def rows_of(L):
    rows = []
    for l in sorted(L, key=lambda l: box(l)[1] + box(l)[3]):
        b = box(l)
        best = None
        for r in rows[-4:]:
            n = box(min(r, key=lambda o: min(abs(box(o)[0] - b[2]), abs(box(o)[2] - b[0]))))  # neighbour in the row: follows a slight slant
            over = min(b[3], n[3]) - max(b[1], n[1])
            if over > .5 * min(b[3] - b[1], n[3] - n[1]) and all(min(b[2], box(o)[2]) - max(b[0], box(o)[0]) < .4 * min(b[2] - b[0], box(o)[2] - box(o)[0]) for o in r):
                best = r
        if best is None:
            rows.append([l])
        else:
            best.append(l)
    for r in rows:
        r.sort(key=lambda l: box(l)[0])
    return rows


def blocks(L, depth=0):
    """Split newspaper-style columns; a table or a receipt stays one block. Returns lists of lines in reading order."""
    if len(L) < 8 or depth > 4:
        return [L] if L else []
    B = [box(l) for l in L]
    x0, x1 = min(b[0] for b in B), max(b[2] for b in B)
    em = float(np.median([b[3] - b[1] for b in B]))
    cover = np.zeros(int(x1 - x0) + 2)
    for b in B:
        cover[int(b[0] - x0 + .15 * em):max(int(b[0] - x0) + 1, int(b[2] - x0 - .15 * em))] += 1
    best = None
    low = cover <= max(1, .12 * len(L))
    i = 0
    while i < len(low):
        if not low[i]:
            i += 1
            continue
        j = i
        while j < len(low) and low[j]:
            j += 1
        if j - i >= .5 * em and i > 3 * em and len(low) - j > 3 * em:
            m = x0 + (i + j) / 2
            left, right = [l for l in L if box(l)[2] <= m + .4 * em], [l for l in L if box(l)[0] >= m - .4 * em]
            ok = True
            for S in (left, right):  # running text fills its column; table cells do not
                if len(S) < 4:
                    ok = False
                    break
                a, b = min(box(l)[0] for l in S), max(box(l)[2] for l in S)
                full = np.mean([(box(l)[2] - box(l)[0]) > .8 * (b - a) or (len(l["text"]) > 14) for l in S])
                ok &= full > .55 and np.median([len(l["text"]) for l in S]) >= 9
            if ok and (best is None or j - i > best[0]):
                best = (j - i, m, left, right)
        i = j
    if not best:
        return [L]
    _, m, left, right = best
    ids = {id(l) for l in left} | {id(l) for l in right}
    across = sorted((l for l in L if id(l) not in ids), key=lambda l: box(l)[1])
    out, top = [], -1e9
    for a in across + [None]:
        end = box(a)[1] + .3 * em if a else 1e9
        for S in (left, right):
            out += blocks([l for l in S if top <= box(l)[1] < end], depth + 1)
        if a:
            if out and out[-1] and out[-1][-1] is not None and all(o in across for o in out[-1]):
                out[-1].append(a)
            else:
                out.append([a])
            top = box(a)[1] + .3 * em
    return out


ENDS = re.compile(r"(?:[은는이가을를의에로와과도만며고서나면니다요지게한할된될인일들적및등간후전중때것수]|에서|까지|부터|으로|하여|[.,)”’\"'!?:;%\d])$")


def glue(a, b, vocab):
    """Line end inside a word or between two words? Korean lines break anywhere, so look for the joined form in the document first."""
    t, h = a.split(" ")[-1], b.split(" ")[0]
    if a.endswith("-") or re.search(r"[A-Za-z]$", a) and re.match(r"[A-Za-z]", b):
        return a + ("" if a.endswith("-") and h[:1].isdigit() else " ") + b
    if re.search(r"\d$", a) and re.match(r"(?:천|백|십|만|억|원|명|건|개|일|월|년|회|분|시|초|장|부|호|조|항|쪽|차|인|대|세|층|점|곳|주|배|㎡|%|[,.]?\d)", b):
        return a + b
    core = re.sub(r"[^가-힣]", "", h)
    if len(t) >= 1 and len(core) >= 1 and any(v.startswith(t + core[:2]) for v in vocab if len(v) > len(t)):
        return a + b
    if re.search(r"[(“‘\[]$", a) or re.match(r"[,.)”’%]", b):
        return a + b
    if len(core) == 1 and "가" <= t[-1:] <= "힣" or re.match(r"(?:다|요|니다|습니다|였다|했다|었다|는다|하다|한다|된다|이다|에서|에게|으로|부터|까지|에는|하는|하여|되는)(?:[.,\s]|$)", b):
        return a + b
    return a + (" " if ENDS.search(t) or len(t) > 3 or not re.search(r"[가-힣]$", t) else "") + b


def compose(L, vocab, tables=None, span=None):
    """Lines -> text in reading order: paragraphs joined, tables as | rows |, other cells of one row three spaces apart."""
    if not L:
        return ""
    foot = footnotes(L) if span is None else {}
    if foot:
        notes = []
        for l in L:
            if l["id"] in foot:
                n, t = foot[l["id"]]
                notes = notes + [f"[^{n}]: {t}"] if n else [*notes[:-1], notes[-1] + " " + t]
        body = compose([l for l in L if l["id"] not in foot], vocab, tables)
        for n in {n for n, _ in foot.values() if n}:  # the small raised figure stands right behind a word or a full stop
            body = re.sub(rf"(?<=[.가-힣)”」])(?:{n}|{'⁰¹²³⁴⁵⁶⁷⁸⁹'[int(n)] if len(n) == 1 else n})\)?(?=\s|$)", f"[^{n}]", body, count=1, flags=re.M)
        return body + "\n\n" + "\n".join(notes)
    span = span or (min(box(l)[0] for l in L), max(box(l)[2] for l in L))  # where the page's text begins and ends
    if tables:
        t, ids = tables[0], set(tables[0]["ids"])
        mid = lambda l: (box(l)[1] + box(l)[3]) / 2
        above, below = [l for l in L if l["id"] not in ids and mid(l) < t["top"]], [l for l in L if l["id"] not in ids and mid(l) >= t["top"]]
        return "\n\n".join(filter(None, (compose(above, vocab, None, span), t["text"], compose(below, vocab, tables[1:], span))))
    parts = []
    em = float(np.median([box(l)[3] - box(l)[1] for l in L]))
    B = blocks(L)
    for block in B:
        rows = rows_of(block)
        ends, starts = [box(r[-1])[2] for r in rows], [box(r[0])[0] for r in rows]
        right = np.percentile(ends, 90)
        if len(B) == 1:
            right = max(right, span[1] - .15 * (span[1] - span[0]))  # a short line is not a full line just because its neighbours are short
        pitch = np.diff([np.mean([box(l)[1] + box(l)[3] for l in r]) / 2 for r in rows])
        usual = float(np.median(pitch)) if len(pitch) else em * 2
        para, last = "", None
        for i, r in enumerate(rows):
            t = "   ".join(l["text"] for l in r)
            joined = (last is not None and len(r) == 1 and len(rows[i - 1]) == 1 and len(last) > 14 and ends[i - 1] > right - 2.2 * em
                      and pitch[i - 1] < 1.35 * usual and not re.match(MARK, t) and not (re.search(r"[.!?”\"]$", last) and (starts[i] - min(starts) > .7 * em or t[0] in "“\"'"))
                      and starts[i] - starts[i - 1] < .7 * em * (1 if not re.match(MARK, last) else 4))
            if joined:
                para = glue(para, t, vocab)
            else:
                if para:
                    parts.append(para)
                if last is not None and pitch[i - 1] > 1.6 * usual:
                    parts.append("")
                para = t
            last = t
        parts += [para, ""]
    text = "\n".join(parts).strip()
    # ① ② 3 을이 -> ③: a bare number that continues the circled numbers above it
    out, want = [], None
    for l in text.split("\n"):
        m = re.match(r"(.*?)([①-⑳])", l) if not want else None
        if want and re.match(rf"(?:{ord(want) - 0x245F}|[©ⓒ@®])\s?(?=[가-힣(])", l):
            l = re.sub(rf"^(?:{ord(want) - 0x245F}|[©ⓒ@®])\s?", want + " ", l)
        for c in re.findall(r"[①-⑲]", l):
            want = chr(ord(c) + 1)
        if re.match(r"제\s?\d+\s?조", l) and not re.search(r"[①-⑲]", l):
            want = None
        out.append(re.sub(r"([①-⑳])(?=[가-힣])", r"\1 ", l))
    return re.sub(r'["“”]([^"“”\n]{1,200})["“”]', r"“\1”", "\n".join(out))


# ── doubt ────────────────────────────────────────────────────────────────────────────────────────────────
def footnotes(L):
    """Small print at the foot of the page that starts with a number: ({line id: (number, text without it)})."""
    if len(L) < 6:
        return {}
    size = lambda l: min(side(np.float32(l["box"])))
    usual = float(np.median([size(l) for l in L]))
    out, last, rows = {}, None, sorted(L, key=lambda l: box(l)[1])
    for i, l in enumerate(rows):
        if size(l) > (.87 if last is None else 1.02) * usual or i < .4 * len(rows):
            last = None
            continue
        m = re.match(r"(?:주\s?)?([¹²³⁴⁵⁶⁷⁸⁹]|\d{1,2}(?=[)\s]))\)?\s*(\S.*)", l["text"])
        if m and (last is not None or box(l)[1] - box(rows[i - 1])[3] > .8 * usual):
            last = unicodedata.normalize("NFKC", m[1])
            out[l["id"]] = (last, m[2])
        elif last is not None and not re.fullmatch(r"[-–—\s\d/]+", l["text"]):
            out[l["id"]] = (None, l["text"])  # the note runs on
        else:
            last = None
    return out


def centred(p):
    """Lines printed in the middle of the page: titles, dates, the sender's name."""
    L = [l for l in p["lines"] if l["text"]]
    if len(L) < 6:
        return []
    a, b = min(box(l)[0] for l in L), max(box(l)[2] for l in L)
    return [l["text"] for l in L if box(l)[2] - box(l)[0] < .5 * (b - a) and box(l)[0] > a + .12 * (b - a) and abs((box(l)[0] + box(l)[2]) / 2 - (a + b) / 2) < .035 * (b - a)
            and not any(o is not l and abs(box(o)[1] - box(l)[1]) < .5 * (box(l)[3] - box(l)[1]) for o in L)]


def fills(p):
    """Does the text run down to the foot of the page? When it stops well before, the next page began on purpose."""
    foot = footnotes(p["lines"])
    L = [box(l) for l in p["lines"] if l["id"] not in foot and not re.fullmatch(r"[-–—\s]*\d{1,4}(\s*/\s*\d{1,4})?[-–—\s]*", l["text"])]
    return bool(L) and max(b[3] for b in L) > .72 * p["h"]


def digits(t):
    return re.sub(r"\D", "", t)


def impossible(t):
    """A date or time that does not exist."""
    for m in re.finditer(r"(?<!\d)(?:19|20)\d\d\s?[-./년]\s?(\d{1,2})\s?[-./월]\s?(\d{1,2})(?!\d)", t):
        if not (1 <= int(m[1]) <= 12 and 1 <= int(m[2]) <= 31):
            return m[0]
    m = re.search(r"(?<![\d:])(\d{2}):(\d{2})(?::(\d{2}))?(?![\d:])", t)
    return m[0] if m and (int(m[1]) > 24 or int(m[2]) > 59 or int(m[3] or 0) > 59) and re.search(r"\d{4}\s?[-./]|시|일시", t) else None


def doubt(l):
    """Why this line deserves a second look, or None. Numbers and codes first; then letters the engine itself was unsure of."""
    a, b = l["text"], l.get("second")
    if l["missing"]:
        return "읽지 못한 글자가 있음" if a == "[?]" else "번지거나 가려진 글자"
    if re.search(r"\*{2,}|[xX●•]{3,}", a + " " + (b or "") + " " + l.get("third", "")):
        return "가린 번호(****)는 잘 틀리므로 확인"
    if l.get("apart"):
        return "숫자·코드를 다르게 읽음"
    if (d := impossible(a)):
        return f"없는 날짜나 시각 ({d})"
    if re.search(r"(?<![\d.,:/A-Za-z-])0\d{1,2}(?![\d.,:/-])", a) and re.search(r"[가-힣A-Za-z]", a):
        return "0으로 시작하는 수(Ø나 O일 수 있음)"
    if re.search(r"(?<![\d.])\d{1,3}\.\d{3}(?![\d.])", a):
        return "쉼표인지 소수점인지"
    if b is not None and re.search(r"\d", a + b) and not l.get("steady"):
        rings = re.findall(r"[①-⑳]", a)  # Tesseract writes ① as (1), 1) or @
        if digits(re.sub(r"[①-⑳]", "", a)) != digits(re.sub(r"[(〔]?\d{1,2}[)〕]", "", b, count=len(rings)) if rings else b):
            return "숫자를 다르게 읽음"
    if len(a) <= 2 and b is not None and not re.search(r"\d", a) and re.sub(r"\W", "", a) != re.sub(r"\W", "", b) and l["score"] < .99:
        return "한두 글자만 있는 자리"
    if l["score"] < .75 or l["weak"]:
        return "흐리거나 낯선 글자" + (f" ({' '.join(l['weak'][:6])})" if l["weak"] else "")
    faint = [c for c, p in l.get("faint", ()) if p < (.88 if len(a) <= 14 else .8)]  # names and labels stand alone: look a little sooner
    if b is not None and re.search(r"\d\s?m(?![a-z0-9²])", a) and not re.search(r"\d\s?m(?!m)", b):
        return "단위 m·㎡"
    if faint:
        return "덜 또렷한 글자 (" + " ".join(faint[:5]) + ")"
    if b is not None:
        code = lambda t: re.sub(r"[^A-Z0-9@/]", "", t.upper())
        if "third" not in l and re.search(r"[A-Za-z]{2}|\d[A-Za-z]|[A-Za-z]\d|@", a) and code(a) != code(b):
            return "영문·코드를 다르게 읽음"
        ka, kb = re.sub(r"[^가-힣]", "", a), re.sub(r"[^가-힣]", "", b)
        if len(kb) > len(ka) and l["score"] < .975:
            return "빠진 글자가 있을 수 있음"
        if ka and ka != kb and l["score"] < .96 and len(kb) >= .7 * len(ka):
            bad = [ka[i1:i2] or "빠짐" for op, i1, i2, *_ in difflib.SequenceMatcher(None, ka, kb, False).get_opcodes() if op != "equal"]
            if bad:
                return "글자를 다르게 읽음 (" + " ".join(bad[:5]) + ")"
    return None


def agreed(l):
    """All separate readings of the line say the same (spaces and punctuation aside)."""
    bare = lambda t: re.sub(r"[^0-9a-z가-힣]", "", unicodedata.normalize("NFKC", re.sub(r"[①-⑳]", "", t or "")).casefold())
    return l.get("second") is not None and bare(l["text"]) == bare(re.sub(r"[(〔]\d{1,2}[)〕]", "", l["second"], count=len(re.findall(r"[①-⑳]", l["text"])))) and not l.get("apart")


# ── one page ─────────────────────────────────────────────────────────────────────────────────────────────
_E = _T = _N = None


def init(threads):
    global _E, _T, _N
    _E, _T, _N = engine(threads), tesseract(), numbers_engine(threads)


def pdf_info(path):
    out = subprocess.run(["pdfinfo", "-f", "1", "-l", "99999", str(path)], capture_output=True, text=True)
    if out.returncode:
        raise ValueError(f"{path}: {(out.stderr.strip().splitlines() or ['PDF를 열 수 없음'])[-1]}")
    size = {int(n): (float(w), float(h)) for n, w, h in re.findall(r"Page\s+(\d+) size:\s+([\d.]+) x ([\d.]+)", out.stdout)}
    rot = {int(n): int(r) for n, r in re.findall(r"Page\s+(\d+) rot:\s+(\d+)", out.stdout)}
    return {n: (s if rot.get(n, 0) % 180 == 0 else s[::-1]) for n, s in size.items()}


def page(job):
    """One page -> json on disk. Runs in a worker."""
    src, n, no, size, out = job
    d = {"no": no, "source": src, "page": n, "stamp": os.stat(src).st_mtime_ns}
    try:
        if n:
            w, h = size
            text = subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), "-layout", src, "-"], capture_output=True, text=True).stdout.strip("\f\n")
            if len(re.sub(r"\s", "", text)) > 20:
                pics = subprocess.run(["pdfimages", "-list", "-f", str(n), "-l", str(n), src], capture_output=True, text=True).stdout.splitlines()[2:]
                area = max([int(p[3]) / float(p[12]) * int(p[4]) / float(p[13]) * 5184 for p in map(str.split, pics) if len(p) > 13 and float(p[12]) and float(p[13])] or [0])
                if area < .8 * w * h:  # real text, not an old OCR layer over a scan
                    d.update(layer=True, text=re.sub(r"\n{3,}", "\n\n", text), lines=[], w=w, h=h, note="PDF에 들어 있는 글을 그대로 씀")
                    return _done(d, out)
                d["old_layer"] = True
            px = int(np.clip(max(w, h) / 72 * 240, 1800, 5000))
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-scale-to", str(px), src, f"{t}/p"], check=True, capture_output=True)
                im = cv2.imread(glob.glob(f"{t}/p*")[0])
        else:
            im = load(src)
        d["raw"] = [im.shape[1], im.shape[0]]
        flat, M, d["bend"], d["note"], em = flatten(_E, im)
        cv2.imwrite(f"{out}/../쪽그림/{no:03d}.jpg", flat, [cv2.IMWRITE_JPEG_QUALITY, 88])
        d.update(w=flat.shape[1], h=flat.shape[0], M=np.asarray(M, float).tolist(), lines=lines_of(_E, flat, _T, em, _N))
        gone = overlooked(flat, d["lines"])
        d["lines"] += [{"box": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "text": "[?]", "words": [["[?]", 0, 1]], "score": 0, "second": None, "weak": [], "missing": 1} for x0, y0, x1, y1 in gone]
        L = d["lines"] = [l for b in blocks(d["lines"]) for r in rows_of(b) for l in r]
        for i, l in enumerate(L, 1):
            l["id"] = f"{no}-{i}"
            l["why"] = doubt(l)
            if re.fullmatch(r"-?\d{1,3}(,\d{3})*,\d{1,2}", l["text"]) and re.fullmatch(r"-?\d{1,3}(,\d{3})+", l["second"] or ""):  # 5,50 is no number
                l["first"], l["text"], l["words"], l["second"] = l["text"], l["second"], [[l["second"], 0, 1]], l["text"]
    except Exception as e:  # one broken page must not stop the other 99
        d.update(error=f"{type(e).__name__}: {e}"[:300], lines=[])
    return _done(d, out)


def _done(d, out):
    tmp = f"{out}/pages/.{d['no']:03d}"
    Path(tmp).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f"{out}/pages/{d['no']:03d}.json")
    return d["no"]


def capacity():
    """Worker processes: one per processor this container may use, about 0.6 GB each."""
    n = len(os.sched_getaffinity(0))
    try:
        q, p = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        n = min(n, max(1, int(int(q) / int(p)))) if q != "max" else n
    except (OSError, ValueError):
        pass
    try:
        free = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1e6
        lim, use = (Path(f"/sys/fs/cgroup/memory.{x}").read_text().strip() for x in ("max", "current"))
        free = min(free, (int(lim) - int(use)) / 1e9) if lim != "max" else free
    except (OSError, ValueError, TypeError):
        free = 4
    return max(1, min(8, n, int(free / .6)))


def numbers(spec):
    out = []
    for p in (spec or "").split(","):
        if p.strip():
            a, _, b = p.partition("-")
            out += range(int(a), int(b or a) + 1)
    return out


