"""Machine parts and what they do: gears that mesh, bolts, bearings, springs; taken apart, cut open, driven by true ratios, drawn as a guide.

    from technical import gear, bolt, bearing, explode, apart, section, train, planetary, line_look

Every part is built along z with its foot at z = 0; put parts in a group and turn the group."""
import math
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from shapes import circle

STEEL = 'steel satin'


# ---- solids --------------------------------------------------------------------------------------------------------
def prism(s, name, outline, h, holes=(), at=(0, 0, 0), mat=STEEL, twist=0., chamfer=(0, 0), smooth=35):
    """An outline with holes, h high, twisted by `twist` degrees on the way up (helical teeth). chamfer = (foot, top), drawn towards the axis."""
    v, f = _prism([outline, *holes], h, twist, chamfer)
    return s.mesh(name, v, f, mat, at, smooth)


def _prism(loops, h, twist=0., chamfer=(0, 0), z0=0.):
    verts, faces = [], []
    steps = max(1, int(abs(twist) / 1.5))
    zs = [(z0 + chamfer[0] * bool(chamfer[0]) + (h - sum(chamfer)) * i / steps, 0) for i in range(steps + 1)]
    if chamfer[0]:
        zs.insert(0, (z0, chamfer[0]))
    if chamfer[1]:
        zs.append((z0 + h, chamfer[1]))
    _starts, caps = [], [[], []]
    for q, loop in enumerate(loops):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))
        loop = list(loop) if (area > 0) == (q == 0) else list(loop)[::-1]
        n, k0 = len(loop), len(verts)
        for z, c in zs:
            a = math.radians(twist) * (z - z0) / h
            for x, y in loop:
                r = math.hypot(x, y)
                g = (r - c if q == 0 else r + c) / r
                verts.append(((x * math.cos(a) - y * math.sin(a)) * g, (x * math.sin(a) + y * math.cos(a)) * g, z))
        for i in range(len(zs) - 1):
            for j in range(n):
                a, b = k0 + i * n + j, k0 + i * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
        for c, i in ((0, 0), (1, len(zs) - 1)):
            caps[c].append(list(range(k0 + i * n, k0 + i * n + n)))
    for c in (0, 1):
        idx = [i for lp in caps[c] for i in lp]
        tri = tessellate_polygon([[Vector((verts[i][0], verts[i][1], 0)) for i in lp] for lp in caps[c]])
        for t in tri:
            t = [idx[i] for i in t]
            p, q_, r = (verts[i] for i in t)
            up = (q_[0] - p[0]) * (r[1] - p[1]) - (q_[1] - p[1]) * (r[0] - p[0]) > 0
            faces.append(tuple(t if up == (c == 1) else t[::-1]))
    return verts, faces


def _join(*meshes):
    v, f = [], []
    for a, b in meshes:
        k = len(v)
        v += a
        f += [tuple(i + k for i in t) for t in b]
    return v, f


def teeth(z, m, tip=1., root=1.25, play=.97, n=9):
    """Outline of an involute gear, 20 degrees, first tooth on the x axis."""
    rp, rb = z * m / 2, z * m / 2 * math.cos(math.radians(20))
    ra, rf = rp + tip * m, max(rp - root * m, rp * .3)
    inv = lambda r: math.tan(math.acos(min(1, rb / r))) - math.acos(min(1, rb / r))
    half = lambda r: math.pi / (2 * z) * play + inv(rp) - inv(max(r, rb))
    flank = [(rf, half(rf) + .12 / z)] + [(r, half(r)) for r in np.linspace(rf + .3 * m, ra, n)]
    out = []
    for i in range(z):
        a = 2 * math.pi * i / z
        out += [(r * math.cos(a - t), r * math.sin(a - t)) for r, t in flank]
        out += [(r * math.cos(a + t), r * math.sin(a + t)) for r, t in flank[::-1]]
    return out


def gear(s, name, z, m, width, bore=0., at=(0, 0, 0), mat=STEEL, helix=0., web=True, hub=None, key=True, windows=0):
    """Involute gear with z teeth of module m: two gears of the same module mesh at a distance of m*(z1+z2)/2.
    helix: degrees of the teeth (the partner takes the other sign). web: thinner between rim and hub on big gears. windows: round openings in the web."""
    twist = math.degrees(width * math.tan(math.radians(helix)) / (z * m / 2))
    out, c = teeth(z, m), min(.12 * m, width * .08)
    rf, _r0 = z * m / 2 - 1.25 * m, bore / 2
    hole = _bore(bore, key) if bore else None
    hub = hub or bore * 1.7
    rim = rf - max(2.2 * m, .12 * rf)
    if not web or not bore or rim < hub / 2 * 1.25:
        return s.mesh(name, *_prism([out] + ([hole] if hole else []), width, twist, (c, c)), mat, at)
    t = width * .36
    parts = [_prism([out, circle(2 * rim, n=128)], width, twist, (c, c)),
             _prism([circle(hub, n=96), hole], width, 0, (c, c))]
    disc = [circle(2 * rim + .4 * m, n=128), circle(hub - .4 * m, n=96)]
    if windows:
        mid, d = (rim + hub / 2) / 2, (rim - hub / 2) * .62
        disc += [circle(d, (mid * math.cos(a), mid * math.sin(a)), 48) for a in np.arange(windows) * 2 * math.pi / windows]
    parts.append(_prism(disc, t, 0, (0, 0), (width - t) / 2))
    return s.mesh(name, *_join(*parts), mat, at)


def _bore(d, key=True):
    if not key or d < 6:
        return circle(d, n=96)
    b, k = d * .14, d * .13                                          # half width and depth of the key groove
    a0 = math.asin(b / (d / 2))
    p = [(d / 2 * math.cos(a), d / 2 * math.sin(a)) for a in np.linspace(math.pi / 2 + a0, math.pi / 2 - a0 + 2 * math.pi, 90)]
    return p + [(b, d / 2 + k), (-b, d / 2 + k)]


def ring_gear(s, name, z, m, width, outer, at=(0, 0, 0), mat=STEEL, holes=0, hole_d=0., hole_r=0.):
    """Gear with teeth on the inside (planetary gearboxes); holes on a circle through the rim if wanted."""
    hs = [circle(hole_d, (hole_r * math.cos(a), hole_r * math.sin(a)), 40) for a in np.arange(holes) * 2 * math.pi / max(1, holes)]
    return s.mesh(name, *_prism([circle(outer, n=192), teeth(z, m, 1.25, 1., 1.03), *hs], width), mat, at)


def rack(s, name, n, m, width, height, at=(0, 0, 0), mat=STEEL):
    """Straight teeth along x, n of them, lying with the teeth up."""
    p, a = math.pi * m, math.tan(math.radians(20))
    pts = [(0, -height)]
    for i in range(n):
        x = (i + .5) * p
        pts += [(x - p / 4 - 1.25 * m * a, -1.25 * m), (x - p / 4 + m * a, m), (x + p / 4 - m * a, m), (x + p / 4 + 1.25 * m * a, -1.25 * m)]
    pts += [(n * p, -height)]
    v, f = _prism([pts], width)
    return s.mesh(name, [(x, -z + width / 2, y + height) for x, y, z in v], f, mat, at)


# ---- bought parts ---------------------------------------------------------------------------------------------------
def _once(s, key, make, at, name):
    """Many equal parts share one mesh."""
    cache = s.__dict__.setdefault('_tech', {})
    try:
        c = s.copy(cache[key], name=name)
        c.parent, c.matrix_parent_inverse = None, Matrix()
        return s.put(c, at, 0)
    except (KeyError, ReferenceError):
        cache[key] = make()
        return s.put(cache[key], at)


def _thread(d, pitch, z0, z1, n=48):
    k = 6
    m = max(2, int((z1 - z0) / pitch * k))
    dep = .55 * pitch
    v, f = [], []
    for i in range(m + 1):
        z = z0 + (z1 - z0) * i / m
        fade = min(1, i / k, (m - i) / k)
        for j in range(n):
            u = (z / pitch - j / n) % 1
            r = d / 2 - dep * abs(2 * u - 1) * (.35 + .65 * fade) - (0 if 0 < i else dep)
            a = 2 * math.pi * j / n
            v.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(m):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            f.append((a, b, b + n, a + n))
    f += [tuple(range(n))[::-1], tuple(range(m * n, m * n + n))]
    return v, f


PITCH = {3: .5, 4: .7, 5: .8, 6: 1., 8: 1.25, 10: 1.5, 12: 1.75, 16: 2., 20: 2.5, 24: 3.}
AF = {3: 5.5, 4: 7, 5: 8, 6: 10, 8: 13, 10: 16, 12: 18, 16: 24, 20: 30, 24: 36}


def _hexagon(af):
    return [(af / math.sqrt(3) * math.cos(a), af / math.sqrt(3) * math.sin(a)) for a in np.arange(6) * math.pi / 3]


def _hexhead(af, h, both=False, n=96, bore=0.):
    """Hexagon with the round chamfer a real nut has."""
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v, f, k = [], [], math.tan(math.radians(30))
    for a in ang:                                                    # column by column: foot, edge of the chamfer, its other edge, top
        r = af / 2 / math.cos((a % (math.pi / 3)) - math.pi / 6)
        c = af / 2 * .95
        d = max(0, (r - c) * k)
        for q, z in ((c if both else r, 0), (r, d if both else 0), (r, h - d), (c, h)):
            v.append((q * math.cos(a), q * math.sin(a), z))
    for j in range(n):
        a, b = 4 * j, 4 * ((j + 1) % n)
        f += [(a + i, b + i, b + i + 1, a + i + 1) for i in range(0 if both else 1, 3)]
    foot, top = [4 * j for j in range(n)], [4 * j + 3 for j in range(n)]
    if not bore:
        return v, f + [tuple(foot[::-1]), tuple(top)]
    k = len(v)
    for z in (0, h):
        v += [(bore / 2 * math.cos(a), bore / 2 * math.sin(a), z) for a in ang]
    for j in range(n):
        i = (j + 1) % n
        f += [(foot[i], foot[j], k + j, k + i), (top[j], top[i], k + n + i, k + n + j), (k + i, k + j, k + n + j, k + n + i)]
    return v, f


def bolt(s, d, length, kind='socket', at=(0, 0, 0), mat=None, name=None, full=False, thread=True):
    """Metric bolt, head up, at = where the underside of its head sits (so it goes into the hole below `at`). kind: socket, hex, button. thread=False for drawings and far views."""
    p = PITCH.get(d, d * .15)
    mat = mat or {'socket': 'steel black satin #2B2C2F', 'hex': 'steel satin', 'button': 'steel satin'}[kind]

    def make():
        if kind == 'hex':
            top = _join(_hexhead(AF.get(d, 1.6 * d), .65 * d))
        else:
            w, h = (1.5 * d, d) if kind == 'socket' else (1.75 * d, .55 * d)
            hexa, dep = _hexagon(d * .8), h * .55
            top = _join(_prism([circle(w, n=64), hexa], dep, 0, (0, .07 * d), h - dep), _prism([circle(w, n=64)], h - dep, 0, (.03 * d, 0)))
        t = length if full or length <= 2.2 * d else 2 * d + 6
        shank = _prism([circle(d, n=48)], length - t + p, 0, (0, 0), -(length - t) - p) if length > t else ([], [])
        body = _join(top, _thread(d, p, -length, -(length - t)), shank) if thread else _join(top, _prism([circle(d, n=48)], length, 0, (d * .08, 0), -length))
        o = s.mesh(name or f'M{d}x{length}', *body, mat, smooth=32)
        return o
    return _once(s, ('bolt', kind, d, length, mat, full, thread), make, at, name)


def nut(s, d, at=(0, 0, 0), mat=STEEL, name=None):
    return _once(s, ('nut', d, mat), lambda: s.mesh(name or f'M{d} nut', *_hexhead(AF.get(d, 1.6 * d), .8 * d, True, bore=d), mat, smooth=32), at, name)


def washer(s, d, at=(0, 0, 0), mat=STEEL, name=None, spring=False):
    t = max(.5, d * .16)
    return _once(s, ('washer', d, mat, spring), lambda: s.lathe(name or f'M{d} washer', _ring(d * 1.06, d * (1.7 if spring else 2.), t, t * .15), mat=mat, turn=350 if spring else 360), at, name)


def _ring(di, do, h, e):
    a, b = di / 2, do / 2
    return [(a, e), (a + e, 0), (b - e, 0), (b, e), (b, h - e), (b - e, h), (a + e, h), (a, h - e), (a, e)]


def bush(s, name, inner, outer, h, at=(0, 0, 0), mat=STEEL, edge=None):
    """Ring, sleeve, spacer, seal."""
    e = min((outer - inner) * .12, h * .12, 1.) if edge is None else edge
    return s.lathe(name, _ring(inner, outer, h, e), at, mat)


def bearing(s, inner, outer, width, at=(0, 0, 0), name='베어링', balls=None, shield=None):
    """Ball bearing. The balls sit in a cage of their own: spin(result['cage']) at about .4 of the inner ring's speed.
    Returns the group; its parts are in group['parts'] order: outer ring, inner ring, cage. shield: a material closes it."""
    t = (outer - inner) / 2
    rm, db = (outer + inner) / 4, t * .60
    n = balls or int(math.pi * 2 * rm / (db * 1.35))
    e, w = min(t, width) * .06, width
    groove = [(db / 2 * 1.03 * math.cos(a), db / 2 * 1.03 * math.sin(a)) for a in np.linspace(-.72, .72, 15)]
    top = groove[-1]
    out = [(outer / 2 - e, 0), (outer / 2, e), (outer / 2, w - e), (outer / 2 - e, w), (rm + top[0] + e, w), (rm + top[0], w - e)] + \
          [(rm + x, w / 2 + y) for x, y in groove[::-1]] + [(rm + top[0], e), (rm + top[0] + e, 0), (outer / 2 - e, 0)]
    inn = [(inner / 2 + e, w), (inner / 2, w - e), (inner / 2, e), (inner / 2 + e, 0), (rm - top[0] - e, 0), (rm - top[0], e)] + \
          [(rm - x, w / 2 + y) for x, y in groove] + [(rm - top[0], w - e), (rm - top[0] - e, w), (inner / 2 + e, w)]
    a, b = s.lathe(name + ' 외륜', out[::-1], mat='steel'), s.lathe(name + ' 내륜', inn[::-1], mat='steel')
    ball = s.ball(name + ' 볼', db, (0, 0, 0), 'chrome')
    ball.data.transform(Matrix.Translation((0, 0, (w / 2 - db / 2) * s.u)))
    bs = s.ring(ball, n, rm)
    if shield:
        cage = [bush(s, name + ' 실드', 2 * (rm - top[0]) + .1 * t, 2 * (rm + top[0]) - .02 * t, w * .06, (0, 0, z), shield) for z in (w * .06, w * .88)]
    else:
        cage = [s.lathe(name + ' 케이지', _ring(2 * rm - db * .5, 2 * rm + db * .5, w * .05, w * .01), (0, 0, w / 2 + z - w * .025), 'brass satin') for z in (-db * .33, db * .33)]
    cg = s.group(name + ' 리테이너', *bs, *cage, at=(0, 0, 0))
    g = s.group(name, a, b, cg, at=(0, 0, 0))
    g['cage'] = cg.name
    return s.put(g, at)


def spring(s, name, d, wire, length, turns, at=(0, 0, 0), mat='steel'):
    """Compression spring with closed ends. Animate its length with s.grow(spring, time, to=(1, 1, .7))."""
    pts, n = [], int(turns * 28)
    for i in range(n + 1):
        t = i / n
        min(t, 1 - t) * turns
        z = wire / 2 + (length - wire) * np.interp(t, [0, 1 / turns, 1 - 1 / turns, 1], [0, wire / length, 1 - wire / length, 1])
        a = 2 * math.pi * turns * t
        pts.append(((d - wire) / 2 * math.cos(a), (d - wire) / 2 * math.sin(a), z))
    return s.tube(name, pts, wire, at, mat, smooth=False)


def shaft(s, name, steps, at=(0, 0, 0), mat=STEEL, key=None):
    """Turned shaft from [(diameter, length), ...] upwards with small chamfers. key=(z, length): a feather key let into it."""
    p, z = [(0, 0)], 0.
    for i, (d, l) in enumerate(steps):
        c = min(d * .035, l * .2, 1.2)
        up, dn = i + 1 < len(steps) and steps[i + 1][0] > d, i and steps[i - 1][0] > d
        p += [(d / 2, z)] if dn else [(d / 2 - c, z), (d / 2, z + c)]
        z += l
        p += [(d / 2, z)] if up else [(d / 2, z - c), (d / 2 - c, z)]
    ob = s.lathe(name, p + [(0, z)], at, mat)
    if key:
        d = np.interp(key[0] + key[1] / 2, np.cumsum([l for _, l in steps]), [d for d, _ in steps], left=steps[0][0]) if len(steps) > 1 else steps[0][0]
        z = 0.
        for dd, l in steps:
            if z <= key[0] + key[1] / 2 < z + l:
                d = dd
            z += l
        b = d * .28
        k = s.box(name + ' 키', b, d * .26, key[1], (0, d / 2 - d * .13 + d * .12, key[0]), r=0, edge=b * .04, mat='brass satin')
        k.parent = ob
    return ob


# ---- motion with true ratios -----------------------------------------------------------------------------------------
def phase(z1, a1, z2, toward, inside=False):
    """Turn (degrees) of a gear with z2 teeth so that it meshes with a gear z1 standing at a1; toward = direction from gear 1 to gear 2.
    inside: gear 2 runs inside the ring gear z1."""
    p = ((toward - a1) * z1 / 360) % 1
    return toward - p * 360 / z2 if inside else toward + 180 - ((.5 - p) % 1) * 360 / z2


def train(s, turns, gears, time=None, axis='z'):
    """Gears driving one another: gears = [(object or [objects on one shaft], teeth), ...]; the first makes `turns` turns.
    Two wheels on one shaft: (objects, teeth driven, teeth driving)."""
    w, before = turns, None
    for g in gears:
        if before is not None:
            w = -w * before / g[1]
        for o in g[0] if isinstance(g[0], (list, tuple)) else [g[0]]:
            s.spin(o, w, axis, time)
        before = g[-1]
    return w


def planetary(s, sun, planets, carrier, zs, zr, turns, time=None):
    """Sun drives, ring stands still, the carrier (with the planets under it) goes out slower. Returns the ratio."""
    zp, i = (zr - zs) / 2, 1 + zr / zs
    s.spin(sun, turns, time=time)
    s.spin(carrier, turns / i, time=time)
    for p in planets:
        s.spin(p, -(turns - turns / i) * zs / zp, time=time)
    return i


# ---- taking apart ----------------------------------------------------------------------------------------------------
def _spread(s, parts, gap, axis, still):
    """How far each part has to go so that all stand one behind the other with `gap` between them."""
    ax = 'xyz'.index(axis.strip('+-'))
    sets = [p if isinstance(p, (list, tuple)) else [p] for p in parts]
    par = sets[0][0].parent
    inv = np.array((par.matrix_world if par else Matrix()).inverted())
    span, trees = [], [s.tree(list(q)) for q in sets]
    s.deps()
    for i, q in enumerate(sets):                                     # a planet hangs on its carrier but goes its own way
        other = {o for j, tr in enumerate(trees) if j != i and len(tr) < len(trees[i]) for o in tr}
        p = s.points([o for o in s.parts(trees[i]) if o not in other]) @ inv[:3, :3].T + inv[:3, 3]
        span.append((p[:, ax].min() / s.u, p[:, ax].max() / s.u))
    gaps = gap if isinstance(gap, (list, tuple)) else [gap] * (len(sets) - 1)
    off, end = [0.], span[0][1]
    for (a, b), g in zip(span[1:], gaps):
        off.append(end + g - a)
        end = end + g + b - a
    off = [o - off[still] for o in off]
    own = []
    for i, q in enumerate(sets):
        up = next((off[j] for j, r in enumerate(sets) if j != i and _under(q[0], r)), 0.)
        own.append(off[i] - up)
    return sets, [Vector([o if i == ax else 0 for i in range(3)]) for o in own]


def _under(o, group):
    while o.parent:
        o = o.parent
        if o in group:
            return True
    return False


def explode(s, parts, gap, open, close=None, axis='z', still=0, ease='heavy', overlap=.55):
    """Parts in their order along the axis (a list inside counts as one: the bolts) move apart one after the other until `gap` lies between neighbours.
    open=(from, to) and close=(from, to) in seconds, or close=t: together again on the cut at t. still = number of the part that stays. The farthest starts first and they come back in the opposite order. Returns the offsets."""
    sets, off = _spread(s, parts, gap, axis, still)
    order = sorted(range(len(sets)), key=lambda i: -off[i].length)
    n = max(1, sum(o.length > 0 for o in off))
    if isinstance(close, (int, float)):                              # together again on a cut
        for q, o in zip(sets, off):
            for x in q:
                s.jump(x, close, by=tuple(-o))
        close = None
    for (t0, t1), sign in [(open, 1)] + ([(close, -1)] if close else []):
        step = (t1 - t0) * (1 - overlap) / max(1, n - 1)
        d = (t1 - t0) - step * (n - 1)
        for r, i in enumerate(order[:n]):
            a = t0 + (r if sign > 0 else n - 1 - r) * step
            for o in sets[i]:
                s.move(o, (a, a + d), by=tuple(off[i] * sign), ease=ease if sign > 0 else 'glide')
    return off


def apart(s, parts, gap, axis='z', still=0):
    """The same as explode() for a still picture: the parts are simply put there."""
    sets, off = _spread(s, parts, gap, axis, still)
    for q, d in zip(sets, off):
        for o in q:
            o.location += d * s.u
    s.deps()
    return off


def extent(s, thing, t):
    """Something for camera(...) that is as big as `thing` is at second t (taken apart, driven out)."""
    s.bake()
    s.scene.frame_set(round(s.frame(t)))
    p = s.points(thing)
    s.unbake()
    s.scene.frame_set(1)
    lo, hi = p.min(0), p.max(0)
    out = []
    for i in range(8):
        e = bpy.data.objects.new('extent', None)
        s.scene.collection.objects.link(e)
        e.location = [(lo, hi)[i >> k & 1][k] for k in range(3)]
        out.append(e)
    return out


# ---- cutting open ----------------------------------------------------------------------------------------------------
def section(s, things, tool, mat='plastic matt #C8402B', live=False):
    """Take the tool's volume out of all things and show the cut faces in `mat` (a colour says 'this was cut'). Leave out what should stay whole: shafts, balls, bolts.
    live=True keeps the tool as a hidden thing that can move: the cut opens in the film. Returns the tool or None."""
    m = s.mat(mat)
    s.paint(tool, m)
    for t in s.parts(tool):
        t.modifiers.clear()
    for o in s.parts(things):
        if o.data.users > 1:
            o.data = o.data.copy()
        if m.name not in o.data.materials:
            o.data.materials.append(m)
        len(o.modifiers)
        for t in s.parts(tool):
            b = o.modifiers.new('cut', 'BOOLEAN')
            b.operation, b.object, b.solver, b.use_self = 'DIFFERENCE', t, 'EXACT', True
            b.material_mode = 'TRANSFER'
            o.modifiers.move(len(o.modifiers) - 1, 0)
        if not live:
            s._bake(o)
            s._finish(o)
    if live:
        for t in s.parts(tool):
            t.hide_render, t.display_type = True, 'WIRE'
        own, gone = s._own, set(s.tree(tool))                          # not a thing to look at: light and camera don't measure it
        s._own = lambda: [o for o in own() if o not in gone]
        return tool
    s.remove(tool)


def quarter(s, thing, size=None, turn=0, axis='z'):
    """A tool for section(): the quarter towards the viewer's right, from the axis of the thing outwards."""
    lo, hi = s.bounds(thing)
    L = max(b - a for a, b in zip(lo, hi)) * 2
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    ob = s.mesh('절개', [(x * L, -y * L, z * L - L / 2) for x in (0, 1) for y in (0, 1) for z in (0, 1)],
                [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], None, tuple(c), smooth=0)
    rot = {'z': (0, 0, 0), 'x': (0, math.pi / 2, 0), 'y': (math.pi / 2, 0, 0)}[axis]
    ob.rotation_euler = rot
    ob.rotation_euler.rotate_axis('Z', math.radians(turn))
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


# ---- drawn looks -------------------------------------------------------------------------------------------------------
def line_look(s, things=None, paper='#FFFFFF', fill='#FFFFFF', line='#17191C', width=.0016, accent=None, shade=.0, angle=35):
    """A line drawing like in an assembly guide or a manual: fill colour, outlines, creases. accent = {object: colour} for the part this step is about.
    shade 0..1 adds a soft grey on the sides that turn away. width = share of the picture's height. blueprint: paper='#12386B', fill='#12386B', line='#CFE3FF'."""
    things = things if things is not None else s._own()
    def paint(o, c):
        key = f'drawn {c} {shade}'
        if key not in s._mats:
            m = bpy.data.materials.new(key)
            if not m.node_tree:
                m.use_nodes = True
            from nodes import Nodes, lin
            t = m.node_tree
            t.nodes.clear()
            n = Nodes(t)
            d = n('VectorMath', operation='DOT_PRODUCT', in0=n('NewGeometry').outputs['Normal'], in1=(-.42, -.35, .84)).outputs['Value']
            col = lin(c)
            f = n.map(d, -.9, .75, 1 - shade, 1.)
            t.links.new(n('Emission', Color=col, Strength=f).outputs[0], n('OutputMaterial').inputs[0])
            s._mats[key] = m
        for q in s.parts(o):
            q.data.materials.clear()
            q.data.materials.append(s._mats[key])
    paint(things, fill)
    for o, c in (accent or {}).items():
        paint(o, c)
    s.remove(*s.stage_parts, *s.lights.values())
    s.stage_parts, s.lights = [], {}
    s.world(paper, 0)
    s.back, s.scene.render.film_transparent = paper, True
    s.finish(0, 0, 0).tone('plain')
    r, vl = s.scene.render, s.layer
    r.use_freestyle = vl.use_freestyle = True
    r.line_thickness_mode, r.line_thickness = 'RELATIVE', width * 480
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(180 - angle)
    from nodes import lin
    for old in list(fs.linesets):
        fs.linesets.remove(old)
    for nm, th, kinds in (('outline', 1.7, ('select_external_contour',)), ('inside', 1., ('select_silhouette', 'select_crease', 'select_border'))):
        ls = fs.linesets.new(nm)
        for k in ('select_silhouette', 'select_crease', 'select_border', 'select_external_contour', 'select_contour', 'select_edge_mark', 'select_material_boundary', 'select_ridge_valley', 'select_suggestive_contour'):
            setattr(ls, k, k in kinds)
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new(nm)
        ls.linestyle.color, ls.linestyle.thickness = lin(line)[:3], th
        ls.linestyle.caps = 'ROUND'
    first = s._quiet

    def quiet(fn):                                                     # the line renderer warns about every edge of a cut body
        keep, null = os.dup(2), os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 2)
        try:
            return first(fn)
        finally:
            os.dup2(keep, 2)
            os.close(keep)
            os.close(null)
    s._quiet = quiet
    return s
