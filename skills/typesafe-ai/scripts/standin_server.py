#!/usr/bin/env python3
"""TypeSafe 모의 서버: 키 없이 표 모양과 오류 처리를 시험한다. 답은 지어낸 것이며 실제 모델의 답이 아니다:
자료에 정답 열이 있으면 정답을 흉내 내고, 없으면 글자가 겹치는 선택지를 고른다.

https://api.typesafe.ai/openapi.json 의 요청·응답 모양과 문서의 한도(이미지 크기, 헤더, 32 MiB)를 따른다.
classify.py run … --standin 이 알아서 띄운다. 따로 띄우려면: python3 standin_server.py [포트]
"""
import base64
import collections
import json
import math
import random
import re
import struct
import sys
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "standin-not-a-model"


def flat(value):
    if isinstance(value, dict):
        return " ".join(f"{k} {flat(v)}" for k, v in value.items())
    if isinstance(value, list):
        return " ".join(map(flat, value))
    return "" if value is None else str(value)


def pairs(text):
    """두 글자씩: 한국어 조사와 어미가 붙어도 어간이 겹친다."""
    return {w[i:i + 2] for w in re.findall(r"[가-힣A-Za-z0-9]+", text.lower()) for i in range(len(w) - 1)}


def spread(state, options, sharp=9.0):
    """선택지마다 상태 글과 겹치는 글자쌍을 세어 확률로 바꾼다. 여러 선택지에 나오는 글자쌍은 덜 친다."""
    bags = [pairs(o) for o in options]
    common = collections.Counter(b for bag in bags for b in bag)
    here = pairs(state)
    raw = [sum(1 / common[b] ** 2 for b in bag & here) / math.sqrt(len(bag) + 8) for bag in bags]
    top = max(raw) or 1
    weights = [math.exp(sharp * r / max(top, 0.35)) for r in raw]
    return [w / sum(weights) for w in weights]


def image_size(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            return None
        if data[i + 1] in range(0xC0, 0xD0) and data[i + 1] not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


def problem(body, headers):
    """(상태 코드, detail) 또는 None."""
    miss = lambda *loc: (422, [{"loc": ["body", *loc], "msg": "Field required", "type": "missing"}])
    bad = lambda msg, *loc: (422, [{"loc": ["body", *loc], "msg": msg, "type": "value_error"}])
    entry = lambda v: v is None or isinstance(v, (str, dict, list))
    for key in ("state", "questions"):
        if key not in body:
            return miss(key)
    if not isinstance(body["state"], (str, dict, list)):
        return bad("Input should be a valid string, object or array", "state")
    if not isinstance(body["questions"], dict) or not body["questions"]:
        return bad("Dictionary should have at least 1 item", "questions")
    if not isinstance(body.get("model"), str):
        return 400, "model is required"
    images = bool(body.get("assets"))
    for name, q in body["questions"].items():
        kind = q.get("type") if isinstance(q, dict) else None
        if kind not in ("noul", "choice", "score", "box"):
            return bad("Input tag does not match any of the expected tags: 'noul', 'choice', 'score', 'box'", "questions", name)
        if not entry(q.get("instructions")):
            return bad("Invalid instructions", "questions", name, "instructions")
        c = q.get("criteria")
        if kind == "choice" and (not isinstance(c, dict) or not 1 <= len(c) <= 255 or not all(map(entry, c.values()))):
            return bad("criteria should be an object with 1 to 255 options", "questions", name, "criteria")
        if kind == "score" and (not isinstance(c, list) or not 1 <= len(c) <= 10 or not all(v is not None and entry(v) for v in c)):
            return bad("criteria should be a list with 1 to 10 levels", "questions", name, "criteria")
        if kind == "noul" and c is not None and not isinstance(c, dict):
            return bad("criteria should be an object", "questions", name, "criteria")
        images = images or kind == "box"
    if images and headers.get("TypeSafe-Danger-Zone-Images") != "true":
        return 400, "Images and box questions require the header TypeSafe-Danger-Zone-Images: true"
    text = json.dumps([body["state"], body["questions"]], ensure_ascii=False)
    for ref, asset in (body.get("assets") or {}).items():
        if ref not in text:
            return 400, f"asset {ref} is not referenced"
        try:
            size = image_size(base64.b64decode(asset["data_base64"], validate=True))
        except (KeyError, ValueError):
            return 400, "invalid base64"
        if size is None or asset.get("format") not in ("png", "jpg", "jpeg"):
            return 400, "not a PNG or JPEG image"
        if min(size) < 280:
            return 400, "image is below the minimum size of 280 pixels"
        if max(size) > 1568:
            return 413, "image is over 1568 pixels"
    limit = 262_000 if headers.get("TypeSafe-Danger-Zone-Long-Context") == "true" else 64_000
    if tokens(text) > limit:
        return 400, {"error": "max_tokens_exceeded", "message": "The request is longer than the model's context length."}
    return None


def tokens(text):
    return 300 + sum(1.0 if ord(ch) > 0x1100 else 0.25 for ch in text).__ceil__()


def answer(state, q):
    head, kind = flat(state), q["type"]
    if kind == "box":
        return {"type": "box", "box": {"top": 0.25, "bottom": 0.75, "left": 0.25, "right": 0.75}, "confidence": None}
    if kind == "noul":
        c = q.get("criteria") or {}
        yes, no = flat(c.get("true")) or flat(q.get("instructions")), flat(c.get("false"))
        p = spread(head, [yes, no], 4.0)[0] if no else zlib.crc32((head + yes).encode()) % 100 / 100  # 설명이 없으면 아무 값
        return {"type": "noul", "noul": round(min(0.98, max(0.02, p)), 2)}
    if kind == "choice":
        return shaped(q, dict(zip(q["criteria"], spread(head, [f"{n} {flat(v)}" for n, v in q["criteria"].items()]))))
    return shaped(q, {str(i): p for i, p in enumerate(spread(head, [flat(v) for v in q["criteria"]], 7.0))})


def shaped(q, by_name):
    """확률 → API의 답 모양. 확신도는 문서의 식 그대로 (https://docs.typesafe.ai/confidence.md)."""
    if q["type"] == "choice":
        n, top = len(by_name), max(by_name.values())
        return {"type": "choice", "choice": max(by_name, key=by_name.get), "confidence": round((top - 1 / n) / (1 - 1 / n), 4) if n > 1 else 1.0,
                "probabilities": {k: round(by_name[k], 4) for k in q["criteria"]}}
    ps = list(by_name.values())
    n, m = len(ps), ps.index(max(ps))
    even = sum(abs(i - (n - 1) / 2) for i in range(n)) / n
    return {"type": "score", "score": round(sum(i * p for i, p in enumerate(ps)), 4), "legend": {str(i): v for i, v in enumerate(q["criteria"])},
            "confidence": round(max(0.0, 1 - sum(p * abs(i - m) for i, p in enumerate(ps)) / even), 4) if even else 1.0, "probabilities": {str(i): round(p, 4) for i, p in enumerate(ps)}}


def imitate(truths):
    """정답 열이 있는 자료: 정답을 보고 가끔 망설이거나 틀리는 척하는 답을 만든다. truths: {state의 JSON: {질문: 선택지, 단계 번호, 참/거짓}}"""
    def script(body):
        known, out = truths.get(json.dumps(body["state"], ensure_ascii=False), {}), {}
        for name, q in body["questions"].items():
            if name not in known or q["type"] == "box":
                out[name] = answer(body["state"], q)
                continue
            truth, r = known[name], random.Random(name + json.dumps(body["state"], ensure_ascii=False))
            luck, sure = r.random(), r.uniform(0.9, 0.99)
            if q["type"] == "noul":
                p = sure if luck < 0.9 else r.uniform(0.45, 0.68)
                out[name] = {"type": "noul", "noul": round(p if truth else 1 - p, 2)}
                continue
            names = sorted(q["criteria"]) if q["type"] == "choice" else [str(i) for i in range(len(q["criteria"]))]
            best = names.index(str(truth)) if str(truth) in names else r.randrange(len(names))
            near = [i for i in range(len(names)) if i != best] if q["type"] == "choice" else [i for i in (best - 1, best + 1) if 0 <= i < len(names)]
            other = r.choice(near) if near else best
            if luck > 0.93:
                best, other = other, best
            p = sure if luck < 0.78 or luck > 0.97 else r.uniform(0.48, 0.74)
            ps = [round((1 - p) * (0.8 if i == other else 0.2 / max(1, len(names) - 2)), 3) for i in range(len(names))]
            ps[best] = round(1 - sum(x for i, x in enumerate(ps) if i != best), 3)
            out[name] = shaped(q, dict(zip(names, ps)))
        return out
    return script


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def reply(self, status, body, headers=()):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        try:
            self.send_response(status)
            for k, v in (("Content-Type", "application/json"), ("Content-Length", str(len(data))), *headers):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):  # 기다리다 끊은 쪽
            pass

    def do_POST(self):
        s = self.server
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        with s.lock:
            s.seen.append((dict(self.headers), raw))
            fault = s.faults.popleft() if s.faults else None
        if self.path != "/v1/systemone":
            return self.reply(404, {"detail": "Not Found"})
        if s.key and self.headers.get("Authorization") != f"Bearer {s.key}":
            return self.reply(401, {"detail": "Invalid API key"})
        if fault == "drop":
            self.close_connection = True
            return self.connection.close()
        if fault == "garbage":
            return self.reply(200, b"<html>gateway</html>")
        if isinstance(fault, float):
            time.sleep(fault)
        elif fault:
            status, headers = fault if isinstance(fault, tuple) else (fault, ())
            return self.reply(status, {"detail": f"stand-in fault {status}"}, headers)
        if len(raw) > 32 * 1024 * 1024:
            return self.reply(413, {"detail": "Payload too large"})
        try:
            body = json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except ValueError:
            return self.reply(400, {"detail": "Request body is not valid JSON"})
        wrong = problem(body, self.headers) or s.reject(body)
        if wrong:
            return self.reply(wrong[0], {"detail": wrong[1]})
        self.reply(200, {"model": MODEL, "answers": s.script(body) or {k: answer(body["state"], q) for k, q in body["questions"].items()},
                         "usage": {"input_tokens": tokens(json.dumps([body["state"], body["questions"]], ensure_ascii=False)), "output_tokens": 20 * len(body["questions"])}})


def start(port=0, faults=(), key=None, reject=lambda body: None, script=lambda body: None):
    """백그라운드로 띄운다. faults: 요청 순서대로 429, (429, [("Retry-After", "1")]), 503, 3.0(초 지연), "drop", "garbage", None.
    reject(body) → (상태 코드, detail), script(body) → answers: 시험에서 정한 대로 답하게 한다."""
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    s.daemon_threads, s.lock, s.seen, s.faults, s.key, s.reject, s.script = True, threading.Lock(), [], collections.deque(faults), key, reject, script
    s.url = f"http://127.0.0.1:{s.server_address[1]}"
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


if __name__ == "__main__":
    server = start(int(sys.argv[1]) if len(sys.argv) > 1 else 8777)
    print(f"모의 서버: TYPESAFE_BASE_URL={server.url} (실제 모델이 아님, Ctrl+C로 종료)", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
