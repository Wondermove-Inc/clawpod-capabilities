"""Plans for the notion Harness (`api.run`): pages, databases, rows and views in few words. Standard library only.

    from notion_kit import *
    p = Plan('<page id or url>')
    home = p.page('프로젝트', 'rocket', '...Markdown...')
    task = p.database(home, '할 일', 'checklist', {'이름': title, '상태': status(), '마감': date})
    p.rows(task, [{'이름': '시안 확정', '상태': '진행 중', '마감': day(2)}])
    p.view(task, '보드', 'board', by='상태')
    p.show(home, task, '이번 주', 'list', filter=within('마감', 'next_week'))
    p.save('/workspace/out/plan.json')
"""
import datetime
import json
import re
import sys
from pathlib import Path

TODAY = datetime.date.today()
CHARTS = 'charts' in sys.argv      # a free workspace shows one chart in all, a paid one any number
COVERS = Path(__file__).resolve().parent / 'covers'


def day(n=0, end=None):
    """The date n days from today; with `end` a period."""
    a = (TODAY + datetime.timedelta(n)).isoformat()
    return a if end is None else (a, (TODAY + datetime.timedelta(end)).isoformat())


def workday(n):
    """The nth working day from today (0: today or the next one)."""
    d, step = TODAY, 1 if n >= 0 else -1
    while d.weekday() > 4: d += datetime.timedelta(1)
    for _ in range(abs(n)):
        d += datetime.timedelta(step)
        while d.weekday() > 4: d += datetime.timedelta(step)
    return d.isoformat()


# --- properties
title, date, person, checkbox, url, email, phone, text, files, created = ({k: {}} for k in ('title', 'date', 'people', 'checkbox', 'url', 'email', 'phone_number', 'rich_text', 'files', 'created_time'))
COLORS = ('blue', 'green', 'orange', 'purple', 'pink', 'yellow', 'red', 'brown', 'gray', 'default')


def _options(names):
    out = []
    for i, one in enumerate(names):
        name, _, color = one.rpartition(':')
        if color not in COLORS: name, color = one, COLORS[i % 9]
        out.append({'name': name, 'color': color})
    return out


def select(*names): return {'select': {'options': _options(names)}}          # 'name' or 'name:color'
def multi(*names): return {'multi_select': {'options': _options(names)}}
def number(form='number_with_commas'): return {'number': {'format': form}}     # won, percent, dollar ...
def uid(prefix): return {'unique_id': {'prefix': prefix}}
def formula(expression): return {'formula': {'expression': expression}}


def status(todo=('시작 전:gray',), doing=('진행 중:blue',), done=('완료:green',)):
    return {'status': {'options': [{**o, 'group': g} for g, names in (('To-do', todo), ('In progress', doing), ('Complete', done)) for o in _options(names)]}}


def relation(db, back=None):
    """To another database; `back` is the name of the column that appears there."""
    if back: db.props[back] = {'relation': {}}
    return {'relation': {'data_source_id': db.source, **({'type': 'dual_property', 'dual_property': {'synced_property_name': back}} if back else {'type': 'single_property', 'single_property': {}})}}


def bar(ratio):
    """A formula: ■■■■□□□□□□ 43%, from an expression between 0 and 1."""
    return formula(f'lets(r, min(1, max(0, {ratio})), repeat("■", round(r * 10)) + repeat("□", 10 - round(r * 10)) + " " + format(round(r * 100)) + "%")')


def rollup(by, of, how='show_original'): return {'rollup': {'relation_property_name': by, 'rollup_property_name': of, 'function': how}}


# --- filters
def is_(prop, *values, kind='status'): return {'property': prop, kind: {'equals': values[0] if len(values) == 1 else list(values)}}
def not_(prop, *values, kind='status'): return {'property': prop, kind: {'does_not_equal': values[0] if len(values) == 1 else list(values)}}
def open_(prop='상태'): return {'property': prop, 'status': {'group_does_not_equal': 'Complete'}}
def within(prop, period): return {'property': prop, 'date': {period: {}}}      # past_week, this_week, next_week, next_month ...
def before(prop, when): return {'property': prop, 'date': {'before': when}}
def both(*f): return {'and': list(f)}
def either(*f): return {'or': list(f)}


def icon(name):
    """An emoji, a Notion icon ('checklist' or 'checklist_blue') or a picture address."""
    if not name: return None
    if name.startswith('http'): return {'type': 'external', 'external': {'url': name}}
    if not re.fullmatch(r'[a-z0-9_-]+', name): return {'type': 'emoji', 'emoji': name}
    color = name.rsplit('_', 1)[-1]
    return {'type': 'external', 'external': {'url': f"https://www.notion.so/icons/{name if color in ('lightgray', 'gray', 'brown', 'yellow', 'orange', 'green', 'blue', 'purple', 'pink', 'red') else name + '_gray'}.svg"}}


class Ref(str):
    """The id of something an earlier step makes; `link` puts it into Markdown."""
    @property
    def link(self): return '<mention url="%s" />' % self.replace('.id}', '.url}')


class Database(Ref):
    def __new__(cls, step, props):
        self = str.__new__(cls, '${%s.id}' % step); self.step, self.props, self.first = step, dict(props), True; self.known = None
        self.source = '${%s.data_sources.0.id}' % step
        return self


def _kind(prop): return next(iter(prop))


def _value(kind, v):
    if kind in ('title', 'rich_text'): return {kind: [{'text': {'content': str(v)}}]}
    if kind in ('select', 'status'): return {kind: {'name': v}}
    if kind == 'multi_select': return {kind: [{'name': x} for x in ([v] if isinstance(v, str) else v)]}
    if kind == 'date': return {kind: {'start': v} if isinstance(v, str) else {'start': v[0], 'end': v[1]}}
    if kind == 'relation': return {kind: [{'id': x} for x in ([v] if isinstance(v, str) else v)]}
    if kind == 'people': return {kind: [{'id': x} for x in ([v] if isinstance(v, str) else v)]}
    if kind == 'files': return {kind: [{'type': 'external', 'name': x.rsplit('/', 1)[-1], 'external': {'url': x}} for x in ([v] if isinstance(v, str) else v)]}
    return {kind: v}


class Plan:
    def __init__(self, parent):
        found = re.findall(r'[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', parent.split('?')[0].lower())
        self.parent, self.steps, self.files = Ref(found[-1] if found else parent), [], {}

    def step(self, method, path, body=None, name=None, query=None):
        name = name or f's{len(self.steps) + 1}'
        self.steps.append({'name': name, 'method': method, 'path': path, **({'query': query} if query else {}), **({'body': body} if body is not None else {})})
        return name

    def cover(self, name):
        """blue teal violet sand coral green slate rose, a picture file, or an address."""
        if name.startswith('http'): return {'type': 'external', 'external': {'url': name}}
        file = COVERS / f'{name}.webp' if (COVERS / f'{name}.webp').exists() else Path(name).resolve()
        if file not in self.files:
            self.files[file] = f'file{len(self.files) + 1}'; self.steps.append({'name': self.files[file], 'upload': str(file)})
        return {'type': 'file_upload', 'file_upload': {'id': '${%s.id}' % self.files[file]}}

    def page(self, name, mark=None, markdown='', parent=None, cover=None):
        body = {'parent': {'type': 'page_id', 'page_id': parent or self.parent}, 'properties': {'title': _value('title', name)}}
        if mark: body['icon'] = icon(mark)
        if cover: body['cover'] = self.cover(cover)
        if markdown.strip(): body['markdown'] = markdown.strip()
        return Ref('${%s.id}' % self.step('POST', '/pages', body))

    def write(self, page, markdown):
        """More text at the end of a page."""
        self.step('PATCH', f'/pages/{page}/markdown', {'type': 'insert_content', 'insert_content': {'content': markdown.strip(), 'position': {'type': 'end'}}})

    def database(self, parent, name, mark, props, about=None, cover=None, inline=False):
        body = {'parent': {'type': 'page_id', 'page_id': parent}, 'title': [{'type': 'text', 'text': {'content': name}}], 'is_inline': inline, 'initial_data_source': {'title': [{'type': 'text', 'text': {'content': name}}], 'properties': props}}
        if mark: body['icon'] = icon(mark); body['initial_data_source']['icon'] = icon(mark)
        if about: body['description'] = [{'type': 'text', 'text': {'content': about}}]
        if cover: body['cover'] = self.cover(cover)
        db = Database(self.step('POST', '/databases', body), props); db.plan = self
        return db

    def rows(self, db, rows):
        """Entries by column name; '본문' (or 'body') is the page's Markdown, '아이콘' its icon. Gives their ids."""
        out = []
        for row in rows:
            row = dict(row); body = {'parent': {'type': 'data_source_id', 'data_source_id': db.source}}
            markdown = row.pop('본문', row.pop('body', None)); mark = row.pop('아이콘', row.pop('icon', None)); cover = row.pop('표지', row.pop('cover', None))
            if mark: body['icon'] = icon(mark)
            if cover: body['cover'] = self.cover(cover)
            if markdown: body['markdown'] = markdown.strip()
            body['properties'] = {k: _value(_kind(db.props[k]) if k in db.props else 'relation', v) for k, v in row.items() if v is not None}
            out.append(Ref('${%s.id}' % self.step('POST', '/pages', body)))
        return out

    def view(self, db, name, kind='table', **how):
        """A tab of the database; the first one takes the place of the default view."""
        body = _view(db, name, kind, how)
        if db.first:
            db.first = False
            if kind == 'table':
                old = self.step('GET', '/views', query={'database_id': db})
                body.pop('type'); return self.step('PATCH', '/views/${%s.results.0.id}' % old, body)
            old = self.step('GET', '/views', query={'database_id': db})
            made = self.step('POST', '/views', {'database_id': db, 'data_source_id': db.source, **body, 'position': {'type': 'start'}})
            self.step('DELETE', '/views/${%s.results.0.id}' % old); return made
        return self.step('POST', '/views', {'database_id': db, 'data_source_id': db.source, **body})

    def show(self, page, db, name, kind='table', heading=False, **how):
        """The same data once more on another page, with its own filter and look."""
        return self.step('POST', '/views', {'create_database': {'parent': {'type': 'page_id', 'page_id': page}, 'show_data_source_title': heading}, 'data_source_id': db.source, **_view(db, name, kind, how)})

    def dashboard(self, db, name, rows, page=None):
        """Charts side by side: rows of (width of 12, view name, kind, how)."""
        where = {'create_database': {'parent': {'type': 'page_id', 'page_id': page}, 'show_data_source_title': False}} if page else {'database_id': db}
        board = self.step('POST', '/views', {**where, 'data_source_id': db.source, 'name': name, 'type': 'dashboard'})
        for r, row in enumerate(rows):
            for k, (source, label, kind, how) in enumerate(row):
                self.step('POST', '/views', {'view_id': '${%s.id}' % board, 'data_source_id': source.source, **_view(source, label, kind, how), 'placement': {'type': 'new_row'} if k == 0 else {'type': 'existing_row', 'row_index': r}})
        return board

    def save(self, path):
        path = Path(path).resolve(); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(re.sub(r'\$\{(?!(?:s|file)\d+\.)', '$${', json.dumps({'steps': self.steps}, ensure_ascii=False, indent=1))); print(f'{path}: {len(self.steps)} steps'); return path




def _group(db, name, sort='manual', unit=None):
    kind = _kind(db.props[name]); kind = {'people': 'person', 'rich_text': 'text', 'created_time': 'created_time'}.get(kind, kind)
    out = {'type': kind, 'property_id': _id(db, name), 'sort': {'type': 'ascending' if kind == 'status' else sort}}
    if kind == 'status': out['group_by'] = 'option'
    if kind in ('date', 'created_time'): out['group_by'] = unit or 'month'; out['start_day_of_week'] = 1; out['sort'] = {'type': 'ascending'}
    if kind not in ('status',): out['hide_empty_groups'] = True
    if kind in ('text', 'title'): out['group_by'] = 'exact'
    return out


def _id(db, name):
    """The id of a column: groups, axes and dates of a view do not take its name."""
    if not db.known: db.known = db.plan.step('GET', f'/data_sources/{db.source}')
    return '${%s.properties.%s.id}' % (db.known, ''.join('%%%02X' % ord(c) if c in '%.{}$' else c for c in name))


def _view(db, name, kind, how):
    """how: filter, sort='마감' or '-마감', show=[columns], width={column: px}, by, sub, date, end, unit, cover, size, chart, sum, avg, color, ... ; anything else goes into the configuration as it is."""
    how = dict(how); body = {'name': name, 'type': kind}; conf = {'type': kind}
    if how.get('filter'): body['filter'] = how['filter']
    how.pop('filter', None)
    s = how.pop('sort', None)
    if s: body['sorts'] = [{'property': x.lstrip('-'), 'direction': 'descending' if x[0] == '-' else 'ascending'} for x in ([s] if isinstance(s, str) else s)]
    quick = how.pop('quick', None)
    if quick: body['quick_filters'] = {q: {} for q in quick}
    show, width, by, unit = how.pop('show', None), how.pop('width', {}), how.pop('by', None), how.pop('unit', None)
    if show is not None:
        first = next(k for k, v in db.props.items() if 'title' in v); order = [first] + [x for x in show if x != first]
        conf['properties'] = [{'property_id': x, 'visible': True, **({'width': width[x]} if x in width else {}), **({'date_format': 'year_month_day'} if 'date' in db.props[x] else {})} for x in order] + [{'property_id': x, 'visible': False} for x in db.props if x not in order]
    elif width: conf['properties'] = [{'property_id': k, 'visible': True, 'width': v} for k, v in width.items()]
    if kind == 'board': conf['group_by'] = _group(db, by, unit=unit); conf['card_layout'] = 'list'
    elif kind == 'table' and by: conf['group_by'] = _group(db, by, unit=unit)
    if kind in ('calendar', 'timeline'): conf['date_property_id'] = _id(db, how.pop('date'))
    if kind == 'timeline':
        if how.get('end'): conf['end_date_property_id'] = _id(db, how['end'])
        conf.update(show_table=how.pop('table', False), preference={'zoom_level': how.pop('zoom', 'month')})
        how.pop('end', None)
    if kind in ('gallery', 'board') and how.get('cover'): conf['cover'] = {'type': how.pop('cover')}; conf['cover_size'] = how.pop('size', 'medium')
    if kind == 'chart':
        conf['chart_type'] = how.pop('chart', 'column'); value = {'aggregator': 'count'}
        for k, agg in (('sum', 'sum'), ('avg', 'average'), ('max', 'max')):
            if k in how: value = {'aggregator': agg, 'property_id': _id(db, how.pop(k))}
        if conf['chart_type'] == 'number': conf['value'] = value
        else: conf['x_axis'] = _group(db, by, unit=unit); conf['y_axis'] = value
        if how.get('stack'): conf['stack_by'] = _group(db, how['stack'])
        how.pop('stack', None); conf['color_theme'] = how.pop('color', 'blue')
    conf.update(how)
    if len(conf) > 1: body['configuration'] = conf
    return body
