#!/usr/bin/env python3
"""Read, fill in and convert existing .hwp/.hwpx files without changing their formatting (python-hwpx).

  python3 edit.py show in.hwp                     every paragraph and table cell with its address, fields, pictures
  python3 edit.py apply in.hwp out.hwpx changes.json
  python3 edit.py convert in.hwpx out.hwp         also .hwp -> .hwpx

changes.json (every key optional; done in this order; the input file is never changed):
  {"labels":   {"성명": "홍길동"},                 the cell right of (or, with "아래:성명", under) the label cell
   "cells":    {"0:3:2": "서울시 …"},              table:row:column as `show` prints them, \\n starts a new line
   "text":     {"s0p4": "새 문단", "x12": "…"},    ids from `show`; x… are paragraphs in text boxes, headers and notes
   "fields":   {"신청일": "2026. 12. 18."},        누름틀, named cells, text boxes, input and list boxes
   "check":    ["음식점", "직업:회사원"],          □ 음식점 -> ■ 음식점, or form buttons (group:caption when a caption repeats);
                                                   "mark": "√" for another mark
   "replace":  {"2025년": "2026년"},               everywhere, headers, notes and text boxes too, also across formatting
   "pictures": {"0": "new.png"},                   picture number from `show`; keeps the width
   "rows":     [{"table": 1, "after": 3, "values": [["a", "b"]]}]}   new rows formatted like row `after`
Each change is printed as old -> new, and everything that was not found is listed at the end.
"""
import json
import os
import re
import sys
import warnings

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit'))
from hwpkit import fix_picture, image_size, open_doc, write  # noqa: E402

warnings.filterwarnings('ignore')


def squash(text):
    return re.sub(r'[\s:：*]', '', text or '')


def anchors(table):
    """(row, column, cell) once per real cell."""
    return [(r, c, pos.cell) for r, row in enumerate(table.cell_map) for c, pos in enumerate(row) if pos.anchor == (r, c)]


def form_objects(doc):
    """{element: text} for buttons and boxes, which are not part of a cell's text."""
    f = doc.fields
    out = {b.element: f'{"●" if b.checked else "○"} {b.caption} [{b.group}]' for b in f.radio_buttons}
    out |= {b.element: f'{"■" if b.checked else "□"} {b.caption}' for b in f.check_boxes}
    out |= {b.element: f'({b.name}: {b.text!r})' for b in (*f.combo_boxes, *f.edit_boxes)}
    return out


def held(cell, objects):
    """The form objects of one cell, not of the tables in it."""
    return [text for element, text in objects.items() if next(element.iterancestors('{*}tc'), None) is cell.element]


def loose(doc):
    """{id: (where, paragraph)} for what iter_blocks leaves out: text boxes and tables in them, headers, footers, notes."""
    known = {b.paragraph.element for b in doc.text.iter_blocks()}
    places = [p for p in doc.text.iter_paragraphs() if p.paragraph.element not in known]
    return {f'x{i}': (p.where, p.paragraph) for i, p in enumerate(places)}


WHERE = {'text_box': '글상자', 'cell': '글상자 표', 'header': '머리말', 'footer': '꼬리말', 'footnote': '각주', 'endnote': '미주', 'caption': '캡션'}


def show(doc):
    tables, objects = list(doc.tables.with_nested), form_objects(doc)
    numbers = {t.element: i for i, t in enumerate(tables)}
    for block in doc.text.iter_blocks():
        if not block.in_table:
            if block.text.strip():
                print(f'[{block.id}] {block.text}')
            for t in block.paragraph.tables:
                show_table(t, numbers, objects)
    for key, (where, p) in loose(doc).items():
        if p.text.strip() or where in ('text_box', 'cell'):
            print(f'[{key}] ({WHERE.get(where, where)}) {p.text}')
    for f in doc.fields.all:
        print(f'(누름틀) {f.name}: {f.value if hasattr(f, "value") else ""}')
    for f in doc.fields.cells:
        print(f'(셀 필드) {f.name}: {f.text}')
    for element, text in objects.items():
        if next(element.iterancestors('{*}tc'), None) is None:
            print(f'(양식) {text}')
    for i, p in enumerate(doc.media.pictures):
        print(f'(그림 {i}) {p.width / 283.5:.0f} x {p.height / 283.5:.0f} mm  {p.description or ""}'.rstrip())


def show_table(t, numbers, objects, depth=0):
    n, pad = numbers.get(t.element, '?'), '    ' * depth
    print(f'{pad}<표 {n}> {t.row_count}행 x {t.column_count}열')
    for r, c, cell in anchors(t):
        rows, cols = cell.span
        merged = f' ({rows}x{cols})' if (rows, cols) != (1, 1) else ''
        buttons = held(cell, objects) + ['(그림)' for p in cell.paragraphs for _ in p.pictures]
        print(f'{pad}  {n}:{r}:{c}{merged} {cell.text!r}' + (f'  양식: {"  ".join(buttons)}' if buttons else ''))
        for inner in cell.tables:
            show_table(inner, numbers, objects, depth + 1)


class Editor:
    def __init__(self, path):
        self.doc = open_doc(path)
        self.missing = []

    def say(self, what, old, new):
        print(f'{what}: {old!r} -> {new!r}')

    def set_cell(self, cell, value, what):
        old, value = cell.text, str(value)
        buttons = held(cell, form_objects(self.doc))
        if buttons:
            self.missing.append(f'{what}: the cell holds form buttons ({"  ".join(buttons)}); use check or fields')
            return
        cell.set_text(value, split_paragraphs='\n' in value)
        self.say(what, old, value)

    def table(self, n):
        tables = self.doc.tables.with_nested
        return tables[int(n)] if 0 <= int(n) < len(tables) else None

    def labels(self, items):
        for label, value in items.items():
            under = label.startswith('아래:')
            want, found = squash(label[3:] if under else label), []
            for n, t in enumerate(self.doc.tables.with_nested):
                grid = t.cell_map
                for r, c, cell in anchors(t):
                    if squash(cell.text) == want:
                        rows, cols = cell.span
                        r2, c2 = (r + rows, c) if under else (r, c + cols)
                        if r2 < t.row_count and c2 < t.column_count:
                            found.append((n, *grid[r2][c2].anchor, grid[r2][c2].cell))
            if len(found) == 1:
                n, r, c, cell = found[0]
                self.set_cell(cell, value, f'{label} ({n}:{r}:{c})')
            else:
                self.missing.append(f'label "{label}": ' + ('no such cell with a cell beside it' if not found else
                                    'several, use cells: ' + ', '.join(f'{n}:{r}:{c}' for n, r, c, _ in found)))

    def cells(self, items):
        for where, value in items.items():
            n, r, c = (int(x) for x in where.split(':'))
            t = self.table(n)
            if t is None or r >= t.row_count or c >= t.column_count:
                self.missing.append(f'cell {where}')
                continue
            pos = t.cell_map[r][c]
            self.set_cell(pos.cell, value, f'cell {n}:{pos.anchor[0]}:{pos.anchor[1]}')

    def text(self, items):
        rest = loose(self.doc)
        for i in [i for i in items if i in rest]:
            p, value = rest[i][1], str(items[i])
            self.say(i, p.text, value)
            if p.text:
                p.replace_range(0, len(p.text), value)  # keeps the letters' format
            else:
                p.text = value
        items = {i: v for i, v in items.items() if i not in rest}
        if not items:
            return
        old = {b.id: b.text for b in self.doc.text.iter_blocks()}
        report = self.doc.text.apply_changes(items, check_overflow=False)
        self.missing += [f'paragraph {i}' for i in report.unknown_ids]
        for i, value in items.items():
            if i in old:
                self.say(i, old[i], value)
        if report.rewritten:
            print('  letters of the first run used for the whole paragraph:', ', '.join(map(str, report.rewritten)))

    def fields(self, items):
        for name, value in items.items():
            done = 0
            if any(f.name == name for f in self.doc.fields.all):
                self.doc.fields.fill(str(value), name=name)
                done = 1
            if any(f.name == name for f in self.doc.fields.cells):
                done += len(self.doc.fields.fill_cell(str(value), name=name))
            if any(f.name == name for f in self.doc.fields.text_boxes):
                done += len(self.doc.fields.fill_text_box(str(value), name=name))
            for box in (*self.doc.fields.edit_boxes, *self.doc.fields.combo_boxes):
                if box.name == name:
                    box.text = str(value)
                    done += 1
            print(f'field {name} -> {value!r}') if done else self.missing.append(f'field "{name}"')

    def check(self, items, mark):
        for item in items:
            group, _, caption = item.rpartition(':')
            f = self.doc.fields
            boxes = [b for b in f.check_boxes if squash(b.caption) == squash(item)]
            radio = [b for b in f.radio_buttons if squash(b.caption) == squash(caption) and (not group or squash(b.group) == squash(group))]
            if len({b.group for b in radio}) > 1:
                self.missing.append(f'check "{item}": in several groups, use ' + ' or '.join(f'"{b.group}:{item}"' for b in radio))
                continue
            boxes += radio
            for b in boxes:
                b.checked = True
            word = r'\s*'.join(re.escape(w) for w in item.split())
            n = self.doc.text.replace(rf'(?:[□☐]|\[\s*\])(\s*{word})(?![가-힣A-Za-z0-9])', mark.replace('\\', r'\\') + r'\1', regex=True, everywhere=True)
            n += len(boxes)
            if not n:
                self.missing.append(f'check "{item}"')
            else:
                print(f'check {item}' + (f' in {n} places; to tick only one, put the box back with cells/text' if n > 1 else ''))

    def replace(self, items):
        for old, new in items.items():
            n = self.doc.text.replace(old, new, everywhere=True)
            print(f'replace {old!r} -> {new!r}: {n}') if n else self.missing.append(f'text "{old}"')

    def pictures(self, items):
        for n, path in items.items():
            pics = self.doc.media.pictures
            if int(n) >= len(pics):
                self.missing.append(f'picture {n}')
                continue
            data = open(path, 'rb').read()
            px, w = image_size(data), pics[int(n)].width
            self.doc.media.replace_picture(data, os.path.splitext(path)[1][1:].lower().replace('jpeg', 'jpg'), index=int(n))
            pic = self.doc.media.pictures[int(n)]
            pic.resize(w, round(w * px[1] / px[0]))
            fix_picture(pic, px)
            print(f'picture {n} -> {path}')

    def rows(self, items):
        for item in sorted(items, key=lambda x: -x['after']):  # from the bottom, so the row numbers given stay right
            t, after, values = self.table(item['table']), item['after'], item['values']
            if t is None or after >= t.row_count:
                self.missing.append(f'rows after {item["table"]}:{after}')
                continue
            t.insert_rows(after, len(values))
            for i, row in enumerate(values, 1):
                cells = [(c, pos.cell) for c, pos in enumerate(t.cell_map[after + i]) if pos.anchor == (after + i, c)]
                if len(row) != len(cells):
                    print(f'WARNING: the new row has {len(cells)} cells and {len(row)} values were given: {row}')
                for (c, cell), value in zip(cells, row):
                    cell.set_text(str(value))
            print(f'table {item["table"]}: {len(values)} row(s) after row {after}')

    def apply(self, changes):
        mark = changes.get('mark', '■')
        for key in ('labels', 'cells', 'text', 'fields', 'check', 'replace', 'pictures', 'rows'):
            if changes.get(key):
                getattr(self, key)(changes[key], *([mark] if key == 'check' else []))
        self.missing += [f'unknown key "{k}"' for k in changes if k not in ('labels', 'cells', 'text', 'fields', 'check', 'replace', 'pictures', 'rows', 'mark')]
        self.doc.tables.fix_page_overflow(scope='edited')
        return self.missing


def main(argv):
    if len(argv) < 2 or argv[0] not in ('show', 'apply', 'convert'):
        sys.exit(__doc__)
    if argv[0] == 'show':
        return show(open_doc(argv[1]))
    if len(argv) < (4 if argv[0] == 'apply' else 3):
        sys.exit(__doc__)
    if os.path.abspath(argv[1]) == os.path.abspath(argv[2]):
        sys.exit('the output is the input file; give another name')
    editor = Editor(argv[1])
    if argv[0] == 'apply':
        with open(argv[3], encoding='utf-8') as f:
            editor.apply(json.load(f))
    print('saved', write(editor.doc, argv[2]))
    if editor.missing:
        print('NOT DONE:', *editor.missing, sep='\n  ')


if __name__ == '__main__':
    main(sys.argv[1:])
