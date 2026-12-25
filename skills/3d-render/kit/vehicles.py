"""Things that drive, fly and swim. Work in metres. Front looks to -x for road vehicles and ships (they drive to -x), to -y for the drone.

    from vehicles import car, truck, drone, ship, sea, wheel, drive

They are nobody's model. For a real one load the maker's file with s.load(); drive(), sea() and the light work the same."""
import math
import random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import Nodes, shader
from spaces import _done, alive, free_copy, once
from exteriors import boxes


def _across(s, ob):
    """Built round z -> axle along y."""
    ob.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
    return ob


def wheel(s, d=.70, w=.225, at=(0, 0, 0), kind='turbine', name='바퀴', rim=None):
    """Tyre and rim, axle along y, middle at `at`, outside to -y. kind: turbine, spokes, steel (trucks). Turn it with s.spin(wheel, n, axis='y') or drive()."""
    cache = s.__dict__.setdefault('_wheels', {})
    key = (d, w, kind, rim)
    if alive(cache, key):
        return s.put(free_copy(s, cache[key], name), at, 0)
    R, r = d / 2, d / 2 * (.70 if kind != 'steel' else .60)
    p = []
    prof = [(r, -w * .42), (r + .012, -w * .49), (R * .90, -w * .52, .02), (R * .985, -w * .44, .015)]
    for z in (-.26, 0., .26):
        prof += [(R, w * (z - .10)), (R, w * z - .005), (R - .008, w * z - .004), (R - .008, w * z + .004), (R, w * z + .005)]
    prof += [(R * .985, w * .44, .015), (R * .90, w * .52, .02), (r + .012, w * .49), (r, w * .42)]
    p.append(s.lathe('타이어', prof, mat='rubber #161617'))
    M = rim or ('aluminium satin #8F9296' if kind != 'steel' else 'plastic matt #D9DCDE')
    p.append(s.lathe('림', [(r, w * .42), (r, -w * .44), (r - .010, -w * .46), (r - .022, -w * .44), (r - .026, -w * .30), (r - .035, w * .30), (r - .03, w * .42)][::-1], mat=M))
    face = -w * .36
    if kind == 'steel':
        p.append(s.lathe('디스크', [(0, face + .06), (r * .35, face + .06, .01), (r * .55, face + .01, .03), (r * .9, face + .05, .02), (r * .98, face + .05)], mat=M))
        p += [s.cyl('너트', .026, .02, (r * .28 * math.cos(a), r * .28 * math.sin(a), face - .0 + .035), mat='steel satin') for a in np.arange(8) * math.pi / 4]
    else:
        n = 10 if kind == 'turbine' else 5
        for i in range(n):
            a = 2 * math.pi * i / n
            wd = .10 if kind == 'turbine' else .14
            o = [(r * .16, -r * wd * .7), (r * .60, -r * wd * (1.1 if kind == 'turbine' else .7)), (r * .985, -r * wd * (2.1 if kind == 'turbine' else 1.0)), (r * .985, r * wd * (.4 if kind == 'turbine' else 1.0)), (r * .55, r * wd * .6), (r * .16, r * wd * .7)]
            q = s.plate('스포크', o, .022, (0, 0, face), M, .005)
            q.rotation_euler.z = a
            p.append(q)
        p += [s.cyl('허브', r * .42, .035, (0, 0, face - .006), edge=.008, mat=M), s.cyl('캡', r * .22, .006, (0, 0, face - .010), edge=.002, mat='plastic gloss #15161A'),
              s.cyl('브레이크', r * 1.5, .02, (0, 0, face + .09), mat='steel spun'), s.cyl('안쪽', r * 1.9, .01, (0, 0, w * .2), mat='plastic matt #0E0F10')]
    for o in p:
        s.deps()
        o.data.transform(o.matrix_basis)
        o.matrix_basis = Matrix()
        _flip(o)
    g = s.group(name, *p, at=(0, 0, 0))
    cache[key] = g
    return s.put(g, at)


def _flip(o):
    o.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))           # foot of the profile (-z) looks to -y


def drive(s, thing, points, radius=.35, ease='even'):
    """Along points [(second, (x, y, z)), ...] with the front ahead; its wheels (parts called 바퀴) roll with the way it really goes."""
    from industry import ride
    P = []
    for i, (t, p) in enumerate(points):
        a, b = points[max(0, i - 1)][1], points[min(len(points) - 1, i + 1)][1]
        P.append((t, p, math.degrees(math.atan2(a[1] - b[1], a[0] - b[0])) if a != b else (P[-1][2] if P else 0)))
    ride(s, thing, P, ease)
    where = s._keys[(thing, 'location')][-1][1]
    n = max(2, int(s.seconds * s.fps) + 2)
    way = np.concatenate([[0], np.cumsum([(where(i / s.fps) - where((i - 1) / s.fps)).length for i in range(1, n)])]) / s.u
    for o in s.tree(thing):
        if o.type == 'EMPTY' and o.name.startswith('바퀴'):
            s.follow(o, 'rotation_euler', lambda t, r0=o.rotation_euler.copy(): (r0.x, r0.y - np.interp(t * s.fps, range(n), way) / radius * (1 if abs(r0.z) < 1 else -1), r0.z))
    return thing


# ---- road ---------------------------------------------------------------------------------------------------------------------
def car(s, at=(0, 0, 0), turn=0, paint='car #20262E', glass='glass smoke', L=4.65, name='차', lights=True):
    """A clean electric crossover of no brand: good in a studio with long strip lights, in a street, on a map. Length L, wheels roll with drive()."""
    k = L / 4.65
    # stations from nose (-x) to tail: x, floor, half width sill, half width waist, waist height, half width shoulder, shoulder height, half width top, top height
    st = [(-2.335, .42, .28, .36, .50, .33, .57, .18, .60), (-2.30, .34, .50, .58, .50, .52, .60, .30, .645),
          (-2.24, .26, .68, .78, .50, .72, .655, .42, .70),
          (-2.05, .22, .78, .88, .52, .82, .74, .50, .79),
          (-1.60, .20, .82, .935, .55, .87, .85, .55, .905),
          (-1.05, .20, .84, .95, .57, .90, .935, .62, .99),
          (-.88, .20, .84, .95, .58, .905, .95, .64, 1.035),
          (-.10, .20, .84, .95, .60, .905, .975, .585, 1.485),
          (.45, .20, .84, .95, .60, .905, .985, .60, 1.545),
          (1.05, .20, .84, .95, .61, .905, 1.0, .585, 1.515),
          (1.55, .20, .84, .955, .63, .905, 1.02, .555, 1.40),
          (2.02, .24, .80, .93, .66, .86, 1.035, .52, 1.17),
          (2.22, .32, .74, .86, .68, .80, 1.02, .50, 1.075),
          (2.31, .42, .62, .74, .70, .70, .97, .44, 1.0), (2.345, .54, .40, .52, .72, .48, .90, .28, .93)]
    rows, faces, mats = [], [], []
    V = []
    for x, z0, ws, ww, zw, wh, zh, wt, zt in st:
        half = [(0, z0), (ws * .75, z0), (ws, z0 + .05), ((ws + ww) / 2 + .015, (z0 + zw) / 2 + .03), (ww, zw), ((ww + wh) / 2 + .012, (zw + zh) / 2 + .02), (wh, zh), (wh - .035, zh + .02), (wt + (wh - wt) * .12, zt - (zt - zh) * .10), (wt * .72, zt + (.012 if zt > 1.1 else .006)), (0, zt + (.022 if zt > 1.1 else .012))]
        ring = [(x, -y, z) for y, z in half] + [(x, y, z) for y, z in half[-2:0:-1]]
        rows.append(list(range(len(V), len(V) + len(ring))))
        V += ring
    n = len(rows[0])
    for i in range(len(rows) - 1):
        for j in range(n):
            a, b = rows[i][j], rows[i][(j + 1) % n]
            c, d = rows[i + 1][(j + 1) % n], rows[i + 1][j]
            faces.append((a, b, c, d))
            side = j in (7, 12)
            up = j in (8, 9, 10, 11)
            m = 0
            if side and 6 <= i <= 10:
                m = 1
            if up and i == 6:
                m = 1                                                  # windscreen
            if up and i == 10:
                m = 1                                                  # rear window
            if up and i in (7, 8, 9) and j in (9, 10):
                m = 1                                                  # glass roof
            if j in (0, 1, n - 2, n - 1) or j in (2, n - 3):
                m = 2                                                  # dark sills
            mats.append(m)
    faces += [tuple(rows[0]), tuple(rows[-1][::-1])]
    mats += [2, 2]
    body = s.mesh('차체', V, faces, None, smooth=180)
    me = body.data
    body.modifiers.clear()
    GL = s.mat('plastic gloss #07080A', Roughness=.02, Coat_Weight=1., bump=0)
    for m in (paint, GL, 'plastic matt #131416'):
        me.materials.append(s.mat(m))
    for f, m in zip(me.polygons, mats):
        f.material_index = m
    cr = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
    ringpos = {v: j for r in rows for j, v in enumerate(r)}
    for e in me.edges:
        a, b = (ringpos[v] for v in e.vertices)
        if a == b and a in (6, n - 6):
            cr.data[e.index].value = .55
        elif a == b and a in (7, n - 7, 8, n - 8):
            cr.data[e.index].value = .5
        elif a == b and a in (2, n - 2, 4, n - 4):
            cr.data[e.index].value = .28
    s.soft(body, levels=4)
    s._bake(body)
    ax = (-1.42, 1.40)
    r = .372
    tools = []
    for x in ax:
        c = _across(s, s.cyl('아치', r * 2 + .05, 2.2, edge=0, mat='plastic matt #131416'))
        c.data.transform(Matrix.Translation((x, 1.1, r * .97)))
        tools.append(c)
    s.cut(body, tools)
    parts = [body]
    s._finish(body, 28)
    inner = s.box('안', 1.9, 1.45, .40, (.0, 0, .24), edge=.05, mat='plastic matt #0B0C0D')
    parts.append(inner)
    for x in ax:
        for sg in (-1, 1):
            wl = wheel(s, r * 2, .235, (x, sg * .80, r))
            if sg > 0:
                wl.rotation_euler.z = math.pi
            parts.append(wl)
            lin_ = _across(s, s.lathe('휠하우스', [(r + .024, .10), (r + .024, -.32), (r * .3, -.32)], mat='plastic matt #0B0C0D'))
            lin_.location = Vector((x, sg * .62, r * .97)) * s.u
            if sg > 0:
                lin_.rotation_euler.z = math.pi
            parts.append(lin_)
    if lights:
        def onto(pts, sink=.004):                                      # lay a line onto the body
            from mathutils.bvhtree import BVHTree
            t = BVHTree.FromObject(body, s.deps())
            out = []
            for o, d in pts:
                h = t.ray_cast(Vector(o), Vector(d))
                if h[0]:
                    out.append(tuple(h[0] + Vector(h[1]) * sink))
            return out
        yy = np.linspace(-.70, .70, 41)
        front = onto([((-3, y, .655 - .02 * abs(y)), (1, 0, 0)) for y in yy], .001)
        back = onto([((3, y, .90 - .0 * abs(y)), (-1, 0, 0)) for y in yy], .001)
        parts += [s.tube('주간등', front, .016, mat='glow #EAF3FF x9', smooth=False), s.tube('후미등', back, .020, mat='glow #FF2A1A x5', smooth=False)]
        for sg in (-1, 1):
            hl = onto([((-3, sg * y, .52), (1, 0, 0)) for y in np.linspace(.50, .68, 5)], -.004)
            parts.append(s.tube('전조등', hl, .05, mat='glow #F3F7FF x5', smooth=False))
            for x0, x1, z0, z1 in ((-.83, .28, .34, .93), (.30, 1.22, .34, .95)):          # doors
                path = [(x0, z0 + .08), (x0 + .02, z0), (x1 - .04 if x1 < 1 else x1 - .35, z0), (x1 if x1 < 1 else x1 - .12, .62), (x1 if x1 < 1 else x1 - .02, z1)]
                path = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(path, path[1:]) for t in np.linspace(0, 1, 14)]
                ln = onto([((x, sg * 2, z), (0, -sg, 0)) for x, z in path], -.0015)
                if len(ln) > 3:
                    parts.append(s.tube('도어 라인', ln, .007, mat='flat #020203', smooth=False))
                hx = x1 - .20 if x1 < 1 else x1 - .22
                h = onto([((x, sg * 2, .82), (0, -sg, 0)) for x in np.linspace(hx - .10, hx + .08, 8)], .001)
                parts.append(s.tube('손잡이', h, .017, mat=paint, smooth=False))
            m = s.loft('미러', [(0, .10, .17, 3), (.03, .14, .20, 3), (.10, .13, .19, 3), (.125, .09, .15, 3)], (-.62, sg * 1.03, .98), paint, seg=48)
            parts += [m, s.box('미러 대', .05, .14, .02, (-.60, sg * .94, .985), edge=.006, mat='plastic matt #131416')]
    g = _done(s, name, parts, at, turn)
    g.scale = (k,) * 3
    return g


def truck(s, at=(0, 0, 0), turn=0, color='#F2F2F0', box='#F7F7F5', logo=None, L=7.6, accent='#1E63B8', name='트럭', door=False):
    """Box truck: cab in front (-x), cargo box behind. logo: a word on both sides. door=True: the back is open."""
    P, D = s.mat(f'plastic gloss {color}', Roughness=.22), 'plastic matt #1A1C1E'
    cab = [(.62, 1.95, 2.16, .10), (1.0, 2.0, 2.2, .12), (1.7, 1.95, 2.2, .14), (2.35, 1.72, 2.12, .20), (2.62, 1.50, 1.98, .24), (2.68, 1.36, 1.86, .24)]
    v = [(z, w, d, r, -L / 2 + 2.0 - w / 2, 0) for z, w, d, r in cab]
    c = s.loft('캡', v, mat=P, corner=True)
    fx = -L / 2
    arch = _across(s, s.cyl('아치', 1.02, 3, edge=0))
    arch.location = Vector((fx + 1.05, 1.5, .42)) * s.u
    s.cut(c, arch)
    ws = s.loft('앞유리', [(1.52, .04, 1.94, .03, fx + .012, 0), (2.42, .04, 1.72, .03, fx + .262, 0)], mat='plastic gloss #0A0C0E', corner=True)
    p = [c, ws]
    for sg in (-1, 1):
        p.append(s.plate('옆유리', [(-.62, 0), (.52, 0), (.52, .70), (-.38, .70)], .02, mat='plastic gloss #0A0C0E'))
        o = p[-1]
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        o.location, o.rotation_euler.x = Vector((fx + 1.12, sg * (1.098 if sg < 0 else 1.118), 1.56)) * s.u, -sg * -.045
        p += [s.box('미러', .06, .20, .42, (fx + .22, sg * 1.28, 1.62), edge=.025, mat=D), s.tube('미러 대', [(fx + .30, sg * 1.06, 2.0), (fx + .22, sg * 1.28, 2.03)], .03, mat=D, smooth=False),
              s.box('전조등', .05, .36, .16, (fx + .012, sg * .80, .92), edge=.02, mat='glow #F6F8FF x1.6'), s.box('방향등', .05, .10, .16, (fx + .02, sg * 1.03, .92), edge=.02, mat='plastic gloss #E8851C'), s.box('발판', .7, .16, .05, (fx + 1.0, sg * 1.02, .42), edge=.01, mat=D)]
    p += [s.box('그릴', .04, 1.12, .30, (fx + .015, 0, .84), edge=.01, mat=D), s.box('범퍼', .30, 2.18, .34, (fx + .10, 0, .40), edge=.06, mat=D), s.box('번호판', .02, .5, .12, (fx - .055, 0, .50), edge=.004, mat='paper #F2F2EE')]
    bx, bl = fx + 2.14 + (L - 2.14) / 2, L - 2.14
    B = s.mat(f'plastic gloss {box}', Roughness=.3)
    bz, bh = 1.02, 2.25
    if door:
        t = .05
        p += [s.box('적재함', bl, 2.3, t, (bx, 0, bz), edge=.01, mat=B), s.box('적재함', bl, 2.3, t, (bx, 0, bz + bh - t), edge=.01, mat=B), s.box('적재함', t, 2.3, bh, (bx - bl / 2 + t / 2, 0, bz), edge=.01, mat=B)] + [s.box('적재함', bl, t, bh, (bx, y, bz), edge=.01, mat=B) for y in (-1.125, 1.125)]
    else:
        p.append(s.box('적재함', bl, 2.3, bh, (bx, 0, bz), edge=.02, mat=B))
        p += [s.box('문 틈', .01, .012, bh - .16, (bx + bl / 2 + .001, 0, bz + .08), edge=0, mat=D)] + [s.tube('잠금봉', [(bx + bl / 2 + .03, y, bz + .1), (bx + bl / 2 + .03, y, bz + bh - .1)], .03, mat='steel satin', smooth=False) for y in (-.35, .35)]
    p += [s.box('모서리', .05, .05, bh, (bx + q * (bl / 2 - .02), y * 1.14, bz), edge=.01, mat='aluminium satin') for q in (-1, 1) for y in (-1, 1)]
    p += [s.box('레일', bl, .05, .06, (bx, y * 1.14, z), edge=.01, mat='aluminium satin') for y in (-1, 1) for z in (bz, bz + bh - .06)]
    p += [s.box('프레임', L - .6, .12, .22, (.3, y, .74), edge=.01, mat=D) for y in (-.42, .42)] + [s.box('사이드 가드', 2.2, .04, .12, (bx - .5, y * 1.08, .60), edge=.01, mat='aluminium satin') for y in (-1, 1)]
    p += [s.box('후미등', .03, .30, .12, (L / 2 - .02, y * .85, .84), edge=.01, mat='glow #E0241A x1.2') for y in (-1, 1)] + [s.box('뒤 범퍼', .10, 2.1, .12, (L / 2 - .08, 0, .50), edge=.02, mat=D)]
    if logo:
        for sg in (-1, 1):
            t = s.text(logo, .62, .006, 'ExtraBold', mat=f'plastic matt {accent}', edge=.001)
            p.append(s.put(t, (bx, sg * 1.152, bz + .86), 0 if sg < 0 else 180))
            p.append(s.box('띠', bl - .1, .006, .10, (bx, sg * 1.1525, bz + .26), edge=.001, mat=f'plastic matt {accent}'))
    for x, tw in ((fx + 1.05, 0), (L / 2 - 1.55, 1)):
        for sg in (-1, 1):
            for q in range(1 + tw):
                w = wheel(s, .84, .25, (x, sg * (.98 - q * .29), .42), 'steel')
                if sg > 0:
                    w.rotation_euler.z = math.pi
                p.append(w)
            p.append(s.lathe('흙받이', [(.47, -.17), (.50, -.17), (.50, .17), (.47, .17)], mat=D, turn=180))
            q = p[-1]
            q.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
            q.location = Vector((x, sg * .92, .42)) * s.u
    return _done(s, name, p, at, turn)


# ---- air -----------------------------------------------------------------------------------------------------------------------
def propeller(s, d=.24, mat='plastic matt #1C1E21', name='프로펠러', flip=1):
    """Two twisted blades on a hub, round z."""
    v, f, n, m = [], [], 26, 10
    for b in range(2):
        for i in range(n + 1):
            t = i / n
            r = d / 2 * (.10 + .90 * t)
            c = d * (.052 + .085 * math.sin(math.pi * min(1, t * .92 + .10)) ** .9) * (1 if t < .93 else max(.25, 1 - ((t - .93) / .07) ** 2 * .75))
            a = math.radians(26 - 18 * t) * flip
            for j in range(m):
                q = 2 * math.pi * j / m
                x, z = c * .5 * math.cos(q) + c * .12, c * .055 * math.sin(q) * (1 + .5 * math.cos(q))
                y0, z0 = x * math.cos(a) * flip, x * math.sin(a) * flip + z
                p = (r, y0, z0 + d * .02 * t * t)
                v.append(p if b == 0 else (-p[0], -p[1], p[2]))
    for b in range(2):
        o = b * (n + 1) * m
        for i in range(n):
            for j in range(m):
                f.append((o + i * m + j, o + i * m + (j + 1) % m, o + (i + 1) * m + (j + 1) % m, o + (i + 1) * m + j))
        f += [tuple(o + j for j in range(m)), tuple(o + n * m + j for j in range(m))[::-1]]
    bl = s.mesh('날개', v, f, mat, smooth=60)
    s._weld(bl)
    hub = s.lathe('허브', [(0, -.006), (.0085, -.006, .001), (.0085, .001, .0015), (.0035, .004), (0, .0045)], mat='aluminium satin')
    return s.group(name, bl, hub, at=(0, 0, 0))


def drone(s, at=(0, 0, 0), turn=0, color='#E9EAEB', dark='#24272B', accent='#FF5A1F', size=.36, name='드론'):
    """Camera drone with folding arms, about `size` metres from motor to motor. group['props'] = names of the four propellers (spin them), group['gimbal'] the camera."""
    k = size / .36
    P, D = s.mat(f'plastic matt {color}', Roughness=.34), f'plastic matt {dark}'
    sec = [(-.105, .036, .030, 3, 0, .008), (-.098, .058, .046, 3.2, 0, .006), (-.06, .080, .062, 3.4, 0, .002), (0, .090, .070, 3.6, 0, 0), (.06, .084, .066, 3.6, 0, 0), (.10, .066, .054, 3.4, 0, .002), (.112, .046, .040, 3, 0, .003)]
    body = s.loft('몸체', sec, mat=P, smooth=True)
    for o in (body,):
        o.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))         # built upwards -> lying along y; nose to -y
        o.data.transform(Matrix.Rotation(math.pi, 4, 'Y'))
    lo, hi = s.bounds(body)
    p = [body]
    deck = s.loft('등판', [(-.075, .040, .012, 4), (.075, .052, .016, 4)], mat=D)
    deck.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
    deck.location.z = (hi[2] - .004) * s.u
    p += [deck, s.box('배터리 줄', .046, .0016, .010, (0, .046, hi[2] - .006 + .0), edge=.0004, mat=f'plastic matt {accent}')]
    p += [s.cyl('전원', .011, .003, (0, .062, hi[2] + .003), mat=D)] + [s.box('잔량', .004, .002, .0012, (-.012 + i * .008, .032, hi[2] + .0038), edge=0, mat='glow #7CF29A x4') for i in range(4)]
    # parting line round the shell, vents and the seam of the nose: what makes a moulded part look moulded
    from mathutils.bvhtree import BVHTree
    skin = BVHTree.FromObject(body, s.deps())
    def onto(rays, d, sink=.0002, mat='flat #0B0C0E'):
        out = [h[0] + h[1] * sink for h in (skin.ray_cast(Vector(o) * s.u, Vector(v)) for o, v in rays) if h[0]]
        if len(out) > 2:
            p.append(s.tube('이음선', [tuple(q / s.u) for q in out], d, mat=mat, smooth=False))
    for sx in (-1, 1):
        onto([((sx, y, -.006 + .010 * math.sin((y + .1) * 12)), (-sx, 0, 0)) for y in np.linspace(-.092, .102, 60)], .0009)
        for k in range(5):
            onto([((sx, .058 + k * .006, z), (-sx, 0, 0)) for z in np.linspace(.004, .016, 8)], .0022)
    onto([((x, -.072 - .10 * x * x / .0016 * .02, 1), (0, 0, -1)) for x in np.linspace(-.036, .036, 40)], .0009)
    props = []
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        m = Vector((sx * .128, sy * .127, .020 if sy < 0 else .030))
        root = Vector((sx * .036, sy * .060, .002))
        arm = s.tube('팔', [tuple(root), tuple(root.lerp(m, .5) + Vector((0, 0, -.004 if sy < 0 else .004))), tuple(m + Vector((0, 0, -.012)))], .017, mat=P)
        p += [arm, s.cyl('힌지', .024, .032, (root.x * 1.05, root.y, -.014), edge=.004, mat=D)]
        p.append(s.lathe('모터', [(0, -.022), (.012, -.022, .003), (.0155, -.014, .003), (.0155, .006, .002), (.0135, .010, .002), (0, .010)], tuple(m), D))
        p.append(s.lathe('모터 링', [(.0157, -.006), (.0162, -.006), (.0162, -.003), (.0157, -.003)], tuple(m), f'plastic matt {accent}' if sy < 0 else 'aluminium satin'))
        if sy < 0:
            p.append(s.loft('다리', [(-.075, .008, .012, 2.4, sx * .004, 0), (-.012, .012, .016, 2.4, 0, 0)], tuple(m), D, seg=32))
        p.append(s.ball('등', .0048, tuple(m + Vector((sx * .003, sy * .0155, -.0125))), 'glow #FF3B30 x5' if sy < 0 else 'glow #35E06B x5'))
        pr = propeller(s, .205, flip=1 if i % 2 else -1)
        s.put(pr, tuple(m + Vector((0, 0, .018))), 40 * i + 15)
        props.append(pr)
    p += [s.box('뒷다리', .010, .016, .030, (x, .072, -.058), edge=.004, mat=D) for x in (-.022, .022)]
    # gimbal: yoke, ball camera with lens
    y = -.108
    cam = [s.box('카메라', .040, .036, .034, (0, y - .008, -.026), r=.010, edge=.006, mat=D)]
    lens = s.lathe('렌즈', [(0, 0), (.0135, 0), (.0135, .012, .0015), (.0118, .0125), (.0112, .008), (0, .008)], mat='plastic gloss #0A0B0D')
    glass = s.lathe('렌즈 유리', [(0, .0112), (.006, .0104), (.0108, .0086), (0, .0084)], mat=s.mat('plastic gloss #0B1022', Roughness=.0, Coat_Weight=1., Coat_Tint='#7A8CFF', bump=0))
    for o in (lens, glass):
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        o.location = Vector((0, y - .025, -.009)) * s.u
    cam += [lens, glass]
    g = s.group('짐벌', *cam, at=(0, y - .008, -.009))
    p += [g, s.tube('요크', [(-.0, y + .030, -.004), (.024, y + .018, -.006), (.0265, y - .006, -.009)], .006, mat='aluminium satin'), s.box('댐퍼', .030, .022, .006, (0, y + .028, -.010), edge=.002, mat=D)]
    for sx in (-1, 1):                                                 # front sensors
        e = s.lathe('센서', [(0, 0), (.0062, 0), (.0062, .003, .0008), (0, .003)], mat='plastic gloss #08090B')
        e.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        e.location = Vector((sx * .015, -.1005, .012)) * s.u
        p.append(e)
    d = _done(s, name, [*p, *props], (0, 0, 0), 0)
    d['props'], d['gimbal'] = [q.name for q in props], g.name
    s.deps()
    d.scale = (k,) * 3
    return s.put(d, at, turn)


# ---- water ---------------------------------------------------------------------------------------------------------------------
def sea(s, size=600, at=(0, 0, 0), wind=9, color='#0B2A38', swell=1., foam=.35, seed=1, detail=9):
    """Open water with waves of the wind (metres a second) that really run in a film. swell scales their height."""
    me = bpy.data.meshes.new('바다')
    ob = bpy.data.objects.new('바다', me)
    s.scene.collection.objects.link(ob)
    m = ob.modifiers.new('ocean', 'OCEAN')
    n_ = max(1, round(size / 200))
    m.geometry_mode, m.spatial_size, m.repeat_x, m.repeat_y = 'GENERATE', 200, n_, n_
    m.resolution = m.viewport_resolution = detail
    m.wind_velocity, m.wave_scale, m.choppiness, m.random_seed, m.size = wind, .55 * swell, 1.1, seed, 1.
    m.wave_scale_min, m.use_normals = .02, False
    m.use_foam, m.foam_layer_name, m.foam_coverage = True, 'foam', foam - .75
    if s.seconds:
        s.follow(m, 'time', lambda t: 20 + t * 1.0)
    else:
        m.time = 20
    ob.location = (Vector(at) - Vector((n_ - 1, n_ - 1, 0)) * 100) * s.u     # the first tile lies on the origin, the others to the right and behind
    q = bpy.data.materials.new('sea')
    if not q.node_tree:
        q.use_nodes = True
    n = Nodes(q.node_tree)
    co = n('TexCoord').outputs['Object']
    fo = n('Attribute', attribute_name='foam').outputs['Fac']
    br = n('TexNoise', Vector=co, Scale=1.4, Detail=8., Roughness=.7).outputs[0]
    f = n.map(n.math('MULTIPLY', fo, n.map(br, .4, .75)), .35, .9)
    p = shader(q)
    n.put(p, 'Base Color', n.mix(f, color, '#DDE8EA'))
    n.put(p, 'Roughness', n.mixf(f, .06, .7))
    n.put(p, 'IOR', 1.33)
    rip = n('TexNoise', Vector=co, Scale=.9, Detail=6., Roughness=.62).outputs[0]
    n.put(p, 'Normal', n('Bump', Height=rip, Distance=.10 * swell, Strength=.7).outputs[0])
    me.materials.append(q)
    far = s.mesh('먼 바다', [(-40 * size, -40 * size, -1.2), (40 * size, -40 * size, -1.2), (40 * size, 40 * size, -1.2), (-40 * size, 40 * size, -1.2)], [(0, 1, 2, 3)], q, at, smooth=0)
    s.stage_parts += [ob, far]
    return ob


BOXES = ('#B3402E', '#1F4E79', '#D9822B', '#3D6B4F', '#8A8F94', '#C9CDCF', '#7B2D3A', '#2C7DA0', '#E2B33C', '#5C4B3E')


def container(s, at=(0, 0, 0), turn=0, color='#B3402E', L=12.19, name='컨테이너', logo=None):
    """40-foot box (L=6.06 for 20) with real corrugation."""
    def make():
        W, H, P = 2.44, 2.59, f'plastic matt {color}'
        p = []
        n = int((L - .3) / .28)
        for sg in (-1, 1):
            prof = [(-L / 2 + .15 + (L - .3) * (i + q) / n, sg * (W / 2 - e)) for i in range(n) for q, e in ((0, .0), (.35, .0), (.5, .036), (.85, .036))]
            v = [(x, y, z) for x, y in prof for z in (.14, H - .10)]
            p.append(s.mesh('골판', v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) if sg < 0 else (2 * i + 2, 2 * i, 2 * i + 1, 2 * i + 3) for i in range(len(prof) - 1)], P, smooth=0))
        fr = []
        for x in (-L / 2, L / 2 - .15):
            for y in (-W / 2, W / 2 - .15):
                fr.append((x, y, 0, x + .15, y + .15, H))
        for z, h in ((0, .16), (H - .12, .12)):
            fr += [(-L / 2, y, z, L / 2, y + .08, z + h) for y in (-W / 2, W / 2 - .08)] + [(x, -W / 2, z, x + .08, W / 2, z + h) for x in (-L / 2, L / 2 - .08)]
        fr += [(-L / 2 + .05, -W / 2 + .05, H - .05, L / 2 - .05, W / 2 - .05, H - .02), (-L / 2 + .04, -W / 2 + .1, .1, -L / 2 + .07, W / 2 - .1, H - .1), (L / 2 - .07, -W / 2 + .1, .1, L / 2 - .04, W / 2 - .1, H - .1)]
        p.append(boxes(s, '틀', fr, P))
        p.append(boxes(s, '잠금봉', [(L / 2 - .04, y - .02, .1, L / 2 + .0, y + .02, H - .08) for y in (-.85, -.35, .35, .85)] + [(L / 2 - .045, -.008, .1, L / 2 - .03, .008, H - .08)], 'steel satin'))
        if logo:
            for sg in (-1, 1):
                t = s.text(logo, .95, .004, 'ExtraBold', mat='plastic matt #F4F4F2', edge=.0005)
                p.append(s.put(t, (0, sg * (W / 2 + .002), .85), 0 if sg < 0 else 180))
        return s.group(name, *p, at=(0, 0, 0))
    return once(s, ('container', color, L, logo), make, name, at, turn)


def ship(s, at=(0, 0, 0), turn=0, L=180, hull='#1D3557', seed=2, load=.93, logo=None, brand='#D9482B', name='컨테이너선'):
    """Container ship, bow to -x, waterline at z = 0, with real boxes in bays (instances: memory stays small)."""
    B, T, F = L * .155, L * .05, L * .058                               # beam, draught, freeboard
    n, m = 60, 18
    V, faces = [], []
    for i in range(n + 1):
        t = i / n
        x = -L / 2 + t * L
        fine = min(1, (t / .20) ** .62) if t < .20 else 1.              # width at deck
        tail = 1 - .28 * max(0, (t - .88) / .12) ** 2
        low = min(1, max(0, (t - .012) / .27) ** .9) if t < .28 else 1 - .85 * max(0, (t - .82) / .18) ** 1.4
        shear = F * (1 + .55 * max(0, 1 - t / .16) ** 1.6 + .10 * max(0, (t - .85) / .15))
        rake = -L * .030 * max(0, 1 - t / .10)
        for j in range(m + 1):
            z = -T + (T + .9) * j / 6 if j <= 6 else .9 + (shear - .9) * (j - 6) / (m - 6)      # one row runs exactly along the red paint
            q = (z + T) / (T + shear)
            k = q ** .55
            half = B / 2 * (low * (1 - k) + fine * tail * k) * min(1, (q * 6 + .55))
            V.append((x + rake * q ** 2, -max(half, .15), z))
    row = m + 1
    faces = [(i * row + j, (i + 1) * row + j, (i + 1) * row + j + 1, i * row + j + 1) for i in range(n) for j in range(m)]
    k0 = len(V)
    V += [(x, -y, z) for x, y, z in V]
    faces += [tuple(k0 + i for i in f[::-1]) for f in faces[:]]
    top, low = [i * row + m for i in range(n + 1)], [i * row for i in range(n + 1)]
    faces += [(a, b, k0 + b, k0 + a)[::1] for a, b in zip(top, top[1:])] + [(b, a, k0 + a, k0 + b) for a, b in zip(low, low[1:])]
    faces += [(n * row + j, k0 + n * row + j, k0 + n * row + j + 1, n * row + j + 1) for j in range(m)] + [(j + 1, k0 + j + 1, k0 + j, j) for j in range(m)]
    H = s.mesh('선체', V, faces, s.mat(f'plastic gloss {hull}', Roughness=.32), smooth=40)
    s._weld(H)
    s._finish(H, 40)
    red = s.mat('plastic matt #8E2F25')
    H.data.materials.append(red)
    H.data.materials.append(s.mat('plastic matt #6E3B31'))
    for f in H.data.polygons:
        z = f.center.z / s.u
        if f.normal.z > .7 and z > F * .8:
            f.material_index = 2
        elif z < .9:
            f.material_index = 1
    p = [H]
    rnd = random.Random(seed)
    bay, hh, ww = 13.2, 2.62, 2.5
    cols = int((B - 1.5) / ww)
    xs = np.arange(-L / 2 + L * .125, L / 2 - L * .04, bay)
    house = int(len(xs) * .72)
    for bi, x in enumerate(xs):
        if bi == house:
            continue
        t = (x + L / 2) / L
        c = cols if t > .25 else max(3, int(cols * (.28 + 2.4 * t)))
        base = rnd.choice((4, 5, 5, 6))
        for i in range(c):
            y = (i - (c - 1) / 2) * ww
            for k in range(max(2, base + rnd.choice((0, 0, 0, -1)))):
                if rnd.random() > load and k > 1:
                    break
                col = rnd.choice(BOXES)
                p.append(container(s, (x, y, F + 1.4 + k * hh), 180 * rnd.randint(0, 1), col, logo=None))
        p.append(boxes(s, '래싱', [(x - bay / 2 - .2, -c * ww / 2, F, x - bay / 2 + .2, c * ww / 2, F + 1.2)] + [(x - bay / 2 - .15, y - .12, F, x - bay / 2 + .15, y + .12, F + 9) for y in np.linspace(-c * ww / 2, c * ww / 2, 6)], 'plastic matt #7A6A60'))
    hx = xs[house]
    bow = -L / 2 + L * .075                                             # foremast, breakwater, windlass
    p += [s.cyl('앞 마스트', .35, 9, (bow, 0, F * 1.25), mat='plastic matt #F2F2EE'), s.box('파랑막이', .3, B * .42, 1.8, (bow + L * .025, 0, F * 1.12), edge=.05, mat='plastic matt #6E3B31')]
    p += [s.box('양묘기', 2.2, 1.6, 1.3, (bow - 2.5, y, F * 1.22), edge=.15, mat='plastic matt #3A3D40') for y in (-1.9, 1.9)]
    W = 'plastic matt #F2F2EE'
    hz = F + hh * 6 + 8
    p.append(s.box('선교', 9, B * .62, hz - F, (hx, 0, F), edge=.15, mat=W))
    p.append(boxes(s, '선교 창', [(hx - 4.56, -B * .31 + .6 + i * 1.6, z, hx + 4.56, -B * .31 + 1.6 + i * 1.6, z + .9) for i in range(int(B * .62 / 1.6) - 1) for z in np.arange(F + 3, hz - 4, 3)], 'plastic gloss #1C2A33'))
    p += [s.box('조타실', 7, B * .98, 3.1, (hx - .5, 0, hz), edge=.12, mat=W), s.box('조타실 창', 7.1, B * .985, 1.2, (hx - .5, 0, hz + 1.3), edge=.05, mat='plastic gloss #10181E'), s.box('조타실 지붕', 7.6, B * 1.0, .3, (hx - .5, 0, hz + 3.1), edge=.05, mat=W)]
    p += [s.cyl('마스트', .5, 9, (hx, 0, hz + 3.4), mat=W), s.box('레이더', .4, 4., .3, (hx, 0, hz + 9.5), edge=.05, mat=W), s.box('연돌', 7, B * .22, 12, (hx + 9.5, 0, hz - 9), edge=.5, mat=f'plastic matt {brand}')]
    if logo:
        for sg in (-1, 1):
            t = s.text(logo, F * .62, .05, 'ExtraBold', mat='plastic matt #F2F2EE', edge=.01)
            p.append(s.put(t, (L * .06, sg * (B / 2 + .02), F * .26), 0 if sg < 0 else 180))
    return _done(s, name, p, at, turn)


def wake(s, L, B, at=(0, 0, 0), turn=0, name='항적'):
    """White water behind and beside a ship (bow to -x); lies just over the sea."""
    m = bpy.data.materials.new('wake')
    if not m.node_tree:
        m.use_nodes = True
    n = Nodes(m.node_tree)
    c = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object'])
    mv = n('Value')
    if s.seconds:
        s.follow(mv.outputs[0], 'default_value', lambda t: t)
    x, y = c.outputs[0], n.math('ABSOLUTE', c.outputs[1])
    u = n.math('DIVIDE', n.math('ADD', x, L / 2 * s.u), s.u)             # metres behind the bow
    vec = n('CombineXYZ', in0=n.math('SUBTRACT', x, n.math('MULTIPLY', mv.outputs[0], 7. * s.u)), in1=c.outputs[1], in2=n.math('MULTIPLY', mv.outputs[0], .5))
    big = n('TexNoise', Vector=vec, Scale=.10, Detail=7., Roughness=.68).outputs[0]
    fine = n('TexNoise', Vector=vec, Scale=.55, Detail=8., Roughness=.7).outputs[0]
    arm = n.math('ADD', B * .42, n.math('MULTIPLY', n.math('POWER', n.math('MAXIMUM', u, .01), .74), .62))      # where the bow wave runs
    e = n.math('SUBTRACT', n.math('DIVIDE', y, s.u), arm)
    ahead = n.map(u, -1., 8.)
    bow = n.math('MULTIPLY', n.map(n.math('ABSOLUTE', n.math('ADD', e, n.math('MULTIPLY', n.math('SUBTRACT', big, .5), 14))), 0, 5.5, 1, 0), n.map(u, 0, L * 1.3, 1., .0))
    core = n.math('MULTIPLY', n.map(n.math('DIVIDE', y, s.u), B * .05, B * .72, .92, 0), n.math('MULTIPLY', n.map(u, L * .93, L * 1.02), n.map(u, L * 1.1, L * 4.2, 1, 0)))
    side = n.math('MULTIPLY', n.map(n.math('DIVIDE', y, s.u), B * .5, B * .66, 1, 0), n.map(u, 0, L * .3, .8, .45))
    side = n.math('MULTIPLY', side, n.map(u, L * .98, L * 1.03, 1, 0))
    a = n.math('MAXIMUM', n.math('MAXIMUM', bow, core), side)
    cov = n.map(n.math('ADD', n.math('MULTIPLY', a, .62), n.math('MULTIPLY', n.math('ADD', big, fine), .42)), .66, .92)
    cov = n.math('MULTIPLY', n.math('MULTIPLY', cov, n.map(a, .02, .2)), ahead)
    p = shader(m)
    n.put(p, 'Base Color', '#E6F0F1')
    n.put(p, 'Roughness', .75)
    n.put(p, 'Alpha', n.math('MULTIPLY', cov, .92))
    q = L * 5
    ob = s.mesh(name, [(-L * .56, -q * .3, 0), (q, -q * .3, 0), (q, q * .3, 0), (-L * .56, q * .3, 0)], [(0, 1, 2, 3)], m, smooth=0)
    s.put(ob, at, turn)
    ob.visible_shadow = False
    s.stage_parts.append(ob)
    return ob
