"""결과 엑셀(요약, 결과, 사람이 볼 것, 기준, 실패)과 점검 엑셀을 만든다."""
import collections
import datetime as dt
import os
import re

from questions import *
from xlsx_lite import Book, F, chart, letter, lines_of, quote, read, width_of

INK, SUB, LINE, SOFT, TINT, ACCENT = "1B1F24", "59626E", "D5D9DE", "F4F5F7", "E3EAF7", "2B59C3"
WARN, WARN_BG, BAD, BAD_BG, GOOD, GOOD_BG, INPUT = "8A5200", "FDF1DA", "B9302A", "FBE8E6", "1B7347", "E4F3EA", "FFF8DC"
BAR, HOLD = "4F79D0", "E0A03A"
LINE_HEIGHT = 15.5


FAKE = "모의 결과: 실제 TypeSafe 모델의 답이 아닙니다. 표의 모양을 보여 주려고 지어낸 답입니다."


def banner(s, width, fake):
    """모의 답이면 모든 시트 첫 줄에 표시한다. 다음에 쓸 행 번호를 돌려준다."""
    if not fake:
        return 1
    s.merge(1, 1, 1, width, FAKE, bold=True, color="FFFFFF", bg=BAD, h="left")
    s.heights[1] = 24
    return 2


def header(s, row, names, widths, tint=(), right=()):
    for c, (n, w) in enumerate(zip(names, widths), 1):
        s.put(row, c, n, bold=True, bg=TINT if c in tint else SOFT, wrap=True, line="9AA3AF", h="right" if c in right else "center" if c == 1 else "left")
        s.widths[c] = w
    s.heights[row] = max(34, LINE_HEIGHT * max(lines_of(n, w - 1) for n, w in zip(names, widths) if n) + 4)


def rule_text(q, d):
    out = []
    if q["type"] == "noul":
        out.append(f"예일 확률 {pct(q.get('yes', YES))} 이상은 예, {pct(q.get('no', NO))} 이하는 아니오, 그 사이는 사람 확인")
    elif q["type"] == "score":
        out.append(f"확신도 {threshold(q, None):g} 미만이면 사람 확인")
    else:
        auto = q.get("auto", AUTO)
        out.append("1순위 확률이 " + (", ".join(f"{'나머지' if k == '*' else k} {pct(x)}" for k, x in sorted(auto.items(), key=lambda i: i[0] == "*")) if isinstance(auto, dict) else pct(auto)) + " 미만이면 사람 확인")
    if q.get("hold"):
        out.append(f"‘{'’, ‘'.join(q['hold'])}’ 답은 항상 사람 확인")
    if q.get("fits"):
        f = d["questions"][q["fits"]]
        out.append(f"“{criteria_text(f.get('instructions'))}”에 예일 확률이 {pct(f.get('no', NO))} 이하면 ‘{NONE}’, {pct(f.get('yes', YES))} 미만이면 사람 확인")
    for k, x in (q.get("watch") or {}).items():
        out.append(f"‘{k}’{' 이상' if q['type'] == 'score' else ''}일 확률이 {pct(x)}만 넘어도 사람 확인")
    for k, x in (q.get("when") or {}).items():
        out.append(f"‘{k}’가 {', '.join([x] if isinstance(x, str) else x)}일 때만 본다")
    return ". ".join(out)


def rules_sheet(bk, d, job, fake):
    """기준 시트. 드롭다운이 가리킬 선택지 범위와 가중치 칸을 돌려준다."""
    s, ranges, weights = bk.sheet("기준"), {}, {}
    s.widths = {1: 2, 2: 26, 3: 60, 4: 60}
    r = banner(s, 4, fake)
    s.put(r, 2, "무엇을 어떤 기준으로 물었나", size=15, bold=True)
    s.heights[r] = 30
    r += 2
    for name in d["shown"]:
        q = d["questions"][name]
        s.put(r, 2, name, size=12, bold=True, color=ACCENT)
        r += 1
        for k, text in (("질문", criteria_text(q.get("instructions"))), ("사람에게 넘기는 기준", rule_text(q, d))):
            s.put(r, 2, k, color=SUB, v="top")
            s.merge(r, 3, r, 4, text, wrap=True, v="top")
            s.heights[r] = LINE_HEIGHT * lines_of(text, 118) + 3
            r += 1
        s.put(r, 2, "답", bold=True, bg=SOFT, line="9AA3AF")
        s.merge(r, 3, r, 4, "설명 (모델에 보낸 그대로)", bold=True, bg=SOFT, line="9AA3AF")
        r += 1
        c = q.get("criteria") or {}
        texts = [c.get(n) for n in q["criteria"]] if q["type"] == "choice" else c if q["type"] == "score" else [c.get("true"), c.get("false")]
        start = r
        for option, text in zip(options(q), list(texts) + ["어느 선택지에도 맞지 않음 (따로 물은 질문으로 판단)"]):
            text = criteria_text(text)
            s.put(r, 2, option, line=LINE, v="top")
            s.merge(r, 3, r, 4, text, line=LINE, wrap=True, v="top", color=SUB)
            s.heights[r] = LINE_HEIGHT * lines_of(text, 118) + 3
            r += 1
        ranges[name] = f"{quote(s.name)}!$B${start}:$B${r - 1}"
        r += 1
    if d.get("total"):
        t = d["total"]
        s.put(r, 2, f"{t.get('name', '종합 점수')}의 가중치", size=12, bold=True, color=ACCENT)
        s.merge(r, 3, r, 4, "노란 칸을 고치면 ‘결과’의 점수와 순위가 바로 바뀝니다. 각 항목을 0~1로 바꿔 가중 평균한 뒤 100을 곱합니다.", color=SUB)
        r += 1
        for name, w in t["weights"].items():
            s.put(r, 2, name, line=LINE)
            s.put(r, 3, w, line=LINE, bg=INPUT, color="0000FF", h="left", fmt="0.0#")
            weights[name] = f"{quote(s.name)}!$C${r}"
            r += 1
        r += 1
    s.put(r, 2, "확률과 확신도 읽는 법", size=12, bold=True, color=ACCENT)
    r += 1
    for k, text in (("확률", "그 답이 맞을 가능성으로 모델이 매긴 값입니다. 80% 기준은 ‘틀릴 가능성이 20%보다 크면 사람이 본다’는 뜻입니다."),
                    ("확신도 (점수 질문)", "확률이 한 단계에 몰린 정도(0~1)입니다. 정답률이 아닙니다. 낮으면 단계가 갈렸다는 신호입니다."),
                    ("기준 이상이라도", "틀릴 수 있습니다. 사람이 정답을 적은 20~50행으로 정확도를 확인한 뒤 기준을 정하세요 (check)."),
                    ("보낸 열", ", ".join(job.send + [c for c in job.images if c not in job.send]) + ". 다른 열은 보내지 않았습니다."
                     + (" 이메일, 전화번호, 주민등록번호, 카드번호는 가리고 보냈습니다." if d.get("mask") else "")),
                    ("함께 보낸 사실", criteria_text(d.get("context")) or "없음")):
        s.put(r, 2, k, line=LINE, v="top")
        s.merge(r, 3, r, 4, text, line=LINE, wrap=True, v="top", color=SUB)
        s.heights[r] = LINE_HEIGHT * lines_of(text, 118) + 3
        r += 1
    s.landscape = False
    return ranges, weights


def keep_confirmed(path):
    """앞서 만든 결과 파일에 사람이 적은 확정 답과 메모: [(내용 표시, 행, 질문, 알아볼 값, 확정 답, 메모)]"""
    try:
        grid = read(path, "사람이 볼 것")[0]
    except Exception:  # 우리 결과가 아니거나 깨진 파일: 옮길 것이 없다
        return []
    for i, (_, cells) in enumerate(grid):
        at = {v: c for c, v in cells.items() if isinstance(v, str)}
        if "확정 답" in at and "키" in at:
            rows = [(str(row[at["키"]]).split("|", 2), row.get(2), row.get(at["확정 답"]), row.get(at["메모"])) for _, row in grid[i + 1:] if at["키"] in row]
            return [(mark, no, q, as_text(ident) if filled(ident) else None, fixed, memo) for (mark, no, q), ident, fixed, memo in rows if filled(fixed) or filled(memo)]
    return []


def carry(old, d, job, ident, results):
    """행이 끼어들거나 순서가 바뀌어도 확정 답을 따라 옮긴다: 같은 행 → 같은 내용에 같은 번호(id) → 같은 내용 → 같은 번호.
    ({(행, 질문): (답, 메모, 내용이 바뀌었나)}, 옮기지 못한 수)"""
    names = {no: as_text(row[ident]) if ident and filled(row.get(ident)) else None for no, row in job.table.rows if no in results}
    by_mark, by_name = collections.defaultdict(list), collections.defaultdict(list)
    for no, name in names.items():
        by_mark[job.marks[no]].append(no)
        by_name[name].append(no)
    before = collections.Counter((q, name) for _, _, q, name, *_ in old)
    steps = [lambda mark, was, q, name: [no for no in by_mark[mark] if str(no) == was],
             lambda mark, was, q, name: [no for no in by_mark[mark] if name and names[no] == name],
             lambda mark, was, q, name: by_mark[mark],
             lambda mark, was, q, name: by_name[name] if name and len(by_name[name]) == before[q, name] == 1 else []]
    out, left = {}, [item for item in old if item[2] in d["shown"]]
    lost = len(old) - len(left)
    for step in steps:
        rest = []
        for item in left:
            mark, was, q, name, fixed, memo = item
            spot = next((no for no in step(mark, was, q, name) if (no, q) not in out), None)
            if spot is None:
                rest.append(item)
            else:
                out[spot, q] = (normal(d["questions"][q], fixed) or as_text(fixed) if filled(fixed) else None, memo, job.marks[spot] != mark)
        left = rest
    return out, lost + len(left)


def write_result(path, d, job, results, fails, info):
    """results: {행: {질문: Verdict}}, fails: {행: 이유}"""
    fake, table, shown = info["fake"], job.table, d["shown"]
    bk = Book()
    top, res, rev = bk.sheet("요약"), bk.sheet("결과"), bk.sheet("사람이 볼 것")
    ranges, weights = rules_sheet(bk, d, job, fake)
    ident = tidy(d["id"]) if d.get("id") and tidy(d["id"]) in table.columns else "파일" if table.kind == "folder" else None
    confirmed, lost = carry(keep_confirmed(path) if os.path.exists(path) else [], d, job, ident, results)
    for (no, q), (fixed, *_) in list(confirmed.items()):
        if not fixed and not results[no][q].why:  # 이제 볼 필요가 없는 행의 메모는 앞 파일에 남긴다
            del confirmed[no, q]
            lost += 1
    for q in shown:  # 앞 질문의 확정 답이 이 질문과 상관없는 답이면 이 질문은 보지 않는다
        for gate, values in (d["questions"][q].get("when") or {}).items():
            for no in results:
                fixed = confirmed.get((no, gate), (None,))[0]
                if fixed and fixed not in values:
                    results[no][q].skip, results[no][q].why = True, None

    def preview(row):
        """짧은 칸은 한 줄로 잇고 긴 글은 아래에 둔다."""
        parts = [f"{row[c]:,}" if type(row[c]) is int and c in money_like else as_text(row[c]) for c in job.send if row.get(c) is not None]
        return "\n".join(x for x in (" · ".join(p for p in parts if len(p) <= 30), *(p for p in parts if len(p) > 30)) if x)

    money_like = {c for c in table.columns if c not in table.formats and re.search(r"금액|가격|비용|단가|합계|매출", c)}

    # 사람이 볼 것: 한 줄에 판단 하나
    todo = []
    for q in shown:
        lines = []
        for no, row in table.rows:
            v = results.get(no, {}).get(q)
            key = f"{job.marks[no]}|{no}|{q}" if no in job.keys else None
            if v and not v.skip and (v.why or (no, q) in confirmed):
                lines.append((-v.watched, v.p, no, row, q, v, key))
        todo += sorted(lines, key=lambda x: x[:3])  # 놓치면 안 되는 것 먼저, 그다음은 확률이 낮은 순
    r0 = banner(rev, 12, fake)
    cols = ["행", ident or "", "내용", "질문", "왜 봐야 하나", "1순위", "확률", "2순위", "확률", "확정 답", "메모", "키"]
    header(rev, r0, cols, [7, 16 if ident else 2, 56, 15, 34, 17, 8, 17, 8, 18, 22, 10], tint=(10, 11), right=(7, 9))
    first, spans = r0 + 1, {}
    last = max(first, r0 + len(todo))
    for r, (_, _, no, row, q, v, key) in enumerate(todo, first):
        text = preview(row)
        text = text if len(text) <= 600 else text[:600] + " …"
        fixed, memo, changed = confirmed.get((no, q), (None, None, False))
        why = "내용이 바뀐 뒤 옮긴 답" if changed and fixed else v.why or "이미 확인한 답"
        for c, x in enumerate((no, row.get(ident) if ident else None, text, q, why, v.text, v.p, v.second, v.p2, fixed, memo, key), 1):
            rev.put(r, c, x, line=LINE, v="top", wrap=c in (2, 3, 4, 5, 6, 8, 10, 11), fmt="0%" if c in (7, 9) else None, bg=INPUT if c in (10, 11) else None,
                    color=WARN if c == 5 else SUB if c in (1, 8, 9) else INK, bold=c == 6, h="center" if c == 1 else "right" if c in (7, 9) else "left")
        rev.heights[r] = max(20, LINE_HEIGHT * max(lines_of(text, 56), lines_of(why, 34), lines_of(v.text, 17), lines_of(v.second or "", 17)) + 4)
        spans.setdefault(q, [r, r])[1] = r
    if not todo:
        rev.put(first, 3, "기준에 걸린 행이 없습니다.", color=SUB)
    for q, (a, b) in spans.items():
        rev.lists.append((f"J{a}:J{b}", ranges[q]))
    rev.freeze, rev.filter, rev.repeat, rev.hidden = (r0, 1), f"A{r0}:L{last}", r0, {12}
    area = lambda c: f"{quote(rev.name)}!${c}${first}:${c}${last}"

    amount = tidy(d["sum"]) if d.get("sum") and tidy(d["sum"]) in table.columns else None
    odd = [no for no, row in table.rows if amount and filled(row.get(amount)) and won(row[amount]) is None]
    if odd:
        say(f"참고: ‘{amount}’ 열에서 숫자로 읽지 못한 {len(odd)}칸({', '.join(map(str, odd[:10]))}행)은 합계에서 빠졌습니다.")

    # 결과: 원본 열 + 질문별 열
    names, widths, tint, at, used = ["행"], [7], [], {}, set(table.columns) | {"행"}
    for c in table.columns:
        names.append(c)
        widths.append(min(46, max(10, *(width_of(as_text(row[c])[:60].split("\n")[0]) + 2 for _, row in table.rows[:200] if row.get(c) is not None), width_of(c) + 4)))

    def column(name, width, key):
        while name in used:
            name += " (판정)"
        used.add(name)
        names.append(name)
        widths.append(width)
        tint.append(len(names))
        at[key] = len(names)

    column("처리", 11, "처리")
    for q in shown:
        kind = d["questions"][q]["type"]
        column(q, max(13, min(24, max(map(width_of, options(d["questions"][q]))) + 4)), (q, "final"))
        if kind == "noul":
            column(f"{q} 예 확률", 10, (q, "p"))
            continue
        column(f"{q} 1순위", 16, (q, "1"))
        column(f"{q} 확률", 10, (q, "p"))
        column(f"{q} 2순위", 16, (q, "2"))
        column(f"{q} 2순위 확률", 10, (q, "p2"))
        if kind == "score":
            column(f"{q} 점수", 10, (q, "s"))
            column(f"{q} 확신도", 10, (q, "c"))
    total = d.get("total")
    if total:
        column(total.get("name", "종합 점수"), 12, "total")
        column("순위", 8, "rank")
    numeric = [c for key, c in at.items() if key in ("total", "rank") or key[1] in ("p", "p2", "s", "c")]
    numeric += [c for c, name in enumerate(table.columns, 2) if (v := [row[name] for _, row in table.rows if row.get(name) is not None]) and all(type(won(x) if name == amount else x) in (int, float) for x in v)]
    r0 = banner(res, len(names), fake)
    header(res, r0, names, widths, tint=tint, right=numeric)
    begin, end = r0 + 1, max(r0 + 1, r0 + len(table.rows))
    where = lambda key: f"{quote(res.name)}!${letter(at[key])}${begin}:${letter(at[key])}${end}"
    final, status, scores = {}, {}, {}
    live = max(len(table.rows), len(todo)) <= 5000  # shortcut: 5천 줄이 넘으면 값으로 둔다(찾기 수식이 느려짐). 같은 명령을 다시 실행하면 확정 답이 들어간다
    ordered = []  # 앞 질문을 먼저 정한다. 정의에 적힌 순서는 상관없다
    while len(ordered) < len(shown):
        left = [q for q in shown if q not in ordered]
        ready = [q for q in left if not any(g in left for g in (d["questions"][q].get("when") or {}))]
        ordered += ready or left
    for r, (no, row) in enumerate(table.rows, begin):
        res.put(r, 1, no, color=SUB, h="center", line=LINE)
        for c, name in enumerate(table.columns, 2):
            v = row.get(name)
            if name == amount and won(v) is not None:
                v = won(v)  # ‘286,000’, ‘₩5,000’처럼 글자로 적힌 금액도 더할 수 있게
            if table.kind == "folder" and isinstance(v, str) and len(v) > 1000:
                v = v[:1000] + " …"
            date = isinstance(v, dt.datetime)
            res.put(r, c, v, line=LINE, fmt=("yyyy-mm-dd hh:mm" if v.hour or v.minute else "yyyy-mm-dd") if date else "hh:mm" if isinstance(v, dt.time) else table.formats.get(name) or ("#,##0" if name in money_like or name == amount else None) if isinstance(v, (int, float)) else None, h="left" if not isinstance(v, (int, float)) or c not in numeric else None)
        vs = results.get(no)
        if vs is None:
            status[no] = FAIL
            res.put(r, at["처리"], FAIL, line=LINE, h="left")
            for key, c in at.items():
                if key != "처리":
                    res.put(r, c, None, line=LINE)
            continue
        open_, asked, gone = 0, 0, []
        for q in ordered:
            v = vs[q]
            key = f"{job.marks[no]}|{no}|{q}"
            fixed = confirmed.get((no, q), (None,))[0]
            if v.skip:
                value = final[no, q] = SKIP
            elif v.why or (no, q) in confirmed:
                asked += 1
                open_ += not fixed
                wait = v.text if v.found else TODO  # 찾던 답을 ‘확인 필요’로 가리면 요약에 0건으로 보인다
                final[no, q] = fixed or wait
                quoted = wait.replace('"', '""')
                hit = f'INDEX({area("J")},MATCH("{key}",{area("L")},0))'.replace(f'"{key}"', '"' + key.replace('"', '""') + '"')
                value = F(f'IFERROR(IF({hit}="","{quoted}",{hit}),"{quoted}")', final[no, q]) if live else final[no, q]
            else:
                value = final[no, q] = v.text
            for gate, values in (d["questions"][q].get("when") or {}).items():  # 앞 답이 정해지기 전에는 이 답을 세지 않는다
                if v.skip or gate not in shown or vs[gate].skip or not (vs[gate].why or (no, gate) in confirmed):
                    continue
                now = final[no, gate]
                final[no, q] = TODO if now == TODO else final[no, q] if now in values else SKIP
                if live:
                    cell = f"{letter(at[gate, 'final'])}{r}"
                    said = value.formula if isinstance(value, F) else '"' + str(value).replace('"', '""') + '"'
                    ok = ",".join(f'{cell}="{str(x).replace(chr(34), chr(34) * 2)}"' for x in values)
                    value = F(f'IF({cell}="{TODO}","{TODO}",IF(OR({ok}),{said},"{SKIP}"))', final[no, q])
                else:
                    value = final[no, q]
            if (d["questions"][q].get("when") and not v.skip and not fixed) and (v.why or (no, q) in confirmed):
                gone.append(f'-IF({letter(at[q, "final"])}{r}="{SKIP}",IF({hit}="",1,0),0)')  # 앞 답 때문에 필요 없어진 질문은 남은 일이 아니다
                open_ -= final[no, q] == SKIP
            res.put(r, at[q, "final"], value, line=LINE, bold=True, h="left")
            cells = {"p": v.score if d["questions"][q]["type"] == "noul" else v.p, "1": v.text, "2": v.second, "p2": v.p2, "s": v.score, "c": v.conf}
            for part, x in cells.items():
                if (q, part) in at:
                    res.put(r, at[q, part], None if v.skip else x, line=LINE, color=SUB, fmt="0%" if part in ("p", "p2") else "0.00" if part in ("s", "c") else None, h="left" if part in "12" else None)
        status[no] = REVIEW if open_ else DONE if asked else OK
        res.put(r, at["처리"], F(f'IF(COUNTIFS({area("A")},A{r},{area("J")},""){"".join(gone)}>0,"{REVIEW}","{DONE}")', status[no]) if asked and live else status[no], line=LINE, h="left")
    if total:  # 해당 없는(–) 질문은 점수에 넣지 않는다
        top_level = lambda q: 1 if d["questions"][q]["type"] == "noul" else len(d["questions"][q]["criteria"]) - 1
        for no, vs in results.items():
            scores[no] = round(100 * sum(w * (0 if final[no, q] == SKIP else vs[q].score) / top_level(q) for q, w in total["weights"].items()) / (sum(total["weights"].values()) or 1), 6)
        ranked = {no: i for i, no in enumerate(sorted(scores, key=lambda n: -round(scores[n], 9)), 1)}
        for r, (no, _) in enumerate(table.rows, begin):
            if no not in scores:
                continue
            parts = "+".join(f"""{weights[q]}*N({letter(at[q, 'p' if d['questions'][q]['type'] == 'noul' else 's'])}{r})*({letter(at[q, 'final'])}{r}<>"{SKIP}")/{top_level(q)}""" for q in total["weights"])
            col = letter(at["total"])
            res.put(r, at["total"], F(f"ROUND(100*({parts})/SUM({','.join(weights.values())}),6)", scores[no]), line=LINE, bold=True, fmt="0.0")
            res.put(r, at["rank"], F(f"RANK({col}{r},{col}${begin}:{col}${end})+COUNTIF({col}${begin}:{col}{r},{col}{r})-1", ranked[no]) if live else ranked[no], line=LINE)
    for text, color, bg in ((REVIEW, WARN, WARN_BG), (FAIL, BAD, BAD_BG), (DONE, GOOD, GOOD_BG)):
        res.rule(f"{letter(at['처리'])}{begin}:{letter(at['처리'])}{end}", text, color, bg)
    for q in shown:
        c = letter(at[q, "final"])
        res.rule(f"{c}{begin}:{c}{end}", TODO, WARN, WARN_BG)
    res.freeze = (r0, 2 if ident and table.columns[0] == ident else 1)
    res.filter, res.repeat = f"A{r0}:{letter(len(names))}{end}", r0

    # 실패
    if fails:
        s = bk.sheet("실패")
        r0 = banner(s, 4, fake)
        header(s, r0, ["행", ident or "", "내용", "이유"], [7, 16 if ident else 2, 70, 70])
        for r, (no, row) in enumerate(((n, x) for n, x in table.rows if n in fails), r0 + 1):
            text = preview(row)[:300]
            for c, x in enumerate((no, row.get(ident) if ident else None, text, fails[no]), 1):
                s.put(r, c, x, line=LINE, v="top", wrap=c > 2, color=BAD if c == 4 else INK)
            s.heights[r] = LINE_HEIGHT * max(lines_of(text, 70), lines_of(fails[no], 70)) + 4
        s.freeze, s.filter = (r0, 0), f"A{r0}:D{r0 + len(fails)}"

    summary(top, d, job, results, fails, info, dict(where=where, at=at, final=final, status=status, area=area, todo=todo, res=res, begin=begin, end=end, ident=ident, scores=scores, amount=amount, odd=odd))
    if lost:  # 사람이 적은 답을 옮기지 못했으면 옛 파일을 남긴다
        old, n = path.with_name(f"{path.stem}_이전.xlsx"), 1
        while old.exists():
            n += 1
            old = path.with_name(f"{path.stem}_이전{n}.xlsx")
        os.replace(path, old)
        say(f"참고: 확정 답이나 메모 {lost}건은 해당하는 행이나 질문이 없어 옮기지 못했습니다. 앞 파일을 {old.name}로 남겼습니다.")
    bk.save(path)
    return collections.Counter(status.values()), final, len(confirmed)


def summary(s, d, job, results, fails, info, k):
    table, shown, where, final = job.table, d["shown"], k["where"], k["final"]
    s.widths = {1: 2, 2: 28, 3: 12, 4: 12, 5: 14, 6: 12, **{c: 12 for c in range(7, 13)}}
    WIDE = 12
    r = banner(s, WIDE, info["fake"])
    s.merge(r, 2, r, WIDE, d["title"], size=18, bold=True)
    s.heights[r] = 36
    counts = collections.Counter(k["status"].values())
    n = len(table.rows)
    r += 1
    line_row = r
    r += 1
    if d.get("notice"):
        s.merge(r, 2, r, WIDE, d["notice"], color=WARN, bg=WARN_BG, wrap=True, h="left")
        s.heights[r] = LINE_HEIGHT * lines_of(d["notice"], 140) + 8
        r += 1
    s.heights[r] = 8
    r += 1
    boxes, cell = [("전체 행", 2, 2), (OK, 3, 4), ("사람이 볼 행", 5, 6), (DONE, 7, 8), (FAIL, 9, 10), ("비용 (달러)", 11, 12)], {}
    for name, a, b in boxes:
        key = {"사람이 볼 행": REVIEW}.get(name, name)
        ref = where("처리")
        value = n if name == "전체 행" else info["cost"] if "비용" in name else F(f'SUMPRODUCT(--({ref}="{key}"))', counts[key])
        s.merge(r, a, r, b, name, color=SUB, bg=SOFT, h="center")
        s.merge(r + 1, a, r + 1, b, value, size=18, bold=True, bg=SOFT, h="center", color=WARN if key == REVIEW and counts[key] else BAD if key == FAIL and counts[key] else INK,
                fmt="$0.0000" if "비용" in name and info["cost"] < 1 else "$#,##0.00" if "비용" in name else "#,##0")
        cell[key] = f"${letter(a)}${r + 1}"
    s.heights[r], s.heights[r + 1] = 22, 36
    parts = [f'TEXT({cell["전체 행"]},"#,##0")&"행 중 "&TEXT({cell[OK]},"#,##0")&"행은 확률이 기준 이상"', f'IF({cell[REVIEW]}>0,", "&TEXT({cell[REVIEW]},"#,##0")&"행은 ‘사람이 볼 것’에서 확인해 주세요",", 사람이 볼 행이 남지 않았습니다")',
             f'IF({cell[FAIL]}>0,". "&TEXT({cell[FAIL]},"#,##0")&"행은 처리하지 못했습니다.",".")']
    said = (f"{n:,}행 중 {counts[OK]:,}행은 확률이 기준 이상" + (f", {counts[REVIEW]:,}행은 ‘사람이 볼 것’에서 확인해 주세요" if counts[REVIEW] else ", 사람이 볼 행이 남지 않았습니다")
            + (f". {counts[FAIL]:,}행은 처리하지 못했습니다." if counts[FAIL] else "."))
    s.merge(line_row, 2, line_row, WIDE, F("&".join(parts), said), size=11, color=SUB)
    s.heights[line_row] = 22
    r += 3

    def head(r, title, note=""):
        s.merge(r, 2, r, WIDE, title + (f"  ({note})" if note else ""), size=12, bold=True, line=INK)
        s.heights[r] = 24

    def cells(r, values, **style):
        for c, v in enumerate(values, 2):
            s.put(r, c, v, line=LINE, **{"h": "left" if c == 2 else "right", "fmt": "#,##0" if isinstance(v, (int, F)) else None, **style})

    amount = k["amount"]
    money = {no: won(row.get(amount)) or 0 for no, row in table.rows} if amount else {}
    amounts = f"{quote(k['res'].name)}!${letter(table.columns.index(amount) + 2)}${k['begin']}:${letter(table.columns.index(amount) + 2)}${k['end']}" if amount else None
    tally = {q: collections.Counter(final[no, q] for no in results) for q in shown}

    # 점수 순위
    if d.get("total") and k["scores"]:
        label = d["total"].get("name", "종합 점수")
        head(r, f"{label} 높은 순 10건", "가중치는 ‘기준’에서 바꿀 수 있음")
        extra = [q for q in shown if d["questions"][q]["type"] != "noul"][:2]
        body = max(job.send, key=lambda c: sum(len(as_text(row.get(c) or "")) for _, row in table.rows))
        r += 1
        cells(r, [k["ident"] or "행", label], bold=True, bg=SOFT, wrap=True, fmt=None)
        for c, q in enumerate(extra):
            s.merge(r, 4 + 2 * c, r, 5 + 2 * c, q, bold=True, bg=SOFT, line=LINE, h="left")
        s.merge(r, 4 + 2 * len(extra), r, WIDE, body, bold=True, bg=SOFT, line=LINE, h="left")
        s.heights[r] = 32
        best = sorted(k["scores"], key=lambda no: -round(k["scores"][no], 9))[:10]
        rows = dict(table.rows)
        full = lambda c: f"{quote(k['res'].name)}!${letter(c)}${k['begin']}:${letter(c)}${k['end']}"
        for i, no in enumerate(best, 1):
            r += 1
            pick = lambda c, value, show="{}": (lambda x: F(f'IF({x}="","",{show.format(x)})', value))(f"INDEX({full(c)},MATCH({i},{full(k['at']['rank'])},0))")
            idc = table.columns.index(k["ident"]) + 2 if k["ident"] else 1
            text = as_text(rows[no].get(body) or "")[:200]
            idv = rows[no].get(k["ident"]) if k["ident"] else no
            cells(r, [pick(idc, idv if isinstance(idv, (int, float)) else as_text(idv or ""))], fmt=None)
            s.put(r, 3, pick(k["at"]["total"], k["scores"][no]), line=LINE, bold=True, fmt="0.0")
            for c, q in enumerate(extra):
                s.merge(r, 4 + 2 * c, r, 5 + 2 * c, pick(k["at"][q, "final"], final[no, q]), line=LINE, h="left")
            s.merge(r, 4 + 2 * len(extra), r, WIDE, pick(table.columns.index(body) + 2, text, "LEFT({},200)"), line=LINE, h="left", color=SUB)
            s.heights[r] = 20
        r += 2

    # 선택지·점수 질문마다 표와 차트
    for q in (x for x in shown if d["questions"][x]["type"] != "noul"):
        kind, listed = d["questions"][q]["type"], options(d["questions"][q])
        if len(listed) > 14:  # 긴 목록은 나온 답만
            listed = [o for o, _ in tally[q].most_common() if o in listed]
        elif kind == "choice":
            listed = sorted(listed, key=lambda o: (o == NONE, -tally[q][o]))
        head(r, q)
        r += 1
        by_sum = bool(amount) and kind == "choice"
        cells(r, ["답", "건수", "비율"] + ([amount if amount.endswith("합계") else f"{amount} 합계"] if by_sum else []), bold=True, bg=SOFT)
        first = r + 1
        rows = listed + [TODO]
        other = sum(tally[q].values()) - tally[q][SKIP] - sum(tally[q][o] for o in rows)
        last = first + len(rows) - 1
        base = sum(tally[q][o] for o in rows) or 1
        ref = where((q, "final"))
        for o in rows:
            r += 1
            cells(r, [o, F(f"SUMPRODUCT(--EXACT({ref},$B{r}))", tally[q][o])], bold=o == TODO, color=WARN if o == TODO else INK)
            s.put(r, 4, F(f"IF(SUM(C${first}:C${last})=0,0,C{r}/SUM(C${first}:C${last}))", tally[q][o] / base), line=LINE, fmt="0%", h="right", color=SUB)
            if by_sum:
                s.put(r, 5, F(f"SUMPRODUCT(--EXACT({ref},$B{r}),{amounts})", sum(money[no] for no in results if final[no, q] == o)), line=LINE, fmt="#,##0", h="right")
            s.heights[r] = 20
        if other:
            r += 1
            cells(r, ["선택지 밖의 확정 답", other], color=SUB)
        if by_sum:
            r += 1
            cells(r, ["합계", F(f"SUM(C{first}:C{r - 1})", sum(tally[q][o] for o in rows) + other), "", F(f"SUM(E{first}:E{r - 1})", sum(money[no] for no in results if final[no, q] in rows))], bold=True, top=INK)
            if k["odd"]:
                r += 1
                s.merge(r, 2, r, 6, f"숫자로 읽지 못한 {len(k['odd'])}칸은 합계에서 빠짐: {', '.join(map(str, k['odd'][:12]))}행", color=WARN)
        height = max(9, len(rows) + 1)
        me = quote(s.name)
        xml = chart(f"{q} 건수", (f"{me}!$B${first}:$B${last}", rows), [("건수", f"{me}!$C${first}:$C${last}", [tally[q][o] for o in rows], BAR)], points={len(rows) - 1: HOLD, **({len(rows) - 2: "9AA3AF"} if rows[-2:-1] == [NONE] else {})})
        s.charts.append(((first - 1, 7, first - 1 + height, WIDE), xml, q, f"{q}: " + ", ".join(f"{o} {tally[q][o]}건" for o in rows)))
        r = max(r, first - 1 + height) + 2

    nouls = [q for q in shown if d["questions"][q]["type"] == "noul"]
    if nouls:
        head(r, "예/아니오 질문")
        r += 1
        cells(r, ["질문", "예", "아니오", TODO], bold=True, bg=SOFT)
        first = r + 1
        for q in nouls:
            r += 1
            ref = where((q, "final"))
            cells(r, [q, *(F(f"SUMPRODUCT(--({ref}={letter(c)}${first - 1}))", tally[q][o]) for c, o in ((3, "예"), (4, "아니오"), (5, TODO)))])
            s.heights[r] = 20
        me, height = quote(s.name), max(8, len(nouls) + 5)
        xml = chart("예/아니오 질문별 건수", (f"{me}!$B${first}:$B${r}", nouls), [(o, f"{me}!${letter(c)}${first}:${letter(c)}${r}", [tally[q][o] for q in nouls], color) for c, o, color in ((3, "예", BAR), (4, "아니오", "C9D0DA"), (5, TODO, HOLD))], stacked=True)
        s.charts.append(((first - 1, 7, first - 1 + height, WIDE), xml, "예/아니오", "; ".join(f"{q}: 예 {tally[q]['예']}건, 아니오 {tally[q]['아니오']}건" for q in nouls)))
        r = max(r, first - 1 + height) + 2

    # 두 질문을 겹쳐 본 표
    if len(d.get("cross") or []) == 2 and results:
        a, b = d["cross"]
        across, palette = options(d["questions"][b]), [BAR, "B7C0CC", "D9833B", "6E7785", "3E8E7E", "A9CDBB", "7C5AA6", "D7BCD5", "C4574F", "8FABE3", "C9A24B", "5B8C5A"]
        if len(across) > 12:  # 긴 목록은 나온 답만. 나머지는 마지막 열에 모인다
            across = [o for o, _ in tally[b].most_common() if o in across]
        colors = {o: "DDE1E7" if o == NONE else palette[i % len(palette)] for i, o in enumerate(across)}
        both = collections.Counter((final[no, a], final[no, b]) for no in results)
        down = sorted((o for o in options(d["questions"][a]) if tally[a][o]), key=lambda o: -tally[a][o])
        if down:
            head(r, f"{a} × {b}", "확인 필요 행은 확정하면 들어감")
            r += 1
            cells(r, [a, *across, "확인 필요 등"], bold=True, bg=SOFT, wrap=True)
            s.heights[r] = max(32, LINE_HEIGHT * max(lines_of(o, 12) for o in across) + 6)
            s.widths |= {c: 12 for c in range(WIDE + 1, len(across) + 4)}
            first, end = r + 1, letter(len(across) + 2)
            for o in down:
                r += 1
                row = [F(f"SUMPRODUCT(EXACT({where((a, 'final'))},$B{r})*EXACT({where((b, 'final'))},{letter(c)}${first - 1}))", both[o, x]) for c, x in enumerate(across, 3)]
                rest = F(f"SUMPRODUCT(--EXACT({where((a, 'final'))},$B{r}))-SUM(C{r}:{end}{r})", tally[a][o] - sum(both[o, x] for x in across))
                cells(r, [o, *row, rest], fmt="#,##0;;–")
                s.heights[r] = 20
            me, height = quote(s.name), max(10, len(down) + 6)
            xml = chart(f"{a}별 {b}", (f"{me}!$B${first}:$B${r}", down), [(x, f"{me}!${letter(c)}${first}:${letter(c)}${r}", [both[o, x] for o in down], colors[x]) for c, x in enumerate(across, 3)], stacked=True)
            s.charts.append(((r + 2, 2, r + 2 + height, WIDE), xml, f"{a} × {b}", f"{a}별로 {b}의 건수를 쌓은 막대"))
            r += height + 4

    head(r, "실행 정보")
    for name, text in (("자료", info["source"]), ("모델", info["model"]), ("실행 시각", dt.datetime.now().strftime("%Y-%m-%d %H:%M")),
                       ("요청과 토큰", f"물은 내용 {info['unique']:,}가지 (같은 내용은 한 번만), 입력 {info['tokens']:,}토큰"),
                       ("비용", f"${info['cost']:.4f} (100만 토큰당 ${info['price']:g} 표준 단가로 계산, 출력은 무료)"),
                       ("가리고 보낸 정보" if d.get("mask") else "그대로 보낸 번호", ", ".join(f"{a} {b}건" for a, b in job.masked.items()) or "없음")):
        r += 1
        s.put(r, 2, name, color=SUB, line=LINE)
        s.merge(r, 3, r, WIDE, text, line=LINE)
        s.heights[r] = 20
    s.landscape, s.one_page = False, r <= 90


def check_question(bk, d, q, items, flips, fake, target):
    """items: [(행, 정답, 답, 무작위로 뽑았나, 걸린 낱말, 낱말을 보지 않은 답)]"""
    quiz, fair, extra = d["questions"][q], [(t, v) for _, t, v, chance, *_ in items if chance], sum(not x[3] for x in items)
    missed = missed_answers(quiz, items)
    items = [x[:3] for x in items]
    n = len(items)
    right = sum(v.text == t for _, t, v in items)
    grid = []  # 기준은 무작위로 뽑은 행으로만 정한다: 일부러 어려운 행을 더 뽑았으면 비율이 틀어진다
    for i in range(10):
        t = 0.5 + i * 0.05
        auto = [(truth, v) for truth, v in fair if not v.held and measure(quiz, v) >= t - 1e-9]
        grid.append((t, len(auto), sum(truth != v.text for truth, v in auto)))
    floor = {"score": SURE, "noul": YES, "choice": AUTO}[quiz["type"]]  # 몇십 행에 맞춰 시작 기준보다 느슨하게 잡지는 않는다
    fine = [g for g in grid if g[1] and g[2] / g[1] <= target and g[0] >= floor - 1e-9]
    best = max(fine, key=lambda g: (g[1], -g[0])) if fine else None
    word = "확신도" if quiz["type"] == "score" else "확률"
    advice, few = [], False
    if best and (best[1] < 20 or upper(best[2], best[1]) > max(0.2, 4 * target)):
        t, m, e = best
        advice.append(f"표본 부족: 기준 {word} {t:.2f}에서 그대로 쓰는 행이 {m}행(틀림 {e})뿐이라 실제 오답률이 {pct(upper(e, m))}일 수도 있습니다. 기준을 추천하지 않습니다. 무작위로 뽑은 정답을 더 받으세요 (label -n {max(60, 2 * len(fair))}).")
        best, few = None, True
    elif best:
        t, m, e = best
        advice.append(f"추천 기준 {word} {t:.2f}: 무작위 {len(fair)}행 중 {m}행({pct(m / len(fair))})을 그대로 쓰고 그중 {e}행이 틀림. {m}행으로 본 값이라 실제 오답률은 {pct(upper(e, m))}까지도 가능. 정의에 "
                      + (f'"yes": {t:.2f}, "no": {1 - t:.2f}' if quiz["type"] == "noul" else f'"auto": {t:.2f}'))
    elif len(fair) < 20:
        few = True
        advice.append(f"표본 부족: 무작위로 뽑아 정답을 적은 행이 {len(fair)}행뿐이라 기준을 추천하지 않습니다.")
    else:
        advice.append(f"어느 기준에서도 그대로 쓰는 행의 오답이 {pct(target)}를 넘습니다. 기준보다 설명을 먼저 고치세요.")
    advice += missed
    if extra:
        advice.append(f"일부러 더 뽑은 {extra}행은 정확도와 엇갈림 표에는 들어가고, 기준값 표에는 들어가지 않습니다.")
    pairs = collections.defaultdict(list)
    for no, truth, v in items:
        if v.text != truth:
            pairs[truth, v.text].append(no)
    texts = dict(zip(options(quiz), [criteria_text(x) for x in quiz["criteria"].values()] if quiz["type"] == "choice" else quiz["criteria"] if quiz["type"] == "score" else [criteria_text((quiz.get("criteria") or {}).get(k)) for k in ("true", "false")]))
    short = lambda o: (lambda t: t if len(t) <= 60 else t[:58] + "…")(criteria_text(texts.get(o)).split("\n")[0]) or "설명 없음"
    todo = "추천 기준을 정의에 적고 쓰기" if best else "정답을 더 받기" if few else "선택지 설명부터 고치기"
    for k, ((truth, said), nos) in enumerate(sorted(pairs.items(), key=lambda x: -len(x[1]))[:3]):
        where = ", ".join(map(str, nos[:6]))
        if k == 0:
            todo = f"‘{truth}’인데 {ro(said)} 답한 {len(nos)}건 살펴보기 ({where}행)"
        if NONE in (truth, said):
            advice.append(f"‘{truth}’인데 {ro(said)} 답함 {len(nos)}건 ({where}행): ‘{quiz['fits']}’ 질문의 true/false 설명에 이런 경우를 적으세요.")
        else:
            advice.append(f"‘{truth}’인데 {ro(said)} 답함 {len(nos)}건 ({where}행): 두 설명에 서로의 경계를 적으세요. 지금은 {truth} = “{short(truth)}”, {said} = “{short(said)}”")
    sure = [no for no, t, v in items if v.text != t and not v.held and measure(quiz, v) >= 0.95]
    if sure:
        todo = f"확률이 높은데 틀린 {len(sure)}건 살펴보기 ({', '.join(map(str, sure[:6]))}행)"
        advice.append(f"{word} 0.95 이상인데 틀린 행 {len(sure)}개({', '.join(map(str, sure[:8]))}행)는 기준을 올려도 걸러지지 않습니다. 설명이 그렇게 읽히는지, 정답 표시가 맞는지 보세요.")
    if flips:
        advice.append(f"선택지 순서를 뒤집으면 답이 바뀌는 행: {', '.join(map(str, flips[:10]))}행. 근거가 약하거나 두 선택지가 겹칩니다.")

    s = bk.sheet(f"점검 {q}")
    seen = [o for o in options(quiz) if any(o in (t, v.text) for _, t, v in items)]
    wide = max(12, 3 + len(seen))
    s.widths = {1: 2, 2: 24, **{c: 12 for c in range(3, wide + 1)}}
    r = banner(s, wide, fake)
    s.merge(r, 2, r, 12, f"{q}: {n}행 중 {right}행 맞음 ({pct(right / n)})", size=16, bold=True)
    s.heights[r] = 34
    r += 1
    for line in advice:
        s.merge(r, 2, r, 12, "· " + line, wrap=True, v="top", color=INK)
        s.heights[r] = LINE_HEIGHT * lines_of(line, 142) + 5
        r += 1
    r += 1
    title = lambda r, t: (s.merge(r, 2, r, 12, t, size=12, bold=True, line=INK), s.heights.__setitem__(r, 24))
    title(r, "기준값을 바꾸면: 낮출수록 사람이 덜 보고, 틀린 답은 더 섞인다")
    r += 1
    for c, x in enumerate((f"{word} 기준", "그대로 쓰는 행", "비율", "그중 틀림", "그중 정확도"), 2):
        s.put(r, c, x, bold=True, bg=SOFT, line="9AA3AF", h="left" if c == 2 else "right", wrap=True)
    s.heights[r] = 32
    first = r + 1
    for t, m, e in grid:
        r += 1
        mine = best and t == best[0]
        for c, (x, fmt) in enumerate(((round(t, 2), "0.00"), (m, "0"), (F(f"C{r}/{len(fair) or 1}", m / (len(fair) or 1)), "0%"), (e, "0"), (F(f'IF(C{r}=0,"",1-E{r}/C{r})', 1 - e / m if m else ""), "0%")), 2):
            s.put(r, c, x, line=LINE, fmt=fmt, h="left" if c == 2 else "right", bold=bool(mine), bg=TINT if mine else None)
    me = quote(s.name)
    s.charts.append(((first - 1, 7, first + 11, 12), chart("기준값별 그대로 쓰는 비율과 정확도", (f"{me}!$B${first}:$B${r}", [f"{g[0]:.2f}" for g in grid]),
                     [("그대로 쓰는 비율", f"{me}!$D${first}:$D${r}", [g[1] / (len(fair) or 1) for g in grid], "9AA3AF"), ("그중 정확도", f"{me}!$F${first}:$F${r}", [1 - g[2] / g[1] if g[1] else None for g in grid], ACCENT)],
                     kind="line", percent=True, x_title=f"{word} 기준"), f"{q} 기준값", "기준값을 올리면 그대로 쓰는 비율은 줄고 정확도는 오른다"))
    r = first + 13
    title(r, "정답과 답이 어디서 엇갈리나 (행 = 사람이 적은 정답, 열 = 모델의 답)")
    r += 1
    s.put(r, 2, "정답 \\ 답", bold=True, bg=SOFT, line="9AA3AF")
    for c, o in enumerate(seen + ["맞힌 비율"], 3):
        s.put(r, c, o, bold=True, bg=SOFT, wrap=True, h="center", line="9AA3AF")
    s.heights[r] = LINE_HEIGHT * max(lines_of(o, 12) for o in seen) + 16
    count = collections.Counter((t, v.text) for _, t, v in items)
    for t in seen:
        r += 1
        whole = sum(count[t, o] for o in seen)
        s.put(r, 2, t, bold=True, line=LINE)
        for c, o in enumerate(seen, 3):
            x = count[t, o]
            s.put(r, c, x or None, h="center", line=LINE, bg=TINT if o == t and x else WARN_BG if x else None, color=WARN if x and o != t else INK, bold=bool(x))
        s.put(r, 3 + len(seen), count[t, t] / whole if whole else "정답 없음", h="center", line=LINE, fmt="0%", color=SUB)
        s.heights[r] = 22
    s.landscape = False
    return dict(q=q, n=n, share=best[1] / len(fair) if best else None, few=few, right=right, best=best, advice=advice, todo=todo, flips=len(flips) if quiz["type"] == "choice" else None, word=word)


def missed_answers(quiz, items):
    """놓치면 안 되는 답마다: 모델이 잡은 것, 낱말 목록이 잡은 것, 둘 다 놓친 것."""
    out = []
    for target in dict.fromkeys([*(quiz.get("watch") or {}), *(quiz.get("words") or {})]):
        real = [x for x in items if x[1] != NONE and reaches(quiz, x[1], target)]
        if not real:
            out.append(f"놓치면 안 되는 답 ‘{target}’: 정답표에 한 행도 없어 확인하지 못했습니다. 이런 행을 찾아 더 넣으세요.")
            continue
        alone = {x[0] for x in real if x[5].why or x[5].text != NONE and reaches(quiz, x[5].text, target)}
        listed = {x[0] for x in real if target in x[4]}
        gone = [x[0] for x in real if x[0] not in alone | listed]
        words = f", 낱말 목록이 {len(listed)}행" if (quiz.get("words") or {}).get(target) else ""
        out.append(f"놓치면 안 되는 답 ‘{target}’ {len(real)}행: 모델이 {len(alone)}행{words}을 잡거나 사람에게 넘김. "
                   + (f"그냥 지나간 행 {len(gone)}개({', '.join(map(str, gone[:10]))}행)" if gone else "그냥 지나간 행 없음")
                   + f". {len(real)}행으로 본 값이라 실제로는 {pct(upper(len(gone), len(real)))}까지 놓칠 수 있음")
        if words and alone ^ listed:
            out.append(f"‘{target}’에서 모델만 잡은 행: {', '.join(map(str, sorted(alone - listed)[:10])) or '없음'}. 낱말만 잡은 행: {', '.join(map(str, sorted(listed - alone)[:10])) or '없음'}")
    return out


def check_front(s, d, brief, wrongs, rows, job, fake, target):
    s.widths = {1: 2, 2: 9, 3: 20, 4: 52, 5: 18, 6: 18, 7: 10, 8: 18, 9: 10, 10: 16}
    r = banner(s, 10, fake)
    s.merge(r, 2, r, 10, f"{d['title']}: 믿고 써도 되는지 점검", size=16, bold=True)
    s.heights[r] = 34
    r += 1
    s.merge(r, 2, r, 10, f"사람이 정답을 적은 행으로 확인했습니다. 추천 기준은 그대로 쓰는 답의 오답을 {pct(target)} 이하로 두는 가장 낮은 값입니다. 설명을 고쳤다면 다른 행으로 한 번 더 확인하세요. 행 번호는 원본 자료의 행입니다.", color=SUB, wrap=True)
    s.heights[r] = 36
    r += 2
    for c, x in enumerate(("정답 수", "질문", "가장 먼저 할 일", "정확도", "추천 기준", "", "그대로 쓰는 비율", "", "순서에 흔들림"), 2):
        s.put(r, c, x, bold=True, bg=SOFT, line="9AA3AF", h="left")
    for b in brief:
        r += 1
        todo, best = b["todo"], b["best"]
        for c, (x, fmt) in enumerate(((b["n"], "0"), (b["q"], None), (todo, None), (b["right"] / b["n"], "0%"), (f"{b['word']} {best[0]:.2f}" if best else "표본 부족" if b["few"] else "설명부터", None), (None, None),
                                      (b["share"], "0%"), (None, None), (f"{b['flips']}행" if b["flips"] is not None else SKIP, None)), 2):
            s.put(r, c, x, line=LINE, fmt=fmt, wrap=c == 4, v="top", bold=c in (3, 5), h="left")
        s.heights[r] = LINE_HEIGHT * lines_of(todo, 52) + 4
    r += 2
    s.merge(r, 2, r, 10, f"틀린 답 {len(wrongs)}건" + (" (확률이 높은데 틀린 것부터)" if wrongs else ""), size=12, bold=True, line=INK)
    r += 1
    for c, x in enumerate(("행", "질문", "내용", "정답", "모델의 답", "확률", "2순위", "확률", "기준에 걸렸나"), 2):
        s.put(r, c, x, bold=True, bg=SOFT, line="9AA3AF", h="left")
    for q, no, truth, v in sorted(wrongs, key=lambda x: (x[3].why is not None, -x[3].p)):
        r += 1
        text = " / ".join(as_text(rows[no][c]) for c in job.send if rows[no].get(c) is not None)[:300]
        for c, x in enumerate((no, q, text, truth, v.text, v.p, v.second, v.p2, "사람이 봄" if v.why else "그대로 나감"), 2):
            s.put(r, c, x, line=LINE, wrap=c in (3, 4, 5, 6, 8), v="top", fmt="0%" if c in (7, 9) else None, h="left", color=BAD if c == 10 and not v.why else INK)
        s.heights[r] = LINE_HEIGHT * max(lines_of(text, 52), lines_of(truth, 18), lines_of(v.text, 18), lines_of(q, 20)) + 4
