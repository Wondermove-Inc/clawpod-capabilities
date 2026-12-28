import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/notion"
sys.path.insert(0, str(SKILL / "kit"))
import notion_kit as kit  # noqa: E402

PAGE = "44422e71-6de7-807c-ad63-caaeead18395"


def refs(value):
    return re.findall(r"(?<!\$)\$\{([^}.]+)\.", json.dumps(value, ensure_ascii=False))


class NotionSkillTest(unittest.TestCase):
    def test_templates_make_plans_that_only_use_earlier_steps(self):
        templates = sorted((SKILL / "kit/templates").glob("*.py"))
        self.assertEqual(len(templates), 9)
        text = (SKILL / "SKILL.md").read_text()
        for template in templates:
            self.assertIn(f"`{template.name}`", text)
            self.assertTrue((SKILL / f"references/previews/{template.stem}.jpg").is_file(), template.name)
            for extra in ([], ["charts"]):
                with tempfile.TemporaryDirectory() as folder, self.subTest(template.name, extra=extra):
                    out = Path(folder) / "plan.json"
                    subprocess.run([sys.executable, str(template), PAGE, str(out), *extra], check=True, capture_output=True)
                    done = set()
                    for step in json.loads(out.read_text())["steps"]:
                        self.assertLessEqual(set(refs(step)), done, step["name"])
                        done.add(step["name"])
                        if "upload" in step:
                            self.assertTrue(Path(step["upload"]).is_file())

    def test_values_and_text_with_braces(self):
        plan = kit.Plan(f"https://app.notion.com/p/Home-{PAGE.replace('-', '')}?v=1")
        other = plan.database(plan.parent, "고객", None, {"이름": kit.title})
        base = plan.database(plan.parent, "일", "checklist", {"일": kit.title, "종류": kit.select("1:1", "주간:red"), "고객": kit.relation(other, "일")})
        one, = plan.rows(other, [{"이름": "한빛"}])
        plan.rows(base, [{"일": "보기", "종류": "1:1", "고객": one, "본문": "명령은 ${HOME}입니다"}])
        plan.view(other, "고객", show=["일"])
        with tempfile.TemporaryDirectory() as folder:
            steps = json.loads(plan.save(Path(folder) / "p.json").read_text())["steps"]
        self.assertEqual(steps[0]["body"]["parent"]["page_id"], PAGE.replace("-", ""))
        self.assertEqual([o["name"] for o in steps[1]["body"]["initial_data_source"]["properties"]["종류"]["select"]["options"]], ["1:1", "주간"])
        self.assertIn("$${HOME}", steps[3]["body"]["markdown"])
        self.assertEqual(steps[3]["body"]["properties"]["고객"]["relation"], [{"id": "${s3.id}"}])


if __name__ == "__main__":
    unittest.main()
