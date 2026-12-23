import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SKILL = Path(__file__).resolve().parents[1] / "skills/clawpod-ocr"
SCRIPT = SKILL / "scripts/table_to_docx.py"
EXAMPLE = SKILL / "examples/budget-merged-header.json"


def run(spec):
    tmp = Path(tempfile.mkdtemp())
    src, out = tmp / "t.json", tmp / "t.docx"
    src.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run([sys.executable, str(SCRIPT), str(src), str(out)], capture_output=True, text=True)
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


def modules():
    """The scripts without their picture libraries, which only setup.sh installs."""
    sys.path.insert(0, str(SKILL / "scripts"))
    blank = {n: mock.MagicMock() for n in ("cv2", "numpy", "rapidocr") if importlib.util.find_spec(n) is None}
    with mock.patch.dict(sys.modules, blank):
        import expense, ocr, reading, searchpdf, sheets
    return expense, ocr, reading, searchpdf, sheets


def ledger(rows, second=None):
    """A list as sheets.lists() returns it, and its line records."""
    second, lines, out = second or {}, {}, []
    for r, cells in enumerate(rows[1:], 1):
        row = []
        for c, t in enumerate(cells):
            i = f"1-{r}{c}"
            lines[i] = dict(id=i, text=t, words=[[t, 0, 1]], score=.99, second=second.get((r, c), t), why="숫자가 엔진마다 다름" if (r, c) in second else None)
            row.append(dict(text=t, ids=[i] if t else [], box=None))
        out.append(dict(page=1, line=r, cells=row, total="sum" if cells[0] in ("합계", "쪽 계") else ""))
    return dict(head=rows[0], rows=out), lines


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expense, cls.ocr, cls.reading, cls.searchpdf, cls.sheets = modules()

    ROWS = [["품명", "수량", "단가", "금액"], ["의자", "2", "1,500", "3,000"], ["책상", "3", "20,000", "60,000"], ["선반", "4", "7,000", "28,000"], ["반품", "-1", "1,500", "-1,500"], ["합계", "", "", "89,500"]]

    def test_arithmetic_replaces_only_what_is_no_number(self):
        rows = [list(r) for r in self.ROWS]
        rows[2][3] = "6O,OOO"
        g, lines = ledger(rows, {(2, 3): "60,000"})
        self.sheets.reckon(g, lines.get)
        self.assertEqual((lines["1-23"]["text"], lines["1-23"]["first"], lines["1-23"]["by"], lines["1-23"]["why"]), ("60,000", "6O,OOO", "검산", None))
        self.assertIn("수량 × 단가 = 금액", g["formulas"])

    def test_a_proper_number_stays_and_both_readings_are_shown(self):
        rows = [list(r) for r in self.ROWS]
        rows[2][3] = "80,000"  # perhaps the original is wrong: that is for a person to see
        g, lines = ledger(rows, {(2, 3): "60,000"})
        self.sheets.reckon(g, lines.get)
        self.assertEqual(lines["1-23"]["text"], "80,000")
        self.assertIn("다른 읽기 60,000이면 계산이 맞음", lines["1-23"]["why"])

    def test_running_balance_with_empty_columns(self):
        rows = [["일자", "출금", "입금", "잔액"], ["1", "", "", "100,000"], ["2", "30,000", "", "70,000"], ["3", "", "50,000", "120,000"], ["4", "20,000", "", "100,000"], ["5", "5,000", "", "96,000"], ["6", "6,000", "", "90,000"]]
        g, lines = ledger(rows)
        self.sheets.reckon(g, lines.get)
        self.assertIn("앞 잔액 − 출금 + 입금", g["formulas"])
        self.assertIn("계산 95,000, 적힌 값 96,000", next(l["why"] for l in lines.values() if l["why"]))

    def test_whole_numbers_must_fit_exactly(self):
        rows = [["품목", "전월", "입고", "출고", "현재고"], ["가", "500", "338", "0", "838"], ["나", "100", "20", "30", "90"], ["다", "70", "10", "5", "75"], ["합계", "670", "368", "35", "1,004"]]
        g, lines = ledger(rows)
        lines["1-14"].update(second="839", third="839", apart=[["838", "839"]], why="숫자·코드를 다르게 읽음")
        self.sheets.reckon(g, lines.get)
        self.assertTrue(lines["1-14"]["why"])  # two engines say 839, and the total is 1 more than the parts

    def test_dot_matrix_commas_come_back(self):
        rows = [["품명", "금액"], ["가", "27.500"], ["나", "1,250"], ["다", "13,600"], ["라", "8800"], ["마", "61,000"]]
        g, lines = ledger(rows)
        self.sheets.regroup(g, lines.get)
        self.assertEqual([r["cells"][1]["text"] for r in g["rows"]], ["27,500", "1,250", "13,600", "8,800", "61,000"])

    def test_a_wrong_number_is_marked_and_never_replaced_by_the_expected_one(self):
        rows = [list(r) for r in self.ROWS]
        rows[2][3] = "80,000"  # both engines read it so
        g, lines = ledger(rows)
        self.sheets.reckon(g, lines.get)
        self.assertEqual(lines["1-23"]["text"], "80,000")
        self.assertTrue(any("계산이 안 맞음" in (l["why"] or "") for l in lines.values()))

    def test_confirmed_by_eye_stays_and_the_original_is_reported(self):
        rows = [list(r) for r in self.ROWS]
        rows[5][3] = "99,500"
        g, lines = ledger(rows)
        lines["1-53"]["by"] = "눈"
        notes = self.sheets.reckon(g, lines.get)
        self.assertEqual((lines["1-53"]["text"], lines["1-53"]["why"]), ("99,500", None))
        self.assertTrue(any("원본의 합계가 더한 값 89,500과 다름" in n for n in notes), notes)

    def test_receipt_notes_are_notes(self):
        e = self.expense
        self.assertTrue(e.tax_id("120-85-33175"))
        self.assertFalse(e.tax_id("120-85-33176"))
        r = dict(쪽=1, 가맹점="달빛김밥", 사업자번호="120-85-33175", 일시="2026-12-11 12:34", 항목=[dict(품명="김밥", 수량=2, 단가=4500, 금액=9000), dict(품명="할인", 수량=None, 단가=None, 금액=-1500)], 공급가액=6818, 부가세=682, 면세=None, 합계=7500, 승인번호="48210963")
        self.assertEqual(e.check(r), [])
        self.assertIn("합계는 7,600원", " ".join(e.check({**r, "합계": 7600})))
        self.assertIn("비어 있음: 가맹점", e.check({**r, "가맹점": None})[0])

    def test_the_same_receipt_twice_is_kept_but_not_counted(self):
        r = dict(쪽=1, 가맹점="달빛김밥", 일시="2026-12-11 12:34", 합계=7500, 승인번호="48210963")
        other = {**r, "쪽": 3, "승인번호": "48210999"}  # same shop, minute and amount, but its own approval number
        R = [r, {**r, "쪽": 2}, other]
        self.assertEqual(self.expense.used(R), [True, False, True])
        self.assertEqual(self.expense.totals(R)["total"], 15000)
        self.assertTrue(any("영수증 2(2쪽)은 영수증 1(1쪽)과 가게·시각·승인번호·금액이 같아" in n for n in self.expense.notes(R)))

        self.assertEqual(self.expense.used([r, {**r, "쪽": 2, "포함": True}]), [True, True])

    def test_receipt_draft(self):
        def page(rows):
            L = []
            for i, r in enumerate(rows):
                for x, t in r:
                    L.append(dict(id=f"1-{len(L) + 1}", text=t, box=[[x, i * 40], [x + 12 * len(t), i * 40], [x + 12 * len(t), i * 40 + 26], [x, i * 40 + 26]]))
            return [[l for l in L if l["box"][0][1] == i * 40] for i in range(len(rows))]
        rows = [[(0, "올리브영 강남타운점")], [(0, "상품명"), (300, "수량"), (400, "단가"), (500, "금액")], [(0, "선크림"), (300, "1"), (400, "23,000"), (500, "23,000")], [(0, "마스크팩"), (300, "2"), (400, "9,900"), (500, "19,800")],
                [(0, "멤버십 포인트사용"), (300, "1"), (400, "-4,800"), (500, "-4,800")], [(0, "합계"), (500, "38,000")], [(0, "신용카드(삼성)"), (500, "30,000")], [(0, "현금"), (500, "8,000")], [(0, "승인번호"), (400, "M7702918")], [(0, "2026-12-01 20:17")]]
        d = self.expense.draft(page(rows), 1)
        self.assertEqual((d["가맹점"], d["일시"], d["합계"], d["결제"], d["승인번호"]), ("올리브영 강남타운점", "2026-12-01 20:17", 38000, "삼성카드 30,000 + 현금 8,000", "M7702918"))
        self.assertEqual([(x["수량"], x["금액"]) for x in d["항목"]], [(1, 23000), (2, 19800), (1, -4800)])
        self.assertEqual(self.expense.check({**d, "사업자번호": None}), [])
        self.assertEqual(self.expense.when("1988.03.02"), "1988-03-02")
        self.assertEqual(self.expense.when("11.10.2026 14:22 Kasse 3"), "2026-10-11 14:22")
        self.assertEqual([self.expense.amount(t) for t in ("-3,000", "¥3,487", "€ 1.234,50")], [-3000, 3487, 1234.5])
        self.assertEqual(self.expense.MONEY.findall("-   10,364"), ["10,364"])
        L = lambda *t: [dict(text=x, second="", third="") for x in t]
        self.assertEqual(self.expense.currency(L("합계 116,050", "부가세 10,550"))[0], "KRW")
        self.assertEqual(self.expense.currency(L("Lawson 博多駅前", "¥168", "¥3,487"))[0], "JPY")
        self.assertIsNone(self.expense.currency(L("영수증", "커피", "¥3,487"))[0])  # yen or yuan: asked, never taken for won
        self.assertIsNone(self.expense.currency(L("Kafe Zlota", "Suma 34,50", "zl 34,50"))[0])
        self.assertEqual(self.expense.currency(L("SUMME EUR 34.25", "VISA"))[0], "EUR")
        self.assertEqual(self.expense.totals([dict(d, 통화=None, 승인번호="1"), d])["total"], 38000)
        usd = self.expense.draft(page([[(0, "Lobby Cafe")], [(0, "Item"), (300, "Qty"), (400, "금액")], [(0, "Americano"), (300, "2"), (400, "$11.00")], [(0, "합계"), (400, "$11.00")]]), 1)
        self.assertEqual((usd["통화"], usd["합계"]), ("USD", 11.0))
        self.assertEqual(self.expense.totals([d, usd])["total"], 38000)

    def test_doubts(self):
        line = lambda text, second, **k: dict(dict(text=text, second=second, score=.99, weak=[], missing=0, third="", apart=[], steady=None, faint=[]), **k)
        why = self.reading.doubt
        self.assertIsNone(why(line("합계 1,470", "합계 1,470")))
        for l in (line("5107-****-****-2291", "5107-****-****-2291"), line("2026-11-63 18:42", "2026-11-63 18:42"), line("스프링와셔 010", "스프링와셔 010"), line("4.950", "4.950"),
                  line("1,476", "1,476", apart=[["1,476", "1,470"]]), line("한솔도시락", "한솔도시락", faint=[["솔", .76]])):
            self.assertTrue(why(l), l["text"])
        self.assertTrue(self.ocr.near("한다은", "한다온", True))
        self.assertFalse(self.ocr.near("금액은", "금액을", False))
        self.assertFalse(self.reading.agreed(line("관리비 9,500원", "판리비 9,500원")))
        self.assertTrue(self.reading.agreed(line("관리비 9,500원", "관 리 비 9,500 원")))

    def test_correction_reaches_words_and_the_written_text(self):
        l = dict(text="합계 8,200원 입금", words=[["합계", 0, .2], ["8,200원", .3, .6], ["입금", .7, 1]])
        self.ocr.put(l, "합계 8,300원 입금")
        self.assertEqual(l["words"], [["합계", 0, .2], ["8,300원", .3, .6], ["입금", .7, 1]])
        p = dict(body="## 정산\n합계 8,200원 입금했다. 다른 8,200원은 그대로.")
        self.assertTrue(self.ocr.in_body(p, "합계 8,200원 입금", "합계 8,300원 입금"))
        self.assertEqual(p["body"], "## 정산\n합계 8,300원 입금했다. 다른 8,200원은 그대로.")

    def test_search_layer_takes_the_corrected_words_whole(self):
        box = [[0, 0], [100, 0], [100, 10], [0, 10]]
        p = dict(lines=[dict(box=box, words=[["LAO]", 0, .4], ["지급한", .5, 1]], text="LAO] 지급한"), dict(box=box, words=[["다.", 0, .2], ["끝", .3, .4]], text="다. 끝")])
        out = self.searchpdf.corrected(p, "1년이 지급한다. 끝")
        self.assertEqual([[w[0] for w in ws] for _, ws in out], [["1년이", "지급한다."], ["끝"]])

    def test_a_space_put_back_reaches_the_table_words(self):
        words = [["12.0118:40", .1, .3], ["이자입금", .35, .5]]
        got = self.reading.respell(words, "12.01 18:40 이자입금")
        self.assertEqual([w[0] for w in got], ["12.01", "18:40", "이자입금"])
        self.assertEqual((got[0][1], got[1][2], got[2][1:]), (.1, .3, [.35, .5]))
        self.assertEqual(self.reading.respell(words, "12.0118:40 이자입금."), [["12.0118:40", .1, .3], ["이자입금.", .35, .5]])

    def test_small_repairs_of_the_engine_text(self):
        t = self.reading.tidy
        self.assertEqual(t("금액 (W50,000,000)"), "금액 (₩50,000,000)")
        self.assertEqual(t("1 1, 400"), "11,400")
        self.assertEqual(t("2026/12/0307:58:21"), "2026/12/03 07:58:21")
        self.assertEqual(self.reading.glue("금액 93,474,000", "원을 넘는", set()), "금액 93,474,000원을 넘는")

    def test_no_harness_and_every_named_file_exists(self):
        self.assertFalse((SKILL.parents[1] / "harnesses/clawpod-ocr").exists())
        import re
        for md in (SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")):
            for link in re.findall(r"\]\(([^)#]+)\)", md.read_text(encoding="utf-8")):
                self.assertTrue((md.parent / link).exists(), f"{md.name}: {link}")


if __name__ == "__main__":
    unittest.main()
