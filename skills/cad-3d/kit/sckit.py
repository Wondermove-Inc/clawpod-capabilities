"""sckit: write a part or an assembly in millimetres and workshop words; SolidCraft builds it.

    from sckit import Design
    d = Design('배터리 거치대', org='한빛정공', out='out')
    L, T = d.param('길이', 120), d.param('두께', 8)
    b = d.part('거치대', 'AL6061')
    b.box(L, 60, T, r=6)
    b.hole([(L/2 - 10, 20), (-(L/2 - 10), 20)], 'M6')
    d.drawing(b); d.photo(); d.save()

Every raw command stays reachable: d.cmd('solid.box', length=10, width=10, height=5), d.help('slot').
It talks to `solidcraft-cli mcp --headless` over a pipe: one warm session (milliseconds a command), ids come back at once,
and a misspelled parameter is refused, which `solidcraft-cli run script.json` does not do.
"""
import atexit, json, math, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


class SolidCraftError(RuntimeError):
    pass


# ---------- numbers that remember their formula ----------
class P:
    """A named parameter or a formula of them: `L/2 - 6` is a number in Python and a live formula in the .sc file."""
    def __init__(self, value, expr):
        self.value, self.expr = float(value), expr

    @staticmethod
    def _e(x):
        return x.expr if isinstance(x, P) else f'{x:g}' if isinstance(x, float) and float(f'{x:g}') == x else repr(x)

    def _op(self, o, sym, f, swap=False):
        if not isinstance(o, (P, int, float)):
            return NotImplemented
        a, b = (o, self) if swap else (self, o)
        return P(f(num(a), num(b)), f'({P._e(a)} {sym} {P._e(b)})')

    def __add__(s, o): return s._op(o, '+', lambda a, b: a + b)
    def __radd__(s, o): return s._op(o, '+', lambda a, b: a + b, True)
    def __sub__(s, o): return s._op(o, '-', lambda a, b: a - b)
    def __rsub__(s, o): return s._op(o, '-', lambda a, b: a - b, True)
    def __mul__(s, o): return s._op(o, '*', lambda a, b: a * b)
    def __rmul__(s, o): return s._op(o, '*', lambda a, b: a * b, True)
    def __truediv__(s, o): return s._op(o, '/', lambda a, b: a / b)
    def __rtruediv__(s, o): return s._op(o, '/', lambda a, b: a / b, True)
    def __neg__(s): return P(-s.value, f'(-{s.expr})')
    def __abs__(s): return s if s.value >= 0 else -s
    def __float__(s): return s.value
    def __lt__(s, o): return s.value < num(o)
    def __gt__(s, o): return s.value > num(o)
    def __le__(s, o): return s.value <= num(o)
    def __ge__(s, o): return s.value >= num(o)
    def __eq__(s, o): return isinstance(o, (P, int, float)) and s.value == num(o)
    def __hash__(s): return hash(s.expr)
    def __repr__(s): return f'{s.value:g}'
    __str__ = __repr__

    def __format__(s, spec): return format(s.value, spec or 'g')


def num(x):
    """The plain number behind a parameter, a formula, or a list of them."""
    if isinstance(x, (list, tuple)):
        return [num(v) for v in x]
    return x.value if isinstance(x, P) else x


def ex(x):
    """What SolidCraft gets: a formula as text, everything else as it is."""
    if isinstance(x, P):
        return x.expr
    if isinstance(x, dict):
        return {k: ex(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [ex(v) for v in x]
    return x


def fmt(v, dec=2):
    """12.0 -> '12', 12.345 -> '12.35' (half up)."""
    s = f'{math.floor(abs(v) * 10**dec + 0.5 + 1e-9) / 10**dec:.{dec}f}'
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '-' + s if v < 0 and float(s) else s


# ---------- materials: density g/cm³, colour, metallic, roughness, how it is written on the drawing ----------
MATERIALS = {
    'SS275': (7.85, '#7d8288', .6, .5, 'SS275 (일반구조용 압연강판)'), 'SPCC': (7.85, '#9aa0a6', .7, .4, 'SPCC (냉간압연강판)'),
    'SECC': (7.85, '#a9afb3', .7, .4, 'SECC (전기아연도금강판)'), 'SGCC': (7.85, '#a7adb0', .7, .45, 'SGCC (용융아연도금강판)'),
    'STS304': (7.93, '#c3c6c8', .9, .3, 'STS304'), 'SM45C': (7.85, '#85898d', .7, .4, 'SM45C'), 'SPSR400': (7.85, '#7d8288', .6, .5, 'SPSR400 (일반구조용 각형강관)'),
    'AL6061': (2.70, '#cfd3d6', .85, .38, 'AL6061-T6'), 'AL5052': (2.68, '#cdd1d4', .85, .4, 'AL5052-H32'), 'GC200': (7.2, '#5c6064', .5, .65, 'GC200 (회주철)'),
    'C3604': (8.5, '#c9a94f', .9, .3, 'C3604 (쾌삭황동)'), 'C1100': (8.94, '#b9734c', .9, .3, 'C1100 (동)'),
    'ABS': (1.05, '#e4e4de', 0, .5, 'ABS'), 'PC': (1.20, '#dfe5e8', 0, .3, 'PC'), 'PLA': (1.24, '#e2e0da', 0, .55, 'PLA'), 'PETG': (1.27, '#dfe3e4', 0, .4, 'PETG'),
    'TPU': (1.21, '#34373a', 0, .7, 'TPU'), 'POM': (1.41, '#f0efe9', 0, .4, 'POM (아세탈)'), 'PA66': (1.14, '#e6e1d2', 0, .5, 'PA66 (나일론)'), 'PP': (0.91, '#e9ebea', 0, .5, 'PP'),
    'PMMA': (1.19, '#e8f1f4', 0, .1, 'PMMA (아크릴)'), 'NBR': (1.2, '#26282a', 0, .8, 'NBR'), 'EPDM': (1.15, '#26282a', 0, .8, 'EPDM'),
    '자작합판': (0.68, '#d9b98a', 0, .6, '자작나무 합판'), 'MDF': (0.75, '#b48f66', 0, .75, 'MDF'), '집성목': (0.55, '#c99a63', 0, .6, '집성목'), 'FR4': (1.85, '#2f6b45', 0, .5, 'FR-4'),
}

# coarse thread: tap drill, clearance hole (medium), socket head d / height, countersunk head d, hex across flats
SCREW = {'M2': (1.6, 2.4, 3.8, 2, 3.8, 4), 'M2.5': (2.05, 2.9, 4.5, 2.5, 4.7, 5), 'M3': (2.5, 3.4, 5.5, 3, 6, 5.5), 'M4': (3.3, 4.5, 7, 4, 8, 7), 'M5': (4.2, 5.5, 8.5, 5, 10, 8),
         'M6': (5, 6.6, 10, 6, 12, 10), 'M8': (6.8, 9, 13, 8, 16, 13), 'M10': (8.5, 11, 16, 10, 20, 16), 'M12': (10.2, 13.5, 18, 12, 24, 18), 'M16': (14, 17.5, 24, 16, 32, 24), 'M20': (17.5, 22, 30, 20, 40, 30)}

PARTS_KO = {'socket_head_cap_screw': '육각 홈붙이 볼트', 'button_head_cap_screw': '둥근머리 육각 홈붙이 볼트', 'countersunk_socket_screw': '접시머리 육각 홈붙이 볼트', 'pan_head_screw': '십자홈 냄비머리 작은나사',
            'hex_bolt': '육각 볼트', 'hex_nut': '육각 너트', 'hex_nut_thin': '육각 얇은 너트', 'washer': '평와셔', 'set_screw': '멈춤나사', 'dowel_pin': '맞춤핀', 'bearing': '깊은 홈 볼 베어링',
            'wood_screw': '나사못', 'shoulder_screw': '숄더 볼트', 'tee_nut': 'T너트'}


def find_cli():
    home = Path.home() / '.local'
    for p in (os.environ.get('SOLIDCRAFT_CLI'), shutil.which('solidcraft-cli'), home / 'bin/solidcraft-cli',
              *Path('/workspace/application/solidcraft').glob('*/*/solidcraft-cli'), *(home / 'share/solidcraft').glob('*/*/solidcraft-cli')):
        if p and os.path.isfile(p):
            return str(p)
    raise SolidCraftError(f'solidcraft-cli is not installed: run  bash {HERE.parent}/scripts/install.sh')


class Session:
    def __init__(self, path=None):
        self.err = tempfile.TemporaryFile('w+')
        args = [find_cli(), 'mcp', '--headless', '--structured', '--allow-any-path'] + (['--in', str(path)] if path else [])
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, text=True, encoding='utf-8')
        self.n = 0
        self._rpc('initialize', protocolVersion='2025-06-18', capabilities={}, clientInfo={'name': 'sckit', 'version': '1'})
        self._send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        atexit.register(self.close)

    def _send(self, m):
        self.p.stdin.write(json.dumps(m, ensure_ascii=False) + '\n')
        self.p.stdin.flush()

    def _rpc(self, method, **params):
        self.n += 1
        self._send({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                self.err.seek(0)
                raise SolidCraftError('SolidCraft stopped: ' + self.err.read()[-1500:])
            r = json.loads(line)
            if r.get('id') == self.n:
                if 'error' in r:
                    raise SolidCraftError(str(r['error'].get('message', r['error'])))
                return r['result']

    def tool(self, name, **args):
        r = self._rpc('tools/call', name=name, arguments=ex(args))
        out = r.get('structuredContent', {}).get('result')
        if r.get('isError'):
            raise SolidCraftError(f"{args.get('id', name)}: {out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)}")
        return out

    def cmd(self, id, **params):
        return self.tool('call_command', id=id, params=params)

    def close(self):
        if self.p.poll() is None:
            try:
                self.p.stdin.close()
                self.p.wait(5)
            except Exception:
                self.p.kill()


# ---------- profiles: closed outlines on a sketch plane ----------
def rect(w, h, r=0, at=(0, 0)):
    """Rectangle w × h centred at `at`, corners rounded r."""
    x, y = at
    return [(x - w/2, y - h/2, r), (x + w/2, y - h/2, r), (x + w/2, y + h/2, r), (x - w/2, y + h/2, r)]


def circle(d, at=(0, 0)):
    return {'circle': at, 'd': d}


def slot(length, width, at=(0, 0), vertical=False):
    """Long hole, overall length × width."""
    x, y = at
    k = (length - width) / 2
    return {'slot': [(x, y - k), (x, y + k)] if vertical else [(x - k, y), (x + k, y)], 'w': width}


AX = {'x': 0, 'y': 1, 'z': 2}
PLANES = {'xy': ('XY', 1, 2), 'xz': ('XZ', -1, 1), 'yz': ('YZ', 1, 0)}   # plane name, sign of the sketch's 2nd axis, normal axis


def _unit(v):
    l = math.sqrt(sum(a*a for a in v))
    return [a / l for a in v]


def _axis(a):
    if not isinstance(a, str):
        return _unit(num(a))
    v = [0.0, 0.0, 0.0]
    v[AX[a[-1].lower()]] = -1.0 if a[0] == '-' else 1.0
    return v


class Part:
    """One piece to be made. The first shape makes the body, the next ones are joined to it, cut=True takes away."""

    def __init__(self, d, name, material, color=None, finish='', no='', qty=1, process='', note=None, bought=False, reference=False):
        self.d, self.name, self.finish, self.no, self.qty, self.process = d, name, finish, no, qty, process
        self.notes, self.bought, self.body, self.sheetmetal, self.cut = list(note or []), bought, False, None, None
        self.material, self.color, self.copies, self.repeats = material, color, [], []
        self.reference, self.path, self.beside, self.origin, self.grams, self.down, self.stock = reference, None, [], None, None, None, ''
        if material not in MATERIALS and material not in d.own_materials:
            raise SolidCraftError(f"unknown material {material!r}: one of {', '.join(MATERIALS)}, or d.material(name, density, colour)")

    def __repr__(self):
        return f'<Part {self.name}>'

    def paths(self):
        """The placements of this part, each as SolidCraft's list of occurrence ids."""
        return [self.path or [self.occ]] + [[c] for c in self.copies] if getattr(self, 'occ', None) or self.path else []

    # -- shapes
    def _op(self, cut):
        if not self.body:
            if cut:
                raise SolidCraftError(f'{self.name}: the first shape cannot be a cut')
            return dict(operation='new', body_name=self.name)
        return dict(operation='cut' if cut else 'join', targets=[self.d.world(self)])

    def _made(self, r):
        first, self.body = not self.body, True
        if first:
            self.d._dress(self)
        elif not (r.get('changed_bodies') or r.get('created_bodies')):
            self.d.say(f'{self.name}: {r.get("name")} changed nothing (the shape misses the part)')
        w = r.get('warning') or ''
        if w and 'Boolean retry' not in w and 'tool displacement' not in w:       # those two are harmless kernel notes
            self.d.say(f'{self.name}: {r.get("name")}: {w[:300]}')
        extra = [b for b in r.get('created_bodies', []) if b != self.name]
        if extra:
            self.d.say(f'{self.name}: {r.get("name")} left a separate piece {extra}: the shape does not touch the part')
        return self

    def do(self, command, **params):
        """A raw command on this part: b.do('plastic.boss', position=[0,0,3], diameter=8, height=12)."""
        r = self.d.cmd(command, **params)
        if isinstance(r, dict) and 'changed_bodies' in r:
            self._made(r)
        return r

    def sketch(self, profile, holes=(), on='xy', at=0, name=None):
        """Outlines on a plane. A profile is points [(x, y), (x, y, corner radius), …], rect(), circle(), slot() or a list of those."""
        c = self.d.cmd
        if isinstance(on, str):
            plane, sy, _ = PLANES[on]
            s = c('sketch.create', plane=plane, offset=at)
        else:                                   # {'origin':…, 'x_dir':…, 'y_dir':…}
            sy, s = 1, c('sketch.create', plane=on)
        many = isinstance(profile, list) and profile and (isinstance(profile[0], (dict, list)))
        f = lambda p: [p[0], p[1] if sy > 0 else -p[1]]
        for pr in (profile if many else [profile]) + list(holes):
            if isinstance(pr, dict) and 'circle' in pr:
                c('sketch.circle.center', center=f(pr['circle']), diameter=pr['d'])
            elif isinstance(pr, dict):
                c('sketch.slot.center_to_center', p0=f(pr['slot'][0]), p1=f(pr['slot'][1]), width=pr['w'])
            else:
                ls = c('sketch.line', points=[f(p) for p in pr], closed=True)['created']['curves']
                for i, p in enumerate(pr):
                    if len(p) > 2 and num(p[2]) > 0:
                        c('sketch.fillet', point=f'{ls[i]}.start', radius=p[2])
        c('sketch.finish')
        return s['name'] if 'name' in s else s['sketch']

    def extrude(self, profile, h, at=0, on='xy', holes=(), cut=False, taper=0, name=None):
        """The outline drawn on plane `on` at height `at`, thickened by h towards + of the third axis (negative h: towards −)."""
        s = self.sketch(profile, holes, on, at)
        kw = dict(taper=f'{num(taper)} deg') if num(taper) else {}
        r = self.d.cmd('solid.extrude', sketch=s, distance=abs(h) if isinstance(h, P) else abs(h), direction='negative' if num(h) < 0 else 'positive', **kw, **({'name': name} if name else {}), **self._op(cut))
        return self._made(r)

    def box(self, l, w, h, at=(0, 0, 0), r=0, cut=False, name=None):
        """l (x) × w (y) × h (z), centred on at[0], at[1], standing on at[2]; vertical corners rounded r."""
        return self.extrude(rect(l, w, r, at[:2]), h, at=at[2], cut=cut, name=name)

    def cyl(self, d, h, at=(0, 0, 0), axis='z', cut=False, name=None):
        """Diameter d, length h from `at` along axis ('x', '-z', [1,0,1])."""
        return self._made(self.d.cmd('solid.cylinder', diameter=d, height=h, base=list(at), axis=_axis(axis), **({'name': name} if name else {}), **self._op(cut)))

    def revolve(self, profile, at=(0, 0, 0), axis='z', cut=False, angle=360):
        """Points (radius, height) turned about the axis through `at`."""
        x = {'z': [1, 0, 0], 'x': [0, 1, 0], 'y': [1, 0, 0]}[axis]
        plane = {'origin': list(at), 'x_dir': x, 'y_dir': _axis(axis)}
        s = self.sketch(profile, on=plane)
        return self._made(self.d.cmd('solid.revolve', sketch=s, axis='y', angle=f'{angle} deg', **self._op(cut)))

    def add(self, other):
        """Join another part into this one."""
        r = self.d.cmd('solid.combine', target=self.name, tools=[other.name], operation='join')
        self.d.parts.remove(other)
        return self._made(r)

    def subtract(self, other, gap=0):
        """Cut another part's shape out of this one, `gap` larger all round; the other part stays."""
        return self._made(self.d.cmd('solid.combine', target=self.name, tools=[other.name], operation='cut', keep_tools=True, **({'offset': gap} if num(gap) else {})))

    # -- holes
    def hole(self, at, size, depth=None, face='+z', kind=None, z=None, all=False):
        """Holes at one (x, y) or a list of them on the outer face looking `face`: '+z' top, '-z' bottom, '+x' right, '-y' front …
        size: 6.6 or 'M6'. With 'M6', kind is 'clear' (default), 'tap', 'cbore' (socket head sunk in) or 'csk' (countersunk head).
        depth None = through the first wall it meets (all=True: through every wall behind it too). Give z for a face further in (the coordinate along the drilling axis where the hole starts)."""
        a = AX[face[-1]]
        sg = 1 if face[0] != '-' else -1
        pts = at if isinstance(at, list) else [at]
        far, z0 = None, z
        if z is None:                      # start outside: the drill runs to the first face it meets, also after a size change
            bb = self.bbox()
            z = (bb[1][a] + 20) if sg > 0 else (bb[0][a] - 20)
            far = max(y - x for x, y in zip(*bb)) * 3 + 50
        out = [0.0, 0.0, 0.0]
        out[a] = -float(sg)
        kw = {'direction': out, 'targets': [self.d.world(self)]}
        if isinstance(size, str):
            kind = kind or 'clear'
            tap, clear, hd, hh, csk, _ = SCREW[size]
            if kind == 'tap':
                kw.update(thread=size)
            elif kind == 'cbore':
                kw.update(type='counterbore', diameter=clear, cb_diameter=hd + 1, cb_depth=hh + .4)
            elif kind == 'csk':
                kw.update(type='countersink', diameter=clear, cs_diameter=csk + .4, cs_angle='90 deg')
            else:
                kw.update(diameter=clear)
        else:
            kw.update(diameter=size)
        for p in pts:
            q = list(p)
            q.insert(a, z)
            if depth is not None or far:
                kw['depth'] = depth if depth is not None else far if all else self._first_wall(num(q), out, far)
            try:
                r = self.d.cmd('solid.hole', position=q, **kw)
            except SolidCraftError as e:
                if z0 is None and depth is None and 'thread' not in kw and self._widen(num(q), out, kw, all):
                    continue
                raise SolidCraftError(f"{e}\n  {self.name}: hole at {num(q)} from face {face}; check the point lies over material, or give z= for a face the drill cannot reach from outside")
            self._made(r)
        return self

    def _widen(self, p, way, kw, all):
        """Bore out a hole that is already there: its middle is air, so the wall is looked for beside it."""
        a = max(range(3), key=lambda i: abs(way[i]))
        b, sg = (a + 1) % 3, way[a]
        lo, hi = self.bbox()
        levels = sorted({round(e[k][a], 4) for e in self.topology()['edges'] for k in ('start', 'end')} | {lo[a], hi[a]})
        mids = [(x + y) / 2 for x, y in zip(levels, levels[1:]) if y - x > 1e-3]
        q = list(p)
        q[b] += num(kw['diameter']) / 2 - .02
        pts = [[*q[:a], m, *q[a + 1:]] for m in mids]
        solid = [m for m, r in zip(mids, self.d.cmd('inspect.classify_points', body=self.d.world(self), points=pts)['results']) if r['class'] == 'inside']
        if not solid:
            return False
        solid.sort(reverse=sg < 0)
        spans = [(max(x for x in levels if x < m), min(x for x in levels if x > m)) for m in solid]
        z0, z1 = spans[0]
        for x, y in spans[1:]:                         # neighbours make one wall
            if all or abs(x - z1) < 1e-3 or abs(y - z0) < 1e-3:
                z0, z1 = min(z0, x), max(z1, y)
        top = z1 if sg < 0 else z0
        base = [*p[:a], z0, *p[a + 1:]]
        up = [0.0, 0.0, 0.0]
        up[a] = 1.0
        self._made(self.d.cmd('solid.cylinder', diameter=kw['diameter'], height=z1 - z0, base=base, axis=up, **self._op(True)))
        into = [0.0, 0.0, 0.0]
        into[a] = float(sg)
        start = [*p[:a], top, *p[a + 1:]]
        if 'cb_diameter' in kw:
            self._made(self.d.cmd('solid.cylinder', diameter=kw['cb_diameter'], height=kw['cb_depth'], base=start, axis=into, **self._op(True)))
        if 'cs_diameter' in kw:
            h = (num(kw['cs_diameter']) - num(kw['diameter'])) / 2
            self._made(self.d.cmd('solid.cone', radius=num(kw['cs_diameter']) / 2, top_radius=num(kw['diameter']) / 2, height=h, base=start, axis=into, **self._op(True)))
        return True

    def _first_wall(self, p, way, far):
        """Drilling depth that leaves the first wall and stops half way to the next one."""
        lo, hi = self.bbox()
        reach = sum(abs(w) * (b - a) for w, a, b in zip(way, lo, hi)) + 20
        ts = [20 + (reach - 20) * (i + .5) / 250 for i in range(250)]
        cl = [r['class'] == 'inside' for r in self.d.cmd('inspect.classify_points', body=self.d.world(self), points=[[c + w * t for c, w in zip(p, way)] for t in ts])['results']]
        if True not in cl:
            return far
        i = cl.index(True)
        j = next((k for k in range(i, 250) if not cl[k]), None)
        n = next((k for k in range(j, 250) if cl[k]), None) if j else None
        return far if n is None else round((ts[j] + ts[n]) / 2 - ts[i], 1)

    # -- edges
    def topology(self):
        if self.d._topo.get(self.name, (-1,))[0] != self.d.tick:
            self.d._topo[self.name] = (self.d.tick, self.d.s.tool('body_topology', body=self.d.world(self)))
        return self.d._topo[self.name][1]

    def edges(self, sel):
        """Edge midpoints chosen by '|z' (parallel), '>z' (all at the top), '<z', '>z|x' (both), points, or a test on {mid, start, end, length}."""
        if isinstance(sel, (list, tuple)):
            return [num(list(p)) for p in (sel if isinstance(sel[0], (list, tuple)) else [sel])]
        bb, out = self.bbox(), []
        tests = re.findall(r'([|<>])([xyz])', sel) if isinstance(sel, str) else None
        for e in self.topology()['edges']:
            a, m, b = e['start'], e['mid'], e['end']
            closed = math.dist(a, b) < 1e-6
            if tests is None:
                ok = sel(e)
            else:
                ok = True
                for k, x in tests:
                    i = AX[x]
                    if k == '|':
                        ok &= not closed and math.dist(a, b) > 1e-6 and abs(abs(b[i] - a[i]) - math.dist(a, b)) < 1e-4 and abs(e['length'] - math.dist(a, b)) < 1e-3
                    else:
                        ok &= all(abs(p[i] - bb[k == '>'][i]) < 1e-4 for p in (a, m, b))
            if ok:
                out.append(m)
        if not out:
            raise SolidCraftError(f'{self.name}: no edge matches {sel!r}')
        return out

    def fillet(self, sel, r):
        return self._made(self.d.cmd('solid.fillet', edges=self.edges(sel), radius=r))

    def chamfer(self, sel, c):
        return self._made(self.d.cmd('solid.chamfer', edges=self.edges(sel), distance=c))

    def shell(self, t, open='+z'):
        """Hollow the part to wall t, open on the outer face(s) looking '+z', '-y' …; round outer corners first."""
        faces = []
        for o in [open] if isinstance(open, str) else open:
            i, sg = AX[o[-1]], -1 if o[0] == '-' else 1
            lim = self.bbox()[sg > 0][i]
            faces += [f['point'] for f in self.topology()['faces'] if f['surface_type'] == 'plane' and f['plane_normal'][i] * sg > .999 and abs(f['point'][i] - lim) < 1e-4]
        return self._made(self.d.cmd('solid.shell', faces=faces, thickness=t))

    def text(self, words, at, h, depth=.6, on='xy', z=0, cut=False, bold=False):
        """Raised (or cut) lettering, centred at `at` on the plane."""
        c = self.d.cmd
        plane, sy, _ = PLANES[on]
        s = c('sketch.create', plane=plane, offset=z)
        w = text_width(words, num(h) if not isinstance(h, P) else h.value)
        c('sketch.text', text=words, at=[num(at[0]) - w/2, (num(at[1]) - num(h)/2) * sy], height=h, font='Noto Sans CJK KR', bold=bold)
        c('sketch.finish')
        r = c('solid.extrude', sketch=s['name'], distance=abs(depth), direction='negative' if num(depth) < 0 else 'positive', **self._op(cut))
        self.lettering = getattr(self, 'lettering', []) + [r['feature']]
        self.notes.append(f"문자 '{words}': {'음각' if cut else '양각'}, 높이 {fmt(num(h))}, 깊이 {fmt(abs(num(depth)))}, 고딕체.".replace('깊이', '깊이' if cut else '돌출'))
        return self._made(r)

    # -- sheet metal
    def sheet(self, profile, t, r=None, k=0.44, holes=()):
        """Sheet-metal base plate lying on z = 0. r: inner bend radius (default t). k: K-factor, ask the shop for theirs."""
        rule = f'{self.name} t{fmt(num(t))}'
        self.d.cmd('sheet.manage_rules', name=rule, thickness=t, k_factor=k, bend_radius=r if r is not None else t, relief_width=t, relief_depth=t, gap=.5, active=True)
        s = self.sketch(profile, holes)
        self.sheetmetal = dict(t=num(t), r=num(r) if r is not None else num(t), k=k)
        return self._made(self.d.cmd('sheet.flange', sketch=s, body_name=self.name))

    def bend(self, edge, height, angle=90, down=False, start=0, end=0, **more):
        """Bend a wall off the edge whose middle is nearest the point `edge`; height is outside to outside. start/end keep it short of the corners.
        down=True bends it to the other side of the sheet."""
        kw = dict(start_setback=start, end_setback=end) if num(start) or num(end) else {}
        return self._made(self.d.cmd('sheet.flange', type='edge', edges=[num(list(edge))], height=height, angle=f'{num(angle)} deg', body=self.name, **({'flip': True} if down else {}), **kw, **more))

    def name_ko(self, name, no=None):
        """Give a received part its proper name (and drawing number)."""
        self.d.cmd('body.rename', body=self.d.world(self), name=name)
        self.name, self.body_name = name, None
        if no is not None:
            self.no = no
        return self

    # -- facts
    def measure(self):
        return self.d.cmd('inspect.measure', bodies=[self.d.world(self)])['bodies'][0]

    def bbox(self):
        b = self.measure()['bbox']
        return b['min'], b['max']

    def size(self):
        a, b = self.bbox()
        return [y - x for x, y in zip(a, b)]

    def mass(self):
        """grams"""
        return self.grams if self.grams is not None else self.measure()['mass_g']

    def holes(self):
        return self.d.cmd('inspect.holes', body=self.d.world(self))

    def print_face(self, at):
        """Mark the flat face (a point on it, or '-z' for the lowest one) the part is printed on; STL and 3MF are laid on it."""
        flat = [f for f in self.topology()['faces'] if f['surface_type'] == 'plane']
        if isinstance(at, str):
            i, sg = AX[at[-1]], -1 if at[0] == '-' else 1
            fs = [f for f in self.topology()['faces'] if f['surface_type'] == 'plane' and f['plane_normal'][i] * sg > .999]
            lim = self.bbox()[sg > 0][i]
            fs = [f for f in fs if abs(f['point'][i] - lim) < 1e-3] or fs
            at = max(fs, key=lambda f: f['area'])['point']
        at = num(list(at))
        on = [f for f in flat if abs(sum(n * (a - b) for n, a, b in zip(f['plane_normal'], at, f['point']))) < .01]
        self.down = min(on or flat, key=lambda f: math.dist(f['point'], at))['plane_normal']
        self.d.cmd('body.print_face', body=self.d.world(self), point=num(list(at)))
        self.printed = True
        return self

    def repeat(self, *moves):
        """The same part again at these offsets (dx, dy, dz); one row with the right number in the parts list."""
        self.repeats += [m if isinstance(m, dict) else {'move': m} for m in moves]
        self.qty = 1 + len(self.repeats)
        return self

    def copy(self, move=(0, 0, 0), turn=0, axis='z', about=(0, 0, 0)):
        """Another one of the same part: moved, and turned `turn` degrees about the axis through `about`."""
        self.d.assemble()
        o = self.d.cmd('occurrence.copy', component=self.comp, translate=num(list(move)), in_place=True)
        occ = o.get('occurrence', o.get('id'))
        if num(turn):
            self.d.cmd('occurrence.move', occurrence=occ, axis=_axis(axis), angle=f'{num(turn)} deg', origin=num(list(about)), space='world')
        self.copies.append(occ)
        return occ


def text_width(s, cap):
    """Width in mm of a line set in Noto Sans KR at capital height `cap`."""
    w = 0
    for ch in str(s):
        o = ord(ch)
        w += 1.255 if o > 0x2e7f else .30 if ch in ' .,:;|il\'!' else .46 if ch in '()[]-rtfjI/' else 1.15 if ch in 'mMW@%×→' else .9 if ch in 'ØABCDGHNOQRUVw' else .757
    return w * cap


class Design:
    def __init__(self, name, org='', by='', checked='', no='', rev='', date='', out='out', open=None):
        self.name, self.org, self.by, self.checked, self.no, self.rev, self.date = name, org, by, checked, no, rev, date or time.strftime('%Y-%m-%d')
        self.out = Path(out).resolve()
        self.out.mkdir(parents=True, exist_ok=True)
        self.s = Session(open)
        self.tick, self._topo, self.parts, self.own_materials, self.advice, self._occ, self.sheets, self.members = 0, {}, [], {}, [], {}, [], []
        self.assembled, self.screws, self.drawing_id, self.lists, self.changed, self.moving = False, [], None, 0, [], []

    # -- raw access
    def cmd(self, id, **params):
        """Any SolidCraft command by its id."""
        if not id.startswith(('drawing.', 'inspect.', 'render.', 'component.list')):
            self.tick += 1
        return self.s.cmd(id, **params)

    def help(self, word):
        """Commands whose id holds the word, with their parameters."""
        r = self.s.tool('find_commands', query=word, detail=True)
        print(json.dumps(r, ensure_ascii=False, indent=1) if not isinstance(r, str) else r)

    def say(self, msg):
        if msg not in self.advice:
            self.advice.append(msg)
            print('· ' + msg, file=sys.stderr)

    # -- building
    def param(self, name, value, note=''):
        """A named size the user can change later in SolidCraft. Returns a number that keeps its formula. Spaces in the name become '_'."""
        name = re.sub(r'\W+', '_', name.strip())
        self.cmd('parameters.add', name=name, expression=f'{value} mm', **({'comment': note} if note else {}))
        return P(value, name)

    def material(self, name, density, color='#b8bcc0', metallic=0, roughness=.5, label=None):
        self.own_materials[name] = (density, color, metallic, roughness, label or name)
        return name

    def mat(self, part):
        return self.own_materials.get(part.material) or MATERIALS[part.material]

    def part(self, name, material='ABS', **kw):
        if any(p.name == name for p in self.parts):       # SolidCraft tells bodies apart by name
            n = next(i for i in range(2, 999) if all(p.name != f'{name} {i}' for p in self.parts))
            self.say(f"'{name}' is taken by another part: this one is called '{name} {n}'. For more of the same piece use copy() or repeat it")
            name = f'{name} {n}'
        if self.sheets and self.parts and not self.assembled:
            self.say(f"'{name}' was added after a drawing was made: make every part first, then the drawings, or it shows up in the earlier sheet")
        p = Part(self, name, material, **kw)
        self.parts.append(p)
        return p

    def _dress(self, p):
        dens, col, metal, rough, label = self.mat(p)
        if p.material not in {m['name'] for m in self.s.cmd('material.list')['materials']}:
            self.cmd('material.create', name=p.material, density_g_cm3=dens, color=col)
        w = self.world(p)
        self.cmd('material.assign', bodies=[w], material=p.material)
        self.cmd('appearance.assign', bodies=[w], color=p.color or col, opacity=1, pbr=dict(metallic=0, roughness=rough, dielectric_ior=1.5))   # metal shows black in shaded views; photo() makes it metal

    def placed(self, p):
        """Names of the bodies of every placement of a part or a set of screws, in the order of its placements."""
        base = p.body if isinstance(p, Fastener) else self.world(p)
        if getattr(self, '_names', (None,))[0] != self.tick:
            self._names = (self.tick, [b['name'] for b in self.cmd('inspect.measure', names_only=True)['bodies']])
        return [n for n in self._names[1] if n == base or n.startswith(base + ' (')]

    def weight(self, parts=None):
        """Grams of these parts with all their placements; reference parts count nothing."""
        return sum(p.mass() * (len(p.paths()) or 1 + len(p.repeats or p.copies)) for p in parts or self.parts + self.screws if not getattr(p, 'reference', False))

    # -- frames, casters and feet (frame.py)
    def member(self, name, section, length, at, axis='x', **kw):
        """One length of tube or bar: '□40×40×2', 'Ø31.8×2', 'L40×40×3', 'FB50×6'. at: middle of the section at the start end; mitre=('+z', None) for a 45° end."""
        from frame import member
        return member(self, name, section, length, at, axis, **kw)

    def caster(self, name, at, **kw):
        """A bought caster under the point `at`; wheel=125, height=158 (floor to plate), plate, holes=(75, 55, 9), brake, mass in g: from the maker's sheet."""
        from frame import caster
        return caster(self, name, at, **kw)

    def foot(self, name, at, **kw):
        """A bought levelling foot under the point `at`: height, base, thread, mass."""
        from frame import foot
        return foot(self, name, at, **kw)

    def cut_list(self, title=None, no=None, paper='A3', parts=None, notes=(), **kw):
        """절단 목록: every member with section, length, end cuts and quantity, and metres and kilograms per section."""
        from sheet import CutList
        self.assemble()
        parts = parts or [p for p in self.parts if getattr(p, 'member', None)]
        if not parts:
            raise SolidCraftError('cut_list: no members yet; make them with d.member(name, section, length, at, axis)')
        s = CutList(self, title or self.name + ' 절단 목록', no if no is not None else self.no, paper, None, kind='list', mass=self.weight(parts), tol=kw.pop('tol', 'c'), **kw)
        s.notes += list(notes)
        return s.leave_out(only=parts).build(parts)

    def world(self, p):
        """The name SolidCraft knows the part's body by."""
        return getattr(p, 'body_name', None) or p.name

    # -- assembly: every part becomes a component, so it can be placed twice, jointed, exploded and listed
    def assemble(self):
        loose = [p for p in self.parts if p.body and not getattr(p, 'comp', None)]
        if loose and (len(self.parts) > 1 or self.screws or self.assembled):
            r = self.cmd('component.from_bodies', bodies=[p.name for p in loose])
            for p, c in zip(loose, r['components']):
                p.comp = c['component']
            tree = self.cmd('component.list')['components'][0]['children']
            for p in loose:
                p.occ = next(o['id'] for o in tree if o['component'] == p.comp)
                self._bom(p)
            self.assembled = True
            for p in loose:
                for m in p.repeats:
                    p.copy(**m)
        return self

    def _bom(self, p):
        self.cmd('component.metadata.set', component=p.comp, **({'part_number': p.no} if p.no else {}), description=p.process or '', finish=p.finish or '', material=p.stock or self.mat(p)[4].split(' (')[0], **({'bom_type': 'reference'} if p.reference else {'bom_type': 'purchased'} if p.bought else {}))

    def drawing(self, part, section='auto', views=None, paper='A3', auto=True, notes=(), **kw):
        """A workshop drawing of one part. Add to the sheet it returns; d.save() draws it.
        section: 'auto', None, or where to cut {'y': 0} / {'x': 12}; views: ['top', 'front', 'right'] to choose them yourself."""
        from sheet import Sheet
        if len(self.parts) > 1:
            self.assemble()
        s = Sheet(self, kw.pop('title', part.name), kw.pop('no', part.no), paper, part, **kw)
        s.path = part.path or ([part.occ] if getattr(part, 'occ', None) else [])
        s.notes += list(part.notes) + list(notes)
        s.auto_views(section, views)
        if auto:
            s.auto_dims()
        return s

    def flat(self, part, paper='A3', dxf=True, **kw):
        """Flat pattern sheet with bend table, and the laser cutter's DXF."""
        from sheet import Flat
        if len(self.parts) > 1:
            self.assemble()
        self._as_sheet(part)
        s = Flat(self, kw.pop('title', part.name + ' 전개도'), kw.pop('no', part.no), paper, part, **kw)
        s.path = part.path or ([part.occ] if getattr(part, 'occ', None) else [])
        if dxf:
            f = self.out / f'{part.name}_전개도.dxf'.replace(' ', '_')
            self.cmd('sheet.export_dxf', body=self.world(part), path=str(f))
            print(f)
        return s.build()

    def _as_sheet(self, part):
        """Thickness, bend radius and K of a sheet-metal part that was opened, not built here."""
        if part.sheetmetal:
            return
        w = self.world(part)
        try:
            self.cmd('sheet.flat_pattern', body=w, summary=True)
        except SolidCraftError:
            self.cmd('sheet.recognize', body=w, new_rule=f'{part.name} 판금')
        m = self.cmd('sheet.measure_body', body=w)
        k = next((r['values']['k_factor'] for r in self.cmd('sheet.rules')['rules'] if abs(r['values']['thickness'] - m['thickness_mm']) < .01), .44)
        part.sheetmetal = dict(t=m['thickness_mm'], r=(m['bend_radii_mm'] or [m['thickness_mm']])[0], k=k)

    def cut_dxf(self, part, face='z', name=None):
        """1:1 outline of a flat board or plate for a CNC router or laser: the big face looking along x, y or z."""
        i = AX[face[-1]]
        f = max((f for f in part.topology()['faces'] if f['surface_type'] == 'plane' and abs(f['plane_normal'][i]) > .999), key=lambda f: f['area'])
        out = self.out / f'{name or part.name}_재단.dxf'.replace(' ', '_')
        self.cmd('file.export_face_dxf', body=self.world(part), point=f['point'], path=str(out))
        print(out)
        return out

    def assembly(self, title=None, no=None, paper='A3', views=('front', 'right'), section=None, iso='iso', notes=(), columns=None, hide=(), only=None, **kw):
        """The assembly drawing: exploded view with balloons, parts list, assembled views with outside sizes. Call d.explode(...) first.
        hide=[…] or only=[…]: parts and screws this sheet leaves out or is limited to."""
        from sheet import Assembly
        self.assemble()
        s = Assembly(self, title or self.name + ' 조립도', no if no is not None else self.no, paper, None, kind='assembly', **kw).leave_out(hide, only)
        s.mass = self.weight(s.shown()) if s.mass is None else s.mass
        s.notes += list(notes)
        return s.build(views, iso, section, columns=columns)

    def general(self, title=None, no=None, paper='A3', views=('top', 'front', 'right'), section=None, iso='iso', notes=(), hide=(), only=None, **kw):
        """Dimensioned views of the assembled whole, or of part of it (hide=[…], only=[…]), outside sizes included; add the rest with s.views['front'].dim(p, q)."""
        from sheet import General
        self.assemble()
        s = General(self, title or self.name, no if no is not None else self.no, paper, None, kind='assembly', **kw).leave_out(hide, only)
        s.mass = self.weight(s.shown()) if s.mass is None else s.mass
        s.notes += list(notes)
        return s.build(views, section, iso)

    # -- files
    def save(self, name=None, dpi=200, dxf=False):
        """Draw the sheets, write the .sc, one PDF of all sheets, a PNG of each. dxf=True adds each sheet as a DXF picture at paper scale
        (for looking, not for cutting: d.flat and d.cut_dxf write the 1:1 outlines)."""
        stem = name or self.name.replace(' ', '_').replace('/', '-')
        jobs = [(c, s) for c in self.changed for s in c.sheets] + [(self, s) for s in self.sheets]       # before/after sheets come first
        pages, tmp = [], Path(tempfile.mkdtemp(prefix='sckit'))
        out = [self.out / f'{stem}.sc']
        for i, (d, s) in enumerate(jobs, 1):
            s.page = (i, len(jobs))
            s.draw()
            s.look()
        for i, (d, s) in enumerate(jobs, 1):
            pages.append(tmp / f'{i}.pdf')
            d.cmd('drawing.export', format='pdf', path=str(pages[-1]), sheets=[s.id], stamp=False)
            png = self.out / f'{stem}_도면{i}_{s.title}.png'.replace(' ', '_').replace('/', '-')
            png = self.out / png.name
            d.cmd('drawing.export', sheet=s.id, format='png', path=str(png), dpi=dpi, colour='rgb')
            out.append(png)
            if dxf:
                d.cmd('drawing.export', sheet=s.id, format='dxf', path=str(png.with_suffix('.dxf')))
                out.append(png.with_suffix('.dxf'))
        if jobs:
            pdf = self.out / f'{stem}_도면.pdf'
            if not self.changed:
                self.cmd('drawing.export', format='pdf', path=str(pdf), sheets=[s.id for s in self.sheets], stamp=False)
                out.insert(1, pdf)
            else:
                out[1:1] = _join(pages, pdf)
        shutil.rmtree(tmp, ignore_errors=True)
        self.cmd('file.save', path=str(out[0]))
        for p in out:
            print(p)
        return out

    # -- bought parts
    def screw(self, kind, size, at, length=None, way='-z', color='#8d9196', name=None):
        """Standard parts at one point or a list: 'socket_head_cap_screw', 'pan_head_screw', 'hex_bolt', 'hex_nut', 'washer', … (PARTS_KO).
        `at` is where the head (nut, washer) seats, `way` the direction the shank points."""
        self.assemble()
        return Fastener(self, kind, size, length, at if isinstance(at, list) else [at], way, color, name)

    # -- moving assemblies (the full guide: solidcraft-cli skill solidcraft-mechanisms)
    def joint(self, kind, a, b, at, axis='z', limits=None, name=None):
        """Join part b to part a where they stand. kind: 'rigid', 'revolute' (hinge, pin), 'slider', 'cylindrical', 'ball' …;
        at: a point on the axis; limits: (min, max) in degrees or mm. The first part made stands still (d.ground(other) to change it)."""
        self.assemble()
        o = lambda p: p.paths()[0][-1]
        self.moving.append(o(b))
        r = self.cmd('joint.as_built', type=kind, a=o(a), b=o(b), at=dict(occurrence=o(b), point=num(list(at)), z=_axis(axis)), **({'name': name} if name else {}), **({'limits': [num(list(limits))]} if limits else {}))
        for c in r.get('conflicts') or []:
            self.say(f'joint {name or kind}: the loop does not close: {c}')
        return name or r.get('joint')

    def ground(self, part):
        for p in self.parts:
            if getattr(p, 'occ', None):
                self.cmd('occurrence.ground', occurrence=p.occ, grounded=p is part)

    def motion(self, name, joint, points, steps=60):
        """A motion study that turns or slides one joint: points [(step, degrees or mm), …]; whatever hangs on it follows."""
        self.cmd('motion.study', name=name, steps=steps, keys=[dict(joint=joint, points=[list(p) for p in points])])
        return name

    def check_motion(self, study, touching=()):
        """Run the whole motion and print collisions. touching: pairs of parts that run on each other. They are checked too: what they
        overlap at rest (a pin drawn at its nominal size) is allowed, anything deeper during the motion is reported."""
        occ = lambda p: p.paths()[0][-1]
        pairs = {frozenset(occ(p) for p in q) for q in touching}
        moving = list(dict.fromkeys(self.moving))               # what stands still need not be checked against what stands still
        go = lambda **k: self.cmd('motion.interference', study=study, **k)
        runs = [go(budget_s=50, exclude_pairs=[[occ(p) for p in q] for q in touching], **({'occurrences': moving, 'against': '*'} if moving else {}))]
        runs += [go(budget_s=20, samples=16, occurrences=[occ(q[0])], against=[occ(q[1])]) for q in touching]      # faces that run on each other take long: every few steps
        ids = {o['name']: o['id'] for o in self.cmd('component.list')['components'][0]['children']}
        rest = {}
        for x in self.cmd('inspect.interference', budget_s=30)['interferences']:
            q = frozenset(x[k]['path_ids'][-1] if x.get(k, {}).get('path_ids') else None for k in ('a_part', 'b_part'))
            rest[q] = rest.get(q, 0) + x['volume_mm3']
        out, bad = [], 0
        for h in [h for r in runs for h in r.get('collisions', [])]:
            q = frozenset((ids.get(h['a']), ids.get(h['b'])))
            v, still = h.get('volume_mm3') or 0, rest.get(q, 0)
            if v <= still * 1.02 + .5 and (q in pairs or any(f.body in h['a'] or f.body in h['b'] for f in self.screws)):      # no deeper than at rest
                continue
            bad += 1
            out.append(f"{study}: {h['a']} ↔ {h['b']} 부딪힘, 단계 {h['first_step']:g}~{h['last_step']:g}, 가장 깊은 곳 {fmt(h.get('depth_mm') or 0)} mm" + (f' (정지 상태 겹침 {still:.0f} → {v:.0f} mm³)' if still else ''))
        short = [r.get('checked_to') for r in runs if r.get('truncated')]
        if short:
            out.append(f'{study}: 시간이 모자라 일부 짝은 단계 {min(short):g}까지만 확인함')
        elif not bad:
            out.append(f'{study}: 전 구간 충돌 없음' + (f' (맞닿아 움직이는 {len(touching)}쌍은 16개 자세에서 확인)' if touching else ''))
        print('\n'.join(out))
        return runs[0]

    def path_of(self, study, part, point):
        """Where a point of a part goes during the study: list of (x, y, z)."""
        r = self.cmd('motion.trace', study=study, occurrence=part.occ, point=num(list(point)))
        return r.get('points') or r.get('path') or r

    def motion_gif(self, study, name=None, turn=30, tilt=22, size=(900, 600), frames=48, zoom=1.0):
        """Animated GIF of a study, plain shaded."""
        bb = [b['bbox'] for b in self.cmd('inspect.measure')['bodies']]
        lo, hi = [min(b['min'][k] for b in bb) for k in range(3)], [max(b['max'][k] for b in bb) for k in range(3)]
        cam = dict(target=[(a + b) / 2 for a, b in zip(lo, hi)], yaw=math.radians(-turn), pitch=math.radians(tilt), distance=math.dist(lo, hi) * 1.75 / zoom, fov=.6)
        f = self.out / f'{name or study}.gif'.replace(' ', '_')
        self.cmd('motion.export_animation', study=study, path=str(f), samples=frames, width=size[0], height=size[1], fps=20, camera=cam, grid=False, axes=False)
        print(f)
        return f

    def explode_moves(self, moves):
        """{part or screws: (dx, dy, dz)} as SolidCraft's occurrence moves."""
        out = []
        for p, mv in (moves if isinstance(moves, dict) else self.exploded).items():
            for o in (p.occs if isinstance(p, Fastener) else [p.occ] + p.copies):
                out.append((o, num(list(mv))))
        return out

    def explode(self, moves):
        """Set how far each part and set of screws comes away in exploded pictures and drawings."""
        self.assemble()
        self.exploded = moves
        self.explode_id = self.cmd('explode.create', name='분해도', moves=[dict(occurrence=o, translate=m) for o, m in self.explode_moves(moves)])['view']
        return self

    def photo(self, name='제품사진', **kw):
        """A studio picture. turn, tilt (degrees), look 'paper'|'dark'|'warm', explode=True, cut={'y': 0}, flip=True (underside), hide=[part], colors={'몸체': '#…'}, frames=24 for a turntable."""
        from photo import photo
        if len(self.parts) > 1 or kw.get('explode') or kw.get('flip'):
            self.assembled = True                  # one part too becomes a component, so that it can be turned
            self.assemble()
        return photo(self, name, **kw)

    def export(self, part=None, step=True, stl=False, mf=False):
        """STEP of everything (or of one part); 3MF/STL of each part, lying on its print face."""
        stem = self.name.replace(' ', '_').replace('/', '-')
        out = []
        if step:
            out.append(self.out / f'{stem}.step')
            keep = [n for p in ([part] if part else self.parts + self.screws) if not getattr(p, 'reference', False) for n in self.placed(p)]
            self.cmd('file.export', path=str(out[-1]), **({} if len(keep) == len(self._names[1]) else {'bodies': keep}))
        for p in ([part] if part else [p for p in self.parts if not p.bought and not p.reference]):
            for on, ext in ((mf, '3mf'), (stl, 'stl')):
                if on:
                    if not getattr(p, 'printed', False):
                        p.print_face('-z')
                    f = self.out / f'{stem}_{p.name}.{ext}'.replace(' ', '_')
                    r = self.cmd('file.export', path=str(f), bodies=[self.world(p)], lay_on_print_faces=True)
                    for w in [w for w in r.get('warnings') or [] if 'for information only' not in w]:
                        self.say(f'{p.name}: {w}')
                    out.append(f)
        for f in out:
            print(f)
        return out


    # -- received files
    @classmethod
    def open(cls, path, name=None, material=None, **kw):
        """Open STEP, IGES, STL, 3MF, OBJ, FreeCAD, Rhino, Creo or a SolidCraft file; its bodies become d.parts, ready for hole(), box(), …"""
        path = Path(path).resolve()
        if path.suffix.lower() in ('.sldprt', '.sldasm', '.f3d', '.f3z', '.ipt', '.iam', '.catpart', '.x_t', '.x_b', '.dwg', '.skp'):
            raise SolidCraftError(f'{path.name}: SolidCraft cannot read {path.suffix}. Ask the sender for a STEP file (.step): SolidWorks, Fusion and Inventor all export it.')
        own = path.suffix.lower() in ('.sc', '.solidcraft')
        d = cls(name or path.stem, open=str(path) if own else None, **kw)
        d.source, d.report, d.mesh = path, {}, path.suffix.lower() in ('.stl', '.3mf', '.obj')
        if not own:
            d.report = d.cmd('file.insert_mesh' if d.mesh else 'file.insert_step', path=str(path))
        tree = d.cmd('component.list')
        used = {}
        for b in d.cmd('inspect.measure')['bodies']:
            mat = material or (b['material'] if b.get('material') not in (None, 'Default') else None)
            if mat and mat not in MATERIALS:            # the file's own material: keep its density
                d.own_materials.setdefault(mat, (b['density_g_cm3'], '#a9adb1', .3, .5, mat))
            if not mat:
                mat = '재질 미확인'
                d.own_materials[mat] = (7.85, '#a9adb1', .3, .5, '재질 미확인')
            p = Part(d, b['name'], mat)
            p.body = True
            p.origin = b['name']                         # its name in the received file, also after name_ko()
            base, _, inside = b['name'].partition(' (')
            want = inside.rstrip(')').split('/') if inside else None      # 'Bolt (Frame:1/Bolt:2)': which placement
            for path, names, c in _placements(tree):
                if base in c['bodies'] and path not in used.get(base, []) and (want is None or names[-len(want):] == want):
                    used.setdefault(base, []).append(path)
                    p.comp, p.occ, p.path, p.beside = c['id'], path[-1], path, [n for n in c['bodies'] if n != base]
                    break
            d.parts.append(p)
            if material:
                d._dress(p)
        d.assembled = True
        return d

    def describe(self):
        """Print in plain Korean what the design holds: size, holes, walls, mass."""
        out = []
        src = getattr(self, 'source', None)
        if src:
            by = (self.report or {}).get('system')
            out.append(f'파일: {src.name}' + (f' (만든 프로그램: {by})' if by else ''))
            out += [f'  읽을 때 알림: {w if isinstance(w, str) else json.dumps(w, ensure_ascii=False)}' for w in (self.report or {}).get('warnings') or []]
        same = {}
        for p in self.parts:                              # 볼트 (…:2) is another placement of the same part
            m = p.measure()
            same.setdefault((p.name.split(' (')[0], round(m.get('volume_mm3') or 0, 1)), []).append((p, m))
        out.append(f'부품 {len(self.parts)}개' + (f', {len(same)}종류' if len(same) < len(self.parts) else ''))
        for (nm, _), ps in same.items():
            p, m = ps[0]
            s = p.size()
            out.append(f"■ {nm}{f' ×{len(ps)}' if len(ps) > 1 else ''}: 가로 {fmt(s[0])} × 세로 {fmt(s[1])} × 높이 {fmt(s[2])} mm")
            v = m.get('volume_mm3')
            if not m.get('closed') or not v:
                out.append('  속이 닫힌 입체가 아니다(면만 있거나 구멍 난 메쉬): 부피와 질량은 믿을 수 없다.')
            elif p.material == '재질 미확인':
                out.append(f'  부피 {v/1000:.1f} cm³. 재질 정보가 없다: 강이면 {v*7.85e-3:.0f} g, 알루미늄이면 {v*2.7e-3:.0f} g, ABS면 {v*1.05e-3:.0f} g')
            else:
                out.append(f"  부피 {v/1000:.1f} cm³, 질량 {m['mass_g']:.0f} g, 재질 {self.mat(p)[4]}")
            if getattr(self, 'mesh', False):
                out.append('  메쉬 파일에는 단위가 없어 mm로 보았다. 위 전체 크기가 실물과 맞는지 확인한다(인치로 만든 파일이면 25.4배가 되어야 한다).')
                out.append('  삼각형 메쉬 파일이라 구멍 지름과 살두께를 정확히 읽을 수 없다. 정밀하게 고치려면 STEP을 받거나, 잰 치수로 다시 그린다.')
                continue
            gs = p.holes()['groups']
            if not gs and src and src.suffix.lower() in ('.igs', '.iges'):
                out.append('  원통 구멍을 찾지 못했다. IGES는 구멍이 근사 곡면으로 오는 일이 많다. 가능하면 STEP을 받는다.')
            if gs:
                from sheet import hole_text
                out.append('  구멍: ' + ', '.join(hole_text(g, g['quantity']).replace('\n', ' + ') for g in gs))
            try:
                r = self.cmd('sheet.measure_body', body=self.world(p))
                if r['thickness_mm'] > 6:
                    raise SolidCraftError('a block, not a sheet')
                bend = ', '.join(dict.fromkeys(fmt(x) for x in r['bend_radii_mm']))
                out.append(f"  판금: 두께 {fmt(r['thickness_mm'])} mm, 굽힘 안쪽 R{bend}" if bend else f"  평판: 두께 {fmt(r['thickness_mm'])} mm" if min(s) < r['thickness_mm'] + .01 else f"  살두께가 고른 관·통: 살두께 {fmt(r['thickness_mm'])} mm")
            except SolidCraftError:
                t = self._thinnest(p)
                if t:
                    out.append(f"  가장 얇은 곳 {fmt(t[0])} mm (위치 {', '.join(fmt(x, 1) for x in t[1])})")
        print('\n'.join(out))
        return out

    def _thinnest(self, p, edge=1):
        try:
            r = self.cmd('inspect.thickness', edge_margin=edge)
            self.cmd('inspect.thickness', clear=True)
            t = next(b for b in r['bodies'] if b.get('body', b.get('name')) == self.world(p))['thinnest']
            return t['thickness'], t['point']
        except (SolidCraftError, StopIteration, KeyError, TypeError):
            return None

    # -- checks: advice, never a gate
    def check(self, gap=None, wall=None, overhang=True, bed=None):
        """Print what was looked at and what stands out: parts running into each other, screws without a hole, thin walls, overhangs.
        bed=(220, 220, 250): the printer's size, for parts that are printed."""
        out = []
        self.assemble()                                        # so that repeated parts are looked at too
        bodies = self.cmd('inspect.measure')['bodies']
        if len(bodies) > 1:
            r = self.cmd('inspect.interference', budget_s=50)
            bad, solid = [], {}
            for x in r['interferences']:
                a, b = (x[k] if isinstance(x[k], str) else x[k].get('name', str(x[k])) for k in ('a', 'b'))
                threads = self.screws + [p for p in self.parts if getattr(p, 'dia', None)]            # screws, and bought feet with a thread
                f, other = next(((f, o) for f in threads for n, o in ((a, b), (b, a)) if n in self.placed(f)), (None, None))
                if x.get('intent', 'unintended') != 'unintended':
                    continue
                if f and f.dia:
                    deep = sum(abs(w) * (q - p) for w, p, q in zip(f.way, x['bbox']['min'], x['bbox']['max']))
                    if x['volume_mm3'] < .66 * math.pi / 4 * f.dia ** 2 * deep:     # only the thread bites: there is a hole
                        continue
                    solid[(f.name, other.split(' (')[0])] = solid.get((f.name, other.split(' (')[0]), 0) + 1
                    continue
                bad.append(f"{a} ↔ {b} {x['volume_mm3']:.1f} mm³")
            out.append(f'간섭: 물체 {len(bodies)}개, 겹침 없음' if not bad and not solid else '간섭: ' + '; '.join(bad + [f'{f} {n}개가 {p}의 구멍 없는 살을 뚫는다(구멍을 먼저 낸다)' for (f, p), n in solid.items()]))
            if r.get('unchecked') or r.get('budget_exceeded') or r.get('truncated'):
                out.append(f"  확인하지 못한 짝 {len(r.get('unchecked') or [])}개")
            for f in self.screws:
                n = sum(len(self._fastened(f, o, bodies)) < 2 for o in f.at) if f.dia and f.length else 0
                if n:
                    out.append(f'{f.name}: {n}개는 두 부품을 잇지 않는다(물리는 부품이 하나뿐이거나 없다)')
            if gap:
                c = self.cmd('inspect.clearance', clearance=num(gap), ignore_thread_engagement=True)
                for n in c.get('near', []):
                    a, b = (n[k] if isinstance(n[k], str) else n[k].get('name') for k in ('a', 'b'))
                    g = n.get('distance_mm', n.get('gap_mm', 0))
                    if g > 1e-3 and not any(a.startswith(f.body) or b.startswith(f.body) for f in self.screws):
                        out.append(f'  틈 {fmt(g)} mm: {a} ↔ {b}')
        fine = []
        for p in self.parts:
            if p.sheetmetal or p.bought or p.reference or getattr(p, 'member', None):
                continue
            t = self._thinnest(p)
            want = num(wall) if wall else 1.2 if self.mat(p)[0] < 1.6 else 1.0
            if t and t[0] < want - 1e-6:
                out.append(f"{p.name}: 살이 얇다. 가장 얇은 곳 {fmt(t[0])} mm < {fmt(want)} mm (위치 {', '.join(fmt(x, 1) for x in t[1])})")
            elif t:
                fine.append(f'{p.name} {fmt(t[0])} mm')
            if not getattr(p, 'printed', False):
                continue
            n = self._down(p)
            if n is None:
                out.append(f"{p.name}: 출력면을 찾지 못해 오버행과 출력 크기를 보지 못했다. 모양을 다 만든 뒤 print_face()를 다시 부른다.")
                continue
            if overhang:
                r = self.cmd('inspect.overhang.report', body=self.world(p), direction=[-x for x in n], angle=45, angle_tolerance_deg=1)
                a = sum(x.get('area_mm2', 0) for x in r.get('faces', []))
                out.append(f'{p.name}: 45°보다 누운 면 {a:.0f} mm²' + (' (서포트 없이 출력 가능)' if a < 30 else ' → 서포트나 방향 변경을 검토. 폭 10 mm 이하로 양쪽이 받쳐진 면은 다리처럼 이어진다'))
            if bed:
                k = max(range(3), key=lambda i: abs(n[i]))
                size = p.size()
                foot, tall = sorted(x for i, x in enumerate(size) if i != k), size[k]
                room = sorted(bed[:2])
                if tall > (bed[2] if len(bed) > 2 else 1e9) or any(x > y for x, y in zip(foot, room)):
                    out.append(f"{p.name}: 놓은 크기 {fmt(foot[1], 1)} × {fmt(foot[0], 1)} × {fmt(tall, 1)} mm가 출력판 {' × '.join(fmt(x) for x in bed)} mm보다 크다. 나누는 법은 design-rules.md의 3D printing")
        if fine:
            out.append('가장 얇은 곳(충분함): ' + ', '.join(fine[:8]) + (f' 외 {len(fine) - 8}개' if len(fine) > 8 else ''))
        print('\n'.join(out or ['살펴볼 것이 없다(부품 하나, 판금은 살두께를 보지 않는다)']))
        return out

    def _down(self, p):
        """Outward normal of the face the part is printed on, or None when that face is gone."""
        f = next((f for f in self.cmd('body.print_faces')['bodies'] if f['body'] == self.world(p)), {})
        return p.down if f.get('status') == 'set' else None

    def _fastened(self, f, at, bodies):
        """Bodies whose material lies round the shank of a screw standing at `at`."""
        u = _unit([f.way[1], f.way[2], f.way[0]] if abs(f.way[0]) < .9 else [0, 1, 0])
        k = sum(a * b for a, b in zip(u, f.way))
        u = _unit([a - k * b for a, b in zip(u, f.way)])
        v = [f.way[1] * u[2] - f.way[2] * u[1], f.way[2] * u[0] - f.way[0] * u[2], f.way[0] * u[1] - f.way[1] * u[0]]
        n = max(6, int(f.length / 1.5))
        ring = [[at[i] + f.way[i] * f.length * (j + .5) / n + .8 * f.dia * (a * u[i] + b * v[i]) for i in range(3)] for j in range(n) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        own = {n for g in self.screws for n in self.placed(g)}
        out = []
        for b in bodies:
            lo, hi = b['bbox']['min'], b['bbox']['max']
            near = [q for q in ring if all(lo[i] <= q[i] <= hi[i] for i in range(3))]
            if near and b['name'] not in own and any(r['class'] == 'inside' for r in self.cmd('inspect.classify_points', body=b['name'], points=near[:256])['results']):
                out.append(b['name'])
        nut = any('nut' in g.kind and math.hypot(*_across(at, o, f.way)) < .1 for g in self.screws for o in g.at)
        return out + (['너트'] if nut and out else [])            # bolt and nut hold one part: that is a fastening too

    # -- what changed
    def changes(self, part, original=None):
        """Compare a part with the file it came from: list of {was, now, holes | box}."""
        from sheet import key
        c = Design(self.name + ' 변경도', self.org, self.by, self.checked, self.no, self.rev, self.date, self.out)
        c.own_materials = dict(self.own_materials)
        tmp = Path(tempfile.mkdtemp(prefix='sckit'))
        self.cmd('file.export', path=str(tmp / 'after.step'), bodies=[self.world(part)])
        src = Path(original or self.source).resolve()        # the same body as it was received, taken out on its own
        own = src.suffix.lower() in ('.sc', '.solidcraft')
        was = Session(src if own else None)
        try:
            if not own:
                was.cmd('file.insert_step', path=str(src))
            names = [x['name'] for x in was.cmd('inspect.measure', names_only=True)['bodies']]
            pick = part.origin if part.origin in names else part.name if part.name in names else names[0] if len(names) == 1 else None
            if pick is None:
                raise SolidCraftError(f'{src.name} has no body called {part.origin or part.name!r}; it holds {names}')
            was.cmd('file.export', path=str(tmp / 'before.step'), bodies=[pick])
        finally:
            was.close()
        ps = []
        for nm, f in (('변경 전', tmp / 'before.step'), ('변경 후', tmp / 'after.step')):
            r = c.cmd('file.insert_step', path=str(f))
            c.cmd('body.rename', body=r['created_bodies'][0], name=nm)
            p = Part(c, nm, part.material, finish=part.finish, color=part.color, qty=part.qty)
            p.body, p.comp, p.occ = True, r['component'], r['occurrence']
            c._dress(p)
            ps.append(p)
        shutil.rmtree(tmp, ignore_errors=True)
        a, b = ps
        cmp = c.cmd('inspect.compare', a=a.name, b=b.name, spacing=1, tolerance=.02, color={'only_in_a': '#c0392b', 'only_in_b': '#2e8b57'})
        HA, HB = a.holes(), part.holes()                  # the design still knows its threads, the STEP copy does not
        grp = lambda H, i: next(g for g in H['groups'] if i in g['holes'])
        from sheet import hole_text
        same = lambda h, k: abs(abs(sum(x * y for x, y in zip(h['axis'], k['axis']))) - 1) < 1e-3 and all(abs(x) < .1 for x in _across(h['center'], k['center'], h['axis']))
        out, eaten, gone, box = [], [], [], b.bbox()
        for j, h in enumerate(HB['holes']):
            g = grp(HB, j)
            i = next((i for i, k in enumerate(HA['holes']) if same(h, k)), None)
            if i is None:
                was = '없음'
            else:
                gone.append(i)
                was = hole_text(grp(HA, i)).replace('\n', ' + ')
            now = hole_text(g).replace('\n', ' + ')
            if was != now:
                r = max([g['diameter']] + [(g.get(x) or {}).get('diameter', 0) for x in ('counterbore', 'countersink')]) / 2
                out.append(dict(was=was, now=now, where=_from_sides(h['center'], h['axis'], box, h.get('through')) if i is None else '', holes=[dict(c=h['center'], r=r, **({'tap': float(g['thread'].split('x')[0].strip('M')) / 2} if g.get('thread') else {}))]))
                eaten.append(_hole_box(h, r))
        for i, k in enumerate(HA['holes']):
            if i not in gone:
                out.append(dict(was=hole_text(grp(HA, i)).replace('\n', ' + '), now='구멍 막음', holes=[dict(c=k['center'], r=grp(HA, i)['diameter'] / 2)]))
                eaten.append(_hole_box(k, grp(HA, i)['diameter'] / 2))
        for r in cmp['regions']:
            lo, hi = r['bbox']['min'], r['bbox']['max']
            near = [q for q in eaten if all(q[0][k] < hi[k] + .1 and lo[k] < q[1][k] + .1 for k in range(3))]
            told = near and all(min(q[0][k] for q in near) - .1 <= lo[k] and hi[k] <= max(q[1][k] for q in near) + .1 for k in range(3))
            if told or r['volume_mm3'] < .5:          # already listed as a hole
                continue
            add, sides = r['side'] == 'only_in_b', [(k, j) for k in range(3) for j in (0, 1)]
            pts = [[(hi if j else lo)[k] + (.05 if j else -.05) if i == k else lo[i] + (hi[i] - lo[i]) * f for i in range(3)] for k, j in sides for f in (.3, .5, .7)]
            air = [q['class'] == 'outside' for q in c.cmd('inspect.classify_points', body=a.name, points=pts)['results']]
            now, where, was = _cut_words(lo, hi, box, add, [q for n, q in enumerate(sides) if sum(air[3 * n:3 * n + 3]) > 1])
            out.append(dict(was=was, now=now, where=where, box=(lo, hi)))
        merged = []
        for x in out:
            m = next((m for m in merged if m['was'] == x['was'] and m['now'] == x['now'] and ('holes' in m) == ('holes' in x)), None)
            if m:
                m['n'] += 1
                m['where'] = ' / '.join(dict.fromkeys(q for q in (m['where'], x.get('where', '')) if q)) if m['n'] < 3 else ''      # more than two: the part drawing has their places
                if 'holes' in x:
                    m['holes'] += x['holes']
                else:
                    m['more'].append(x['box'])
            else:
                merged.append(dict(x, n=1, more=[]))
        for m in merged:
            if m['n'] > 1:
                m['was'] = m['was'] if 'holes' not in m or m['was'] == '없음' else f"{m['n']}×{m['was']}"
                m['now'] = f"{m['n']}×{m['now']}"
        self._pair = (c, a, b)
        return merged

    def change_drawing(self, part, why=(), names=None, original=None, views=('top', 'front', 'iso'), paper='A3', title=None):
        """Before/after sheet, the first page of the PDF that d.save() writes; add d.drawing(part) for the finished part behind it.
        why: reasons in the order d.changes(part) lists them; names: {1: '보강 리브 2개 …'} to say a change in your own words."""
        from sheet import Change
        ch = self.changes(part, original)
        for i, m in enumerate(ch, 1):
            m['why'] = why[i - 1] if i <= len(why) else ''
            if names and i in names:
                m['now'], m['where'] = names[i], m['where'] if m['where'] not in names[i] else ''
        c, a, b = self._pair
        c.advice = self.advice
        s = Change(c, title or f'{part.name} 변경도', part.no, paper, b, kind='change')
        s.build(a, b, ch, views)
        self.changed.append(c)
        for i, m in enumerate(ch, 1):
            print(f"({i}) {m['was']} → {m['now']}" + (f", {m['where']}" if m['where'] else '') + f"  {m['why']}")
        return s


SIDES = (('왼쪽', '오른쪽'), ('앞', '뒤'), ('바닥', '위'))


FACES = (('왼쪽 면', '오른쪽 면'), ('앞면', '뒷면'), ('바닥면', '윗면'))


def _from_sides(at, axis, box, through=True):
    """'바닥면, 왼쪽에서 20, 앞에서 24': the face a blind hole goes into and its place across its axis, from the nearer side of the part."""
    out = [FACES[k][axis[k] < 0] for k in range(3) if abs(axis[k]) > .99 and not through]
    for k in range(3):
        if abs(axis[k]) < .5:
            lo, hi = at[k] - box[0][k], box[1][k] - at[k]
            out.append(('좌우', '앞뒤', '위아래')[k] + ' 가운데' if abs(lo - hi) < .02 else f'{SIDES[k][0] if lo < hi else SIDES[k][1]}에서 {fmt(min(lo, hi))}')
    return ', '.join(out)


def _cut_words(lo, hi, box, add, open_):
    """open_: the sides (axis, 0 low | 1 high) where there was air before. (what it is with its size, where it lies, what was there before) of a piece of material added or taken away."""
    size = [y - x for x, y in zip(lo, hi)]
    name = lambda q: FACES[q[0]][q[1]]
    through = [k for k in range(3) if (k, 0) in open_ and (k, 1) in open_]
    place = lambda ks: ', '.join(f'{SIDES[k][0]}에서 {fmt(lo[k] - box[0][k])}' for k in ks if lo[k] - box[0][k] > .02 and not (k in through or abs(box[1][k] - hi[k]) < .02))
    if add:
        return f"살 붙임 {' × '.join(fmt(x, 1) for x in size)}", ', '.join(f'{SIDES[k][0]}에서 {fmt(lo[k] - box[0][k])}' for k in range(3) if lo[k] - box[0][k] > .02), '없음'
    if len(open_) == 1 or len(through) == 1 == len(open_) - 1:             # a pocket in one face, or an opening right through
        k = open_[0][0]
        a, b = (fmt(size[i]) for i in range(3) if i != k)
        what = f'관통 창 {a} × {b}' if through else f'포켓 {a} × {b}, 깊이 {fmt(size[k])}'
        return what, (name(open_[0]) + ', ' if not through else '') + place(i for i in range(3) if i != k), '막힌 면'
    if open_:
        return f"홈·단차 {' × '.join(fmt(x) for x in size)}", '·'.join(name(q) for q in open_) + (', ' + place(range(3)) if place(range(3)) else ''), '막힌 살'
    return f"깎아냄 {' × '.join(fmt(x) for x in size)}", place(range(3)), '막힌 살'


def _placements(tree):
    """(path of occurrence ids, their names, component) of everything placed in a design, at any depth."""
    by = {c['id']: c for c in tree['components']}

    def walk(c, path, names):
        for o in c['children']:
            q, m, k = path + [o['id']], names + [o['name']], by[o['component']]
            yield q, m, k
            yield from walk(k, q, m)
    return list(walk(tree['components'][0], [], []))


def _join(pages, pdf):
    """One PDF out of several; the tools are on the ClawPod image."""
    for tool in (['qpdf', '--empty', '--pages', *map(str, pages), '--', str(pdf)], ['pdfunite', *map(str, pages), str(pdf)]):
        if shutil.which(tool[0]) and subprocess.run(tool, capture_output=True).returncode in (0, 3) and pdf.exists():
            return [pdf]
    out = []
    for i, p in enumerate(pages, 1):
        out.append(pdf.with_name(f'{pdf.stem}{i}.pdf'))
        shutil.copy(p, out[-1])
    return out


def _hole_box(h, r):
    """Box round a drilled hole: (low corner, high corner)."""
    end = [c + a * h['depth'] for c, a in zip(h['center'], h['axis'])]
    side = [r * math.sqrt(max(0, 1 - a * a)) for a in h['axis']]
    return [min(x, y) - q for x, y, q in zip(h['center'], end, side)], [max(x, y) + q for x, y, q in zip(h['center'], end, side)]


def _across(p, q, axis):
    """The part of q - p square to the axis."""
    d = [b - a for a, b in zip(p, q)]
    k = sum(a * b for a, b in zip(d, axis))
    return [a - k * b for a, b in zip(d, axis)]


class Fastener:
    def __init__(self, d, kind, size, length, at, way, color, name):
        self.d, self.kind, self.size, self.length, self.color = d, kind, size, num(length) if length else None, color
        self.at, self.way = num([list(p) for p in at]), _axis(way)
        m = re.match(r'M?(\d+(?:\.\d+)?)', str(size))
        self.dia = float(m[1]) if m and ('screw' in kind or 'bolt' in kind) else None       # a pin, a bearing or a nut is judged like any part
        out = [-x for x in self.way]
        r = d.cmd('parts.insert', family=kind, size=size, **({'length': length} if length else {}), point=num(list(at[0])), direction=out)
        self.comp, self.occs = r['component'], [r['occurrence']]
        std = d.cmd('assembly.bom')['rows']
        row = next(x for x in std if self.comp in x['components'])
        self.standard = row['part_number'].split(' M')[0]
        self.name = name or f"{PARTS_KO.get(kind, kind)} {size}" + (f'×{fmt(self.length)}' if length else '')
        self.body = next(b['name'] for b in reversed(d.cmd('inspect.measure', names_only=True)['bodies']))
        d.cmd('body.rename', body=self.body, name=self.name)
        self.body = self.name
        d.cmd('component.rename', component=self.comp, name=self.name)
        d.cmd('component.metadata.set', component=self.comp, material=self.standard, description='구매품', bom_type='purchased')
        for p in at[1:]:
            o = d.cmd('occurrence.copy', component=self.comp, in_place=True, translate=[b - a for a, b in zip(num(list(at[0])), num(list(p)))])
            self.occs.append(o.get('occurrence', o.get('id')))
        d.screws.append(self)

    def paths(self):
        return [[o] for o in self.occs]

    def mass(self):
        return self.d.cmd('inspect.measure', bodies=[self.body])['bodies'][0]['mass_g']
