import json
import struct
import unittest
from pathlib import Path

ICONS = Path(__file__).resolve().parents[1] / "icons"
CATALOG = json.loads((ICONS / "catalog.json").read_text())
SKILLS = {p.parent.name for p in (ICONS.parent / "skills").glob("*/SKILL.md")}


class SkillIconsTest(unittest.TestCase):
    def test_icons_have_one_size(self):
        for file in ICONS.glob("*.webp"):
            head = file.read_bytes()[:30]
            self.assertEqual((head[:4], head[8:16]), (b"RIFF", b"WEBPVP8 "), file.name)
            self.assertEqual(struct.unpack("<HH", head[26:30]), (512, 512), file.name)

    def test_catalog_entries_are_complete(self):
        categories = {c["id"] for c in CATALOG["categories"]}
        for skill, entry in CATALOG["skills"].items():
            self.assertIn(entry["category"], categories, skill)
            for words in (entry["name"], entry["summary"]):
                self.assertTrue(words["en"] and words["ko"], skill)
            self.assertTrue((ICONS / f"{skill}.webp").is_file(), skill)

    def test_icons_belong_to_skills(self):
        self.assertLessEqual(set(CATALOG["skills"]), SKILLS)
        # A new skill may come before its icon: the library shows the neutral one.
        for skill in sorted(SKILLS - set(CATALOG["skills"])):
            print(f"note: no icon yet for {skill} (icons/README.md)")


if __name__ == "__main__":
    unittest.main()
