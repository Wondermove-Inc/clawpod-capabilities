import json
import shutil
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

    def test_seeded_misread_digit_is_reported_without_blocking(self):
        spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        spec["rows"][2][3] = "96,450"  # 98,450 misread
        p, out = run(spec)
        self.assertEqual(p.returncode, 0)
        self.assertIn("9행 합계 D열 759,780: 바로 위(또는 아래) 본문 행 묶음의 합과 맞지 않음", p.stdout)
        self.assertIn("E = C - D", p.stdout)
        self.assertTrue(out.exists())

    def test_crosscheck_that_cannot_run_is_reported(self):
        p, _ = run(json.loads(EXAMPLE.read_text(encoding="utf-8")), "--image", "photo.png", env={"PATH": "/nonexistent"})
        self.assertEqual(p.returncode, 0)
        self.assertIn("tesseract가 없어", p.stdout)

    def test_each_subtotal_is_checked_against_its_own_section(self):
        rows = [["권역", "지점", "실적"], [{"text": "수도권", "rowspan": 3}, "강남", "100"], ["판교", "50"], ["소계", "140"],
                [{"text": "영남", "rowspan": 2}, "부산", "30"], ["소계", "30"], [{"text": "합계", "colspan": 2}, "180"]]
        p, _ = run({"rows": rows, "checks": [{"sum": ["C"]}]})
        self.assertEqual(p.returncode, 0)
        self.assertIn("4행 소계 C열 140: 바로 위", p.stdout)
        self.assertNotIn("7행 합계", p.stdout)  # grand total = all body rows (180), correct
        rows[3][1] = "150"
        p, _ = run({"rows": rows, "checks": [{"sum": ["C"]}]})
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("검산 3건: 모두 일치", p.stdout)

    def test_correct_total_layouts_all_pass(self):
        layouts = {  # (rows of [label, amount]) — every one is arithmetically correct
            "section totals then 총계": [["가", "10"], ["나", "20"], ["합계", "30"], ["다", "5"], ["라", "7"], ["합계", "12"], ["총계", "42"]],
            "합계, 부가세, 총계 (VAT 포함)": [["의자", "100"], ["책상", "200"], ["합계", "300"], ["부가세", "30"], ["총계 (VAT 포함)", "330"]],
            "소계 소계 계": [["a1", "10"], ["a2", "20"], ["소계", "30"], ["b1", "5"], ["b2", "7"], ["소계", "12"], ["계", "42"]],
            "three levels": [["a1", "1"], ["a2", "2"], ["소계", "3"], ["a3", "4"], ["소계", "4"], ["합계", "7"], ["b1", "10"], ["소계", "10"], ["합계", "10"], ["총계", "17"]],
            "합계 first": [["합계", "600"], ["서울", "300"], ["부산", "200"], ["대구", "100"]],
            "계 first": [["계", "600"], ["서울", "300"], ["부산", "200"], ["대구", "100"]],
            "single-row group": [["a1", "10"], ["a2", "20"], ["소계", "30"], ["b1", "5"], ["c1", "1"], ["c2", "2"], ["소계", "3"], ["합계", "38"]],
            "discount and VAT": [["의자", "100"], ["책상", "200"], ["소계", "300"], ["할인", "-30"], ["부가세(10%)", "27"], ["합계 (VAT 포함)", "297"]],
        }
        for name, body in layouts.items():
            p, _ = run({"rows": [["항목", "금액"]] + body, "checks": [{"sum": ["B"]}]})
            self.assertEqual(p.returncode, 0, f"{name}: {p.stdout}")

    def test_quote_style_subtotal_then_vat_then_total(self):
        rows = [["품명", "금액"], ["의자", "100"], ["책상", "200"], ["소계", "290"], ["부가세(10%)", "30"], ["합계 (VAT 포함)", "330"]]
        p, _ = run({"rows": rows, "checks": [{"sum": ["B"]}]})
        self.assertEqual(p.returncode, 0)
        self.assertIn("4행 소계 B열 290", p.stdout)
        self.assertNotIn("6행 합계", p.stdout)

    def test_division_by_zero_and_malformed_check_fail(self):
        p, _ = run({"rows": [["항목", "분모", "분자", "비율"], ["a", "0", "5", "50.0%"]], "checks": [{"each": "D = C / B * 100"}]})
        self.assertEqual(p.returncode, 0)
        self.assertIn("0으로 나눔", p.stdout)
        p, _ = run({"rows": [["항목", "금액"], ["a", "10"], ["합계", "10"]], "checks": [{"each": "B == 10"}]})
        self.assertEqual(p.returncode, 0)
        self.assertIn("checks 형식 오류", p.stdout)

    def test_unreadable_image_fails(self):
        if not shutil.which("tesseract"):
            self.skipTest("tesseract not installed")
        p, _ = run(json.loads(EXAMPLE.read_text(encoding="utf-8")), "--image", "/nonexistent.jpg")
        self.assertEqual(p.returncode, 0)
        self.assertIn("읽지 못했습니다", p.stdout)

    def test_serial_column_centred_when_label_spans_from_column_a(self):
        rows = [["No", "품명", "금액"], ["1", "의자", "10"], ["2", "책상", "20"], [{"text": "부가세", "colspan": 2}, "3"], [{"text": "합계", "colspan": 2}, "33"]]
        p, out = run({"rows": rows})
        xml = zipfile.ZipFile(out).read("word/document.xml").decode()
        cell = xml[xml.index(">2<") - 400:xml.index(">2<")]
        self.assertIn('<w:jc w:val="center"/>', cell)
        self.assertLess(xml.index("<w:tblBorders>"), xml.index("<w:tblLayout"))

    def test_missing_cell_is_reported_by_position(self):
        p, _ = run({"rows": [["a", "b"], ["1"]]})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("행 2의 B열", p.stderr)


if __name__ == "__main__":
    unittest.main()
