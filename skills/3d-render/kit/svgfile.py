"""SVG as solids: what Blender's reader leaves out (style sheets, lines with a width, words, gradients) is worked out here,
each drawn element is given to Blender's reader alone, with the transforms that lie above it."""
import copy
import math
import os
import re
import tempfile
import xml.etree.ElementTree as ET
import bpy
import numpy as np
from mathutils import Vector

NS = '{http://www.w3.org/2000/svg}'
HREF = '{http://www.w3.org/1999/xlink}href'
DRAWN = ('path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon')
INHERIT = ('fill', 'fill-rule', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'stroke-miterlimit', 'font-size', 'font-family', 'font-weight', 'text-anchor', 'letter-spacing', 'color', 'visibility')
ET.register_namespace('', NS[1:-1])
ET.register_namespace('xlink', HREF[1:-5])


def _tag(e):
    return e.tag.rsplit('}', 1)[-1] if isinstance(e.tag, str) else ''


def _num(v, d=0.):
    m = re.match(r'\s*(-?[\d.]+(?:e-?\d+)?)\s*(px|pt|mm|cm|in|em|%)?', v or '')
    return float(m[1]) * {'pt': 4 / 3, 'mm': 96 / 25.4, 'cm': 96 / 2.54, 'in': 96}.get(m[2], 1) if m else d


def _css(root):
    """[(selector parts, {property: value})] of the simple rules in <style>: tag, .class, #id, and lists of them."""
    text = re.sub(r'/\*.*?\*/', '', ' '.join(e.text or '' for e in root.iter() if _tag(e) == 'style'), flags=re.S)
    rules = []
    for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', text):
        d = _style(body)
        for s in sel.split(','):
            s = s.strip().split()[-1:]                                    # of "g .a" the last part decides
            if s and re.fullmatch(r'[\w*-]*(?:[.#][\w-]+)*', s[0]):
                rules.append((s[0], d))
    return sorted(rules, key=lambda r: ('#' in r[0], '.' in r[0]))


def _style(text):
    return {k.strip(): re.sub(r'\s*!important', '', v).strip() for k, _, v in (x.partition(':') for x in (text or '').split(';')) if v}


def _fits(sel, e):
    tag = re.match(r'[\w*-]*', sel)[0]
    return (tag in ('', '*') or tag == _tag(e)) and all(c in (e.get('class') or '').split() for c in re.findall(r'\.([\w-]+)', sel)) and all(i == e.get('id') for i in re.findall(r'#([\w-]+)', sel))


def _colour(v, root, now, depth=0):
    """Any way of writing a colour -> '#RRGGBB' or None."""
    v = (v or '').strip()
    if v in ('', 'none', 'transparent'):
        return None
    if v == 'currentColor':
        return _colour(now, root, '#000000') if depth < 2 else '#000000'
    m = re.match(r'url\(\s*["\']?#([^)"\']+)', v)
    if m:                                                                 # a gradient: the mean of its stops
        by = {e.get('id'): e for e in root.iter() if e.get('id')}
        g, stops = by.get(m[1]), []
        for _ in range(5):
            if g is None:
                break
            stops = [e for e in g if _tag(e) == 'stop']
            if stops:
                break
            g = by.get((g.get(HREF) or g.get('href') or '#').lstrip('#'))
        cs = [_colour(_style(e.get('style')).get('stop-color') or e.get('stop-color') or '#000', root, now, depth + 1) or '#000000' for e in stops]
        return '#' + ''.join('%02X' % round(np.mean([int(c[i:i + 2], 16) for c in cs])) for i in (1, 3, 5)) if cs else '#808080'
    m = re.match(r'rgba?\(([^)]*)\)', v)
    if m:
        q = [float(x.strip('% ')) * (2.55 if '%' in x else 1) for x in re.split(r'[,\s/]+', m[1].strip())[:3]]
        return '#' + ''.join('%02X' % round(min(255, max(0, x))) for x in q)
    if v.startswith('#'):
        h = v[1:]
        return '#' + (''.join(c * 2 for c in h[:3]) if len(h) in (3, 4) else h[:6]).upper()
    from io_curve_svg.svg_colors import SVGColors
    c = SVGColors.get(v.lower())
    return '#' + ''.join('%02X' % x for x in c) if c else '#000000'


def read(s, path):
    """[(Blender curve object, colour)] in drawing order, in the coordinates of Blender's reader."""
    import addon_utils
    addon_utils.enable('io_curve_svg')
    root = ET.parse(path).getroot()
    rules, out, note, holes = _css(root), [], set(), {}
    ids = {e.get('id'): e for e in root.iter() if e.get('id')}
    frame = {k: v for k, v in root.attrib.items() if k in ('viewBox', 'width', 'height', 'preserveAspectRatio')}

    def alone(chain, e, tag=None, extra=None, line=False):
        """Blender's curves for one element: [objects]."""
        r = ET.Element(NS + 'svg', frame)
        at = r
        for tr in chain:
            at = ET.SubElement(at, NS + 'g', {'transform': tr})
        if tag:
            ET.SubElement(at, NS + tag, extra)
        else:
            x = copy.deepcopy(e)
            for y in x.iter():
                for k in ('style', 'class', 'stroke', 'transform' if y is x else 'style'):
                    y.attrib.pop(k, None)
                y.set('fill', 'none' if line else '#000000')              # the reader closes what is filled
            at.append(x)
        f = tempfile.NamedTemporaryFile('wb', suffix='.svg', delete=False)
        try:
            f.write(ET.tostring(r, encoding='utf-8'))
            f.close()
            before = set(bpy.data.objects)
            s._quiet(lambda: bpy.ops.import_curve.svg(filepath=f.name))
            return [o for o in bpy.data.objects if o not in before]
        finally:
            os.remove(f.name)

    def affine(chain):
        """Where the element's own (0,0), (100,0), (0,100) come to lie."""
        o = alone(chain, None, 'path', {'d': 'M0 0 L100 0 L0 100 Z', 'fill': '#000000'})
        sp = o[0].data.splines[0]
        p = [np.array((o[0].matrix_world @ q.co.to_3d())[:2]) for q in (sp.bezier_points or sp.points)][:3]
        for q in o:
            bpy.data.objects.remove(q)
        return p[0], (p[1] - p[0]) / 100, (p[2] - p[0]) / 100

    def said(e):
        """Everything that is set for an element itself: attributes, then style sheet, then style=''."""
        d = {k: v for k, v in e.attrib.items() if k in INHERIT + ('display', 'clip-path', 'mask', 'clip-rule')}
        for sel, x in rules:
            if _fits(sel, e):
                d.update(x)
        d.update(_style(e.get('style')))
        return d

    def cutter(ref, chain):
        """The shapes of a <clipPath> as [(rings, even-odd)], placed like the element that uses it."""
        c = ids.get(ref)
        if c is None or _tag(c) != 'clipPath' or c.get('clipPathUnits') == 'objectBoundingBox':
            return None
        above = chain + ([c.get('transform')] if c.get('transform') else [])
        key, shapes = (ref, tuple(chain)), []
        if key in holes:
            return holes[key]
        for x in c:
            tr = [x.get('transform')] if x.get('transform') else []
            if _tag(x) == 'use' and _target(x, ids) is not None:
                y = _target(x, ids)
                tr += [f"translate({_num(x.get('x'))} {_num(x.get('y'))})"] + ([y.get('transform')] if y.get('transform') else [])
                x = y
            if _tag(x) not in DRAWN or said(x).get('display') == 'none':
                if _tag(x) in DRAWN + ('text', 'g', 'use'):
                    return None
                continue
            for o in alone(above + tr, x):
                shapes.append([p for p, _ in lines(o)])
                bpy.data.objects.remove(o)
        holes[key] = shapes
        return shapes

    def walk(e, chain, look, cuts=(), deep=0, opened=False):
        tag, look = _tag(e), dict(look)
        if tag in ('defs', 'clipPath', 'mask', 'marker', 'pattern', 'metadata', 'style', 'title', 'desc', 'linearGradient', 'radialGradient', 'filter', '') or (tag == 'symbol' and not opened) or deep > 30:
            return
        own = said(e)
        if own.get('display') == 'none':
            return
        look.update({k: v for k, v in own.items() if k in INHERIT and v != 'inherit'})
        if e.get('transform') and e is not root:
            chain = chain + [e.get('transform')]
        if own.get('mask', 'none') != 'none':
            note.add('a mask in the SVG is not followed: compare the picture with the original logo')
        if own.get('clip-path', 'none') != 'none':
            m = re.match(r'url\(\s*["\']?#([^)"\']+)', own['clip-path'])
            c = cutter(m[1], chain) if m else None
            if c is None:
                note.add('a clip-path in the SVG is not followed: compare the picture with the original logo')
            else:
                cuts = (*cuts, c)
        if tag in ('g', 'svg', 'a', 'switch', 'symbol'):
            for c in e:
                walk(c, chain, look, cuts, deep + 1)
            return
        if look.get('visibility') == 'hidden':
            return
        if tag == 'image':
            note.add('a picture inside the SVG is left out: put it on with s.print')
            return
        if tag == 'use':                                                # what it repeats, at its place, with its own colours and those given here
            x = _target(e, ids)
            if x is None:
                note.add(f"the SVG repeats {e.get(HREF) or e.get('href')!r}, which is not in the file")
                return
            chain = chain + [f"translate({_num(e.get('x'))} {_num(e.get('y'))})"]
            if _tag(x) == 'symbol' and x.get('viewBox') and (e.get('width') or e.get('height')):
                q = [float(v) for v in re.split(r'[\s,]+', x.get('viewBox').strip())]
                w, h = _num(e.get('width'), q[2]), _num(e.get('height'), q[3])
                k = min(w / q[2], h / q[3])
                chain = chain + [f'translate({(w - q[2] * k) / 2} {(h - q[3] * k) / 2}) scale({k}) translate({-q[0]} {-q[1]})']
            walk(x, chain, look, cuts, deep + 1, opened=True)
            return
        n = len(out)
        if tag == 'text':
            words(e, chain, look)
        elif tag in DRAWN:
            draw(e, tag, chain, look)
        if cuts:
            out[n:] = [(o, c) for o, c in ((clipped(s, o, cuts), c) for o, c in out[n:]) if o is not None]

    def draw(e, tag, chain, look):
        fill, line = _colour(look.get('fill', '#000000') if tag != 'line' else 'none', root, look.get('color')), _colour(look.get('stroke', 'none'), root, look.get('color'))
        wide = _num(look.get('stroke-width', '1'))
        if fill:
            for o in alone(chain, e):
                if hasattr(o.data, 'fill_rule'):
                    o.data.fill_rule = 'EVEN_ODD' if look.get('fill-rule') == 'evenodd' else 'NONZERO'
                out.append((o, fill))
        if line and wide:
            _, x, y = affine(chain)
            k = math.sqrt(abs(x[0] * y[1] - x[1] * y[0]))
            for o in alone(chain, e, line=True):
                c = outline(s, o, wide * k, look.get('stroke-linecap', 'butt'), look.get('stroke-linejoin', 'miter'))
                if c:
                    out.append((c, line))
                bpy.data.objects.remove(o)

    def words(e, chain, look):
        base = _num(look.get('font-size'), 16)
        place, x, y = affine(chain)
        at = [_num(e.get('x')), _num(e.get('y'))]

        def run(text, q, mine):
            text = re.sub(r'\s+', ' ', text or '')
            if not text.strip():
                return
            size, colour = _num(mine.get('font-size'), base), _colour(mine.get('fill', '#000000'), root, mine.get('color'))
            if not colour:
                return
            fam = (mine.get('font-family') or '').split(',')[0].strip(' "\'')
            heavy = mine.get('font-weight', '400')
            heavy = {'normal': '400', 'bold': '700', 'bolder': '800', 'lighter': '300'}.get(heavy, heavy)
            style = next(n for lim, n in ((350, 'Light'), (450, 'Regular'), (550, 'Medium'), (650, 'SemiBold'), (750, 'Bold'), (850, 'ExtraBold'), (9999, 'Black')) if _num(heavy, 400) < lim)
            font = next((n for n in (f'{fam} {style}', fam) if fam and has(n)), style)
            note.add(f'words in the SVG are set in {named(font)}' + (f' because {fam!r} is not here' if fam and not has(font if font.startswith(fam) else '') else '') + '; for the exact letters of a logo use a file in which they are outlines')
            u, s.u = s.u, 1.
            o = s._text(text.strip(), size, font, {'middle': 'center', 'end': 'right'}.get(mine.get('text-anchor'), 'left'), 100 * _num(mine.get('letter-spacing')) / size)
            s.u = u
            s.deps()
            me = o.to_curve(s.layer.depsgraph).copy()
            wide = max((c[0] for c in o.bound_box), default=0)
            bpy.data.objects.remove(o)
            c = bpy.data.objects.new('words', me)
            s.scene.collection.objects.link(c)
            for sp in me.splines:
                for p in sp.bezier_points:
                    for k in ('handle_left_type', 'handle_right_type'):
                        setattr(p, k, 'FREE')
                f = lambda v: Vector((*(place + x * (at[0] + v[0]) + y * (at[1] - v[1])), 0))
                for p in sp.bezier_points:
                    a, b, d = f(p.handle_left), f(p.co), f(p.handle_right)
                    p.handle_left, p.co, p.handle_right = a, b, d
                for p in sp.points:
                    p.co = (*f(p.co), 1)
            out.append((c, colour))
            at[0] += wide + (size * .28 if text.endswith(' ') else 0)
        run(e.text, e, look)
        for t in e:
            if _tag(t) == 'tspan':
                mine = {**look, **{k: v for k, v in t.attrib.items() if k in INHERIT}, **{k: v for sel, d in rules if _fits(sel, t) for k, v in d.items()}, **_style(t.get('style'))}
                at[0], at[1] = _num(t.get('x'), at[0]) + _num(t.get('dx')), _num(t.get('y'), at[1]) + _num(t.get('dy'))
                run(t.text, t, mine)
            run(t.tail, e, look)
    walk(root, [], {})
    for x in sorted(note):
        print('· ' + x)
    return out


def _target(e, ids):
    return ids.get((e.get(HREF) or e.get('href') or '').lstrip('#'))


def named(font):
    """The name of the font behind 'Regular', 'Bold' and the like."""
    import lettering
    path = lettering.find_font(font)
    return os.path.splitext(os.path.basename(path))[0] if path else "Blender's own font"


def has(name):
    """A font of that name on this computer or among the free ones?"""
    import lettering
    flat = lambda t: re.sub(r'[\s_\-]|regular$', '', t.lower())
    if name in lettering.FREE:
        return True
    if lettering._files is None:
        lettering.find_font('Bold')
    return any(flat(os.path.splitext(os.path.basename(f))[0]) == flat(name) for f in lettering._files or ())


def outline(s, ob, width, cap, join):
    """The area of a line with a width, as a flat curve object: pieces along the line joined into one shape without inner edges."""
    from mathutils.geometry import delaunay_2d_cdt
    r, V, F = width / 2, [], []
    unit = 100 / max(max(ob.dimensions), width, 1e-9)                      # the joining works on numbers of ordinary size

    def face(ps):
        area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ps, ps[1:] + ps[:1]))
        if abs(area) > 1e-12 * r * r:
            k = len(V)
            V.extend(ps)
            F.append(list(range(k, k + len(ps)))[::1 if area > 0 else -1])

    def disc(c, n=24):
        face([(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)])
    for pts, ring in lines(ob):
        P = [p for i, p in enumerate(pts) if i == 0 or np.linalg.norm(p - pts[i - 1]) > r * 1e-3]
        if ring and len(P) > 1 and np.linalg.norm(P[0] - P[-1]) < r * 1e-3:
            P.pop()
        n = len(P)
        if n < 2:
            if n and cap == 'round':
                disc(P[0])
            continue
        m = n if ring else n - 1
        d = [(P[(i + 1) % n] - P[i]) / np.linalg.norm(P[(i + 1) % n] - P[i]) for i in range(m)]
        side = [np.array((-v[1], v[0])) * r for v in d]
        for i in range(m):
            a, b = P[i], P[(i + 1) % n]
            if not ring and cap == 'square':
                a, b = a - d[i] * r * (i == 0), b + d[i] * r * (i == m - 1)
            face([tuple(a + side[i]), tuple(a - side[i]), tuple(b - side[i]), tuple(b + side[i])])
        for i in range(m if ring else m - 1):                             # corners between piece i and the next
            j = (i + 1) % m
            c, turn, cos = P[(i + 1) % n], d[i][0] * d[j][1] - d[i][1] * d[j][0], float(d[i] @ d[j])
            if abs(turn) < 1e-6 and cos > 0:
                continue
            if join == 'round':
                disc(c)
                continue
            q = -1 if turn > 0 else 1
            e, f = c + side[i] * q, c + side[j] * q
            if (join == 'miter' or cos > .9) and (1 + cos) > .125:          # miter limit 4
                w = side[i] * q + side[j] * q
                face([tuple(c), tuple(e), tuple(c + w / (1 + cos)), tuple(f)])
            else:
                face([tuple(c), tuple(e), tuple(f)])
        if not ring and cap == 'round':
            disc(P[0])
            disc(P[-1])
    if not F:
        return None
    v2, _, f2, _, _, of = delaunay_2d_cdt([Vector((x * unit, y * unit)) for x, y in V], [], F, 1, 1e-4)
    return joined(s, v2, [f for f, o in zip(f2, of) if o], unit)


def lines(ob):
    """[(points, closed)] of a curve object, bends in small steps."""
    from mathutils.geometry import interpolate_bezier
    out = []
    for sp in ob.data.splines:
        if sp.type == 'BEZIER':
            b, pts = sp.bezier_points, []
            for i in range(len(b) if sp.use_cyclic_u else len(b) - 1):
                p, q = b[i], b[(i + 1) % len(b)]
                straight = (p.handle_right - p.co).cross(q.co - p.co).length < 1e-9 and (q.handle_left - q.co).cross(q.co - p.co).length < 1e-9
                pts += [p.co.copy()] if straight else [Vector(v) for v in interpolate_bezier(p.co, p.handle_right, q.handle_left, q.co, 17)[:-1]]
            if not sp.use_cyclic_u:
                pts.append(b[-1].co.copy())
        else:
            pts = [p.co.to_3d() for p in sp.points]
        out.append(([np.array((ob.matrix_world @ p)[:2]) for p in pts], sp.use_cyclic_u))
    return out


def _edges(rings):
    return [(tuple(a), tuple(b)) for r in rings for a, b in zip(r, r[1:] + r[:1])]


def clipped(s, ob, cuts):
    """What of a filled curve lies inside all clip shapes: the curve itself when nothing is cut off, a new one, or None."""
    from lettering import inside
    from mathutils.geometry import delaunay_2d_cdt
    rings = [p for p, _ in lines(ob) if len(p) > 2]
    if not rings:
        return ob
    pts = np.array([q for r in rings for q in r])
    grow = 1e-6 * np.ptp(pts, 0).max()
    mid = pts.mean(0)
    whole = lambda c: len(c) == 1 and len(c[0]) == 1 and _convex(c[0][0]) and inside(pts + (mid - pts) * 1e-5, _edges(c[0])).all()
    cuts = [c for c in cuts if not whole(c)]
    if not cuts:
        return ob
    unit = 100 / max(np.ptp(pts, 0).max(), grow, 1e-12)
    V, E = [], []
    for r in rings + [r for c in cuts for shape in c for r in shape]:
        k, n = len(V), len(r)
        V += [Vector((p[0] * unit, p[1] * unit)) for p in r]
        E += [(k + i, k + (i + 1) % n) for i in range(n)]
    v2, _, f2, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-4)
    if not f2:
        bpy.data.objects.remove(ob)
        return None
    at = np.array([[sum(v2[i][k] for i in f) / len(f) / unit for k in (0, 1)] for f in f2])
    keep = inside(at, _edges(rings))
    for c in cuts:
        keep &= np.any([inside(at, _edges(shape)) for shape in c] or [np.zeros(len(at), bool)], 0)
    bpy.data.objects.remove(ob)
    return joined(s, v2, [f for f, k in zip(f2, keep) if k], unit)


def _convex(r):
    turn = [(b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) for a, b, c in zip(r, r[1:] + r[:1], r[2:] + r[:2])]
    big = max(map(abs, turn), default=0) * 1e-6
    return all(x > -big for x in turn) or all(x < big for x in turn)


def joined(s, v2, keep, unit):
    """Triangles side by side -> one flat curve object of their outer lines."""
    edges = {}
    for f in keep:
        for a, b in zip(f, (*f[1:], f[0])):
            if (b, a) in edges:
                del edges[(b, a)]
            else:
                edges[(a, b)] = True
    nxt = {}
    for a, b in edges:
        nxt.setdefault(a, []).append(b)
    cu = bpy.data.curves.new('line', 'CURVE')
    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
    while nxt:
        a = next(iter(nxt))
        loop, x = [a], a
        while True:
            y = nxt[x].pop()
            if not nxt[x]:
                del nxt[x]
            if y == a or y not in nxt:
                break
            loop.append(y)
            x = y
        if len(loop) > 2:
            sp = cu.splines.new('POLY')
            sp.points.add(len(loop) - 1)
            sp.points.foreach_set('co', [c for i in loop for c in (v2[i][0] / unit, v2[i][1] / unit, 0, 1)])
            sp.use_cyclic_u = True
    if not cu.splines:
        return None
    o = bpy.data.objects.new('line', cu)
    s.scene.collection.objects.link(o)
    return o
