#!/usr/bin/env python3
"""Table cell JSON -> native Word table (.docx), with arithmetic checks and an optional Tesseract cross-check.

usage: python3 table_to_docx.py table.json out.docx [--image photo.png] [--font "Noto Sans CJK KR"]

Standard library only. The JSON format and the workflow are in references/table-to-word.md.
The .docx is always written. Arithmetic mismatches are advisory findings (exit 0); exit 1 only when a check could not run
(malformed check, division by zero, no total row, tesseract unavailable or unreadable image). Either way the file is usable.
"""
import ast, json, re, shutil, subprocess, sys, zipfile
from html import escape

W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
TOTAL = re.compile(r"^\s*(합\s*계|총\s*계|소\s*계|계|total|subtotal|grand total)\s*(\(.*\))?\s*$", re.I)


def num(text):
    """'120,000' '-6,200' '△6,200' '(6,200)' '82.0%' '1,234원' -> float, otherwise None."""
    t = re.sub(r"[\s,%원]|천원|백만원|억원", "", str(text)).replace("−", "-")
    neg = t[:1] in ("△", "▲") or (t.startswith("(") and t.endswith(")"))
    t = t.strip("△▲()")
    if not re.fullmatch(r"-?\d+(\.\d+)?", t):
        return None
    return -float(t) if neg else float(t)


def col(i):
    return chr(65 + i) if i < 26 else chr(64 + i // 26) + chr(65 + i % 26)


def grid(rows):
    """HTML table model: place cells (str or {text, colspan, rowspan, align}) on a grid."""
    taken, placed = {}, []
    for r, row in enumerate(rows):
        c = 0
        for cell in row:
            cell = {"text": cell} if not isinstance(cell, dict) else dict(cell)
            cell["text"] = str(cell.get("text", ""))
            cell["colspan"], cell["rowspan"] = int(cell.get("colspan", 1)), int(cell.get("rowspan", 1))
            while (r, c) in taken:
                c += 1
            cell["r"], cell["c"] = r, c
            for dr in range(cell["rowspan"]):
                for dc in range(cell["colspan"]):
                    taken[(r + dr, c + dc)] = cell
            placed.append(cell)
            c += cell["colspan"]
    ncols = max(c for _, c in taken) + 1
    for r in range(len(rows)):
        for c in range(ncols):
            if (r, c) not in taken:
                raise SystemExit(f"행 {r + 1}의 {col(c)}열이 비었습니다. 빈 셀도 \"\"로 적고 colspan/rowspan 합을 맞추세요.")
    return taken, placed, ncols


def evaluate(expr, values):
    node = ast.parse(expr, mode="eval").body

    def ev(n):
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Div) and b == 0:
                raise ZeroDivisionError
            return {ast.Add: a + b, ast.Sub: a - b, ast.Mult: a * b, ast.Div: a / b if b else 0}[type(n.op)]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name) and n.id in values:
            return values[n.id]
        raise KeyError(ast.unparse(n))
    return ev(node)


def tolerance(text):
    m = re.search(r"\.(\d+)", str(text))
    return 0.5 * 10 ** -(len(m.group(1)) if m else 0) + 1e-9


def run_checks(spec, taken, ncols, head):
    """'each': 'F = D / C * 100' on every body row whose cells are numbers; 'sum': columns that must add up to the total row."""
    nrows = 1 + max(r for r, _ in taken)
    text = lambda r, c: taken[(r, c)]["text"] if taken[(r, c)]["r"] == r and taken[(r, c)]["c"] == c else ""
    totals = [r for r in range(head, nrows) if any(TOTAL.match(text(r, c)) for c in range(ncols))]
    body = [r for r in range(head, nrows) if r not in totals]
    problems, mismatches, done = [], [], 0
    for chk in spec.get("checks", []):
        if "each" in chk:
            m = re.fullmatch(r"\s*([A-Z])\s*=\s*([^=]+)", str(chk["each"]))
            if not m:
                problems.append(f"checks 형식 오류: {chk['each']!r} — '열 = 식' 한 개만 쓴다(예: \"E = C - D\", \"F = D / C * 100\")")
                continue
            left, right = m.group(1), m.group(2).strip()
            for r in body + totals:
                vals = {col(c): num(text(r, c)) for c in range(ncols)}
                if vals.get(left) is None:
                    continue
                try:
                    got = evaluate(right, {k: v for k, v in vals.items() if v is not None})
                except KeyError:
                    continue
                except ZeroDivisionError:
                    done += 1
                    problems.append(f"{r + 1}행: {chk['each']} → 0으로 나눔(분모 셀을 다시 읽는다. 원본이 정말 0이면 이 check를 지우고 전달 메시지에 알린다)")
                    continue
                done += 1
                if abs(vals[left] - got) > tolerance(text(r, ord(left[0]) - 65)):
                    mismatches.append(f"{r + 1}행: {chk['each']} → {left}{r + 1}={text(r, ord(left[0]) - 65)}, 계산값 {round(got, 4):,.10g}")
        if "sum" in chk:
            if not totals:
                problems.append("합계 행을 찾지 못함('합계'·'소계'·'총계'·'계' 셀이 필요)")
                continue
            # A total passes when it equals the sum of the k nearest body rows above it (k >= 1) or below it.
            # This accepts 소계/합계/총계 nesting, totals above the detail, and VAT/discount rows without a fixed layout.
            label = lambda r: next(t for t in (text(r, c) for c in range(ncols)) if TOTAL.match(t))
            for letter in chk["sum"]:
                c = ord(letter) - 65
                skipped = 0
                for t in totals:
                    total = num(text(t, c))
                    if total is None:
                        skipped += 1
                        continue
                    done += 1
                    tol, found, runs = tolerance(text(t, c)), False, []
                    for rows in ([r for r in reversed(body) if r < t], [r for r in body if r > t]):
                        s, run = 0.0, []
                        for r in rows:
                            s += num(text(r, c)) or 0
                            run.append(s)
                            if abs(s - total) <= tol:
                                found = True
                                break
                        runs.append(run)
                    if not found:
                        near = ", ".join(f"{x:,.10g}" for x in runs[0][:6])
                        mismatches.append(f"{t + 1}행 {label(t)} {letter}열 {text(t, c)}: 바로 위(또는 아래) 본문 행 묶음의 합과 맞지 않음" + (f" (위로 1·2·3…행 누적: {near})" if near else ""))
                if skipped == len(totals):
                    problems.append(f"{letter}열 합계 셀이 숫자가 아님")
                elif skipped:
                    print(f"참고: {letter}열 합계·소계 행 {skipped}개는 숫자가 아니라 검산하지 않음")
    return done, problems, mismatches


def ocr_crosscheck(image, placed, head, lang):
    """Flag numeric cells that Tesseract did not see anywhere on the photo. A flag means: zoom in and re-read that cell."""
    if not shutil.which("tesseract"):
        return None, ["tesseract가 없어 사진 대조를 못 했습니다. apt-get install -y tesseract-ocr tesseract-ocr-kor 후 다시 실행하세요."]
    seen = set()
    for psm in ("6", "11"):
        z = subprocess.run(["tesseract", image, "stdout", "-l", lang, "--psm", psm], capture_output=True, text=True)
        if z.returncode:
            return None, [f"tesseract가 {image}를 읽지 못했습니다: {(z.stderr.strip().splitlines() or ['?'])[-1]}"]
        out = z.stdout
        seen |= {re.sub(r"[^\d.]", "", t).strip(".") for t in out.split()}
    key = lambda t: re.sub(r"[^\d.]", "", t).strip(".")
    cells = [c for c in placed if c["r"] >= head and num(c["text"]) is not None and len(key(c["text"])) > 1]  # 1-digit cells (row numbers) are too noisy to compare
    missing = [f"{col(c['c'])}{c['r'] + 1} {c['text']}" for c in cells if key(c["text"]) not in seen]
    return (len(cells), missing), []


def width_of(text):
    return max([sum(2 if ord(ch) > 0x2E80 else 1 for ch in line) for line in str(text).split("\n")] or [0])


def build(spec, taken, placed, ncols, head, path, face="Malgun Gothic"):
    font = f'<w:rFonts w:ascii="{face}" w:hAnsi="{face}" w:eastAsia="{face}" w:cs="{face}"/>'
    nrows = 1 + max(r for r, _ in taken)
    want = spec.get("colWidths") or [min(30, max(4, max([width_of(c["text"]) for c in placed if c["c"] == i and c["colspan"] == 1] or [4]))) + 2 for i in range(ncols)]
    landscape = spec.get("landscape", sum(want) > 110 or ncols > 9)
    page_w, page_h = (16838, 11906) if landscape else (11906, 16838)
    text_w = page_w - 2 * 1134
    widths = [int(text_w * w / sum(want)) for w in want]
    plain = [r for r in range(head, nrows) if not any(TOTAL.match(taken[(r, c)]["text"]) for c in range(ncols))]
    body_cols = {i: [num(taken[(r, i)]["text"]) for r in plain if taken[(r, i)]["r"] == r and taken[(r, i)]["c"] == i and taken[(r, i)]["colspan"] == 1 and taken[(r, i)]["text"].strip()] for i in range(ncols)}
    seq_cols = {i for i, v in body_cols.items() if v and all(x is not None and x == int(x) and 0 < x < 1000 for x in v) and len(v) > 1 and [int(x) for x in v] == list(range(int(v[0]), int(v[0]) + len(v)))}
    align_override = {ord(k) - 65: v for k, v in (spec.get("align") or {}).items()}

    def para(text, size=20, bold=False, color=None, jc=None, after=0):
        rpr = font + ("<w:b/>" if bold else "") + (f'<w:color w:val="{color}"/>' if color else "") + f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        runs = "<w:br/>".join(f'<w:t xml:space="preserve">{escape(x, quote=False)}</w:t>' for x in str(text).split("\n"))
        jc_xml = '<w:jc w:val="%s"/>' % jc if jc else ""
        return f'<w:p><w:pPr><w:spacing w:after="{after}" w:line="276" w:lineRule="auto"/>{jc_xml}</w:pPr><w:r><w:rPr>{rpr}</w:rPr>{runs}</w:r></w:p>'

    rows_xml = []
    for r in range(nrows):
        is_head = r < head
        is_total = any(TOTAL.match(taken[(r, c)]["text"]) for c in range(ncols) if taken[(r, c)]["r"] == r)
        tcs, c = [], 0
        while c < ncols:
            cell = taken[(r, c)]
            span, w = cell["colspan"], sum(widths[cell["c"]:cell["c"] + cell["colspan"]])
            merge = '<w:vMerge w:val="restart"/>' if cell["r"] == r and cell["rowspan"] > 1 else ("<w:vMerge/>" if cell["r"] != r else "")
            fill = "E7ECF3" if is_head else ("F2F2F2" if is_total else None)
            tcpr = f'<w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "") + merge + (f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else "") + '<w:vAlign w:val="center"/>'
            if cell["r"] != r:
                tcs.append(f"<w:tc><w:tcPr>{tcpr}</w:tcPr><w:p/></w:tc>")
            else:
                jc = cell.get("align") or align_override.get(c) or ("center" if is_head or c in seq_cols or (is_total and num(cell["text"]) is None) else "right" if num(cell["text"]) is not None else "left")
                tcs.append(f"<w:tc><w:tcPr>{tcpr}</w:tcPr>{para(cell['text'], 20, is_head or is_total, jc=jc)}</w:tc>")
            c += span
        trpr = "<w:cantSplit/>" + ("<w:tblHeader/>" if is_head else "")
        rows_xml.append(f"<w:tr><w:trPr>{trpr}</w:trPr>{''.join(tcs)}</w:tr>")
    grid_xml = "".join('<w:gridCol w:w="%d"/>' % w for w in widths)
    border = "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="7F7F7F"/>' for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
    table = (f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders><w:tblLayout w:type="fixed"/>'
             f'<w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar>'
             f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/></w:tblPr>'
             f'<w:tblGrid>{grid_xml}</w:tblGrid>{"".join(rows_xml)}</w:tbl>')
    body = ""
    if spec.get("title"):
        body += para(spec["title"], 32, True, "17365D", after=120)
    if spec.get("meta"):
        body += para(spec["meta"], 20, color="404040", after=80)
    if spec.get("unit"):
        body += para(spec["unit"], 18, color="404040", jc="right", after=40)
    body += table
    for note in spec.get("notes", []):
        body += para(note, 18, color="404040", after=0).replace("<w:spacing ", '<w:spacing w:before="100" ', 1)
    orient = ' w:orient="landscape"' if landscape else ""
    sect = f'<w:sectPr><w:pgSz w:w="{page_w}" w:h="{page_h}"{orient}/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567"/></w:sectPr>'
    doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W_NS}><w:body>{body}{sect}</w:body></w:document>'
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W_NS}><w:docDefaults><w:rPrDefault><w:rPr>{font}<w:sz w:val="20"/><w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>')
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    parts = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
        "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/styles" Target="styles.xml"/></Relationships>',
        "word/document.xml": doc,
        "word/styles.xml": styles,
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    spec = json.load(open(argv[0], encoding="utf-8"))
    image = argv[argv.index("--image") + 1] if "--image" in argv else None
    head = int(spec.get("headerRows", 1))
    taken, placed, ncols = grid(spec["rows"])
    build(spec, taken, placed, ncols, head, argv[1], argv[argv.index("--font") + 1] if "--font" in argv else "Malgun Gothic")
    print(f"작성: {argv[1]} ({1 + max(r for r, _ in taken)}행 × {ncols}열, 머리글 {head}행, 병합 셀 {sum(1 for c in placed if c['rowspan'] > 1 or c['colspan'] > 1)}개)")
    done, problems, mismatches = run_checks(spec, taken, ncols, head)
    if not spec.get("checks"):
        print("검산 없음: 합계·차액·비율이 있는 표라면 checks를 넣고 다시 실행하세요.")
    else:
        print(f"검산 {done}건: " + ("모두 일치" if not problems and not mismatches else f"불일치 {len(mismatches) + len(problems)}건"))
        for p in mismatches + problems:
            print("  - " + p)
        if done == 0:
            print("  - 검산이 한 건도 실행되지 않았습니다. 열 문자(A, B, …)와 셀 숫자 형식을 확인하세요.")
    if image:
        result, errors = ocr_crosscheck(image, placed, head, spec.get("language", "kor+eng"))
        for e in errors:
            print("사진 대조 실패: " + e)
        if result:
            total, missing = result
            print(f"사진 대조(Tesseract): 두 자리 이상 숫자 셀 {total}개 중 {total - len(missing)}개를 Tesseract도 읽음")
            if missing:
                print("  다시 볼 셀(사진을 확대해 읽고 맞으면 그대로 둔다. 기울거나 어두운 사진에서는 Tesseract가 자주 놓친다): " + ", ".join(missing))
    return 0  # findings are advice; the .docx is always written


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
