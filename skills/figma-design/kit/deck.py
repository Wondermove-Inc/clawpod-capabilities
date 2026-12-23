"""Slides: 1920 x 1080 frames on the same themes, one command for PDF, PNG, clickable HTML, notes, .figcraft and .fig.

A deck starts from one picture taken from its subject. Write it as a motif function and pass it in; the page indicator, section
openers, cover and chart marks draw it:

    def candle(d, w, h, t):                 # t from 0 to 1: how far the talk (or a value) has come
        return d.free(w, h, d.rect(w * .4, h * .9 * (1 - t), 'art3').at(w * .3, h * (.1 + .9 * t)), d.oval(w * .1, fill='accent').at(w * .45, h * .9 * t))
    d = Deck('gallery', name='...', motif=candle)

The slide methods below are layout skeletons: spacing, type and data drawing. Every one takes art (a layer, or a function (d, w, h) that
draws into the space it is given), extra=[layers.at(x, y)] placed freely, bg, mode, notes and minutes. d.slide(...) is an empty stage."""
import contextlib
import html as _html
import json
import re
import subprocess
from pathlib import Path

from core import N, rows as line_count, width
from parts import plain

W, H, MX, MY = 1920, 1080, 120, 96          # slide size and safe margins
FOOT = 1004                                 # top of the footer line; content stays above 960
ON = {'brand': 'onBrand', 'accent': 'onAccent', 'inverse': 'onInverse', 'art3': None, 'art4': 'art5', 'art6': None}


def short(s, n=22):
    """A frame name from a headline: whole words, one line."""
    out = ''
    for word in re.sub(r'[/:.,]+(?=\s|$)', '', s.replace('\n', ' ')).split():
        if out and len(out) + len(word) >= n:
            break
        out = f'{out} {word}'.strip()
    return out or '슬라이드'


def _all(n):
    yield n
    for c in n.kids:
        yield from _all(c)


def make(Kit):
    """Deck extends Kit, which figkit.py assembles."""
    class Deck(Kit):
        def __init__(self, theme='gallery', name='', motif=None, footer=None, master=None, **o):
            """motif(d, w, h, t): see above. footer: the short text at the bottom left (default: name). master(d, info): replaces the default footer; info has number, total, section, ink; return layers placed with .at()."""
            super().__init__(theme, name, platform='slides', **o)
            self.motif, self.footer, self.master = motif, name if footer is None else footer, master
            self.slides, self._section = [], None
            self.page('슬라이드', '#D9DBDE')

        # ------------------------------------------------ stage
        def slide(self, name, *kids, bg='canvas', mode=None, section=None, notes=None, minutes=None, master=True, extra=(), ink=None):
            """An empty 1920 x 1080 stage: place anything with .at(x, y). section stays until the next one is given. notes: what to say. minutes: how long. ink: text colour of the footer when the ground is a picture."""
            self._section = section if section is not None else self._section
            n = self.free(W, H, *kids, *extra, fill=bg, clip=True, name=name)
            n.info = dict(section=self._section, notes=notes, minutes=minutes, master=master, ink=ink or self.ink_on(bg))
            self.slides.append(n)
            n.mode, n.fit = mode or self.mode, None
            return n

        def ink_on(self, bg):
            """The text colour for a ground."""
            if bg in ('canvas', 'surface', 'sunken') or str(bg).endswith('Soft'):
                return 'ink'
            return ON.get(bg) or self._on(bg)

        def _art(self, art, w, h):
            return art(self, w, h) if callable(art) else art

        def head(self, title, sub=None, kicker=None, ink='ink', w=1500, role='h1', size=None):
            """A headline that states the point (two lines at most), with an optional sentence under it."""
            soft = 'ink2' if ink == 'ink' else ink
            return self.col(self.text(kicker, 'label', 'accentText' if ink == 'ink' else ink, weight='bold', name='말머리') if kicker else None, self.text(title, role, ink, size=size, name='제목'), self.text(sub, 'body', soft, size=32, name='보조 문장') if sub else None, w=w, gap=16, name='제목 묶음')

        def _top(self, title, sub=None, ink='ink', w=1680, least=290, gap=72, size=68):
            """The headline and the y under it. A headline of more than two lines gets smaller."""
            while size > 44 and line_count(title, size, w) > 2:
                size -= 6
            return self.head(title, sub, ink=ink, w=w, size=size).at(MX, MY), self._under(title, sub, w, least, gap, size)

        def _under(self, title, sub=None, w=1500, least=290, gap=72, size=68):
            """The y where content may start: clear of a headline that wraps, and never pressed against it."""
            y = MY + line_count(title, size, w) * size * 1.24 + (16 + line_count(sub, 32, w) * 32 * 1.55 if sub else 0) + gap
            return round(min(max(least, y), 560))

        def _pages(self, items, most):
            """Lists that do not fit are continued on the next slide instead of being squeezed: [(items, 'suffix'), ...]."""
            items = list(items)
            if len(items) <= most:
                return [(items, '')]
            n = -(-len(items) // most)
            per = -(-len(items) // n)
            return [(items[i * per:(i + 1) * per], f' ({i + 1}/{n})') for i in range(n)]

        def source(self, s, ink='ink2'):
            return self.text(s, 'caption', ink, name='출처', w=1560, lines=1).at(MX, 940) if s else None

        # ------------------------------------------------ skeletons
        def cover(self, title, sub=None, art=None, look='split', kind=None, meta=None, bg='canvas', size=None, ink=None, share=.5, **o):
            """look: split (words left, art right to the edge) | full (art fills the slide, words over its calm side) | low (art above, words under it) | type (the title itself fills the width)."""
            ink = ink or self.ink_on(bg)
            longest, share = max(len(x) for x in title.split('\n')), share if art else .05
            room = {'split': W * (1 - share) - MX - 40, 'full': 1500, 'low': 1680, 'type': 1680}[look]
            size = size or max(76, min({'split': 132, 'full': 150, 'low': 112, 'type': 300}[look], round(room / max(1, longest) * 1.08)))
            words = [self.text(kind, 'label', ink, weight='bold', name='종류') if kind else None, self.text(title, 'display', ink, size=size, name='제목', w=round(room)), self.text(sub, 'body', ink, size=36, w=round(min(room, 1100)), name='부제') if sub else None]
            foot = self.text(meta, 'label', ink, name='날짜와 발표자') if meta else None
            if look == 'split':
                aw = round(W * share)
                kids = [self._art(art, aw, H).at(W - aw, 0) if art else None, self.col(words, self.spacer(), foot, w=round(room), h=H - MY * 2, gap=28, name='표지 글').at(MX, MY)]
            elif look == 'full':
                kids = [self._art(art, W, H).at(0, 0) if art else None, self.col(self.spacer(), words, foot, w=1500, h=H - MY * 2, gap=28, name='표지 글').at(MX, MY)]
            elif look == 'low':
                kids = [self._art(art, W, 560).at(0, 0) if art else None, self.col(words, w=1300, gap=20, name='표지 글').at(MX, 630), foot.set(w=460, textAlign='right').at(W - MX - 460, 950) if foot else None]
            else:
                kids = [self._art(art, W, H).at(0, 0) if art else None, self.col(words[0], words[1], self.spacer(), self.row(words[2] or self.spacer(), foot, gap=40, align='max', justify='spaceBetween'), w=1680, h=H - MY * 2, gap=28, name='표지 글').at(MX, MY)]
            return self.slide('표지', kids, bg=bg, master=False, ink=ink, **o)

        def agenda(self, items, title='오늘 이야기', art=None, bg='canvas', **o):
            """[(title, note or minutes text), ...], art on the right. More than eight continue on a second slide."""
            ink, aw, first = self.ink_on(bg), 560 if art else 0, None
            for part, mark in self._pages([x if isinstance(x, tuple) else (x, None) for x in items], 8):
                many = len(part) > 6
                w = 1680 - (aw + 100 if art else 0)
                lines = [self.row(self.text(a, 'h2', ink, w='fill', name='차례', size=38 if many else 46, lines=1), self.text(b, 'label', 'ink2' if ink == 'ink' else ink, align='right', name='덧말', lines=1, w=min(400, round(width(b, 30)) + 12)) if b else None, gap=32, pad=(12 if many else 20, 0), line='bottom', name=a[:14]) for a, b in part]
                s = self.slide('차례' + mark, self.head(title + mark, ink=ink).at(MX, MY), self.col(lines, w=w, gap=0, name='차례 목록').at(MX, 250), self._art(art, aw, 760).at(W - aw - MX, 160) if art else None, bg=bg, **o)
                first, o = first or s, {**o, 'notes': None, 'minutes': None}
            return first

        def section(self, title, lead=None, art=None, bg='inverse', number=None, **o):
            """A pause between parts. Without art the motif is drawn large, as far along as the talk is."""
            ink = self.ink_on(bg)
            size = 104
            while size > 48 and line_count(title, size, 860) > 3:
                size -= 8
            lead_px = 38 if line_count(lead or '', 38, 860) <= 4 else 30
            pic = self._art(art, 900, H) if art else (lambda t: self.motif(self, 700, 700, t))(min(1, (len(self.slides) + 1) / 12)) if self.motif else None
            return self.slide(short(title), pic.at(W - 900, 0) if art else pic.at(W - 820, 190) if pic else None, self.col(self.text(number, 'num', ink, name='번호') if number else None, self.text(title, 'display', ink, size=size, name='제목'), self.text(lead, 'body', ink, size=lead_px, name='이끄는 말') if lead else None, w=860, h=800, justify='center', gap=28, name='장 글').at(MX, 130), bg=bg, section=title, **{'master': not art, **o})

        def statement(self, text, sub=None, art=None, bg='canvas', align='left', size=None, **o):
            """One sentence the room should remember. Break lines yourself with \\n where you would breathe."""
            ink = self.ink_on(bg)
            w = 1680 if not art else 1020
            size = size or 112
            while size > 48 and line_count(text, size, w) > max(2, text.count('\n') + 1):
                size -= 8
            al = align if align != 'left' else None
            words = self.col(self.spacer() if al else None, self.text(text, 'display', ink, size=size, name='한 문장', align=al), self.text(sub, 'body', 'ink2' if ink == 'ink' else ink, size=36, name='덧말', align=al) if sub else None, self.spacer() if al else None, w=w, h=800, gap=36, justify='max' if not al else None, name='한 문장')
            return self.slide(short(text), self._art(art, 720, H).at(W - 720, 0) if art else None, words.at(MX, 150 if not al else 140), bg=bg, **o)

        def number(self, value, unit='', says='', sub=None, side=None, bg='canvas', color=None, source=None, **o):
            """One figure as large as the slide allows, the sentence that explains it, and side (a chart or art, 700 x 700) if there is one."""
            ink, value = self.ink_on(bg), str(value)
            room = 860 if side else 1640
            em = width(value, 1) * 1.1 + (.27 * width(unit, 1) + .1 if unit else 0)
            says_px = 56 if line_count(says, 56, room) <= 2 else 44
            under = (line_count(says, says_px, room) * says_px * 1.3 if says else 0) + (line_count(sub, 34, room) * 53 + 16 if sub else 0) + 40
            size = min(420, int(room / em), int((840 - under) / (1.31 if ',' in value else 1.2)))        # a comma's tail needs room of its own
            big = self.row(self.text(value, 'num', color or ('brandText' if ink == 'ink' else ink), size=size, name='숫자', height=120), self.text(unit, 'h2', ink, size=max(48, round(size * .26)), name='단위') if unit else None, gap=16, pad=[0, 0, round(size * .11) if ',' in value else 0, 0], align='baseline', name='큰 숫자')
            words = self.col(big, self.text(says, 'h1', ink, size=says_px, name='뜻') if says else None, self.text(sub, 'body', 'ink2' if ink == 'ink' else ink, name='덧말') if sub else None, w=room, h=830, gap=16, justify='center', name='숫자 묶음')
            return self.slide(f'{value}{unit}', words.at(MX, 90), self._art(side, 700, 700).at(W - MX - 700, 170) if side else None, self.source(source, 'ink2' if ink == 'ink' else ink), bg=bg, **o)

        def chart(self, title, chart, so=None, source=None, sub=None, bg='canvas', y=None, **o):
            """title: what the chart proves. chart: a function (d, w, h) that draws into the space left under the headline, or a finished layer. so: (figure, sentence) beside it, the consequence for the room."""
            head, under = self._top(title, sub)
            y = y or under
            cw = 1160 if so else 1680
            aside = self.col(self.text(so[0], 'num', 'brandText', name='결론 숫자', size=min(92, int(400 / max(1, width(so[0], 1)))), lines=1), self.text(so[1], 'body', name='결론'), w=420, gap=18, name='그래서') if so else None
            return self.slide(short(title), head, self._art(chart, cw, (925 if source else 960) - y).at(MX, y), aside.at(W - MX - 420, y + 40) if aside else None, self.source(source), bg=bg, **o)

        def compare(self, title, left, right, bg='canvas', source=None, **o):
            """Two sides of unequal weight: (name, [lines] or a layer, note). The right one is the answer and gets the colour and the space."""
            head, y = self._top(title)
            h = (915 if source else 950) - y

            def side(name, body, note, w, strong):
                ink, inner = 'onBrand' if strong else 'ink', w - (96 if strong else 40)
                px = 36 if strong else 32
                if not isinstance(body, N):
                    while px > 26 and sum(line_count(b, px, inner) * px * 1.55 + 32 for b in body) + (line_count(note, 50, inner) * 66 if note else 0) + 190 > h:
                        px -= 2
                    body = [self.row(self.text(b, 'body', ink, size=px, weight='bold' if strong else None, w='fill'), pad=(max(6, px - 20), 0), line='bottom', name=b[:10]).set(**({'stroke': 'onBrand'} if strong else {})) for b in body]
                return self.col(self.text(name, 'h3', ink, name='이름'), self.col(body, gap=0, name='내용'), self.spacer(), self.text(note, 'h2', ink, name='결과', size=50 if strong else 40) if note else None, w=w, h=h, pad=44 if strong else [36, 40, 36, 0], gap=16, fill='brand' if strong else 'none', radius='lg' if strong else 0, name=name)
            (a, b, c), (x, y2, z) = [(list(s) + [None])[:3] for s in (left, right)]
            return self.slide(short(title), head, side(a, b, c, 700, False).at(MX, y), side(x, y2, z, 900, True).at(MX + 780, y), self.source(source), bg=bg, **o)

        def table_slide(self, title, cols, rows, selected=(), focus=None, source=None, sub=None, bg='canvas', density=None, **o):
            """selected: the row that matters, focus: the column. Seven rows are easy to read from a chair; what does not fit continues on the next slide."""
            head, y = self._top(title, sub)
            room, first, start = (925 if source else 955) - y - 56, None, 0
            chosen = {selected} if isinstance(selected, int) else set(selected)
            for part, mark in self._pages(rows, max(1, room // 58)):
                table = self.table(cols, part, selected={i - start for i in chosen if start <= i < start + len(part)}, focus=focus, density=density or min(92, room // max(1, len(part))), header_fill='none')
                s = self.slide(short(title) + mark, head if not mark else self._top(title + mark, sub)[0], table.set(w=1680).at(MX, y), self.source(source), bg=bg, **o)
                first, start, o = first or s, start + len(part), {**o, 'notes': None, 'minutes': None}
            return first

        def process(self, title, steps, current=None, bg='canvas', mark=None, **o):
            """Steps on one line: [(name, sentence), ...]. mark(d, w, h, t) draws each stop (default: the motif, else a dot); current (from 0) is drawn strong. More than five continue on the next slide."""
            mark, first, done = mark or self.motif, None, 0
            for part, tag in self._pages(steps, 5):
                head, top = self._top(title + tag)
                w = 1680 / len(part)
                big, small = 46, 34
                tall = lambda: max(line_count(a, big, w - 48) * big * 1.38 + line_count(b or '', small, w - 48) * small * 1.55 for a, b in part) + 60
                while tall() > 950 - top - (170 if mark else 40) and small > 24:
                    big, small = big - 2, small - 2
                line = round(min(620, 950 - tall()))
                m = min(260, line - top)
                kids = [self.rect(1680, 3, 'lineStrong', name='길').at(MX, line)]
                for i, (a, b) in enumerate(part):
                    on, x = current is None or i + done == current, round(MX + i * w)
                    stop = mark(self, m, m, (i + done + 1) / len(steps)) if mark and m >= 80 else self.oval(34, fill='brand' if on else 'art1', name='점')
                    kids += [stop.at(x, line - m - 20 if mark and m >= 80 else line - 16), self.col(self.text(a, 'h2', 'ink' if on else 'ink2', name='단계', size=big), self.text(b, 'body', 'ink2', name='설명', size=small) if b else None, w=round(w - 48), gap=12, name=a[:14]).at(x, line + 46)]
                s = self.slide(short(title) + tag, head, kids, bg=bg, **o)
                first, done, o = first or s, done + len(part), {**o, 'notes': None, 'minutes': None}
            return first

        def roadmap(self, title, periods, lanes, bg='canvas', now=None, source=None, **o):
            """periods: column names. lanes: [(name, [(start, length, text, strong?), ...])], start from 0, fractions allowed. now: a position for the 'today' line."""
            head, top = self._top(title)
            left, top = 300, top + 50
            cw, lh = (1680 - left) / len(periods), min(190, ((925 if source else 955) - top) / max(1, len(lanes)))
            kids = [self.text(p, 'label', 'ink2', weight='bold', name='시기').at(round(MX + left + i * cw), top - 50) for i, p in enumerate(periods)]
            for j, (name, bars) in enumerate(lanes):
                y = top + j * lh
                kids += [self.rect(1680, 1, 'line').at(MX, round(y)), self.text(name, 'strong', w=left - 30, lines=2, name='갈래').at(MX, round(y + lh / 2 - 22))]
                for b in bars:
                    s, n, t, strong = (list(b) + [False])[:4]
                    s, n = max(0, min(s, len(periods) - .3)), max(.3, min(n, len(periods) - max(0, s)))
                    kids.append(self.row(self.text(t, 'label', 'onBrand' if strong else 'onBrandSoft', weight='bold', lines=1, w='fill', name='일'), w=round(n * cw - 10), h=max(34, round(lh - 48)), pad=(0, 24), fill='brand' if strong else 'brandSoft', radius='sm', name=t).at(round(MX + left + s * cw), round(y + 24)))
            if now is not None:         # behind the bars
                kids.insert(0, self.rect(4, round(lh * len(lanes)) + 16, 'accent', name='오늘').at(round(MX + left + now * cw), top - 8))
            return self.slide(short(title), head, kids, self.source(source), bg=bg, **o)

        def diagram(self, title, boxes, links, bg='canvas', groups=(), **o):
            """A system drawing. boxes: {key: (x, y, w, h, name, note, tone)}, px inside a 1680 x 620 area, tone: plain | brand | soft | dashed. links: [(from, to, label?)], drawn as straight or elbow arrows. groups: [(x, y, w, h, name)] behind them."""
            head, oy = self._top(title, least=320)
            ox, kids, k = MX, [], min(1, (950 - oy) / max(1, max(b[1] + b[3] for b in boxes.values())))      # squeezed a little when the headline takes two lines
            boxes = {a: (b[0], round(b[1] * k), b[2], round(b[3] * k), *b[4:]) for a, b in boxes.items()}
            groups = [(x, round(y * k), w, round(h * k), n) for x, y, w, h, n in groups]
            for x, y, w, h, name in groups:
                kids.append(self.col(self.text(name, 'caption', 'ink2', weight='bold'), w=w, h=h, pad=18, fill='sunken', radius='lg', name=name).at(ox + x, oy + y))
            wires = []
            for a, b, *lab in links:
                (x0, y0, w0, h0), (x1, y1, w1, h1) = boxes[a][:4], boxes[b][:4]
                cx0, cy0, cx1, cy1 = x0 + w0 / 2, y0 + h0 / 2, x1 + w1 / 2, y1 + h1 / 2
                across = x1 >= x0 + w0 or x0 >= x1 + w1
                if across:
                    right = x1 > x0
                    sx, ex = (x0 + w0, x1) if right else (x0, x1 + w1)
                    straight = max(y0, y1) + 14 < min(y0 + h0, y1 + h1)
                    sy = ey = (max(y0, y1) + min(y0 + h0, y1 + h1)) / 2
                    if not straight:
                        sy, ey = cy0, cy1
                    mid, tip = (sx + ex) / 2, 1 if right else -1
                    d = f'M{sx} {sy}' + (f'H{mid}V{ey}' if not straight else '') + f'H{ex - 4 * tip}M{ex - 16 * tip} {ey - 9}L{ex - 3 * tip} {ey}L{ex - 16 * tip} {ey + 9}'
                    lx, ly = mid, min(sy, ey) + abs(sy - ey) / 2
                else:
                    down = y1 > y0
                    sy, ey = (y0 + h0, y1) if down else (y0, y1 + h1)
                    straight = max(x0, x1) + 14 < min(x0 + w0, x1 + w1)
                    sx = ex = (max(x0, x1) + min(x0 + w0, x1 + w1)) / 2
                    if not straight:
                        sx, ex = cx0, cx1
                    mid, tip = (sy + ey) / 2, 1 if down else -1
                    d = f'M{sx} {sy}' + (f'V{mid}H{ex}' if not straight else '') + f'V{ey - 4 * tip}M{ex - 9} {ey - 16 * tip}L{ex} {ey - 3 * tip}L{ex + 9} {ey - 16 * tip}'
                    lx, ly = (sx + ex) / 2, mid
                wires.append(self.path(self._move(d, ox, oy), stroke='lineStrong', weight=3, name=f'{a} → {b}'))
                if lab and lab[0]:
                    tw = len(lab[0]) * 22 + 16
                    wires.append(self.row(self.text(lab[0], 'caption', 'ink2', weight='medium', name='관계'), justify='center', w=tw, fill=bg, name='관계').at(round(ox + lx - tw / 2), round(oy + ly - (50 if across and straight else 17))))
            kids += wires
            for key, b in boxes.items():
                x, y, w, h, name, note, tone = (list(b) + [None, 'plain'])[:7]
                ink = {'brand': 'onBrand', 'soft': 'onBrandSoft'}.get(tone, 'ink')
                big, small = 40, 30
                while big > 24 and line_count(name, big, w - 32) * big * 1.45 + (line_count(note, small, w - 32) * small * 1.45 if note else 0) + 28 > h:
                    big, small = big - 2, max(22, small - 2)
                n = self.col(self.text(name, 'h3', ink, name='이름', align='center', size=big), self.text(note, 'label', ink, name='설명', align='center', size=small) if note else None, w=w, h=h, pad=16, gap=2, align='center', justify='center', fill={'brand': 'brand', 'soft': 'brandSoft', 'dashed': bg}.get(tone, 'surface'), stroke=None if tone in ('brand', 'soft') else 'lineStrong', radius='md', name=name)
                if tone == 'dashed':
                    n.p['dashes'] = [10, 8]
                kids.append(n.at(ox + x, oy + y))
            return self.slide(short(title), head, kids, bg=bg, **o)

        @staticmethod
        def _move(d, dx, dy):
            from art import scale_path
            return scale_path(d, 1, dx, dy)

        def quote(self, text, who, role=None, face=None, photo=None, bg='sunken', size=None, **o):
            """A real person's words. photo fills the right side; face draws a portrait."""
            ink = self.ink_on(bg)
            w = 960 if photo or face is not None else 1500
            pic = self.photo(photo, w=760, h=900, pad=0).at(W - 760, 0) if photo else self.face(face, 560, who, bg='art1').at(W - MX - 560, 230) if face is not None else None
            return self.slide(who, pic, self.col(self.text(text, 'display', ink, size=size or next((s for s in (68, 60, 52, 44) if line_count(text, s, w) * s * 1.4 < 520), 38), name='말', height=140), self.col(self.text(who, 'strong', ink), self.text(role, 'label', ink) if role else None, gap=2), w=w, gap=48, name='인용').at(MX, 250), bg=bg, **o)

        def team(self, title, people, bg='canvas', **o):
            """[(name, role, what they did that matters here, face number or photo path), ...], four to a slide."""
            first = None
            for part, mark in self._pages(people, 4):
                head, y = self._top(title + mark)
                w = (1680 - 48 * (len(part) - 1)) / max(len(part), 2)
                text = max(line_count(a, 46, w) * 64 + line_count(r, 30, w) * 44 + line_count(b, 34, w) * 53 for a, r, b, _ in part) + 40
                pic = round(max(120, min(300, 955 - y - text)))
                cells = [self.col(self.photo(p, w=round(min(w, pic * 1.3)), h=pic, radius='md', pad=0) if isinstance(p, (str, Path)) else self.face(p, pic, a) if p is not None else None, self.col(self.text(a, 'h2'), self.text(r, 'label', 'brandText', weight='bold'), gap=0), self.text(b, 'body', 'ink2') if b else None, w=round(w), gap=18, name=a[:14]) for a, r, b, p in part]
                s = self.slide(short(title) + mark, head, self.row(cells, gap=48, align='min', w=1680, name='사람들').at(MX, y), bg=bg, **o)
                first, o = first or s, {**o, 'notes': None, 'minutes': None}
            return first

        def image(self, photo, title=None, sub=None, where='bottom', scrim='bottom', **o):
            """A picture to the edges with one line over it. where: bottom | top."""
            words = [self.text(title, 'h1', '#FFFFFF', size=84, name='제목', w=1500) if title else None, self.text(sub, 'body', '#FFFFFF', size=34, name='덧말', w=1300) if sub else None]
            return self.slide(title or '사진', self.photo(photo, words, w=W, h=H, scrim=scrim if title else None, justify='max' if where == 'bottom' else 'min', pad=[MY, MX, 150, MX], gap=16).at(0, 0), ink='#FFFFFF', **o)

        def product(self, title, screens, points=(), sub=None, bg='canvas', **o):
            """Real screens of the product: screens = [d.phone(...), ...] (one to three), [d.closeup(...)] when the room has to read it, or one d.browser(...). points: [(name, sentence)] in the free column."""
            ink = self.ink_on(bg)
            wide = screens[0].name in ('브라우저', '확대한 화면')
            w = (W - 80 - screens[0].w - 60 - MX) if wide else 700 if len(screens) < 3 else 440
            size = 60 if line_count(title, 60, w) <= 3 else 48
            px = 34
            tall = lambda: line_count(title, size, w) * size * 1.3 + (line_count(sub, 32, w) * 50 if sub else 0) + sum(line_count(a, 40, w) * 58 + line_count(b, px, w) * px * 1.55 + 40 for a, b in points)
            while tall() > 850 and px > 26:
                px -= 2
            words = self.col(self.head(title, sub, ink=ink, w='fill', size=size), [self.col(self.text(a, 'h3', ink, size=40 if px > 28 else 32), self.text(b, 'body', 'ink2' if ink == 'ink' else ink, size=px), gap=4, name=a[:14]) for a, b in points], w=w, gap=36, name='설명')
            x, kids = W - 80, []
            if wide:
                kids.append(screens[0].at(W - 80 - screens[0].w, round((FOOT - 30 - screens[0].h) / 2)))
            else:
                for i, s in enumerate(reversed(screens)):
                    x -= 425 if i else 417
                    kids.append(s.at(x, (40, 88)[(len(screens) - i) % 2 == 0]))
            return self.slide(short(title), kids, words.at(MX, MY), bg=bg, ink=ink, **o)

        def close(self, title, asks=(), contact=None, art=None, bg='brand', **o):
            """What you want from the room: up to three requests with an owner or a date, and where to reach you."""
            ink = self.ink_on(bg)
            wide = 1000 if art else 1680
            size = 96
            while size > 52 and line_count(title, size, wide) > max(2, title.count('\n') + 1):
                size -= 8
            pairs = [x if isinstance(x, tuple) else (x, None) for x in asks]
            pad = 20 if len(pairs) < 5 else 10
            rows = [self.row(self.text(a, 'h3', ink, w='fill', lines=1 if len(pairs) > 4 else 2), self.text(b, 'label', ink, align='right', w=min(480, round(width(b, 30)) + 12), lines=1 if len(pairs) > 4 else 2) if b else None, gap=24, pad=(pad, 0), line='bottom', name=a[:14]).set(stroke=ink) for a, b in pairs]
            return self.slide('마무리', self._art(art, 720, H).at(W - 720, 0) if art else None, self.col(self.text(title, 'display', ink, size=size, name='제목'), self.col(rows, gap=0, name='요청') if rows else None, self.spacer(), self.text(contact, 'body', ink, name='연락처') if contact else None, w=wide, h=H - MY * 2, gap=44, name='마무리 글').at(MX, MY), bg=bg, master=False, **o)

        # ------------------------------------------------ product screens inside a slide
        @contextlib.contextmanager
        def ui(self, platform='ios'):
            """Build interface parts at phone (or 'web') size inside a slide: with d.ui(): p = d.phone(d.appbar(...), ...)"""
            keep, self.scale = self.scale, 1 if platform == 'web' else 0
            try:
                yield self
            finally:
                self.scale = keep

        def phone(self, *kids, image=None, **o):
            """A phone 417 x 876 showing a screen: the arguments of k.screen(...), or image='out/app/02 홈.png'."""
            keep, self.scale = self.scale, 0
            w, h = self.device_size
            inner = self.photo(image, w=w, h=h, pad=0) if image else self.phone_screen('화면', *kids, fixed=True, **o)
            inner.p['cornerRadius'] = 46
            self.scale = keep
            return self.col(inner, w=w + 24, h=h + 24, pad=12, fill='#15171B', radius=58, name='휴대폰', shadow=2, clip=False)

        def closeup(self, *kids, w=820, h=820, zoom=2, fill='canvas', pad=20, gap=16, **o):
            """A piece of a screen, enlarged so that the back row can read it: a card, a list, a chart, one button. The parts are built at phone size and scaled by zoom; w and h are px on the slide."""
            keep, self.scale = self.scale, 0
            inner = self.col(*kids, w=round(w / zoom), h=round(h / zoom), pad=pad, gap=gap, fill=fill, radius=round(40 / zoom), clip=True, name='확대한 화면', **o)
            self.scale = keep
            inner.zoom = zoom
            for layer in _all(inner):
                layer.scaled = True
            frame = self.free(w, h, inner.at(0, 0), radius=40, stroke='line', strokeWeight=2, name='확대한 화면', shadow=2)
            frame.p['cornerRadius'] = 40
            return frame

        def browser(self, *kids, image=None, w=1180, h=760, url='app.example.co.kr'):
            """A browser window showing web parts (build them in `with d.ui('web'):`) or image='...png'."""
            dots = self.row([self.oval(12, fill='line', name='단추') for _ in range(3)], gap=8, name='단추')
            bar = self.row(dots, self.row(self.text(url, 'caption', 'ink2', size=14, name='주소'), justify='center', w=420, h=28, fill='sunken', radius='sm', name='주소창'), self.spacer(52), justify='spaceBetween', h=44, pad=(0, 18), fill='surface', line='bottom', name='창 머리')
            body = self.photo(image, w='fill', h='fill', pad=0) if image else self.row(*kids, w='fill', h='fill', align='min', fill='canvas', clip=True, name='화면')
            return self.col(bar, body, w=w, h=h, radius=14, fill='surface', stroke='line', shadow=2, name='브라우저')

        def marks(self, cats, values, w=1180, h=600, mark=None, highlight=None, fmt=None, fs=28, aspect=1):
            """A column chart whose columns are drawn by a motif: mark(d, w, h, t) is called with t = value / largest value and full-height boxes, so 0 is empty and the largest is full.
            aspect: height / width of the mark, so numbers and names sit close to it."""
            fmt, mark = fmt or plain, mark or self.motif or (lambda d, w, h, t: d.level('M8 0H92V100H8Z', w, h, t, empty='art1'))
            top, kids, step = max([v for v in values if v] or [1]), [], w / len(cats)
            bw = min(step * .88, (h - fs * 5) / aspect)
            ph = bw * aspect
            y0 = max(0, (h - ph - fs * 5) / 2)
            for i, (c, v) in enumerate(zip(cats, values)):
                on = highlight is None or i == highlight
                m = mark(self, round(bw), round(ph), max(0, (v or 0) / top)) if v is not None else self.spacer(1)
                if not on:
                    m.p['opacity'] = .45
                kids += [m.at(round(i * step + (step - bw) / 2), round(y0 + fs * 2.6)), self.text(fmt(v) if v is not None else '자료 없음', 'num', 'ink' if on else 'ink2', size=round(fs * (1.7 if i == highlight else 1.15)), align='center', w=round(step), name='값', height=110).at(round(i * step), round(y0 + (0 if i == highlight else fs * .7))),
                         self.text(c, 'label', 'ink' if on else 'ink2', align='center', w=round(step), name='항목').at(round(i * step), round(y0 + fs * 3.2 + ph))]
            return self.free(w, h, kids, name='그림 차트', clip=False)

        # ------------------------------------------------ finishing
        def _master(self, n, i, total):
            info = dict(n.info, number=i, total=total)
            if not info['master']:
                return []
            if self.master:
                return self.master(self, info)
            ink = info['ink'] if info['ink'] != 'ink' else 'ink2'
            left = ' · '.join(x for x in (self.footer, info['section']) if x)
            foot = self._instance('Slide footer', None, self.row(self.text(left, 'caption', ink, lines=1, w='fill', name='이름'), self.text(str(i), 'caption', ink, weight='bold', align='right', w=70, name='쪽'), w=1680, h=40, name='Slide footer'))
            out = [foot.set(w=1680).at(MX, FOOT)]
            if self.motif and not str(info['ink']).startswith('#'):      # over a picture the number alone reads better
                foot.set(w=1560)
                out.append(self.motif(self, 88, 88, i / total).set(name='쪽 그림').at(W - MX - 88, FOOT - 34))
            return out

        def save(self, path, scale=1, foundations=True, html=True, fig=True):
            """Everything a presenter needs: name.pdf (every slide, text selectable), name/01 ….png, name-전체.jpg (contact sheet), name.html (click or arrow keys, offline), name-notes.pdf and .txt, name.figcraft, name.fig."""
            path = Path(path).with_suffix('.figcraft')
            total = len(self.slides)
            keep = self.mode
            for old in ('.pdf', '.html', '-notes.pdf', '-notes.txt', '-전체.jpg'):
                Path(f"{path.with_suffix('')}{old}").unlink(missing_ok=True)
            for i, n in enumerate(self.slides, 1):
                self.mode = n.mode
                n.kids += [m for m in self._master(n, i, total) if m is not None]
                self.mode = keep
                n.name = f'{i:02d} {re.sub(r"[/:]+", " ", n.name).strip()}'
                if (i - 1) % 4 == 0 and i > 1:
                    self.page_now['rows'].append(dict(title=None, note=None, items=[]))
                self.place(n, mode=n.mode)
            for a, b in zip(self.slides, self.slides[1:]):
                a.link = a.link or dict(to=b.name, transition=dict(type='dissolve'))
            self._notes = [(n.name, n.info['notes'] or '', n.info['minutes']) for n in self.slides]
            super().save(path, fig=fig, png=True, scale=scale, foundations=foundations)
            out = path.with_suffix('')
            subprocess.run(['figcraft-cli', 'export', str(path), '-o', f'{out}.pdf', '--page', '슬라이드'], capture_output=True)
            shots = sorted(p for p in out.glob('*.png') if re.match(r'\d\d ', p.name))
            subprocess.run(['montage', *map(str, shots), '-geometry', '640x360+8+8', '-tile', '3x', '-background', '#6B6E73', '-quality', '86', f'{out}-전체.jpg'], capture_output=True)
            if html:
                self._html(path, out)
            self._notes_files(path, out, shots)
            made = [f'{out}{x}' for x in ('.pdf', '-전체.jpg', '.html', '-notes.pdf') if Path(f'{out}{x}').is_file()]
            print(f'{total} slides: {out}/, ' + ', '.join(made))
            return path

        def _html(self, path, out):
            script = out.parent / f'{out.name}-tmp.jsonl'
            script.write_text(json.dumps(dict(command='page.select', params=dict(index=0))) + '\n' + json.dumps(dict(command='file.exportPrototypeHtml', params=dict(path=f'{out}.html'))) + '\n', encoding='utf-8')
            subprocess.run(['figcraft-cli', 'run', str(script), '--in', str(path), '--out', f'{out}-tmp.figcraft'], capture_output=True)
            for p in (script, Path(f'{out}-tmp.figcraft')):
                p.unlink(missing_ok=True)
            page = Path(f'{out}.html')
            if page.is_file():      # the player only knows clicks: add arrow keys, space, Home and End
                keys = """<script>addEventListener('keydown',e=>{const s=[...document.querySelectorAll('.s')].sort((a,b)=>a.getAttribute('aria-label').localeCompare(b.getAttribute('aria-label'))),i=s.indexOf(document.querySelector('.s:target')||document.querySelector('.start')),k=e.key,j=['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(k)?i+1:['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(k)?i-1:k=='Home'?0:k=='End'?s.length-1:-1;if(j<0||j>=s.length||j==i)return;e.preventDefault();e.stopImmediatePropagation();location.hash='#'+s[j].id},true)</script>"""
                text = re.sub(r'<title>.*?</title>', lambda _: f'<title>{_html.escape(self.name or out.name)}</title>', page.read_text(encoding='utf-8'), count=1)
                page.write_text(text.replace('</body>', keys + '</body>') if '</body>' in text else text + keys, encoding='utf-8')

        def _notes_files(self, path, out, shots):
            if not any(t for _, t, _ in self._notes):
                return
            lines, clock = [], 0
            for name, text, mins in self._notes:
                stamp = f'{int(clock):02d}:{round(clock % 1 * 60):02d}' + (f' · {mins:g}분' if mins else '')
                clock += mins or 0
                lines.append((name, stamp if clock else '', text))
            Path(f'{out}-notes.txt').write_text('\n\n'.join(f'{a}  [{b}]\n{c}' if b else f'{a}\n{c}' for a, b, c in lines) + (f'\n\n모두 {clock:g}분\n' if clock else '\n'), encoding='utf-8')
            k = type(self).__mro__[1]('civic', name='발표 메모')
            k.page('메모', '#FFFFFF')
            for (name, stamp, text), shot in zip(lines, shots):
                k.frame(name, 794, 1123, k.photo(str(shot), w=714, h=402, pad=0, stroke='line'), k.row(k.text(name, 'h3', w='fill'), k.text(stamp, 'label', 'ink2') if stamp else None, gap=16), k.text(text or '메모 없음', 'body', 'ink' if text else 'ink3', size=18), pad=40, gap=20, fill='#FFFFFF')
            tmp = out.parent / f'{out.name}-notes-tmp.figcraft'
            steps = k._steps({})
            res = k._run(steps, tmp)
            size = {s['key']: (r['width'], r['height']) for s, r in zip(steps, res) if 'key' in s and r}
            k._run(k._steps(size), tmp)
            subprocess.run(['figcraft-cli', 'export', str(tmp), '-o', f'{out}-notes.pdf', '--page', '메모'], capture_output=True)
            for p in (tmp, tmp.with_suffix('.jsonl')):
                p.unlink(missing_ok=True)

    return Deck
