"""정의 파일(질문과 기준)을 읽고, 모델의 답을 ‘그대로 쓸 것’과 ‘사람이 볼 것’으로 가른다."""
import datetime as dt
import json
import math
import os
import pathlib
import re
import sys

MODEL = "jev-latest"
YES, NO, AUTO, SURE = 0.7, 0.3, 0.8, 0.5   # 예/아니오, 선택지 확률, 점수 확신도의 시작 기준
NONE, TODO, SKIP = "해당 없음", "확인 필요", "–"
OK, REVIEW, DONE, FAIL = "기준 이상", "사람 확인", "확인 완료", "실패"
QUESTION_KEYS = {"type", "instructions", "criteria", "names", "auto", "hold", "fits", "watch", "when", "yes", "no", "label", "words"}
TOP_KEYS = {"title", "notice", "model", "send", "images", "id", "context", "mask", "questions", "cross", "sum", "total"}


def say(*a):
    try:
        print(*a, flush=True)
    except BrokenPipeError:  # | head로 끊겨도 결과 파일은 끝까지 쓴다
        sys.stdout = open(os.devnull, "w")


def pct(p):
    return f"{p * 100:.0f}%"


def ro(word):
    """‘배송’으로, ‘상품 안내’로"""
    last = ord(word[-1]) - 0xAC00 if word else -1
    return f"‘{word}’" + ("으로" if 0 <= last < 11172 and last % 28 not in (0, 8) else "로")


def tidy(name):
    return " ".join(str(name).split())


def as_text(v):
    """보낼 때, 정답표에 적을 때, 화면에 보일 때 모두 이 글자를 쓴다."""
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M" if v.hour or v.minute else "%Y-%m-%d")
    if isinstance(v, dt.time):
        return v.strftime("%H:%M")
    return "예" if v is True else "아니오" if v is False else f"{v:.15g}" if isinstance(v, float) else str(v)


def filled(v):
    """0도 적은 값이다."""
    return v is not None and as_text(v).strip() != ""


def won(v):
    r"""286,000 · ₩5,000 · 1,500원 · (3,000) · △200 → 수 (W와 \는 CP949로 저장된 원 기호). 숫자가 아니면 None."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    text = re.sub(r"[\s,₩￦원\\]|KRW|W(?=\d)", "", as_text(v) if v is not None else "")
    m = re.fullmatch(r"(\()?([-−△▲+])?(\d+(?:\.\d+)?)(\))?", text)
    if not m or bool(m[1]) != bool(m[4]):
        return None
    n = float(m[3]) if "." in m[3] else int(m[3])
    return -n if m[1] or m[2] in tuple("-−△▲") else n


def criteria_text(v):
    if isinstance(v, dict):
        return "\n".join(f"{k}: {', '.join(map(str, x)) if isinstance(x, list) else x}" for k, x in v.items())
    return "" if v is None else ", ".join(map(str, v)) if isinstance(v, list) else str(v)


def load_definition(path):
    try:
        d = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        sys.exit(f"정의 파일의 JSON이 {e.lineno}번째 줄에서 깨졌습니다: {e.msg}")
    if not isinstance(d, dict) or not isinstance(d.get("questions"), dict) or not all(isinstance(q, dict) for q in d["questions"].values()):
        sys.exit('정의 파일은 {"send": […], "questions": {"질문 이름": {"type": …}}} 모양이어야 합니다 (references/definition.md).')
    wrong, qs = [], d["questions"]
    if not qs:
        wrong.append("questions에 질문이 없습니다.")
    for name, q in qs.items():
        kind, c = q.get("type"), q.get("criteria")
        if kind not in ("choice", "score", "noul"):
            wrong.append(f"‘{name}’의 type은 choice, score, noul 중 하나여야 합니다 (지금: {kind}).")
        elif kind == "choice" and not (isinstance(c, dict) and 1 <= len(c) <= 255):
            wrong.append(f"‘{name}’의 criteria는 {{선택지: 설명}} 1~255개여야 합니다.")
        elif kind == "score" and not (isinstance(c, list) and 2 <= len(c) <= 10):
            wrong.append(f"‘{name}’의 criteria는 낮은 단계부터 적은 설명 2~10개의 목록이어야 합니다.")
        elif kind == "noul" and not isinstance(c or {}, dict):
            wrong.append(f'‘{name}’의 criteria는 {{"true": …, "false": …}}여야 합니다.')
        for field in ("watch", "when", "words"):
            if not isinstance(q.get(field) or {}, dict):
                wrong.append(f"‘{name}’의 {field}는 {{이름: 값}} 모양이어야 합니다.")
        if q.get("fits") and qs.get(q["fits"], {}).get("type") != "noul":
            wrong.append(f"‘{name}’의 fits가 가리키는 ‘{q['fits']}’가 noul 질문이 아닙니다.")
        for other in q["when"] if isinstance(q.get("when"), dict) else ():
            if other not in qs:
                wrong.append(f"‘{name}’의 when이 가리키는 ‘{other}’ 질문이 없습니다.")
    for need in (d.get("cross") or []) + list((d.get("total") or {}).get("weights") or {}):
        if need not in qs:
            wrong.append(f"cross/total에 적힌 ‘{need}’ 질문이 없습니다.")
    for need in (d.get("total") or {}).get("weights") or {}:
        if qs.get(need, {}).get("type") == "choice":
            wrong.append(f"total에는 score와 noul만 넣을 수 있습니다 (‘{need}’는 choice).")
    if wrong:
        sys.exit("정의 파일을 고쳐야 합니다:\n- " + "\n- ".join(wrong))
    for unknown in set(d) - TOP_KEYS:
        say(f"참고: 정의의 {unknown}은(는) 쓰지 않는 항목입니다.")
    for name, q in qs.items():
        if q["type"] == "score":
            given = q.get("names") or []
            if given and len(given) != len(q["criteria"]):
                say(f"참고: ‘{name}’의 names가 {len(given)}개라 단계 {len(q['criteria'])}개와 맞지 않아 쓰지 않았습니다.")
            q["names"] = given if len(given) == len(q["criteria"]) else [f"{i}단계 {criteria_text(v)[:12]}" for i, v in enumerate(q["criteria"])]
    for name, q in qs.items():
        for unknown in set(q) - QUESTION_KEYS:
            say(f"참고: ‘{name}’의 {unknown}은(는) 쓰지 않는 항목입니다.")
        match = lambda field, of, value: normal(of, value) or say(f"참고: ‘{name}’의 {field}에 적은 ‘{value}’은(는) 답 이름에 없어 쓰지 않습니다. 있는 답: {', '.join(options(of)[:12])}")
        listed = lambda v: v if isinstance(v, list) else [v]
        if q.get("hold"):
            q["hold"] = [x for v in listed(q["hold"]) if (x := match("hold", q, v))]
        if isinstance(q.get("auto"), dict):
            q["auto"] = {x: v for k, v in q["auto"].items() if (x := k if k == "*" else match("auto", q, k))}
        for field in ("watch", "words"):
            if q.get(field):
                q[field] = {x: v for k, v in q[field].items() if (x := match(field, q, k))}
        if q.get("words"):
            q["words"] = {k: [str(w) for w in listed(v)] for k, v in q["words"].items()}
        if q.get("when"):
            q["when"] = {k: good for k, v in q["when"].items() if (good := [x for y in listed(v) if (x := match("when", qs[k], y))])}
        if q["type"] == "choice" and not (q.get("fits") or q.get("hold") or any(re.search(r"기타|그 ?외|그 ?밖|없음|모름|보류|불명|other|none|unknown", o, re.I) for o in q["criteria"])):
            say(f"참고: ‘{name}’ 질문은 맞는 선택지가 없어도 하나를 고릅니다. 그런 행을 가려내려면 references/guide.md의 ‘빠져나갈 답’을 보세요.")
    d.setdefault("title", pathlib.Path(path).stem)
    d["model"] = d.get("model") or MODEL
    d["companions"] = {q["fits"] for q in qs.values() if q.get("fits")}
    d["shown"] = [n for n in qs if n not in d["companions"]]
    return d


def options(q):
    """사람이 고를 수 있는 답."""
    if q["type"] == "noul":
        return ["예", "아니오"]
    return list(q["criteria"]) + ([NONE] if q.get("fits") else []) if q["type"] == "choice" else list(q["names"])


class Verdict:
    """질문 하나의 답: 1순위와 2순위, 확률, 사람이 봐야 하면 그 이유(why)."""
    text = second = p = p2 = why = conf = score = None
    skip = held = False
    found = False  # 놓치면 안 되는 답을 모델이 자신 있게 골랐다: 답은 그대로 보이고, 사람이 먼저 본다
    watched = 0


def threshold(q, option):
    auto = q.get("auto", SURE if q["type"] == "score" else AUTO)
    return auto.get(option, auto.get("*", AUTO)) if isinstance(auto, dict) else auto


def reaches(q, answer, target):
    """answer가 target인가. 점수는 그 단계 이상이면 된다."""
    return q["names"].index(answer) >= q["names"].index(target) if q["type"] == "score" else answer == target


def spotted(q, text):
    """낱말 목록에 걸린 {답: 낱말}."""
    return {target: hit for target, words in (q.get("words") or {}).items() if (hit := next((w for w in words if w in text), None))}


def judge(d, answers, text=""):
    """text: 보낸 글. 낱말 목록(words)이 있으면 모델의 답과 견준다."""
    out = {}
    for name in d["questions"]:
        q, a, v = d["questions"][name], answers[name], Verdict()
        out[name] = v
        if q["type"] == "noul":
            p, yes, no = a["noul"], q.get("yes", YES), q.get("no", NO)
            v.text, v.p, v.score = ("예", p, p) if p >= 0.5 else ("아니오", 1 - p, p)
            v.second, v.p2 = "아니오" if v.text == "예" else "예", 1 - v.p
            if no < p < yes:
                v.why = f"예 {pct(p)}: 예로 볼 기준 {pct(yes)}에 못 미침" if p > 0.6 else f"예 {pct(p)}: 아니오로 볼 기준 {pct(no)}보다 큼" if p < 0.4 else f"예/아니오가 갈림 (예 {pct(p)})"
        else:
            names = list(q["criteria"]) if q["type"] == "choice" else q["names"]
            ps = [a["probabilities"].get(k, 0) for k in (names if q["type"] == "choice" else map(str, range(len(names))))]
            order = sorted(range(len(ps)), key=lambda i: -ps[i])
            if q["type"] == "choice":
                order.sort(key=lambda i: names[i] != a["choice"])
            v.text, v.p, v.conf = names[order[0]], ps[order[0]], a.get("confidence")
            if len(order) > 1:
                v.second, v.p2 = names[order[1]], ps[order[1]]
            limit = threshold(q, v.text)
            if q["type"] == "score":
                v.score = a["score"]
                if v.conf < limit:
                    v.why = f"단계가 갈림 ({v.text} {pct(v.p)}, {v.second} {pct(v.p2)}; 확신도 {v.conf:.2f} < {limit:g})"
            elif v.p < limit:
                v.why = f"1·2순위가 비슷함 ({v.text} {pct(v.p)}, {v.second} {pct(v.p2)})" if v.second and v.p - v.p2 < 0.2 else f"확률 {pct(v.p) if pct(v.p) != pct(limit) else f'{v.p * 100:.1f}%'} < 기준 {pct(limit)}"
            if v.text in (q.get("hold") or []):
                v.why, v.held = f"{ro(v.text)} 답함", True
            if q.get("fits"):
                fit = answers[q["fits"]]["noul"]
                if fit <= d["questions"][q["fits"]].get("no", NO):
                    v.second, v.p2, v.text, v.p, v.why, v.held = v.text, v.p * fit, NONE, 1 - fit, None, False
                elif fit < d["questions"][q["fits"]].get("yes", YES):
                    v.why, v.held = f"맞는 선택지가 있는지 불확실 ({pct(fit)})", True
        for target, limit in (q.get("watch") or {}).items():
            if q["type"] == "score":
                watched, label = sum(ps[q["names"].index(target):]), f"{target} 이상"
            else:
                watched, label = a["probabilities"].get(target, 0) if q["type"] == "choice" else p if target == "예" else 1 - p, target
            if watched >= limit:
                v.found = v.text != NONE and reaches(q, v.text, target) and (v.why is None or v.found)
                v.why, v.held, v.watched = f"먼저 볼 답: {label} {pct(watched)}" if v.found else f"놓치면 안 되는 답: {label} {pct(watched)} (기준 {pct(limit)})", True, watched
        for target, hit in spotted(q, text).items():
            if not v.why and not (v.text != NONE and reaches(q, v.text, target)):
                v.why, v.held, v.watched = f"글에 ‘{hit}’ 있음, 모델의 답은 {v.text} ({pct(v.p)})", True, 0.01
    for name in d["shown"]:
        for other, values in (d["questions"][name].get("when") or {}).items():
            gate = out.get(other)
            if gate and gate.text not in values and not gate.why:  # 앞 답을 사람이 볼 행이면 이 답도 보여 준다
                out[name].skip, out[name].why = True, None
    return out


def normal(q, value):
    """사람이 적은 정답 → 우리 답의 이름. 모르는 값이면 None."""
    text = as_text(value).strip()
    if text in options(q):
        return text
    if q["type"] == "noul":
        low = text.lower()
        return "예" if low in ("예", "네", "y", "yes", "1", "true", "o", "해당", "맞음") else "아니오" if low in ("아니오", "아니요", "n", "no", "0", "false", "x", "미해당", "아님") else None
    if q["type"] == "score" and re.fullmatch(r"\d", text) and text not in q["names"] and int(text) < len(q["names"]):
        return q["names"][int(text)]
    return next((o for o in options(q) if tidy(o) == tidy(text)), None)


def upper(wrong, n):
    """n건 중 wrong건 틀렸을 때 실제 오답률이 가질 수 있는 위쪽 값 (윌슨 95%)."""
    z, p = 1.96, wrong / n
    return min(1.0, (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n))


def measure(q, v):
    return v.conf if q["type"] == "score" and v.conf is not None else v.p
