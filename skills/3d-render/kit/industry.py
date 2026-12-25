"""Factory, warehouse, plant and building site. Work in metres: s = Studio('물류', '16:9', seconds=10, unit='m').

    from industry import Robot, conveyor, carton, pallet, rack, hall, fence, amr, pipe, flange, tank, crane, ride

Things run along x, their front looks to -y; `at` is where they stand."""
import math
import random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
from motion import ease as _ease
from spaces import board, merge, once, panel, _done

DARK = 'plastic matt #26292D'
PAINT = 'plastic matt #ECEDEE'


# ---- things that travel ------------------------------------------------------------------------------------------------
def ride(s, ob, points, ease='even', turn=None):
    """A thing travels by the clock: points = [(second, (x, y, z)), ...], same place twice = it waits there. A third entry is its direction in degrees.
    Starts soft and stops soft at every wait, keeps its speed through the points between."""
    ts = [p[0] for p in points]
    ps = [Vector(p[1]) for p in points]
    an = [p[2] if len(p) > 2 else None for p in points]
    runs, i = [], 0                                                    # stretches between two waits are one movement
    while i < len(ps) - 1:
        if (ps[i + 1] - ps[i]).length < 1e-6:
            runs.append((i, i + 1))
            i += 1
            continue
        j = i + 1
        while j < len(ps) - 1 and (ps[j + 1] - ps[j]).length > 1e-6:
            j += 1
        runs.append((i, j))
        i = j

    def where(t):
        if t <= ts[0]:
            return ps[0], 0, 0.
        for a, b in runs:
            if t < ts[b]:
                k = (t - ts[a]) / (ts[b] - ts[a])
                k = _ease(ease)(k) if b > a + 1 or an[a] is None else _ease(ease)(k)
                u = ts[a] + k * (ts[b] - ts[a])
                for q in range(a, b):
                    if u <= ts[q + 1]:
                        f = (u - ts[q]) / (ts[q + 1] - ts[q])
                        return ps[q].lerp(ps[q + 1], f), q, f
        return ps[-1], len(ps) - 1, 0.
    s.follow(ob, 'location', lambda t: where(t)[0] * s.u)
    if any(a is not None for a in an):
        full = [a if a is not None else 0 for a in an]

        def spin(t):
            _, q, f = where(t)
            a = full[q] + ((full[min(q + 1, len(full) - 1)] - full[q] + 180) % 360 - 180) * _ease('even')(f)
            return (0, 0, math.radians(a))
        s.follow(ob, 'rotation_euler', spin)
    return ob


def stream(s, make, path, gap=1.2, speed=.5, z=0., turn=True, start=0.):
    """Goods flowing without end along a path [(x, y), (x, y, z) ...]: make(i) gives the i-th thing (use s.copy or carton(), equal ones share memory). They come at the first point and go at the last: hide both ends
    (a wall, a machine, a lorry). In a film whose seconds x speed is a whole number of gaps the loop has no jump. Returns the things."""
    P = [Vector((*p, z)) if len(p) == 2 else Vector(p) for p in path]
    P = [Vector(q) for q in (run(P, .35) if len(P) > 2 else P)]
    way = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(P, P[1:])])])
    co, L = np.array(P), way[-1]
    n = int(L // gap)
    L = n * gap                                                        # so that the last follows the first at the same distance
    out = []
    for i in range(n):
        o = make(i)
        base = o.rotation_euler.z
        u = lambda t, i=i: (start + i * gap + t * speed) % L

        def where(t, u=u):
            return Vector([np.interp(u(t), way, co[:, k]) for k in range(3)]) * s.u

        def way_turn(t, u=u, base=base):
            a, b = [Vector([np.interp(max(0, min(L, u(t) + d)), way, co[:, k]) for k in range(3)]) for d in (-.02, .02)]
            return (0, 0, base + math.atan2(b.y - a.y, b.x - a.x))
        if s.seconds:
            s.follow(o, 'location', where)
            if turn and len(path) > 2:
                s.follow(o, 'rotation_euler', way_turn)
            step = speed / s.fps * 1.01
            for q in s.tree(o):
                s.follow(q, 'hide_render', lambda t, u=u: u(t) < step or u(t) > L - step)      # not seen while it goes back to the start
        o.location = where(0)
        o.rotation_euler.z = way_turn(0)[2] if turn else base
        out.append(o)
    return out


# ---- robot --------------------------------------------------------------------------------------------------------------
def _link(r1, r2, L, n=40):
    """Outline round two circles at distance L: the shape of a robot's arm."""
    a = math.asin((r1 - r2) / L)
    math.pi / 2 - a
    p = [(r2 * math.cos(t), L + r2 * math.sin(t)) for t in np.linspace(a, math.pi - a, n)]
    return p + [(r1 * math.cos(t), r1 * math.sin(t)) for t in np.linspace(math.pi - a, 2 * math.pi + a, n)]


class Robot:
    """An industrial arm with six axes, about 2.6 m reach at size 1, that really reaches for what you tell it (joint angles are solved).

        r = Robot(s, (0, 0, 0), color='#F2F2F0', brand='한라로보틱스')
        r.go([(0, (1.4, 0, 1.2), 0), (1, (1.4, 0, .8), 0), ...])      second, place of the tool's face, its direction in degrees; the tool looks down
        r.pick_place([(box, (x, y, top), (x, y, top), yaw), ...], start=.5, every=2.4)

    tool: vacuum (cartons), gripper (parts), or your own object built downwards from z = 0."""
    A, B, SX, SZ = 1.05, 1.18, .34, .82

    def __init__(self, s, at=(0, 0, 0), turn=0, size=1., color='#F0F0EE', accent='#E8501E', dark='#2B2E32', brand=None, tool='vacuum', foot=.0):
        self.s, self.at, self.size, self.base_turn, self.foot = s, Vector(at), size, turn, foot
        P, D, M = f'plastic gloss {color}', f'plastic matt {dark}', 'aluminium satin #B9BCBF'
        P = s.mat(P, Roughness=.3)
        AC = f'plastic matt {accent}'

        def side(ob, x, y, z):                                        # plate built flat -> standing in the x-z plane, thickness along y, centred
            ob.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
            s.deps()
            ys = [v.co.y for v in ob.data.vertices]
            ob.data.transform(Matrix.Translation((0, -(min(ys) + max(ys)) / 2, 0)))
            ob.location = Vector((x, y, z)) * s.u
            return ob
        ax = lambda name, d, l, x, y, z, m, e=.012: side(s.cyl(name, d, l, edge=e, mat=m), x, y, z)      # cylinder along y
        E = lambda name, p: self._empty(name, p)
        base = E('로봇', (0, 0, 0))
        fix = []
        if foot:
            fix += [s.box('받침대', .62, .62, .03, edge=.004, mat=D), s.box('받침대', .46, .46, foot - .06, (0, 0, .03), r=.03, edge=.004, mat=D), s.box('받침대', .62, .62, .03, (0, 0, foot - .03), edge=.004, mat=D)]
        fix += [s.box('바닥판', .60, .60, .035, (0, 0, foot), r=.05, edge=.006, mat=D),
                s.lathe('몸통', [(0, .035), (.27, .035, .02), (.265, .12, .06), (.235, .20, .05), (.235, .335, .012), (0, .335)], (0, 0, foot), P),
                s.box('커넥터', .16, .22, .15, (-.27, 0, foot + .06), edge=.012, mat=D)]
        for a in range(4):
            t = math.radians(45 + 90 * a)
            fix.append(s.cyl('앵커', .034, .03, (.33 * math.cos(t), .33 * math.sin(t), foot + .035), edge=.003, mat='steel satin'))
        # axis 1: turret
        j1 = E('1축', (0, 0, foot))
        z0, S = .335, self
        tur = [s.cyl('회전링', .50, .05, (0, 0, z0), edge=.008, mat=D),
               s.loft('터렛', [(z0 + .05, .50, .48, 3.0, 0, 0), (z0 + .12, .54, .48, 3.4, .03, 0), (z0 + .24, .60, .44, 4, .10, 0), (z0 + .33, .56, .40, 4, .16, 0), (z0 + .37, .46, .34, 4, .17, 0)], mat=P, smooth=True),
               side(s.plate('어깨 판', _link(.25, .215, .30), .11, mat=P, edge=.02), S.SX * .52, .20, S.SZ - .30),
               ax('어깨', .40, .16, S.SX, .16, S.SZ, P, .03), ax('어깨 커버', .33, .02, S.SX, .25, S.SZ, D, .005),
               ax('2축 모터', .20, .24, S.SX, .38, S.SZ, D, .015), ax('2축 모터 캡', .205, .05, S.SX, .48, S.SZ, AC, .012),
               s.cyl('1축 모터', .19, .30, (-.13, -.02, z0 + .28), edge=.015, mat=D), s.cyl('1축 모터 캡', .195, .05, (-.13, -.02, z0 + .55), edge=.012, mat=AC)]
        tur[2].rotation_euler.y = math.radians(30)
        tur[2].location = Vector((.17, .20, S.SZ - .26)) * s.u
        # axis 2: lower arm, upright at rest
        j2 = E('2축', (S.SX, 0, S.SZ + foot))
        low = [side(s.plate('하완', _link(.205, .155, S.A), .15, mat=P, edge=.035), 0, -.02, 0), ax('하완 축', .30, .20, 0, -.02, 0, D, .01), ax('하완 커버', .26, .22, 0, -.02, 0, P, .02),
               side(s.plate('하완 홈', _link(.09, .065, S.A * .56), .158, mat=D, edge=.004), 0, -.02, S.A * .22)]
        # axis 3 with the upper arm lying forward at rest
        j3 = E('3축', (S.SX, 0, S.SZ + S.A + foot))
        up = [ax('팔꿈치', .33, .28, 0, .02, 0, P, .03), ax('3축 모터', .17, .17, 0, .235, 0, D, .015), ax('3축 모터 캡', .175, .04, 0, .32, 0, AC, .01),
              ax('팔꿈치 커버', .26, .02, 0, -.13, 0, D, .005)]
        arm = s.loft('상완', [(-.30, .20, .22, 5), (-.27, .25, .27, 5), (.0, .30, .27, 5), (.12, .27, .25, 4), (.22, .19, .20, 3), (.75, .155, .17, 2.6), (.92, .15, .165, 2.6), (.94, .14, .155, 2.6)], (0, 0, .06), P)
        self._lay(arm)
        arm.location = Vector((0, 0, .06)) * s.u
        up += [arm]
        for y in (-.075, .075):
            m = s.cyl('손목 모터', .115, .17, edge=.01, mat=D)
            self._lay(m)
            m.location = Vector((-.45, y, .06)) * s.u
            up.append(m)
        up += [ax('손목 포크', .17, .235, S.B, 0, 0, P, .025)]
        ring = s.lathe('4축', [(.092, 0), (.10, .01), (.10, .06), (.092, .07)], mat=D)
        self._lay(ring)
        ring.location = Vector((.93, 0, .055)) * s.u
        fork = s.loft('손목', [(0, .16, .17, 3), (.10, .165, .20, 3.4), (.20, .165, .225, 4), (.25, .15, .21, 4)], mat=P)
        self._lay(fork)
        fork.location = Vector((.96, 0, .025)) * s.u
        up += [ring, fork]
        hose = [(-.33, -.17, .10), (-.05, -.235, .19), (.30, -.17, .19), (.62, -.12, .17), (.90, -.13, .16), (1.06, -.155, .08)]
        up += [s.tube('케이블', [(x, y, z) for x, y, z in hose], .036, mat='rubber #1B1C1E'), *[s.box('클램프', .035, .06, .075, (x, -.115, .115), edge=.005, mat=D) for x in (.42, .80)]]
        # axis 5 and 6
        j5 = E('5축', (S.SX + S.B, 0, S.SZ + S.A + foot))
        wr = [ax('5축', .145, .17, 0, 0, 0, D, .02)]
        nose = s.lathe('플랜지', [(0, 0), (.072, 0), (.072, .10, .01), (.055, .11), (.055, .135, .004), (0, .135)], mat=M)
        self._lay(nose)
        wr.append(nose)
        j6 = E('6축', (S.SX + S.B + .135, 0, S.SZ + S.A + foot))
        self.joints = [j1, j2, j3, j5, j6]
        for p, kids in ((base, [*fix, j1]), (j1, [*tur, j2]), (j2, [*low, j3]), (j3, [*up, j5]), (j5, [*wr, j6])):
            s.deps()
            for o in kids:
                if o in (j1, j2, j3, j5, j6):                          # parts are built around their own joint already
                    o.location = o.matrix_world.translation - p.matrix_world.translation
                o.parent, o.matrix_parent_inverse = p, Matrix()
        self.obj, self.tool_len = base, .135
        if brand:
            t = s.text(brand, .085, .002, 'Bold', mat=f'plastic matt {dark}', edge=.0002)
            t.parent, t.matrix_parent_inverse = j3, Matrix()
            t.location, t.rotation_euler = Vector((.50, -.102, .015)) * s.u, (0, 0, 0)
        if tool == 'vacuum':
            tool = self.vacuum()
        elif tool == 'gripper':
            tool = self.gripper()
        if tool is not None:
            s.deps()
            self.tool_len += -s.bounds(tool)[0][2]
            tool.parent, tool.matrix_parent_inverse = j6, Matrix()
            tool.location, tool.rotation_euler = (0, 0, 0), (0, -math.pi / 2, 0)      # the tool's z looks back along the flange
        base.scale = (size,) * 3
        s.put(base, at, turn)
        self._path = None

    def _empty(self, name, p):
        e = bpy.data.objects.new(name, None)
        self.s.scene.collection.objects.link(e)
        e.empty_display_size, e.location = .1, Vector(p) * self.s.u
        return e

    def _lay(self, ob):
        """Built along z -> along x."""
        ob.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y'))

    def vacuum(self, w=.42, d=.32):
        """Gripper with suction cups under a frame."""
        s = self.s
        p = [s.cyl('어댑터', .12, .05, (0, 0, -.05), mat='aluminium satin'), s.box('판', w, d, .022, (0, 0, -.072), r=.02, edge=.003, mat='aluminium satin #C9CCCE'), s.box('밸브', .16, .10, .07, (.09, 0, -.05), edge=.006, mat='plastic matt #2B2E32'),
             s.box('프로파일', w, .04, .04, (0, -d / 2 + .05, -.112), edge=.003, mat='aluminium satin'), s.box('프로파일', w, .04, .04, (0, d / 2 - .05, -.112), edge=.003, mat='aluminium satin')]
        cup = s.lathe('컵', [(.006, .055), (.010, .050), (.010, .035), (.022, .030), (.014, .022), (.024, .014), (.015, .008), (.030, 0), (.026, 0), (.006, .012)], mat='rubber #C2411C')
        for i, (x, y) in enumerate([(x, y) for x in np.linspace(-w / 2 + .05, w / 2 - .05, 4) for y in (-d / 2 + .05, d / 2 - .05)]):
            c = cup if i == 0 else s.copy(cup)
            p.append(s.put(c, (x, y, -.167)))
        return s.group('진공 그리퍼', *p, at=(0, 0, 0))

    def gripper(self, open_=.12):
        s = self.s
        p = [s.cyl('어댑터', .12, .04, (0, 0, -.04), mat='aluminium satin'), s.box('몸통', .20, .12, .12, (0, 0, -.16), r=.02, edge=.006, mat='plastic matt #2B2E32')]
        for k in (-1, 1):
            p += [s.box('손가락', .03, .06, .05, (k * (open_ / 2 + .035), 0, -.20), edge=.004, mat='aluminium satin'), s.box('손가락', .018, .05, .16, (k * (open_ / 2 + .012), 0, -.33), edge=.004, mat='steel satin')]
        return s.group('그리퍼', *p, at=(0, 0, 0))

    def solve(self, p, yaw=0.):
        """Joint angles for the tool's face at a point (studio units), looking down."""
        a = math.radians(self.base_turn)
        v = (Vector(p) - self.at) / self.size
        x, y = v.x * math.cos(a) + v.y * math.sin(a), -v.x * math.sin(a) + v.y * math.cos(a)
        q1 = math.atan2(y, x)
        r, z = math.hypot(x, y) - self.SX, v.z - self.foot + self.tool_len - self.SZ
        d = min(math.hypot(r, z), (self.A + self.B) * .9995)
        al = math.atan2(z, r)
        be = math.acos(max(-1, min(1, (self.A ** 2 + d * d - self.B ** 2) / (2 * self.A * d))))
        t2 = math.pi / 2 - (al + be)
        ex, ez = self.A * math.sin(t2), self.A * math.cos(t2)
        ph = -math.atan2(d * math.sin(al) - ez, d * math.cos(al) - ex)
        return q1, t2, ph - t2, math.pi / 2 - ph, math.radians(yaw - self.base_turn) - q1

    def _drive(self, fn):
        cache = {}

        def q(t):
            k = round(t, 6)
            if k not in cache:
                cache[k] = self.solve(*fn(t))
            return cache[k]
        j1, j2, j3, j5, j6 = self.joints
        for o, f in ((j1, lambda t: (0, 0, q(t)[0])), (j2, lambda t: (0, q(t)[1], 0)), (j3, lambda t: (0, q(t)[2], 0)), (j5, lambda t: (0, q(t)[3], 0)), (j6, lambda t: (-q(t)[4], 0, 0))):
            self.s.follow(o, 'rotation_euler', f)
        self.tool_at = fn
        return self

    def pose(self, p, yaw=0.):
        """Stand still like this (still pictures)."""
        for o, a, ax in zip(self.joints, self.solve(p, yaw), 'zyyyx'):
            setattr(o.rotation_euler, ax, a if ax != 'x' else -a)
        return self

    def go(self, points):
        """[(second, (x, y, z), yaw), ...]: the tool passes every point on a soft line."""
        ts = [p[0] for p in points]
        ps = [(*p[1], p[2] if len(p) > 2 else 0.) for p in points]

        def fn(t):
            i = max(0, min(len(ts) - 2, int(np.searchsorted(ts, t) - 1)))
            k = _ease('even')((t - ts[i]) / (ts[i + 1] - ts[i]))
            q = self._between(ps[i], ps[i + 1], k)
            return q[:3], q[3]
        return self._drive(fn)

    def _between(self, a, b, k):
        """Round the robot, never through it."""
        ax, ay, bx, by = a[0] - self.at.x, a[1] - self.at.y, b[0] - self.at.x, b[1] - self.at.y
        ta, tb = math.atan2(ay, ax), math.atan2(by, bx)
        tb = ta + ((tb - ta + math.pi) % (2 * math.pi) - math.pi)
        r, t = math.hypot(ax, ay) * (1 - k) + math.hypot(bx, by) * k, ta + (tb - ta) * k
        return (self.at.x + r * math.cos(t), self.at.y + r * math.sin(t), a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k)

    def pick_place(self, jobs, start=0., every=2.4, lift=.35, home=None):
        """jobs = [(thing, top of it where it waits (x, y, z), top of it where it goes, yaw there), ...], one every `every` seconds.
        The things hang on the tool from grip to release; before that they may ride a conveyor (give them ride() first, ending at the pick point). Returns [(grip, release) seconds]."""
        s, T, times = self.s, every, []
        k_grip, k_go, k_put, k_off = .08, .13, .62, .67                 # shares of one cycle

        def fn(t):
            i = min(len(jobs) - 1, max(0, int((t - start) // T)))
            u = (t - start) / T - i
            ob, a, b, yaw = jobs[i]
            nxt = jobs[i + 1][1] if i + 1 < len(jobs) else (home or jobs[i][1])
            A, B, N = (*a, 0.), (*b, yaw), (*nxt, 0.)
            E = _ease('even')
            hop = lambda k: min(E(min(1, k / .30)), E(min(1, (1 - k) / .28)))      # straight up, over, straight down between the neighbours
            if u < 0:                                                   # before the first grip: waits above, then comes down
                k = _ease('even')(min(1, max(0, 1 + u * T / .7)))
                return (a[0], a[1], a[2] + lift * (1 - k)), 0.
            if u < k_go:
                return a, 0.
            if u < k_put:
                k = (u - k_go) / (k_put - k_go)
                q = self._between(A, B, E(min(1, max(0, (k - .10) / .66))))
                return (q[0], q[1], q[2] + lift * hop(k)), q[3]
            if u < k_off:
                return b, yaw
            if u >= 1 and not home and i == len(jobs) - 1:
                return (N[0], N[1], N[2] + lift), 0.
            k = min(1, (u - k_off) / (1 - k_off))
            q = self._between(B, N, E(min(1, max(0, (k - .10) / .66))))
            last = i == len(jobs) - 1
            return (q[0], q[1], q[2] + lift * (hop(k) if not last or k < .5 else 1)), q[3]
        self._drive(fn)
        for i, (ob, a, b, yaw) in enumerate(jobs):
            t0, t1 = start + (i + k_grip) * T, start + (i + k_put) * T
            times.append((t0, t1))
            s.deps()
            h = s.size(ob)[2]
            old = s._keys.pop((ob, 'location'), [])

            def place(t, t0=t0, t1=t1, h=h, a=a, b=b, old=old, i=i):
                if t < t0:
                    return old[-1][1](t) if old else (Vector(a) - Vector((0, 0, h))) * s.u
                p = b if t >= t1 else fn(min(t, t1))[0]
                return (Vector(p) - Vector((0, 0, h))) * s.u
            s.follow(ob, 'location', place)
            base = ob.rotation_euler.z
            s.follow(ob, 'rotation_euler', lambda t, t0=t0, t1=t1, yaw=yaw: (0, 0, base + math.radians(0 if t < t0 else yaw if t >= t1 else fn(t)[1])))
        return times


# ---- moving goods ------------------------------------------------------------------------------------------------------
def carton(s, w=.40, d=.30, h=.28, at=(0, 0, 0), turn=0, mat='cardboard', label=True, tape='#D8C08F', name='상자', logo=None):
    """Closed box with tape, seam and a shipping label. The same sizes share one mesh. logo: a word printed on the front."""
    def make():
        p = [s.box(name, w, d, h, edge=min(.004, h * .02), mat=mat)]
        seam = s.box('이음', w * .985, .0016, .0012, (0, 0, h - .0008), edge=0, mat='plastic matt #4A3624')
        tp = [s.box('테이프', w + .0012, .048, .0008, (0, 0, h - .0002), edge=0, mat=f'plastic gloss {tape}')]
        tp += [s.box('테이프', .0008, .048, h * .22, (x, 0, h * .78), edge=0, mat=f'plastic gloss {tape}') for x in (-w / 2 - .0003, w / 2 + .0003)]
        p += [seam, *tp]
        if label:
            lw, lh = min(.14, w * .42), min(.095, h * .42)
            p.append(s.box('송장', lw, .0008, lh, (w / 2 - lw / 2 - .035, -d / 2 - .0002, h - lh - .035), edge=0, mat='paper coated #F7F7F4'))
            x = w / 2 - lw - .035 + .01
            rnd = random.Random(5)
            while x < w / 2 - .05:
                b = rnd.choice((.0016, .003, .0045))
                p.append(s.box('바코드', b, .0004, lh * .42, (x, -d / 2 - .0008, h - .035 - lh * .55), edge=0, mat='flat #161616'))
                x += b + rnd.choice((.002, .0035))
            p += [s.box('글', lw * q, .0004, .005, (w / 2 - .035 - lw + .01 + lw * q / 2, -d / 2 - .0008, h - lh - .035 + z), edge=0, mat='flat #3A3A3A') for q, z in ((.7, lh * .28), (.5, lh * .16))]
        if logo:
            p.append(s.text(logo, h * .2, .0006, 'Bold', (-w / 2 + .04, -d / 2 - .0004, .05), 'plastic matt #3A2A1C', 'left', edge=.0001))
        return s.group(name, *p, at=(0, 0, 0))
    return once(s, ('carton', w, d, h, mat, label, tape, logo), make, name, at, turn)


def pallet(s, at=(0, 0, 0), turn=0, w=1.1, d=1.1, mat='plywood #C9A878', name='파렛트'):
    """T11 (1100 x 1100 x 144); w=1.2, d=.8 for the European one."""
    def make():
        p = [board(s, (w, .10, .022), (0, y, .122), mat, edge=.002) for y in np.linspace(-d / 2 + .05, d / 2 - .05, 7)]
        p += [board(s, (.10, d, .022), (x, 0, .10), mat, edge=.002) for x in (-w / 2 + .05, 0, w / 2 - .05)]
        p += [board(s, (.10, .13, .078), (x, y, .022), mat, edge=.002) for x in (-w / 2 + .05, 0, w / 2 - .05) for y in (-d / 2 + .065, 0, d / 2 - .065)]
        p += [board(s, (w, .10, .022), (0, y, 0), mat, edge=.002) for y in (-d / 2 + .05, 0, d / 2 - .05)]
        return s.group(name, *p, at=(0, 0, 0))
    return once(s, ('pallet', w, d, mat), make, name, at, turn)


def conveyor(s, length, width=.5, height=.75, at=(0, 0, 0), turn=0, kind='roller', speed=.5, color='#E9EBEC', accent=None, legs=True, name='컨베이어'):
    """From x = 0 to `length`, top at `height`. kind: roller or belt. The rollers turn (and the belt's seam runs) at `speed` metres a second in a film; let the goods ride() with the same speed."""
    p, n = [], max(1, round(length / 1.8))
    side = f'plastic matt {color}'
    for y in (-width / 2 - .03, width / 2 + .03):
        p.append(s.box('측판', length, .035, .14, (length / 2, y, height - .115), edge=.004, mat=side))
        p.append(s.box('레일', length, .018, .035, (length / 2, y * 1.02, height + .045), r=0, edge=.005, mat=f'plastic matt {accent}' if accent else 'aluminium satin'))
        p += [s.box('브래킷', .02, .012, .06, (x, y * 1.03, height - .01), edge=.002, mat='aluminium satin') for x in np.arange(.3, length, .9)]
    if kind == 'roller':
        first = s.cyl('롤러', .05, width + .02, edge=.002, mat='steel satin')
        first.data.transform(Matrix.Translation((0, 0, -(width + .02) / 2 * s.u)))
        xs = np.arange(.05, length, .083)
        for i, x in enumerate(xs):
            o = first if i == 0 else s.copy(first)
            s.put(o, (x, 0, height - .025), (90, 0, 0))
            p.append(o)
            if s.seconds and speed:
                s.follow(o, 'rotation_euler', lambda t: (math.pi / 2, t * speed / .025, 0))
    else:
        p += [s.box('벨트', length - .02, width, .012, (length / 2, 0, height - .012), edge=.003, mat='rubber #2A2C2F'), s.box('벨트 밑', length - .06, width - .02, .05, (length / 2, 0, height - .075), edge=.01, mat='rubber #1F2123')]
        if s.seconds and speed:
            for i in range(max(1, round(length / 1.6))):
                b = s.box('이음매', .012, width - .02, .002, (0, 0, height - .0006), edge=0, mat='rubber #3B3E42')
                gap = length / max(1, round(length / 1.6))
                s.follow(b, 'location', lambda t, i=i: Vector((.02 + (i * gap + t * speed) % (length - .04), 0, 0)) * s.u)
                p.append(b)
    if legs:
        for x in np.linspace(.18, length - .18, n + 1):
            p += [s.box('다리', .05, .05, height - .10, (x, y, 0), edge=.004, mat=side) for y in (-width / 2 - .02, width / 2 + .02)]
            p += [s.box('가로대', .04, width, .04, (x, 0, height * .28), edge=.004, mat=side)] + [s.cyl('발', .08, .012, (x, y, 0), mat=DARK) for y in (-width / 2 - .02, width / 2 + .02)]
        m = s.box('구동 모터', .30, .18, .16, (length * .5, -width / 2 - .13, height - .30), edge=.012, mat=DARK)
        p.append(m)
    return _done(s, name, p, at, turn)


def rack(s, bays=3, levels=4, at=(0, 0, 0), turn=0, w=2.7, d=1.0, h=1.6, post='#24507A', beam='#E8752A', load=.85, seed=1, goods=None, name='랙'):
    """Pallet rack from x = 0. load = share of the places that are full. goods: a function (at) -> your own load, else pallets with cartons."""
    rnd, p = random.Random(seed), []
    H = h * levels + .25
    P, B = f'plastic matt {post}', f'plastic matt {beam}'
    one = None
    for i in range(bays + 1):
        fr = []
        if one is None:
            for y in (-d / 2 + .04, d / 2 - .04):
                fr += [s.box('기둥', .09, .07, H, (0, y, 0), edge=.004, mat=P), s.box('바닥판', .14, .13, .01, (0, y, 0), edge=.002, mat=P)]
            zz = np.arange(.25, H - .2, .62)
            for k, z in enumerate(zz[:-1]):
                a, b = (0, -d / 2 + .05, z), (0, d / 2 - .05, z + .62)
                fr.append(s.tube('브레이스', [a, b] if k % 2 else [(0, d / 2 - .05, z), (0, -d / 2 + .05, z + .62)], .03, mat=P, smooth=False))
            one = s.group('프레임', *fr, at=(0, 0, 0))
            p.append(one)
        else:
            p.append(s.copy(one, (i * w, 0, 0)))
    bm = None
    for i in range(bays):
        for k in range(1, levels):
            for y in (-d / 2 + .03, d / 2 - .03):
                if bm is None:
                    bm = s.box('빔', w - .09, .045, .11, edge=.004, mat=B)
                    o = bm
                else:
                    o = s.copy(bm)
                p.append(s.put(o, (i * w + w / 2, y, k * h - .11 + .1)))
    stacks = []
    for i in range(bays):
        for k in range(levels):
            for x in (-w / 4 - .02, w / 4 + .02):
                if rnd.random() > load:
                    continue
                at_ = (i * w + w / 2 + x, 0, k * h + (.1 if k else 0))
                if goods:
                    p.append(goods(at_))
                elif len(stacks) < 5:
                    stacks.append(_stack(s, len(stacks), min(d, 1.1), h - .42))
                    p.append(s.put(stacks[-1], at_))
                else:
                    p.append(s.put(s.copy(rnd.choice(stacks)), at_, rnd.choice((0, 180))))
    return _done(s, name, p, at, turn)


def _stack(s, seed, side, top):
    """A loaded pallet."""
    rnd = random.Random(seed)
    c = ('cardboard', 'cardboard #C79F72', 'cardboard #E8E2D6', 'cardboard #B78B5E')[seed % 4]
    nx, ny = ((3, 2), (2, 2), (3, 3), (2, 3), (4, 3))[seed % 5]
    hh = (.30, .38, .24, .34, .27)[seed % 5]
    rows = max(1, min(int((top - .15) / hh), rnd.randint(2, 4)))
    w = min(1.06, side + .06)
    p = [pallet(s, w=min(1.1, side + .1), d=min(1.1, side + .1))]
    for k in range(rows):
        for i in range(nx):
            for j in range(ny):
                if k == rows - 1 and rnd.random() < .22:
                    continue
                p.append(carton(s, w / nx - .012, w / ny - .012, hh - .004, (-w / 2 + w / nx * (i + .5) + rnd.uniform(-.004, .004), -w / 2 + w / ny * (j + .5), .146 + k * hh), rnd.uniform(-1, 1), c, label=j == 0))
    return merge(s, s.group('적재 파렛트', *p, at=(0, 0, 0)))


def amr(s, at=(0, 0, 0), turn=0, color='#EDEEF0', accent='#19A7CE', w=1.0, d=.72, h=.27, name='AMR'):
    """Flat transport robot, front to +x."""
    p = [s.box('몸체', w, d, h - .07, (0, 0, .05), r=.12, edge=.028, mat=s.mat(f'plastic gloss {color}', Roughness=.28)), s.box('하부', w - .05, d - .05, .05, (0, 0, .02), r=.1, edge=.008, mat=DARK),
         s.box('라이트', w + .003, d + .003, .012, (0, 0, .115), r=.12, edge=.002, mat=f'glow {accent} x2.5'), s.box('상판', w * .82, d * .84, .03, (0, 0, h - .03), r=.04, edge=.006, mat='rubber #2B2D30'),
         s.cyl('라이다', .11, .05, (w / 2 - .12, 0, h - .02), edge=.01, mat='plastic gloss #111214'), s.cyl('비상정지', .035, .03, (-w / 2 + .10, d / 2 - .09, h - .02), edge=.008, mat='plastic gloss #D62A20')]
    return _done(s, name, p, at, turn)


# ---- the hall ------------------------------------------------------------------------------------------------------------
def hall(s, w=30, d=22, h=8, floor='#8FA39B', walls='#E4E7E8', bays=5, light=1., back=0, columns=True):
    """Factory or warehouse: shining painted floor, columns, roof beams and rows of lamps. It runs from x = -w/2..w/2 and y = -d+back..back+... behind the scene; the viewer stands inside. Brings its own light."""
    fl = s.mat(f'concrete {floor}', Coat_Weight=.55, Coat_Roughness=.16, Coat_IOR=1.45)
    y0, y1 = back - d, back
    p = [s.mesh('바닥', [(-w / 2, y0, 0), (w / 2, y0, 0), (w / 2, y1, 0), (-w / 2, y1, 0)], [(0, 1, 2, 3)], fl, smooth=0)]
    W = f'plastic matt {walls}'
    # wall of profiled sheet
    xs = np.arange(-w / 2, w / 2, .30)
    v = [(x, y1 + dy, z) for q in xs for x, dy in ((q, 0), (q + .20, 0), (q + .225, .035), (q + .275, .035)) for z in (1.1, h)]
    n = len(v) // 2
    p.append(s.mesh('벽', v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], W, smooth=0))
    p.append(s.box('벽 하부', w, .14, 1.1, (0, y1 + .05, 0), edge=.01, mat=f'concrete {walls}'))
    for x in (-w / 2, w / 2):
        p.append(s.box('옆벽', .1, d, h, (x, (y0 + y1) / 2, 0), edge=.01, mat=W))
    st = 'plastic matt #C9CDD0'
    if columns:
        for x in np.linspace(-w / 2, w / 2, bays + 1)[1:-1]:
            p += [s.box('기둥', .30, .02, h, (x, y1 - .20 + dy, 0), edge=.002, mat=st) for dy in (-.13, .13)] + [s.box('기둥', .02, .26, h, (x, y1 - .20, 0), edge=.002, mat=st), s.box('기둥 보호', .36, .36, 1.1, (x, y1 - .20, 0), edge=.02, mat='plastic matt #F2B705')]
    for x in np.linspace(-w / 2, w / 2, bays + 1):                       # beams
        p += [s.box('지붕보', .22, d, .03, (x, (y0 + y1) / 2, h - .9 + z), edge=.002, mat=st) for z in (0, .5)] + [s.box('지붕보', .02, d, .5, (x, (y0 + y1) / 2, h - .9), edge=.002, mat=st)]
    p.append(s.box('지붕', w, d, .05, (0, (y0 + y1) / 2, h), edge=.005, mat='plastic matt #DDE0E2'))
    p += [s.box('퍼린', w, .07, .18, (0, y, h - .22), edge=.003, mat=st) for y in np.arange(y0 + .8, y1, 1.6)]
    nx, ny = max(2, bays), max(2, int(d / 4))
    for i in range(nx):
        for j in range(ny):
            x, y = -w / 2 + w * (i + .5) / nx, y0 + d * (j + .5) / ny
            o = s.box('조명', .22, 1.5, .05, (x, y, h - 1.2), edge=.01, mat='glow #F4F8FF x7')
            o.visible_diffuse = False
            p.append(o)
    for j in range(ny):                                                 # the light of one row of lamps is one long panel: quick to render
        y = y0 + d * (j + .5) / ny
        panel(s, f'hall {j}', (0, y, h - 1.22), (0, y, 0), (w * .9, 1.4), 260 * light * (h / 8) ** 2 * (w * d / ny / 24), (.95, .98, 1))
    s.world('#DCE6F0', .10 * light)
    s.stage_parts += p
    s.tone('film', .3)
    return p


def fence(s, points, h=1.9, color='#22262A', post='#F2B705', name='안전 펜스', gap=1.25):
    """Safety fence of wire mesh along points [(x, y), ...]."""
    p = []
    wire = f'plastic matt {color}'
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        n = max(1, round(L / gap))
        for i in range(n + 1):
            q = a.lerp(b, i / n)
            p += [s.box('포스트', .06, .06, h + .05, (q.x, q.y, 0), edge=.004, mat=f'plastic matt {post}'), s.box('발판', .14, .14, .01, (q.x, q.y, 0), edge=.002, mat=f'plastic matt {post}')]
        segs, m = [], int(L / .05)
        d = (b - a) / L
        P = lambda x, z: (a.x + d.x * x, a.y + d.y * x, z)
        segs += [(P(i * L / m, .15), P(i * L / m, h), .0018, .0018) for i in range(m + 1)]
        segs += [(P(0, z), P(L, z), .0022, .0022) for z in np.arange(.15, h + .01, .25)]
        from spaces import _branches
        p.append(_branches(s, '철망', segs, wire, 5))
        for z in (.15, h):
            p.append(s.tube('테두리', [P(0, z), P(L, z)], .022, mat=wire, smooth=False))
    return s.group(name, *p, at=(0, 0, 0))


def floor_line(s, points, width=.08, color='#F2B705', closed=False, z=.0012):
    """Painted marking on the floor."""
    out = []
    for a, b in zip(points, points[1:] + ([points[0]] if closed else [])):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        o = s.mesh('바닥 선', [(-width / 2, -width / 2, 0), (L + width / 2, -width / 2, 0), (L + width / 2, width / 2, 0), (-width / 2, width / 2, 0)], [(0, 1, 2, 3)], s.mat(f'plastic matt {color}', Roughness=.35), (a.x, a.y, z), smooth=0)
        o.rotation_euler.z = math.atan2(b.y - a.y, b.x - a.x)
        out.append(o)
    return s.group('바닥 표시', *out, at=(0, 0, 0))


def cabinet(s, at=(0, 0, 0), turn=0, w=.8, d=.5, h=1.9, color='#D9DCDE', name='제어반'):
    """Control cabinet with doors, screen, buttons and signal tower."""
    p = [s.box('몸체', w, d, h - .1, (0, 0, .1), edge=.006, mat=f'plastic matt {color}'), s.box('받침', w, d - .04, .1, (0, 0, 0), edge=.004, mat=DARK),
         s.box('문', w - .05, .015, h - .2, (0, -d / 2 - .005, .15), edge=.004, mat=f'plastic matt {color}'), s.box('손잡이', .03, .03, .16, (w / 2 - .09, -d / 2 - .02, 1.0), edge=.006, mat=DARK),
         s.box('화면', .30, .02, .20, (-.05, -d / 2 - .014, 1.30), edge=.006, mat=DARK), s.box('화면', .26, .002, .16, (-.05, -d / 2 - .0245, 1.32), edge=0, mat='glow #5FB7E5 x1.2')]
    for i, c in enumerate(('#1FA34A', '#D62A20', '#F2B705')):
        b = s.cyl('버튼', .032, .02, edge=.005, mat=f'plastic gloss {c}')
        p.append(s.put(b, (-.15 + i * .1, -d / 2 - .012, 1.18), (90, 0, 0)))
    p.append(s.cyl('경광등 봉', .025, .12, (w / 2 - .12, 0, h), mat='aluminium satin'))
    for i, (c, on) in enumerate((('#1FC45A', 4), ('#F2A705', 0), ('#D62A20', 0))):
        p.append(s.cyl('경광등', .06, .06, (w / 2 - .12, 0, h + .12 + i * .062), edge=.004, mat=f'glow {c} x{on}' if on else f'plastic gloss {c}'))
    return _done(s, name, p, at, turn)


# ---- pipes ---------------------------------------------------------------------------------------------------------------
def run(points, r):
    """Straight pieces with bends of radius r between them, as a dense 3D line."""
    P = [Vector(p) for p in points]
    out = [tuple(P[0])]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b).normalized(), (c - b).normalized()
        half = u.angle(v) / 2
        t = min(r / math.tan(half), (a - b).length * .499, (c - b).length * .499) if half > 1e-3 else 0
        s0, s1 = b + u * t, b + v * t
        m = b + (u + v).normalized() * (t / math.cos(half)) if (u + v).length > 1e-6 else b
        rad = (s0 - m).length
        for k in range(13):
            q = s0.lerp(s1, k / 12) - m
            out.append(tuple(m + q.normalized() * rad) if q.length > 1e-9 else tuple(b))
    return out + [tuple(P[-1])]


def pipe(s, points, d=.1, mat='steel satin', bend=1.5, flanges=True, name='배관'):
    """Pipe through corner points with proper bends; flanges=False leaves the ends plain. bend = radius in diameters."""
    line = run(points, d * bend)
    p = [s.tube(name, line, d, mat=mat, smooth=False)]
    if flanges:
        for a, b in ((points[0], points[1]), (points[-1], points[-2])):
            p.append(flange(s, d, a, Vector(b) - Vector(a), mat))
    return s.group(name, *p, at=(0, 0, 0))


def pump(s, at=(0, 0, 0), turn=0, size=1., color='#1F5FA8', name='펌프'):
    """Electric water pump on its base, .95 m long at size 1. Pipes meet it at (x, y, z) = (-.43, 0, .30) for the inlet, pointing to -x, and (-.26, 0, .60) for the outlet, pointing up (times size, before turn)."""
    P, D = f'plastic gloss {color}', DARK
    lay = lambda o, x, z=.30: (o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y')), s.put(o, (x, 0, z)))[1]
    fins = [(r * math.cos(a), r * math.sin(a)) for i in range(28) for r, a in [(q, 2 * math.pi * (i + e) / 28) for q, e in ((.112, 0), (.142, .06), (.142, .34), (.112, .40))]]
    p = [s.box('받침', .92, .34, .05, edge=.006, mat=D), lay(s.lathe('볼류트', [(0, 0), (.13, 0, .02), (.185, .03, .03), (.185, .13, .03), (.13, .16, .02), (0, .16)], mat=P), -.34),
         lay(s.lathe('흡입구', [(0, -.09), (.095, -.09, .004), (.095, -.065, .004), (.058, -.062), (.058, .02), (0, .02)], mat=P), -.34),
         s.lathe('토출구', [(0, .28), (.05, .28), (.05, .565), (.085, .568, .004), (.085, .60, .004), (0, .60)], (-.26, 0, 0), P),
         lay(s.lathe('브래킷', [(0, 0), (.13, 0, .01), (.10, .09), (.13, .13, .01), (0, .13)], mat=D), -.18), lay(s.plate('모터', fins, .30, mat=P, edge=.003), -.05), lay(s.lathe('팬 덮개', [(0, 0), (.148, 0, .005), (.148, .10, .02), (.12, .115, .005), (0, .115)], mat=D), .25),
         s.box('단자함', .13, .12, .07, (.09, 0, .435), edge=.01, mat=D), *[s.box('발', .06, .28, .13, (x, 0, .05), edge=.006, mat=P) for x in (-.26, .02, .20)]]
    for i in range(8):
        a = 2 * math.pi * i / 8
        p.append(lay(s.cyl('볼트', .022, .014, edge=.002, mat='steel satin'), -.352, .30))
        p[-1].location += Vector((0, .155 * math.cos(a), .155 * math.sin(a))) * s.u
    g = s.group(name, *p, at=(0, 0, 0))
    return s.put(g, at, turn, size)


def flange(s, d, at, axis=(1, 0, 0), mat='steel satin', n=8, name='플랜지'):
    """A pair of flanges with bolts, seated at `at`, square to the axis."""
    D, t = d * 1.75, d * .16
    q = [s.lathe(name, [(0, z), (D / 2, z, t * .1), (D / 2, z + t, t * .1), (d * .56, z + t), (d * .5, z + t * 1.7)][:: 1], mat=mat) for z in (0,)]
    back = s.lathe(name, [(0, -t * 1.05), (D / 2, -t * 1.05, t * .1), (D / 2, -t * .05, t * .1), (0, -t * .05)], mat=mat)
    from technical import _hexhead
    heads = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        v, f = _hexhead(d * .17, d * .10)
        o = s.mesh('볼트', v, f, 'steel satin #A9ABAD', (d * .72 * math.cos(a), d * .72 * math.sin(a), t), smooth=32)
        heads.append(o)
    g = s.group(name, *q, back, *heads, at=(0, 0, 0))
    g.location = Vector(at) * s.u
    g.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    return g


def flow_line(s, points, d, color='#2C8FD6', speed=.6, dash=.35, bend=1.5, inside=None, fill=None, name='흐름'):
    """What runs in a pipe, shown: a glowing core with pulses that travel along the line at `speed` (inside a pipe cut open or made of glass). bend=0: the points are already a smooth line.
    inside: diameter of the pipe() it belongs to, so that both take the same bends (a glass pipe around it, or a thinner grey pipe that the colour covers).
    fill=(from, to): it arrives: fills the way from the first to the last point between these seconds and flows on; branches begin when the main line has passed them."""
    from nodes import Nodes, shader
    line = run(points, (inside or d) * bend) if bend else points
    ob = s.tube(name, line, d, smooth=False)
    P = np.array(line)
    run_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    kd = KDTree(len(P))                                                # length along the line for every point of the skin
    for i, q in enumerate(P):
        kd.insert(q, i)
    kd.balance()
    val = np.array([run_[kd.find(v.co / s.u)[1]] for v in ob.data.vertices], 'f')
    ob.data.attributes.new('way', 'FLOAT', 'POINT').data.foreach_set('value', val)
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    n = Nodes(m.node_tree)
    a = n('Attribute', attribute_name='way').outputs['Fac']
    w = n('Value')
    f = n.math('FRACT', n.math('SUBTRACT', n.math('DIVIDE', a, dash), w.outputs[0]))
    pulse = n.map(f, .1, .95)
    n.put(shader(m), 'Base Color', color)
    n.put(shader(m), 'Roughness', .25)
    n.put(shader(m), 'Emission Color', color)
    n.put(shader(m), 'Emission Strength', n.math('ADD', .25, n.math('MULTIPLY', n.math('POWER', pulse, 2.5), 2.2)))
    ob.data.materials.clear()
    ob.data.materials.append(m)
    s.follow(w.outputs[0], 'default_value', lambda t: t * speed / dash)
    if fill:
        out, front = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL'), n('Value')
        full = run_[-1] + d * .02
        dry = n.math('GREATER_THAN', a, front.outputs[0])
        m.node_tree.links.new(n('MixShader', in0=dry, in1=shader(m).outputs[0], in2=n('BsdfTransparent').outputs[0]).outputs[0], out.inputs[0])
        s.follow(front.outputs[0], 'default_value', lambda t: full * _ease('even')(min(1, max(0, (t - fill[0]) / (fill[1] - fill[0])))) - 1e-4)
        s.show(ob, fill[0])
    return ob


def tank(s, d=1.4, h=2.6, at=(0, 0, 0), turn=0, mat='stainless brushed across', legs=True, name='탱크'):
    """Upright vessel with dished ends, manhole, sight glass and legs."""
    r, foot = d / 2, .55 if legs else .05
    dome = lambda z, k: [(r * math.sin(a), z + k * r * .38 * math.cos(a)) for a in np.linspace(math.pi / 2, .001, 24)]
    line = [(0, foot)] + [(x, foot + r * .38 - (z)) for x, z in [(q[0], q[1]) for q in dome(0, 1)][::-1]][1:] + dome(foot + h - r * .38, 1)
    p = [s.lathe('동체', line, mat=mat)]
    p += [s.lathe('이음 띠', [(r, z - .02), (r + .006, z - .02), (r + .006, z + .02), (r, z + .02)], mat='stainless') for z in (foot + r * .38, foot + h * .5, foot + h - r * .38)]
    top = foot + h
    p += [s.cyl('맨홀', .46, .10, (r * .25, -r * .2, top - .10), edge=.01, mat='stainless satin'), s.cyl('맨홀 뚜껑', .54, .03, (r * .25, -r * .2, top), edge=.008, mat='stainless satin'), s.cyl('노즐', .12, .25, (-r * .4, 0, top - .12), mat='stainless satin')]
    if legs:
        p += [s.cyl('다리', .09, foot + r * .3, (r * .82 * math.cos(a), r * .82 * math.sin(a), 0), mat='stainless satin') for a in np.arange(4) * math.pi / 2 + math.pi / 4]
        p += [s.cyl('발', .18, .015, (r * .82 * math.cos(a), r * .82 * math.sin(a), 0), mat='stainless satin') for a in np.arange(4) * math.pi / 2 + math.pi / 4]
    return _done(s, name, p, at, turn)
