"""How films and commercials move: speed that swells and freezes, cameras that chase, fly, whip and crash, things that burst. Everything here gives functions of the second of the shot, for Film.take(at=, to=, roll=), Drive.camera and Burst."""
import random
from .base import *
from .drive import Path, Keys, ease
_f = lambda g: g if callable(g) else (lambda t: g)
class Ramp:
    """Speed ramp. Ramp([(0, 1), (.8, 1), (1.0, .12), (2.0, .12), (2.2, 1.6)]): at second .8 of the shot time begins to stretch to 12 %, at 2.2 it runs again. r(t) is the time that has passed in the story: give the same r to all that moves (dist=lambda t: 900 + v * r(t), Burst(ramp=r)) and only part of it to the camera, which keeps moving through the frozen world."""
    def __init__(self, speeds, seconds=30, step=1 / 240):
        P = sorted(speeds); self.step, self.s = step, [0.0]
        def rate(t):
            if t <= P[0][0]: return P[0][1]
            for (a, x), (b, y) in zip(P, P[1:]):
                if t < b: return x + (y - x) * ease((t - a) / (b - a))
            return P[-1][1]
        self.rate = rate
        for i in range(int(seconds / step)): self.s.append(self.s[-1] + rate((i + .5) * step) * step)
    def __call__(self, t): k = max(0, min(len(self.s) - 1.001, t / self.step)); i = int(k); return self.s[i] + (self.s[i + 1] - self.s[i]) * (k - i)
def beats(bpm, n, first=0.0, every=1): """Seconds of n beats: cut on them, let blows land on them. every=2: each second beat."""; return [first + i * every * 60 / bpm for i in range(n)]
def lag(target, seconds, stiff=5.0, step=1 / 96):
    """A camera arm that follows late and swings past, as a heavy one does: target(t) -> point; the result trails it. stiff 2 loose … 12 tight."""
    g = _f(target); p, v, S = list(g(0)), [(b - a) / step for a, b in zip(g(0), g(step))], []; w = stiff
    for i in range(int(seconds / step) + 2):
        S.append(list(p)); q, q2 = g(i * step), g((i + 1) * step); u = [(b - a) / step for a, b in zip(q, q2)]
        for k in range(3): v[k] += ((q[k] - p[k]) * w * w + (u[k] - v[k]) * 2 * .72 * w) * step; p[k] += v[k] * step
    def at(t): k = max(0, min(len(S) - 1.001, t / step)); i = int(k); return [a + (b - a) * (k - i) for a, b in zip(S[i], S[i + 1])]
    return at
def fly(points, seconds, look=450, bank=30, speed=None):
    """A racing drone in one go through gaps, under and over things: (at, to, roll) for take(). points: the line of flight; look: how far ahead it looks, in cm; bank: how much it leans into bends; speed(share 0..1) -> share of the way, default even with a soft start."""
    P = Path(points, 25); s = speed or (lambda x: x + (ease(x) - x) * .35); d = lambda t: s(max(0, min(1, t / seconds))) * (P.length - look)
    def roll(t): a, b = P.at(max(0, d(t) - 120))[1], P.at(d(t) + 240)[1]; x = (b - a + 180) % 360 - 180; return max(-60, min(60, x * bank / 30))
    return (lambda t: P.pos(d(t))), (lambda t: P.pos(d(t) + look)), roll
def orbit(centre, radius, height, start, turn, seconds, rise=0, closer=0, smooth=True):
    """Round a thing: from angle start (degrees) by turn degrees. (at, to). rise, closer: cm gained on the way."""
    e = ease if smooth else (lambda x: x)
    def at(t): x = e(max(0, min(1, t / seconds))); a, r = math.radians(start + turn * x), radius - closer * x; c = _f(centre)(t); return [c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + height + rise * x]
    return at, _f(centre)
def whip(at, to, seconds, into=0, out=0, sec=.16):
    """The aim is torn round at the ends of a shot, so that two shots become one move: out=80 at the end of one, into=80 at the start of the next (same sign: same direction). Returns the new to()."""
    A, B = _f(at), _f(to)
    def aim(t):
        k = -into * (1 - min(1, t / sec)) ** 2.2 if into and t < sec else out * max(0, (t - seconds + sec) / sec) ** 2.2 if out and t > seconds - sec else 0
        a, b = A(t), B(t)
        if not k: return b
        x, y, q = b[0] - a[0], b[1] - a[1], math.radians(k); return [a[0] + x * math.cos(q) - y * math.sin(q), a[1] + x * math.sin(q) + y * math.cos(q), b[2]]
    return aim
def jolt(at, *blows, size=5, fade=5.5, speed=13, seed=2):
    """The camera is hit: at these seconds it jumps and rings out (landings, bursts, a car that brushes past)."""
    A = _f(at); r = random.Random(seed); n = [(r.uniform(.8, 1.3), r.uniform(0, 6)) for _ in range(6)]
    def f(t): a = list(A(t)); [a.__setitem__(k, a[k] + size * math.exp(-fade * (t - b)) * math.sin((t - b) * speed * 6.283 * n[k][0] + n[k][1]) * (1.4 if k == 2 else 1)) for b in blows if t >= b for k in range(3)]; return a
    return f
def lens(film, cam, t0, t1, mm):
    """Focal length over the shot, mm(t) for second t after t0: a crash zoom is lens(film, cam, t0, t1, lambda t: 28 + 90 * ease(min(1, t / .25)))."""
    c = cam.get_cine_camera_component(); b = film.bind(c); tr = b.add_track(unreal.MovieSceneFloatTrack); tr.set_property_name_and_path("CurrentFocalLength", "CurrentFocalLength"); s = tr.add_section(); f0, f1 = round(t0 * film.fps), round(t1 * film.fps); s.set_range(f0, f1)
    for f in range(f0, f1 + 1): s.get_all_channels()[0].add_key(unreal.FrameNumber(f), float(mm(f / film.fps - t0)), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.LINEAR)
def vertigo(at, subject, mm0):
    """Dolly zoom: the figure keeps its size while the world behind it grows or falls away. mm(t) for lens(), from a camera that moves along at(t)."""
    A, B = _f(at), _f(subject); d0 = math.dist(A(0), B(0)); return lambda t: mm0 * math.dist(A(t), B(t)) / d0
def look(world, squeeze=1.6, fringe=.35, bloom=.6, flare=.25):
    """Call it when all cameras stand. The wide-screen lens of big films: tall oval highlights, a breath of colour at the edges, soft glow. Render at 2.39 : 1, (1920, 804)."""
    for c in world.cams.values():
        k = c.get_cine_camera_component(); l = k.lens_settings; l.set_editor_property("squeeze_factor", float(squeeze)); k.set_editor_property("lens_settings", l)
    world.post(scene_fringe_intensity=fringe, bloom_intensity=bloom, lens_flare_intensity=flare)
def shatter(size, n=40, hit=None, seed=1):
    """How a pane of size (width, height) breaks: [(corners round the piece's own middle, (x, y) of the middle)], small pieces where it was hit."""
    r = random.Random(seed); w, h = size; hx, hy = hit or (0, 0); P = []
    while len(P) < n: q = r.random() ** 1.9 * max(w, h) * .8; a = r.uniform(0, 6.283); x, y = hx + math.cos(a) * q, hy + math.sin(a) * q; abs(x) < w / 2 and abs(y) < h / 2 and P.append((x, y))
    out = []
    for i, (x, y) in enumerate(P):
        c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        for j, (u, v) in enumerate(P):
            if i == j or not c: continue
            nx, ny, m = u - x, v - y, ((u * u + v * v) - (x * x + y * y)) / 2; side = [p[0] * nx + p[1] * ny - m for p in c]; k = []
            for a, b, sa, sb in zip(c, c[1:] + c[:1], side, side[1:] + side[:1]):
                if sa <= 0: k.append(a)
                if (sa < 0) != (sb < 0) and abs(sa - sb) > 1e-9: t = sa / (sa - sb); k.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            c = k
        if len(c) > 2: mx, my = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c); out.append(([(p[0] - mx, p[1] - my) for p in c], (mx, my)))
    return out
class Burst:
    """Things that fly apart, land and roll out, worked out beforehand: the same every time, and it can be frozen in mid-air. Burst(film, actors, centre, t0, seconds, power=600, up=250, spin=500, ramp=r, floor=z). actors stand where they are before the blow. spread: slowest and fastest share of the power; from .05 on, some hang in the air while others are long gone. Small things need small numbers: a bottle on a table power=110, gravity=400."""
    def __init__(self, film, actors, centre, t0, seconds, power=600, up=250, spin=500, ramp=None, floor=None, gravity=981, drag=.6, spread=(.6, 1.3), seed=1, keys=None):
        K = keys or getattr(film, "keys", None) or Keys(film); film.keys = K; self.rest = {}; r = random.Random(seed); s = ramp or (lambda t: t); F = film.fps; f0, f1 = round(t0 * F), round((t0 + seconds) * F)
        for a in actors:
            p = a.get_actor_location(); q = a.get_actor_rotation(); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); d = [p.x - centre[0], p.y - centre[1], p.z - centre[2]]; n = math.hypot(*d) or 1; far = 1 / (1 + n / 120); v = [x / n * power * r.uniform(*spread) * (.45 + far) + r.uniform(-.12, .12) * power for x in d]; v[2] += up * r.uniform(.5, 1.4); w = [r.uniform(-spin, spin) for _ in range(3)]; x, turn, t = [p.x, p.y, p.z], [q.roll, q.pitch, q.yaw], 0.0; e = a.get_actor_bounds(False)[1]; low = min(e.x, e.y, e.z); ch = K.channels(a); h = 1 / 480
            for f in range(f0, f1 + 1):
                goal = s((f - f0) / F)
                while t < goal - 1e-6:
                    g = min(h, goal - t); t += g; v[2] -= gravity * g; k = math.exp(-drag * g); v = [c * k for c in v]; x = [c + b * g for c, b in zip(x, v)]; turn = [c + b * g for c, b in zip(turn, w)]
                    if floor is not None and x[2] < floor + low and v[2] < 0: x[2] = floor + low; v = [v[0] * .55, v[1] * .55, -v[2] * .28 if v[2] < -60 else 0]; w = [c * .5 for c in w]
                K.key(ch, f, (*x, *turn), f == f1)
            self.rest[a] = tuple(x)      # where it came to lie: for the next shot, or to clear the view with film.show
