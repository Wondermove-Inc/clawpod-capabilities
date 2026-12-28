import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/atlassian"
sys.path.insert(0, str(SKILL / "kit"))
import atlassian_kit as kit  # noqa: E402

TEXT = """## 제목

글 **굵게** `a*b` {green:완료} {2027-01-12} [링크](https://a.b/c) @[김민수](acc-1)

- 하나
  - 안쪽
- 둘

1. 처음
2. 다음

- [ ] 할 일
- [x] 끝

| 가 | 나 |
| --- | --- |
| 1 | {red:위험} |

:::info
상자

:::details 더 보기
글
:::
:::

:::columns 60.0 40.0
왼쪽
+++
오른쪽
:::

```bash
echo ${HOME} | cat
```

> 말"""


class AtlassianSkillTest(unittest.TestCase):
    def test_markdown_goes_there_and_back(self):
        self.assertEqual(kit.read(kit.adf(TEXT)), TEXT)
        self.assertEqual(kit.read(json.dumps(kit.adf(TEXT))), TEXT)

    def test_no_text_is_lost(self):
        for markdown, parts in (
            (":::info 결론은 12일 :::\n\n다음", ("결론은 12일\n:::", "다음")), (":::warning 주의\n둘째\n:::", ("주의", "둘째")),
            ("| 가 | 나 |\n|---|---|\n| `a | b` | 2 | 셋 |\n|  | 빈칸 |  |", ("`a \\| b`", "셋", "빈칸")), (":::columns 50 50\n하나\n+++\n둘\n+++\n셋\n:::", ("하나", "둘", "셋")),
            ("- [ ] 배포\n  - 세부\n- [ ] 다음", ("배포", "세부", "다음")), (":::details 코드\n```\n:::\n```\n글\n:::", ("```text\n:::\n```", "글")), ("## 제목\r\n글\r\n", ("## 제목", "글")),
        ):
            back = kit.read(kit.adf(markdown))
            for part in parts:
                self.assertIn(part, back)
        tasks = kit.adf("- [ ] 배포\n  - 세부")["content"][0]
        self.assertEqual({x["type"] for x in tasks["content"]}, {"taskItem"})
        self.assertIn("결정", kit.read({"content": [{"type": "decisionList", "content": [{"type": "decisionItem", "content": [{"type": "text", "text": "결정"}]}]}]}))

    def test_the_same_text_gives_the_same_document(self):
        self.assertEqual(kit.adf(TEXT), kit.adf(TEXT))

    def test_changes_reach_split_text_and_inner_headings(self):
        doc = kit.adf("비율은 2.**1%** 입니다\n\n:::columns\n## 안쪽\n옛 글\n+++\n오른쪽\n:::")
        self.assertEqual((kit.replace(doc, "2.1%", "1.9%"), kit.replace(doc, "없는 말", "x")), (1, 0))
        kit.section(doc, "안쪽", "새 글")
        self.assertEqual(kit.read(doc), "비율은 1.9% 입니다\n\n:::columns 50.0 50.0\n## 안쪽\n\n새 글\n+++\n오른쪽\n:::")

    def test_a_part_changes_and_the_rest_stays(self):
        doc = kit.adf("## 숫자\n2.1%\n\n## 도움\n없음\n\n### 안쪽\n글\n\n## 끝\n그대로")
        self.assertEqual(kit.replace(doc, "2.1%", "1.9%"), 1)
        kit.section(doc, "도움", ":::success\n끝났습니다\n:::")
        self.assertEqual(kit.read(doc), "## 숫자\n\n1.9%\n\n## 도움\n\n:::success\n끝났습니다\n:::\n\n## 끝\n\n그대로")

    def test_templates_make_plans(self):
        text = (SKILL / "SKILL.md").read_text()
        pages = sorted((SKILL / "kit/templates/confluence").glob("*.md"))
        for page in pages:
            self.assertIn(f"`{page.name}`", text)
            self.assertTrue((SKILL / f"references/previews/{page.stem}.jpg").is_file(), page.name)
        with tempfile.TemporaryDirectory() as folder:
            run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
            tool, out = SKILL / "kit/atlassian_kit.py", Path(folder) / "plan.json"
            run(tool, *pages, "--space", "1", "--under-first", "-o", out)
            made = [s for s in json.loads(out.read_text())["steps"] if s["path"] == "/wiki/api/v2/pages"]
            self.assertEqual(len(made), len(pages))
            self.assertEqual({s["body"].get("parentId") for s in made[1:]}, {"${s1.id}"})
            json.loads(made[0]["body"]["body"]["value"])
            run(tool, *sorted((SKILL / "kit/templates/jira").glob("*.md")), "--project", "OPS", "-o", out)
            self.assertTrue(all(s["body"]["fields"]["description"]["type"] == "doc" for s in json.loads(out.read_text())["steps"]))
            run(SKILL / "kit/templates/sprint.py", "OPS", "7", out, "Epic", "Story", "Task", "--points")
            done = set()
            for step in json.loads(out.read_text())["steps"]:
                self.assertLessEqual(set(re.findall(r"(?<!\$)\$\{([^}.]+)\.", json.dumps(step))), done)
                done.add(step["name"])

    def test_braces_in_the_text_stay_text(self):
        plan = kit.Plan()
        plan.issue("OPS", "Task", "변수", "```\n${HOME}\n```")
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn("$${HOME}", plan.save(Path(folder) / "p.json").read_text())


if __name__ == "__main__":
    unittest.main()
