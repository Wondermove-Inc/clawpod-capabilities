from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "figma-design"
EXAMPLES = SKILL / "examples"
FIXTURES = ROOT / "tests" / "fixtures" / "figma-design"


def steps(path: Path) -> list[dict]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("//")]
    return [json.loads(line) for line in lines]


def refs(value) -> list[str]:
    if isinstance(value, dict):
        own = [value["$ref"]] if "$ref" in value else []
        return own + [name for item in value.values() for name in refs(item)]
    if isinstance(value, list):
        return [name for item in value for name in refs(item)]
    return []


def load_check_layout():
    spec = importlib.util.spec_from_file_location("check_layout", EXAMPLES / "check_layout.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FigmaDesignSkillTests(unittest.TestCase):
    """FigCraft is not installed in CI, so these check structure; examples/verify.sh runs the scripts for real."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.scripts = sorted(EXAMPLES.glob("*/*.jsonl"))

    def test_every_script_is_well_formed_and_its_references_resolve(self) -> None:
        self.assertGreaterEqual(len(self.scripts), 45)
        for script in self.scripts:
            with self.subTest(script=script.name):
                named: set[str] = set()
                for step in steps(script):
                    self.assertLessEqual(set(step), {"command", "params", "as"})
                    self.assertRegex(step["command"], r"^[a-zA-Z]+(\.[a-zA-Z]+)+$")
                    for name in refs(step.get("params", {})):
                        self.assertIn(name, named, f"{name} is used before a step is named it")
                    if "as" in step:
                        self.assertNotIn(step["as"], named)
                        named.add(step["as"])

    def test_inputs_named_by_scripts_exist(self) -> None:
        stems = {script.relative_to(EXAMPLES).with_suffix("").as_posix() for script in self.scripts}
        for script in self.scripts:
            match = re.search(r"^// in: (.+)$", script.read_text(encoding="utf-8"), re.M)
            if match:
                target = match.group(1)
                self.assertTrue(target in stems or (EXAMPLES / target).is_file(), f"{script.name}: {target}")

    def test_index_lists_every_script_and_licences_ship(self) -> None:
        index = (EXAMPLES / "README.md").read_text(encoding="utf-8")
        for script in self.scripts:
            self.assertIn(script.relative_to(EXAMPLES).as_posix(), index)
        for required in ("files/LICENSE-MIT", "icons/LICENSE", "verify.sh", "check_layout.py", "enterprise/README.md", "enterprise/LICENSE-USWDS.md",
                         "enterprise/LICENSE-CFPB.txt", "enterprise/LICENSE-CARBON.txt", "enterprise/LICENSE-PAJAMAS.txt", "enterprise/LICENSE-IBM-PLEX-OFL.txt", "10-token-sets/LICENSE-APACHE-2.0.txt"):
            self.assertTrue((EXAMPLES / required).is_file(), required)
        self.assertTrue((SKILL / "THIRD_PARTY_NOTICES.md").is_file())

    def test_enterprise_files_are_the_ones_named_in_the_notices(self) -> None:
        notices = (SKILL / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        shipped = sorted(p.name for p in (EXAMPLES / "enterprise").iterdir() if p.suffix in {".fig", ".sketch", ".penpot"})
        self.assertEqual(shipped, ["carbon-v11-white.sketch", "cfpb-design-system.fig", "pajamas-design-tokens.fig", "uswds-design-kit.fig"])
        for name in shipped:
            self.assertIn(f"examples/enterprise/{name}", notices)

    def test_layout_check_finds_each_kind_of_defect(self) -> None:
        module = load_check_layout()

        def box(kind, name, parent, x, y, width, height, **more):
            return {"type": kind, "name": name, "parent": parent, "transform": [1, 0, 0, 1, x, y], "width": width, "height": height, **more}

        flow = {"layout": {"mode": "vertical"}, "clip": True}
        nodes = {
            1: {"type": "page", "name": "Page 1", "children": [2, 3, 7]},
            2: box("frame", "Screen", 1, 0, 0, 400, 800, **flow),
            3: box("frame", "Overlapping", 1, 300, 0, 400, 800),
            4: box("frame", "Unsized", 2, 0, 0, 100, 100),
            5: box("frame", "Footer", 2, 0, 780, 400, 48),
            6: box("text", "Clipped", 2, 0, 0, 200, 10, style={"font_size": 16, "line_height": {"unit": "percent", "value": 150}}),
            7: box("frame", "Clean", 1, 1000, 0, 400, 800, **flow),
            8: box("text", "Auto line height", 7, 0, 0, 200, 20, style={"font_size": 16, "line_height": {"unit": "auto"}}),
            9: box("frame", "Hidden", 7, 0, 0, 100, 100, visible=False),
            10: box("text", "Squashed", 7, 0, 100, 200, 8, style={"font_size": 20, "line_height": {"unit": "auto"}}),
            11: box("frame", "Free", 1, 2000, 0, 400, 400, children=[12, 13, 14]),
            12: box("text", "Title", 11, 20, 20, 200, 24),
            13: box("text", "Subtitle", 11, 20, 30, 200, 24),
            14: {**box("text", "Rotated", 11, 500, 300, 200, 24), "transform": [0, 1, -1, 0, 500, 300]},
            15: {**box("frame", "Flipped", 2, 424, 0, 24, 24), "transform": [-1, 0, 0, 1, 424, 0]},
            16: box("text", "Trimmed", 7, 0, 300, 200, 35, leading_trim="capHeight", style={"font_size": 48, "line_height": {"unit": "auto"}}),
            17: box("frame", "Internal Only Canvas", 1, 5000, 0, 0, 0, children=[18]),
            18: box("text", "Held", 17, 10, 10, 80, 20),
        }
        nodes[2]["children"] = [4, 5, 6, 15]
        nodes[1]["children"].append(11)
        found = "\n".join(module.scan(nodes))
        for expected in ("still 100 x 100", "cut off by its auto-layout parent 'Screen': Footer", "one line needs 24", "one line needs 20: Squashed", "words overlap in 'Free': 'Title' at 20, 20 and 'Subtitle' at 20, 30",
                         "top-level frames overlap on page 'Page 1': 'Screen' and 'Overlapping'"):
            self.assertIn(expected, found)
        self.assertNotIn("'Clean'", found)
        self.assertNotIn("Rotated", found)
        self.assertNotIn("Flipped", found)
        self.assertNotIn("Trimmed", found)
        self.assertNotIn("Held", found)
        self.assertNotIn("Hidden", found)
        self.assertNotIn("Auto line height", found)

    def test_layout_check_sees_a_defect_inside_an_instance(self) -> None:
        # Captured from FigCraft: instance layers are mirror nodes without their own size; the app measured them.
        module = load_check_layout()
        doc = json.loads((FIXTURES / "instance-defect.json").read_text(encoding="utf-8"))
        nodes = {int(k): v for k, v in doc["nodes"].items()}
        measured = {int(k): v for k, v in doc["measured"].items()}
        self.assertTrue(any(n.get("mirror") and "height" not in n for n in nodes.values()))
        found = "\n".join(module.scan(module.resolve(nodes, measured)))
        self.assertIn("text runs outside 'Screen': Value < Chip < Screen", found)

    def test_not_checked_is_advisory(self) -> None:
        module = load_check_layout()
        with mock.patch.object(module, "check", side_effect=ValueError("layers without width")), mock.patch.object(sys, "argv", ["check_layout.py", "x.figcraft"]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(module.main(), 0)
        self.assertIn("NOT CHECKED", out.getvalue())

    @unittest.skipUnless(shutil.which("figcraft-cli"), "FigCraft is not installed here")
    def test_layout_check_on_the_installed_app(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "seed.figcraft"
            subprocess.run(["figcraft-cli", "run", str(FIXTURES / "instance-defect.jsonl"), "--out", str(out)], check=True, capture_output=True)
            run = subprocess.run([sys.executable, str(EXAMPLES / "check_layout.py"), str(out)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout)   # advisory: findings never fail the run
        self.assertIn("text runs outside 'Screen': Value", run.stdout)

    @unittest.skipUnless(shutil.which("figcraft-cli"), "FigCraft is not installed here")
    def test_fig_export_check_finds_lost_text_and_repairs_the_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            design, fig = Path(tmp) / "orders.figcraft", Path(tmp) / "orders.fig"
            subprocess.run(["figcraft-cli", "run", str(FIXTURES / "nested-swap.jsonl"), "--out", str(design)], check=True, capture_output=True)
            run = subprocess.run([sys.executable, str(EXAMPLES / "check_fig_export.py"), str(design), str(fig)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout)
            self.assertIn("lost text in the .fig: Page 1 / Orders", run.stdout)
            self.assertIn("1 outer instance(s) detached", run.stdout)
            self.assertTrue((Path(tmp) / "orders.fig-pages" / "01.png").is_file())

    @unittest.skipUnless(shutil.which("figcraft-cli"), "FigCraft is not installed here")
    def test_fig_export_writes_korean_line_breaks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            design, fig = Path(tmp) / "notice.figcraft", Path(tmp) / "notice.fig"
            subprocess.run(["figcraft-cli", "run", str(FIXTURES / "keep-all.jsonl"), "--out", str(design)], check=True, capture_output=True)
            run = subprocess.run([sys.executable, str(EXAMPLES / "check_fig_export.py"), str(design), str(fig)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout)   # advisory: the .fig is written and delivered
            self.assertTrue(fig.is_file())
            self.assertIn("wrote the line breaks of 1 Korean layer(s)", run.stdout)
            self.assertNotIn("WORD BREAK", run.stdout)
            back = subprocess.run(["figcraft-cli", "convert", str(fig), str(Path(tmp) / "back.json")], capture_output=True, text=True)
            self.assertEqual(back.returncode, 0, back.stderr)
            self.assertRegex((Path(tmp) / "back.json").read_text(encoding="utf-8"), r"주문하신[^\"]*\\n")

    @unittest.skipUnless(shutil.which("figcraft-cli"), "FigCraft is not installed here")
    def test_fig_export_check_passes_when_manual_breaks_stop_wrapping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            design, fig = Path(tmp) / "notice.figcraft", Path(tmp) / "notice.fig"
            subprocess.run(["figcraft-cli", "run", str(FIXTURES / "keep-all-breaks.jsonl"), "--out", str(design)], check=True, capture_output=True)
            run = subprocess.run([sys.executable, str(EXAMPLES / "check_fig_export.py"), str(design), str(fig)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout)
            self.assertIn("texts and pictures match", run.stdout)
            self.assertNotIn("WORD BREAK", run.stdout)

    def test_kit_samples_make_valid_scripts(self) -> None:
        """Runs every sample without the app: the steps it would run must name things before they use them, and every link must resolve."""
        kit = str(SKILL / "kit")
        with mock.patch.object(sys, "path", [kit, *sys.path]):
            import core
            import figkit

            def record(self, path, **_):
                made.append(self)
                for size in ({}, {id(n): (393, 1200) for n in self.order}):
                    made_steps.append(self._steps(size))
                return Path(path)

            samples = sorted((SKILL / "kit" / "samples").glob("*.py"))
            self.assertGreaterEqual(len(samples), 8)
            for sample in samples:
                made, made_steps = [], []
                with self.subTest(sample=sample.name), mock.patch.object(core.Core, "_font", return_value=True), mock.patch.object(core.Core, "save", record), \
                        mock.patch.object(figkit.Deck, "_html"), mock.patch.object(figkit.Deck, "_notes_files"), mock.patch("subprocess.run"), mock.patch.object(core.shutil, "which", return_value=None), \
                        contextlib.redirect_stdout(io.StringIO()), mock.patch.object(sys, "argv", [sample.name, str(Path(tempfile.gettempdir()) / "figkit-test.figcraft")]):
                    exec(compile(sample.read_text(encoding="utf-8"), str(sample), "exec"), {"__file__": str(sample), "__name__": "__main__"})
                    self.assertEqual(made[0].warnings, [])
                    for run in made_steps:
                        named: set[str] = set()
                        for step in run:
                            for name in refs(json.loads(json.dumps(step["params"]))):
                                self.assertIn(name, named)
                            if "as" in step:
                                self.assertNotIn(step["as"], named)
                                named.add(step["as"])

    def test_layout_check_knows_a_composition_from_a_defect(self) -> None:
        """Words on artwork are fine; words covered by a block, and a block that reaches the footer, are not."""
        module = load_check_layout()

        def box(kind, name, parent, x, y, width, height, **more):
            return {"type": kind, "name": name, "parent": parent, "transform": [1, 0, 0, 1, x, y], "width": width, "height": height, **more}

        paint = {"fills": [{"type": "solid"}]}
        size = {"style": {"font_size": 40}}
        nodes = {
            1: {"type": "page", "name": "P", "children": [2]},
            2: box("frame", "01 Slide", 1, 0, 0, 1920, 1080, children=[3, 4, 5, 6, 7, 8]),
            3: box("rectangle", "Artwork", 2, 100, 100, 60, 400, **paint),
            4: box("text", "On art", 2, 90, 200, 800, 50, characters="그림 위의 글", **size),
            5: box("text", "Beside", 2, 500, 200, 800, 50, characters="넓은 상자, 짧은 글", **size),
            6: box("text", "Hidden words", 2, 100, 700, 400, 50, characters="가려진 글", **size),
            7: box("rectangle", "Card", 2, 80, 690, 600, 345, **paint),
            8: box("frame", "슬라이드 바닥글", 2, 120, 1000, 1680, 40, children=[9]),
            9: box("text", "Name", 8, 0, 0, 600, 40, characters="바닥글 글자", style={"font_size": 25}),
        }
        found = "\n".join(module.scan(nodes))
        self.assertIn("covered in '01 Slide': 'Card' lies over '가려진 글' at 100, 700", found)
        self.assertIn("footer in '01 Slide': 'Card' reaches '바닥글 글자'", found)
        self.assertNotIn("그림 위의 글", found)
        self.assertNotIn("넓은 상자", found)

    @unittest.skipUnless(shutil.which("figcraft-cli"), "FigCraft is not installed here")
    def test_pictures_survive_line_breaks_in_a_main_component(self) -> None:
        photos = SKILL / "kit" / "samples" / "photos"
        code = f"""
import sys; sys.path.insert(0, {str(SKILL / "kit")!r})
from figkit import Kit
k = Kit('civic', name='t')
@k.component('줄')
def line(text, photo):
    return k.row(k.text(text, 'body', w='fill'), k.photo(photo, w=90, h=90, radius='md', pad=0), gap=12)
k.screen('01', line('겉은 바삭하고 속은 비어 있는 소금빵이 240개나 나왔습니다 정말로 240개입니다', '{photos}/loaf.jpg'), line('둘', '{photos}/croissant.jpg'), line('셋', '{photos}/baguettes.jpg'))
k.save(sys.argv[1], png=False, foundations=False)
"""
        with tempfile.TemporaryDirectory() as tmp:
            design = Path(tmp) / "t.figcraft"
            subprocess.run([sys.executable, "-c", code, str(design)], check=True, capture_output=True)
            for path in (design, design.with_suffix(".fig")):
                diff = json.loads(subprocess.run(["figcraft-cli", "diff", str(path), str(path), "--json"], capture_output=True, text=True).stdout)
                self.assertEqual(diff["a"]["counts"]["images"], 3, path.name)

    def test_kit_accepts_awkward_input(self) -> None:
        with mock.patch.object(sys, "path", [str(SKILL / "kit"), *sys.path]):
            import core
            import figkit
        with mock.patch.object(core.Core, "_font", return_value=True):
            for brand in ("#fff", "C8102E", (200, 16, 46)):
                self.assertRegex(figkit.Kit("civic", brand=brand).light["brand"], "^#[0-9A-F]{6}$")
            k = figkit.Kit(dict(light=["#fff", (255, 255, 255), "EEE", "111", "#C8102E", "0F766E"], display=("Noto Serif KR", "Black")))
            self.assertEqual(k.light["brand"], "#C8102E")
            self.assertEqual(k.fonts["display"][0], core.SERIF)
            self.assertEqual(k.text(None).text, "")
            texts = lambda n: [c.text for c in core._walk(n) if c.text]
            self.assertIn("1,234,567", texts(k.bars(["가", "나"], [1234567, 3], 353, 180, highlight=0)))
            self.assertEqual([texts(k.donut(v))[-1] for v in (0.72, 72, 1.2, None)], ["72%", "72%", "120%", "0%"])
            self.assertLess(len(texts(k.bars([f"{i}일" for i in range(1, 31)], [1000 + i for i in range(30)], 353, 180))), 20)
            self.assertNotIn("75%", texts(k.stacked([("음수", [-10, 30, 20])], ["a", "b", "c"], ["brand", "art1", "accent"])))
            d = figkit.Deck("civic")
            d.chart("모티프 없이", lambda d, w, h: d.marks(["a", "b"], [1, None], w, h))
            rows = [[f"행 {i}", i] for i in range(20)]
            d.table_slide("긴 표", ["이름", "값"], rows)
            d.team("사람들", [(f"이름 {i}", "일", "소개", i) for i in range(9)])
            self.assertEqual(len(d.slides), 1 + 2 + 3)

    def test_theme_text_is_readable(self) -> None:
        with mock.patch.object(sys, "path", [str(SKILL / "kit"), *sys.path]):
            import core
        for name, theme in core.THEMES.items():
            for mode in ("light", "dark"):
                t = core.tokens(theme[mode], theme["art"])
                pairs = [(text, ground) for text in ("ink", "ink2", "ink3", "brandText", "accentText") for ground in ("canvas", "surface", "sunken")]
                pairs += [("onBrand", "brand"), ("onAccent", "accent"), ("onInverse", "inverse"), ("onBad", "bad"), ("onBrandSoft", "brandSoft"), ("onWarnSoft", "warnSoft"), ("ink2", "brandSoft")]
                for text, ground in pairs:
                    self.assertGreaterEqual(core.contrast(t[text], t[ground]), 4.5, f"{name} {mode}: {text} on {ground}")

    def test_previews_and_samples_named_in_the_skill_exist(self) -> None:
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for name in re.findall(r"`(\w+\.py)`", skill):
            self.assertTrue((SKILL / "kit" / "samples" / name).is_file(), name)
        for image in (SKILL / "references" / "previews").iterdir():
            self.assertLess(image.stat().st_size, 300_000, image.name)
        for name in ("app_bakery", "web_admin", "web_landing", "wireframe", "brand_festival", "deck_pitch", "deck_launch", "deck_brand", "themes", "art", "examples"):
            self.assertTrue((SKILL / "references" / "previews" / f"{name}.jpg").is_file(), name)
        photos = {p.name for p in (SKILL / "kit" / "samples" / "photos").glob("*.jpg")}
        credits = (SKILL / "kit" / "samples" / "photos" / "CREDITS.txt").read_text(encoding="utf-8")
        self.assertEqual(photos, set(re.findall(r"^(\S+\.jpg)", credits, re.M)))

    def test_skill_does_not_pin_an_app_version(self) -> None:
        for doc in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
            self.assertNotRegex(doc.read_text(encoding="utf-8"), r"FigCraft \d+\.\d+|figcraft-cli \d+\.\d+|\b0\.\d{2}\.\d\b", doc.name)


if __name__ == "__main__":
    unittest.main()
