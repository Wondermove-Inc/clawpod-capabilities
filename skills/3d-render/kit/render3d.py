"""3d-render kit. In a scene script:

    import sys; sys.path.insert(0, '/path/to/3d-render/kit')
    from render3d import Studio
    s = Studio('이름', '4:5')

blender -b --factory-startup -P scene.py -- draft|play|final   (see output.py)
"""
import math
import os
import re
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')        # Windows
from shapes import Shapes, circle, fillet, rrect, spline            # noqa: E402,F401
from materials import Materials                                      # noqa: E402
from light import Light                                              # noqa: E402
from camera import Camera                                            # noqa: E402
from motion import Motion                                            # noqa: E402
from moves import Moves                                              # noqa: E402
from real import Real                                                # noqa: E402
import lettering                                                     # noqa: E402
from lettering import Lettering                                      # noqa: E402
from output import Output                                            # noqa: E402
from check import Check                                              # noqa: E402
from own import Own                                                  # noqa: E402
from nodes import Nodes, lin, shade, shader                          # noqa: E402,F401

UNITS = {'mm': .001, 'cm': .01, 'm': 1., 'in': .0254, 'ft': .3048}


def shape(size):
    """'16:9', '32:9', '16x9' -> pixels with 1080 on the short side; '1920x600' or (w, h) -> exactly that."""
    if isinstance(size, str):
        m = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*[:x×*/]\s*(\d+(?:\.\d+)?)\s*', size)
        if not m or not float(m[1]) or not float(m[2]):
            raise ValueError(f"size {size!r}: write a shape such as '4:5', '16:9', '32:9', or pixels such as '1920x600' or (1920, 600)")
        w, h = float(m[1]), float(m[2])
        size = (w, h) if min(w, h) >= 100 else (1080 * w / min(w, h), 1080 * h / min(w, h))
    w, h = (max(2, 2 * round(v / 2)) for v in size)                   # films need even numbers
    if (w, h) != tuple(size) and max(abs(w - size[0]), abs(h - size[1])) >= 1:
        print(f'· {w}×{h} pixels (even numbers, films need them)')
    return w, h


def unit_size(unit):
    if isinstance(unit, str):
        u = UNITS.get(unit.strip().lower())
        if u is None:
            raise ValueError(f"unit {unit!r}: one of {', '.join(UNITS)}, or a number: how many metres one unit is in the studio (unit=.01 for a cell, a planet, a city)")
        return u
    if not unit > 0:
        raise ValueError(f'unit {unit!r} has to be larger than 0')
    return float(unit)


class Studio(Shapes, Materials, Light, Camera, Moves, Motion, Real, Lettering, Output, Check):
    """size '4:5', '16:9' ... or (width, height). seconds makes it a film. unit is what every number you give means;
    for things that are not of our size (cells, planets, a whole city) say how large one unit should be in the studio: unit=.01 = one unit is 1 cm on the table."""

    def __init__(self, name, size='4:5', seconds=0, fps=30, unit='mm', out='out', engine='cycles'):
        w, h = shape(size)
        self.u = unit_size(unit)
        if fps <= 0 or seconds < 0:
            raise ValueError('fps has to be larger than 0 and seconds not below 0')
        if bpy.app.version < (4, 5):
            print(f'· Blender {bpy.app.version_string} is older than 4.5, which this kit was made for: references/computer.md installs a new one beside it')
        self._empty()
        self.name, self.out, self.seconds, self.fps = name, os.path.abspath(out), seconds, fps
        self.own = lettering.OWN = Own(os.path.dirname(self.out))
        self.mm = .001 if isinstance(unit, str) else self.u / 10     # grain of materials
        self._mmu = self.u / self.mm                                 # studio units -> millimetres
        self.scene = bpy.context.scene
        self.layer = bpy.context.view_layer
        self.scene.name = re.sub(r'\W+', ' ', name)
        self._mats, self._inner, self._keys, self._base = {}, {}, {}, {}
        self.stage_parts, self.lights, self.shots, self.titles, self._sources = [], {}, [], [], []
        self.w, self.h = w, h
        r = self.scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        r.fps, r.fps_base = (int(fps), 1) if fps == int(fps) else (math.ceil(fps), math.ceil(fps) / fps)
        self.scene.frame_start, self.scene.frame_end = 1, max(1, round(seconds * fps))
        self._engine(engine)
        self.world('#FFFFFF', 0)
        self._plain_world = True

    @property
    def scene(self):
        """The Blender scene of this Studio."""
        try:
            self._scene.name
        except ReferenceError:
            raise RuntimeError('this Studio ended when a newer Studio(...) began: one scene at a time') from None
        return self._scene

    @scene.setter
    def scene(self, sc):
        self._scene = sc

    @staticmethod
    def _empty():
        if bpy.app.background and '--factory-startup' in sys.argv:       # our own Blender, not one the user works in
            bpy.ops.wm.read_factory_settings(use_empty=True)
            return
        sc = bpy.data.scenes.new('new')                              # an open window keeps its layout, and a user's own scenes stay
        sc['3d-render'] = True
        for w in bpy.context.window_manager.windows:
            w.scene = sc
        for old in [x for x in bpy.data.scenes if x != sc and x.get('3d-render')]:
            for o in list(old.collection.all_objects):
                bpy.data.objects.remove(o)
            bpy.data.scenes.remove(old)

    def work(self, *names):
        """A path for scratch files (drafts, caches): <project>/3d-kit/work/<names>. Noted as the kit's, so that cleaning up finds it."""
        return self.own.work(*names)

    def file(self, ending):
        """A plain name for files: the studio's name without signs that a disk does not take."""
        return re.sub(r'[\\/:*?"<>|\0-\x1f]+', '_', self.name).strip(' .') + ending

    def frame(self, t):
        """Seconds -> frame number (may be a fraction)."""
        return 1 + t * self.fps
