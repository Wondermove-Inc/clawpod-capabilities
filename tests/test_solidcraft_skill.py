from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "solidcraft"
KIT = SKILL / "kit"
sys.path.insert(0, str(KIT))
import sckit  # noqa: E402
import sheet  # noqa: E402
import frame  # noqa: E402

SAMPLES = sorted((KIT / "samples").glob("*.py"))


def cli() -> str | None:
    return os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli")


class SolidCraftSkillTests(unittest.TestCase):
    """Offline; the tests at the end need solidcraft-cli and are skipped without it."""

    def test_files_named_in_the_guides_exist(self) -> None:
        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            text = doc.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)#:]+)\)", text):
                self.assertTrue((doc.parent / link).exists(), f"{doc.name}: {link}")
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for sample in SAMPLES:
            self.assertIn(f"`{sample.name}`", text)
            self.assertTrue((SKILL / "references" / "previews" / f"{sample.stem}.jpg").is_file(), sample.stem)

    def test_description_is_short_english_and_matches_the_metadata(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        description = re.search(r'^description: "(.*)"$', text, re.M).group(1)
        self.assertTrue(description.startswith("Use when"))
        self.assertLessEqual(len(description), 240)
        self.assertEqual(description, json.loads((SKILL / "capability.json").read_text(encoding="utf-8"))["description"])

    def test_scripts_compile(self) -> None:
        self.assertGreaterEqual(len(SAMPLES), 10)
        for path in [*KIT.glob("*.py"), *SAMPLES]:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        if shutil.which("bash"):
            subprocess.run(["bash", "-n", str(SKILL / "scripts" / "install.sh")], check=True)

    def test_parameters_keep_their_formula(self) -> None:
        length = sckit.P(90, "길이")
        half = length / 2 - 12
        self.assertEqual(sckit.num(half), 33)
        self.assertEqual(sckit.ex([half, 4]), ["((길이 / 2) - 12)", 4])
        self.assertEqual(sckit.ex(100 - length), "(100 - 길이)")
        self.assertEqual(f"{length:g}", "90")
        self.assertEqual([p[0].expr for p in sckit.rect(length, 40)[:1]], ["(0 - (길이 / 2))"])

    def test_number_formats(self) -> None:
        for value, text in ((12.0, "12"), (3.4, "3.4"), (12.345, "12.35"), (0.0, "0"), (-0.001, "0"), (-2.5, "-2.5"), (100.0, "100")):
            self.assertEqual(sckit.fmt(value), text)
        self.assertEqual(sheet.scale_text((1, 2.5)), "1:2.5")

    def test_general_tolerance_goes_up_to_the_part_size(self) -> None:
        self.assertEqual(sheet.general_tolerance("m", 90), "ISO 2768-m   ~6 ±0.1 / ~30 ±0.2 / ~120 ±0.3")
        self.assertEqual(sheet.general_tolerance("c", 20), "ISO 2768-c   ~3 ±0.2 / ~6 ±0.3 / ~30 ±0.5")

    def test_hole_words(self) -> None:
        self.assertEqual(sheet.hole_text({"diameter": 3.4, "depth": 3, "through": True}, 4), "4×Ø3.4 관통")
        self.assertEqual(sheet.hole_text({"diameter": 4.2, "thread": "M5", "depth": 8.0, "through": False}), "M5 탭 깊이 8")
        bore = {"diameter": 6.6, "depth": 14, "through": True, "counterbore": {"diameter": 11, "depth": 6.4}}
        self.assertEqual(sheet.hole_text(bore, 2), "2×Ø6.6 관통\nØ11 자리파기 깊이 6.4")

    def test_plane_geometry(self) -> None:
        box = (0, 0, 10, 5)
        self.assertTrue(sheet.seg_hits_box((-1, 2), (11, 2), box))
        self.assertFalse(sheet.seg_hits_box((-1, 6), (11, 6), box))
        self.assertTrue(sheet.boxes_meet(box, (9, 4, 12, 8)))
        self.assertFalse(sheet.boxes_meet(box, (11, 0, 12, 5)))

    def test_tolerances_keep_their_sign(self) -> None:
        for given, pair, text in (("±0.1", (0.1, 0.1), "±0.1"), ("+0.1", (0.1, 0.0), "+0.1/0"), ("-0.1", (0.0, 0.1), "0/-0.1"),
                                  ("+0.2/-0.1", (0.2, 0.1), "+0.2/-0.1"), ((0.2, 0), (0.2, 0), "+0.2/0"), ((-0.1, 0), (0, 0.1), "0/-0.1")):
            self.assertEqual(sheet.limits(given), pair, given)
            self.assertEqual(sheet.limit_text(given), text, given)
        self.assertIsNone(sheet.limits("H7"))

    def test_a_number_divided_by_a_parameter(self) -> None:
        self.assertEqual((200 / sckit.P(100, "L")).value, 2)
        self.assertEqual((200 / sckit.P(100, "L")).expr, "(200 / L)")

    def test_section_names(self) -> None:
        self.assertEqual(frame.parse("□40×40×2"), ("□", [40, 40, 2]))
        self.assertEqual(frame.parse("□40x2.3"), ("□", [40, 40, 2.3]))
        self.assertEqual(frame.parse("Ø31.8×2"), ("Ø", [31.8, 2]))
        with self.assertRaises(sckit.SolidCraftError):
            frame.parse("H100")

    def test_words_for_a_blind_hole_and_a_boss(self) -> None:
        box = ([-50, -30, 0], [50, 30, 40])
        self.assertEqual(sckit._from_sides([0, 0, 0], [0, 0, 1], box, False), "바닥면, 좌우 가운데, 앞뒤 가운데")
        self.assertEqual(sckit._from_sides([-50, 0, 12], [1, 0, 0], box, False), "왼쪽 면, 앞뒤 가운데, 바닥에서 12")
        boss = sckit._cut_words([10, 0, 40], [30, 20, 55], ([-50, -30, 0], [50, 30, 55]), True, [(k, j) for k in range(3) for j in (0, 1)][:-1])
        self.assertEqual(boss[1], "왼쪽에서 60, 앞에서 30, 바닥에서 40")

    def test_words_for_a_new_pocket(self) -> None:
        box = ([0, 0, 0], [140, 90, 40])
        self.assertEqual(sckit._cut_words([25, 0, 7], [115, 23, 33], box, False, [(1, 0)]), ("포켓 90 × 26, 깊이 23", "앞면, 왼쪽에서 25, 바닥에서 7", "막힌 면"))

    @unittest.skipUnless(cli(), "solidcraft-cli is not installed")
    def test_what_the_review_found(self) -> None:
        with tempfile.TemporaryDirectory() as out:
            d = sckit.Design("묶음", out=out)
            a, b = d.part("판", "SS275"), d.part("덮개", "AL6061")
            a.box(60, 60, 10)
            b.box(60, 60, 5, at=(0, 0, 10))
            screws = d.screw("socket_head_cap_screw", "M6", [(0, 0, 15)], length=30)
            self.assertIn("구멍 없는 살", d.check()[0])
            s = d.drawing(a)
            view = s.views["top"]
            view.dim((-30, -30, 10), (30, -30, 10), "h", side="bottom", tol="-0.1")
            d.general(only=[a, b], views=())
            self.assertNotIn(screws, d.sheets[-1].shown())
            d.save()
            texts = [i["text"] for g in s._scene_groups() if g["kind"] == "dimension" for i in g["items"] if i["kind"] == "text"]
            self.assertIn("60", " ".join(texts))
            self.assertIn("0.1", " ".join(texts))
            d.export()
            d.s.close()
            r = sckit.Design.open(Path(out) / "묶음.step", out=out)          # a received file with several bodies
            part = next(p for p in r.parts if p.name == "덮개")
            part.hole((20, 20), 5)
            self.assertEqual([(c["was"], c["now"]) for c in r.changes(part)], [("없음", "Ø5 관통")])
            r._pair[0].s.close()
            r.s.close()

    @unittest.skipUnless(cli(), "solidcraft-cli is not installed")
    def test_sheet_metal_shows_its_profile_and_unfolds_after_reopening(self) -> None:
        with tempfile.TemporaryDirectory() as out:
            d = sckit.Design("엘", out=out)
            p = d.part("엘", "STS304")
            p.sheet(sckit.rect(60, 50), 3, r=3)
            p.bend((0, 25, 3), 80)
            s = d.drawing(p)
            self.assertIn("right", s.views)
            self.assertIn("안쪽 R3", [c["text"] for c in s.views["right"].calls])
            self.assertIn("t{value}", [q["text"] for side in s.views["right"].sides.values() for q in side])
            d.export()
            d.s.close()
            r = sckit.Design.open(Path(out) / "엘.step", out=out)
            f = r.flat(r.parts[0])
            self.assertAlmostEqual(f.flat["flat_size_mm"][1], 124.79, places=1)
            r.s.close()

    @unittest.skipUnless(cli(), "solidcraft-cli is not installed")
    def test_keyway_depth_same_names_and_bought_parts(self) -> None:
        with tempfile.TemporaryDirectory() as out:
            d = sckit.Design("축", out=out)
            shaft = d.part("축", "SM45C")
            shaft.revolve([(0, 0), (12.5, 0), (12.5, 40), (15, 40), (15, 100), (0, 100)], axis="x")
            shaft.box(20, 6, 10, at=(20, 0, 9), cut=True)
            shaft.box(30, 8, 10, at=(70, 0, 11), cut=True)
            words = [c["text"] for v in d.drawing(shaft).views.values() for c in v.calls]
            self.assertIn("홈 깊이 3.5", words)
            self.assertIn("홈 깊이 4", words)
            d.s.close()
            f = sckit.Design("틀", out=out)
            a, b = f.member("가로대", "□40×40×2", 1000, (0, 0, 0)), f.member("가로대", "□40×40×2", 400, (0, 200, 0))
            self.assertEqual((a.name, b.name), ("가로대", "가로대 2"))
            self.assertAlmostEqual(f.weight(), 1.4 * 2305, delta=10)      # 2.31 kg per metre in the makers' tables
            c = f.caster("캐스터", (100, 0, -20))
            self.assertEqual(c.stock, "구매품")
            self.assertTrue(any("mass=" in x for x in f.advice))
            f.s.close()

    @unittest.skipUnless(cli(), "solidcraft-cli is not installed")
    def test_a_part_and_its_drawing(self) -> None:
        with tempfile.TemporaryDirectory() as out:
            d = sckit.Design("시험", out=out)
            length = d.param("길이", 80)
            part = d.part("판", "AL6061")
            part.box(length, 50, 8, r=5)
            part.hole([(x * (length / 2 - 10), y) for x in (-1, 1) for y in (-15, 15)], "M5")
            self.assertAlmostEqual(part.mass(), (80 * 50 * 8 - (4 - 3.14159265) * 25 * 8 - 4 * 3.14159265 * 2.75**2 * 8) * 2.7e-3, delta=0.01)
            d.cmd("parameters.change", name="길이", expression="100 mm")
            self.assertEqual(sorted({round(h["center"][0]) for h in part.holes()["holes"]}), [-40, 40])
            s = d.drawing(part)
            self.assertIn("4×Ø5.5 관통", [c["text"] for v in s.views.values() for c in v.calls])
            d.save()
            self.assertEqual({p.suffix for p in Path(out).iterdir()}, {".sc", ".pdf", ".png"})
            self.assertEqual(d.advice, [])
            d.s.close()


if __name__ == "__main__":
    unittest.main()
