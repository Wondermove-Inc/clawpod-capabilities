"""Fonts, 3D lettering, prints and labels."""
import glob
import hashlib
import math
import os
import re
import struct
import sys
import tempfile
import urllib.request
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import Nodes, hexa, lin, shader, source

HOME = os.path.expanduser('~')
DIRS = {'darwin': ['/System/Library/Fonts', '/Library/Fonts', HOME + '/Library/Fonts'], 'win32': [r'C:\Windows\Fonts', HOME + r'\AppData\Local\Microsoft\Windows\Fonts']}.get(
    sys.platform, ['/usr/share/fonts', '/usr/local/share/fonts', HOME + '/.fonts', HOME + '/.local/share/fonts'])
GF = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'
PT = 'https://raw.githubusercontent.com/orioncactus/pretendard/main/packages/pretendard/dist/public/static/Pretendard-'
# Free fonts (SIL Open Font License) by the voice they have. Fetched once when the computer lacks them.
FREE = {**{f'Pretendard {w}': f'{PT}{w}.otf' for w in ('Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold', 'Black')},
        'Black Han Sans': GF + 'blackhansans/BlackHanSans-Regular.ttf', 'Do Hyeon': GF + 'dohyeon/DoHyeon-Regular.ttf', 'Jua': GF + 'jua/Jua-Regular.ttf',
        'Gugi': GF + 'gugi/Gugi-Regular.ttf', 'Gowun Batang': GF + 'gowunbatang/GowunBatang-Regular.ttf',
        'Gowun Batang Bold': GF + 'gowunbatang/GowunBatang-Bold.ttf', 'Gowun Dodum': GF + 'gowundodum/GowunDodum-Regular.ttf', 'Nanum Myeongjo': GF + 'nanummyeongjo/NanumMyeongjo-Regular.ttf',
        'Nanum Myeongjo ExtraBold': GF + 'nanummyeongjo/NanumMyeongjo-ExtraBold.ttf', 'East Sea Dokdo': GF + 'eastseadokdo/EastSeaDokdo-Regular.ttf', 'Nanum Pen': GF + 'nanumpenscript/NanumPenScript-Regular.ttf',
        'Playfair Display': GF + 'playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf', 'Bebas Neue': GF + 'bebasneue/BebasNeue-Regular.ttf', 'DM Serif Display': GF + 'dmserifdisplay/DMSerifDisplay-Regular.ttf'}
SYSTEM = ['Pretendard {w}', 'AppleSDGothicNeo {w}', 'malgunbd' , 'malgun', 'NotoSansCJK {w}', 'NotoSansKR {w}', 'NanumGothic {w}']


def unpack_ttc(path, want):
    """A .ttc holds many weights; Blender reads only the first. Write the wanted one into its own file."""
    d = open(path, 'rb').read()
    n = struct.unpack('>I', d[8:12])[0]
    best = None
    for i in range(n):
        o = struct.unpack('>I', d[12 + 4 * i:16 + 4 * i])[0]
        k = struct.unpack('>H', d[o + 4:o + 6])[0]
        tabs = [struct.unpack('>4sIII', d[o + 12 + 16 * j:o + 28 + 16 * j]) for j in range(k)]
        nm = next(t for t in tabs if t[0] == b'name')
        cnt, so = struct.unpack('>HH', d[nm[2] + 2:nm[2] + 6])
        names = set()
        for j in range(cnt):
            pid, _, _, nid, ln, off = struct.unpack('>6H', d[nm[2] + 6 + 12 * j:nm[2] + 18 + 12 * j])
            if nid in (4, 6):
                s = d[nm[2] + so + off:nm[2] + so + off + ln]
                names.add((s.decode('utf-16-be', 'ignore') if pid in (0, 3) else s.decode('latin-1')).lower().replace(' ', '').replace('-', ''))
        score = max((want(x) for x in names), default=0)
        if best is None or score > best[0]:
            best = (score, d[o:o + 12], tabs)
    _, head, tabs = best
    out, pos, body = bytearray(head), 12 + 16 * len(tabs), bytearray()
    for tag, chk, off, ln in tabs:
        out += struct.pack('>4sIII', tag, chk, pos + len(body), ln)
        body += d[off:off + ln] + b'\0' * (-ln % 4)
    return bytes(out + body)


def lacking(path, words):
    """The letters that the font file does not have."""
    d = open(path, 'rb').read()
    try:
        tabs = {d[12 + 16 * i:16 + 16 * i]: struct.unpack('>I', d[20 + 16 * i:24 + 16 * i])[0] for i in range(struct.unpack('>H', d[4:6])[0])}
        c, have = tabs[b'cmap'], []
        for i in range(struct.unpack('>H', d[c + 2:c + 4])[0]):
            o = c + struct.unpack('>I', d[c + 8 + 8 * i:c + 12 + 8 * i])[0]
            kind = struct.unpack('>H', d[o:o + 2])[0]
            if kind == 4:
                n = struct.unpack('>H', d[o + 6:o + 8])[0] // 2
                ends, starts = np.frombuffer(d, '>u2', n, o + 14), np.frombuffer(d, '>u2', n, o + 16 + 2 * n)
                have += list(zip(starts, ends))
            elif kind == 12:
                have += [struct.unpack('>II', d[o + 16 + 12 * j:o + 24 + 12 * j]) for j in range(struct.unpack('>I', d[o + 12:o + 16])[0])]
        return [] if not have else [w for w in dict.fromkeys(words) if not w.isspace() and not any(a <= ord(w) <= b for a, b in have)]
    except (struct.error, KeyError, IndexError):
        return []


_files = None
_said, _away = set(), set()
OWN = None                                                        # the studio's list of files; fonts/ lies beside the kit's work folder


def _say(line):
    """Once, not for every word."""
    if line not in _said:
        _said.add(line)
        print('· ' + line)


def _font_folder():
    d = os.path.join(OWN.home if OWN else tempfile.gettempdir(), 'fonts')
    os.makedirs(d, exist_ok=True)
    return d


def _keep_font(got, data):
    if OWN:
        got = OWN.free(got)
    with open(got, 'wb') as f:
        f.write(data)
    if OWN:
        OWN.wrote(got)
    return got


def find_font(name='Bold'):
    """'Bold', 'Black Han Sans', 'AppleSDGothicNeo Heavy' or a path -> path of a font file with Hangul where possible."""
    global _files
    if os.path.exists(name):
        return name
    cache = _font_folder()
    if _files is None:
        _files = [f for d in DIRS for f in glob.glob(d + '/**/*', recursive=True) if f.lower().endswith(('.ttf', '.otf', '.ttc'))]
    flat = lambda t: re.sub(r'[\s_\-]|regular$', '', t.lower())
    weights = ('Thin', 'Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold', 'Heavy', 'Black')
    wish = [w.format(w=name) for w in SYSTEM] if name in weights else [name]
    for w in wish:
        got = os.path.join(cache, flat(w) + '.otf')
        if os.path.exists(got):
            return got
        for f in _files:
            b = flat(os.path.splitext(os.path.basename(f))[0])
            if b == flat(w) and not f.endswith('.ttc'):
                return f
        fam, _, wt = w.rpartition(' ')
        for f in _files:
            if f.endswith('.ttc') and fam and flat(os.path.basename(f)[:-4]).startswith(flat(fam)):
                goal = flat(wt)
                data = unpack_ttc(f, lambda x: 3 * x.endswith(goal) + ('kr' in x))
                return _keep_font(got, data)
        url = FREE.get(w) if w in FREE else None
        if url and w not in _away:
            try:
                data = urllib.request.urlopen(url, timeout=20).read()
                return _keep_font(got, data)
            except OSError as e:
                _away.add(w)
                _say(f'font {w} could not be fetched ({e})')
    if name in weights:
        _say(f'no font of the weight {name} with Hangul was found: Blender draws its own letters')
        return None
    _say(f'FONT REPLACED: {name!r} is not on this computer and not among the free ones (references/titles.md); Bold is used. A path to the font file works too')
    return find_font('Bold')



def inside(points, edges):
    """Which points lie inside a shape given by its rim edges (holes included)."""
    p, c = np.asarray(points, float), np.zeros(len(points), bool)
    for (x0, y0), (x1, y1) in edges:
        hit = (y0 > p[:, 1]) != (y1 > p[:, 1])
        if hit.any():
            c[hit] ^= p[hit, 0] < (x1 - x0) * (p[hit, 1] - y0) / (y1 - y0) + x0
    return c


class Art:
    """A flat design in millimetres (or the studio's unit), origin at the left top, y downwards: label, box side, screen, poster."""

    def __init__(self, studio, name, w, h, bg=None, px=2400):
        self.s, self.name, self.w, self.h, self.bg, self.px, self.items, self.path, self.u = studio, name, w, h, bg, px, [], None, studio.u

    def rect(self, x, y, w, h, color, r=0):
        self.items.append(('poly', [rrect_(x + w / 2, y + h / 2, w, h, r)], color))
        return self

    def circle(self, x, y, d, color, hole=0):
        c = [[(x + q / 2 * math.cos(a), y + q / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 128, endpoint=False)] for q in (d, hole) if q]
        self.items.append(('poly', c, color))
        return self

    def poly(self, points, color):
        self.items.append(('poly', [points], color))
        return self

    def line(self, x0, y0, x1, y1, color, width=.3):
        d = Vector((y0 - y1, x1 - x0)).normalized() * width / 2
        return self.poly([(x0 + d.x, y0 + d.y), (x1 + d.x, y1 + d.y), (x1 - d.x, y1 - d.y), (x0 - d.x, y0 - d.y)], color)

    def text(self, words, x, y, size, color='#111111', font='Bold', align='left', track=0, leading=1.35, turn=0):
        """y is the baseline of the first line. size: Korean letters come out about 0.7 of it high. align left, center, right."""
        self.items.append(('text', words, x, y, size, color, font, align, track, leading, turn))
        return self

    def image(self, path, x, y, w, h=None):
        self.items.append(('image', path, x, y, w, h))
        return self

    def svg(self, path, x, y, w, color=None):
        self.items.append(('svg', path, x, y, w, color))
        return self

    def file(self):
        """Draw it once, return the PNG."""
        if self.path:
            return self.path
        s = self.s
        sc = bpy.data.scenes.new('art')
        old = s.scene, s.layer
        s.scene, s.layer, u, s.u = sc, sc.view_layers[0], s.u, .01
        flat = {}

        def ink(c, im=None):
            if (c, im) not in flat:
                m = bpy.data.materials.new('ink')
                if not m.node_tree:
                    m.use_nodes = True
                m.node_tree.nodes.clear()
                n = Nodes(m.node_tree)
                if im:
                    t = n('TexImage', image=bpy.data.images.load(os.path.abspath(im), check_existing=True))
                    sh = n('MixShader', in0=t.outputs['Alpha'], in1=n('BsdfTransparent').outputs[0], in2=n('Emission', Color=t.outputs[0]).outputs[0]).outputs[0]
                else:
                    sh = n('Emission', Color=lin(c)).outputs[0]
                m.node_tree.links.new(sh, n('OutputMaterial').inputs[0])
                flat[(c, im)] = m
            return flat[(c, im)]
        try:
            for i, it in enumerate(([('poly', [[(0, 0), (self.w, 0), (self.w, self.h), (0, self.h)]], self.bg)] if self.bg else []) + self.items):
                z = i * .001
                if it[0] == 'poly':
                    cu = bpy.data.curves.new('p', 'CURVE')
                    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
                    for lp in it[1]:
                        sp = cu.splines.new('POLY')
                        sp.points.add(len(lp) - 1)
                        for p, (x, y) in zip(sp.points, lp):
                            p.co = (x * .01, -y * .01, 0, 1)
                        sp.use_cyclic_u = True
                    ob = bpy.data.objects.new('p', cu)
                    sc.collection.objects.link(ob)
                    ob.data.materials.append(ink(it[2]))
                    ob.location.z = z
                elif it[0] == 'text':
                    _, words, x, y, size, color, font, align, track, leading, turn = it
                    ob = s._text(words, size, font, align, track, leading)
                    ob.data.materials.append(ink(color))
                    ob.location, ob.rotation_euler.z = (x * .01, -y * .01, z), math.radians(-turn)
                elif it[0] == 'image':
                    _, path, x, y, w, h = it
                    im = bpy.data.images.load(os.path.abspath(path), check_existing=True)
                    h = h or w * im.size[1] / im.size[0]
                    ob = s.mesh('i', [(x, -y - h, 0), (x + w, -y - h, 0), (x + w, -y, 0), (x, -y, 0)], [(0, 1, 2, 3)], ink('', path), smooth=0, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
                    ob.location.z = z
                else:
                    _, path, x, y, w, color = it
                    g = s.svg('v', path, w, .0001, edge=0)
                    lo, hi = s.bounds(g)
                    g.location = ((x + w / 2) * .01, (-y - hi[1]) * .01, z)
                    for o in s.parts(g):
                        for j in range(max(1, len(o.data.materials))):
                            c = color or hexa(o.data.materials[j].diffuse_color)
                            o.data.materials[j] = ink(c)
            cd = bpy.data.cameras.new('c')
            cam = bpy.data.objects.new('c', cd)
            sc.collection.objects.link(cam)
            cd.type, cd.ortho_scale = 'ORTHO', max(self.w, self.h) * .01
            cam.location = (self.w * .005, -self.h * .005, 5)
            sc.camera = cam
            r = sc.render
            k = self.px / max(self.w, self.h)
            r.resolution_x, r.resolution_y, r.resolution_percentage = round(self.w * k), round(self.h * k), 100
            r.engine, r.film_transparent = 'CYCLES', True
            sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 32, False, old[0].cycles.device
            sc.cycles.use_adaptive_sampling, sc.cycles.pixel_filter_type = False, 'BLACKMAN_HARRIS'
            sc.view_settings.view_transform, sc.view_settings.look = 'Standard', 'None'
            if hasattr(r.image_settings, 'media_type'):
                r.image_settings.media_type = 'IMAGE'
            r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGBA'
            r.filepath = self.path = s.work('art', re.sub(r'\W+', '_', self.name) + '.png')
            s._quiet(lambda: bpy.ops.render.render(write_still=True, scene=sc.name))
        finally:
            s.scene, s.layer = old
            s.u = u
            for o in list(sc.collection.all_objects):
                bpy.data.objects.remove(o)
            bpy.data.scenes.remove(sc)
        return self.path


def rrect_(x, y, w, h, r):
    from shapes import rrect
    return rrect(w, h, r, (x, y))


class Lettering:
    def _text(self, words, size, font='Bold', align='left', track=0, leading=1.35):
        cu = bpy.data.curves.new('text', 'FONT')
        cu.body, cu.size = words, size * self.u
        f = find_font(font)
        gone = lacking(f, words) if f else []
        if gone and font != 'Bold':
            other = find_font('Bold')
            if other and len(lacking(other, words)) < len(gone):
                _say(f'FONT REPLACED: {font} has no {"".join(gone)[:12]!r}; {words[:12]!r} is set in Bold')
                f, gone = other, lacking(other, words)
        if gone:
            _say(f'NO SUCH LETTERS in the font: {"".join(gone)[:20]!r} come out as empty boxes or from another font. Give a font file that has them, or other words')
        if f:
            cu.font = bpy.data.fonts.load(f, check_existing=True)
        cu.align_x, cu.space_character, cu.space_line = align.upper(), 1 + track / 100, leading
        cu.resolution_u = 16
        ob = bpy.data.objects.new(words[:20], cu)
        self.scene.collection.objects.link(ob)
        return ob

    def text(self, words, size, depth=None, font='Bold', at=(0, 0, 0), mat='plastic matt', align='center', edge=None, track=0, leading=1.35,
             upright=True, letters=False, kern=None, puffy=0):
        """Solid lettering standing on its baseline, facing the camera (upright=False: lying on the floor). size: Korean letters come out about 0.7 of it high.
        track opens or closes all gaps (percent), kern={'AV': -6} single pairs. letters=True returns [each letter] with its own pivot in its middle, for animation.
        puffy: blown up like a foil balloon or a cushion instead of flat with an edge; the thickness as a share of the letter height, .3 is plump."""
        if puffy:
            return self._puffy(words, size, puffy * size, font, at, mat, align, track, leading, upright, letters)
        depth = size * .18 if depth is None else depth
        edge = min(size * .012, depth * .3) if edge is None else edge
        ob = self._text(words, size, font, align, track, leading)
        cu = ob.data
        if kern:
            for i in range(len(words) - 1):
                if words[i:i + 2] in kern:
                    cu.body_format[i].kerning = kern[words[i:i + 2]] * 10
        cu.extrude, cu.bevel_depth, cu.offset, cu.bevel_resolution = (depth / 2 - edge) * self.u, edge * self.u, -edge * .5 * self.u, 5
        if letters:
            for i in range(len(words)):
                cu.materials.append(None)
            for i, c in enumerate(words):
                cu.body_format[i].material_index = i
        ob = self._bake(ob)
        self._weld(ob)
        me = ob.data
        me.transform(Matrix.Translation((0, 0, depth / 2 * self.u)))
        if upright:
            me.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        if not letters:
            me.materials.clear()
            self._finish(ob)
            ob.location = Vector(at) * self.u
            return self.paint(ob, mat)
        co = np.array([v.co for v in me.vertices])
        idx = np.array([p.material_index for p in me.polygons])
        out = []
        for i, c in enumerate(words):
            ps = [me.polygons[j] for j in np.nonzero(idx == i)[0]]
            if not ps:
                continue
            used = sorted({v for p in ps for v in p.vertices})
            new = {v: k for k, v in enumerate(used)}
            q = co[used]
            mid = (q.min(0) + q.max(0)) / 2
            o = self.mesh(c, (q - mid) / self.u, [[new[v] for v in p.vertices] for p in ps], mat)
            o.location = Vector(at) * self.u + Vector(mid)
            out.append(o)
        bpy.data.objects.remove(ob)
        return out

    def title(self, words, place=(.5, .1), size=6, color='#FFFFFF', font='Bold', align='center', track=0, leading=1.35, time=None, enter='rise', leave='fade', speed=.7):
        """Words or an art() laid flat over the finished picture: sharp, exact colour. place = share of the picture from the left bottom (baseline), size in percent of its height (letters 0.7 of that).
        time=(from, to); enter: rise, fade, wipe, cut; leave: fade, cut. Several lines that follow each other: several calls, .12 s apart."""
        a = words if isinstance(words, Art) else Art(self, f'title {len(self.titles) + 1}', 100 * self.w / self.h, 100, px=max(self.w, self.h)).text(
            words, place[0] * 100 * self.w / self.h, 100 - place[1] * 100, size, color, font, align, track, leading)
        self.titles.append((a, time or (0, 1e9), enter if time else 'cut', leave if time else 'cut', speed, size * leading / 100))
        return a

    def _puffy(self, words, size, thick, font, at, mat, align, track, leading, upright, letters):
        ob = self._text(words, size, font, align, track, leading)
        cu = ob.data
        cu.resolution_u = 8
        for i, c in enumerate(words):
            cu.materials.append(None)
            cu.body_format[i].material_index = i
        ob = self._bake(ob)
        self._weld(ob)
        me, out = ob.data, []
        co = np.array([v.co[:2] for v in me.vertices]) / self.u
        idx = np.array([p.material_index for p in me.polygons])
        for i, c in enumerate(words):
            fs = [list(me.polygons[j].vertices) for j in np.nonzero(idx == i)[0]]
            if fs:
                o = self.puff(c, co, fs, thick, size / 120, mat)
                lo, hi = (np.array(q) for q in self.bounds(o))
                m = (lo + hi) / 2
                o.data.transform(Matrix.Translation(-Vector(m) * self.u))
                if upright:
                    o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
                    m = np.array([m[0], -m[2], m[1]])
                else:
                    m[2] = thick / 2
                o.location = (Vector(at) + Vector(m)) * self.u
                out.append(o)
        bpy.data.objects.remove(ob)
        return out if letters else self.group(words[:20], *out, at=at)

    def puff(self, name, points, faces, thick, step, mat):
        """A flat shape (points [(x, y)], faces) blown up to a cushion of the given thickness."""
        from mathutils.geometry import delaunay_2d_cdt
        from mathutils.kdtree import KDTree
        n = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                n[(min(a, b), max(a, b))] = n.get((min(a, b), max(a, b)), 0) + 1
        rim = [e for e, k in n.items() if k == 1]
        P, E = [], []
        for a, b in rim:                                                 # the outline in even steps
            p, q = np.array(points[a]), np.array(points[b])
            m = max(1, int(np.linalg.norm(q - p) / step))
            k = len(P)
            P += [tuple(p + (q - p) * j / m) for j in range(m + 1)]
            E += [(k + j, k + j + 1) for j in range(m)]
        edge = np.array(P)
        lo, hi = edge.min(0), edge.max(0)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * .866))
        gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * step / 2
        g = np.column_stack([gx.ravel(), gy.ravel()])
        tree = KDTree(len(P))
        for i, p in enumerate(P):
            tree.insert((*p, 0), i)
        tree.balance()
        g = g[inside(g, [(points[a], points[b]) for a, b in rim])]
        g = [p for p in g if tree.find((*p, 0))[2] > step * .55]
        V, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in P] + [Vector(p) for p in g], E, [], 0, step * 1e-4)
        V = np.array([tuple(v) for v in V])
        mid = np.array([V[list(f)].mean(0) for f in F])
        F = [f for f, k in zip(F, inside(mid, [(points[a], points[b]) for a, b in rim])) if k]
        d = np.array([tree.find((*p, 0))[2] for p in V])
        on = d < step * 1e-2
        e = np.array(sorted({(min(p, q), max(p, q)) for f in F for p, q in zip(f, (*f[1:], f[0]))}))
        i, j = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
        deg, z = np.maximum(np.bincount(i, minlength=len(V)), 1), np.zeros(len(V))
        for _ in range(int(6 * (d.max() / step) ** 2) + 60):             # a skin held at its rim with even pressure behind it
            z = np.where(on, 0, (np.bincount(i, z[j], len(V)) + 1) / deg)
        z = np.sqrt(z)
        z = z / max(z.max(), 1e-6) * thick / 2
        back = {i: i if on[i] else len(V) + i for i in range(len(V))}
        ob = self.mesh(name, [(x, y, h) for (x, y), h in zip(V, z)] + [(x, y, -h) for (x, y), h in zip(V, z)], [tuple(f) for f in F] + [tuple(back[i] for i in reversed(f)) for f in F], None, smooth=0)
        self._weld(ob)
        m = ob.modifiers.new('even', 'REMESH')
        m.mode, m.voxel_size, m.use_smooth_shade = 'VOXEL', step * .8 * self.u, True
        m = ob.modifiers.new('smooth', 'SMOOTH')
        m.factor, m.iterations = .5, 40
        self._bake(ob)
        ob.data.shade_smooth()
        return self.paint(ob, mat)

    def count_up(self, to, place=(.5, .5), size=16, time=(0, 2), start=0, form='{:,.0f}', color='#FFFFFF', font='ExtraBold', align='center', until=1e9, ease='land'):
        """A flat figure over the picture that runs up to its value: s.count_up(12480, (.5, .4), form='{:,.0f}명', time=(.5, 2.5)). Every digit keeps its place while it runs."""
        from motion import ease as E
        n0, n1, H, W = round(time[0] * self.fps), round(time[1] * self.fps), 100, 100 * self.w / self.h
        runs = []
        for f in range(n0, n1 + 1):
            v = form.format(start + (to - start) * E(ease)((f - n0) / max(1, n1 - n0)))
            if runs and runs[-1][0] == v:
                continue
            runs.append((v, f))
        for (v, f), end in zip(runs, [r[1] / self.fps for r in runs[1:]] + [until]):
            a = Art(self, f'count {v}', W, H, px=max(self.w, self.h))
            cells = [size * (.47 if c.isdigit() else .21 if c in ',.' else .24 if c == ' ' else .66 if ord(c) > 0x2E80 else .52) for c in v]
            x = place[0] * W - sum(cells) * {'left': 0, 'center': .5, 'right': 1}[align]
            for c, w in zip(v, cells):
                a.text(c, x + w / 2, H - place[1] * H, size, color, font, 'center')
                x += w
            self.titles.append((a, (f / self.fps, end), 'cut', 'cut', .5, 0))
        return self

    def art(self, name, w, h, bg=None, px=2400):
        """Design a label, a box side, a screen: a = s.art('라벨', 60, 90, '#F4EFE6'); a.text(...); a.rect(...); then s.print(bottle, a)."""
        return Art(self, name, w, h, bg, px)

    def print(self, ob, art, at=None, w=None, side='front', wrap=None, finish='matt', turn=0, through=False):
        """Print a picture (path or art) on a thing, in its true proportion and unit.
        at = (x, z) on front/back, (y, z) on left/right, (x, y) on top; for round things (angle in degrees from the front, z). Middle of the print.
        wrap: 'flat' or 'round' (around the thing's own upright axis); found from the shape when left out.
        finish: matt, gloss, foil gold, foil silver, emboss, deboss, sticker, metal (ink on a can), screen (it shines)."""
        path = art.file() if isinstance(art, Art) else art
        img = bpy.data.images.load(os.path.abspath(path), check_existing=True)
        if isinstance(art, Art):
            w = w or art.w * art.u / self.u
        for o in self.parts(ob):
            self._print_one(o, img, at, w, side, wrap, finish, turn, through)
        return ob

    def _print_one(self, ob, img, at, w, side, wrap, finish, turn, through):
        old = ob.active_material or self.mat('plastic matt')
        m = old.copy()
        for i in range(max(1, len(ob.data.materials))):
            if len(ob.data.materials) <= i:
                ob.data.materials.append(m)
            elif ob.data.materials[i] == old or ob.data.materials[i] is None:
                ob.data.materials[i] = m
        n = Nodes(m.node_tree)
        co = np.array([v.co for v in ob.data.vertices]) / self.u
        lo, hi = co.min(0), co.max(0)
        mid = (lo + hi) / 2
        if wrap is None:
            r = np.hypot(co[:, 0], co[:, 1])
            band = np.abs(co[:, 2] - (mid[2] if at is None else at[1])) < (hi[2] - lo[2]) * .2
            q = r[band] if band.sum() > 24 else r
            out = q[q > q.max() * .97]
            wrap = 'round' if side == 'front' and q.max() > 0 and len(out) > 60 and abs(hi[0] - hi[1]) < .02 * hi[0] and abs(lo[0] + hi[0]) < .02 * hi[0] else 'flat'
        h = w * img.size[1] / img.size[0] if w else None
        s = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object'])
        X, Y, Z = (n.math('DIVIDE', v, self.u) for v in s.outputs)
        nor = n('SeparateXYZ', Vector=n('TexCoord').outputs['Normal'])
        if wrap == 'round':
            at = at or (0, mid[2])
            z0 = at[1]
            from mathutils.bvhtree import BVHTree                       # the true radius where the print sits
            t_, far = math.radians(at[0]), float(np.abs(co).max()) * 3 * self.u
            hit = BVHTree.FromObject(ob, self.deps()).ray_cast(Vector((math.sin(t_) * far, -math.cos(t_) * far, z0 * self.u)), Vector((-math.sin(t_), math.cos(t_), 0)))[0]
            R = math.hypot(hit.x, hit.y) / self.u if hit else float(hi[0])
            ang = n.math('ARCTAN2', X, n.math('MULTIPLY', Y, -1))
            ang = n.math('WRAP', n.math('SUBTRACT', ang, math.radians(at[0])), math.pi, -math.pi)
            u, v = n.math('MULTIPLY', ang, R), n.math('SUBTRACT', Z, z0)
            inn = self._inner.get(ob.data.name)                          # hollow: only the outer skin is printed
            low = (R + float(np.interp(z0, [q[1] for q in inn], [q[0] for q in inn]))) / 2 if inn else R * .55
            face = 1. if through else n.math('GREATER_THAN', n.math('SQRT', n.math('ADD', n.math('MULTIPLY', X, X), n.math('MULTIPLY', Y, Y))), low)
            if w is None:
                w, h = 2 * math.pi * R, 2 * math.pi * R * img.size[1] / img.size[0]
        else:
            ax = {'front': (X, 1, Z, 1, -1), 'back': (X, -1, Z, 1, 1), 'right': (Y, 1, Z, 0, 1), 'left': (Y, -1, Z, 0, -1), 'top': (X, 1, Y, 2, 1), 'bottom': (X, 1, Y, 2, -1)}[side]
            i = {'front': (0, 2), 'back': (0, 2), 'left': (1, 2), 'right': (1, 2), 'top': (0, 1), 'bottom': (0, 1)}[side]
            at = at or (mid[i[0]], mid[i[1]])
            w = w or hi[i[0]] - lo[i[0]]
            h = w * img.size[1] / img.size[0]
            u, v = n.math('MULTIPLY', n.math('SUBTRACT', ax[0], at[0]), ax[1]), n.math('SUBTRACT', ax[2], at[1])
            face = n.math('GREATER_THAN', n.math('MULTIPLY', nor.outputs[ax[3]], ax[4]), .2)
        if turn:
            c, t = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            u, v = n.math('ADD', n.math('MULTIPLY', u, c), n.math('MULTIPLY', v, t)), n.math('SUBTRACT', n.math('MULTIPLY', v, c), n.math('MULTIPLY', u, t))
        uv = n('CombineXYZ', in0=n.math('ADD', n.math('DIVIDE', u, w), .5), in1=n.math('ADD', n.math('DIVIDE', v, h), .5))
        tx = n('TexImage', image=img, extension='CLIP', interpolation='Cubic', Vector=uv)
        mask = n.math('MULTIPLY', tx.outputs['Alpha'], face)
        p = shader(m)

        def over(key, val):
            sock = p.inputs[key]
            a = source(sock)
            n.put(p, key, n.mixf(mask, a, val) if sock.type == 'VALUE' else n.mix(mask, a, val))
        if finish == 'emboss' or finish == 'deboss':
            self._relief(n, p, mask, (.8 if finish == 'emboss' else -.8) * self.mm)
            return
        if finish.startswith('foil'):
            c = {'gold': '#D9A441', 'silver': '#C9CACC', 'copper': '#C97B52', 'black': '#141416'}.get(finish[5:] or 'gold', finish[5:] or '#D9A441')
            over('Base Color', lin(c))
            # A bright lamp in a mirror wipes the letters out on a light ground: dark foil is a gloss lacquer, light foil a satin metal.
            dark = sum(lin(c)[:3]) < .25
            over('Metallic', 0. if dark else .72)
            over('Roughness', .32 if dark else .27)
            over('Transmission Weight', 0.)
            over('Subsurface Weight', 0.)
            over('Coat Weight', 0.)
            self._relief(n, p, mask, .05 * self.mm)
            return
        if finish == 'screen':
            over('Base Color', (0, 0, 0, 1))
            over('Roughness', .08)
            from output import GLOSS
            # The look 'true' takes a little off the darkest channel (it expects the gloss of a real surface): add it before.
            ch = n('SeparateColor', in0=tx.outputs[0])
            low = n.math('MINIMUM', n.math('MINIMUM', ch.outputs[0], ch.outputs[1]), ch.outputs[2])
            low = n.math('MINIMUM', low, GLOSS)
            toe = n.math('SUBTRACT', n.math('SQRT', n.math('DIVIDE', low, .25 / GLOSS)), low)
            over('Emission Color', n('CombineColor', **{f'in{i}': n.math('ADD', ch.outputs[i], toe) for i in range(3)}).outputs[0])
            n.put(p, 'Emission Strength', n.math('MULTIPLY', mask, 1.))
            return
        over('Base Color', tx.outputs[0])
        if finish == 'metal':                                           # coloured ink on a can: the metal shines through
            over('Metallic', .18)
            over('Roughness', .26)
            return
        over('Metallic', 0.)
        over('Transmission Weight', 0.)
        over('Roughness', {'gloss': .1, 'matt': .5, 'sticker': .42}.get(finish, .5))
        if finish == 'sticker':
            self._relief(n, p, mask, .12 * self.mm)

    @staticmethod
    def _relief(n, p, mask, depth):
        kw = {'Normal': source(p.inputs['Normal'])} if p.inputs['Normal'].is_linked else {}
        n.put(p, 'Normal', n('Bump', Height=mask, Distance=depth, Strength=1., **kw).outputs[0])
