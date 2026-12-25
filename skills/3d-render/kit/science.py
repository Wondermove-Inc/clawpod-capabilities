"""Parts for science and teaching, with the numbers that must be right.

    from science import balls, sticks, molecule, dna, graphene, planet, stars, PLANETS, CPK"""
import math
import os
import urllib.parse
import urllib.request
import numpy as np
from mathutils import Vector

# element: (colour used in school books and by most programs, radius of the ball in pm (covalent), van der Waals radius in pm)
CPK = {'H': ('#F4F4F2', 31, 120), 'C': ('#3B3E42', 76, 170), 'N': ('#3458D8', 71, 155), 'O': ('#E23B2E', 66, 152), 'F': ('#7CCB4E', 57, 147), 'P': ('#F08A24', 107, 180), 'S': ('#F2C832', 105, 180),
       'Cl': ('#3FAE49', 102, 175), 'Br': ('#9A3B26', 120, 185), 'I': ('#6B2FA0', 139, 198), 'Na': ('#8E5BD0', 166, 227), 'K': ('#7D3FC4', 203, 275), 'Li': ('#B06FE0', 128, 182), 'Mg': ('#4FA35B', 141, 173),
       'Ca': ('#5FB04B', 176, 231), 'Fe': ('#D9742B', 132, 200), 'Cu': ('#C77B3C', 132, 140), 'Zn': ('#7F86B5', 122, 139), 'Si': ('#D9B48A', 111, 210), 'Al': ('#B9A9A6', 121, 184)}
# mean radius km, axis tilt degrees, day in hours (sidereal, minus = backwards), distance from the sun in AU, year in days (NASA fact sheets)
PLANETS = {'태양': (695700, 7.25, 609.1, 0, 0), '수성': (2439.7, .03, 1407.6, .387, 88), '금성': (6051.8, 177.4, -5832.5, .723, 224.7), '지구': (6371, 23.44, 23.93, 1, 365.25), '달': (1737.4, 6.68, 655.7, 1, 27.32),
           '화성': (3389.5, 25.19, 24.62, 1.524, 687), '목성': (69911, 3.13, 9.93, 5.203, 4331), '토성': (58232, 26.73, 10.66, 9.537, 10747), '천왕성': (25362, 97.77, -17.24, 19.19, 30589), '해왕성': (24622, 28.32, 16.11, 30.07, 59800)}


def _one(s, name, parts, mat, at):
    """[(verts, faces)] as one object."""
    v, f, n = [], [], 0
    for a, b in parts:
        v.append(a)
        f += (np.asarray(b) + n).tolist() if not isinstance(b, list) else [[i + n for i in q] for q in b]
        n += len(a)
    return s.mesh(name, np.concatenate(v), f, mat, at, smooth=60)


def _ball(n=20):
    m, v, f = n // 2, [(0, 0, -1)], []
    for i in range(1, m):
        a = -math.pi / 2 + math.pi * i / m
        v += [(math.cos(a) * math.cos(2 * math.pi * j / n), math.cos(a) * math.sin(2 * math.pi * j / n), math.sin(a)) for j in range(n)]
    v.append((0, 0, 1))
    r = lambda i, j: 1 + (i - 1) * n + j % n
    for j in range(n):
        f.append([0, r(1, j + 1), r(1, j)])
        f += [[r(i, j), r(i, j + 1), r(i + 1, j + 1), r(i + 1, j)] for i in range(1, m - 1)]
        f.append([r(m - 1, j), r(m - 1, j + 1), len(v) - 1])
    return np.array(v), f


def balls(s, name, points, d, mat, at=(0, 0, 0), fine=20):
    """Many balls as one object; d one number or one for each."""
    v, f = _ball(fine)
    d = np.broadcast_to(np.asarray(d, float), (len(points),))
    return _one(s, name, [(v * k / 2 + np.array(p), f) for p, k in zip(points, d)], mat, at)


def sticks(s, name, pairs, d, mat, at=(0, 0, 0), sides=14):
    """Round bars from a to b, [(a, b), ...], as one object: bonds, lattices, networks, a truss."""
    out = []
    for a, b in pairs:
        a, b = Vector(a), Vector(b)
        w = (b - a).normalized()
        u = w.orthogonal().normalized()
        t = w.cross(u)
        ring = [(u * math.cos(2 * math.pi * i / sides) + t * math.sin(2 * math.pi * i / sides)) * d / 2 for i in range(sides)]
        v = np.array([a + q for q in ring] + [b + q for q in ring])
        f = [[i, (i + 1) % sides, sides + (i + 1) % sides, sides + i] for i in range(sides)] + [list(range(sides))[::-1], list(range(sides, 2 * sides))]
        out.append((v, f))
    return _one(s, name, out, mat, at)


def molecule(s, what, size=100., style='ball', at=(0, 0, 0), finish='plastic gloss', lift=True):
    """A real molecule in its measured or computed shape. what: English name ('caffeine', 'aspirin', 'water') or CID, fetched from PubChem (public domain data), or the path of an .sdf/.mol file.
    style 'ball' (ball and stick) or 'fill' (how much room the atoms take). size: longest side in studio units. Returns the group; it prints formula, atoms and scale for the caption."""
    if os.path.exists(str(what)):
        text = open(what, encoding='utf-8', errors='replace').read()
    else:
        kind = 'cid' if str(what).isdigit() else 'name'
        path = s.work('cache', f'{what}.sdf'.replace(' ', '_').replace('/', '_'))
        if not os.path.exists(path):
            url = f'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/{kind}/{urllib.parse.quote(str(what))}/SDF?record_type=3d'
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            open(path, 'wb').write(data)
        text = open(path, encoding='utf-8').read()
    ln = text.splitlines()
    na, nb = int(ln[3][:3]), int(ln[3][3:6])
    atoms = [(l[31:34].strip(), np.array([float(l[i:i + 10]) for i in (0, 10, 20)])) for l in ln[4:4 + na]]
    bonds = [(int(l[:3]) - 1, int(l[3:6]) - 1, int(l[6:9])) for l in ln[4 + na:4 + na + nb]]
    p = np.array([a[1] for a in atoms])
    p -= p.mean(0)
    _, _, ax = np.linalg.svd(p, full_matrices=False) if len(p) > 2 else (0, 0, np.eye(3))      # longest way across, thinnest towards the camera
    if np.linalg.det(ax) < 0:
        ax[2] *= -1
    p = p @ ax.T
    p = np.stack([p[:, 0], p[:, 2] * -1, p[:, 1]], 1)
    rad = np.array([CPK.get(a, ('#D070B0', 120, 190))[2 if style == 'fill' else 1] / 100 * (1 if style == 'fill' else .62) for a, _ in atoms])
    span = (p + rad[:, None]).max(0) - (p - rad[:, None]).min(0)
    k = size / span.max()
    p, rad = p * k, rad * k
    if lift:
        p[:, 2] -= (p[:, 2] - rad).min()
    out, count = [], {}
    for el in dict.fromkeys(a for a, _ in atoms):
        i = [j for j, a in enumerate(atoms) if a[0] == el]
        count[el] = len(i)
        out.append(balls(s, el, p[i], rad[i] * 2, f'{finish} {CPK.get(el, ("#D070B0",))[0]}', at, 40))
    if style != 'fill':
        pairs = []
        for a, b, n in bonds:
            w = Vector(p[b] - p[a]).normalized()
            side = w.cross(Vector((0, 1, 0)))
            side = np.array(side.normalized() if side.length > .1 else Vector((1, 0, 0))) * .17 * k
            pairs += [(p[a] + side * q, p[b] + side * q) for q in {1: (0,), 2: (-1, 1), 3: (-1.5, 0, 1.5)}.get(n, (0,))]
        out.append(sticks(s, '결합', pairs, (.13 if any(n > 1 for _, _, n in bonds) else .2) * k, 'plastic matt #C9CDD2', at))
    order = [e for e in ('C', 'H') if e in count] + sorted(e for e in count if e not in ('C', 'H'))
    print('·', what, ''.join(f'{e}{count[e] if count[e] > 1 else ""}' for e in order), f'{na} atoms, 0.1 nm = {k:.3g} units')
    return s.group(str(what), *out, at=at)


# ---- DNA ----
BASES = {'A': '#E8604C', 'T': '#F2B441', 'G': '#3E8E7E', 'C': '#4A78C8'}


def dna(s, sequence, nm=20., at=(0, 0, 0), strand='plastic soft #E9ECF1', second=None, colours=None, bond='plastic soft #FFFFFF'):
    """B-DNA, upright, right-handed, true to scale: 2.0 nm wide, 0.34 nm from pair to pair, 10.5 pairs a turn, a wide and a narrow groove, A-T with two and G-C with three hydrogen bonds.
    sequence: the bases of one strand ('ATGCGT...'); nm: studio units per nanometre. Returns {'all', 'strands': [a, b], 'pairs': [(base, base, bonds) ...]}; to open it, turn and move the pairs from the end inwards."""
    col, pair = {**BASES, **(colours or {})}, {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
    rise, r, step, gap = .34 * nm, .93 * nm, math.radians(360 / 10.5), math.radians(133)
    n = len(sequence)
    P = lambda i, off, q=r: np.array([q * math.cos(i * step + off), q * math.sin(i * step + off), (i + .8) * rise])
    strands = []
    for off, m in ((0, strand), (gap, second or strand)):
        line = [P(i, off) for i in np.arange(-.5, n - .49, .125)]
        strands.append(s.tube('가닥', line, .30 * nm, at, m, smooth=False))
    rungs = []
    for i, b in enumerate(sequence.upper()):
        a0, b0 = P(i, 0, r * .98), P(i, gap, r * .98)
        # the pair lies towards the wide groove side, so that it passes close to the axis
        axis = np.array([0, 0, a0[2]])
        am, bm = (a0 + axis * 0 + (b0 - a0) * .06), (b0 + (a0 - b0) * .06)
        mid = (a0 + b0) / 2
        mid[:2] *= .35
        big = b in 'AG'                                                   # purine: two rings, longer
        cut = .57 if big else .43
        way = [am, a0 + (mid - a0) * .6, mid, b0 + (mid - b0) * .6, bm]
        L = np.concatenate([[0], np.cumsum([np.linalg.norm(q - p) for p, q in zip(way, way[1:])])])
        at_ = lambda u: np.array([np.interp(u * L[-1], L, [w[k] for w in way]) for k in range(3)])
        parts = []
        for (u0, u1), letter in (((0, cut - .07), b), ((1, cut + .07), pair[b])):
            pts = [at_(u) for u in np.linspace(u0, u1, 9)]
            parts.append(s.tube(letter, pts, 0, at, f'plastic soft {col[letter]}', smooth=False, flat=(.34 * nm, .115 * nm)))
        x0, x1 = at_(cut - .06), at_(cut + .06)
        side = np.cross(x1 - x0, (0, 0, 1))
        side = side / np.linalg.norm(side) * .085 * nm
        k = 3 if b in 'GC' else 2
        parts.append(sticks(s, '수소 결합', [(x0 + side * q, x1 + side * q) for q in (np.arange(k) - (k - 1) / 2)], .035 * nm, bond, at))
        rungs.append(parts)
    return {'all': s.group('DNA', *strands, *[q for p in rungs for q in p], at=at), 'strands': strands, 'pairs': rungs}


def graphene(s, w, d, bond=14.2, at=(0, 0, 0), mat='plastic gloss #2E3238', atom=None, stick=None):
    """One sheet of carbon, honeycomb, lying (0.142 nm from atom to atom = `bond` units; sheets of graphite are 0.335 nm apart = 2.36 x bond)."""
    P, idx = [], {}
    a = bond
    for i in range(-int(w / a) - 2, int(w / a) + 3):
        for j in range(-int(d / a) - 2, int(d / a) + 3):
            x, y = 1.5 * a * i, math.sqrt(3) * a * (j + i / 2)
            for q in ((x, y), (x + a, y)):
                if abs(q[0]) <= w / 2 and abs(q[1]) <= d / 2:
                    idx[(round(q[0], 2), round(q[1], 2))] = len(P)
                    P.append((*q, 0))
    P = np.array(P)
    pairs = [(P[i], P[j]) for i in range(len(P)) for j in np.nonzero(np.abs(np.linalg.norm(P - P[i], axis=1) - a) < a * .05)[0] if i < j]
    return s.group('그래핀', balls(s, '탄소', P, atom or a * .42, mat, at, 16), sticks(s, '결합', pairs, stick or a * .16, mat, at, 10), at=at)


# ---- planets ----
LOOK = {'수성': ('#5E5751', '#8E857B', '#B9AFA3'), '금성': ('#C9A469', '#DCBB82', '#EBD3A2'), '달': ('#5F5E5C', '#8F8D89', '#C4C1BB'), '화성': ('#5E2E1C', '#B35A34', '#DD9A6A'),
        '목성': ('#8E5535', '#C99C70', '#EADBC2'), '토성': ('#B08F5A', '#D3B67E', '#E8D3A2'), '천왕성': ('#8FC4CC', '#A8D6DB', '#C4E6E8'), '해왕성': ('#2A4FA8', '#3F6CC8', '#7FA3E4')}


def planet(s, name, d, at=(0, 0, 0), lean=None, rings=True, clouds=True):
    """A planet by its Korean name (수성 ... 해왕성, 달, 태양) with diameter d, its axis tilted as it is, hanging with its middle at `at`. Turn it with s.spin(p, 1) round its own axis.
    lean: to which side the axis leans, 0 right, 90 towards the viewer (so that one looks onto Saturn's rings).
    True sizes: d = PLANETS[name][0] * k with one k for all. The surface is drawn after nature, not a photo; for a real photo of the earth: data3d.globe(picture=...)."""
    from nodes import Nodes, lin, shader
    a = np.linspace(-math.pi / 2, math.pi / 2, 129)
    ob = s.lathe(name, [(d / 2 * math.cos(q), d / 2 * math.sin(q)) for q in a], (0, 0, 0), None, seg=256)
    x = s.mat('backdrop #FFFFFF').copy()
    ob.data.materials.append(x)
    n, p, r = Nodes(x.node_tree), shader(x), d / 2 * s.u
    v = n('VectorMath', operation='SCALE', in0=n('TexCoord').outputs['Object'], Scale=1 / r).outputs[0]      # the unit ball
    lat = n('SeparateXYZ', Vector=v).outputs[2]
    noise = lambda size, detail=6., rough=.55, vec=v, dist=0.: n('TexNoise', Vector=vec, Scale=1 / size, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    n.put(p, 'Roughness', .75)
    if name == '태양':
        f = n.math('ADD', n.math('MULTIPLY', noise(.05, 8, .7), .5), n.math('MULTIPLY', noise(.4, 5), .5))
        face = n('LayerWeight', Blend=.25).outputs['Facing']
        n.put(p, 'Base_Color', '#000000')
        n.put(p, 'Emission_Color', n.mix(n.map(face, .2, 1), n.ramp(f, [(.36, '#F08A1E'), (.5, '#FFC04A'), (.64, '#FFF0B8')]), lin('#E8641A')))
        n.put(p, 'Emission_Strength', 1.6)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False  # its light is s.sun(...), from the side where it stands
    elif name == '지구':
        from data3d import _mask
        import bpy
        w = 3072
        m = _mask(w, w // 2)
        im = bpy.data.images.new('땅과 바다', w, w // 2)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(np.repeat(m[::-1, :, None], 4, 2).astype('f').ravel())
        im.pack()
        q = n('SeparateXYZ', Vector=v)
        lo = n.math('ADD', n.math('DIVIDE', n.math('ARCTAN2', q.outputs[0], n.math('MULTIPLY', q.outputs[1], -1)), 2 * math.pi), .5)
        la = n.math('ADD', n.math('DIVIDE', n.math('ARCSINE', lat), math.pi), .5)
        land = n('TexImage', Vector=n('CombineXYZ', X=lo, Y=la).outputs[0], image=im, interpolation='Cubic', extension='EXTEND').outputs[0]
        high = n.math('ABSOLUTE', lat)
        dry = n.math('MULTIPLY', n.map(n.math('ABSOLUTE', n.math('SUBTRACT', high, .4)), .24, .04), n.map(noise(.35), .42, .58))
        green = n.mix(dry, n.ramp(noise(.12, 8), [(.35, '#22381F'), (.6, '#52643A')]), n.ramp(noise(.1, 8), [(.35, '#A8834F'), (.65, '#D9BE8C')]))
        white = n.map(n.math('ADD', high, n.math('MULTIPLY', noise(.15), .16)), .96, 1.0)
        n.put(p, 'Base_Color', n.mix(white, n.mix(land, n.mix(n.map(noise(.6), .3, .7), '#082048', '#0E3768'), green), '#F4F8FB'))
        n.put(p, 'Roughness', n.mixf(land, .32, .9))
        if clouds:
            c = s.lathe('구름', [(d * .5035 * math.cos(q), d * .5035 * math.sin(q)) for q in a], (0, 0, 0), None, seg=256)
            y = s.mat('backdrop #FFFFFF').copy()
            c.data.materials.append(y)
            k = Nodes(y.node_tree)
            u = k('VectorMath', operation='SCALE', in0=k('TexCoord').outputs['Object'], Scale=1 / r).outputs[0]
            u = k('Mapping', Vector=u, Scale=(1, 1, 1.9)).outputs[0]
            f = k('TexNoise', Vector=u, Scale=2.6, Detail=10., Roughness=.62, Distortion=.9).outputs[0]
            k.put(shader(y), 'Alpha', k.math('MULTIPLY', k.map(f, .52, .70), .92))
            c.parent = ob
    else:
        dark, mid, pale = LOOK[name]
        if name in ('목성', '토성', '천왕성', '해왕성'):                 # gas: bands along the turning, torn at their edges
            force = {'목성': .16, '토성': .05, '천왕성': .02, '해왕성': .06}[name]
            wind = n('Mapping', Vector=v, Scale=(1, 1, 2.6)).outputs[0]
            z = n.math('ADD', lat, n.math('MULTIPLY', n.math('SUBTRACT', noise(.22, 9, .62, wind, 1.2), .5), force))
            band = n('TexNoise', noise_dimensions='1D', W=z, Scale={'목성': 7., '토성': 8., '천왕성': 1.5, '해왕성': 4.}[name], Detail=3., Roughness=.6).outputs[0]
            col = n.ramp(band, [(.30, dark), (.44, mid), (.54, pale), (.66, mid)])
            if name == '목성':                                         # the great red spot, 22 degrees south
                c = n.math('SQRT', n.math('ADD', n.math('POWER', n.math('MULTIPLY', n.math('SUBTRACT', n('SeparateXYZ', Vector=v).outputs[0], .42), .62), 2), n.math('POWER', n.math('ADD', lat, .375), 2)))
                side = n.math('LESS_THAN', n('SeparateXYZ', Vector=v).outputs[1], 0)
                col = n.mix(n.math('MULTIPLY', n.map(c, .125, .10), side), col, pale)
                col = n.mix(n.math('MULTIPLY', n.map(c, .10, .07), side), col, n.mix(n.map(noise(.05, 6), .35, .65), '#B85A35', '#CC7D55'))
            n.put(p, 'Roughness', .9)
        else:
            f = n.math('ADD', n.math('MULTIPLY', noise(.7, 8, .62, dist=.6), .62), n.math('MULTIPLY', noise(.09, 8, .7), .38))
            col = n.ramp(f, [(.36, dark), (.5, mid), (.64, pale)])
            if name == '금성':
                col = n.ramp(noise(.5, 7, .55, n('Mapping', Vector=v, Scale=(1, 1, 3)).outputs[0], 1.4), [(.34, dark), (.5, mid), (.66, pale)])
            if name == '화성':
                col = n.mix(n.map(n.math('ADD', n.math('ABSOLUTE', lat), n.math('MULTIPLY', noise(.12), .08)), .992, 1.012), col, '#F3ECE6')
            if name in ('수성', '달'):                                   # craters of three sizes
                for size, deep in ((.34, .020), (.13, .009), (.05, .004)):
                    q = n('TexVoronoi', Vector=v, Scale=1 / size).outputs['Distance']
                    dent = n.math('ADD', n.map(q, .0, .34), n.math('MULTIPLY', n.math('MULTIPLY', n.map(q, .26, .36), n.map(q, .52, .36)), .5))
                    nor = {'Normal': p.inputs['Normal'].links[0].from_socket} if p.inputs['Normal'].is_linked else {}
                    n.put(p, 'Normal', n('Bump', Height=dent, Distance=deep * r * 2, Strength=.8, **nor).outputs[0])
        n.put(p, 'Base_Color', col)
        if name != '금성' and name not in ('수성', '달'):
            n.put(p, 'Normal', n('Bump', Height=noise(.05, 8, .7), Distance=(.012 if name == '화성' else .001) * r, Strength=.6).outputs[0])
    parts = [ob]
    if name == '토성' and rings:                                       # D to A ring: 1.11 - 2.27 radii; the dark Cassini gap at 1.95 - 2.03
        m = 256
        ring = np.linspace(0, 2 * math.pi, m, endpoint=False)
        vs = [(q * d / 2 * math.cos(b), q * d / 2 * math.sin(b), 0) for q in (1.11, 2.27) for b in ring]
        disc = s.mesh('고리', vs, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], None, smooth=0)
        y = s.mat('backdrop #FFFFFF').copy()
        disc.data.materials.append(y)
        k = Nodes(y.node_tree)
        q = k('VectorMath', operation='LENGTH', in0=k('TexCoord').outputs['Object']).outputs['Value']
        q = k.math('DIVIDE', q, r)
        f = k('TexNoise', noise_dimensions='1D', W=q, Scale=26., Detail=6., Roughness=.75).outputs[0]
        k.put(shader(y), 'Base_Color', k.ramp(f, [(.3, '#8F7A5C'), (.55, '#D8C49C'), (.75, '#F1E4C6')]))
        thick = k.ramp(k.map(q, 1.11, 2.27, 0, 1, False), [(0, .05), (.10, .18), (.35, .30), (.37, .92), (.715, .95), (.725, .04), (.785, .04), (.795, .72), (.97, .66), (1, 0)])
        k.put(shader(y), 'Alpha', k.math('MULTIPLY', thick, k.map(f, .2, .5, .72, 1)))
        k.put(shader(y), 'Emission_Color', lin('#D8C49C'))                  # ice lets the light through
        k.put(shader(y), 'Emission_Strength', .22)
        disc.parent = ob
    for q in parts:
        q.visible_diffuse = False                                         # planets side by side do not light each other
    tilt = PLANETS[name][1]
    ob.data.name = name
    ob.rotation_mode = 'ZXY'
    g = s.group(name, *parts, at=(0, 0, 0))
    g.location = Vector(at) * s.u
    lean = math.radians({'토성': 62}.get(name, 20) if lean is None else lean)
    a = math.radians(tilt)
    g.rotation_mode = 'QUATERNION'
    g.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector((math.sin(a) * math.cos(lean), -math.sin(a) * math.sin(lean), math.cos(a))))
    return ob


def stars(s, thing, n=500, seed=4, color='#C9D6EA'):
    """A quiet field of stars far behind the thing, small and uneven, so that black is not empty."""
    lo, hi = s.bounds(thing)
    w, m = max(b - a for a, b in zip(lo, hi)), [(a + b) / 2 for a, b in zip(lo, hi)]
    r = np.random.default_rng(seed)
    P = np.stack([m[0] + (r.random(n) - .5) * w * 5, np.full(n, m[1] + w * 3), m[2] + (r.random(n) - .5) * w * 3.4], 1)
    big = np.clip(r.pareto(2.2, n) * .0012 + .0011, 0, .0065) * w
    out = [balls(s, '별', P[i::3], big[i::3], s.mat(f'glow {color} x{k}'), fine=8) for i, k in enumerate((.35, .8, 1.8))]
    s.stage_parts += out
    return out
