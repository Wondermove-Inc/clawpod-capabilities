"""The camera in the words of a film set: say the subject, the size of the shot and the move, and the place, the path, the lens and the focus follow. cine(film, "dolly in", who, 3, size="medium", lens=50, side=25)."""
from .base import *
from .drive import Path, ease
from .moves import _f, fly, lag, whip
from .moves import lens as _lens
SIZES = {      # what fills the height of the picture: (share of the figure's height, height of the middle)
    "extreme close": (.15, .925), "close": (.29, .885), "medium close": (.42, .835), "medium": (.60, .76), "cowboy": (.80, .68), "full": (1.22, .52), "wide": (2.1, .6), "extreme wide": (4.6, .95)}
KOREAN = {"익스트림 클로즈업": "extreme close", "클로즈업": "close", "바스트": "medium close", "웨이스트": "medium", "니": "cowboy", "풀": "full", "와이드": "wide", "익스트림 와이드": "extreme wide",
    "고정": "static", "팬": "pan", "틸트": "tilt", "달리 인": "dolly in", "달리 아웃": "dolly out", "트럭": "truck", "트래킹": "track", "팔로우": "follow", "리드": "lead", "붐": "boom", "크레인": "crane", "아크": "arc", "감아 빠지기": "spiral", "줌": "zoom", "크래시 줌": "crash zoom", "달리 줌": "dolly zoom",
    "랙 포커스": "rack focus", "더치": "dutch", "오버 더 숄더": "over the shoulder", "시점": "point of view", "부감": "top", "드러내기": "reveal", "핸드헬드": "handheld", "스테디캠": "steadicam", "몸에 붙인 카메라": "body mount", "드론": "drone", "드론 급강하": "drone dive"}
class Who:
    """What the camera looks at. at: feet, a point or a function of the second of the shot; turn: where it looks, in degrees (or a function); tall: its height in cm (a car 140, a bottle 13); eyes: where the eyes really are, see eyes_of(): close shots then frame and focus them, however the figure sways."""
    def __init__(self, at, turn=0, tall=178, eyes=None): self.at, self.turn, self.tall, self.eyes = _f(at), turn if callable(turn) else (lambda t: turn), tall, eyes
    def spot(self, t, ahead=0, right=0, up=0): p, q = self.at(t), math.radians(self.turn(t)); return [p[0] + ahead * math.cos(q) - right * math.sin(q), p[1] + ahead * math.sin(q) + right * math.cos(q), p[2] + up]
def _eye(p):
    for a in (getattr(getattr(p, "head", None), "a", None), p.a):
        for c in (a.get_components_by_class(unreal.SkeletalMeshComponent) if a else []):
            if c.does_socket_exist("FACIAL_L_Eye"): h, l, r = (c.get_socket_location(n) for n in ("head", "FACIAL_L_Eye", "FACIAL_R_Eye")); d = (l + r) * .5 - h; q = math.radians(p.a.get_actor_rotation().yaw + p.face); return (d.x * math.cos(q) + d.y * math.sin(q), 0, d.z)
def eyes_of(person, anim, at, turn=0, rate=1, start=0, off=None):
    """The way of a walking or standing person's eyes, read from the motion it plays: Who(at, 90, 176, eyes=eyes_of(h, walk, at, 90, rate=.8)). off: from the head bone to between the eyes (ahead, right, up); read from the face itself on a MetaHuman."""
    from .people import ahead
    off = off or _eye(person) or (10, 0, 9)
    a = unreal.load_asset(anim) if isinstance(anim, str) else anim; n = max(1, round(a.get_play_length() * 15)); S = [person.spot(anim, a.get_play_length() * i / n) for i in range(n)]; g, u = _f(at), turn if callable(turn) else (lambda t: turn)
    def e(t): x = ((start + t * rate) / a.get_play_length() % 1) * n; i = int(x); p, q = S[i % n], S[(i + 1) % n]; return list(ahead(g(t), u(t), [c + (d - c) * (x - i) + o for c, d, o in zip(p, q, off)]))
    return e
def _name(s): s = s.strip().lower(); return KOREAN.get(s, s)
def distance(share, tall, mm, ratio=16 / 9): """How far a lens must stand for `share` of a figure to fill the height of the picture."""; return share * tall * mm / (36.0 / ratio)
def pace(feel):
    """How a move begins and ends. cut: it already runs when the shot begins and still runs when it ends (most shots of a film); settle: runs and comes to rest; start: from rest; ease: both, for a shot that stands by itself; wait: creeps until something happens (a look, a halt), then comes nearer; even."""
    return {"even": lambda x: x, "ease": ease, "cut": lambda x: x + (ease(x) - x) * .3, "settle": lambda x: 1 - (1 - x) ** 2.2, "start": lambda x: x ** 2.2, "wait": lambda x: .4 * x + .6 * ease(max(0.0, (x - .15) / .85))}[feel]
def _seen(out, near, far, who, mm, around, d, up, side, seconds):
    """A rack needs its second thing in the picture: if it is not, the camera goes round until it stands beside the figure's head."""
    half = math.degrees(math.atan(18 / mm)); t = seconds / 2; p, q = near(t), far(t); back = math.degrees(math.atan2(p[1] - q[1], p[0] - q[0])) - who.turn(t)
    def off(a): c = around(t, d, a, up); u, v = math.atan2(p[1] - c[1], p[0] - c[0]), math.atan2(q[1] - c[1], q[0] - c[0]); return (math.degrees(v - u) + 180) % 360 - 180
    if math.dist(p[:2], q[:2]) > 1 and abs(off(side)) > half * .75: a = min((back + s for s in range(-60, 61)), key=lambda a: (abs(abs(off(a)) - half * .5), abs(a - side))); out["at"] = lambda t: around(t, d, a, up)
def plan(move, who, seconds, size="medium", lens=40, side=25, height=None, feel=None, much=None, ratio=16 / 9, to=None, way=1, hand=None, lead=.1, steep=1, person=None):
    """The move as numbers, without a camera: {at, to, focus, roll, mm, hand} (functions of the second). Its arguments are those of cine()."""
    m = _name(move); who = who if isinstance(who, Who) else Who(who); much = max(much, .02) if much is not None and m in ("dolly in", "dolly out", "track", "follow", "lead", "steadicam", "dolly zoom", "zoom", "crash zoom", "top") else much
    if isinstance(to, Who) and m != "over the shoulder": to = lambda t, q=to: q.spot(t, 0, 0, .85 * q.tall)
    share, mid = SIZES[_name(size)] if isinstance(size, str) else size; H = who.tall; d0 = distance(share, H, lens, ratio); e = pace(feel or ("ease" if m in ("rack focus", "crash zoom") else "cut")); X = lambda t: e(max(0.0, min(1.0, t / seconds)))
    up = mid * H if height is None else height; frame = share * H * ratio
    tight = who.eyes is not None and share < .85; keep = max(.45, min(1.0, 1.1 - share))      # a good operator knows the step and goes along with it: the closer, the more (following late would swing against the head)
    def calm(t): a, b = who.eyes(t), [who.eyes(max(0, t + (i - 5) * .1)) for i in range(11)]; return [x * keep + sum(q[k] for q in b) / 11 * (1 - keep) for k, x in enumerate(a)]
    middle = lambda t: (lambda e: [e[0], e[1], e[2] + (mid - .935) * H])(calm(t)) if tight else who.spot(t, 0, 0, mid * H)
    def aim(t, a=side): p, q = middle(t), math.radians(who.turn(t) + a); x = 2.5 * math.sin(math.radians(a)); o = lead * frame * x / math.sqrt(1 + x * x) * 1.08; return [p[0] + o * math.sin(q), p[1] - o * math.cos(q), p[2]]      # lead: the figure off the middle, in widths of the picture, with room where it looks
    def around(t, d, a, z): q = math.radians(who.turn(t) + a); p = aim(t, a); return [p[0] + d * math.cos(q), p[1] + d * math.sin(q), who.at(t)[2] + z]      # a: degrees from the front, + to its right hand
    near_ = .06 * H if share < .45 and abs(side) < 100 and m not in ("follow", "steadicam") else 0      # close by the eyes are sharp, not the middle of the head
    out = {"at": lambda t: around(t, d0, side, up), "to": aim, "focus": who.eyes if tight else (lambda t: who.spot(t, near_, 0, mid * H)), "roll": 0, "mm": None, "lens": lens, "tall": H, "legs": (lambda t: who.spot(t, 0, 0, .22 * H)) if share > 1 and m not in ("top", "point of view", "over the shoulder") else None, "hand": .25 if hand is None else hand}; k = lambda v: v if much is None else much
    stand = around(seconds / 2, d0, side, up); high = lambda at, x: (lambda t: [*aim(t)[:2], aim(t)[2] + .21 * x(t) * math.dist(at(t), aim(t)) * 36 / ratio / lens])      # high: the figure sinks into the lower third and the place opens above it
    if m == "static":      # the tripod: who walks, walks through a wide picture; a close one goes along with him
        out["hand"] = hand or 0.0
        if share > 1: mid_ = aim(seconds / 2); out["at"], out["to"] = (lambda t: stand), (lambda t: mid_)
    elif m in ("dolly in", "dolly out"):      # much: how much nearer, as a factor; left alone a fifth a second: a push that is meant to be seen
        f = k(min(2.6, 1.2 ** seconds)); a, b = (f, 1) if m == "dolly in" else (1, f); out["at"] = lambda t: around(t, d0 * (a * (b / a) ** X(t)), side, up)
    elif m == "truck":      # sideways past the subject; much: widths of the picture; left alone an eighth a second
        w = k(.13 * seconds) * frame * way; q = math.radians(who.turn(0) + side); s = (-math.sin(q), math.cos(q)); go = lambda t: w * (X(t) - .5); slide = lambda g, k: (lambda t: [c + v for c, v in zip(g(t), (s[0] * go(t) * k, s[1] * go(t) * k, 0))]); out["at"] = slide(out["at"], 1); out["to"] = slide(aim, .8)
    # who only keeps pace shows the same picture from the first second to the last. So these develop as they go: much = by how much the figure's size changes, way = -1 the other way round
    elif m == "track":      # overtakes a little and closes in
        f = k(1.3); g = lambda t: way * (X(t) - .5); b = side or 90; out["at"] = lag(lambda t: around(t, d0 * f ** -g(t), b - math.copysign(24, b) * g(t), up), seconds, 6); out["to"] = lambda t: aim(t, b - math.copysign(24, b) * g(t))
    elif m in ("follow", "lead", "steadicam"):      # lead: he walks into the close shot; follow: falls back and rises until the place lies open before him
        a = side if m == "lead" else 180 - side; f = k(2.0 if m == "lead" else 1.6); g = lambda t: way * (X(t) - .5) * (1 if m == "lead" else -1); turn_ = math.copysign(26 if m == "lead" else 34, 90 - abs(a - 90) if a > 90 else a or 1); at_ = lambda t: a + turn_ * (.5 - X(t)) * (1 if m == "lead" else 1.0); z = lambda t: up + (0 if m == "lead" else .06 * H * f * X(t) * max(0, way)); A = lag(lambda t: around(t, d0 * f ** -g(t), at_(t), z(t)), seconds, 5); out["at"] = (lambda t: [c + s for c, s in zip(A(t), (0, 0, math.sin(t * 2 * math.pi * .9) * .012 * H))]) if m == "steadicam" else A; out["to"] = (lambda t: aim(t, at_(t))) if tight else lag(lambda t: aim(t, at_(t)), seconds, 8); out["hand"] = (.5 if m == "steadicam" else .35) if hand is None else hand
    elif m == "boom": h = k(.16 * seconds) * H * way; out["at"] = lambda t: around(t, d0 * 1.3 ** (.6 - X(t)), side, max(.09 * H, up + h * (X(t) - .5))); out["to"] = lambda t: [*aim(t)[:2], aim(t)[2] + h * (X(t) - .5) * min(.7, max(.12, share - 1.1))]      # head and feet stay in the picture; the ground opens or closes under them
    elif m == "crane":      # way 1: from the figure up and back until the place lies open; -1: down to it
        f, h = k(3.2), k(3.2) * .75 * H; x = (lambda t: X(t)) if way > 0 else (lambda t: 1 - X(t)); out["at"] = lambda t: around(t, d0 * (1 + (f - 1) * x(t)), side, up + h * steep * x(t) ** 1.3); out["to"] = high(out["at"], x)
    elif m == "arc": s = k(14 * seconds) * way; out["at"] = lambda t: around(t, d0 * 1.4 ** (.5 - X(t)), side + s * (X(t) - .5), up); out["to"] = lambda t: aim(t, side + s * (X(t) - .5))      # round and a little closer: it arrives somewhere
    elif m == "spiral":      # from a detail so close that the place cannot be seen, round it and away until the whole place lies open; to: where it looks at the end; much: how many times farther it ends
        f = k(4.8); far = _f(to) if to is not None else None; out["at"] = lambda t: around(t, d0 * f ** X(t), side - 68 * way * (1 - X(t)), up + .13 * (f - 1) * d0 * steep * X(t) ** 1.2); out["to"] = (lambda t: [a + (b - a) * X(t) for a, b in zip(aim(t, side - 68 * way * (1 - X(t))), far(t))]) if far else aim
    elif m in ("pan", "tilt"):      # stands and turns onto the subject from much degrees beside it, or onto `to`: a pan goes from the subject to it, a tilt comes down from it to the subject (way=-1: up from the subject)
        home = to is None or (m == "tilt" and way > 0); P = around(seconds if home else 0, d0, side, up); a = aim(seconds if home else 0); v = [c - p for c, p in zip(a, P)]; r = math.hypot(v[0], v[1]); y, z = math.atan2(v[1], v[0]), math.atan2(v[2], r); s = math.radians(k(38) * way)
        if to is not None: b = [c - p for c, p in zip(_f(to)(0 if home else seconds), P)]; s = (math.atan2(b[1], b[0]) - y + math.pi) % (2 * math.pi) - math.pi if m == "pan" else math.atan2(b[2], math.hypot(b[0], b[1])) - z
        E = pace(feel or "settle"); u = (lambda t: s * (1 - E(max(0, min(1, t / (seconds * .78)))))) if home else (lambda t: s * ease(max(0, min(1, (t / seconds - .15) / .75))))
        out["at"] = lambda t: P; out["to"] = (lambda t: [P[0] + r * math.cos(y + u(t)), P[1] + r * math.sin(y + u(t)), a[2]]) if m == "pan" else (lambda t: [P[0] + r * math.cos(z + u(t)) / math.cos(z) * math.cos(y), P[1] + r * math.cos(z + u(t)) / math.cos(z) * math.sin(y), P[2] + r * math.sin(z + u(t)) / math.cos(z)])
    elif m == "zoom": f = k(1.7); far_ = around(seconds / 2, d0 * f, side, up); out["at"] = (lambda t: far_) if share > .6 else (lambda t: around(t, d0 * f, side, up)); out["mm"] = lambda t: lens * f ** (X(t) if way > 0 else 1 - X(t))
    elif m == "crash zoom": f, c = k(3.2), min(.36, seconds / 3); h0 = seconds * .3; out["at"] = lambda t: around(t, d0 * f, side, up); out["mm"] = lambda t: lens * (1 + (f - 1) * ease(max(0, min(1, (t - h0) / c)))); out["hand"] = .15 if hand is None else hand
    elif m == "dolly zoom": f = k(2.4); x = (lambda t: f ** (1 - X(t))) if way < 0 else (lambda t: f ** X(t)); D = distance(share, H, lens, ratio); out["at"] = lambda t: around(t, D * x(t), side, up); out["mm"] = lambda t: lens * x(t)      # way 1: back away while the lens grows, the world closes in; -1: towards it, the world falls away
    elif m == "rack focus":
        far = _f(to if to is not None else (lambda t: who.spot(t, -4 * H, H, mid * H))); g = lambda t: ease(max(0, min(1, (t - seconds * .38) / .55))); near = out["focus"]; _seen(out, near, far, who, lens, around, d0, up, side, seconds)
        out["focus"] = lambda t: [a + (b - a) * (g(t) if way > 0 else 1 - g(t)) for a, b in zip(near(t), far(t))]
    elif m == "dutch": s = k(14) * way; out["roll"] = lambda t: s * (.55 + .45 * X(t)); out["at"] = lambda t: around(t, d0 * 1.15 ** (1 - X(t)), side, up * .8)
    elif m == "over the shoulder":      # over who's shoulder at `to` (another Who or a point)
        o = to if isinstance(to, Who) else Who(to if to is not None else who.spot(0, 2.2 * H, 0, 0), who.turn(0) + 180, H); b = [n - c for c, n in zip(who.at(0), o.at(0))]; r = math.hypot(b[0], b[1]) or 1; u = (b[0] / r, b[1] / r); back = .42 * H * lens / 40; D = back + r
        off = way * max(.17 * H, min(1.1 * back, .38 * 36 / lens / (1 / back - 1 / D))); z = .93 * H; e = pace(feel or "ease"); near = min(D, max(D / 1.6 ** k(1.0), distance(.24, o.tall, lens, ratio))); G = lambda t: (lambda x, d: d + (near - d) * x)(e(max(0.0, min(1.0, t / seconds))) if much != 0 and math.dist(who.at(0), who.at(1)) < 25 else 0.0, back + math.dist(who.at(t)[:2], o.at(t)[:2]))      # so far to the side that the near head leaves the far face free; then past the shoulder and in, from the two of them to the one, as far as a close-up. much=0 stays, and so it does with somebody who walks: the way itself brings the two together
        eye = o.eyes or (lambda t: o.spot(t, 0, 0, .935 * o.tall)); w = lambda t: G(t) * 36 / lens; still = lambda t: (lambda E_: [sum(x[i] for x in E_) / 7 for i in range(3)])([eye(max(0, t + (i - 3) * .12)) for i in range(7)])
        out["at"] = lambda t: [o.at(t)[0] - u[0] * G(t) - u[1] * off, o.at(t)[1] - u[1] * G(t) + u[0] * off, who.at(t)[2] + z]; out["focus"] = eye; out["other"] = None
        out["to"] = lambda t: (lambda q: [q[0] + u[1] * .1 * way * w(t), q[1] - u[0] * .1 * way * w(t), q[2] - .1 * w(t) / ratio])(still(t))      # the far one opposite the shoulder, with room towards the one he looks at
    elif m == "point of view": g = _f(to) if to is not None else (lambda t: who.spot(t, 5 * H, 0, .8 * H)); out["at"] = (lambda t: (lambda e, q: [e[0] + 9 * math.cos(q), e[1] + 9 * math.sin(q), e[2]])(who.eyes(t), math.radians(who.turn(t)))) if who.eyes else (lambda t: who.spot(t, .1 * H, 0, .935 * H + math.sin(t * 2 * math.pi * 1.8) * .008 * H)); out["to"] = out["focus"] = g; out["hand"] = .8 if hand is None else hand
    elif m == "top": f, s = k(1.5), 12 * way; h = lambda t: distance(min(1.7 if H < 300 else 9, max(share, 1.3)), H, lens, ratio) * f ** (X(t) if way > 0 else 1 - X(t)); q = lambda t: math.radians(who.turn(t)); out["at"] = lambda t: [who.at(t)[0] - math.cos(q(t)) * 2, who.at(t)[1] - math.sin(q(t)) * 2, who.at(t)[2] + H + h(t)]; out["to"] = lambda t: who.spot(t, 0, 0, H * .5); out["roll"] = lambda t: s * (X(t) - .5)
    elif m == "reveal": w = k(1.1) * frame * way; q = math.radians(who.turn(0) + side); s = (-math.sin(q), math.cos(q)); E = pace(feel or "settle"); g = lambda t: w * (1 - E(max(0, min(1, t / seconds)))); out["at"] = lambda t: [a + b for a, b in zip(around(t, d0, side, up), (s[0] * g(t), s[1] * g(t), 0))]; out["to"] = lambda t: [a + b for a, b in zip(aim(t), (s[0] * g(t) * .82, s[1] * g(t) * .82, 0))]      # slides out from behind what stands in front: a pillar, a door, a shoulder
    elif m == "handheld": out["hand"] = (much or 1.6) if hand is None else hand; A = lag(lambda t: around(t, d0, side, up), seconds, 3.5); B = aim if tight else lag(aim, seconds, 6); out["at"], out["to"] = A, B
    elif m == "body mount": out["at"] = lambda t: who.spot(t, .52 * H * lens / 24, .06 * H, .93 * H); out["to"] = out["focus"] = lambda t: who.spot(t, 0, 0, .89 * H); out["hand"] = .1 if hand is None else hand      # hangs on the figure: it stands still in the picture and the world reels
    elif m == "drone": f = k(9) * H; out["at"] = lambda t: around(t, d0 + f * (X(t) if way > 0 else 1 - X(t)), side + 24 * X(t), up + f * .55 * steep * (X(t) if way > 0 else 1 - X(t)) ** 1.2); out["to"] = high(out["at"], (lambda t: X(t)) if way > 0 else (lambda t: 1 - X(t))); out["roll"] = lambda t: 2.5 * math.sin(X(t) * math.pi) * way
    elif m == "drone dive": h = k(14) * H; P = [around(0, h * .9, side + 35, h), around(0, h * .55, side + 20, h * .72), around(0, h * .3, side + 6, h * .2), around(seconds * .85, d0 * 1.5, side, up * .55), around(seconds, d0, side - 6, up)]; A, B, r = fly(P, seconds, look=H * 1.5, bank=22, speed=lambda x: x + (ease(x) - x) * .6); T = lambda t: ease(max(0, min(1, (t / seconds - .45) / .45))); out["at"] = A; out["to"] = lambda t: [a + (b - a) * T(t) for a, b in zip(B(t), aim(t))]; out["roll"] = lambda t: r(t) * (1 - T(t)); out["focus"] = lambda t: aim(t)
    else: raise ValueError(f"{move}: not a move I know. Known: " + ", ".join(f"{k} ({v})" for k, v in KOREAN.items() if v not in SIZES))
    if (isinstance(size, str) if person is None else person) and m in ("dolly in", "dolly out", "follow", "lead", "steadicam", "track", "crane", "arc", "drone"):      # nearer or farther, the air above the head stays the same share of the picture
        T0, A0 = out["to"], out["at"]; out["to"] = lambda t: (lambda q: [q[0], q[1], q[2] + (_middle(math.dist(A0(t), q) * 36 / ratio / lens / H) - _middle(share)) * H])(T0(t))
    return out
def _middle(share): """How high on a figure the middle of the picture lies, so that its head has a twelfth of the picture above it."""; return 1.012 - .41 * share if share < 1.15 else min(.95, .54 + (share - 1.15) * .07)
def two(a, b): """Both figures as one subject: the middle between them. side=90 is the profile of the pair, 40 looks over one of them at the other."""; return Who(lambda t: [(x + y) / 2 for x, y in zip(a.at(t), b.at(t))], a.turn, max(a.tall, b.tall))
def oner(*parts, soft=1.0):
    """One long take out of several moves, joined without a cut: oner((3, plan(…)), (2.5, plan(…)), …) -> (seconds, plan). Around each seam, `soft` seconds to both sides, one move melts into the next. Each part counts its own seconds from 0: for somebody who walks, plan(…, at_second(who, 3), …) in the part that begins at second 3."""
    T = [0.0]; [T.append(T[-1] + s) for s, _ in parts]; n = len(parts); soft = min(soft, min(s for s, _ in parts) / 2); val = lambda v, t: v(t) if callable(v) else v; parts = [(s, {**p, "mm": p.get("mm") or p.get("lens", 40)}) for s, p in parts]
    def mix(key, default=None):
        def g(t):
            i = max(0, min(n - 1, next((k for k in range(n) if t < T[k + 1]), n - 1))); one = lambda j: val(parts[j][1].get(key) if parts[j][1].get(key) is not None else default, t - T[j]); a = one(i)
            for j, w in ((i - 1, .5 - (t - T[i]) / (2 * soft)), (i + 1, .5 - (T[i + 1] - t) / (2 * soft))):
                if 0 <= j < n and w > 0: b, w = one(j), ease(w); a = [x + (y - x) * w for x, y in zip(a, b)] if isinstance(a, (list, tuple)) else a + (b - a) * w
            return a
        return g
    def polar(j, t): p = parts[j][1]; a, b = val(p["at"], t - T[j]), val(p["to"], t - T[j]); return [math.degrees(math.atan2(a[1] - b[1], a[0] - b[0])), math.hypot(a[0] - b[0], a[1] - b[1]), a[2] - b[2]]      # the camera seen from what it looks at: it goes round a figure and not through it
    to = mix("to")
    def at(t):
        i = max(0, min(n - 1, next((k for k in range(n) if t < T[k + 1]), n - 1))); a = polar(i, t)
        for j, w in ((i - 1, .5 - (t - T[i]) / (2 * soft)), (i + 1, .5 - (T[i + 1] - t) / (2 * soft))):
            if 0 <= j < n and w > 0: b, w = polar(j, t), ease(w); b[0] = a[0] + (b[0] - a[0] + 180) % 360 - 180; a = [x + (y - x) * w for x, y in zip(a, b)]
        q, b = math.radians(a[0]), to(t); return [b[0] + a[1] * math.cos(q), b[1] + a[1] * math.sin(q), b[2] + a[2]]
    return T[-1], {"at": at, **{k: mix(k, d) for k, d in (("to", None), ("focus", None), ("roll", 0), ("mm", 40), ("hand", .25))}}
def cine(film, move, who, seconds, size="medium", lens=40, side=25, height=None, feel=None, much=None, to=None, way=1, hand=None, lead=.1, f=2.8, name=None, into=0, out=0, ratio=None, watch=True, **over):
    """A shot by its name. who: Who(at, turn, tall), or a point. size: extreme close, close, medium close, medium, cowboy, full, wide, extreme wide. side: degrees from its front (90 its right profile, 180 behind). height: of the camera above its feet (low 40, high 260); to: the second thing of a pan, tilt, rack focus, shoulder or point of view; much, way: how far and which way; into, out: whip pans that join two shots. The move may be a plan() or what oner() gave. Returns (first, last second)."""
    ratio = ratio or getattr(film, "ratio", 16 / 9)      # film.ratio = 2.39 once, for a wide-screen film
    p = plan(move, who, seconds, size, lens, side, height, feel, much, ratio, to, way, hand, lead) if isinstance(move, str) else dict(move); p.update(over); n = name or f"컷 {len(film.starts) + 1} {move if isinstance(move, str) else 'oner'}"; mm = p.get("mm"); cam = film.w.camera(n, lens=mm(0) if mm else p.get("lens", lens), f=f); aim = whip(p["at"], p["to"], seconds, into, out) if into or out else p["to"]; t0 = film.t
    if watch: _clear(film, p, seconds, n)
    h = p["hand"]; span = film.take(cam, seconds, p["at"], aim, hand=h(seconds / 2) if callable(h) else h, focus=p["focus"], roll=p["roll"])
    if mm: _lens(film, cam, t0, film.t, mm)
    return span
def solid_walls(world):
    """Walls, tarpaulins and lattices that a pack made without collision are air to the camera's feelers: this lets them be felt (nothing is changed for the picture). Once per level; genre() does it."""
    if getattr(world, "_felt", False): return
    world._felt = True; n = 0
    for a in world.eas.get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            if c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION or not c.static_mesh or not c.get_editor_property("visible"): continue
            e = c.static_mesh.get_bounds().box_extent; q = c.get_world_scale(); m = c.get_material(0); b = m.get_base_material() if m else None
            if sorted((e.x * abs(q.x), e.y * abs(q.y), e.z * abs(q.z)))[1] < 40 or max(e.x, e.y, e.z) > 20000 or not b or b.get_editor_property("blend_mode") not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED): continue
            c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY); c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK); n += 1
    if n: print(f"{n} walls without collision can now be felt")
def _choked(a, q, p, t, hit):
    """More than half of the picture lies behind something in the first third of the way."""
    mm = p["mm"](t) if p.get("mm") else p["lens"]; L = math.sqrt(q.x ** 2 + q.y ** 2 + q.z ** 2) or 1; f = V(q.x / L, q.y / L, q.z / L); h = math.hypot(f.x, f.y) or 1; rt = V(-f.y / h, f.x / h, 0); n = 0
    for x in (-.36, -.18, .18, .36):
        for y in (-.14, .1): e = f + rt * (x * 36 / mm) + V(0, 0, 1) * (y * 36 / mm); n += bool(hit(a, a + e * min(L * .35, 400)))
    return n >= 5 or sum(bool(hit(a, a + V(*w))) for w in ((30, 0, 0), (-30, 0, 0), (0, 30, 0), (0, -30, 0), (0, 0, 25))) >= 3      # in a niche or inside a wall
def _hits(p, seconds, n=13, margin=45):
    """Where a wall stands between the camera and what it looks at, or the camera runs through something or stands against it: [(second, what)]."""
    w = sub(unreal.UnrealEditorSubsystem).get_editor_world(); bad = []; prev = None; H = p.get("tall") or 178; margin = max(margin, .45 * H if H > 250 else 0)      # a house does not stand in its own way
    def hit(x, y): r = unreal.SystemLibrary.line_trace_single(w, x, y, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True); a = r.to_tuple()[9] if r and r.to_tuple()[0] else None; return a if a and not isinstance(a, unreal.SkeletalMeshActor) and not (a.get_attach_parent_actor() and isinstance(a.get_attach_parent_actor(), unreal.SkeletalMeshActor)) else None
    for i in range(n):
        t = seconds * i / (n - 1); a, b = V(p["at"](t)), V(p["focus"](t)); q = b - a; L = max(1.0, q.length()); u = q * (1 / L); s = hit(a, a + u * max(0.0, L - margin)) or hit(b - u * min(margin, L * .5), a) or (p.get("legs") and hit(V(p["legs"](t)) - u * margin, a)); c = hit(prev, a) if prev and (a - prev).length() > 1 else None; prev = a
        if s or c: bad.append((round(t, 1), ("" if s else "through ") + (s or c).get_actor_label()))
        elif not s and i % 3 == 0 and _choked(a, q, p, t, hit): bad.append((round(t, 1), "something close to the lens"))
        elif p.get("other"):      # another figure between the camera and this one
            o = p["other"].at(t); x, y = q.x, q.y; r = x * x + y * y or 1; k = ((o[0] - a.x) * x + (o[1] - a.y) * y) / r; off = abs((o[0] - a.x) * y - (o[1] - a.y) * x) / math.sqrt(r)
            if p.get("whole") and .05 < k < .8 and off / max(1, k * math.sqrt(r)) < 18 / p["lens"]: bad.append((round(t, 1), "the other figure, cut off"))
            elif k < 1 and off < 34 * max(.4, k) + 8 and math.hypot(o[0] - a.x, o[1] - a.y) < math.sqrt(r) and k > -.1: bad.append((round(t, 1), "the other figure"))
    return bad
def _clear(film, p, seconds, name):
    """Says what is in the way: nothing is changed."""
    bad = _hits(p, seconds)
    if bad: print(f"{name}: in the way: " + ", ".join(f"{t}s {n}" for t, n in bad))
def headroom(at, tall=178):
    """Cm of free air above a figure: an open sky counts as 3000."""
    a = V(at[0], at[1], at[2] + tall + 5); r = unreal.SystemLibrary.line_trace_single(sub(unreal.UnrealEditorSubsystem).get_editor_world(), a, a + V(0, 0, 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True); r = r.to_tuple() if r else None; return (r[4] - a).length() if r and r[0] else 3000.0
def _open(p, t):
    """How far one sees past the figure at second t: into the open, or onto a wall."""
    a, b = V(p["at"](t)), V(p["to"](t)); u = b - a; u = u * (1 / max(1.0, u.length())); c = b + u * 60; r = unreal.SystemLibrary.line_trace_single(sub(unreal.UnrealEditorSubsystem).get_editor_world(), c, c + u * 9000, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True); r = r.to_tuple() if r else None; return (r[4] - c).length() if r and r[0] else 9000.0
def way_clear(make, seconds, side, lens):
    """What a director of photography does in a cramped place: the shot as wanted if nothing stands in the way, else from the other side, from further round, on a shorter lens, a little closer. make(side, lens, size factor) -> plan. Returns (plan, side, lens, factor, what is still in the way)."""
    best = None; a = abs(side); back = a > 120
    for cost, sd, k, z in sorted(((abs(k - 1) * 3 + abs(z - 1) * 5 + abs(d) / 40 + (.35 if sg < 0 else 0), sg * (side + d), k, z) for sg in (1, -1) for d in (0, 15, -15, 30, -30, 50, -50) for k, z in ((1, 1), (.75, 1), (.6, 1), (.75, .85))), key=lambda x: x[0]):
        if (abs(sd) > 120) != back or lens * k < 16: continue      # from the front stays from the front
        p = make(sd, lens * k, z); bad = _hits(p, seconds); score = len(bad) * 10 + cost
        if best is None or score < best[0]: best = (score, p, sd, lens * k, z, bad)
        if not bad: break
    return best[1:]
