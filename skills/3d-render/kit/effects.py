"""Cloth, falling things, breaking things, smoke, swarms of thousands, and any motion you can calculate.

    from effects import along, cloth, rigid, shatter, swarm, record, smoke

Everything is worked out once while the script is read and written down frame by frame, so every frame of the film is fixed: it can be
rendered in any order and goes on after an interruption. Sizes, places and speeds in studio units; `like` says how big the main thing should
feel in metres (a 10 cm box with like=1 moves as slowly as a 1 m box: small things filmed at true speed look like toys)."""
import hashlib
import math
import os
import struct
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def along(points, smooth=True):
    """f(0..1) -> Vector: even speed on a line through the points, for s.follow(ob, 'location', lambda t: f(t / 4) * s.u)."""
    from shapes import spline
    p = np.array(spline(points, 24) if smooth else points, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    d /= d[-1]
    return lambda u: Vector([float(np.interp(u, d, p[:, i])) for i in range(p.shape[1])])


# ---- written-down motion ----
def _pc2(s, name, frames):
    """[(n, 3) array per film frame], in Blender metres, own space of the object -> file."""
    path = s.work('cache', ''.join(c if c.isalnum() else '_' for c in f'{s.name}_{name}') + '.pc2')
    with open(path, 'wb') as f:
        f.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, len(frames[0]), 0., 1., len(frames)))
        for a in frames:
            f.write(np.ascontiguousarray(a, '<f4').tobytes())
    return path


def _play(ob, path):
    m = ob.modifiers.new('film', 'MESH_CACHE')
    m.cache_format, m.filepath, m.frame_start = 'PC2', path, 1
    m.forward_axis, m.up_axis = 'POS_Y', 'POS_Z'
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return ob


def record(s, ob, fn):
    """Move every point of a mesh by your own rule: fn(points (n, 3) at rest, t seconds) -> points, in studio units and the thing's own space. Waves, bending, breathing, morphing."""
    n = len(ob.data.vertices)
    a = np.empty(n * 3, 'f')
    ob.data.vertices.foreach_get('co', a)
    rest = a.reshape(-1, 3).astype(float) / s.u
    return _play(ob, _pc2(s, ob.name, [np.asarray(fn(rest.copy(), f / s.fps)) * s.u for f in range(s.scene.frame_end + 1)]))


def pool(s, name, thing, mat='water', size=None, rings=1., calm=1., others=((2.6, 1.9), (-2.8, -.7), (.7, -3.7)), sink=.06, turning=None, seed=3):
    """The thing stands in a liquid: rings run out from it, others cross them from far places, a slow swell lies under all, and the liquid climbs a little up its foot. In a film it moves. Light it with s.light_wall().
    mat: 'gold polished #CFA06A', 'water', 'juice #…', 'black metal polished'. rings: how high they are; calm: 2 is nearly a mirror; others: [(x, y) in sizes of the thing]; sink: how deep it stands in it, share of its height (the thing is lowered); turning(t) -> degrees when the thing turns."""
    lo, hi = np.array(s.bounds(thing))
    S, mid = float(max(hi - lo)), (lo + hi) / 2
    d = sink * (hi[2] - lo[2])
    level = lo[2]
    s.put(thing, at=(thing.location.x / s.u, thing.location.y / s.u, thing.location.z / s.u - d))
    foot = s.points(thing) / s.u
    foot = foot[foot[:, 2] < level + .12 * (hi[2] - lo[2])][:, :2]
    hull = _hull(foot) - mid[:2]
    n, R, k = 460, size or 28 * S, S / 118
    g = np.linspace(-1, 1, n)
    g = np.sign(g) * np.abs(g) ** 2.6 * R
    X, Y = np.meshgrid(g, g)
    r, near = np.hypot(X, Y), np.hypot(X, Y) < 1.2 * np.hypot(*hull.T).max()
    q = np.random.default_rng(seed)
    swell = [(q.uniform(0, 6.28), q.uniform(12, 60) * k, q.uniform(0, 6)) for _ in range(12)]
    inner = np.hypot(*hull.T).max()

    def ring(x, y, l, far, t, v=26.):
        a = (np.hypot(X - x * S, Y - y * S) - v * k * t) / (l * k)
        return k * np.sin(a + .8 * np.sin(a / 4.7)) * np.exp(-np.hypot(X - x * S, Y - y * S) / (far * k))

    def at(_, t):
        z = rings * (1.2 * ring(0, 0, 5.2, 150, t) * np.clip((r - .6 * inner) / inner, 0, 1) + .22 * ring(0, 0, 2.3, 90, t, 16.) * np.clip((r - .7 * inner) / (.7 * inner), 0, 1))
        for i, (x, y) in enumerate(others):
            z = z + rings * (.65, .45, .35)[i % 3] * ring(x, y, (8.5, 5.6, 7.7)[i % 3], (260, 190, 170)[i % 3], t)
        for a, l, p in swell:
            z = z + .0045 * l * np.sin((X * math.cos(a) + Y * math.sin(a)) / l + p + 9 * t / math.sqrt(l / k))
        z = z / calm
        w = math.radians(turning(t) - turning(0)) if turning else 0.
        x, y = X[near] * math.cos(w) + Y[near] * math.sin(w), -X[near] * math.sin(w) + Y[near] * math.cos(w)
        z[near] += .022 * S * np.exp(-np.maximum(_outside(x, y, hull), 0) / (.02 * S))
        return np.column_stack([X.ravel() + mid[0], Y.ravel() + mid[1], z.ravel() + level])
    i = np.arange(n * n).reshape(n, n)
    faces = np.column_stack([i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()])
    ob = s.mesh(name, at(None, 0.).tolist(), faces.tolist(), mat, smooth=180)
    s.paint(ob, mat, Roughness=.05)
    if s.seconds:
        record(s, ob, at)
    s.stage_parts.append(ob)
    return ob


def _hull(P):
    """The outline round points, against the clock."""
    P = sorted(map(tuple, np.round(P, 4)))
    P = sorted(set(P))
    half = []
    for row in (P, P[::-1]):
        h = []
        for p in row:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        half += h[:-1]
    return np.array(half)


def _outside(x, y, hull):
    """How far points lie outside an outline (inside: below 0)."""
    a, b = hull, np.roll(hull, -1, 0)
    e = b - a
    px, py = x[:, None] - a[:, 0], y[:, None] - a[:, 1]
    u = np.clip((px * e[:, 0] + py * e[:, 1]) / np.maximum(1e-12, (e ** 2).sum(1)), 0, 1)
    d = np.hypot(px - u * e[:, 0], py - u * e[:, 1]).min(1)
    return np.where((e[:, 0] * py - e[:, 1] * px >= 0).all(1), -d, d)


def draw(s, name, points, d, mat='plastic matt', time=None, ease='glide', smooth=True, back=False, closed=False):
    """A line that draws itself along 3D points from time[0] to time[1]: a route, an arc, a growing stem, a current. back=(from, to) in seconds: it runs out at its beginning, like a comet."""
    from shapes import spline
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', d / 2 * s.u, 6, True
    cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = 'SPLINE'
    pts = spline(points, 16, closed) if smooth else points
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*(float(c) * s.u for c in q), 1)
    sp.use_smooth, sp.use_cyclic_u = True, closed
    ob = bpy.data.objects.new(name, cu)
    s.scene.collection.objects.link(ob)
    s.paint(ob, mat)
    for path, tm in (('bevel_factor_end', time), ('bevel_factor_start', back)):
        if tm:
            g = s._ramp(tm, ease)
            s.follow(cu, path, lambda t, g=g: min(1., max(0., g(t))))
    if time:
        s.follow(ob, 'hide_render', lambda t: t <= time[0] or bool(back and t >= back[1]))
    return ob


# ---- the hidden stage for simulations ----
def _known(s, name, *what):
    """The same simulation asked for again (next draft, final) comes from the file it was written to."""
    h = hashlib.md5()
    for w in what:
        h.update(np.ascontiguousarray(w).tobytes() if isinstance(w, np.ndarray) else repr(w).encode())
    return s.work('cache', f"{''.join(c if c.isalnum() else '_' for c in f'{s.name}_{name}')}_{h.hexdigest()[:10]}.npy")


class _Lab:
    """A second scene in which things are as big as they should feel, gravity is real and nothing of the film is touched."""

    def __init__(self, s, things, like, settle):
        self.s = s
        p = s.points(things)
        self.k = like / float(np.ptp(p, 0).max())                         # studio metres -> lab metres
        self.pre = round(settle * s.fps)
        self.sc = bpy.data.scenes.new('lab')
        self.sc.render.fps, self.sc.render.fps_base = s.scene.render.fps, s.scene.render.fps_base
        self.n = s.scene.frame_end + 1
        self.sc.frame_start, self.sc.frame_end = 1, self.pre + self.n
        self.made = []

    def body(self, ob, local=False):
        """The finished surface of ob as a plain mesh in the lab; local keeps its pivot."""
        dg = self.s.deps()
        e = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e, depsgraph=dg)
        w = ob.matrix_world
        if local:
            loc, rot, sca = w.decompose()
            me.transform(Matrix.Scale(self.k, 4) @ Matrix.Diagonal((*sca, 1)))
        else:
            me.transform(Matrix.Scale(self.k, 4) @ w)
        me.materials.clear()
        c = bpy.data.objects.new('lab ' + ob.name, me)
        self.sc.collection.objects.link(c)
        if local:
            c.rotation_mode = 'QUATERNION'
            c.location, c.rotation_quaternion = loc * self.k, rot
        self.made.append(c)
        return c

    def frames(self):
        """Runs the time; yields film frames 0 .. n-1 after the settling."""
        lay = self.sc.view_layers[0]
        for f in range(1, self.pre + self.n + 1):
            self.sc.frame_set(f)
            if f % 30 == 0:
                print(f'· simulation {f}/{self.pre + self.n}', flush=True)
            if f > self.pre:
                yield f - self.pre - 1, lay.depsgraph

    def close(self):
        w = self.sc.rigidbody_world
        cols = [c for c in (w.collection, w.constraints) if c] if w else []
        for o in self.made:
            me = o.data
            bpy.data.objects.remove(o)
            if me and not me.users:
                bpy.data.meshes.remove(me)
        bpy.data.scenes.remove(self.sc)
        for c in cols:
            bpy.data.collections.remove(c)


CLOTH = {'silk': (.15, 12, .35, .8), 'satin': (.2, 8, .5, 1.), 'cotton': (.3, 15, .8, 1.), 'canvas': (.6, 40, 8, 1.5), 'heavy': (.8, 30, 3, 1.), 'paper': (.2, 80, 25, 1.2)}


def sheet(s, name, w, d, at=(0, 0, 0), mat='fabric', parts=70, upright=False):
    """A flat cloth with an even net (parts squares along the longer side; 70 is quick, 100-110 has finer folds and takes three times as long), lying, or hanging with upright=True (at = middle of its lower edge)."""
    k = max(w, d) / parts
    nx, ny = max(2, round(w / k)), max(2, round(d / k))
    xy = [(w * (i / nx - .5), d * (j / ny - (0 if upright else .5))) for j in range(ny + 1) for i in range(nx + 1)]
    v = [(x, 0, y) if upright else (x, y, 0) for x, y in xy]
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    return s.mesh(name, v, f, mat, at, smooth=180, uv=[(x / w + .5, y / d + (0 if upright else .5)) for x, y in xy])


def cloth(s, ob, on=(), kind='cotton', like=1.2, settle=0., pin=None, pull=None, wind=None, thick=None, floor=None, smooth=2):
    """Let a sheet fall over things, hang, or be drawn away. on: what it falls on (these stand still). kind: silk, satin, cotton, canvas, heavy, paper.
    settle: seconds that pass before the film starts (a cover already lying there). pin: fn(x, y, z) -> True for points that are held.
    pull: fn(t, points of the held ones) -> where they are at t. wind: (x, y, z) strength 1 = breeze. thick: thickness of the cloth. floor: height of a floor under it."""
    on = list(on) if isinstance(on, (list, tuple)) else [on]
    s.deps()
    own = np.array([ob.matrix_world @ v.co for v in ob.data.vertices]) / s.u
    held = np.array([bool(pin(*p)) for p in own]) if pin else np.zeros(len(own), bool)
    n = s.scene.frame_end + 1
    path = [np.asarray(pull(f / s.fps, own[held].copy()), float) for f in range(n)] if pull and held.any() else None
    file = _known(s, ob.name, own, s.points(on) if on else 0, held, np.array(path) if path else 0, kind, like, settle, wind, floor, n, s.fps, CLOTH[kind])
    out = np.load(file) if os.path.exists(file) else _cloth(s, ob, on, kind, like, settle, own, held, path, wind, floor)
    np.save(file, np.asarray(out, 'f'))
    _play(ob, _pc2(s, ob.name, out))
    if thick:
        m = ob.modifiers.new('thick', 'SOLIDIFY')
        m.thickness, m.offset = thick * s.u, 0
    if smooth:
        m = ob.modifiers.new('soft', 'SUBSURF')
        m.levels = m.render_levels = smooth
    return ob


def _cloth(s, ob, on, kind, like, settle, own, held, path, wind, floor):
    lab = _Lab(s, [ob, *on], like, settle)
    try:
        c, w0 = lab.body(ob), ob.matrix_world.copy()
        rest = np.array([v.co for v in c.data.vertices])
        for o in s.parts(on) if on else []:
            q = lab.body(o)
            q.modifiers.new('hit', 'COLLISION')
            q.collision.thickness_outer, q.collision.cloth_friction = .006 * like, 12
        if floor is not None:
            a = 8 * like
            me = bpy.data.meshes.new('lab floor')
            me.from_pydata([(x * a, y * a, floor * s.u * lab.k) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
            q = bpy.data.objects.new('lab floor', me)
            lab.sc.collection.objects.link(q)
            lab.made.append(q)
            q.modifiers.new('hit', 'COLLISION')
            q.collision.thickness_outer, q.collision.cloth_friction = .004 * like, 15
        if held.any():
            g = c.vertex_groups.new(name='held')
            g.add([int(i) for i in np.nonzero(held)[0]], 1., 'REPLACE')
            if path:
                fr = []
                for f in range(1, lab.pre + lab.n + 1):
                    a = rest.copy()
                    u = min(1., (f - 1) / max(1, .6 * lab.pre))                # while it settles the held points go to where the film begins
                    u = u * u * (3 - 2 * u)
                    a[held] = rest[held] * (1 - u) + path[max(0, f - 1 - lab.pre)] * s.u * lab.k * u if f <= lab.pre else path[f - 1 - lab.pre] * s.u * lab.k
                    fr.append(a)
                _play(c, _pc2(s, ob.name + ' pull', fr))
        mass, tension, bend, damp = CLOTH[kind]
        m = c.modifiers.new('cloth', 'CLOTH')
        q = m.settings
        q.quality, q.mass, q.air_damping = 8, mass, damp
        q.tension_stiffness = q.compression_stiffness = tension
        q.shear_stiffness, q.bending_stiffness = tension / 2, bend
        q.tension_damping = q.compression_damping = q.shear_damping = 8
        if held.any():
            q.vertex_group_mass, q.pin_stiffness = 'held', 1.
        k = m.collision_settings
        k.collision_quality, k.distance_min = 3, .004 * like
        k.use_self_collision, k.self_distance_min, k.self_friction = True, .004 * like, 6
        m.point_cache.frame_start, m.point_cache.frame_end = 1, lab.sc.frame_end
        if wind:
            e = bpy.data.objects.new('wind', None)
            lab.sc.collection.objects.link(e)
            with bpy.context.temp_override(scene=lab.sc, view_layer=lab.sc.view_layers[0], object=e, active_object=e):
                bpy.ops.object.forcefield_toggle()
            e.field.type, e.field.strength, e.field.noise = 'WIND', Vector(wind).length * 90, 4
            e.rotation_euler = Vector(wind).to_track_quat('Z', 'Y').to_euler()
            e.field.flow = .4
            lab.made.append(e)
        back, out = np.array(w0.inverted() @ Matrix.Scale(1 / lab.k, 4)), []
        for f, dg in lab.frames():
            me = c.evaluated_get(dg).data
            a = np.empty(len(me.vertices) * 3, 'f')
            me.vertices.foreach_get('co', a)
            out.append(a.reshape(-1, 3) @ back[:3, :3].T + back[:3, 3])
    finally:
        lab.close()
    return out


def rigid(s, falling, still=(), like=.6, settle=0., bounce=.35, friction=.6, push=None, sleep=None, floor=None, shape='CONVEX_HULL', weight=None):
    """Things fall, roll, collide, topple. falling: those that move. still: what they hit (true shape, may be hollow). floor: height of a floor.
    push: {thing: (vx, vy, vz)} a shove at the start, studio units a second. sleep: {thing: seconds} waits in the air (or stands firm) until then: this is how a stream of balls is made.
    shape: CONVEX_HULL, SPHERE, BOX, CYLINDER, or MESH for hollow ones. weight: {thing: kg}. Afterwards every thing has its keys; s.follow is what writes them."""
    falling, still = list(s.tree(falling) if not isinstance(falling, (list, tuple)) else falling), list(still) if isinstance(still, (list, tuple)) else [still]
    lab = _Lab(s, [*falling, *still], like, settle)
    push, sleep, weight = push or {}, sleep or {}, weight or {}
    k = lab.k * s.u                                                       # studio units -> lab metres
    try:
        lay = lab.sc.view_layers[0]
        with bpy.context.temp_override(scene=lab.sc, view_layer=lay):
            bpy.ops.rigidbody.world_add()
        w = lab.sc.rigidbody_world
        w.collection = bpy.data.collections.new('lab bodies')
        w.substeps_per_frame, w.solver_iterations = 24, 30
        w.point_cache.frame_start, w.point_cache.frame_end = 1, lab.sc.frame_end

        def body(c, kind, sh):
            w.collection.objects.link(c)
            lay.update()
            if c.rigid_body is None:
                with bpy.context.temp_override(scene=lab.sc, view_layer=lay, object=c, active_object=c, selected_objects=[c], selected_editable_objects=[c]):
                    bpy.ops.rigidbody.object_add()
            r = c.rigid_body
            r.type, r.collision_shape, r.restitution, r.friction = kind, sh, bounce, friction
            r.use_margin, r.collision_margin = True, .0004 * like
            r.linear_damping, r.angular_damping = .04, .12
            return r
        cs = {}
        for o in falling:
            c = cs[o] = lab.body(o, local=True)
            r = body(c, 'ACTIVE', shape)
            r.mass = weight.get(o, max(.02, 600 * np.prod([max(v, 1e-4) for v in c.dimensions])))
            t0 = sleep.get(o, 0)
            if o in push or t0 > 0:
                f0, v = round(t0 * s.fps) + lab.pre + 1, Vector(push.get(o, (0, 0, 0))) * k / s.fps
                p = c.location.copy()
                for f, q in ((f0, p), (f0 + 2, p + 2 * v)):
                    c.location = q
                    c.keyframe_insert('location', frame=f)
                r.kinematic = True
                r.keyframe_insert('kinematic', frame=1)
                r.keyframe_insert('kinematic', frame=f0 + 1)
                r.kinematic = False
                r.keyframe_insert('kinematic', frame=f0 + 2)
        for o in s.parts(still) if still else []:
            body(lab.body(o), 'PASSIVE', 'MESH')
        if floor is not None:
            import bmesh
            bm, me = bmesh.new(), bpy.data.meshes.new('lab floor')
            bmesh.ops.create_cube(bm, size=1.)
            bm.to_mesh(me)
            bm.free()
            q = bpy.data.objects.new('lab floor', me)
            lab.sc.collection.objects.link(q)
            lab.made.append(q)
            q.scale, q.location = (60 * like, 60 * like, 2 * like), (0, 0, floor * k - like)
            body(q, 'PASSIVE', 'BOX')
        n = lab.n
        loc, rot = {o: np.empty((n, 3)) for o in falling}, {o: np.empty((n, 4)) for o in falling}
        for f, dg in lab.frames():
            for o, c in cs.items():
                m = c.evaluated_get(dg).matrix_world
                loc[o][f] = m.translation / lab.k
                rot[o][f] = m.to_quaternion()
    finally:
        lab.close()
    for o in falling:
        q = rot[o]
        for i in range(1, n):
            if q[i] @ q[i - 1] < 0:
                q[i] *= -1
        inv = (o.parent.matrix_world @ o.matrix_parent_inverse).inverted() if o.parent else Matrix()
        o.rotation_mode = 'QUATERNION'

        def at(t, a):
            x = min(n - 1, max(0., t * s.fps))
            i = min(n - 2, int(x))
            return a[i] + (a[i + 1] - a[i]) * (x - i)
        s.follow(o, 'location', lambda t, a=loc[o], v=inv: v @ Vector(at(t, a)))
        s.follow(o, 'rotation_quaternion', lambda t, a=q, v=inv: v.to_quaternion() @ Quaternion(at(t, a)).normalized())
    return falling


def shatter(s, ob, n=40, seed=1, at=None, inside=None):
    """Break a closed solid into n pieces that fit together; at=(x, y, z) makes them smaller there (where it was hit). inside: material of the broken faces. Then rigid(s, pieces, ...)."""
    import bmesh
    rnd = np.random.default_rng(seed)
    dg = s.deps()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    me.transform(ob.matrix_world)
    for k in ('custom_normal', 'sharp_edge'):                            # shading of the whole block would blacken the pieces
        if k in me.attributes:
            me.attributes.remove(me.attributes[k])
    v = np.array([p.co for p in me.vertices])
    lo, hi = v.min(0), v.max(0)
    seeds = lo + rnd.random((n, 3)) * (hi - lo)
    if at is not None:
        c = np.array(at) * s.u
        k = rnd.random((n, 1)) ** 1.2
        near = np.arange(n) < n * .7
        seeds[near] = np.clip(c + (seeds[near] - c) * k[near] * .6, lo, hi)
    out, mats = [], [m for m in ob.data.materials]
    if inside:
        mats.append(s.mat(inside))
    for i, p in enumerate(seeds):
        bm = bmesh.new()
        bm.from_mesh(me)
        far = max((x.co - Vector(p)).length for x in bm.verts)
        for j in np.argsort(np.linalg.norm(seeds - p, axis=1))[1:]:
            q = seeds[j]
            if np.linalg.norm(q - p) > 2 * far:                         # no farther seed can touch this piece
                break
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(p + q) / 2, plane_no=q - p, clear_outer=True)
            e = [x for x in r['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
            if e:
                new = bmesh.ops.holes_fill(bm, edges=e, sides=0)['faces']
                for x in new:
                    x.material_index, x.smooth = max(0, len(mats) - 1), False
            if not bm.verts:
                break
            far = max((x.co - Vector(p)).length for x in bm.verts)
        if len(bm.verts) > 3:
            mid = sum((x.co for x in bm.verts), Vector()) / len(bm.verts)
            bmesh.ops.translate(bm, verts=bm.verts, vec=-mid)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            m2 = bpy.data.meshes.new(f'{ob.name} {i}')
            bm.to_mesh(m2)
            for x in mats:
                m2.materials.append(x)
            m2.set_sharp_from_angle(angle=math.radians(30))
            o = bpy.data.objects.new(m2.name, m2)
            s.scene.collection.objects.link(o)
            o.location = mid
            out.append(o)
        bm.free()
    bpy.data.meshes.remove(me)
    s.remove(ob)
    return out


# ---- thousands of things ----
def swarm(s, name, things, fn, pick=None):
    """Up to a few hundred thousand copies that move by your rule. things: one or several finished objects (they become the pattern and vanish themselves).
    fn(t) -> places (n, 3), or (places, sizes), or (places, sizes, turns): sizes (n,) or (n, 3) as a share, turns (n, 3) in degrees. n stays the same.
    pick: which of the things point i shows (list of numbers); left out they take turns. A fn that is the same at 0 and at the end gives a loop."""
    things = list(things) if isinstance(things, (list, tuple)) else [things]
    P, S, R = [], [], []
    for f in range(s.scene.frame_end + 1):
        r = fn(f / s.fps)
        p, z, a = (r if isinstance(r, tuple) else (r,)) + (None,) * (3 - len(r) if isinstance(r, tuple) else 2)
        p = np.asarray(p, float)
        z = np.ones(len(p)) if z is None else np.asarray(z, float)
        P.append(p * s.u)
        S.append(z if z.ndim == 2 else np.repeat(z[:, None], 3, 1))
        R.append(np.zeros_like(p) if a is None else np.radians(a))
    n = len(P[0])
    tr = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    tr.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tr.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')

    def cloud(tag, data):
        me = bpy.data.meshes.new(f'{name} {tag}')
        me.vertices.add(n)
        me.vertices.foreach_set('co', data[0].astype('f').ravel())
        o = bpy.data.objects.new(me.name, me)
        s.scene.collection.objects.link(o)
        return _play(o, _pc2(s, o.name, data)) if len(data) > 2 else o
    host = cloud('', P)
    host.name = name
    socks = []
    for tag, data in (('turn', R), ('size', S)):
        if all(np.array_equal(data[0], d) for d in data[:: max(1, len(data) // 7)]) and np.ptp(data[0], 0).max() == 0:
            socks.append(tuple(map(float, data[0][0])))
            continue
        h = cloud(tag, data)
        h.hide_render = True
        s.scene.collection.objects.unlink(h)                              # numbers, not places: nobody should frame or measure them
        h.use_fake_user = True
        info = tr.nodes.new('GeometryNodeObjectInfo')
        info.inputs['Object'].default_value = h
        smp = tr.nodes.new('GeometryNodeSampleIndex')
        smp.data_type = 'FLOAT_VECTOR'
        tr.links.new(info.outputs['Geometry'], smp.inputs['Geometry'])
        tr.links.new(tr.nodes.new('GeometryNodeInputPosition').outputs[0], next(i for i in smp.inputs if i.name == 'Value' and i.enabled))
        tr.links.new(tr.nodes.new('GeometryNodeInputIndex').outputs[0], smp.inputs['Index'])
        socks.append(next(o for o in smp.outputs if o.enabled))
    col = bpy.data.collections.new(name + ' pattern')
    for i, o in enumerate(things):
        for q in s.tree(o):
            for c in list(q.users_collection):
                c.objects.unlink(q)
            col.objects.link(q)
        o.name, o.location = f'{i:03d} {name}', (0, 0, 0)
    ci = tr.nodes.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = col
    for k in ('Separate Children', 'Reset Children'):
        ci.inputs[k].default_value = True
    if pick is not None:
        at = host.data.attributes.new('pick', 'INT', 'POINT')
        at.data.foreach_set('value', np.asarray(pick, 'i'))
        idx = tr.nodes.new('GeometryNodeInputNamedAttribute')
        idx.data_type = 'INT'
        idx.inputs['Name'].default_value = 'pick'
        idx = next(o for o in idx.outputs if o.enabled and o.name == 'Attribute')
    else:
        idx = tr.nodes.new('GeometryNodeInputIndex').outputs[0]
    put = tr.nodes.new('GeometryNodeInstanceOnPoints')
    gi, go = tr.nodes.new('NodeGroupInput'), tr.nodes.new('NodeGroupOutput')
    tr.links.new(gi.outputs[0], put.inputs['Points'])
    tr.links.new(ci.outputs[0], put.inputs['Instance'])
    put.inputs['Pick Instance'].default_value = True
    tr.links.new(idx, put.inputs['Instance Index'])
    for key, v in zip(('Rotation', 'Scale'), socks):
        if isinstance(v, tuple):
            put.inputs[key].default_value = v
        else:
            tr.links.new(v, put.inputs[key])
    both = tr.nodes.new('GeometryNodeJoinGeometry')                       # with the bare points, so that the camera can measure them
    tr.links.new(put.outputs[0], both.inputs[0])
    tr.links.new(gi.outputs[0], both.inputs[0])
    tr.links.new(both.outputs[0], go.inputs[0])
    host.modifiers.new('swarm', 'NODES').node_group = tr
    host['pattern'] = col
    return host


def scatter(ob_or_box, n, seed=1, gap=0.):
    """n random places in a box ((x0, y0, z0), (x1, y1, z1)), none closer than gap (as far as they fit)."""
    lo, hi = map(np.array, ob_or_box)
    rnd, out = np.random.default_rng(seed), []
    for _ in range(n * 40):
        p = lo + rnd.random(3) * (hi - lo)
        if not gap or not out or np.linalg.norm(np.array(out) - p, axis=1).min() > gap:
            out.append(p)
        if len(out) == n:
            break
    return np.array(out)
