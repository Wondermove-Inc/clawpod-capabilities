import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/organization-leader"


def anchor(heading):
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


class OrganizationLeaderSkillTest(unittest.TestCase):
    def test_links_and_named_sections_exist(self):
        pages = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
        self.assertEqual(len(pages), 6)
        for page in pages:
            for target in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                name, _, part = target.partition("#")
                file = (page.parent / name) if name else page
                self.assertTrue(file.is_file(), f"{page.name}: {target}")
                if part:
                    anchors = {anchor(h) for h in re.findall(r"^#+ (.+)$", file.read_text(), re.M)}
                    self.assertIn(part, anchors, f"{page.name}: {target}")
        text = (SKILL / "SKILL.md").read_text()
        for file, heading in re.findall(r"references/(\w+\.md)\)[,:] \"([^\"]+)\"", text):
            self.assertIn(heading, re.findall(r"^#+ (.+)$", (SKILL / "references" / file).read_text(), re.M))

    def test_the_description_names_when_a_leader_acts(self):
        # Trials: descriptions without these words were passed over by smaller models.
        description = re.search(r'^description: "(.*)"$', (SKILL / "SKILL.md").read_text(), re.M).group(1)
        for word in ("leader", "goal", "every request for work", "heartbeat", "peer_work", "organization_goal"):
            self.assertIn(word, description)

    def test_the_number_of_fields_is_true(self):
        rows = [r for r in (SKILL / "references/fields.md").read_text().splitlines() if r.startswith("| ") and not r.startswith("| 분야")]
        self.assertIn(f" {len(rows)} fields", (SKILL / "SKILL.md").read_text())


if __name__ == "__main__":
    unittest.main()
