"""Document kit for 한글(.hwpx/.hwp): themes, real 한글 styles and finished components on python-hwpx.

    import sys; sys.path.insert(0, '/abs/path/to/hwp/scripts/kit')
    from hwpkit import Kit
    k = Kit(theme='pine', title='고객 문의 분석', org='고객지원팀')
    k.cover('editorial', kind='분석 보고', title='고객 문의\\n분석', message='결론 한 문장')
    k.h1('문의의 절반은 배송 조회다'); k.p('본문은 **강조**와 각주[^1]를 쓴다.', notes={1: '각주 글'})
    k.save('보고서.hwpx')          # k.save('보고서.hwp') writes the binary format too

Every call adds to the end of the document. k.doc is the python-hwpx document for anything not here.
See references/kit.md for each component.
"""
import json
import math
import os
import re
import subprocess
import tempfile
import warnings
from contextlib import contextmanager

try:
    from hwpx import HwpxDocument
except ImportError:
    subprocess.run(['pip', 'install', '-q', 'python-hwpx'], check=True)
    from hwpx import HwpxDocument
from hwpx.objects import CellMargins

import hwpcharts

HP = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'
RENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'render.mjs')


def mm(v):
    return round(v * 7200 / 25.4)


# accent: headings, key numbers, strong fills (white text on it is readable); mid: secondary chart series;
# pale: tinted areas. heads: 'rule' underlined, 'line' compact with a thin line, 'plain' large coloured, 'small' compact.
# table: 'open' public-body grid with open sides, 'rule' horizontal lines only, 'solid' coloured head.
BATANG, DOTUM, MALGUN = '함초롬바탕', '함초롬돋움', '맑은 고딕'
themes = {
    'navy': dict(accent='1F3A68', mid='8FA3C4', pale='EDF1F7', ink='1A1A1A', body=BATANG, head=DOTUM, size=12,
                 heads='rule', number=('ROMAN_CAPITAL', '^1.', '^2.'), table='open', margin=(20, 20, 20, 15)),
    'mono': dict(accent='222222', mid='9A9A9A', pale='F0F0F0', ink='111111', body=BATANG, head=DOTUM, size=12,
                 heads='small', number=('DIGIT', '^1.', '^2.'), table='open', margin=(20, 20, 20, 15)),
    'pine': dict(accent='1F5C4A', mid='93B5A8', pale='EDF4F1', ink='1F2523', body=MALGUN, head=MALGUN, size=10.5,
                 heads='rule', number=('DIGIT', '^1.', '^1.^2'), table='rule', margin=(22, 22, 22, 18)),
    'ember': dict(accent='B23C17', mid='E0A58F', pale='FBF1ED', ink='2A211E', body=MALGUN, head=MALGUN, size=10.5,
                  heads='plain', number=('DIGIT', '^1.', '^1.^2'), table='solid', margin=(22, 22, 22, 18)),
    'wine': dict(accent='7A2238', mid='C79AA6', pale='F8EFF2', ink='241A1D', body=MALGUN, head=MALGUN, size=10.5,
                 heads='rule', number=('DIGIT', '^1.', '^1.^2'), table='open', margin=(22, 22, 22, 18)),
    'ochre': dict(accent='84540A', mid='D9B677', pale='FAF4E8', ink='2A241A', body=MALGUN, head=MALGUN, size=10.5,
                  heads='plain', number=('DIGIT', '^1.', '^1.^2'), table='rule', margin=(22, 22, 22, 18)),
    'cobalt': dict(accent='1D4FA3', mid='9DB6DD', pale='EEF3FB', ink='1C2230', body=MALGUN, head=MALGUN, size=10.5,
                   heads='line', number=None, table='rule', margin=(20, 20, 18, 16)),
}
GRAY, LINE, BAD = '5F6368', 'BFC4CA', 'B3261E'
NUMERIC = re.compile(r'^[\s(]*[-+−△▲▽▼±약]*\s*[₩$€]?\s*\d[\d,.]*\s*(%p?|p|배|[가-힣]{1,3}|[a-zA-Z]{1,3})?[)\s]*$')
YEAR_HEAD = re.compile(r'^(연도|년도|년|회계연도|사업연도|학년도|year)$', re.I)


def _em(text):
    """Rough width of a text in em."""
    return sum(1 if ord(c) > 0x2E7F else 0.3 if c in ' .,:;\'|!()' else 0.56 for c in str(text))


def _num(v, year=False):
    """1234.5 -> '1,234.5'; the decimals given are kept, years get no comma."""
    if v is None:
        return '–'
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    return str(int(v)) if year and float(v).is_integer() else hwpcharts.num(v)


class Kit:
    def __init__(self, theme='pine', title='', org='', *, size=None, numbered=True, header=True, footer='page', margin=None):
        """theme: a name in `themes` or a dict like one. size: body pt. header: True shows the title, or a string.
        footer: 'page' (- 1 -), a string shown before the number, or None. margin: mm (left, right, top, bottom)."""
        warnings.filterwarnings('ignore', message='Saving as .hwp')
        self.t = dict(themes[theme] if isinstance(theme, str) else theme)
        self.t['size'] = size or self.t['size']
        self.title, self.org, self.header, self.footer = title, org, header, footer
        self.margin = margin or self.t['margin']
        self.doc = HwpxDocument.new()
        self.S = self.doc.styles
        if title or org:
            self.doc.parts.set_document_metadata(title=title.replace('\n', ' '), creator=org or None)
        self.sec, self.box, self.fresh, self.landscape_on = 0, None, True, False
        self.body_from, self.heads, self._toc, self.long = None, [], None, []
        self.numbered = numbered and bool(self.t['number'])
        self._styles()

    # ---------------------------------------------------------------- styles
    def _style(self, name, size, *, font=None, bold=False, align='LEFT', spacing=160, before=0, after=0, left=0, first=0,
               right=0, color=None, keep=False, whole=False, tab=None, border=None, level=None):
        S, t = self.S, self.t
        sid = S.ensure_style(name)
        S.ensure_style(name, next_style_id_ref=sid, lang_id=1042, lock_form=False)
        S.set_style_format(name, font=font or t['body'], size=size, bold=bold, color='#' + (color or t['ink']), alignment=align,
                           line_spacing=spacing, spacing_before_pt=before, spacing_after_pt=after, indent_left_mm=left,
                           indent_right_mm=right, first_line_indent_mm=first)
        more = {}
        if tab:
            more['tab_pr_id_ref'] = S.ensure_tab_definition(tab_stops=[dict(pos=tab[0], type='RIGHT', leader=tab[1])])
        if border:
            more['border'] = border
        # 한글 breaks Korean at word ends with breakNonLatinWord="BREAK_WORD"; "KEEP_WORD" splits words (seen in the line
        # data of files 한글 saved), whatever the names suggest
        pid = S.ensure_paragraph_format(
            base_para_pr_id_ref=S.resolve(name).para_pr_id_ref,
            break_setting=dict(break_latin_word='KEEP_WORD', break_non_latin_word='BREAK_WORD', keep_with_next=keep, keep_lines=whole, widow_orphan=True), **more)
        S.ensure_style(name, para_pr_id_ref=pid)

    def _styles(self):
        t, s, st = self.t, self.t['size'], self._style
        head, ac, wide = t['head'], t['accent'], self.full - 20  # a right tab past the text edge is ignored
        serif = t['body'] == BATANG
        body_align, sp = ('JUSTIFY', 165) if serif else ('LEFT', 165)
        em = s * 25.4 / 72  # one body character in mm
        st('바탕글', s, spacing=160)
        st('본문', s, align=body_align, spacing=sp, after=s * 0.5)
        st('요지', s + 1, font=head, spacing=155, after=s * 0.7, color=ac, bold=True, keep=True)
        border, weight = None, {'rule': 0.4, 'line': 0.25}.get(t['heads'])
        if weight:
            bid = self.S.ensure_border_fill(sides=dict(top=None, left=None, right=None, bottom=dict(width_mm=weight, color='#' + ac)))
            border = dict(borderFillIDRef=bid, offsetLeft=0, offsetRight=0, offsetTop=0, offsetBottom=240, connect=0, ignoreMargin=0)
        big = {'rule': 6, 'plain': 8, 'line': 4, 'small': 2}[t['heads']]
        st('개요 1', s + big, font=head, bold=True, spacing=130, before=s * 1.9, after=0 if border else s * 0.7, color=ac, keep=True, border=border)
        st('개요 2', s + big * 0.35 + 0.5, font=head, bold=True, spacing=135, before=s * 1.1, after=s * 0.4, keep=True)
        st('개요 3', s + 0.5, font=head, bold=True, spacing=135, before=s * 0.7, after=s * 0.25, color=ac, keep=True)
        numbering = self.doc.sections[0].properties.outline_shape_id_ref
        fmt = t['number'] or ('DIGIT', '', '')
        if not self.numbered:
            fmt = (fmt[0], '', '')
        flat = dict(text='', auto_indent=False, text_offset=0)
        self.S.set_numbering_level(numbering, 1, **(dict(number_format=fmt[0], text=fmt[1]) if fmt[1] else flat))
        self.S.set_numbering_level(numbering, 2, **(dict(number_format='DIGIT', text=fmt[2]) if fmt[2] else flat))
        for level in range(3, 11):
            self.S.set_numbering_level(numbering, level, **flat)
        # typed list marks with a hanging indent as wide as the mark: (mark, left em, hang em)
        self.marks = {
            'gaejo': [('□ ', 1.55, 1.55), ('○ ', 2.85, 1.45), ('- ', 3.75, 1.0), ('· ', 4.5, 0.8)],
            'bullet': [('• ', 1.1, 0.95), ('- ', 2.1, 0.95), ('· ', 3.0, 0.8)]}
        for i, (_, left, hang) in enumerate(self.marks['gaejo'], 1):
            st(f'개조식 {i}', s + (1 if i == 1 else 0), font=head if i == 1 else None, bold=i == 1, align=body_align, spacing=sp - 5,
               before=s * (0.75 if i == 1 else 0.2), after=s * 0.15, left=left * em, first=-hang * em, keep=i == 1, whole=True)
        for i, (_, left, hang) in enumerate(self.marks['bullet'], 1):
            st(f'글머리 {i}', s, align=body_align, spacing=sp - 5, after=s * 0.25, left=left * em, first=-hang * em, whole=True)
        for i in range(1, 6):  # 1. 가. 1) 가) (1)
            st(f'항목 {i}', s, align=body_align, spacing=sp, after=s * 0.3, left=(1.35 + (i - 1) * 1.1) * em, first=-1.35 * em)
        cell = s - 1.5 if serif else s - 1
        self.cell_size = cell
        st('표 머리글', cell, font=head, bold=True, align='CENTER', spacing=130)
        st('표 본문', cell, spacing=135)
        st('표 가운데', cell, align='CENTER', spacing=135)
        st('표 숫자', cell, align='RIGHT', spacing=135)
        st('캡션', s - 0.5, font=head, bold=True, spacing=130, before=s * 0.7, after=3, keep=True, tab=(wide, 'NONE'))
        st('출처', s - 2, spacing=135, before=4, after=s * 0.9, color=GRAY)
        st('작은 글', s - 1.5, spacing=140, color=GRAY, after=2)
        st('개체', s, spacing=100, before=s * 0.7, after=s * 0.7)
        st('개체 붙임', s, spacing=100, before=s * 0.7, keep=True)
        st('개체 아래', s, spacing=100, after=s * 0.7)
        st('개체 사이', s, spacing=100, keep=True)
        st('사이', 4, spacing=100)
        st('제목 아래', 10, spacing=100, keep=True)
        st('각주', s - 2, spacing=130)
        st('머리말', 8.5, font=head, spacing=130, color=GRAY)
        st('쪽 번호', 9, font=head, align='CENTER', spacing=130, color=GRAY)
        st('차례 제목', s + 5, font=head, bold=True, spacing=130, before=12, after=8, color=ac)
        st('차례 1', s + 0.5, font=head, bold=True, spacing=130, before=s * 0.8, after=1, tab=(wide, 'DASH'))
        st('차례 2', s - 0.5, spacing=135, after=1, left=5, tab=(wide, 'DASH'))
        st('차례 3', s - 1, spacing=130, left=10, tab=(wide, 'DASH'))
        st('문서 제목', s + 9, font=head, bold=True, spacing=125, after=4)
        st('기관명', s + 10, font=head, bold=True, align='CENTER', spacing=130)
        st('표지', s, font=head, spacing=140)

    # ---------------------------------------------------------------- paragraphs
    @property
    def width(self):
        """Width of the current place, HWPUNIT."""
        if self.box is not None:
            m = self.box.margins
            return self.box.width - m.left - m.right
        size, m = self.doc.page.size(section=self.sec), self.doc.page.margins(section=self.sec)
        page = max(size.width, size.height) if self.landscape_on else size.width
        return page - m.left - m.right

    def _para(self, style, box=None):
        """A new empty paragraph with a named style, where the kit is writing now."""
        box = self.box if box is None else box
        if box is not None:
            first = box.paragraphs[0]
            p = first if not first.text and not first.tables and not first.pictures and len(box.paragraphs) == 1 and first.style_id_ref == '0' \
                else box.add_paragraph('')
        else:
            if self.body_from is None:
                self._start_body()
            if self._back:  # portrait again, only if something follows
                self._back = False
                self._next_section()
                self._setup(self.margin, running=10)
                self._running(self.full)
            section = self.doc.sections[self.sec]
            p = section.paragraphs[0] if self.fresh else self.doc.add_paragraph('', section=self.sec)
            self.fresh = False
        st = self.S.resolve(style)
        p.style_id_ref, p.para_pr_id_ref, p.char_pr_id_ref = st.id, st.para_pr_id_ref, st.char_pr_id_ref
        return p

    def _write(self, p, text, notes=None, **fmt):
        """Add rich text: **bold**, [^n] footnotes, \\n line breaks. fmt: size, color, bold, font."""
        st = p.style
        text = str(text)
        for part in re.split(r'(\*\*.+?\*\*|\[\^\w+\])', text, flags=re.S):
            if not part:
                continue
            note = re.fullmatch(r'\[\^(\w+)\]', part)
            if note:
                key = note[1]
                body = (notes or {}).get(key, (notes or {}).get(int(key) if key.isdigit() else key))
                if body is None:
                    print(f'WARNING: no text for footnote [^{key}] in "{text[:40]}"')
                    continue
                n = p.add_footnote('', char_pr_id_ref=st.char_pr_id_ref)
                fs = self.S.resolve('각주')
                q = n.paragraphs[0] if n.paragraphs else None
                if q is not None:
                    q.style_id_ref, q.para_pr_id_ref, q.char_pr_id_ref = fs.id, fs.para_pr_id_ref, fs.char_pr_id_ref
                n.add_run(' ' + str(body), char_pr_id_ref=fs.char_pr_id_ref)
                continue
            f = dict(fmt)
            if part.startswith('**') and part.endswith('**') and len(part) > 4:
                part, f['bold'] = part[2:-2], True
            if 'color' in f:
                f['color'] = '#' + f['color'].lstrip('#')
            ref = self.S.ensure_run(base_char_pr_id_ref=st.char_pr_id_ref, **f) if f else st.char_pr_id_ref
            p.add_run(part, char_pr_id_ref=ref)
        return p

    def text(self, text, style='본문', notes=None, align=None, keep=None, **fmt):
        """A paragraph in any style."""
        p = self._write(self._para(style), text, notes, **fmt)
        if align:
            p.alignment = align
        if keep is not None:
            p.keep_with_next = keep
        return p

    def p(self, text, notes=None, **kw):
        return self.text(text, '본문', notes, **kw)

    def lead(self, text, notes=None):
        """One or two sentences under a heading: what the section says."""
        return self.text(text, '요지', notes)

    def small(self, text, notes=None):
        return self.text(text, '작은 글', notes)

    def _heading(self, level, text, number, new_page):
        p = self._para(f'개요 {level}')
        p.add_run(text, char_pr_id_ref=p.style.char_pr_id_ref)
        if new_page:
            p.page_break = True
        if not number and self.numbered:
            p.para_pr_id_ref = self.S.ensure_paragraph_format(base_para_pr_id_ref=p.para_pr_id_ref, heading=dict(type='NONE', idRef=0, level=0))
        self.heads.append((level, text, p, self.sec, number and self.numbered))
        if level == 1 and self.t['heads'] in ('rule', 'line'):
            self._para('제목 아래')  # room under the ruled line
        return p

    def h1(self, text, *, new_page=False, number=True):
        return self._heading(1, text, number, new_page)

    def h2(self, text, *, new_page=False, number=True):
        return self._heading(2, text, number, new_page)

    def h3(self, text, *, new_page=False):
        return self._heading(3, text, False, new_page)

    def list(self, items, kind='bullet', *, start=1, notes=None):
        """Nested lists: a list inside the list is one level down. kind: bullet, gaejo (□ ○ - ·), official (1. 가. 1) 가) (1)), number."""
        marks = self.marks.get(kind)
        ga = '가나다라마바사아자차카타파하'

        def walk(rows, level, n):
            for item in rows:
                if isinstance(item, (list, tuple)):
                    walk(item, level + 1, 1)
                    continue
                if marks:
                    mark, _, _ = marks[min(level, len(marks) - 1)]
                    style = f'{"개조식" if kind == "gaejo" else "글머리"} {min(level, len(marks) - 1) + 1}'
                else:
                    g = ga[(n - 1) % 14] if n <= 14 else 'abcdefghijklmnopqrstuvwxyz'[(n - 15) % 26]
                    mark = [f'{n}. ', f'{g}. ', f'{n}) ', f'{g}) ', f'({n}) '][min(level, 4)]
                    style = f'항목 {min(level, 4) + 1}'
                self._write(self._para(style), mark + str(item), notes)
                n += 1
            return n
        return walk(items, 0, start)

    def gap(self, pt=6):
        p = self._para('사이')
        p.char_pr_id_ref = self.S.ensure_run(base_char_pr_id_ref=p.char_pr_id_ref, size=pt)
        return p

    def page_break(self):
        """The next paragraph starts a new page."""
        p = self._para('사이')
        p.page_break = True

    # ---------------------------------------------------------------- tables
    def _borders(self, fill=None, **sides):
        """borderFill id; sides: top/right/bottom/left = (mm, colour) or None."""
        full = {k: (dict(width_mm=sides[k][0], color='#' + sides[k][1]) if sides.get(k) else None) for k in ('left', 'right', 'top', 'bottom')}
        return self.S.ensure_border_fill(sides=full, **({'fill_color': '#' + fill} if fill else {}))

    def _table(self, rows, cols, widths=None, *, style='개체', width=None, heights=None, flow=False, margins=(2, 2, 1.3, 1.3), align=None, p=None):
        """A bare table with no lines; layout blocks are built on it. widths are ratios, heights mm."""
        p = p or self._para(style)
        width = width or self.width
        t = p.add_table(rows, cols, width=width, height=round(sum(heights or [7] * rows) * 283.5), treat_as_char=not flow,
                        page_split='TABLE' if flow else 'NONE', in_margins=CellMargins(*[mm(v) for v in margins]))
        none = self._borders()
        t.border_fill_id_ref = none
        for r in range(rows):
            for c in range(cols):
                t.set_cell_border_fill(r, c, none)
        if widths:
            t.set_column_widths(widths)
        t.set_row_heights([mm(h) for h in (heights or [7] * rows)])
        t.numbering_type = 'NONE'
        if align:
            p.alignment = align
            if align == 'RIGHT':
                p.indent_right_mm = 0.3  # keeps the last line inside the text area
        return t

    @contextmanager
    def inside(self, cell):
        """Write the next components into a table cell."""
        before, self.box = self.box, cell
        try:
            yield cell
        finally:
            self.box = before

    def _caption(self, kind, title, unit):
        """캡션 line above a table or figure: <표 1> 제목 ... (단위: 원). A numbered paragraph, not the object's own caption with an
        automatic number: the renderer shifts later tables after a captioned one and miscounts numbers outside captions."""
        if not title and not unit:
            return
        p = self._para('캡션')
        st, width = p.style, self.width
        if abs(width - self.full) > 10:
            p.para_pr_id_ref = self.S.ensure_paragraph_format(base_para_pr_id_ref=st.para_pr_id_ref, tab_pr_id_ref=self.S.ensure_tab_definition(
                tab_stops=[dict(pos=width - 20, type='RIGHT', leader='NONE')]))
        if title:
            n = self.counts[kind] = self.counts.get(kind, 0) + 1
            self._write(p, f'<{kind} {n}>  ', color=self.t['accent'])
            self._write(p, title)
        if unit:
            unit = unit if unit.startswith('(') else f'(단위: {unit})'
            self._write(p, '\t' + unit, size=self.t['size'] - 2, bold=False, color=GRAY)

    counts, _back = None, False

    def _under(self, style, caption):
        """Object line styles; the ones under a caption sit close to it."""
        return {'개체': '개체 아래', '개체 붙임': '개체 사이'}[style] if caption else style

    @property
    def full(self):
        return mm(210 - self.margin[0] - self.margin[1])

    def _grid(self, rows, cols=None):
        """Lay cells out like HTML: a cell is text, a number, None or dict(text, span=, rows=, bold, color, fill, align)."""
        taken, out, width = set(), [], cols or 0
        for r, row in enumerate(rows):
            c = 0
            for cell in row:
                while (r, c) in taken:
                    c += 1
                d = dict(cell) if isinstance(cell, dict) else dict(text=cell)
                d.update(r=r, c=c, span=d.get('span', 1), rows=min(d.get('rows', 1), len(rows) - r))
                taken.update((r + i, c + j) for i in range(d['rows']) for j in range(d['span']))
                out.append(d)
                c += d['span']
            width = max(width, c)
        for r in range(len(rows)):  # short rows: the missing cells are left empty
            out += [dict(text='', r=r, c=c, span=1, rows=1) for c in range(width) if (r, c) not in taken]
        return out, width

    def _widths(self, cells, cols, total, size, kinds):
        need, bulk = [0.0] * cols, [0.0] * cols
        for d in cells:
            if d['span'] == 1:
                lines = str(d['shown']).split('\n')
                words = max((_em(w) for w in re.split(r'\s', ' '.join(lines))), default=0)
                line = max(map(_em, lines))
                keep = d.get('head') or kinds[d['c']] != 'text'
                need[d['c']] = max(need[d['c']], min(line, 9) if d.get('head') else line if keep else min(max(words, 5), 12))
                bulk[d['c']] = max(bulk[d['c']], min(line, 60))
        pad, unit = 4.6 * 72 / 25.4 / size, total / 100 / size  # everything in em of the cell font
        need = [n * 1.06 + pad for n in need]
        room = unit - sum(need)
        if room <= 0:
            return need
        lack = [max(0, b * 1.06 + pad - n) for n, b in zip(need, bulk)]  # what would keep each cell on one line
        k = min(1, room / sum(lack)) if sum(lack) else 0
        need = [n + x * k for n, x in zip(need, lack)]
        room = unit - sum(need)
        want = [2 if kind == 'text' else 1.2 for kind in kinds]
        return [n + room * w / sum(want) for n, w in zip(need, want)]

    def _heights(self, cells, rows, weights, size, least, pad=2.6):
        """Row heights in mm that hold the text, so 한글 and the preview start from the real size."""
        unit, out = self.width / 7200 * 25.4 / sum(weights), [least] * rows if isinstance(least, (int, float)) else list(least)
        for d in cells:
            if d['rows'] == 1:
                room = (sum(weights[d['c']:d['c'] + d['span']]) * unit - 4.4) * 72 / 25.4 / size
                n = sum(max(1, math.ceil(_em(x) * 0.98 / max(room, 1))) for x in str(d['shown']).split('\n'))
                out[d['r']] = max(out[d['r']], round(n * size * 1.35 * 25.4 / 72 + pad, 1))
        return out

    def table(self, head, rows, *, title=None, unit=None, source=None, total=False, emphasis=None, pick=None, merge=(), widths=None,
              align=None, row_height=None, size=None, note=None):
        """head: a row, or a list of rows (use span=/rows= in dict cells). rows: a row with one cell is a group heading.
        total: last row(s) are totals (True or a count). emphasis: row index (or list) to stress; pick: column index to stress.
        merge: column indexes whose equal neighbours down the rows are merged. align: 'lcr' letters per column."""
        rows = [list(r) for r in rows]
        if not rows:
            print(f'WARNING: table "{title or head}" has no rows; left out')
            return None
        hrows = [] if not head else [list(r) for r in head] if isinstance(head[0], (list, tuple)) else [list(head)]
        cols = max(self._grid(hrows)[1] if hrows else 0, max((self._grid([r])[1] for r in rows), default=1))
        rows = [[dict(text=r[0] if not isinstance(r[0], dict) else r[0]['text'], span=cols, group=True)] if len(r) == 1 and cols > 1
                and not isinstance(r[0], dict) else r for r in rows]
        for c in merge:  # equal neighbours down a column become one tall cell
            r = 0
            while r < len(rows):
                n = 1
                if len(rows[r]) > c and not isinstance(rows[r][c], dict):
                    while r + n < len(rows) and len(rows[r + n]) > c and rows[r + n][c] == rows[r][c]:
                        rows[r + n][c] = Ellipsis
                        n += 1
                    if n > 1:
                        rows[r][c] = dict(text=rows[r][c], rows=n)
                r += n
        rows = [[x for x in r if x is not Ellipsis] for r in rows]
        nh, nt = len(hrows), int(total)
        cells, cols = self._grid(hrows + rows, cols)
        n = nh + len(rows)
        heads = {d['c']: str(d['text'] or '') for d in cells if d['r'] < nh and d['span'] == 1}
        years = {c for c, h in heads.items() if YEAR_HEAD.match(h.strip())}
        first = [d['text'] for d in cells if d['c'] == 0 and d['r'] >= nh and isinstance(d['text'], int)]
        if first and all(1900 <= v <= 2100 for v in first):
            years.add(0)
        for d in cells:
            d['head'] = d['r'] < nh
            d['shown'] = '' if d['text'] is None and d['head'] else _num(d['text'], d['c'] in years)
        kinds = []
        for c in range(cols):
            vals = [d['shown'].strip().strip('*') for d in cells if d['c'] == c and not d['head'] and d['span'] == 1 and d['shown'] not in ('', '–')]
            number = bool(vals) and sum(bool(NUMERIC.match(v)) for v in vals) >= max(1, len(vals) * 0.7) and c not in years
            if re.match(r'(번호|순번|순위|연번|No\.?|#)$', heads.get(c, '').strip(), re.I):
                number, vals = False, vals or ['']
            kinds.append('num' if number else 'short' if vals and max(map(_em, vals)) <= 8 else 'text')
        size = size or self.cell_size
        W = self.width
        tall = row_height or (8.2 if len(rows) <= 6 else 7.4 if len(rows) <= 14 else 6.6)
        weights = list(widths or self._widths(cells, cols, W, size, kinds))
        tall = self._heights(cells, n, weights, size, tall, 2.1 if len(rows) > 14 else 2.6)
        flow = sum(tall) > 110
        self._caption('표', title, unit)
        flow = flow and self.box is None
        style = '개체 붙임' if (source or note) and not flow else '개체'
        style = '사이' if flow else self._under(style, title or unit)
        t = self._table(n, cols, weights, style=style, heights=tall, flow=flow,
                        margins=(2, 2, 0.8, 0.8) if len(rows) > 14 else (2, 2, 1.3, 1.3))
        if flow:
            self.long.append((self.sec, self.doc.sections[self.sec].paragraphs[-1], nh))
        look, ac, pale = self.t['table'], self.t['accent'], self.t['pale']
        stress = {emphasis} if isinstance(emphasis, int) else set(emphasis or ())
        letters = {'l': '표 본문', 'c': '표 가운데', 'r': '표 숫자'}
        default = {'num': '표 숫자', 'short': '표 가운데', 'text': '표 본문'}
        for d in sorted(cells, key=lambda d: (d['r'], d['c'])):
            r, c = d['r'], d['c']
            r2, c2 = r + d['rows'] - 1, c + d['span'] - 1
            if (r2, c2) != (r, c):
                t.merge_cells(r, c, r2, c2)
            head_, tot = d['head'], r >= n - nt and not d['head']
            row_on, col_on = (r - nh) in stress and not head_, pick is not None and c <= pick <= c2 and not d.get('group')
            fill = d.get('fill')
            if not fill:
                fill = (ac if look == 'solid' or col_on else pale) if head_ else pale if tot or row_on or col_on or d.get('group') else None
            strong = head_ and fill == ac
            top = (0.4, ac) if r == 0 else (0.25, ac) if r == nh or (r == n - nt and nt) else (0.12, LINE)
            bottom = (0.4, ac) if r2 == n - 1 else (0.25, ac) if r2 == nh - 1 or (nt and r2 == n - nt - 1) else (0.12, LINE)
            grid = look == 'open'
            t.set_cell_border_fill(r, c, self._borders(fill, top=top, bottom=bottom,
                                                       left=(0.12, 'FFFFFF' if strong else LINE) if c and (grid or strong) else None,
                                                       right=(0.12, 'FFFFFF' if strong else LINE) if c2 < cols - 1 and (grid or strong) else None))
            kind = kinds[c] if d['span'] == 1 else 'short'
            style = '표 머리글' if head_ else '표 본문' if d.get('group') else default[kind]
            if align and not head_ and not d.get('group') and c < len(align):
                style = letters[align[c]]
            if d.get('align'):
                style = letters[d['align'][0].lower()]
            if tot and not NUMERIC.match(d['shown'].strip()) and not d.get('align'):
                style = '표 가운데'
            fmt = {}
            if size != self.cell_size:
                fmt['size'] = size
            if d.get('bold') or tot or row_on or col_on or d.get('group'):
                fmt['bold'] = True
            color = d.get('color') or ('FFFFFF' if strong else ac if (row_on or col_on) and not head_ else None)
            if color:
                fmt['color'] = color
            self._write(self._para(style, t.cell(r, c)), d['shown'], **fmt)
        if nh:
            t.set_header_rows(nh, repeat=True)
        if flow:
            self.gap(8)  # the renderer starts what follows a split table a little too high
        if source or note:
            self.source(source, note)
        return t

    def source(self, source=None, note=None):
        """The line under a table or figure."""
        lines = ([f'※ {x}' for x in ([note] if isinstance(note, str) else note or [])]
                 + ([source if re.match(r'(자료|출처)', source) else f'자료: {source}'] if source else []))
        return self.text('\n'.join(lines), '출처')

    def form(self, rows, *, widths=None, heights=9, title=None, label_fill=True):
        """Fill-in form or fact sheet. A tuple ('성명',) is a label cell, a string is what is filled in ('' = blank to write in),
        dict cells take span=/rows=/label=True/height is per row: heights is mm or a list. Mark choices with □ / ■."""
        def norm(x):
            return dict(text=x[0], label=True) if isinstance(x, tuple) else x
        rows = [[norm(x) for x in r] for r in rows]
        cells, cols = self._grid(rows)
        n = len(rows)
        for d in cells:
            d['shown'] = '' if d['text'] is None else _num(d['text'])
        hs = self._heights(cells, n, list(widths or [1] * cols), self.cell_size, heights)
        flow = sum(hs) > 200
        self._caption('표', title, None)
        t = self._table(n, cols, widths or [1] * cols, style=self._under('개체', title), heights=hs, flow=flow and self.box is None, margins=(2.2, 2.2, 1, 1))
        ac = self.t['accent']
        for d in sorted(cells, key=lambda d: (d['r'], d['c'])):
            r, c = d['r'], d['c']
            r2, c2 = r + d['rows'] - 1, c + d['span'] - 1
            if (r2, c2) != (r, c):
                t.merge_cells(r, c, r2, c2)
            lab = d.get('label')
            t.set_cell_border_fill(r, c, self._borders(d.get('fill') or (self.t['pale'] if lab and label_fill else None),
                                                       top=(0.4, ac) if r == 0 else (0.12, '8A8F96'), bottom=(0.4, ac) if r2 == n - 1 else (0.12, '8A8F96'),
                                                       left=(0.12, '8A8F96') if c else None, right=(0.12, '8A8F96') if c2 < cols - 1 else None))
            style = {'l': '표 본문', 'c': '표 가운데', 'r': '표 숫자'}[(d.get('align') or ('c' if lab else 'l'))[0]]
            self._write(self._para(style, t.cell(r, c)), d['shown'],
                        **({'bold': True} if lab or d.get('bold') else {}), **({'color': d['color']} if d.get('color') else {}))
            if d.get('top'):
                t.cell(r, c).vertical_alignment = 'TOP'
        return t

    def schedule(self, periods, tasks, *, title=None, unit=None, source=None, name_width=None, label='구분'):
        """tasks: dict(name=, bars=[(from, to, text, strong)], owner=). Periods count from 1; text and strong are optional.
        periods: ['1월', ...] or with a second head row [('2027년', ['1분기', ...]), ('2028년', [...])]."""
        years = [(a, len(b)) for a, b in periods] if isinstance(periods[0], (list, tuple)) else []
        periods = [x for _, b in periods for x in b] if years else list(periods)
        owners, top = any(t.get('owner') for t in tasks), 1 + bool(years)
        first = 1 + owners
        lines = []  # (task, lane, bars)
        for task in tasks:
            lanes = []
            for bar in task.get('bars', []):
                a, b, text, strong = (list(bar) + ['', False])[:4] if len(bar) < 4 else bar
                if a > len(periods) or b < 1:
                    print(f'WARNING: bar {bar} of "{task["name"]}" is outside the periods; left out')
                    continue
                a, b = max(1, a), min(len(periods), b)
                for lane in lanes:
                    if all(b < x[0] or a > x[1] for x in lane):
                        lane.append((a, b, text, strong))
                        break
                else:
                    lanes.append([(a, b, text, strong)])
            lines += [(task, i, lane, max(1, len(lanes))) for i, lane in enumerate(lanes or [[]])]
        W, n = self.width, len(lines) + top
        name_w = name_width or min(0.34, max(0.16, max(_em(t['name']) for t in tasks) * self.cell_size * 100 / W + 0.03))
        rest = (1 - name_w - (0.13 if owners else 0)) / len(periods)
        self._caption('표', title, unit)
        t = self._table(n, first + len(periods), [name_w] + ([0.13] if owners else []) + [rest] * len(periods),
                        style=self._under('개체 붙임' if source else '개체', title or unit), heights=[7] * top + [8] * (n - top), margins=(1.5, 1.5, 0.8, 0.8))
        ac, look = self.t['accent'], self.t['table']
        solid = look == 'solid'
        inner = (0.12, 'FFFFFF' if solid else LINE)
        cells = [(0, c, top, 1, h) for c, h in enumerate([label] + (['담당'] if owners else []))]
        cells += [(top - 1, first + i, 1, 1, h) for i, h in enumerate(periods)]
        at = first
        for h, wide in years:
            cells.append((0, at, 1, wide, h))
            at += wide
        for r, c, tall, wide, h in cells:
            if tall > 1 or wide > 1:
                t.merge_cells(r, c, r + tall - 1, c + wide - 1)
            t.set_cell_border_fill(r, c, self._borders(ac if solid else self.t['pale'], top=(0.4, ac) if r == 0 else inner, bottom=(0.25, ac) if r + tall == top else inner, left=inner if c else None))
            self._write(self._para('표 머리글', t.cell(r, c)), h, **({'color': 'FFFFFF'} if solid else {}))
        for r, (task, lane, bars, lanes) in enumerate(lines, top):
            low = (0.4, ac) if r == n - 1 else (0.12, LINE)
            last = lane == lanes - 1
            if lane == 0:
                for c in range(first):
                    if lanes > 1:
                        t.merge_cells(r, c, r + lanes - 1, c)
                    t.set_cell_border_fill(r, c, self._borders(bottom=(0.4, ac) if r + lanes == n else (0.12, LINE), left=(0.12, LINE) if c else None))
                    self._write(self._para('표 본문' if c == 0 else '표 가운데', t.cell(r, c)), task['name'] if c == 0 else task.get('owner') or '')
            busy = set()
            for a, b, text, strong in bars:
                busy.update(range(a, b + 1))
                if b > a:
                    t.merge_cells(r, first + a - 1, r, first + b - 1)
                # white lines around the fill make it read as a bar inside the row
                t.set_cell_border_fill(r, first + a - 1, self._borders(ac if strong else self.t['mid'], top=(1.5, 'FFFFFF'), bottom=(1.5, 'FFFFFF') if not (last and r == n - 1) else low, left=(0.7, 'FFFFFF'), right=(0.7, 'FFFFFF')))
                self._write(self._para('표 가운데', t.cell(r, first + a - 1)), text, size=self.cell_size - 1, bold=True, color='FFFFFF' if strong else '1A1A1A')
            for c in range(1, len(periods) + 1):
                if c not in busy:
                    t.set_cell_border_fill(r, first + c - 1, self._borders(left=(0.12, 'DDE0E4'), bottom=low if last else None))
                    self._para('표 가운데', t.cell(r, first + c - 1))
        t.set_header_rows(top, repeat=True)
        if source:
            self.source(source)
        return t

    # ---------------------------------------------------------------- blocks
    def summary(self, message, points=(), *, ask=None, label='요약', ask_label='요청'):
        """The conclusion first: one message, (name, text) grounds, and what the reader should do."""
        ac, pale = self.t['accent'], self.t['pale']
        rows = [(None, message)] + list(points) + ([(ask_label, ask)] if ask else [])
        names = [_em(a) for a, _ in rows if a]
        left = min(max(names + [_em(label), 4]) * (self.t['size'] - 0.5) * 100 + mm(9), self.width * 0.28)
        cells = [dict(r=r, c=1, span=1, rows=1, shown=x) for r, (_, x) in enumerate(rows)]
        tall = self._heights(cells, len(rows), [left, self.width - left], self.t['size'] - 0.3, [11] + [8.4] * (len(rows) - 1), 3)
        t = self._table(len(rows), 2, [left, self.width - left], heights=tall, margins=(4, 3, 1.4, 1.4))
        for r, (name, text) in enumerate(rows):
            last = r == len(rows) - 1
            fill = ac if r == 0 else pale if name == ask_label and last and ask else None
            low = (0.4, ac) if last else (0.12, LINE)
            for c in (0, 1):
                t.set_cell_border_fill(r, c, self._borders(fill, top=(0.4, ac) if r == 0 else None, bottom=low))
            a, b = self._para('표 본문', t.cell(r, 0)), self._para('표 본문', t.cell(r, 1))
            s = self.t['size']
            if r == 0:
                self._write(a, label, size=s, bold=True, color='FFFFFF', font=self.t['head'])
                self._write(b, text, size=s + 1, bold=True, color='FFFFFF', font=self.t['head'])
            else:
                self._write(a, name, size=s - 0.5, bold=True, color=ac, font=self.t['head'])
                self._write(b, text, size=s - 0.5, **({'bold': True} if fill else {}))
        return t

    def kpis(self, items):
        """items: dict(label=, value=, unit=, note=, tone='bad'); three or four. (label, value, unit, note) tuples work too."""
        items = [it if isinstance(it, dict) else dict(zip(('label', 'value', 'unit', 'note'), it)) for it in items]
        n, ac = len(items), self.t['accent']
        s, col = self.t['size'], self.width / n / 100 - 17
        notes = max((math.ceil(_em(it.get('note') or '') * (s - 1.5) * 1.04 / col) for it in items), default=0)
        tall = ((s - 1.5) * 1.4 * (1 + notes) + (s + 11) * 1.35 + 4 + 2 * bool(notes)) * 25.4 / 72 + 5
        t = self._table(1, n, [1] * n, heights=[tall], margins=(4, 2, 2.5, 2.5))
        for c, it in enumerate(items):
            t.set_cell_border_fill(0, c, self._borders(None, top=(0.4, ac), bottom=(0.12, LINE), left=(0.12, LINE) if c else None))
            t.cell(0, c).vertical_alignment = 'TOP'
            cell, tone = t.cell(0, c), BAD if it.get('tone') == 'bad' else ac
            value = _num(it.get('value'), bool(YEAR_HEAD.match(it['label'])))
            unit = it.get('unit') or ''
            room = (self.width / n - mm(7)) / 100  # pt
            big = min(s + 11, max(s, (room - (_em(unit) + 0.4) * s) / max(_em(value), 1) * 0.95))
            self._write(self._para('작은 글', cell), it['label'], color='3C4043', bold=True)
            p = self._write(self._para('표 본문', cell), value, size=round(big, 1), bold=True, color=tone, font=self.t['head'])
            if unit:
                self._write(p, (' ' if len(unit) > 1 else '') + unit, size=s, bold=True, color=tone, font=self.t['head'])
            if it.get('note'):
                self._write(self._para('작은 글', cell), it['note'])
        return t

    def callout(self, label, text, notes=None):
        """One point to stop at; at most one a page."""
        s = self.t['size']
        lines = math.ceil(_em(text) * (s - 0.5) * 1.04 / (self.width / 100 - 29))
        t = self._table(1, 1, heights=[(s * 1.35 + lines * (s - 0.5) * 1.65) * 25.4 / 72 + 6.5], margins=(5, 5, 2.5, 2.5))
        t.set_cell_border_fill(0, 0, self._borders(self.t['pale'], top=(0.4, self.t['accent'])))
        self._write(self._para('표 본문', t.cell(0, 0)), label, bold=True, color=self.t['accent'], size=self.t['size'], font=self.t['head'])
        self._write(self._para('본문', t.cell(0, 0)), text, notes, size=self.t['size'] - 0.5)
        return t

    def note(self, *texts):
        """※ lines in small type."""
        for x in texts:
            self.text('※ ' + x, '작은 글')

    def split(self, ratio, *parts):
        """Side by side: k.split([1, 1], lambda: ..., lambda: ...)."""
        t = self._table(1, len(parts), ratio, heights=[20], margins=(0, 0, 0, 0))
        for c, part in enumerate(parts):
            cell = t.cell(0, c)
            cell.vertical_alignment = 'TOP'
            cell.set_margins(left=mm(2.5) if c else 0, right=mm(2.5) if c < len(parts) - 1 else 0, top=0, bottom=0)
            with self.inside(cell):
                part()
        return t

    def signoff(self, roles, names=None, *, label='결재', align='RIGHT', width=None):
        """결재란. names: what is already signed, {'담당': '김민수\\n12. 17.'} or a list."""
        names = names if isinstance(names, dict) else dict(zip(roles, names or []))
        n = len(roles)
        w = [7] + [width or 21] * n
        t = self._table(2, n + 1, w, width=mm(sum(w)), heights=[6.5, 15], margins=(0.5, 0.5, 0.3, 0.3), align=align)
        t.merge_cells(0, 0, 1, 0)
        ln = (0.12, '333333')
        for r in range(2):
            for c in range(n + 1):
                if (r, c) != (1, 0):
                    t.set_cell_border_fill(r, c, self._borders(self.t['pale'] if r == 0 else None, top=ln, bottom=ln, left=ln, right=ln))
        self._write(self._para('표 가운데', t.cell(0, 0)), '\n'.join(label), size=9.5, bold=True, font=self.t['head'])
        for c, role in enumerate(roles, 1):
            self._write(self._para('표 가운데', t.cell(0, c)), role, size=9.5, font=self.t['head'])
            self._write(self._para('표 가운데', t.cell(1, c)), names.get(role) or '', size=9.5)
        return t

    def masthead(self, title, *, kind=None, meta=(), sign=None, names=None):
        """Top of a one- or two-page document. meta: (label, value) pairs; sign: 결재란 roles."""
        ac = self.t['accent']
        longest = max(_em(x) for x in title.split('\n'))
        if sign and (self.width - mm(10 + 19 * len(sign))) / 100 / longest < self.t['size'] + 3:  # too narrow beside the title
            self.signoff(sign, names, width=19)
            sign = None
        if sign:
            w = mm(7 + 19 * len(sign) + 3)
            t = self._table(1, 2, [self.width - w, w], heights=[24], margins=(0, 0, 0, 0))
            with self.inside(t.cell(0, 1)):
                self.signoff(sign, names, width=19)
                self.box.paragraphs[0].spacing_before_pt = 0
                self.box.paragraphs[0].spacing_after_pt = 0
            t.cell(0, 0).vertical_alignment = 'BOTTOM'
            t.cell(0, 0).set_margins(right=mm(4), left=0, top=0, bottom=0)
            box = t.cell(0, 0)
        else:
            box = None
        with self.inside(box) if box is not None else _nothing():
            room = self.width / 100
            if kind:
                self.text(kind, '표지', color=ac, bold=True, size=self.t['size'])
            size = min(self.t['size'] + 9, max(self.t['size'] + 3, room / longest * 0.97))
            self.text(title, '문서 제목', size=round(size * 2) / 2)
        if meta:
            meta = [m for m in meta if m[1]]
            t = self._table(1, 1, heights=[7.5], margins=(0, 0, 1.2, 1.2))
            t.set_cell_border_fill(0, 0, self._borders(None, top=(0.4, ac), bottom=(0.12, LINE)))
            p = self._para('표 본문', t.cell(0, 0))
            for i, (a, b) in enumerate(meta):
                self._write(p, ('     ' if i else '') + a + '  ', size=self.t['size'] - 1.5, color=GRAY)
                self._write(p, str(b), size=self.t['size'] - 1.5)

    # ---------------------------------------------------------------- figures
    def picture(self, image, width_mm=None, *, alt='', p=None):
        """image: path or PNG/JPEG/GIF/BMP bytes, placed like a character."""
        data = open(image, 'rb').read() if isinstance(image, str) else image
        kind = 'png' if data[:4] == b'\x89PNG' else 'jpg' if data[:2] == b'\xff\xd8' else 'gif' if data[:3] == b'GIF' else 'bmp'
        px = image_size(data)
        w = min(mm(width_mm) if width_mm else px[0] * 75, self.width)
        item = self.doc.media.add_image(data, kind)
        pic = (p or self._para('개체')).add_picture(item.id if hasattr(item, 'id') else item, width=w, height=round(w * px[1] / px[0]), treat_as_char=True)
        fix_picture(pic, px)
        if alt:
            pic.element.find(HP + 'shapeComment').text = alt
        return pic

    def figure(self, chart=None, *, image=None, title=None, unit=None, source=None, note=None, aside=None, height=62, width_mm=None, alt=None):
        """chart: a k.column/bar/line/stack/waterfall(...) result, or image=path. aside: dict(big=, text=) beside it."""
        box_w = self.width
        style = '개체 붙임' if source or note else '개체'
        if (title or unit) and self.box is None:  # title and picture in one table, so no reader can part them at a page end
            t = self._table(2, 1, style=style, heights=[7, height], margins=(0, 0, 0, 0))
            with self.inside(t.cell(0, 0)):
                self._caption('그림', title, unit)
                self.box.paragraphs[0].spacing_before_pt = 0
            with self.inside(t.cell(1, 0)):
                pic = self.figure(chart, image=image, aside=aside, height=height, width_mm=width_mm, alt=alt or title)
                self.box.paragraphs[0].spacing_before_pt = self.box.paragraphs[0].spacing_after_pt = 0
            if source or note:
                self.source(source, note)
            return pic
        self._caption('그림', title, unit)
        style = self._under(style, title or unit)
        if aside:
            t = self._table(1, 2, [0.7, 0.3], style=style, heights=[height], margins=(0, 0, 0, 0))
            side = t.cell(0, 1)
            side.set_margins(left=mm(5), right=0, top=0, bottom=0)
            with self.inside(side):
                if aside.get('big'):
                    room = self.width / 100 / _em(aside['big'])
                    self.text(aside['big'], '표지', bold=True, size=round(min(self.t['size'] + 14, room), 1), color=BAD if aside.get('tone') == 'bad' else self.t['accent'])
                self.text(aside.get('text', ''), '표 본문', size=self.t['size'] - 0.5)
            box = t.cell(0, 0)
            box_w = box.width
        else:
            box = None
        with self.inside(box) if box is not None else _nothing():
            p = self._para(style if box is None else '개체')
            if box is not None:
                p.spacing_before_pt = p.spacing_after_pt = 0
            if chart is not None:
                svg = chart(box_w / 7200 * 25.4, height)
                pic = self.picture(svg_png(svg), box_w / 7200 * 25.4, alt=alt or '차트', p=p)
            else:
                pic = self.picture(image, width_mm or box_w / 7200 * 25.4, alt=alt or '', p=p)
                if box is None:
                    p.alignment = 'CENTER'
        if source or note:
            self.source(source, note)
        return pic

    def _palette(self):
        return dict(accent=self.t['accent'], mid=self.t['mid'], pale=self.t['pale'], font='Noto Sans CJK KR')

    # each returns a function (width mm, height mm) -> svg; values may be negative, zero or None (a gap)
    def column(self, cats, values=None, *, series=None, highlight=None, target=None, fmt=None):
        return lambda w, h: hwpcharts.column(self._palette(), w, h, cats, values, series, highlight, target, fmt)

    def bar(self, cats, values, *, highlight=None, fmt=None):
        return lambda w, h: hwpcharts.bar(self._palette(), w, h, cats, values, highlight, fmt)

    def line(self, cats, series, *, target=None, fmt=None, zero=False):
        return lambda w, h: hwpcharts.line(self._palette(), w, h, cats, series, target, fmt, zero)

    def stack(self, cats, series, *, percent=True, fmt=None):
        return lambda w, h: hwpcharts.stack(self._palette(), w, h, cats, series, percent, fmt)

    def waterfall(self, cats, values, *, fmt=None):
        return lambda w, h: hwpcharts.waterfall(self._palette(), w, h, cats, values, fmt)

    # ---------------------------------------------------------------- pages
    def _setup(self, margins, landscape=False, running=0):
        left, right, top, bottom = margins
        self.doc.page.setup(paper_size='A4', orientation='landscape' if landscape else 'portrait', margin_left_mm=left, margin_right_mm=right,
                            margin_top_mm=top, margin_bottom_mm=bottom, header_margin_mm=running, footer_margin_mm=running, section=self.sec)

    def _running(self, width):
        """Header and footer of the current section."""
        page, sec = self.doc.page, self.sec
        head = self.header if isinstance(self.header, str) else ' '.join(self.title.split()) if self.header else ''
        if head:
            h = page.set_header(text='', section=sec)
            self._running_line(h, '머리말', head, width, right=self.org)
        if self.footer is not None:
            before = '' if self.footer == 'page' else self.footer
            children = [dict(type='run', text='- '), dict(type='page_number', page_number='page'), dict(type='run', text=' -')]
            f = page.set_footer(content=[dict(align='CENTER', children=children)], section=sec)
            st = self.S.resolve('쪽 번호')
            for extra in list(f.element.iter(HP + 'pageNum')):  # python-hwpx 7 adds a second page number; 한글 itself writes only autoNum here
                run = extra.getparent().getparent()
                run.getparent().remove(run)
            for p in f.paragraphs:
                p.style_id_ref, p.para_pr_id_ref, p.char_pr_id_ref = st.id, st.para_pr_id_ref, st.char_pr_id_ref
            if before:
                p.runs[0].text = f'{before}   - '

    def _running_line(self, hf, style, text, width, right=''):
        st = self.S.resolve(style)
        p = hf.paragraphs[0]
        border = self.S.ensure_border_fill(sides=dict(left=None, right=None, top=None, bottom=dict(width_mm=0.12, color='#' + LINE)))
        p.style_id_ref, p.char_pr_id_ref = st.id, st.char_pr_id_ref
        p.para_pr_id_ref = self.S.ensure_paragraph_format(
            base_para_pr_id_ref=st.para_pr_id_ref, tab_pr_id_ref=self.S.ensure_tab_definition(tab_stops=[dict(pos=width - 20, type='RIGHT', leader='NONE')]),
            border=dict(borderFillIDRef=border, offsetLeft=0, offsetRight=0, offsetTop=0, offsetBottom=140, connect=0, ignoreMargin=0))
        room = width / 850  # em of the header letters
        p.add_run(text + (f'\t{right}' if right and right != text and _em(text) + _em(right) + 3 < room else ''), char_pr_id_ref=st.char_pr_id_ref)

    def _start_body(self):
        self.body_from = self.sec
        self.counts = {}
        self._setup(self.margin, running=10)
        self._running(self.full)
        if self.sec:
            self.doc.page.set_start_numbers(page=1, section=self.sec)

    def _next_section(self):
        self.doc.add_section()
        self.sec += 1
        self.doc.page.set_start_numbers(page=0, section=self.sec)  # go on counting
        self.fresh = True

    @contextmanager
    def landscape(self):
        """with k.landscape(): wide tables on landscape pages of their own."""
        if self.body_from is None:
            self._start_body()
        else:
            self._next_section()
        self._back, self.landscape_on = False, True
        m = self.margin
        self._setup((m[2], m[3] + 3, m[0], m[1]), landscape=True, running=10)
        self._running(self.width)
        yield
        self.landscape_on, self._back = False, True

    def toc(self, title='목 차', levels=2):
        """Contents with page numbers (a real 한글 차례 field). What follows continues on the same page."""
        self._para('사이')
        self._toc = (self.sec, len(self.doc.sections[self.sec].paragraphs) - 1, title, levels)

    # ---------------------------------------------------------------- covers
    def cover(self, look='official', *, title, kind='', subtitle='', message='', meta=(), org=None, date='', mark='', numbers=()):
        """look: official (정부·공공), block (colour half page), side (colour column), editorial (large title, numbers).
        Break a long title with \\n. Leave out what the user has not given.
        numbers: up to three items as in kpis()."""
        if self.body_from is not None:
            raise ValueError('cover() must be the first call')
        self.body_from = -1  # keeps _para from starting the body
        org = self.org if org is None else org
        meta = [(a, b) for a, b in meta if b]
        getattr(self, f'_cover_{look}')(title, kind, subtitle, message, meta, org, date, mark, list(numbers)[:3])
        self.body_from = None
        self._next_section()

    def _title_size(self, title, room_mm, big):
        fit = room_mm * 72 / 25.4 / max(_em(x) for x in title.split('\n')) * 0.96
        return round(min(big, fit) * 2) / 2 if fit >= 21 else 24 if big > 24 else 17  # a very long line wraps instead

    def _say(self, cell, text, size, *, color=None, bold=False, align='LEFT', after=0, spacing=130):
        p = self._write(self._para('표지', cell), text, size=size, bold=bold, **({'color': color} if color else {}))
        p.alignment, p.spacing_after_pt, p.line_spacing = align, after, spacing
        return p

    def _cover_official(self, title, kind, subtitle, message, meta, org, date, mark, numbers):
        self._setup((25, 25, 25, 25))
        ac = self.t['accent']
        t = self._table(6, 1, heights=[12, 48, 62, 68, 20, 30], margins=(2, 2, 0, 0))
        self.doc.paragraphs[0].spacing_before_pt = 0
        self._say(t.cell(0, 0), mark, 11, align='RIGHT', color=GRAY)
        self._say(t.cell(1, 0), kind, 16, align='CENTER', bold=True, color=GRAY, after=8)
        t.cell(1, 0).vertical_alignment = 'BOTTOM'
        t.cell(1, 0).set_margins(left=0, right=0, top=0, bottom=mm(5))
        t.set_cell_border_fill(2, 0, self._borders(None, top=(1.0, ac), bottom=(1.0, ac)))
        self._say(t.cell(2, 0), title, self._title_size(title, 150, 32), align='CENTER', bold=True, spacing=140)
        if subtitle:
            self._say(t.cell(2, 0), subtitle, 14, align='CENTER', color=GRAY, spacing=170)
        t.cell(3, 0).vertical_alignment = 'TOP'
        t.cell(3, 0).set_margins(left=0, right=0, top=mm(8), bottom=0)
        if message:
            self._say(t.cell(3, 0), message, 13, align='CENTER', after=12)
        if meta:
            with self.inside(t.cell(3, 0)):
                m = self._table(len(meta), 2, [0.3, 0.7], width=mm(100), heights=[8.5] * len(meta), align='CENTER')
                for i, (a, b) in enumerate(meta):
                    for c in (0, 1):
                        m.set_cell_border_fill(i, c, self._borders(None, bottom=(0.12, LINE), top=(0.12, LINE) if i == 0 else None))
                    self._say(m.cell(i, 0), a, 11.5, bold=True, color=ac)
                    self._say(m.cell(i, 1), b, 11.5)
        self._say(t.cell(4, 0), date, 16, align='CENTER', bold=True)
        self._say(t.cell(5, 0), org, 22, align='CENTER', bold=True)

    def _cover_block(self, title, kind, subtitle, message, meta, org, date, mark, numbers):
        self._setup((0, 0, 0, 0))
        t = self._table(4, 1, heights=[30, 128, 100, 37], margins=(24, 24, 0, 0))
        self.doc.paragraphs[0].spacing_before_pt = 0
        ac = self.t['accent']
        for r in (0, 1):
            t.set_cell_border_fill(r, 0, self._borders(ac))
        self._say(t.cell(0, 0), kind + (f'\t{mark}' if mark else ''), 13, bold=True, color='FFFFFF')
        t.cell(0, 0).vertical_alignment = 'BOTTOM'
        t.cell(1, 0).vertical_alignment = 'BOTTOM'
        t.cell(1, 0).set_margins(left=mm(24), right=mm(24), top=0, bottom=mm(12))
        self._say(t.cell(1, 0), title, self._title_size(title, 160, 38), bold=True, color='FFFFFF', after=12, spacing=125)
        if subtitle:
            self._say(t.cell(1, 0), subtitle, 14, color='FFFFFF', spacing=150)
        t.cell(2, 0).vertical_alignment = 'TOP'
        if message:
            self._say(t.cell(2, 0), message, 13, bold=True, color=ac, spacing=160).spacing_before_pt = 26
        else:
            self._say(t.cell(2, 0), '', 12).spacing_before_pt = 14
        self._cover_meta(t.cell(2, 0), meta, 110)
        t.cell(3, 0).vertical_alignment = 'TOP'
        self._say(t.cell(3, 0), org, 17, bold=True)
        self._say(t.cell(3, 0), date, 11.5, color=GRAY)

    def _cover_meta(self, cell, meta, width):
        if not meta:
            return
        with self.inside(cell):
            m = self._table(len(meta), 2, [0.28, 0.72], width=mm(width), heights=[8.5] * len(meta), margins=(0, 2, 1, 1))
            for i, (a, b) in enumerate(meta):
                for c in (0, 1):
                    m.set_cell_border_fill(i, c, self._borders(None, bottom=(0.12, LINE)))
                self._say(m.cell(i, 0), a, 10.5, color=GRAY)
                self._say(m.cell(i, 1), b, 10.5, bold=True)

    def _cover_side(self, title, kind, subtitle, message, meta, org, date, mark, numbers):
        self._setup((0, 0, 0, 0))
        t = self._table(3, 2, [58, 152], heights=[95, 120, 82], margins=(16, 18, 0, 0))
        t.set_position(treat_as_char=False, text_wrap='IN_FRONT_OF_TEXT', vertical_relative_to='PAPER', horizontal_relative_to='PAPER',
                       vertical_alignment='TOP', horizontal_alignment='LEFT')  # full height without pushing out a second page
        self.doc.paragraphs[0].spacing_before_pt = 0
        ac = self.t['accent']
        for r in range(3):
            t.set_cell_border_fill(r, 0, self._borders(ac))
        for r in range(3):
            t.cell(r, 0).set_margins(left=mm(11), right=mm(6), top=mm(24), bottom=mm(24))
            t.cell(r, 1).set_margins(left=mm(16), right=mm(18), top=0, bottom=mm(24) if r == 2 else 0)
        t.cell(0, 0).vertical_alignment = 'TOP'
        self._say(t.cell(0, 0), kind, 13, bold=True, color='FFFFFF')
        t.cell(2, 0).vertical_alignment = 'BOTTOM'
        self._say(t.cell(2, 0), date, 11, color='FFFFFF')
        t.cell(1, 1).vertical_alignment = 'TOP'
        t.cell(0, 1).vertical_alignment = 'BOTTOM'
        self._say(t.cell(0, 1), mark, 11, color=GRAY)
        self._say(t.cell(1, 1), title, self._title_size(title, 116, 34), bold=True, after=12, spacing=125)
        if subtitle or message:
            self._say(t.cell(1, 1), subtitle or message, 13, color=ac, spacing=160, after=16)
        self._cover_meta(t.cell(1, 1), meta, 112)
        t.cell(2, 1).vertical_alignment = 'BOTTOM'
        self._say(t.cell(2, 1), org, 16, bold=True)

    def _cover_editorial(self, title, kind, subtitle, message, meta, org, date, mark, numbers):
        self._setup((26, 26, 28, 24))
        ac = self.t['accent']
        t = self._table(5, 1, heights=[14, 96, 62, 46, 24], margins=(0, 0, 0, 0))
        self.doc.paragraphs[0].spacing_before_pt = 0
        t.set_cell_border_fill(0, 0, self._borders(None, bottom=(0.7, ac)))
        self._say(t.cell(0, 0), kind + (f'   {mark}' if mark else ''), 12, bold=True, color=ac)
        t.cell(1, 0).vertical_alignment = 'BOTTOM'
        self._say(t.cell(1, 0), title, self._title_size(title, 156, 40), bold=True, spacing=120, after=14)
        t.cell(2, 0).vertical_alignment = 'TOP'
        t.cell(2, 0).set_margins(left=0, right=0, top=mm(6), bottom=0)
        if subtitle:
            self._say(t.cell(2, 0), subtitle, 14, color=GRAY, after=6, spacing=150)
        if message:
            self._say(t.cell(2, 0), message, 15, color=ac, bold=True, spacing=160)
        if numbers:
            with self.inside(t.cell(3, 0)):
                self.kpis(numbers)
        else:
            self._cover_meta(t.cell(3, 0), meta, 110)
        t.set_cell_border_fill(4, 0, self._borders(None, top=(0.12, LINE)))
        line = '     '.join(f'{a}  {b}' for a, b in meta) if numbers else ''
        self._say(t.cell(4, 0), org, 15, bold=True, after=2)
        self._say(t.cell(4, 0), '     '.join(x for x in (date, line) if x), 10.5, color=GRAY)

    # ---------------------------------------------------------------- whole documents
    def letter(self, *, agency, to, subject, body, slogan='', via='', attachments=(), sender='', signers=(), cooperation='',
               doc_no='', date='', received='', address='', homepage='', contact='', disclosure='', recipients=()):
        """공문(시행문): 두문 · 본문 · 결문. body: official list (one item gets no number). signers: [('주무관', '김민수'), ...].
        끝. is added after the attachments or the last sentence. recipients: writes 수신자 참조 and the list."""
        body = [body] if isinstance(body, str) else list(body)
        s = self.t['size']
        if slogan:
            self.text(slogan, '작은 글', align='CENTER')
        self.text(agency, '기관명', size=s + 10).spacing_after_pt = 16
        self.text(f'수신  {"수신자 참조" if recipients else to}', '본문').spacing_after_pt = 3
        self.text(f'(경유)  {via}'.rstrip(), '본문').spacing_after_pt = 3
        t = self._table(1, 1, heights=[9], margins=(0, 0, 0.5, 1.5))
        t.set_cell_border_fill(0, 0, self._borders(None, bottom=(0.4, '333333')))
        self._write(self._para('표 본문', t.cell(0, 0)), f'제목  {subject}', bold=True, size=s + 0.5)
        self.gap(4)
        end = '  끝.'
        att = list(attachments)

        def close(items):  # put 끝. after the last written item
            for i in range(len(items) - 1, -1, -1):
                if isinstance(items[i], (list, tuple)):
                    items[i] = close(list(items[i]))
                else:
                    items[i] = str(items[i]) + end
                return items
        table_last = callable(body[-1])
        if not att and not table_last:
            body = close(body)
        if len(body) == 1 and not table_last:
            self.p(body[0])
        else:
            n, items = 1, []
            for x in body + [None]:  # a function among the items puts a table or figure there
                if x is None or callable(x):
                    n = self.list(items, 'official', start=n) if items else n
                    items = []
                    if x:
                        x()
                else:
                    items.append(x)
        if not att and table_last:
            self.text(end, '본문')
        if att:
            self.gap(8)
            for i, a in enumerate(att, 1):
                mark = ('붙임  ' if i == 1 else '　　  ') + (f'{i}. ' if len(att) > 1 else '')
                p = self.text(f'{mark}{a}{end if i == len(att) else ""}', '본문')
                p.spacing_after_pt = 1
        # 결문 sits at the foot of the last page
        lines = []
        if signers:
            lines.append('     '.join(f'{a}  **{b}**' for a, b in signers))
        if cooperation:
            lines.append(f'협조자  {cooperation}')
        if doc_no:
            lines.append(f'시행  {doc_no}{f" ({date})" if date else ""}          접수  {received}'.rstrip())
        if address or homepage:
            lines.append('  /  '.join(x for x in (address, homepage) if x))
        if contact or disclosure:
            lines.append('  /  '.join(x for x in (contact, disclosure) if x))
        p = self._para('사이')
        rows = 1 + bool(recipients) + 1
        t = self._table(rows, 1, heights=[18] + ([8] if recipients else []) + [5 * max(1, len(lines))], margins=(0, 0, 1.5, 1.5), p=p)
        t.set_position(treat_as_char=False, text_wrap='TOP_AND_BOTTOM', vertical_relative_to='PAGE', vertical_alignment='BOTTOM',
                       horizontal_relative_to='COLUMN', horizontal_alignment='LEFT')
        self._write(self._para('기관명', t.cell(0, 0)), sender or agency, size=s + 7)
        if recipients:
            self._write(self._para('표 본문', t.cell(1, 0)), f'수신자  {", ".join(recipients)}')
        t.set_cell_border_fill(rows - 1, 0, self._borders(None, top=(0.5, '333333')))
        for x in lines:
            self._write(self._para('표 본문', t.cell(rows - 1, 0)), x, size=s - 2)

    def press(self, *, title, subtitle='', body, org=None, release='', embargo='', contacts=(), attachments=(), quote=None):
        """보도자료. subtitle: '- …' lines; body: paragraphs, or dicts passed to figure/table; contacts: [(부서, 역할, 이름, 전화)]."""
        ac = self.t['accent']
        t = self._table(1, 2, [0.62, 0.38], heights=[18], margins=(0, 0, 1, 2))
        for c in (0, 1):
            t.set_cell_border_fill(0, c, self._borders(None, bottom=(1.0, ac)))
        self._write(self._para('표지', t.cell(0, 0)), '보도자료', size=30, bold=True, color=ac)
        self._write(self._para('표 숫자', t.cell(0, 1)), org or self.org, size=self.t['size'] + 3, bold=True, font=self.t['head'])
        facts = [(a, b) for a, b in (('보도시점', embargo), ('배포', release)) if b]
        if facts:
            self.form([[x for a, b in facts for x in ((a,), b)]], widths=[w for _ in facts for w in (22, self.width / 283.5 / len(facts) - 22)], heights=8.5)
        size = self._title_size(title, self.width / 7200 * 25.4, self.t['size'] + 10)
        p = self.text(title, '문서 제목', align='CENTER', size=size, color=ac)
        p.spacing_before_pt, p.spacing_after_pt = 16, 6
        for x in [subtitle] if isinstance(subtitle, str) and subtitle else subtitle or []:
            self.text(x, '본문', align='CENTER', bold=True).spacing_after_pt = 2
        self.gap(8)
        for x in body:
            x() if callable(x) else self.list(x, 'gaejo') if isinstance(x, (list, tuple)) else self.p(x)
        if quote:
            self.callout(*quote)
        if attachments:
            for i, a in enumerate(attachments, 1):
                self.text(('붙임  ' if i == 1 else '　　  ') + (f'{i}. ' if len(attachments) > 1 else '') + a + ('  끝.' if i == len(attachments) else ''), '본문').spacing_after_pt = 1
        if contacts:
            self.gap(6)
            self.table(['담당 부서', '구분', '이름', '전화'], [list(c) for c in contacts], merge=(0,), row_height=7.4, align='cccc')

    def attachments(self, items):
        """붙임 1. … 끝."""
        for i, a in enumerate(items, 1):
            self.text(('붙임  ' if i == 1 else '　　  ') + (f'{i}. ' if len(items) > 1 else '') + a + ('  끝.' if i == len(items) else ''), '본문').spacing_after_pt = 1

    def signatures(self, parties, date=''):
        """Date and signing lines: [('신청인', '')] -> 신청인: ____ (서명 또는 인)."""
        if date is not None:
            self.text(date or '20    년      월      일', '본문', align='CENTER').spacing_before_pt = 10
        for role, name in parties:
            self.text(f'{role}   {name or "                    "}   (서명 또는 인)', '본문', align='RIGHT')

    # ---------------------------------------------------------------- save
    def save(self, path):
        """Writes path (.hwpx). A .hwp path writes the .hwpx beside it as well. Works on a copy, so it can be called again."""
        base, ext = os.path.splitext(os.path.abspath(path))
        at = lambda sec, p: [q.element for q in self.doc.sections[sec].paragraphs].index(p.element)
        heads = [(level, sec, at(sec, p)) for level, _, p, sec, _ in self.heads]
        long = [(sec, at(sec, p), nh) for sec, p, nh in self.long]
        doc = HwpxDocument.open(self.doc.to_bytes())
        heads = [(level, sec, doc.sections[sec].paragraphs[i]) for level, sec, i in heads]
        long = [(sec, doc.sections[sec].paragraphs[i], nh) for sec, i, nh in long]
        doc.tables.fix_page_overflow()
        toc = None
        if self._toc:
            sec, index, title, levels = self._toc
            heads = [h for h in heads if h[0] <= levels]
            if heads:
                toc = doc.refs.add_table_of_contents(index=index, section=sec, title=title, levels=levels)
                self._dress_toc(doc, toc)
            else:
                print('WARNING: toc() without headings; left out')
        try:
            for sec, p, nh in long:  # a page must not end with a table's title and head alone
                if ask_renderer(doc, '--rows', [(sec, p)])[0] < nh + 2:
                    body = list(doc.sections[sec].paragraphs)
                    i = [q.element for q in body].index(p.element)
                    while i > 1 and body[i - 1].keep_with_next:
                        i -= 1
                    body[i].page_break = True
            if toc:
                first, *pages = ask_renderer(doc, '--pages', [(self.body_from, doc.sections[self.body_from].paragraphs[0]), *[h[1:] for h in heads]])
                for entry, page in zip(toc.entries, pages):
                    _set_toc_page(entry.paragraph, str(page - first + 1), entry.paragraph.style.char_pr_id_ref)
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            print('WARNING: the pages were not checked, so the contents table has no page numbers:', getattr(error, 'stderr', '') or error)
        if toc:
            toc.refresh_on_open = False
        _as_hancom_writes(doc)
        doc.reset_caret()
        done = [write(doc, base + '.hwpx')]
        if ext.lower() == '.hwp':
            done.append(write(doc, base + '.hwp'))
        print('saved', *dict.fromkeys(done))
        return done[-1]

    def _dress_toc(self, doc, toc):
        """python-hwpx writes the contents in the default letters."""
        for i, p in enumerate([toc.paragraph] + [e.paragraph for e in toc.entries]):
            st = p.style if i else doc.styles.resolve('차례 제목')
            p.style_id_ref, p.para_pr_id_ref, p.char_pr_id_ref = st.id, st.para_pr_id_ref, st.char_pr_id_ref


def ask_renderer(doc, question, places):
    """render.mjs --pages / --rows for (section number, paragraph) places."""
    with tempfile.TemporaryDirectory() as tmp:
        with open(f'{tmp}/t.hwpx', 'wb') as f:
            f.write(doc.to_bytes())
        where = [f'{s}:{[q.element for q in doc.sections[s].paragraphs].index(p.element)}' for s, p in places]
        return json.loads(render('t.hwpx', question, *where, cwd=tmp).splitlines()[-1])


def render(*args, cwd=None):
    return subprocess.run(['node', RENDER, *args], capture_output=True, text=True, check=True, cwd=cwd).stdout


def _as_hancom_writes(doc):
    """Small differences from the files 한글 saves: no binDataList, every style attribute, the picture's image first, whole tabs."""
    header = doc.parts.headers[0].element
    for x in list(header.iter('{*}binDataList')):
        x.getparent().remove(x)
    for x in header.iter('{*}style'):
        for k, v in (('engName', ''), ('lockForm', '0')):
            if x.get(k) is None:
                x.set(k, v)
    for section in doc.sections:
        for pic in section.element.iter(HP + 'pic'):
            pic.find(HP + 'renderingInfo').addnext(pic.find('{*}img'))
        for tab in section.element.iter(HP + 'tab'):
            if tab.get('width') is None:  # 한글 works the width out again; the kit's own tabs are all right tabs
                tab.set('width', '4000'), tab.set('leader', '0'), tab.set('type', '2')


@contextmanager
def _nothing():
    yield


def _set_toc_page(p, page, ref):
    """The page number goes behind the entry's tab."""
    for t in p.element.iter(HP + 't'):
        tab = t.find(HP + 'tab')
        if tab is not None:
            tab.tail = page
            p.clear_layout_cache()
            return
    p.add_run('\t' + page, char_pr_id_ref=ref)


def image_size(data):
    if data[:4] == b'\x89PNG':
        return int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
    if data[:3] == b'GIF':
        return int.from_bytes(data[6:8], 'little'), int.from_bytes(data[8:10], 'little')
    if data[:2] == b'BM':
        return int.from_bytes(data[18:22], 'little'), abs(int.from_bytes(data[22:26], 'little', signed=True))
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        m, n = data[i + 1], int.from_bytes(data[i + 2:i + 4], 'big')
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(data[i + 7:i + 9], 'big'), int.from_bytes(data[i + 5:i + 7], 'big')
        i += 2 + n
    raise ValueError('not a PNG, JPEG, GIF or BMP image')


def fix_picture(pic, px):
    """한글 writes a picture's crop and full size as pixels x 75; python-hwpx writes the display size, which some readers crop."""
    w, h = px[0] * 75, px[1] * 75
    clip, dim = pic.element.find(HP + 'imgClip'), pic.element.find(HP + 'imgDim')
    for k, v in (('left', 0), ('right', w), ('top', 0), ('bottom', h)):
        clip.set(k, str(v))
    dim.set('dimwidth', str(w))
    dim.set('dimheight', str(h))


def svg_png(svg, dpi=300):
    """SVG (its width/height in pt) -> PNG bytes at print resolution."""
    w, h = (float(re.search(rf'{k}="([\d.]+)"', svg)[1]) for k in ('width', 'height'))
    with tempfile.TemporaryDirectory() as tmp:
        with open(f'{tmp}/c.html', 'w', encoding='utf-8') as f:
            f.write(f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;background:#fff}}svg{{display:block}}</style>{svg}')
        subprocess.run(['chromium', '--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', f'--force-device-scale-factor={dpi / 72:.4f}',
                        f'--window-size={math.ceil(w)},{math.ceil(h)}', f'--screenshot={tmp}/c.png', f'file://{tmp}/c.html'], check=True, capture_output=True)
        with open(f'{tmp}/c.png', 'rb') as f:
            return f.read()


def compare(before, after, what):
    """Say what a conversion lost, added or paginates differently, as another program reads the two files."""
    try:
        d = json.loads(render(before, '--compare', after).splitlines()[-1])
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError):
        return
    for key, word in (('lost', 'missing from'), ('added', 'new in')):
        if d[key]:
            print(f'WARNING: {len(d[key])} line(s) {word} {what}: ' + ' | '.join(x[:60] for x in d[key][:5]))
    if d['breaks'] and not (d['lost'] or d['added']):
        a, b = d['pages']
        pages = ', '.join(map(str, d['breaks'][:12])) + (' ...' if len(d['breaks']) > 12 else '')
        print(f'NOTE: same text, but pages break or draw differently in {what} ({a} -> {b} pages; page {pages}). Render it and look.')


def open_doc(path):
    """Open the user's .hwp or .hwpx. What python-hwpx cannot read (read-only copies, HWP 3 ...) goes through @rhwp/core first."""
    path = os.path.abspath(path)
    with tempfile.TemporaryDirectory() as tmp, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        copy, reason = f'{tmp}/copy.hwpx', None
        for way in (None, 'x.hwp', 'x.hwpx'):
            try:
                if way:
                    render(path, '--convert', f'{tmp}/{way}')
                doc = HwpxDocument.open(f'{tmp}/{way}' if way else path)
                data = doc.to_bytes(format='hwpx')
            except Exception as error:
                reason = reason or str(error).strip().splitlines()[0][:200]
                continue
            if way or path.lower().endswith('.hwp'):
                with open(copy, 'wb') as f:
                    f.write(data)
                compare(path, copy, 'the opened copy')
                report = getattr(doc, 'conversion_report', None)
                if getattr(report, 'has_loss', False):
                    items = {**report.unconverted, **report.dropped, **report.damaged}
                    print('WARNING: not carried over from the original .hwp: ' + ', '.join(f'{k} x{v}' for k, v in items.items()))
            if way:
                print(f'NOTE: opened through a converted copy ({reason})')
            return doc
    raise SystemExit(f'Cannot open {os.path.basename(path)} here: {reason}\nOpen it in HOP (references/hop-gui.md), or ask for a copy saved without protection.')


def write(doc, out):
    """Save a python-hwpx document to .hwpx or .hwp (HWP 5.0), replacing an earlier output. Returns the path written:
    .hwpx instead of .hwp when no .hwp can be made (it says why)."""
    out = os.path.abspath(out)
    base, ext = os.path.splitext(out)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    with warnings.catch_warnings(), tempfile.TemporaryDirectory() as tmp:
        warnings.simplefilter('ignore')
        data = same = doc.to_bytes(format='hwpx')
        if ext.lower() == '.hwp':
            try:
                data = HwpxDocument.open(same).to_bytes(format='hwp')
            except Exception as error:
                try:
                    with open(f'{tmp}/a.hwpx', 'wb') as f:
                        f.write(same)
                    render(f'{tmp}/a.hwpx', '--convert', f'{tmp}/a.hwp')
                    with open(f'{tmp}/a.hwp', 'rb') as f:
                        data = f.read()
                    print(f'WARNING: written with @rhwp/core instead ({error}). Check that this item is still in the .hwp; the .hwpx keeps it')
                except (OSError, subprocess.CalledProcessError):
                    print(f'WARNING: no .hwp ({error}); wrote .hwpx instead. HOP can save it as .hwp (references/hop-gui.md)')
                    out = base + '.hwpx'
        with open(out + '.part', 'wb') as f:
            f.write(data)
        os.replace(out + '.part', out)
        if data is not same:
            with open(f'{tmp}/same.hwpx', 'wb') as f:
                f.write(same)
            compare(f'{tmp}/same.hwpx', out, os.path.basename(out))
    return out
