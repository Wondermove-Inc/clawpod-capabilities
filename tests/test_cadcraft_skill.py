from __future__ import annotations

import json
import math
import py_compile
import re
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "cadcraft"
KIT = SKILL / "kit"
sys.dont_write_bytecode = True


def load():
    """The kit's modules have plain names (engine, symbols ...), so they are imported apart from other skills' kits."""
    saved = list(sys.path)
    names = ("engine", "canvas", "symbols", "labels", "arch", "fields", "checks", "cadkit", "cadread", "electric", "sheetmetal", "catalogue")
    old = {n: sys.modules.pop(n, None) for n in names}
    sys.path.insert(0, str(KIT))
    try:
        mods = {n: __import__(n) for n in names}
    finally:
        sys.path[:] = saved
        for n in names:
            sys.modules.pop(n, None)
            if old[n] is not None:
                sys.modules[n] = old[n]
    return mods


M = load()
canvas, arch, checks, cadkit, cadread, symbols, electric = (M[n] for n in ("canvas", "arch", "checks", "cadkit", "cadread", "symbols", "electric"))


def view(**k):
    d = cadkit.Drawing("out/x", **k)
    s = d.sheet("A-1", "시험")
    return s, s.view("평면도")


class PackageTests(unittest.TestCase):
    def test_metadata_and_referenced_files(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        description = re.search(r'^description: "(.*)"$', text, re.M)[1]
        meta = json.loads((SKILL / "capability.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["description"], description)
        self.assertTrue(description.startswith("Use when"))
        self.assertLessEqual(len(description), 240)
        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for link in re.findall(r"\]\((?!https?:)([^)#]+)", doc.read_text(encoding="utf-8")):
                self.assertTrue((doc.parent / link).exists(), f"{doc.name}: {link}")
        for sample, preview in re.findall(r"\| `(\w+\.py)` \| `(\w+\.jpg)`", text):
            self.assertTrue((KIT / "samples" / sample).exists(), sample)
            self.assertTrue((SKILL / "references" / "previews" / preview).exists(), preview)

    def test_scripts_compile(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            for f in [*KIT.glob("*.py"), *(KIT / "samples").glob("*.py")]:
                py_compile.compile(str(f), cfile=f"{t}/x.pyc", doraise=True)
        subprocess.run(["bash", "-n", str(SKILL / "scripts" / "install.sh")], check=True)

    def test_every_symbol_draws_and_calls_in_the_docs_exist(self) -> None:
        for name in symbols.SYMBOLS:
            box = symbols.get_symbol(name, {}).box
            self.assertTrue(box[2] > box[0] and box[3] > box[1], name)
        doc = "".join(f.read_text(encoding="utf-8") for f in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")])
        for obj, cls in (("v", cadkit.View), ("s", cadkit.Sheet), ("d", cadkit.Drawing)):
            for call in set(re.findall(rf"\b{obj}\.(\w+)\(", doc)):
                self.assertTrue(hasattr(cls, call), f"{obj}.{call}")
        for name in re.findall(r"v\.put\('(\w+)'", doc):
            self.assertIn(name, {*symbols.SYMBOLS, "rower"})
        self.assertEqual((SKILL / "references" / "symbols.md").read_text(encoding="utf-8"), M["catalogue"].listing(), "run kit/catalogue.py")
        with self.assertRaisesRegex(ValueError, "exam_bed"):
            symbols.get_symbol("exam_beds", {})


class GeometryTests(unittest.TestCase):
    def test_areas_with_arcs(self) -> None:
        self.assertAlmostEqual(canvas.area(canvas.circle(5, 5, 10)), math.pi * 100, places=6)
        self.assertAlmostEqual(canvas.perimeter(canvas.circle(0, 0, 10)), math.pi * 20, places=6)
        self.assertAlmostEqual(abs(canvas.area(canvas.round_rect(0, 0, 40, 20, 5))), 800 - (4 - math.pi) * 25, places=6)

    def test_room_area_is_inside_the_walls(self) -> None:
        _, v = view()
        v.box(0, 0, 9000, 6000, t=200)
        v.wall((5000, 0), (5000, 6000), t=100)
        v.door(5000, 3000, 900, open="E")
        v.column(0, 0, 600)
        a, b = v.room("가", 2000, 2000), v.room("나", 7000, 2000)
        self.assertAlmostEqual(a.area, 4.95 * 6 - .09, places=3)      # a quarter of the column stands in the room
        self.assertAlmostEqual(b.area, 3.95 * 6, places=3)
        self.assertEqual(v.rooms_table()["rows"][-1][2], f"{round(a.area, 2) + round(b.area, 2):.2f}")

    def test_slanted_walls_and_open_boundaries(self) -> None:
        _, v = view()
        v.wall((0, 0), (8000, 0), (8000, 6000), (4000, 9000), (0, 6000), t=200, closed=True, just="out")
        self.assertAlmostEqual(v.room("전체", 1000, 1000).area, 60, places=2)
        v.divide((4000, 0), (4000, 9000))
        self.assertAlmostEqual(v.room("왼쪽", 1000, 1000).area, 30, places=2)
        with self.assertRaisesRegex(ValueError, "닫혔는지"):
            v.room("밖", 20000, 0)

    def test_an_opening_cuts_the_wall(self) -> None:
        _, v = view()
        v.wall((0, 0), (5000, 0), t=100)
        v.opening(2000, 0, 1000)
        loops = [p for p, closed in arch.outline([q for _, q, _ in v._quads()]) if closed]
        self.assertAlmostEqual(sum(canvas.area(p) for p in loops), 4000 * 100, delta=1)
        with self.assertRaisesRegex(ValueError, "벽이 없습니다"):
            v.door(2000, 5000)

    def test_scale_choice_and_text(self) -> None:
        for width, scale in ((9000, 30), (20000, 60), (50000, 150), (64000, 200)):
            s, v = view()
            v.box(0, 0, width, 5000)
            s.layout()
            self.assertEqual(v.scale, scale, width)
        self.assertEqual([cadkit.scale_text(x) for x in (100, .5, None)], ["1/100", "2:1", "NONE"])
        self.assertEqual(cadkit.scale_text(2, "mech"), "1:2")
        self.assertTrue(all(canvas.text_width(t, 2.5) <= 40 for t in canvas.wrap("면적은 벽 안쪽 기준이며 건축물대장과 다르다", 2.5, 40)))
        t = cadkit.Table([["가", 1234567, "-3.5"], ["나", None, "0"]], ["이름", "금액", "값"])
        self.assertEqual(t.rows[0][1], "1,234,567")
        self.assertEqual(t.align[1], "R")

    def test_crowded_dimensions_do_not_collide(self) -> None:
        for side in "NSEW":
            s, v = view()
            v.box(0, 0, 12000, 12000)
            v.dims(side, [0, 100, 200, 350, 6000, 12000], overall=True)
            s.layout()
            items = [d for d in v.resolved(v.U) if d["k"] == "dim"]
            self.assertEqual([d["value"] for d in items][:5], ["100", "100", "150", "5650", "6000"])
            self.assertEqual(checks.text_notes(items), [], side)

    def test_tables_go_where_the_drawing_stays_large(self) -> None:
        for paper, portrait, w, h, scale in (("A3", False, 15000, 10000, 60), ("A3", False, 30000, 6000, 100), ("A3", True, 8000, 14000, 60), ("A1", False, 40000, 24000, 60)):
            d = cadkit.Drawing("out/x", paper=paper)
            s = d.sheet("A-1", "시험", portrait=portrait)
            v = s.view("평면도")
            v.box(0, 0, w, h)
            v.room("홀", 1000, 1000)
            v.dims("N", [0, w])
            v.dims("W", [0, h])
            for n in (3, 5, 8):
                s.table([[i, "장비", "900×600"] for i in range(n)], ["번호", "장비", "크기"], f"표 {n}")
            s.notes(["치수는 mm이다."])
            s.layout()
            self.assertLessEqual(v.scale, scale, (paper, w, h))
            self.assertFalse(s.tight or s.lost)

    def test_diagrams_grow_and_long_panels_split(self) -> None:
        for n, least in ((6, 1.3), (12, 1.0), (30, 0.6)):
            d = cadkit.Drawing("out/x")
            s = d.sheet("E-1", "시험")
            v = s.view("결선도", scale="NTS")
            v.panel_diagram([dict(no=i, load="전열", breaker="ELB 2P 30AF/20AT", cable="HFIX 4sq") for i in range(n)], main="MCCB", name="LP")
            s.layout()
            self.assertGreaterEqual(v.zoom, least)
            self.assertFalse(s.tight)
            self.assertLessEqual(v.rect[0] + v.rect[2], s.w - 60)

    def test_labels_keep_off_furniture_and_each_other(self) -> None:
        s, v = view()
        v.box(0, 0, 3000, 4200)
        v.put("exam_table", 1500, 2100)
        v.callout(1500, 2100, 1, to=(-6, -6))
        v.door(700, 4300, 900, open="S", hinge="W", tag="D1")
        v.room("진료실 1", 1500, 500, at=(1500, 2100))
        s.layout()
        items = v.resolved(v.U)
        table = next(canvas.bounds(canvas.points(d)) for d in items if d.get("name") == "exam_table")
        for d in items:
            if d["k"] == "text":
                self.assertTrue(checks._apart(canvas.bounds(canvas.text_box(d)), table), d["s"])
        self.assertEqual(checks.text_notes(items), [])
        self.assertEqual(v.crowd[v.U], [])

    def test_small_text_moves_the_table_first(self) -> None:
        d = cadkit.Drawing("out/x")
        s = d.sheet("E-1", "시험")
        v = s.view("결선도", scale="NTS")
        v.panel_diagram([dict(no=i, load="전열", breaker="ELB 2P 30AF/20AT", cable="HFIX 4sq") for i in range(18)], main="MCCB", name="LP")
        s.table([[i, "전열 업무공간", "ELB 2P 30AF/20AT", "HFIX 4sq", "비고 칸"] for i in range(18)], ["회로", "용도", "차단기", "전선", "비고"], "부하표")
        s.layout()
        self.assertGreaterEqual(v.zoom * 2.2, 1.95)
        self.assertEqual(s.small, [])

    def test_wires_end_at_symbols_and_circuits_are_written_once(self) -> None:
        _, v = view()
        a = v.put("outlet", 0, 0, face="N", tag="R-1")
        b = v.put("outlet", 5000, 0, face="N", tag="R-1")
        v.wire(a, b, legend="배선")
        v.home_run(a, to="W", name="R-1")
        items = v.resolved(100)
        self.assertEqual([d["s"] for d in items if d["k"] == "text"].count("R-1"), 2)
        line = next(d for d in items if d["k"] == "poly" and d["layer"] == "wire")
        self.assertGreater(line["pts"][0][0], 180)
        self.assertLess(line["pts"][-1][0], 4820)
        v.poly([(0, 0), (9, 0), (9, 9)], closed=True)
        v.dia(0, 0, 5, text="2×%%c<> H7")
        self.assertIn("2×Ø10 H7", [d["s"] for d in v.resolved(50) if d["k"] == "text"])

    def test_one_space_named_twice_counts_once(self) -> None:
        _, v = view()
        v.box(0, 0, 12000, 8000)
        v.room("사무실", 2000, 2000)
        v.room("탕비", 10000, 6000)
        self.assertEqual([r[2] for r in v.rooms_table()["rows"]], ["96.00", "-", "96.00"])
        self.assertIn("한 공간", " ".join(checks.plan_notes(v)))

    def test_advice_finds_real_problems_only(self) -> None:
        s, v = view()
        v.box(0, 0, 8000, 5000)
        v.door(2000, -100, 900, open="N", hinge="W")
        v.put("cabinet", 6000, 5000)
        v.dims("N", [0, 8000])
        self.assertEqual(checks.plan_notes(v), [])
        v.put("cabinet", 2000, 700)
        v.put("table", 7900, 2500)
        got = " ".join(checks.plan_notes(v))
        self.assertIn("문 (2000", got)
        self.assertIn("벽에 걸림", got)

    def test_nesting_facts(self) -> None:
        _, v = view(field="mech")
        info = v.nest([("판", canvas.rect(0, 0, 100, 50), 3, [(50, 25, 10)], [])], (240, 130), gap=5, margin=5)
        self.assertEqual((info["sheets"], info["pierces"]), (1, 6))
        self.assertAlmostEqual(info["cut_m"], 3 * (300 + math.pi * 10) / 1000)
        with self.assertRaisesRegex(ValueError, "보다 큽니다"):
            v.nest([("큰 판", canvas.rect(0, 0, 500, 50), 1)], (240, 130))


class ReceivedDrawingTests(unittest.TestCase):
    def dim(self, text, length):
        p = lambda x: {"x": x, "y": 0, "z": 0}  # noqa: E731
        return {"handle": "1", "geometry": {"kind": {"linear": {"rotation": 0}}, "p13": p(0), "p14": p(length), "measurement": 0.0, "text": text, "textMid": p(0)}}

    def test_typed_dimensions_are_compared_with_the_real_length(self) -> None:
        cases = [("2-6000", 12000, False), ("1,500x4=6,000", 6000, False), ("3EA@2000=6000", 6000, False), ("2-6000", 6000, False), ("6500", 6200, True), ("6,200", 6200, False), ("<>", 6200, False), ("", 6200, False), ("6.2m", 6200, False), ("620", 6200, False), ("%%c50 H7", 50, False), ("EQ", 6200, False), ("52", 50, True)]
        for text, real, wrong in cases:
            self.assertEqual(bool(cadread.dims_wrong([self.dim(text, real)])[1]), wrong, text)

    def test_vertical_dimensions_and_other_units(self) -> None:
        d = self.dim("4000", 0)
        d["geometry"].update(kind={"linear": {"rotation": math.pi / 2}}, p13={"x": 0, "y": 0}, p14={"x": 0, "y": 4000})
        self.assertEqual(cadread.dims_wrong([d])[1], [])
        self.assertEqual(cadread.dims_wrong([self.dim("6000", 6)], 1000)[1], [])
        self.assertTrue(cadread.dims_wrong([self.dim("5500", 236.22)], 25.4)[1])

    def test_corners_and_aisles(self) -> None:
        square = [((0, 0), (5000, 0)), ((5000, 0), (5000, 4000)), ((5000, 4000), (0, 4000)), ((0, 4000), (0, 0))]
        self.assertEqual(cadread.loose_ends(square, 1), [])
        self.assertEqual([k for k, *_ in cadread.loose_ends([((0, 0), (5000, 0)), ((5000, 80), (5000, 4000))], 1)][:1], ["gap"])
        self.assertEqual([k for k, *_ in cadread.loose_ends([((0, 0), (5000, 0)), ((4900, -100), (4900, 4000))], 1)], ["cross"])
        got = cadread.aisles([(1000, 1000, 2000, 1500), (3200, 1000, 4200, 1500)], square, 1)
        self.assertEqual(got["가로"], {1200: 1})
        self.assertIn(800, got["벽까지"])

    def test_feet_and_inches(self) -> None:
        for text, inch, right in (("40'-0\"", 480, True), ("25'", 300, True), ("12'-6 1/2\"", 150.5, True), ('6"', 6, True), ("40'-0\"", 470, False), ("6'", 80, False)):
            self.assertEqual(cadread.says(text, inch, 25.4), right, text)

    def test_door_swings_are_given_back_to_the_room(self) -> None:
        room = [(0, 0), (4000, 0), (4000, 3000), (0, 3000)]
        into = [(0, 0), (1000, 0), (1000, 900), *canvas.arc_pts(1000, 0, 900, 0, 90, 16)[::-1][1:], (4000, 0), (4000, 3000), (0, 3000)]
        for loop, doors in ((room, 0), (into, 1)):
            a, n = cadread.without_swings(loop)
            self.assertEqual(n, doors)
            self.assertAlmostEqual(a / 1e6, 12, delta=.02)

    def test_clear_width(self) -> None:
        segs = [((0, 0), (0, 100)), ((80, 0), (80, 100))]
        self.assertEqual(cadread.ray(segs, 30, 50, 1, 0) + cadread.ray(segs, 30, 50, -1, 0), 80)
        self.assertIsNone(cadread.ray(segs, 30, 50, 0, 1))


class SheetMetalTests(unittest.TestCase):
    def test_flat_length_bend_lines_and_profile(self) -> None:
        b = M["sheetmetal"].Bent([40, 600, 100], 1200, 1.5, 1.5, k=.44, turn=(-90, 90))
        self.assertAlmostEqual(b.flat, 734.79, places=2)
        self.assertAlmostEqual(b.lines[0], 40 - 3 + b.ba[0] / 2)
        self.assertAlmostEqual(b.flat - b.lines[1], 100 - 3 + b.ba[1] / 2)
        self.assertAlmostEqual(b.y(1, 0) + 600 + b.y(1, 0) - b.y(1, 0), 40 + 600 - b.bd[0])
        _, v = view(field="mech")
        b.profile(v)
        part = next(d for d in v.items if not callable(d) and d["layer"] == "part")
        x0, y0, x1, y1 = canvas.bounds(canvas.flat(part["pts"], step=1))
        self.assertAlmostEqual(x1 - x0, 600, places=2)
        self.assertAlmostEqual(y1 - y0, 40 + 100 - 1.5, places=2)
        k = M["sheetmetal"].Bent([30, 50, 30], 10, 2, 3, k=.5, turn=(60, -45))                 # with K = 0.5 flat area = section area
        _, v = view(field="mech")
        k.profile(v)
        part = next(d for d in v.items if not callable(d) and d["layer"] == "part")
        self.assertAlmostEqual(abs(canvas.area(part["pts"])), k.flat * 2, places=6)


class ElectricTests(unittest.TestCase):
    def test_currents_and_the_order_load_breaker_cable(self) -> None:
        self.assertAlmostEqual(electric.current(18.5, .85), 33.07, places=2)
        self.assertAlmostEqual(electric.current(2.2, 1, 1), 10, places=6)
        self.assertEqual(electric.ampacity(16), 80)
        self.assertAlmostEqual(electric.ampacity(16, circuits=3), 56)
        with unittest.mock.patch("builtins.print"):
            t = electric.load_table([dict(no=1, load="가", kw=18.5, pf=.85, at=75, sq=16, breaker="ELB 3P"), dict(no=2, load="나", kw=18.5, pf=.85, at=30, sq=16, breaker="MCCB"), dict(no=3, load="다", kw=5, at=40, sq=16, breaker="MCCB")])
        self.assertEqual(len(t["notes"]), 1)
        self.assertIn("2번", t["notes"][0])
        self.assertAlmostEqual(sum(t["phase"].values()), t["kva"])
        self.assertAlmostEqual(electric.drop(electric.current(18.5, .85), 120, 2.5)[1], 12.9, places=1)
        with unittest.mock.patch("builtins.print"):
            t = electric.load_table([dict(no=n, load=u, phase="R", kw=1.5, at=20, sq=2.5, m=80) for n, u in ((1, "전등"), (2, "전열"))])
        self.assertEqual([n[:6] for n in t["notes"]], ["1번 전등:"])


@unittest.skipUnless(M["engine"].find_cli(install=False), "cadcraft-cli is not installed")
class EngineTests(unittest.TestCase):
    def test_a_small_plan_is_written_and_read_back(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            d = cadkit.Drawing(f"{t}/x")
            v = d.sheet("A-1", "시험").view("평면도")
            v.box(0, 0, 4000, 3000)
            v.dims("N", [0, 4000])
            d.save(pdf=False, png=False)
            with M["engine"].Engine() as E:
                E("open", path=f"{t}/x.dwg")
                self.assertEqual(E("entities", type="Dimension")["entities"][0]["geometry"]["measurement"], 4000)

    def run_tool(self, *a) -> str:
        return subprocess.run([sys.executable, "-B", str(KIT / "cadread.py"), *map(str, a)], capture_output=True, text=True, check=True).stdout

    def test_received_metre_drawing_becomes_a_scaled_sheet(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            with M["engine"].Engine() as E:
                E("new", metric=True)
                E("units", insunits=6)
                E("pline", vertices=[[0, 0], [6, 0], [6, 4], [0, 4]], closed=True)
                E("dimlinear", p1=[0, 0], p2=[0, 4], at=[-1, 2], rotation=90, text="4000")
                E("saveas", path=f"{t}/m.dwg")
            self.assertNotIn("다름", self.run_tool("report", f"{t}/m.dwg"))
            self.run_tool("sheet", f"{t}/m.dwg", f"{t}/out", "--title", "방", "--scale", 50)
            with M["engine"].Engine() as E:
                E("open", path=f"{t}/out.dwg")
                self.assertIn("A-101", E("drawing.inspect")["layouts"])
                xs = [v["p"]["x"] for e in E("entities", type="Polyline")["entities"] for v in e["geometry"]["vertices"]]
                self.assertAlmostEqual(max(xs) - min(xs), 6000, places=3)
            self.run_tool("convert", f"{t}/m.dwg", f"{t}/m.pdf", "--scale", 50)
            with M["engine"].Engine() as E:
                E("new", metric=True)
                E("pdfimport", path=f"{t}/m.pdf", scale=50)
                size = max(max(q) - min(q) for e in E("entities")["entities"] if e["type"] == "Polyline" for q in [[v["p"]["x"] for v in e["geometry"]["vertices"]]])
                self.assertAlmostEqual(size, 6000, delta=5)


if __name__ == "__main__":
    unittest.main()
