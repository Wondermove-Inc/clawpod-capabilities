"""Source code to facts, without a model: what a file defines, imports, calls, inherits, which tables and addresses it uses.
Python is parsed; the other languages are read by their shapes, which finds the ordinary cases and says 추측 where it had to guess."""
import ast
import re
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import PurePosixPath as P

from .text import weight

LANG = {'.py': 'py', '.pyi': 'py', '.js': 'js', '.jsx': 'js', '.mjs': 'js', '.cjs': 'js', '.ts': 'js', '.tsx': 'js', '.mts': 'js', '.cts': 'js', '.vue': 'js', '.svelte': 'js',
        '.java': 'java', '.cs': 'java', '.kt': 'kt', '.kts': 'kt', '.scala': 'kt', '.swift': 'kt', '.dart': 'java', '.go': 'go', '.rs': 'rs', '.php': 'php', '.rb': 'rb',
        '.c': 'c', '.h': 'c', '.cc': 'c', '.cpp': 'c', '.cxx': 'c', '.hpp': 'c', '.m': 'c', '.sql': 'sql'}
CONFIG = {'.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.properties', '.lock', '.xml', '.gradle', '.tf', '.proto', '.graphql', '.prisma', '.env', '.css', '.scss', '.less', '.sh', '.bash', '.ps1', '.bat', '.mk', '.cmake', '.csproj', '.sln'}
KINDS = {'파일', '함수', '클래스', '패키지', 'DB 표', '주소'}
DEFINES, IMPORTS, CALLS, INHERITS, TABLE, POINTS, SERVES, ASKS = '정의', '불러옴', '부름', '물려받음', '쓰는 표', '가리키는 표', '받는 주소', '부르는 주소'
_word = set('if for while switch catch return function new else do try with await typeof super sizeof elif print assert not and or in is lambda yield raise del match when guard using lock foreach defer select case throw synchronized constructor static'.split())
# methods every library has: the same name in the repository is no evidence
_usual = set('get set map filter push pop then add remove delete update close open read write format join append send start stop run call apply bind keys values items find sort slice split replace trim test exec match log info warn error debug create build parse load save init main reset clear copy index count first last next size length equals hash_code tostring to_string of from into unwrap clone iter collect len string print printf println require render handle execute process check validate connect query fetch emit on off once use end begin commit rollback flush wait notify insert reduce forEach some every includes concat resolve reject finally group list all any min max sum abs round now date time sleep exit'.split())

DEF = {
    'js': [('함수', re.compile(r'^[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(\w+)', re.M)),
           ('함수', re.compile(r'^[ \t]*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*(?::[^=\n]+)?=\s*(?:(?:React\.)?(?:memo|forwardRef|useCallback)\(\s*)?(?:async\s*)?(?:function\b|(?:<[^>\n]+>\s*)?\([^()]*(?:\([^()]*\)[^()]*)*\)\s*(?::[^=\n]+)?=>|\w+\s*=>)', re.M)),
           ('클래스', re.compile(r'^[ \t]*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?(?:class|interface)\s+(\w+)(?:\s*<[^>{]*>)?(?:\s+extends\s+([\w.]+))?', re.M)),
           ('메서드', re.compile(r'^[ \t]+(?:(?:public|private|protected|static|async|get|set|override)\s+)*(#?\w+)\s*(?:<[^>\n]*>)?\([^;{}]*\)\s*(?::[^;{}=]+)?\{', re.M))],
    'java': [('클래스', re.compile(r'^[ \t]*(?:[\w@()"]+\s+)*?(?:class|interface|enum|record|struct|mixin)\s+(\w+)(?:\s*<[^{]*?>)?(?:\([^)]*\))?(?:\s*(?:extends|implements|:)\s*([\w.]+))?', re.M)),
             ('메서드', re.compile(r'^[ \t]*(?:@\w+(?:\([^)\n]*\))?\s*)*(?:(?:public|private|protected|internal|static|final|abstract|virtual|override|async|synchronized|sealed|partial)\s+)*(?:[\w.]+(?:<[^;(){}=]*>)?[\[\]?]*\s+)(\w+)\s*\([^;{}]*\)\s*(?:throws\s+[\w., ]+|where\s[^{]+|async\s*)?(?:\{|=>)', re.M))],
    'kt': [('클래스', re.compile(r'^[ \t]*(?:[\w@]+\s+)*?(?:class|interface|object|struct|trait|enum|protocol|actor|extension)\s+(\w+)(?:\s*<[^{]*?>)?(?:\s*\([^)]*\))?(?:\s*(?::|extends)\s*([\w.]+))?', re.M)),
           ('메서드', re.compile(r'^[ \t]*(?:[\w@]+(?:\([^)\n]*\))?\s+)*?(?:fun|func|def)\s+(?:<[^>\n]+>\s*)?(?:[\w<>?]+\.)?(\w+)', re.M))],
    'go': [('함수', re.compile(r'^func\s+(?:\(\s*\w*\s*\*?(?P<owner>\w+)[^)]*\)\s*)?(\w+)', re.M)), ('클래스', re.compile(r'^type\s+(\w+)\s+(?:struct|interface)\b', re.M))],
    'rs': [('함수', re.compile(r'^[ \t]*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+|const\s+|unsafe\s+)*fn\s+(\w+)', re.M)), ('클래스', re.compile(r'^[ \t]*(?:pub(?:\([^)]*\))?\s+)?(?:struct|enum|trait)\s+(\w+)', re.M))],
    'php': [('클래스', re.compile(r'^[ \t]*(?:abstract\s+|final\s+)*(?:class|interface|trait)\s+(\w+)(?:\s+extends\s+([\w\\]+))?', re.M)), ('메서드', re.compile(r'^[ \t]*(?:(?:public|private|protected|static|abstract|final)\s+)*function\s+&?(\w+)', re.M))],
    'rb': [('클래스', re.compile(r'^[ \t]*(?:class|module)\s+([\w:]+)(?:\s*<\s*([\w:]+))?', re.M)), ('메서드', re.compile(r'^[ \t]*def\s+(?:self\.)?([\w?!]+)', re.M))],
    'c': [('클래스', re.compile(r'^[ \t]*(?:class|struct)\s+(\w+)\s*(?:final\s*)?(?::\s*(?:public|private|protected)?\s*([\w:]+)[^{;]*)?\{', re.M)),
          ('함수', re.compile(r'^(?!\s*(?:else|return|if|for|while|switch|do)\b)[A-Za-z_][\w \t*&:<>,~]*?[\s*&](?:(?P<owner>\w+)::)?(~?\w+)\s*\([^;{}]*\)\s*(?:const\s*|noexcept\s*|override\s*)*\{', re.M))],
}
IMPORT = {
    'js': re.compile(r'''(?:import|export)\s+(?:type\s+)?(?P<names>[\w*{}\s,$]+?)\s+from\s*['"](?P<path>[^'"]+)|(?:(?:const|let|var)\s+(?P<names2>[\w{}\s,:]+?)\s*=\s*(?:await\s+)?)?(?:require|import)\s*\(\s*['"](?P<path2>[^'"]+)|import\s*['"](?P<path3>[^'"]+)'''),
    'java': re.compile(r'^\s*(?:import|using)\s+(?:static\s+)?[\'"]?(?P<path>[\w./:*-]+)', re.M), 'kt': re.compile(r'^\s*import\s+(?P<path>[\w.*]+)', re.M),
    'go': re.compile(r'^\s*(?:import\s+)?(?:(?P<names>[\w.]+)\s+)?"(?P<path>[\w./-]+)"\s*$', re.M), 'rs': re.compile(r'^\s*(?:pub\s+)?(?:use\s+(?P<path>[\w:]+)|mod\s+(?P<path2>\w+)\s*;)', re.M),
    'php': re.compile(r'^\s*(?:use\s+(?P<path>[\w\\]+)|(?:require|include)(?:_once)?\s*\(?[^\'"\n]*[\'"](?P<path2>[^\'"]+))', re.M), 'rb': re.compile(r'^\s*require(?:_relative)?\s*[\'"](?P<path>[^\'"]+)', re.M), 'c': re.compile(r'^\s*#\s*(?:include|import)\s*"(?P<path>[^"]+)"', re.M)}
_call = re.compile(r'(?:([\w$]+)\s*(?:\?\.|\.|::|->)\s*)?([A-Za-z_$][\w$]*)[!?]?\s*(?:<[\w\s,.\[\]]*>)?\(')
_jsx = re.compile(r'(?<![\w)\]])<([A-Z]\w+)[\s/>]')
_sql = re.compile(r'\b(?:from|join|into|update|table)\s+[`"\[]?(?:\w+[`"\]]?\.[`"\[]?)?(\w+)', re.I)
_route = re.compile(r'''@?(?:\b(\w+)\s*\.\s*)?\b(route|get|post|put|patch|delete|Get|Post|Put|Patch|Delete|GetMapping|PostMapping|PutMapping|PatchMapping|DeleteMapping|RequestMapping|HttpGet|HttpPost|HttpPut|HttpDelete|HandleFunc|GET|POST|PUT|PATCH|DELETE)\s*\(\s*(?:value\s*=\s*|path\s*=\s*)?['"`](/[^'"`\s]*)''')
_server = re.compile(r'^(?:app|router|\w*[rR]outer|server|bp|\w*_bp|blueprint|fastify|r|mux|e|g|group|\w*App|Route)$')
_maker = re.compile(r'(\w+)\s*(?::[^=\n]+)?=\s*(?:await\s+)?(?:new\s+)?(?:\w+\.)?(?:Hono|OpenAPIHono|Router|express|[fF]astify|FastAPI|APIRouter|Blueprint|Flask|Elysia|KoaRouter|Starlette|Sanic|NewRouter|NewServeMux|Default|New)\s*(?:<[^;=]{0,200}?>)?\s*\(')
_mount = re.compile(r'''\.\s*(?:route|use|mount|register|include_router)\s*\(\s*(?:['"`](/[^'"`]*)['"`]\s*,\s*(?:[\w.]+\s*,\s*)*?)?(\w+)(?:\.\w+)?\s*(?:,\s*(?:url_)?prefix\s*[=:]\s*['"](/[^'"]*)['"])?''')
_prefix = re.compile(r'''\b(?:APIRouter|Blueprint|express\.Router)\([^)]*?prefix\s*=\s*['"](/[^'"]*)''')
_verb = re.compile(r'''\.\s*(get|post|put|patch|delete)\s*(?:<[^(]*>)?\(|method\s*:\s*['"](GET|POST|PUT|PATCH|DELETE)''', re.I)
_client = re.compile(r'(\w+)\s*=\s*(?:await\s+)?(?:new\s+)?(?:axios|ky|got|request|superagent|ofetch|createClient|\w*[cC]lient|requests|httpx)\b')
_asks = re.compile(r'\b\w*(?:fetch|axios|request|api|http|client|swr|query|mutat|ajax|got|ky|curl|post|get|put|patch|delete)\w*\s*(?:<[^()]*>)?\(|method\s*:|\burl\s*[:=]', re.I)
_goes = re.compile(r'\bhref\b|<Link|router\.\s*(?:push|replace|prefetch)|navigate\(|redirect\(|pathname|\bto=')
_str = re.compile(r'''['"`](/[\w\-./:{}$<>]*)''')


class Unit:
    __slots__ = ('kind', 'name', 'owner', 'base', 'first', 'last', 'doc')

    def __init__(self, kind, name, owner, base, first, last):
        self.kind, self.name, self.owner, self.base, self.first, self.last = kind, name, owner, base, first, last

    @property
    def full(self):
        return f'{self.owner}.{self.name}' if self.owner else self.name


class Source:
    """One file: units it defines, imports (path, {local name: name there}), calls (line, receiver, name)."""

    def __init__(self, name, text):
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        self.name, self.text = name, re.sub(r'\w{200,}', lambda m: ' ' * len(m.group()), text) if re.search(r'\w{200}', text) else text   # keys and blobs
        self.broken = ''
        self.lang = LANG.get(P(name).suffix.lower(), '')
        self.lines = text.split('\n')
        self.units, self.imports, self.calls, self.tables, self.links = [], [], [], [], []
        self.clean = None
        self.starts = [0]
        for l in self.lines:
            self.starts.append(self.starts[-1] + len(l) + 1)
        if self.lang == 'py':
            try:
                self._python(ast.parse(text))
            except (SyntaxError, ValueError, RecursionError) as e:
                self.broken = f'문법 오류로 코드 구조를 못 읽음 ({getattr(e, "lineno", None) or "?"}행): 글 검색만 됨'
        elif self.lang == 'sql':
            self._tables()
        elif self.lang:
            self._shapes()

    def line(self, at):
        return bisect_right(self.starts, at)

    def _python(self, tree):
        def walk(node, owner, top):
            for c in ast.iter_child_nodes(node):
                if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    is_class = isinstance(c, ast.ClassDef)
                    base = next((b.id if isinstance(b, ast.Name) else b.attr for b in c.bases if isinstance(b, (ast.Name, ast.Attribute))), None) if is_class else None
                    first = min([c.lineno, *(d.lineno for d in c.decorator_list)])
                    if top:
                        self.units.append(Unit('클래스' if is_class else '함수', c.name, owner, base, first, c.end_lineno))
                    walk(c, c.name if is_class else owner, top and is_class)
                    continue
                if isinstance(c, ast.Import):
                    for a in c.names:
                        self.imports.append((a.name, {a.asname or a.name.split('.')[0]: None}, c.lineno))
                elif isinstance(c, ast.ImportFrom):
                    self.imports.append(('.' * c.level + (c.module or ''), {a.asname or a.name: a.name for a in c.names}, c.lineno))
                elif isinstance(c, ast.Call):
                    f = c.func
                    if isinstance(f, ast.Name):
                        self.calls.append((c.lineno, None, f.id))
                    elif isinstance(f, ast.Attribute):
                        v = f.value
                        self.calls.append((c.lineno, v.id if isinstance(v, ast.Name) else v.attr if isinstance(v, ast.Attribute) else v.func.id if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) else '?', f.attr))
                walk(c, owner, top and not isinstance(c, (ast.Lambda, ast.Call)))
        walk(tree, None, True)

    def _clean(self):
        """Comments and strings blanked, lines kept."""
        hashes = self.lang in ('rb', 'php')
        rx = re.compile(r'/\*.*?\*/|//[^\n]*' + (r'|(?<![\w$])#[^\n]*' if hashes else '') + r'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`', re.S)

        def blank(m):
            t = m.group()
            if t[0] == '`':                                   # code inside ${} still calls
                return re.sub(r'\$\{[^}]*\}|[^\n]', lambda x: x.group() if len(x.group()) > 1 else ' ', t).replace('{', ' ').replace('}', ' ')
            return t[0] + re.sub(r'[^\n]', ' ', t[1:-1]) + t[-1] if t[0] in '"\'' else re.sub(r'[^\n]', ' ', t)
        return rx.sub(blank, self.text)

    def _shapes(self):
        clean = self.clean = self._clean()
        pair, stack = {}, []
        for m in re.finditer(r'[{}]', clean):
            if m.group() == '{':
                stack.append(m.start())
            elif stack:
                pair[stack.pop()] = m.start()

        def end(m):
            if self.lang == 'rb':
                indent = re.match(r'[ \t]*', m.group()).group()
                e = re.compile(rf'^{indent}end\b', re.M).search(clean, m.end())
                return e.end() if e else m.end()
            at = m.end() - 1
            if clean[at:at + 1] != '{':                       # function Button({ id }) {: the braces of the parameters are not the body
                p = re.compile(r'\s*(?:<[^(){}]*>)?\s*\(').match(clean, m.end())
                if p:
                    depth = 1
                    at = p.end()
                    while at < len(clean) and depth:
                        depth += {'(': 1, ')': -1}.get(clean[at], 0)
                        at += 1
                    if self.lang == 'js' and (t := re.compile(r'\s*:').match(clean, at)):      # ): Promise<{ ok: boolean }> {
                        at, depth = t.end(), 0
                        while at < len(clean):
                            c = clean[at]
                            if c == '{' and depth <= 0 and clean[t.start():at].rstrip()[-1:] not in ':|&':
                                break
                            if c == '{':
                                at = pair.get(at, at)
                            elif c in '<([' or c in '>)]' and clean[at - 1] != '=':
                                depth += 1 if c in '<([' else -1
                            elif c == ';' and depth <= 0:
                                break
                            at += 1
            b = clean.find('{', at)
            stop = re.compile(r';|\n\s*\n').search(clean, max(at, m.end()))
            if b >= 0 and not (stop and stop.start() < b):
                return pair.get(b, m.end())
            return stop.start() if stop else m.end()

        found = []
        for kind, rx in DEF[self.lang]:
            for m in rx.finditer(clean):
                name = m.group(m.re.groups if kind != '클래스' and 'owner' in rx.groupindex else 1)
                if name in _word or not name:
                    continue
                found.append((m.start() + len(m.group()) - len(m.group().lstrip()), end(m), kind, name, m.group(2) if kind == '클래스' and rx.groups > 1 else None, m.groupdict().get('owner')))
        if self.lang == 'rs':
            found += [(m.start(), pair.get(clean.find('{', m.end()), m.end()), '', m.group(1), None, None) for m in re.finditer(r'^[ \t]*impl\b(?:<[^{]*?>)?\s*(?:[\w:<>, ]+\s+for\s+)?(\w+)', clean, re.M)]
        found.sort(key=lambda x: (x[0], -x[1]))
        seen = set()
        for i, (a, b, kind, name, base, owner) in enumerate(found):
            around = [f for f in found[max(0, i - 400):i] if f[0] < a and f[1] >= b]
            holder = next((f for f in reversed(around) if f[2] in ('클래스', '')), None)
            inside = next((f for f in reversed(around) if f[2] in ('함수', '메서드')), None)
            if not kind or inside or (kind == '메서드' and not holder and self.lang == 'js') or (a, name) in seen:
                continue
            seen.add((a, name))
            self.units.append(Unit('클래스' if kind == '클래스' else '함수', name, owner or (holder[3] if holder and kind != '클래스' else None), (base or '').split('.')[-1].split('\\')[-1] or None, self.line(a), self.line(b)))
        for m in IMPORT[self.lang].finditer(self.text):
            g = m.groupdict()
            path = g.get('path') or g.get('path2') or g.get('path3')
            if not path or clean[m.start():m.end()].strip() == '':
                continue
            names = {}
            for x in re.split(r'[{},]', (g.get('names') or g.get('names2') or '')):
                x = x.replace('type ', '').strip()
                a = re.split(r'\s+as\s+|\s*:\s*', x)
                if a[0]:
                    names[a[-1]] = None if a[0] == '*' else a[0]
            if self.lang in ('java', 'kt', 'php', 'rs'):
                last = re.split(r'[./:\\]+', path)[-1]
                names[last] = last
            elif self.lang == 'go':
                names = {next(iter(names), path.split('/')[-1]): None}
            self.imports.append((path, names, self.line(m.start('path') if g.get('path') else m.start())))
        heads = {(u.first, u.name) for u in self.units}
        for m in _call.finditer(clean):
            n = m.group(2)
            line = self.line(m.start(2))
            if n not in _word and (line, n) not in heads:
                self.calls.append((line, m.group(1), n))
        if P(self.name).suffix in ('.tsx', '.jsx', '.js', '.vue', '.svelte'):
            self.calls += [(self.line(m.start()), None, m.group(1)) for m in _jsx.finditer(clean)]

    def _tables(self):
        text = re.sub(r'--[^\n]*|/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group()), self.text, flags=re.S)
        name = r'[`"\[]?(?:\w+[`"\]]?\.[`"\[]?)?(\w+)[`"\]]?'
        for m in re.finditer(rf'(?:create\s+(?:\w+\s+)?table\s+(?:if\s+not\s+exists\s+)?|alter\s+table\s+(?:only\s+)?(?:if\s+exists\s+)?){name}', text, re.I):
            stop = re.compile(r';|\n[ \t]*go[ \t]*(?=\n|$)|\b(?:create|alter)\s+(?:\w+\s+)?table\b', re.I).search(text, m.end())
            body = text[m.end():stop.start() if stop else len(text)]
            if m.group().lower().startswith('create'):
                self.tables.append((m.group(1), self.line(m.start())))
            self.links += [(m.group(1), r.group(1), self.line(m.end() + r.start())) for r in re.finditer(rf'\breferences\s+{name}', body, re.I)]

    def passages(self, size=850):
        """Whole functions together, with their lines."""
        cuts = sorted({1, *(u.first for u in self.units if not u.owner or u.last - u.first > 15)})
        blocks = [(a, b - 1) for a, b in zip(cuts, [*cuts[1:], len(self.lines) + 1])]
        out = []
        for a, b in blocks:
            while a <= b:
                w, e = 0, a
                while e <= b and (w < size or e == a):
                    w += weight(self.lines[e - 1]) + 1
                    e += 1
                last = out[-1] if out else None
                if last and last[2] + w < size:
                    out[-1] = (last[0], e - 1, last[2] + w)
                else:
                    out.append((a, e - 1, w))
                a = e
        res = []
        for a, b, _ in out:
            body = '\n'.join(l[:400] for l in self.lines[a - 1:b])
            if body.strip():
                res.append((f'{a}–{b}행', ', '.join(dict.fromkeys(u.full for u in self.units if a <= u.first <= b))[:200], body))
        return res


def structure(sources):
    """Facts over all files: (subject, relation, object, file, line, guess). A name is (kind, full name, short names)."""
    files = {s.name: s for s in sources}
    tails = defaultdict(list)
    folders = defaultdict(list)
    for n in files:
        p = P(n)
        folders[str(p.parent)].append(n)
        for stem in {str(p), str(p.with_suffix('')), *([str(p.parent)] if p.stem in ('index', '__init__', 'mod', 'main') and p.stem != 'main' else [])}:
            parts = stem.split('/')
            for i in range(len(parts)):
                tails['/'.join(parts[i:])].append(n)
    fam = lambda n: files[n].lang

    def locate(src, path):
        """Files an import means, [] for a library."""
        here, lang = P(src.name).parent, src.lang
        if lang == 'py':
            dots = len(path) - len(path.lstrip('.'))
            rest = path.lstrip('.').replace('.', '/')
            if dots:
                base = here
                for _ in range(dots - 1):
                    base = base.parent
                want = str(base / rest) if rest else str(base)
                return [n for n in tails.get(want, []) if str(P(n).with_suffix('')) in (want, want + '/__init__')]
            path = rest
        elif lang in ('js', 'c', 'rb', 'php') and (path.startswith('.') or lang in ('c', 'rb')):
            parts = []
            for x in (str(here) + '/' + path).split('/'):
                parts = parts[:-1] if x == '..' else parts if x == '.' else parts + [x]
            want = '/'.join(parts)
            for w in (want, re.sub(r'\.(?:m|c)?jsx?$', '', want)):
                hit = [n for n in tails.get(w, []) if n == w or str(P(n).with_suffix('')) in (w, w + '/index')]
                if hit:
                    return hit[:1]
            if path.startswith('.'):
                return []
        elif lang == 'js':
            path = re.sub(r'^(?:@|~|#|src)/', '', path) if re.match(r'(?:@|~|#|src)/', path) else path
        elif lang == 'go':
            parts = path.split('/')
            for i in range(len(parts)):
                hit = [d for d in folders if d == '/'.join(parts[i:]) or d.endswith('/' + '/'.join(parts[i:]))]
                if len(hit) == 1 and (len(parts) - i > 1 or i == 0 or '.' in parts[0]):
                    return [n for n in folders[hit[0]] if fam(n) == 'go']
            return []
        else:
            path = re.sub(r'^(?:crate|self|super)::', '', path).replace('::', '/').replace('\\', '/').replace('.', '/') if not path.startswith('package:') else path[8:]
            path = path.rstrip('/*')
        parts = path.split('/')
        for cut in range(0, 2):                                # com.shop.Pay.charge: the class, then the member
            want = '/'.join(parts[:len(parts) - cut])
            hit = sorted({n for n in tails.get(want, []) if fam(n) == lang}, key=lambda n: (len(P(n).parts), n))
            if hit and (len(hit) == 1 or lang == 'py' and str(P(hit[0]).parts[-1]) == '__init__.py'):
                return hit[:1]
            if lang in ('js', 'rb', 'c'):
                break
        return []

    def library(src, path):
        if src.lang == 'py':
            top = path.split('.')[0]
            return '' if not top or top in sys.stdlib_module_names else top
        if src.lang == 'js':
            if path.startswith(('.', '/', '~/', '@/', '#', 'node:')) or path in ('fs', 'path', 'os', 'http', 'https', 'url', 'util', 'crypto', 'events', 'child_process', 'stream', 'assert', 'zlib', 'net', 'readline'):
                return ''
            return '/'.join(path.split('/')[:2 if path[0] == '@' else 1])
        if src.lang == 'go':
            return '/'.join(path.split('/')[:3]) if '.' in path.split('/')[0] else ''
        return ''

    units = [(n, u) for n, s in files.items() for u in s.units]
    by_name, in_file, by_class = defaultdict(list), defaultdict(dict), defaultdict(list)
    for n, u in units:
        u.doc = n
        by_name[u.name].append(u)
        in_file[n].setdefault(u.full, u)
        if u.owner:
            by_class[(u.owner, u.name)].append(u)
            if fam(n) in ('go', 'java', 'kt', 'php', 'rb', 'rs', 'c'):
                in_file[n].setdefault(u.name, u)
    tables = {t.lower(): t for s in files.values() for t, _ in s.tables}
    file_name = lambda n: ('파일', n, [P(n).name])
    unit_name = lambda u: (u.kind, f'{u.full} ({u.doc})', [u.name] + ([u.full] if u.owner else []))
    out, routes, by_path, handlers, mounts = [], {}, defaultdict(list), {}, {}

    def innermost(s, line):
        best = None
        for u in s.units:
            if u.first <= line <= u.last and (best is None or u.first >= best.first):
                best = u
        return best

    for n, s in files.items():
        me = file_name(n)
        for u in s.units:
            out.append((me, DEFINES, unit_name(u), n, u.first, False))
        for t, line in s.tables:
            out.append((me, DEFINES, ('DB 표', t, []), n, line, False))
        for a, b, line in s.links:
            out.append((('DB 표', tables.get(a.lower(), a), []), POINTS, ('DB 표', tables.get(b.lower(), b), []), n, line, False))
        if not s.lang or s.lang == 'sql':
            continue
        local, reach = {}, set()
        for path, names, line in s.imports:
            hit = locate(s, path)
            if s.lang == 'py' and names:                       # from . import a, b: the modules themselves
                for loc, orig in names.items():
                    sub = locate(s, (path if path.endswith('.') else path + '.') + orig) if orig and orig != '*' else []
                    if sub:
                        local[loc] = (sub, None)
                        reach.update(sub)
                        out.append((me, IMPORTS, file_name(sub[0]), n, line, False))
            for loc, orig in names.items():
                if hit and loc not in local:
                    local[loc] = (hit, orig)
            if hit:
                if not (s.lang == 'py' and names and all(l in local and local[l][1] is None and local[l][0] != hit for l in names)):
                    for h in hit[:1] if s.lang != 'go' else hit[:6]:
                        if h != n:
                            out.append((me, IMPORTS, file_name(h), n, line, False))
                reach.update(hit)
            elif not any(l in local for l in names):
                lib = library(s, path)
                if lib:
                    out.append((me, IMPORTS, ('패키지', lib, []), n, line, False))
        near = [x for x in folders[str(P(n).parent)] if fam(x) == s.lang] if s.lang in ('go', 'java', 'kt', 'c', 'rs', 'php', 'rb') else []

        def resolve(line, recv, name, holder):
            """(unit, guessed)"""
            mine = in_file[n]
            if recv in ('self', 'this', 'cls', 'super', '$this'):
                own = holder.owner if holder else None
                if own and f'{own}.{name}' in mine:
                    return mine[f'{own}.{name}'], False
                hit = by_name.get(name, []) if s.lang != 'js' else []
                return (hit[0], True) if len(hit) == 1 and name.lower() not in _usual else (None, False)
            if recv is None:
                if name in mine and (not mine[name].owner or s.lang not in ('js', 'py')):
                    return mine[name], False
                if name in local:
                    fs, orig = local[name]
                    for f in fs:
                        u = in_file[f].get(orig or name) or in_file[f].get(name)
                        if u:
                            return u, False
                    hit = [u for u in by_name.get(orig or name, []) if not u.owner]
                    return (hit[0], False) if len(hit) == 1 else (None, False)
                for f in near:
                    if name in in_file[f]:
                        return in_file[f][name], False
                if s.lang in ('js', 'py'):                       # neither here nor imported: a built-in or a parameter
                    return None, False
            else:
                if recv in local:
                    fs, orig = local[recv]
                    for f in fs:
                        u = in_file[f].get(f'{orig or recv}.{name}') or (in_file[f].get(name) if orig is None or orig == 'default' else None)
                        if u:
                            return u, False
                if f'{recv}.{name}' in mine:
                    return mine[f'{recv}.{name}'], False
                hit = by_class.get((recv, name), [])
                if len(hit) == 1:
                    return hit[0], False
            hit = by_name.get(name, [])
            if s.lang in ('js', 'py') and not (hit and hit[0].doc in reach) or recv == '?':     # measured: such guesses were nearly all wrong (path.read_text())
                return None, False
            if len(hit) == 1 and len(name) > 3 and name.lower() not in _usual and fam(hit[0].doc) == s.lang:
                return hit[0], hit[0].doc not in reach or s.lang == 'py' and recv is not None
            return None, False

        for u in s.units:
            if u.base:
                hit, guess = resolve(u.first, None, u.base, None)
                if hit is None and len([x for x in by_name.get(u.base, []) if x.kind == '클래스']) == 1:
                    hit, guess = [x for x in by_name[u.base] if x.kind == '클래스'][0], True
                if hit and hit is not u:
                    out.append((unit_name(u), INHERITS, unit_name(hit), n, u.first, guess))
        for line, recv, name in s.calls:
            holder = innermost(s, line)
            hit, guess = resolve(line, recv, name, holder)
            if hit and hit is not holder and not (hit.kind == '클래스' and holder and holder.owner == hit.name and hit.doc == n):
                out.append((unit_name(holder) if holder else me, CALLS, unit_name(hit), n, line, guess))
        if tables:
            for i, l in enumerate(s.lines, 1):
                for m in _sql.finditer(l):
                    t = tables.get(m.group(1).lower())
                    if t and re.search(r'\b(?:select\b|insert\s+into|update\s+\S+\s+set|delete\s+from|alter\s+table|truncate)', '\n'.join(s.lines[max(0, i - 13):i + 3]), re.I) and not l.lstrip().startswith(('import', 'from ', '//', '#', '*')):
                        holder = innermost(s, i)
                        out.append((unit_name(holder) if holder else me, TABLE, ('DB 표', t, []), n, i, False))
        handlers[n] = []
        servers = {m.group(1) for m in _maker.finditer(s.text)}
        clients = {m.group(1) for m in _client.finditer(s.text)}
        for m in _route.finditer(s.text):
            line = s.line(m.start())
            verb = re.sub(r'Mapping|Http', '', m.group(2)).upper()
            verb = '' if verb in ('ROUTE', 'REQUEST', 'HANDLEFUNC') else verb
            at = m.group().startswith('@') or 'Mapping' in m.group(2) or m.group(2) == 'HandleFunc'
            if not at and not (m.group(1) and (m.group(1) in servers or m.group(1) not in clients and _server.match(m.group(1)))) or m.group(2) == 'route' and not at:
                continue
            holder = innermost(s, line)
            last = line
            if at:
                holder = next((u for u in s.units if line <= u.first <= line + 8 or u.first <= line <= u.last and u.kind == '함수'), holder)
            elif s.clean:                                        # the handler written inside the call belongs to the address
                depth = 0
                for k in range(s.clean.find('(', m.start()), min(len(s.clean), m.start() + 60000)):
                    depth += {'(': 1, ')': -1}.get(s.clean[k], 0)
                    if depth == 0:
                        last = s.line(k)
                        break
            handlers[n].append((line, last, holder, verb, m.group(3), at))
        mounts[n] = []
        for m in _mount.finditer(s.text):
            fs = local.get(m.group(2), ([], None))[0]
            if fs and (m.group(1) or m.group(3)):
                mounts[n].append((fs[0], m.group(1) or m.group(3)))
    before = defaultdict(set)                                     # file -> where its addresses hang
    for n in files:
        for f, path in mounts.get(n, ()):
            before[f].add((n, path))

    def prefixes(n, depth=0):
        own = _prefix.search(files[n].text)
        own = own.group(1) if own else ''
        if not before.get(n) or depth > 3:
            return [own]
        return sorted({(up.rstrip('/') + '/' + path.strip('/')).rstrip('/') + own for m, path in before[n] if m != n for up in prefixes(m, depth + 1)})[:3] or [own]

    # a web server in front passes /api/proxy/orders on to /orders
    def served_as(path):
        parts = path.strip('/').split('/')
        for i in range(min(4, len(parts))):
            hit = by_path.get('/' + '/'.join(parts[i:]))
            if hit and (i == 0 or len(parts) - i > 1 or re.fullmatch(r'(?:api|proxy|backend|v\d)', '/'.join(parts[:i]).split('/')[-1])):
                return hit
            if not re.fullmatch(r'api|proxy|backend|server|gateway|bff|v\d|rest|\{\}', parts[i]):
                break
        return None

    shape = lambda x: re.sub(r'/{2,}', '/', re.sub(r'<(?:\w+:)?(\w+)>|:(\w+)|\$?\{[^}]*\}', '{}', x)).rstrip('/') or '/'
    inside = defaultdict(list)
    for n, hs in handlers.items():
        s = files[n]
        klass = {h[2].full: h[4] for h in hs if h[5] and h[2] and h[2].kind == '클래스'}
        for line, last, holder, verb, path, at in hs:
            if at and holder and holder.kind == '클래스':
                continue
            up = klass.get(holder.owner, '') if holder and holder.owner else ''
            for pre in prefixes(n):
                full = shape(pre + up + '/' + path.strip('/'))
                name = f'{verb} {full}'.strip()
                if full == '/' and not verb:
                    continue
                if name not in routes:
                    routes[name] = full
                    by_path[full].append(name)
                out.append((unit_name(holder) if holder and holder.kind == '함수' else file_name(n), SERVES, ('주소', name, []), n, line, False))
                if last > line:
                    inside[n].append((line, last, name))
    if inside:                                                    # what the handler calls, the address calls
        extra = []
        for s_, rel, o, n, line, guess in out:
            if rel in (CALLS, TABLE) and s_[0] == '파일' or rel in (CALLS, TABLE) and inside.get(n):
                hit = min(((b - a, name) for a, b, name in inside.get(n, ()) if a <= line <= b), default=None)
                if hit:
                    extra.append((('주소', hit[1], []), rel, o, n, line, guess))
        out += extra
    if routes:
        served = {(n, h[0]) for n, hs in handlers.items() for h in hs}
        for n, s in files.items():
            for i, l in enumerate(s.lines, 1):
                if '/' not in l or (n, i) in served or re.search(r'\.\s*(?:use|route|mount|register)\s*\(|RegExp|\bimport\b|\.test\(|\.match\(|\breplace\(', l):
                    continue
                near = '\n'.join(s.lines[max(0, i - 3):i])
                if _goes.search(l) and not re.search(r'fetch\s*\(', l):      # a page to go to, not a request
                    continue
                for m in _str.finditer(l):
                    names = served_as(shape(m.group(1).split('?')[0]))
                    if not names or len(m.group(1)) < 4:
                        continue
                    after = '\n'.join(s.lines[i - 1:i + 7])
                    v = re.search(r'''method\s*:\s*['"](\w+)''', after) or _verb.search('\n'.join(s.lines[max(0, i - 2):i]))
                    v = next((x for x in v.groups() if x), '').upper() if v else 'GET' if re.search(r'\bfetch\s*\(', '\n'.join(s.lines[max(0, i - 2):i])) else ''
                    fit = [x for x in names if v and x.startswith(v + ' ')] or [x for x in names if not re.match('[A-Z]+ ', x)]
                    sure = bool(fit) or len(names) == 1            # which verb was not to be seen: all of them, as a guess
                    names = fit or names
                    holder = innermost(s, i)
                    for x in names:
                        out.append((unit_name(holder) if holder else file_name(n), ASKS, ('주소', x, []), n, i, not sure or not _asks.search(near)))
    return out
