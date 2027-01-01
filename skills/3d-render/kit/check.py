"""Seeing and measuring while the scene is being made: look(), facts(), api()."""
import inspect
import math
import os
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from nodes import Nodes, num, shader
from output import _plain_stamp, pixels, save_pixels, sheet

_rng = np.random.default_rng(1)
SPREAD = {k: np.concatenate([np.eye(k), _rng.dirichlet([.7] * k, 24)]) for k in (3, 4)}


def _above(o):
    while o.parent:
        o = o.parent
        yield o


class Check:
    def _own(self):
        """Top objects of the scene without set, lights and cameras."""
        skip = set(self.stage_parts)
        return [o for o in self.scene.objects if o.parent is None and o not in skip and o.type not in ('CAMERA', 'LIGHT') and self.parts(o)]

    def look(self, thing=None, at=None, n=8, width=640, name=None, compare=False):
        """One sheet of the scene as it is now, in a few seconds. Still: the picture, then clay with mesh lines from three-quarter, front, right, below.
        Film: n moments (or at=[seconds]) through the camera. thing: only this one, close, also as the camera sees it.
        compare=True: the last picture of the camera beside the new one. at=2.5 with width=1920 is one moment, large."""
        if not self._own() and thing is None:
            print('· nothing to look at yet: the scene has no things')
            return None
        at = [at] if isinstance(at, (int, float)) else at
        r, sc = self.scene.render, self.scene
        film = self.seconds > 0 and thing is None
        keep = r.resolution_x, r.resolution_y, r.resolution_percentage, sc.camera, self.layer.material_override, sc.world, r.film_transparent, r.use_motion_blur, self.engine
        c = sc.cycles
        smp = c.samples, c.adaptive_threshold, c.denoising_prefilter
        c.samples, c.adaptive_threshold, c.denoising_prefilter = 24, .08, 'FAST'
        r.use_stamp = r.use_stamp_note = True
        _plain_stamp(r, max(12, width // 40))
        r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGBA' if self.back or self.footage else 'RGB'
        r.resolution_percentage = 100
        grade, self._grade = self._grade, dict(self._grade, grain=0, vignette=0)
        self._big = False
        out, tmp = [], self.work('look_part.png')

        def shot(w, h, note, f=1):
            r.resolution_x, r.resolution_y, r.stamp_note_text = w, h, note
            sc.frame_set(f)
            r.filepath = tmp
            self._quiet(lambda: bpy.ops.render.render(write_still=True))
            if note[0] in 'c0123456789':
                self._polish(tmp, f)
            out.append(pixels(tmp))
        W, H = keep[0], keep[1]
        if thing is None or not self.shots:
            self._ready()
        self.bake()
        try:
            if thing is None:
                self._compositor(self.footage)
                r.film_transparent = bool(self.footage or self.back is not None)
                h = round(width * H / W) if film or W >= H else width
                w = width if film or W >= H else round(width * W / H)
                times = (at or [self.seconds * (i + .5) / n for i in range(n)]) if film else [0]
                r.use_motion_blur = film
                for t in times:
                    self._camera_at(self.frame(t))
                    shot(w, h, f'{t:.2f} s' if film else 'camera', round(self.frame(t)))
            else:                                                       # the thing through the real camera, cut out of the picture
                self._compositor(False)
                x0, x1, y0, y1 = self._seen(self.points(thing), sc.camera or self.shots[0][2])
                m = .15 * max(x1 - x0, y1 - y0)
                r.use_border = r.use_crop_to_border = True
                r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = max(0, x0 - m), min(1, x1 + m), max(0, y0 - m), min(1, y1 + m)
                k = width / max((r.border_max_x - r.border_min_x) * W, (r.border_max_y - r.border_min_y) * H)
                shot(round(W * k), round(H * k), 'camera')
                r.use_border = r.use_crop_to_border = False
            if not film:
                own = [thing] if thing is not None else self._own()
                hide = [o for o in sc.objects if not o.hide_render and o not in self.tree(own)]
                for o in hide:
                    o.hide_render = True
                r.film_transparent, r.use_motion_blur, r.use_compositing = False, False, False
                self.layer.material_override = self._clay()
                sc.world = self._clay_world()
                p = self.points(own)
                lo, hi = p.min(0), p.max(0)
                size = (hi - lo) / self.u
                cd = bpy.data.cameras.new('look')
                cam = bpy.data.objects.new('look', cd)
                sc.collection.objects.link(cam)
                sc.camera, cd.type = cam, 'ORTHO'
                mid, diag = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo)) + 1e-9
                cd.clip_start, cd.clip_end = diag * .01, diag * 10
                q = round(width * .62) if thing is None else width
                for note, turn, up, a, b in (('three-quarter', 35, 28, None, None), (f'front {num(size[0])} x {num(size[2])}', 0, 0, 0, 2), (f'right {num(size[1])} x {num(size[2])}', 90, 0, 1, 2), (f'below, {num(size[0])} x {num(size[1])}', 0, -65, None, None)):
                    from light import direction
                    cam.location = mid + direction(turn, up) * diag * 3
                    cam.rotation_euler = (math.radians(90 - up), 0, math.radians(turn))
                    cd.ortho_scale = diag * 1.02 if a is None else max(hi[a] - lo[a], hi[b] - lo[b]) * 1.12 + 1e-9
                    shot(q, q, note)
                bpy.data.objects.remove(cam)
                for o in hide:
                    o.hide_render = False
        finally:
            (r.resolution_x, r.resolution_y, r.resolution_percentage, sc.camera, self.layer.material_override, sc.world, r.film_transparent, r.use_motion_blur, _) = keep
            c.samples, c.adaptive_threshold, c.denoising_prefilter = smp
            r.use_stamp, self._grade = False, grade
            self.unbake()
            self.own.drop(tmp)
        path = self._look_path(name)
        if compare and thing is None and not film:
            old = getattr(Check, '_last', None)
            Check._last = out[0]
            if old is not None and old.shape == out[0].shape:
                sheet([old, out[0]], path, cols=2)
                print('·', path, '(before, after)')
                return path
        elif thing is None and not film:
            Check._last = out[0]
        if film or thing is not None:
            if film:
                sheet(out, path, cols=4 if W >= H else 6)
            else:
                q = max(a.shape[0] for a in out), max(a.shape[1] for a in out)
                pad = [np.pad(a[..., :3], ((0, q[0] - a.shape[0]), (0, q[1] - a.shape[1]), (0, 0)), constant_values=.93) for a in out[:4]]
                sheet([np.dstack([a, np.ones(q, 'f')]) for a in pad], path, cols=2)
        else:                                                         # picture left, four small views right
            a, s4 = out[0], out[1:]
            g = 8
            q = s4[0].shape[0]
            hh = max(a.shape[0], 2 * q + g)
            big = np.full((hh, a.shape[1] + 2 * (q + g), 3), .93, 'f')
            big[:a.shape[0], :a.shape[1]] = a[..., :3]
            for i, b in enumerate(s4):
                y, x = (i // 2) * (q + g), a.shape[1] + g + (i % 2) * (q + g)
                big[y:y + q, x:x + q] = b[:, :, :3]
            save_pixels(big, path)
        print('·', path)
        return path

    STEP, _used = 'look', {}

    def _look_path(self, name):
        """3d-kit/work/look/<name or step>.jpg; a second look in the same step gets a number."""
        if name is None:
            n = Check._used[Check.STEP] = Check._used.get(Check.STEP, 0) + 1
            name = Check.STEP + (f'-{n}' if n > 1 else '')
        return self.work('look', name + '.jpg')

    def _seen(self, p, cam):
        """Where points lie in the picture: x0, x1, y0, y1 as shares."""
        self.deps()
        m, cd, big = np.array(cam.matrix_world.inverted()), cam.data, max(self.w, self.h)
        q = p @ m[:3, :3].T + m[:3, 3]
        z = np.full(len(q), cd.ortho_scale * cd.lens / 36) if cd.type == 'ORTHO' else np.maximum(-q[:, 2], 1e-9)
        x = (q[:, 0] / z * cd.lens / 36 - cd.shift_x) * big / self.w + .5
        y = (q[:, 1] / z * cd.lens / 36 - cd.shift_y) * big / self.h + .5
        return float(x.min()), float(x.max()), float(y.min()), float(y.max())

    def _clay(self):
        m = bpy.data.materials.get('look clay')
        if m is None:
            m = bpy.data.materials.new('look clay')
            if not m.node_tree:
                m.use_nodes = True
            n = Nodes(m.node_tree)
            line = n('Wireframe', use_pixel_size=True, Size=.35)
            n.put(shader(m), 'Base Color', n.mix(n.math('MULTIPLY', line, .55), (.55, .55, .56, 1), (.05, .12, .3, 1)))
            n.put(shader(m), 'Roughness', .7)
        return m

    def _clay_world(self):
        w = bpy.data.worlds.get('look world')
        if w is None:
            w = bpy.data.worlds.new('look world')
            if not w.node_tree:
                w.use_nodes = True
            w.node_tree.nodes.clear()
            n = Nodes(w.node_tree)
            v = n('TexCoord').outputs['Generated']
            d = n('VectorMath', operation='DOT_PRODUCT', in0=v, in1=(-.45, -.55, .7)).outputs['Value']
            light = n('Background', Color=(1, 1, 1, 1), Strength=n.map(d, -.6, 1, .25, 1.9)).outputs[0]
            seen = n('Background', Color=(.8, .81, .82, 1), Strength=1.).outputs[0]
            w.node_tree.links.new(n('MixShader', in0=n('LightPath').outputs['Is Camera Ray'], in1=light, in2=seen).outputs[0], n('OutputWorld').inputs[0])
        return w

    def _solid(self, things, without=()):
        """{thing: (points, tree of its faces)} as they stand now, in Blender metres."""
        dg, out = self.deps(), {}
        for o in things:
            vs, fs = [], []
            for q in self.parts(o):
                if q in without:
                    continue
                e = q.evaluated_get(dg)
                me = e.to_mesh()
                k = len(vs)
                vs += [e.matrix_world @ v.co for v in me.vertices]
                fs += [[k + i for i in p.vertices] for p in me.polygons]
                e.to_mesh_clear()
            if fs:
                out[o] = np.array(vs), BVHTree.FromPolygons(vs, fs)
        return out

    def _way(self, thing, d):
        """How far a thing can go in direction d until it touches something: (Blender metres, what). Below 0: so deep inside it."""
        me = set(self.tree(thing))
        p = self._solid([thing])[thing][0]
        d = Vector(d)
        far = p @ np.array(d)
        size = float(np.ptp(p, 0).max())
        front = p[far > far.max() - .02 * size]                             # what goes first
        mid = front.mean(0)
        rays = np.concatenate([front[:: max(1, len(front) // 40)], (front[:: max(1, len(front) // 40)] + mid) / 2, [mid]])
        others = self._solid([o for o in [*self._own(), *self.stage_parts] if o not in me and o.name in self.scene.objects], me)      # the rest of its own group counts
        best, what = None, None
        for o, (q, tree) in others.items():
            if d.z < -.9 and q[:, 2].min() > p[:, 2].min() + 1e-3 * size:   # it stands on us, not we on it
                continue
            for v in rays:
                start = Vector(v) - d * .3 * size                           # from inside, so that a thing typed too deep comes out again
                hit = tree.ray_cast(start, d)
                if hit[0] is not None:
                    way = hit[3] - .3 * size - (far.max() - float(np.dot(v, np.array(d))))
                    if best is None or way < best:
                        best, what = way, o
        ground = getattr(self, '_foot', None)
        if d.z < -.9 and ground is not None and (best is None or p[:, 2].min() - ground < best):
            best, what = float(p[:, 2].min() - ground), None
        return best, what

    def _told(self, thing, how, d, reach=None, off=0.):
        for o in thing if isinstance(thing, (list, tuple)) else [thing]:
            way, what = self._way(o, d)
            if way is None or reach is not None and way > reach:
                print(f'· {o.name}: nothing there to hold it')
                continue
            o.matrix_world.translation += Vector(d) * (way - off)
            bpy.context.view_layer.update()
            o['held'] = how
            if abs(way - off) > 1e-4 * self.u:
                print(f"· {o.name}: moved {num((way - off) / self.u)}, now " + {'rests': 'stands on', 'hangs': 'hangs from', 'wall': 'is mounted on'}[how] + f" {what.name if what else 'the ground'}")
        return thing

    def rest(self, thing):
        """It stands or lies on what is under it, however high that is: s.rest(cup). Give several from the lowest to the highest: s.rest([tray, book, cup])."""
        return self._told(thing, 'rests', (0, 0, -1))

    def hang(self, thing, cord=0., mat='plastic matt #1B1A19', thick=None):
        """It hangs from what is above it; cord = so far below it (studio units) on a cord that is drawn."""
        if isinstance(thing, (list, tuple)):
            return [self.hang(o, cord, mat, thick) for o in thing]
        self._told(thing, 'hangs', (0, 0, 1), off=cord * self.u)
        if cord and thing.get('held') == 'hangs':
            lo, hi = self.bounds(thing)
            c = self.cyl(thing.name + ' cord', thick or cord * .012, cord * 1.002, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] - cord * .001), mat=mat)
            c['held'] = 'hangs'
        return thing

    def mount(self, thing, turn=180):
        """It is on the wall: pushed that way until it touches. turn as everywhere: 180 = the wall behind it, 90 = the one to the right."""
        a = math.radians(turn)
        return self._told(thing, 'wall', (math.sin(a), -math.cos(a), 0))

    def floats(self, *things):
        """In the air on purpose (a product that levitates, an exploded view, splashes, a drone, a balloon, a word in space): facts() then says when it touches something by accident."""
        for o in things:
            o['held'] = 'floats'
        return things[0] if len(things) == 1 else things

    def _held(self, info, trees, floor, ground, unit):
        """What stands on air and what does not float though it should. A thing is held when it touches the ground, the set, or something that is held; whatever moves is left alone."""
        o, u, out = list(info), self.u, []
        fixed = {k: v for k, v in self._solid([q for q in self.stage_parts if q.name in self.scene.objects]).items()}
        moves = {q for q in o if any((k, 'location') in self._keys for k in [*self.tree(q), *_above(q)])}

        def near(a, b, ta, tb, tol):
            if (a.min(0) - tol > b.max(0)).any() or (b.min(0) - tol > a.max(0)).any():
                return False
            if ta.overlap(tb):
                return True
            for p, t in ((a, tb), (b, ta)):
                w = b if t is tb else a
                p = p[((p > w.min(0) - tol) & (p < w.max(0) + tol)).all(1)]
                if any((t.find_nearest(Vector(v), tol)[0] is not None) for v in p[:: max(1, len(p) // 400)]):
                    return True
            return False
        good = {q for q in o if info[q][:, 2].min() - ground < floor[q] or q in moves and q.get('held') != 'floats'}
        good |= {q for q in o if q not in good and any(near(info[q], b, trees[q], t, floor[q]) for b, t in fixed.values())}
        touch = {q: {k for k in o if k is not q and near(info[q], info[k], trees[q], trees[k], max(floor[q], min(floor[q], floor[k])))} for q in o}
        while True:
            more = {q for q in o if q not in good and q.get('held') != 'floats' and any(k in good and k.get('held') != 'floats' or q in moves for k in touch[q])}
            if not more:
                break
            good |= more
        for q in o:
            how = q.get('held')
            if how == 'floats':
                on = [k.name for k in touch[q] if k.get('held') != 'floats']
                if on or info[q][:, 2].min() - ground < floor[q]:
                    out.append(f"{q.name} should float and touches {', '.join(on[:3]) or 'the ground'}")
            elif q not in good and q not in moves:
                below = [info[k][:, 2].max() for k in o if k is not q and (info[k].min(0)[:2] < info[q].max(0)[:2]).all() and (info[k].max(0)[:2] > info[q].min(0)[:2]).all() and info[k][:, 2].max() <= info[q][:, 2].min() + floor[q]]
                gap = info[q][:, 2].min() - max([ground, *below])
                out.append(f"{q.name} FLOATS {num(gap / u)} {unit} above what is below: s.rest, s.hang or s.mount it, or s.floats if that is meant")
        return out

    def facts(self, t=0):
        """Prints what a picture does not tell: sizes, what stands on air, sinks, hangs from nothing or should float and touches (say it with rest, hang, mount, floats), what runs into what, what lies outside the picture, how much of it a thing fills."""
        own, u = self._own(), self.u
        unit = {.001: 'mm', .01: 'cm', 1.: 'm'}.get(u, 'units')
        self.bake()
        self.scene.frame_set(round(self.frame(t)))
        self._camera_at(self.frame(t))
        cam, dg = self.scene.camera, self.deps()
        trees, info, polys, out = {}, {}, {}, []
        for o in own:
            vs, fs = [], []
            for q in self.parts(o):
                e = q.evaluated_get(dg)
                me = e.to_mesh()
                k = len(vs)
                vs += [e.matrix_world @ v.co for v in me.vertices]
                fs += [[k + i for i in p.vertices] for p in me.polygons]
                e.to_mesh_clear()
            if fs:
                trees[o], info[o], polys[o] = BVHTree.FromPolygons(vs, fs), np.array(vs), fs
        ground = getattr(self, '_foot', None)
        ground = min((p[:, 2].min() for p in info.values()), default=0) if ground is None else ground
        floor = {o: max(np.ptp(p, 0).max(), 1e-9) * 2e-3 for o, p in info.items()}     # what counts as touching: 0.2 % of the thing itself
        out.append(f'scene {self.w}x{self.h}, {len(own)} things, {sum(len(p) for p in info.values()):,} points, unit {unit}' + (f', {self.seconds} s, {len(self.shots)} shots' if self.seconds else ''))
        for o, p in info.items():
            lo, hi = p.min(0) / u, p.max(0) / u
            line = f'{o.name}: {num(hi[0] - lo[0])} x {num(hi[1] - lo[1])} x {num(hi[2] - lo[2])} {unit}, stands at ({num((lo[0] + hi[0]) / 2)}, {num((lo[1] + hi[1]) / 2)}, {num(lo[2])})'
            if cam:
                x0, x1, y0, y1 = self._seen(p, cam)
                line += f', fills {max(0, min(x1, 1) - max(x0, 0)):.0%} x {max(0, min(y1, 1) - max(y0, 0)):.0%} of the picture'
                if x0 < 0 or x1 > 1 or y0 < 0 or y1 > 1:
                    line += ' · PARTLY OUTSIDE' if x1 > 0 and x0 < 1 and y1 > 0 and y0 < 1 else ' · OUTSIDE'
            if any(hasattr(q.data, 'materials') and not any(q.data.materials) for q in self.parts(o)):
                line += ' · part without material'
            tol = floor[o]
            low = p[p[:, 2] < p[:, 2].min() + tol / 2]
            gap = (low[:, 2].min() - ground)
            moves = any((q, 'location') in self._keys for q in [*self.tree(o), *_above(o)])      # on its way: neither sunk nor floating
            if gap < -tol and not moves and o.get('held') != 'floats':
                line += f' · SINKS {num(-gap / u)} {unit} into the floor'
            out.append(line)
        out += self._held(info, trees, floor, ground, unit)
        o = list(trees)
        for i in range(len(o)):
            for j in range(i + 1, len(o)):
                pair = trees[o[i]].overlap(trees[o[j]])
                if pair:
                    a, b = info[o[i]], info[o[j]]
                    deep, tol = 0., max(min(floor[o[i]], floor[o[j]]), .3 * self.mm)
                    for side, p, me, tr in ((0, a, polys[o[i]], trees[o[j]]), (1, b, polys[o[j]], trees[o[i]])):
                        fs = list({q[side] for q in pair})
                        for f in fs[:: max(1, len(fs) // 80)]:              # points spread over the touching faces: how far inside the other thing?
                            c = p[me[f]]
                            for w in SPREAD[len(c)] if len(c) in (3, 4) else np.eye(len(c))[:12]:
                                v = Vector(w @ c)
                                hit, nor, _, dist = tr.find_nearest(v)
                                if hit and (v - hit).dot(nor) < 0:
                                    deep = max(deep, dist)
                    deep = min(deep, float((np.minimum(a.max(0), b.max(0)) - np.maximum(a.min(0), b.min(0))).min()))     # never deeper than the boxes round them
                    if deep > tol:
                        out.append(f'{o[i].name} and {o[j].name} run into each other, {num(deep / u)} {unit} deep')
        seen = {}
        for q in self.parts(own):
            if not q.hide_render and q.data and getattr(q.data, 'vertices', None):
                p = np.array(q.matrix_world) @ np.array([(*c, 1) for c in q.bound_box]).T
                seen.setdefault((len(q.data.vertices), *np.round(np.concatenate([p[:3].min(1), p[:3].max(1)]) / (floor.get(q) or 1e-4 * self.u + 1e-9))), []).append(q.name)
        for names in seen.values():
            if len(names) > 1:
                out.append(f'{", ".join(names[:4])}: the same thing at the same place {len(names)} times; surfaces that coincide flicker. Remove all but one')
        self.unbake()
        print('\n'.join('· ' + x for x in out))
        return out


def api(what, studio=None):
    """What the running Blender (or the kit) knows: api('softbox'), api('ShaderNodeBsdfPrincipled'), api('BevelModifier'), api('object.modifier_add'), or a word to search for."""
    if studio is not None and callable(getattr(studio, what.split('.')[-1], None)):
        f = getattr(studio, what.split('.')[-1])
        print(f'· s.{f.__name__}{inspect.signature(f)}\n  {inspect.getdoc(f) or ""}')
        return
    t = getattr(bpy.types, what, None)
    if t is not None:
        if what.startswith(('ShaderNode', 'CompositorNode', 'GeometryNode')):
            kind = {'S': 'ShaderNodeTree', 'C': 'CompositorNodeTree', 'G': 'GeometryNodeTree'}[what[0]]
            g = bpy.data.node_groups.new('api', kind)
            n = g.nodes.new(what)
            print('· inputs:', ', '.join(f'{i.name} ({i.type.lower()})' for i in n.inputs), '\n· outputs:', ', '.join(o.name for o in n.outputs))
            bpy.data.node_groups.remove(g)
        for p in t.bl_rna.properties:
            if not p.is_readonly:
                print(f'  {p.identifier}: {p.type.lower()}' + (' ' + '|'.join(e.identifier for e in p.enum_items) if p.type == 'ENUM' else '') + (f'  {p.description}' if p.description else ''))
        return
    if '.' in what:
        try:
            print('·', eval('bpy.ops.' + what).__doc__)
            return
        except Exception:
            pass
    w = what.lower().split('.')[-1]
    hits = [k for k in dir(bpy.types) if w in k.lower()][:40]
    hits += [f'{m}.{k}' for m in dir(bpy.ops) for k in dir(getattr(bpy.ops, m)) if w in k][:40]
    print('·', ', '.join(hits) or 'nothing found')
