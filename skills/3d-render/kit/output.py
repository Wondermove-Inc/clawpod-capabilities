"""Rendering. What happens is chosen on the command line after `--`, so the scene script stays the same:

Results go to out/, everything else (drafts, looks, frames, notes) to 3d-kit/work/; each line printed names the file.

draft            still: half size in seconds. Film: a sheet with frames over the whole length
play             film: small moving draft (mp4)
final            full quality; a film goes on where it was stopped
at=1.5,3.2       with any of these: only these seconds, as single pictures
samples=64 engine=eevee
size=67          draws at 67 percent and delivers in full size, words drawn sharp on top: half the time
as=webm (mov, mp4, or several: as=mp4,webm) sound=music.mp3   for a film, also later for one that is finished
keep             leave the frames of a film as PNG; else they are deleted as soon as the film is whole
new              render again although nothing has changed
"""
import contextlib
import glob
import hashlib
import io
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import bpy
import numpy as np
from motion import ease
from nodes import Nodes

ROOM = 1e9                                                        # what stays free on the disk besides the frames still to come

GLOSS = .034                                                      # light that a matt surface throws back as it is, whatever its colour


def screen(c):
    """'#RRGGBB' -> 0-1 as stored in a picture."""
    return tuple(int(c.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))


def pixels(path):
    """A picture file as float array, rows from the top, values as stored."""
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    a = np.empty(im.size[0] * im.size[1] * 4, 'f')
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1]
    bpy.data.images.remove(im)
    return a


def save_pixels(a, path, quality=88):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1), 'f')], 2)
    im = bpy.data.images.new('out', w, h, alpha=True)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(a[::-1].astype('f').ravel())
    im.filepath_raw = path
    im.file_format = 'JPEG' if path.lower().endswith(('jpg', 'jpeg')) else 'PNG'
    im.save(quality=quality) if im.file_format == 'JPEG' else im.save()
    bpy.data.images.remove(im)
    return path


def shrink(a, w):
    """Smaller by averaging."""
    k = max(1, a.shape[1] // w)
    h2, w2 = a.shape[0] // k, a.shape[1] // k
    return a[:h2 * k, :w2 * k].reshape(h2, k, w2, k, -1).mean((1, 3))


def enlarge(a, w, h):
    """Larger, smooth and crisp (Catmull-Rom)."""
    for axis, n in ((0, h), (1, w)):
        m = a.shape[axis]
        x = (np.arange(n) + .5) * m / n - .5
        i = np.floor(x).astype(int)
        t = (x - i).astype('f')
        k = (-.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3)
        s = (-1, 1) + (1,) * (a.ndim - 2) if axis == 0 else (1, -1) + (1,) * (a.ndim - 2)
        a = sum(np.take(a, np.clip(i + j - 1, 0, m - 1), axis) * k[j].reshape(s) for j in range(4))
    return a


def sheet(arrays, path, cols=None, gap=8, quality=85):
    """Pictures side by side, not wider than a screen can show."""
    h, w = arrays[0].shape[:2]
    cols = min(len(arrays), cols or max(1, round(math.sqrt(len(arrays) * 1.6 * h / w))))
    rows = math.ceil(len(arrays) / cols)
    out = np.full((rows * h + (rows - 1) * gap, cols * w + (cols - 1) * gap, 3), .93, 'f')
    for i, a in enumerate(arrays):
        y, x = (i // cols) * (h + gap), (i % cols) * (w + gap)
        al = a[:h, :w, 3:4]
        out[y:y + h, x:x + w] = a[:h, :w, :3] * al + .93 * (1 - al)
    return save_pixels(out, path, quality)


def _plain_stamp(r, size):
    for k in ('date', 'time', 'render_time', 'frame', 'camera', 'scene', 'filename', 'memory', 'hostname', 'lens', 'marker', 'sequencer_strip', 'frame_range'):
        if hasattr(r, 'use_stamp_' + k):
            setattr(r, 'use_stamp_' + k, False)
    r.stamp_font_size, r.stamp_background = size, (0, 0, 0, .55)


@contextlib.contextmanager
def awake():
    """The computer does not fall asleep while something is being drawn; afterwards its own settings rule again."""
    job, win = None, None
    try:
        if sys.platform == 'darwin':
            job = subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])
        elif os.name == 'nt':
            import ctypes
            win = ctypes.windll.kernel32
            win.SetThreadExecutionState(0x80000001)
        elif shutil.which('systemd-inhibit'):
            job = subprocess.Popen(['systemd-inhibit', '--what=sleep:idle', '--why=rendering', 'tail', f'--pid={os.getpid()}', '-f', os.devnull], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    try:
        yield
    finally:
        if job:
            job.terminate()
            job.wait()
        if win:
            win.SetThreadExecutionState(0x80000000)


class Output:
    back = None                                              # exact colour behind the picture
    alpha = False                                            # transparent
    keep = False                                             # True: the frames of a film stay
    footage = None                                             # function(path, frame) that finishes a picture itself, e.g. lays it over real footage
    _look = 'true'
    _grade = dict(bloom=.05, vignette=0., grain=0.)

    # ---- engine and look ----
    def _engine(self, engine='cycles'):
        sc = self.scene
        self.engine = engine
        if engine == 'eevee':
            kinds = {'BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'}
            for k in kinds:
                try:
                    sc.render.engine = k
                    break
                except TypeError:
                    pass
            if hasattr(sc.eevee, 'use_raytracing'):
                sc.eevee.use_raytracing = True
            sc.eevee.taa_render_samples = 64
            self.device = 'GPU'
            return
        sc.render.engine = 'CYCLES'
        c = sc.cycles
        self.device = 'CPU'
        p = bpy.context.preferences.addons['cycles'].preferences
        own = '--factory-startup' in sys.argv
        if not own:                                                      # the user's Blender: use its settings, never change them
            used = [d for d in p.devices if d.use and d.type != 'CPU'] if p.compute_device_type != 'NONE' else []
            if used:
                c.device, self.device = 'GPU', used[0].name
        for kind in ('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI') if own else ():
            try:
                p.compute_device_type = kind
                p.get_devices()
            except (TypeError, ValueError):
                continue
            gpus = [d for d in p.devices if d.type == kind]
            if gpus:
                for d in p.devices:
                    d.use = d.type == kind
                c.device, self.device = 'GPU', f'{kind} {gpus[0].name}'
                break
        c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 256, True, .01
        c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
        c.denoising_input_passes, c.denoising_prefilter = 'RGB_ALBEDO_NORMAL', 'ACCURATE'
        if hasattr(c, 'denoising_use_gpu'):
            c.denoising_use_gpu = self.device != 'CPU'
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = 24, 4, 8, 20, 24, 1
        c.sample_clamp_indirect, c.sample_clamp_direct, c.blur_glossy = 8, 0, .6
        c.caustics_reflective = c.caustics_refractive = False
        c.use_light_tree = True
        sc.render.use_persistent_data = True

    def tone(self, kind='true', exposure=0., contrast=None, balance=None):
        """true: colours stay what they are (brand, shop). plain: exactly the numbers given, for flat #… graphics without light. film: soft highlights, rich darks (mood). soft: film with less contrast.
        balance: white balance in kelvin as in a camera (7500 warms, 4500 cools)."""
        v = self.scene.view_settings
        self._look = kind
        v.view_transform = {'true': 'Standard', 'plain': 'Standard'}.get(kind, 'AgX')
        looks = [contrast] if contrast else {'film': ['AgX - Medium High Contrast', 'Medium High Contrast'], 'soft': ['AgX - Base Contrast', 'None']}.get(kind, ['None'])
        for l in looks:
            try:
                v.look = l
                break
            except TypeError:
                pass
        if hasattr(v, 'use_white_balance'):
            v.use_white_balance = bool(balance)
            v.white_balance_temperature = balance or 6500
        v.exposure = exposure + {'film': .55, 'soft': .5}.get(kind, 0)
        self.scene.render.dither_intensity = 1.
        return self

    def finish(self, bloom=None, vignette=None, grain=None):
        """The last touch, off until asked for: bloom .15 (glow around lights), vignette .1, grain .006 (visible only close up; costs quality in compressed video)."""
        self._grade = {k: (v if v is not None else self._grade[k]) for k, v in dict(bloom=bloom, vignette=vignette, grain=grain).items()}
        return self

    def _true(self, n, im):
        """Colours as they are: takes away the grey that the gloss of every real surface adds (up to GLOSS), keeps everything up to 92 percent, and lets only what is brighter run softly into white.
        The idea is that of the Khronos PBR Neutral look, whose shoulder begins at 76 percent and turns pure white, red and yellow visibly darker."""
        m, ev = n.math, 2 ** self.scene.view_settings.exposure
        s = n('SeparateColor', Image=im)
        c = [m('MULTIPLY', s.outputs[i], ev) for i in range(3)]
        low = m('MAXIMUM', m('MINIMUM', m('MINIMUM', c[0], c[1]), c[2]), 0.)
        x = m('MINIMUM', low, 2 * GLOSS)
        off = m('SUBTRACT', x, m('MULTIPLY', m('MULTIPLY', x, x), .25 / GLOSS))
        c = [m('SUBTRACT', v, off) for v in c]
        top = m('MAXIMUM', m('MAXIMUM', m('MAXIMUM', c[0], c[1]), c[2]), 1e-6)
        a = .92
        over = m('GREATER_THAN', top, a)
        soft = m('SUBTRACT', 1., m('DIVIDE', (1 - a) ** 2, m('MAXIMUM', m('ADD', top, 1 - 2 * a), 1e-3)))
        new = m('ADD', m('MULTIPLY', soft, over), m('MULTIPLY', top, m('SUBTRACT', 1., over)))
        k = m('DIVIDE', new, top)
        g = m('SUBTRACT', 1., m('DIVIDE', 1., m('ADD', m('MULTIPLY', m('SUBTRACT', top, new), .15), 1.)))
        c = [m('DIVIDE', m('ADD', m('MULTIPLY', m('MULTIPLY', v, k), m('SUBTRACT', 1., g)), m('MULTIPLY', new, g)), ev) for v in c]
        out = n('CombineColor', in0=c[0], in1=c[1], in2=c[2])
        n.tree.links.new(s.outputs[3], out.inputs[3])
        return out.outputs[0]

    def _compositor(self, alpha):
        """Glow around lights and the look 'true', in this order, before the picture is written."""
        sc = self.scene
        if hasattr(sc, 'compositing_node_group'):
            t = bpy.data.node_groups.new('finish', 'CompositorNodeTree')
            t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            sc.compositing_node_group = t
            n = Nodes(t, 'CompositorNode')
            out = t.nodes.new('NodeGroupOutput')
        else:
            sc.use_nodes = True
            t = sc.node_tree
            t.nodes.clear()
            n = Nodes(t, 'CompositorNode')
            out = n('Composite')
        im = n('RLayers').outputs['Image']
        g = self._grade
        if g['bloom'] and not alpha and not self.back:
            gl = n('Glare', Image=im)
            try:
                n.put(gl, 'Type', 'Bloom')
            except Exception:
                gl.glare_type = 'BLOOM'
            for k, v in (('Threshold', 1.1), ('Smoothness', .5), ('Strength', g['bloom']), ('Size', .55), ('Maximum', 12.), ('Clamp', True)):
                n.put(gl, k, v)
            im = gl.outputs[0]
        if self._look == 'true':
            im = self._true(n, im)
        t.links.new(im, out.inputs[0])
        sc.render.use_compositing = True

    _big = False                                                 # drawn smaller than asked: enlarge before the words are laid on

    def _polish(self, path, frame=1):
        """Grain and vignette on the finished pixels, so that they are the same with every look."""
        if self.footage:
            return self.footage(path, frame)
        g = self._grade
        if not (self._big or self.titles or not self.alpha and (g['grain'] or g['vignette'] or self.back)):
            return
        a = pixels(path).copy()
        if self._big:
            a[..., :3] *= a[..., 3:]
            a = np.clip(enlarge(a, self.w, self.h), 0, 1)
            a[..., :3] /= np.maximum(a[..., 3:], 1e-6)
        if self.back and not self.alpha:                                                   # after the look, so the colour is exact
            c = np.array(screen(self.back), 'f')
            a[..., :3] = a[..., :3] * a[..., 3:] + c * (1 - a[..., 3:])
            a[..., 3] = 1
        h, w = a.shape[:2]
        if g['vignette']:
            y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
            a[..., :3] *= (1 - g['vignette'] * np.clip((x * x + y * y) / 2, 0, 1) ** 1.6)[..., None]
        if g['grain']:
            rng = np.random.default_rng(frame)
            q = rng.normal(0, 1, (h, w)).astype('f')
            q = (q + np.roll(q, 1, 0) + np.roll(q, 1, 1)) / 1.73
            l = a[..., :3].mean(2)
            a[..., :3] += (q * g['grain'] * (.35 + 1.3 * np.sqrt(np.clip(l, 0, 1)) * (1 - np.clip(l, 0, 1))))[..., None]
        for art, (t0, t1), enter, leave, speed, line in self.titles:
            t = (frame - 1) / self.fps
            if not t0 - 1e-6 <= t < t1 - 1e-6:
                continue
            k, z = ease('land')((t - t0) / speed), ease('even')((t1 - t) / (speed * .6))
            show = (1 if enter == 'cut' else min(1, (t - t0) / speed * 1.6)) * (1 if leave == 'cut' or t1 >= self.seconds - 1e-3 else z)
            o = self._overlay(art, w, h)
            if enter == 'rise' and k < 1:
                d = round((1 - k) * line * h * .6)
                o = np.concatenate([np.zeros_like(o[:d]), o[:h - d]]) if d else o
            m = o[..., 3:] * show
            if enter == 'wipe' and k < 1:
                x = np.nonzero(o[..., 3].any(0))[0]
                m = m * (np.arange(w) < x[0] + (x[-1] - x[0] + 1) * k)[None, :, None]
            was = a[..., 3:].copy()
            a[..., 3:] = m + was * (1 - m)
            a[..., :3] = (o[..., :3] * m + a[..., :3] * was * (1 - m)) / np.maximum(a[..., 3:], 1e-6)
        save_pixels(np.clip(a, 0, 1), path)

    _overlays = None

    def _overlay(self, art, w, h):
        if self._overlays is None or len(self._overlays) > 12:
            self._overlays = {}
        if (art, w, h) not in self._overlays:
            o = pixels(art.file())
            if o.shape[:2] != (h, w):                                   # drafts: average down
                k = math.ceil(o.shape[1] / w) + 1
                o[..., :3] *= o[..., 3:]
                y, x = (((np.arange(n)[:, None] + (np.arange(k) + .5) / k) * m / n).astype(int) for n, m in ((h, o.shape[0]), (w, o.shape[1])))
                o = o[y].mean(1)[:, x].mean(2)
                o[..., :3] /= np.maximum(o[..., 3:], 1e-6)
            self._overlays[(art, w, h)] = o
        return self._overlays[(art, w, h)]

    # ---- render ----
    def render(self, argv=None):
        """Last line of the script."""
        argv = argv if argv is not None else (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['draft'])
        opt = dict(a.split('=', 1) for a in argv if '=' in a)
        mode = next((a for a in argv if a in ('draft', 'play', 'final')), 'draft')
        if opt.get('sound') and not os.path.isfile(opt['sound']):
            raise FileNotFoundError(f"sound={opt['sound']}: there is no such file in {os.getcwd()}; nothing was rendered")
        if opt.get('engine'):
            self._engine(opt['engine'])
        self._ready()
        self.bake()
        sc, r, film = self.scene, self.scene.render, self.seconds > 0
        final = mode == 'final'
        smp = int(opt.get('samples', {'draft': 48, 'play': 16, 'final': getattr(self, 'samples', 64 if film else 256)}[mode]))
        if self.engine == 'cycles':
            sc.cycles.samples = smp
            sc.cycles.adaptive_threshold = (.02 if film else .01) if final else .04
            sc.cycles.adaptive_min_samples = max(8, smp // 8) if final else 0
            sc.cycles.denoising_prefilter = 'ACCURATE' if final else 'FAST'
            sc.cycles.use_animated_seed = film
        r.resolution_percentage = int(float(opt.get('size', {'draft': 50 if not film else 34, 'play': 34, 'final': 100}[mode])))
        r.use_motion_blur, r.motion_blur_shutter = film, .5
        r.film_transparent = bool(self.alpha or self.footage or self.back is not None)
        self._compositor(self.alpha or self.footage)
        im = r.image_settings
        if hasattr(im, 'media_type'):
            im.media_type = 'IMAGE'
        im.file_format, im.color_mode, im.color_depth, im.compression = 'PNG', 'RGBA' if r.film_transparent else 'RGB', '8', 30
        self._big = final and r.resolution_percentage < 100 and not self.footage
        drawn = f'{r.resolution_x * r.resolution_percentage // 100}×{r.resolution_y * r.resolution_percentage // 100}'
        print(f'· {self.name}: {mode}, {drawn}' + (f' drawn, {self.w}×{self.h} delivered' if self._big else '') + f', {smp} samples, {self.device}', flush=True)
        name = self.file('')
        if not film:
            p = self._result(name, 'png') if final else self.work(name + '_draft.png')
            with awake():
                t = self._one(1, p)
            self._noted(p)
            print(f'· {p}  {t:.1f} s' + ('' if final else f'; final about {self._guess(t, smp):.0f} s'), flush=True)
            return p
        times = [float(x) for x in opt['at'].split(',')] if 'at' in opt else None
        if times or mode == 'draft':
            n = int(opt.get('n', 12))
            ts = times or [self.seconds * (i + .5) / n for i in range(n)]
            ps, el = [], []
            for t in ts:
                p = self.work('pictures', f'{name}_{mode}_{t:05.2f}s.png')
                el.append(self._one(round(self.frame(t)), p))
                ps.append(p)
            if times:
                print('· ' + '\n· '.join(ps), f'  {sum(el):.1f} s', flush=True)
                return ps
            path = sheet([pixels(p) for p in ps], self.work(name + '_sheet.jpg'), cols=4 if self.w >= self.h else 6)
            for p in ps:
                self.own.drop(p)
            rest = sorted(el[1:] or el)                                       # the first frame also loads everything
            each = self._guess(rest[len(rest) // 2], smp)
            m = each * sc.frame_end / 60
            print(f'· {path}  final roughly {max(1, m):.0f} to {max(2, 2.5 * m):.0f} min; the film itself says it after four frames' + self._faster(2 * m), flush=True)
            return path
        with awake():
            return self._film(mode, name, opt, self.keep or 'keep' in argv, 'new' in argv)

    def _result(self, name, ending):
        """Where a finished file goes: out/name.ending, or beside it when a file of the user's has that name."""
        os.makedirs(self.out, exist_ok=True)
        return self.own.free(os.path.join(self.out, f'{name}.{ending}'))

    def _noted(self, path):
        if not self.own.mine(path):
            self.own.wrote(path)
        return path

    def _faster(self, minutes):
        """Said by itself when a render gets long."""
        if minutes < 15:
            return ''
        size = self.scene.render.resolution_percentage
        ways = [f'size=67 (about {minutes * .45:.0f} min, delivered in full size)'] if size == 100 else []
        clear = any(p.inputs['Transmission Weight'].default_value > .5 for m in bpy.data.materials if m.users and m.node_tree for p in m.node_tree.nodes if p.type == 'BSDF_PRINCIPLED')
        if self.engine == 'cycles' and not clear and self.device != 'CPU':
            ways.append(f'engine=eevee (about {minutes / 3:.0f} min; nothing here is glass: compare one picture with at=)')
        if self.fps > 24:
            ways.append('fps=24 in Studio(...) (a fifth less)')
        return '\n· shorter: ' + ' · '.join(ways) if ways else ''

    def _ready(self):
        """Nothing is black or without a view only because a step was left out."""
        lit = self.lights or any(o.type == 'LIGHT' for o in self.scene.objects) or not self._plain_world
        if not lit and self._own():
            print("· no light yet: s.stage('soft')")
            self.stage('soft')
        if not self.shots:
            if self.scene.camera:                                       # a camera made with plain bpy
                self.shots = [(0, self.seconds, self.scene.camera)]
            else:
                self.camera()

    def _guess(self, t, smp):
        k = (100 / self.scene.render.resolution_percentage) ** 2 * (getattr(self, 'samples', 64 if self.seconds else 256) / smp) * .75
        return max(1, max(t - .5, .1 * t) * k)                          # half a second of every picture is not rendering

    def _camera_at(self, f):
        if not self.shots:
            return
        t = (f - 1) / self.fps
        self.scene.camera = next((c for a, b, c in reversed(self.shots) if t >= a - 1e-6), self.shots[0][2])

    def _one(self, f, path):
        t = time.time()
        self._camera_at(f)
        self.scene.frame_set(f)
        self.scene.render.filepath = path
        for again in (False, True):
            self._quiet(lambda: bpy.ops.render.render(write_still=True))
            wide = float(pixels(path)[::7, ::7, :3].std())                  # a graphics card short of memory (another program draws too) gives an empty picture and no error
            if again or wide > .02 or getattr(self, '_wide', 0) < .06:
                break
            print(f'· picture {f} came out empty: drawn again', flush=True)
        self._wide = wide
        self._polish(path, f)
        return time.time() - t

    @staticmethod
    def _quiet(fn):
        """Blender prints a line per tile; keep our own lines readable."""
        sys.stdout.flush()
        keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return fn()
        finally:
            sys.stdout.flush()
            os.dup2(keep, 1)
            os.close(keep)
            os.close(null)

    def _film(self, mode, name, opt, keep=False, new=False):
        """Frame by frame into a folder, so a stopped render goes on; then one file, and the folder goes."""
        used = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a in ('-P', '--python')] + self._sources
        used += [bpy.path.abspath(im.filepath) for im in bpy.data.images if im.source == 'FILE']
        # Script, model or label changed: old frames are of no use. What art() drew follows from the script.
        art = os.path.join(self.own.home, 'work', 'art')
        src = b''.join(hashlib.md5(open(f, 'rb').read()).digest() for f in used if os.path.isfile(f) and os.path.dirname(f) != art)
        r = self.scene.render
        tag = hashlib.md5(src + repr((mode, self.engine, r.resolution_percentage, self.scene.cycles.samples, self.alpha)).encode()).hexdigest()[:6]
        kinds = (opt.get('as') or ('mov' if self.alpha and not self.footage else 'mp4')).split(',')
        place = (lambda k: self._result(name, k)) if mode == 'final' else (lambda k: self.work(f'{name}_draft.{k}'))
        ready, note = self.work(f'{name}_{mode}.done'), self.work(f'{name}_progress.txt')
        full = (self.w, self.h) if mode == 'final' else None

        def say(line):
            with open(note, 'w', encoding='utf-8') as f:
                f.write(f'{line}\npid {os.getpid()}\n')
        if os.path.exists(ready) and not new and not keep:                 # nothing changed since: no frame is drawn twice
            was, *there = open(ready).read().split()                       # the state and the files that show it, best first
            have = place(there[0])
            if was == tag and os.path.exists(have):
                made = [place(k) for k in kinds]
                if opt.get('sound') or not all(k in there and os.path.exists(m) for k, m in zip(kinds, made)):
                    made = [self.encode(have, m[:-len(k) - 1], k, opt.get('sound'), full) for k, m in zip(kinds, made)]
                    open(ready, 'w').write(' '.join([tag, *dict.fromkeys(there + kinds)]))
                    print('· made from the finished film:', ', '.join(made), flush=True)
                else:
                    print(f'· {made[0]} is finished and nothing has changed since; the word `new` renders it again', flush=True)
                return made[0]
        d = self.work('frames', f'{name}_{mode}')
        mark = os.path.join(d, 'tag')
        if os.path.exists(d) and not (os.path.exists(mark) and open(mark).read() == tag):
            self.own.drop(d)
            d = self.work('frames', f'{name}_{mode}')
            mark = os.path.join(d, 'tag')
        os.makedirs(d, exist_ok=True)
        open(mark, 'w').write(tag)
        n, ext = self.scene.frame_end, 'png' if keep or self.alpha else 'jpg'
        there = lambda: {int(f[:4]) for f in os.listdir(d) if re.match(r'\d{4,}\.(png|jpg)$', f)}
        todo = sorted(set(range(1, n + 1)) - there())
        each = r.resolution_x * r.resolution_y * (1 if self._big else (r.resolution_percentage / 100) ** 2) * (1.3 if ext == 'png' else .25)
        free = lambda: shutil.disk_usage(d).free
        print(f'· {len(todo)} frames to draw, about {max(len(todo) * each, 1e7) / 1e9:.2f} GB on the disk while it runs' + (', deleted at the end' if not keep else '') + f'; {free() / 1e9:.0f} GB free. How far it is: {note}', flush=True)
        stop, took = [], []
        old = signal.signal(signal.SIGTERM, lambda *_: stop.append('asked to stop'))
        start, said = time.time(), 0
        try:
            for i, f in enumerate(todo):
                if free() < (len(todo) - i) * each + ROOM:
                    stop.append(f'{free() / 1e9:.1f} GB free on the disk, {((len(todo) - i) * each + ROOM) / 1e9:.1f} GB needed for the rest')
                if not stop:
                    try:
                        took.append(self._one(f, f'{d}/part.png'))
                        self._store(f'{d}/part.png', f'{d}/{f:04d}.{ext}')
                        each = max(each * .2, os.path.getsize(f'{d}/{f:04d}.{ext}') * 1.2)
                    except (RuntimeError, OSError):
                        if free() > ROOM:
                            raise
                        stop.append('the disk is full')
                if stop:
                    line = f'STOPPED: {stop[0]}. {len(there())}/{n} frames are kept; the same command goes on from there'
                    say(line)
                    print('· ' + line, flush=True)
                    if os.path.exists(f'{d}/part.png'):
                        os.remove(f'{d}/part.png')
                    return None
                left = (time.time() - start) / (i + 1) * (len(todo) - i - 1)
                line = f'{n - len(todo) + i + 1}/{n} frames, {left / 60:.1f} min left'
                say(line)
                if len(took) == 4 and mode == 'final':
                    more = self._faster(sum(took[1:]) / 3 * (len(todo) - 1) / 60)
                    if more:
                        print(f'· about {sum(took[1:]) / 3 * (len(todo) - 1) / 60:.0f} min for the whole film{more}', flush=True)
                if time.time() - said > 15 or i == len(todo) - 1:
                    said = time.time()
                    print('· ' + line, flush=True)
        finally:
            signal.signal(signal.SIGTERM, old)
        made = []
        for k in kinds:
            m = place(k)
            made.append(self.encode(d, m[:-len(k) - 1], k, opt.get('sound'), full))
        whole = all(abs(self._length(m) - n) <= 1 for m in made)
        if whole:
            open(ready, 'w').write(' '.join([tag, *kinds]))
            if mode == 'final':
                print('· the film as a sheet, look at it: ' + self.strip(made[0], quiet=True), flush=True)
        if whole and not keep:
            self._tidy(d, name, mode)
        elif not whole:
            print(f'· the film is not {n} frames long; its frames stay in {d}', flush=True)
        print(f'· {made[0]}  {(time.time() - start) / 60:.1f} min', flush=True)
        say(f'finished: {", ".join(made)}')
        return made[0]

    @staticmethod
    def _store(part, path):
        """The finished picture under its number. As JPEG of the best quality it takes a third of the room; transparent ones stay PNG."""
        if path.endswith('jpg'):
            save_pixels(pixels(part)[..., :3], part + '.jpg', 98)
            os.remove(part)
            part += '.jpg'
        os.replace(part, path)

    @staticmethod
    def _length(film):
        try:
            c = bpy.data.movieclips.load(film)
        except RuntimeError:
            return 0
        n = c.frame_duration
        bpy.data.movieclips.remove(c)
        return n

    def _tidy(self, d, name, mode):
        """This film's frames, those of older drafts, and what was calculated for it, unless a live session or another film still needs that."""
        self.own.drop(d)
        work = os.path.join(self.own.home, 'work')
        if mode == 'final':
            self.own.drop(os.path.join(work, 'frames', f'{name}_play'))
        busy = glob.glob(os.path.join(glob.escape(work), 'frames', '*', 'tag')) or os.path.exists(os.path.join(self.own.home, 'live', 'ready'))
        if mode == 'final' and not busy:
            self.own.drop_below('cache')

    def _cutting(self, source, w=None, h=None):
        """A scene that plays a folder of frames or a film, for encoding and for sheets."""
        film = os.path.isfile(source)
        files = [source] if film else sorted(os.path.join(source, f) for f in os.listdir(source) if re.match(r'\d{4,}\.(png|jpg)$', f))
        a = (bpy.data.movieclips if film else bpy.data.images).load(files[0])
        (iw, ih), n = a.size, a.frame_duration if film else len(files)
        fps = a.fps if film else 0
        (bpy.data.movieclips if film else bpy.data.images).remove(a)
        w, h = (w, h) if w else (iw, ih)
        sc = bpy.data.scenes.new('encode')
        r = sc.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = w - w % 2, h - h % 2, 100
        r.fps, r.fps_base = self.scene.render.fps, self.scene.render.fps_base
        if film and abs(fps - r.fps / r.fps_base) > .02:                  # somebody else's film: its own speed
            r.fps, r.fps_base = math.ceil(fps - 1e-3), math.ceil(fps - 1e-3) / fps
        sc.view_settings.view_transform, sc.view_settings.look = 'Standard', 'None'
        ed = sc.sequence_editor_create()
        strips = ed.strips if hasattr(ed, 'strips') else ed.sequences
        fit = 'ORIGINAL' if (iw, ih) == (w, h) else 'FIT'
        if film:
            st = strips.new_movie('film', files[0], 2, 1, fit_method=fit)
        else:
            st = strips.new_image('film', files[0], 2, 1, fit_method=fit)
            for f in files[1:]:
                st.elements.append(os.path.basename(f))
            st.frame_final_duration = n
        sc.frame_start, sc.frame_end = 1, n
        r.use_sequencer = True
        return sc, strips, st, n

    def strip(self, film=None, n=12, at=None, width=None, name=None, quiet=False):
        """A finished film (any mp4, mov, webm) as one sheet: n moments, and the last picture before and the first after every cut. at=[seconds] for certain moments."""
        film = os.path.abspath(film or self._result(self.file(''), 'mp4'))
        wide = self.w >= self.h
        sc, _, _, long = self._cutting(film)
        r = sc.render
        fps = r.fps / r.fps_base
        wide = r.resolution_x >= r.resolution_y
        width = width or (480 if wide else 270)
        r.resolution_percentage = max(1, round(100 * width / r.resolution_x))
        want = [round(1 + t * fps) for t in at] if at else [round(1 + long * (i + .5) / n) for i in range(n)]
        if not at and film.startswith(os.path.join(self.out, self.file(''))):
            want += [f for a, _, _ in self.shots[1:] for f in (round(1 + a * fps) - 1, round(1 + a * fps))]
        want = sorted({min(max(1, f), long) for f in want})
        r.use_stamp = r.use_stamp_note = True
        _plain_stamp(r, max(12, width // 22))
        im = r.image_settings
        if hasattr(im, 'media_type'):
            im.media_type = 'IMAGE'
        im.file_format, im.color_mode = 'PNG', 'RGB'
        d, shots = self.work('frames', 'strip'), []
        os.makedirs(d, exist_ok=True)
        r.filepath = os.path.join(d, '')
        for f in want:                                                   # one-picture films: a still of the sequencer shows its first picture again and again
            sc.frame_start = sc.frame_end = f
            r.stamp_note_text = f'{(f - 1) / fps:.2f} s'
            self._quiet(lambda: bpy.ops.render.render(animation=True, scene=sc.name))
            shots.append(pixels(os.path.join(d, f'{f:04d}.png')))
        self.own.drop(d)
        bpy.data.scenes.remove(sc)
        path = sheet(shots, self.work((name or os.path.splitext(os.path.basename(film))[0] + '_film') + '.jpg'), cols=4 if wide else 7)
        if not quiet:
            print('·', path)
        return path

    def encode(self, frames, base, kind='mp4', sound=None, size=None):
        """Frames in a folder, or a finished film -> 'mp4' (H.264), 'mov' (ProRes 4444, transparent), 'webm' (VP9, transparent). An mp4 cannot be transparent: it gets the studio's background, else white."""
        path = self.own.free(f'{base}.{kind}')
        sc, strips, st, n = self._cutting(frames, *(size or ()))
        r = sc.render
        if kind == 'mp4' and self.alpha:
            c = self.back or '#FFFFFF'
            try:
                bg = strips.new_effect('ground', 'COLOR', 1, 1, length=n)
            except TypeError:
                bg = strips.new_effect('ground', 'COLOR', 1, 1, frame_end=n + 1)
            bg.color = screen(c)
            st.blend_type = 'ALPHA_OVER'
            print(f'· an mp4 has no transparency: laid on {c}; mov or webm keep it')
        if sound:
            if not os.path.isfile(sound):
                raise FileNotFoundError(f'no sound file {os.path.abspath(sound)}')
            strips.new_sound('sound', os.path.abspath(sound), 3, 1)
        im = r.image_settings
        if hasattr(im, 'media_type'):
            im.media_type = 'VIDEO'
        else:
            im.file_format = 'FFMPEG'
        ff = r.ffmpeg
        if kind == 'mp4':
            ff.format, ff.codec, ff.constant_rate_factor, ff.ffmpeg_preset, ff.gopsize = 'MPEG4', 'H264', 'PERC_LOSSLESS', 'BEST', 30
            im.color_mode = 'RGB'
        elif kind == 'mov':
            ff.format, ff.codec = 'QUICKTIME', 'PRORES'
            ff.ffmpeg_prores_profile = '4444'
            im.color_mode = 'RGBA'
        elif kind == 'webm':
            ff.format, ff.codec, ff.constant_rate_factor = 'WEBM', 'WEBM', 'HIGH'
            im.color_mode = 'RGBA'
        else:
            raise ValueError(f'as={kind}: mp4, mov or webm')
        if sound:
            ff.audio_codec, ff.audio_bitrate = ('AAC' if kind != 'webm' else 'OPUS'), 192
        r.film_transparent = kind != 'mp4'
        r.use_file_extension = False
        r.filepath = part = self.work('frames', f'{os.path.basename(base)}_part.{kind}')
        self._quiet(lambda: bpy.ops.render.render(animation=True, scene=sc.name))
        bpy.data.scenes.remove(sc)
        shutil.move(part, path)                                          # never a half-written film under the final name
        return self._noted(path)

    def save(self, path=None):
        """The .blend with everything packed, camera cuts as markers."""
        self.unbake()
        self.bake()
        self._compositor(self.alpha)
        for a, _, c in self.shots:
            m = self.scene.timeline_markers.new(c.name, frame=round(self.frame(a)))
            m.camera = c
        self._quiet(lambda: bpy.ops.file.pack_all())
        if '--factory-startup' in sys.argv:
            bpy.context.preferences.filepaths.save_version = 0            # no .blend1 beside it
        path = self.own.free(os.path.abspath(path)) if path else self._result(self.file(''), 'blend')
        self._quiet(lambda: bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, copy=True))
        self.scene.timeline_markers.clear()
        print(f'· {path}  {os.path.getsize(path) / 1e6:.1f} MB')
        return self._noted(path)
