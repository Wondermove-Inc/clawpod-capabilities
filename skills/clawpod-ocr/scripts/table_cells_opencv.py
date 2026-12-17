"""Optional helper for CLEAN, fully ruled scans: OpenCV finds the grid, Tesseract reads each cell.
It fails on tables without vertical rules, strong keystone, and merged headers -- there, read the photo
yourself (references/table-to-word.md). Output is a starting draft for table_to_docx.py: check every cell
against the photo, set headerRows, add rowspan by hand, add checks.

setup (per session): python3 -c "import cv2, numpy" || pip install -q opencv-python-headless numpy   # Apache-2.0 / BSD
usage: python3 table_cells_opencv.py scan.png draft.json"""
import cv2, json, subprocess, sys, tempfile, numpy as np
img = cv2.imread(sys.argv[1]); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
bw = cv2.adaptiveThreshold(~g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 25, -8)
def lines(b):
    h = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (b.shape[1] // 25, 1)))
    v = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, b.shape[0] // 30)))
    return cv2.dilate(h | v, np.ones((3, 3), np.uint8))
# 1) find table outline, perspective-correct it
cs, _ = cv2.findContours(lines(bw), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
quad = cv2.boxPoints(cv2.minAreaRect(max(cs, key=cv2.contourArea)))
s = quad.sum(1); d = np.diff(quad, axis=1).ravel()
src = np.float32([quad[s.argmin()], quad[d.argmin()], quad[s.argmax()], quad[d.argmax()]])
W = int(np.linalg.norm(src[1] - src[0])); H = int(np.linalg.norm(src[3] - src[0]))
M = cv2.getPerspectiveTransform(src, np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
warp = cv2.warpPerspective(g, M, (W, H)); cv2.imwrite(sys.argv[2] + '.warp.png', warp)
wb = cv2.adaptiveThreshold(~warp, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 25, -8)
# 2) cells = enclosed regions of the grid
cs, hier = cv2.findContours(~lines(wb), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
boxes = [cv2.boundingRect(c) for c in cs]
boxes = [b for b in boxes if b[2] > 25 and b[3] > 18 and b[2] < W * 0.9]
boxes.sort(key=lambda b: (b[1], b[0])); rows = []
for b in boxes:
    if rows and abs(rows[-1][0][1] - b[1]) < b[3] * 0.5: rows[-1].append(b)
    else: rows.append([b])
cols = []
for x in sorted(b[0] for b in boxes):
    if not cols or x - cols[-1] > 12: cols.append(x)
def ocr(x, y, w, h):
    crop = warp[y + 3:y + h - 3, x + 3:x + w - 3]
    if (cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1] > 0).mean() < 0.01 or crop.std() < 12: return ''  # blank cell
    crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    with tempfile.NamedTemporaryFile(suffix='.png') as f:
        cv2.imwrite(f.name, crop)
        t = subprocess.run(['tesseract', f.name, 'stdout', '-l', 'kor+eng', '--psm', '7'], capture_output=True, text=True).stdout
    return ' '.join(t.split())
grid = []
for r in rows:
    r.sort(key=lambda b: b[0]); out = []
    for x, y, w, h in r:
        span = sum(1 for c in cols if x - 5 <= c < x + w - 5) or 1
        out.append({'text': ocr(x, y, w, h), 'colspan': span})
    if any(c['text'] for c in out): grid.append(out)
json.dump({'headerRows': 1, 'rows': grid}, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
for r in grid: print(' | '.join(c['text'] + ('' if c['colspan'] == 1 else f" (span {c['colspan']})") for c in r))
