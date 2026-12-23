"""Frames and wheels: tube, pipe, angle and flat bar by their section name, the cut list, casters and levelling feet as bought parts."""
import re

from sckit import AX, SolidCraftError, circle, fmt, num, rect


def parse(section):
    """'□40×40×2' | '□60×30×2' | 'Ø31.8×2' | 'L40×40×3' | 'FB50×6' -> (kind, sizes)."""
    m = re.match(r'\s*(□|Ø|ø|L|FB|SQ|RHS|CHS)\s*([\d.×xX* ]+)', section)
    n = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', m[2])] if m else []
    kind = {'SQ': '□', 'RHS': '□', 'ø': 'Ø', 'CHS': 'Ø'}.get(m[1], m[1]) if m else ''
    if kind == '□' and len(n) == 2:                         # □40×2: a square tube
        n = [n[0], *n]
    if len(n) != {'□': 3, 'Ø': 2, 'L': 3, 'FB': 2}.get(kind):
        raise SolidCraftError(f"section {section!r}: write '□40×40×2', '□60×30×2', 'Ø31.8×2', 'L40×40×3' or 'FB50×6'")
    return kind, n


def name_of(kind, n):
    return kind + '×'.join(fmt(x) for x in n)


def member(d, name, section, length, at, axis='x', mitre=(None, None), turn=0, material=None, **kw):
    """One length of tube or bar; `at` is the middle of its section at the start end. The first section size lies along the first cross axis
    (y for axis x, x for y and z); turn=90 swaps them. mitre=('+z', None): 45° cut at the start, the +z side stays the long one."""
    kind, n = parse(section)
    if turn and kind in ('□', 'L', 'FB'):
        n = [n[1], n[0], *n[2:]]
    plane = {'x': 'yz', 'y': 'xz', 'z': 'xy'}[axis]
    a = AX[axis]
    c = [x for i, x in enumerate(at) if i != a]
    if kind == '□':
        w, h, t = n
        outer, holes = rect(w, h, 2 * t, c), [rect(w - 2 * t, h - 2 * t, t, c)]
    elif kind == 'Ø':
        outer, holes = circle(n[0], c), [circle(n[0] - 2 * n[1], c)]
    elif kind == 'FB':
        outer, holes = rect(n[0], n[1], 0, c), []
    else:
        w, h, t = n
        x, y = c[0] - w / 2, c[1] - h / 2
        outer, holes = [(x, y), (x + w, y), (x + w, y + t), (x + t, y + t, t), (x + t, y + h), (x, y + h)], []
    said = name_of(kind, parse(section)[1])
    p = d.part(name, material or 'SPSR400', process=f'{said}  L={fmt(num(length))}', **kw)
    p.extrude(outer, length, at=at[a], on=plane, holes=holes)
    size = [n[0], n[0]] if kind == 'Ø' else [n[0], n[1]]
    ends = []
    for end, side in enumerate(mitre):
        if not side:
            ends.append('직각')
            continue
        b, sg = AX[side[-1]], -1 if side[0] == '-' else 1
        cross = [i for i in range(3) if i != a]
        s = size[cross.index(b)]
        o = next(i for i in cross if i != b)
        on, k = next((q, i) for q, i in (('xy', 2), ('xz', 1), ('yz', 0)) if i == o)
        start = at[a] + length * end
        into = -1 if end else 1
        mid = at[b]
        tri = [(start - into, mid - sg * (s / 2 + 1)), (start + into * (s + 1), mid - sg * (s / 2 + 1)), (start - into, mid + sg * (s / 2 + 1))]
        first = [i for i in range(3) if i != o]
        pts = [q if first[0] == a else q[::-1] for q in tri]
        p.extrude(pts, 2 * max(size) + 4, at=at[o] - max(size) - 2, on=on, cut=True)
        ends.append('45°')
    p.member = dict(section=said, length=length, ends=ends[0] if ends[0] == ends[1] else ' / '.join(ends))
    return p


def caster(d, name, at, wheel=125, height=158, width=32, plate=(95, 65), holes=(75, 55, 9), offset=None, brake=False, mass=None, no='', color='#8f949a'):
    """A bought swivel caster hanging from `at` (x, y, underside of the frame's plate). height: mounting height from the floor to that face, off the maker's sheet."""
    x, y, top = at
    off = wheel * .3 if offset is None else offset
    kw = dict(no=no, bought=True, color=color, process=f'Ø{fmt(num(wheel))} 바퀴, 장착 높이 {fmt(num(height))}' + (', 스토퍼' if brake else ''))
    p = d.part(name, 'SS275', **kw)
    p.box(plate[0], plate[1], 4, at=(x, y, top - 4), r=4)
    p.hole([(x + i * holes[0] / 2, y + j * holes[1] / 2) for i in (-1, 1) for j in (-1, 1)], holes[2], z=top)
    p.cyl(min(plate) * .75, 12, at=(x, y, top - 4), axis='-z')
    axle = top - height + wheel / 2
    for s in (-1, 1):
        p.extrude([(x - 22, top - 14), (x + 22, top - 14), (x + off + 12, axle - 10, 6), (x + off - 12, axle - 10, 6)], 4, at=y + s * (width / 2 + 5) - 2, on='xz')
    p.cyl(12, width + 16, at=(x + off, y - width / 2 - 8, axle), axis='y')
    p.cyl(wheel, width, at=(x + off, y - width / 2, axle), axis='y')
    if brake:
        p.box(34, width + 14, 5, at=(x + off + wheel * .42, y, axle + wheel * .3))
        p.box(wheel * .5, 5, 5, at=(x + off + wheel * .2, y + width / 2 + 5, axle + wheel * .3))
    return weigh(d, p, mass)


def foot(d, name, at, height=40, base=50, thread='M10', mass=None, no='', color='#3a3d40'):
    """A bought levelling foot under `at` (x, y, underside of the frame): the disc stands `height` lower, the thread goes 25 mm up."""
    x, y, top = at
    p = d.part(name, 'SS275', no=no, bought=True, color=color, process=f'{thread}, 받침 Ø{fmt(num(base))}, 높이 {fmt(num(height))}')
    p.cyl(base, 10, at=(x, y, top - height))
    p.dia, p.way = float(thread.strip('M')), [0, 0, 1.0]
    p.cyl(p.dia, height + 15, at=(x, y, top - height + 10))
    return weigh(d, p, mass)


def weigh(d, p, mass):
    p.stock = '구매품'
    if mass is not None:
        p.grams = num(mass)
    else:
        d.say(f'{p.name}: no mass= given, so the total counts the simplified solid shape ({p.mass():.0f} g each); take the mass from the maker')
    return p


def cut_rows(d, parts=None):
    """[no, name, section, material, length, ends, quantity, metres] of every member, longest first within a section."""
    ms = [p for p in parts or d.parts if getattr(p, 'member', None)]
    order = list(dict.fromkeys(p.member['section'] for p in ms))
    out = []
    for p in sorted(ms, key=lambda p: (order.index(p.member['section']), -num(p.member['length']))):
        n, l = 1 + len(p.repeats or p.copies), num(p.member['length'])
        out.append([p.no, p.name, p.member['section'], d.mat(p)[4].split(' (')[0], l, p.member['ends'], n, l * n / 1000])
    return out


def totals(rows, d, parts=None):
    """[section, material, metres, kg] per section."""
    out = {}
    for no, name, sec, mat, l, ends, n, m in rows:
        p = next(p for p in d.parts if p.name == name and getattr(p, 'member', None))
        t = out.setdefault((sec, mat), [0.0, 0.0])
        t[0] += m
        t[1] += p.mass() * n / 1000
    return [[sec, mat, m, kg] for (sec, mat), (m, kg) in out.items()]
