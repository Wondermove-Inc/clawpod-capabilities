from __future__ import annotations

import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "frontend-slides"
CHROME = next((shutil.which(c) for c in ("chromium", "chromium-browser", "google-chrome") if shutil.which(c)), None)


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SKILL / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def item(text, px=24, fam="Noto Sans KR", box=(144, 400, 800, 60), **kw):
    hangul = any("가" <= c <= "힣" for c in text)
    base = {"tag": "p", "text": text, "media": False, "box": list(box), "px": px, "fam": fam, "clip": False, "scroll": [0, 0],
            "note": False, "hangul": hangul, "keepAll": True, "covers": True, "latinish": any(c.isalnum() and c.isascii() for c in text)}
    return {**base, **kw}


def deck(items, lang="ko"):
    return {"lang": lang, "slides": [{"index": 1, "items": items}]}


class ViewportBasePrintTests(unittest.TestCase):
    def test_print_keeps_layout_and_final_state(self) -> None:
        css = (SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8")
        printing = css[css.index("@page"):css.index("/* 8.")]
        self.assertIn("size: 1920px 1080px", printing)
        self.assertNotIn("display: block !important", printing)   # forcing block collapsed grid/flex slides to the top in print
        for needed in (".reveal", "animation: none !important", "filter: none !important", "transform: none !important;     /* slide-in", ".edit-toggle", ".edit-hotzone", "print-color-adjust: exact"):
            self.assertIn(needed, printing)

    def test_export_defaults_to_vector_print(self) -> None:
        script = (SKILL / "scripts" / "export-pdf.sh").read_text(encoding="utf-8")
        self.assertIn("--print-to-pdf", script)
        self.assertIn("--raster", script)
        self.assertIn('RASTER=false', script)


class CheckDeckJudgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load("check-deck")

    def codes(self, data):
        return sorted({(level, code) for level, _, code, _ in self.mod.judge(data)})

    def test_clean_korean_deck_passes(self) -> None:
        data = deck([item("봇이 상담의 61%를 혼자 끝냈습니다", px=132, box=(144, 300, 1400, 330)),
                     item("2027년 1~6월 누적 상담 412,300건을 처리했습니다.", box=(144, 700, 1200, 80)),
                     item("수치: 고객지원팀 제공 (2027. 1.~6.)", px=18, box=(144, 1000, 600, 30), note=True)])
        self.assertEqual(self.codes(data), [])

    def test_seeded_defects_reported(self) -> None:
        data = deck([item("봇이 상담의 61%를", fam="Source Serif 4", covers=False, box=(144, 300, 1400, 330)),
                     item("경영회의 · 고객지원", px=15, fam="IBM Plex Mono", covers=False),
                     item("본문이 너무 작아서 회의실 뒤쪽에서는 읽을 수 없는 문장입니다", px=22, keepAll=False),
                     item("넘치는 제목", box=(1500, 400, 600, 60)),
                     item("61%", fam="Source Serif 4", covers=False)], lang="en")
        got = self.codes(data)
        for code in ("LANG", "HANGUL_FALLBACK", "MONO_HANGUL", "KEEP_ALL", "OVERFLOW"):
            self.assertIn(("ISSUE", code), got)

    def test_taste_only_checks_are_gone(self) -> None:
        data = deck([item("제목", px=56, box=(144, 150, 800, 80)), item("작은 본문이 한 줄만 있는 위쪽에 몰린 슬라이드입니다", px=15, box=(144, 300, 900, 40))])
        self.assertEqual(self.codes(data), [])   # no size floor, size count, or vertical-balance findings

    def test_missing_deck_is_advisory_exit_zero(self) -> None:
        done = subprocess.run(["python3", str(SKILL / "scripts" / "check-deck.py"), "/nonexistent/deck.html"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("NOT CHECKED", done.stdout)


@unittest.skipUnless(CHROME, "Chromium not installed")
class CheckDeckChromiumTests(unittest.TestCase):
    PAGE = """<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><style>{base}
.slide{{font-family:{font};word-break:{wb};display:grid;place-content:center}} p{{font-size:{px}px}}</style></head><body>
<div class="deck-viewport"><main class="deck-stage"><section class="slide active visible"><p>봇이 상담의 61%를 혼자 끝냈습니다 그리고 더 길게 이어지는 문장</p></section>
<section class="slide"><p class="reveal">두 번째 슬라이드의 본문 문장이 여기에 들어갑니다</p></section></main></div></body></html>"""

    def run_check(self, **kw):
        values = {"lang": "ko", "font": '"Noto Sans CJK KR", sans-serif', "wb": "keep-all", "px": 28, **kw}
        with tempfile.TemporaryDirectory() as tmp:
            deck_path = Path(tmp) / "deck.html"
            deck_path.write_text(self.PAGE.format(base=(SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8"), **values), encoding="utf-8")
            done = subprocess.run(["python3", str(SKILL / "scripts" / "check-deck.py"), str(deck_path)], capture_output=True, text=True, timeout=180)
            pdf = Path(tmp) / "deck.pdf"
            export = subprocess.run(["bash", str(SKILL / "scripts" / "export-pdf.sh"), str(deck_path), str(pdf)], capture_output=True, text=True, timeout=180)
            text = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout if shutil.which("pdftotext") and pdf.exists() else None
            return done, export, text

    def test_real_render_pass_and_seeded_failure(self) -> None:
        done, export, text = self.run_check()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(export.returncode, 0, export.stdout + export.stderr)
        if text is not None:   # vector PDF: both slides' text is selectable, including the hidden second slide
            self.assertIn("두 번째 슬라이드", text)
        done, export, _ = self.run_check(lang="en", font='"IBM Plex Mono", monospace', wb="normal", px=20)
        self.assertEqual(done.returncode, 0, done.stdout)        # advisory: findings never block
        self.assertEqual(export.returncode, 0, export.stdout + export.stderr)
        for code in ("LANG", "KEEP_ALL", "MONO_HANGUL"):
            self.assertIn(code, done.stdout)

    SEEDED = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{base}
.slide{{font-family:"Noto Sans CJK KR",sans-serif;word-break:keep-all;padding:120px}} h2{{font-size:56px}} p{{font-size:28px}}
.card{{width:600px;height:80px;overflow:hidden;border:1px solid #000;padding:16px}}
@keyframes fadeIn{{to{{opacity:1}}}} .late{{opacity:0;animation:fadeIn .6s forwards}}
.reveal-blur{{opacity:0;filter:blur(10px);transition:opacity .8s,filter .8s}} .visible .reveal-blur{{opacity:1;filter:blur(0)}} .soft{{filter:blur(6px)}}</style></head><body>
<div class="deck-viewport"><main class="deck-stage">
<section class="slide active visible"><h2 style="white-space:nowrap;font-size:150px">노쇼율이 11.4%에서 3.2%로 내려갔습니다 그리고 더 내려갑니다</h2></section>
<section class="slide"><div class="card"><p>카드 안의 본문이 길어서 정해진 높이를 넘으면 아래쪽 줄이 잘려 보이지 않게 됩니다. 세 번째 줄과 네 번째 줄은 카드 밖으로 밀려납니다.</p></div></section>
<section class="slide"><p class="late">애니메이션이 끝나야 보이는 문장은 인쇄와 PDF에서 사라집니다</p></section>
<section class="slide"><h2 class="reveal-blur">흐림 효과로 나타나는 제목은 인쇄에서 선명해야 합니다</h2><p class="soft">흐리게 처리된 본문은 인쇄에서도 흐립니다</p></section>
</main></div></body></html>"""

    def test_seeded_overflow_and_hidden_text_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deck_path = Path(tmp) / "seeded.html"
            deck_path.write_text(self.SEEDED.format(base=(SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8")), encoding="utf-8")
            done = subprocess.run(["python3", str(SKILL / "scripts" / "check-deck.py"), str(deck_path)], capture_output=True, text=True, timeout=180)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertRegex(done.stdout, r"ISSUE slide 1 OVERFLOW: <h2> .*cut off")      # nowrap heading running off the slide
        self.assertRegex(done.stdout, r"ISSUE slide 2 OVERFLOW: <p> .*cut off")       # text clipped by an overflow:hidden card
        self.assertIn("ISSUE slide 3 HIDDEN_TEXT", done.stdout)                       # keyframe animation from a hidden base style
        self.assertIn('ISSUE slide 4 BLURRED_TEXT: <p> "흐리게', done.stdout)          # a blur the print rules do not undo
        self.assertNotIn('BLURRED_TEXT: <h2>', done.stdout)                          # .reveal-blur is cleared by viewport-base print rules

    DECOR = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{base}
.slide{{font-family:"Noto Sans CJK KR",sans-serif;word-break:keep-all;padding:120px;transition:opacity .6s ease,visibility .6s}}
h2{{font-size:56px;position:relative}} p{{font-size:28px}}</style></head><body>
<div class="deck-viewport"><main class="deck-stage">
<section class="slide active visible"><h2>예약금으로 노쇼를 미리 막습니다<span aria-hidden="true" style="position:absolute;left:0;top:0;filter:blur(24px);opacity:.5">예약금으로 노쇼를 미리 막습니다</span></h2>
<svg aria-hidden="true" width="260" height="260" viewBox="0 0 100 100" style="position:absolute;top:-60px;right:-40px;max-width:none;max-height:none"><circle cx="50" cy="50" r="48" fill="none" stroke="#B53D2A"/></svg></section>
<section class="slide"><h2>두 번째 슬라이드는 처음에 숨어 있다가 전환됩니다</h2><span aria-hidden="true" style="position:absolute;right:120px;top:80px;font-size:440px;line-height:1;opacity:.04">3</span></section>
</main></div></body></html>"""

    def check(self, page: str, base: str | None = None):
        with tempfile.TemporaryDirectory() as tmp:
            deck_path = Path(tmp) / "deck.html"
            css = (SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8") if base is None else base
            deck_path.write_text(page.format(base=css), encoding="utf-8")
            return subprocess.run(["python3", str(SKILL / "scripts" / "check-deck.py"), str(deck_path)], capture_output=True, text=True, timeout=180)

    def test_crossfading_slides_and_aria_hidden_decor_pass(self) -> None:
        done = self.check(self.DECOR)   # .slide opacity crossfade, blurred glow copy, ornament off the edge, 4% ghost numeral
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("2 slides: 0 ISSUE", done.stdout)

    def test_aria_hidden_on_a_slide_does_not_hide_defects(self) -> None:
        page = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{base}
.slide{{font-family:"Noto Sans CJK KR",sans-serif;word-break:keep-all;padding:120px}} h2{{font-size:56px;white-space:nowrap}}</style></head><body>
<div class="deck-viewport"><main class="deck-stage">
<section class="slide active visible"><h2>첫 장</h2></section>
<section class="slide" aria-hidden="true"><h2>숨긴 슬라이드라도 화면 밖으로 넘치는 아주 긴 제목은 반드시 잡혀야 합니다 정말로 끝까지 계속 이어지는 제목</h2></section>
</main></div></body></html>"""
        done = self.check(page)   # controllers often mark inactive slides aria-hidden; that must not exempt them
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertRegex(done.stdout, r"ISSUE slide 2 OVERFLOW")

    def test_deck_without_print_rules_still_reported(self) -> None:
        css = (SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8")
        done = self.check(self.DECOR, base=css[:css.index("/* 7.")])   # an old deck: no @media print block
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("ISSUE slide 2 HIDDEN_TEXT", done.stdout)

    @unittest.skipUnless(shutil.which("pdftotext"), "poppler-utils not installed")
    def test_slide_transform_does_not_shift_the_printed_page(self) -> None:
        page = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{base}
.slide{{font-family:"Noto Sans CJK KR",sans-serif;padding:120px;transition:opacity .5s,transform .5s;transform:translateX(40px)}} .slide.active{{transform:none}}
p{{font-size:28px}}</style></head><body><div class="deck-viewport"><main class="deck-stage">
<section class="slide active visible"><p>Alpha 첫 장</p></section><section class="slide"><p>Bravo 둘째 장</p></section>
</main></div></body></html>"""
        with tempfile.TemporaryDirectory() as tmp:
            deck_path, pdf = Path(tmp) / "deck.html", Path(tmp) / "deck.pdf"
            deck_path.write_text(page.format(base=(SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8")), encoding="utf-8")
            subprocess.run(["bash", str(SKILL / "scripts" / "export-pdf.sh"), str(deck_path), str(pdf)], capture_output=True, text=True, timeout=180, check=True)
            bbox = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True).stdout
        x = {w: float(m) for m, w in __import__("re").findall(r'<word xMin="([\d.]+)"[^>]*>(Alpha|Bravo)</word>', bbox)}
        self.assertEqual(set(x), {"Alpha", "Bravo"}, bbox[:500])
        self.assertAlmostEqual(x["Alpha"], x["Bravo"], delta=1.0)   # the inactive slide's translateX(40px) is cancelled in print


if __name__ == "__main__":
    unittest.main()
