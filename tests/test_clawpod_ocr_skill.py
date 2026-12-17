import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/clawpod-ocr"
SCRIPT = SKILL / "scripts/table_to_docx.py"
EXAMPLE = SKILL / "examples/budget-merged-header.json"


def run(spec, *extra, env=None):
    tmp = Path(tempfile.mkdtemp())
    src, out = tmp / "t.json", tmp / "t.docx"
    src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run([sys.executable, str(SCRIPT), str(src), str(out), *extra], capture_output=True, text=True, env=env)
    return p, out


class TableToDocxTests(unittest.TestCase):
    def test_example_builds_native_merged_table_and_checks_pass(self):
        p, out = run(json.loads(EXAMPLE.read_text(encoding="utf-8")))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("검산 17건: 모두 일치", p.stdout)
        xml = zipfile.ZipFile(out).read("word/document.xml").decode()
        self.assertEqual(xml.count("<w:tblHeader/>"), 2)
        self.assertEqual(xml.count('<w:vMerge w:val="restart"/>'), 4)
        self.assertIn('<w:gridSpan w:val="3"/>', xml)
        self.assertIn('w:eastAsia="Malgun Gothic"', xml)
        cell = xml[xml.index(">98,450<") - 400:xml.index(">98,450<")]
        self.assertIn('<w:jc w:val="right"/>', cell)

    def test_seeded_misread_digit_fails_arithmetic(self):
        spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        spec["rows"][2][3] = "96,450"  # 98,450 misread
        p, out = run(spec)
        self.assertEqual(p.returncode, 1)
        self.assertIn("D열 합계 759,780", p.stdout)
        self.assertIn("E = C - D", p.stdout)
        self.assertTrue(out.exists())

    def test_crosscheck_that_cannot_run_fails_loudly(self):
        p, _ = run(json.loads(EXAMPLE.read_text(encoding="utf-8")), "--image", "photo.png", env={"PATH": "/nonexistent"})
        self.assertEqual(p.returncode, 1)
        self.assertIn("tesseract가 없어", p.stdout)

    def test_missing_cell_is_reported_by_position(self):
        p, _ = run({"rows": [["a", "b"], ["1"]]})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("행 2의 B열", p.stderr)


if __name__ == "__main__":
    unittest.main()
