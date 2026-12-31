"""How each genre is filmed: a run of shots for one figure (and what it faces), ready to lay with one call, to cut down, to mix. genre(film, "horror", who, to=foe). Look() gives the picture its colours and contrast."""
from .base import *
from .cine import KOREAN, SIZES, Who, _middle, _open, cine, headroom, plan, solid_walls, two, way_clear
S = lambda move, size, sec, **k: (move, size, sec, k)
# onto: where a tilt or pan leads, (ahead, right, up) in heights of the figure. side: degrees from the front; h: height of the camera as a share of the figure; much, way, lead, feel, hand, into, out as in cine(). what="to": the shot is of the other one.
# the five shots that won before judges, each with something one only learns at its end. A run may say anything of them otherwise: down(5, 6, lens=24)
def _say(q, k): return (q[0], k.pop("size", q[1]), q[2], {**q[3], **k})
def down(sec, crowd=0, **k): """From high up past something close, down behind the figure: it stands before somebody (crowd: how many wait there)."""; return _say(S("crane", "full", sec, lens=30, side=155, much=3.4, way=-1, lead=.16, hand=0, act=("stop", .75), crowd=crowd), k)
def round_(sec, mood, crowd=0, **k): """From the face round to behind it: one sees what it looks at."""; return _say(S("arc", "cowboy", sec, lens=30, h=.75, side=92, much=125, hand=0, act=("stop", .2), look=(.25, -8, 3), mood=mood, crowd=crowd, ends="back"), k)
def past(sec, mood, **k): """From behind somebody's shoulder past him to the face, while it changes: place, two people, one face in one move."""; return _say(S("dolly in", "extreme close", sec, lens=48, side=30, much=5.2, over=True, hand=.1, act="stand", look=(.35, 18, 2), mood=mood, feel="wait"), k)
def opens(sec, mood, **k): """Low round a walking figure that halts and looks up: the wall behind it becomes sky and town."""; return _say(S("arc", "medium", sec, lens=26, h=.45, side=70, much=95, hand=.05, act=("stop", .25), look=(.4, -6, 14), mood=mood, ends="face"), k)
def leaves(sec, crowd=0, **k): """From close behind the figure up and back over something near: how small it is, and who else is there."""; return _say(S("crane", "cowboy", sec, lens=28, side=174, much=2.8, hand=0, act=("go", .1), crowd=crowd), k)
STAGED = ("start", "act", "look", "mood", "run", "foe", "crowd", "over", "through", "ev", "ends")      # what the actors do and where they stand: read by acting.py
GENRES = {
    "action": [down(3.0, 5, run=True, act=("stop", .7), hand=.2), past(2.8, ("calm", "anger", .4), feel="cut", hand=.5), round_(3.4, ("calm", "resolve", .3), 5, hand=.4), S("crane", "medium", 2.4, lens=24, side=168, much=3.4, hand=.4, run=True), down(2.8, 7, lens=24, much=4.2, run=True, act=("stop", .75), hand=.2)],
    "chase": [S("follow", "full", 1.8, lens=21, side=12, h=.25, hand=2.0, run=True), down(2.6, 0, run=True, act="walk", hand=.4), past(2.2, ("calm", "fear", .4), feel="cut", hand=.8), S("crane", "medium", 2.2, lens=24, side=168, much=3.4, hand=.6, run=True), round_(3.0, ("fear", "resolve", .4), 5, act=("stop", .3), run=True, hand=.6)],
    "horror": [down(5.0, 0, lens=28), past(6.0, ("worry", "fear", .45), hand=.06), round_(6.0, ("worry", "fear", .35)), past(5.5, ("calm", "fear", .5), side=-30), down(5.0, 4, lens=34)],
    "thriller": [down(4.6, 1, lens=34), past(6.0, ("worry", "fear", .45)), round_(5.5, ("worry", "fear", .35), 2), past(5.0, ("worry", "resolve", .5), side=-30), down(4.4, 4, lens=28)],
    "drama": [down(5.0, 0, lens=35, much=2.8, foe=(200, 40)), past(6.0, ("worry", "sorrow", .45), foe=(140, 25)), round_(5.5, ("worry", "sorrow", .4), foe=(260, 40)), down(4.8, 0, lens=48, much=2.4, foe=(170, -40)), round_(5.0, ("calm", "sorrow", .4), side=-92, lens=40, foe=(230, -40))],
    "romance": [down(5.0, 0, lens=36, much=2.8, foe=(190, 40)), past(5.5, ("tender", "happy", .45), foe=(140, 25)), round_(5.5, ("calm", "tender", .4), foe=(260, 40)), past(5.0, ("calm", "tender", .4), foe=(140, 25), way=-1, what="to"), S("arc", "medium", 5.0, lens=60, side=85, much=60, both=True, lead=0, foe=(110, 15), act="stand", mood=("tender", "happy", .4), hand=.05)],
    "martial": [down(4.6, 5, lens=32), past(5.0, ("calm", "anger", .45)), round_(5.5, ("calm", "resolve", .3), 5), round_(4.8, ("calm", "anger", .35), 1, side=-92, lens=38), down(4.4, 1, lens=36, much=2.8)],
    "epic": [down(5.0, 6), past(5.5, ("worry", "resolve", .45)), round_(5.5, ("calm", "resolve", .3), 6), round_(5.0, ("worry", "resolve", .35), 3, side=-92, lens=36), down(4.6, 8, lens=26, much=4.2)],
    "scifi": [down(5.0, 1, lens=26), round_(5.0, ("calm", "surprise", .35), 1, side=-92, lens=36), past(6.0, ("worry", "resolve", .45), hand=0), round_(6.0, ("calm", "surprise", .3), 3), down(5.0, 5, lens=24, much=4.2)],
    "war": [down(3.6, 0, run=True, act="walk", hand=.6), past(3.4, ("fear", "resolve", .45), hand=1.0), round_(4.0, ("worry", "resolve", .35), 6, hand=.9), S("crane", "medium", 3.0, lens=28, side=160, much=3.4, hand=.4), down(3.4, 7, run=True, act=("stop", .7), hand=.5)],
    "western": [down(5.0, 3, lens=35), past(5.5, ("calm", "resolve", .4)), round_(5.5, ("calm", "resolve", .3), 3), past(4.4, ("calm", "resolve", .5), way=-1), down(5.0, 1, lens=40, much=2.8)],
    "music": [S("arc", "full", 1.5, lens=20, side=0, h=.2, much=60, hand=.4, out=60), S("dutch", "medium", 1.0, lens=24, side=20, h=.3, much=20, into=60), S("crash zoom", "close", 1.0, lens=35, side=0, much=3, lead=0), S("top", "full", 1.5, lens=24, much=1.2), S("dolly out", "full", 1.5, lens=18, side=0, h=.25, much=2.4, lead=0), S("truck", "medium close", 1.5, lens=65, side=35, much=.45), S("boom", "cowboy", 1.5, lens=24, side=-20, much=.6)],
    "sport": [S("track", "full", 1.6, lens=24, side=60, h=.12, hand=1.0), S("static", "medium", 1.4, lens=180, side=8, hand=.5), S("body mount", "medium close", 1.3, lens=20, hand=.6), S("track", "medium close", 1.2, lens=60, side=95, at_=.14, h=.1, hand=.5), S("arc", "cowboy", 2.4, lens=35, side=30, h=.35, much=50), S("drone", "full", 2.2, lens=28, side=135, much=4)],
    "nature": [S("drone", "wide", 4.0, lens=28, side=150, much=6, way=-1), S("static", "full", 3.4, lens=180, side=70, h=.8, hand=.15), S("track", "medium", 3.2, lens=135, side=85, h=.8, hand=.25), S("zoom", "close", 3.0, lens=135, side=30, much=2.18, hand=.12), S("rack focus", "medium close", 3.0, lens=150, side=45, way=-1, hand=.12), S("crane", "full", 3.8, lens=35, side=160, much=4)],
    "travel": [down(4.6, 0, lens=26, much=4.2), opens(4.6, ("calm", "surprise", .45)), S("follow", "full", 3.4, lens=24, side=16, h=.7, much=1.8, hand=.3), round_(5.0, ("calm", "happy", .4)), S("crane", "medium", 4.0, lens=28, side=168, much=5)],
    # buildings: who is the house, Who(middle of the front at the ground, where the front looks, its height); a room: Who(the piece everything turns round, where one looks at it from, 260)
    "exterior": [S("dolly in", (2.1, .55), 4.4, lens=28, side=32, h=.16, much=1.7, hand=0, lead=.05, level=True), S("truck", (1.6, .5), 4.2, lens=35, side=48, h=.2, much=.4, way=-1, hand=0, level=True), S("crane", (1.8, .5), 4.4, lens=30, side=-36, h=.25, much=1.9, way=-1, hand=0, lead=0), S("dolly in", (1.6, .5), 4.0, lens=40, side=14, h=.2, much=1.8, hand=0, lead=0), S("crane", (1.4, .5), 4.8, lens=28, side=28, h=.3, much=2.2, hand=0, lead=0)],
    "interior": [S("dolly in", (1.15, .5), 4.4, lens=22, side=0, h=.42, much=1.8, hand=0, lead=0, level=True), S("dolly in", (.85, .45), 4.2, lens=28, side=34, h=.4, much=1.8, hand=0, lead=.06, level=True), S("dolly out", (.42, .32), 4.4, lens=32, side=-38, h=.4, much=2.2, hand=0, lead=0), S("arc", (.9, .46), 4.4, lens=26, side=14, h=.42, much=34, hand=0, lead=0, level=True)],
    "aerial": [S("arc", (2.3, .5), 5.0, lens=32, side=20, h=1.6, much=80, hand=0, lead=0), S("drone", (2.3, .5), 5.0, lens=28, side=24, h=.9, much=4, way=-1, hand=0, lead=0), S("crane", (1.5, .5), 4.8, lens=28, side=-28, h=.3, much=2.6, hand=0, lead=0), S("drone", (1.7, .5), 5.0, lens=24, side=-34, h=.5, much=3.5, hand=0, lead=0)],
    "estate": [S("drone", (1.8, .5), 3.6, lens=28, side=25, h=1.0, much=5, way=-1, hand=0, lead=0), S("dolly in", (1.7, .52), 3.4, lens=28, side=30, h=.18, much=1.8, hand=0, level=True), S("arc", (1.7, .5), 3.6, lens=35, side=-20, h=.8, much=52, hand=0, lead=0), S("boom", (1.2, .5), 3.4, lens=30, side=15, h=.45, much=.8, hand=0, lead=0), S("crane", (1.4, .5), 4.0, lens=28, side=-20, h=.3, much=2.6, hand=0, lead=0)],
    "hotel": [S("dolly in", (1.1, .48), 4.0, lens=24, side=0, h=.42, much=1.7, hand=0, lead=0, level=True), S("arc", (.4, .32), 3.8, lens=50, side=20, h=.4, much=42, hand=0), S("dolly out", (.36, .32), 4.0, lens=32, side=-25, h=.4, much=2.6, hand=0, lead=0), S("truck", (.9, .46), 4.0, lens=24, side=30, h=.45, much=.5, hand=0, lead=0, level=True), S("rack focus", (.28, .3), 3.0, lens=85, side=-25, h=.38, hand=0)],
    "product": [S("crane", (1.3, .5), 3.4, lens=60, side=22, h=.35, much=2.2, way=-1, hand=0, lead=0), S("arc", (1.2, .5), 3.4, lens=85, side=-34, h=.35, much=68, hand=0, lead=0), S("arc", (1.1, .52), 3.4, lens=100, side=34, h=.3, much=68, way=-1, hand=0, lead=.1)],
    "food": [S("crane", (1.4, .5), 3.0, lens=60, side=18, h=1.0, much=2.4, way=-1, hand=0, lead=0), S("arc", (1.3, .5), 3.0, lens=85, side=0, h=1.3, much=70, hand=0, lead=0), S("top", (1.6, .5), 2.6, lens=60, much=1.7, way=-1, hand=0)],
    "drink": [S("crane", (1.25, .5), 2.8, lens=60, side=18, h=.35, much=2.4, way=-1, hand=0, lead=0), S("crash zoom", (.9, .52), 1.4, lens=60, side=8, h=.55, much=2.2, hand=0, lead=0), S("arc", (1.2, .5), 2.8, lens=85, side=-32, h=.4, much=64, hand=0, lead=0), S("arc", (1.1, .52), 3.0, lens=100, side=32, h=.3, much=64, way=-1, hand=0, lead=.14)],
    "beauty": [S("arc", "medium close", 3.6, lens=85, side=18, much=44, h=.88, hand=.04, lead=.04), S("dolly in", "close", 3.6, lens=85, side=8, much=2.2, hand=.04, lead=0), S("truck", "extreme close", 3.0, lens=85, side=34, much=.5, hand=.03), S("crane", "medium", 3.4, lens=65, side=-24, much=1.8, way=-1, hand=.03), S("dolly in", "extreme close", 3.2, lens=100, side=28, much=1.9, lead=.05, hand=.03)],
    "tech": [S("arc", (1.3, .5), 3.0, lens=85, side=-36, h=.4, much=72, hand=0, lead=0), S("crane", (1.3, .5), 2.8, lens=60, side=-24, h=.4, much=2.4, way=-1, hand=0, lead=0), S("arc", (1.1, .52), 3.2, lens=100, side=34, h=.35, much=68, way=-1, hand=0, lead=.12)],
    # a car on the road: Who(its way, its heading, 140)
    "car": [S("lead", (2.6, .45), 2.6, lens=40, side=34, h=.35, much=2.2, hand=.3), S("arc", (2.4, .5), 3.0, lens=36, side=75, h=.3, much=110, way=-1, hand=.25), S("lead", (1.9, .45), 2.4, lens=65, side=-26, h=.3, much=2.2, hand=.25), S("crane", (2.0, .5), 3.0, lens=45, side=-38, h=.3, much=2.2, way=-1, hand=.15, lead=0), S("drone", (2.4, .5), 3.2, lens=30, side=150, h=.8, much=4.5, hand=.1)],
    "corporate": [down(4.4, 3, lens=30, much=2.8), past(4.6, ("calm", "happy", .45)), round_(5.0, ("calm", "happy", .35), 4), past(4.6, ("calm", "happy", .45), side=-30), down(4.4, 5, lens=26)],
    "brand": [down(4.8, 0, lens=32), past(5.0, ("calm", "happy", .5), over=False), opens(5.0, ("calm", "joy", .45)), S("crane", "medium", 3.8, lens=32, side=165, much=3.6, hand=0), round_(5.0, ("calm", "happy", .4))],
    "fashion": [opens(3.8, "resolve", much=110), down(3.4, 0, lens=40, much=2.8), past(3.6, ("calm", "resolve", .4), over=False), round_(3.8, "resolve"), opens(3.4, "calm", side=-70)],
    "interview": [S("dolly in", "medium close", 5.0, lens=65, side=28, h=.9, much=1.5, lead=.14, hand=.04), S("truck", "close", 4.0, lens=85, side=52, much=.3, lead=.16, hand=.05), S("over the shoulder", "medium", 4.0, lens=50, much=.6, hand=.05), S("arc", "medium", 4.0, lens=50, side=30, much=30, hand=.03)],
    "comedy": [S("static", "wide", 3.0, lens=28, side=90, h=.6, lead=0, hand=0), S("pan", "medium", 1.6, lens=40, side=35, much=70, feel="settle", lead=0, hand=0), S("crash zoom", "close", 1.6, lens=40, side=10, much=2.6, lead=0, hand=.08), S("dolly out", "medium", 2.8, lens=35, side=62, h=.7, much=2.2, lead=0, hand=0), S("over the shoulder", "medium", 2.6, lens=40, way=-1, what="to", hand=0)],
    "found": [S("point of view", "medium", 2.4, lens=22, hand=3.0), round_(4.0, ("calm", "fear", .35), 0, lens=22, hand=2.6), past(3.0, ("worry", "fear", .4), lens=24, hand=2.8), S("crash zoom", "medium", 1.8, lens=24, side=30, much=3.4, hand=2.0), S("dutch", "full", 3.0, lens=22, side=40, h=.06, much=22, feel="settle", hand=0)],
    "noir": [down(4.6, 1, lens=32), past(5.5, ("calm", "resolve", .45), hand=0), round_(5.5, ("calm", "worry", .35), 1), S("dutch", "medium", 2.8, lens=32, side=55, h=.5, much=9, hand=0), down(4.4, 3, lens=28)],
    "anime": [S("static", "extreme wide", 2.4, lens=20, side=35, h=.2, lead=.24, hand=0), S("dolly in", "close", 1.0, lens=30, side=8, much=2.4, feel="settle", hand=0), S("pan", "full", 1.6, lens=35, side=70, much=80, feel="settle", hand=0), S("dutch", "cowboy", 1.4, lens=18, side=-30, h=.08, much=18, hand=0), S("zoom", "extreme close", 1.6, lens=60, side=10, much=1.79, hand=0), S("arc", "medium", 1.8, lens=28, side=20, much=80, hand=0)],
    "game": [down(4.6, 6, lens=28), past(4.4, ("calm", "resolve", .45), hand=.2), round_(5.0, ("calm", "resolve", .3), 6), round_(4.4, "resolve", 2, side=-92, lens=36), down(4.4, 9, lens=24, much=4.6)]}
NAMES = {"액션": "action", "추격": "chase", "공포": "horror", "호러": "horror", "스릴러": "thriller", "드라마": "drama", "로맨스": "romance", "멜로": "romance", "무협": "martial", "사극": "martial", "판타지": "epic", "대작": "epic", "에픽": "epic", "sf": "scifi", "전쟁": "war", "서부극": "western", "뮤직비디오": "music", "댄스": "music", "스포츠": "sport",
    "자연": "nature", "다큐": "nature", "다큐멘터리": "nature", "여행": "travel", "건축": "interior", "인테리어": "interior", "실내": "interior", "건축 외관": "exterior", "외관": "exterior", "항공": "aerial", "분양": "estate", "부동산": "estate", "호텔": "hotel", "리조트": "hotel", "광고": "brand", "브랜드": "brand", "감성 광고": "brand", "음료": "drink", "뷰티": "beauty", "화장품": "beauty", "가전": "tech", "it": "tech", "테크": "tech", "자동차": "car", "기업": "corporate", "기업 홍보": "corporate", "상품": "product", "게임": "game", "감성": "brand", "홍보": "corporate", "제품": "product", "음식": "food", "패션": "fashion", "인터뷰": "interview", "코미디": "comedy", "파운드 푸티지": "found", "느와르": "noir", "누아르": "noir", "애니": "anime", "게임 예고편": "game"}
def shots(name):
    """The run of a genre as a list to change: [(move, size, seconds, {…}), …]."""
    n = name.strip().lower(); n = NAMES.get(n, n)
    if n not in GENRES: raise ValueError(f"{name}: no such genre. Known: " + ", ".join(sorted(set(NAMES) | set(GENRES))))
    return [(m, s, t, dict(k)) for m, s, t, k in GENRES[n]]
def seconds(L, stretch=1.0, beat=None): """How long each shot of a run lasts."""; return [max(1, round(s[2] * stretch / beat)) * beat if beat else s[2] * stretch for s in L]
def march(L, speed, room, fps=24, stretch=1.0, beat=None):
    """The walk for a run of shots in a place where one can only go `room` cm: every shot is its own take, and when the way ends the next one starts at its beginning again. Returns (d, takes): d(second of the film) -> cm gone; takes: [(first second, last second, cm at its start), …] for person.go(film, keys, points, t0, t1, speed, start=cm). A shot that says start=cm begins there."""
    T, t, d = [], 0.0, 0.0
    for s, shot in zip(seconds(L, stretch, beat), L):
        s = max(1, round(s * fps)) / fps; d = shot[3].get("start", d if d + speed * s <= room else 0.0); T.append((t, t + s, d)); t += s; d += speed * s
    return (lambda t: (lambda q: q[2] + speed * (t - q[0]))(next((q for q in T if t < q[1] - 1e-6), T[-1]))), T
def at_second(who, t0, sec=None):
    """The same figure for a shot that begins at second t0 of the film. sec: how long the shot is; a camera looks a little ahead, and past the end the figure then goes straight on instead of being in its next take already."""
    if sec is None: return Who(lambda t: who.at(t + t0), lambda t: who.turn(t + t0), who.tall, (lambda t: who.eyes(t + t0)) if who.eyes else None)
    e = sec - 1 / 24; step = lambda t: [(x - y) * (t - e) / .2 for x, y in zip(who.at(e + t0), who.at(e - .2 + t0))] if t > e else (0, 0, 0)
    go = lambda g: (lambda t: [a + b for a, b in zip(g(max(0.0, min(e, t)) + t0), step(t))])
    return Who(go(who.at), lambda t: who.turn(max(0.0, min(e, t)) + t0), who.tall, go(who.eyes) if who.eyes else None)
q_ = lambda size: SIZES[KOREAN.get(size, size)][0] if isinstance(size, str) else size[0]
def genre(film, name, who, to=None, pick=None, stretch=1.0, beat=None, f=None, fit=True, plans=False, **over):
    """Lays the shots of a genre one after the other. who, to: Who(at, turn, tall) with at(second of the FILM); to: the one it faces, or a point. pick: [0, 3, 1] only these, in this order; stretch: longer or shorter; beat: seconds of a beat, shots then last whole beats; name may be a list from shots(); fit: a shot whose view is blocked looks for another side, a shorter lens or a closer size by itself and says so (not one that says start=, as those of survey() do); plans: only the plans, nothing is laid. Returns [(first, last second), …]."""
    fit and solid_walls(film.w); L = shots(name) if isinstance(name, str) else list(name); L = [L[i] for i in pick] if pick else L; out = []; tag = name if isinstance(name, str) else "컷"
    for i, (move, size, sec, k) in enumerate(L):
        shot_ev, free = k.get("ev", 0), fit and "start" not in k; k = {n: v for n, v in {**k, **over}.items() if n not in STAGED}; sec = seconds([(0, 0, sec)], stretch, beat)[0]; t0 = film.t; a, b = at_second(who, t0, sec), at_second(to, t0, sec) if isinstance(to, Who) else to
        if k.pop("what", None) == "to" and isinstance(b, Who): a, b = b, a
        low, level = k.pop("at_", None), k.pop("level", False); h = k.pop("h", None); k["height"] = k.get("height") if h is None else h * a.tall; T = k.pop("to", b); T = T if not isinstance(T, Who) or KOREAN.get(move, move) in ("over the shoulder",) else (lambda t, q=T: q.spot(t, 0, 0, .85 * q.tall))
        away = k.pop("onto", None)
        if KOREAN.get(move, move) == "pan" and not away and isinstance(b, Who):      # from the one onto the other, when they stand well apart in the camera's eye
            p0, p1 = a.at(sec / 2), b.at(sec / 2); away = "foe" if math.dist(p0[:2], p1[:2]) > .8 * a.tall else None
        if away == "foe": T = lambda t, q=b: q.spot(t, 0, 0, .8 * q.tall)
        elif KOREAN.get(move, move) in ("pan", "tilt"): T = None if not away else (lambda t, w=away: a.spot(t, *(v * a.tall for v in w)))      # from nothing onto the figure, or up from it onto something greater
        pair = k.pop("both", False) and isinstance(b, Who)
        if pair: two_ = (a, b); a = two(a, b); T = None
        roof = headroom(a.at(sec / 2), a.tall) + a.tall if free and a.tall < 300 else 3000.0      # inside, the camera stays under the ceiling
        kw = {n: k.pop(n) for n in ("into", "out") if n in k}; lens = k.pop("lens", 40); ratio = getattr(film, "ratio", 16 / 9); away_ = k.pop("side", 25)
        def make(side, mm, z):
            q = SIZES[KOREAN.get(size, size)] if isinstance(size, str) else size
            if pair: gap = math.dist(two_[0].at(sec / 2), two_[1].at(sec / 2)) * abs(math.sin(math.radians(side))) + 70; q = (max(q[0], gap * 1.5 / a.tall / ratio), q[1]); q = (q[0], _middle(q[0]))      # wide enough for the pair
            p = plan(move, a, sec, (q[0] * z, q[1]), mm, side, to=T, ratio=ratio, person=isinstance(size, str) and low is None, **k)
            if isinstance(b, Who) and not pair and KOREAN.get(move, move) not in ("over the shoulder", "point of view", "rack focus") and away != "foe": p["other"] = b; p["whole"] = q[0] > 1
            if roof < 2500: hi = p["at"]; p["at"] = lambda t: (lambda c: [c[0], c[1], min(c[2], a.at(t)[2] + roof - 28)])(hi(t))
            if low is not None: e = low * a.tall - (p["focus"](0)[2] - a.at(0)[2]); mv = lambda g: (lambda t: [*g(t)[:2], g(t)[2] + e]); p["to"], p["focus"] = mv(p["to"]), mv(p["focus"])      # a part of the figure: its boots, its hands
            if level: A, B = p["at"], p["to"]; p["to"] = lambda t: [*B(t)[:2], A(t)[2]]      # upright walls stay upright
            return p
        p, was = make(away_, lens, 1.0), lens
        if free and KOREAN.get(move, move) in ("arc", "truck") and _open(p, sec) * 1.3 < _open(p, 0): k["way"] = -k.get("way", 1); p = make(away_, lens, 1.0)      # a move ends on the open side, not on the wall
        if free:
            p, sd, lens, z, bad = way_clear(make, sec, away_, lens)
            if bad and "much" in k and KOREAN.get(move, move) in ("crane", "drone", "dolly out", "boom", "reveal", "truck"):      # a shorter way before the wall
                for q in (.75, .55):
                    x = {**k}; k["much"] = 1 + (k["much"] - 1) * q if k["much"] > 1 else k["much"] * q; e = way_clear(make, sec, away_, was)
                    if len(e[4]) < len(bad): p, sd, lens, z, bad = e; print(f"{tag} {len(film.starts) + 1} {move}: less far, {k['much']:.1f}")
                    else: k.update(x)
                    if not bad: break
            if len(bad) > 4 and KOREAN.get(move, move) in ("top", "drone", "drone dive", "crane") and a.tall < 300: print(f"{tag} {len(film.starts) + 1} {move}: a roof is in the way: from high up instead"); move = "boom"; k = {"height": min(2.6 * a.tall, a.tall + .8 * headroom(a.at(sec / 2), a.tall)), "much": .4, "way": -1, "hand": .1}; p, sd, lens, z, bad = way_clear(make, sec, 35, max(28, was))
            if bad and k.get("height") is not None and q_(size) > 1:      # over what stands in the way
                for up in (.7, 1.6, 3, 5):
                    if roof < 2500 and k["height"] + up * a.tall > roof: break
                    far_ = KOREAN.get(move, move) in ("drone", "crane"); h0 = k["height"]; k.update({"steep": 1 + up * .6} if far_ else {"height": h0 + up * a.tall}); r = way_clear(make, sec, away_, was)
                    if len(r[4]) < len(bad): p, sd, lens, z, bad = r; print(f"{tag} {len(film.starts) + 1} {move}: higher up")
                    else: k.update(height=h0, steep=1)
                    if not bad: break
            if bad or sd != away_ or lens != was or z != 1: print(f"{tag} {len(film.starts) + 1} {move}: " + (f"side {away_} -> {sd:.0f}, {was} -> {lens:.0f} mm" + (f", size x{z}" if z != 1 else "")) + (f"; still in the way: {bad[:3]}" if bad else ""))
        if plans: out.append(p); continue
        n = f"{tag} {len(film.starts) + 1} {move}"
        out.append(cine(film, p, a, sec, lens=lens, f=f or max({"extreme close": 10, "close": 4, "medium close": 2.8}.get(KOREAN.get(size, size) if isinstance(size, str) else "", 0), 2.0 if lens >= 65 else 2.8 if lens >= 35 else 4), name=n, watch=False, **kw))
        if shot_ev: c = film.w.cams[n].get_cine_camera_component(); v = c.post_process_settings; v.set_editor_property("override_auto_exposure_bias", True); v.set_editor_property("auto_exposure_bias", shot_ev - getattr(film.w, "ev", 0)); c.set_editor_property("post_process_settings", v)
    return out
LOOKS = {      # contrast, saturation, tint of the shadows, tint of the lights, grain, vignette, picture
    "action": (1.12, .95, (.95, 1.0, 1.05), (1.04, 1.0, .95), .1, .35), "horror": (1.12, .62, (.94, 1.01, 1.03), (.98, 1.01, .98), .25, .6), "thriller": (1.1, .74, (.93, 1.01, 1.04), (1.02, 1.0, .95), .15, .45), "drama": (1.02, .88, (.99, 1.0, 1.02), (1.03, 1.0, .97), .12, .25), "romance": (.97, 1.0, (1.03, 1.0, 1.0), (1.05, 1.0, .93), .08, .22),
    "martial": (1.08, .85, (.97, 1.01, 1.0), (1.03, 1.0, .94), .12, .35), "epic": (1.08, .95, (.96, 1.0, 1.04), (1.05, 1.0, .93), .08, .3), "scifi": (1.08, .8, (.93, 1.0, 1.07), (.98, 1.0, 1.04), .05, .35), "war": (1.12, .55, (.99, 1.0, .98), (1.02, 1.01, .96), .3, .35), "western": (1.1, .92, (1.03, 1.0, .95), (1.05, 1.01, .92), .2, .35), "music": (1.14, 1.15, (.96, .98, 1.08), (1.04, .98, 1.02), .05, .3),
    "nature": (1.02, 1.05, (1.0, 1.01, 1.0), (1.01, 1.01, .98), 0, .12), "interior": (.99, .96, (1.0, 1.0, 1.0), (1.02, 1.0, .98), 0, .08), "comedy": (.97, 1.06, (1.02, 1.0, .99), (1.02, 1.01, .98), 0, .08), "found": (1.06, .72, (.98, 1.03, .98), (1.0, 1.02, .95), .5, .4), "noir": (1.28, .0, (1, 1, 1), (1, 1, 1), .3, .55), "anime": (1.04, 1.18, (.99, .99, 1.04), (1.02, 1.0, 1.0), 0, .1)}
LOOKS.update(chase=LOOKS["action"], sport=LOOKS["action"], travel=LOOKS["nature"], product=LOOKS["interior"], exterior=(1.02, .98, (.98, 1.0, 1.02), (1.03, 1.0, .97), 0, .1), aerial=LOOKS["nature"], estate=(1.0, 1.04, (1.0, 1.0, 1.0), (1.03, 1.0, .98), 0, .06), hotel=(.98, .98, (1.02, 1.0, .98), (1.04, 1.0, .95), 0, .12), drink=(1.06, 1.12, (.98, 1.0, 1.03), (1.02, 1.0, 1.0), 0, .15), beauty=(.95, .98, (1.02, 1.0, 1.0), (1.02, 1.0, .99), 0, .08), tech=(1.08, .86, (.96, 1.0, 1.05), (1.0, 1.0, 1.02), 0, .2), car=(1.08, .9, (.95, 1.0, 1.05), (1.03, 1.0, .96), .05, .3), corporate=(1.0, .94, (.99, 1.0, 1.02), (1.02, 1.0, .98), 0, .1), brand=(1.0, .86, (1.0, 1.0, 1.02), (1.04, 1.0, .95), .12, .25), food=LOOKS["romance"], fashion=LOOKS["drama"], interview=LOOKS["drama"], game=LOOKS["epic"])
def grade(world, name):
    """The colours of a genre: contrast, saturation, cool or warm shadows and lights, grain. After look_good(); light and exposure stay as they are."""
    n = NAMES.get(name.strip().lower(), name.strip().lower()); c, s, a, b, g, v = LOOKS[n]; q = lambda x: unreal.Vector4(*x, 1); world.post(color_contrast=q((c,) * 3), color_saturation=q((s,) * 3), color_gain_shadows=q(a), color_gain_highlights=q(b), film_grain_intensity=g, vignette_intensity=v)
