#!/usr/bin/env python3
"""파일의 모든 행을 TypeSafe로 분류·채점하고, 팀이 바로 쓰는 엑셀로 돌려준다. 표준 라이브러리만 쓴다.

  classify.py connect                         키가 되는지 한 건으로 확인
  classify.py estimate 자료 정의.json            보내는 내용 한 건과 예상 비용 (호출하지 않음)
  classify.py run      자료 정의.json -o 결과.xlsx   분류. 끊기면 같은 명령으로 이어서, 기준만 바꾸면 다시 묻지 않음
  classify.py label    자료 정의.json -n 40        사람이 정답을 적을 표
  classify.py check    정답표 정의.json            정확도, 헷갈리는 선택지, 기준값별 효과

자료: .xlsx .csv .tsv .jsonl .json 또는 글(.txt .md .eml)·사진(.png .jpg …) 폴더. 정의 파일: references/definition.md
"""
import argparse
import base64
import collections
import concurrent.futures as cf
import csv
import email
import email.policy
import hashlib
import io
import json
import math
import os
import pathlib
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import standin_server
from questions import *
from report import *
from xlsx_lite import read, sheet_names

URL = "https://api.typesafe.ai"
PRICE = 0.042          # 입력 100만 토큰당 달러, 표준 단가. 출력은 무료 (https://docs.typesafe.ai/models.md)
UNREAD, WHY_PICKED = "읽지 못함", "뽑은 까닭"
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif", ".bmp", ".tif", ".tiff"}


# ── 자료 읽기 ─────────────────────────────────────────────────────────────────────────────────────────

class Table:
    def __init__(self, columns, rows, formats=None, folder=None, kind="table"):
        self.columns, self.rows, self.formats, self.folder, self.kind = columns, rows, formats or {}, folder, kind


def decode(raw):
    for enc in (["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else []) + ["utf-8-sig", "cp949"]:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace")


def as_written(rows):
    """CSV의 열은 모든 칸이 적힌 글자 그대로 되돌아올 때만 숫자로 바꾼다. 12.10, 007, 1,500이 섞인 열은 글자로 둔다."""
    keep = {c for row in rows for c, v in row.items() if not re.fullmatch(r"(?!-0$)-?(0|[1-9]\d{0,10})(\.\d{0,5}[1-9])?", v)}
    return [{c: v if c in keep else float(v) if "." in v else int(v) for c, v in row.items()} for row in rows]


def load_json(p, lines):
    """깨진 줄이나 다른 모양은 멈추지 않고 실패한 행으로 남긴다."""
    text, items = decode(p.read_bytes()), []
    if lines:
        for n, line in enumerate(text.splitlines(), 1):
            if line.strip():
                try:
                    items.append((n, json.loads(line)))
                except ValueError:
                    items.append((n, {UNREAD: f"{n}번째 줄의 JSON이 깨짐"}))
    else:
        try:
            whole = json.loads(text)
        except ValueError as e:
            sys.exit(f"{p.name}의 JSON이 깨졌습니다: {e}")
        if isinstance(whole, dict):  # {"rows": […]}처럼 한 겹 싸인 목록
            whole = next((v for v in whole.values() if isinstance(v, list) and v), [whole])
        items = list(enumerate(whole if isinstance(whole, list) else [whole], 1))

    def plain(v):
        if isinstance(v, float) and not math.isfinite(v):  # NaN, Infinity는 빈칸
            return None
        if isinstance(v, (dict, list)):
            return json.dumps(v, ensure_ascii=False)
        return str(v) if type(v) is int and abs(v) >= 10 ** 15 else v

    rows = [(n, {tidy(k): plain(v) for k, v in (item if isinstance(item, dict) else {"내용": item}).items()}) for n, item in items]
    if not rows:
        sys.exit(f"빈 파일입니다: {p}")
    return Table(list(dict.fromkeys(k for _, row in rows for k in row)), rows, folder=p.parent)


def load(path, want=(), sheet=None):
    """want에 있는 열 이름이 모두 든 첫 행을 제목 행으로 본다: 위에 표 제목이나 결재란이 있어도 된다."""
    p = pathlib.Path(path)
    if p.is_dir():
        return load_folder(p)
    if not p.exists():
        sys.exit(f"자료 파일이 없습니다: {p}")
    ext, formats = p.suffix.lower(), {}
    if ext in (".jsonl", ".json", ".ndjson"):
        return load_json(p, ext != ".json")
    if ext in (".xlsx", ".xlsm"):
        try:
            grid, formats, blank, hidden = read(p, sheet)
            if blank:
                say(f"참고: 수식 {blank}칸에 저장된 계산 결과가 없어 빈칸으로 읽었습니다. 엑셀에서 열어 저장하거나 값으로 바꾼 뒤 넣으세요.")
            if hidden:
                say(f"참고: 숨기거나 필터로 가린 행 {hidden}개도 함께 다룹니다.")
        except ValueError as e:
            sys.exit(str(e))
    elif ext == ".xls":
        sys.exit("옛 .xls 형식입니다. .xlsx로 저장한 뒤 다시 실행하세요.")
    else:
        text = decode(p.read_bytes())
        csv.field_size_limit(2 ** 31 - 1)
        top = text.split("\n", 10)[:10]  # 첫 줄은 표 제목일 수 있다
        cut = max("\t,;|", key=lambda ch: max(line.count(ch) for line in top)) if ext != ".tsv" else "\t"
        grid = [(i, {c: v.strip() for c, v in enumerate(row, 1) if v.strip()}) for i, row in enumerate(csv.reader(io.StringIO(text, newline=""), delimiter=cut), 1)]
    grid = [(n, cells) for n, cells in grid if cells]
    if not grid:
        sys.exit(f"빈 파일입니다: {p}")
    want = {tidy(w) for w in want}
    score = lambda cells: len(want & {tidy(v) for v in cells.values()})
    at = max(range(min(30, len(grid))), key=lambda i: (score(grid[i][1]), -i))
    head, used, columns = grid[at][1], set().union(*(c for _, c in grid[at:])), {}
    for c in sorted(used):
        name = base = tidy(head.get(c, "")) or f"열 {letter(c)}"
        n = 1
        while name in columns.values():
            n += 1
            name = f"{base} ({n})"
        columns[c] = name
    body = [{columns[c]: v for c, v in cells.items()} for _, cells in grid[at + 1:]]
    rows = list(zip((n for n, _ in grid[at + 1:]), body if ext in (".xlsx", ".xlsm") else as_written(body)))
    return Table(list(columns.values()), rows, {columns[c]: f for c, f in formats.items() if c in columns}, p.parent)


def load_folder(p):
    rows, columns = [], ["파일"]
    for f in sorted(x for x in p.rglob("*") if x.is_file() and not any(part.startswith(".") for part in x.relative_to(p).parts)):
        row, ext = {"파일": str(f.relative_to(p))}, f.suffix.lower()
        if ext in IMAGES:
            row["사진"] = str(f.relative_to(p))
        elif ext == ".eml":
            m = email.message_from_bytes(f.read_bytes(), policy=email.policy.default)
            body = m.get_body(("plain", "html"))
            text = body.get_content() if body else ""
            if body and body.get_content_type() == "text/html":
                text = re.sub(r"(?is)<(style|script).*?</\1>|<[^>]+>", " ", text)
            row |= {"제목": str(m["subject"] or ""), "보낸사람": str(m["from"] or ""), "받은날짜": str(m["date"] or ""), "내용": re.sub(r"[ \t]+", " ", text).strip(),
                    "첨부": ", ".join(a.get_filename() or "이름 없음" for a in m.iter_attachments())}
        elif ext in (".txt", ".md", ".html", ".htm", ".csv", ".json", ".log"):
            row["내용"] = decode(f.read_bytes()).strip()
        else:
            row[UNREAD] = f"{ext or '확장자 없는'} 파일은 글이나 사진으로 바꾼 뒤 넣으세요"
        columns += [k for k in row if k not in columns]
        rows.append((len(rows) + 1, row))
    if not rows:
        sys.exit(f"폴더에 파일이 없습니다: {p}")
    return Table(columns, rows, folder=p, kind="folder")


# ── 보낼 내용 ─────────────────────────────────────────────────────────────────────────────────────────

def luhn(digits):
    return sum(d if i % 2 == 0 else d * 2 - 9 * (d > 4) for i, d in enumerate(map(int, reversed(digits)))) % 10 == 0


MASKS = [
    ("이메일", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), None),
    ("주민등록번호", re.compile(r"(?<!\d)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])[- ]?[1-8]\d{6}(?!\d)"), None),
    ("카드번호", re.compile(r"(?<!\d)\d(?:[ -]?\d){14,15}(?!\d)"), lambda t: luhn(re.sub(r"\D", "", t))),
    ("전화번호", re.compile(r"(?<!\d)(?:\+82[- ]?|0)(?:1[016-9]|2|[3-6][1-5]|50\d|[78]0)[-. )]*\d{3,4}[-. ]?\d{4}(?!\d)"), None),
]


def mask(text, count):
    for name, pattern, test in MASKS:
        def hide(m):
            if test and not test(m[0]):
                return m[0]
            count[name] += 1
            return f"[{name}]"
        text = pattern.sub(hide, text)
    return text


class Job:
    """정의 + 자료 → 행마다 보낼 요청."""

    def __init__(self, d, table, url):
        self.d, self.table, self.url = d, table, url
        self.images = [tidy(c) for c in d.get("images") or (["사진"] if "사진" in table.columns and table.kind == "folder" else [])]
        send = d.get("send") or ([c for c in ("제목", "보낸사람", "내용", "사진") if c in table.columns] if table.kind == "folder" else [])
        send = [send] if isinstance(send, str) else send
        self.send = [tidy(c) for c in send]
        if not self.send:
            sys.exit("정의의 send에 보낼 열 이름을 적으세요. 적은 열만 회사 밖으로 나갑니다.\n이 파일의 열: " + ", ".join(table.columns))
        self.labels = {}
        for name in d["shown"]:
            given = d["questions"][name].get("label")
            if given and tidy(given) not in table.columns:
                say(f"참고: ‘{name}’의 label ‘{given}’ 열이 자료에 없습니다.")
            for c in (given, f"정답_{name}", "정답" if len(d["shown"]) == 1 else None):
                if c and tidy(c) in table.columns:
                    self.labels[name] = tidy(c)
                    break
        leak = [c for c in self.send if c in self.labels.values()]
        if leak:
            say(f"참고: 정답 열({', '.join(leak)})은 보내지 않습니다. 답을 알려 주는 셈이 됩니다.")
            self.send = [c for c in self.send if c not in leak]
        lost = [c for c in dict.fromkeys(self.send + self.images) if c not in table.columns]
        if table.kind == "folder":  # 폴더에는 글만, 또는 사진만 있을 수 있다
            self.send = [c for c in self.send if c in table.columns]
        elif lost:
            sys.exit(f"자료에 없는 열입니다: {', '.join(lost)}\n이 파일의 열: {', '.join(table.columns)}")
        for field in ("id", "sum"):
            if d.get(field) and tidy(d[field]) not in table.columns:
                say(f"참고: {field}에 적은 ‘{d[field]}’ 열이 자료에 없어 쓰지 않습니다. 이 파일의 열: {', '.join(table.columns)}")
        self.asked = {n: {k: v for k, v in q.items() if k in ("type", "instructions", "criteria")} for n, q in d["questions"].items()}
        self.masked = collections.Counter()
        self.states, self.keys, self.marks, self.bad = {}, {}, {}, {}
        for no, row in table.rows:
            state, pics = self.state(row)
            if row.get(UNREAD):
                self.bad[no] = row[UNREAD]
            elif not state:
                self.bad[no] = "보낼 내용이 비어 있음"
            else:
                lost = [c for c, f in pics.items() if not f.is_file()]
                if lost:
                    self.bad[no] = "사진 파일이 없음: " + ", ".join(as_text(row[c]) for c in lost)
                else:
                    self.states[no], self.keys[no] = (state, pics), self.key(state, pics)
                    self.marks[no] = hashlib.sha256(json.dumps([state, [str(f) for f in pics.values()]], ensure_ascii=False).encode()).hexdigest()[:12]

    def state(self, row):
        state, pics = {}, {}
        for c in dict.fromkeys(self.send + self.images):
            v = row.get(c)
            if v is None or not as_text(v).strip():
                continue
            if c in self.images:
                pics[c] = (self.table.folder or pathlib.Path()) / as_text(v)
                state[c] = c
            else:
                hidden = mask(as_text(v), self.masked)  # mask가 아니어도 몇 건 나가는지 세어 알린다
                state[c] = hidden if self.d.get("mask") else as_text(v)
        return ({**(self.d.get("context") or {}), **state} if state else {}), pics

    def text(self, no):
        return "\n".join(as_text(self.states[no][0][c]) for c in self.send if c in self.states[no][0])

    def key(self, state, pics, asked=None):
        shas = {c: hashlib.sha256(f.read_bytes()).hexdigest() for c, f in pics.items()}
        return hashlib.sha256(json.dumps([self.url, self.d["model"], {**state, **shas}, asked or self.asked], ensure_ascii=False).encode()).hexdigest()

    def body(self, no, asked=None):
        state, pics = self.states[no]
        out = {"model": self.d["model"], "state": dict(state), "questions": asked or self.asked}
        for c, f in pics.items():
            data, kind = picture(f)
            ref = "img-" + hashlib.sha256(data).hexdigest()[:32]
            out["state"][c] = ref
            out.setdefault("assets", {})[ref] = {"type": "image", "format": kind, "data_base64": base64.b64encode(data).decode()}
        return out


def picture(f):
    """PNG/JPEG, 각 변 280~1568픽셀만 받는다. 벗어나면 ImageMagick으로 맞추고, 없으면 그대로 보내 서버의 답을 듣는다."""
    data = f.read_bytes()
    size = standin_server.image_size(data)
    turned = b"Exif\0\0" in data[:4096]  # 회전 표시가 있을 수 있는 사진은 똑바로 세워 보낸다
    if size and 280 <= min(size) and max(size) <= 1568 and not turned:
        return data, "png" if data[:4] == b"\x89PNG" else "jpg"
    tool = shutil.which("magick") or shutil.which("convert")
    if tool:
        convert = lambda src, raw, *how: subprocess.run([tool, src, "-auto-orient", *how, "-background", "white", "-flatten", "-interlace", "none", "-strip", "-quality", "90", "jpg:-"], input=raw, capture_output=True, timeout=60).stdout
        out = convert(f"{f}[0]", None, "-resize", "1568x1568>")
        now = standin_server.image_size(out)
        if now and min(now) < 280:  # 작은 사진은 흰 여백을 둘러 최소 크기를 채운다
            out = convert("jpg:-", out, "-background", "white", "-gravity", "center", "-extent", f"{max(now[0], 280)}x{max(now[1], 280)}")
        if now and out:
            return out, "jpg"
    if size is None:
        raise Refused("사진을 읽지 못함: PNG나 JPEG로 다시 저장해 보세요")
    return data, "png" if data[:4] == b"\x89PNG" else "jpg"


# ── 호출 ─────────────────────────────────────────────────────────────────────────────────────────────

class Refused(Exception):
    """이 행은 다시 보내도 같은 결과."""


class Halt(Exception):
    """어느 행을 보내도 같은 결과: 남은 행은 보내지 않는다."""


WHY = {401: "API 키가 없거나 틀림 (401)", 402: "결제 문제 (402)", 403: "이 키로는 쓸 수 없음 (403)", 404: "주소가 틀림 (404)", 413: "요청이 너무 큼 (413): 글이나 사진을 줄이세요", 400: "서버가 이 요청을 받지 않음 (400)",
       422: "정의 파일의 질문 모양이 틀림 (422)", 429: "호출 한도 초과 (429)"}


class Client:
    def __init__(self, url, key, timeout=60, tries=7):
        self.url, self.key, self.timeout, self.tries = url.rstrip("/") + "/v1/systemone", key, timeout, tries
        self.stop, self.lock, self.until, self.halt, self.streak, self.patience, self.same = threading.Event(), threading.Lock(), 0.0, None, 0, 5, collections.Counter()

    def ask(self, body):
        data, headers = json.dumps(body, ensure_ascii=False, allow_nan=False).encode(), {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "typesafe-batch/1"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        if body.get("assets"):
            headers["TypeSafe-Danger-Zone-Images"] = "true"
        why, turn, limited = "", 0, 0
        while turn < self.tries:
            while (wait := self.until - time.monotonic()) > 0 and not self.stop.wait(min(wait, 1)):
                pass
            if self.stop.is_set() or self.halt:
                raise Halt(self.halt or "중단해서 보내지 않음")
            pause = min(30, 0.5 * 2 ** turn) * random.uniform(0.75, 1.25)
            turn += 1
            try:
                with urllib.request.urlopen(urllib.request.Request(self.url, data, headers), timeout=self.timeout) as r:
                    out = json.load(r)
                if wrong := verify(body["questions"], out):  # 다시 물어도 같은 모양이고 그때마다 돈이 든다
                    self.refuse(wrong)
                self.streak, self.patience, self.same = 0, 20, None
                return out
            except urllib.error.HTTPError as e:
                detail = read_error(e)
                if e.code == 400 and "max_tokens_exceeded" in detail and "TypeSafe-Danger-Zone-Long-Context" not in headers:
                    headers["TypeSafe-Danger-Zone-Long-Context"] = "true"  # 같은 단가로 한도만 262k 토큰으로 올린다
                    turn -= 1
                    continue
                why = f"{WHY.get(e.code, f'서버 오류 ({e.code})')}{': ' + detail if detail else ''}"
                if "max_tokens_exceeded" in detail:
                    why = "글이 모델이 한 번에 읽는 길이(약 26만 토큰)를 넘음: 나누거나 필요한 부분만 넣으세요"
                if e.code in (401, 402, 403, 404, 422):
                    self.halt = why
                    raise Halt(why)
                if e.code not in (408, 425, 429) and e.code < 500:
                    self.refuse(why)
                try:
                    ms, s = e.headers.get("retry-after-ms"), e.headers.get("retry-after")
                    pause = max(0.0, min(120.0, float(ms) / 1000 if ms else float(s))) if ms or s else pause
                except ValueError:
                    pass
                if e.code == 429:  # 모든 작업자가 함께 쉰다
                    self.until = max(self.until, time.monotonic() + pause)
                    limited += 1
                    if limited <= 60:  # 붐비는 것은 이 행의 잘못이 아니다: 시도 횟수에서 빼고, 한꺼번에 다시 몰리지 않게 흩어져 보낸다
                        turn -= 1
                        self.stop.wait(pause + random.uniform(0, min(10, 1.5 * limited)))
                        continue
            except (OSError, ValueError) as e:  # 연결 끊김, 시간 초과, JSON이 아닌 응답, 빠진 답
                slow = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
                why = f"응답이 {self.timeout:g}초를 넘김" if slow else f"응답을 받지 못함: {getattr(e, 'reason', None) or e or type(e).__name__}"
            if turn < self.tries:
                self.stop.wait(pause)
        with self.lock:
            self.streak += 1
            if self.streak >= self.patience:  # 서버가 계속 답하지 않으면 남은 행을 붙들고 있지 않는다
                self.halt = f"연속 {self.streak}건이 실패해 남은 행은 보내지 않음. 마지막 이유: {why}"
        raise Refused(f"{self.tries}번 시도: {why}")


    def refuse(self, why):
        """이 행만의 문제로 보고 넘어간다. 한 건도 성공하지 못한 채 같은 이유가 10번 쌓이면 모든 행의 문제로 본다."""
        with self.lock:
            if self.same is not None:
                self.same[why] += 1
                if self.same[why] >= 10:
                    self.halt = f"처음 10건이 모두 같은 이유로 거절되어 남은 행은 보내지 않음: {why}"
        raise Refused(why)


def read_error(e):
    try:
        detail = json.loads(e.read(100_000)).get("detail", "")
        if isinstance(detail, list):
            detail = "; ".join(f"{'.'.join(map(str, x.get('loc', [])))} {x.get('msg', '')}" for x in detail[:3])
        elif isinstance(detail, dict):
            detail = " ".join(str(v) for v in detail.values())
        return str(detail)[:300]
    except (ValueError, OSError, AttributeError):
        return ""


def verify(asked, out):
    """쓸 수 없는 답이면 그 이유. 모르는 항목이 더 있는 것은 괜찮다."""
    answers = out.get("answers") if isinstance(out, dict) else None
    for name, q in asked.items():
        a = answers.get(name) if isinstance(answers, dict) else None
        ok = isinstance(a, dict) and a.get("type") == q["type"]
        if ok and q["type"] == "noul":
            ok = isinstance(a.get("noul"), (int, float))
        elif ok:
            want = set(q["criteria"]) if q["type"] == "choice" else {str(i) for i in range(len(q["criteria"]))}
            ps = a.get("probabilities")
            ok = isinstance(ps, dict) and bool(want & set(ps)) and (a.get("choice") in want if q["type"] == "choice" else isinstance(a.get("score"), (int, float)) and isinstance(a.get("confidence"), (int, float)))
        if not ok:
            return f"‘{name}’의 답이 문서의 응답 모양과 다름"


class Journal:
    """받은 답을 그때그때 적어 둔다. 행 내용은 적지 않고 요청의 해시만 둔다."""

    def __init__(self, path, fresh=False):
        self.path, self.done, self.refused, self.lock = pathlib.Path(path), {}, set(), threading.Lock()
        if fresh and self.path.exists():
            self.path.unlink()
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    item = json.loads(line)
                    if "refused" in item:
                        self.refused.add(item["key"])
                    else:
                        self.done[item["key"]] = item
                except (ValueError, KeyError, TypeError):  # 쓰다가 끊긴 마지막 줄
                    pass

    def add(self, key, out):
        item = {"key": key, "model": out.get("model"), "answers": out["answers"], "usage": out.get("usage") or {}}
        with self.lock:
            self.done[key] = item
            self.write(item)

    def refuse(self, key, why):
        """거절된 행은 다음 실행에서 맨 뒤에 다시 묻는다: 앞쪽 몇 행이 나빠도 나머지가 진행된다."""
        with self.lock:
            self.write({"key": key, "refused": why})

    def write(self, item):
        with self.path.open("a", encoding="utf-8") as f:
            f.write("\n" * (f.tell() > 0) + json.dumps(item, ensure_ascii=False))


def ask_all(client, journal, todo, workers):
    """todo: {키: 요청을 만드는 함수}. 돌려주는 값은 {키: 실패 이유}."""
    fails, start = {}, time.monotonic()
    shown = start

    def one(key):
        try:
            if client.stop.is_set() or client.halt:
                raise Halt(client.halt or "중단해서 보내지 않음")
            journal.add(key, client.ask(todo[key]()))
        except Refused as e:
            fails[key] = str(e)
            journal.refuse(key, str(e))
        except (Halt, OSError, ValueError, subprocess.SubprocessError) as e:
            fails[key] = str(e) or type(e).__name__

    pool = cf.ThreadPoolExecutor(workers)
    jobs = [pool.submit(one, k) for k in sorted(todo, key=journal.refused.__contains__)]
    try:
        signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
        for n, _ in enumerate(cf.as_completed(jobs), 1):
            if time.monotonic() - shown > 5 or n == len(jobs):
                shown = time.monotonic()
                say(f"  {n:,}/{len(jobs):,}건 처리, 실패 {len(fails):,}건, {shown - start:.0f}초")
    except KeyboardInterrupt:
        say("중단합니다. 받은 답은 저장돼 있어 같은 명령을 다시 실행하면 이어서 합니다.")
        client.stop.set()
    pool.shutdown(wait=True, cancel_futures=True)
    for k in todo:
        if k not in journal.done:
            fails.setdefault(k, "중단해서 보내지 않음")
    return fails


# ── 명령 ─────────────────────────────────────────────────────────────────────────────────────────────

def guess_tokens(job):
    """질문 틀에 약 300토큰이 붙고 한글은 한 글자를 1토큰으로 넉넉히 잡는다. 실제 값은 run --limit 뒤에 나온다."""
    size = lambda x: sum(1.0 if ord(ch) > 0x1100 else 0.25 for ch in json.dumps(x, ensure_ascii=False))
    fixed = 300 + size(job.asked)
    unique = {job.keys[no]: job.states[no][0] for no in job.keys}
    return len(unique), int(sum(fixed + size(x) for x in unique.values()))


def prepare(a, extra=()):
    d = load_definition(a.definition)
    want = [c for c in ([d["send"]] if isinstance(d.get("send"), str) else d.get("send") or []) + (d.get("images") or []) + [d.get("id") or ""] + list(extra) if c]
    if a.auto is not None:
        for q in d["questions"].values():
            if q["type"] == "noul":
                q["yes"] = max(0.5, a.auto)
                q["no"] = 1 - q["yes"]
            elif q["type"] == "choice":  # 점수의 기준은 확률이 아니라 확신도라 건드리지 않는다
                q["auto"] = a.auto
    table = load(a.data, want, a.sheet)
    server = standin_server.start() if a.standin else None
    url = server.url if server else a.base_url.rstrip("/")
    job = Job(d, table, "standin" if server else url)
    if server and job.labels:  # 정답 열이 있으면 견본 미리보기처럼 그럴듯한 모양을 만든다
        truths = {}
        for no, row in table.rows:
            if no in job.states:
                truth = truths.setdefault(json.dumps(job.states[no][0], ensure_ascii=False), {})
                for name, column in job.labels.items():
                    q, label = d["questions"][name], normal(d["questions"][name], row[column]) if filled(row.get(column)) else None
                    if label is not None:
                        truth[name] = label == "예" if q["type"] == "noul" else q["names"].index(label) if q["type"] == "score" else label
                        if q.get("fits"):
                            truth[q["fits"]] = label != NONE
        server.script = standin_server.imitate(truths)
    return d, table, job, url


def price_of(url):
    return PRICE * (1.1 if "//api.us." in url else 1)


def client_for(a, url):
    key = "" if a.standin else os.environ.get("TYPESAFE_API_KEY", "").strip()
    if not key and urllib.parse.urlsplit(url).hostname not in ("127.0.0.1", "localhost"):
        sys.exit("TYPESAFE_API_KEY가 없어 분류하지 않았습니다. 키 포인터를 exec.useSecrets로 env:TYPESAFE_API_KEY에 넣고 다시 실행하세요. 키가 아직 없으면 https://console.typesafe.ai/keys 에서 만듭니다.\n"
                 "키 없이 표 모양만 보려면 --standin (답은 지어낸 것이라 결과로 쓸 수 없음).")
    return Client(url, key, a.timeout)


def free_name(path, source):
    """원본 자료와 사람이 적은 정답표처럼 run·check의 결과가 아닌 파일은 덮어쓰지 않고 번호를 붙인다."""
    path = pathlib.Path(path)
    if path.suffix.lower() != ".xlsx":
        path = path.with_name(path.name + ".xlsx")
    path.parent.mkdir(parents=True, exist_ok=True)
    stem, n = path.stem, 1
    while path.exists() and not ours(path) or path.resolve() == pathlib.Path(source).resolve():
        n += 1
        path = path.with_name(f"{stem}_{n}.xlsx")
    return path


def ours(path):
    try:
        return {"요약", "결과", "사람이 볼 것", "기준"} <= set(sheet_names(path)) or "점검" in sheet_names(path)
    except Exception:  # 엑셀이 아니거나 암호가 걸린 파일
        return False


def cmd_connect(a):
    """설치 직후: 키가 있는지, 이 키로 답이 오는지. 키는 어디에도 적지 않는다."""
    if not os.environ.get("TYPESAFE_API_KEY", "").strip() and not a.standin:
        sys.exit("연결 안 됨: TYPESAFE_API_KEY가 없습니다. 사용자에게 https://console.typesafe.ai/keys 에서 키를 만들어 달라고 하고, 받은 키는 memory_secret에 넣어 포인터로만 쓰세요.")
    server = standin_server.start() if a.standin else None
    url = server.url if server else a.base_url.rstrip("/")
    ask = {"팀": {"type": "choice", "instructions": "이 문의를 맡을 팀은?", "criteria": {"결제": "청구, 환불", "배송": "도착, 분실"}}}
    start = time.monotonic()
    client = client_for(a, url)
    client.tries = 3
    try:
        out = client.ask({"model": "jev-latest", "state": {"문의": "같은 금액이 두 번 청구됐어요."}, "questions": ask})
    except (Refused, Halt) as e:
        sys.exit(f"연결 안 됨: {e}. 키를 다시 복사했는지, 콘솔(https://console.typesafe.ai)에서 결제와 키 상태가 정상인지 확인하세요.")
    say(f"연결됨: {out.get('model')}, {time.monotonic() - start:.1f}초. 시험 답 ‘{out['answers']['팀']['choice']}’")


def cmd_estimate(a):
    d, table, job, url = prepare(a)
    n, tokens = guess_tokens(job)
    say(f"{len(table.rows):,}행, 물을 내용 {n:,}가지 (같은 내용은 한 번만), 질문 {len(d['questions'])}개를 한 요청에 묶음")
    sent = list(dict.fromkeys(job.send + job.images))
    say(f"보내는 열: {', '.join(sent)} / 보내지 않는 열: {', '.join(c for c in table.columns if c not in sent) or '없음'}")
    if job.masked:
        found = ", ".join(f"{k} {v}건" for k, v in job.masked.items())
        say(f"가리고 보내는 정보: {found}" if d.get("mask") else f"그대로 나가는 정보: {found} (가리려면 정의에 \"mask\": true)")
    for q in d["shown"]:
        hits = [no for no in job.states if spotted(d["questions"][q], job.text(no))]
        if d["questions"][q].get("words"):
            say(f"‘{q}’의 낱말 목록에 걸리는 행 {len(hits):,}개" + (f": {', '.join(map(str, hits[:40]))}{' …' if len(hits) > 40 else ''}행" if hits else ""))
    if job.bad:
        say(f"보낼 수 없는 행 {len(job.bad)}개: " + "; ".join(f"{k}행 {v}" for k, v in list(job.bad.items())[:5]))
    say(f"어림 입력 {tokens:,}토큰, 약 ${tokens / 1e6 * price_of(url):.4f} (100만 토큰당 ${price_of(url):g} 표준 단가{', 사진 토큰은 빠짐' if job.images else ''})")
    if job.states:
        state, pics = next(iter(job.states.values()))
        say("첫 요청의 state:\n" + json.dumps({**state, **{c: f"(사진 {f.name})" for c, f in pics.items()}}, ensure_ascii=False, indent=2)[:1500])


def cmd_run(a):
    d, table, job, url = prepare(a)
    whole = len(set(job.keys.values()))
    if a.limit:
        step = max(1, len(table.rows) / a.limit)  # 앞쪽만 보면 치우친다: 전체에서 고르게
        table.rows = [table.rows[int(i * step)] for i in range(min(a.limit, len(table.rows)))]
        kept = {no for no, _ in table.rows}
        for part in (job.keys, job.states, job.bad):
            for no in set(part) - kept:
                del part[no]
    client = client_for(a, url)
    out = free_name(a.out or f"{pathlib.Path(a.data).stem}_분류결과{'_모의' if a.standin else ''}.xlsx", a.data)
    journal = Journal(out.with_suffix(".answers.jsonl"), a.fresh)
    first = {}
    for no, key in job.keys.items():
        first.setdefault(key, no)
    old = sum(k in journal.done for k in first)
    todo = {k: (lambda no=no: job.body(no)) for k, no in first.items() if k not in journal.done}
    say(f"{len(table.rows):,}행: 물을 내용 {len(first):,}가지" + (f", {old:,}가지는 앞서 받은 답을 씀" if old else ""))
    lost = ask_all(client, journal, todo, a.workers) if todo else {}
    results = {no: judge(d, journal.done[k]["answers"], job.text(no)) for no, k in job.keys.items() if k in journal.done}
    fails = {**job.bad, **{no: lost.get(k, "답이 없음") for no, k in job.keys.items() if k not in journal.done}}
    used = [journal.done[k] for k in first if k in journal.done]
    tokens = sum(x["usage"].get("input_tokens", 0) for x in used)
    models = sorted({x["model"] or "?" for x in used})
    info = dict(source=pathlib.Path(a.data).name, model=", ".join(models) or d["model"], unique=len(first), tokens=tokens, price=price_of(url), cost=tokens / 1e6 * price_of(url),
                fake=any(m.startswith("standin") for m in models) or a.standin)
    status, final, kept = write_result(out, d, job, results, fails, info)
    say(f"\n{out}")
    if info["fake"]:
        say(FAKE + " 이 숫자를 결과로 전하지 마세요.")
    say(f"{OK} {status[OK]:,} · {REVIEW} {status[REVIEW]:,} · {DONE} {status[DONE]:,} · {FAIL} {status[FAIL]:,} (전체 {len(table.rows):,}행)")
    for q in d["shown"]:
        c = collections.Counter(final[no, q] for no in results)
        say(f"  {q}: " + ", ".join(f"{k} {v}" for k, v in c.most_common(12) if k != SKIP))
    if a.limit and len(results) <= 50:
        for no, row in table.rows:
            if no in results:
                text = " ".join(as_text(row[c]) for c in job.send if row.get(c) is not None).replace("\n", " ")
                say(f"  {no}행 {text[:90]}{'…' if len(text) > 90 else ''} → " + " / ".join(f"{q} {v.text} {pct(v.p)}" for q in d["shown"] if not (v := results[no][q]).skip))
    if not info["fake"]:
        say("답한 모델: " + info["model"])
        if len(models) > 1:
            say("참고: 앞서 받은 답과 새 답의 모델 버전이 다릅니다. 한 버전으로 맞추려면 --fresh로 다시 묻거나 정의의 model에 버전을 적으세요.")
        used_by = checked_by(a.definition)
        if used_by and models and set(models) != set(used_by):
            say(f"참고: check로 기준을 확인한 모델은 {', '.join(used_by)}입니다. 버전이 바뀌면 확률도 달라지니 check를 다시 돌리거나 정의의 model에 그 버전을 적으세요.")
    say(f"비용 ${info['cost']:.4f} (입력 {tokens:,}토큰)" + (f". 전체 {whole:,}가지면 약 ${info['cost'] / len(used) * whole:.4f}" if a.limit and used and whole > len(first) else ""))
    if max(len(table.rows), status[REVIEW]) > 5000 and status[REVIEW]:
        say("참고: 자료가 커서 ‘사람이 볼 것’에 적은 확정 답은 같은 명령을 다시 실행할 때 ‘결과’와 ‘요약’에 들어갑니다.")
    if kept:
        say(f"참고: 앞서 적은 확정 답과 메모 {kept}건을 옮겨 두었습니다.")
    for why, n in collections.Counter(fails.values()).most_common(3):
        say(f"실패 {n}행: {why}")
    if fails and lost:
        say("같은 명령을 다시 실행하면 실패한 행만 다시 묻습니다.")
    if results and status[REVIEW] > 0.4 * len(results) and len(results) >= 20:
        say("참고: 열에 넷 넘게 사람 확인으로 갔습니다. 기준을 낮추기 전에 선택지 설명이 겹치지 않는지 보세요 (label → check).")
    if table.rows and not results:
        sys.exit("분류된 행이 하나도 없습니다. 위의 이유를 고친 뒤 같은 명령을 다시 실행하세요.")


def note_of(definition):
    """check가 확인한 모델 버전을 적어 두는 곳: 정의 파일 옆의 이름.check.json"""
    return pathlib.Path(definition).with_suffix(".check.json")


def checked_by(definition):
    try:
        return json.loads(note_of(definition).read_text(encoding="utf-8"))["model"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def grams(text):
    """거의 같은 글을 가려내는 열쇠: 기호, 숫자, 띄어쓰기를 뺀 두 글자 묶음."""
    text = re.sub(r"[\W\d_]+|[ㄱ-ㅎㅏ-ㅣ]+", "", text.lower())
    return {text[i:i + 2] for i in range(len(text) - 1)} or {text}


def choose(d, job, n, before):
    """정답을 받을 행 {행: 뽑은 까닭}. 무작위 n행에, 놓치면 안 되는 답과 확률이 낮은 답을 n/2행까지 더한다. 거의 같은 글은 한 번만."""
    order = list(job.keys)
    random.Random(7).shuffle(order)
    picked, seen = {}, []

    def take(rows, why, limit):
        for no in rows:
            if limit <= 0:
                return
            g = grams(job.text(no) or as_text(no))
            if no not in picked and not any(len(g & o) >= 0.6 * len(g | o) for o in seen):
                picked[no] = why
                seen.append(g)
                limit -= 1

    watched, low = [], []
    for no in order:
        verdicts = judge(d, before[job.keys[no]]["answers"], job.text(no)) if job.keys[no] in before else {}
        shown = [verdicts[q] for q in d["shown"] if q in verdicts and not verdicts[q].skip]
        if any(v.watched for v in shown) or any(spotted(d["questions"][q], job.text(no)) for q in d["shown"]) or any(
                v.text in (d["questions"][q].get("watch") or {}) for q, v in verdicts.items()):
            watched.append(no)
        elif shown and any(v.why for v in shown):
            low.append((min(v.p for v in shown if v.why), no))
    take(order, "무작위", n)  # 먼저 뽑아야 고르게 뽑은 표본으로 남는다
    chance = len(picked)
    take(watched, "놓치면 안 되는 답", n // 3 if low else n // 2)
    take([no for _, no in sorted(low)], "확률이 낮은 답", n // 2 - (len(picked) - chance))
    return dict(sorted(picked.items())), len(picked) - chance


def cmd_label(a):
    d, table, job, _ = prepare(a)
    before = {}
    if a.source:
        path = pathlib.Path(a.source).with_suffix(".answers.jsonl")
        if not path.exists():
            sys.exit(f"{path}이(가) 없습니다. --from에는 run이 만든 결과 엑셀을 적습니다.")
        before = Journal(path).done
        if not any(k in before for k in job.keys.values()):
            say("참고: --from의 답이 지금 정의나 자료와 맞지 않아 쓰지 않았습니다.")
    pick, extra = choose(d, job, a.n, before)
    rows, bk = dict(table.rows), Book()
    if (a.out or "").lower().endswith(".csv"):  # 에이전트가 직접 읽고 정답을 적을 때
        ask = ([tidy(d["id"])] if d.get("id") and tidy(d["id"]) in table.columns else []) + list(dict.fromkeys(job.send + job.images))
        path = pathlib.Path(a.out)
        if path.exists():
            sys.exit(f"{path}이(가) 이미 있습니다. 적은 정답을 지우지 않도록 다른 이름을 쓰세요.")
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["행", *dict.fromkeys(ask), *(f"정답_{q}" for q in d["shown"]), WHY_PICKED])
            w.writerows([no, *(as_text(rows[no].get(c)) if rows[no].get(c) is not None else "" for c in dict.fromkeys(ask)), *[""] * len(d["shown"]), pick[no]] for no in pick)
        say(f"{path}: {len(pick)}행. 정답_ 열을 채운 뒤: classify.py check {path} {a.definition}")
        return
    s = bk.sheet("정답 표시")
    ranges, _ = rules_sheet(bk, d, job, False)
    ident = [tidy(d["id"])] if d.get("id") and tidy(d["id"]) in table.columns and tidy(d["id"]) not in job.send else []
    shown = ident + list(dict.fromkeys(job.send + job.images))
    share = max(24, 90 // max(1, len(shown)))
    widths = [min(share if len(shown) > 1 else 90, max(12, max(width_of(as_text(rows[no].get(c) or "")[:120]) for no in pick) + 2)) for c in shown]
    header(s, 1, ["행", *shown, *(f"정답_{q}" for q in d["shown"]), WHY_PICKED], [7, *widths, *[20] * len(d["shown"]), 18], tint=range(len(shown) + 2, len(shown) + 2 + len(d["shown"])))
    s.hidden = {len(shown) + 2 + len(d["shown"])}  # 까닭을 보면 정답이 기운다
    for r, no in enumerate(pick, 2):
        s.put(r, 1, no, color=SUB, line=LINE, v="top", h="center")
        for c, name in enumerate(shown, 2):
            v = rows[no].get(name)
            s.put(r, c, str(((table.folder or pathlib.Path()) / as_text(v)).resolve()) if name in job.images and v else as_text(v) if v is not None else None, wrap=True, v="top", h="left", line=LINE)
        for c in range(len(d["shown"])):
            s.put(r, len(shown) + 2 + c, None, bg=INPUT, line=LINE, v="top")
        s.put(r, len(shown) + 2 + len(d["shown"]), pick[no])
        s.heights[r] = LINE_HEIGHT * max(lines_of(as_text(rows[no].get(c) or ""), w) for c, w in zip(shown, widths)) + 4
    for c, q in enumerate(d["shown"], len(shown) + 2):
        s.lists.append((f"{letter(c)}2:{letter(c)}{len(pick) + 1}", ranges[q]))
    s.freeze = (1, 1)
    out = free_name(a.out or f"{pathlib.Path(a.data).stem}_정답표.xlsx", a.data)
    bk.save(out)
    say(f"{out}\n무작위 {len(pick) - extra}행" + (f"에 놓치면 안 되거나 확률이 낮은 {extra}행을 더함" if extra else "") + f" (거의 같은 글은 하나만). 노란 칸에서 정답을 고른 뒤: classify.py check {out} {a.definition}")


def cmd_check(a):
    d, table, job, url = prepare(a)
    marked = {q: c for q, c in job.labels.items() if any(filled(row.get(c)) for _, row in table.rows)}
    if not marked:
        sys.exit(f"정답을 적은 열이 없습니다. ‘정답_{d['shown'][0]}’처럼 이름 붙인 열에 정답을 적거나 label 명령으로 표를 만드세요.")
    keep = [no for no, row in table.rows if no in job.keys and any(filled(row.get(c)) for c in marked.values())]
    client = client_for(a, url)
    out = free_name(a.out or f"{pathlib.Path(a.data).stem}_점검{'_모의' if a.standin else ''}.xlsx", a.data)
    journal = Journal(out.with_suffix(".answers.jsonl"), a.fresh)
    # 선택지를 거꾸로 놓고 한 번 더 묻는다: 순서 때문에 바뀌는 답은 설명이 약하다는 표시 (docs: model-jaggedness)
    turned = {q: {**job.asked[q], "criteria": dict(reversed(job.asked[q]["criteria"].items()))} for q in marked if d["questions"][q]["type"] == "choice"}
    todo, back = {}, {}
    for no in keep:
        todo.setdefault(job.keys[no], lambda no=no: job.body(no))
        if turned:
            back[no] = job.key(*job.states[no], turned)
            todo.setdefault(back[no], lambda no=no: job.body(no, turned))
    todo = {k: f for k, f in todo.items() if k not in journal.done}
    say(f"정답이 있는 {len(keep)}행을 묻습니다" + (" (선택지 순서를 뒤집어 한 번 더)" if turned else ""))
    lost = ask_all(client, journal, todo, a.workers) if todo else {}
    rows, bk = dict(table.rows), Book()
    shown_no = lambda no: rows[no].get("행", no)  # 정답표에 적힌 원본 행 번호
    fake = a.standin or any((x.get("model") or "").startswith("standin") for x in journal.done.values())
    top, wrongs, brief, texts = bk.sheet("점검"), [], [], {}
    for q, column in marked.items():
        quiz, items, odd = d["questions"][q], [], []
        for no in keep:
            if not filled(rows[no].get(column)) or job.keys[no] not in journal.done:
                continue
            truth, v = normal(quiz, rows[no][column]), judge(d, journal.done[job.keys[no]]["answers"], job.text(no))[q]
            if truth is None:
                odd.append(f"{shown_no(no)}행 ‘{as_text(rows[no][column])}’")
            elif not v.skip:
                items.append((shown_no(no), truth, v, rows[no].get(WHY_PICKED, "무작위") == "무작위", spotted(quiz, job.text(no)), judge(d, journal.done[job.keys[no]]["answers"])[q]))
                texts[shown_no(no)] = rows[no]
        if odd:
            say(f"참고: ‘{q}’의 정답 {len(odd)}개는 선택지에 없어 뺐습니다: {', '.join(odd[:5])}")
        if not items:
            continue
        said = {shown_no(no): journal.done[back[no]]["answers"][q]["choice"] for no in keep if q in turned and back[no] in journal.done}
        flips = [no for no, _, v, *_ in items if said.get(no, v.text) not in (v.text, v.second if v.text == NONE else v.text)]
        brief.append(check_question(bk, d, q, items, flips, fake, a.target))
        wrongs += [(q, no, truth, v) for no, truth, v, *_ in items if v.text != truth]
    check_front(top, d, brief, wrongs, texts, job, fake, a.target)
    bk.save(out)
    say(f"\n{out}")
    if fake:
        say(FAKE + " 정답을 보고 지어냈으므로 이 정확도는 아무 뜻이 없습니다.")
    if lost:
        say(f"실패 {len(lost)}건: {collections.Counter(lost.values()).most_common(1)[0][0]}")
    for b in brief:
        say(f"\n[{b['q']}] {b['n']}행 중 {b['right']}행 맞음 ({pct(b['right'] / b['n'])})" + (f", 선택지 순서를 뒤집으면 {b['flips']}행이 바뀜" if b["flips"] is not None else ""))
        for line in b["advice"]:
            say("- " + line)
        for q, no, truth, v in [w for w in wrongs if w[0] == b["q"]][:12]:
            text = " ".join(as_text(texts[no][c]) for c in job.send if texts[no].get(c) is not None).replace("\n", " ")
            say(f"  틀림 {no}행 [정답 {truth}, 답 {v.text} {pct(v.p)}{', 사람이 봄' if v.why else ''}] {text[:100]}{'…' if len(text) > 100 else ''}")
    if not brief:
        sys.exit("답과 견줄 수 있는 행이 없습니다.")
    if not fake:
        models = sorted({journal.done[k]["model"] or "?" for k in job.keys.values() if k in journal.done})
        say(f"\n답한 모델: {', '.join(models)}. 이 기준을 계속 쓰려면 정의에 \"model\": \"{models[-1]}\"을 적으세요.")
        try:
            note_of(a.definition).write_text(json.dumps({"model": models, "date": time.strftime("%Y-%m-%d")}, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError:  # 정의 폴더에 쓸 수 없으면 run이 견주지 않을 뿐이다
            pass


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["connect", "estimate", "run", "label", "check"])
    p.add_argument("data", nargs="?", help="자료 파일 또는 폴더")
    p.add_argument("definition", nargs="?", help="정의 파일(JSON)")
    p.add_argument("-o", "--out", help="결과 엑셀 이름 (기본: 지금 폴더에 자료 이름으로)")
    p.add_argument("--sheet", help="엑셀 시트 이름 (기본: 첫 시트)")
    p.add_argument("--limit", type=int, help="run: 전체에서 고르게 몇 행만. 50행까지는 답을 화면에도 보여 주고, 전체 비용도 어림해 준다")
    p.add_argument("--auto", type=float, help="choice와 noul의 확률 기준을 이 값으로 (정의의 auto보다 앞섬, score는 그대로)")
    p.add_argument("--workers", type=int, default=24, help="동시에 보낼 요청 수 (기본 24, 429가 잦으면 줄인다)")
    p.add_argument("--timeout", type=float, default=60)
    p.add_argument("--fresh", action="store_true", help="앞서 받은 답을 버리고 모두 다시 묻는다")
    p.add_argument("--base-url", default=os.environ.get("TYPESAFE_BASE_URL") or URL, help="미국 안에서만 처리: https://api.us.typesafe.ai (단가 1.1배)")
    p.add_argument("--standin", action="store_true", help="키 없이 모의 서버로 표 모양만 본다. 답은 지어낸 것")
    p.add_argument("-n", type=int, default=40, help="label: 무작위로 뽑을 행 수")
    p.add_argument("--from", dest="source", help="label: run이 만든 결과 엑셀. 놓치면 안 되는 답과 확률이 낮은 답을 더 뽑는다")
    p.add_argument("--target", type=float, default=0.05, help="check: 그대로 쓰는 답에서 허용할 오답 비율")
    a = p.parse_args()
    if a.command != "connect" and not (a.data and a.definition):
        p.error("자료와 정의 파일이 필요합니다")
    {"connect": cmd_connect, "estimate": cmd_estimate, "run": cmd_run, "label": cmd_label, "check": cmd_check}[a.command](a)


if __name__ == "__main__":
    main()
