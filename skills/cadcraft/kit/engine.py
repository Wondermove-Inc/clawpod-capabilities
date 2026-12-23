"""Talks to cadcraft-cli: one headless session, every command of the app reachable as E('command', **params)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_cli(install=True):
    """Path of cadcraft-cli; installs it on first use."""
    places = [os.environ.get('CADCRAFT_CLI'), shutil.which('cadcraft-cli'), '/workspace/.local/bin/cadcraft-cli',
              str(Path.home() / '.local/bin/cadcraft-cli')]
    for p in places:
        if p and os.access(p, os.X_OK):
            return p
    if not install:
        return None
    print('cadcraft-cli가 없어 설치합니다.', file=sys.stderr)
    done = subprocess.run(['bash', str(HERE.parent / 'scripts/install.sh')], stdout=sys.stderr)
    cli = find_cli(False)
    if done.returncode or not cli:
        sys.exit('CADCraft를 설치하지 못해 도면을 만들 수 없습니다. 위 안내를 보세요.')
    return cli


def plot_font():
    """An installed font with Hangul. The file names 맑은 고딕, which Windows has and the pod does not."""
    if not shutil.which('fc-list'):
        return None
    have = subprocess.run(['fc-list', ':lang=ko', 'family'], capture_output=True, text=True).stdout
    return next((f for f in ('Malgun Gothic', 'Noto Sans CJK KR', 'Noto Sans KR', 'Pretendard', 'NanumGothic') if f in have), None)


class CadError(RuntimeError):
    pass


class Engine:
    """E = Engine(); E('line', points=[[0,0],[100,0]]) -> the command's JSON result. Use as a context manager."""

    def __init__(self):
        self.font = plot_font()
        cmd = [find_cli(), 'mcp', '--headless']
        if self.font:
            cmd += ['--fontalt', self.font, '--fontfallback', self.font]
        self.err = tempfile.TemporaryFile('w+')
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, text=True, encoding='utf-8')
        self.n = 0
        self._rpc('initialize', protocolVersion='2024-11-05', capabilities={}, clientInfo={'name': 'cadkit', 'version': '1'})
        self._send(method='notifications/initialized')

    def _send(self, **m):
        try:
            self.p.stdin.write(json.dumps({'jsonrpc': '2.0', **m}, ensure_ascii=False) + '\n')
            self.p.stdin.flush()
        except BrokenPipeError:
            self._dead()

    def _dead(self):
        self.err.seek(0)
        raise CadError('cadcraft-cli가 종료되었습니다: ' + self.err.read()[-600:])

    def _rpc(self, method, **params):
        self.n += 1
        self._send(id=self.n, method=method, params=params)
        while True:
            line = self.p.stdout.readline()
            if not line:
                self._dead()
            r = json.loads(line)
            if r.get('id') == self.n:
                break
        if 'error' in r:
            raise CadError(r['error'].get('message', str(r['error'])))
        return r['result']

    def __call__(self, command, **params):
        r = self._rpc('tools/call', name='execute', arguments={'command': command, 'params': params})
        text = next((c['text'] for c in r.get('content', []) if c.get('type') == 'text'), 'null')
        if r.get('isError'):
            raise CadError(f'{command}: {text}')
        try:
            return json.loads(text)
        except ValueError:
            return text

    def close(self):
        if self.p.poll() is None:
            self.p.stdin.close()
            try:
                self.p.wait(10)
            except subprocess.TimeoutExpired:
                self.p.kill()
        self.p.stdout.close()
        self.err.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def show(path):
    """Opens a drawing in the app's window on the running desktop."""
    app = Path(find_cli()).with_name('cadcraft')
    screens = [os.environ.get('DISPLAY')] + sorted(':' + p.name[1:] for p in Path('/tmp/.X11-unix').glob('X*'))
    screen = next((s for s in screens if s and Path('/tmp/.X11-unix/X' + s.split(':')[-1].split('.')[0]).exists()), None)
    if not app.exists() or not screen:
        sys.exit('앱 창을 띄울 화면이 없습니다. PNG나 PDF로 보여 주세요.' if app.exists() else 'cadcraft 앱이 설치되어 있지 않습니다: scripts/install.sh --update')
    subprocess.Popen([str(app), str(Path(path).resolve())], env={**os.environ, 'DISPLAY': screen}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    print(f'화면 {screen}에 열었습니다: {path}')


def describe(word):
    """One line per command whose id, label or alias contains the word (the full catalogue is 170 KB)."""
    out = subprocess.run([find_cli(), 'commands', '--compact', word], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    for c in d if isinstance(d, list) else d.get('commands', []):
        print(f"{c['id']}  ({c['label']})\n    {c['params'] or '-'}")


def to_png(pdf, out, dpi=200):
    """PDF pages -> PNG files (poppler). Returns the paths."""
    if not shutil.which('pdftoppm'):
        return []
    out = Path(out)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdftoppm', '-r', str(dpi), '-png', str(pdf), t + '/p'], check=True)
        pages = sorted(Path(t).glob('p*.png'))
        res = []
        for i, p in enumerate(pages, 1):
            dst = out if len(pages) == 1 else out.with_name(f'{out.stem}-{i}{out.suffix}')
            shutil.move(str(p), dst)
            res.append(dst)
    return res


def join_pdf(parts, out):
    for tool in (['qpdf', '--empty', '--pages', *map(str, parts), '--', str(out)], ['pdfunite', *map(str, parts), str(out)]):
        if shutil.which(tool[0]):
            subprocess.run(tool, check=True)
            return True
    return False
