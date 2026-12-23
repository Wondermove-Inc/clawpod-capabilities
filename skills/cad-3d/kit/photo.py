"""Product pictures: SolidCraft's path tracer with a soft key light over a pale floor. About 10-40 s a picture on 2 CPUs."""
import math, os, shutil, subprocess, tempfile
from pathlib import Path

# paper, dark and warm: floor reflectance, sky strength, key light, exposure
SETS = {'paper': (.80, .55, 7.5, .1), 'dark': (.06, .30, 11, .2), 'warm': (.74, .5, 7.5, .1)}
TINT = {'paper': (1, 1, 1), 'dark': (.9, .95, 1.1), 'warm': (1, .945, .87)}


def _area(c, t, w, h, rad, tint):
    n = [b - a for a, b in zip(c, t)]
    l = math.sqrt(sum(x * x for x in n))
    n = [x / l for x in n]
    k = math.hypot(n[0], n[1]) or 1
    u = [-n[1] / k, n[0] / k, 0]
    v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]
    return dict(center=c, u=[x * w / 2 for x in u], v=[x * h / 2 for x in v], radiance=[rad * x for x in tint])


def stage(s, lo, hi, turn, tilt, size, look, zoom, samples, at=None, floor=True, name='photo'):
    """Camera, lights and floor for a box lo..hi; turn 0 looks from the front, + walks round to the right."""
    tilt = max(tilt, 14.5) if tilt >= 0 else tilt        # lower than this the edge of the floor shows
    mid = at or [(a + b) / 2 for a, b in zip(lo, hi)]
    ty, tp, fov = math.radians(-turn), math.radians(tilt), .42
    # smallest distance at which all eight corners stay in the picture
    fwd = [math.sin(ty) * math.cos(tp) * -1, math.cos(ty) * math.cos(tp), -math.sin(tp)]
    right = [math.cos(ty), math.sin(ty), 0]
    up = [right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2], right[0] * fwd[1] - right[1] * fwd[0]]
    tv = math.tan(fov / 2)
    th = tv * size[0] / size[1]
    dist = 0
    for i in range(8):
        p = [(hi if i >> k & 1 else lo)[k] - mid[k] for k in range(3)]
        x, y, z = (sum(a * b for a, b in zip(p, q)) for q in (right, up, fwd))
        dist = max(dist, abs(x) / th - z, abs(y) / tv - z)
    dist *= 1.22 / zoom
    r = math.dist(lo, hi) / 2
    refl, sky, key, ev = SETS[look]
    t = TINT[look]
    side = [a * -.75 + b * -.65 for a, b in zip(right, fwd)]
    kc = [mid[0] + side[0] * r * 3.2, mid[1] + side[1] * r * 3.2, lo[2] + r * 4.2]
    lights = [_area(kc, mid, r * 3.4, r * 2.6, key, t)]
    opt = dict(samples=samples, max_depth=4, seed=1, tone_map='aces_fitted', denoise=True, lighting=dict(environment=[0, 0, 0], area_lights=lights),
               environment=dict(kind='sky', gradient=dict(zenith=[1.1 * t[0], 1.1 * t[1], 1.12 * t[2]], horizon=[.85 * t[0], .85 * t[1], .87 * t[2]], ground=[.4, .4, .4]), intensity=sky))
    cam = dict(target=mid, yaw=ty, pitch=tp, roll=0, distance=dist, fov=fov, up='z')
    s.cmd('render.settings.set', name=name, set=dict(width=size[0], height=size[1], exposure_ev=ev, camera=cam, background=[238, 240, 242], job=dict(method='gpu_path', options=opt)))
    if floor:
        panel = dict(id='floor', center_mm=[mid[0], mid[1], lo[2] - max(.02, r * .002)], half_u_mm=[r * 60, 0, 0], half_v_mm=[0, r * 60, 0], reflectance_linear=[refl * x for x in t])
        s.cmd('render.settings.set', name=name, set=dict(stage=[panel]))
    return cam


def shoot(cli, sc, setup, out, timeout=280):
    r = subprocess.run([cli, 'render', str(sc), '--setup', setup, '--out', str(out), '--overwrite', '--timeout', str(timeout)], capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        raise RuntimeError('render failed: ' + (r.stderr or r.stdout)[-600:])


def photo(d, name='제품사진', turn=35, tilt=24, size=(1600, 1067), look='paper', zoom=1.0, explode=False, cut=None, hide=(), only=None, samples=24, colors=None, frames=0, floor=True, flip=False):
    from sckit import MATERIALS, Session, SolidCraftError, find_cli
    tmp = Path(tempfile.mkdtemp(prefix='sckit'))
    src = tmp / 'shot.sc'
    d.cmd('file.save', path=str(src))
    s = Session(src)
    try:
        for p in d.parts:
            mat = d.mat(p)
            col = (colors or {}).get(p.name) or p.color or mat[1]
            if '도장' in p.finish:                       # paint is not metal
                mat = (*mat[:2], 0, .5)
            try:
                s.cmd('appearance.assign', bodies=[d.world(p)], color=col, opacity=1, pbr=dict(metallic=mat[2], roughness=mat[3], dielectric_ior=1.5))
            except SolidCraftError as e:
                d.say(f'photo: {p.name} keeps its drawing colour ({str(e)[:80]})')
        for f in d.screws:
            s.cmd('appearance.assign', bodies=[f.body], color=f.color, opacity=1, pbr=dict(metallic=.9, roughness=.32, dielectric_ior=1.5))
        if explode:
            for occ, mv in d.explode_moves(explode):
                s.cmd('occurrence.move', occurrence=occ, translate=mv, space='world', move_grounded=True)
        names = [b['name'] for b in s.cmd('inspect.measure', names_only=True)['bodies']]
        gone = [p for p in d.parts + d.screws if p in hide or p.name in hide or (only is not None and p not in only)]
        off = [n for p in gone for n in d.placed(p)]
        if off:
            s.cmd('browser.visibility', items=off, visible=False)
        if flip:                                     # turned over, to show the underside
            for o in s.cmd('component.list')['components'][0]['children']:
                s.cmd('occurrence.move', occurrence=o['id'], axis=[1, 0, 0], angle='180 deg', origin=[0, 0, 0], space='world', move_grounded=True)
        if cut:
            _cut(s, cut, [n for n in names if n not in off and not any(n == f.body or n.startswith(f.body + ' (') for f in d.screws)])
        bb = [b['bbox'] for b in s.cmd('inspect.measure')['bodies'] if b['name'] not in off]
        lo, hi = [min(b['min'][k] for b in bb) for k in range(3)], [max(b['max'][k] for b in bb) for k in range(3)]
        cli = find_cli()
        if not frames:
            out = d.out / f'{name}.png'
            stage(s, lo, hi, turn, tilt, size, look, zoom, samples, floor=floor)
            s.cmd('file.save', path=str(src))
            shoot(cli, src, 'photo', out)
            print(out)
            return out
        w = (min(size[0], 720), min(size[1], 480))
        for i in range(frames):
            stage(s, lo, hi, turn + 360 * i / frames, tilt, w, look, zoom * .88, max(8, samples // 2), floor=floor)
            s.cmd('file.save', path=str(src))
            shoot(cli, src, 'photo', tmp / f'f{i:03d}.png')
        out = d.out / f'{name}.gif'
        if shutil.which('ffmpeg'):
            out = d.out / f'{name}.mp4'
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-stream_loop', '1', '-i', str(tmp / 'f%03d.png'), '-pix_fmt', 'yuv420p', '-crf', '20', str(out)], check=True)
        else:
            subprocess.run(['convert', '-delay', '9', '-loop', '0', *map(str, sorted(tmp.glob('f*.png'))), '-layers', 'Optimize', str(out)], check=True)
        print(out)
        return out
    finally:
        s.close()
        shutil.rmtree(tmp, ignore_errors=True)


def _cut(s, cut, names):
    """cut={'y': 0}: take away everything in front of that plane so the inside shows ('-y' takes away what is behind)."""
    (ax, at), = cut.items()
    k = 'xyz'.index(ax[-1])
    big = 1e4
    lo, hi = [-big] * 3, [big] * 3
    if (ax[-1] == 'y') == (ax[0] != '-'):         # the front is towards -y, the right +x, the top +z
        hi[k] = float(at)
    else:
        lo[k] = float(at)
    s.cmd('solid.box', length=hi[0] - lo[0], width=hi[1] - lo[1], height=hi[2] - lo[2], corner=lo, operation='cut', targets=names)
