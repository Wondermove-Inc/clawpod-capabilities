import struct
import unittest
from pathlib import Path

ICONS = Path(__file__).resolve().parents[1] / "icons"
SKILLS = {p.parent.name for p in (ICONS.parent / "skills").glob("*/SKILL.md")}


class SkillIconsTest(unittest.TestCase):
    def test_icons_have_one_size(self):
        for file in ICONS.glob("*.webp"):
            head = file.read_bytes()[:30]
            self.assertEqual((head[:4], head[8:16]), (b"RIFF", b"WEBPVP8 "), file.name)
            self.assertEqual(struct.unpack("<HH", head[26:30]), (512, 512), file.name)

    def test_icons_belong_to_skills(self):
        icons = {file.stem for file in ICONS.glob("*.webp")}
        self.assertLessEqual(icons, SKILLS)
        # A new skill may come before its icon: the library shows the neutral one.
        for skill in sorted(SKILLS - icons):
            print(f"note: no icon yet for {skill} (icons/README.md)")


if __name__ == "__main__":
    unittest.main()
