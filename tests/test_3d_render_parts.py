from __future__ import annotations

import ast
import json
import math
import re
import sys
import unittest
from decimal import Decimal
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "skills" / "3d-render" / "kit"


def rings(area: list) -> list[list[list[tuple[int, int]]]]:
    out = []
    for polygon in area[-1]:
        out.append([])
        for flat in polygon:
            x = y = 0
            ring = []
            for dx, dy in zip(flat[::2], flat[1::2]):
                x, y = x + dx, y + dy
                ring.append((x, y))
            out[-1].append(ring)
    return out


def size(ring: list[tuple[int, int]]) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2


class GuideTests(unittest.TestCase):
    def test_calls_in_the_pages_exist(self) -> None:
        known = {"h", "lambda", "sin"}
        for path in KIT.glob("*.py"):
            known |= {n.name for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        for page in ("science", "data", "characters", "effects", "footage"):
            text = (KIT.parent / "references" / f"{page}.md").read_text(encoding="utf-8")
            code = " ".join(re.findall(r"```.*?```|`[^`]+`", text, re.S))
            for name in re.findall(r"([A-Za-z_]+)\(", code):
                self.assertTrue(name in known, f"{page}.md: {name}()")


class ChartNumberTests(unittest.TestCase):
    """What a chart says must be what the data say."""

    def setUp(self) -> None:
        tree = ast.parse((KIT / "data3d.py").read_text(encoding="utf-8"))
        wanted = {"scale", "ticks", "decimals", "_ems", "_lines"}
        self.kit: dict = {"math": math, "Decimal": Decimal}
        found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
        self.assertEqual({n.name for n in found}, wanted)
        exec(compile(ast.Module(found, []), "data3d", "exec"), self.kit)

    def test_no_number_is_written_rounded(self) -> None:
        for values, places in (([3.2, 3.4, .4, 0], 1), ([12, -5.5, 8.25], 2), ([128, 141.0], 0), ([.1 + .2], 1), ([1234567890], 0), ([.00125], 5), ([Decimal("2.50")], 1), ([1e-7], 7)):
            self.assertEqual(self.kit["decimals"](values), places, values)
            for v in values:
                self.assertAlmostEqual(float(f"{float(v):.{places}f}"), float(v), places=9)

    def test_heights_are_proportional_below_zero_too(self) -> None:
        up = self.kit["scale"]([12, -24, 6], 120)
        self.assertEqual([up(12), up(-24), up(6), up(0)], [60, -120, 30, 0])
        self.assertEqual(self.kit["scale"]([0, 0], 120)(0), 0)

    def test_axis_goes_through_zero(self) -> None:
        self.assertEqual(self.kit["ticks"](187), [0, 50, 100, 150, 200])
        self.assertEqual(self.kit["ticks"](0), [0])
        for top, low in ((12, -5.5), (0, -7.5), (3.4, 0), (.03, -.01)):
            marks = self.kit["ticks"](top, low=low)
            self.assertIn(0, marks)
            self.assertLessEqual(marks[0], low)
            self.assertGreaterEqual(marks[-1], top)
            self.assertLessEqual(len(marks), 7)

    def test_long_names_break_between_words(self) -> None:
        name = "부산·울산·경남 통합 물류 센터"
        lines = self.kit["_lines"](name, 6).split("\n")
        self.assertEqual(" ".join(lines), name)
        self.assertTrue(1 < len(lines) <= 3)
        self.assertEqual(self.kit["_lines"]("1분기", 4), "1분기")


class MapDataTests(unittest.TestCase):
    """The shapes behind the maps; needs neither Blender nor numpy."""

    def test_korea_has_the_provinces_of_today_and_its_islands(self) -> None:
        data = json.loads((KIT / "data" / "korea.json").read_text(encoding="utf-8"))
        names = {a[3] for a in data["areas"]}
        self.assertEqual(len(names), 16)
        self.assertIn("전남광주통합특별시", names)
        self.assertNotIn("광주광역시", names)
        self.assertIn("SGIS", data["source"])
        self.assertIn("CC BY 4.0", data["source"])
        total = sum(size(p[0]) - sum(size(h) for h in p[1:]) for a in data["areas"] for p in rings(a)) * 100 / 1e6
        self.assertAlmostEqual(total, 100_400, delta=1_200)                 # square kilometres
        ulleung = next(a for a in data["areas"] if a[1] == "울릉군")
        east = max(max(x for x, _ in p[0]) for p in rings(ulleung))
        self.assertGreater(east * 10, 1_380_000)                            # 독도 is there (EPSG:5179, metres)

    def test_world_names_korea(self) -> None:
        data = json.loads((KIT / "data" / "world.json").read_text(encoding="utf-8"))
        by = {a[0]: a for a in data["areas"]}
        self.assertEqual(by["KOR"][2], "대한민국")
        self.assertGreater(len(by), 200)


class PerspectiveTests(unittest.TestCase):
    """A camera is found again from what it saw."""

    def setUp(self) -> None:
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy comes with Blender; not needed here")
        sys.path.insert(0, str(KIT))
        self.addCleanup(sys.path.remove, str(KIT))
        import perspective
        self.p = perspective

    def camera(self, turn: float, up: float, dist: float, lens: float) -> dict:
        import numpy as np
        a, e = math.radians(turn), math.radians(up)
        back = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        right = np.array([math.cos(a), math.sin(a), 0])
        return {"lens": lens, "rot": np.stack([right, np.cross(back, right), back], 1), "pos": back * dist}

    def test_rectangle_gives_lens_and_standpoint(self) -> None:
        for turn, up, dist, lens, aspect in ((25, 22, 6, 28, 1.5), (-40, 14, 9, 35, .75), (12, 35, 4, 50, 16 / 9)):
            cam = self.camera(turn, up, dist, lens)
            corners = [self.p.seen(cam, (x, y, 0), aspect) for x, y in ((-1, -1.5), (1, -1.5), (1, 1.5), (-1, 1.5))]
            got = self.p.solve_rectangle(corners, (2, 3), aspect)
            self.assertAlmostEqual(got["lens"], lens, places=3)
            self.assertLess(abs(got["pos"] - cam["pos"]).max(), 1e-3)
            u, v = self.p.seen(got, (.4, .7, 1.2), aspect)
            U, V = self.p.seen(cam, (.4, .7, 1.2), aspect)
            self.assertLess(math.dist((u, v), (U, V)), 1e-6)

    def test_sun_from_a_shadow_and_height(self) -> None:
        cam = self.camera(18, 20, 10, 30)
        turn, up, height = 130, 33, 1.8
        a = math.radians(turn)
        reach = height / math.tan(math.radians(up))
        tip = (.5 - math.sin(a) * reach, .8 + math.cos(a) * reach, 0)
        places = [self.p.seen(cam, q, 1.5) for q in ((.5, .8, 0), (.5, .8, height), tip)]
        got = self.p.sun_direction(cam, *places, 1.5)
        self.assertAlmostEqual(got[0], turn, places=3)
        self.assertAlmostEqual(got[1], up, places=3)
        self.assertAlmostEqual(got[2], height, places=3)

    def test_two_moments_show_depth(self) -> None:
        import numpy as np
        points = [(x, y, z) for x in (-1.5, -.5, .5, 1.5) for y in (-1, 0, 1, 2) for z in (0, .9)]
        still, walk = self.camera(20, 25, 7, 30), []
        for frame in range(1, 82):
            cam = dict(still, pos=still["pos"] + np.array([.0, 0, 0]) + still["rot"][:, 0] * max(0, frame - 40) * .03)
            walk.append([self.p.seen(cam, q, 1.5) for q in points])
        tracks = [{f + 1: walk[f][i] for f in range(81)} for i in range(len(points))]
        a, b = self.p.two_moments(tracks, 81, 1 / 1.5)
        self.assertLessEqual(a, 41)                                         # it stood still until 40
        self.assertEqual(b, 81)

    def test_push_moves_photo_and_camera_alike(self) -> None:
        import numpy as np
        w, h = 160, 90
        y, x = np.mgrid[0:h, 0:w]
        ramp = np.stack([(x + .5) / w, (y + .5) / h, x * 0.], 2)
        part = self.p.window(ramp, w, h, .4, .6, 1.8)
        for u, v in ((.2, .3), (.5, .5), (.8, .7)):
            got = part[int(v * h), int(u * w)]
            want = (.4 + ((int(u * w) + .5) / w - .5) / 1.8, .6 + ((int(v * h) + .5) / h - .5) / 1.8)
            self.assertLess(max(abs(got[0] - want[0]), abs(got[1] - want[1])), 1e-9)
        self.assertTrue((self.p.fit(ramp, w, h) == ramp).all())

    def test_horizon_camera(self) -> None:
        cam = self.p.solve_horizon(.6, 1.6, 26, 1.5)
        self.assertAlmostEqual(self.p.seen(cam, (0, 1e7, 1.6), 1.5)[1], .6, places=4)
        x, y, z = self.p.on_ground(cam, (.5, .2), 1.5)
        self.assertGreater(y, 1)
        self.assertAlmostEqual(z, 0, places=9)
        self.assertRaises(ValueError, self.p.on_ground, cam, (.5, .7), 1.5)


if __name__ == "__main__":
    unittest.main()
