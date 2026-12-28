"""Markdown in, Jira and Confluence out. Standard library only.

    from atlassian_kit import *
    p = Plan()
    page = p.page('<space id>', '장애 보고서', md, parent='<page id>', emoji='🚨')
    bug = p.issue('OPS', '버그', '결제 버튼이 눌리지 않음', md, priority='High')
    p.link(bug, 'OPS-12', 'Blocks')
    p.save('/workspace/out/plan.json')          # then: api.run {"site":"work","planPath":"/workspace/out/plan.json"}

Besides ordinary Markdown (headings, lists, - [ ] tasks, tables, > quotes, ``` code, links, images):
    :::info | note | success | warning | error     a coloured box, closed by :::
    :::details 제목                                a part that opens on a click (Confluence), closed by :::
    :::columns  ...  +++  ...  :::                 side by side (Confluence)
    {green:완료} {2027-01-12} @[김민수](account id) <https://...>    status, date, person, smart link
    [[toc]] [[children]] [[jira: project = OPS]]   contents, list of child pages, live list of issues (Confluence)
"""
import datetime
import json
import re
import sys
import uuid
from pathlib import Path

PANELS = ('info', 'note', 'success', 'warning', 'error')
COLORS = {'gray': 'neutral', 'purple': 'purple', 'blue': 'blue', 'red': 'red', 'yellow': 'yellow', 'green': 'green'}
INLINE = re.compile(r'`(?P<code>[^`]+)`|\*\*(?P<strong>.+?)\*\*|~~(?P<strike>.+?)~~|(?<![\w*])\*(?P<em>[^*\s][^*]*)\*|@\[(?P<who>[^\]]+)\]\((?P<id>[^)]+)\)|\[(?P<text>[^\]]+)\]\((?P<href>[^)\s]+)\)'
                    r'|<(?P<card>https?://[^>\s]+)>|\{(?P<color>gray|purple|blue|red|yellow|green):(?P<status>[^}]+)\}|\{(?P<date>\d{4}-\d\d-\d\d)\}|(?P<br><br ?/?>)')


_count = [0]


def _id():
    """Numbered from the start of each document: the same text gives the same document, so a corrected plan goes on instead of starting anew."""
    _count[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'clawpod/{_count[0]}'))


def inline(text, marks=()):
    """The inline nodes of a line."""
    out, at = [], 0
    def add(t, more=()):
        if t: out.append({'type': 'text', 'text': t, **({'marks': [*marks, *more]} if marks or more else {})})
    for m in INLINE.finditer(text):
        add(text[at:m.start()]); at = m.end(); g = m.groupdict()
        if g['code']: out.append({'type': 'text', 'text': g['code'], 'marks': [{'type': 'code'}]})
        elif g['strong'] or g['em'] or g['strike']:
            kind = 'strong' if g['strong'] else 'em' if g['em'] else 'strike'; out.extend(inline(g[kind], (*marks, {'type': kind})))
        elif g['who']: out.append({'type': 'mention', 'attrs': {'id': g['id'], 'text': '@' + g['who']}})
        elif g['href']: out.extend(inline(g['text'], (*marks, {'type': 'link', 'attrs': {'href': g['href']}})))
        elif g['card']: out.append({'type': 'inlineCard', 'attrs': {'url': g['card']}})
        elif g['status']: out.append({'type': 'status', 'attrs': {'text': g['status'], 'color': COLORS[g['color']], 'localId': _id(), 'style': ''}})
        elif g['date']: out.append({'type': 'date', 'attrs': {'timestamp': str(int(datetime.datetime.fromisoformat(g['date'] + 'T00:00:00+00:00').timestamp() * 1000))}})
        else: out.append({'type': 'hardBreak'})
    add(text[at:]); return out


def _p(text): return {'type': 'paragraph', 'content': inline(text)}


def _cells(line):
    line = re.sub(r'`[^`]*`', lambda m: re.sub(r'(?<!\\)\|', r'\\|', m[0]), line.strip())      # a | inside code is no border
    line = line[1:] if line.startswith('|') else line
    line = line[:-1] if line.endswith('|') and not line.endswith('\\|') else line
    return [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', line)]


def _wide(text):
    text = re.sub(r'\{\d{4}-\d\d-\d\d\}', 'x' * 17, text)      # shown as 2027년 1월 15일
    return sum(2 if ord(c) > 0x1100 else 1 for c in re.sub(r'\]\([^)]*\)|[*`{}\[\]]|(?:gray|purple|blue|red|yellow|green):', '', text.replace('<br>', '  ')))


def _table(rows, width):
    cells = [_cells(r) for r in rows]; head, body = cells[0], cells[2:]; n = max(map(len, [head, *body]))
    need = [min(46, max([8] + [_wide(r[i]) for r in [head, *body] if i < len(r)])) for i in range(n)]
    px = [max(84, round(width * x / sum(need))) for x in need]
    def row(r, kind): return {'type': 'tableRow', 'content': [{'type': kind, 'attrs': {'colwidth': [px[i]]}, 'content': [{'type': 'paragraph', 'content': inline(r[i] if i < len(r) else '', ({'type': 'strong'},) if kind == 'tableHeader' else ())}]} for i in range(n)]}
    return {'type': 'table', 'attrs': {'isNumberColumnEnabled': False, 'layout': 'align-start', 'width': width, 'localId': _id()}, 'content': [row(head, 'tableHeader')] + [row(r, 'tableCell') for r in body]}


LIST = re.compile(r'^(\s*)([-*]|\d+\.)\s+(?:\[([ xX])\]\s+)?(.*)$')


def _flat(node):
    for item in node['content']:
        for x in item['content']:
            if x['type'] == 'paragraph': yield x['content']
            else: yield from _flat(x)


def _list(lines, i):
    """A list and the lists inside it; gives the node and the next line."""
    first = LIST.match(lines[i]); depth = len(first[1]); task = first[3] is not None; numbered = first[2][0].isdigit(); items = []
    while i < len(lines):
        m = LIST.match(lines[i])
        if not m or len(m[1]) < depth: break
        if len(m[1]) > depth:
            inner, i = _list(lines, i)
            if not task: items[-1]['content'].append(inner)
            elif inner['type'] == 'taskList': items.append(inner)
            else:       # a task holds one line of text; what stands under it goes there
                last = next(x for x in reversed(items) if x['type'] == 'taskItem')
                for x in _flat(inner): last['content'] += [{'type': 'hardBreak'}, {'type': 'text', 'text': '· '}, *x]
            continue
        if (m[3] is not None) != task or m[2][0].isdigit() != numbered: break
        items.append({'type': 'taskItem', 'attrs': {'localId': _id(), 'state': 'TODO' if m[3] == ' ' else 'DONE'}, 'content': inline(m[4])} if task else {'type': 'listItem', 'content': [_p(m[4])]}); i += 1
    if task: return {'type': 'taskList', 'attrs': {'localId': _id()}, 'content': items}, i
    return ({'type': 'orderedList', 'attrs': {'order': int(first[2][:-1])}, 'content': items} if numbered else {'type': 'bulletList', 'content': items}), i


def _macro(key, **params):
    return {'type': 'extension', 'attrs': {'layout': 'default', 'extensionType': 'com.atlassian.confluence.macro.core', 'extensionKey': key, 'parameters': {'macroParams': {k: {'value': v} for k, v in params.items()}, 'macroMetadata': {'macroId': {'value': _id()}, 'schemaVersion': {'value': '1'}}}, 'localId': _id()}}


def blocks(markdown, site=None, cloud=None, width=760, files=None):
    lines, out, i = markdown.replace('\r\n', '\n').strip('\n').split('\n'), [], 0
    def until_close(i):
        inside, depth, code = [], 1, False
        while i < len(lines):
            if lines[i].strip().startswith('```'): code = not code
            if code: pass
            elif re.match(r'^:::\w', lines[i].strip()): depth += not (len(lines[i].strip()) > 6 and lines[i].strip().endswith(' :::'))
            elif lines[i].strip() == ':::':
                depth -= 1
                if not depth: break
            inside.append(lines[i]); i += 1
        return '\n'.join(inside), i + 1
    again = lambda text, w=width: blocks(text, site, cloud, w, files)
    while i < len(lines):
        line = lines[i]; s = line.strip()
        if not s: i += 1; continue
        if s.startswith(':::') and len(s) > 3:
            kind, _, name = s[3:].strip().partition(' ')
            if kind in PANELS and name.endswith(':::'): text, name = name[:-3].strip(), ''; i += 1          # all on one line
            else: text, i = until_close(i + 1)
            if kind in PANELS and name: text = name + '\n' + text
            if kind in PANELS: out.append({'type': 'panel', 'attrs': {'panelType': kind}, 'content': again(text, width - 60)})
            elif kind == 'details': out.append({'type': 'expand', 'attrs': {'title': name}, 'content': again(text, width - 40)})
            elif kind == 'columns':
                parts, depth, cur = [], 0, []
                for l in text.split('\n'):
                    t = l.strip(); depth += 1 if re.match(r'^:::\w', t) and not t.endswith(' :::') else -1 if t == ':::' else 0
                    if l.strip() == '+++' and not depth: parts.append(cur); cur = []
                    else: cur.append(l)
                parts.append(cur); share = [float(x) for x in name.split()]
                if len(share) != len(parts): share = [100 / len(parts)] * len(parts)
                out.append({'type': 'layoutSection', 'content': [{'type': 'layoutColumn', 'attrs': {'width': round(w, 2)}, 'content': again('\n'.join(c), round(width * w / 100) - 24) or [_p('')]} for c, w in zip(parts, share)]})
            else: out.extend(again(text))
        elif s.startswith('```'):
            code = []; i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'): code.append(lines[i]); i += 1
            i += 1; out.append({'type': 'codeBlock', 'attrs': {'language': s[3:].strip() or 'text'}, 'content': [{'type': 'text', 'text': '\n'.join(code) or ' '}]})
        elif re.match(r'^#{1,6} ', s): n = len(s) - len(s.lstrip('#')); out.append({'type': 'heading', 'attrs': {'level': n}, 'content': inline(s[n:].strip())}); i += 1
        elif re.match(r'^(-{3,}|\*{3,})$', s): out.append({'type': 'rule'}); i += 1
        elif s.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+$', lines[i + 1].strip()):
            j = i
            while j < len(lines) and lines[j].strip().startswith('|'): j += 1
            out.append(_table(lines[i:j], width)); i = j
        elif LIST.match(line): node, i = _list(lines, i); out.append(node)
        elif s.startswith('>'):
            j = i
            while j < len(lines) and lines[j].strip().startswith('>'): j += 1
            out.append({'type': 'blockquote', 'content': again('\n'.join(l.strip()[1:].strip() for l in lines[i:j]))}); i = j
        elif s == '[[toc]]': out.append(_macro('toc', maxLevel='3', minLevel='2')); i += 1
        elif s == '[[children]]': out.append(_macro('children', sort='title')); i += 1
        elif m := re.match(r'^\[\[jira:\s*(.+)\]\]$', s): out.append(_issues(m[1], site, cloud)); i += 1
        elif m := re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', s): out.append(_picture(m[2], m[1], files, width)); i += 1
        else:
            text = [s]; i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r'^\s*(#{1,6} |[-*] |\d+\. |>|\||```|:::|\+\+\+|\[\[|!\[|-{3,}$)', lines[i]): text.append(lines[i].strip()); i += 1
            node = {'type': 'paragraph', 'content': []}
            for k, t in enumerate(text): node['content'] += ([{'type': 'hardBreak'}] if k else []) + inline(t)
            out.append(node)
    return out


def _issues(jql, site, cloud):
    """A live table of issues; without the site's address a plain link to the search."""
    from urllib.parse import quote
    url = f'{(site or "https://your-site.atlassian.net").rstrip("/")}/issues/?jql={quote(jql)}'
    if not cloud: return {'type': 'paragraph', 'content': [{'type': 'inlineCard', 'attrs': {'url': url}}]}
    return {'type': 'blockCard', 'attrs': {'url': url, 'layout': 'center', 'width': 760, 'datasource': {'id': 'd8b75300-dfda-4519-b6cd-e49abbd50401', 'parameters': {'cloudId': cloud, 'jql': jql}, 'views': [{'type': 'table', 'properties': {'columns': [{'key': k} for k in ('issuetype', 'key', 'summary', 'assignee', 'priority', 'status', 'duedate')]}}]}}}


def _picture(src, alt, files, width):
    if src.startswith('http'): return {'type': 'mediaSingle', 'attrs': {'layout': 'center'}, 'content': [{'type': 'media', 'attrs': {'type': 'external', 'url': src, 'alt': alt}}]}
    got = (files or {}).get(src)
    if not got: return _p(f'(첨부: {Path(src).name}{", " + alt if alt else ""})')
    node = {'type': 'mediaSingle', 'attrs': {'layout': 'center', 'width': min(width, 760), 'widthType': 'pixel'}, 'content': [{'type': 'media', 'attrs': {'type': 'file', 'id': got[0], 'collection': got[1], 'alt': alt}}]}
    if alt: node['content'].append({'type': 'caption', 'content': inline(alt)})
    return node


def adf(markdown, **how):
    _count[0] = 0
    return {'type': 'doc', 'version': 1, 'content': blocks(markdown, **how)}


# --- reading and changing what is there
def read(doc):
    """The Markdown of an ADF document (dict or JSON text); what Markdown cannot say stays as <type>."""
    doc = json.loads(doc) if isinstance(doc, str) else doc; names = {v: k for k, v in COLORS.items()}
    def line(nodes):
        out = ''
        for n in nodes or []:
            a, k = n.get('attrs', {}), n['type']
            if k == 'text':
                t = n['text']
                for m in n.get('marks', []): t = {'strong': f'**{t}**', 'em': f'*{t}*', 'code': f'`{t}`', 'strike': f'~~{t}~~', 'link': f"[{t}]({m.get('attrs', {}).get('href')})"}.get(m['type'], t)
                out += t
            else: out += {'hardBreak': '<br>', 'mention': f"@[{str(a.get('text', '')).lstrip('@')}]({a.get('id')})", 'status': f"{{{names.get(a.get('color'), 'gray')}:{a.get('text')}}}", 'inlineCard': f"<{a.get('url')}>", 'emoji': a.get('text') or a.get('shortName', ''),
                          'date': '{%s}' % datetime.datetime.fromtimestamp(int(a.get('timestamp', 0)) / 1000, datetime.timezone.utc).date() if k == 'date' else ''}.get(k, f'<{k}>')
        return out
    def block(n, pad=''):
        k, a, c = n['type'], n.get('attrs', {}), n.get('content', [])
        if k == 'heading': return '#' * a['level'] + ' ' + line(c)
        if k == 'paragraph': return line(c)
        if k in ('bulletList', 'orderedList', 'taskList'):
            rows = []
            for i, x in enumerate(c):
                if x['type'] == 'taskList': rows.append(block(x, pad + '  ')); continue
                mark = f"- [{'x' if x['attrs']['state'] == 'DONE' else ' '}] " if k == 'taskList' else f'{i + a.get("order", 1)}. ' if k == 'orderedList' else '- '
                if k == 'taskList': rows.append(pad + mark + line(x.get('content'))); continue
                for j, y in enumerate(x.get('content', [])):
                    if j == 0 and y['type'] == 'paragraph': rows.append(pad + mark + line(y.get('content')))
                    elif y['type'].endswith('List'): rows.append(block(y, pad + '  '))
                    else: rows.append('\n'.join(pad + ('  ' if j or n else mark) + l for n, l in enumerate(block(y).split('\n'))))
            return '\n'.join(rows)
        if k == 'table':
            rows = [[' <br> '.join(block(b).replace('\n', ' <br> ') for b in cell.get('content', [])).replace('|', '\\|') for cell in r['content']] for r in c]
            rows[0] = [x[2:-2] if re.fullmatch(r'\*\*[^*]+\*\*', x) else x for x in rows[0]]
            return '\n'.join(['| ' + ' | '.join(rows[0]) + ' |', '|' + ' --- |' * len(rows[0])] + ['| ' + ' | '.join(r) + ' |' for r in rows[1:]])
        if k == 'codeBlock': return f"```{a.get('language') or ''}\n{line(c)}\n```"
        if k == 'rule': return '---'
        if k == 'blockquote': return '\n'.join('> ' + l for l in many(c).split('\n'))
        if k == 'panel': return f":::{a.get('panelType') if a.get('panelType') in PANELS else 'info'}\n{many(c)}\n:::"
        if k in ('expand', 'nestedExpand'): return f":::details {a.get('title', '')}\n{many(c)}\n:::"
        if k == 'layoutSection': return ':::columns ' + ' '.join(str(x['attrs']['width']) for x in c) + '\n' + '\n+++\n'.join(many(x['content']) for x in c) + '\n:::'
        inner = '\n'.join(filter(None, (block(x) if x['type'] not in ('text', 'mention', 'date', 'status', 'emoji', 'inlineCard') else '' for x in c))) or line([x for x in c if x['type'] in ('text', 'mention', 'date', 'status', 'emoji', 'inlineCard', 'hardBreak')])
        return f"<{k}{' ' + a['extensionKey'] if 'extensionKey' in a else ''}>" + (f' {inner}' if inner else '')
    def many(nodes): return '\n\n'.join(block(n) for n in nodes)
    return many(doc.get('content', []))


def replace(doc, old, new):
    """Other words in a document, everything else untouched; gives how many places changed (0: say so, nothing was found)."""
    def run(nodes):
        n = 0; text = ''.join(x['text'] if x['type'] == 'text' else '\0' for x in nodes); at = text.find(old)
        while at >= 0:
            pos, first = 0, True
            for x in nodes:
                long = len(x['text']) if x['type'] == 'text' else 1; lo, hi = max(at, pos), min(at + len(old), pos + long)
                if lo < hi: x['text'] = x['text'][:lo - pos] + (new if first else '') + x['text'][hi - pos:]; first = False
                pos += long
            nodes[:] = [x for x in nodes if x['type'] != 'text' or x['text']]
            n += 1; text = ''.join(x['text'] if x['type'] == 'text' else '\0' for x in nodes); at = text.find(old, at + len(new))
        return n
    nodes = doc.get('content', [])
    return (run(nodes) if any(x['type'] == 'text' for x in nodes) else 0) + sum(replace(x, old, new) for x in nodes if 'content' in x)


def section(doc, heading, markdown, **how):
    """Put new text in the place of what stands under a heading, up to the next one of its level, also inside a box or a column.
    Without that heading it is added at the end. Prints when that happens and when a picture or macro goes with the old text."""
    _count[0] = 100000 + len(json.dumps(doc)); new = blocks(markdown, **how); name = lambda x: ''.join(t.get('text', '') for t in x.get('content', []))
    def find(c):
        for i, x in enumerate(c):
            if x['type'] == 'heading' and name(x).strip() == heading: return c, i
            got = find(x['content']) if 'content' in x else None
            if got: return got
    c, at = find(doc['content']) or (doc['content'], None)
    if at is None:
        print(f'note: no heading "{heading}" in the page; added at its end', file=sys.stderr); c += [{'type': 'heading', 'attrs': {'level': 2}, 'content': inline(heading)}, *new]; return doc
    end = next((i for i in range(at + 1, len(c)) if c[i]['type'] == 'heading' and c[i]['attrs']['level'] <= c[at]['attrs']['level']), len(c))
    lost = sorted(set(re.findall(r'"type": "(media|extension|bodiedExtension|inlineExtension|blockCard|embedCard|table)"', json.dumps(c[at + 1:end]))))
    if lost: print(f'note: with the old text under "{heading}" also went: {", ".join(lost)}', file=sys.stderr)
    c[at + 1:end] = new; return doc


class Plan:
    """Steps for the Harness command api.run. `site` (https address) and `cloud` (from /_edge/tenant_info) are for live issue lists."""
    def __init__(self, site=None, cloud=None, tz='+09:00'): self.steps, self.how, self.tz = [], {'site': site, 'cloud': cloud}, tz      # tz: of the sprint times

    def step(self, method, path, body=None, **more):
        name = f's{len(self.steps) + 1}'; self.steps.append({'name': name, 'method': method, 'path': path, **({'body': body} if body is not None else {}), **more}); return name

    def page(self, space, title, markdown, parent=None, emoji=None, wide=False, pictures=()):
        """A Confluence page. Pictures named in the Markdown (![설명](/abs/file.png)) are attached and shown."""
        value = lambda files=None: json.dumps(adf(markdown, width=1180 if wide else 760, files=files, **self.how), ensure_ascii=False)
        local = [m for m in re.findall(r'^!\[[^\]]*\]\(([^)]+)\)$', markdown, re.M) if not m.startswith('http')]
        body = {'spaceId': str(space), 'status': 'current', 'title': title, 'body': {'representation': 'atlas_doc_format', 'value': value()}}
        if parent: body['parentId'] = str(parent)
        page = '${%s.id}' % self.step('POST', '/wiki/api/v2/pages', body)
        for key, v in (('emoji-title-published', '%x' % ord(emoji[0]) if emoji else None), ('content-appearance-published', 'full-width' if wide else None)):
            if v: self.step('POST', f'/wiki/api/v2/pages/{page}/properties', {'key': key, 'value': v})
        if local:
            files = {}
            for f in dict.fromkeys(local): files[f] = ('${%s.results.0.extensions.fileId}' % self.step('POST', f'/wiki/rest/api/content/{page}/child/attachment', upload=str(Path(f).resolve())), f'contentId-{page}')
            self.step('PUT', f'/wiki/api/v2/pages/{page}', {'id': page, 'status': 'current', 'title': title, 'version': {'number': 2}, 'body': {'representation': 'atlas_doc_format', 'value': value(files)}})
        return page

    def issue(self, project, kind, summary, markdown='', parent=None, assignee=None, due=None, priority=None, labels=(), **fields):
        """A Jira issue; other fields by their id (customfield_10016=5)."""
        f = {'project': {'key': project}, 'issuetype': {'id': kind} if str(kind).isdigit() else {'name': kind}, 'summary': summary}
        if markdown.strip(): f['description'] = adf(markdown)
        for k, v in (('parent', parent and {'key': parent}), ('assignee', assignee and {'id': assignee}), ('duedate', due), ('priority', priority and {'name': priority}), ('labels', list(labels))):
            if v: f[k] = v
        return '${%s.key}' % self.step('POST', '/rest/api/3/issue', {'fields': {**f, **fields}})

    def link(self, one, other, kind='Relates'):
        """`one` blocks (relates to, duplicates ...) `other`."""
        self.step('POST', '/rest/api/3/issueLink', {'type': {'name': kind}, 'inwardIssue': {'key': one}, 'outwardIssue': {'key': other}})

    def comment(self, issue, markdown): self.step('POST', f'/rest/api/3/issue/{issue}/comment', {'body': adf(markdown)})

    def sprint(self, board, name, goal='', start=None, end=None, issues=()):
        s = '${%s.id}' % self.step('POST', '/rest/agile/1.0/sprint', {'name': name, 'goal': goal, 'originBoardId': int(board), **({'startDate': f'{start}T09:00:00.000{self.tz}', 'endDate': f'{end}T18:00:00.000{self.tz}'} if start else {})})
        if issues: self.step('POST', f'/rest/agile/1.0/sprint/{s}/issue', {'issues': list(issues)})
        return s

    def save(self, path):
        path = Path(path).resolve(); path.parent.mkdir(parents=True, exist_ok=True)
        # ${...} in somebody's text is text; only the answers of steps are filled in
        path.write_text(re.sub(r'\$\{(?!s\d+\.)', '$${', json.dumps({'steps': self.steps}, ensure_ascii=False, indent=1))); print(f'{path}: {len(self.steps)} steps'); return path


def load(file):
    """A Markdown file with `key: value` lines between --- at its top."""
    text = Path(file).read_text(encoding='utf-8'); m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    head = dict((k.strip(), v.strip().strip('"').strip("'")) for k, v in (l.split(':', 1) for l in m[1].split('\n') if ':' in l)) if m else {}
    return head, text[m.end():] if m else text


def main():
    import argparse
    a = argparse.ArgumentParser(description='Markdown files to a plan for api.run. Page files: title, emoji, wide. Issue files: summary, type, priority, labels, due, parent, assignee.')
    a.add_argument('files', nargs='+'); a.add_argument('-o', '--out', default='plan.json'); a.add_argument('--space', help='Confluence space id'); a.add_argument('--parent', help='parent page id, or parent issue key'); a.add_argument('--project', help='Jira project key')
    a.add_argument('--under-first', action='store_true', help='the other pages go under the first one'); a.add_argument('--site'); a.add_argument('--cloud'); n = a.parse_args()
    p, parent = Plan(n.site, n.cloud), n.parent
    for i, f in enumerate(n.files):
        h, text = load(f); base = Path(f).resolve().parent; text = re.sub(r'^(!\[[^\]]*\]\()(?!https?://|/)([^)]+)\)$', lambda m: f'{m[1]}{base / m[2]})', text, flags=re.M)
        if n.project: p.issue(n.project, h.get('type', 'Task'), h.get('summary', Path(f).stem), text, parent=h.get('parent', parent), assignee=h.get('assignee'), due=h.get('due'), priority=h.get('priority'), labels=[x.strip() for x in h.get('labels', '').split(',') if x.strip()])
        else:
            made = p.page(n.space, h.get('title', Path(f).stem), text, parent=parent, emoji=h.get('emoji'), wide=h.get('wide', '').lower() == 'true')
            if n.under_first and i == 0: parent = made
    p.save(n.out)


if __name__ == '__main__': main()
