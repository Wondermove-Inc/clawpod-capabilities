"""Charts of the 한글 kit as SVG (1 unit = 1 pt). Values may be negative, zero or None (drawn as a gap)."""
import math
from decimal import Decimal
from html import escape

INK, GRAY, GRID, ZERO, BAD = '#22262B', '#5F6368', '#E3E6EA', '#8A9099', '#B3261E'


def em(text):
    return sum(1 if ord(c) > 0x2E7F else 0.32 if c in ' .,:;|!()' else 0.58 for c in str(text))


def num(v, fmt=None):
    """1234.5 -> '1,234.5'. Decimals are kept as given; float noise, exponents and the .0 of large whole numbers are not shown."""
    if callable(fmt):
        return fmt(v)
    if fmt:
        return fmt.format(v)
    if isinstance(v, int) or (float(v).is_integer() and abs(v) >= 1000):
        return f'{int(v):,}'
    d = Decimal(repr(float(v)))
    if -d.as_tuple().exponent > 6:
        d = Decimal(repr(round(v, 6))) if abs(v) >= 1e-4 else Decimal(f'{v:.3g}')
    return f'{d + 0:,f}'


def wrap(text, width, size):
    """Break a label at spaces so that it fits; long words are left whole."""
    out, line = [], ''
    for word in str(text).split():
        if line and em(line + ' ' + word) * size > width:
            out.append(line)
            line = word
        else:
            line = f'{line} {word}'.strip()
    return out + [line]


def label(x, y, s, size=9, color=INK, anchor='middle', bold=False):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{" font-weight=" + chr(34) + "700" + chr(34) if bold else ""}>{escape(str(s))}</text>'


def lines(x, y, rows, size=9, **kw):
    return ''.join(label(x, y + i * size * 1.25, r, size, **kw) for i, r in enumerate(rows))


def rect(x, y, w, h, color):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" fill="{color}"/>'


def rule(x1, y1, x2, y2, color=GRID, w=0.6, dash=''):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{w}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>'


def page(p, w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}" height="{h:.1f}" viewBox="0 0 {w:.1f} {h:.1f}" '
            f'font-family="{p["font"]}, sans-serif">{body}</svg>')


def ticks(lo, hi, n=4):
    span = (hi - lo) or 1
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw * 0.999)
    a, b = math.floor(lo / step + 1e-9), math.ceil(hi / step - 1e-9)
    vals = [round(i * step, 10) for i in range(a, b + 1)]
    return [int(v) if float(v).is_integer() else v for v in vals]


def _pt(w, h):
    return w * 72 / 25.4, h * 72 / 25.4


def _legend(names, colors, x, y=8):
    out = ''
    for n, c in zip(names, colors):
        out += rect(x, y - 6.5, 8, 7, c) + label(x + 11, y, n, 9, anchor='start')
        x += 11 + em(n) * 9 + 14
    return out


def column(p, w, h, cats, values, series, highlight, target, fmt):
    w, h = _pt(w, h)
    series = series or [dict(name='', values=values)]
    ac, mid = '#' + p['accent'], '#' + p['mid']
    many = len(series) > 1
    colors = [ac, mid, '#B9BEC5', '#7C838C'][:len(series)] if many else [ac if highlight is None else '#B4BCC6']
    on = set() if highlight is None else {highlight} if isinstance(highlight, int) else set(highlight)
    flat = [v for s in series for v in s['values'] if v is not None] + ([target['value']] if target else [])
    if not flat:
        return page(p, w, h, label(w / 2, h / 2, '값 없음', color=GRAY))
    lo, hi = min(0, min(flat)), max(0, max(flat))
    slot = w / len(cats)
    names = [wrap(c, slot - 4, 9) for c in cats]
    bottom = max(map(len, names)) * 11.3 + 5
    top = 12 + (14 if many else 0)
    low = 12 if lo < 0 else 0
    right = em(f"{target['name']} {num(target['value'], fmt)}") * 9 + 6 if target else 0
    slot = (w - right) / len(cats)
    y = lambda v: top + (hi - v) / ((hi - lo) or 1) * (h - top - bottom - low)
    out = _legend([s['name'] for s in series], colors, 0) if many else ''
    bw = min(slot * (0.76 if many else 0.6), 54) / len(series)
    size = min(9, max(6.5, bw * 1.15 / max(max(em(num(v, fmt)) for v in flat), 1) * (1 if many else 1.5)))
    for i in range(len(cats)):
        x0 = slot * i + (slot - bw * len(series)) / 2
        for j, s in enumerate(series):
            v = s['values'][i] if i < len(s['values']) else None
            x = x0 + bw * j
            if v is None:
                out += label(x + bw / 2, y(0) - 3, '–', 9, GRAY)
                continue
            c = ac if i in on and not many else colors[j]
            out += rect(x + (0.6 if many else 0), min(y(v), y(0)), bw - (1.2 if many else 0), abs(y(v) - y(0)), c)
            out += label(x + bw / 2, y(v) - 3.5 if v >= 0 else y(v) + size + 1.5, num(v, fmt), round(size, 1),
                         INK if not on or i in on else GRAY, bold=(i in on or not on) and j == 0)
        out += lines(slot * i + slot / 2, h - bottom + 13, names[i], bold=i in on)
    out += rule(0, y(0), w - right, y(0), ZERO, 0.8)
    if target:
        ty = y(target['value'])
        out += rule(0, ty, w - right + 2, ty, BAD, 1, '4 3') + label(w - right + 5, ty + 3, f"{target['name']} {num(target['value'], fmt)}", 9, BAD, 'start', True)
    return page(p, w, h, out)


def bar(p, w, h, cats, values, highlight, fmt):
    w, h = _pt(w, h)
    on = set() if highlight is None else {highlight} if isinstance(highlight, int) else set(highlight)
    left = min(max(em(c) * 9 for c in cats) + 8, w * 0.4)
    names = [wrap(c, left - 8, 9) for c in cats]
    vals = [v for v in values if v is not None]
    if not vals:
        return page(p, w, h, label(w / 2, h / 2, '값 없음', color=GRAY))
    lo, hi = min(0, min(vals)), max(0, max(vals))
    pad = max(em(num(v, fmt)) for v in vals) * 9 + 8
    a, b = left + (pad if lo < 0 else 0), w - pad
    x = lambda v: a + (v - lo) / ((hi - lo) or 1) * (b - a)
    slot = h / len(cats)
    th = min(slot * 0.62, 24)
    out = ''
    for i, v in enumerate(values):
        cy = slot * i + slot / 2
        out += lines(left - 8, cy + 3.2 - (len(names[i]) - 1) * 5.6, names[i], anchor='end', bold=i in on)
        if v is None:
            out += label(x(0) + 5, cy + 3.2, '–', 9, GRAY, 'start')
            continue
        c = '#' + p['accent'] if i in on or not on else '#B4BCC6'
        out += rect(min(x(v), x(0)), cy - th / 2, abs(x(v) - x(0)), th, c)
        out += label(x(v) + (5 if v >= 0 else -5), cy + 3.2, num(v, fmt), 9, INK if i in on or not on else GRAY, 'start' if v >= 0 else 'end', i in on or not on)
    return page(p, w, h, out + rule(x(0), 0, x(0), h, ZERO, 0.8))


def line(p, w, h, cats, series, target, fmt, zero):
    w, h = _pt(w, h)
    flat = [v for s in series for v in s['values'] if v is not None] + ([target['value']] if target else [])
    if not flat:
        return page(p, w, h, label(w / 2, h / 2, '값 없음', color=GRAY))
    lo, hi = min(flat), max(flat)
    if zero or lo < 0 < hi or (0 <= lo < (hi - lo) * 0.6):
        lo, hi = min(lo, 0), max(hi, 0)
    tk = ticks(lo, hi if hi > lo else lo + 1)
    lo, hi = tk[0], tk[-1]
    strong = next((i for i, s in enumerate(series) if s.get('strong')), 0)
    left = max(em(num(v, fmt)) for v in tk) * 8.5 + 7
    ends = []
    for i, s in enumerate(series):
        last = next((j for j in range(len(s['values']) - 1, -1, -1) if s['values'][j] is not None), None)
        if last is not None:
            ends.append([i, last, f"{s['name']} {num(s['values'][last], fmt)}"])
    tail = [e[2] for e in ends] + ([f"{target['name']} {num(target['value'], fmt)}"] if target else [])
    right = min(max(em(t) for t in tail) * 9 + 10, w * 0.32)
    step = (w - left - right) / max(len(cats) - 1, 1)
    names, small = [wrap(c, step - 3, 9) for c in cats], 9
    widest = max(em(row) for rows in names for row in rows)
    if widest * 9 > step - 1:  # words wider than their place: smaller, then only every second (third ...) name
        small = max(7, (step - 2) / widest)
    every = max(1, math.ceil(widest * small * 1.05 / max(step, 1)))
    if every > 1:
        names, small = [[str(c)] for c in cats], 9
        every = max(1, math.ceil(max(em(c) for c in cats) * 9 * 1.1 / max(step, 1)))
        print(f'NOTE: the line chart names every {every}. point of {len(cats)}; shorten the names or make the figure wider to show all')
    half = lambda rows: max(map(em, rows)) * small / 2 + 1  # the first and last names stay inside the picture
    left, right = max(left, half(names[0])), max(right, half(names[-1]))
    step = (w - left - right) / max(len(cats) - 1, 1)
    bottom, top = max(map(len, names)) * small * 1.25 + 7, 12
    x = lambda i: left + (step * i if len(cats) > 1 else (w - left - right) / 2)
    y = lambda v: top + (hi - v) / ((hi - lo) or 1) * (h - top - bottom)
    out = ''.join(rule(left, y(v), w - right, y(v), ZERO if v == 0 else GRID, 0.8 if v == 0 else 0.6) + label(left - 6, y(v) + 3, num(v, fmt), 8.5, GRAY, 'end') for v in tk)
    for i, c in enumerate(cats):
        if (len(cats) - 1 - i) % every == 0:
            out += lines(x(i), h - bottom + small + 5, names[i], small)
    marks = []
    if target:
        out += rule(left, y(target['value']), w - right, y(target['value']), BAD, 1, '4 3')
        marks.append([y(target['value']), tail[-1], BAD, True])
    others = ['#' + p['mid'], '#9AA0A6', '#C2C7CD']
    order = [i for i in range(len(series)) if i != strong] + [strong]
    color = {strong: '#' + p['accent'], **{i: others[k % 3] for k, i in enumerate(order[:-1])}}
    for i in order:
        run, parts = [], []
        for j, v in enumerate(series[i]['values'] + [None]):
            if v is None:
                if run:
                    parts.append(run)
                run = []
            else:
                run.append(f'{x(j):.1f},{y(v):.1f}')
        for r in parts:
            if len(r) == 1:
                cx, cy = r[0].split(',')
                out += f'<circle cx="{cx}" cy="{cy}" r="2.2" fill="{color[i]}"/>'
            else:
                out += f'<polyline points="{" ".join(r)}" fill="none" stroke="{color[i]}" stroke-width="{2.4 if i == strong else 1.5}" stroke-linejoin="round" stroke-linecap="round"/>'
    for i, last, text in ends:
        v = series[i]['values'][last]
        out += f'<circle cx="{x(last):.1f}" cy="{y(v):.1f}" r="{3 if i == strong else 2}" fill="{color[i]}"/>'
        marks.append([y(v), text, color[i] if i == strong else GRAY, i == strong])
    marks.sort()
    for a, b in zip(marks, marks[1:]):  # end labels keep a line's distance
        b[0] = max(b[0], a[0] + 11.5)
    if marks:
        over = marks[-1][0] - (h - bottom)
        if over > 0:
            marks[-1][0] -= over
            for a, b in zip(marks[-2::-1], marks[:0:-1]):
                a[0] = min(a[0], b[0] - 11.5)
    for yy, text, c, bold in marks:
        out += lines(w - right + 7, yy + 3, wrap(text, right - 6, 9), color=c, anchor='start', bold=bold)
    return page(p, w, h, out)


def stack(p, w, h, cats, series, percent, fmt):
    """Horizontal stacked bars; percent draws shares, the labels stay the values given."""
    w, h = _pt(w, h)
    colors = ['#' + p['accent'], '#' + p['mid'], '#C9CED4', '#9AA0A6', '#E3E6EA']
    left = min(max(em(c) * 9 for c in cats) + 8, w * 0.35)
    names = [wrap(c, left - 8, 9) for c in cats]
    top, sums = 18, [sum(abs(s['values'][i] or 0) for s in series) for i in range(len(cats))]
    longest = max(sums) or 1
    slot = (h - top) / len(cats)
    th = min(slot * 0.62, 26)
    out = _legend([s['name'] for s in series], colors, left)
    for i in range(len(cats)):
        cy, x = top + slot * i + slot / 2, left
        out += lines(left - 8, cy + 3.2 - (len(names[i]) - 1) * 5.6, names[i], anchor='end')
        for j, s in enumerate(series):
            v = s['values'][i]
            if not v:
                continue
            seg = abs(v) / ((sums[i] if percent else longest) or 1) * (w - left)
            out += rect(x, cy - th / 2, seg - 0.8, th, colors[j % len(colors)])
            text = num(v, fmt)
            if em(text) * 9 + 4 < seg:
                out += label(x + seg / 2, cy + 3.2, text, 9, '#FFFFFF' if j % len(colors) == 0 else INK, bold=j == 0)
            x += seg
    return page(p, w, h, out)


def waterfall(p, w, h, cats, values, fmt):
    """values: start, changes, None for each running total."""
    w, h = _pt(w, h)
    run, bars = 0, []
    for i, v in enumerate(values):
        if v is None or i == 0:
            run = run if v is None else v
            bars.append((0, run, True))
        else:
            bars.append((run, run + v, False))
            run += v
    lo, hi = min(0, *(min(a, b) for a, b, _ in bars)), max(0, *(max(a, b) for a, b, _ in bars))
    slot = w / len(cats)
    names = [wrap(c, slot - 4, 9) for c in cats]
    bottom = max(map(len, names)) * 11.3 + 5 + (10 if lo < 0 else 0)
    y = lambda v: 14 + (hi - v) / ((hi - lo) or 1) * (h - 14 - bottom)
    out, bw = '', min(slot * 0.62, 54)
    for i, (a, b, tot) in enumerate(bars):
        x, up = slot * i + (slot - bw) / 2, b >= a
        out += rect(x, y(max(a, b)), bw, abs(y(a) - y(b)), '#' + p['accent'] if tot else '#' + p['mid'] if up else '#9AA0A6')
        d = round(b - a, 10)
        text = num(int(b) if float(b).is_integer() else round(b, 6), fmt) if tot else ('+' if d > 0 else '') + num(int(d) if float(d).is_integer() else d, fmt)
        below = tot and b < 0
        out += label(x + bw / 2, y(min(a, b)) + 10.5 if below else y(max(a, b)) - 4, text, 9, bold=tot)
        if i + 1 < len(bars):
            out += rule(x + bw, y(b), x + slot, y(b), ZERO, 0.6)
        out += lines(slot * i + slot / 2, h - (max(map(len, names)) * 11.3 + 5) + 13, names[i], bold=tot)
    return page(p, w, h, out + rule(0, y(0), w, y(0), ZERO, 0.8))
