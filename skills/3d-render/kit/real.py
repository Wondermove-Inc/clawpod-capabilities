"""Real things and real wear: scanned models, surfaces and skies of Poly Haven (CC0, free for any use, fetched when first used), and the traces of use that make a surface look touched.
    from real import find; find('moss', 'models')        s.scan('fern_02', at, turn, high=120)        mat='ph:mossy_rock 300'        s.hdri('ph:mossy_forest')
    s.wear(cup, .5)        s.haze(.3)        s.motes(90)        s.rain(400)"""
import json
import math
import os
import random
import urllib.request
import bpy
import numpy as np
from mathutils import Vector
from nodes import Nodes, lin, shader, source

API, HEAD = 'https://api.polyhaven.com', {'User-Agent': '3d-render-kit'}
HOME = os.path.join(os.path.expanduser('~'), '.cache', '3d-render', 'polyhaven')      # kept for the next project
_list = {}


def _get(url, path=None):
    if path and os.path.exists(path):
        return path
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=120) as r:
        data = r.read()
    if not path:
        return json.loads(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.part', 'wb') as f:
        f.write(data)
    os.replace(path + '.part', path)
    return path


def _files(name):
    """What there is of a thing; kept, so that a scene drawn once needs no connection the next time."""
    p = os.path.join(HOME, 'files', f'{name}.json')
    try:
        if not os.path.exists(p):
            _get(f'{API}/files/{name}', p)
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except OSError as e:
        raise ValueError(f"Poly Haven has no {name!r}, or there is no connection ({e}); names: from real import find; find('{name.split('_')[0]}')") from None


def find(words='', kind='models', n=30):
    """What there is: find('rock moss', 'models' | 'textures' | 'hdris') -> names, the best match first."""
    A = _list.setdefault(kind, None) or _get(f'{API}/assets?t={kind}')
    _list[kind] = A
    q = words.lower().split()
    score = {k: sum(3 * (w in k) + 2 * any(w in c for c in v['categories']) + any(w in t for t in v['tags']) for w in q) for k, v in A.items()}
    out = sorted((k for k in A if score[k] or not q), key=lambda k: (-score[k], -A[k].get('download_count', 0)))[:n]
    print(f'· {len(out)} {kind}: ' + ', '.join(out))
    return out


def sky_file(name, res='4k'):
    return _get(_files(name)['hdri'][res]['hdr']['url'], os.path.join(HOME, 'hdris', f'{name}_{res}.hdr'))


def model_file(name, res='2k'):
    f = _files(name)['gltf']
    f = (f.get(res) or f[sorted(f)[0]])['gltf']
    d = os.path.join(HOME, 'models', f'{name}_{res}')
    for rel, x in f['include'].items():
        _get(x['url'], os.path.join(d, *rel.split('/')))
    return _get(f['url'], os.path.join(d, name + '.gltf'))


def surface(x, name, size, colour, words, res='2k'):
    """Mat x becomes a photographed surface, one picture `size` studio millimetres wide, laid from all sides."""
    F, n, img = _files(name), x.n, {}
    for k in ('Diffuse', 'Rough', 'nor_gl', 'AO'):
        if k in F:
            q = F[k].get(res) or F[k][sorted(F[k])[0]]
            img[k] = _get((q.get('jpg') or q.get('png'))['url'], os.path.join(HOME, 'textures', f'{name}_{k}_{res}.jpg'))
    v = n('Mapping', Vector=x.co, Scale=(1 / (size * x.mm),) * 3).outputs[0]

    def tex(k, data=True):
        i = bpy.data.images.load(img[k], check_existing=True)
        if data:
            i.colorspace_settings.name = 'Non-Color'
        return n('TexImage', Vector=v, image=i, projection='BOX', projection_blend=.25).outputs[0]
    c = tex('Diffuse', False)
    if 'AO' in img:
        c = n.mix(.7, c, tex('AO'), 'MULTIPLY')
    if colour:
        c = n.mix(.75, c, n.mix(1., n('RGBToBW', Color=c).outputs[0], lin(colour), 'MULTIPLY'))
        c = n('HueSaturation', Value=2., Color=c).outputs[0]
    r = tex('Rough') if 'Rough' in img else .7
    if 'wet' in words:
        pool = n.map(x.noise(size * .5, 3), .48, .58)
        c = n.mix(1., c, (.45, .45, .45, 1), 'MULTIPLY')
        r = n.mixf(pool, n.math('MULTIPLY', r, .55), .04)
    x.set(Base_Color=c, Roughness=r)
    if 'nor_gl' in img:
        n.put(x.p, 'Normal', n('NormalMap', Color=tex('nor_gl'), Strength=.35 if 'wet' in words else 1.).outputs[0])


class Real:
    def recolour(self, thing, hue=0., saturation=1., value=1., soft=0.):
        """Another shade of something scanned, its pattern kept: s.recolour(lemon, hue=-14, value=1.25, soft=.2). hue in degrees (minus: towards orange), soft: how much light goes through the skin (fruit .2, leaves .3)."""
        for o in self.parts(thing):
            for q in o.material_slots:
                if not q.material or not q.material.node_tree:
                    continue
                m = q.material = q.material.copy()
                t = m.node_tree
                p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if p is None:
                    continue
                c, h = p.inputs['Base Color'], t.nodes.new('ShaderNodeHueSaturation')
                h.inputs['Hue'].default_value, h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = .5 + hue / 360, saturation, value
                if c.links:
                    t.links.new(c.links[0].from_socket, h.inputs['Color'])
                else:
                    h.inputs['Color'].default_value = c.default_value
                t.links.new(h.outputs['Color'], c)
                if soft:
                    p.inputs['Subsurface Weight'].default_value = soft
                    p.inputs['Subsurface Radius'].default_value = (1., .6, .2)
                    p.inputs['Subsurface Scale'].default_value = .004
        return thing

    def scan(self, name, at=(0, 0, 0), turn=0, high=None, wide=None, scale=1., part=None, res='2k'):
        """A scanned thing at its true size with the middle of its foot at `at`: rock, fern, stump, chair, vase … turn: degrees, or (90, 0, 20) to lay it on its side. high or wide: make it that large instead. part: one of a set (0, 1, …), else all of it."""
        path = model_file(name, res)
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in old]
        ob = [o for o in new if o.type == 'MESH']
        for o in ob:
            m = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = m
        for o in new:
            if o.type != 'MESH':
                bpy.data.objects.remove(o)
        if part is not None:
            ob = sorted(ob, key=lambda o: o.name)
            keep = ob[part % len(ob)]
            for o in ob:
                if o is not keep:
                    bpy.data.objects.remove(o)
            ob = [keep]
        for o in ob:
            if self.scene.collection not in o.users_collection:
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                self.scene.collection.objects.link(o)
        self.layer.update()
        from mathutils import Euler, Matrix
        lean = Euler([math.radians(v) for v in turn]).to_matrix().to_4x4() if isinstance(turn, (tuple, list)) else Matrix.Rotation(math.radians(turn), 4, 'Z')
        P = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in ob])
        lo, hi = P.min(0), P.max(0)
        k = scale * (high * self.u / max(1e-6, hi[2] - lo[2]) if high else wide * self.u / max(1e-6, max(hi[0] - lo[0], hi[1] - lo[1])) if wide else (self.mm / .001))
        M = lean @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])))
        low = min((M @ o.matrix_world @ v.co).z for o in ob for v in o.data.vertices)      # lying down, its lowest point is another
        M = Matrix.Translation(Vector(at) * self.u - Vector((0, 0, low))) @ M
        for i, o in enumerate(ob):
            o.matrix_world = M @ o.matrix_world
            o.name = f'{name} {i}' if len(ob) > 1 else name
        self.layer.update()
        self.stage_parts += ob                                                    # belongs to the set: it is not what the camera frames
        return ob[0] if len(ob) == 1 else ob

    def strew(self, name, n, middle=(0, 0, 0), spread=(200, 200), clear=0., high=(10, 40), seed=1, part=True, sink=.15, res='1k'):
        """Many of a scanned thing laid about: s.strew('namaqualand_stones_01', 40, spread=(300, 200), clear=60). clear: free round the middle; high: from, to."""
        r, out, proto = random.Random(seed), [], {}
        for i in range(n):
            for _ in range(60):
                x, y = middle[0] + r.gauss(0, spread[0] / 2), middle[1] + r.gauss(0, spread[1] / 2)
                if math.hypot(x - middle[0], y - middle[1]) >= clear:
                    break
            p = r.randrange(6) if part else None
            if p not in proto:
                proto[p] = self.scan(name, part=p, high=100, res=res)
                proto[p] = proto[p] if isinstance(proto[p], list) else [proto[p]]
            h = high[0] + (high[1] - high[0]) * r.random() ** 2
            for q in proto[p]:
                o = bpy.data.objects.new(f'{name} {i}', q.data)
                self.scene.collection.objects.link(o)
                from mathutils import Matrix
                o.matrix_world = Matrix.Translation(Vector((x, y, middle[2] - h * sink)) * self.u) @ Matrix.Rotation(r.uniform(0, 6.283), 4, 'Z') @ Matrix.Rotation(r.uniform(-.3, .3), 4, 'X') @ Matrix.Scale(h / 100, 4) @ q.matrix_world
                out.append(o)
        for qs in proto.values():
            for q in qs:
                self.stage_parts.remove(q)
                bpy.data.objects.remove(q)
        self.stage_parts += out
        return out

    # ---- the traces of use ----
    def wear(self, thing, amount=.5, dust=1., prints=1., scratches=1., edges=1., seed=1):
        """What a thing looks like that somebody uses: smudges where hands were, hair scratches, dust on what lies flat, edges rubbed bright. .25 new from the box, .5 used and cared for, 1 old. Turn single ones off with 0.
        It works on every material but prints with a finish of their own; call it when the materials are right."""
        done = {}
        for o in self.parts(thing):
            for sl in o.material_slots:
                m = sl.material
                if m is None or not m.node_tree or not shader(m):
                    continue
                if m.name not in done:
                    done[m.name] = self._used(m.copy(), amount, dust, prints, scratches, edges, seed)
                sl.link = 'OBJECT'
                sl.material = done[m.name]
        return thing

    def _used(self, m, a, dust, prints, scratches, edges, seed):
        n, p, mm = Nodes(m.node_tree), shader(m), self.mm
        co = n('VectorMath', operation='ADD', in0=n('TexCoord').outputs['Object'], in1=(seed * .37, seed * .11, seed * .53)).outputs[0]
        geo = n('NewGeometry')
        now = lambda k: source(p.inputs[k]) if p.inputs[k].is_linked else (tuple(p.inputs[k].default_value) if p.inputs[k].type == 'RGBA' else p.inputs[k].default_value)
        noise = lambda size, detail=4., stretch=(1, 1, 1), rot=(0, 0, 0): n('TexNoise', Vector=n('Mapping', Vector=co, Scale=stretch, Rotation=rot).outputs[0], Scale=1 / (size * mm), Detail=detail, Roughness=.6).outputs[0]
        r, c = now('Roughness'), now('Base Color')
        clear = float(p.inputs['Transmission Weight'].default_value) if 'Transmission Weight' in p.inputs else 0.
        if prints:                                                                 # smears with the ridges of a finger in them
            zone = n.map(noise(26, 3), .54, .66)
            ridge = n('TexWave', Vector=n('Mapping', Vector=co, Rotation=(.6, .3, .9)).outputs[0], Scale=.55 / mm / 6.283 * .9, Distortion=9., Detail=1., Detail_Scale=.4).outputs[1]
            smear = n.math('MULTIPLY', zone, n.map(ridge, .2, .9, .45, 1.))
            r = n.math('ADD', r, n.math('MULTIPLY', smear, .20 * a * prints * (.6 if clear > .5 else 1)), clamp=True)
        if scratches:
            lines = n.math('MAXIMUM', n.map(noise(3.2, 2, (1, .012, 1), (.3, .2, .5)), .70, .73), n.map(noise(4.1, 2, (.014, 1, 1), (.1, .7, 1.9)), .71, .74))
            b = {'Normal': source(p.inputs['Normal'])} if p.inputs['Normal'].is_linked else {}
            n.put(p, 'Normal', n('Bump', Height=lines, Distance=-.03 * mm, Strength=min(1., .55 * a * scratches), **b).outputs[0])
            r = n.math('ADD', r, n.math('MULTIPLY', lines, .18 * a * scratches), clamp=True)
        if edges and clear < .5:
            bevel = n('Bevel', Radius=.55 * mm, samples=4).outputs[0]
            off = n.map(n('VectorMath', operation='DOT_PRODUCT', in0=bevel, in1=geo.outputs['Normal']).outputs['Value'], .985, .93, 0, 1)
            rub = n.math('MULTIPLY', off, n.map(noise(7, 5), .42, .6))
            rub = n.math('MULTIPLY', rub, .55 * a * edges)
            c = n.mix(rub, c, n.mix(.5, c, (.62, .60, .57, 1)))
            r = n.mixf(rub, r, .38)
        if dust:
            up = n.map(n('SeparateXYZ', Vector=geo.outputs['Normal']).outputs[2], .55, 1.)
            lay = n.math('MULTIPLY', up, n.map(noise(1.1, 6), .35, .75, .25, 1.))
            lay = n.math('MULTIPLY', lay, n.map(noise(45, 3), .3, .7, .4, 1.))
            lay = n.math('MULTIPLY', lay, .30 * a * dust)
            c = n.mix(lay, c, (.50, .47, .42, 1))
            r = n.mixf(lay, r, .9)
        n.put(p, 'Roughness', r)
        n.put(p, 'Base Color', c)
        return m

    def _around(self):
        if not hasattr(self, '_s'):                                          # before a stage: round what is there
            self.subject(self._own())
        return self._s

    # ---- air ----
    def haze(self, much=.3, color='#C9D4DE', high=None):
        """Air one can see: light gets beams, what is far fades. much .2 a breath, 1 mist, 3 fog. Too much takes the blacks away and with them the picture: look(compare=True). It costs time in every picture and wants a light from behind or the side."""
        S = self._around()
        ob = self.box('공기', 14 * S / self.u, 14 * S / self.u, (high or 6 * S / self.u), (self._c.x / self.u, self._c.y / self.u, self._foot / self.u - .02 * S / self.u), edge=0)
        m = bpy.data.materials.new('air')
        if not m.node_tree:
            m.use_nodes = True
        m.node_tree.nodes.clear()
        n = Nodes(m.node_tree)
        v = n('VolumePrincipled', Density=.075 * much / S)
        n.put(v, 'Color', lin(color))
        n.put(v, 'Anisotropy', .55)
        m.node_tree.links.new(v.outputs[0], n('OutputMaterial').inputs['Volume'])
        ob.data.materials.clear()
        ob.data.materials.append(m)
        self.stage_parts.append(ob)
        self.scene.cycles.volume_bounces = 1
        return ob

    def motes(self, n=90, size=.0009, seed=4, speed=.02):
        """Dust in the light behind and beside the thing, drifting; none in front of it, where it would look like a stain."""
        import effects
        r, S = np.random.default_rng(seed), self._around() / self.u
        P, d, z = r.uniform(-1, 1, (n, 3)) * (1.2 * S, .55 * S, .8 * S) + (self._c.x / self.u, self._c.y / self.u + .95 * S, self._foot / self.u + .8 * S), r.normal(0, 1, (n, 3)), r.uniform(.35, 1.4, n)
        base = self.ball('티끌', 2 * size * S, mat='glow #FFF3DC x.8')
        q = effects.swarm(self, '티끌들', base, lambda t: (P + d * speed * S * t + .02 * S * np.sin(t * .9 + d * 7), z))
        self.stage_parts.append(q)
        return q

    def rain(self, n=500, slant=8, speed=5., length=.05, seed=2, front=.9):
        """Falling rain round the thing. slant: degrees; speed: heights of the set in a second. Wants haze or a light from behind."""
        import effects
        r, S = np.random.default_rng(seed), self._around() / self.u
        c = np.array((self._c.x / self.u, self._c.y / self.u, self._foot / self.u))
        P, sp = r.uniform(-1, 1, (n, 3)) * (1.8 * S, front * 1.6 * S, 1.3 * S), r.uniform(.8, 1.2, n)
        k = math.tan(math.radians(slant))
        base = self.cyl('빗줄기', .0022 * S, length * S, mat='water', edge=0)
        H = 2.6 * S

        def fn(t):
            z = (P[:, 2] + 1.3 * S - speed * S * sp * t) % H
            return np.stack([P[:, 0] + c[0] - k * z, P[:, 1] + c[1], z + c[2]], 1), np.stack([np.ones(n), np.ones(n), sp], 1), np.tile((0, -slant, 0), (n, 1))
        q = effects.swarm(self, '비', base, fn)
        self.stage_parts.append(q)
        return q
