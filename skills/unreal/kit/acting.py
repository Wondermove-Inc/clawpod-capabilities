"""Something happens in every shot: the figure comes to a halt, sets off, turns its head. Act() lays a run of shots for a walking person without a sliding foot, survey() then looks for the best place for the camera of each of them: light on the face at the end, a clean head, a foreground that passes, a place that opens."""
import time
from .base import *
from .cine import KOREAN, SIZES, Who, _hits, eyes_of, solid_walls
from .drive import ease
from .people import FACES, gaze, turned
_way = {}
def travel(anim, face=90, fps=60):
    """How far the feet carry a body in a motion made on the spot: a list of cm, 60 a second. The foot that stands is the lower one; what it slides back, the body goes forward. Holds for walks, runs, halts and first steps alike."""
    a = unreal.load_asset(anim) if isinstance(anim, str) else anim; k = a.get_path_name()
    if k in _way: return _way[k]
    X, W, o = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseEvaluationOptions(); n = max(2, round(a.get_play_length() * fps)); c, s = math.cos(math.radians(face)), math.sin(math.radians(face)); P = []
    for i in range(n + 1): p = X.get_anim_pose_at_time(a, min(a.get_play_length(), i / fps), o); P.append([(v.x * c + v.y * s, v.z) for v in (X.get_bone_pose(p, b, W).translation for b in ("foot_l", "foot_r"))])
    v = [max(0.0, min(((p[j][1] + q[j][1], p[j][0] - q[j][0]) for j in (0, 1)))[1]) for p, q in zip(P, P[1:])]; v = [sum(v[max(0, i - 3):i + 4]) / len(v[max(0, i - 3):i + 4]) for i in range(n)]; out = [0.0]; [out.append(out[-1] + x) for x in v]; _way[k] = out; return out
def _gone(C, t, fps=60): n = len(C) - 1; x = t * fps; r = math.floor(x / n); x -= r * n; i = min(n - 1, int(x)); return r * C[-1] + C[i] + (C[i + 1] - C[i]) * (x - i)
def meets(a, second, b, fps=30):
    """The second of loop b whose pose is nearest to that of motion a: there one goes over into the other."""
    X, W, o = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseEvaluationOptions(); A, B = (unreal.load_asset(x) for x in (a, b)); f = lambda q, t: [getattr(X.get_bone_pose(X.get_anim_pose_at_time(q, max(0, min(q.get_play_length(), t)), o), n, W).translation, e) for n in ("foot_l", "foot_r", "hand_l", "hand_r") for e in "yz"]
    p, r = f(A, second), f(A, second + .08); return min((i / fps for i in range(int(B.get_play_length() * fps))), key=lambda t: math.dist(p, f(B, t)) + math.dist(r, f(B, t + .08)))
MOODS = {      # small changes over a calm face, as people really show it: a whole acted expression looks like a grimace close by
    "calm": {}, "worry": {"browraisein": .55, "browlateral": .3, "mouthcornerdepress": .2, "eyewiden": .15}, "resolve": {"browdown": .5, "eyesquintinner": .35, "mouthlipspress": .3}, "awe": {"eyewiden": .3, "browraisein": .3, "browraiseouter": .3, "jawopen": .1}, "fear": {"eyewiden": .55, "browraisein": .6, "browlateral": .35, "jawopen": .08, "mouthstretch": .2},
    "tender": {"mouthcornerpull": .28, "eyecheekraise": .3, "browraisein": .12}, "joy": {"mouthcornerpull": .6, "eyecheekraise": .5, "mouthdimple": .2}, "sorrow": {"browraisein": .65, "browlateral": .4, "mouthcornerdepress": .4, "eyesquintinner": .2}, "anger": {"browdown": .75, "browlateral": .3, "nosewrinkle": .2, "eyesquintinner": .4, "mouthlipspress": .35}}
BODIES = {"calm": "mhc_mh001_fmn_b_idle", "anger": "mhc_mh002_fmn_b_facialloop_angry_m_s001", "fear": "mhc_mh002_fmn_b_facialloop_fear_m_s001", "sad": "mhc_mh002_fmn_b_facialloop_sad_m_s001", "happy": "mhc_mh002_fmn_b_facialloop_happy_m_s001", "surprise": "mhc_mh002_fmn_b_facialloop_surprise_m_s001"}      # the body of the same actors
def waits(end, k, i, gap=(330, 20)): """Where number i of a crowd stands: (cm along the way, cm to the right)."""; g, side = k.get("foe", gap); s = (i // 2 + 1) * (105 if i % 2 else -105); return end + g + 70 + abs(s) * .35, side + s
class Act:
    """A run of shots acted by one person: Act(h, L, on, turn, room). L: shots() of a genre; on(cm, right) -> the point so far along the way; room: cm of the way. A shot's {…} may say act="stop" | "go" | "stand" | "walk" (or ("stop", .5): at which share of the shot it stands or sets off), look=(share, degrees to its right, degrees up): the head turns there, the eyes first; mood=("worry", "resolve", .5): what the face shows, what it shows then, from when on: small changes (MOODS) or what real people acted (FACES: anger, fear, sad, happy, surprise), which one reads from afar; run=True: runs; start=cm. Then a.d(t) is the way gone, a.who the Who for genre(), a.lay(film, keys) puts it all on the film."""
    def __init__(self, h, L, on, turn=0, room=0, run=False, rate=None, tall=176, fps=24, stretch=1.0, beat=None, idle="AS_MH_Neutral_Stand_Idle_Loop"):
        from .genres import seconds
        G = "Run" if run else "Walk"; self.h, self.on, self.turn, self.room, self.tall = h, on, turn, room, tall; self.rate, self.run = rate or .72, run; self.idle = h.moves(idle); self.gaits = {g: h.moves(f"AS_MH_Neutral_{g}_Loop_F", f"AS_MH_Neutral_{g}_Stop_F_Lfoot", f"AS_MH_Neutral_{g}_Start_F_{'L' if g == 'Run' else 'R'}foot") for g in ({G} | {"Run" if x[3]["run"] else "Walk" for x in L if "run" in x[3]})}
        self.runs, self.parts, self._d, self.ends = [], [], [], []; t = d = 0.0; self.L = L; S = seconds(L, stretch, beat)
        for i, (s, shot) in enumerate(zip(S, L)):
            s = max(1, round(s * fps)) / fps; P, g = self.piece(shot[3], s, i); far = g(s); d = shot[3].get("start", d if d + far <= room else 0.0)
            self._d.append((t, t + s, d, g)); self.runs.append((t, t + s, d)); self.parts += [(m, t + a, t + b, k) for m, a, b, k in P]; t += s; d += far; self.ends.append(d)
        at = lambda t: on(self.d(t), 0); E = [(a, b, eyes_of(h, m, at, turn, rate=k["rate"], start=k["start"] - a * k["rate"])) for m, a, b, k in self.parts]
        def eyes(t):
            i = next((i for i, e in enumerate(E) if t < e[1] - 1e-6), len(E) - 1); p = E[i][2](t)
            for j, w in ((i - 1, .5 - (t - E[i][0]) / .4), (i + 1, .5 - (E[i][1] - t) / .4)):
                if 0 <= j < len(E) and w > 0 and all(abs((E[i][0] if j < i else E[i][1]) - c[0]) > 1e-3 for c in self._d): p = [x + (y - x) * w for x, y in zip(p, E[j][2](t))]
            return p
        self.who = Who(at, turn, tall, eyes)
    def d(self, t): a, b, d, g = next((q for q in self._d if t < q[1] - 1e-6), self._d[-1]); return d + g(t - a)
    def piece(self, k, s, i=0):
        """One shot: ([(motion, from, to, {rate, start})], second -> cm gone)."""
        run = k.get("run", self.run); q = 1.0 if run else self.rate; loop, halt, first = self.gaits["Run" if run else "Walk"]; n, u = k.get("act", "walk") if isinstance(k.get("act", "walk"), (tuple, list)) else (k.get("act", "walk"), None); C = travel(loop); long = lambda a: unreal.load_asset(a).get_play_length(); n = "stand" if not self.room else n
        if n == "stand": P = [(self.h.moves(BODIES.get((k.get("mood") or ("",) * 2)[1]) or (BODIES["calm"] if not k.get("look") else "AS_MH_Neutral_Stand_Idle_Loop")), 0, s, {"rate": 1, "start": .7 * i % 3})]; g = lambda t: 0.0
        elif n == "stop":      # the last step ends at u; then it stands and breathes
            H = travel(halt); r = next(j for j, x in enumerate(H) if x > .97 * H[-1]) / 60; a = max(0.0, (u or .5) * s - r / q); f = meets(halt, 0, loop); f = (f - a * q) % long(loop); b = min(s, a + min(long(halt), r + .3) / q); P = [(loop, 0, a, {"rate": q, "start": f})] * (a > .02) + [(halt, a, b, {"rate": q, "start": 0})] + [(self.idle, b, s, {"rate": 1, "start": 0})] * (b < s - .05)
            g = lambda t: _gone(C, f + min(t, a) * q) - _gone(C, f) + (_gone(H, min(long(halt) - .02, (t - a) * q)) if t > a else 0)
        elif n == "go":
            H = travel(first); a = (.3 if u is None else u) * s; P = [(self.idle, 0, a, {"rate": 1, "start": 0})] * (a > .02) + [(first, a, s, {"rate": q, "start": 0})]; g = lambda t: _gone(H, min(long(first) - .02, max(0, t - a) * q))
        else: f = .37 * i * long(loop) % long(loop); P = [(loop, 0, s, {"rate": q, "start": f})]; g = lambda t: _gone(C, f + t * q) - _gone(C, f)
        if k.get("look"):      # in the one motion that runs then
            w, side, up = k["look"]; w *= s; j = next((j for j, p in enumerate(P) if w < p[2] - .1), len(P) - 1); m, a, b, o = P[j]; w = max(w, a + .1); c = lambda t: o["start"] + (t - a) * o["rate"]; base = c(w); m2 = m
            if base < long(m) - .3: m2 = turned(m, f"look_{m.rsplit('/', 1)[-1].split('.')[0]}_{i}_{round(side)}", [(0, 0, 0), (base, 0, 0), (min(long(m), base + min(1.1, max(.6, b - w)) * o["rate"]), side, up)])
            P = [*P[:j], (m2, a, b, o), *P[j + 1:]]
        return P, g
    def lay(self, film, keys):
        ch = keys.channels(self.h.a); F = film.fps
        for a, b, _ in self.runs:
            f0, f1 = round(a * F), round(b * F)
            for f in [f0 - .5, *range(f0, f1), f1 - .52]: t = max(a, min(b - 1e-4, f / F)); keys.write(ch, f, self.on(self.d(t), 0), R(yaw=self.turn - self.h.face), self.h.name, f == f1 - .52)
        self.h.play(film, self.parts, blend=.4)
        if hasattr(self.h, "act"): self.h.act(film, [p for i, (shot, (a, b, _)) in enumerate(zip(self.L, self.runs)) for p in self.face_(i, shot[3], a, b)], blend=.5)
        return self
    def foe(self, gap=(330, 20), tall=186):
        """The Who of the other one, for genre(to=): in every shot he stands before the place where the figure ends (or where the shot's foe=(cm ahead, cm to the right) says; ahead below 0: behind it, looking the same way)."""
        P = [k[3].get("foe", gap) for k in self.L]; i = lambda t: next((i for i, r in enumerate(self.runs) if t < r[1] - 1e-6), len(P) - 1)
        return Who(lambda t: self.on(self.ends[i(t)] + P[i(t)][0], P[i(t)][1]), lambda t: self.turn + (0 if -5000 < P[i(t)][0] < 0 else 180), tall)
    def place(self, film, keys, other=None, team=(), gap=(330, 20), ground=None):
        """After genre(): puts the other one and those who wait with him (team: persons, as many as the largest crowd= of the run) into every shot; whoever is not needed waits below the ground. ground(x, y) -> height: nobody stands in the water."""
        import random
        r = random.Random(4)
        for (t0, _, _), e, shot in zip(self.runs, self.ends, self.L):
            k = shot[3]; g, side = k.get("foe", gap); n = k.get("crowd", 0); f = max(0, round(t0 * film.fps) - .5); put_ = lambda who, p, yaw: keys.key(keys.channels(who.a), f, (*p, 0, 0, yaw - who.face), True)
            if other: put_(other, self.on(e + g, side), self.turn + (0 if -5000 < g < 0 else 180))
            for i, who in enumerate(team):
                c, s = waits(e, k, i, gap); p = self.on(c + r.uniform(-30, 50), s + r.uniform(-20, 20)); z = ground(p[0], p[1]) if ground else p[2]
                there = i < n and z is not None and abs(z - p[2]) < 60; put_(who, (p[0], p[1], z) if there else (p[0], p[1], p[2] - 4000), self.turn + 180 + r.uniform(-12, 12))
        for i, who in enumerate((*([other] if other else []), *team)): who.play(film, [(who.moves(BODIES[("calm", "anger", "calm", "fear")[i % 4]]), 0, film.t, {"start": 1.7 * i % 7})])
        return self
    def face_(self, i, k, t0, t1):
        a, b, u = (*((k["mood"], k["mood"], .5) if isinstance(k.get("mood"), str) else k.get("mood") or ("calm", "calm", .5)), .5)[:3]; w, side, up = k.get("look") or (0, 0, 0); s = t1 - t0; w, u = w * s, u * s; acted = b in FACES and b != "calm"; A, B = MOODS.get(a, {}), {} if acted else MOODS[b]
        eyes = [(0, 0, 0), (max(.05, w - .2), 0, 0), (max(.1, w - .06), max(-.8, min(.8, side / 40)), up / 40), (w + 1.1, max(-.35, min(.35, side / 110)), 0)] if k.get("look") else [(0, 0, 0)]
        more = {n: [(0, A.get(n, 0)), (max(.02, u - .1), A.get(n, 0)), (u + .7, B.get(n, 0))] for n in {**A, **B}}; blink = (w - .08 if k.get("look") else u) if s > 1.6 else -1
        if blink > .1: more["eyeblink"] = [(0, 0), (blink - .08, 0), (blink, .95), (blink + .05, .95), (blink + .2, 0)]
        m = [(gaze(a if a in FACES else "calm", f"act_{self.h.name}_{i}", eyes, more), t0, t0 + u if acted else t1, {"start": 0})]
        return m + ([(gaze(b, f"act_{self.h.name}_{i}_b", eyes), t0 + u, t1, {"start": u})] if acted else [])
def sun(world):
    """Where the sun stands, as a direction, or None at night and in a room lit by lamps."""
    L = [a for a in world.eas.get_all_level_actors() if isinstance(a, unreal.DirectionalLight) and a.light_component.intensity > 3]
    if not L: return None
    f = max(L, key=lambda a: a.light_component.intensity).get_actor_forward_vector(); return V(-f.x, -f.y, -f.z)
def _ray(a, b):
    r = unreal.SystemLibrary.line_trace_single(sub(unreal.UnrealEditorSubsystem).get_editor_world(), a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True); r = r.to_tuple() if r else None
    return (r[4] - a).length() if r and r[0] and not isinstance(r[9], unreal.SkeletalMeshActor) else None
def _behind(c, q, trees):
    """A tree (x, y, half its crown) stands in the line from the camera to q. Rays go through the skeletal trees of Megaplants, so they are counted by their place."""
    dx, dy = q[0] - c[0], q[1] - c[1]; r = dx * dx + dy * dy or 1
    for x, y, half in trees:
        k = ((x - c[0]) * dx + (y - c[1]) * dy) / r
        if .02 < k < .95 and abs((x - c[0]) * dy - (y - c[1]) * dx) / math.sqrt(r) < half * .55: return True
    return False
def marks(p, sec, a, b=None, light=None, ratio=2.39, mm=40, share=1.0, looks=0, through=False, thing=False, over=False, ends=None, pair=False, crowd=(), whole=(), trees=()):
    """What a picture is judged by, measured: {fault or merit: points}. p: plan(); a, b: Who; light: sun()."""
    M = {}; H = a.tall; lens = lambda t: p["mm"](t) if p.get("mm") else p.get("lens", mm); head = lambda w, t: w.eyes(t) if w.eyes else w.spot(t, 0, 0, .935 * w.tall)
    def view(t):
        c, q = p["at"](t), p["to"](t); f = [y - x for x, y in zip(c, q)]; L = math.hypot(*f) or 1; f = [x / L for x in f]; h = math.hypot(f[0], f[1]) or 1; r = (-f[1] / h, f[0] / h, 0); u = (-f[0] * f[2] / h, -f[1] * f[2] / h, h); k = lens(t) / 36
        def put_(x): v = [y - z for y, z in zip(x, c)]; n = sum(y * z for y, z in zip(v, f)); return (sum(y * z for y, z in zip(v, r)) / n * k, sum(y * z for y, z in zip(v, u)) / n * k * ratio, n) if n > 1 else (9, 9, n)
        def ray(x, y, far=12000): d = [i + j * x / k + l * y / k / ratio for i, j, l in zip(f, r, u)]; n = math.hypot(*d); d = [i / n for i in d]; g = _ray(V(*c), V(*[i + j * far for i, j in zip(c, d)])); return g or far, [i + j * (g or far) for i, j in zip(c, d)]
        return c, put_, ray
    lit = lambda q: light is not None and _ray(V(q[0], q[1], q[2]) + light * 22, V(q[0], q[1], q[2]) + light * 9000) is None
    e = sec - 1 / 24; T = [e * i / 6 for i in range(7)]; bad = _hits(p, sec, 9); mid = [x for x in bad if .25 * sec < x[0] < .65 * sec]; M["in the way"] = -6.0 * (len(bad) - len(mid)) - (0 if len(mid) < 2 else 5.0 * len(mid))
    G = {}
    for n, t in (("start", 0), ("mid", e * .5), ("late", e * .8), ("end", e)): c, put_, ray = view(t); G[n] = (c, put_, [ray(x, y) for x in (-.42, -.25, -.08, .08, .25, .42) for y in (-.32, 0, .32)], math.dist(c, head(a, t)), ray)
    deep = lambda n: sum(math.log(min(g, 8000)) for g, _ in G[n][2]) / 18; c, put_, grid, dist, ray = G["end"]; x, y, _ = put_(head(a, e)); side = abs((math.degrees(math.atan2(c[1] - a.at(e)[1], c[0] - a.at(e)[0])) - a.turn(e) + 180) % 360 - 180)
    M["opens"] = max(-1.2, min(1.6, (deep("end") - deep("start")) * 1.1)) + max(-.4, min(.6, (deep("end") - deep("mid")) * .8)); M["deep at the end"] = max(-1.0, min(1.0, (deep("end") - 6.8) * .8))
    M["a way out"] = 2.8 * min(1, sum(g > 4000 for g, _ in G["end"][2]) / 5) - 1.4 if share > .75 or pair else 0
    near = lambda n: sum(g < .55 * G[n][3] for g, _ in G[n][2]) / 18; M["wall in the picture"] = -3.0 * max(0, near("end") - .17) if not thing else -75.0 * max(0, sum(g < .75 * max([G["end"][3]] + [math.dist(c, [(i + j) / 2 for i, j in zip(*b_)]) for b_ in whole]) and q[2] > a.at(e)[2] + .5 * c[2] - .5 * a.at(e)[2] for g, q in G["end"][2]) / 18 - .06); M["passes something"] = 1.2 if any(.05 < near(n) < .45 for n in ("start", "mid")) and near("end") < .2 else 0
    edge = lambda n: sum(g < .6 * G[n][3] for i, (g, _) in enumerate(G[n][2]) if i < 6 or i > 11) / 12; core = lambda n: sum(g < .6 * G[n][3] for g, _ in G[n][2][6:12]) / 6
    if through: M["seen through something"] = sum(.75 if .2 < edge(n) < .75 and core(n) < .2 else -.4 for n in ("start", "end")); M["wall in the picture"] = 0
    around = [ray(x + i, y + j * ratio)[0] for i, j in ((0, .03), (-.03, 0), (.03, 0), (-.025, .03), (.025, .03))]; M["clean head"] = (.8 if min(around) > 9000 else .5 if min(around) > dist + 700 and max(around) / min(around) < 1.6 else 0 if min(around) > dist + 250 else -.7)
    M["figure on a third"] = (.6 if .07 < abs(x) < .24 else 0 if abs(x) < .3 else -1.5) - (2.0 if not -.47 < y < .47 else 0)
    q = math.radians(a.turn(e) + looks); h_ = head(a, e); dx = put_([h_[0] + 60 * math.cos(q), h_[1] + 60 * math.sin(q), h_[2]])[0] - x; M["room where it looks"] = (.7 if x * dx < 0 else -.9) if abs(dx) * 178 / H > .012 else 0; tall_ = put_(h_)[1] - put_(a.at(e))[1]; M["lost at the start"] = -1.5 if H < 300 and G["start"][1](head(a, 0))[1] - G["start"][1](a.at(0))[1] < .11 else 0; M["too small at the end"] = -2.5 if tall_ < .2 and H < 300 else -1.0 if tall_ < .28 and H < 300 else 0
    if light is not None:
        w = [lit(q) for g, q in grid if g < 11000]; sky = 18 - len(w); w1 = [lit(q) for g, q in G["mid"][2] if g < 11000]; m_dark = abs((math.degrees(math.atan2(G["end"][0][1] - a.at(e)[1], G["end"][0][0] - a.at(e)[0]) - math.atan2(G["start"][0][1] - a.at(0)[1], G["start"][0][0] - a.at(0)[0])) + 180) % 360 - 180) > 60; M["lit place"] = 1.8 * min(1, (sum(w) + .6 * sky) / 7) + (1.6 if m_dark else .8) * min(1, (sum(w1) + .6 * (18 - len(w1))) / 7) - (1.7 if m_dark else 1.3)
        if share < 1.3 and side < 110: z = [lit(head(a, t)) and lit(a.spot(t, 0, 0, .72 * H)) for t in T]; s = math.degrees(math.atan2(light.y, light.x)); k = abs((s - math.degrees(math.atan2(c[1] - a.at(e)[1], c[0] - a.at(e)[0])) + 180) % 360 - 180); M["light on the face"] = (2.0 if z[-1] and z[-2] else -1.5) + .4 * (not z[0] and z[-1]) - .5 * max(0, sum(u != v for u, v in zip(z, z[1:])) - 1); M["light from the side"] = 1.1 if 40 < k < 125 else -.5 if k <= 40 else -.6
        if side >= 110 or pair: k = abs((math.degrees(math.atan2(light.y, light.x)) - math.degrees(math.atan2(G["end"][0][1] - a.at(e)[1], G["end"][0][0] - a.at(e)[0])) + 180) % 360 - 180); M["against the light"] = (1.8 if pair else .9) if k > 110 else -.6 if pair else 0
    opening = near("start"); M["blocked at the start"] = -4.0 * max(0, opening - (.3 if thing else .4))
    if ends: M["ends on the wrong side"] = -9.0 * (side < 115 if ends == "back" else side > 75)
    if share < 1.3 and side < 110: k = abs((math.degrees(math.atan2(c[1] - h_[1], c[0] - h_[0])) - a.turn(e) - looks + 180) % 360 - 180); M["ends on the face"] = 1.0 if k < 50 else 0 if k < 72 else -2.2
    if b:
        W = []
        for t in T: _, pt, _r = view(t); u, v, n = pt(head(b, t)); g = pt(head(a, t))[0]; W.append((n > 0 and abs(v) < .7 and abs(u) < .62, abs(u), abs(u - g), n))
        there = [w for w in W if w[0]]; came = next((i for i, w in enumerate(W) if w[0] and w[1] < .46), 9); M["the other one comes too late"] = -.6 * max(0, came - 3) if W[-1][0] else 0; M["somebody cut by the edge"] = -1.2 * min(3, sum(.4 < w[1] for w in there)) - (2.0 if there and not W[-1][0] else 0); M["one before the other"] = -1.2 * sum(w[2] < .06 for w in W[3:-1] if w[0])
        if over: w = W[0]; M["somebody cut by the edge"] = 0; M["over the shoulder at the start"] = (1.4 if w[0] and .22 < w[1] < .5 and w[3] < .6 * G["start"][3] else -2.0) - 1.5 * W[4][0] - 2.0 * W[-1][0] - 1.5 * (G["start"][1](b.spot(0, 0, 0, b.tall))[1] > .49) + (0 if light is None else .6 if not lit(b.spot(0, 0, 0, .75 * b.tall)) else -.6)
        q = head(b, e); seen = abs(u) < .5 and abs(v) < .5 and n > 0 and _ray(V(*c), V(*q)) is None; gap = abs(u - x); M["the other one"] = (0 if n < 0 or abs(u) > .6 else -1.5 if .43 < abs(u) else -9.0 if gap < .075 else -1.5 if not seen else 1.6 if .12 < gap < .42 else 0)
        u0, v0, n0 = G["start"][1](head(b, 0)); M["the other one appears"] = 1.3 if seen and gap > .1 and (abs(u0) > .5 or n0 < 0 or _ray(V(*G["start"][0]), V(*head(b, 0)))) else 0
        if crowd: U = [put_(z)[0] - x for z in crowd]; M["those who wait"] = -.9 * sum(abs(v) < .055 for v in U) + (1.0 if min(U) > .06 or max(U) < -.06 else 0) - .4 * sum(abs(v + x) > .47 for v in U)
        if pair: M["both of them"] = -6.0 * (min(w[2] for w in W) < .08) + 1.5 * (min(w[2] for w in W) > .12)
        if over: M["the other one"] = M["one before the other"] = 0
    az = lambda n, t: math.degrees(math.atan2(G[n][0][1] - a.at(t)[1], G[n][0][0] - a.at(t)[0])); dev = abs((az("end", e) - az("start", 0) + 180) % 360 - 180) / 40 + abs(math.log2(max(1, G["end"][3]) / max(1, G["start"][3]))) + abs(G["end"][0][2] - G["start"][0][2]) / 150; M["develops"] = 1.3 * min(2.0, dev) - 1.2
    if thing:      # a house, a car, a bottle: no face, no look
        for k in ("clean head", "figure on a third", "room where it looks", "too small at the end", "lost at the start", "light on the face", "light from the side"): M.pop(k, None)
        M["stands in the picture"] = 0 if abs(put_(a.spot(e, 0, 0, .5 * H))[0]) < .3 else -1.5
        for low, high in whole:      # boxes that must stand whole and unhidden in the last picture, with air around them, or be left out of it altogether
            B = [put_((x_, y_, z_)) for x_ in (low[0], high[0]) for y_ in (low[1], high[1]) for z_ in (low[2], high[2])]; X, Y = [q[0] for q in B], [q[1] for q in B]; inside = min(q[2] for q in B) > 0 and max(map(abs, X)) < .485 and max(Y) < .455 and min(Y) > -.47; outside = max(X) < -.5 or min(X) > .5 or max(Y) < -.5 or min(Y) > .5
            M["whole at the end"] = M.get("whole at the end", 0) + (2.5 if inside else 0 if outside else -3.0 - 6 * min(.5, max(0, max(map(abs, X)) - .5) + max(0, max(map(abs, Y)) - .5)))
            if inside: x_ = abs(c[0] - (low[0] + high[0]) / 2) / max(1, high[0] - low[0]) > abs(c[1] - (low[1] + high[1]) / 2) / max(1, high[1] - low[1]); u_, v_ = (0, 1) if x_ else (1, 0); face_ = high[u_] if c[u_] > (low[u_] + high[u_]) / 2 else low[u_]; F = [tuple({u_: face_, v_: low[v_] + (high[v_] - low[v_]) * i / 6, 2: low[2] + (high[2] - low[2]) * j / 3}[q] for q in (0, 1, 2)) for i in range(7) for j in (1, 2)]; hid = sum((lambda g: g is not None and g < .8 * math.dist(c, q))(_ray(V(*c), V(*q))) or _behind(c, q, trees) for q in F) / len(F); M["hidden at the end"] = M.get("hidden at the end", 0) - 5.0 * max(0, hid - .12); M["fills the picture"] = 1.2 * min(1, (max(X) - min(X)) / .8)      # F: the face turned to the camera
        lean = abs(p["to"](e)[2] - c[2]) / max(1.0, math.dist(p["to"](e)[:2], c[:2])); M["upright walls"] = -6.0 * max(0, lean - .10) if c[2] < 1.2 * H else 0; M["horizon in the picture"] = -14.0 * max(0, lean * lens(e) / 36 * ratio - .30) if whole and c[2] < 1.2 * H else 0      # a window without its horizon shows only lawn
    return M
def survey(film, L, act, to=None, light=None, tries=90, keep=1, seed=1, why=False, foe=(330, 20), whole=()):
    """Looks for the best camera of every shot by measuring some ninety of them, as a director of photography walks round a set before the crew comes: survey(film, shots("대작"), act, light=sun(w)) -> the run with side, height, lens, start, way and the place of the other one (foe=(cm ahead, cm to the right)) chosen. act: an Act() of the same run. keep=4: the four best (and different) ones of every shot one after the other, to draw and choose from. to(shot dict, end cm) -> Who of the other one, or None. For a house, a car, a product give its Who instead of the Act: only the camera is chosen then; whole=[(low, high), …]: boxes (a house, a sofa) that must stand whole in the last picture or be left out of it."""
    import random
    from .genres import at_second, genre
    film.w and solid_walls(film.w); film = type("Dry", (), {"t": 0.0, "starts": [], "w": film.w, "fps": film.fps, "ratio": getattr(film, "ratio", 16 / 9)}); r = random.Random(seed); out = []; clock = time.time(); s_ = math.sin; thing = isinstance(act, Who); gone = 0.0
    trees = [(o.x, o.y, max(30, min(e.x, e.y))) for t in film.w.eas.get_all_level_actors() if isinstance(t, unreal.SkeletalMeshActor) for o, e in [t.get_actor_bounds(False)] if e.z > 200] if whole else ()
    for i, (m, size, sec, k0) in enumerate(L):
        sec = max(1, round(sec * film.fps)) / film.fps; g = (lambda t: 0.0) if thing else act.piece({**k0, "look": None}, sec, i)[1]; far = g(sec); room = 0 if thing else act.room; now = gone; gone += sec; share = SIZES[KOREAN.get(size, size)][0] if isinstance(size, str) else size[0]; seen = []
        def judge(k):
            if thing: a, b = at_second(act, now, sec), None
            else: d = k["start"]; at = lambda t, d=d: act.on(d + g(max(0, min(sec, t))), 0); q = math.radians(act.turn); a = Who(at, act.turn, act.tall, lambda t: [c + v for c, v in zip(at(t), (10 * math.cos(q), 10 * s_(q), .935 * act.tall))]); b = to(k, d + far) if to else None
            try: p = genre(film, [(m, size, sec, k)], a, to=b, fit=False, plans=True)[0]
            except (ValueError, ZeroDivisionError): return
            pts = marks(p, sec, a, b if k0.get("what") != "to" and k.get("foe", (0, 0))[0] > -5000 else None, light, getattr(film, "ratio", 16 / 9), share=share, looks=(k.get("look") or (0, 0, 0))[1], through=k.get("through"), thing=thing, over=k.get("over"), ends=k0.get("ends"), pair=k0.get("both"), crowd=[act.on(*waits(d + far, k, n, foe)) for n in range(k.get("crowd", 0))] if not thing else (), whole=() if k0.get("part") else whole, trees=trees); k["ev"] = (0 if light is None else round(max(0.0, .8 * (1.3 - pts["lit place"]) / 2.6), 2)) if light is None or not (share < .7 and pts.get("light on the face", 0) > 0) else -.35; pts["filmed before"] = -2.5 * any(x[0] == m and abs(x[3].get("start", 0) - k["start"]) < 1100 and abs((x[3].get("side", 25) - k.get("side", 25) + 180) % 360 - 180) < 45 for x in out); seen.append((sum(pts.values()), k, pts))
        def vary(k, w):
            q = dict(k); b = abs(k0.get("side", 25)) > 110; sd = q.get("side", 25) * (r.choice((1, 1, -1)) if w > .5 else 1) + r.uniform(-45, 45) * w * (.6 if thing else 1); q["side"] = sd if (abs(sd) > 110) == b or m in ("top", "over the shoulder") else q.get("side", 25); q["lens"] = max(18, min(135, round(q.get("lens", 40) * (1 + r.uniform(-.35, .3) * w))))
            if q.get("h") is not None: q["h"] = max(.07, q["h"] * (1 + r.uniform(-.5, .7) * w))
            if q.get("much"): q["much"] = 1 + (k0["much"] - 1) * r.uniform(.8, 1.35) if 1 < k0["much"] < 12 else k0["much"] * r.uniform(.8, 1.3)
            if m in ("arc", "spiral", "truck", "reveal", "over the shoulder") and w > .5: q["way"] = r.choice((1, -1))
            if q.get("lead", .1): q["lead"] = r.uniform(.08, .2) * r.choice((1, 1, -1))
            q["start"] = max(0.0, min(max(0.0, room - far), q.get("start", 0) + r.uniform(-1, 1) * w * room)) if w < 1 else r.uniform(0, max(0.0, room - far)); q["foe"] = (q["foe"][0] * r.uniform(.85, 1.25), r.choice((-1, 1)) * r.uniform(30, 150)) if m != "over the shoulder" and w > .5 and not alone and not k0.get("foe") else q["foe"]
            if k0.get("over") and not k0.get("foe"): x = r.uniform(170, 430) if w > .5 else q["foe"][0] * r.uniform(.9, 1.1); q["foe"] = (x, x * math.tan(math.radians(max(-60, min(60, q["side"])))) + r.uniform(-75, 75))
            return q
        alone = share < 3 and not k0.get("foe") and not k0.get("crowd") and abs(k0.get("side", 25)) < 110 and not k0.get("both") and not k0.get("over") and m not in ("over the shoulder", "rack focus", "pan") and k0.get("what") != "to"; base = {**k0, "start": 0.0, "foe": k0.get("foe") or ((-9000, 0) if alone else foe)}; judge(base)      # seen from the front the other one would only pass the edge: he waits outside
        for _ in range(int(tries * .7)): judge(vary(base, 1))
        for j in range(tries - int(tries * .7)): seen.sort(key=lambda x: -x[0]); judge(vary(seen[j % min(3, len(seen))][1], .25))
        seen.sort(key=lambda x: -x[0]); got = []
        for x in seen:
            if len(got) < keep and all(abs(x[1]["start"] - y[1]["start"]) > 150 or abs(x[1].get("side", 0) - y[1].get("side", 0)) > 25 for y in got): got.append(x)
        for x in got: out.append((m, size, sec, x[1])); print(f"{i + 1} {m}: {x[0]:.1f} points, side {x[1].get('side', 25):.0f}, {x[1].get('lens', 40)} mm, from {x[1]['start']:.0f} cm" + (" " + str({a: round(b, 1) for a, b in x[2].items() if b}) if why else ""))
    print(f"surveyed {len(L)} shots in {time.time() - clock:.0f} s"); return out
