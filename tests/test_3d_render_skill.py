from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "3d-render"
KIT = SKILL / "kit"
SAMPLES = sorted((SKILL / "samples").glob("*.py"))

# Pure maths of the kit, run without Blender: only the names it imports have to exist.
PROBE = r"""
import json, math, sys, types
import numpy as np
bpy = types.ModuleType('bpy'); bpy.types = types.SimpleNamespace(Material=object, Node=object, NodeSocket=object)
mu = types.ModuleType('mathutils')
class Vector(tuple):
    x = property(lambda s: s[0]); y = property(lambda s: s[1])
    length = property(lambda s: math.hypot(*s))
    def __new__(cls, v=(0, 0, 0)): return tuple.__new__(cls, v)
    def __add__(a, b): return Vector(p + q for p, q in zip(a, b))
    def __sub__(a, b): return Vector(p - q for p, q in zip(a, b))
    def __mul__(a, k): return Vector(p * k for p in a)
    def __truediv__(a, k): return Vector(p / k for p in a)
    def dot(a, b): return sum(p * q for p, q in zip(a, b))
    def normalized(a): return a / a.length
for n in ('Matrix', 'Euler', 'Quaternion'): setattr(mu, n, object)
mu.Vector = Vector
sys.modules.update({'bpy': bpy, 'mathutils': mu, 'mathutils.bvhtree': types.SimpleNamespace(BVHTree=object)})
sys.path.insert(0, sys.argv[1])
import files, lettering, light, motion, nodes, shapes
out = {}
f = shapes.fillet([(0, 0), (10, 0, 2), (10, 10, 2), (0, 10)], True)
out['fillet'] = [min(math.dist(p, (10, 0)) for p in f), max(p[0] for p in f), len(f)]
r = np.array(shapes.rrect(40, 20, 5)); out['rrect'] = [float(np.ptp(r[:, 0])), float(np.ptp(r[:, 1]))]
out['spline'] = [min(math.dist(p, q) for p in shapes.spline([(0, 0), (5, 8), (9, 1)])) for q in ((0, 0), (5, 8), (9, 1))]
out['ease'] = {k: [e(0), e(1), max(e(i / 200) for i in range(201))] for k, e in motion.EASE.items()}
out['drop'] = [motion.EASE['drop'](x) for x in (.46, .62)]
sq = [((0, 0), (4, 0)), ((4, 0), (4, 4)), ((4, 4), (0, 4)), ((0, 4), (0, 0))]
hole = [((1, 1), (3, 1)), ((3, 1), (3, 3)), ((3, 3), (1, 3)), ((1, 3), (1, 1))]
out['inside'] = lettering.inside([(.5, .5), (2, 2), (5, 5)], sq + hole).tolist()
out['white'] = nodes.lin('#FFFFFF'); out['grey'] = nodes.lin('#808080')
import svgfile
import xml.etree.ElementTree as ET
root = ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg"><style>.a,.b{fill:#0B7A75;stroke : none} rect{fill:red}</style><linearGradient id="g"><stop stop-color="#FF0000"/><stop style="stop-color:#0000FF"/></linearGradient><rect class="a"/></svg>')
rules = svgfile._css(root); box = root[-1]
out['css'] = {k: v for s, d in rules if svgfile._fits(s, box) for k, v in d.items()}
out['colours'] = [svgfile._colour(c, root, '#123456') for c in ('#abc', 'rgb(10%, 20, 30)', 'none', 'url(#g)', 'currentColor')]
sys.modules['bpy'].types.Object = object
import output
ramp = np.linspace(0, 1, 40, dtype='f').reshape(1, 40, 1) * np.ones((20, 1, 3), 'f')
big = output.enlarge(ramp, 80, 40)
out['enlarge'] = [list(big.shape), float(np.abs(np.diff(big[20, 8:-8, 0]) - 1 / 78).max()), float(big.mean())]
out['front'] = light.direction(0, 0); out['right'] = light.direction(90, 0)
out['dxf'] = files.dxf(sys.argv[2])
class Cut(motion.Motion):      # a thing that jumps on a cut: still old in the last picture before it, new in the first after it, also when the cut lies between two pictures
    fps = 24
    def turn(self, ob, time, deg=None, frm=None, ease='glide'): self.g = self._ramp(time, ease)
def cut(t): m = Cut(); m.jump(None, t, deg=1); f = math.ceil(t * 24 - 1e-4); return [m.g((f - 1) / 24), m.g(f / 24)]
out['jump'] = [cut(t) for t in (2.4, 3.0, 4.37, 5.98)]
print(json.dumps(out))
"""

DXF = """0
SECTION
2
BLOCKS
0
BLOCK
2
문
10
0
20
0
0
LINE
8
door
10
0
20
0
11
900
21
0
0
ENDBLK
0
ENDSEC
0
SECTION
2
ENTITIES
0
LWPOLYLINE
8
벽
70
1
10
0
20
0
10
4000
20
0
42
1
10
4000
20
2000
10
0
20
2000
0
INSERT
2
문
10
100
20
50
50
90
0
ENDSEC
0
EOF
"""


class Render3dSkillTests(unittest.TestCase):
    """Fast and offline; nothing here starts Blender."""

    def test_description_is_short_english_and_matches_the_metadata(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        description = re.search(r'^description: "(.*)"$', text, re.M).group(1)
        self.assertTrue(description.startswith("Use when"))
        self.assertLessEqual(len(description), 240)
        self.assertEqual(description, json.loads((SKILL / "capability.json").read_text(encoding="utf-8"))["description"])

    def test_pages_name_files_that_exist_and_every_sample(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for link in re.findall(r"\]\(([^)#:]+)\)", doc.read_text(encoding="utf-8")):
                self.assertTrue((doc.parent / link).exists(), f"{doc.name}: {link}")
        for sample in SAMPLES:
            self.assertTrue(f"`{sample.stem}`" in text, f"{sample.stem} is not in the table of SKILL.md")
            preview = SKILL / "references" / "previews" / f"{sample.stem}.jpg"
            self.assertTrue(preview.is_file(), sample.stem)
            self.assertLess(preview.stat().st_size, 320_000, sample.stem)

    def test_scripts_compile_and_samples_find_the_kit(self) -> None:
        self.assertGreaterEqual(len(SAMPLES), 10)
        for path in [*KIT.glob("*.py"), *SAMPLES, *(SKILL / "scripts").glob("*.py")]:
            tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
            if path in SAMPLES:
                self.assertTrue(ast.get_docstring(tree), path.name)
                self.assertIn("'..', 'kit'", path.read_text(encoding="utf-8"), path.name)

    def test_calls_in_the_guides_exist(self) -> None:
        methods = {n.name for p in KIT.glob("*.py") for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef)}
        for doc in [SKILL / "SKILL.md", SKILL / "references" / "kit.md", SKILL / "references" / "products.md", SKILL / "references" / "titles.md"]:
            for name in re.findall(r"\b(?:s|pk|fd|bc)\.([a-z_0-9]+)\(", doc.read_text(encoding="utf-8")):
                self.assertIn(name, methods, f"{doc.name}: {name}")

    def live(self, *names: str) -> dict:
        """Single functions of live.py, which cannot be imported without Blender."""
        source = (KIT / "live.py").read_text(encoding="utf-8")
        space: dict = {"ast": ast, "re": re}
        for node in ast.parse(source).body:
            if (isinstance(node, ast.FunctionDef) and node.name in names) or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("SHOWS", "DEEDS")):
                exec(ast.get_source_segment(source, node), space)
        return space

    def test_live_steps_keep_only_what_builds(self) -> None:
        lasting = self.live("lasting")["lasting"]
        kept = lasting("a = s.box('x', 1, 1, 1)\nlook()\nfacts(); s.look(a)\ns.put(a, turn=4)\nfinal('b.py')")
        self.assertEqual(kept, "a = s.box('x', 1, 1, 1)\ns.put(a, turn=4)")
        # What stands on the same line as a call that only shows something stays.
        self.assertEqual(lasting("s.put(a, at=(0, 0, 4)); look(); s.stage('soft')\nfacts(); b = s.ball('공', 3); s.look(\n  b)"),
                         "s.put(a, at=(0, 0, 4)); s.stage('soft')\nb = s.ball('공', 3)")
        self.assertEqual(lasting("for i in range(2): look()"), "for i in range(2): look()")
        # Saving and exporting is done once, not again whenever the scene is rebuilt.
        self.assertEqual(lasting("b = 1\ns.save(); s.export(b, 'model.glb')"), "b = 1")

    def test_steps_in_any_encoding(self) -> None:
        decoded = self.live("decoded")["decoded"]
        text = "b = s.box('한글 상자', 10, 10, 10)\n"
        for raw in (text.encode("utf-8"), text.encode("utf-8-sig"), text.encode("utf-16"), text.encode("utf-16-le"), text.encode("cp949")):
            self.assertEqual(decoded(raw), text)
        for short in ("x=1\n", "이름 = '한글'\n"):                          # UTF-16 without its mark
            self.assertEqual((decoded(short.encode("utf-16-le")), decoded(short.encode("utf-16-be"))), (short, short))
        self.assertIsInstance(decoded(bytes(range(256))), str)

    def test_shapes_and_units_are_understood_or_explained(self) -> None:
        source = (KIT / "render3d.py").read_text(encoding="utf-8")
        space: dict = {"re": re}
        exec(source[source.index("UNITS ="):source.index("\n\n\nclass Studio(")], space)
        shape, unit = space["shape"], space["unit_size"]
        self.assertEqual([shape(x) for x in ("16:9", "4:5", "32:9", "16x9", "1920x600", (1000, 500))],
                         [(1920, 1080), (1080, 1350), (3840, 1080), (1920, 1080), (1920, 600), (1000, 500)])
        self.assertEqual((unit("MM"), unit("m"), unit(.01)), (.001, 1., .01))
        for call, value in ((shape, "wide"), (unit, "ratio"), (unit, 0)):
            with self.assertRaises(ValueError):
                call(value)

    def test_only_the_kits_own_files_are_ever_removed(self) -> None:
        sys.path.insert(0, str(KIT))
        try:
            import own
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as said:
            base = Path(folder)
            (base / "out").mkdir()
            users = [base / "out" / "컵.mp4", base / "3d-kit" / "work" / "cache" / "mine.txt", base / "3d-kit" / "work" / "frames" / "컵_final" / "0001.png", base / "3d-kit" / "notes.md"]
            kit = own.Own(base)
            kit.wrote(self.write(base / "3d-kit" / "fonts" / "a.otf"))
            for path in users:
                self.write(path)
            film = Path(kit.free(str(users[0])))
            self.assertEqual(film.name, "컵 2.mp4")
            kit.wrote(self.write(film))
            frames = Path(kit.work("frames", "컵_final"))
            self.assertEqual(frames.name, "컵_final 2")
            for name in ("0001.jpg", "part.png", "tag", "photo of the user.jpg"):
                self.write(frames / name)
            touched = Path(kit.work("sheet.jpg"))
            self.write(touched)
            changed = base / "out" / "scene.png"
            kit.wrote(self.write(changed))
            self.write(changed, "edited by the user")
            self.assertFalse(kit.mine(str(changed)))
            self.assertTrue(kit.clean())
            left = {p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()}
        self.assertEqual(left, {"out/컵.mp4", "3d-kit/work/cache/mine.txt", "3d-kit/work/frames/컵_final/0001.png", "3d-kit/notes.md",
                                "out/컵 2.mp4", "3d-kit/work/frames/컵_final 2/photo of the user.jpg", "out/scene.png"})
        self.assertIn("notes.md", said.getvalue())
        with tempfile.TemporaryDirectory() as folder:                    # a damaged list names nothing as the kit's and stops nothing
            kit = own.Own(folder)
            mine, his = kit.wrote(self.write(Path(folder) / "out" / "a.png")), self.write(Path(folder) / "out" / "b.png")
            with open(Path(kit.home) / own.NOTE, "ab") as f:
                f.write(b"out/b.png\nout/b.png\tNaN\t3\n\xff\xfe\t\t\nout/b.p")
            self.assertEqual((kit.mine(mine), kit.mine(his)), (True, False))
            self.assertTrue(kit.mine(kit.wrote(self.write(Path(folder) / "out" / "c.png"))))
            self.assertTrue(kit.free(his).endswith("b 2.png"))
            self.assertTrue(own.alive(os.getpid()))
            ended = subprocess.Popen([sys.executable, "-c", ""])
            ended.wait()
            self.assertFalse(own.alive(ended.pid))
        with tempfile.TemporaryDirectory() as folder:                    # a folder of the user's with this name is left alone
            self.write(Path(folder) / "3d-kit" / "drawing.txt")
            self.assertTrue(own.Own(folder).home.endswith("3d-kit-2"))

    @staticmethod
    def write(path: Path, text: str = "x") -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_the_list_of_shipped_files_is_complete(self) -> None:
        real = {p.relative_to(SKILL).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:16] for d in ("kit", "samples") for p in (SKILL / d).rglob("*")
                if p.is_file() and p.suffix != ".pyc"}
        real["kit/files.txt"] = "-"
        listed = dict(line.split("\t") for line in (KIT / "files.txt").read_text(encoding="utf-8").splitlines())
        self.assertEqual({k for k in real if real[k] != listed.get(k)} | set(listed) - set(real), set(), "kit/files.txt needs a new line for these: path, tab, sha256[:16]")

    def test_step_script(self) -> None:
        if not shutil.which("sh"):
            self.skipTest("no sh")
        subprocess.run(["sh", "-n", str(KIT / "step.sh")], check=True)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "kit").mkdir()
            shutil.copy(KIT / "step.sh", Path(folder) / "kit")
            run = subprocess.run(["sh", str(Path(folder) / "kit" / "step.sh"), "a"], input="x = 1\n", capture_output=True, text=True, timeout=20, check=False)
            self.assertEqual(run.returncode, 1)
            self.assertIn("no live session", run.stdout)

    def test_geometry_easing_and_drawings(self) -> None:
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy comes with Blender; not needed here")
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / "plan.dxf"
            plan.write_bytes(DXF.encode("cp949"))
            run = subprocess.run([sys.executable, "-B", "-c", PROBE, str(KIT), str(plan)], capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        got = json.loads(run.stdout)
        self.assertAlmostEqual(got["fillet"][0], 2 * (math.sqrt(2) - 1), delta=.02)
        self.assertAlmostEqual(got["fillet"][1], 10, places=6)
        self.assertEqual([round(v, 6) for v in got["rrect"]], [40, 20])
        self.assertLess(max(got["spline"]), 1e-9)
        for name, (first, last, _) in got["ease"].items():
            self.assertEqual((round(first, 6), round(last, 6)), (0, 1), name)
        self.assertGreater(got["ease"]["settle"][2], 1.05)
        self.assertLess(got["ease"]["glide"][2], 1.001)
        self.assertGreater(got["drop"][0], .99)
        self.assertLess(got["drop"][1], .95)
        self.assertEqual(got["inside"], [True, False, False])
        self.assertEqual([round(v, 3) for v in got["white"]], [1, 1, 1, 1])
        self.assertAlmostEqual(got["grey"][0], .2159, places=3)
        self.assertAlmostEqual(got["front"][1], -1)
        self.assertEqual(got["jump"], [[0.0, 1.0]] * 4)
        self.assertAlmostEqual(got["right"][0], 1)
        self.assertEqual(got["css"], {"fill": "#0B7A75", "stroke": "none"})
        self.assertEqual(got["colours"], ["#AABBCC", "#1A141E", None, "#800080", "#123456"])
        self.assertEqual(got["enlarge"][0], [40, 80, 3])
        self.assertLess(got["enlarge"][1], 1e-3)
        self.assertAlmostEqual(got["enlarge"][2], .5, places=3)
        wall, door = got["dxf"]
        self.assertEqual((wall[0], wall[2]), ("벽", True))
        self.assertAlmostEqual(max(p[0] for p in wall[1]), 5000, delta=5)
        self.assertEqual(door[0], "door")
        self.assertEqual([[round(v) for v in p] for p in door[1]], [[100, 50], [100, 950]])


def _pure(path: Path, *names: str) -> dict:
    """Functions of the kit that are only maths, taken out of their file (no Blender, no numpy)."""
    from types import SimpleNamespace

    source = path.read_text(encoding="utf-8")
    np = SimpleNamespace(linspace=lambda a, b, n: [a + (b - a) * i / (n - 1) for i in range(n)])
    space: dict = {"math": math, "np": np, "Vector": lambda v: SimpleNamespace(**dict(zip("xyz", v)))}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(textwrap.dedent(ast.get_source_segment(source, node, padded=True)), space)
    return space


class MachineMathsTests(unittest.TestCase):
    def test_moves_and_runs_fit_together(self) -> None:
        """Every run asks for moves that exist, Korean names lead somewhere, and a move changes the picture."""
        code = PROBE[:PROBE.index("import files")] + """
import moves as m
assert set(m.KOREAN.values()) <= set(m.MOVES) and set(m.NAMES.values()) == set(m.RUNS)
for name in list(m.RUNS) + list(m.NAMES):
    for move, sec, kw in m.runs(name):
        assert move in m.MOVES and 1 < sec < 6 and set(kw) <= {'d', 'turn', 'up', 'lens', 'fill', 'much', 'way', 'place', 'fstop'}, (name, move)
for k, f in m.MOVES.items():
    a, b, curve = f(None, 1)
    assert k == 'static' or a != b, k
for g in m.CURVES.values():
    v = [g(i / 100) for i in range(101)]
    assert abs(v[0]) < 1e-9 and abs(v[-1] - 1) < 1e-9 and all(y >= x - 1e-9 for x, y in zip(v, v[1:]))
class Film(m.Moves):
    seconds, shots, name = 10., [], 'x'
    def points(self, t): return np.array([(0, 0, 0), (1, 1, t)], float)
    def _own(self): return 2.
    def shot(self, move, thing, detail=None, time=None, **k): self.shots.append((move, time)); return time
    def _no_shots(self): self.shots = []
f = Film(); f.run('drink', 2., [1.]); assert f.shots[0][1][0] == 0 and abs(f.shots[-1][1][1] - 10) < 1e-9 and all(abs(a[1][1] - b[1][0]) < 1e-9 for a, b in zip(f.shots, f.shots[1:]))
f.run('product', 2., [1.]); assert len(f.shots) == len(m.RUNS['product'])      # a run takes the place of the one before
g = Film(); g.seconds, g.shots = 0, []; g.run('drink', 2.); assert len(g.shots) == 1
try: m.runs('no such run'); raise SystemExit(1)
except ValueError: print('ok')
"""
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy comes with Blender; not needed here")
        run = subprocess.run([sys.executable, "-c", code, str(KIT)], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(run.stdout.strip().splitlines()[-1:], ["ok"], run.stderr[-600:])

    def test_planetary_teeth_never_cut_into_each_other(self) -> None:
        kit = _pure(KIT / "technical.py", "teeth", "phase")

        def at(points, deg, cx=0.0, cy=0.0):
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            return [(x * c - y * s + cx, x * s + y * c + cy) for x, y in points]

        def cross(a, b):
            side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            for p, q in zip(a, a[1:] + a[:1]):
                for r, s in zip(b, b[1:] + b[:1]):
                    if abs(p[0] - r[0]) < 4 and abs(p[1] - r[1]) < 4 and side(p, q, r) * side(p, q, s) < 0 and side(r, s, p) * side(r, s, q) < 0:
                        return True
            return False

        zs, zp, zr, m = 18, 27, 72, 1.5
        sun, planet, ring = kit["teeth"](zs, m), kit["teeth"](zp, m), kit["teeth"](zr, m, 1.25, 1.0, 1.03)
        for turns in (0, 0.21, 1.7):
            carrier = turns / (1 + zr / zs)
            for start in (0, 120):
                a = math.radians(start + carrier * 360)
                spin = -(turns - carrier) * zs / zp * 360 + carrier * 360
                p = at(planet, kit["phase"](zs, 0, zp, start) + spin, m * (zs + zp) / 2 * math.cos(a), m * (zs + zp) / 2 * math.sin(a))
                self.assertFalse(cross(p, at(sun, turns * 360)), (turns, start, "sun"))
                self.assertFalse(cross(p, ring), (turns, start, "ring"))

    def test_robot_reaches_the_point_it_is_told(self) -> None:
        kit = _pure(KIT / "industry.py", "solve")
        from types import SimpleNamespace

        class V(SimpleNamespace):
            def __sub__(self, o): return V(x=self.x - o.x, y=self.y - o.y, z=self.z - o.z)
            def __truediv__(self, k): return V(x=self.x / k, y=self.y / k, z=self.z / k)

        kit["Vector"] = lambda v: V(**dict(zip("xyz", v)))
        r = SimpleNamespace(A=1.05, B=1.18, SX=.34, SZ=.82, base_turn=30, at=V(x=.5, y=.2, z=0), size=1.0, foot=.3, tool_len=.3)
        for goal in ((-1.2, -.6, 1.0), (1.9, -.4, .4), (.6, 1.8, 1.5)):
            q1, t2, t3, t5, _ = kit["solve"](r, goal)
            pitch = t2 + t3
            reach = r.SX + r.A * math.sin(t2) + r.B * math.cos(pitch)
            z = r.foot + r.SZ + r.A * math.cos(t2) - r.B * math.sin(pitch) - r.tool_len
            a = q1 + math.radians(r.base_turn)
            got = (r.at.x + reach * math.cos(a), r.at.y + reach * math.sin(a), z)
            for g, w in zip(got, goal):
                self.assertAlmostEqual(g, w, places=6)
            self.assertAlmostEqual(pitch + t5, math.pi / 2)              # the tool looks straight down


if __name__ == "__main__":
    unittest.main()
