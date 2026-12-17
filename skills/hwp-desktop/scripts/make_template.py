"""Rebuild templates/report.hwpx: Korean report styles (맑은 고딕) for python-hwpx.

Usage: python3 make_template.py templates/report.hwpx
Styles: 바탕글, 제목, 개요 1·2 (auto-numbered headings), 개조식 1·2·3 (□ ○ -), 표 머리글, 표 본문, 표 숫자, 캡션;
공문: 기관명 (top and 발신 명의), 수신 (수신·참조·(경유) lines), 공문 제목 (bold, not numbered).
"""
import sys

from hwpx import HwpxDocument

FONT = "맑은 고딕"
mm = lambda v: round(v * 7200 / 25.4)  # HWPUNIT

d = HwpxDocument.new()
d.page.set_size(width=mm(210), height=mm(297))
d.page.set_margins(left=mm(20), right=mm(20), top=mm(20), bottom=mm(15), header=mm(10), footer=mm(10))
S = d.styles


def style(name, size, *, bold=False, align="LEFT", spacing=160, before=0, after=0, left=0, first=0, color="#000000", keep=False):
    S.ensure_style(name)
    S.set_style_format(name, font=FONT, size=size, bold=bold, color=color, alignment=align, line_spacing=spacing,
                       spacing_before_pt=before, spacing_after_pt=after, indent_left_mm=left, first_line_indent_mm=first)
    st = S.resolve(name)
    # Korean wraps by word (어절), headings stay with the next paragraph.
    pid = S.ensure_paragraph_format(base_para_pr_id_ref=st.para_pr_id_ref, break_setting={
        "break_latin_word": "KEEP_WORD", "break_non_latin_word": "KEEP_WORD", "keep_with_next": keep, "widow_orphan": True})
    S.ensure_style(name, para_pr_id_ref=pid)


style("바탕글", 11, after=4)
style("본문", 11, after=4)
style("제목", 18, bold=True, align="CENTER", spacing=130, after=14, color="#1F3864", keep=True)
style("개요 1", 14, bold=True, spacing=130, before=14, after=6, color="#1F3864", keep=True)
style("개요 2", 12, bold=True, spacing=130, before=8, after=4, keep=True)
style("개조식 1", 11, before=4, after=2, left=4, first=-4)    # □ 항목
style("개조식 2", 11, after=2, left=9, first=-4)              # ○ 항목
style("개조식 3", 10.5, after=2, left=13, first=-3)           # - 항목
style("표 머리글", 10, bold=True, align="CENTER", spacing=130)
style("표 본문", 10, spacing=130)
style("표 숫자", 10, align="RIGHT", spacing=130)
style("캡션", 9, spacing=130, before=4, after=8, color="#595959")
# 공문 (official letter): 1./가. items use 개조식 1/2; no outline numbering on these.
style("기관명", 16, bold=True, align="CENTER", spacing=130, before=6, after=10, keep=True)
style("수신", 11, spacing=140, after=2)
style("공문 제목", 12, bold=True, spacing=140, before=6, after=8, keep=True)

title = d.paragraphs[0]
title.text = "보고서 제목"
st = S.resolve("제목")
title.para_pr_id_ref, title.char_pr_id_ref, title.style_id_ref = st.para_pr_id_ref, st.char_pr_id_ref, st.id
d.save(sys.argv[1])
print("saved", sys.argv[1], [n for n in S.names if not n.isascii()])
