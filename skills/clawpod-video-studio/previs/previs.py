"""3D previs from one scene file: who stands where, what the camera does, how long each shot is.

    blender -b --factory-startup -P previs.py -- scene.json out [--board] [--shots 2,3]
    python3 previs.py scene.json out          no Blender: only the text files and the hints, in a second

Writes into out/: previs.mp4 (clean, for the video model), previs-notes.mp4 and storyboard-N.png (for people),
clips/ (one clip per generation), frames/ (first and last frame of each shot), prompts.md, project-tables.md (for project.md),
hints.txt, previs.blend.
--board renders only the storyboard frames; --shots renders those shots again and keeps the others.
The scene format is described in references/previs.md.
"""
import json
import math
import os
import random
import re
import sys

try:
    import bpy
except ImportError:  # plain Python: framing, positions, prompts and hints only
    bpy = None

# ---------------------------------------------------------------- small vector helpers (3-tuples, rows of a 3x3)


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def unit(a): return mul(a, 1 / (length(a) or 1))
def mix(a, b, w): return a + (b - a) * w if isinstance(a, (int, float)) else tuple(x + (y - x) * w for x, y in zip(a, b))
def clamp(x, lo, hi): return max(lo, min(hi, x))
def smooth(x): x = clamp(x, 0, 1); return x * x * (3 - 2 * x)
def apply(m, v): return (dot(m[0], v), dot(m[1], v), dot(m[2], v))
def turned(m, v): return tuple(m[0][i] * v[0] + m[1][i] * v[1] + m[2][i] * v[2] for i in range(3))  # inverse
def matmul(a, b): return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
def columns(x, y, z): return tuple(zip(x, y, z))
def angle_mix(a, b, w): return a + ((b - a + math.pi) % (2 * math.pi) - math.pi) * w


def rot(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return {"x": ((1, 0, 0), (0, c, -s), (0, s, c)), "y": ((c, 0, s), (0, 1, 0), (-s, 0, c)), "z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis]


def quaternion(m):
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        return (s / 4, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s)
    i = max(range(3), key=lambda k: m[k][k])
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(1e-9, 1 + m[i][i] - m[j][j] - m[k][k])) * 2
    q = [(m[k][j] - m[j][k]) / s, 0, 0, 0]
    q[1 + i], q[1 + j], q[1 + k] = s / 4, (m[j][i] + m[i][j]) / s, (m[k][i] + m[i][k]) / s
    return tuple(q)


# ---------------------------------------------------------------- words

COLORS = {  # name: (rgb, Korean, words for the prompt)
    "lime": ((.55, .85, .12), "연두", "lime-green"), "sky": ((.25, .68, .98), "하늘", "sky-blue"),
    "pink": ((1, .42, .68), "분홍", "pink"), "orange": ((1, .50, .10), "주황", "orange"),
    "yellow": ((1, .82, .10), "노랑", "yellow"), "red": ((.88, .16, .14), "빨강", "red"),
    "blue": ((.16, .30, .85), "파랑", "royal-blue"), "violet": ((.56, .34, .90), "보라", "violet"),
    "teal": ((.05, .62, .58), "청록", "teal"), "green": ((.16, .55, .25), "초록", "green"),
    "tan": ((.80, .64, .44), "베이지", "tan"), "brown": ((.45, .29, .18), "갈색", "brown"),
    "white": ((.93, .93, .92), "흰색", "white"), "black": ((.10, .10, .12), "검정", "black"),
    "grey": ((.70, .71, .72), "회색", "grey"), "dark": ((.40, .42, .46), "진회색", "dark-grey"),
}
CAST_COLORS = ["lime", "sky", "pink", "orange", "violet", "yellow", "teal", "red"]
FRONT, REAR = (1, .96, .62), (.90, .08, .06)  # the two ends of a vehicle
FACE = (1, .95, .82)  # the side of the head where the face is
SIZES = {  # name: (frame height in body heights, Korean, English)
    "extreme wide": (5.0, "익스트림 와이드", "extreme wide shot"), "wide": (2.1, "와이드", "wide shot"),
    "full": (1.22, "풀샷", "full shot"), "cowboy": (.80, "니샷", "knee-up shot"), "medium": (.56, "미디엄", "medium shot, waist up"),
    "medium close": (.39, "미디엄 클로즈업", "medium close-up, chest up"), "close": (.24, "클로즈업", "close-up"),
    "extreme close": (.12, "익스트림 클로즈업", "extreme close-up"),
}
SHORT_SIZES = {"ews": "extreme wide", "ws": "wide", "fs": "full", "mls": "cowboy", "ms": "medium", "mcu": "medium close", "cu": "close", "ecu": "extreme close"}
SIDES = {"front": 0, "front-left": 38, "left": 90, "back-left": 142, "back": 180, "back-right": -142, "right": -90, "front-right": -38}
COMPASS = {"east": 0, "north-east": 45, "north": 90, "north-west": 135, "west": 180, "south-west": -135, "south": -90, "south-east": -45}
LEVELS = {"stand": 1.0, "sit": .76, "low": .55, "lie": 1.0}  # how tall the capsule is: the only thing a body does here
ANGLES = {"eye": (None, "눈높이"), "low": (14, "로우 앵글"), "worm": (34, "바닥에서 올려봄"), "high": (-28, "하이 앵글"), "top": (-88, "부감")}  # degrees the camera looks up
CROPS = [(.16, "extreme close", "face filling the frame"), (.28, "close", "head and shoulders"), (.40, "medium close", "from the chest up"), (.60, "medium", "from the waist up"), (.82, "cowboy", "from the knees up")]  # how much of a standing body is seen below the top of the head
PLACEMENT = {"on", "size", "from", "angle", "height", "distance", "lens", "frame", "headroom", "over", "pov", "shoulder", "pos", "look"}
EYE = {"extreme wide": .90, "wide": .82, "full": .70, "cowboy": .74, "medium": .84}  # usual camera height as a share of the person
MOVES = {  # name: (channel, sign, Korean, English, usual amount)
    "hold": (None, 0, "멈춤", "hold", 0),
    "dolly in": ("dist", -1, "다가가기", "dolly in", .25), "dolly out": ("dist", 1, "물러나기", "dolly out", .35),
    "truck left": ("truck", -1, "왼쪽으로 이동", "truck left", .8), "truck right": ("truck", 1, "오른쪽으로 이동", "truck right", .8),
    "pedestal up": ("ped", 1, "카메라 올리기", "pedestal up", .5), "pedestal down": ("ped", -1, "카메라 내리기", "pedestal down", .5),
    "crane up": ("crane", 1, "크레인 업", "crane up", 1.5), "crane down": ("crane", -1, "크레인 다운", "crane down", 1.5),
    "pan left": ("pan", -1, "왼쪽 팬", "pan left", 25), "pan right": ("pan", 1, "오른쪽 팬", "pan right", 25), "pan to": ("pan", 1, "팬", "pan", 0), "whip pan": ("pan", 1, "휩팬", "whip pan", 60),
    "tilt up": ("tilt", 1, "틸트 업", "tilt up", 15), "tilt down": ("tilt", -1, "틸트 다운", "tilt down", 15),
    "roll left": ("roll", -1, "왼쪽으로 기울이기", "roll left", 8), "roll right": ("roll", 1, "오른쪽으로 기울이기", "roll right", 8),
    "arc left": ("arc", -1, "왼쪽으로 돌기", "arc left", 40), "arc right": ("arc", 1, "오른쪽으로 돌기", "arc right", 40),
    "zoom in": ("zoom", 1, "줌 인", "zoom in", .4), "zoom out": ("zoom", -1, "줌 아웃", "zoom out", .4),
    "dolly zoom in": ("dz", -1, "돌리 줌(다가가며)", "dolly zoom, moving in", .4), "dolly zoom out": ("dz", 1, "돌리 줌(물러나며)", "dolly zoom, moving back", .6),
    "follow": (None, 0, "따라가기", "follow", 0), "watch": (None, 0, "눈으로 좇기", "watch", 0), "go": (None, 0, "이동", "go", 0), "fly": (None, 0, "날아가기", "fly", 0), "focus": (None, 0, "초점 이동", "focus", 0),
}
MOUNTS = {  # degrees, centimetres, beats per second, Korean, English
    "handheld": (.45, 1.4, .8, "핸드헬드", "Handheld: small natural sway of a careful operator."), "nervous": (1.1, 3.0, 1.5, "거친 핸드헬드", "Nervous handheld: restless, quick corrections."),
    "gimbal": (.10, .8, .35, "짐벌", "Gimbal: floating, almost no shake."), "car": (.22, .7, 4.5, "차량 거치", "Mounted on a moving vehicle: fine fast vibration."),
}


# ---------------------------------------------------------------- reading the scene file: other film words, wrong keys, wrong names

ALIASES = {
    "color": {"purple": "violet", "mint": "teal", "navy": "blue", "beige": "tan", "gray": "grey", "cyan": "sky", "magenta": "pink", "gold": "yellow", "silver": "grey", "darkgrey": "dark"},
    "size": {"close-up": "close", "closeup": "close", "extreme close-up": "extreme close", "medium close-up": "medium close", "long": "wide", "establishing": "extreme wide", "extreme long": "extreme wide", "knee": "cowboy", "american": "cowboy", "medium long": "cowboy", "full body": "full", "waist": "medium", "bust": "medium close"},
    "angle": {"eye level": "eye", "eye-level": "eye", "low angle": "low", "high angle": "high", "overhead": "top", "top-down": "top", "bird": "top", "bird's eye": "top", "worm's eye": "worm", "worm's-eye": "worm", "ground": "worm"},
    "from": {"behind": "back", "rear": "back", "profile": "left", "side": "left", "three-quarter": "front-left", "rear-left": "back-left", "rear-right": "back-right"},
    "mount": {"steadicam": "gimbal", "stabilizer": "gimbal", "vehicle": "car", "hand-held": "handheld", "shaky": "nervous"},
    "ease": {"linear": "none", "constant": "none", "smooth": "soft", "ease-in": "in", "ease in": "in", "ease-out": "out", "ease out": "out", "ease-in-out": "in-out", "ease in-out": "in-out", "bounce": "overshoot"},
    "do": {"push in": "dolly in", "push": "dolly in", "move in": "dolly in", "track in": "dolly in", "dolly forward": "dolly in", "dolly": "dolly in", "pull out": "dolly out", "pull back": "dolly out", "track out": "dolly out", "dolly back": "dolly out",
           "orbit": "arc right", "arc": "arc right", "circle": "arc right", "orbit left": "arc left", "orbit right": "arc right", "crane": "crane up", "boom up": "crane up", "jib up": "crane up", "boom down": "crane down", "jib down": "crane down", "pedestal": "pedestal up", "rise": "pedestal up", "lower": "pedestal down",
           "track left": "truck left", "slide left": "truck left", "track right": "truck right", "slide right": "truck right", "truck": "truck right", "slide": "truck right", "tilt": "tilt up", "pan": "pan right", "roll": "roll right", "zoom": "zoom in",
           "whip": "whip pan", "swish pan": "whip pan", "dolly zoom": "dolly zoom in", "vertigo": "dolly zoom in", "zolly": "dolly zoom in", "track": "follow", "tracking": "follow", "lead": "follow", "side-track": "follow", "track with": "follow", "pan with": "watch",
           "static": "hold", "locked": "hold", "still": "hold", "pause": "hold", "drone": "fly", "flythrough": "fly", "fly through": "fly", "rack focus": "focus", "focus pull": "focus", "reframe": "go"},
    "medium": {"photo": "photoreal", "realistic": "photoreal", "live action": "photoreal", "live-action": "photoreal", "anime": "2d animation", "2d": "2d animation", "cartoon": "2d animation", "3d": "3d animation", "cg": "3d animation", "clay": "claymation", "stop motion": "claymation", "stop-motion": "claymation", "illustration": "illustrated"},
}
KEYS = {
    "장면 파일": {"title", "aspect", "fps", "pixels", "style", "medium", "cast", "places", "props", "clips", "shots"},
    "cast": {"en", "color", "height", "role", "words", "ref"},
    "places": {"en", "kind", "size", "light", "walls", "floor", "openings", "open", "items", "words", "ref", "seed"},
    "openings": {"wall", "kind", "x", "z", "size"},
    "items": {"kind", "name", "en", "at", "on", "turn", "tilt", "size", "color", "front", "words", "ref", "place"},
    "shots": {"id", "seconds", "place", "what", "en", "say", "text", "text at", "text time", "sound ko", "sound", "camera", "act", "frames at", "cross"},
    "camera": PLACEMENT | {"moves", "mount", "roll", "sensor", "f", "framed at"},
    "moves": PLACEMENT | {"do", "by", "to", "for", "t", "with", "when", "ease", "hard", "speed", "who", "lag", "keep", "path"},
    "act": {"t", "at", "to", "path", "by", "pace", "face", "as", "on", "in", "seat", "hold", "turn", "tilt", "ease", "sideways"},
}
OLD_KEYS = {"move": "moves", "duration": "seconds", "length": "seconds", "colour": "color", "pose": "as", "dutch": "roll", "fov": "lens", "zoom": "lens", "speed": "pace", "look at": "look", "target": "on", "description": "what", "dialogue": "say", "line": "say", "caption": "text"}


def tidy(data):
    """The scene file with common other words understood. Returns (data, what stops it, what was read differently), all in one go."""
    import difflib
    stop, notes = [], []
    number = lambda v: float(v) if isinstance(v, str) and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", v) else v

    def keys(thing, kind, where):
        out = {}
        for key, value in thing.items():
            if key not in KEYS[kind]:
                near = OLD_KEYS.get(key) if OLD_KEYS.get(key) in KEYS[kind] else next(iter(difflib.get_close_matches(key, KEYS[kind], 1, .72)), None)
                if near and near not in thing:
                    notes.append(f"{where}: \"{key}\"를 \"{near}\"로 읽었습니다.")
                    key = near
                else:
                    notes.append(f"{where}: \"{key}\"는 모르는 말이라 쓰지 않았습니다. 쓸 수 있는 말: {', '.join(sorted(KEYS[kind]))}")
                    continue
            out[key] = value
        return out

    def word(thing, key, known, where, fallback=None):
        value = thing.get(key)
        if not isinstance(value, str):
            return
        low = value.strip().lower()
        low = ALIASES.get(key, {}).get(low, low)
        if key == "size":
            low = SHORT_SIZES.get(low, low)
            low = ALIASES["size"].get(low.removesuffix(" shot"), low.removesuffix(" shot"))
        if low in known:
            thing[key] = low
            plain = value.strip().lower()
            if low != plain and SHORT_SIZES.get(plain) != low and plain.removesuffix(" shot") != low:
                notes.append(f"{where}: \"{value}\"를 \"{low}\"로 읽었습니다.")
            return
        near = next(iter(difflib.get_close_matches(low, known, 1, .72)), None)
        if near or fallback is not None:
            thing[key] = near or fallback
            if near is None and fallback == "":
                del thing[key]
            notes.append(f"{where}: {key} \"{value}\"는 모르는 말이라 " + (f"\"{near or fallback}\"로 읽었습니다." if near or fallback else "정해진 값으로 두었습니다.") + f" 쓸 수 있는 말: {', '.join(sorted(known))}")
        else:
            stop.append(f"{where}: {key} \"{value}\"는 모르는 말입니다. 쓸 수 있는 말: {', '.join(sorted(known))}")

    def colour(thing, where, fallback):
        if isinstance(thing.get("color"), str) and not re.fullmatch(r"#[0-9a-fA-F]{6}", thing["color"]):
            word(thing, "color", COLORS, where, fallback)

    def positive(thing, key, where, need=False):
        value = thing[key] = number(thing.get(key))
        if value is None and not need:
            del thing[key]
        elif not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            if need:
                stop.append(f"{where}: \"{key}\"에 0보다 큰 숫자를 적으세요.")
            else:
                notes.append(f"{where}: {key} {value!r}는 쓸 수 없어 정해진 값으로 두었습니다.")
                del thing[key]

    if not isinstance(data, dict) or not isinstance(data.get("shots"), list) or not data["shots"]:
        return data, ["\"shots\"에 샷이 하나 이상 있어야 합니다."], notes
    data = keys(data, "장면 파일", "장면 파일")
    if not re.fullmatch(r"\d+(\.\d+)?\s*[:x/]\s*\d+(\.\d+)?", str(data.get("aspect", "16:9"))):
        stop.append(f"aspect {data['aspect']!r}: \"16:9\"처럼 적으세요.")
    data["aspect"] = re.sub(r"\s*[x/]\s*", ":", str(data.get("aspect", "16:9")))
    for key in ("fps", "pixels"):
        positive(data, key, "장면 파일")
    if isinstance(data.get("medium"), str):
        data["medium"] = ALIASES["medium"].get(data["medium"].strip().lower(), data["medium"].strip())
    data["cast"] = {name: keys(cast or {}, "cast", name) for name, cast in (data.get("cast") or {}).items()}
    for i, (name, cast) in enumerate(data["cast"].items()):
        colour(cast, name, CAST_COLORS[i % len(CAST_COLORS)])
        positive(cast, "height", name)
        cast.setdefault("color", next((c for c in CAST_COLORS if c not in [o.get("color") for o in data["cast"].values()]), CAST_COLORS[i % len(CAST_COLORS)]))
    used = [c["color"] for c in data["cast"].values()]
    if len(set(map(str, used))) < len(used):
        notes.append("cast: 같은 색을 쓰는 사람이 있습니다. 영상 모델이 구별하도록 색을 다르게 하세요.")
    places = data["places"] = {name: keys(place, "places", name or "places") for name, place in (data.get("places") or {"": {"kind": "open"}}).items()}
    for name, place in places.items():
        place.setdefault("kind", "open")
        if place["kind"] == "studio":
            place["kind"] = "open"
        word(place, "kind", {"room", "street", "open"}, f"장소 {name}")
        for key in ("walls", "floor"):
            if isinstance(place.get(key), str) and not place[key].startswith("#") and place[key] not in COLORS:
                notes.append(f"장소 {name}: {key} 색 \"{place[key]}\"를 몰라 기본색으로 두었습니다.")
                del place[key]
        place["openings"] = [keys(o, "openings", f"장소 {name}") for o in place.get("openings", [])]
        place["items"] = [keys(o, "items", f"장소 {name}") for o in place.get("items", [])]
    data["props"] = [keys(o, "items", "props") for o in data.get("props", [])]
    names, renamed = set(data["cast"]), {}
    taken = {item.get("name") for item in data["props"]}
    for place, content in places.items():  # two places may both have a "의자": inside a shot the name means the one that is there
        own = {item["name"] for item in content["items"] if item.get("name")}
        renamed[place] = {name: f"{name}({place})" for name in own & taken}
        for item in content["items"]:
            item.update({k: renamed[place].get(item[k], item[k]) for k in ("name", "on") if isinstance(item.get(k), str)})
        taken |= own
    for item in data["props"] + [o for place in places.values() for o in place["items"]]:
        where = item.get("name") or item.get("kind") or "물건"
        item.setdefault("kind", "box")
        if "size" not in item:
            word(item, "kind", KINDS, where)
        colour(item, where, "")
        if item.get("name") in data["cast"]:
            stop.append(f"{where}: 사람과 물건의 이름이 같습니다. 하나를 바꾸세요.")
        names.add(item.get("name") or item["kind"])
        if item.get("place") and item["place"] not in places:
            stop.append(f"{where}: \"{item['place']}\"라는 장소가 없습니다. 있는 장소: {', '.join(places)}")
    for item in data["props"] + [o for place in places.values() for o in place["items"]]:
        if isinstance(item.get("on"), str) and item["on"] not in names:
            stop.append(f"{item.get('name') or item['kind']}: \"{item['on']}\"라는 물건이 없습니다. items에 name을 적으세요.")
    known = lambda what, where: stop.append(f"{where}: \"{what}\"{josa(what, '이가')[len(what):]} 없습니다. 있는 이름: {', '.join(sorted(names))}") if isinstance(what, str) and what not in names and not re.fullmatch(r".+ \d+", what) else None
    shots, last, stands = [], next(iter(places)), {}
    for i, raw in enumerate(data["shots"]):
        where = f"샷 {raw.get('id', i + 1)}"
        shot = keys(raw, "shots", where)
        positive(shot, "seconds", where, True)
        shot["place"] = last = shot.get("place", last)
        there = renamed.get(last, {})
        swap = lambda v: there.get(v, v) if isinstance(v, str) else [swap(x) for x in v] if isinstance(v, list) else {there.get(k, k): x if k in ("what", "en", "say", "text") else swap(x) for k, x in v.items()} if isinstance(v, dict) else v
        if there:
            shot.update({k: swap(shot[k]) for k in ("camera", "act") if shot.get(k)})
        if last not in places:
            stop.append(f"{where}: \"{last}\"라는 장소가 없습니다. 있는 장소: {', '.join(places)}")
        if shot.get("text at") not in (None, "upper", "center", "lower"):
            notes.append(f"{where}: \"text at\"은 upper, center, lower 중 하나입니다.")
            del shot["text at"]
        camera = shot["camera"] = keys(shot.get("camera") or {}, "camera", f"{where} 카메라")
        moves = camera.get("moves", [])
        moves = [{"do": m} if isinstance(m, str) else keys(m, "moves", f"{where} 카메라") for m in ([moves] if isinstance(moves, (str, dict)) else moves)]
        for m in list(moves):
            m.setdefault("do", "go" if set(m) & PLACEMENT else "hold")
            if ALIASES["mount"].get(m["do"], m["do"]) in MOUNTS:  # "handheld" is how the camera is held, not a move
                camera.setdefault("mount", m["do"])
                moves.remove(m)
                continue
            korean = {v[2]: k for k, v in MOVES.items()}
            if m["do"] in korean:
                notes.append(f"{where} 카메라: \"{m['do']}\"를 \"{korean[m['do']]}\"로 읽었습니다.")
                m["do"] = korean[m["do"]]
            if m["do"] == "pan" and isinstance(m.get("to"), str):
                m["do"] = "pan to"
            for key in ("by", "speed", "for", "lag"):
                if key in m:
                    m[key] = number(m[key])
            word(m, "do", MOVES, f"{where} 카메라")
            word(m, "ease", EASES, f"{where} 카메라", "in-out")
            if isinstance(m.get("to"), str) and m["to"] not in names:
                probe = {"size": m["to"]}
                word(probe, "size", SIZES, f"{where} 카메라")
                m["to"] = probe["size"]
        camera["moves"] = moves
        for part in [camera, *moves]:
            for key, table in (("size", SIZES), ("angle", ANGLES), ("from", {**SIDES, **COMPASS})):
                part_value = number(part.get(key))
                if part_value is not None:
                    part[key] = part_value
                word(part, key, table, f"{where} 카메라")
            for key in ("lens", "distance", "sensor", "f"):
                if key in part:
                    positive(part, key, f"{where} 카메라")
            for key in ("on", "over", "pov", "who"):
                for name in part[key] if isinstance(part.get(key), list) else [part.get(key)]:
                    known(name, f"{where} 카메라")
            if part.get("look") != "ahead":
                known(part.get("look"), f"{where} 카메라")
            for name in part.get("when", [])[:2]:
                known(name, f"{where} 카메라")
        if isinstance(camera.get("mount"), str):
            word(camera, "mount", {**MOUNTS, "tripod": 0, "dolly": 0}, f"{where} 카메라")
            if camera.get("mount") in ("tripod", "dolly"):
                del camera["mount"]
        acts = {}
        for name, act in (shot.get("act") or {}).items():
            known(name, where)
            steps = None if act is None else [keys(step, "act", f"{where} {name}") for step in (act if isinstance(act, list) else [act])]
            for step in steps or []:
                for key in ("to", "hold", "on", "in"):
                    known(step.get(key), f"{where} {name}")
                if isinstance(step.get("face"), str) and step["face"] not in COMPASS:
                    known(step["face"], f"{where} {name}")
                if "as" in step:
                    word(step, "as", LEVELS, f"{where} {name}", "stand")
                if step.get("in") and step.get("seat", "driver") not in CAR_SEATS:
                    word(step, "seat", CAR_SEATS, f"{where} {name}", "passenger")
            first = steps[0] if steps else {}
            if len(first.get("path") or []) > 1 and not {"at", "on", "in"} & set(first) and stands.get(name) != last:  # not here before: the way begins at its first point
                first["at"], first["path"] = first["path"][0], first["path"][1:]
            stands[name] = last if steps else None
            acts[name] = steps if steps is None or len(steps) != 1 else steps[0]
        shot["act"] = acts
        shots.append(shot)
    data["shots"] = shots
    ids = [shot.get("id", i + 1) for i, shot in enumerate(shots)]
    clips = []
    for clip in data.get("clips") or []:
        good = [n for n in (clip if isinstance(clip, list) else [clip]) if n in ids and not any(n in c for c in clips)]
        if good != (clip if isinstance(clip, list) else [clip]):
            notes.append(f"clips {clip}: 없는 샷이나 두 번 나온 샷을 뺐습니다.")
        if good:
            clips.append(good)
    missing = [n for n in ids if not any(n in c for c in clips)]
    if clips and missing:
        notes.append(f"clips에 없는 샷 {', '.join(map(str, missing))}: 샷마다 클립 하나로 만들었습니다.")
    data["clips"] = sorted(clips + [[n] for n in missing], key=lambda c: ids.index(c[0]))
    return data, list(dict.fromkeys(stop)), list(dict.fromkeys(notes))


def ramp(k, start, end):
    """Speed rises over the first `start` of the way, stays constant, and falls over the last `end`; the way covered at k (0..1)."""
    top = 1 / (1 - start / 2 - end / 2)
    up = lambda x, long: top * long * ((x / long) ** 3 - (x / long) ** 4 / 2) if long else 0  # the integral of a smooth start
    if k < start:
        return up(k, start)
    if k > 1 - end:
        return 1 - up(1 - k, end)
    return top * start / 2 + top * (k - start)


def settle(k, over):
    """Arrives fast, goes a little too far and comes back."""
    if k < .6:
        return (1 + over) * ramp(k / .6, .35, .5)
    return 1 + over * (1 - ramp((k - .6) / .4, .5, .5))


EASES = {"in-out": lambda k: ramp(k, .35, .35), "in": lambda k: ramp(k, .5, 0), "out": lambda k: ramp(k, 0, .5), "none": lambda k: k, "soft": lambda k: ramp(k, .5, .5), "whip": lambda k: ramp(k, .3, .45), "snap": lambda k: settle(k, .05), "overshoot": lambda k: settle(k, .12)}
EASE_WORDS = {"in-out": ("", "easing in and out"), "in": ("천천히 출발", "starting gently"), "out": ("끝에서 멈춤", "easing to a stop"), "none": ("일정한 속도", "constant speed"), "soft": ("아주 부드럽게", "very soft start and stop"), "whip": ("", "sharp stop"), "snap": ("탁 멈춤", "snapping into place"), "overshoot": ("조금 지나쳤다 돌아옴", "overshooting slightly and settling")}


def soften(curve_, t, total, reach=.12):
    """A value averaged over a short moment, mirrored at both ends of the shot so that start, end and a steady speed stay exact."""
    out = 0.0
    for d, w in ((-3, .06), (-2, .13), (-1, .19), (0, .24), (1, .19), (2, .13), (3, .06)):
        u = t + d * reach / 3
        out += w * (2 * curve_(0) - curve_(-u) if u < 0 else 2 * curve_(total) - curve_(2 * total - u) if u > total else curve_(u))
    return out


def between(a, b, w):
    """Part of the way from one view to another, round the subject rather than through it."""
    p, q = sub(a["pos"], a["aim"]), sub(b["pos"], b["aim"])
    turn, far = angle_mix(math.atan2(p[1], p[0]), math.atan2(q[1], q[0]), w), mix(math.hypot(p[0], p[1]), math.hypot(q[0], q[1]), w)
    aim = mix(a["aim"], b["aim"], w)
    return {"aim": aim, "pos": add(aim, (far * math.cos(turn), far * math.sin(turn), mix(p[2], q[2], w))), "lens": math.exp(mix(math.log(a["lens"]), math.log(b["lens"]), w)), "offset": mix(a["offset"], b["offset"], w)}


MEDIA = {  # what the plain shapes become
    "photoreal": "living people with natural bodies, gestures, acting and emotion, real materials, light, weather and detail",
    "2d animation": "hand-drawn animated characters with clear silhouettes, expressive poses, acting and emotion, line art and painted backgrounds, drawn light and effects; nothing photographic",
    "3d animation": "stylised 3D animated characters with appealing shapes, expressive acting and emotion, designed materials, light and sets; not live action",
    "claymation": "handmade clay puppets moving in stop motion, with fingerprints in the clay, expressive acting and emotion, miniature sets and practical little lamps; not live action",
    "illustrated": "illustrated characters moving through a painted world, visible brush and paper, expressive acting and emotion, drawn light and weather; nothing photographic",
}


def medium_of(data):
    """`medium` of the scene, or the one its style line speaks of."""
    if data.get("medium"):
        return data["medium"]
    style = data.get("style", "").lower()
    if re.search(r"no photoreal|not photoreal|photoreal|live.action|film still", style) and not re.search(r"no photoreal|not photoreal", style):
        return "photoreal"
    for words, medium in ((r"clay|stop.motion|puppet", "claymation"), (r"3d anim|cgi anim|3d cartoon", "3d animation"), (r"anime|2d|cel.shad|cartoon|hand.drawn|animation", "2d animation"), (r"watercolou?r|illustrat|painted world", "illustrated")):
        if re.search(words, style):
            return medium
    return "photoreal"


def rgb(value):
    if isinstance(value, str) and value.startswith("#"):
        return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return COLORS[value][0] if isinstance(value, str) else tuple(value)


# ---------------------------------------------------------------- shapes: lists of (vertices, faces, colour)


def loft(rings, colour, n=24):
    """Rings of (z, half length x, half width y), bottom to top."""
    verts = [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z) for z, rx, ry in rings for i in range(n)]
    faces = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rings) - 1) for i in range(n)]
    return (verts, faces + [tuple(range(n - 1, -1, -1)), tuple(range((len(rings) - 1) * n, len(rings) * n))], colour)


def dome(z, r, squash, up):
    """Rings of half a ball, for the ends of a capsule."""
    angles = [math.radians(a) for a in (86, 70, 50, 30, 12)]
    rings = [(z + math.sin(a) * r * squash * (1 if up else -1), math.cos(a) * r, math.cos(a) * r) for a in angles]
    return rings[::-1] if up else rings


def box(size, at, colour, ends=None):
    """A box standing on `at`; `ends` paints the front (+x) and the rear face."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    verts = [(at[0] + sx * x, at[1] + sy * y, at[2] + h) for h in (0, z) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    front, rear = (3, 0, 4, 7), (1, 2, 6, 5)
    sides = [(0, 1, 5, 4), (2, 3, 7, 6), (3, 2, 1, 0), (4, 5, 6, 7)]
    if not ends:
        return [(verts, sides + [front, rear], colour)]
    return [(verts, sides, colour), (verts, [front], ends[0]), (verts, [rear], ends[1])]


def quad(points, colour):
    return (list(points), [tuple(range(len(points)))], colour)


def shift(parts, by):
    return [([add(v, by) for v in verts], faces, colour) for verts, faces, colour in parts]


KINDS = {  # one plain solid each, at its real size: (length along the front direction x, width y, height z), round or not
    "box": ((.5, .5, .5), 0), "cylinder": ((.5, .5, .5), 1), "ball": ((.4, .4, .4), 2),
    "table": ((.8, 1.4, .73), 0), "round table": ((.8, .8, .73), 1), "desk": ((.7, 1.4, .73), 0), "counter": ((.65, 2.4, 1.0), 0), "chair": ((.46, .46, .45), 0), "stool": ((.36, .36, .66), 1),
    "sofa": ((.9, 2.0, .44), 0), "bench": ((.5, 1.6, .45), 0), "bed": ((2.0, 1.4, .50), 0), "shelf": ((.35, 1.4, 1.9), 0), "fridge": ((.7, .8, 1.8), 0), "screen": ((.06, 1.2, .72), 0),
    "laptop": ((.24, .33, .02), 0), "phone": ((.012, .075, .155), 0), "book": ((.03, .16, .22), 0), "parcel": ((.36, .26, .22), 0), "bag": ((.16, .34, .30), 0), "camera": ((.18, .10, .12), 0),
    "cup": ((.085, .085, .11), 1), "tumbler": ((.09, .09, .22), 1), "bottle": ((.075, .075, .24), 1), "can": ((.066, .066, .12), 1), "jar": ((.08, .08, .08), 1), "tube": ((.055, .055, .16), 1),
    "umbrella": ((1.1, 1.1, .22), 3), "folded umbrella": ((.07, .07, .90), 1), "lamp": ((.35, .35, 1.5), 1), "post": ((.14, .14, 5.0), 1), "tree": ((2.2, 2.2, 5.0), 3), "plant": ((.5, .5, 1.1), 3), "sign": ((.1, 1.2, 2.2), 0),
    "wall": ((.12, 3, 2.6), 0), "platform": ((2, 2, .3), 0), "building": ((8, 9, 10), 0),
    "car": ((4.5, 1.82, 1.46), 0), "van": ((5.0, 1.98, 2.05), 0), "truck": ((6.5, 2.2, 2.8), 0), "bus": ((10.5, 2.5, 3.1), 0), "train": ((20, 2.9, 3.6), 0),
    "bicycle": ((1.7, .10, .50), 0), "motorbike": ((1.9, .35, .60), 0), "scooter": ((1.1, .15, .12), 0), "skateboard": ((.82, .21, .12), 0), "boat": ((5, 2, .8), 0), "animal": ((.75, .25, .55), 0),
}
VEHICLES = {"car", "van", "truck", "bus", "train", "bicycle", "motorbike", "scooter", "skateboard", "boat", "animal"}
OUTDOOR_TONES = {"tree": (.55, .66, .52), "plant": (.55, .66, .52), "umbrella": "red", "folded umbrella": "red", "table": "tan", "round table": "tan", "desk": "tan", "counter": "tan", "bench": "tan", "shelf": "tan"}
ON = {"bicycle": (.25, .85), "motorbike": (.25, .80), "chair": (0, .76), "stool": (.15, .80), "sofa": (0, .74), "bench": (0, .76)}  # base of the capsule and its share of full height
CAR_SEATS = {"driver": (.10, .40), "passenger": (.10, -.40), "back-left": (-.85, .40), "back-right": (-.85, -.40)}


def shape(item, topless=False):
    """One solid for a thing. Origin at the middle of its base, front toward +x."""
    kind = item["kind"]
    size, form = KINDS.get(kind, (None, 0))
    d, w, h = size = tuple(item.get("size") or size)
    c = item.get("color") or OUTDOOR_TONES.get(kind, "grey")
    ends = (FRONT, REAR) if kind in VEHICLES else ("white", c) if item.get("front") else None
    if kind in ("car", "van"):  # a low box and a cabin; without the cabin when somebody inside has to be seen
        low = h * .62
        return box((d, w, low - .2), (0, 0, .2), c, ends) + ([] if topless else box((d * (.72 if kind == "van" else .50), w * .88, h - low), (-d * .06, 0, low), c))
    if form == 1:
        parts = [loft([(0, d / 2, w / 2), (h, d / 2, w / 2)], c)]
        if item.get("front"):  # a pale strip down the front of a turning product
            arc = [math.radians(a) for a in range(-28, 29, 14)]
            verts = [(math.cos(a) * d * .52, math.sin(a) * w * .52, z) for z in (h * .15, h * .85) for a in arc]
            parts.append((verts, [(i, i + 1, len(arc) + i + 1, len(arc) + i) for i in range(len(arc) - 1)], "white"))
        return parts
    if form == 2:
        return [loft([(h / 2 + math.sin(math.radians(a)) * h / 2, math.cos(math.radians(a)) * d / 2, math.cos(math.radians(a)) * w / 2) for a in range(-87, 88, 14)], c)]
    if form == 3:  # a cone: trees, plants, open umbrellas
        return [loft([(0, d / 2, w / 2), (h, d * .02, w * .02)], c)]
    return box(size, (0, 0, 0), c, ends)


def capsule(colour):
    """A person: a body one unit tall (scaled to the height wanted) and a ball for the head, pale on the side of the face. Nothing sticks out."""
    body = [loft(dome(.10, .20, .5, False) + dome(.90, .20, .5, True), colour, 28)]
    verts, faces, _ = loft([(math.sin(math.radians(a)) * .125, math.cos(math.radians(a)) * .125, math.cos(math.radians(a)) * .125) for a in range(-88, 89, 11)], colour, 32)
    front = [f for f in faces if len(f) == 4 and sum(verts[i][0] for i in f) > 0]
    return body, [(verts, [f for f in faces if f not in front], colour), (verts, front, FACE)]


INK = (.10, .11, .13)
WALL = "벽"  # what a room's own wall is called when it hides somebody


def bounds(parts):
    points = [v for verts, *_ in parts for v in verts]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


# ---------------------------------------------------------------- places


def plain(colour, z=-.02):
    """Ground as a wide disc, so that its edge is a level horizon from everywhere."""
    return quad([(400 * math.cos(math.radians(a)), 400 * math.sin(math.radians(a)), z) for a in range(0, 360, 4)], colour)


def surroundings(place):
    """Ground and walls: (parts, single_sided), and plain blocks as (parts, x, y) that step aside when they stand before the camera."""
    kind, fixed, loose = place["kind"], [], []
    if kind == "room":
        w, d, h = place.get("size", (7, 5, 2.7))
        x, y = w / 2, d / 2
        fixed.append((quad([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], place.get("floor", (.55, .53, .50))), 0))
        corners = {"north": ((-x, y), (x, y)), "east": ((x, y), (x, -y)), "south": ((x, -y), (-x, -y)), "west": ((-x, -y), (-x, y))}
        for side, (a, b) in corners.items():
            if side in place.get("open", []):
                continue
            along = unit((b[0] - a[0], b[1] - a[1], 0))
            inward, span = (along[1], -along[0], 0), math.hypot(b[0] - a[0], b[1] - a[1])
            panel = lambda u0, u1, z0, z1, off, colour: quad([(a[0] + along[0] * u + inward[0] * off, a[1] + along[1] * u + inward[1] * off, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))], colour)
            fixed.append((panel(0, span, 0, h, 0, tuple(v * {"north": 1, "south": .97}.get(side, .92) for v in rgb(place.get("walls", (.84, .84, .82))))), 1))
            for item in place.get("openings", []):
                if item["wall"] == side:
                    door = item["kind"] == "door"
                    iw, ih = item.get("size", (.95, 2.1) if door else (1.6, 1.25))
                    z0 = 0 if door else item.get("z", .95)
                    middle = span / 2 + item.get("x", 0) * (along[0] + along[1])  # `x` counts from the middle of the wall toward the east or the north
                    fixed.append((panel(middle - iw / 2, middle + iw / 2, z0, z0 + ih, .02, "dark" if door else {"night": (.16, .20, .34), "dusk": (.95, .66, .46)}.get(place.get("light"), (.72, .87, .98))), 1))
    elif kind == "street":  # runs east-west, the road in the middle, a pavement and plain blocks on both sides
        l, w = place.get("size", (90, 8))
        x, y = l / 2, w / 2
        fixed.append((plain((.66, .66, .65)), 0))
        fixed.append((quad([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], (.36, .37, .39)), 0))
        seed = random.Random(place.get("seed", 1))
        for s, side in ((1, "north"), (-1, "south")):
            gx = -x
            while gx < x and side not in place.get("open", []):
                bw, bh, tone = seed.uniform(5, 8.5), seed.uniform(6, 18), seed.uniform(.70, .95)
                loose.append((shift(box((bw - .6, 8, bh), (0, 0, 0), (tone, tone, tone * .98)), (gx + bw / 2, s * (y + 8.2), 0)), gx + bw / 2, s * (y + 8.2)))
                gx += bw
    elif kind == "open":  # flat ground and nothing else: a studio, a field, a car park, a beach
        fixed.append((plain(place.get("floor", (.62, .62, .61)), 0), 0))
    return fixed, loose


# ---------------------------------------------------------------- the scene file as one timeline

FADE = .5  # seconds a capsule takes to sit down, stand up or turn


class Scene:
    def __init__(self, data):
        self.data, self.fps, self.hints, self.cache = data, data.get("fps", 24), [], {}
        a, b = (float(v) for v in data["aspect"].split(":"))
        long = data.get("pixels", 1280)
        self.width, self.height = (long, round(long * b / a / 2) * 2) if a >= b else (round(long * a / b / 2) * 2, long)
        self.places = data["places"]
        self.cast, self.props = {}, {}
        for name, cast in data["cast"].items():
            self.cast[name] = {"height": 1.70, "en": name, **cast}
        steps = [s for shot in data["shots"] for act in (shot.get("act") or {}).values() if act for s in (act if isinstance(act, list) else [act])]
        self.topless = {s["in"] for s in steps if "in" in s}
        for place_name, place in self.places.items():
            for item in place.get("items", []):
                self.new_prop(item, place_name)
        for item in data.get("props", []):
            self.new_prop(item, item.get("place"))
        self.shots, at = [], 0
        for i, raw in enumerate(data["shots"]):
            shot = {"id": i + 1, "what": "", **raw}
            shot["frames"] = max(2, round(shot["seconds"] * self.fps))
            shot["start"], at = at, at + shot["frames"]
            self.shots.append(shot)
        self.frames = at
        self.clips = data["clips"]
        self.order, self.lines = {}, {}  # who stands left of whom in the picture, kept from shot to shot so the line is not crossed by accident
        self.run_through()

    def new_prop(self, item, place):
        base = item.get("name") or item["kind"]
        name, n = base, 2
        while name in self.props:
            name, n = f"{base} {n}", n + 1
        parts = shape(item, item.get("name") in self.topless)
        self.props[name] = {**item, "place": place, "parts": parts, "bounds": bounds(parts), "en": item.get("en", item["kind"]), "shown": bool(item.get("name"))}

    def seconds(self, shot): return shot["frames"] / self.fps
    def shot(self, number): return next(s for s in self.shots if s["id"] == number)

    # ---- blocking: turn each shot's "act" into steps with everything filled in

    def run_through(self):
        self.now = {name: {"place": None, "pos": (0, 0, 0), "turn": 0.0, "as": "stand", "on": None, "hold": None} for name in self.cast}
        for name, prop in self.props.items():
            at, on = prop.get("at"), prop.get("on")
            self.now[name] = {"place": prop["place"], "pos": self.spot(at, on) if at or on else (0, 0, 0), "turn": math.radians(prop.get("turn", 0)), "tilt": math.radians(prop.get("tilt", 0)), "held": None, "seen": bool(at or on)}
        for shot in self.shots:
            self.block(shot)
            spec = shot["camera"] = dict(shot["camera"])
            if not spec.get("on"):  # by default the first one who acts in this shot
                spec["on"] = spec["look"] if isinstance(spec.get("look"), str) else [] if "pos" in spec or any(isinstance(m, dict) and m.get("do") == "fly" for m in spec.get("moves", [])) else next((n for n in [*shot["act"], *shot["steps"]] if n in self.cast and n in shot["steps"]), None) or next(iter(shot["steps"]), (0, 0, 1))
            self.plan_camera(shot)
            shot["cam"] = [self.state(shot, f / self.fps) for f in range(shot["frames"])]
            self.remember_order(shot)

    def spot(self, at, on=None):
        if on:
            dx, dy, dz = (tuple(at or ()) + (0, 0, 0))[:3]
            return add(self.now[on]["pos"], (dx, dy, self.props[on]["bounds"][1][2] + dz))
        return (*at, 0)[:3]

    def block(self, shot):
        shot["steps"], place, total = {}, shot["place"], self.seconds(shot)
        listed = lambda act: act if isinstance(act, list) else [act]
        # everybody first takes their place, so that "face" and "to" can point at one another
        for name, act in shot["act"].items():
            if act is None:
                self.now[name]["place"] = None
                for who in self.cast:
                    if self.now[who]["hold"] == name:
                        self.now[who]["hold"] = None
                continue
            first = listed(act)[0]
            self.now[name]["place"] = place
            for step in listed(act):
                if step.get("hold"):
                    self.now[step["hold"]].update(place=place, seen=True)
            if name in self.props:
                self.now[name]["seen"] = True
                if "at" in first or "on" in first:  # put somewhere: whoever carried it no longer does
                    self.now[name]["held"] = None
                    for other in self.cast:
                        if self.now[other]["hold"] == name:
                            self.now[other]["hold"] = None
            if "at" in first and not first.get("on") and first.get("t", 0) == 0:
                self.now[name]["pos"] = self.spot(first["at"])
        begin = {name: dict(state) for name, state in self.now.items()}
        for name in sorted((n for n in self.now if self.now[n]["place"] == place and self.now[n].get("seen", True)), key=lambda n: n in self.cast):  # things first, their riders after
            raw = sorted((dict(s) for s in listed(shot["act"].get(name) or {})), key=lambda s: s.get("t", 0))
            shot["steps"][name] = [self.step(shot, name, self.now[name], step, step.get("t", 0), raw[i + 1].get("t", total) if i + 1 < len(raw) else total, total, begin) for i, step in enumerate(raw)]
        for name, steps in shot["steps"].items():
            if name in self.cast or not self.now[name]["held"]:
                pos, turn = self.travel(name, steps[-1], total)
                self.now[name].update(pos=pos, turn=turn)
        for name in shot["steps"]:  # what somebody carries ends the shot beside them
            if name in self.props and self.now[name]["held"]:
                self.now[name]["pos"] = self.carried(shot, name, self.now[name]["held"], total)[0]

    def step(self, shot, name, state, step, t0, t1, total, begin):
        person = name in self.cast
        out = {"t0": t0, "t1": t1, "by": min(step.get("by", t1), total), "from": state["pos"], "turn0": state["turn"], "path": None, "raw": step}
        if "at" in step and not (person and step.get("on")):
            out["from"] = self.spot(step["at"], step.get("on"))
        elif not person and step.get("on"):
            out["from"] = self.spot(None, step["on"])
        points = step.get("path") or ([step["to"]] if "to" in step else [])
        if points:
            targets = []
            for p in points:
                if isinstance(p, str):  # toward someone or something: stop just short of it
                    goal = self.now[p]["pos"]
                    back = unit(sub(targets[-1] if targets else out["from"], goal))
                    targets.append(add((goal[0], goal[1], out["from"][2]), mul((back[0], back[1], 0), .85 if p in self.cast else self.props[p]["bounds"][1][0] + .35)))
                else:
                    targets.append((*p, 0)[:3])
            out["path"] = curve([out["from"], *targets])
        distance = out["path"][-1][1] if out["path"] else 0
        if step.get("pace") and distance:  # metres a second: a longer or shorter shot changes how far, never how fast
            out["by"] = t0 + distance / step["pace"]
            if out["by"] > t1:
                far, out["by"] = step["pace"] * (t1 - t0), t1
                out["path"] = [(q, d) for q, d in out["path"] if d < far] + [(along(out["path"], far)[0], far)]
                distance = far
        out["speed"] = distance / max(.1, out["by"] - t0)
        out["soft"] = (t0 > 0 or bool(step.get("ease")), out["by"] < total - .05 or bool(step.get("ease")))
        if person:
            on, inside, was_on = step.get("on"), step.get("in"), state["on"]
            if on or inside:
                state["on"] = (on or inside, step.get("seat", "driver") if inside else None, tuple(step.get("at", (0, 0))))
            elif points or "at" in step:
                state["on"] = None
            level = step.get("as") or ("stand" if points or was_on and not state["on"] else "lie" if on and self.props[on]["kind"] == "bed" else state["as"])
            state["as"] = level
            out["on"], out["level"] = state["on"], level
            if "hold" in step:
                if state["hold"] and state["hold"] != step["hold"]:
                    self.now[state["hold"]]["held"] = None
                state["hold"] = step["hold"]
                if step["hold"]:
                    for other in self.cast:
                        if other != name and self.now[other]["hold"] == step["hold"]:
                            self.now[other]["hold"] = None
                    self.now[step["hold"]].update(held=name, place=shot["place"], seen=True)
            out["hold"] = state["hold"]
            if state["hold"]:
                shot.setdefault("held", []).append((state["hold"], name, t0))
            if not state["on"] and out["speed"] > 7.5:
                self.hint(shot, f"{name}: {distance:.1f} m를 {out['by'] - t0:.1f}초에 갑니다. 사람이 뛰는 속도(초당 3~6 m)보다 빠르니 거리를 줄이거나 시간을 늘리세요.")
        else:
            out.update(spin=math.radians(step.get("turn", 0)), tilt=(state["tilt"], math.radians(step.get("tilt", math.degrees(state["tilt"])))))
            state["tilt"] = out["tilt"][1]
            if "at" in step or points or step.get("on"):
                state["held"] = None
        aim = step.get("face")
        if aim is not None:
            if isinstance(aim, str) and aim in self.now:
                goal, other = self.now[aim]["pos"], shot["act"].get(aim)
                if aim in begin and isinstance(other, dict) and "at" in other and not {"to", "path", "on"} & set(other):
                    goal = self.spot(other["at"])
                here = out["path"][-1][0] if out["path"] else out["from"]
                state["turn"] = math.atan2(goal[1] - here[1], goal[0] - here[0])
            else:
                state["turn"] = math.radians(COMPASS[aim] if isinstance(aim, str) else aim)
        out["face"] = state["turn"] if aim is not None else None
        state["pos"], state["turn"] = self.travel(name, out, total)
        return out

    def travel(self, name, step, t):
        """Position and heading of a step at a time in the shot."""
        kind = self.props[name]["kind"] if name in self.props else None
        if name in self.cast and step["on"]:
            thing, seat, at = step["on"]
            return self.seat(thing, seat, at, self.now[thing]["pos"], self.now[thing]["turn"], step)
        k = clamp((t - step["t0"]) / max(.05, step["by"] - step["t0"]), 0, 1)
        if step["path"]:
            k = ease(k, *step["soft"])
            pos, ahead = along(step["path"], k * step["path"][-1][1])
            turn = ahead if name in self.cast or kind in VEHICLES else step["turn0"]
            if step["face"] is not None:  # "face" with a path: turn there on arrival, or all along with "sideways"
                turn = angle_mix(turn, step["face"], 1 if step["raw"].get("sideways") else smooth((t - step["by"]) / .4 + 1) if step["by"] < step["t1"] else 0)
        else:
            pos, turn = step["from"], step["turn0"]
            if step["face"] is not None:
                turn = angle_mix(turn, step["face"], smooth((t - step["t0"]) / FADE) if step["t0"] else 1)
        if name in self.props:
            turn += step["spin"] * (smooth(k) if step["raw"].get("ease") else k)
        return pos, turn

    def seat(self, thing, seat, at, pos, turn, step):
        prop = self.props[thing]
        base = .35 if seat else ON.get(prop["kind"], (prop["bounds"][1][2], 1))[0]
        x, y = CAR_SEATS[seat] if seat else (0, 0)
        facing = step["face"] if step["face"] is not None else turn
        return add(pos, add(apply(rot("z", math.degrees(turn)), (x, y, base)), (at[0], at[1], 0))), facing

    # ---- where everything is at one moment

    def current(self, shot, name, t):
        steps = shot["steps"][name]
        i = max((k for k, s in enumerate(steps) if s["t0"] <= t + 1e-6), default=0)
        return steps[i], steps[i - 1] if i else None

    def body(self, shot, name, t):
        """A person at a moment: (base point, heading, height in metres, how far tipped over 0..1)."""
        key = (shot["id"], name, round(t * 1000))
        if key in self.cache:
            return self.cache[key]
        step, before = self.current(shot, name, t)
        out = None
        for s in (before, step):
            if not s:
                continue
            if s["on"]:
                thing, seat, at = s["on"]
                pos, turn = self.seat(thing, seat, at, *self.thing(shot, thing, t)[:2], s)
                share = .55 if seat else ON.get(self.props[thing]["kind"], (0, LEVELS[s["level"]]))[1]
            else:
                (pos, turn), share = self.travel(name, s, min(t, s["t1"] + FADE)), LEVELS[s["level"]]
            now = (pos, turn, self.cast[name]["height"] * share, float(s["level"] == "lie"))
            w = smooth((t - s["t0"]) / FADE)
            out = now if out is None else (mix(out[0], pos, w), angle_mix(out[1], turn, w), mix(out[2], now[2], w), mix(out[3], now[3], w))
        self.cache[key] = out
        return out

    def frame_of(self, shot, name, t):
        """Rotation and base of a person: x forward, y left, z along the body."""
        pos, turn, tall, tipped = self.body(shot, name, t)
        return matmul(rot("z", math.degrees(turn)), rot("y", -90 * tipped)), add(pos, (0, 0, .2 * tipped)), tall

    def head(self, shot, name, t, forward=0, up=0):
        """Centre of the head, or a point near it."""
        m, base, tall = self.frame_of(shot, name, t)
        return add(base, apply(m, (forward, 0, tall - .125 + up)))

    def carried(self, shot, item, holder, t):
        """Where a thing is while somebody has it: in front of the body, an open umbrella over the head."""
        pos, turn, tall, _ = self.body(shot, holder, t)
        prop = self.props[item]
        lo, hi = prop["bounds"]
        up = tall + .12 if prop["kind"] == "umbrella" else max(.05, tall * (.60 if tall > 1.2 else .7) - hi[2] / 2)
        out = 0 if prop["kind"] == "umbrella" else .27 + hi[0]
        return add(pos, (out * math.cos(turn), out * math.sin(turn), up)), turn, 0.0

    def thing(self, shot, name, t):
        """Position, heading and tilt of a thing."""
        step, before = self.current(shot, name, t)
        for item, holder, start in reversed(shot.get("held", [])):
            if item == name and start <= t + 1e-6 and self.current(shot, holder, t)[0]["hold"] == item and not (step["t0"] > start and "at" in step["raw"]):
                return self.carried(shot, name, holder, t)
        pos, turn = self.travel(name, step, t)
        k = clamp((t - step["t0"]) / max(.05, step["by"] - step["t0"]), 0, 1)
        return pos, turn, mix(step["tilt"][0], step["tilt"][1], smooth(k))

    def target(self, shot, what, t):
        if isinstance(what, str) and what in self.cast:
            return self.head(shot, what, t)
        if isinstance(what, str) and what in self.props:
            return add(self.thing(shot, what, t)[0], (0, 0, self.props[what]["bounds"][1][2] * .5))
        return tuple(what) if len(what) > 2 else (*what, 1.2)

    def extent(self, shot, name, t):
        """Outline points of a person (head first, ground last) or the corners of a thing."""
        if name in self.cast:
            m, base, tall = self.frame_of(shot, name, t)
            return [add(base, apply(m, p)) for p in [(0, 0, tall)] + [(x, y, tall - .125) for x, y in ((.13, 0), (-.13, 0), (0, .13), (0, -.13))] + [(x, y, tall * k) for k in (.76, .53, .28, 0) for x, y in ((0, .2), (0, -.2))]]
        pos, turn, tilt = self.thing(shot, name, t)
        lo, hi = self.props[name]["bounds"]
        m = matmul(rot("z", math.degrees(turn)), rot("y", math.degrees(tilt)))
        return [add(pos, apply(m, (x, y, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]

    # ---- camera: a placement in film words or plain numbers, then moves as phases on the shot's own clock

    def plan_camera(self, shot):
        """Turns the camera's `moves` into phases with a start, an end and an amount in metres, degrees or millimetres."""
        spec, total = shot["camera"], self.seconds(shot)
        shot["phases"] = phases = []
        shot["start_view"] = self.view(shot, spec, min(spec.get("framed at", 0), total))
        moves = spec.get("moves", [])
        moves = [{"do": m} if isinstance(m, str) else dict(m) for m in ([moves] if isinstance(moves, (str, dict)) else moves)]
        clock = 0.0
        for i, move in enumerate(moves):
            do = move.get("do", "hold")
            if "t" in move:
                a, b = move["t"]
            else:
                a = phases[-1]["t0"] if move.get("with") and phases else clock
                if "when" in move:
                    a = self.moment(shot, move["when"])
                rest = [m for m in moves[i + 1:] if not m.get("with") and "t" not in m and "when" not in m]
                b = a + move["for"] if "for" in move else phases[-1]["t1"] if move.get("with") and phases else a + (total - a - sum(m.get("for", 0) for m in rest)) / (1 + sum("for" not in m for m in rest))
            a, b = clamp(a, 0, total), clamp(b, 0, total)
            clock = max(clock, b) if move.get("with") else b
            phase = {**move, "do": do, "t0": a, "t1": max(b, a + .04), "add": {}}
            phase["ease"] = move.get("ease") or ("whip" if do.startswith("whip") else "in-out" if a > .02 and b < total - .02 else "in" if a > .02 else "out" if b < total - .02 else "none" if do in ("follow", "watch") else "in-out")
            self.measure(shot, phase)
            phases.append(phase)

    def moment(self, shot, when):
        """The second at which one gets within so many metres of another: ["민재", "차", 1.2], plus an optional delay."""
        a, b, near, *late = when
        for f in range(shot["frames"]):
            t = f / self.fps
            p, q = (self.target(shot, n, t) for n in (a, b))
            if math.hypot(p[0] - q[0], p[1] - q[1]) <= near:
                return t + (late[0] if late else 0)
        self.hint(shot, f"{josa(a, '이가')} {b}에 {near} m 안으로 오지 않아서, 그때 시작할 카메라 움직임이 샷 끝으로 밀렸습니다.")
        return self.seconds(shot)

    def measure(self, shot, p):
        """The amount a phase adds to each channel, worked out from where the camera is when it starts."""
        do, t0, t1, long = p["do"], p["t0"], p["t1"], p["t1"] - p["t0"]
        if do == "hold":
            return
        now = self.rig(shot, t0)
        amount = p.get("by")
        if amount is None and "speed" in p:
            amount = p["speed"] * long
        channel, sign, _, _, usual = MOVES[do]
        if do == "go" or (do.startswith("dolly") and isinstance(p.get("to"), str) and "zoom" not in do):
            keep = {k: v for k, v in shot["camera"].items() if k not in ("moves", "distance", "pos", "look")}
            new = {k: v for k, v in p.items() if k in PLACEMENT}
            if isinstance(p.get("to"), str):
                new["size"] = p["to"]
            end = self.view(shot, {**keep, "lens": now["lens"], **new}, t1)
            moved = self.tracked(shot, t1)
            p["view"] = {**end, "pos": sub(end["pos"], moved[0]), "aim": sub(end["aim"], moved[1])}
            return
        if do == "fly":
            points = [(*q, 1.5)[:3] for q in p["path"]]
            p["curve"] = curve(points, 24)
            return
        if do in ("follow", "watch"):
            p.setdefault("who", self.subjects(shot["camera"]))
            p["who"] = [p["who"]] if isinstance(p["who"], str) else p["who"]
            where = shot["camera"].get("from")  # "front-left" stays front-left on a bend; "south" stays south
            p.setdefault("keep", "side" if len(p["who"]) == 1 and isinstance(p["who"][0], str) and "pos" not in shot["camera"] and where not in COMPASS else "compass")
            return
        if do == "focus":
            return
        if "to" in p and channel == "pan":  # turn the camera until somebody or something sits where the composition wants it
            pan = tilt = 0.0
            for _ in range(8):
                p["add"] = {"pan": pan, "tilt": tilt}
                there = min(self.seconds(shot), t1 + .15)  # where the rounded end of the move has come to rest
                cam = self.state(shot, there, [*shot["phases"], p], shake=False)
                goal = self.target(shot, p["to"], there)
                v, (tx, ty), (ox, oy) = turned(cam["rot"], sub(goal, cam["pos"])), self.tangents(cam["lens"], shot), self.offset(p)
                turn = math.degrees(math.atan2(v[0], -v[2]) - math.atan(ox * tx))
                pan += turn
                tilt += math.degrees(math.atan2(v[1], math.hypot(v[0], v[2])) - math.atan(oy * ty))
            p["add"] = {"pan": pan, "tilt": tilt}
            return
        if channel in ("dist", "dz"):
            delta = p["to"] - now["dist"] if "to" in p else sign * (amount if amount is not None else now["dist"] * usual)
            p["add"] = {channel: max(delta, .12 - now["dist"])}
        elif channel == "zoom":
            goal = p["to"] if "to" in p else now["lens"] * (1 + usual) ** sign if amount is None else now["lens"] + sign * amount
            p["add"] = {"zoom": math.log(max(8, goal) / now["lens"])}
        else:
            if "to" in p and channel in ("crane", "ped"):
                delta = p["to"] - now["pos"][2]
            elif "to" in p and channel == "roll":
                delta = p["to"] - now["roll"]
            else:
                delta = sign * (amount if amount is not None else usual)
            p["add"] = {channel: delta}

    def channel(self, phases, name, t, total):
        """One channel at a moment. The joints between phases are rounded over a quarter of a second, so the speed never jumps unless a phase says "hard"."""
        def raw(u, hard):
            return sum(p["add"][name] * EASES[p["ease"]](clamp((u - p["t0"]) / (p["t1"] - p["t0"]), 0, 1)) for p in phases if name in p["add"] and bool(p.get("hard")) == hard)
        return raw(t, True) + soften(lambda u: raw(u, False), t, total)

    def tracked(self, shot, t, phases=None):
        """How far the camera and its aim have been carried along by the subject."""
        phases, total = shot["phases"] if phases is None else phases, self.seconds(shot)
        def raw(u, both):
            out = (0, 0, 0)
            for p in phases:
                if p["do"] == "follow" or (p["do"] == "watch" and not both):
                    lag, spec = p.get("lag", 0), {"on": p["who"]}
                    if p["t0"] < .02 and u < lag:  # already following when the shot begins: go back along the first steps
                        first = self.middle(shot, spec, 0)
                        here = add(first, mul(sub(self.middle(shot, spec, .2), first), (u - lag) / .2))
                    else:
                        here = self.middle(shot, spec, clamp(u - lag, p["t0"], p["t1"]))
                    since = self.middle(shot, spec, p["t0"])
                    if p["t0"] < .02 and lag:
                        since = add(since, mul(sub(self.middle(shot, spec, .2), since), -lag / .2))
                    step = sub(here, since)
                    out = add(out, step)
            return out
        if not any(p["do"] in ("follow", "watch") for p in phases):
            return (0, 0, 0), (0, 0, 0)
        return tuple(tuple(soften(lambda u, i=i, both=both: raw(u, both)[i], t, total, .16) for i in range(3)) for both in (True, False))

    def course(self, shot, name):
        """Which way somebody travels, frame by frame, as an unbroken and softened angle; standing still keeps the last way."""
        key = ("course", shot["id"], name)
        if key not in self.cache:
            raw, last = [], None
            for f in range(shot["frames"]):
                t = f / self.fps
                step = self.current(shot, name, t)[0]
                carrier = step.get("on") if name in self.cast else None
                if carrier:
                    step = self.current(shot, carrier[0], t)[0]
                if step["path"] and step["t0"] <= t <= step["by"]:
                    k = ease(clamp((t - step["t0"]) / max(.05, step["by"] - step["t0"]), 0, 1), *step["soft"])
                    turn = along(step["path"], k * step["path"][-1][1])[1]
                else:
                    turn = last if last is not None else (self.body if name in self.cast else self.thing)(shot, name, t)[1]
                last = turn if last is None else angle_mix(last, turn, 1) if abs(turn - last) > 1e-9 else last
                last = raw[-1] + (last - raw[-1] + math.pi) % (2 * math.pi) - math.pi if raw else last
                raw.append(last)
            reach, end = round(.45 * self.fps), len(raw) - 1
            self.cache[key] = [sum(raw[clamp(f + d, 0, end)] * (reach + 1 - abs(d)) for d in range(-reach, reach + 1)) / (reach + 1) ** 2 for f in range(len(raw))]
        return self.cache[key]

    def swung(self, shot, t, phases):
        """Degrees the camera has turned round somebody it follows, so that "from the front left" stays the front left on a bend."""
        def raw(u):
            out = 0.0
            for p in phases:
                if p["do"] == "follow" and p["keep"] == "side":
                    way_ = self.course(shot, p["who"][0])
                    at = lambda v: way_[clamp(round(v * self.fps), 0, len(way_) - 1)]
                    out += math.degrees(at(clamp(u, p["t0"], p["t1"])) - at(p["t0"]))
            return out
        return soften(raw, t, self.seconds(shot)) if any(p["do"] == "follow" and p["keep"] == "side" for p in phases) else 0.0

    def rig(self, shot, t, phases=None):
        """Numbers that describe the camera before it is turned: position, aim, distance, lens and the extra angles."""
        phases, total = shot["phases"] if phases is None else phases, self.seconds(shot)
        v = shot["start_view"]
        for p in phases:
            if "view" in p:
                w = soften(lambda u: EASES[p["ease"]](clamp((u - p["t0"]) / (p["t1"] - p["t0"]), 0, 1)), t, total)
                v = between(v, p["view"], w)
        get = lambda name: self.channel(phases, name, t, total)
        carried, aimed = self.tracked(shot, t, phases)
        back = apply(rot("z", get("arc") + self.swung(shot, t, phases)), sub(v["pos"], v["aim"]))
        dist = max(.1, length(back) + get("dist"))
        held = max(.1, dist + get("dz"))
        back = mul(unit(back), held)
        right = unit(cross(mul(back, -1), (0, 0, 1))) if math.hypot(back[0], back[1]) > .01 else (1, 0, 0)
        slide = add(mul(right, get("truck")), (0, 0, get("ped")))
        aim = add(add(v["aim"], slide), aimed)
        pos = add(add(add(v["aim"], back), slide), add(carried, (0, 0, get("crane"))))
        for p in phases:
            if "curve" in p and t >= p["t0"] - 1e-6:
                far = p["curve"][-1][1] * EASES[p["ease"]](clamp((t - p["t0"]) / (p["t1"] - p["t0"]), 0, 1))
                pos, heading = along(p["curve"], far)
                look = p.get("look", "ahead")
                if look == "ahead":
                    a, b = along(p["curve"], max(0, far - .4))[0], along(p["curve"], min(p["curve"][-1][1], far + .4))[0]
                    aim = add(pos, mul(unit(sub(b, a)), 3))
                else:
                    aim = self.middle(shot, {"on": look}, t) if isinstance(look, str) and look in self.cast else self.target(shot, look, t)
        pos = (pos[0], pos[1], max(pos[2], .06))
        return {"pos": pos, "aim": aim, "dist": dist, "lens": v["lens"] * math.exp(get("zoom")) * held / dist, "offset": v["offset"], "pan": get("pan"), "tilt": get("tilt"), "roll": get("roll") + shot["camera"].get("roll", 0)}

    def state(self, shot, t, phases=None, shake=True):
        phases = shot["phases"] if phases is None else phases
        r = self.rig(shot, t, phases)
        mount = shot["camera"].get("mount")
        if shake and mount:
            r = self.shaken(shot, r, t, mount)
        return {**r, "tan": self.tangents(r["lens"], shot), "rot": self.look(shot, r["pos"], r["aim"], r["lens"], r["offset"], r["pan"], r["tilt"], r["roll"])}

    def focus(self, shot, t):
        """Distance the lens is focused at."""
        cam, names = self.cam_at(shot, t), self.subjects(shot["camera"])
        away = lambda what: length(sub(self.target(shot, what, t), cam["pos"]))
        out = away(names[0]) if names else 5.0
        for p in shot["phases"]:
            if p["do"] == "focus":
                out = mix(out, away(p["to"]), EASES[p["ease"]](clamp((t - p["t0"]) / (p["t1"] - p["t0"]), 0, 1)))
        return out

    def shaken(self, shot, r, t, mount):
        """What the hand, the gimbal or the car adds: degrees, centimetres and beats per second."""
        name = mount if isinstance(mount, str) else mount.get("on", "handheld")
        deg, cm, hz = (({} if isinstance(mount, str) else mount).get(k, v) for k, v in zip(("degrees", "cm", "hz"), MOUNTS[name][:3]))
        wave = lambda k: (math.sin(2 * math.pi * hz * t * (1 + .13 * k) + k * 1.7) + .55 * math.sin(2 * math.pi * hz * t * (1.9 + .07 * k) + k * 2.9) + .3 * math.sin(2 * math.pi * hz * t * (.43 + .05 * k) + k)) / 1.5
        move = tuple(wave(k) * cm / 100 * w for k, w in ((1, 1), (2, 1), (3, .8)))
        return {**r, "pos": add(r["pos"], move), "aim": add(r["aim"], move), "pan": r["pan"] + wave(4) * deg, "tilt": r["tilt"] + wave(5) * deg * .8, "roll": r["roll"] + wave(6) * deg * .5}

    def tangents(self, lens, shot=None):
        long = (shot["camera"].get("sensor", 36) if shot else 36) / 2 / lens  # the sensor lies across the longer side of the picture
        return (long, long * self.height / self.width) if self.width >= self.height else (long * self.width / self.height, long)

    def look(self, shot, pos, aim, lens, offset, pan=0, tilt=0, roll=0):
        """Camera rotation (x right, y up, looking along -z) that puts `aim` at `offset` of the picture. The horizon stays level unless `roll` says otherwise."""
        z = unit(sub(pos, aim))
        x = unit(cross((0, 0, 1), z)) if abs(z[2]) < .9995 else (1, 0, 0)
        m = columns(x, cross(z, x), z)
        tx, ty = self.tangents(lens, shot)
        yaw, pitch = math.degrees(math.atan(offset[0] * tx)) - pan, -math.degrees(math.atan(offset[1] * ty)) + tilt
        level = matmul(rot("z", yaw), m) if abs(z[2]) < .97 else matmul(m, rot("y", yaw))
        return matmul(level, matmul(rot("x", pitch), rot("z", -roll)))

    def subjects(self, spec):
        on = spec["on"]
        return [] if on == [] else [on] if isinstance(on, str) else on if isinstance(on[0], str) else [tuple(on)]

    def middle(self, shot, spec, t):
        """Centre of the subjects, smoothed over almost half a second so a camera that follows does not jerk."""
        out, names = (0, 0, 0), self.subjects(spec)
        near = max(0, min(.22, t, self.seconds(shot) - t))
        for name in names:
            for d in (-2, -1, 0, 1, 2):
                u = t + d * near / 2
                p = tuple(name) if not isinstance(name, str) else (*self.body(shot, name, u)[0][:2], self.head(shot, name, u)[2]) if name in self.cast else self.thing(shot, name, u)[0]
                out = add(out, mul(p, 1 / 5 / len(names)))
        return out

    def view(self, shot, spec, t):
        """Position, aim and lens for a framing given in film words, each of them open to a plain number."""
        lens = spec.get("lens")
        if "pos" in spec:
            aim = self.target(shot, spec["look"] if "look" in spec else self.subjects(spec)[0], t)
            return {"pos": (*spec["pos"], 1.5)[:3], "aim": aim, "lens": lens or 35, "offset": self.offset(spec)}
        names = self.subjects(spec)
        if not names:  # a camera that only flies along a path
            return {"pos": (0, -5, 1.5), "aim": (0, 0, 1), "lens": lens or 28, "offset": (0, 0)}
        for name in names:
            if isinstance(name, str) and (name not in self.now or self.now[name]["place"] != shot["place"]):
                raise SystemExit(f"샷 {shot['id']}: 카메라가 \"{name}\"를 보는데 이 샷에 없습니다. act에 넣으세요.")
        size = SHORT_SIZES.get(str(spec.get("size", "")).lower(), spec.get("size") or ("medium" if names[0] in self.cast else "full"))
        factor, tight = SIZES[size][0], SIZES[size][0] < .9
        points = [p for n in names for p in (self.extent(shot, n, t) if isinstance(n, str) else [tuple(n)])]
        people = [n for n in names if n in self.cast]
        if not tight:  # an open umbrella belongs to the figure
            points += [p for n in people if (item := self.current(shot, n, t)[0]["hold"]) and self.props[item]["kind"] == "umbrella" for p in self.extent(shot, item, t)]
        top, low = max(p[2] for p in points), min(p[2] for p in points)
        if "over" in spec or "pov" in spec:
            return self.over(shot, spec, t, names[0], factor, lens)
        lens = lens or {"extreme wide": 24, "wide": 28, "full": 35, "cowboy": 35, "medium": 40, "medium close": 50, "close": 75, "extreme close": 90}[size]
        if people:
            tall = sum(self.cast[n]["height"] for n in people) / len(people)
            heads = [self.head(shot, n, t) for n in people]
            focus = mul(tuple(map(sum, zip(*heads))), 1 / len(heads))
            high = max(tall * factor, 0 if tight else (top - low) * factor)
            air = spec.get("headroom", .10 if factor > .3 else .02)
            if tight:  # a person moved up or down in the picture is still cut at the same place of the body
                high *= clamp((1 - air) / max(.3, 1 - air + min(self.offset(spec)[1], .05) / 2), .7, 1.8)
            room = high * air
            centre = (focus[0], focus[1], top + room - high / 2 if tight or "headroom" in spec else (top + low) / 2 + high * .02)
        else:
            focus = centre = tuple((max(p[i] for p in points) + min(p[i] for p in points)) / 2 for i in range(3))
            high = max(.04, (top - low) * 1.25) * factor / 1.22
        angle = self.side(shot, spec, t, names, people)
        toward = (math.cos(angle), math.sin(angle), 0)
        across = (-toward[1], toward[0], 0)
        spread = [dot(p, across) for p in points]
        if len(names) > 1 or not people:
            wide = (max(spread) - min(spread)) * (1.32 if len(names) > 1 else 1.3 * factor / 1.22) + (.25 if len(people) > 1 else 0)
            centre = add(centre, mul(across, (max(spread) + min(spread)) / 2 - dot(centre, across)))
            fit = wide * self.height / self.width
            if fit > high and people and tight:
                centre = (centre[0], centre[1], top + fit * .10 - fit / 2)
            high = max(high, fit)
        distance = spec.get("distance") or high / 2 / self.tangents(lens, shot)[1] + (0 if people else max(abs(dot(sub(p, centre), toward)) for p in points) * .8)
        tilt = spec.get("angle", "eye")
        tilt = ANGLES[tilt][0] if isinstance(tilt, str) else tilt
        if "height" in spec:
            pos = (*add(centre, mul(toward, distance))[:2], spec["height"])
        elif tilt is None:
            pos = (*add(centre, mul(toward, distance))[:2], low + (top - low) * EYE.get(size, .93) if people else centre[2] + distance * .10)
        else:
            a = math.radians(-tilt)
            if centre[2] + distance * math.sin(a) < .08 and "lens" not in spec and "distance" not in spec:  # the floor is in the way: come closer on a wider lens
                near = max(.3, (centre[2] - .08) / math.sin(-a))
                lens, distance = max(14, lens * near / distance), max(near, distance * 14 / lens)
            pos = add(centre, add(mul(toward, distance * math.cos(a)), (0, 0, distance * math.sin(a))))
            if pos[2] < .08:
                self.hint(shot, f"카메라가 바닥에 닿아 {abs(tilt):.0f}°까지 올려다보지 못합니다. \"lens\"를 빼면 가까이 가서 넓은 렌즈로 맞춥니다.")
        offset = self.offset(spec)
        if people and isinstance(spec.get("frame"), str) and offset[1] > 0 and factor < 1.6:  # "upper" goes as far as the head allows
            offset = (offset[0], .05 if tight else .12)
        if spec.get("frame") == "look room":  # more air on the side they face
            v = dot((math.cos(self.body(shot, people[0], t)[1]), math.sin(self.body(shot, people[0], t)[1]), 0), across)
            offset = (0 if abs(v) < .2 else -.34 if v > 0 else .34, 0)
        return {"pos": (pos[0], pos[1], max(pos[2], .08)), "aim": centre, "lens": lens, "offset": offset}

    def offset(self, spec):
        value = spec.get("frame", "center")
        if not isinstance(value, str):
            return tuple(value)
        return (-.34 if "left" in value else .34 if "right" in value else 0, .34 if "upper" in value or "top" in value else -.34 if "lower" in value or "bottom" in value else 0)

    def side(self, shot, spec, t, names, people):
        where = spec.get("from")
        if isinstance(where, str) and where in COMPASS:
            return math.radians(COMPASS[where])
        if len(names) > 1:  # first name on the left of the picture, last on the right
            a, b = (self.middle(shot, {"on": n}, t) for n in (names[0], names[-1]))
            front = math.atan2(-(b[0] - a[0]), b[1] - a[1])
        elif isinstance(names[0], str):
            front = (self.body if people else self.thing)(shot, names[0], t)[1]
        else:
            front = -math.pi / 2
        if where is None:
            where = 0 if len(names) > 1 else 25
            if len(names) == 1 and people:  # a single: a little off the nose, on the side that keeps the eyeline
                where = 30
                for (a, b), left in self.order.items():
                    if people[0] in (a, b) and self.now[b if people[0] == a else a]["place"] == shot["place"]:
                        where = -30 if left == people[0] else 30
        if isinstance(where, str):
            where = SIDES[where]
        return front + math.radians(where)

    def over(self, shot, spec, t, name, factor, lens):
        """From behind somebody's shoulder or past a thing in the foreground, or through somebody's eyes."""
        near = spec.get("over") or spec["pov"]
        goal, eye = self.target(shot, name, t), self.target(shot, near, t)
        if near in self.props:
            eye = (eye[0], eye[1], self.thing(shot, near, t)[0][2] + self.props[near]["bounds"][1][2] * .8)
        d = sub(goal, eye)
        flat = unit((d[0], d[1], 0))
        right = (flat[1], -flat[0], 0)
        tall = self.cast[name]["height"] if name in self.cast else max(.2, self.props[name]["bounds"][1][2] * 2)
        if "pov" in spec:
            pos, offset = add(eye, mul(flat, .24)), self.offset(spec)
        else:
            left_one = next((left for pair, left in self.order.items() if set(pair) == {near, name}), None)
            shoulder = spec.get("shoulder") or ("left" if left_one == near else "right" if left_one else "left")
            k = 1 if shoulder == "left" else -1  # the near one stands at that edge of the picture
            wide = .46 if near in self.cast else self.props[near]["bounds"][1][1] + .06
            pos = add(add(eye, mul(flat, -spec.get("distance", 1.2 if near in self.cast else .75))), add(mul(right, wide * k), (0, 0, .05)))
            offset = self.offset(spec) if "frame" in spec else (.20 * k, .12)
        if "height" in spec:
            pos = (pos[0], pos[1], spec["height"])
        if not lens:
            far = length(sub(goal, pos))
            lens = clamp(18 / (tall * factor / 2 / far) * (self.height / self.width if self.width >= self.height else 1), 24, 85)
        return {"pos": pos, "aim": goal, "lens": lens, "offset": offset}

    def project(self, cam, point):
        """Picture coordinates: x and y from -1 to 1, and the distance in front of the camera."""
        v = turned(cam["rot"], sub(point, cam["pos"]))
        if v[2] > -.03:
            return (v[0] * 99, v[1] * 99, -v[2])
        x, y = cam["tan"]
        return (v[0] / -v[2] / x, v[1] / -v[2] / y, -v[2])

    # ---- the camera in numbers and in words

    def facts(self, shot, t):
        """What a camera report would say at this moment."""
        cam = self.cam_at(shot, t)
        ahead = apply(cam["rot"], (0, 0, -1))
        out = {"lens": cam["lens"], "fov": 2 * math.degrees(math.atan(cam["tan"][0])), "height": cam["pos"][2], "tilt": math.degrees(math.asin(clamp(ahead[2], -1, 1))), "roll": cam["roll"], "who": None, "distance": None, "side": None, "size": None}
        names = [n for n in self.subjects(shot["camera"]) if isinstance(n, str) and n in shot["steps"]]
        for p in shot["phases"]:  # after a pan or a move to somebody else, the camera is about them
            goal = p.get("on") if p["do"] == "go" else p.get("to") if p["do"] in ("whip pan", "pan to") else None
            if goal and t >= p["t1"] - .05:
                names = [n for n in ([goal] if isinstance(goal, str) else goal) if isinstance(n, str)]
        seen = [n for n in names if self.seen(shot, n, t)["in_frame"]]
        if seen:
            goals = [self.target(shot, n, t) for n in seen]
            goal = mul(tuple(map(sum, zip(*goals))), 1 / len(goals))
            out.update(who=seen, distance=length(sub(goal, cam["pos"])))
            sizes = {self.seen(shot, n, t)["shot"] for n in seen if n in self.cast}
            out["size"] = sizes.pop() if len(sizes) == 1 else None  # two people cut differently: the picture has no single size
            if len(seen) == 1 and (seen[0] in self.cast or self.props[seen[0]]["kind"] in VEHICLES or self.props[seen[0]].get("front")):
                turn = (self.body if seen[0] in self.cast else self.thing)(shot, seen[0], t)[1]
                a = math.degrees(math.atan2(cam["pos"][1] - goal[1], cam["pos"][0] - goal[0]) - turn)
                out["side"] = (a + 180) % 360 - 180
        return out

    def placement_words(self, shot, t, korean):
        f = self.facts(shot, t)
        side = f["side"]
        if korean:
            out = [f"{f['lens']:.0f}mm({f['fov']:.0f}°)"]
            out += [SIZES[f["size"]][1]] if f["size"] else []
            out += [f"높이 {f['height']:.1f}m", "수평" if abs(f["tilt"]) < 2 else f"{abs(f['tilt']):.0f}° {'올려' if f['tilt'] > 0 else '내려'}봄"]
            out += [f"거리 {f['distance']:.1f}m"] if f["distance"] else []
            if side is not None:
                word = "정면" if abs(side) < 12 else "뒤" if abs(side) > 168 else ("앞 " if abs(side) < 70 else "" if abs(side) < 110 else "뒤 ") + ("왼쪽" if side > 0 else "오른쪽")
                out.append(word if word in ("정면", "뒤") else f"{word} {abs(side):.0f}°")
            return out + ([f"기울임 {f['roll']:.0f}°"] if abs(f["roll"]) > .8 else [])
        spec = shot["camera"]
        out = [f"{f['lens']:.0f} mm lens ({f['fov']:.0f}° wide)"]
        if t < .05 and "over" in spec:
            out.append(f"past {self.label(spec['over'])}{chr(39) + 's shoulder' if spec['over'] in self.cast else ' in the foreground'}")
        if t < .05 and "pov" in spec:
            out.append(f"through the eyes of {self.label(spec['pov'])}")
        out += [SIZES[f["size"]][2].split(",")[0] + (f" of {' and '.join(self.label(n) for n in f['who'])}")] if f["size"] else []
        out.append(f"camera {f['height']:.1f} m high, " + ("level" if abs(f["tilt"]) < 2 else f"tilted {abs(f['tilt']):.0f}° {'up' if f['tilt'] > 0 else 'down'}"))
        out += [f"{f['distance']:.1f} m from {' and '.join(self.label(n) for n in f['who'])}"] if f["distance"] else []
        if side is not None:
            a, hand = abs(side), "left" if side > 0 else "right"
            out.append("from straight in front" if a < 12 else f"from the front three-quarter {hand} ({a:.0f}°)" if a < 70 else f"in {hand} profile" if a < 110 else f"from the rear three-quarter {hand} ({a:.0f}°)" if a < 168 else "from straight behind")
        return out + ([f"dutch angle {abs(f['roll']):.0f}°"] if abs(f["roll"]) > .8 else [])

    def segments(self, shot):
        """The shot cut at every start and end of a move: (from, to, phases at work)."""
        total = self.seconds(shot)
        cuts = [0.0]
        for t in sorted({round(p[k], 3) for p in shot["phases"] for k in ("t0", "t1")} | {total}):
            if t - cuts[-1] > .09:
                cuts.append(t)
        cuts[-1] = total
        return [(a, b, [p for p in shot["phases"] if p["t0"] < b - .05 and p["t1"] > a + .05 and p["do"] != "hold"]) for a, b in zip(cuts, cuts[1:])]

    def move_words(self, shot, p, a, b, korean):
        """One move between two moments, with its measured amount and its speed."""
        do, channel = p["do"], MOVES[p["do"]][0]
        r0, r1 = self.rig(shot, a), self.rig(shot, b)
        long, name = b - a, MOVES[do][2 if korean else 3]
        pace = lambda v, steps: next(w[0 if korean else 1] for limit, w in steps if v < limit)
        metres = ((.12, ("아주 느리게", "very slow ")), (.5, ("느리게", "slow ")), (1.3, ("보통 빠르기로", "steady ")), (3, ("빠르게", "fast ")), (99, ("아주 빠르게", "very fast ")))
        degrees = ((6, ("느리게", "slow ")), (25, ("보통 빠르기로", "steady ")), (80, ("빠르게", "fast ")), (9999, ("휙", "very fast ")))
        easing = "" if korean and p["ease"] == "in-out" else EASE_WORDS[p["ease"]][0 if korean else 1]
        tail = (f", {easing}" if easing else "")
        if do == "follow":
            who = [self.label(n) if not korean else n for n in p["who"]]
            steps = [a + long * k / 24 for k in range(25)]
            spot = lambda u: mul(tuple(map(sum, zip(*((self.body if n in self.cast else self.thing)(shot, n, u)[0] for n in p["who"])))), 1 / len(p["who"]))
            v = sum(length(sub(spot(y), spot(x))) for x, y in zip(steps, steps[1:])) / long  # along the way, not as the crow flies
            go, away = sub(self.middle(shot, {"on": p["who"]}, b), self.middle(shot, {"on": p["who"]}, a)), sub(r0["pos"], self.middle(shot, {"on": p["who"]}, a))
            if p["keep"] == "side":
                way_ = self.course(shot, p["who"][0])[min(shot["frames"] - 1, round(a * self.fps))]
                go = (math.cos(way_), math.sin(way_), 0)
            lead = dot(unit((*go[:2], 0)), unit((*away[:2], 0)))  # 1: the camera is ahead of them, -1: behind
            role = ("앞에서 이끌며 " if lead > .5 else "뒤에서 " if lead < -.5 else "옆에서 나란히 ") if korean else ("leads" if lead > .5 else "follows behind" if lead < -.5 else "travels alongside")
            if a > p["t0"] + .05:
                return "계속 따라가며" if korean else f"still travelling with {' and '.join(who)}"
            late = p.get("lag", 0)
            return f"{josa(', '.join(who), '을를')} {role}따라감 초속 {v:.1f}m" + (f" ({late:g}초 늦게)" if late else "") if korean else f"camera {role} {' and '.join(who)} at {v:.1f} m/s, keeping the distance" + (" and the same side of them round every bend" if p["keep"] == "side" and abs(self.swung(shot, b, [p]) - self.swung(shot, a, [p])) > 15 else "") + (f", {late:g} s late" if late else "")
        if do == "watch":
            return f"{josa(', '.join(p['who']), '을를')} 제자리에서 눈으로 좇음" if korean else f"camera stays where it is and turns to keep {' and '.join(self.label(n) for n in p['who'])} in place"
        if do == "fly":
            v = p["curve"][-1][1] / (p["t1"] - p["t0"])
            look = p.get("look", "ahead")
            return f"길을 따라 날아감 {p['curve'][-1][1]:.1f}m, 초속 {v:.1f}m{tail}" if korean else f"camera flies {p['curve'][-1][1]:.1f} m along a smooth path at {v:.1f} m/s, looking {'ahead' if look == 'ahead' else 'at ' + self.label(look)}{tail}"
        if do == "focus":
            return f"초점 → {p['to']}" if korean else f"focus pulls to {self.label(p['to'])}, the rest goes soft"
        if "view" in p:
            d = length(sub(r1["pos"], r0["pos"]))
            end = ", ".join(self.placement_words(shot, p["t1"], korean)[:4]) if b > p["t1"] - .06 else ""
            if korean:
                return f"{name if do != 'go' else '한 번에 이동'} {d:.1f}m, {pace(d / long, metres)}{tail}" + (f" → {end}" if end else "")
            return f"{pace(d / long, metres)}{'dolly in' if do == 'dolly in' else 'dolly out' if do == 'dolly out' else 'move in one continuous take'}, {d:.1f} m{tail}" + (f", ending on {end}" if end else "")
        goal = f" → {p['to']}" if korean and isinstance(p.get("to"), str) else f" to {self.label(p['to'])}" if isinstance(p.get("to"), str) else ""
        if channel in ("dist", "dz"):
            d0, d1 = (r["dist"] if channel == "dist" else length(sub(r["pos"], r["aim"])) for r in (r0, r1))
            v = abs(d1 - d0) / long
            extra = "" if channel == "dist" else f", 렌즈 {r0['lens']:.0f}→{r1['lens']:.0f}mm" if korean else f" while the lens goes {r0['lens']:.0f} → {r1['lens']:.0f} mm, the subject keeps its size and the background {'spreads away' if d1 < d0 else 'closes in'}"
            return f"{name} {d0:.1f}→{d1:.1f}m, {pace(v, metres)}{extra}{tail}" if korean else f"{pace(v, metres)}{name}, {d0:.1f} → {d1:.1f} m{extra}{tail}"
        if channel == "zoom":
            return f"{name} {r0['lens']:.0f}→{r1['lens']:.0f}mm{tail}" if korean else f"{name}, {r0['lens']:.0f} → {r1['lens']:.0f} mm, the camera does not travel{tail}"
        if channel in ("truck", "crane", "ped"):
            total = self.seconds(shot)
            d = abs(self.channel([p], channel, b, total) - self.channel([p], channel, a, total))
            lean = [round(self.facts(shot, u)["tilt"]) for u in (a, b)]
            level = lambda d: "수평" if abs(d) < 2 else f"{abs(d)}° {'올려' if d > 0 else '내려'}봄"
            plain = lambda d: "level" if abs(d) < 2 else f"{abs(d)}° {'up' if d > 0 else 'down'}"
            turn = "" if channel != "crane" or abs(lean[0] - lean[1]) < 3 else f", {level(lean[0])}→{level(lean[1])}" if korean else f", tilting from {plain(lean[0])} to {plain(lean[1])} to keep the subject in place"
            rise = f" (높이 {r0['pos'][2]:.1f}→{r1['pos'][2]:.1f}m{turn})" if korean else f", {r0['pos'][2]:.1f} → {r1['pos'][2]:.1f} m high{turn}"
            return f"{name} {d:.1f}m, {pace(d / long, metres)}{rise if channel != 'truck' else ''}{tail}" if korean else f"{pace(d / long, metres)}{name}, {d:.1f} m{rise if channel != 'truck' else ''}{tail}"
        total = self.seconds(shot)
        key = channel if p["add"].get(channel) else next(iter(p["add"]))
        d = self.channel([p], key, b, total) - self.channel([p], key, a, total)
        turn = (f" {'오른쪽' if d > 0 else '왼쪽'}" if korean else f" {'right' if d > 0 else 'left'}") if do in ("whip pan", "pan to") else ""
        if do == "whip pan":
            return f"휩팬{turn} {abs(d):.0f}°{goal}" if korean else f"whip pan {abs(d):.0f}°{turn}{goal}, streaking motion blur, sharp stop"
        return f"{name}{turn} {abs(d):.0f}°{goal}, {pace(abs(d) / long, degrees)}{tail}" if korean else f"{pace(abs(d) / long, degrees)}{name}{turn}, {abs(d):.0f}°{goal}{tail}"

    def camera_lines(self, shot, korean=False, zero=0.0, short=False):
        """The whole camera of a shot, second by second."""
        out = []
        mount = shot["camera"].get("mount")
        for i, (a, b, phases) in enumerate(self.segments(shot)):
            words = [self.move_words(shot, p, max(a, p["t0"]), min(b, p["t1"]), korean) for p in phases]
            if not words:
                words = ["멈춤" if korean else "locked off" if len(shot["phases"]) == 0 else "hold still"]
            if korean:
                out.append((a, b, " + ".join(words)))
            else:
                first = ", ".join(self.placement_words(shot, 0, False)[: 3 if short else None]) + ". " if i == 0 else ""
                out.append(f"{zero + a:.1f}-{zero + b:.1f} s: {first}{'; at the same time '.join(words)[0].upper() + '; at the same time '.join(words)[1:]}.")
        if mount and not korean and not short:
            out[0] += f" {MOUNTS[mount if isinstance(mount, str) else mount.get('on', 'handheld')][4]}"
        return out

    # ---- what is seen, in words

    def cam_at(self, shot, t): return shot["cam"][min(shot["frames"] - 1, int(round(t * self.fps)))]

    def seen(self, shot, name, t):
        """How a person or thing appears at a moment."""
        cam = self.cam_at(shot, t)
        spots = [self.project(cam, p) for p in self.extent(shot, name, t)]
        inside = [abs(x) <= 1 and abs(y) <= 1 and z > 0 for x, y, z in spots]
        out = {"in": sum(inside) / len(inside), "top": max(p[1] for p in spots), "bottom": min(p[1] for p in spots), "left": min(p[0] for p in spots), "right": max(p[0] for p in spots)}
        out["x"] = clamp((out["left"] + out["right"]) / 2, -1, 1)
        out["size"] = (min(1, out["top"]) - max(-1, out["bottom"])) / 2
        turn = self.body(shot, name, t)[1] if name in self.cast else self.thing(shot, name, t)[1]
        v = turned(cam["rot"], (math.cos(turn), math.sin(turn), 0))
        out["way"] = math.degrees(math.atan2(v[0], v[2]))  # 0 to camera, 90 picture right, 180 away
        if name in self.cast:
            face = self.project(cam, self.head(shot, name, t))
            out.update(x=face[0], head=face, face=abs(face[0]) < .97 and abs(face[1]) < 1 and face[2] > 0)
            m, base, tall = self.frame_of(shot, name, t)
            tipped = self.body(shot, name, t)[3] > .5
            at = lambda k: self.project(cam, add(base, apply(m, (0, 0, tall * k))))  # a point of the body, from the ground 0 to the crown 1
            ground, crown = at(0), at(1)
            steep = abs(apply(cam["rot"], (0, 0, -1))[2]) > .85
            if tipped or steep:  # from straight above or lying down there is no waist or knee to cut at
                out["shot"], out["crop"] = None, "lying" if tipped else "seen from above" if apply(cam["rot"], (0, 0, -1))[2] < 0 else "seen from below"
            elif crown[1] > 1.12 or crown[2] < 0:
                out["shot"], out["crop"] = None, "head above the picture"
            elif ground[1] > -1.02 and ground[2] > 0:
                share = 2 / max(1e-6, crown[1] - ground[1]) * tall / self.cast[name]["height"]
                out["shot"], out["crop"] = "full" if share < 1.6 else "wide" if share < 3.6 else "extreme wide", "whole body"
            else:
                low, high = 0.0, 1.0  # where the lower edge of the picture cuts the body
                for _ in range(12):
                    k = (low + high) / 2
                    y, z = at(k)[1:]
                    low, high = (low, k) if y > -1 and z > 0 else (k, high)
                shown = (1 - high) * tall / self.cast[name]["height"]
                out["shot"], out["crop"] = next(((size, words) for limit, size, words in CROPS if shown < limit), ("full", "almost the whole body"))
            step = self.current(shot, name, t)[0]
            if step["on"] and step["on"][1] and out["shot"] in ("medium", "cowboy", "full", "wide", "extreme wide"):
                out["shot"], out["crop"] = None, "head and shoulders above the car body"
            mine = self.subjects(shot["camera"])
            away = abs((out["way"] + 180) % 360 - 180)
            if shot["camera"].get("over") == name or name not in mine and mine and away > 100 and crown[2] < 1.8 and out["shot"] in (None, "close", "extreme close"):
                out["shot"], out["crop"] = None, "in the foreground"
            out["in_frame"] = (out["face"] or out["in"] >= .15) and max(p[2] for p in spots) > 0
        else:
            wide, high = (max(0, min(1, out[b]) - max(-1, out[a])) for a, b in (("left", "right"), ("bottom", "top")))
            whole = (out["right"] - out["left"]) * (out["top"] - out["bottom"])
            out["in_frame"] = all(p[2] > 0 for p in spots) and (wide * high > whole * .25 or wide * high > .5)
        return out

    def words(self, shot, name, t):
        s = self.seen(shot, name, t)
        if not s["in_frame"]:
            return None
        cover = self.blocked(shot, name, t, True)
        if cover:
            return f"hidden behind {self.label(cover)}"
        x = s["x"]
        where = "at the far left" if x < -.62 else "left of centre" if x < -.18 else "at the centre" if x < .18 else "right of centre" if x < .62 else "at the far right"
        if name in self.cast:
            cover = self.blocked(shot, name, t)
            return f"{where}, {s['crop']}, {way(s['way'], 'face')}" + (f", the face covered by {self.label(cover)}" if cover else "")
        return where + (", " + way(s["way"], "front") if self.props[name]["kind"] in VEHICLES else "")

    def doing(self, shot, name, t):
        """Only what the blocking decides: where someone sits or rides, what they have with them, which way and how fast they move."""
        step, _ = self.current(shot, name, t)
        bits = []
        if name in self.cast:
            if step["on"]:
                thing, seat, _ = step["on"]
                bits.append(f"{'in' if seat else 'on'} the {self.props[thing]['en']}" + (f" ({seat} seat)" if seat else ""))
            elif step["level"] != "stand":
                bits.append({"sit": "seated", "low": "low, close to the ground", "lie": "lying"}[step["level"]])
            if step["hold"]:
                bits.append(f"with the {self.props[step['hold']]['en']}")
        if step["path"] and step["t0"] <= t <= step["by"] and step["speed"] > .15:
            d = .1 if t + .1 <= step["by"] else -.1  # at the end of the way look back: just arrived is not running off
            here, there = (self.body(shot, name, u)[0] if name in self.cast else self.thing(shot, name, u)[0] for u in (t, t + d))
            world = unit(mul(sub(there, here), 1 / d))
            if abs(world[2]) > .7:
                bits.append("moving straight " + ("up" if world[2] > 0 else "down"))
                return ", ".join(bits)
            if length(sub(there, here)) < .002:
                return ", ".join(bits)
            v = turned(self.cam_at(shot, t)["rot"], world)
            to = [w for w, on in ((f"screen {'right' if v[0] > 0 else 'left'}", abs(v[0]) > .38), ("the camera" if v[2] > 0 else "the background", abs(v[2]) > .5)) if on]
            pace = "" if name not in self.cast else ", slowly" if step["speed"] < .7 else ", at walking pace" if step["speed"] < 2.3 else ", running"
            bits.append("moving toward " + " and ".join(to or ["the background"]) + (", going up" if world[2] > .15 else ", going down" if world[2] < -.15 else "") + pace)
        return ", ".join(bits)

    def label(self, name):
        if not isinstance(name, str):
            return "that spot"
        if name == WALL and name not in self.props:
            return "the wall"
        return self.cast[name]["en"] if name in self.cast else "the " + self.props[name]["en"] if name in self.props else name

    def present(self, shot): return [n for n in self.cast if n in shot["steps"]]

    def summary(self, shot):
        """The camera of a shot in one short Korean line."""
        spec, f = shot["camera"], self.facts(shot, 0)
        words = self.placement_words(shot, 0, True)
        out = [words[0].split("(")[0]] + (["어깨너머"] if spec.get("over") in self.cast else ["앞에 걸치고"] if "over" in spec else ["시점 샷"] if "pov" in spec else []) + ([SIZES[f["size"]][1]] if f["size"] else [])
        out += [w for w in words[2:] if "봄" in w or "기울임" in w]
        moves = list(dict.fromkeys(MOVES[p["do"]][2] for p in shot["phases"] if p["do"] != "hold")) or ["고정"]
        mount = spec.get("mount")
        return " · ".join(out + moves + ([MOUNTS[mount if isinstance(mount, str) else mount.get("on", "handheld")][3]] if mount else []))

    def camera_cell(self, shot):
        """The camera of a shot for the shot table: placement, then every move with its amount, so that a changed number shows."""
        mount, over = shot["camera"].get("mount"), shot["camera"].get("over")
        placement = ([f"{over} 너머로"] if over else []) + self.placement_words(shot, 0, True) + ([MOUNTS[mount if isinstance(mount, str) else mount.get("on", "handheld")][3]] if mount else [])
        moves = [f"{a:g}–{b:g}초 {words}" for a, b, words in ((round(a, 1), round(b, 1), w) for a, b, w in self.camera_lines(shot, True))] if shot["phases"] else ["고정"]
        return " · ".join(placement) + " / " + "; ".join(moves)

    # ---- hints: advice, never an error

    def hint(self, shot, text): self.hints.append((shot["id"], text))

    def blocked(self, shot, name, t, whole=False):
        """The first thing or person standing between the camera and somebody's head (or the middle of a thing); `whole`: and the body as well."""
        key = ("blocked", shot["id"], name, round(t * 1000), whole)
        if key not in self.cache:
            self.cache[key] = self.look_for_cover(shot, name, t, whole)
        return self.cache[key]

    def look_for_cover(self, shot, name, t, whole):
        cam, step = self.cam_at(shot, t)["pos"], self.current(shot, name, t)[0]
        goals = [self.target(shot, name, t)]
        if whole and name in self.cast:
            m, base, tall = self.frame_of(shot, name, t)
            goals += [add(base, apply(m, (0, 0, tall * k))) for k in (.75, .5)]
        under = (step.get("on") or [None])[0] if name in self.cast else step["raw"].get("on") or self.props[name].get("on")
        for other in shot["steps"]:
            if other in (name, under) or (name in self.cast and step["hold"] == other):
                continue
            if other in self.cast:
                there = self.current(shot, other, t)[0]
                if there["hold"] == name or there["on"] and there["on"][0] == name:
                    continue
                m, base, tall = self.frame_of(shot, other, t)
                spine = [(add(base, apply(m, (0, 0, .12 + (tall - .36) * k / 7))), .19) for k in range(8)] + [(self.head(shot, other, t), .12)]
                hides = lambda goal: any(gap(cam, goal, p) < size for p, size in spine)
            else:
                pts = self.extent(shot, other, t)
                lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
                hides = lambda goal: through(cam, goal, lo, hi)
            if all(map(hides, goals)):
                return other
        place = self.places[shot["place"]]
        if place["kind"] == "room":  # a wall is seen from inside the room only: it hides who stands behind it, not who the camera looks at from outside
            w, d, h = place.get("size", (7, 5, 2.7))

            def behind(goal):
                for side, axis, at in (("east", 0, w / 2), ("west", 0, -w / 2), ("north", 1, d / 2), ("south", 1, -d / 2)):
                    out = 1 if at > 0 else -1
                    if side not in place.get("open", []) and (cam[axis] - at) * out < 0 < (goal[axis] - at) * out:
                        x = mix(cam, goal, (at - cam[axis]) / (goal[axis] - cam[axis]))
                        if abs(x[1 - axis]) <= (d if axis == 0 else w) / 2 and 0 <= x[2] <= h:
                            return True
                return False
            if all(map(behind, goals)):
                return WALL
        return None

    def remember_order(self, shot):
        """Screen order of every two people, and hints about crossing the line."""
        t = self.seconds(shot) / 2
        seen = {n: self.seen(shot, n, t) for n in self.present(shot)}
        shown = [n for n in seen if seen[n]["in_frame"]]
        previous = self.shots[self.shots.index(shot) - 1] if self.shots.index(shot) else None
        if previous and previous["place"] != shot["place"]:
            self.order.clear()
        ahead = apply(self.cam_at(shot, t)["rot"], (0, 0, -1))
        neutral = lambda line: abs(dot(unit((*ahead[:2], 0)), unit((*line[:2], 0)))) > .82 or abs(ahead[2]) > .8  # straight along the line or from above: every side may follow
        runs = [sub(st["path"][-1][0], st["path"][0][0]) for n in shown for st in shot["steps"][n][:1] if st["path"]]
        on_axis = bool(runs) and all(neutral(run) for run in runs)
        for i, a in enumerate(shown):
            for b in shown[i + 1:]:
                line = unit(sub(self.body(shot, b, t)[0], self.body(shot, a, t)[0]))
                if on_axis or neutral(line):
                    continue
                if abs(seen[a]["x"] - seen[b]["x"]) < .12:
                    continue
                left = a if seen[a]["x"] < seen[b]["x"] else b
                same = dot(line, self.lines.get((a, b), (0, 0, 0))) > .8  # they still stand the same way round
                self.lines[(a, b)] = line
                if self.order.get((a, b), left) != left and same and not shot.get("cross"):
                    self.hint(shot, f"{josa(a, '과와')} {b}의 좌우가 앞 샷과 바뀝니다(180도 선을 넘음). 카메라를 반대편에 두거나, 일부러라면 사이에 정면·부감 샷을 넣으세요.")
                self.order[(a, b)] = left
        if previous and previous["place"] == shot["place"]:
            for name in shown:
                a, b = self.heading_on_screen(previous, name), self.heading_on_screen(shot, name)
                if a and b and a != b and not shot.get("cross"):
                    self.hint(shot, f"{name}의 진행 방향이 앞 샷과 반대입니다. 같은 길을 계속 가는 장면이면 카메라를 같은 편에 두세요.")
                old, new = (next((st for st in x["steps"].get(name, []) if st["path"] and not st["on"]), None) for x in (previous, shot))
                if old and new and old["speed"] > 1 and new["speed"] > old["speed"] * 1.25:
                    self.hint(shot, f"{josa(name, '이가')} 앞 샷에서는 초속 {old['speed']:.1f} m, 여기서는 {new['speed']:.1f} m로 갑니다. 같은 빠르기로 이어지려면 두 샷에 \"pace\": {old['speed']:.1f}처럼 적으세요.")

    def heading_on_screen(self, shot, name):
        steps = shot["steps"].get(name)
        if not steps or not steps[0]["path"]:
            return 0
        path, cam = steps[0]["path"], shot["cam"][0]
        v = turned(cam["rot"], unit(sub(path[-1][0], path[0][0])))
        return 0 if abs(v[0]) < .35 else 1 if v[0] > 0 else -1

    def check(self):
        for shot in self.shots:
            total, spec = self.seconds(shot), shot["camera"]
            if total < 1.5 and any(len(c) > 1 and shot["id"] in c for c in self.clips):
                self.hint(shot, f"{total:.1f}초로 짧습니다. 영상 모델은 1.5초 미만 컷을 뭉개기 쉬우니 1.5초 이상으로 늘리거나 따로 만들어 편집에서 자르세요.")
            said = re.sub(r"[^가-힣A-Za-z0-9]", "", spoken(shot.get("say", "")))
            if said and len(said) / total > 7.5:
                self.hint(shot, f"대사가 {len(said)}자인데 {total:.1f}초입니다. 한국어는 1초에 6자 정도이니 {len(said) / 6:.1f}초쯤 필요합니다.")
            times = [total * k for k in (.02, .25, .5, .75, .98)]
            if shot.get("text"):
                top, bottom = title_band(self, shot)
                for name in self.present(shot):
                    faces = [v["head"] for v in (self.seen(shot, name, t) for t in times if titled(shot, t)) if v["face"]]
                    if any(bottom < y < top and abs(x) < .4 for x, y, _ in faces):
                        self.hint(shot, f"화면 글자가 {name}의 얼굴을 덮습니다. \"frame\": \"{'lower' if top > .3 else 'upper'}\"로 자리를 비우거나 \"text at\"을 바꾸세요.")
            speaker = shot.get("say", "").split(":")[0].strip() if ":" in shot.get("say", "") else None
            for name in dict.fromkeys([n for n in self.subjects(spec) if n in self.cast] + ([speaker] if speaker in shot["steps"] else [])):
                views = [self.seen(shot, name, t) for t in times]
                gone = [f"{t:.1f}초" for t, v in zip(times, views) if not v["face"] and v["crop"] != "face filling the frame"]
                if gone and not any(p["do"] in ("go", "pan to", "whip pan", "fly") for p in shot["phases"]) and "framed at" not in spec:
                    self.hint(shot, f"{name}의 얼굴이 화면 밖입니다({', '.join(gone)}). 카메라 moves에 \"follow\"나 \"watch\"를 넣거나 더 넓게 잡으세요.")
                if max(v["size"] for v in views) < .13 and spec.get("size") not in ("extreme wide", "ews"):
                    self.hint(shot, f"{josa(name, '이가')} 화면 높이의 {max(v['size'] for v in views):.0%}로 작습니다. 얼굴과 옷이 뭉개질 수 있으니 더 가까이 잡으세요. 나중에 모이는 사람들이면 \"framed at\"에 그 초를 적으세요.")
            for name in self.present(shot):
                there = [t for t in times if self.seen(shot, name, t)["in_frame"] and name != spec.get("over")]
                hidden = [(t, b) for t in there if (b := self.blocked(shot, name, t))]
                if len(hidden) >= 2 and (len(hidden) * 2 >= len(there) or name in self.subjects(spec)):
                    self.hint(shot, f"{name}의 얼굴이 {hidden[0][1]}에 가립니다({hidden[0][0]:.1f}초부터 {len(hidden)}/{len(there)}). 두 사람을 옆으로 벌리거나 카메라 쪽(from)이나 높이(height)를 바꾸세요.")
            self.too_close(shot)
            moves, names = [p for p in shot["phases"] if p["do"] not in ("hold", "focus")], self.subjects(spec)
            if len(moves) >= 3:
                self.hint(shot, f"{total:g}초 안에 카메라 움직임이 {len(moves)}가지입니다. 영상 모델은 이런 샷을 뭉개기 쉬우니, 꼭 필요한 한두 가지만 남기거나 샷을 나누세요.")
            for p in moves:
                if p["do"] == "follow" and p["keep"] == "side":
                    a, b = round(p["t0"] * self.fps), min(shot["frames"] - 1, round(p["t1"] * self.fps))
                    speed = lambda points: max((length(sub(y, x)) * self.fps for x, y in zip(points, points[1:])), default=0)
                    camera = speed([shot["cam"][f]["pos"] for f in range(a, b + 1)])
                    walk = speed([(self.body if p["who"][0] in self.cast else self.thing)(shot, p["who"][0], f / self.fps)[0] for f in range(a, b + 1)])
                    if camera > max(2, 3 * walk):
                        self.hint(shot, f"길이 급하게 꺾여 카메라가 초속 {camera:.1f} m로 휘둘립니다({p['who'][0]}: {walk:.1f} m). 모퉁이에 점을 더 놓아 둥글게 하거나, 더 가까이 따라가거나, follow에 \"keep\": \"compass\"를 주세요.")
            travels = any(length(sub(b["pos"], a["pos"])) > .3 for a, b in [(shot["cam"][0], shot["cam"][-1])])
            if travels and self.places[shot["place"]]["kind"] == "open" and not any(n in self.props and n not in names and self.seen(shot, n, total / 2)["in_frame"] for n in shot["steps"]):
                self.hint(shot, "빈 바닥뿐이라 카메라가 움직여도 화면에서는 알아볼 수 없습니다. 기둥이나 상자를 두세 개 놓아 기준을 만드세요.")
            for p in moves:
                a, b = (self.state(shot, p[k], shake=False) for k in ("t0", "t1"))
                v = length(sub(b["pos"], a["pos"])) / (p["t1"] - p["t0"])
                if v > 9 and p["do"] not in ("follow", "fly"):
                    self.hint(shot, f"카메라가 초속 {v:.0f} m로 움직입니다. 더 짧게 움직이거나 시간을 늘리세요.")
            for name in shot["act"]:
                if name in self.props and name in shot["steps"]:
                    views = [t for t in times if self.seen(shot, name, t)["in_frame"]]
                    if not views:
                        self.hint(shot, f"{josa(name, '이가')} 화면에 한 번도 나오지 않습니다. 카메라나 위치를 확인하세요.")
                    elif all(self.blocked(shot, name, t) for t in views):
                        self.hint(shot, f"{josa(name, '이가')} {self.blocked(shot, name, views[0])}에 가려 보이지 않습니다.")
        for clip in self.clips:
            total = sum(self.seconds(self.shot(n)) for n in clip)
            if total < 3.95:
                self.hint(self.shot(clip[0]), f"클립 {clip_name(clip)}: {total:g}초입니다. 많은 영상 모델은 4초부터 만드니 옆 샷과 묶거나(clips), 4초로 만들고 편집에서 {total:g}초만 쓰세요.")
            elif abs(total - round(total)) > .05:
                self.hint(self.shot(clip[0]), f"클립 {clip_name(clip)}: {total:g}초입니다. 영상 모델은 정수 초로 만드니 {round(total)}초로 맞추면 프리비즈와 시간이 그대로 맞습니다.")
        return [f"샷 {number}: {text}" for number, text in dict.fromkeys(self.hints)]

    def too_close(self, shot):
        """A camera that touches somebody, stands inside a thing, or passes a wall during the shot."""
        place = self.places[shot["place"]]
        w, d, h = place.get("size", (7, 5, 2.7)) if place["kind"] == "room" else (0, 0, 0)
        walls = []
        for f in range(0, shot["frames"], max(1, round(self.fps / 8))):
            t, pos = f / self.fps, shot["cam"][f]["pos"]
            for name in self.present(shot):
                base, _, tall, _ = self.body(shot, name, t)
                if name != shot["camera"].get("pov") and math.hypot(pos[0] - base[0], pos[1] - base[1]) < .5 and base[2] - .2 < pos[2] < base[2] + tall + .2:
                    self.hint(shot, f"{t:.1f}초에 카메라가 {name}에게 {max(0, math.hypot(pos[0] - base[0], pos[1] - base[1]) - .2):.1f} m까지 붙습니다. 덜 다가가거나(by) 더 긴 렌즈로 떨어져 찍으세요.")
                    return
            for name in shot["steps"]:
                if name in self.props:
                    pts = self.extent(shot, name, t)
                    if all(min(p[i] for p in pts) - .03 < pos[i] < max(p[i] for p in pts) + .03 for i in range(3)):
                        self.hint(shot, f"{t:.1f}초에 카메라가 {name} 속에 들어갑니다. 위치나 높이를 바꾸세요.")
                        return
            if w:
                walls.append(abs(pos[0]) < w / 2 and abs(pos[1]) < d / 2 and pos[2] < h)
        if walls and any(walls) and not all(walls):
            self.hint(shot, "카메라가 움직이다가 벽을 지나갑니다. 화면에서 벽이 갑자기 사라지니, 움직임을 줄이거나 방을 넓히세요.")

    # ---- prompts

    def appearing(self, shots):
        """People, and things that matter, seen in any of these shots."""
        seen = lambda n: any(n in s["steps"] and any(self.seen(s, n, self.seconds(s) * k)["in_frame"] and not self.blocked(s, n, self.seconds(s) * k, True) for k in (.02, .25, .5, .75, .98)) for s in shots)
        return [n for n in self.cast if seen(n)], [n for n, p in self.props.items() if (p.get("ref") or p.get("words") or p["shown"] and p["kind"] in VEHICLES) and seen(n)]

    def prompts(self, short=False):
        d, out = self.data, []
        out.append(f"# {d.get('title', 'Previs')} · 영상 모델에 줄 글{' (짧은 판)' if short else ''}\n\n클립마다 영상 하나와 그림들을 붙이고, 아래 글을 그대로 씁니다. `@video1`, `@image1` 표기는 모델에 맞게 바꿉니다. 시간과 위치는 장면 파일에서 계산한 값이고, 연기와 감정은 샷의 말에 있습니다. 그림은 중요한 순서입니다. 모델이 받는 수보다 많으면 뒤에서부터 빼고, 글에서도 그 번호를 지웁니다."
                   + ("" if short else " 모델이 받는 글자 수를 넘으면 `prompts-short.md`를 씁니다.") + "\n")
        medium = medium_of(d)
        world = MEDIA.get(medium, f"a finished world in this look: {medium}, with characters, acting and emotion, light and detail")
        for clip in self.clips:
            shots = [self.shot(n) for n in clip]
            zero, total = shots[0]["start"], sum(s["frames"] for s in shots) / self.fps
            people, things = self.appearing(shots)
            refs, lines = [], []
            pictures = lambda source: [source["ref"]] if isinstance(source.get("ref"), str) else source.get("ref", [])
            who, what, where = [self.cast[n] for n in people], [self.props[n] for n in things], [self.places[p] for p in dict.fromkeys(s["place"] for s in shots)]
            for picked in ([pictures(x)[:1] for x in who], [pictures(x)[:1] for x in what], [pictures(x)[:1] for x in where], [pictures(x)[1:2] for x in who], [pictures(x)[1:] for x in what], [pictures(x)[2:] for x in who] + [pictures(x)[1:] for x in where]):
                refs += [r for r in dict.fromkeys(r for some in picked for r in some) if r not in refs]  # faces, products, places, bodies, the rest
            tag = lambda source: " (" + ", ".join(f"@image{refs.index(r) + 1}" for r in pictures(source)) + ")" if pictures(source) else ""
            colour = lambda value: COLORS[value][2] if value in COLORS else str(value)
            cuts = ", cut points" if len(shots) > 1 else ""
            lines.append(f"Follow @video1, a rough blocking of plain shapes, exactly: camera, lens, speed{cuts}, positions and sizes. Turn the shapes into {world}. Never show the shapes or their flat colours." if short else
                         f"@video1 is a rough blocking made of plain capsules and boxes. Follow it exactly for the camera path, lens, speed{cuts}, and for where each one is, how large, and which way they move, second by second. Everything else is yours to create: {world}, as the words and pictures below ask. Never show capsules, boxes or their flat colours.")
            for n in people:
                c = self.cast[n]
                lines.append(f"The {colour(c['color'])} capsule = {c['en']}{tag(c)}" + (f": {c['words']}." if c.get("words") else "."))
            for n in things:
                p = self.props[n]
                lines.append(f"The {colour(p['color']) + ' ' if p.get('color') else ''}{ {0: 'box', 1: 'cylinder', 2: 'ball', 3: 'cone'}[KINDS.get(p['kind'], (0, 0))[1]] } = {self.label(n)}{tag(p)}" + (f": {p['words']}." if p.get("words") else "."))
            for name in dict.fromkeys(s["place"] for s in shots):
                p = self.places[name]
                if p.get("words") or p.get("ref"):
                    here = [str(s["id"]) for s in shots if s["place"] == name]
                    lines.append("Place" + (f" of SHOT {' and '.join(here)}" if len(where) > 1 else "") + f"{tag(p)}: {p.get('words', p.get('en', name))}.")
            for i, s in enumerate(shots):
                a, long = (s["start"] - zero) / self.fps, self.seconds(s)
                lines.append(("" if not i else f"{a:.1f} s HARD CUT\n") + f"SHOT {s['id']}, {a:.1f}-{a + long:.1f} s. {s.get('en') or s['what']}".rstrip())
                lines += ["  Camera " + c for c in self.camera_lines(s, zero=a, short=short)]
                moving = any(st["path"] for n in people + things for st in s["steps"].get(n, []))
                marks = [0.0] if short else sorted({0.0, round(long - .1, 1), *(round(st["t0"] + .3, 1) for n in s["steps"] for st in s["steps"][n] if 0 < st["t0"] < long - .6), *([round(k * 1.5, 1) for k in range(1, 99) if k * 1.5 < long - .7] if (moving or long > 4) and not short else [])})
                last = {}
                for t in marks:
                    bits = []
                    for n in people + things:
                        if n not in s["steps"]:
                            continue
                        words = self.words(s, n, t)
                        if n in things and (not words or any(self.current(s, p, t)[0]["hold"] == n for p in people if p in s["steps"])):
                            continue
                        did = "" if short else self.doing(s, n, t)
                        if short and words:  # the clip shows the rest
                            words = words.split(",")[0]
                        text = f"{self.label(n)[0].upper() + self.label(n)[1:]} {words}" + (f", {did}" if did and "hidden behind" not in words else "") if words else f"{self.label(n)} out of frame" if n in people else ""
                        if text and last.get(n) != text:
                            bits.append(text)
                        last[n] = text
                    if bits:
                        lines.append(f"  {a + t:.1f} s: " + "; ".join(bits) + ".")
                if s.get("say"):
                    who, _, line = s["say"].rpartition(":")
                    who = who.strip()
                    lines.append(f"  {self.label(who)} says in Korean: \"{line.strip()}\"" if who in self.cast else f"  Voice-over, nobody on screen moves the lips: \"{line.strip()}\"")
                if s.get("sound"):
                    lines.append(f"  Sound: {s['sound']}.")
            if people:
                lines.append("The pale side of each head is only a sign for where the face is.")
            locks = [f"Exactly {len(people)} {'person' if len(people) == 1 else 'people'} in the whole clip, never another one." if people else "No people."]
            holders = {}
            for item, who in dict.fromkeys((i, w) for s in shots for i, w, _ in s.get("held", []) if w in people):
                holders.setdefault(item, []).append(self.label(who))
            locks += [f"{self.label(i)[0].upper() + self.label(i)[1:]} is only ever with {h[0]}." if len(h) == 1 else f"There is only one {self.props[i]['en']}: it goes from {' to '.join(h)}." for i, h in holders.items()]
            if any(self.props[n]["kind"] in ("car", "van", "truck", "bus", "motorbike") for n in things):
                locks.append("The pale end of a vehicle is its front with the headlights, the red end its rear.")
            locks.append("Cuts only at " + ", ".join(f"{(s['start'] - zero) / self.fps:.1f}" for s in shots[1:]) + " s." if len(shots) > 1 else "One continuous take, no cuts.")
            lines.append(" ".join(locks) + (" No text or logos." if short else " Natural weight and contact, nothing passes through anything. No text, captions or logos added."))
            if d.get("style"):
                lines.append(f"Style: {d['style']}")
            text = "\n".join(lines)
            out.append(f"\n## 클립 {clip_name(clip)} · {total:g}초 · 글 {len(text):,}자 · 그림 {len(refs)}장\n\n붙일 것: 영상 `clips/{clip_name(clip)}.mp4`" + "".join(f", 그림{i + 1} `{r}`" for i, r in enumerate(refs)) + f"\n\n```text\n{text}\n```")
        return "\n".join(out) + "\n"


def titled(shot, t):
    """Whether the on-screen words are on at this second of the shot (`text time`)."""
    a, b = shot.get("text time", (0, 1e9))
    return bool(shot.get("text")) and a - .02 <= t <= b + .02


def title_band(scene, shot):
    """Top and bottom of the on-screen words, from 1 at the top of the picture to -1 at the bottom."""
    tall = scene.height > scene.width
    rows = shot["text"].split("\n")
    size = (scene.width * .075 if tall else scene.width * .042) * (.8 if len(shot["text"]) > 24 else 1) / scene.height
    top = {"upper": .13, "center": .5 - size * .65 * len(rows), "lower": (.74 if tall else .88) - size * 1.3 * len(rows)}[shot.get("text at", "upper" if tall else "lower")]
    return 1 - 2 * top, 1 - 2 * (top + size * 1.3 * len(rows))


def tables(scene):
    """Cast, shots, clips and edit order as the tables project.md uses."""
    cell = lambda v: str(v or "").replace("\n", " / ").replace("|", "/")
    row = lambda *cells: "| " + " | ".join(cell(c) for c in cells) + " |"
    head = lambda *cells: [row(*cells), "|" + "---|" * len(cells)]
    refs = lambda thing: ", ".join([thing["ref"]] if isinstance(thing.get("ref"), str) else thing.get("ref", []))
    colour = lambda value: COLORS[value][1] if value in COLORS else value
    clip_of = {n: clip for clip in scene.clips for n in clip}
    out = ["# project.md에 옮길 표 (장면 파일에서 계산)", "", "## 사람 · 제품 · 장소", "", *head("이름", "프롬프트 이름", "프리비즈 색", "그대로 쓰는 말", "참조 그림")]
    out += [row(n, c["en"], colour(c["color"]), c.get("words"), refs(c)) for n, c in scene.cast.items()]
    out += [row(n, p["en"], colour(p.get("color", "")), p.get("words"), refs(p)) for n, p in scene.props.items() if p.get("words") or p.get("ref")]
    out += [row(n, "", "", p.get("words"), refs(p)) for n, p in scene.places.items() if n]
    out += ["", "## 샷", "", *head("샷", "시작", "길이", "그림", "카메라", "화면 글자", "대사", "소리", "클립")]
    out += [row(s["id"], f"{s['start'] / scene.fps:g}", f"{scene.seconds(s):g}", s["what"], scene.camera_cell(s), s.get("text"), s.get("say"), s.get("sound ko"), clip_name(clip_of[s["id"]]) if s["id"] in clip_of else "") for s in scene.shots]
    out += ["", "## 클립", "", *head("클립", "샷", "길이", "프리비즈", "붙인 그림", "모델", "만든 것", "고른 것", "크레딧", "상태")]
    for clip in scene.clips:
        shots = [scene.shot(n) for n in clip]
        people, things = scene.appearing(shots)
        pictures = people + [n for n in things if scene.props[n].get("ref")]
        out.append(row(clip_name(clip), ", ".join(map(str, clip)), f"{sum(scene.seconds(s) for s in shots):g}", f"previs/out/clips/{clip_name(clip)}.mp4", ", ".join([*pictures, *dict.fromkeys(s["place"] for s in shots if s["place"])]), "", "", "", "", "만들기 전"))
    out += ["", "## 편집 순서", "", "`클립 안 시작`은 고른 클립에서 이 샷이 시작하는 초입니다. 앞을 더 길게 만들었으면 그만큼 더합니다.", "", *head("시작", "샷", "클립", "클립 안 시작", "길이", "화면 글자", "대사", "소리")]
    for s in scene.shots:
        if s["id"] in clip_of:
            first = scene.shot(clip_of[s["id"]][0])
            out.append(row(f"{s['start'] / scene.fps:g}", s["id"], clip_name(clip_of[s["id"]]), f"{(s['start'] - first['start']) / scene.fps:g}", f"{scene.seconds(s):g}", s.get("text"), s.get("say"), s.get("sound ko")))
    return "\n".join(out) + "\n"


HAND_WRITTEN = ("참조 그림", "모델", "만든 것", "고른 것", "크레딧", "상태")  # columns people fill in: kept when the scene changes


REDO = "프리비즈 바뀜, 다시 확인"


def same_shots(old, new):
    """Which new shot each old one has become, by what happens in it: {old number: new number}. Numbers shift when a shot is put in or taken out."""
    import difflib
    out, free = {}, [row["샷"] for row in new]
    text = {row["샷"]: row.get("그림", "") for row in new}
    alike = lambda a, b: 1.0 if a == b else difflib.SequenceMatcher(None, a, b).ratio()
    pairs = sorted(((alike(row.get("그림", ""), text[n]), row["샷"] == n, -abs(i - k), row["샷"], n) for i, row in enumerate(old) for k, n in enumerate(free)), reverse=True)
    for likeness, _, _, a, b in pairs:
        if likeness >= .6 and a not in out and b in free:
            out[a] = b
            free.remove(b)
    for row in old:  # rewritten altogether, but still in its place
        if row["샷"] not in out and row["샷"] in free:
            out[row["샷"]] = row["샷"]
            free.remove(row["샷"])
    return out


def refresh(page, new):
    """project.md with its tables brought up to the scene, and what to tell. Words around the tables, extra columns, extra rows and everything written by hand stay; a take stays with the shot it was made for, whatever its number is now."""
    split = lambda line: [c.strip() for c in line.strip().strip("|").split("|")]

    def parse(text):
        """(header, rows as dicts, line numbers of the table)."""
        lines = text.split("\n")
        at = [i for i, x in enumerate(lines) if x.lstrip().startswith("|")]
        if not at:
            return [], [], at
        head = split(lines[at[0]])
        return head, [dict(zip(head, split(lines[i]))) for i in at[2:]], at

    def section(text, title):
        return re.search(rf"^## {re.escape(title)}[ \t]*(?:[ \t]{{2,}}[^\n]*)?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    parts = [part.split("\n", 1) for part in new.split("\n## ")[1:]]
    fresh = {title: parse(body)[:2] for title, body in parts}
    was = {title: parse(found[1])[:2] if (found := section(page, title)) else ([], []) for title in fresh}
    old_shots, new_shots = was["샷"][1], fresh["샷"][1]
    moved = same_shots([row for row in old_shots if row.get("샷")], new_shots)
    of = lambda row: [n.strip() for n in row.get("샷", "").split(",") if n.strip()]
    look = lambda shots, rows: [tuple(row.get(k, "") for k in ("그림", "카메라", "길이")) for n in shots for row in rows if row.get("샷") == n]
    notes, takes, left = [], {}, []
    for row in was["클립"][1]:  # where each clip has gone: to the one that has most of its shots
        now = [moved[n] for n in of(row) if n in moved]
        goal = max(fresh["클립"][1], key=lambda c: (sum(n in of(c) for n in now), c["클립"] == row.get("클립")), default=None)
        if goal and not row["클립"].startswith("옛 ") and any(n in of(goal) for n in now) and goal["클립"] not in takes:
            takes[goal["클립"]] = row
        elif row.get("만든 것"):
            left.append(row)
    for title, body in parts:
        head, rows = fresh[title]
        found = section(page, title)
        if not found:
            spot = re.search(r"^## 결정", page, re.M)
            at = spot.start() if spot else len(page)
            page = page[:at].rstrip("\n") + f"\n\n## {title}\n{body.rstrip()}\n\n" + page[at:]
            continue
        old_head, old_rows = was[title]
        extra = [h for h in old_head if h not in head]
        back = {b: a for a, b in moved.items()}
        out = []
        for row in rows:
            if title == "클립":
                before = takes.get(row["클립"], {})
            elif title == "이름" or title.startswith("사람"):
                before = next((x for x in old_rows if x.get("이름") == row["이름"]), {})
            else:
                before = next((x for x in old_rows if x.get("샷") == back.get(row["샷"])), {})
            cells = {**row, **{k: v for k, v in before.items() if v and (k in extra or k in HAND_WRITTEN)}}
            if title == "클립" and before.get("만든 것"):
                name = before["클립"]
                if name != row["클립"]:
                    cells["고른 것"] = re.sub(r"^([a-z])\b", rf"{name}-\1", cells["고른 것"])  # the file keeps its name
                    notes.append(f"{name} → {row['클립']}")
                if look(of(before), old_shots) != look(of(row), new_shots) and REDO not in cells["상태"]:
                    cells["상태"] = (cells["상태"] + " · " + REDO).strip(" ·")
            out.append(cells)
        if title == "클립":
            for row in left:  # made, but its shot is gone or now belongs to another clip
                row["클립"] = "옛 " + row["클립"].removeprefix("옛 ")
                row["상태"] = row.get("상태", "") if REDO in row.get("상태", "") else (row.get("상태", "") + " · " + REDO).strip(" ·")
                out.append(row)
        elif title.startswith("사람"):
            out += [x for x in old_rows if x.get("이름") and x["이름"] not in [row["이름"] for row in rows]]
        elif title == "편집 순서":
            for cells in out:  # a clip made under another number: name the footage itself
                file = re.search(r"\d\d+(?:-\d\d+)?-[a-z]\b", next((c.get("고른 것", "") for c in made if c["클립"] == cells["클립"]), ""))
                if file and not re.fullmatch(re.escape(cells["클립"]) + "-[a-z]", file[0]):
                    cells["클립"] += f" ({file[0]})"
        if title == "클립":
            made = out
        head = head + extra
        text = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(cells.get(h, "") for h in head) + " |" for cells in out]
        lines, at = found[1].split("\n"), parse(found[1])[2]
        if at:
            lines[at[0]:at[-1] + 1] = text
        else:
            lines = ["", *text, *lines]
        page = page[:found.start(1)] + "\n".join(lines) + page[found.end(1):]
    return page, ["project.md: 클립 번호가 밀려 만든 것을 함께 옮겼습니다(" + ", ".join(notes) + "). 파일 이름은 예전 번호 그대로이니, 새로 만들 때는 없는 이름을 쓰세요."] if notes else []


def josa(word, pair):
    """The particle that fits the last letter: josa("서연", "이가") is "서연이"."""
    code = ord(word[-1]) - 0xAC00
    return word + pair[0 if 0 <= code < 11172 and code % 28 else 1]


def spoken(line): return line.split(":", 1)[-1]
def clip_name(clip): return f"{clip[0]:02d}" if len(clip) == 1 else f"{clip[0]:02d}-{clip[-1]:02d}"


def way(degrees, noun):
    d = (degrees + 180) % 360 - 180
    side, a = "right" if d > 0 else "left", abs(d)
    if noun == "face":
        return "facing the camera" if a < 22 else f"three-quarter view facing screen {side}" if a < 66 else f"in profile facing screen {side}" if a < 114 else f"seen from behind, turned to screen {side}" if a < 158 else "back to the camera"
    return "front toward the camera" if a < 22 else f"front three-quarter, nose toward screen {side}" if a < 66 else f"side view, nose toward screen {side}" if a < 114 else f"rear three-quarter, nose toward screen {side}" if a < 158 else "rear toward the camera"


def ease(k, start, end):
    if start and end:
        return mix(k, smooth(k), .8)
    if start:
        return k * k * (2 - k) if k < 1 else 1
    return 1 - ease(1 - k, True, False) if end else k


def curve(points, n=24):
    """A soft path through the points as [(position, distance so far)]."""
    out, total = [], 0.0
    if len(points) == 2:
        dense = [mix(points[0], points[1], k / n) for k in range(n + 1)]
    else:
        p, dense = [points[0], *points, points[-1]], []
        for i in range(1, len(p) - 2):
            for k in range(n):
                t = k / n
                dense.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p[i - 1:i + 3])))
        dense.append(points[-1])
    for i, q in enumerate(dense):
        total += length(sub(q, dense[i - 1])) if i else 0
        out.append((q, total))
    return out


def along(path, distance):
    def at(d):
        for (a, da), (b, db) in zip(path, path[1:]):
            if d <= db:
                return mix(a, b, (d - da) / ((db - da) or 1))
        return path[-1][0]
    a, b = at(max(0, distance - .25)), at(min(path[-1][1], distance + .25))
    return at(clamp(distance, 0, path[-1][1])), math.atan2(b[1] - a[1], b[0] - a[0])


def gap(a, b, p):
    line = sub(b, a)
    k = clamp(dot(sub(p, a), line) / (dot(line, line) or 1), 0, .93)
    return length(sub(p, add(a, mul(line, k))))


def through(a, b, lo, hi):
    near, far = 0.0, .97
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-9:
            if not lo[i] <= a[i] <= hi[i]:
                return False
            continue
        t0, t1 = sorted(((lo[i] - a[i]) / d, (hi[i] - a[i]) / d))
        near, far = max(near, t0), min(far, t1)
    return near < far


def load(path):
    with open(path, encoding="utf-8-sig") as f:  # Windows editors may add a mark at the start
        try:
            data = json.load(f)
        except json.JSONDecodeError as problem:
            raise SystemExit(f"{os.path.basename(path)} {problem.lineno}번째 줄: JSON이 끊깁니다. 쉼표나 따옴표를 확인하세요. ({problem.msg})")
    data, stop, notes = tidy(data)
    for line in notes:
        print("참고:", line)
    if stop:
        raise SystemExit("\nSTOP: ".join(stop))
    return Scene(data)


def write_text(scene, out, source):
    os.makedirs(out, exist_ok=True)
    hints = scene.check()
    with open(os.path.join(out, "prompts.md"), "w", encoding="utf-8") as f:
        f.write(scene.prompts())
    with open(os.path.join(out, "prompts-short.md"), "w", encoding="utf-8") as f:
        f.write(scene.prompts(True))
    with open(os.path.join(out, "project-tables.md"), "w", encoding="utf-8") as f:
        f.write(tables(scene))
    with open(os.path.join(out, "hints.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(hints) + "\n" if hints else "참고할 점 없음\n")
    page = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(source))), "project.md")
    if os.path.basename(source) == "scene.json" and os.path.exists(page):
        with open(page, encoding="utf-8") as f:
            old = f.read()
        new, notes = refresh(old, tables(scene))
        for line in notes:
            print("참고:", line)
        if new != old:
            with open(page, "w", encoding="utf-8") as f:
                f.write(new)
            print("project.md: 샷, 클립, 편집 순서 표를 장면 파일에 맞췄습니다.")
    print(f"{len(scene.shots)} shots, {scene.frames / scene.fps:g} s, {scene.width}x{scene.height}")
    print("\n".join(hints) or "no hints")


# ================================================================ Blender from here on

PLACE_GAP = 1500  # places stand this far apart in the file, so one never shows in another
PAPER, SOFT, RULE, CAMERA_MARK = (.985, .985, .98), (.42, .44, .48), (.84, .84, .83), (1, .80, .05)
LIGHTS = {"day": (.24, .30, .37), "dusk": (.36, .19, .11), "night": (.006, .009, .024), "indoor": (.24, .24, .24)}  # linear


class Stage:
    """The scene as Blender objects."""

    def __init__(self, scene):
        self.s, self.materials, self.objects, self.loose = scene, {}, {}, []
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.bs = bpy.context.scene
        self.offset = {name: (0, i * PLACE_GAP, 0) for i, name in enumerate(scene.places)}
        self.setup()
        for name, place in scene.places.items():
            fixed, loose = surroundings(place)
            for one_sided in (0, 1):
                parts = [p for p, single in fixed if single == one_sided]
                if not one_sided:  # the studio light leaves level ground dim: lift its colours
                    parts = [(v, f, tuple(x ** .5 for x in rgb(c))) for v, f, c in parts]
                else:
                    parts = [(v, f, tuple(x ** .7 for x in rgb(c))) for v, f, c in parts]
                if parts:
                    self.mesh(f"{name} {'walls' if one_sided else 'ground'}", shift(parts, self.offset[name])).display.show_shadows = False
            for i, (parts, x, y) in enumerate(loose):
                lo, hi = bounds(parts)
                obj = self.mesh(f"{name} scenery {i + 1}", shift(parts, self.offset[name]))
                self.loose.append((name, obj, lo, hi))
        for name, prop in scene.props.items():
            self.objects[name] = self.mesh(name, prop["parts"])
        for name, cast in scene.cast.items():
            root = bpy.data.objects.new(name, None)
            self.bs.collection.objects.link(root)
            root.empty_display_size = .3
            self.objects[name] = root
            for part, parts in zip(("body", "head"), capsule(cast["color"])):
                obj = self.mesh(f"{name} {part}", parts)
                obj.parent = root
                self.objects[name, part] = obj
        self.animate()

    def setup(self):
        r, sh = self.bs.render, self.bs.display.shading
        r.engine = "BLENDER_WORKBENCH"
        r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = self.s.width, self.s.height, 100, self.s.fps
        self.bs.frame_start, self.bs.frame_end = 1, self.s.frames
        self.bs.view_settings.view_transform = "Standard"
        self.bs.world = bpy.data.worlds.new("sky")
        sh.light, sh.color_type, sh.background_type = "STUDIO", "MATERIAL", "WORLD"
        sh.show_backface_culling = True  # walls are one-sided, so the camera may stand behind them
        sh.show_shadows, sh.shadow_intensity = True, .30
        self.bs.view_settings.exposure = 1.0  # the studio light alone is dim
        sh.show_cavity, sh.cavity_type, sh.curvature_ridge_factor, sh.curvature_valley_factor = True, "SCREEN", .6, .9
        sh.show_specular_highlight = False
        self.bs.display.light_direction = (-.45, .40, .80)
        self.bs.display.render_aa = "8"

    def material(self, colour):
        colour = tuple(round(v, 3) for v in rgb(colour))
        if colour not in self.materials:
            m = bpy.data.materials.new("#%02x%02x%02x" % tuple(int(clamp(v, 0, 1) * 255) for v in colour))
            m.diffuse_color = (*(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in colour), 1)
            m.roughness = .8
            self.materials[colour] = m
        return self.materials[colour]

    def mesh(self, name, parts):
        verts, faces, slots, colours = [], [], [], []
        for v, f, colour in parts:
            m = self.material(colour)
            if m not in colours:
                colours.append(m)
            faces += [tuple(i + len(verts) for i in face) for face in f]
            slots += [colours.index(m)] * len(f)
            verts += v
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        for m in colours:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", slots)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.set_sharp_from_angle(angle=math.radians(38))
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        self.bs.collection.objects.link(obj)
        return obj

    def keys(self, block, path, rows, step=False):
        """Write rows of (frame, values) as keyframes; a channel that never changes gets one."""
        block.animation_data_create()
        action = block.animation_data.action
        if not action:
            action = block.animation_data.action = bpy.data.actions.new(block.name)
        for i in range(len(rows[0][1])):
            values = [row[1][i] for row in rows]
            data = rows[:1] if max(values) - min(values) < 1e-6 else rows
            index = -1 if path in ("lens", "hide_render", "hide_viewport", "dof.focus_distance") else i
            if hasattr(action, "fcurve_ensure_for_datablock"):
                curve_ = action.fcurve_ensure_for_datablock(block, path, index=max(index, 0))
            else:
                curve_ = action.fcurves.new(path, index=max(index, 0))
            curve_.keyframe_points.add(len(data))
            curve_.keyframe_points.foreach_set("co", [v for row in data for v in (row[0], row[1][i])])
            for point in curve_.keyframe_points:
                point.interpolation = "CONSTANT" if step else "LINEAR"
            curve_.update()

    def animate(self):
        s, rows, away = self.s, {}, (0, 0, -5000)
        self.cameras = {}
        for shot in s.shots:
            shift_by = self.offset[shot["place"]]
            for f in range(shot["frames"]):
                t, frame = f / s.fps, shot["start"] + f + 1
                for name in s.cast:
                    if name in shot["steps"]:
                        m, base, tall = s.frame_of(shot, name, t)
                        rows.setdefault(name, []).append((frame, add(base, shift_by), quaternion(m)))
                        rows.setdefault((name, "body"), []).append((frame, (1, 1, tall - .22)))
                        rows.setdefault((name, "head"), []).append((frame, (0, 0, tall - .125)))
                    else:
                        rows.setdefault(name, []).append((frame, away, (1, 0, 0, 0)))
                for name in s.props:
                    if name in shot["steps"]:
                        pos, turn, tilt = s.thing(shot, name, t)
                        rows.setdefault(name, []).append((frame, add(pos, shift_by), quaternion(matmul(rot("z", math.degrees(turn)), rot("y", math.degrees(tilt))))))
                    else:
                        rows.setdefault(name, []).append((frame, away, (1, 0, 0, 0)))
            cam = bpy.data.cameras.new(f"shot {shot['id']:02d}")
            cam.sensor_width, cam.sensor_fit, cam.clip_start, cam.clip_end = shot["camera"].get("sensor", 36), "AUTO", .02, 900
            obj = self.cameras[shot["id"]] = bpy.data.objects.new(cam.name, cam)
            obj.rotation_mode = "QUATERNION"
            self.bs.collection.objects.link(obj)
            frames = [(shot["start"] + i + 1, c) for i, c in enumerate(shot["cam"])]
            self.keys(obj, "location", [(f, add(c["pos"], shift_by)) for f, c in frames])
            self.keys(obj, "rotation_quaternion", [(f, q) for f, q in steady([(f, quaternion(c["rot"])) for f, c in frames])])
            self.keys(cam, "lens", [(f, (c["lens"],)) for f, c in frames])
            if "f" in shot["camera"] or any(p["do"] == "focus" for p in shot["phases"]):  # soft background only where the shot asks for it
                self.bs.display.shading.use_dof = cam.dof.use_dof = True
                cam.dof.aperture_fstop = shot["camera"].get("f", 2.0)
                self.keys(cam, "dof.focus_distance", [(shot["start"] + i + 1, (s.focus(shot, i / s.fps),)) for i in range(shot["frames"])])
        for key, data in rows.items():
            obj = self.objects[key]
            if isinstance(key, tuple):  # the body gets shorter or taller, the head goes with it
                self.keys(obj, "scale" if key[1] == "body" else "location", data)
                continue
            obj.rotation_mode = "QUATERNION"
            self.keys(obj, "location", [(f, p) for f, p, _ in data])
            self.keys(obj, "rotation_quaternion", steady([(f, q) for f, _, q in data]))
        for place, obj, lo, hi in self.loose:  # buildings and trees step aside when they stand in the way
            state = []
            for shot in s.shots:
                ends = [shot["cam"][k] for k in (0, len(shot["cam"]) // 2, -1)]
                hide = shot["place"] == place and any(all(lo[i] - .4 < c["pos"][i] < hi[i] + .4 for i in range(3)) or through(c["pos"], c["aim"], lo, hi) for c in ends)
                state.append((shot["start"] + 1, (float(hide),)))
            self.keys(obj, "hide_render", state, True)
            self.keys(obj, "hide_viewport", state, True)
        self.keys(self.bs.world, "color", [(shot["start"] + 1, LIGHTS[s.places[shot["place"]].get("light", "day")]) for shot in s.shots], True)

    def mark_cuts(self):
        for shot in self.s.shots:
            marker = self.bs.timeline_markers.new(f"{shot['id']:02d}", frame=shot["start"] + 1)
            marker.camera = self.cameras[shot["id"]]
        self.bs.camera = self.cameras[self.s.shots[0]["id"]]

    def picture(self, path):
        image = self.bs.render.image_settings
        if hasattr(image, "media_type"):
            image.media_type = "IMAGE"
        image.file_format, image.quality, image.color_mode = "JPEG", 95, "RGB"
        self.bs.render.filepath = path

    def plan(self, shots, path, size, crop=False):
        """The set from straight above, as background for one shot or a whole place. `crop`: only as high as what happens there. Returns (centre, metres across)."""
        s, points = self.s, []
        for shot in shots:
            points += [s.body(shot, n, t)[0] for n in s.present(shot) for t in (0, s.seconds(shot))]
            points += [s.thing(shot, n, 0)[0] for n in s.subjects(shot["camera"]) if n in s.props] + [c["pos"] for c in shot["cam"][::12]]
        lo, hi = ([f(p[i] for p in points) for i in (0, 1)] for f in (min, max))
        air = 1.4 if any(s.present(shot) for shot in shots) else .3
        spans = [(hi[i] - lo[i]) * 1.22 + air for i in (0, 1)]
        tall = clamp(spans[1] / spans[0] + .12, .42, 1) if crop else 1  # picture height as a share of its width
        across = clamp(max(spans[0], spans[1] / tall), .8, 60)
        centre, shot = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2), shots[0]
        camera = bpy.data.cameras.new("plan")
        camera.type, camera.ortho_scale, camera.clip_end = "ORTHO", across, 200
        obj = bpy.data.objects.new("plan", camera)
        self.bs.collection.objects.link(obj)
        obj.location = add(self.offset[shot["place"]], (*centre, 100))
        hidden = [o for _, o, _, _ in self.loose]
        curves = [(o, o.animation_data.action) for o in hidden]
        for o in hidden:
            o.animation_data.action = None
            o.hide_render = True
        r, sh = self.bs.render, self.bs.display.shading
        r.resolution_x, r.resolution_y = size, round(size * tall / 2) * 2
        sh.background_type, sh.background_color = "VIEWPORT", (.45, .45, .45)
        self.bs.camera = obj
        self.bs.frame_set(shot["start"] + 1)
        self.picture(path)
        bpy.ops.render.render(write_still=True)
        for o, action in curves:
            o.animation_data.action = action
            if hasattr(o.animation_data, "action_slot") and action.slots:
                o.animation_data.action_slot = action.slots[0]
        r.resolution_x, r.resolution_y, sh.background_type = s.width, s.height, "WORLD"
        bpy.data.objects.remove(obj)
        return centre, across


def steady(rows):
    """Neighbouring quaternions on the same side, so nothing spins the long way round."""
    out = [rows[0]]
    for frame, q in rows[1:]:
        last = out[-1][1]
        out.append((frame, q if sum(a * b for a, b in zip(q, last)) >= 0 else tuple(-v for v in q)))
    return out


# ---------------------------------------------------------------- drawing on pictures (numpy and Blender's own fonts)


class Canvas:
    fonts, words = {}, {}

    def __init__(self, pixels):
        self.px = pixels

    @classmethod
    def blank(cls, w, h, colour):
        import numpy as np
        px = np.empty((h, w, 3), np.float32)
        px[:] = colour
        return cls(px)

    @classmethod
    def load(cls, path, size=None):
        import numpy as np
        image = bpy.data.images.load(path, check_existing=False)  # works alike in Blender 4.5 and 5
        if size and tuple(image.size) != tuple(size):
            image.scale(*size)
        w, h = image.size
        px = np.empty(w * h * image.channels, np.float32)
        image.pixels.foreach_get(px)
        px = px.reshape(h, w, -1)[::-1, :, :3].copy()
        bpy.data.images.remove(image)
        return cls(px)

    def save(self, path, quality=92):
        import numpy as np
        h, w = self.px.shape[:2]
        image = bpy.data.images.new("page", w, h, alpha=False)
        px = np.ones((h, w, 4), np.float32)
        px[..., :3] = np.clip(self.px[::-1], 0, 1)
        image.pixels.foreach_set(px.ravel())
        image.file_format, image.filepath_raw = "PNG" if path.endswith(".png") else "JPEG", path
        image.save(quality=quality)
        bpy.data.images.remove(image)

    def paste(self, other, x, y):
        h, w = other.px.shape[:2]
        self.px[y:y + h, x:x + w] = other.px

    def region(self, x0, y0, x1, y1):
        import numpy as np
        h, w = self.px.shape[:2]
        a, b, c, d = max(0, int(x0)), max(0, int(y0)), min(w, int(x1) + 2), min(h, int(y1) + 2)
        if a >= c or b >= d:
            return None
        yy, xx = np.mgrid[b:d, a:c]
        return slice(b, d), slice(a, c), xx + .5, yy + .5

    def blend(self, area, cover, colour, alpha=1.0):
        import numpy as np
        cover = np.clip(cover, 0, 1)[..., None] * alpha
        self.px[area[0], area[1]] = self.px[area[0], area[1]] * (1 - cover) + np.asarray(colour, np.float32) * cover

    def rect(self, x, y, w, h, colour, alpha=1.0, radius=0):
        import numpy as np
        area = self.region(x - 1, y - 1, x + w + 1, y + h + 1)
        if area:
            qx, qy = np.abs(area[2] - x - w / 2) - w / 2 + radius, np.abs(area[3] - y - h / 2) - h / 2 + radius
            d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - radius
            self.blend(area, .5 - d, colour, alpha)

    def disc(self, x, y, r, colour, alpha=1.0):
        import numpy as np
        area = self.region(x - r - 1, y - r - 1, x + r + 1, y + r + 1)
        if area:
            self.blend(area, r - np.hypot(area[2] - x, area[3] - y) + .5, colour, alpha)

    def line(self, points, width, colour, alpha=1.0, dash=0):
        import numpy as np
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        area = self.region(min(xs) - width, min(ys) - width, max(xs) + width, max(ys) + width)
        if not area:
            return
        cover, run = np.zeros(area[2].shape, np.float32), 0
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            dx, dy = bx - ax, by - ay
            long2 = dx * dx + dy * dy or 1e-6
            k = np.clip(((area[2] - ax) * dx + (area[3] - ay) * dy) / long2, 0, 1)
            c = width / 2 - np.hypot(area[2] - ax - k * dx, area[3] - ay - k * dy) + .5
            if dash:
                c = np.where((run + k * long2 ** .5) % (dash * 2) < dash, c, 0)
            cover = np.maximum(cover, c)
            run += long2 ** .5
        self.blend(area, cover, colour, alpha)

    def polygon(self, points, colour, alpha=1.0):
        """A convex shape."""
        import numpy as np
        area = self.region(min(p[0] for p in points) - 1, min(p[1] for p in points) - 1, max(p[0] for p in points) + 1, max(p[1] for p in points) + 1)
        if not area:
            return
        turn = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) > 0 else -1
        inside = np.full(area[2].shape, 1e9, np.float32)
        for a, b in zip(points, points[1:] + points[:1]):
            nx, ny = (a[1] - b[1]) * turn, (b[0] - a[0]) * turn
            inside = np.minimum(inside, ((area[2] - a[0]) * nx + (area[3] - a[1]) * ny) / (math.hypot(nx, ny) or 1))
        self.blend(area, inside + .5, colour, alpha)

    def arrow(self, points, width, colour, edge=INK):
        total = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        head = width * 3.4
        if total < head * 1.1:
            return
        tip, body, left = points[-1], list(points), head * .8
        while len(body) > 1 and math.dist(body[-1], tip) < left:
            last = body.pop()
        a, b = body[-1], last
        d0, d1 = math.dist(a, tip), math.dist(b, tip)
        k = clamp((d0 - left) / ((d0 - d1) or 1), 0, 1)
        neck = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        body.append(neck)
        ux, uy = (tip[0] - neck[0]) / (math.dist(tip, neck) or 1), (tip[1] - neck[1]) / (math.dist(tip, neck) or 1)
        for grow, c in ((2.2, edge), (0, colour)):
            self.line(body, width + grow * 2, c)
            r = head / 2 + grow * 1.4
            self.polygon([(tip[0] + ux * grow * 1.8, tip[1] + uy * grow * 1.8), (neck[0] - uy * r - ux * grow, neck[1] + ux * r - uy * grow), (neck[0] + uy * r - ux * grow, neck[1] - ux * r - uy * grow)], c)

    @classmethod
    def font(cls, bold):
        import blf
        if bold not in cls.fonts:
            home = {True: ["C:/Windows/Fonts/malgunbd.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc"],
                    False: ["C:/Windows/Fonts/malgun.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc"]}
            path = next((p for p in home[bold] if os.path.exists(p)), None)
            fallback = next((p for p in home[False] if os.path.exists(p)), None)
            cls.fonts[bold] = (blf.load(path or fallback) if path or fallback else 0, bold and not path)
        return cls.fonts[bold]

    @classmethod
    def glyphs(cls, text, size, bold):
        """The text as a mask, drawn once and kept."""
        import blf
        import imbuf
        import numpy as np
        key = (text, size, bold)
        if key not in cls.words:
            font, thicken = cls.font(bold)
            blf.size(font, size)
            w, h, base = int(blf.dimensions(font, text)[0]) + 6, int(size * 1.5), int(size * .42)
            image = imbuf.new((w, h))
            with blf.bind_imbuf(font, image):
                blf.color(font, 1, 1, 1, 1)
                for dx in ((0, max(.6, size * .03)) if thicken else (0,)):
                    blf.position(font, 2 + dx, base, 0)
                    blf.draw_buffer(font, text)
            if hasattr(image, "with_buffer"):
                with image.with_buffer() as buffer:
                    px = np.asarray(buffer)[::-1].astype(np.float32) / 255
                mask = px[..., 3] if px[..., 3].min() < 1 else px[..., 0]
            else:  # Blender 4.5: by way of a small file
                import tempfile
                path = os.path.join(tempfile.gettempdir(), "previs-word.png")
                imbuf.write(image, filepath=path)
                mask = cls.load(path).px[..., 0]
            image.free()
            cls.words[key] = mask.copy()
        return cls.words[key]

    @classmethod
    def measure(cls, text, size, bold=False): return cls.glyphs(text, size, bold).shape[1] - 6 if text else 0

    def text(self, x, y, text, size, colour=INK, bold=False, anchor="left", alpha=1.0):
        """Draws with the top of the letters at y; returns the width."""
        if not text:
            return 0
        mask = self.glyphs(text, size, bold)
        h, w = mask.shape
        x = int(x - (w / 2 if anchor == "center" else w if anchor == "right" else 2))
        y = int(y - size * .16)
        H, W = self.px.shape[:2]
        a, b, c, d = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if a < c and b < d:
            self.blend((slice(b, d), slice(a, c)), mask[b - y:d - y, a - x:c - x], colour, alpha)
        return w - 6

    def paragraph(self, x, y, width, text, size, colour=INK, bold=False, lines=9, gap=1.42):
        """Korean text broken between words; returns the y below it."""
        rows = []
        for block in text.split("\n"):
            row = ""
            for word in block.split():
                if row and self.measure(row + " " + word, size, bold) > width:
                    rows.append(row)
                    row = word
                else:
                    row = (row + " " + word).strip()
            rows.append(row)
        if len(rows) > lines:
            rows = rows[:lines]
            rows[-1] += " …"
        for row in rows:
            self.text(x, y, row, size, colour, bold)
            y += round(size * gap)
        return y


# ---------------------------------------------------------------- storyboard, notes clip


def shown_colour(name, scene): return rgb(scene.cast[name]["color"])


def tags(scene, canvas, shot, frame, taken=None):
    """Name labels above heads, or on the chest where the on-screen words already stand."""
    t, used = frame / scene.fps, []
    size = round(max(17, min(canvas.px.shape[:2]) * .030))
    for name in scene.present(shot):
        v = scene.seen(shot, name, t)
        if not v["in_frame"] or not v["face"] or scene.blocked(shot, name, t):
            continue
        cam = shot["cam"][min(shot["frames"] - 1, frame)]
        x, y, _ = scene.project(cam, scene.head(shot, name, t, 0, .17))
        h, w = canvas.px.shape[:2]
        wide = canvas.measure(name, size, True) + size
        px = clamp((x + 1) / 2 * w, wide / 2 + 6, w - wide / 2 - 6)
        py = clamp((1 - y) / 2 * h - size * 1.7, 6, h - size * 2)
        if taken and taken[0] - size * 1.8 < py < taken[1] and py < h:
            py = clamp((1 - scene.project(cam, scene.head(shot, name, t, .2, -.42))[1]) / 2 * h, 6, h - size * 2)
        while any(abs(px - a) < (wide + b) / 2 and abs(py - c) < size * 1.6 for a, b, c in used):
            py = py - size * 1.7 if py > size * 1.8 else max(c for _, _, c in used) + size * 1.7
        used.append((px, wide, py))
        colour = shown_colour(name, scene)
        canvas.rect(px - wide / 2 - 1.5, py - 1.5, wide + 3, size * 1.55 + 3, (1, 1, 1), .9, size * .4)
        canvas.rect(px - wide / 2, py, wide, size * 1.55, colour, 1, size * .36)
        canvas.text(px, py + size * .27, name, size, (1, 1, 1) if sum(colour) < 1.35 else INK, True, "center")


def title_words(scene, canvas, shot, t):
    """The on-screen words where they are meant to stand; returns the rows of the picture they take."""
    if not titled(shot, t):
        return None
    h, w = canvas.px.shape[:2]
    tall = scene.height > scene.width
    size = round((w * .075 if tall else w * .042) * (.8 if len(shot["text"]) > 24 else 1))
    rows = shot["text"].split("\n")
    y = (1 - title_band(scene, shot)[0]) / 2 * h
    for row in rows:
        for dx, dy in ((2, 2), (-1, 1), (1, -1), (-1, -1)):
            canvas.text(w / 2 + dx, y + dy, row, size, INK, True, "center", .75)
        canvas.text(w / 2, y, row, size, (1, 1, 1), True, "center")
        y += size * 1.3
    return y - size * 1.3 * len(rows), y


def screen(canvas, x, y):
    h, w = canvas.px.shape[:2]
    return ((x + 1) / 2 * w, (1 - y) / 2 * h)


def draw_moves(scene, canvas, shot, t, until):
    """On the last frame before a move: where people go, the frame the camera ends on, and an arrow for the move."""
    first, total = scene.cam_at(shot, t), scene.seconds(shot)
    h, w = canvas.px.shape[:2]
    for name in shot["steps"]:
        if min(until, total) - t > .15 and any(s["path"] and s["t0"] < min(until, total) and s["by"] > t for s in shot["steps"][name]):
            points = []
            for k in range(41):
                pos = (scene.body if name in scene.cast else scene.thing)(shot, name, mix(t, min(until, total), k / 40))[0]
                x, y, z = scene.project(first, add(pos, (0, 0, .04)))
                if z > .05 and abs(x) < 1.02 and abs(y) < 1.02:
                    points.append(screen(canvas, x, y))
                elif len(points) > 1:
                    break
                else:
                    points = []
            if len(points) > 1:
                canvas.arrow(points, max(4, w * .008), shown_colour(name, scene) if name in scene.cast else (.85, .86, .88))
    for p in [p for p in shot["phases"] if t - .06 < p["t0"] < until - .06 and p["do"] not in ("hold", "focus")]:
        last, do = scene.cam_at(shot, p["t1"]), p["do"]
        kind, wide = MOVES[do][0], max(4, w * .010)
        if kind in ("dist", "dz", "zoom") or do == "go":  # the frame it ends on, or the corners it opens to
            ahead = lambda c: apply(c["rot"], (0, 0, -1))
            corners = []
            if dot(ahead(first), ahead(last)) > .92:
                far = max(.2, dot(sub(last["aim"], last["pos"]), ahead(last)))
                tx, ty = last["tan"]
                corners = [scene.project(first, add(last["pos"], apply(last["rot"], (sx * tx * far, sy * ty * far, -far)))) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            if corners and all(z > 0 and abs(x) < 1 and abs(y) < 1 for x, y, z in corners):
                points = [screen(canvas, x, y) for x, y, _ in corners]
                canvas.line(points + points[:1], max(4, w * .0085), INK, .55)
                canvas.line(points + points[:1], max(2, w * .0045), CAMERA_MARK)
                for (x, y), (sx, sy) in zip(points, ((-1, 1), (1, 1), (1, -1), (-1, -1))):
                    fx, fy = screen(canvas, sx * .985, sy * .985)
                    canvas.arrow([(fx, fy), (mix(fx, x, .84), mix(fy, y, .84))], max(3, w * .005), CAMERA_MARK)
            else:
                out = MOVES[do][1] > 0 and kind != "zoom" or do == "zoom out"
                for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
                    a, b = screen(canvas, sx * .94, sy * .92), screen(canvas, sx * .76, sy * .70)
                    canvas.arrow([b, a] if out else [a, b], max(3, w * .006), CAMERA_MARK)
        elif kind in ("pan", "truck", "arc"):
            d = p["add"].get("pan" if kind == "pan" else kind, 0)
            to, y = (1 if d > 0 else -1), .86 if kind == "pan" else -.80
            bow = 0 if kind == "truck" else .10 if kind == "arc" else -.07
            reach = .62 if do == "whip pan" else .34
            points = [screen(canvas, mix(-reach, reach, k / 10) * to, y - bow * (1 - (k / 5 - 1) ** 2)) for k in range(11)]
            canvas.arrow(points, wide * (1.3 if do == "whip pan" else 1), CAMERA_MARK)
        elif kind in ("crane", "ped", "tilt"):
            up = 1 if p["add"].get(kind, 0) > 0 else -1
            canvas.arrow([screen(canvas, .90, -.40 * up), screen(canvas, .90, .40 * up)], wide, CAMERA_MARK)
        elif kind == "roll":
            to = 1 if p["add"].get("roll", 0) > 0 else -1
            canvas.arrow([(w / 2 + h * .36 * math.sin(a * to), h / 2 - h * .36 * math.cos(a * to)) for a in [math.radians(-30 + 6 * k) for k in range(11)]], wide, CAMERA_MARK)


def draw_plan(scene, canvas, shot, centre, across, together=False, first=True, drawn=None):
    """Camera, its path and everybody's path on the picture from above. `together`: several numbered cameras on one plan."""
    high, size = canvas.px.shape[:2]
    at = lambda p: ((p[0] - centre[0]) / across * size + size / 2, high / 2 - (p[1] - centre[1]) / across * size)
    if first:
        canvas.px[:] = canvas.px * .55 + .45  # the set steps back behind the marks
    place = scene.places[shot["place"]]
    if place["kind"] == "room":
        w, d, _ = place.get("size", (7, 5, 2.7))
        a, b, c, e = at((-w / 2, d / 2)), at((w / 2, d / 2)), at((w / 2, -d / 2)), at((-w / 2, -d / 2))
        canvas.line([a, b, c, e, a], 5, (.35, .36, .38))
    total = scene.seconds(shot)
    begin, last = shot["cam"][0], shot["cam"][-1]
    ways = []
    for cam, strong in ((last, .10), (begin, .20)):  # the field of view at the end, then at the start
        ahead = apply(cam["rot"], (0, 0, -1))
        turn, spread, here = math.atan2(ahead[1], ahead[0]), math.atan(cam["tan"][0]), at(cam["pos"])
        ways.append((turn, here))
        moved = math.dist(cam["pos"], begin["pos"]) > .15 or abs(turn - math.atan2(*reversed(apply(begin["rot"], (0, 0, -1))[:2]))) > .1
        if math.hypot(ahead[0], ahead[1]) > .3 and (cam is begin or moved):
            reach = size * (.16 if together else 1.5)
            sides = [(here[0] + reach * math.cos(turn + k * spread), here[1] - reach * math.sin(turn + k * spread)) for k in (1, -1)]
            canvas.polygon([here, *sides], CAMERA_MARK, strong + (.18 if together else 0))
            for p in sides:
                canvas.line([here, p], 1.5, (.72, .55, 0), .8 if cam is begin else .35)
    turn, here = ways[-1]
    for name in shot["steps"]:
        if name in scene.props and not shot["steps"][name][0]["path"]:
            continue
        spot = lambda t: (scene.body(shot, name, t) if name in scene.cast else scene.thing(shot, name, t))[:2]
        colour = shown_colour(name, scene) if name in scene.cast else (.55, .57, .60)
        points = [at(spot(total * k / 16)[0]) for k in range(17)]
        canvas.arrow(points, 6, colour)
    drawn = [] if drawn is None else drawn
    r = size * (.013 if together else .030)
    fresh = [n for n in scene.present(shot) if not any(n == m and math.dist(at(scene.body(shot, n, 0)[0]), q) < .5 / across * size for m, _, q in drawn)]
    for name in fresh:
        pos, facing = scene.body(shot, name, 0)[:2]
        x, y = at(pos)
        canvas.disc(x, y, r + 2, INK)
        canvas.disc(x, y, r, shown_colour(name, scene))
        canvas.polygon([(x + r * math.cos(facing + a), y - r * math.sin(facing + a)) for a in [math.radians(-90 + 15 * k) for k in range(13)]], FACE)  # the pale half is the face, as in the picture
        drawn.append((name, f"{name} {shot['id']}" if together else name, (x, y)))
    path = [at(shot["cam"][round(k * (shot["frames"] - 1) / 24)]["pos"]) for k in range(25)]
    canvas.arrow(path, 5, CAMERA_MARK)
    c, n = (math.cos(turn), -math.sin(turn)), (math.sin(turn), math.cos(turn))
    u = size * (.011 if together else .024)
    body = [(here[0] - c[0] * u * a + n[0] * u * b, here[1] - c[1] * u * a + n[1] * u * b) for a, b in ((0, -.9), (0, .9), (2.4, .9), (2.4, -.9))]
    canvas.polygon(body, INK)
    canvas.polygon([(here[0] + c[0] * u * .9 + n[0] * u, here[1] + c[1] * u * .9 + n[1] * u), (here[0] + c[0] * u * .9 - n[0] * u, here[1] + c[1] * u * .9 - n[1] * u), (here[0] - c[0] * u * .2, here[1] - c[1] * u * .2)], INK)
    if together:
        x, y = here[0] - c[0] * u * 4.6, here[1] - c[1] * u * 4.6
        canvas.disc(x, y, 17, INK)
        canvas.text(x, y - 12, str(shot["id"]), 21, (1, 1, 1), True, "center")
        return [here, (x, y)]
    plan_names(canvas, drawn, r, [here])


def plan_names(canvas, drawn, r, cameras):
    """Names next to people on a plan, each at the first place where it covers nothing."""
    high, size = canvas.px.shape[:2]
    labels, busy = [], [spot for _, _, spot in drawn] + cameras
    for _, name, (x, y) in drawn:
        wide = canvas.measure(name, 17, True) + 10
        side, down = r + wide / 2 + 5, r + 16
        places = [(x, y + down), (x, y - down), (x + side, y), (x - side, y), (x + side, y + down), (x - side, y + down), (x + side, y - down), (x - side, y - down), (x + side + 40, y), (x - side - 40, y)]
        clash = lambda p: 3 * sum(abs(p[0] - a) < (wide + b) / 2 + 3 and abs(p[1] - c) < 26 for a, b, c in labels) + sum(abs(p[0] - a) < wide / 2 + r and abs(p[1] - b) < 10 + r for a, b in busy) + 5 * (not (wide / 2 + 4 < p[0] < size - wide / 2 - 4 and 14 < p[1] < high - 14))
        tx, ty = min(places, key=clash)
        labels.append((tx, wide, ty))
        canvas.rect(tx - wide / 2, ty - 12, wide, 24, (1, 1, 1), .88, 4)
        canvas.text(tx, ty - 9, name, 17, INK, True, "center")


def board_times(scene, shot):
    """Frames worth seeing: the first, the last, and wherever a move or a person's step begins or ends."""
    end = shot["frames"] - 1
    if shot.get("frames at"):
        return [min(end, round(t * scene.fps)) for t in shot["frames at"]]
    joints = [t for p in shot["phases"] if p["do"] != "hold" for t in (p["t0"], p["t1"])]
    joints += [t for steps in shot["steps"].values() for st in steps if st["t0"] or st["path"] and st["by"] < scene.seconds(shot) for t in (st["t0"], st["by"] if st["path"] else st["t0"] + FADE)]
    def state(n, t):
        pos, turn, *rest = (scene.body if n in scene.cast else scene.thing)(shot, n, t)
        return [*pos, math.cos(turn) / 2, math.sin(turn) / 2, rest[0]]
    def picture(f):  # numbers that change when the picture does
        t = f / scene.fps
        cam = scene.state(shot, t, shake=False)
        return [*cam["pos"], *apply(cam["rot"], (0, 0, -3)), cam["roll"] / 20, cam["lens"] / 20, scene.focus(shot, t) / 8 if any(p["do"] == "focus" for p in shot["phases"]) else 0, *(v for n in shot["steps"] for v in state(n, t))]
    times = [0]
    for f in sorted({min(end, round(t * scene.fps)) for t in joints} | {end}):
        if f - times[-1] >= min(8, end / 3) and max(abs(a - b) for a, b in zip(picture(f), picture(times[-1]))) > .06:
            times.append(f)
    if len(times) == 1 and any(abs(a - b) > .04 for a, b in zip(picture(end // 2), picture(0))):  # there and back again
        times.append(end)
    if len(times) == 2:  # whatever moves is shown at its beginning, on its way and at its end
        times.insert(1, (times[0] + times[1]) // 2)
    most = 4 if scene.height > scene.width else 6
    return times if len(times) <= most else [times[round(k * (len(times) - 1) / (most - 1))] for k in range(most)]


def camera_strip(scene, c, x, y, width, shot):
    """The camera's timeline: a bar with one block per stretch and what happens in it; returns the y below."""
    total = scene.seconds(shot)
    c.rect(x, y, width, 12, (.90, .90, .89), 1, 3)
    for p in shot["phases"]:
        if p["do"] != "hold":
            c.rect(x + width * p["t0"] / total, y, max(4, width * (p["t1"] - p["t0"]) / total), 12, CAMERA_MARK, 1, 3)
    for a, b, _ in scene.segments(shot)[1:]:
        c.rect(x + width * a / total - 1, y, 2, 12, INK)
    y += 22
    for a, b, words in scene.camera_lines(shot, True):
        c.text(x, y + 1, f"{a:.1f}–{b:.1f}", 18, SOFT, True)
        y = c.paragraph(x + 84, y, width - 84, words, 20, INK, False, 4) + 3
    return y


LEGEND = "밝은 쪽이 얼굴, 상자의 밝은 쪽이 차 앞. 모양은 자리표시이고 실제 사람과 물건은 영상 모델이 만듭니다."


def page_head(scene, c, width, info):
    """Title, numbers, who has which colour, and how to read the shapes; returns the y below."""
    M = 56
    c.text(M, 36, scene.data.get("title", "스토리보드"), 46, INK, True)
    c.text(width - M, 34, info, 24, SOFT, anchor="right")
    x = width - M
    for name in reversed(list(scene.cast)):
        role = scene.cast[name].get("role", "")
        label = name + (f" {role}" if role and role not in name and name not in role else "")
        x -= c.measure(label, 24, True)
        c.text(x, 78, label, 24, INK, True)
        c.disc(x - 20, 92, 11, INK)
        c.disc(x - 20, 92, 9.5, shown_colour(name, scene))
        x -= 62
    c.text(M, 98, LEGEND, 20, SOFT)
    c.rect(M, 136, width - 2 * M, 2.5, INK)
    return 160


def shot_words(scene, c, shot, x, y, width):
    """Number, length and what happens; returns the y below."""
    zero = shot["start"] / scene.fps
    c.text(x, y, f"{shot['id']}", 50, INK, True)
    c.text(x + width, y + 6, f"{scene.seconds(shot):g}초", 30, INK, True, "right")
    c.text(x + width, y + 44, f"{zero:.1f}–{zero + scene.seconds(shot):.1f}", 19, SOFT, anchor="right")
    y = c.paragraph(x, y + 76, width, shot["what"], 24, INK, False, 5)
    for label, key in (("대사", "say"), ("자막", "text"), ("소리", "sound ko")):
        if shot.get(key):
            c.text(x, y + 9, label, 18, SOFT, True)
            y = c.paragraph(x + 46, y + 5, width - 46, shot[key].replace("\n", " "), 22, INK, key == "say", 3)
    return y


def shot_cell(scene, c, folder, shot, x, y, width, tall):
    """One shot: its frames, the plan from above, the words and the camera. Returns the y below it. Tall pictures stand side by side, wide ones run left to right."""
    zero, times, GAP = shot["start"] / scene.fps, board_times(scene, shot), 12
    ratio = scene.height / scene.width
    if tall:
        across = 4 if len(times) > 3 else 3
        fw = (width - (across - 1) * GAP) // across
    else:
        across = 2 if len(times) == 4 else min(3, len(times))
        fw = (600 if across == 1 else 505) if ratio < .8 else 440
    fh = round(fw * ratio)
    for k, f in enumerate(times):
        pic = Canvas.load(os.path.join(folder, f"{shot['id']:02d}", f"{shot['start'] + f + 1:05d}.jpg"), (fw, fh))
        draw_moves(scene, pic, shot, f / scene.fps, times[k + 1] / scene.fps if k + 1 < len(times) else 99)
        tags(scene, pic, shot, f, title_words(scene, pic, shot, f / scene.fps))
        fx, fy = x + k % across * (fw + GAP), y + k // across * (fh + 36)
        c.rect(fx - 1.5, fy - 1.5, fw + 3, fh + 3, INK)
        c.paste(pic, fx, fy)
        fact = scene.facts(shot, f / scene.fps)
        words = [f"{fact['lens']:.0f}mm", f"높이 {fact['height']:.1f}m"] + ([f"거리 {fact['distance']:.1f}m"] if fact["distance"] else [])
        wide = c.text(fx, fy + fh + 8, f"{zero + f / scene.fps:.1f}초", 20, INK, True)
        c.text(fx + wide + (8 if tall else 14), fy + fh + 9, (" " if tall else "  ").join(words[1 if tall else 0:]), 17 if tall else 18, SOFT)
    below = y + -(-len(times) // across) * (fh + 36)
    placement = " · ".join(scene.placement_words(shot, 0, True))

    def plan(px, py, size):
        pic = Canvas.load(os.path.join(folder, f"plan-{shot['id']:02d}.jpg"), (size, size))
        draw_plan(scene, pic, shot, *shot["plan"])
        c.rect(px - 1, py - 1, size + 2, size + 2, RULE)
        c.paste(pic, px, py)
    if tall:  # frames above; under them the plan, the words and the camera next to each other
        if len(times) < 3:  # room next to the frames
            px = x + len(times) * (fw + GAP)
            plan(px, y, fw)
            b = c.paragraph(px, y + fw + 12, fw, placement, 20, SOFT, True, 4, 1.3)
            b = camera_strip(scene, c, px, b + 10, fw, shot)
            if len(times) == 1:
                return max(below, b, shot_words(scene, c, shot, px + fw + 30, y - 4, fw - 18))
            return max(b, shot_words(scene, c, shot, x, below + 4, width))
        size = 300
        column = (width - size - 60) // 2
        plan(x, below + 10, size)
        a = shot_words(scene, c, shot, x + size + 30, below + 4, column)
        b = c.paragraph(x + size + 60 + column, below + 10, column, placement, 20, SOFT, True, 4, 1.3)
        b = camera_strip(scene, c, x + size + 60 + column, b + 12, column, shot)
        return max(below + 10 + size, a, b)
    px, size = x + across * (fw + GAP) + 10, 330
    plan(px, y, size)
    a = c.paragraph(px, y + size + 10, size, placement, 19, SOFT, True, 4, 1.3)
    tx = px + size + 32
    b = camera_strip(scene, c, tx, shot_words(scene, c, shot, tx, y - 4, x + width - tx) + 18, x + width - tx, shot)
    return max(below, a, b)


def storyboard(scene, folder, out):
    W, M = 2400, 56
    tall = scene.height > scene.width
    columns = 2 if tall else 1
    width = (W - 2 * M - (columns - 1) * 60) // columns
    rows = []
    for at in range(0, len(scene.shots), columns):  # draw each row on its own strip, then cut it to what it needs
        strip = Canvas.blank(W, 2600, PAPER)
        ends = [shot_cell(scene, strip, folder, shot, M + k * (width + 60), 6, width, tall) for k, shot in enumerate(scene.shots[at:at + columns])]
        rows.append(Canvas(strip.px[:int(max(ends)) + 14]))
    pages, used = [[]], 0
    for row in rows:
        if used and used + row.px.shape[0] > (2300 if tall else 2000):
            pages.append([])
            used = 0
        pages[-1].append(row)
        used += row.px.shape[0] + 24
    made = []
    for number, page in enumerate(pages):
        c = Canvas.blank(W, 160 + sum(row.px.shape[0] + 24 for row in page) + 10, PAPER)
        y = page_head(scene, c, W, f"{scene.data.get('aspect', '16:9')}  ·  {scene.frames / scene.fps:g}초  ·  {len(scene.shots)}샷  ·  {number + 1}/{len(pages)}쪽")
        for i, row in enumerate(page):
            c.paste(row, 0, y)
            y += row.px.shape[0] + 24
            if i < len(page) - 1:
                c.rect(M, y - 14, W - 2 * M, 1.2, RULE)
        path = os.path.join(out, f"storyboard-{number + 1}.png")
        c.save(path)
        made.append(path)
    clear_old(out, "storyboard", len(pages))
    return made


def clear_old(out, word, count):
    for old in range(count + 1, 40):
        if os.path.exists(extra := os.path.join(out, f"{word}-{old}.png")):
            os.remove(extra)


def floor_plans(scene, stage, folder, out):
    """One page per place: every camera of that place with its number, path and field of view."""
    made = []
    for number, (name, place) in enumerate(scene.places.items()):
        shots = [s for s in scene.shots if s["place"] == name]
        if not shots:
            continue
        size, W = 1300, 2000
        file = os.path.join(folder, f"floor-{number + 1}.jpg")
        centre, across = stage.plan(shots, file, size, True)
        pic = Canvas.load(file)
        drawn, cameras = [], []
        for shot in shots:
            cameras += draw_plan(scene, pic, shot, centre, across, together=True, first=shot is shots[0], drawn=drawn)
        plan_names(pic, drawn, size * .013, cameras)
        xs = [x for _, _, (x, _) in drawn] + [x for x, _ in cameras]
        a, b = max(0, int(min(xs)) - 190), min(size, int(max(xs)) + 190)  # a narrow place is cut to what happens there
        if b - a < size * .75:
            pic, size = Canvas(pic.px[:, a:b].copy()), b - a
        high = pic.px.shape[0]
        c = Canvas.blank(W, 4000, PAPER)
        c.text(56, 40, f"{scene.data.get('title', '')}  ·  {name or '배치'}".strip(" ·"), 42, INK, True)
        c.text(W - 56, 52, f"카메라 {len(shots)}대  ·  가로 {across:.0f} m", 24, SOFT, anchor="right")
        c.rect(56, 118, W - 112, 2.5, INK)
        c.rect(55, 139, size + 2, high + 2, RULE)
        c.paste(pic, 56, 140)
        y = 140
        for shot in shots:
            c.text(size + 92, y, str(shot["id"]), 32, INK, True)
            y = c.paragraph(size + 150, y + 3, W - size - 206, " · ".join(scene.placement_words(shot, 0, True)), 21, INK, True, 3)
            for a, b, words in scene.camera_lines(shot, True):
                y = c.paragraph(size + 150, y, W - size - 206, f"{a:.1f}–{b:.1f}  {words}", 19, SOFT, False, 3)
            y += 16
        c.px = c.px[:max(high + 170, int(y) + 20)]
        path = os.path.join(out, f"floorplan-{len(made) + 1}.png")
        c.save(path)
        made.append(path)
    clear_old(out, "floorplan", len(made))
    return made


def streak(scene, folder, shot):
    """Motion blur for fast turns: Workbench has none, and a whip pan without it looks like a mistake. Smears the picture along the way it moves."""
    import numpy as np
    for f in range(1, shot["frames"]):
        t = f / scene.fps
        if not any({"pan", "tilt"} & set(p["add"]) and p["t0"] - .12 < t < p["t1"] + .12 for p in shot["phases"]):
            continue
        a, b = shot["cam"][f - 1], shot["cam"][f]
        (x0, y0, z), (x1, y1, z1) = scene.project(a, a["aim"]), scene.project(b, a["aim"])
        z = min(z, z1)
        dx, dy = (x1 - x0) / 2 * scene.width * .5, (y0 - y1) / 2 * scene.height * .5  # half a frame of shutter
        steps = int(min(28, math.hypot(dx, dy) / 2))
        path = os.path.join(folder, f"{shot['id']:02d}", f"{shot['start'] + f + 1:05d}.jpg")
        if steps < 5 or z <= 0 or not os.path.exists(path):
            continue
        pic = Canvas.load(path)
        h, w = pic.px.shape[:2]
        total = np.zeros_like(pic.px)
        for k in range(steps):
            shift_x, shift_y = round(dx * (k / (steps - 1) - .5)), round(dy * (k / (steps - 1) - .5))
            total += pic.px[np.clip(np.arange(h) + shift_y, 0, h - 1)][:, np.clip(np.arange(w) + shift_x, 0, w - 1)]
        Canvas(total / steps).save(path, 95)


def notes_frames(scene, folder, target):
    """The same frames with names on the people and a strip with shot, time, lens and words underneath."""
    w, h = scene.width, scene.height
    tall = h > w
    band = 210 if tall else 132
    band += (h + band) % 2
    k = w / 720 if tall else w / 1280
    for shot in scene.shots:
        strip = Canvas.blank(w, band, (.09, .10, .12))
        x = round(24 * k)
        strip.text(x, 18, f"샷 {shot['id']}", round(34 * k), (1, 1, 1), True)
        strip.text(x + 150 * k, 24, scene.summary(shot), round(20 * k), CAMERA_MARK, True)
        line = shot["what"] if not shot.get("say") else shot["say"]
        strip.paragraph(x + (0 if tall else 150 * k), 74 if tall else 60, w - 2 * x - (0 if tall else 150 * k), line, round(21 * k), (.93, .93, .93), False, 3 if tall else 2)
        for f in range(shot["frames"]):
            n = shot["start"] + f + 1
            c = Canvas.blank(w, h + band, (0, 0, 0))
            pic = Canvas.load(os.path.join(folder, f"{shot['id']:02d}", f"{n:05d}.jpg"))
            tags(scene, pic, shot, f, title_words(scene, pic, shot, f / scene.fps))
            c.paste(pic, 0, 0)
            c.paste(strip, 0, h)
            fact = scene.facts(shot, f / scene.fps)
            clock = f"{f / scene.fps:.1f} / {scene.seconds(shot):g}초   {fact['lens']:.0f}mm  높이 {fact['height']:.1f}m" + (f"  거리 {fact['distance']:.1f}m" if fact["distance"] else "")
            c.text(w - x, h + (24 if not tall else 160), clock, round(18 * k), (.62, .65, .70), anchor="right")
            c.rect(0, h + band - 7, w, 7, (.22, .24, .28))
            c.rect(0, h + band - 7, w * n / scene.frames, 7, CAMERA_MARK)
            for s in scene.shots[1:]:
                c.rect(w * s["start"] / scene.frames - 1, h + band - 7, 2, 7, (.09, .10, .12))
            c.save(os.path.join(target, f"{n:05d}.jpg"), 90)
    return w, h + band


def encode(files, size, fps, path):
    """Pictures into an H.264 mp4 with Blender's own encoder."""
    bs = bpy.data.scenes.new("encode")
    r = bs.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = *size, 100, fps
    bs.frame_start, bs.frame_end = 1, len(files)
    bs.view_settings.view_transform = "Standard"
    editor = bs.sequence_editor_create()
    for name in ("use_cache_raw", "use_cache_final"):  # every frame kept in memory would be 4 GB for a 45 second film
        if hasattr(editor, name):
            setattr(editor, name, False)
    strips = editor.strips if hasattr(editor, "strips") else editor.sequences
    strip = strips.new_image("frames", files[0], 1, 1)
    for f in files[1:]:
        strip.elements.append(os.path.basename(f))
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor, r.ffmpeg.ffmpeg_preset, r.ffmpeg.audio_codec = "MPEG4", "H264", "HIGH", "GOOD", "NONE"
    r.use_file_extension = False
    r.filepath = path
    with bpy.context.temp_override(scene=bs):
        bpy.ops.render.render(animation=True, scene=bs.name)
    bpy.data.scenes.remove(bs)


def render(scene, out, board_only, only):
    import shutil
    import subprocess
    import time
    begun = time.time()
    folder = os.path.join(out, "work")
    stage = Stage(scene)
    print(f"scene built in {time.time() - begun:.0f} s", flush=True)
    wanted = [s for s in scene.shots if not only or s["id"] in only]
    os.makedirs(folder, exist_ok=True)
    for shot in scene.shots:
        shot["plan"] = stage.plan([shot], os.path.join(folder, f"plan-{shot['id']:02d}.jpg"), 400)
    floors = floor_plans(scene, stage, folder, out)
    stage.mark_cuts()
    stage.picture("//#####")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.system.memory_cache_limit = 512
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "previs.blend"), compress=True)
    for shot in scene.shots:
        here = os.path.join(folder, f"{shot['id']:02d}")
        frames = [shot["start"] + f + 1 for f in range(shot["frames"])]
        if shot not in wanted and os.path.isdir(here):  # kept from last time: only the numbers move when an earlier shot changed length
            old = sorted(os.listdir(here))
            if len(old) == len(frames):
                for a in old:
                    os.rename(os.path.join(here, a), os.path.join(here, "x" + a))
                for a, n in zip(old, frames):
                    os.rename(os.path.join(here, "x" + a), os.path.join(here, f"{n:05d}.jpg"))
                continue
        shutil.rmtree(here, ignore_errors=True)
        os.makedirs(here)
        todo = sorted({frames[-1], *(frames[f] for f in board_times(scene, shot))}) if board_only else frames
        if board_only:
            for n in todo:
                stage.bs.frame_set(n)
                stage.bs.camera = stage.cameras[shot["id"]]
                stage.picture(os.path.join(here, f"{n:05d}.jpg"))
                bpy.ops.render.render(write_still=True)
        else:  # a fresh Blender every 96 frames: without a graphics card one process fills the memory
            for a in range(todo[0], todo[-1] + 1, 96):
                b = min(a + 95, todo[-1])
                run = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", os.path.join(out, "previs.blend"), "-o", os.path.join(here, "#####"), "-s", str(a), "-e", str(b), "-a"], capture_output=True, text=True, errors="replace")
                if not os.path.exists(os.path.join(here, f"{b:05d}.jpg")):
                    raise SystemExit(f"shot {shot['id']} did not render:\n{(run.stdout + run.stderr)[-1500:]}")
        print(f"shot {shot['id']} rendered, {time.time() - begun:.0f} s", flush=True)
        streak(scene, folder, shot)
    for page in storyboard(scene, folder, out) + floors:
        print("page", page)
    keep = os.path.join(out, "frames")
    os.makedirs(keep, exist_ok=True)
    for shot in scene.shots:
        for word, f in (("first", 0), ("last", shot["frames"] - 1)):
            shutil.copy(os.path.join(folder, f"{shot['id']:02d}", f"{shot['start'] + f + 1:05d}.jpg"), os.path.join(keep, f"{shot['id']:02d}-{word}.jpg"))
    if board_only:
        return
    picture = lambda shot: [os.path.join(folder, f"{shot['id']:02d}", f"{shot['start'] + f + 1:05d}.jpg") for f in range(shot["frames"])]
    flat = os.path.join(folder, "all")  # one folder with every frame: an image strip reads from a single folder
    notes = os.path.join(folder, "notes")
    for d in (flat, notes):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    for shot in scene.shots:
        for f in picture(shot):
            shutil.copy(f, flat)
    size = (scene.width, scene.height)
    every = lambda d, a=1, b=scene.frames: [os.path.join(d, f"{n:05d}.jpg") for n in range(a, b + 1)]
    encode(every(flat), size, scene.fps, os.path.join(out, "previs.mp4"))
    shutil.rmtree(os.path.join(out, "clips"), ignore_errors=True)  # shots may be grouped differently now
    os.makedirs(os.path.join(out, "clips"))
    for clip in scene.clips:
        a, b = scene.shot(clip[0]), scene.shot(clip[-1])
        encode(every(flat, a["start"] + 1, b["start"] + b["frames"]), size, scene.fps, os.path.join(out, "clips", f"{clip_name(clip)}.mp4"))
    encode(every(notes), notes_frames(scene, folder, notes), scene.fps, os.path.join(out, "previs-notes.mp4"))
    for d in (flat, notes):
        shutil.rmtree(d, ignore_errors=True)
    print(f"done in {time.time() - begun:.0f} s", flush=True)


def main():
    if hasattr(sys.stdout, "reconfigure"):  # Korean hints on a computer with another code page
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    only = []
    if "--shots" in argv:
        i = argv.index("--shots")
        only = [int(v) for v in argv[i + 1].split(",")]
        del argv[i:i + 2]
    board_only = "--board" in argv
    source, out = [a for a in argv if not a.startswith("--")][:2]
    out = os.path.abspath(out)
    scene = load(source)
    write_text(scene, out, source)
    if bpy:
        if bpy.app.version < (4, 5):
            raise SystemExit(f"Blender {bpy.app.version_string}은 오래되었습니다. 4.5 이상을 설치하세요.")
        render(scene, out, board_only, only)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as problem:  # a wrong name in the scene file: say so and stop (Blender would go on)
        print("STOP:", problem, flush=True)
        os._exit(1)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stderr.flush()
        os._exit(1)

