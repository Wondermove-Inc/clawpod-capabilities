"""Things that aren't there, in a real photo or a real shot: same lens, same standpoint, same light, shadow on the real ground.

    from footage import photo, photo_size
    P = photo(s, 'plaza.jpg', corners=[(.20, .31), (.71, .30), (.58, .52), (.33, .52)], size=(3.0, 4.0))    # four corners of something flat whose size is known
    ... build at real size, z = 0 is that ground ...
    P.light(sun=(-40, 35), ground=None)
    s.render()

Picture places are shares, (0, 0) = left bottom. Studio(name, size) must have the proportions of the photo: size=photo_size(path)."""
import math
import os
import shutil
import sys
import tempfile
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import Nodes, lin
from perspective import blur, fit, linear, noise_of, on_ground, ray, seen, solve_horizon, solve_rectangle, srgb, sun_direction, two_moments, window


# ---- in Blender ----
def photo_size(path, long=1920):
    """(width, height) for Studio(): the photo's proportions, long side at most `long`."""
    im = bpy.data.images.load(os.path.abspath(path), check_existing=True)
    w, h = im.size
    k = min(1, long / max(w, h))
    return round(w * k / 2) * 2, round(h * k / 2) * 2


def photo(s, path, corners=None, size=None, lens=None, horizon=None, eye=None, fstop=0, focus=None):
    """Stand where the photographer stood. Either corners + size (four corners of a tile field, table top, sheet of A4, parking space, in studio units), or horizon + eye + lens. Returns the Plate."""
    asp = s.w / s.h
    cam = solve_rectangle(corners, size, asp, lens) if corners else solve_horizon(horizon, eye, lens or 26, asp)
    p = Plate(s, path, cam)
    p.camera(fstop, focus)
    print(f"· camera: {cam['lens']:.0f} mm, {cam['pos'][2]:.3g} above the ground")
    return p


class Plate:
    """The photo behind, and what is measured in it. at(x, y) -> ground point under a picture place; see(X) -> picture place of a point."""

    def __init__(self, s, path, cam=None):
        self.s, self.path, self.cam, self.asp = s, os.path.abspath(path), cam, s.w / s.h
        self.soft, self.grain, self._cache, self._push = .5, None, {}, None
        self.air = None
        s.footage = self._over

    def camera(self, fstop=0, focus=None):
        s, c = self.s, self.cam
        cd = bpy.data.cameras.new('foto')
        ob = bpy.data.objects.new('foto', cd)
        s.scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(Vector(c['pos']) * s.u) @ Matrix(c['rot'].tolist()).to_4x4()
        cd.lens, cd.sensor_width = c['lens'], 36
        far = float(np.linalg.norm(c['pos'])) * s.u
        cd.clip_start, cd.clip_end = far * .01, far * 400
        cd.dof.use_dof = bool(fstop)
        if fstop:
            cd.dof.aperture_fstop, cd.dof.focus_distance = fstop, float(np.linalg.norm(np.array(focus or (0, 0, 0)) - c['pos'])) * s.u
        s.shots, s.scene.camera = [(0, s.seconds, ob)], ob
        self.ob = ob
        return ob

    def at(self, x, y, z=0.):
        return tuple(float(v) for v in on_ground(self.cam, (x, y), self.asp, z))

    def see(self, X):
        return seen(self.cam, X, self.asp)

    def sun(self, foot, top, tip):
        """(turn, up) of the sun from something upright in the photo and its shadow: P.light(sun=P.sun(foot, top, tip))."""
        t, u, h = sun_direction(self.cam, foot, top, tip, self.asp)
        print(f'· sun: turn {t:.0f}, up {u:.0f}; the thing is {h:.3g} high')
        return t, u

    def light(self, sun=None, strength=1.6, soft=.6, color='sun', sky=1., above=None, around=None, ground=None, size=40., shadow=None):
        """Light from the photo itself: its colours come from all sides and are seen in glossy things; around: an .hdr/.exr taken at the place instead (much better for chrome and glass).
        sun=(turn, up): direct light; strength 1.6 = clear noon, .5 thin cloud; soft .6 sharp shadow, 8 hazy. Without sun: overcast, only a soft contact shadow.
        above: colour of sky or ceiling overhead when the picture does not show it ('#8FB0E0' for a clear sky).
        ground: colour of the real floor, left out it is taken from the middle of the picture's lower part. shadow: things already there that receive the shadow besides the floor: simple boxes or cylinders built in their place (a step, a wall, a plinth)."""
        s = self.s
        im = bpy.data.images.load(self.path, check_existing=True)
        if around:
            s.hdri(around, sky)
        else:
            w = s.world('#FFFFFF', 0)
            w.node_tree.nodes.clear()
            n = Nodes(w.node_tree)
            tc = n('TexCoord').outputs['Generated']
            back = Matrix(self.cam['rot'].tolist()).transposed()
            rows = [n('VectorMath', operation='DOT_PRODUCT', in0=tc, in1=tuple(back[i])).outputs['Value'] for i in range(3)]
            depth = n.math('MAXIMUM', n.math('ABSOLUTE', rows[2]), .35)               # behind the camera the picture is mirrored
            rx, ry = (1, 1 / self.asp) if self.asp >= 1 else (self.asp, 1)
            f = self.cam['lens'] / 36 * .8
            u = n.math('ADD', n.math('MULTIPLY', n.math('DIVIDE', rows[0], depth), f / rx), .5)
            v = n.math('ADD', n.math('MULTIPLY', n.math('DIVIDE', rows[1], depth), f / ry), .5)
            tex = n('TexImage', Vector=n('CombineXYZ', X=u, Y=v).outputs[0], image=im, extension='MIRROR', interpolation='Linear')
            up = n('SeparateXYZ', Vector=tc).outputs[2]
            a = self.pixels(1)
            top = linear(a[:max(1, a.shape[0] // 12), :, :3]).reshape(-1, 3)
            top = top[top.sum(1) >= np.percentile(top.sum(1), 60)].mean(0)
            col = n.mix(n.map(up, -.05, .5) if above else n.map(up, .25, .8), tex.outputs[0], lin(above) if above else (*[float(q) * 1.15 for q in top], 1))       # overhead: the brighter part of the sky or ceiling
            w.node_tree.links.new(n('Background', Color=col, Strength=sky).outputs[0], n('OutputWorld').inputs[0])
        a = self.pixels(1)
        if ground is None:
            h, w_ = a.shape[:2]
            ground = tuple(float(v) for v in np.median(a[int(h * .72):int(h * .95), int(w_ * .3):int(w_ * .7), :3].reshape(-1, 3), 0))
        m = s.mat('backdrop #FFFFFF').copy()
        next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*[float(v) for v in linear(np.array(ground))], 1) if not isinstance(ground, str) else lin(ground)
        k = size / 2
        fl = s.mesh('바닥', [(-k, -k, 0), (k, -k, 0), (k, k, 0), (-k, k, 0)], [(0, 1, 2, 3)], m, smooth=0)
        for o in [fl, *(s.parts(shadow) if shadow else [])]:
            o.is_shadow_catcher = True
            if o is not fl:
                s.paint(o, m)
        s.stage_parts += [fl, *(s.parts(shadow) if shadow else [])]
        if sun:
            s.sun(sun[0], sun[1], strength, color, soft)
        s.tone('true')
        return self

    def push(self, time, on, zoom=1.5, ease='even'):
        """The picture moves in on a place (on = shares, as seen at `at`): photo and new thing together, so nothing slides. Over 1.8 a Full HD film gets soft. Say it after everything else about the camera."""
        s, cd, g = self.s, self.ob.data, self.s._ramp(time, ease)
        rx, ry = (1, 1 / self.asp) if self.asp >= 1 else (self.asp, 1)

        def window(t):
            z = zoom ** g(t)
            x, y = (min(1 - .5 / z, max(.5 / z, .5 + (c - .5) * (1 - 1 / z) / max(1e-6, 1 - 1 / zoom))) for c in on)
            return x, y, z
        self._push = window
        lens = self.cam['lens']
        s.follow(cd, 'lens', lambda t: lens * window(t)[2])
        s.follow(cd, 'shift_x', lambda t: (window(t)[0] - .5) * rx * window(t)[2])
        s.follow(cd, 'shift_y', lambda t: (window(t)[1] - .5) * ry * window(t)[2])
        return self

    def front(self, *things):
        """Simple shapes standing for what is in front in the photo (a column, a table edge): the new thing disappears behind them."""
        for o in self.s.parts(list(things)):
            o.is_holdout = True
        return self

    def frame_file(self, f):
        return self.path

    def pixels(self, f):
        from output import pixels
        p = self.frame_file(f)
        if p not in self._cache:
            self._cache = {p: pixels(p)[..., :3]}
        return self._cache[p]

    def _over(self, path, frame):
        """Rendered RGBA over the photo, in light, with the photo's softness and grain."""
        from output import pixels, save_pixels
        a = pixels(path).copy()
        h, w = a.shape[:2]
        b = self.pixels(frame)
        if self._push:
            x, y, z = self._push((frame - 1) / self.s.fps)
            b = window(b, w, h, x, 1 - y, z)
        else:
            b = fit(b, w, h)
        al = np.clip(a[..., 3:4], 0, 1)
        fg = linear(a[..., :3]) * al
        r = self.soft * w / 1920
        both = blur(np.concatenate([fg, al], 2), r)
        fg, al = both[..., :3], both[..., 3:4]
        g = self.grain if self.grain is not None else noise_of(b)
        lb = linear(b)
        if self.air is None:                                          # air and lens lift the darkest places of a photo: the new thing may not be blacker
            self.air = np.percentile(lb.reshape(-1, 3), 1, 0)
        dim = np.asarray(self.air)
        out = srgb(fg * (1 - dim) + dim * al + lb * (1 - al))
        if g:
            q = blur(np.random.default_rng(frame).normal(0, 1, (h, w)), .55)
            out += (q / q.std() * g)[..., None] * al
        save_pixels(np.clip(out, 0, 1), path)



# ---- a moving shot ----
def stills(s, movie, start=0., seconds=None):
    """A film (or part of it) as numbered pictures in the studio's size and frame rate: [paths]. Kept, so it happens once."""
    n = round((seconds or s.seconds) * s.fps)
    d = s.work('cache', f'{os.path.splitext(os.path.basename(movie))[0]}_{start:g}_{s.w}x{s.h}_{s.fps:g}')
    want = [os.path.join(d, f'{i + 1:04d}.png') for i in range(n)]
    if all(os.path.exists(p) for p in want):
        return want
    os.makedirs(d, exist_ok=True)
    clip = bpy.data.movieclips.load(os.path.abspath(movie))
    w, h, own, many = *clip.size, clip.fps, clip.frame_duration
    bpy.data.movieclips.remove(clip)
    sc = bpy.data.scenes.new('stills')
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = s.w, s.h, 100
    r.fps, r.fps_base = round(own), round(own) / own
    sc.view_settings.view_transform, sc.view_settings.look = 'Standard', 'None'
    ed = sc.sequence_editor_create()
    (ed.strips if hasattr(ed, 'strips') else ed.sequences).new_movie('film', os.path.abspath(movie), 1, 1, fit_method='FILL')
    im = r.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'IMAGE'
    im.file_format, im.color_mode, im.compression = 'PNG', 'RGB', 15
    r.use_sequencer, r.use_compositing = True, False
    take = [round((start + i / s.fps) * own) + 1 for i in range(n)]
    if take[-1] > many:
        raise ValueError(f'the film has only {many / own:.1f} s')
    sc.frame_start, sc.frame_end, r.filepath = take[0], take[-1], ''
    with tempfile.TemporaryDirectory() as raw:
        r.filepath = os.path.join(raw, 'raw_')
        s._quiet(lambda: bpy.ops.render.render(animation=True, scene=sc.name))
        for f, p in zip(take, want):
            shutil.copyfile(os.path.join(raw, f'raw_{f:04d}.png'), p)
    bpy.data.scenes.remove(sc)
    print(f'· {movie}: {w}x{h}, {own:g} fps, {n} pictures taken')
    return want


def mute(fn):
    """The solver writes thousands of lines to both outputs."""
    sys.stdout.flush()
    keep, null = [os.dup(i) for i in (1, 2)], os.open(os.devnull, os.O_WRONLY)
    for i in (1, 2):
        os.dup2(null, i)
    try:
        return fn()
    finally:
        for i, k in zip((1, 2), keep):
            os.dup2(k, i)
            os.close(k)
        os.close(null)


def within(q, poly):
    """Which of the points (n, 2) lie in the outline."""
    x, y = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    a, b = q[:, :1], q[:, 1:2]
    return (((y > b) != (y2 > b)) & (a < (x2 - x) * (b - y) / (y2 - y + 1e-12) + x)).sum(1) % 2 == 1


def shot(s, movie, known, ground=None, horizon=None, start=0., at=None, origin=None, heading=None, lens=None):
    """An uncut shot: finds the camera's path by itself. The film gets the studio's length, size and frame rate (Studio(size, seconds, fps)), beginning `start` seconds into the movie.
    Two kinds, say which by what you give:
    ground=[outline]   the camera travels (walking, drone flying past, slider): outline of a flat, textured piece of ground in the picture at the moment `at`.
    horizon=(t, left, right)   the camera only turns, tilts or stands (tripod, hovering drone): height of the horizon at the left and right edge of the picture at t seconds, when it is seen.
    known: (p, q, length): two picture places on the ground at the moment `at` whose distance is known, e.g. the ends of a parking space, 5.0. at: seconds into the shot, left out = the middle.
    origin: picture place that becomes (0, 0, 0). heading: (p, q) a line on the ground that becomes the x axis. lens: 35 mm equivalent if known.
    Zooming, strong blur and a picture full of moving people cannot be solved."""
    p = Shot.__new__(Shot)
    p.solve(s, movie, known, ground, horizon, start, at, origin, heading, lens)
    return p


class Shot(Plate):
    """What shot() gives: a Plate (light, sun, at, see ... for the moment `at`) whose camera moves."""

    def solve(self, s, movie, known, ground, horizon, start, at, origin, heading, lens):
        self.s, self.files = s, stills(s, movie, start)
        n, W, H = len(self.files), s.w, s.h
        self.key = min(n, max(1, round((at if at is not None else s.seconds / 2) * s.fps) + 1))
        self.asp = W / H
        cache = os.path.join(os.path.dirname(self.files[0]), 'turning.npz' if horizon else 'camera.npz')
        if os.path.exists(cache):
            z = np.load(cache)
            mats, pts, f_mm = z['mats'], z['pts'], float(z['lens'])
        else:
            mats, pts, f_mm = self._track(n, W, H, lens, None if horizon else np.array(ground, float))
            np.savez(cache, mats=mats, pts=pts, lens=f_mm)
        k = self.key - 1
        M = mats[k]
        cam = dict(lens=f_mm, rot=M[:3, :3], pos=M[:3, 3])
        if horizon:                                                   # up is square to the line of the horizon, the height follows from the known length
            m = mats[min(n, max(1, round(horizon[0] * s.fps) + 1)) - 1]
            eye = dict(lens=f_mm, rot=m[:3, :3], pos=m[:3, 3])
            nrm = np.cross(ray(eye, (1, horizon[2]), self.asp), ray(eye, (0, horizon[1]), self.asp))
            nrm *= np.sign(nrm @ eye['rot'][:, 1]) / np.linalg.norm(nrm)
            c, found = cam['pos'] - nrm, 'horizon'
        else:
            c, nrm, found = self._plane(pts, cam, np.array(ground, float))

        def ground_at(p):
            d = ray(cam, p, self.asp)
            return cam['pos'] + d * ((c - cam['pos']) @ nrm) / (d @ nrm)
        a, b = ground_at(known[0]), ground_at(known[1])
        size = known[2] / np.linalg.norm(b - a)
        o = ground_at(origin or (.5, .3))
        if heading:
            ex = ground_at(heading[1]) - ground_at(heading[0])
        else:                                                         # x to the right of the picture
            ex = cam['rot'][:, 0]
        ex = ex - nrm * (ex @ nrm)
        ex /= np.linalg.norm(ex)
        T = np.stack([ex, np.cross(nrm, ex), nrm])                       # solved space -> world
        self.mats = []
        for m in mats:
            w = np.eye(4)
            w[:3, :3], w[:3, 3] = T @ m[:3, :3], T @ (m[:3, 3] - o) * size
            self.mats.append(w)
        self.points = (pts - o) @ T.T * size
        self.path, self.cam = self.files[k], dict(lens=f_mm, rot=self.mats[k][:3, :3], pos=self.mats[k][:3, 3])
        self.soft, self.grain, self._cache, self._push = .6, None, {}, None
        self.air = None
        s.footage = self._over
        ob = self.camera()
        ob.rotation_mode = 'QUATERNION'
        last = None
        for i, w in enumerate(self.mats):
            r = Matrix(w[:3, :3].tolist()).to_quaternion()
            if last is not None and r.dot(last) < 0:
                r.negate()
            last = r
            ob.location, ob.rotation_quaternion = Vector(w[:3, 3]) * s.u, r
            ob.keyframe_insert('location', frame=i + 1)
            ob.keyframe_insert('rotation_quaternion', frame=i + 1)
        print(f'· shot: {len(pts)} points, {f_mm:.0f} mm, ground from {found}, camera {self.mats[k][2, 3]:.3g} above it')

    def _plane(self, pts, cam, outline):
        """The ground: a plane through the points found inside the outline."""
        q = np.array([seen(cam, X, self.asp) for X in pts])
        inside = within(q, outline)
        P = pts[inside]
        if len(P) < 6:
            raise ValueError(f'only {len(P)} points were found on that piece of ground: give a larger outline, or one with more texture')
        rng, best = np.random.default_rng(1), None
        tol = np.median(np.linalg.norm(P - np.median(P, 0), axis=1)) * .04
        for _ in range(800):
            a, b, c = P[rng.choice(len(P), 3, False)]
            v = np.cross(b - a, c - a)
            if np.linalg.norm(v) < 1e-12:
                continue
            v = v / np.linalg.norm(v)
            hit = np.abs((P - a) @ v) < tol
            if best is None or hit.sum() > best.sum():
                best = hit
        G = P[best]
        c = G.mean(0)
        nrm = np.linalg.svd(G - c)[2][2]
        if (cam['pos'] - c) @ nrm < 0:
            nrm = -nrm
        return c, nrm, f'{best.sum()} of {len(P)} points'

    def _track(self, n, W, H, lens, ground):
        clip = bpy.data.movieclips.load(self.files[0])
        clip.frame_start = 1
        t = clip.tracking
        cam = t.camera
        cam.sensor_width, cam.units, cam.pixel_aspect = 36, 'MILLIMETERS', 1
        cam.focal_length = (lens or 26) * (W / max(W, H))
        win = bpy.context.window_manager.windows[0]
        area = win.screen.areas[-1]
        kind = area.type
        area.type = 'CLIP_EDITOR'
        area.spaces.active.clip = clip
        reg = next(r for r in area.regions if r.type == 'WINDOW')
        sc = bpy.context.scene
        keep = sc.frame_start, sc.frame_end, sc.frame_current
        sc.frame_start, sc.frame_end = 1, n
        q = t.settings
        q.default_pattern_size, q.default_search_size = max(15, W // 90), max(51, W // 24)
        q.default_motion_model, q.default_correlation_min, q.use_default_normalization = 'LocRotScale', .75, True
        q.default_margin = 8

        def do(op, **kw):
            with bpy.context.temp_override(window=win, area=area, region=reg, scene=sc):
                return getattr(bpy.ops.clip, op)(**kw)
        try:
            step = max(12, math.ceil(n / 4))
            def go(f):                                                       # without a window the editor's own clock has to be set too
                sc.frame_set(f)
                area.spaces.active.clip_user.frame_current = f

            def follow(f, keep=None, **kw):
                go(f)
                old = {tr.name for tr in t.tracks}
                there = np.array([m.co[:] for tr in t.tracks if (m := tr.markers.find_frame(f)) and not m.mute] or [(9., 9.)])
                do('select_all', action='DESELECT')
                do('detect_features', margin=W // 60, placement='FRAME', **kw)
                new = [tr for tr in t.tracks if tr.name not in old]
                drop = {tr.name for tr in new if (keep and not keep(tr.markers[0].co)) or np.linalg.norm((there - np.array(tr.markers[0].co)) * (1, H / W), axis=1).min() < .012}
                for tr in t.tracks:
                    tr.select = tr.name in drop
                if drop:
                    do('delete_track')
                for tr in t.tracks:
                    tr.select = tr.name not in old
                self.s._quiet(lambda: do('track_markers', backwards=False, sequence=True))
                go(f)
                self.s._quiet(lambda: do('track_markers', backwards=True, sequence=True))
            lawn = lambda p: bool(within(np.array([p[:]]), ground)[0])
            if ground is not None:
                follow(self.key, lawn, threshold=.0001, min_distance=W // 45)          # many on the ground itself, however faint
            for f in range(1, n + 1, step):                                       # and all over, again and again as old ones leave the picture
                follow(f, threshold=.003, min_distance=W // 18)
            for tr in t.tracks:
                tr.select = len(tr.markers) < max(8, n // 12)
            if any(tr.select for tr in t.tracks):
                do('delete_track')
            q.use_keyframe_selection = False
            if ground is not None:                                        # two moments far enough apart to see depth, close enough to share points
                ob = t.objects.active
                ob.keyframe_a, ob.keyframe_b = two_moments([{m.frame: m.co[:] for m in tr.markers if not m.mute} for tr in t.tracks], n, H / W)
            q.refine_intrinsics_focal_length = lens is None
            q.use_tripod_solver = ground is None
            rec, best = t.reconstruction, None
            for limit in (4., 2., 1.2, 1.2):                              # solve, throw out what does not fit, solve again; the best one counts
                mute(lambda: do('solve_camera'))
                if rec.is_valid:
                    by = {c.frame: np.array(c.matrix) for c in rec.cameras}
                    good = [tr for tr in t.tracks if tr.has_bundle]
                    err = rec.average_error
                    if len(by) >= n * .98 and (best is None or err < best[0]):
                        best = err, by, np.array([tr.bundle for tr in good]), cam.focal_length, len(good)
                    limit = max(limit, 2.2 * float(np.median([tr.average_error for tr in good])))
                    for tr in t.tracks:
                        tr.select = not tr.has_bundle or tr.average_error > limit
                    if any(tr.select for tr in t.tracks):
                        do('delete_track')
            if best is None:
                raise ValueError('the camera path could not be solved: the shot needs sideways movement and still, textured things; try another or a shorter piece of it')
            err, by, pts, f_mm, many = best
            print(f'· tracking: {many} points, average error {err:.2f} pixels' + (' (over 1.5: look closely whether the thing slides)' if err > 1.5 else ''))
            mats, last = [], by[min(by)]
            for f in range(1, n + 1):
                last = by.get(f, last)
                m = last.copy()
                m[:3, :3] /= np.linalg.norm(m[:3, 0])
                mats.append(m)
            return np.array(mats), pts, f_mm * max(W, H) / W
        finally:
            sc.frame_start, sc.frame_end = keep[:2]
            sc.frame_set(keep[2])
            area.type = kind
            bpy.data.movieclips.remove(clip)

    def frame_file(self, f):
        return self.files[min(len(self.files), max(1, round(f))) - 1]
