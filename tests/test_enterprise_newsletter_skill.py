"""The newsletter kit: readable colours for any brand colour, nothing rendered without content, safe text, balanced HTML. No browser needed."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "skills" / "enterprise-newsletter" / "templates"
spec = importlib.util.spec_from_file_location("newsletter_kit", TEMPLATES / "kit.py")
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)
BRANDS = [None, "#c8102e", "#0057b8", "#ffc400", "#7fd1ae", "#111111", "#f5f5f5"]


class Balanced(HTMLParser):
    VOID = {"meta", "br", "img", "link"}

    def __init__(self):
        super().__init__()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack[-1] == tag, f"</{tag}> closes {self.stack[-3:]}"
        self.stack.pop()


class NewsletterKitTests(unittest.TestCase):
    def test_text_contrast_for_every_theme_and_brand(self) -> None:
        for theme in kit.THEMES:
            for brand in BRANDS:
                m = kit.Mail(theme, "s", brand=brand)
                for name, p in m.pal.items():
                    for fg, bg in (("ink", "bg"), ("sub", "bg"), ("acc", "bg"), ("on", "fill")):
                        self.assertGreaterEqual(kit.contrast(p[fg], p[bg]), 4.45, f"{theme} {brand} {name} {fg}")
                for fg in ("ink", "sub", "acc"):
                    for bg in ("card", "tint", "page"):
                        self.assertGreaterEqual(kit.contrast(m.dark[fg], m.dark[bg]), 4.45, f"dark {theme} {brand} {fg}/{bg}")
                self.assertGreaterEqual(kit.contrast(m.dark["on"], m.dark["acc"]), 4.45, f"dark button {theme} {brand}")

    def test_empty_blocks_and_their_titles_disappear(self) -> None:
        m = kit.Mail("staff", "s")
        for call in (m.dates, m.facts, m.people, m.products, m.stories, m.numbers, m.gallery, m.sources):
            m.section("빈 제목")
            call([])
        for call in (m.bars, m.columns, m.share):
            m.section("빈 제목")
            call("그래프", [])
        m.section("빈 제목")
        m.table(["a"], [])
        m.hero("")
        m.quote("")
        m.picture("no-such-file.png", "x")
        m.button("링크 없음", "")
        self.assertEqual(m.rows, [])
        self.assertEqual(m.plain().strip(), "")
        self.assertTrue(any("링크 없음" in x for x in m.todo))

    def test_given_content_is_kept_or_reported(self) -> None:
        m = kit.Mail("staff", "s")
        m.hero("", text="제목 없는 본문")
        m.ask("", "제목 없는 부탁")
        m.section("제목", "노트만 있는 구역")
        m.bars("모두 없음", [("a", None)], note="막대 설명", source="막대 출처")
        m.columns("기둥", [("a", None)], note="기둥 설명")
        m.share("몫", [("가", 50), ("나", -10), ("다", None)])
        m.bars("글자", [("가", "1,234"), ("나", "조금")])
        m.facts([("재고", 0)])
        m.products([("무료 나눔", 0)])
        m.table(["품목", "수량"], [["귤", 0]])
        m.poll("받는 곳 없는 투표", ["예"])
        m.calendar(2027, 2, {30: "없는 날"})
        m.section("아무것도 없는 구역")
        m.footer("팀")
        text, doc, notes = m.plain(), m.html(), "\n".join(m.warnings)
        for part in ("제목 없는 본문", "제목 없는 부탁", "노트만 있는 구역", "막대 설명", "막대 출처", "기둥 설명", "−10", "자료 없음", "1,234", "조금", "받는 곳 없는 투표"):
            self.assertIn(part, text)
            self.assertIn(part, doc)
        self.assertNotIn("100%", text)
        self.assertIn("재고: 0", text)
        self.assertIn("무료 나눔 | 0", text)
        self.assertIn("귤, 수량 0", text)
        for part in ("아무것도 없는 구역", "'몫'", "'조금'", "없는 날"):
            self.assertIn(part, notes)

    def test_figures_never_use_exponents_and_shares_add_up(self) -> None:
        m = kit.Mail("staff", "s")
        m.bars("큰 수", [("a", 15200000000), ("b", 1.52e16)], unit="원")
        m.bars("나눈 수", [("a", 1 / 3), ("b", 0.1 + 0.2)])
        m.bars("작은 수", [("a", 0.000123)])
        m.share("삼등분", [("a", 1), ("b", 1), ("c", 1)])
        text = m.plain()
        for part in ("15,200,000,000원", "15,200,000,000,000,000원", "a: 0.33", "b: 0.3\n", "0.00012", "a: 34%", "b: 33%"):
            self.assertIn(part, text)
        self.assertNotRegex(text, r"\de[+-]")

    def test_links_are_checked_everywhere_and_read_well_as_text(self) -> None:
        m = kit.Mail("journal", "s", brand="red")
        m.masthead("이름", url="example/x")
        m.text("근거[1], 없는 근거[7], [글자](www.example.com), [전화](tel:02-000-0000), [상대](/path), [필독](공지)")
        m.button("보내기", "mailto:a@b.example?subject=%EC%82%AC%EC%97%B0")
        m.products([("상품", "1원", "", "", "bad.example/x")])
        m.sources([("보고서", "https://example.com/r"), ("나쁜 출처", "/nowhere")])
        doc, text = m.html(), m.plain()
        self.assertIn('href="https://example.com/r" target="_blank" style="color:', doc)
        self.assertIn('href="https://www.example.com"', doc)
        for bad in ("\x01", 'href="/', 'href="example', 'href="bad', "](www"):
            self.assertNotIn(bad, doc)
        self.assertIn("a@b.example 로 답장(제목: 사연)", text)
        self.assertIn("전화 (02-000-0000)", text)
        self.assertIn("[필독](공지)", text)
        self.assertEqual(sum("got" in x for x in m.todo), 4)
        self.assertTrue(any("source number 7" in x for x in m.warnings))

    def test_highlight_stands_out_on_every_surface(self) -> None:
        for theme in kit.THEMES:
            for brand in BRANDS:
                m = kit.Mail(theme, "s", brand=brand)
                for name, p in m.pal.items():
                    self.assertGreaterEqual(kit.contrast(p["fill"], p["soft"]), 1.5, f"{theme} {brand} {name}")
                self.assertGreaterEqual(kit.contrast(m.dark["acc"], m.dark["soft"]), 1.5)

    def test_english_and_unknown_colour(self) -> None:
        m = kit.Mail("public", "s", lang="en", brand="not-a-colour")
        m.columns("Sales", [(str(i), i) for i in range(1, 9)], unit="USD")
        m.bars("Gap", [("a", 1), ("b", None)])
        m.calendar(2027, 1, {6: "Talk"})
        m.poll("When?", ["Mon"], to="a@b.example")
        m.sources(["Report"])
        m.footer("Org", unsubscribe="a@b.example")
        self.assertNotRegex(m.html() + m.plain(), "[가-힣]")
        self.assertTrue(any("not-a-colour" in x for x in m.warnings))

    def test_special_characters_numbers_and_balance(self) -> None:
        nasty = 'A&B <script>x</script> "큰" \'작은\''
        for theme in kit.THEMES:
            m = kit.Mail(theme, nasty, preheader=nasty)
            m.masthead(nasty, date="12. 23.", tagline=nasty)
            m.hero(nasty, nasty, kicker=nasty, button=(nasty, 'https://a.example/?a=1&b="2"'))
            m.section(nasty, nasty)
            m.bars(nasty, [("가", 12.5), ("나", -8), ("다", None), ("라", 0)], unit="억 원", hl=1)
            m.columns(nasty, [("1분기", -3), ("2분기", None), ("3분기", 0), ("4분기", 12)], hl=3)
            m.table(["지점", "증감"], [["강남", "+5%"], [nasty, None]], hl=0)
            m.dates([("1일", nasty, nasty), ("", "둘")], style="tag", hl=[0])
            m.numbers([("1,234,567,890원", nasty, ""), ("5%", "", "")])
            m.people([(nasty, nasty, nasty)] * 3)
            m.poll(nasty, [nasty], to="a@b.example")
            with m.on("brand"):
                m.stories([dict(title=nasty, text=nasty)] * 5)
                m.strip(["월", "화"], [("가", [1, 2])])
                m.calendar(2027, 1, {6: nasty})
            m.footer(nasty, [nasty], unsubscribe="a@b.example")
            doc = m.html()
            self.assertNotIn("<script", doc)
            parser = Balanced()
            parser.feed(doc)
            self.assertEqual(parser.stack, [], theme)
            text = m.plain()
            self.assertIn("- 다: 자료 없음", text)
            self.assertIn("- 나: −8억 원", text)
            self.assertIn("- 라: 0억 원", text)

    def test_save_writes_html_text_and_mail_draft(self) -> None:
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as report:
            m = kit.Mail("letter", "제목")
            m.text("본문입니다.")
            m.ask("신청", button=("신청하기", ""))
            m.save(folder, preview=False)
            for name in ("newsletter.html", "newsletter.txt", "newsletter.eml"):
                self.assertTrue((Path(folder) / name).stat().st_size, name)
        self.assertIn("to fill: link missing, left out: 신청하기", report.getvalue())

    def test_every_template_has_preview_and_text(self) -> None:
        names = {p.stem for p in TEMPLATES.glob("*.py")} - {"kit"}
        previews = TEMPLATES.parent / "references" / "previews"
        skill = (TEMPLATES.parent / "SKILL.md").read_text(encoding="utf-8")
        for name in names:
            self.assertLess((previews / f"{name}.jpg").stat().st_size, 300_000, name)
            self.assertTrue((previews / f"{name}.txt").is_file(), name)
            self.assertIn(f"| `{name}` |", skill)


if __name__ == "__main__":
    unittest.main()
