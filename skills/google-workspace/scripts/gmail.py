"""업무 메일: templates/mail.md의 문구에 값을 채워 Gmail 요청 파일(HTML+텍스트)을 만든다.

    python3 gmail.py list                                    # 상황 목록
    python3 gmail.py show meeting-request                    # 문구와 채울 자리
    python3 gmail.py build meeting-request --data d.json --to kim@example.com --out /workspace/out/mail.json [--tone 친근]
    python3 gmail.py build --text my.md --to ...             # 직접 쓴 글(첫 줄 "제목: ...", 같은 표기)
선택: --cc a@b,c@d  --attach /abs/file.pdf  --thread <threadId> --reply-to-message "<Message-ID>"  --theme pine
d.json은 {"자리 이름": "값"}. 값이 2027-01-04 모양이면 1월 4일(월)로 쓴다. 빈 자리는 지어내지 않고 표시해 알린다. 표 자리(할 일 표)는 [["할 일","담당","기한"], ...]로 준다.
"""
import argparse, datetime as dt, html, json, pathlib, re, sys
from gkit import call, theme as _theme, write

BOOK = pathlib.Path(__file__).resolve().parents[1] / "templates" / "mail.md"
STACK = "'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',Roboto,Arial,sans-serif"
SLOT = re.compile(r"\{\{(\?)?([^{}:]+)(?::([^{}/]+)/([^{}]+))?\}\}")


def templates():
    out = {}
    for part in re.split(r"(?m)^# (?=[a-z])", BOOK.read_text(encoding="utf-8"))[1:]:
        head, body = part.split("\n", 1)
        name, label = head.split(" ", 1)
        subject = re.search(r"(?m)^제목: (.+)$", body)[1]
        out[name] = {"label": label.strip(), "subject": subject, "tones": {t.split("\n", 1)[0].strip(): t.split("\n", 1)[1].strip() for t in re.split(r"(?m)^## ", body)[1:]}}
    return out


READ = {"slack": "ㄱ", "google": "ㄹ", "gmail": "ㄹ", "excel": "ㄹ", "notion": "ㄴ", "zoom": "ㅁ", "github": "ㅂ", "app": "ㅂ", "web": "ㅂ", "chat": "ㅅ", "internet": "ㅅ", "bot": "ㅅ", "book": "ㄱ", "workspace": "", "meet": "", "sheet": "", "word": "", "email": "ㄹ", "team": "ㅁ", "form": "ㅁ", "forum": "ㅁ", "file": "ㄹ", "online": "ㄴ", "phone": "ㄴ", "chrome": "ㅁ", "plan": "ㄴ", "kickoff": ""}


def tail(word):
    """마지막 소리의 받침. 받침이 없으면 "", 읽는 법이 분명하지 않으면 None."""
    unit = re.search(r"\d\s*(%|℃|:\d\d|km|cm|mm|kg|m|g|L|GB|MB|TB|KB)$", word.strip())
    if unit: return {"kg": "ㅁ", "g": "ㅁ"}.get(unit[1], "" if unit[1][0] != ":" or unit[1] == ":00" else "ㄴ")  # 50퍼센트, 14시, 14시 30분
    word = re.sub(r"[\s'\"’”)\]>.,!?%]+$", "", re.sub(r"\([^()]*\)$", "", word.strip()))
    last = word[-1:]
    if "가" <= last <= "힣": n = (ord(last) - 0xAC00) % 28; return "" if n == 0 else "ㄹ" if n == 8 else "ㄱ"
    if last.isdigit():
        if last != "0": return {"1": "ㄹ", "3": "ㅁ", "6": "ㄱ", "7": "ㄹ", "8": "ㄹ"}.get(last, "")
        zeros = len(re.search(r"0*$", re.sub(",", "", word))[0]); return "ㄴ" if zeros in (3, 4, 5, 6, 7) else "ㄱ"  # 천·만은 ㄴ, 십·백·억·영은 다른 받침
    m = re.search(r"[A-Za-z]+$", word)
    if not m: return None
    w = m[0]
    if w.isupper(): return {"L": "ㄹ", "R": "ㄹ", "M": "ㅁ", "N": "ㄴ"}.get(w[-1], "")  # 글자 이름으로 읽음: KTX 엑스, URL 엘
    w = w.lower()
    if w in READ: return READ[w]
    if w.endswith(("le", "l")): return "ㄹ"
    if w.endswith(("m", "n", "ng", "ck", "me", "ne")): return "ㄱ"
    return "" if w[-1] in "aiouysxzvfdgrhj" or w.endswith(("ve", "ce", "se", "te", "de", "ge", "re")) else None


def josa(word, a, b):
    """word + 받침에 맞는 조사. a는 받침 있을 때(을, 이, 으로, 이에요), b는 없을 때. ㄹ 받침의 '으로'는 '로'."""
    t = tail(word)
    if t is None: return f"{word}{a}({b})" if a != "으로" else f"{word}(으)로"
    return word + (b if not t or (t == "ㄹ" and a == "으로") else a)


BLANK = "〔확인 필요: {}〕"


def fill(text, data):
    """값을 넣고 (글, 비어 있는 자리)를 돌려준다. {{?자리}}가 비면 그 줄을 빼고, 꼭 필요한 자리가 비면 눈에 띄게 표시한다."""
    missing, out = [], []
    for line in text.split("\n"):
        if any(m[1] and data.get(m[2]) in (None, "") for m in SLOT.finditer(line)): continue
        def put(m):
            v = data.get(m[2])
            if v in (None, "", []):
                if m[2] not in missing: missing.append(m[2])
                return BLANK.format(m[2])
            if isinstance(v, list): return "\n".join("| " + " | ".join("" if c is None else str(c).replace("|", "\x1f") for c in r) + " |" for r in v)
            v = pretty(v)
            return josa(v, m[3], m[4]) if m[3] else v
        out.append(SLOT.sub(put, line))
    text = re.sub(r"(님|여러분)님", r"\1", "\n".join(out))
    return re.sub(r"\n{3,}", "\n\n", text).strip(), missing


def pretty(v):
    """2027-01-04 → 1월 4일(월). 다른 글은 그대로."""
    try: d = dt.date.fromisoformat(str(v)) if re.fullmatch(r"\d{4}-\d\d-\d\d", str(v)) else None
    except ValueError: d = None
    return f"{d.month}월 {d.day}일({'월화수목금토일'[d.weekday()]})" if d else str(v)


def millis(v, days=0):
    try: return str(int(dt.datetime.fromisoformat(str(v) + "T00:00:00+09:00").timestamp() * 1000) + days * 86400000) if re.fullmatch(r"\d{4}-\d\d-\d\d", str(v)) else None
    except ValueError: return None


def inline(s, t):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", rf'<a href="\2" style="color:{t["accent"]}">\1</a>', s)
    s = s.replace("\x1f", "|")
    return re.sub(r"(〔확인 필요: [^〕]+〕)", r'<span style="background:#FFF2B8">\1</span>', s)


def render(text, theme="cobalt"):
    """잘 쓴 개인 메일처럼 보이는 HTML. 머리 그림이나 카드 없이 글, 목록, 작은 표만."""
    t, out = _theme(theme), []
    td = f"padding:7px 12px 7px 0;border-bottom:1px solid {t['line']};vertical-align:top;text-align:left"
    for block in re.split(r"\n\s*\n", text):
        rows, i = block.split("\n"), 0
        while i < len(rows):
            kind = lambda s: "li" if s.startswith("- ") else "tr" if s.startswith("| ") else "kv" if re.match(r"^[^|\[]{1,24} \| .", s) else "p"
            k, group, first = kind(rows[i]), [], i
            while i < len(rows) and kind(rows[i]) == k: group.append(rows[i]); i += 1
            if k == "kv" and first and len(group) == 1: k = "p"  # 글 바로 아래 한 줄은 표가 아니라 연락처 같은 문장
            if k == "li": out.append('<ul style="margin:0 0 16px;padding-left:20px">' + "".join(f'<li style="margin:0 0 5px">{inline(g[2:], t)}</li>' for g in group) + "</ul>")
            elif k == "kv":
                cells = [g.split(" | ", 1) for g in group]
                out.append(f'<table role="presentation" cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin:0 0 16px;font-size:15px;line-height:1.6;border-top:1px solid {t["line"]}">' + "".join(f'<tr><td style="{td};padding-right:20px;color:{t["muted"]};white-space:nowrap">{inline(a, t)}</td><td style="{td}">{inline(b, t)}</td></tr>' for a, b in cells) + "</table>")
            elif k == "tr":
                cells = [[c.strip() for c in g.strip("| ").split("|")] for g in group]
                out.append(f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin:0 0 16px;font-size:15px;line-height:1.6;border-top:1px solid {t["ink"]}">' + "".join("<tr>" + "".join(f'<{"th" if n == 0 else "td"} style="{td};padding-right:20px{";white-space:nowrap" if c is not r[0] and len(c) <= 14 else ""}{";font-size:13px;color:" + t["muted"] if n == 0 else ""}">{inline(c, t)}</{"th" if n == 0 else "td"}>' for c in r) + "</tr>" for n, r in enumerate(cells)) + "</table>")
            else: out.append(f'<p style="margin:0 0 {4 if i < len(rows) else 16}px">' + "<br>".join(inline(g, t) for g in group) + "</p>")
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head><body style="margin:0"><div style="max-width:640px;font-family:{STACK};font-size:15px;line-height:1.7;color:{t["ink"]};word-break:keep-all;overflow-wrap:anywhere">' + "".join(out) + "</div></body></html>"


def plain(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"\1(\2)", text)
    out, head = [], None
    for line in text.split("\n"):
        cells = [c.strip() for c in line.strip("| ").split("|")] if line.startswith("| ") else None
        if cells and head: line = f"- {cells[0]} (" + ", ".join(f"{h}: {c}" for h, c in zip(head[1:], cells[1:])) + ")"  # 표는 '첫 칸 (이름: 값)'으로
        elif cells: head = cells; continue
        else: head, line = None, re.sub(r"^([^|]{1,24}) \| ", r"\1: ", line)
        out.append(line)
    return "\n".join(out).replace("\x1f", "|") + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["list", "show", "build"]); p.add_argument("name", nargs="?"); p.add_argument("--tone", default="정중")
    for a in ("--data", "--to", "--cc", "--thread", "--reply-to-message", "--text", "--theme", "--subject"): p.add_argument(a)
    p.add_argument("--attach", action="append"); p.add_argument("--out", default="/workspace/out/mail.json")
    a = p.parse_args(); book = templates()
    if a.action == "list":
        for k, v in book.items(): print(f"{k:18} {v['label']}  |  {v['subject']}")
        return
    if a.name and a.name not in book: sys.exit(f"없는 이름입니다: {a.name}. 있는 것: {', '.join(book)}")
    if a.action == "show":
        v = book[a.name]; print("제목:", v["subject"])
        for tone, text in v["tones"].items(): print(f"\n## {tone}\n{text}")
        slots = list(dict.fromkeys((m[2], bool(m[1])) for m in SLOT.finditer(v["subject"] + "".join(v["tones"].values()))))
        print("\n채울 자리:", ", ".join(k for k, o in slots if not o), "\n있으면 쓰는 자리:", ", ".join(k for k, o in slots if o) or "-"); return
    data = json.loads(pathlib.Path(a.data).read_text(encoding="utf-8")) if a.data else {}
    if a.text:
        first, body = pathlib.Path(a.text).read_text(encoding="utf-8").split("\n", 1); subject = first.removeprefix("제목:").strip()
    else: subject, body = book[a.name]["subject"], book[a.name]["tones"][a.tone]
    subject, miss1 = fill(a.subject or subject, data); body, miss2 = fill(body.strip(), data)
    page, out = render(body, a.theme or "cobalt"), pathlib.Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".html").write_text(page, encoding="utf-8")
    missing, look = list(dict.fromkeys(miss1 + miss2)), out.with_suffix(".html")
    if missing: print("! 아직 모르는 것(글에 〔확인 필요〕로 표시됨):", ", ".join(missing))
    if a.name == "out-of-office":
        write(out, {"enableAutoReply": not missing, "responseSubject": subject, "responseBodyHtml": page, "responseBodyPlainText": plain(body)})
        if missing: print("! 빈칸이 있어 자동 응답을 끈 상태로 만들었습니다. 채운 뒤 다시 실행하면 켜집니다")
        when = {k: v for k, v in (("startTime", millis(data.get("시작일"))), ("endTime", millis(data.get("종료일"), 1))) if v}
        if len(when) < 2: print("! 시작일과 종료일을 2027-01-01처럼 주면 켜고 끄는 때가 함께 들어갑니다. 지금은 바로 켜지고 끌 때까지 계속됩니다")
        print(call("gmail.settings.update", when or None, params={"kind": "vacation"}, inputPath=str(out)))
    elif a.name == "signature":
        write(out, {"signature": "<br>".join(inline(x, _theme(a.theme or "cobalt")) for x in body.split("\n"))})
        print(call("gmail.settings.send-as.patch", params={"sendAsEmail": "<보내는 주소>"}, inputPath=str(out)))
    else:
        compose = {"to": a.to.split(",") if a.to else [], "subject": subject, "html": page, "text": plain(body)}
        if a.cc: compose["cc"] = a.cc.split(",")
        if a.attach: compose["attachments"] = [{"path": str(pathlib.Path(x).resolve())} for x in a.attach]
        if a.reply_to_message: compose["headers"] = {"In-Reply-To": a.reply_to_message, "References": a.reply_to_message}
        write(out, {"compose": compose, **({"threadId": a.thread} if a.thread else {})})
        if not a.to: print("! 받는 사람이 비어 있습니다(--to)")
        unsure = re.findall(r"\S*[A-Za-z0-9)](?:\s?\S*[A-Za-z0-9)])?(?:을\(를\)|이\(가\)|은\(는\)|과\(와\)|이에요\(예요\)|\(으\)로)", subject + "\n" + body)
        if unsure: print("! 조사를 골라 고쳐 주세요:", ", ".join(dict.fromkeys(unsure)))
        if re.search("첨부|붙임", body) and not a.attach: print("! 글에 첨부 파일이 있다고 썼는데 --attach가 없습니다")
        for x in a.attach or []:
            if not pathlib.Path(x).exists(): print(f"! 첨부할 파일이 없습니다: {x}")
        print("제목:", subject)
        if missing or not a.to: print("초안으로(채우고 다시 만든 뒤에 보냅니다) ", call("gmail.drafts.create", inputPath=str(out)))
        else: print("보내기   ", call("gmail.messages.send", inputPath=str(out))); print("초안으로 ", call("gmail.drafts.create", inputPath=str(out)))
    print("미리보기 파일:", look)


if __name__ == "__main__":
    main()
