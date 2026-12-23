"""Docs·Sheets·Slides 키트가 함께 쓰는 색 테마와 출력 도구. 표준 라이브러리만 쓴다."""
import json, pathlib, sys

FONT = "Noto Sans KR"  # 맑은 고딕은 Google 편집기에 없다
# ink 제목·본문, accent 강조, soft 옅은 바탕, line 괘선, muted 보조 글자
THEMES = {
    "cobalt": dict(ink="#1B2430", accent="#1F5FBF", soft="#EEF3FB", line="#D3DAE4", muted="#5B6675"),
    "pine": dict(ink="#1D2A25", accent="#1F6B4F", soft="#EDF4F0", line="#D2DCD6", muted="#56655D"),
    "wine": dict(ink="#2B1D21", accent="#8A2F45", soft="#F8EFF1", line="#E2D5D8", muted="#6B5A5F"),
    "ember": dict(ink="#2B2119", accent="#B0440F", soft="#FBF1EA", line="#E5D9CF", muted="#6B5D51"),
    "mono": dict(ink="#17191C", accent="#17191C", soft="#F2F3F5", line="#D6D8DC", muted="#5A5F66"),
}
TONES = {"good": ("#1E6B45", "#E4F3EA"), "warn": ("#805200", "#FCF0D6"), "bad": ("#A8261D", "#FBE7E5"),
         "info": ("#1F5FBF", "#E6EEFA"), "idle": ("#5B6675", "#EEF0F3")}


def use(name, value, plain):
    """선택 기능을 쓸지: 인자가 먼저, 없으면 명령줄의 --plain(모두 끔)이나 --no-<이름>(하나만 끔)."""
    if value is not None: return value
    return not (plain or "--plain" in sys.argv or f"--no-{name}" in sys.argv)


def args(n):
    """--로 시작하는 선택을 뺀 n번째 명령줄 인자."""
    rest = [a for a in sys.argv if not a.startswith("--")]
    return rest[n] if len(rest) > n else None


def warn(text):
    print("! " + text, file=sys.stderr)


def theme(name="cobalt", **over):
    """theme("pine") 또는 회사 색: theme("mono", accent="#0F4C81", soft="#EAF1F7")."""
    return {**THEMES[name], **{k: v for k, v in over.items() if v}}


def rgb(hex_):
    h = hex_.lstrip("#")
    return {k: round(int(h[i:i + 2], 16) / 255, 4) for k, i in (("red", 0), ("green", 2), ("blue", 4))}


def u16(s):
    """Google 편집기의 글자 위치는 UTF-16 단위다(이모지는 2)."""
    return len(s.encode("utf-16-le")) // 2


def call(command, body=None, **inp):
    """cli_harness에 그대로 넣는 한 줄: <command>  <input>."""
    out = {"account": "<alias>"}
    for k in ("params", "body"):
        v = inp.pop(k, None) if k != "body" else body
        if v is not None:
            out[k] = json.dumps(v, ensure_ascii=False)
    return f"{command}  {json.dumps({**out, **inp}, ensure_ascii=False)}"


def outdir():
    p = pathlib.Path(args(1) or "/workspace/out").expanduser().resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def write(path, body):
    path = pathlib.Path(path)
    path.write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path
