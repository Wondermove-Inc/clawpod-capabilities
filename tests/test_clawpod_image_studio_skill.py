"""The image-studio skill is documentation an agent copies commands from: keep every command readable and every pointer alive."""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "clawpod-image-studio"
PAGES = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]


class ImageStudioSkillTests(unittest.TestCase):
    def test_photocraft_parameters_are_json(self) -> None:
        found = 0
        for page in PAGES:
            for block in re.findall(r"```bash\n(.*?)```", page.read_text(encoding="utf-8"), re.S):
                for quoted in re.findall(r"(?:--params|--new|echo) '([\[{].*?)'", block):
                    json.loads(quoted)
                    found += 1
        self.assertGreater(found, 30)

    def test_referenced_pages_exist_and_are_reachable(self) -> None:
        skill = PAGES[0].read_text(encoding="utf-8")
        named = set(re.findall(r"references/([\w-]+\.md)", skill))
        self.assertEqual(named, {page.name for page in PAGES[1:]})
        texts = {page.name: page.read_text(encoding="utf-8") for page in PAGES[1:]}
        pointers = 0
        for text in texts.values():
            for name in re.findall(r"`([\w-]+\.md)`", text):
                self.assertIn(name, {*texts, "project.md", "prompts.md"})
            for name, title in re.findall(r'`([\w-]+\.md)`, "([^"]+)"', text):
                headings = re.findall(r"^## (.+)$|^\*\*([^*]+)\*\*", texts[name], re.M)
                self.assertTrue(any((a or b).startswith(title) for a, b in headings), f"{name}: {title}")
                pointers += 1
        self.assertGreater(pointers, 8)

    def test_example_prompts_keep_the_length_the_page_names(self) -> None:
        for name in ("food-and-products.md", "people-and-places.md", "choose-and-match.md"):
            for prompt in re.findall(r"^> (.+)$", (SKILL / "references" / name).read_text(encoding="utf-8"), re.M):
                self.assertTrue(75 <= len(prompt.split()) <= 150, f"{name}: {len(prompt.split())} words: {prompt[:60]}")

    def test_previews_are_small_and_have_a_source(self) -> None:
        previews = SKILL / "references" / "previews"
        named = set(re.findall(r"previews/([\w-]+\.jpg)", "".join(page.read_text(encoding="utf-8") for page in PAGES)))
        self.assertEqual(named, {picture.name for picture in previews.glob("*.jpg")})
        for picture in previews.glob("*.jpg"):
            self.assertLess(picture.stat().st_size, 300_000, picture.name)
        self.assertIn("CC0", (previews / "SOURCES.md").read_text(encoding="utf-8"))


@unittest.skipUnless(importlib.util.find_spec("numpy"), "needs numpy")
class DevelopTests(unittest.TestCase):
    """The photo script on made-up pixels: no ImageMagick, no files."""

    @classmethod
    def setUpClass(cls) -> None:
        import numpy

        cls.np = numpy
        spec = importlib.util.spec_from_file_location("develop", SKILL / "scripts" / "develop.py")
        cls.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.tool)

    def options(self, **changed: float) -> types.SimpleNamespace:
        names = ("exposure", "shadows", "highlights", "contrast", "stretch", "warmth", "tint", "vibrance")
        return types.SimpleNamespace(**{**dict.fromkeys(names, 0.0), "strength": 100.0, **changed})

    def photo(self, light: tuple[float, float, float]) -> object:
        """Left half a white wall, right half dark wood, bottom strip a burnt-out window, all under one coloured light."""
        picture = self.np.empty((400, 600, 3))
        picture[:, :300] = 190
        picture[:, 300:] = (90, 60, 40)
        picture = picture * light
        picture[360:] = 255
        return picture.round().astype(self.np.uint8)

    def test_a_white_spot_becomes_neutral_and_a_white_window_stays_white(self) -> None:
        out = self.tool.develop("a", self.photo((1.1, 1.0, 0.75)), (20.0, 40.0), self.options())
        wall = out[150, 100].astype(int)
        self.assertLessEqual(wall.max() - wall.min(), 2)
        self.assertGreaterEqual(out[390, 100].min(), 254)

    def test_a_coloured_spot_is_not_taken_for_white(self) -> None:
        picture = self.photo((1, 1, 1))
        picture[:200, :100] = (200, 20, 40)
        out = self.tool.develop("a", picture, (5.0, 10.0), self.options())
        self.assertLessEqual(self.np.abs(out.astype(int) - picture).max(), 2)

    COLOURS = {"white": (225, 225, 225), "grey": (128, 128, 128), "dark skin": (141, 85, 36), "light skin": (224, 172, 145), "red": (230, 0, 18), "yellow": (254, 229, 0)}

    def bars(self, light: object = 1.0) -> object:
        """Stripes of the colours above under a light of this strength or colour."""
        picture = self.np.zeros((200, 600, 3), self.np.uint8)
        for i, colour in enumerate(self.COLOURS.values()):
            picture[:, i * 100:(i + 1) * 100] = colour
        seen = self.tool.encode(self.tool.linear(picture / self.np.float32(255)) * self.np.array(light, self.np.float32))
        return (seen * 255 + 0.5).astype(self.np.uint8)

    def everywhere(self, view: object) -> object:
        return self.np.ones(view.shape[:2], bool)

    def test_brighter_never_burns_out_and_keeps_the_order(self) -> None:
        ramp = self.np.repeat(self.np.linspace(0, 250, 600).round().astype(self.np.uint8)[None, :, None], 400, 0).repeat(3, 2)
        out = self.tool.develop("a", ramp, None, self.options(exposure=1.5, contrast=30))[200, :, 1].astype(int)
        self.assertTrue((self.np.diff(out) >= 0).all())
        self.assertLess(out[-1], 255)
        self.assertGreater(out[150], int(ramp[200, 150, 1]) + 20)

    def test_nothing_asked_changes_nothing(self) -> None:
        picture = self.bars()
        self.assertLessEqual(self.np.abs(self.tool.develop("a", picture, None, self.options()).astype(int) - picture).max(), 1)

    def test_brighter_keeps_pure_colours(self) -> None:
        out = self.tool.develop("a", self.bars(), None, self.options(exposure=0.6, shadows=50, contrast=30))[100].astype(int)
        self.assertLess(out[450][1:].max(), 25)  # red
        self.assertLess(out[550][2], 5)  # yellow
        self.assertLessEqual(abs(out[550][1] - 229), 6)

    def test_match_undoes_another_light_on_grey_and_skin_too(self) -> None:
        picture = self.bars()
        view = self.tool.small(picture)
        hero = self.tool.measure("hero", view, (8.0, 50.0), self.everywhere(view))
        for light in (2 ** -0.32, 0.5, 2 ** 0.25, (0.7, 0.56, 0.35)):
            out = self.tool.develop("b", self.bars(light), (8.0, 50.0), self.options(), hero)
            for i, name in enumerate(self.COLOURS):
                if name == "yellow" and light == 2 ** 0.25:  # burnt out before it got here
                    continue
                off = self.np.abs(out[100, i * 100 + 50].astype(int) - picture[100, i * 100 + 50]).max()
                self.assertLessEqual(off, 12 if name == "yellow" else 5, f"{name} under {light}")

    def test_flat_and_tiny_pictures(self) -> None:
        for size, value in (((300, 400), 255), ((300, 400), 0), ((1, 1), 90), ((3, 5000), 90)):
            picture = self.np.full((*size, 3), value, self.np.uint8)
            view = self.tool.small(self.bars())
            hero = self.tool.measure("hero", view, None, self.everywhere(view))
            for spot in (None, (50.0, 50.0)):
                for other in (None, hero):
                    out = self.tool.develop("a", picture, spot, self.options(exposure=1, shadows=50, stretch=80), other)
                    self.assertEqual(out.shape, picture.shape)

    @unittest.skipUnless(shutil.which("convert"), "needs ImageMagick")
    def test_files_comments_transparency_and_names(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            develop = [sys.executable, str(SKILL / "scripts" / "develop.py")]
            (folder / "b").mkdir()
            for target in ("a.png", "b/a.png"):
                subprocess.run(["convert", "-size", "60x40", "gradient:red-blue", "-set", "comment", "one\n# two", str(folder / target)], check=True)
            before = (folder / "a.png").read_bytes()
            for out in ("a.png", ".", "matched"):
                subprocess.run([*develop, "a.png", *(["b/a.png"] if out == "matched" else []), "--exposure", "1", "--out", out], cwd=folder, check=True, capture_output=True)
            self.assertEqual((folder / "a.png").read_bytes(), before)
            self.assertEqual({str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file()}, {"a.png", "b/a.png", "a-2.png", "a.jpg", "matched/a.jpg", "matched/a-2.jpg"})
            subprocess.run(["convert", "-size", "60x40", "xc:none", "-fill", "red", "-draw", "rectangle 20,10 40,30", str(folder / "cut.png")], check=True)
            subprocess.run([*develop, "cut.png", "--out", "cut"], cwd=folder, check=True, capture_output=True)
            corner = subprocess.run(["convert", str(folder / "cut" / "cut.png"), "-format", "%[fx:p{2,2}.a] %[fx:p{30,20}.a]", "info:"], capture_output=True, text=True).stdout
            self.assertEqual(corner, "0 1")
            for photo in ("nope.jpg", "a.png@50", "a.png@-3,5", "a.png@1.2.3,4", "a.png@150,5"):
                answer = subprocess.run([*develop, photo, "--out", "z.jpg"], cwd=folder, capture_output=True, text=True)
                self.assertNotIn("Traceback", answer.stderr)
                self.assertRegex(answer.stderr, "no such file|percent")

    def test_spots_are_percent(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            photo = f"{folder}/a b@2x.jpg"
            Path(photo).touch()
            self.assertEqual(self.tool.spotted(f"{photo}@41,63.5"), (photo, (41.0, 63.5)))
            self.assertEqual(self.tool.spotted(photo), (photo, None))
            with self.assertRaises(SystemExit):
                self.tool.spotted(f"{photo}@1510,820")


if __name__ == "__main__":
    unittest.main()
