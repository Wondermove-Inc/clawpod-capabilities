"""Blender stays open and the scene grows step by step. No add-on, no port, no Python on the computer.

    blender -b --factory-startup -P 3d-kit/kit/live.py        (without -b the user can watch)

Steps go to 3d-kit/live/in/NAME.py, the answer (printed text, or the error) comes as 3d-kit/live/out/NAME.txt; `sh 3d-kit/kit/step.sh NAME` does both.
A step sent again under the same name replaces the old one, and what came after it is built again. Names stay for the next step.
Also there in every step:
    look()  facts()  api('word')      see check.py
    strip('film.mp4')                 a finished film as one sheet
    play()                            in a window: the film once through its cuts, then the picture in its real colours
    back(1)                           forget the last step(s)
    new()                             forget all steps
    scene('name.py')                  all steps as one script that can be run again
    final('name.py', 'final')         the same, and render it in the background
    done()                            close Blender; done(clean=True) also takes away everything of the kit but the results
Each answer lists what the step added, changed or removed. A step with an error leaves no trace: the scene is put back to how it was before it.
Steps are kept in steps.json: a session that is started again goes on with them.
A step may run 120 seconds; a first line `# limit 900` allows a long simulation more.
"""
import ast
import ctypes
import io
import json
import re
import shutil
import signal
import os
import subprocess
import sys
import threading
import time
import traceback
from contextlib import redirect_stderr, redirect_stdout
import bpy

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import check                                                 # noqa: E402
import render3d                                              # noqa: E402
from own import Own                                          # noqa: E402

_UP = os.path.dirname(KIT)
DIR = os.path.abspath(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv[:-1] else os.path.join(os.path.dirname(KIT), 'live')
IN, OUT = os.path.join(DIR, 'in'), os.path.join(DIR, 'out')
MINE = Own(os.path.dirname(_UP) if os.path.basename(_UP).startswith('3d-kit') else os.getcwd())      # the project folder
SHOWS = ('look', 'facts', 'api', 'strip', 'play', 'back', 'new', 'scene', 'final', 'done')      # calls that build nothing
DEEDS = ('look', 'facts', 'strip', 'render', 'save', 'export')      # s.save() and its like are done once, when asked for, not on every rebuild
steps, env, stop, now = [], {}, False, None                  # steps: [(name, text)]; now = the step that is running
jobs = []                                                    # renders started from here


def studio():
    for v in reversed(list(env.values())):
        if isinstance(v, render3d.Studio):
            try:
                v.scene
                return v
            except RuntimeError:                                      # ended when a newer one began under another name
                pass
    return None


def need():
    s = studio()
    if s is None:
        raise RuntimeError("no Studio yet: s = Studio('name', '4:5')")
    return s


def back(n=1):
    del steps[len(steps) - max(0, n):]
    rebuild()
    print(f'· {len(steps)} steps left')


def new():
    steps.clear()
    rebuild()
    print('· all steps forgotten')


def scene(path='scene.py'):
    """Written beside what the user or the agent changed by hand, never over it."""
    want, path = os.path.abspath(path), MINE.free(os.path.abspath(path))
    if path != want:
        print(f'· {os.path.basename(want)} was changed or made by somebody else and stays')
    quiet = [n for n in SHOWS if any(re.search(rf'(?<![\w.]){n}\(', t) for _, t in steps + ([now] if now else []))]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f"import sys\nsys.path.insert(0, {KIT!r})\nfrom render3d import *\n\n"
                + (' = '.join(quiet) + ' = lambda *a, **k: None                     # only for the live session\n\n' if quiet else '')
                + '\n\n'.join(t for _, t in steps + ([now] if now else [])) + '\n\ns.render()\n'.replace('s.', f'{handle()}.', 1))
    MINE.wrote(path)
    print('·', path)
    return path


def handle():
    """What the Studio is called in the steps."""
    s = studio()
    return next((k for k, v in reversed(list(env.items())) if v is s and s is not None), 's')


def final(path='scene.py', *args):
    p = scene(path)
    log = MINE.work(os.path.basename(p)[:-3] + '.log')
    kw = {'creationflags': 0x00000208} if os.name == 'nt' else {'start_new_session': True}
    with open(log, 'w') as f:
        jobs.append(subprocess.Popen([bpy.app.binary_path, '-b', '--factory-startup', '-P', p, '--', *(args or ('final',))], stdout=f, stderr=f, stdin=subprocess.DEVNULL, **kw))
    print('· rendering in the background; see', log)


def done(clean=False):
    global stop
    for j in jobs:
        j.poll()                                                  # one that has ended is not at work any more
    if clean and not MINE.clean(only_say=True):
        return
    stop = 'clean' if clean else True


def play():
    """For somebody who watches: the film once with its cuts, then (or at once for a still) the picture as it will be rendered."""
    s = need()
    if bpy.app.background:
        print('· play() is for a session with a window (started without -b)')
        return
    s._ready()
    show()
    if s.seconds:
        s.bake()
        marks(s)
        s.scene.frame_set(1)
        bpy.app.handlers.frame_change_post.append(at_end)
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            bpy.ops.screen.animation_play()
    else:
        real()


def marks(s):
    s.scene.timeline_markers.clear()
    for a, _, c in s.shots:
        s.scene.timeline_markers.new(c.name, frame=round(s.frame(a))).camera = c


def at_end(sc, *_):
    if sc.frame_current >= sc.frame_end:
        bpy.app.timers.register(halt, first_interval=.01)


def halt():
    """The film has run once: stand still on its last picture, in real colours."""
    if at_end in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(at_end)
    w = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=w):
        if w.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
    s = studio()
    if s:
        s.scene.frame_set(s.scene.frame_end)
        real()


def still():
    """Before a step: no film running, no keys, no markers."""
    if bpy.app.background:
        return
    if at_end in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(at_end)
    w = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=w):
        if w.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
    s = studio()
    if s:
        s.scene.timeline_markers.clear()
        s.unbake()
        s.scene.frame_set(1)


def views():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                yield w, a, a.spaces[0]


def real():
    for _, _, sp in views():
        sp.shading.type = 'RENDERED'


def nothing(*a, **k):
    """Stands for look() and its like while the scene is built again."""


KEPT = {n: getattr(render3d.Studio, n) for n in DEEDS}


def calls():
    return dict(back=back, new=new, scene=scene, final=final, done=done, play=play, api=lambda w: check.api(w, studio()),
                look=lambda *a, **k: need().look(*a, **k), facts=lambda *a, **k: need().facts(*a, **k), strip=lambda *a, **k: need().strip(*a, **k))


def fresh():
    env.clear()
    env.update(vars(render3d), bpy=bpy, __name__='live', **calls())


def hushed(on):
    """on: the calls that only show something do nothing; off: they are back, but never in place of a thing of the same name."""
    was = calls()
    for n in SHOWS:
        if on and getattr(env.get(n), '__module__', None) == __name__ or not on and env.get(n) is nothing:
            env[n] = nothing if on else was[n]
    for n in DEEDS:
        setattr(render3d.Studio, n, nothing if on else KEPT[n])


def rebuild():
    """Build the scene again from the steps. Never fails: a step that does not work any more is left out and named."""
    global steps
    t = time.time()
    fresh()
    hushed(True)
    good, bad = [], []
    with redirect_stdout(io.StringIO()):
        for name, text in list(steps):
            try:
                exec(compile(text, name, 'exec'), env)
                good.append((name, text))
            except BaseException as e:
                bad.append(f'step {name!r}: {type(e).__name__}: {e}')
    hushed(False)
    steps = good
    if bad:
        print('· these steps could not be built again and are left out of the scene; send them again if they are wanted:\n  ' + '\n  '.join(bad))
    if time.time() - t > 5:
        print(f'· scene built again in {time.time() - t:.0f} s')


def saved():
    with open(MEMORY + '.part', 'w', encoding='utf-8') as f:
        json.dump(steps, f, ensure_ascii=False, indent=1)
    os.replace(MEMORY + '.part', MEMORY)


def lasting(text):
    """The step without calls that only show something: exactly the call goes, whatever else stands on its line stays."""
    tree, lines = ast.parse(text), text.encode('utf-8').split(b'\n')
    for n in reversed(tree.body):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
            f = n.value.func
            if (isinstance(f, ast.Name) and f.id in SHOWS) or (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.attr in DEEDS):
                a, b = n.lineno - 1, n.end_lineno - 1
                lines[a:b + 1] = [lines[a][:n.col_offset] + b'\0' + lines[b][n.end_col_offset:]]
    out = []
    for l in b'\n'.join(lines).decode('utf-8').split('\n'):
        if '\0' in l:
            l = re.sub(r'\0[ \t]*;?[ \t]*', '', l)
            l = re.sub(r'[ \t]*;[ \t]*$', '', l)
            if not l.strip() or l.strip().startswith('#'):
                continue
        out.append(l)
    return '\n'.join(out).strip()


def state():
    out = {}
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE', 'FONT', 'LIGHT', 'EMPTY'):
            m = o.active_material.name if getattr(o, 'active_material', None) else ''
            out[o.name] = tuple(round(v, 5) for v in (*o.location, *o.rotation_euler, *o.scale)), tuple(round(v, 5) for v in o.dimensions), m, o.parent.name if o.parent else ''
    return out


def shape():
    """Rough picture of everything a step can have touched, to see whether a failed one did anything at all."""
    s = studio()
    return state(), {k: len(getattr(bpy.data, k)) for k in ('objects', 'meshes', 'curves', 'materials', 'lights', 'cameras', 'images', 'node_groups', 'worlds', 'scenes')}, \
        s and {k: len(v) if hasattr(v, '__len__') else repr(v) for k, v in vars(s).items() if k not in ('_scene', 'layer', '_overlays')}, [(id(v), k) for k, v in env.items()]


def changed(a, b):
    line = []
    for word, names in (('added', [k for k in b if k not in a and not b[k][3]]), ('removed', [k for k in a if k not in b and not a[k][3]]),
                        ('moved', [k for k in b if k in a and a[k][0] != b[k][0]]), ('resized', [k for k in b if k in a and a[k][1] != b[k][1]]),
                        ('material', [k for k in b if k in a and a[k][2] != b[k][2]])):
        if names:
            line.append(word + ' ' + ', '.join(names[:8]) + (f' and {len(names) - 8} more' if len(names) > 8 else ''))
    return '; '.join(line)


def decoded(raw):
    """What an editor or a shell on any system may have written."""
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return raw.decode('utf-16')
    if 0 in raw:                                                      # UTF-16 without its mark: figures, brackets and blanks have an empty half
        return raw.decode('utf-16-le' if raw[1::2].count(0) >= raw[::2].count(0) else 'utf-16-be', 'replace')
    for code in ('utf-8-sig', 'cp949'):
        try:
            return raw.decode(code)
        except UnicodeDecodeError:
            pass
    return raw.decode('utf-8', 'replace')


class TooLong(Exception):
    pass


def helpers(text):
    """Only imports, functions and classes of a step whose scene is given up."""
    tree = ast.parse(text)
    return '\n'.join(ast.get_source_segment(text, n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)))


def studio_name(text):
    """The name in s = Studio('name', ...) of this step, else None."""
    for n in ast.parse(text).body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', getattr(n.value.func, 'attr', '')) == 'Studio':
            a = n.value.args
            return ast.unparse(a[0]) if a else ''
    return None


def do(name, text):
    """Run one step; what is printed is the answer."""
    global now, steps
    t, before, were = time.time(), shape(), list(steps)
    done_, spot, keep = False, 0, ''
    m = re.match(r'\s*#\s*limit\s+(\d+)', text)
    limit = int(m[1]) if m else 120
    clock = threading.Timer(limit, ctypes.pythonapi.PyThreadState_SetAsyncExc, (ctypes.c_ulong(threading.get_ident()), ctypes.py_object(TooLong)))
    clock.daemon = True
    clock.start()
    try:
        keep = lasting(text)
        compile(text, name, 'exec')
        old = next((i for i, (n, _) in enumerate(steps) if n == name), None)
        first = next((i for i, (_, x) in enumerate(steps) if studio_name(x) is not None), None)
        mine = studio_name(text)
        if mine is not None and first is not None and (old is None or mine != studio_name(steps[old][1] or 'pass')):
            # Another scene begins: of the old one only its helpers stay.
            steps = steps[:first] + [(n, h) for n, h in ((n, helpers(x)) for n, x in steps[first:]) if h and n != name]
            old = None
        if old is not None and keep:
            n_after = len(steps) - old - 1
            steps[old] = (name, keep)
            spot = 1
            if n_after or steps[:old]:
                part = steps[old + 1:]
                steps = steps[:old]
                rebuild()
                now = (name, keep)
                exec(compile(text, name, 'exec'), env)
                steps.append((name, keep))
                now = None
                for n, x in part:
                    hushed(True)
                    try:
                        with redirect_stdout(io.StringIO()):
                            exec(compile(x, n, 'exec'), env)
                        steps.append((n, x))
                    except TooLong:
                        raise
                    except BaseException as e:
                        raise RuntimeError(f'step {name!r} was replaced, but then step {n!r} does not work any more: {type(e).__name__}: {e}') from None
                    finally:
                        hushed(False)
                print(f'· step {name!r} replaced' + (f', {n_after} later steps built again' if n_after else ''))
            else:
                now = (name, keep)
                exec(compile(text, name, 'exec'), env)
        else:
            now = (name, keep) if keep else None
            spot = 1
            exec(compile(text, name, 'exec'), env)
            if keep:
                steps.append((name, keep))
        done_ = True
        clock.cancel()
        if not bpy.app.background and not playing():
            show()
        c = changed(before[0], state())
        if c:
            print('·', c)
        print(f'· ok, step {len(steps)}, {time.time() - t:.1f} s')
    except BaseException as x:
        clock.cancel()
        if done_:
            raise
        if isinstance(x, TooLong):
            print(f'· stopped after {limit} s; a first line `# limit 900` gives a step more time')
        print(told(x, text, name))
        steps = were
        now = None
        # Nothing was touched yet (a typing error, a wrong name in the first line): nothing has to be built again.
        if spot and not (first_statement(x, text, name) and shape() == before):
            rebuild()
        print('· not done, the scene is as before this step')
    now = None


def told(x, text, name):
    """The error with the lines of the step (and of the kit) that led to it."""
    out, code = [], text.split('\n')
    for f in traceback.extract_tb(x.__traceback__):
        if f.filename == name:
            out.append(f'  your line {f.lineno}: {code[f.lineno - 1].strip() if f.lineno <= len(code) else ""}')
        elif os.path.dirname(f.filename) == KIT and os.path.basename(f.filename) != 'live.py':
            out.append(f'  {os.path.basename(f.filename)}:{f.lineno} {f.name}: {f.line}')
    return 'ERROR\n' + '\n'.join(out[:3] + (['  ...'] if len(out) > 6 else []) + out[3:][-3:] + [''.join(traceback.format_exception_only(x)).strip()])


def first_statement(x, text, name):
    """Did it fail in the first statement of the step?"""
    if isinstance(x, SyntaxError):
        return True
    at = [f.lineno for f in traceback.extract_tb(x.__traceback__) if f.filename == name]
    body = ast.parse(text).body
    return bool(at and body and at[0] <= body[0].end_lineno)


def run(path):
    """A file from in/: whatever is in it, an answer comes and the session lives on."""
    name = os.path.splitext(os.path.basename(path))[0]
    old = os.path.join(OUT, name + '.txt')
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        try:
            with open(path, 'rb') as f:
                raw = f.read()
            if os.path.exists(old):                                    # first the old answer goes, then the step: so nobody reads the old one
                MINE.drop(old) or os.rename(old, MINE.free(old))
            os.remove(path)
            MINE.note(old)
            check.Check.STEP = name
            check.Check._used.pop(name, None)
            still()
            do(name, decoded(raw).replace('\r\n', '\n'))
            saved()
        except BaseException:
            print('· the session itself had a problem with this step:\n' + traceback.format_exc())
    for _ in range(50):                                               # a reader on Windows may still hold the old answer
        try:
            with open(old + '.part', 'w', encoding='utf-8') as f:
                f.write(buf.getvalue())
            os.replace(old + '.part', old)
            break
        except OSError:
            time.sleep(.1)


def playing():
    return any(w.screen.is_animation_playing for w in bpy.context.window_manager.windows) or any(sp.shading.type == 'RENDERED' for _, _, sp in views())


def show():
    """In a window: the picture as the camera sees it, with materials, nothing in the way."""
    s = studio()
    if s is None:
        return
    if s.shots:
        s._camera_at(1)
        s.scene.frame_set(1)
    for w, a, sp in views():
        sp.region_3d.view_perspective, sp.shading.type, sp.overlay.show_overlays = 'CAMERA' if s.shots else 'PERSP', 'MATERIAL', False
        with bpy.context.temp_override(window=w, area=a, region=next(r for r in a.regions if r.type == 'WINDOW')):
            bpy.ops.view3d.view_center_camera() if s.shots else bpy.ops.view3d.view_all()


def leave(*_):
    """Close without a trace: no folder of Blender in the temp folder, no sign that a session runs here."""
    if os.path.exists(READY) and open(READY).read() == ME:
        os.remove(READY)
        if stop == 'clean':
            time.sleep(3)                                             # the last answer is still being read
            with redirect_stdout(io.StringIO()):
                MINE.clean()
    shutil.rmtree(bpy.app.tempdir, ignore_errors=True)
    os._exit(0)                                                       # nothing of the user's is open in this Blender


def tick():
    global stop
    if not os.path.exists(READY) or open(READY).read() != ME:        # a newer session took over the folder
        stop = stop or True
    for f in [] if stop else sorted(os.listdir(IN), key=lambda f: os.path.getmtime(os.path.join(IN, f))):
        p = os.path.join(IN, f)
        if f.endswith('.py') and time.time() - os.path.getmtime(p) > .15:
            run(p)
            if stop:
                break
    if stop:
        leave()
    return .1


if bpy.app.background:
    bpy.ops.wm.read_factory_settings(use_empty=True)
os.chdir(MINE.base)                                              # out/, 'logo.svg' and the like mean the project folder, wherever Blender was started
for d in (IN, OUT):
    os.makedirs(d, exist_ok=True)
READY, MEMORY = (os.path.join(DIR, n) for n in ('ready', 'steps.json'))
for f_ in (READY, MEMORY, os.path.join(DIR, 'started'), os.path.join(_UP, 'live.log')):
    MINE.note(f_)
ME = f'{bpy.app.version_string} pid {os.getpid()}'
with open(READY, 'w') as f_:                                          # from now on an older session leaves the folder to this one
    f_.write(ME)
signal.signal(signal.SIGTERM, leave)
fresh()
if os.path.exists(MEMORY):
    b_ = io.StringIO()
    with redirect_stdout(b_):
        try:
            steps = [tuple(x) for x in json.load(open(MEMORY, encoding='utf-8'))]
            rebuild()
            saved()
        except ValueError:
            steps = []
            print('· steps.json could not be read')
    print(f'· {len(steps)} steps of the last session are back ({", ".join(n for n, _ in steps)}); new() begins from nothing\n' + b_.getvalue(), flush=True)
with open(os.path.join(DIR, 'started.part'), 'w') as f_:
    f_.write(ME)
os.replace(os.path.join(DIR, 'started.part'), os.path.join(DIR, 'started'))      # steps.json is read, steps are taken
print('· live, waiting in', IN, flush=True)
if bpy.app.background:
    while not stop:
        tick()
        time.sleep(.1)
else:
    bpy.context.preferences.view.show_splash = False                  # this session only, nothing is saved
    bpy.app.timers.register(tick, persistent=True)
