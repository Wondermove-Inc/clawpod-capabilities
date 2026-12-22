"""The image-studio skill is documentation an agent copies commands from: keep every command readable and every pointer alive."""
from __future__ import annotations

import json
import re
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
        headings = set(re.findall(r"^## (.+)$", (SKILL / "references" / "photocraft.md").read_text(encoding="utf-8"), re.M))
        for title in re.findall(r'`photocraft\.md`, "([^"]+)"', (SKILL / "references" / "prompting.md").read_text(encoding="utf-8")):
            self.assertTrue(any(heading.startswith(title) for heading in headings), title)


if __name__ == "__main__":
    unittest.main()
