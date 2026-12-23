"""사용자의 양식에 값을 채운다: 사본의 {{자리}}를 바꾸고, 표 행을 늘리고, 이미지 자리를 그림으로.

    python3 merge.py got.json --data d.json --out /workspace/out/merge.json
got.json: 사본을 docs.documents.get · slides.presentations.get · sheets.spreadsheets.get(includeGridData)으로 받아 outputPath로 저장한 파일. 종류는 저절로 안다.
d.json 값: "글자" | [{"이름": "...", "담당": "..."}, ...] | {"image": "https://...", "width": 200} | null(아직 모름)
표: 한 행의 칸에 {{할 일.이름}} {{할 일.담당}}을 적어 두면 목록 길이만큼 행이 늘어난다(합친 칸이 없는 표). 시트에서는 그 행의 수식·숫자·서식도 함께 늘고, 그 행에서 끝나는 합계 범위도 늘어난다.
"""
import argparse, datetime as dt, json, pathlib, re, sys
from gkit import call, u16, write

SLOT = re.compile(r"\{\{([^{}\"]+)\}\}")


class Notes(list):
    def add(self, text):
        if text not in self: self.append(text)


def row_text(cell, name, item, notes):
    """칸 글자의 {{목록.항목}}을 채운다. 값이 없는 항목은 빈칸으로 두고 알린다."""
    def one(m):
        head, _, key = m[1].partition(".")
        if head != name: return m[0]
        v = item.get(key)
        if v is None: notes.add(f"빈칸으로 둔 값: {m[1]}")
        return "" if v is None else str(v)
    return SLOT.sub(one, cell)


def docs(doc, lists, images, notes):
    """뒤에서 앞으로 처리해 앞쪽 위치가 밀리지 않게 한다."""
    jobs = []
    def flat(paragraph):
        """문단 글자와 시작 위치. 서식이 갈라놓은 조각도 이어 붙이고, 글자가 아닌 것은 자리만 차지한다."""
        parts = paragraph["elements"]
        return "".join(e["textRun"]["content"] if "textRun" in e else "\ufffc" * (e["endIndex"] - e.get("startIndex", 0)) for e in parts), parts[0].get("startIndex", 0)
    text = lambda content: "".join(flat(p["paragraph"])[0] for p in content if "paragraph" in p)
    def walk(content):
        for e in content:
            if "table" in e:
                for n, row in enumerate(e["table"]["tableRows"]):
                    cells = [text(c["content"]).rstrip("\n") for c in row["tableCells"]]
                    name = next((k for k in lists if any(f"{{{{{k}." in c for c in cells)), None)
                    where = {"tableStartLocation": {"index": e["startIndex"]}, "rowIndex": n, "columnIndex": 0}
                    if name and not lists[name]:
                        notes.add(f"목록이 비어 있어 표의 행을 지웠습니다: {name}")
                        jobs.append((row["endIndex"], [{"deleteTableRow": {"tableCellLocation": where}}]))
                    elif name:
                        items, C = lists[name], len(cells)
                        req = [{"insertTableRow": {"tableCellLocation": where, "insertBelow": True}} for _ in items[1:]]
                        for k in range(len(items) - 1, 0, -1):
                            for c in range(C - 1, -1, -1):
                                v = row_text(cells[c], name, items[k], notes)
                                if v: req.append({"insertText": {"location": {"index": row["endIndex"] + (k - 1) * (1 + 2 * C) + 2 + 2 * c}, "text": v}})
                        jobs.append((row["endIndex"], req))
                    else:
                        for c in row["tableCells"]: walk(c["content"])
            elif "paragraph" in e:
                line, start = flat(e["paragraph"])
                for m in SLOT.finditer(line):
                    img = images.get(m[1])
                    if img:
                        i = start + u16(line[:m.start()])
                        size = {"objectSize": {"width": {"magnitude": img["width"], "unit": "PT"}}} if img.get("width") else {}
                        jobs.append((i, [{"deleteContentRange": {"range": {"startIndex": i, "endIndex": i + u16(m[0])}}}, {"insertInlineImage": {"location": {"index": i}, "uri": img["image"], **size}}]))
    walk(doc["body"]["content"])
    return [r for _, req in sorted(jobs, key=lambda j: -j[0]) for r in req]


def slides(deck, lists, images, notes):
    req = []
    text = lambda c: "".join(r.get("textRun", {}).get("content", "") for r in c.get("text", {}).get("textElements", [])).rstrip("\n")
    for s in deck["slides"]:
        for e in s.get("pageElements", []):
            for n in range(len(e.get("table", {}).get("tableRows", [])) - 1, -1, -1):
                cells = [text(c) for c in e["table"]["tableRows"][n]["tableCells"]]
                name = next((k for k in lists if any(f"{{{{{k}." in c for c in cells)), None)
                if not name: continue
                at = {"rowIndex": n, "columnIndex": 0}
                if not lists[name]:
                    notes.add(f"목록이 비어 있어 표의 행을 지웠습니다: {name}")
                    req.append({"deleteTableRow": {"tableObjectId": e["objectId"], "cellLocation": at}}); continue
                if lists[name][1:]: req.append({"insertTableRows": {"tableObjectId": e["objectId"], "cellLocation": at, "insertBelow": True, "number": len(lists[name]) - 1}})
                for k, item in enumerate(lists[name][1:], 1):
                    for c, v in enumerate(cells):
                        v = row_text(v, name, item, notes)
                        if v: req.append({"insertText": {"objectId": e["objectId"], "cellLocation": {"rowIndex": n + k, "columnIndex": c}, "text": v}})
    for key, img in images.items(): req.append({"replaceAllShapesWithImage": {"containsText": {"text": "{{" + key + "}}", "matchCase": True}, "imageUrl": img["image"], "imageReplaceMethod": "CENTER_INSIDE"}})
    return req


def typed(v):
    """숫자와 날짜로 읽히는 글자는 시트에서 계산되게 값으로 넣는다. 0으로 시작하는 번호는 글자로 둔다."""
    if isinstance(v, str):
        if re.fullmatch(r"-?(?:\d{1,3}(?:,\d{3})+|0|[1-9]\d{0,14})(?:\.\d+)?", v): v = float(v.replace(",", "")); v = int(v) if v == int(v) else v
        elif re.fullmatch(r"\d{4}-\d\d-\d\d", v):
            try: v = (dt.date.fromisoformat(v) - dt.date(1899, 12, 30)).days
            except ValueError: pass
    if v == "": return {}
    return {"userEnteredValue": {"boolValue": v} if isinstance(v, bool) else {"numberValue": v} if isinstance(v, (int, float)) else {"stringValue": v}}


def grow(formula, sheet, here, row, extra):
    """row(1부터) 아래에 extra행을 끼운 뒤의 수식. 그 행에서 끝나는 범위는 늘린다(Sheets는 스스로 늘리지 않는다). (수식, 늘렸는지)"""
    grown = []
    def one(m):
        if m[0].startswith('"'): return m[0]
        named = (m[1] or "").rstrip("!").strip("'")
        if (named or here) != sheet: return m[0]
        a, b = int(m[3]), int(m[5]) if m[5] else None
        if b == row: grown.append(1); b += extra
        elif b and b > row: b += extra
        if a > row: a += extra
        return f"{m[1] or ''}{m[2]}{a}" + (f":{m[4]}{b}" if b else "")
    out = re.sub(r"\"[^\"]*\"|('[^']+'!|[\w가-힣]+!)?(\$?[A-Z]{1,3}\$?)(\d+)(?::(\$?[A-Z]{1,3}\$?)(\d+))?(?![\w(!])", one, formula)
    return out, bool(grown)


def sheets(book, lists, images, notes):
    """목록 행을 아래로 복사(수식·숫자·서식 그대로)한 뒤 {{자리}}가 있던 칸만 채운다."""
    req, formulas, dirty = [], {}, set()
    titles = {s["properties"]["sheetId"]: s["properties"].get("title", str(s["properties"]["sheetId"])) for s in book["sheets"]}
    for s in book["sheets"]:
        for block in s.get("data", []):
            for r, line in enumerate(block.get("rowData", []), block.get("startRow", 0)):
                for c, x in enumerate(line.get("values", []), block.get("startColumn", 0)):
                    f = x.get("userEnteredValue", {}).get("formulaValue")
                    if f: formulas[s["properties"]["sheetId"], r, c] = f
    for s in book["sheets"]:
        sid = s["properties"]["sheetId"]
        for block in s.get("data", []):
            rows, r0, c0 = block.get("rowData", []), block.get("startRow", 0), block.get("startColumn", 0)
            for n in range(len(rows) - 1, -1, -1):
                cells = [c.get("userEnteredValue", {}).get("stringValue", "") for c in rows[n].get("values", [])]
                name = next((k for k in lists if any(f"{{{{{k}." in c for c in cells)), None)
                if not name: continue
                at, items = r0 + n, lists[name] or [{}]
                if not lists[name]: notes.add(f"목록이 비어 있어 칸을 비웠습니다: {name}")
                extra = len(items) - 1
                if extra:
                    span = lambda a, b: {"sheetId": sid, "startRowIndex": a, "endRowIndex": b}
                    req.append({"insertDimension": {"range": {"sheetId": sid, "dimension": "ROWS", "startIndex": at + 1, "endIndex": at + 1 + extra}, "inheritFromBefore": True}})
                    req.append({"copyPaste": {"source": span(at, at + 1), "destination": span(at + 1, at + 1 + extra), "pasteType": "PASTE_NORMAL", "pasteOrientation": "NORMAL"}})
                    moved, touched = {}, set()
                    for (q, r, c), f in formulas.items():
                        f2, grown = (f, False) if q == sid and r == at else grow(f, titles[sid], titles[q], at + 1, extra)
                        to = (q, r + extra if q == sid and r > at else r, c)
                        moved[to] = f2
                        if (q, r, c) in dirty or grown: touched.add(to)
                    formulas, dirty = moved, touched
                for c, cell in enumerate(cells):
                    if f"{{{{{name}." not in cell: continue
                    whole = re.fullmatch(r"\{\{" + re.escape(name) + r"\.([^{}]+)\}\}", cell)
                    def value(item):
                        v = item.get(whole[1]) if whole else None
                        return typed(v) if v is not None else typed(row_text(cell, name, item, notes if lists[name] else Notes()))
                    req.append({"updateCells": {"start": {"sheetId": sid, "rowIndex": at, "columnIndex": c0 + c}, "rows": [{"values": [value(i)]} for i in items], "fields": "userEnteredValue"}})
    for q, r, c in sorted(dirty): req.append({"updateCells": {"start": {"sheetId": q, "rowIndex": r, "columnIndex": c}, "rows": [{"values": [{"userEnteredValue": {"formulaValue": formulas[q, r, c]}}]}], "fields": "userEnteredValue"}})
    if images: notes.add("시트에는 이미지를 넣지 않았습니다: " + ", ".join(images))
    return req


def words(got):
    """양식에 있는 모든 글자(문단 단위)."""
    out = []
    def walk(x):
        if isinstance(x, dict):
            if "elements" in x: out.append("".join(e.get("textRun", {}).get("content", " ") for e in x["elements"]))
            elif "textElements" in x: out.append("".join(e.get("textRun", {}).get("content", "") for e in x["textElements"]))
            elif "userEnteredValue" in x: out.extend(str(v) for v in x["userEnteredValue"].values())
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(got)
    return out


def merge(got, data):
    """(종류, 요청, 값이 없는 자리, 양식에 없는 이름, 알릴 것)"""
    kind, notes = "docs" if "body" in got else "slides" if "slides" in got else "sheets", Notes()
    data = {k: v for k, v in data.items() if v is not None}
    lists = {k: v for k, v in data.items() if isinstance(v, list)}
    images = {k: v for k, v in data.items() if isinstance(v, dict)}
    keys = list(dict.fromkeys(k for t in words(got) for k in SLOT.findall(t)))
    req = {"docs": docs, "slides": slides, "sheets": sheets}[kind](got, lists, images, notes)
    plain = {k: str(v) for k, v in data.items() if k not in lists and k not in images}
    if kind != "sheets":  # 목록의 첫 항목은 원래 행의 자리에 들어간다
        for k in keys:
            head, _, field = k.partition(".")
            if lists.get(head):
                v = lists[head][0].get(field)
                if v is None: notes.add(f"빈칸으로 둔 값: {k}")
                plain[k] = "" if v is None else str(v)
    for k, v in plain.items():
        find = "{{" + k + "}}"
        if kind == "sheets": req.append({"findReplace": {"find": find, "replacement": v, "allSheets": True, "matchCase": True}})
        else: req.append({"replaceAllText": {"containsText": {"text": find, "matchCase": True}, "replaceText": v}})
    known = lambda k: k in plain or k in images or k.split(".")[0] in lists
    return kind, req, [k for k in keys if not known(k)], [k for k in data if not any(x == k or x.startswith(k + ".") for x in keys)], list(notes)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("got"); p.add_argument("--data", required=True); p.add_argument("--out", default="/workspace/out/merge.json")
    a = p.parse_args()
    got = json.loads(pathlib.Path(a.got).read_text(encoding="utf-8"))
    kind, req, unknown, unused, notes = merge(got, json.loads(pathlib.Path(a.data).read_text(encoding="utf-8")))
    if unknown: print("! 값이 없어 {{자리}}가 그대로 남습니다:", ", ".join(unknown))
    if unused: print("! 양식에 없는 이름(띄어쓰기 확인):", ", ".join(unused))
    for n in notes: print("! " + n)
    out = write(a.out, {"requests": req})
    command, key = {"docs": ("docs.documents.batch-update", "documentId"), "slides": ("slides.presentations.batch-update", "presentationId"), "sheets": ("sheets.spreadsheets.batch-update", "spreadsheetId")}[kind]
    print(call(command, params={key: got.get(key, f"<{key}>")}, inputPath=str(pathlib.Path(out).resolve()), fields=key))


if __name__ == "__main__":
    main()
