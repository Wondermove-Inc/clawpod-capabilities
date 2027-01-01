"""Light in the words of the trade. Everything is measured on the subject, so a ring and a sofa are lit alike.
power 1 = a white card facing that light comes out white. Directions: turn 0 = from the camera side, 90 = from the right, 180 = from behind; up = degrees above the horizon."""
import glob
import math
import os
import random
import bpy
from mathutils import Matrix, Vector
from nodes import Nodes, lin, shade, shader

WARM = {'candle': '#FFB46B', 'warm': '#FFD3A1', 'sun': '#FFE9CF', 'white': '#FFFFFF', 'cool': '#DDE9FF', 'blue': '#A9C6FF', 'dusk': '#7F9DE8'}


def direction(turn, up):
    a, e = math.radians(turn), math.radians(up)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def tint(c):
    return lin(WARM.get(c, c))[:3]


class Light:
    def subject(self, thing):
        """What the light, the set and the camera are measured on. stage() calls it."""
        lo, hi = self.bounds(thing)
        self._subject = thing
        self._c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)) * self.u
        self._foot = lo[2] * self.u
        self._s = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * self.u
        return self

    # ---- single lights ----
    def light_wall(self, color='#FFE0AE', power=1.35, side=.2, wide=.34, high=.34, dist=26):
        """A wall that glows far behind the thing: brightest just over the horizon, dark towards the edges. Liquid, polished stone and metal floors mirror it: they get their gradient, rings and depth from it, which no softbox gives.
        side: where the bright part stands, -1 left to 1 right; wide, high: how far it reaches as a share of the wall; dist in subject sizes."""
        S, u = self._s / self.u, self.u
        c, W, H = [v / u for v in self._c], 2 * dist * S, 1.5 * dist * S
        y, z = c[1] + dist * S, self._foot / u - .6 * S
        w = self.mesh('light wall', [(c[0] - W, y, z), (c[0] + W, y, z), (c[0] + W, y, z + H), (c[0] - W, y, z + H)], [(0, 1, 2, 3)], 'glow #FFFFFF x1')
        self.stage_parts.append(w)
        n = Nodes(w.active_material.node_tree)
        e = next(q for q in w.active_material.node_tree.nodes if q.type in ('EMISSION', 'BSDF_PRINCIPLED'))
        x = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object'])
        far = n.math('SQRT', n.math('ADD', n.math('POWER', n.math('DIVIDE', n.math('SUBTRACT', x.outputs[0], (c[0] + side * W) * u), W * u * wide), 2), n.math('POWER', n.math('DIVIDE', n.math('SUBTRACT', x.outputs[2], (z + .08 * H) * u), H * u * high), 2)))
        k = n.math('MULTIPLY', n.math('MAXIMUM', 0, n.math('SUBTRACT', 1, far)), power)
        n.put(e, 'Color' if e.type == 'EMISSION' else 'Emission Color', n('CombineColor', Red=n.math('MULTIPLY', k, tint(color)[0]), Green=n.math('MULTIPLY', k, tint(color)[1]), Blue=n.math('MULTIPLY', k, tint(color)[2])).outputs[0])
        return w

    def softbox(self, name, turn, up, dist=2., size=(1., 1.), power=1., color='white', fade=None, aim=None, spread=180, only=None):
        """A lit panel. only=thing: it shines on that alone, so that water or a polished table does not show it as a white bar. dist and size in subject sizes. fade 'down', 'up', 'left', 'right', 'round' or 'strip' lets the panel
        fall off: that gives the long soft gradients on glass, metal and gloss that make a product look photographed."""
        S = self._s
        ld = bpy.data.lights.new(name, 'AREA')
        ld.shape, ld.size, ld.size_y = 'RECTANGLE', size[0] * S, size[1] * S
        ld.spread = math.radians(spread)
        ob = bpy.data.objects.new(name, ld)
        self.scene.collection.objects.link(ob)
        c = self._c if aim is None else (aim.matrix_world.translation if hasattr(aim, 'matrix_world') else Vector(aim) * self.u)
        d = direction(turn, up)
        ob.location = c + d * dist * S
        low = ob.location.z - size[1] * S / 2 * math.cos(math.radians(up))
        if aim is None and up >= 0 and low < self._foot + .06 * S:         # a panel never dips into the floor
            ob.location.z += self._foot + .06 * S - low
            d = (ob.location - c).normalized()
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        area = size[0] * size[1]
        ld.energy = power * math.pi ** 2 * (dist ** 2 + area / math.pi) * S * S
        ld.color = tint(color)
        ob.visible_camera = False
        if only is not None:
            ob.light_linking.receiver_collection = bpy.data.collections.new(name + ' only')
            for q in self.parts(only):
                ob.light_linking.receiver_collection.objects.link(q)
        if fade:
            ld.use_nodes = True
            n = Nodes(ld.node_tree)
            e = next(x for x in ld.node_tree.nodes if x.type == 'EMISSION')
            uv = n('SeparateXYZ', Vector=n('NewGeometry').outputs['Parametric'])
            x, y = uv.outputs[0], uv.outputs[1]
            ax = lambda v: n.math('ABSOLUTE', n.math('SUBTRACT', n.math('MULTIPLY', v, 2), 1))
            f = {'down': lambda: n.map(y, 0, 1), 'up': lambda: n.map(y, 1, 0), 'left': lambda: n.map(x, 0, 1), 'right': lambda: n.map(x, 1, 0),
                 'round': lambda: n.map(n.math('SQRT', n.math('ADD', n.math('POWER', ax(x), 2), n.math('POWER', ax(y), 2))), 1, .1),
                 'strip': lambda: n.map(ax(x), 1, .15)}[fade]()
            n.put(e, 'Strength', n.math('MULTIPLY', f, 2 if fade != 'round' else 2.6))
        self.lights[name] = ob
        return ob

    def sun(self, turn, up, power=1., color='sun', soft=1.):
        """Parallel light; soft = degrees of the source: .5 hard noon, 3 hazy, 10 overcast."""
        ld = bpy.data.lights.new('sun', 'SUN')
        ld.energy, ld.color, ld.angle = power * math.pi, tint(color), math.radians(soft)
        ob = bpy.data.objects.new('sun', ld)
        self.scene.collection.objects.link(ob)
        d = direction(turn, up)
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        ob.location = getattr(self, '_c', Vector()) + d * getattr(self, '_s', 1) * 6
        self.lights['sun'] = ob
        return ob

    def spot(self, name, at, aim, power=1., cone=35, color='warm', blend=.6, size=.02):
        """A spotlight at a place (studio units) aimed at a point or an object: display lighting, a lamp, a stage light."""
        ld = bpy.data.lights.new(name, 'SPOT')
        ob = bpy.data.objects.new(name, ld)
        self.scene.collection.objects.link(ob)
        ob.location = Vector(at) * self.u
        p = aim.matrix_world.translation if hasattr(aim, 'matrix_world') else Vector(aim) * self.u
        d = ob.location - p
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        ld.spot_size, ld.spot_blend, ld.color = math.radians(cone), blend, tint(color)
        ld.energy = power * 4 * math.pi ** 2 * d.length_squared
        ld.shadow_soft_size = size * d.length
        self.lights[name] = ob
        return ob

    def flag(self, turn, up=0, dist=1.2, size=(.6, 1.4), color='#050505'):
        """A black (or white) card out of the picture: draws the dark edge of glass and white things."""
        ob = self.mesh('card', [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)], 'paper ' + color, smooth=0)
        d = direction(turn, up)
        ob.scale = (size[0] * self._s / self.u, size[1] * self._s / self.u, 1)
        ob.location = self._c + d * dist * self._s
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        ob.visible_camera = ob.visible_shadow = ob.visible_diffuse = False
        self.stage_parts.append(ob)
        return ob

    def gobo(self, kind='leaves', light='sun', dist=2.2, size=1., seed=3, density=1., turn=0):
        """Something out of the picture that throws its shadow: 'leaves', 'palm', 'window', 'blinds'."""
        S, rnd = self._s, random.Random(seed)
        L = self.lights[light]
        d = L.rotation_euler.to_quaternion() @ Vector((0, 0, 1))
        v, f = [], []

        def leaf(x, y, a, ln, w, z=0.):
            k = len(v)
            for j in range(9):
                t = j / 8
                r = w * math.sin(math.pi * t ** .8) * (1 - .25 * t)
                for side in (1, -1):
                    v.append((x + math.cos(a) * ln * t - math.sin(a) * r * side, y + math.sin(a) * ln * t + math.cos(a) * r * side, z))
            f.extend((k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(8))

        def bar(x, y, w, h):
            k = len(v)
            v.extend([(x - w / 2, y - h / 2, 0), (x + w / 2, y - h / 2, 0), (x + w / 2, y + h / 2, 0), (x - w / 2, y + h / 2, 0)])
            f.append((k, k + 1, k + 2, k + 3))
        if kind == 'window':
            for i in range(-1, 3):
                bar((i - .5) * 1.05, 0, .1, 6)
                bar(0, (i - .5) * 1.35, 6, .1)
            for x, y, w, h in ((-3.6, 0, 4, 9), (3.6, 0, 4, 9), (0, 4, 9, 3.6), (0, -4, 9, 3.6)):
                bar(x, y, w, h)
        elif kind == 'blinds':
            for i in range(-14, 15):
                bar(0, i * .26, 8, .15)
        elif kind == 'palm':
            for q in range(max(1, round(3 * density))):
                bx, by, ba = rnd.uniform(-1.6, 1.6), rnd.uniform(1.2, 2.2), rnd.uniform(-2.3, -.9)
                for i in range(46):
                    t = i / 46
                    x, y = bx + math.cos(ba + t * .5) * t * 3, by + math.sin(ba + t * .5) * t * 3
                    leaf(x, y, ba + t * .5 + (1 if i % 2 else -1) * (1.15 - .5 * t), .95 * math.sin(math.pi * (.12 + .86 * t)) + .1, .032, rnd.uniform(-.1, .1))
        else:
            for b in range(int(9 * density)):
                x, y, a = rnd.uniform(-2.6, 2.6), rnd.uniform(-2.4, 2.6), rnd.uniform(-2.6, -.6)
                for i in range(16):
                    a += rnd.uniform(-.13, .13)
                    x, y = x + math.cos(a) * .11, y + math.sin(a) * .11
                    leaf(x, y, a + (1 if i % 2 else -1) * rnd.uniform(.5, 1.05), rnd.uniform(.24, .44), rnd.uniform(.05, .085), rnd.uniform(-.35, .35))
        me = bpy.data.meshes.new('gobo')
        me.from_pydata([tuple(c * S * size for c in p) for p in v], [], f)
        ob = bpy.data.objects.new('gobo ' + kind, me)
        self.scene.collection.objects.link(ob)
        ob.data.materials.append(self.mat('flat #000000'))
        ob.location = self._c + d * dist * S
        ob.rotation_euler = (d.to_track_quat('Z', 'Y') @ Matrix.Rotation(math.radians(turn), 3, 'Z').to_quaternion()).to_euler()
        ob.visible_camera = ob.visible_glossy = ob.visible_transmission = ob.visible_diffuse = False
        self.stage_parts.append(ob)
        return ob

    # ---- surroundings ----
    def world(self, color='#FFFFFF', power=.3, top=None):
        """Even light from everywhere; top gives a second colour overhead."""
        w = self.scene.world or bpy.data.worlds.new('world')
        self._plain_world = False
        self.scene.world = w
        if not w.node_tree:
            w.use_nodes = True
        w.node_tree.nodes.clear()
        n = Nodes(w.node_tree)
        c = lin(color)
        if top:
            z = n('SeparateXYZ', Vector=n('TexCoord').outputs['Generated']).outputs[2]
            c = n.mix(n.map(z, -.2, .8), c, lin(top))
        w.node_tree.links.new(n('Background', Color=c, Strength=power).outputs[0], n('OutputWorld').inputs[0])
        return w

    def hdri(self, name='studio', power=1., turn=0, hidden=True, color=None):
        """Light from a photographed place. The names that come with every Blender: studio, interior, courtyard, city, forest, sunrise, sunset, night; or a path to an .exr/.hdr.
        hidden: only light and reflections, the picture shows `color` (or stays transparent)."""
        path = name
        if name.startswith('ph:'):                                       # a sky of Poly Haven
            import real
            path = real.sky_file(name[3:])
        if not os.path.exists(path):
            found = glob.glob(os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'studiolights', 'world', name + '.exr'))
            if not found:
                raise ValueError(f'no HDRI {name!r}')
            path = found[0]
        w = self.world('#FFFFFF', 0)
        w.node_tree.nodes.clear()
        n = Nodes(w.node_tree)
        v = n('Mapping', Vector=n('TexCoord').outputs['Generated'], Rotation=(0, 0, math.radians(turn)))
        e = n('TexEnvironment', Vector=v, image=bpy.data.images.load(os.path.abspath(path), check_existing=True))
        bg = n('Background', Color=e.outputs[0], Strength=power).outputs[0]
        if hidden and color:
            bg = n('MixShader', in0=n('LightPath').outputs['Is Camera Ray'], in1=bg, in2=n('Background', Color=lin(color), Strength=1.).outputs[0]).outputs[0]
        w.node_tree.links.new(bg, n('OutputWorld').inputs[0])
        return w

    def sky(self, turn=-40, up=35, power=1., haze=1., sun=True):
        """Open air: a physical sky with its sun. up 5 = golden hour, 60 = noon."""
        w = self.world('#FFFFFF', 0)
        w.node_tree.nodes.clear()
        n = Nodes(w.node_tree)
        t = n('TexSky')
        kinds = [i.identifier for i in t.bl_rna.properties['sky_type'].enum_items]
        t.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in kinds else 'NISHITA'
        t.sun_elevation, t.sun_disc = math.radians(up), False
        t.sun_rotation = math.radians(180 - turn)
        for k in ('aerosol_density', 'dust_density'):
            if hasattr(t, k):
                setattr(t, k, haze)
        w.node_tree.links.new(n('Background', Color=t.outputs[0], Strength=power * .16).outputs[0], n('OutputWorld').inputs[0])
        if sun:
            f = max(0., min(1., up / 35))
            self.sun(turn, up, power * (.55 + .75 * f), tuple(a + (b - a) * f for a, b in zip((1., .74, .50), (1., .95, .88))), .6)
        return w

    def sweep(self, color='#EDEBE6', wall=2.6, mat=None, wide=44, curve=1.1, depth=9):
        """Floor and wall in one piece without a corner. wall = how far behind the subject, in subject sizes."""
        S = self._s / self.u
        x, z0 = self._c.x / self.u, self._foot / self.u
        y = self._c.y / self.u
        r = curve * S
        p = [(-depth * S, 0), (wall * S - r, 0)] + [(wall * S - r + r * math.sin(a), r - r * math.cos(a)) for a in [math.pi / 2 * i / 24 for i in range(1, 25)]] + [(wall * S, wide * .7 * S)]
        v = [(x + sx * wide * S / 2, y + a, z0 + b) for a, b in p for sx in (-1, 1)]
        ob = self.mesh('sweep', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(p) - 1)], mat or f'backdrop {color}', smooth=80)
        self.stage_parts.append(ob)
        return ob

    def floor(self, mat, size=40, z=None):
        S = self._s / self.u
        c, z = self._c / self.u, self._foot / self.u if z is None else z
        a = size * S / 2
        ob = self.mesh('floor', [(-a, -a, 0), (a, -a, 0), (a, a, 0), (-a, a, 0)], [(0, 1, 2, 3)], mat, (c.x, c.y, z), smooth=0)
        self.stage_parts.append(ob)
        return ob

    def wall(self, mat, behind=1.4, size=40, turn=0):
        """An upright wall, `behind` subject sizes back."""
        S = self._s / self.u
        c, a = self._c / self.u, size * S / 2
        ob = self.mesh('wall', [(-a, 0, -a), (a, 0, -a), (a, 0, a), (-a, 0, a)], [(0, 1, 2, 3)], mat, (c.x, c.y + behind * S, self._foot / self.u), smooth=0)
        ob.rotation_euler.z = math.radians(turn)
        self.stage_parts.append(ob)
        return ob

    def meter(self, at=None, turn=0, up=0):
        """A light meter: how bright a white card is there, seen from the camera side (1 = comes out white). at in studio units, else the middle of the subject's front."""
        from output import pixels
        S, sc, r = self._s, self.scene, self.scene.render
        lo, _ = self.bounds(self._subject)
        p = Vector(at) * self.u if at is not None else Vector((self._c.x, lo[1] * self.u - .004 * S, self._c.z))
        d = direction(turn, up)
        me = bpy.data.meshes.new('meter')
        a = .03 * S
        me.from_pydata([(-a, -a, 0), (a, -a, 0), (a, a, 0), (-a, a, 0)], [], [(0, 1, 2, 3)])
        card, cd = bpy.data.objects.new('meter', me), bpy.data.cameras.new('meter')
        cam = bpy.data.objects.new('meter', cd)
        card.data.materials.append(self.mat('backdrop #808080', Specular_IOR_Level=0.))
        q = d.to_track_quat('Z', 'Y').to_euler()
        for o, k in ((card, 0), (cam, .003)):
            sc.collection.objects.link(o)
            o.location, o.rotation_euler = p + d * k * S, q
        cd.type, cd.ortho_scale, cd.clip_start, cd.clip_end = 'ORTHO', a, S * 1e-5, S
        v, im, cy = sc.view_settings, r.image_settings, sc.cycles
        was = [(o, n, getattr(o, n)) for o, n in ((sc, 'camera'), (r, 'resolution_x'), (r, 'resolution_y'), (r, 'resolution_percentage'), (r, 'use_compositing'), (r, 'use_motion_blur'), (r, 'filepath'), (r, 'film_transparent'),
                (v, 'look'), (v, 'view_transform'), (v, 'exposure'), (im, 'file_format'), (im, 'color_mode'), (cy, 'samples'), (cy, 'use_denoising'), (cy, 'use_adaptive_sampling'))]
        part = self.work('meter.png')
        try:
            sc.camera, r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_compositing, r.use_motion_blur = cam, 8, 8, 100, False, False
            v.look, v.view_transform, v.exposure = 'None', 'Standard', 1.
            im.file_format, im.color_mode, r.filepath, r.film_transparent = 'PNG', 'RGB', part, False
            cy.samples, cy.use_denoising, cy.use_adaptive_sampling = 64, False, False
            self._quiet(lambda: bpy.ops.render.render(write_still=True))
            x = float(pixels(part)[..., :3].mean())
        finally:
            for o, n, val in reversed(was):
                setattr(o, n, val)
            bpy.data.objects.remove(card)
            bpy.data.objects.remove(cam)
            self.own.drop(part)
        return ((x + .055) / 1.055) ** 2.4 / 2 / .2159 if x > .04045 else x / 12.92 / 2 / .2159

    def level(self, target=1., only=None):
        """Sets all lights (or only the named) so that a surface facing the camera gets just the light that shows its colour as it is."""
        f = target / max(self.meter(), .02)
        for n, o in self.lights.items():
            if only is None or n in only:
                o.data.energy *= f
        if only is None:
            for x in self.scene.world.node_tree.nodes:
                if x.type == 'BACKGROUND':
                    x.inputs[1].default_value *= f
        return f

    def shadow_only(self, back=None):
        """The floor shows nothing but the shadow. back = an exact colour behind ('#FFFFFF'), None = transparent."""
        ob = self.floor('backdrop #FFFFFF')
        ob.is_shadow_catcher = True
        self.scene.render.film_transparent = True
        self.back = back
        return ob

    # ---- whole sets ----
    def stage(self, kind, thing=None, color=None, side='left', floor=None, wall=None, power=1., on=None):
        """A complete set. kinds:
        shop      exact white (or color) behind, soft shadow: 쇼핑몰
        soft      tone on tone, one big window-like light, calm: 프리미엄
        dark      black (or any deep color, seen as given behind the thing), bright edges, a glow behind: 전자기기, 술, 자동차
        colour    strong colour, clear sun shadow: 캠페인
        daylight  morning sun with leaf shadows on wall and floor: 화장품, 생활
        evening   warm lamp light against blue: 조명, 향초, 술
        outdoors  sky and sun
        soft and shop are measured so that a face towards the camera shows its colour; seen from above (maps, plans, isometric rooms) lying faces get more: power=.6 to .8.
        side: where the main light comes from. floor, wall: a material instead of the colour.
        on: a block or table the thing stands on, so that the floor lies below it."""
        self.remove(*self.stage_parts, *self.lights.values())             # said again: the new set replaces the old one
        self.stage_parts, self.lights, self.back = [], {}, None
        self.scene.render.film_transparent = False
        thing = thing if thing is not None else self._own()
        self.subject(thing)
        if on is not None:
            self._foot = self.bounds(on)[0][2] * self.u
        k = -1 if side == 'left' else 1
        P = power
        if kind == 'shop':
            self.shadow_only(color or '#FFFFFF')
            self.world('#FFFFFF', .52 * P)
            self.softbox('key', 48 * k, 38, 2.4, (2.2, 2.2), .72 * P, fade='down')
            self.softbox('top', 170, 72, 2.2, (2.4, 1.6), .5 * P, fade='down')
            self.softbox('strip', -72 * k, 12, 1.8, (.5, 2.2), .22 * P, fade='strip')
            self.flag(-100 * k, 5, 1.1, (.5, 1.6))
            self.flag(100 * k, 5, 1.1, (.35, 1.6))
            self.tone('true')
            self.level(1.05 * P)
        elif kind == 'soft':
            c = color or '#E3E3E1'
            if floor or wall:
                self.floor(floor or f'backdrop {c}')
                self.wall(wall or f'backdrop {c}', 1.9)
            else:
                self.sweep(c, 2.4)
            self.world('#FFFFFF', .34 * P)
            self.softbox('key', 56 * k, 40, 2.3, (1.8, 2.4), 1.08 * P, fade='down')
            self.softbox('top', 165, 66, 2.1, (2.0, 1.2), .34 * P, fade='down')
            self.softbox('rim', -128 * k, 22, 2.0, (.4, 2.0), .5 * P, fade='strip')
            self.flag(-88 * k, 5, 1.3, (.8, 2.2))
            self.tone('true')
            self.level(1.05 * P)
            if not (floor or wall):                                    # the ground looks as given beside the thing, not lighter
                c0, S = self._c / self.u, self._s / self.u
                back = self.meter((c0.x, c0.y + 2.3 * S, self._foot / self.u + 1.25 * S))      # the sweep has risen by then
                foot = self.meter((c0.x, c0.y - .75 * S, self._foot / self.u + .002 * S), up=90)
                e = (back * foot ** 2) ** (1 / 3)                      # the floor counts more: it is nearer to the lamps and to the thing
                m = self.stage_parts[0].active_material = self.stage_parts[0].active_material.copy()
                shader(m).inputs['Base Color'].default_value = shade(c, 1.05 / max(e, .5))
        elif kind == 'dark':
            c = color or '#0B0C0E'
            self.sweep(c, 3.2, mat=floor or (f'backdrop {c}' if color else f'plastic matt {c}'))
            self.world('#8FA3C0', .012 * P)
            self.softbox('edge', 128 * k, 16, 2.0, (.42, 2.6), 1.5 * P, fade='strip')
            self.softbox('edge 2', -140 * k, 14, 2.0, (.30, 2.4), 1.1 * P, 'cool', 'strip')
            self.softbox('top', 178, 70, 1.9, (2.0, 1.3), .55 * P, fade='down')
            self.softbox('key', 66 * k, 34, 2.2, (1.4, 1.6), .55 * P, fade='down')
            self.softbox('front', 8 * k, 58, 2.4, (1.8, .8), .28 * P, fade='down')
            y = self._c.y / self.u + 3.0 * self._s / self.u
            self.spot('glow', (self._c.x / self.u, self._c.y / self.u + 1.2 * self._s / self.u, self._foot / self.u + .12 * self._s / self.u),
                      (self._c.x / self.u, y, self._c.z / self.u + .5 * self._s / self.u), .8 * P, 110, 'cool', 1., .3)
            if color:                                                  # the asked colour stands behind the thing, falling off to the edges; the thing is lit to be seen on it
                self.tone('true')
                back = (self._c.x / self.u, y - .25 * self._s / self.u, self._c.z / self.u + .45 * self._s / self.u)
                g = self.lights['glow'].data
                g.color, full = (1, 1, 1), g.energy
                with_, _ = self.meter(back), setattr(g, 'energy', 0)
                without = self.meter(back)
                g.energy = full * max(0., 1.05 * P - without) / max(with_ - without, 1e-3)
                self.level(.95 * P, ('key', 'front'))
                rest = bpy.data.collections.new('not the ground')     # the lamps that draw the edges would wash the ground out
                rest.objects.link(self.stage_parts[0])
                rest.collection_objects[0].light_linking.link_state = 'EXCLUDE'
                for n in ('edge', 'edge 2', 'top'):
                    self.lights[n].light_linking.receiver_collection = rest
            else:
                self.tone('film')
        elif kind == 'colour':
            c = color or '#F26B4E'
            if floor or wall:
                self.floor(floor or f'backdrop {c}')
                self.wall(wall or f'backdrop {c}', 1.3)
            else:
                self.sweep(c, 1.7, curve=.5)
            self.world('#FFFFFF', .36 * P)
            self.sun(42 * k, 44, .92 * P, 'white', .9)
            self.softbox('key', 60 * k, 35, 2.4, (1.6, 2.2), .32 * P, fade='down')
            self.softbox('strip', -80 * k, 15, 1.8, (.5, 2.0), .25 * P, fade='strip')
            self.tone('true')
        elif kind == 'daylight':
            c = color or '#E8E4DD'
            self.floor(floor or f'plaster {c}')
            self.wall(wall or f'plaster {c}', 1.15)
            self.world('#D9E6FF', .24 * P, '#F3F6FF')
            self.sun(58 * k, 36, 1.5 * P, 'sun', 1.3)
            self.gobo('leaves', dist=2.4)
            self.softbox('window', 78 * k, 20, 2.0, (1.4, 2.2), .22 * P, fade='down')
            self.tone('film')
        elif kind == 'evening':
            c = color or '#8C7462'
            self.floor(floor or 'walnut lacquered')
            self.wall(wall or f'plaster {c}', 1.6)
            self.world('#6F8FD8', .16 * P)
            self.softbox('lamp', 70 * k, 44, 1.6, (.8, .8), 1.5 * P, 'candle', 'round')
            self.softbox('window', -118 * k, 18, 2.2, (.8, 2.0), .8 * P, 'dusk', 'strip')
            x, y, z = (v / self.u for v in (self._c.x, self._c.y, self._foot))
            S = self._s / self.u
            self.spot('wall lamp', (x + .9 * k * S, y + .9 * S, z + 1.9 * S), (x + .7 * k * S, y + 1.6 * S, z + .7 * S), .9 * P, 95, 'candle', 1., .1)
            self.tone('film')
        elif kind == 'outdoors':
            self.floor(floor or 'concrete', 900)
            self.sky(50 * k, 32, P)
            self.tone('film', balance=7200)
        else:
            raise ValueError(f'unknown stage {kind!r}')
        return self
