"""Files to passages: (place, heading, text). Pages, slides, sheets and headings are kept so that a source can be found again."""
import csv
import email
import email.policy
import html.parser
import io
import json
import mailbox
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from . import code
from .text import date, weight

PLAIN = {'.txt', '.md', '.markdown', '.rst', '.log', '.srt', '.vtt', '.yaml', '.yml', '.toml', '.ini', '.sql', '.py', '.js', '.ts', '.tsx', '.jsx', '.java', '.go', '.rs', '.c', '.h', '.cpp', '.cs', '.rb', '.php', '.sh', '.kt', '.swift', '.tex', '.adoc', '.org'}
PICTURE = {'.png', '.jpg', '.jpeg', '.webp', '.tif', '.tiff', '.bmp', '.heic', '.gif'}
SIZE = 850          # about 600 to 850 tokens: smaller passages give up more names and facts (GraphRAG, 2404.16130)


class Unread(Exception):
    pass


def decode(raw):
    for enc in ('utf-8-sig', 'cp949', 'utf-16'):
        try:
            return raw.decode(enc)
        except UnicodeError:
            continue
    return raw.decode('utf-8', 'replace')


def tool(*cmd):
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, timeout=600)
    except FileNotFoundError:
        raise Unread(f'{cmd[0]} 프로그램이 없습니다')
    except subprocess.TimeoutExpired:
        raise Unread(f'{cmd[0]}이(가) 10분 안에 끝나지 않았습니다')
    if r.returncode:
        raise Unread(decode(r.stderr).strip().splitlines()[-1][:200] if r.stderr.strip() else f'{cmd[0]} 실패')
    return decode(r.stdout)


class Strip(html.parser.HTMLParser):
    block = set('p div br li tr h1 h2 h3 h4 h5 h6 table section article header footer blockquote pre title dt dd'.split())

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript', 'svg'):
            self.skip += 1
        elif tag in self.block:
            self.out.append('\n' + '#' * int(tag[1]) + ' ' if re.fullmatch('h[1-6]', tag) else '\n')
        elif tag in ('td', 'th'):
            self.out.append(' | ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'svg'):
            self.skip = max(0, self.skip - 1)
        elif tag in self.block:
            self.out.append('\n')

    def handle_data(self, data):
        if not self.skip:
            self.out.append(re.sub(r'\s+', ' ', data))


def plain_html(s):
    p = Strip()
    p.feed(s)
    return ''.join(p.out)


def parts(text, place='', size=SIZE):
    """Cuts at headings, then paragraphs, then sentences; a heading travels with everything under it."""
    out, buf, heads = [], [], {}

    def flush():
        body = '\n'.join(buf).strip()
        if body:
            out.append((place, ' > '.join(heads[k] for k in sorted(heads)), body))
        buf.clear()

    for block in re.split(r'\n\s*\n|\n(?=#{1,6} |제\s*\d+\s*[조장]\b)|(?<=\n)(?=#{1,6} )', text.replace('\r', '')):
        block = block.strip('\n')
        if not block.strip():
            continue
        h = re.match(r'(#{1,6})\s+(.+)', block)
        a = re.match(r'(제\s*\d+\s*[조장](?:의\s*\d+)?\s*(?:[(【\[][^)】\]\n]{1,40}[)】\]])?)', block)
        if h or a:
            flush()
            level = len(h.group(1)) if h else 7 if '조' in a.group(1) else 6
            for k in [k for k in heads if k >= level]:
                del heads[k]
            heads[level] = (h.group(2) if h else a.group(1)).strip()
        if buf and weight('\n'.join(buf)) + weight(block) > size:
            flush()
        if weight(block) <= size:
            buf.append(block)
            continue
        for s in re.split(r'(?<=[^\d\s][.!?。])\s+|\n', block):
            while weight(s) > size * 1.5:           # no sentence ends: cut by length
                cut = max(1, int(len(s) * size / weight(s)))
                flush()
                buf.append(s[:cut])
                s = s[cut:]
            if buf and weight('\n'.join(buf)) + weight(s) > size:
                flush()
            buf.append(s)
    flush()
    joined = []                                       # tiny neighbours under the same heading become one
    for p in out:
        if joined and joined[-1][:2] == p[:2] and weight(joined[-1][2]) + weight(p[2]) < size:
            joined[-1] = (p[0], p[1], joined[-1][2] + '\n\n' + p[2])
        else:
            joined.append(p)
    merged = []                                       # and short sections of one page travel together
    for p in joined:
        if merged and merged[-1][0] == p[0] and weight(merged[-1][2]) + weight(p[2]) < size * 0.6:
            merged[-1] = (p[0], merged[-1][1] if merged[-1][1] == p[1] else merged[-1][1].split(' > ')[0], merged[-1][2] + '\n\n' + p[2])
        else:
            merged.append(p)
    return merged


def rows(table, sheet=''):
    """A table as 'column: value' lines, so that every row can be read by itself."""
    table = [[('' if c is None else str(c)).strip() for c in r] for r in table]
    filled = [(i, r) for i, r in enumerate(table, 1) if any(r)]
    if not filled:
        return []
    head_at = next((k for k, (_, r) in enumerate(filled[:10]) if sum(bool(c) for c in r) >= max(2, max(sum(bool(c) for c in x) for _, x in filled) * 0.6)), 0)
    head = filled[head_at][1]
    before = '\n'.join(' '.join(c for c in r if c) for _, r in filled[:head_at])
    out, buf, first, last = [], [before] if before else [], None, None
    for i, r in filled[head_at + 1:]:
        line = ' · '.join(f'{head[k]}: {c}' if k < len(head) and head[k] else c for k, c in enumerate(r) if c)
        if first is not None and weight('\n'.join(buf)) + weight(line) > SIZE:
            out.append((f'{sheet} {first}–{last}행'.strip(), '', '\n'.join(buf)))
            buf, first = [], None
        first = first or i
        last = i
        buf.append(line)
    if first is None:                                 # only a heading row
        return [(sheet, '', '\n'.join([*buf, ' · '.join(c for c in head if c)]))]
    out.append((f'{sheet} {first}–{last}행'.strip(), '', '\n'.join(buf)))
    return out


def pdf(path):
    pages = tool('pdftotext', '-layout', path, '-').split('\f')
    pages = [re.sub(r'[ \t]{3,}', '   ', p) for p in (pages[:-1] if len(pages) > 1 else pages)]
    empty = [i for i, p in enumerate(pages, 1) if len(re.sub(r'\W', '', p)) < 20]
    if len(empty) == len(pages):
        raise Unread('글자가 없는 스캔 PDF: clawpod-ocr로 읽은 원문을 넣으세요')
    out = [x for i, p in enumerate(pages, 1) for x in parts(p, f'{i}쪽')]
    note = f'글자가 없는 쪽: {", ".join(map(str, empty[:20]))}' if empty else ''
    return out, note


def slides(path):
    ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    out = []
    with zipfile.ZipFile(path) as z:
        names = sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)), key=lambda n: int(re.findall(r'\d+', n)[-1]))
        for n in names:
            i = int(re.findall(r'\d+', n)[-1])
            extra = []
            rel = f'ppt/slides/_rels/slide{i}.xml.rels'
            if rel in z.namelist():
                extra = ['ppt/' + t.replace('../', '') for t in re.findall(r'Target="([^"]*notesSlide\d+\.xml)"', z.read(rel).decode())]
            for k, f in enumerate([n, *(e for e in extra if e in z.namelist())]):
                lines = [''.join(t.text or '' for t in p.iter(ns + 't')) for p in ET.fromstring(z.read(f)).iter(ns + 'p')]
                body = '\n'.join(x for x in lines if x.strip())
                if body and not (k and body.strip().isdigit()):
                    out += parts(body, f'슬라이드 {i}' + (' 발표자 노트' if k else ''))
    return out


def workbook(path):
    try:
        import openpyxl
    except ImportError:
        raise Unread('openpyxl이 없습니다: CSV로 저장해 넣으세요')
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return [x for ws in wb.worksheets for x in rows([[c.date().isoformat() if hasattr(c, 'date') and callable(c.date) else c for c in r] for r in ws.iter_rows(values_only=True)], ws.title)]
    finally:
        wb.close()


def hwpx(path):
    out = []
    with zipfile.ZipFile(path) as z:
        for n in sorted(x for x in z.namelist() if re.fullmatch(r'Contents/section\d+\.xml', x)):
            lines = []
            for p in ET.fromstring(z.read(n)).iter():
                if p.tag.endswith('}p'):
                    lines.append(''.join(t.text or '' for r in p if r.tag.endswith('}run') for t in r if t.tag.endswith('}t')))
            out += parts('\n\n'.join(x for x in lines if x.strip()))
    return out


def hwp(path):
    render = Path(__file__).resolve().parents[3] / 'hwp' / 'scripts' / 'render.mjs'
    if not render.is_file():
        raise Unread('.hwp는 hwp 스킬로 .hwpx나 PDF로 바꿔 넣으세요')
    with tempfile.TemporaryDirectory() as d:
        tool('node', render, path, d)
        made = next(Path(d).glob('*.pdf'), None)
        if not made:
            raise Unread('한글 파일을 읽지 못했습니다')
        return pdf(made)[0]


def convert(program, path, ext):
    """Old Office formats through the ArtCraft command lines of the agent."""
    if not shutil.which(program):
        raise Unread(f'{Path(path).suffix} 파일: 새 형식으로 저장해 넣으세요')
    with tempfile.TemporaryDirectory() as d:
        made = Path(d) / ('x' + ext)
        tool(program, 'convert', path, made)
        return read(made)[0]


def letter(m):
    body = m.get_body(preferencelist=('plain', 'html'))
    text = body.get_content() if body else ''
    if body and body.get_content_type() == 'text/html':
        text = plain_html(text)
    files = [a.get_filename() for a in m.iter_attachments() if a.get_filename()]
    try:
        when = m['date'].datetime.date().isoformat() if m['date'] else ''
    except (AttributeError, ValueError, TypeError):
        when = date(str(m['date']))
    head = '\n'.join(f'{k}: {v}' for k, v in (('보낸 사람', m['from']), ('받는 사람', m['to']), ('참조', m['cc']), ('날짜', when), ('제목', m['subject']), ('첨부', ', '.join(files))) if v)
    return parts(head + '\n\n' + text, f'메일 {when} {m["subject"] or ""}'.strip()), when


def rich(path):
    return parts(tool('pandoc', '-t', 'gfm-raw_html', '--wrap=none', path))


def is_code(path):
    """1 for source code, 2 for settings of a program, 0 for a document."""
    ext = Path(path).suffix.lower()
    return 1 if ext in code.LANG else 2 if ext in code.CONFIG or Path(path).name.lower() in ('dockerfile', 'makefile', 'jenkinsfile', 'procfile') else 0


def read(path):
    """(passages, date, note). Raises Unread with what to do instead."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in PICTURE:
        raise Unread('그림: clawpod-ocr로 읽은 원문을 넣으세요')
    note = when = ''
    if ext in code.LANG:
        text = decode(path.read_bytes()).replace('\r\n', '\n').replace('\r', '\n')
        if '\0' in text[:4000]:
            raise Unread('글이 아닌 파일')
        src = code.Source(path.name, text)
        out, note = src.passages(), src.broken
        if not out:
            raise Unread('내용이 비어 있습니다')
        return out, '', note
    if ext == '.pdf':
        out, note = pdf(path)
    elif ext in ('.docx', '.odt', '.rtf', '.epub', '.ipynb'):
        out = rich(path)
    elif ext == '.doc':
        out = convert('wordcraft-cli', path, '.docx')
    elif ext == '.xls':
        out = convert('gridcraft-cli', path, '.xlsx')
    elif ext in ('.pptx', '.pptm'):
        out = slides(path)
    elif ext == '.ppt':
        out = convert('deckcraft-cli', path, '.pptx')
    elif ext in ('.xlsx', '.xlsm'):
        out = workbook(path)
    elif ext == '.hwpx':
        out = hwpx(path)
    elif ext == '.hwp':
        out = hwp(path)
    elif ext in ('.csv', '.tsv'):
        text = decode(path.read_bytes())
        out = rows(list(csv.reader(io.StringIO(text), delimiter='\t' if ext == '.tsv' else max(',;\t', key=text[:2000].count))))
    elif ext in ('.html', '.htm', '.xml'):
        out = parts(plain_html(decode(path.read_bytes())))
    elif ext == '.eml':
        out, when = letter(email.message_from_bytes(path.read_bytes(), policy=email.policy.default))
    elif ext == '.mbox':
        box = mailbox.mbox(path, factory=lambda f: email.message_from_binary_file(f, policy=email.policy.default))
        out = [p for m in box for p in letter(m)[0]]
    elif ext in ('.json', '.jsonl'):
        text = decode(path.read_bytes())
        try:
            data = [json.loads(x) for x in text.splitlines() if x.strip()] if ext == '.jsonl' else json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, list) and data and all(isinstance(x, dict) for x in data):
            heads = list(dict.fromkeys(k for x in data for k in x))
            out = rows([heads] + [[x if isinstance(x, str) else '' if x is None else json.dumps(x, ensure_ascii=False) for x in (r.get(k) for k in heads)] for r in data])
        else:
            out = parts(text if data is None else json.dumps(data, ensure_ascii=False, indent=1))
    elif ext in PLAIN or ext in code.CONFIG or not ext:
        raw = path.read_bytes()
        if b'\0' in raw[:4000] and not raw.startswith((b'\xff\xfe', b'\xfe\xff')):
            raise Unread('글이 아닌 파일')
        out = parts(decode(raw))
    else:
        raise Unread(f'{ext} 형식은 읽지 못합니다: 텍스트나 PDF로 바꿔 넣으세요')
    if not out:
        raise Unread('내용이 비어 있습니다')
    if not when:
        name = date(re.sub(r'(?<!\d)((?:19|20)\d\d)(\d\d)(\d\d)(?!\d)', r'\1-\2-\3', path.stem.replace('_', ' ')))
        whole = '\n'.join(t for _, _, t in out)
        labelled = [date(m.group(1)) for m in re.finditer(r'(?:계약일|체결일|합의일|작성일|발행일|시행일|발생일|회의일|일시|일자|날짜|\bdate\b)[^\n\d]{0,12}([^\n]{4,24})', whole, re.I)]
        when = name if len(name) > 4 else next((d for d in labelled if len(d) > 4), '') or date(whole[:300]) or name
    return out, when, note


def files(sources):
    for s in sources:
        s = Path(s).expanduser()
        listed = None
        if s.is_dir() and (s / '.git').exists():                  # a repository: what it keeps, without built and ignored files
            try:
                listed = [x for x in tool('git', '-C', s, '-c', 'core.quotepath=off', 'ls-files', '-co', '--exclude-standard', '-z').split('\0') if x]
            except Unread:
                pass
        if listed:
            yield from (f for x in sorted(set(listed)) if (s / x).is_dir() for f in files([s / x]))        # a repository inside this one
            yield from (s / x for x in sorted(set(listed)) if (s / x).is_file() and not re.search(r'(?:^|/)(?:package-lock\.json|pnpm-lock\.yaml|yarn\.lock|uv\.lock|poetry\.lock|Cargo\.lock|go\.sum|composer\.lock)$|\.min\.(?:js|css)$|\.(?:map|snap)$|(?:^|/)(?:vendor|third_party|node_modules)/', x))
        elif s.is_dir():
            been = set()
            for root, dirs, names in os.walk(s, followlinks=True):
                real = os.path.realpath(root)
                if real in been:                                      # a link that leads back
                    dirs[:] = []
                    continue
                been.add(real)
                dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in ('node_modules', '__pycache__', '__MACOSX'))
                yield from (Path(root) / n for n in sorted(names) if not n.startswith(('.', '~$')) and n != 'graph.db')
        else:
            yield s
