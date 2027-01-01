"""The Unreal skill without Unreal: its files hang together, the launcher makes and mends projects, the maths of paths, land and sound is right."""
from __future__ import annotations

import ast
import contextlib
import importlib
import importlib.util
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import tokenize
import types
import unittest
from unittest import mock
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "unreal"
FILES = [*sorted((SKILL / "kit").glob("*.py")), *sorted((SKILL / "samples").glob("*.py")), *sorted((SKILL / "scripts").glob("*.py"))]
PAGES = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]


def names(path: Path) -> set[str]:
    out = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.add(n.name)
    return out


class Files(unittest.TestCase):
    def test_everything_parses(self):
        for p in FILES:
            ast.parse(p.read_text(encoding="utf-8"), str(p))

    def test_links_and_samples_exist(self):
        for page in PAGES:
            text = page.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)#:]+)\)", text):
                self.assertTrue((page.parent / link).exists(), f"{page.name} -> {link}")
            for f in re.findall(r"`((?:samples|scripts|kit)/[\w.]+\.py)`", text):
                self.assertTrue((SKILL / f).exists(), f"{page.name} names {f}")

    def test_pages_call_what_the_kit_has(self):
        kit = {p.stem: names(p) for p in (SKILL / "kit").glob("*.py")}
        for page in PAGES:
            for code in re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S):
                for mod, call in re.findall(r"\b(fab|library|shapes)\.(\w+)", code):
                    self.assertTrue(call in kit[mod] or call.isupper(), f"{page.name}: {mod}.{call}")
                for call in re.findall(r"\bw\.(\w+)\(", code):
                    self.assertIn(call, kit["world"], f"{page.name}: w.{call}")

    def test_no_comment_swallows_code(self):
        """The kit writes several statements on a line; a comment put into the middle would silence the rest."""
        for p in FILES:
            for tok in tokenize.generate_tokens(io.StringIO(p.read_text(encoding="utf-8")).readline):
                if tok.type == tokenize.COMMENT:
                    self.assertNotRegex(tok.string, r"; ?[\w.]+(\[[^\]]+\])?(, \w+)* = |; [\w.]+\(", f"{p.name}:{tok.start[0]}")

    def test_no_tests_folder_paths_of_the_makers_left(self):
        for p in [*FILES, *PAGES]:
            self.assertNotRegex(p.read_text(encoding="utf-8"), r"/Users/(?!Shared)|/home/|192\.168", p.name)


class Launcher(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        root = Path(self.t.name) / "UE_5.9"
        (root / "Engine/Build").mkdir(parents=True)
        (root / "Engine/Build/Build.version").write_text(json.dumps({"MajorVersion": 5, "MinorVersion": 9, "PatchVersion": 0}))
        os.environ["UE_ROOT"] = str(root)
        self.addCleanup(os.environ.pop, "UE_ROOT", None)
        spec = importlib.util.spec_from_file_location("ue_tool", SKILL / "kit" / "ue.py")
        self.ue = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.ue)

    def new(self, folder):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            self.assertEqual(self.ue.new(str(folder)), 0)
        return o.getvalue()

    def test_new_project(self):
        f = Path(self.t.name) / "Film"
        self.new(f)
        d = json.loads((f / "Film.uproject").read_text())
        self.assertEqual(d["EngineAssociation"], "5.9")
        self.assertIn("ProceduralVegetationEditor", {p["Name"] for p in d["Plugins"]})
        self.assertIn("r.Nanite.Foliage=True", (f / "Config/DefaultEngine.ini").read_text())

    def test_existing_project_keeps_its_own_choices(self):
        f = Path(self.t.name) / "Old"
        (f / "Config").mkdir(parents=True)
        (f / "Old.uproject").write_text(json.dumps({"EngineAssociation": "5.8", "Plugins": [{"Name": "PCG", "Enabled": False}]}))
        (f / "Config/DefaultEngine.ini").write_text("[/Script/Engine.RendererSettings]\nr.RayTracing=False\n")
        out = self.new(f)
        d = json.loads((f / "Old.uproject").read_text())
        ini = (f / "Config/DefaultEngine.ini").read_text()
        self.assertEqual([p for p in d["Plugins"] if p["Name"] == "PCG"], [{"Name": "PCG", "Enabled": False}])
        self.assertIn("Fab", {p["Name"] for p in d["Plugins"]})
        self.assertIn("r.RayTracing=False", ini)
        self.assertNotIn("r.RayTracing=True", ini)
        self.assertEqual(ini.count("[/Script/Engine.RendererSettings]"), 1)
        self.assertIn("switched on", out)
        self.assertNotIn("switched on", self.new(f))


    def test_similar_setting_does_not_count_as_the_setting(self):
        f = Path(self.t.name) / "Near"
        (f / "Config").mkdir(parents=True)
        (f / "Near.uproject").write_text(json.dumps({"EngineAssociation": "5.9"}))
        (f / "Config/DefaultEngine.ini").write_text("[/Script/Engine.RendererSettings]\n;r.PathTracing=True\nr.Lumen.HardwareRayTracing.LightingMode=2\n")
        self.new(f)
        lines = (f / "Config/DefaultEngine.ini").read_text().splitlines()
        self.assertIn("r.PathTracing=True", lines)
        self.assertIn("r.Lumen.HardwareRayTracing=True", lines)

    def test_stop_without_an_inbox(self):
        f = Path(self.t.name) / "Gone"
        self.new(f)
        kit = f / "Saved" / "unreal-kit"
        kit.mkdir(parents=True)
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(p.wait); self.addCleanup(p.kill)
        (kit / "pid").write_text(str(p.pid))
        self.ue.time = types.SimpleNamespace(sleep=lambda s: None, time=lambda: 0)
        with contextlib.redirect_stdout(io.StringIO()) as o:
            self.assertEqual(self.ue.stop(str(f)), 0)
        self.assertIn("closed by force", o.getvalue())


class Maths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """The kit with a stand-in for Unreal: any name exists, only plain numbers are used here."""
        class Any(types.ModuleType):
            def __getattr__(self, n):
                if n.startswith("__"): raise AttributeError(n)
                return Stand
        class Stand:
            def __init__(self, *a, **k): self.a = a
            def __getattr__(self, n): return Stand()
            def __call__(self, *a, **k): return Stand()
            def __class_getitem__(cls, k): return cls
        class Meta(type):
            def __getattr__(cls, n): return Stand()
        Stand = Meta("Stand", (Stand,), {})
        cls.tmp = tempfile.TemporaryDirectory()
        u = Any("unreal")
        u.Paths = types.SimpleNamespace(convert_relative_path_to_full=lambda p: p, project_saved_dir=lambda: cls.tmp.name)
        cls.old = {k: sys.modules.get(k) for k in ("unreal",)}
        sys.modules["unreal"] = u
        sys.path.insert(0, str(SKILL))
        cls.drive, cls.land = importlib.import_module("kit.drive"), importlib.import_module("kit.land")

    @classmethod
    def tearDownClass(cls):
        sys.path.remove(str(SKILL))
        for k in [k for k in sys.modules if k == "kit" or k.startswith("kit.")]: del sys.modules[k]
        sys.modules.pop("unreal", None)
        cls.tmp.cleanup()

    def test_path_keeps_its_length_and_heading(self):
        p = self.drive.Path([(0, 0, 0), (1000, 0, 0), (2000, 0, 0)])
        self.assertAlmostEqual(p.length, 2000, delta=5)
        q, heading, pitch, _ = p.at(700)
        self.assertAlmostEqual(q[0], 700, delta=5)
        self.assertAlmostEqual(heading, 0, delta=.5)
        self.assertAlmostEqual(self.drive.Path([(0, 0, 0), (0, 500, 0), (0, 1000, 0)]).at(500)[1], 90, delta=.5)

    def test_land_is_calm_on_the_path(self):
        world = types.SimpleNamespace(things={"땅": None})
        L = self.land.Land(world, hills=((3000, 400), (60, 4)), path=[(-3000, 0), (3000, 0)], wide=240, build=False)
        on = [L.h(x, 0) for x in range(-2000, 2000, 50)]
        off = [L.h(x, 2500) for x in range(-2000, 2000, 50)]
        self.assertLess(max(on) - min(on), 10)
        self.assertGreater(max(off) - min(off), 60)
        self.assertEqual(L.h(12.5, 800), L.h(12.5, 800))

    def test_lights(self):
        L = importlib.import_module("kit.lights")
        for n, (_, f) in L.PATTERNS.items():
            v = [f((i + .5) / 40, (j + .5) / 40) for i in range(40) for j in range(40)]
            self.assertTrue(-1e-6 <= min(v) < .3 and .7 < max(v) <= 1.001, f"{n}: {min(v)} {max(v)}")
        for n, f in L.LAMPS.items():
            self.assertGreater(max(f(a) for a in range(0, 91, 2)), .5, n)
        page = (SKILL / "references" / "lighting.md").read_text(encoding="utf-8")
        for kind in re.findall(r'(?:pattern|lamp)\([^)"]*"(\w+)"', page):
            self.assertIn(kind, {**L.PATTERNS, **L.LAMPS})
        ways = importlib.import_module("kit.film").HOW
        for how in re.findall(r'how="(\w+)"', "".join(p.read_text(encoding="utf-8") for p in PAGES)):
            self.assertIn(how, ways)

    def test_layers_and_workflow_pages_name_the_same_order(self):
        ue = (SKILL / "references" / "workflow.md").read_text(encoding="utf-8"); bl = (SKILL.parent / "3d-render" / "references" / "workflow.md").read_text(encoding="utf-8")
        rows = lambda t: re.findall(r"^\| (\d) \| \*\*", t, re.M); self.assertEqual(rows(ue), rows(bl)); self.assertEqual(rows(ue), [str(i) for i in range(10)])      # one order in both skills
        kit = names(SKILL / "kit" / "bridge.py"); self.assertLessEqual({"Layer", "model_file", "sky_picture", "camera_out", "camera_in"}, kit)

    def test_speed_ramps_and_followers(self):
        m = importlib.import_module("kit.moves")
        r = m.Ramp([(0, 1), (1, 1), (1.2, .1), (2.2, .1), (2.4, 1)])
        self.assertAlmostEqual(r(1), 1, places=3)
        self.assertAlmostEqual(r(2.2) - r(1.2), .1, places=3)
        self.assertTrue(all(r(t / 50) < r((t + 1) / 50) for t in range(200)))
        go = m.lag(lambda t: (1000 * t, 0, 50), 3, stiff=4)
        self.assertAlmostEqual(go(2)[0], 2000, delta=5)      # it keeps up with even speed
        stop = m.lag(lambda t: (1000 * min(t, 1), 0, 0), 4, stiff=4)
        self.assertGreater(max(stop(1 + i / 50)[0] for i in range(50)), 1005)      # and swings past when the thing stops
        self.assertAlmostEqual(stop(3.9)[0], 1000, delta=5)

    def test_flight_leans_and_whip_meets_the_cut(self):
        m = importlib.import_module("kit.moves")
        at, to, roll = m.fly([(0, 0, 100), (2000, 0, 100), (2000, 2000, 100)], 3)
        self.assertGreater(max(abs(roll(t / 20)) for t in range(60)), 10)
        self.assertLess(abs(roll(.3)), 3)
        self.assertGreater(math.dist(at(1), to(1)), 200)
        aim = m.whip((0, 0, 0), (100, 0, 0), 2, into=80, out=80)
        self.assertEqual(list(aim(1)), [100, 0, 0])
        turn = lambda p: math.degrees(math.atan2(p[1], p[0]))
        self.assertAlmostEqual(turn(aim(0)), -80, delta=.1)
        self.assertAlmostEqual(turn(aim(2)), 80, delta=.1)

    def test_an_actor_halts_where_the_shot_says(self):
        """A stop is a stop, also after the run was kept as JSON between choosing and filming; and the run of every genre can be acted."""
        a = importlib.import_module("kit.acting"); g = importlib.import_module("kit.genres");
        steps = {"loop": [i * 2.0 for i in range(241)], "halt": [min(18.0, i * 2.0) for i in range(91)], "first": [i * 2.0 for i in range(193)]}
        A = a.Act.__new__(a.Act); A.rate, A.run, A.room, A.idle, A.h = .72, False, 2500, "idle", types.SimpleNamespace(moves=lambda n: n, name="x"); A.gaits = {k: ("loop", "halt", "first") for k in ("Walk", "Run")}
        with mock.patch.object(a, "travel", lambda m: steps[m]), mock.patch.object(a, "meets", lambda *x: 0.0), mock.patch.object(a, "turned", lambda m, *x: m), mock.patch.object(a.unreal, "load_asset", lambda m: types.SimpleNamespace(get_play_length=lambda: (len(steps.get(m, [0] * 601)) - 1) / 60), create=True):
            for name in g.GENRES:
                for i, (m, size, sec, k) in enumerate(g.shots(name)):
                    for q in (k, json.loads(json.dumps(k))):
                        parts, way = A.piece(q, sec, i); act = q.get("act", "walk"); self.assertAlmostEqual(parts[0][1], 0); self.assertAlmostEqual(parts[-1][2], sec); self.assertGreaterEqual(way(sec), way(0))
                        if act != "walk" and act[0] == "stop": self.assertAlmostEqual(way(sec), way(sec * .97), delta=1.5, msg=f"{name} {i}")
                        if act == "stand": self.assertEqual(way(sec), 0)

    def test_camera_words(self):
        """A shot asked for by its name frames the figure as asked, and stays with it."""
        c = importlib.import_module("kit.cine"); g = importlib.import_module("kit.genres"); H = 178
        def height(p, t, tall=H):      # share of the picture the figure would fill
            d = math.dist(p["at"](t), p["to"](t)); mm = p["mm"](t) if p["mm"] else p["lens"]; return tall / (d * 20.25 / mm)
        walk = c.Who(lambda t: (110 * t, 0, 0), 0, H); still = c.Who((0, 0, 0), 30, H)
        for size, share in (("close", .27), ("medium", .56), ("full", 1.22)):
            for mm in (24, 50, 100): self.assertAlmostEqual(height(c.plan("static", still, 2, size, mm, lead=0), 1), 1 / share, delta=.12 / share)
        p = c.plan("dolly in", still, 3); self.assertLess(math.dist(p["at"](3), p["to"](3)), math.dist(p["at"](0), p["to"](0)))
        p = c.plan("달리 줌", still, 3, "medium", 35, lead=0); a = [height(p, t) for t in (0, 1, 2, 3)]; self.assertLess(max(a) - min(a), .03); self.assertGreater(p["mm"](3), 1.8 * p["mm"](0))
        p = c.plan("follow", walk, 3, "full"); self.assertLess(p["at"](2)[0], walk.at(2)[0]); p = c.plan("lead", walk, 3, "full"); self.assertGreater(p["at"](2)[0], walk.at(2)[0])
        p = c.plan("static", walk, 3, "wide"); self.assertEqual(p["at"](0), p["at"](3))
        n, p = c.oner((2, c.plan("follow", walk, 2)), (2, c.plan("arc", g.at_second(walk, 2), 2, side=100)), (2, c.plan("dolly in", g.at_second(walk, 4), 2, "close"))); step = [math.dist(p["at"](i / 48), p["at"]((i + 1) / 48)) for i in range(int(n * 48) - 1)]; self.assertEqual(n, 6); self.assertLess(max(abs(a - b) for a, b in zip(step, step[1:])), 1.5)
        bob = c.Who(lambda t: (110 * t, 0, 0), 0, H, eyes=lambda t: [110 * t, 0, .93 * H + 5 * math.sin(t * 7.8)])      # the camera goes with the step of a close figure, not against it
        for size, left in (("extreme close", .6), ("close", 1.6), ("medium close", 2.4)):
            p = c.plan("lead", bob, 3, size, 65, lead=0, much=1); d = [bob.eyes(t)[2] - p["to"](t)[2] for t in [.8 + i / 24 for i in range(36)]]; self.assertLess((max(d) - min(d)) / 2, left, size)
        run = c.Who(lambda t: (110 * (t % 2), 0, 0), 0, H); q = g.at_second(run, 2, 2); self.assertAlmostEqual(q.at(2.4)[0], 264, delta=1)      # looking ahead past the end of a take does not jump into the next one
        d, T = g.march(g.shots("공포"), 120, 900); self.assertEqual(len(T), len(g.shots("horror"))); self.assertLessEqual(max(q[2] + 120 * (q[1] - q[0]) for q in T), 900); self.assertAlmostEqual(d(T[1][0] + .5) - d(T[1][0]), 60); self.assertAlmostEqual(T[-1][1], sum(g.seconds(g.shots("horror"))), delta=.1)
        self.assertLess(math.dist(p["to"](3.5), walk.spot(3.5, 0, 0, 120)), 80)
        for m in ("pan", "tilt", "rack focus", "point of view", "over the shoulder"): self.assertTrue(all(math.isfinite(v) for v in c.plan(m, still, 2, to=c.Who((500, 0, 0), 180, H))["to"](1)))
        self.assertTrue(math.isfinite(c.plan("over the shoulder", still, 2, to=(0, 0, 0))["at"](1)[0])); self.assertTrue(math.isfinite(c.plan("dolly in", still, 2, much=0)["at"](0)[0]))
        self.assertNotIn("find", vars(c))      # the library's own find() must stay what it is
        page = (SKILL / "references" / "camera.md").read_text(encoding="utf-8"); table = page[page.index("## 장르"):]
        for name in g.GENRES: self.assertTrue(any(re.search(r"^\| [^|]*\b" + re.escape(k) + r"\b", table, re.M | re.I) for k, v in g.NAMES.items() if v == name), name)
        with self.assertRaises(ValueError): c.plan("no such move", still, 2)
        self.assertEqual(set(g.NAMES.values()) - set(g.GENRES), set()); self.assertEqual(set(g.GENRES) - set(g.LOOKS), set())
        foe = c.Who((600, 40, 0), 180, H)
        for name in g.GENRES:
            for move, size, sec, k in g.shots(name):
                k = {x: v for x, v in k.items() if x not in ("h", "at_", "level", "what", "onto", "into", "out", "both", *g.STAGED)}; to = foe if move == "over the shoulder" else foe.at(0); q = c.plan(move, walk, sec, size, k.pop("lens", 40), to=None if move in ("pan", "tilt") else to, **k)
                for t in (0, sec / 2, sec):
                    self.assertTrue(all(math.isfinite(v) for v in (*q["at"](t), *q["to"](t), *q["focus"](t))), (name, move)); self.assertGreater(math.dist(q["at"](t), q["to"](t)), 5, (name, move))

    def test_an_arm_reaches_and_a_hand_closes(self):
        m = importlib.import_module("kit.perform"); I = (0, 0, 0, 1)
        q = m.frame((1, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0))
        for got, want in zip(m.qr(q, (1, 0, 0)) + m.qr(q, (0, 0, 1)), (0, 1, 0, 1, 0, 0)): self.assertAlmostEqual(got, want, places=6)
        self.assertAlmostEqual(m.size(m.sub_(m.qr(m.slerp(I, m.about((0, 0, 1), 90), .5), (1, 0, 0)), (.5 ** .5, .5 ** .5, 0))), 0, places=6)
        B = m.Body.__new__(m.Body); B.bones = ["pelvis", "spine_05", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"]; B.up = {b: a for a, b in zip([None] + B.bones, B.bones)}
        B.bone_at = {"pelvis": (0, 0, 0), "spine_05": (0, 0, 40), "clavicle_r": (0, 0, 10), "upperarm_r": (-18, 0, 0), "lowerarm_r": (0, 0, -28), "hand_r": (0, 3, -25)}; B.chest = (0, 1, 0)
        A = m.Actor.__new__(m.Actor); A.body = B; turns = {b: I for b in B.bones}; w = B.world((0, 0, 95), turns); goal, hand = (-10, 35, 130), m.about((0, 0, 1), 30)
        A._arm(w, turns, "r", goal, hand, 1.0); after = B.world((0, 0, 95), turns)
        self.assertLess(math.dist(after["hand_r"][0], goal), .01)
        self.assertAlmostEqual(abs(sum(x * y for x, y in zip(after["hand_r"][1], hand))), 1, places=5)
        self.assertAlmostEqual(math.dist(after["upperarm_r"][0], after["lowerarm_r"][0]), 28, places=3)
        T = m.Thing.__new__(m.Thing); T.q, T.mid, T.hold, T.at, T.r, T.h, T.grip = I, (0, 0, 5), (0, 0, 0), (0, 0, 0), 4, 10, "side"
        self.assertAlmostEqual(A._touch(T, (7, 0, 5)), 3); self.assertLess(A._touch(T, (1, 0, 5)), 0)

    def test_every_pack_has_rigs_of_its_own(self):
        """Two packs with a body of the same name once shared one rig: the second overwrote it, and the feet of the first slid."""
        src = (SKILL / "kit" / "people.py").read_text(encoding="utf-8")
        self.assertIn("{s.get_name()}_{key(s.get_path_name())", src)
        import importlib as i; b = i.import_module("kit.base"); self.assertNotEqual(b.safe("걷기ㄱ"), b.safe("걷기ㄴ"))

    def test_spiral_goes_from_a_detail_to_the_place(self):
        c = importlib.import_module("kit.cine"); q = c.Who((0, 0, 40), 0, 30)
        p = c.plan("감아 빠지기", q, 6, (1.2, .5), 32, side=60, height=10, much=5, hand=0, lead=0, to=(-100, -300, 80))
        flat = lambda t: math.dist(p["at"](t)[:2], (0, 0)); turn = lambda t: math.degrees(math.atan2(p["at"](t)[1], p["at"](t)[0]))
        self.assertAlmostEqual(flat(6) / flat(0), 5, delta=.05)
        self.assertAlmostEqual(turn(6) - turn(0), 68, delta=1)
        self.assertGreater(p["at"](6)[2], p["at"](0)[2] + 20)
        self.assertAlmostEqual(p["to"](6)[1], -300, delta=1)

    def test_broken_pane_is_whole(self):
        m = importlib.import_module("kit.moves"); P = m.shatter((200, 100), 60, hit=(40, 10))
        area = lambda c: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))) / 2
        self.assertAlmostEqual(sum(area(c) for c, _ in P), 20000, delta=1)
        near = [area(c) for c, q in P if math.dist(q, (40, 10)) < 25]; far = [area(c) for c, q in P if math.dist(q, (40, 10)) > 70]
        self.assertLess(sum(near) / len(near), sum(far) / len(far) / 2)

    def test_ahead_follows_the_turn(self):
        people = importlib.import_module("kit.people")
        for turn, want in ((0, (10, 2, 5)), (90, (-2, 10, 5)), (180, (-10, -2, 5))):
            for a, b in zip(people.ahead((0, 0, 0), turn, (10, 2, 5)), want): self.assertAlmostEqual(a, b)


    def test_bones_are_paired_by_name(self):
        chains = importlib.import_module("kit.people").chains
        rigs = {
            "vroid": ("J_Bip_C_Hips J_Sec_L_SkirtSide0_01 J_Bip_C_Spine J_Bip_C_Chest J_Bip_C_UpperChest J_Bip_C_Neck J_Bip_C_Head J_Bip_L_UpperArm J_Bip_L_LowerArm J_Bip_L_Hand J_Bip_L_Index1 J_Bip_L_Index3 J_Bip_R_UpperArm J_Bip_R_Hand J_Bip_L_UpperLeg J_Bip_L_ToeBase J_Bip_R_UpperLeg J_Bip_R_ToeBase".split(), "J_Bip_C_Hips", ("J_Bip_L_UpperArm", "J_Bip_L_Hand"), ("J_Bip_R_UpperLeg", "J_Bip_R_ToeBase")),
            "mixamo": ("mixamorig:Hips mixamorig:Spine mixamorig:Spine1 mixamorig:Spine2 mixamorig:Neck mixamorig:Head mixamorig:LeftArm mixamorig:LeftForeArm mixamorig:LeftHand mixamorig:RightArm mixamorig:RightHand mixamorig:LeftUpLeg mixamorig:LeftLeg mixamorig:LeftToeBase mixamorig:RightUpLeg mixamorig:RightToeBase".split(), "mixamorig:Hips", ("mixamorig:LeftArm", "mixamorig:LeftHand"), ("mixamorig:RightUpLeg", "mixamorig:RightToeBase")),
            "unreal": ("root pelvis spine_01 spine_03 neck_01 head upperarm_l lowerarm_l lowerarm_twist_01_l hand_l upperarm_r hand_r thigh_l calf_l foot_l ball_l thigh_r ball_r ik_hand_l".split(), "pelvis", ("upperarm_l", "hand_l"), ("thigh_r", "ball_r")),
            "biped": ("Bip001 Pelvis|Bip001 Spine|Bip001 Spine2|Bip001 Neck|Bip001 Head|Bip001 L UpperArm|Bip001 L Forearm|Bip001 L Hand|Bip001 R UpperArm|Bip001 R Hand|Bip001 L Thigh|Bip001 L Foot|Bip001 R Thigh|Bip001 R Foot".split("|"), "Bip001 Pelvis", ("Bip001 L UpperArm", "Bip001 L Hand"), ("Bip001 R Thigh", "Bip001 R Foot"))}
        for name, (bones, hip, arm, leg) in rigs.items():
            with self.subTest(name):
                h, c = chains(bones)
                self.assertEqual((h, c["ArmL"], c["LegR"]), (hip, arm, leg))
                self.assertIn("Spine", c)

    def test_hollow_downloads_are_fetched_again(self):
        fab = importlib.import_module("kit.fab")
        how = {"a": ["Modular Wooden Door", {"assetFormat": "gltf"}], "b": ["Modular Wooden Door 2", {"assetFormat": "gltf"}], "c": ["Old Lantern", {"assetFormat": "fbx"}]}
        for path, d in ((fab._HOW, how), (fab._DONE, {k: v[0] for k, v in how.items()})):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            Path(path).write_text(json.dumps(d))
        asked, gone, old = [], [], (fab.hollow, fab.Get, fab.EAL)
        self.addCleanup(lambda: [setattr(fab, n, v) for n, v in zip(("hollow", "Get", "EAL"), old)])
        fab.hollow = lambda: ["/Game/Fab/Megascans/3D/Modular_Wooden_Door_2_ugywcjzdw", "/Game/Fab/Megascans/3D/Unknown_Thing_x"]
        fab.Get, fab.EAL = asked.extend, types.SimpleNamespace(delete_directory=gone.append)
        sys.modules["unreal"]._kit_get = None
        self.assertEqual(fab.mend(), {"hollow": 2, "fetched again": ["Modular Wooden Door 2"], "not known where from": ["/Game/Fab/Megascans/3D/Unknown_Thing_x"]})
        self.assertEqual([x[0] for x in asked], ["b"])
        self.assertEqual(len(gone), 1)
        self.assertEqual(set(fab.got()), {"a", "c"})

    def test_removed_cameras_are_forgotten(self):
        World = importlib.import_module("kit.world").World
        w = World.__new__(World); cams = {n: object() for n in ("컷1", "컷2", "전경")}
        w.things, w.cams, w.cam, w.eas = {**cams, "탁자": object()}, dict(cams), cams["컷2"], types.SimpleNamespace(destroy_actor=lambda a: None)
        w.remove("컷")
        self.assertEqual((set(w.things), set(w.cams)), ({"전경", "탁자"}, {"전경"}))
        self.assertIs(w.cam, cams["전경"])

    def test_ground_does_not_count_people(self):
        """A figure once walked in the air: the trace had met its own hat."""
        u, World = sys.modules["unreal"], importlib.import_module("kit.world").World
        Skel = type("Skel", (), {"get_attach_parent_actor": lambda self: None})
        Thing = type("Thing", (), {"__init__": lambda self, p=None: setattr(self, "p", p), "get_attach_parent_actor": lambda self: self.p})
        man = Skel(); hat, floor, seen = Thing(man), Thing(), []
        u.SkeletalMeshActor = Skel
        u.SystemLibrary = types.SimpleNamespace(is_valid=lambda a: a is not None, line_trace_single=lambda *a: seen.append(a[5]))
        self.addCleanup(lambda: [delattr(u, n) for n in ("SkeletalMeshActor", "SystemLibrary")])
        w = World.__new__(World); w.things = {"검객": man, "삿갓": hat, "바닥": floor, "지운 것": None}
        self.assertIsNone(w.ground(0, 0))
        self.assertEqual(seen, [[man, hat]])


class Models(unittest.TestCase):
    def test_only_free_models_best_first(self):
        spec = importlib.util.spec_from_file_location("free_model", SKILL / "scripts" / "free_model.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        one = lambda i, free, score: {"id": i, "name": i, "isFree": free, "score": score, "author": {}, "license": "cc_zero"}
        m.ask = lambda url: io.BytesIO(json.dumps({"results": [one("a" * 9, True, 3), one("b" * 9, False, 99), one("c" * 9, True, None), one("d" * 9, True, 50)]}).encode())
        self.assertEqual([x["id"][0] for x in m.find("car")], ["d", "a", "c"])
        self.assertIn("cc_zero", m.line(m.find("car")[0]))


class Finish(unittest.TestCase):
    def test_sound_hits_where_asked(self):
        try: import numpy as np; import PIL  # noqa: F401
        except ImportError: self.skipTest("numpy and Pillow are only needed where films are finished")
        spec = importlib.util.spec_from_file_location("finish_tool", SKILL / "scripts" / "finish.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        s = m.score(12, [3], [8], 0, "dark"); r = m.RATE
        loud = lambda t: float(np.sqrt((s[:, int(t * r):int((t + .4) * r)] ** 2).mean()))
        self.assertEqual(s.shape, (2, 12 * r))
        self.assertLessEqual(float(np.abs(s).max()), 1)
        self.assertGreater(loud(8), 1.5 * loud(5.5))


if __name__ == "__main__":
    unittest.main()
