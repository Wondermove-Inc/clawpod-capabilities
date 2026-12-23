"""Regression: the pdf skill's form scripts leave Korean values visible and in place, and only warn (never refuse) when they are not."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "pdf" / "scripts"
HAVE_PDF = bool(importlib.util.find_spec("pypdf") and shutil.which("pdftotext"))
HAVE_CHROMIUM = any(shutil.which(n) for n in ("chromium", "chromium-browser", "google-chrome", "chrome"))
NEEDS = "needs pypdf (pip install pypdf) and poppler-utils"
H = 842


def make_form(path: Path) -> None:
    """One A4 page: name, email, address (single line), reason (multi-line), dept/site/shift (combo boxes)."""
    from pypdf import PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(595, H)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})

    def field(name, rect, ft="/Tx", da="/Helv 11 Tf 0 g", **extra):
        d = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject(ft), NameObject("/T"): TextStringObject(name),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in rect]),
            NameObject("/DA"): TextStringObject(da), NameObject("/F"): NumberObject(4),
        })
        for key, value in extra.items():
            d[NameObject("/" + key)] = value
        return writer._add_object(d)

    fields = [
        field("name", (150, 700, 450, 722)),
        field("email", (150, 660, 450, 682)),
        field("address", (150, 620, 450, 642), da="/Helv 10 Tf 0 g"),
        field("reason", (150, 480, 450, 600), da="/Helv 10 Tf 0 g", Ff=NumberObject(1 << 12)),
        field("dept", (150, 440, 450, 462), ft="/Ch", Ff=NumberObject(1 << 17),
              Opt=ArrayObject([ArrayObject([TextStringObject(s), TextStringObject(s)]) for s in ("경영지원본부", "고객경험본부")])),
        field("site", (150, 400, 450, 422), ft="/Ch", Ff=NumberObject(1 << 17),
              Opt=ArrayObject([TextStringObject(s) for s in ("서울 본사", "부산 지사")])),        # plain-string options
        field("shift", (150, 360, 450, 382), ft="/Ch", Ff=NumberObject(1 << 17),
              Opt=ArrayObject([TextStringObject(s) for s in ("Day", "Night")])),
    ]
    page[NameObject("/Annots")] = ArrayObject(fields)
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"): ArrayObject(fields),
        NameObject("/DR"): DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/Helv"): font})}),
        NameObject("/DA"): TextStringObject("/Helv 0 Tf 0 g"),
    })
    with path.open("wb") as handle:
        writer.write(handle)


def text_of(path: Path) -> str:
    return subprocess.run(["pdftotext", str(path), "-"], check=True, capture_output=True, text=True).stdout


def first_word_box(path: Path, word: str) -> tuple[float, float]:
    """(xMin, vertical middle) of the first word starting with `word`, top-left origin, points."""
    bbox = subprocess.run(["pdftotext", "-bbox", str(path), "-"], check=True, capture_output=True, text=True).stdout
    match = re.search(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">' + re.escape(word), bbox)
    assert match, f"{word!r} not found in {path}"
    return float(match.group(1)), (float(match.group(2)) + float(match.group(3))) / 2


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.form = self.tmp / "form.pdf"
        make_form(self.form)

    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, *args], cwd=SCRIPTS, capture_output=True, text=True)

    def fill(self, values: dict, *flags: str) -> tuple[subprocess.CompletedProcess, Path]:
        path = self.tmp / "values.json"
        path.write_text(json.dumps([{"field_id": k, "page": 1, "value": v} for k, v in values.items()], ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "filled.pdf"
        return self.run_script("fill_fillable_fields.py", str(self.form), str(path), str(out), *flags), out

    def annotate(self, entries: list) -> tuple[subprocess.CompletedProcess, Path]:
        path = self.tmp / "fields.json"
        path.write_text(json.dumps({
            "pages": [{"page_number": 1, "pdf_width": 595, "pdf_height": H}],
            "form_fields": [{"page_number": 1, "description": t, "field_label": t, "label_bounding_box": [60, b[1], 120, b[1] + 12],
                             "entry_bounding_box": b, "entry_text": {"text": t, "font_size": 11}} for t, b in entries],
        }, ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "annot.pdf"
        return self.run_script("fill_pdf_form_with_annotations.py", str(self.form), str(path), str(out)), out


@unittest.skipUnless(HAVE_PDF, NEEDS)
class VisibilityCheckTests(Base):
    def test_invisible_text_warns_without_exiting(self) -> None:
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        from text_overlay import check_visible

        with contextlib.redirect_stdout(io.StringIO()) as out:
            missing = check_visible(self.form, ["김민지"])  # seeded defect: the value was never drawn
        self.assertEqual(missing, ["김민지"])
        self.assertIn("WARNING", out.getvalue())


@unittest.skipUnless(HAVE_PDF and HAVE_CHROMIUM, NEEDS + " and Chromium")
class PdfKoreanFormTests(Base):
    def assertOk(self, result: subprocess.CompletedProcess) -> None:
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_korean_value_flattens_every_filled_text_field(self) -> None:
        result, out = self.fill({"name": "김민지", "email": "minji@example.com"})
        self.assertOk(result)
        text = text_of(out)
        self.assertIn("김민지", text)
        self.assertIn("minji@example.com", text)               # Latin value drawn in the same font, read back
        from pypdf import PdfReader

        fields = PdfReader(out).get_fields()
        self.assertNotIn("name", fields)
        self.assertNotIn("email", fields)
        self.assertIn("address", fields)                         # unfilled fields stay fillable

    def test_latin_only_values_stay_editable_fields(self) -> None:
        result, out = self.fill({"email": "minji@example.com"})
        self.assertOk(result)
        from pypdf import PdfReader

        self.assertEqual(PdfReader(out).get_fields()["email"].get("/V"), "minji@example.com")

    def test_viewer_is_not_asked_to_redraw_filled_fields(self) -> None:
        """NeedAppearances makes poppler-based viewers show a selected radio button as empty."""
        result, out = self.fill({"name": "Kim Minsu"})
        self.assertOk(result)
        from pypdf import PdfReader

        flag = PdfReader(out).trailer["/Root"]["/AcroForm"].get("/NeedAppearances", False)
        self.assertNotEqual(flag, True)

    def test_plain_string_choice_options_parse_whole(self) -> None:
        info = self.tmp / "info.json"
        result = self.run_script("extract_form_field_info.py", str(self.form), str(info))
        self.assertOk(result)
        fields = {f["field_id"]: f for f in json.loads(info.read_text(encoding="utf-8"))}
        self.assertEqual(fields["site"]["choice_options"], [{"value": "서울 본사", "text": "서울 본사"}, {"value": "부산 지사", "text": "부산 지사"}])
        self.assertEqual(fields["shift"]["choice_options"], [{"value": "Day", "text": "Day"}, {"value": "Night", "text": "Night"}])
        self.assertEqual(fields["dept"]["choice_options"][1], {"value": "고객경험본부", "text": "고객경험본부"})
        result, out = self.fill({"site": "부산 지사", "shift": "Night"})
        self.assertOk(result)
        self.assertIn("부산 지사", text_of(out))

    def test_long_address_does_not_displace_other_values(self) -> None:
        result, out = self.fill({"name": "박서연", "address": "서울특별시 강남구 테헤란로 152, 강남파이낸스센터 21층 2104호 (역삼동, 우편번호 06236)"})
        self.assertOk(result)
        x, y = first_word_box(out, "박서연")
        self.assertAlmostEqual(x, 152, delta=2)                 # 2pt padding from the box's left edge
        self.assertTrue(H - 722 + 5 <= y <= H - 700 - 5, y)     # middle of the name box

    def test_value_that_cannot_fit_warns_and_writes(self) -> None:
        result, out = self.fill({"address": "서울특별시 강남구 테헤란로 " * 12})
        self.assertOk(result)
        self.assertIn("WARNING: does not fit", result.stdout)
        self.assertTrue(out.exists())

    def test_unknown_field_and_bad_choice_warn_and_fill_the_rest(self) -> None:
        result, out = self.fill({"nope": "x", "shift": "Evening", "email": "minji@example.com"})
        self.assertOk(result)
        self.assertIn("`nope` is not a field", result.stdout)
        self.assertIn("WARNING: Invalid value", result.stdout)
        from pypdf import PdfReader

        self.assertEqual(PdfReader(out).get_fields()["email"].get("/V"), "minji@example.com")

    def test_multiline_reason_wraps_top_aligned(self) -> None:
        reason = "데이터 분석 심화 과정을 수강한 뒤 주간 운영 보고를 자동화하고, 팀의 반복 집계 업무를 줄여 상담 품질 분석에 시간을 쓰려 합니다. 수료 후 사내 공유 세션을 두 차례 엽니다."
        result, out = self.fill({"reason": reason})
        self.assertOk(result)
        self.assertIn(re.sub(r"\s", "", reason), re.sub(r"\s", "", text_of(out)))
        _, y = first_word_box(out, "데이터")
        self.assertTrue(H - 600 <= y <= H - 600 + 12, y)        # first line at the top of the box

    def test_korean_choice_value_is_drawn(self) -> None:
        result, out = self.fill({"dept": "고객경험본부"})
        self.assertOk(result)
        self.assertIn("고객경험본부", text_of(out))

    def test_keep_fields_leaves_every_field_editable(self) -> None:
        result, out = self.fill({"name": "김민지"}, "--keep-fields")
        self.assertOk(result)
        self.assertIn("WARNING", result.stdout)
        from pypdf import PdfReader

        self.assertEqual(PdfReader(out).get_fields()["name"].get("/V"), "김민지")

    def test_annotation_with_korean_stamps_every_entry(self) -> None:
        result, out = self.annotate([("고객경험본부 CX운영팀", [150, 150, 450, 172]), ("CX Team", [150, 190, 450, 212])])
        self.assertOk(result)
        text = text_of(out).replace(" ", "")
        self.assertIn("고객경험본부CX운영팀", text)
        self.assertIn("CXTeam", text)
        from pypdf import PdfReader

        subtypes = [a.get_object()["/Subtype"] for a in PdfReader(out).pages[0]["/Annots"]]
        self.assertNotIn("/FreeText", subtypes)

    def test_annotation_latin_only_stays_freetext(self) -> None:
        result, out = self.annotate([("CX Team", [150, 190, 450, 212])])
        self.assertOk(result)
        from pypdf import PdfReader

        subtypes = [a.get_object()["/Subtype"] for a in PdfReader(out).pages[0]["/Annots"]]
        self.assertIn("/FreeText", subtypes)

    def test_annotation_box_off_page_warns_and_writes(self) -> None:
        result, out = self.annotate([("박서연", [700, 119, 860, 140])])
        self.assertOk(result)
        self.assertIn("WARNING", result.stdout)
        self.assertIn("outside", result.stdout)
        self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
