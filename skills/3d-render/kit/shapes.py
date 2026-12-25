"""Things to build: every size in the studio's unit, `at` is where the thing stands (middle of its foot)."""
import math
import os
import tempfile
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import num

SEG = 12                                                  # steps in one rounded edge


def fillet(pts, closed=False):
    """[(x, y), (x, y, r) ...] -> polyline with the corners rounded by r."""
    out, n = [], len(pts)
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0
        if not r or (not closed and i in (0, n - 1)):
            out.append((p[0], p[1]))
            continue
        a, b, c = (Vector(pts[j % n][:2]) for j in (i - 1, i, i + 1))
        u, v = a - b, c - b
        lu, lv = u.length, v.length
        if min(lu, lv) < 1e-9:
            continue
        u, v = u / lu, v / lv
        half = math.acos(max(-1, min(1, u.dot(v)))) / 2
        if abs(math.sin(half)) > .9999 or half < 1e-4:
            out.append(tuple(b))
            continue
        d = min(r / math.tan(half), lu * .499, lv * .499)
        r = d * math.tan(half)
        mid = b + (u + v).normalized() * (r / math.sin(half))
        s, e = b + u * d - mid, b + v * d - mid
        turn = math.atan2(s.x * e.y - s.y * e.x, s.dot(e))
        k = max(3, int(SEG * abs(turn) / 1.6) + 2)
        for j in range(k + 1):
            t = turn * j / k
            out.append((mid.x + s.x * math.cos(t) - s.y * math.sin(t), mid.y + s.x * math.sin(t) + s.y * math.cos(t)))
    return out


def spline(pts, steps=14, closed=False):
    """A smooth line through all points (centripetal enough for shapes; any dimension)."""
    p = [np.array(q, float) for q in pts]
    n = len(p)
    if n < 3:
        return [tuple(q) for q in p]
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + j) % n] if closed else p[max(0, min(n - 1, i + j))] for j in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    if not closed:
        out.append(tuple(p[-1]))
    return out


def rrect(w, h, r=0, at=(0, 0)):
    """Rounded rectangle as an outline, corners eased like on good phones and tins."""
    x, y = at
    if r <= 0:
        return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    e = min(r * 1.28, w / 2, h / 2)
    out = []
    for cx, cy, a in ((w / 2, -h / 2, 0), (w / 2, h / 2, 1), (-w / 2, h / 2, 2), (-w / 2, -h / 2, 3)):
        into, away = ((0, 1), (-1, 0), (0, -1), (1, 0))[a - 1], ((0, 1), (-1, 0), (0, -1), (1, 0))[a]
        p0, p3 = (cx - into[0] * e, cy - into[1] * e), (cx + away[0] * e, cy + away[1] * e)
        k = .62 if e > r else .5523
        p1, p2 = (p0[0] + into[0] * e * k, p0[1] + into[1] * e * k), (p3[0] - away[0] * e * k, p3[1] - away[1] * e * k)
        for t in np.linspace(0, 1, 17):
            out.append(tuple(x_ + o for x_, o in zip(((1 - t) ** 3 * p0[i] + 3 * (1 - t) ** 2 * t * p1[i] + 3 * (1 - t) * t * t * p2[i] + t ** 3 * p3[i] for i in (0, 1)), (x, y))))
    return out


def circle(d, at=(0, 0), n=96):
    return [(at[0] + d / 2 * math.cos(a), at[1] + d / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


class Shapes:
    # ---- making an object ----
    def mesh(self, name, verts, faces, mat=None, at=(0, 0, 0), smooth=35, uv=None):
        """Your own mesh: points in the studio's unit."""
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(c * self.u for c in v) for v in verts], [], faces)
        me.validate()
        ob = bpy.data.objects.new(name, me)
        self.scene.collection.objects.link(ob)
        ob.location = Vector(at) * self.u
        if uv is not None:
            layer = me.uv_layers.new(name='UVMap')
            for l in me.loops:
                layer.data[l.index].uv = uv[l.vertex_index]
        self._finish(ob, smooth)
        if mat:
            self.paint(ob, mat)
        return ob

    def _finish(self, ob, smooth=35):
        me = ob.data
        if smooth:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(smooth))
            if not any(m.type == 'WEIGHTED_NORMAL' for m in ob.modifiers):
                m = ob.modifiers.new('normals', 'WEIGHTED_NORMAL')
                m.keep_sharp, m.weight = True, 100
        return ob

    def _bake(self, ob):
        """Turn a curve or an object with modifiers into a plain mesh."""
        dg = self.deps()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if ob.type == 'MESH':
            old = ob.data
            ob.modifiers.clear()
            ob.data = me
            if not old.users:
                bpy.data.meshes.remove(old)
            return ob
        new = bpy.data.objects.new(ob.name, me)
        self.scene.collection.objects.link(new)
        new.matrix_world, new.parent = ob.matrix_world.copy(), ob.parent
        name = ob.name
        bpy.data.objects.remove(ob)
        new.name = name
        return new

    # ---- basic forms ----
    def plate(self, name, outline, h, at=(0, 0, 0), mat=None, edge=None, holes=()):
        """An outline [(x, y) or (x, y, r)] with thickness h: panels, badges, phones, boxes. edge = rounding of the rim."""
        loops = [fillet(o, True) for o in [outline, *holes]]
        edge = min(h * .08, .6 / self._mmu) if edge is None else min(edge, h * .4999)
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions, cu.fill_mode = '2D', 'BOTH'
        cu.extrude, cu.bevel_depth, cu.offset, cu.bevel_resolution = (h / 2 - edge) * self.u, edge * self.u, -edge * self.u, 5
        for lp in loops:
            sp = cu.splines.new('POLY')
            sp.points.add(len(lp) - 1)
            sp.points.foreach_set('co', [c for x, y in lp for c in (x * self.u, y * self.u, 0, 1)])
            sp.use_cyclic_u = True
        ob = bpy.data.objects.new(name, cu)
        self.scene.collection.objects.link(ob)
        ob = self._bake(ob)
        self._weld(ob)
        ob.data.transform(Matrix.Translation((0, 0, h / 2 * self.u)))
        ob.location = Vector(at) * self.u
        self._finish(ob)
        if mat:
            self.paint(ob, mat)
        return ob

    def _weld(self, ob, dist=None):
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist or self.u * 1e-4)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()

    def box(self, name, w, d, h, at=(0, 0, 0), r=0, edge=None, mat=None):
        """Width x, depth y, height z. r rounds the four upright corners, edge the rims."""
        if edge is None:
            edge = min(1.2 / self._mmu, min(w, d, h) * .06)
        if edge > min(w, d, h) * .12 and r <= edge:                    # soft body: all edges alike
            return self.loft(name, [(z, w - 2 * edge + 2 * q, d - 2 * edge + 2 * q, max(q, 1e-5)) for z, q in
                                    [(edge - edge * math.cos(a), edge * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)] +
                                    [(h - edge + edge * math.sin(a), edge * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)]], at, mat, corner=True)
        return self.plate(name, rrect(w, d, max(r, edge * 1.01)), h, at, mat, edge)

    def cyl(self, name, d, h, at=(0, 0, 0), edge=None, mat=None):
        edge = min(1.2 / self._mmu, min(d, h) * .06) if edge is None else min(edge, h * .499, d * .499)
        return self.lathe(name, [(0, 0), (d / 2, 0, edge), (d / 2, h, edge), (0, h)], at, mat)

    def ball(self, name, d, at=(0, 0, 0), mat=None):
        a = np.linspace(-math.pi / 2, math.pi / 2, 65)
        return self.lathe(name, [(d / 2 * math.cos(t), d / 2 + d / 2 * math.sin(t)) for t in a], at, mat)

    def lathe(self, name, profile, at=(0, 0, 0), mat=None, wall=None, smooth=False, turn=360, seg=192):
        """Turn a profile [(radius, z) or (radius, z, rounding)] around z: bottles, cups, lamps, wheels.
        A profile that starts and ends at radius 0 is a solid; else it is an open skin. wall makes it hollow, open at the top. smooth draws a flowing line through the points instead."""
        pts = [tuple(map(float, p)) for p in (spline([p[:2] for p in profile]) if smooth else fillet(profile))]
        pts = [(max(r, 0), z) for r, z in pts]
        if wall:
            inner = self._inset(pts, wall)
            lip = [(pts[-1][0] - wall / 2 + wall / 2 * math.cos(a), pts[-1][1] + wall / 2 * math.sin(a)) for a in np.linspace(.3, math.pi - .3, 7)]
            pts = pts + lip + inner[::-1]
        full = turn >= 360
        n = seg if full else max(3, int(seg * turn / 360)) + 1
        verts, faces, ring = [], [], []
        for r, z in pts:
            if r < 1e-9:
                ring.append([len(verts)] * n)
                verts.append((0, 0, z))
            else:
                ring.append(list(range(len(verts), len(verts) + n)))
                verts += [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, math.radians(turn), n, endpoint=not full)]
        for i in range(len(ring) - 1):
            for j in range(n if full else n - 1):
                k = (j + 1) % n
                f = [ring[i][j], ring[i][k], ring[i + 1][k], ring[i + 1][j]]
                f = [v for q, v in enumerate(f) if v not in f[:q]]
                if len(f) > 2:
                    faces.append(f)
        ob = self.mesh(name, verts, faces, None, at)
        if wall:
            self._inner[ob.data.name] = inner                             # by mesh: copies share it
        self._weld(ob)
        self._finish(ob)
        if mat:
            self.paint(ob, mat)
        return ob

    @staticmethod
    def _inset(pts, t):
        """The inside of a vessel whose outer line runs from the middle of the foot to the lip."""
        out = []
        for i, (r, z) in enumerate(pts):
            a, b = Vector(pts[max(0, i - 1)]), Vector(pts[min(len(pts) - 1, i + 1)])
            d = (b - a).normalized()
            q = (r - d.y * t, z + d.x * t)
            if q[0] >= 0 and (not out or math.dist(q, out[-1]) > t * .02):
                out.append((q[0] if r > 1e-9 else 0, q[1]))
        base = max(0, pts[0][1]) + t
        out = [(r, max(z, base)) for r, z in out]
        clean = [(0, base)]
        for r, z in out:                                                 # no line running back into itself
            if z >= clean[-1][1] - 1e-6 and not (z == base and r < clean[-1][0]):
                clean.append((r, z))
        return clean

    def fill(self, vessel, level, mat='water', at=None):
        """Liquid in a hollow lathe, up to z = level, with the small curve it makes at the glass."""
        inner = self._inner[vessel.data.name]
        grow = .02 / self._mmu
        pts = [(r + (grow if r > 0 else 0), z - (grow if r == 0 or z == inner[0][1] else 0)) for r, z in inner if z < level]
        r = np.interp(level, [p[1] for p in inner], [p[0] for p in inner]) + grow
        m = min(1.6 / self._mmu, r * .12)
        pts += [(r, level + m * .55), (r - m * .25, level + m * .22), (r - m * .6, level + m * .06), (r - m * 1.2, level), (0, level)]
        ob = self.lathe(vessel.name + ' 액체', pts, (0, 0, 0), mat)
        ob.parent = vessel
        return ob

    def loft(self, name, sections, at=(0, 0, 0), mat=None, corner=False, smooth=False, seg=128):
        """Skin over sections from bottom to top, each (z, width, depth, n) or (z, width, depth, n, x, y):
        n = 2 oval, 4 soft square, 8 nearly square (or the corner radius with corner=True). smooth flows through few sections."""
        s = [tuple(q) + ((2,) if len(q) == 3 else ()) for q in sections]
        s = [q + (0, 0) if len(q) == 4 else q for q in s]
        if smooth:
            s = spline(s, 12)
        verts, faces = [], []
        ang = np.linspace(0, 2 * math.pi, seg, endpoint=False)
        for z, w, d, n, x, y in s:
            w, d = max(w, 1e-6), max(d, 1e-6)
            if corner:
                q = min(n, w / 2 * .999, d / 2 * .999)
                for a in ang:
                    c, t = math.cos(a), math.sin(a)
                    k = seg // 4
                    verts.append(((w / 2 - q) * (1 if c > 0 else -1) + q * c + x, (d / 2 - q) * (1 if t > 0 else -1) + q * t + y, z))
            else:
                for a in ang:
                    c, t = math.cos(a), math.sin(a)
                    verts.append((w / 2 * math.copysign(abs(c) ** (2 / n), c) + x, d / 2 * math.copysign(abs(t) ** (2 / n), t) + y, z))
        for i in range(len(s) - 1):
            for j in range(seg):
                k = (j + 1) % seg
                faces.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
        faces += [tuple(range(seg))[::-1], tuple(range((len(s) - 1) * seg, len(s) * seg))]
        ob = self.mesh(name, verts, faces, None, at)
        self._weld(ob)
        self._finish(ob)
        if mat:
            self.paint(ob, mat)
        return ob

    def tube(self, name, points, d, at=(0, 0, 0), mat=None, smooth=True, closed=False, flat=None):
        """A round bar, cable, handle or pipe along 3D points; flat=(width, thickness) for a strap."""
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions = '3D'
        pts = spline(points, 16, closed) if smooth else points
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (*(c * self.u for c in q), 1)
        sp.use_cyclic_u, sp.use_smooth = closed, True
        if flat:
            pr = bpy.data.curves.new(name + ' profile', 'CURVE')
            q = pr.splines.new('POLY')
            o = rrect(flat[0], flat[1], flat[1] * .45)
            q.points.add(len(o) - 1)
            for p, (x, y) in zip(q.points, o):
                p.co = (x * self.u, y * self.u, 0, 1)
            q.use_cyclic_u = True
            po = bpy.data.objects.new(name + ' profile', pr)
            self.scene.collection.objects.link(po)
            cu.bevel_mode, cu.bevel_object = 'OBJECT', po
        else:
            cu.bevel_depth, cu.bevel_resolution = d / 2 * self.u, 10
        cu.use_fill_caps = True
        ob = bpy.data.objects.new(name, cu)
        self.scene.collection.objects.link(ob)
        ob = self._bake(ob)
        if flat:
            bpy.data.objects.remove(po)
        self._weld(ob)
        self._finish(ob)
        ob.location = Vector(at) * self.u
        if mat:
            self.paint(ob, mat)
        return ob

    def soft(self, ob, amount=1., levels=2):
        """Make a coarse mesh of your own flow (subdivision)."""
        m = ob.modifiers.new('soft', 'SUBSURF')
        m.levels = m.render_levels = levels
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
        return ob

    # ---- changing and arranging ----
    def cut(self, ob, tool, keep=False, edge=0):
        """Take the tool's volume away from ob. edge rounds the new rim."""
        return self._bool(ob, tool, 'DIFFERENCE', keep, edge)

    def fuse(self, ob, tool, keep=False, edge=0):
        return self._bool(ob, tool, 'UNION', keep, edge)

    def common(self, ob, tool, keep=False, edge=0):
        """Keep only what lies in both."""
        return self._bool(ob, tool, 'INTERSECT', keep, edge)

    def _bool(self, ob, tool, op, keep, edge):
        ob.modifiers.clear()
        self.deps()
        for t in self.parts(tool):
            m = ob.modifiers.new('bool', 'BOOLEAN')
            m.operation, m.object, m.solver = op, t, 'EXACT'
            t.modifiers.clear()
            if hasattr(m, 'material_mode'):
                m.material_mode = 'TRANSFER' if op == 'UNION' else 'INDEX'
        self._bake(ob)
        if edge:
            b = ob.modifiers.new('edge', 'BEVEL')
            b.width, b.segments, b.limit_method, b.angle_limit = edge * self.u, 4, 'ANGLE', math.radians(40)
        self._finish(ob)
        if not keep:
            self.remove(tool)
        return ob

    def remove(self, *things):
        for t in things:
            for o in list(self.tree(t)):
                bpy.data.objects.remove(o)

    def group(self, name, *things, at=None):
        """Several parts under one handle that can be moved, turned and framed. The handle sits at `at`, else at the middle of the foot."""
        flat = [o for t in things for o in (t if isinstance(t, (list, tuple)) else [t])]
        if at is None:
            lo, hi = self.bounds(flat)
            at = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
        e = bpy.data.objects.new(name, None)
        self.scene.collection.objects.link(e)
        e.empty_display_size = .01
        e.location = Vector(at) * self.u
        self.deps()
        for o in flat:
            w = o.matrix_world.copy()
            o.parent = e
            o.matrix_parent_inverse = Matrix.Translation(-e.location)
            o.matrix_world = w
        return e

    def copy(self, thing, at=None, turn=None, name=None):
        """A copy that shares mesh and material. turn in degrees: a number around z, or (x, y, z)."""
        old = self.tree(thing)
        new = {o: o.copy() for o in old}
        for o, c in new.items():
            self.scene.collection.objects.link(c)
            c.animation_data_clear()
            if o.parent in new:
                c.parent = new[o.parent]
                c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        c = new[old[0]]
        if name:
            c.name = name
        return self.put(c, at, turn)

    def put(self, thing, at=None, turn=None, scale=None):
        """Place, turn (degrees) or scale. Nothing given stays as it is."""
        if at is not None:
            thing.location = Vector(at) * self.u
        if turn is not None:
            thing.rotation_euler = [math.radians(a) for a in (turn if isinstance(turn, (tuple, list)) else (0, 0, turn))]
        if scale is not None:
            thing.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        return thing

    def ring(self, thing, n, radius, z=0, face=True, start=0):
        """n copies on a circle, the thing itself is the first."""
        out = []
        for i in range(n):
            a = start + 360 * i / n
            t = math.radians(a)
            out.append(self.put(thing if i == 0 else self.copy(thing), (radius * math.cos(t), radius * math.sin(t), z), a if face else None))
        return out

    # ---- measuring ----
    @staticmethod
    def tree(thing):
        """An object with everything below it; lists are flattened."""
        out = []
        for t in thing if isinstance(thing, (list, tuple, set)) else [thing]:
            out += [t, *t.children_recursive]
        return list(dict.fromkeys(out))

    def parts(self, thing):
        return [o for o in self.tree(thing) if o.type in ('MESH', 'CURVE', 'FONT', 'SURFACE', 'META')]

    def deps(self):
        self.layer.update()
        return self.layer.depsgraph

    def points(self, thing, most=4000):
        """World points of the finished surface, in Blender metres."""
        dg, out = self.deps(), []
        for o in self.parts(thing):
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            n = len(me.vertices)
            if n:
                a = np.empty(n * 3, 'f')
                me.vertices.foreach_get('co', a)
                a = a.reshape(-1, 3)
                if n > most:
                    keep = np.unique(np.concatenate([a.argmin(0), a.argmax(0), np.linspace(0, n - 1, most).astype(int)]))
                    a = a[keep]
                w = np.array(e.matrix_world)
                out.append(a @ w[:3, :3].T + w[:3, 3])
            e.to_mesh_clear()
        return np.concatenate(out) if out else np.array([tuple(o.matrix_world.translation) for o in self.tree(thing)])

    def bounds(self, thing):
        """((x0, y0, z0), (x1, y1, z1)) in the studio's unit."""
        p = self.points(thing) / self.u
        return tuple(map(float, p.min(0))), tuple(map(float, p.max(0)))

    def size(self, thing):
        lo, hi = self.bounds(thing)
        return tuple(b - a for a, b in zip(lo, hi))

    # ---- models and drawings from files ----
    def load(self, path, unit=None, height=None, at=(0, 0, 0), name=None, mat=None, up=None):
        """3MF, GLB/GLTF, STL, OBJ, PLY, FBX, USD/USDZ, SVG, .blend -> one group standing on the floor at `at`, or with at=None exactly where the file has it
        (parts of one assembly in several files). Its parts by name: {o.name: o for o in s.parts(g)}. Prints which unit was taken and the size: compare with the real thing.
        unit: what one unit of the file is ('mm', 'cm', 'm', 'in'); height scales the whole thing to that height; up='y' turns a model lying on its back.
        STEP: first `solidcraft-cli run --in part.step --out part.3mf` (cad-3d skill). DXF: s.dxf()."""
        from files import read
        path = os.path.abspath(path)
        self._sources.append(path)
        before = set(bpy.data.objects)
        took, why = read(self, path, unit)
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.type in ('CAMERA', 'LIGHT'):
                bpy.data.objects.remove(o)
        new = [o for o in bpy.data.objects if o not in before]
        tops = [o for o in new if o.parent not in new]
        if not self.parts(tops):
            raise ValueError(f'{os.path.basename(path)}: no surface in it')
        g = self.group(name or os.path.splitext(os.path.basename(path))[0], *tops, at=(0, 0, 0))
        if up == 'y':
            g.rotation_euler.x = math.pi / 2
        if height:
            g.scale = (height / self.size(g)[2],) * 3
        lo, hi = self.bounds(g)
        if at is not None:
            g.location = Vector((at[0] - (lo[0] + hi[0]) / 2, at[1] - (lo[1] + hi[1]) / 2, at[2] - lo[2])) * self.u
        if mat:
            self.paint(g, mat)
        word = next((n for n, u in (('mm', .001), ('cm', .01), ('m', 1.)) if abs(self.u - u) < 1e-9), 'units')
        parts = self.parts(g)
        print(f'· {os.path.basename(path)}: unit {took} ({why}), size {" x ".join(num(b - a) for a, b in zip(lo, hi))} {word}' + (f', scaled to height {height:g}' if height else '')
              + f', {len(parts)} parts' + (': ' + ', '.join(o.name for o in parts[:12]) + (' …' if len(parts) > 12 else '') if len(parts) > 1 else ''))
        return g

    def export(self, thing, path):
        """The thing alone, at its true size: .glb for the web, .usdz for AR on an iPhone, .stl or .obj."""
        from files import export
        return export(self, thing, path)

    def dxf(self, path, scale=1., layers=None):
        """Lines of a 2D drawing as [(layer, [(x, y) ...], closed)], times scale (a plan in mm in a studio in m: .001): use closed ones with plate(), walls from the rest."""
        from files import dxf
        return [(l, [(x * scale, y * scale) for x, y in p], c) for l, p, c in dxf(path) if layers is None or l in layers]

    def svg(self, name, path, width, depth, at=(0, 0, 0), mat=None, edge=None, upright=False):
        """An SVG file (or the d="..." of a path) as a solid, `width` wide: areas, lines with their width, words. Without mat the file's own colours stay."""
        if not os.path.exists(path):
            if path.lower().endswith('.svg'):
                raise FileNotFoundError(os.path.abspath(path))
            f = tempfile.NamedTemporaryFile('w', suffix='.svg', delete=False)
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000"><path d="{path}"/></svg>')
            f.close()
            path = own = f.name
        else:
            own = None
            self._sources.append(os.path.abspath(path))
        from svgfile import read
        made = read(self, path)
        if own:
            os.remove(own)
        if not made:
            raise ValueError(f'{os.path.basename(path)}: nothing drawn in it (only pictures or empty groups?)')
        new, colours = [o for o, _ in made], [c for _, c in made]
        self.deps()
        co = np.array([tuple(o.matrix_world @ p.co.to_3d()) for o in new for s in o.data.splines for p in (s.bezier_points or s.points)])
        lo, hi = co.min(0), co.max(0)
        k = width * self.u / (hi[0] - lo[0])
        edge = (depth * .12 if edge is None else edge) * self.u
        out = []
        for i, o in enumerate(new):
            o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -lo[1], 0)) @ o.matrix_world)
            o.matrix_world = Matrix()
            o.data.dimensions, o.data.fill_mode, o.data.resolution_u = '2D', 'BOTH', 24
            e = min(edge, .012 * o.dimensions.y * k) if o.name.startswith('words') else edge      # letters have thin strokes
            o.data.extrude, o.data.bevel_depth, o.data.offset, o.data.bevel_resolution = depth * self.u / 2 - e, e, -e, 5
            o = self._bake(o)
            self._weld(o)
            o.data.transform(Matrix.Translation((0, 0, (depth / 2 + i * max(depth * .04, width * 2e-4)) * self.u)))     # what is drawn later lies on top
            self._finish(o)
            if mat:
                self.paint(o, mat)
            else:
                o.data.materials.clear()
                self.paint(o, 'plastic matt ' + colours[i])
            out.append(o)
        g = self.group(name, *out, at=(0, 0, 0))
        return self.put(g, at, (90, 0, 0) if upright else None)
