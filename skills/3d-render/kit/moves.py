"""Camera moves by their film names, and runs of shots for whole films. s.shot('dolly in', can, 2.5); s.run('음료', can, [ring, label]).
Everything is framed by what fills the picture, so a move works for a ring and for a house. Shots follow each other; the last one ends where the film ends."""
import math
import numpy as np
from motion import _bags, ease as _ease

KOREAN = {'고정': 'static', '달리 인': 'dolly in', '다가가기': 'dolly in', '달리 아웃': 'dolly out', '물러나기': 'dolly out', '아크': 'arc', '돌기': 'arc', '트럭': 'truck', '붐': 'boom', '크레인': 'crane', '크레인 다운': 'crane down',
          '부감': 'top', '드러내기': 'reveal', '파고들기': 'into', '달리 줌': 'dolly zoom', '랙 포커스': 'rack focus', '팬': 'pan', '스쳐 지나기': 'pass', '한 바퀴': 'orbit'}
#      move: (first picture, last picture, easing); m = much, w = way (1 or -1); fill counts against the fill asked for
MOVES = {
    'static': lambda m, w: ({}, {}, 'line'),
    'dolly in': lambda m, w: ({'fill': 1 / (m or 2.)}, {}, 'cruise'),                              # much: how much larger at the end
    'dolly out': lambda m, w: ({}, {'fill': 1 / (m or 1.9)}, 'arrive'),
    'arc': lambda m, w: ({'turn': -w * (m or 50) / 2, 'fill': .86}, {'turn': w * (m or 50) / 2}, 'cruise'),      # much: degrees
    'orbit': lambda m, w: ({'turn': 0}, {'turn': w * (m or 360)}, 'line'),
    'truck': lambda m, w: ({'turn': -w * 9, 'px': w * (m or .22)}, {'turn': w * 9, 'px': -w * (m or .22) * .35}, 'cruise'),      # much: share of the picture
    'boom': lambda m, w: ({'up': -w * (m or 16) * .5, 'fill': .9}, {'up': w * (m or 16) * .5}, 'cruise'),      # much: degrees
    'crane': lambda m, w: ({'up': 0}, {'up': w * (m or 34), 'fill': .56, 'turn': w * 14}, 'arrive'),      # from the thing up and back, until its place lies open
    'crane down': lambda m, w: ({'up': (m or 34), 'fill': .5, 'turn': -w * 16}, {}, 'arrive'),
    'top': lambda m, w: ({'up': 'top', 'fill': .6, 'turn': -w * 14}, {'up': 'top', 'turn': w * 8}, 'cruise'),
    'reveal': lambda m, w: ({'detail': 1, 'turn': -w * (m or 26)}, {}, 'held'),                       # from a detail to the whole
    'into': lambda m, w: ({}, {'detail': 1, 'turn': w * (m or 20)}, 'arrive'),                           # from the whole into a detail
    'dolly zoom': lambda m, w: ({'lens': 1 if w > 0 else (m or 3.2)}, {'lens': (m or 3.2) if w > 0 else 1}, 'even'),      # the thing keeps its size, the place behind it closes in
    'rack focus': lambda m, w: ({'fill': .97}, {'rack': 1}, 'cruise'),
    'pan': lambda m, w: ({'px': w * (m or .75)}, {}, 'arrive'),
    'pass': lambda m, w: ({'px': w * .5, 'turn': -w * 30, 'fill': 1.}, {'px': -w * .42, 'turn': w * 30}, 'cruise'),
}
CURVES = {'cruise': lambda u: u + ((u * u * (3 - 2 * u)) - u) * .35,          # under way when the shot begins and still when it ends: most shots of a film
          'held': lambda u: .05 * u + .95 * (1 - (1 - max(0., (u - .14) / .86) ** 1.25) ** 1.7),      # rests on the detail long enough to be read, then goes
          'arrive': lambda u: 1 - (1 - u) ** 1.55}          # runs and slows, but never stands: a shot whose second half holds still is half a shot
S = lambda move, sec, **k: (move, sec, k)
# d: which of the details (0 first, 1 second); without details a closer fill of the whole
# Before judges among real adverts the shots won that say more at their end than at their start: from a detail back to the whole (7.7 of 10, real ones 7.2 to 7.4), from high above down to the thing (7.3).
# An arc ends where the label faces us. Small arcs, sideways slides and a pull back in which only the title appears had 4 to 5.
RUNS = {
    'product': [S('reveal', 3, d=0, turn=12, up=6, fill=.7, much=44), S('crane down', 2.6, turn=-16, up=6, fill=.74, much=46), S('arc', 3, turn=-55, up=4, fill=.74, much=110), S('reveal', 2.8, d=1, turn=-10, up=5, fill=.72, much=44, way=-1)],
    'drink': [S('crane down', 2.4, turn=10, up=4, lens=75, fill=.88, much=48), S('dolly in', 2, d=0, turn=-14, up=14, lens=100, fill=.86, much=2.2), S('reveal', 2.6, d=1, turn=12, up=5, lens=85, fill=.86, much=44), S('arc', 2.4, turn=-52, up=3, fill=.78, much=104), S('reveal', 2.8, d=0, turn=0, up=4, fill=.84, much=36, way=-1)],
    'food': [S('reveal', 2.6, d=0, turn=14, up=22, fill=.8, much=40), S('crane down', 2.6, turn=-14, up=20, fill=.84, much=50), S('arc', 2.6, turn=0, up=16, fill=.8, much=100), S('top', 2.4, turn=0, fill=.86)],
    'beauty': [S('reveal', 3.4, d=0, turn=10, up=4, lens=100, fill=.72, much=36), S('arc', 3.2, turn=-42, up=4, lens=100, fill=.74, much=90), S('crane down', 3, turn=-10, up=3, lens=90, fill=.78, much=36), S('reveal', 3.2, d=1, turn=0, up=3, lens=90, fill=.76, much=30, way=-1)],
    'tech': [S('reveal', 2.8, d=0, turn=-22, up=8, lens=85, fill=.76, much=46), S('arc', 2.8, turn=-60, up=6, fill=.74, much=120), S('crane down', 2.4, turn=20, up=7, fill=.8, much=50), S('reveal', 2.8, d=1, turn=-6, up=5, fill=.78, much=40, way=-1)],
    'title': [S('pass', 1.6, d=0, turn=-24, up=2, lens=85, fill=1.1), S('boom', 1.6, d=1, turn=20, up=-4, lens=70, fill=1., much=24), S('reveal', 3, d=0, turn=0, up=0, lens=50, fill=.84, much=30)],
    'technical': [S('arc', 3.2, turn=-34, up=14, fill=.74, much=70), S('into', 2.6, d=0, turn=-20, up=16, fill=.8), S('boom', 2.6, d=1, turn=24, up=12, fill=.86, much=26), S('crane', 3, turn=-20, up=8, fill=.86)],
    'industry': [S('crane down', 3.4, turn=-30, up=10, lens=35, fill=.95), S('truck', 3, d=0, turn=20, up=8, lens=50, fill=.8), S('dolly in', 3, d=1, turn=-16, up=6, lens=50, fill=.85), S('crane', 3.6, turn=26, up=8, lens=30, fill=1.1)],
    'interior': [S('dolly in', 4, turn=0, up=2, lens=24, fill=1.5, much=1.5), S('reveal', 3.8, d=0, turn=24, up=3, lens=28, fill=1.35), S('truck', 3.6, d=1, turn=-20, up=2, lens=45, fill=.9), S('arc', 4, turn=10, up=4, lens=24, fill=1.4, much=30)],
    'exterior': [S('dolly in', 4, turn=30, up=2, lens=30, fill=1., much=1.6), S('truck', 3.8, turn=-34, up=1, lens=35, fill=.95), S('crane', 4.4, turn=22, up=3, lens=28, fill=1.05, much=30), S('arc', 4.4, turn=0, up=24, lens=32, fill=.8, much=70)],
    'vehicle': [S('arc', 2.6, turn=-40, up=3, lens=50, fill=.8, much=44), S('truck', 1.8, d=0, turn=30, up=4, lens=85, fill=1.), S('pass', 1.8, turn=70, up=4, lens=40, fill=.95), S('crane', 3, turn=-30, up=5, lens=35, fill=.85)],
    'science': [S('dolly in', 3.4, turn=-16, up=10, fill=.8, much=2.4), S('arc', 3.4, turn=10, up=8, fill=.75, much=90), S('into', 3, d=0, turn=0, up=6, fill=.85), S('dolly out', 3.2, turn=20, up=16, fill=.9, much=1.9)],
    'data': [S('crane down', 3.4, turn=-16, up=26, fill=.86), S('truck', 3, d=0, turn=12, up=20, fill=.8), S('crane', 3.4, turn=-8, up=22, fill=.95, much=24)],
    'character': [S('reveal', 2.6, d=0, turn=14, up=4, fill=.84, much=40), S('crane down', 2.4, turn=-12, up=3, fill=.86, much=44), S('arc', 2.8, turn=-46, up=2, fill=.8, much=96), S('reveal', 2.6, d=0, turn=0, up=4, fill=.84, much=36, way=-1)],
}
NAMES = {'제품': 'product', '상품': 'product', '패키지': 'product', '음료': 'drink', '음식': 'food', '뷰티': 'beauty', '화장품': 'beauty', '향수': 'beauty', '보석': 'beauty', '가전': 'tech', '전자기기': 'tech', '테크': 'tech', '로고': 'title', '제목': 'title', '오프닝': 'title',
         '기계': 'technical', '분해도': 'technical', '설비': 'industry', '공장': 'industry', '물류': 'industry', '실내': 'interior', '인테리어': 'interior', '매장': 'interior', '외관': 'exterior', '건축': 'exterior', '건물': 'exterior', '자동차': 'vehicle', '차': 'vehicle', '드론': 'vehicle', '배': 'vehicle',
         '과학': 'science', '교육': 'science', '데이터': 'data', '차트': 'data', '지도': 'data', '캐릭터': 'character', '마스코트': 'character'}


def runs(name):
    """The shots of a run as a list to change: [(move, seconds, {...}), ...]."""
    n = NAMES.get(name.strip().lower(), name.strip().lower())
    if n not in RUNS:
        raise ValueError(f'{name!r}: no such run; there are ' + ', '.join(sorted(set(NAMES) | set(RUNS))))
    return [(m, t, dict(k)) for m, t, k in RUNS[n]]


class Moves:
    def shot(self, move, thing=None, seconds=None, detail=None, turn=0, up=6, lens=70, fill=.72, place=(.5, .5), much=None, way=1, fstop=None, focus=None, to=None, ease=None, hand=0., time=None):
        """One shot with a move of the film set, laid after the one before: s.shot('crane', cup, 3, turn=-20).
        static, dolly in, dolly out, arc, orbit, truck, boom, crane, crane down, top, reveal, into, dolly zoom, rack focus, pan, pass (and their Korean names).
        turn, up, lens, fill, place as in camera(), for the picture the move arrives at. much: how far (a factor for dolly and dolly zoom, degrees for arc, orbit, boom, crane; a share of the picture for truck, pan). way: 1 or -1.
        detail: the part that reveal, into look at. to: what a rack focus goes to. hand: the operator's hand, .5 calm, 2 running. seconds left out: to the end of the film."""
        m = KOREAN.get(move, move)
        if m not in MOVES:
            raise ValueError(f'{move!r}: not a move; there are ' + ', '.join(MOVES) + ' and ' + ', '.join(KOREAN))
        thing = thing if thing is not None else getattr(self, '_subject', None) or self._own()
        t0 = time[0] if time else max([q[1] for q in self.shots if q[1] < self.seconds - 1e-6], default=0.) if seconds is not None or self.shots else 0.
        t1 = time[1] if time else min(self.seconds, t0 + seconds) if seconds is not None else self.seconds
        first, last, curve = MOVES[m](much, way)
        if t1 <= t0 + 1e-6:                                                  # a still: the picture the move arrives at
            t1, first = t0, last
        make = lambda d: self._point(d, thing, detail, turn, up, lens, fill, place)
        whole = focus if focus is not None else thing
        a, b = (detail, whole) if m == 'reveal' and detail is not None else (whole, detail) if m == 'into' and detail is not None else (whole, to if m == 'rack focus' else None)      # sharp where the picture is: on the detail while it fills it, on the whole when it stands there
        return self._ride([(t0, make(first)), (t1, make(last))], ease or curve, fstop, a, b, hand)

    def takes(self, move, thing=None, seconds=3., n=6, seed=1, width=420, draw=True, **k):
        """One shot from n places on one sheet, first, middle and last picture of each, to choose from as on a real set: T = s.takes('dolly in', can, 2.5, turn=10); then s.shot(**T[3]).
        The first is the shot as written; the others differ in side, height, lens, size, way and how far they go. Take the one whose last picture says more than its first. Nothing stays in the scene. draw=False: only the list, for the finished script: s.shot(**s.takes('dolly in', can, 2.5, turn=10, draw=False)[3])."""
        import contextlib
        import io
        import random
        from output import pixels, sheet
        if not self.seconds:
            raise ValueError('takes: for a film; a still compares with look(compare=True)')
        r, T, P = random.Random(seed), [], []
        t0 = max([q[1] for q in self.shots if q[1] < self.seconds - 1e-6], default=0.)
        t1 = min(self.seconds, t0 + seconds)
        shots, self.shots = self.shots, []
        try:
            for j in range(n):
                q = {'move': move, 'thing': thing, 'seconds': seconds, **k}
                if j:
                    q.update(turn=k.get('turn', 0) + r.choice((-1, 1)) * r.uniform(12, 48), up=max(-4, min(70, k.get('up', 6) + r.uniform(-9, 16))), lens=k.get('lens', 70) * r.choice((.6, .8, 1, 1.3)), fill=k.get('fill', .72) * r.uniform(.85, 1.15), way=r.choice((1, -1)) * k.get('way', 1))
                    if k.get('much'):
                        q['much'] = 1 + (k['much'] - 1) * r.uniform(.8, 1.5) if 1 < k['much'] < 8 else k['much'] * r.uniform(.8, 1.4)
                T.append(q)
                if not draw:
                    continue
                self.shot(**{a: b for a, b in q.items() if a != 'seconds'}, time=(t0, t1))
                with contextlib.redirect_stdout(io.StringIO()):
                    P += [pixels(self.look(at=[t], width=width, name='take')) for t in (t0 + .02, (t0 + t1) / 2, t1 - 1 / self.fps)]
                self._no_shots()
        finally:
            self._no_shots()
            self.shots = shots
        if not draw:
            return T
        path = sheet(P, self.work('takes.jpg'), cols=6)
        print(f'· {path}: takes 0 to {n - 1}, two in a row, three pictures each')
        return T

    def oner(self, points, fstop=None, focus=None, hand=0., time=None):
        """One long take without a cut through several pictures: s.oner([(0, dict(thing=logo, fill=1.2, turn=-30)), (2.5, dict(thing=dial, up=30, lens=100)), (5, dict(thing=speaker, fill=.7))]). Seconds count from the start of the take; the camera glides through every picture without stopping."""
        t0 = time[0] if time else max([q[1] for q in self.shots if q[1] < self.seconds - 1e-6], default=0.)
        points = sorted(points, key=lambda p: p[0])
        if len(points) < 2 or any(b[0] - a[0] < .05 for a, b in zip(points, points[1:])):
            raise ValueError('oner: two pictures at least, each at its own second')
        W, d = [], dict(thing=None, turn=0, up=6, lens=70, fill=.72, place=(.5, .5))
        for t, p in points:
            d = {**d, **p}
            W.append((t0 + t, self._point({}, d['thing'] if d['thing'] is not None else self._own(), None, *(d[k] for k in ('turn', 'up', 'lens', 'fill', 'place')))))
        return self._ride(W, 'line', fstop, focus if focus is not None else points[-1][1].get('thing'), None, hand)

    def run(self, name, thing=None, details=(), stretch=None, pick=None, **over):
        """A whole film in the shots of its kind: s.run('음료', can, [ring, label]). details: the parts worth a close look, best first. The run is stretched to the length of the film.
        name: 제품 음료 음식 뷰티 가전 로고 기계 설비 실내 외관 자동차 과학 데이터 캐릭터, or a list from runs() that you changed. pick=[0, 2, 4]: only these."""
        L = runs(name) if isinstance(name, str) else list(name)
        L = [L[i] for i in pick] if pick else L
        if not self.seconds:                                                 # a still has one picture: the first of the run
            L = L[:1]
        self._no_shots()                                                     # a run is the whole film: what was laid before makes way
        thing = thing if thing is not None else getattr(self, '_subject', None) or self._own()
        details = list(details) if isinstance(details, (list, tuple)) else [details]
        k = stretch or (self.seconds / sum(x[1] for x in L) if self.seconds else 1.)
        out, t = [], 0.
        for i, (move, sec, kw) in enumerate(L):
            kw, a = {**kw, **over}, t
            t = self.seconds if i == len(L) - 1 and not stretch and self.seconds else t + sec * k
            d = kw.pop('d', None)
            part = details[d % len(details)] if d is not None and details else None
            m = KOREAN.get(move, move)
            what = part if part is not None and m not in ('reveal', 'into') else thing
            if part is not None and what is part:
                kw['fill'] = min(kw.get('fill', .72), 3.6 * float(np.ptp(self.points(part), 0).max() / max(1e-9, np.ptp(self.points(thing), 0).max())))
            if d is not None and part is None:                                 # no details named: closer on the whole
                kw['fill'] = kw.get('fill', .72) * 1.5
                if m in ('reveal', 'into'):                                      # their much is degrees, that of a dolly a factor
                    kw.pop('much', None)
                    m = {'reveal': 'dolly out', 'into': 'dolly in'}[m]
            out.append(self.shot(m, what, detail=part, time=(a, t), **kw))
            print(f'· {a:.1f}-{t:.1f} s {move}' + (f' ({part.name})' if hasattr(part, 'name') else ''))
        return out

    # ---- inside ----
    def _no_shots(self):
        import bpy
        for q in self.shots:
            bpy.data.objects.remove(q[2])
        self.shots = []

    def _point(self, d, thing, detail, turn, up, lens, fill, place):
        what = detail if d.get('detail') and detail is not None else thing
        near = 1.35 if d.get('detail') and detail is None else 1.
        if detail is not None and what is detail and thing is not detail:      # not nearer than a quarter of the thing fills: a ring alone in the picture is no picture
            near = min(1., 3.6 * float(np.ptp(self.points(detail), 0).max() / max(1e-9, np.ptp(self.points(thing), 0).max())) / fill)
        top = d.get('up') == 'top'
        return dict(pts=self.points(what), up=88. if top else min(84., up + d.get('up', 0)), turn=turn + d.get('turn', 0), lens=lens * d.get('lens', 1), fill=fill * d.get('fill', 1) * near,
                    place=(place[0] + d.get('px', 0), place[1] + d.get('py', 0)))

    def _ride(self, W, curve, fstop, focus, rack, hand):
        import bpy
        for old in [q for q in self.shots if abs(q[0] - W[0][0]) < 1e-6]:      # said again: the new one counts
            self.shots.remove(old)
            bpy.data.objects.remove(old[2])
        self._flat = False
        straight = all(abs(p['up']) <= 25 for _, p in W)
        P = [self._solve(p['pts'], straight, p['lens'], p['turn'], p['up'], p['fill'], p['place']) for _, p in W]
        keys = ('turn', 'up', 'sx', 'sy', 'lens')
        V = np.array([[*(p[k] for k in keys), math.log(p['dist']), *p['c']] for p in P])
        T = [t for t, _ in W]
        g = curve if callable(curve) else CURVES.get(curve) or _ease(curve)
        cd = bpy.data.cameras.new(f'camera {len(self.shots) + 1}')
        ob = bpy.data.objects.new(cd.name, cd)
        self.scene.collection.objects.link(ob)
        A, B = self.points(focus) if focus is not None else W[-1][1]['pts'], self.points(rack) if rack is not None else None

        def at(t):
            if len(T) == 2:
                u = g(min(1., max(0., (t - T[0]) / max(1e-6, T[1] - T[0]))))
                return V[0] + (V[1] - V[0]) * u
            i = max(0, min(len(T) - 2, sum(t >= x for x in T[1:])))            # through every point without stopping, never beyond
            h = T[i + 1] - T[i]
            u = min(1., max(0., (t - T[i]) / h))
            slope = lambda j: np.zeros(V.shape[1]) if j in (0, len(T) - 1) else np.where((V[j] - V[j - 1]) * (V[j + 1] - V[j]) > 0, (V[j + 1] - V[j - 1]) / (T[j + 1] - T[j - 1]), 0.)
            a, b = slope(i) * h, slope(i + 1) * h
            return (2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * a + (3 * u ** 2 - 2 * u ** 3) * V[i + 1] + (u ** 3 - u ** 2) * b
        from mathutils import Vector
        f0, f1 = round(self.frame(T[0])), round(self.frame(T[-1]))
        shake = lambda t, k: sum(math.sin(t * w + k * 9.7 + i) * a for i, (w, a) in enumerate(((2.1, 1.), (4.7, .5), (9.3, .22))))
        for f in range(f0 - 1, f1 + 2):
            t = (f - 1) / self.fps
            v = at(t)
            q = dict(zip(keys, v[:5]), dist=math.exp(v[5]), c=Vector(v[6:9]), straight=straight, scale=1.)
            if hand:
                q['sx'], q['sy'] = q['sx'] + shake(t, 1) * .0035 * hand, q['sy'] + shake(t, 2) * .003 * hand
            self._apply(ob, q, A, fstop)
            if B is not None:
                da = cd.dof.focus_distance
                self._apply(ob, q, B, fstop)
                u = min(1., max(0., ((t - T[0]) / max(1e-6, T[-1] - T[0]) - .36) / .26))
                cd.dof.focus_distance = da + (cd.dof.focus_distance - da) * u * u * (3 - 2 * u)
            for d, path in ((ob, 'location'), (ob, 'rotation_euler'), (cd, 'shift_x'), (cd, 'shift_y'), (cd, 'lens'), (cd.dof, 'focus_distance')):
                d.keyframe_insert(path, frame=f)
        for b in _bags(ob) + _bags(cd):
            for fc in b.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = 'LINEAR'
        big = max(math.exp(x) for x in V[:, 5])
        cd.clip_start, cd.clip_end = min(math.exp(x) for x in V[:, 5]) * .01, big * 200
        self.shots = sorted(self.shots + [(T[0], T[-1], ob)], key=lambda q: q[0])
        self.scene.camera = self.shots[0][2]
        return ob

    # ---- cameras to and from Unreal (skill unreal, kit/bridge.py) ----
    def camera_in(self, path, at=(0, 0, 0), turn=0, scale=1.):
        """The cameras of an Unreal film (camera_out there) film here, so that both pictures lie exactly on each other. at, turn: where the thing stands there (cm) and where its front looks; it stands in the middle of the studio here. scale: 10 when it was built ten times as large there.
        Sets the length of the film. With s.alpha = True and s.shadow_only() the result is laid over the film from there."""
        import json
        import bpy
        from mathutils import Matrix, Vector
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        F, C = d['frames'], [*d['cuts'], len(d['frames'])]
        if abs(d['fps'] - self.fps) > 1e-3 or abs(len(F) / self.fps - self.seconds) > .6 / self.fps:
            raise ValueError(f"make the studio Studio(name, size, seconds={len(F) / d['fps']:.4f}, fps={d['fps']}): the film from there is that long")
        q, k = math.radians(turn - 90), .01 / scale
        c, s = math.cos(q), math.sin(q)

        def back(x, y, z):                                              # Unreal, left-handed -> the studio
            u, v = x * c + y * s, -x * s + y * c
            return Vector((u, -v, z))
        self._no_shots()
        self._flat = False
        if abs(d['ratio'] - self.w / self.h) > .01:
            print(f"· the film from there is {d['ratio']:.2f} : 1, this studio {self.w / self.h:.2f} : 1: they will not lie on each other")
        for a, b in zip(C, C[1:]):
            cd = bpy.data.cameras.new(f'camera {len(self.shots) + 1}')
            ob = bpy.data.objects.new(cd.name, cd)
            self.scene.collection.objects.link(ob)
            cd.sensor_width, cd.sensor_fit, cd.dof.use_dof = 36, 'HORIZONTAL', True
            cd.clip_start, cd.clip_end = .001, 5000
            last = None
            for i in range(a, b):
                r = F[i]
                p, fw, up = back(r[0] - at[0], r[1] - at[1], r[2] - at[2]) * k, back(*r[3:6]), back(*r[6:9])
                rt = fw.cross(up).normalized()
                e = Matrix((rt, up, -fw)).transposed().to_euler('XYZ', last) if last else Matrix((rt, up, -fw)).transposed().to_euler()
                last = e
                ob.location, ob.rotation_euler, cd.lens = p, e, r[9]
                cd.dof.focus_distance, cd.dof.aperture_fstop = r[10] * k, r[11] * scale
                for o, x in ((ob, 'location'), (ob, 'rotation_euler'), (cd, 'lens'), (cd.dof, 'focus_distance')):
                    o.keyframe_insert(x, frame=i + 1)
            for bag in _bags(ob) + _bags(cd):
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
            self.shots.append((a / self.fps, b / self.fps, ob))
        self.scene.camera = self.shots[0][2]
        return self

    def place_in(self, path, turn=0, power=1., hidden=True):
        """The light of a place in Unreal (sky_picture there). turn: as in camera_in, where the front of the thing looks there."""
        return self.hdri(path, power, -turn, hidden)

    def camera_out(self, path):
        """The cameras of this film for Unreal (camera_in there): the same moves round the thing in a place that exists there."""
        import json
        rows, dg = [], None
        for i in range(self.scene.frame_end):
            self.scene.frame_set(i + 1)
            cam = next((c for a, b, c in reversed(self.shots) if i / self.fps >= a - 1e-6), self.shots[0][2])
            m, cd = cam.matrix_world, cam.data
            p, fw, up = m.translation * 100, -m.col[2].to_3d(), m.col[1].to_3d()
            rows.append([round(v, 5) for v in (p.x, -p.y, p.z, fw.x, -fw.y, fw.z, up.x, -up.y, up.z, cd.lens, cd.dof.focus_distance * 100, cd.dof.aperture_fstop, cd.shift_x * 36, cd.shift_y * 36)])
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(dict(fps=self.fps, cuts=[round(a * self.fps) for a, _, _ in self.shots], ratio=self.w / self.h, frames=rows), f)
        print(f'· {path}: {len(rows)} pictures, {len(self.shots)} shots')
        return path
