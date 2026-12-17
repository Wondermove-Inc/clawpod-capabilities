"""Fill templates/report.hwpx with a Korean report (verified example; copy and change the content).

Usage: python3 example_report.py templates/report.hwpx out.hwpx
"""
import sys

from hwpx import HwpxDocument
from hwpx.objects import CellMargins

d = HwpxDocument.open(sys.argv[1])
S = d.styles


def para(text, style):
    return d.add_paragraph(text, style=style)


def table(rows, widths, numeric_from=1):
    """rows[0] is the header; columns from `numeric_from` hold numbers (right-aligned)."""
    t = d.add_table(len(rows), len(rows[0]), header_rows=1, treat_as_char=False, height=len(rows) * 2000,  # ~7mm rows
                    in_margins=CellMargins(left=570, right=570, top=280, bottom=280))  # 2mm / 1mm
    t.set_column_widths(widths)
    t.set_borders(color="#7F7F7F", border_width_mm=0.12)
    t.set_shading(f"A1:{chr(64 + len(rows[0]))}1", color="#DCE6F1")
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            name = "표 머리글" if i == 0 else ("표 숫자" if j >= numeric_from else "표 본문")
            st = S.resolve(name)
            cell = t.cell(i, j)
            cell.text = value
            p = cell.paragraphs[0]
            p.para_pr_id_ref, p.char_pr_id_ref, p.style_id_ref = st.para_pr_id_ref, st.char_pr_id_ref, st.id
    return t


d.paragraphs[0].text = "2026년 하반기 고객지원센터 운영 성과 보고서"
para("2026. 12. 17. 고객경험본부 CX운영팀", "캡션")

d.add_heading("요약", level=1)
para("□ 하반기 월평균 문의는 48,200건으로 전년 동기 대비 12.4% 늘었으나, 평균 대기시간은 41초에서 29초로 29.3% 줄었음", "개조식 1")
para("○ 챗봇 1차 해결률이 38%에서 52%로 오른 것이 가장 큰 요인임", "개조식 2")
para("○ 첫 통화 해결률은 78.6%로 목표(80%)에 1.4%p 못 미침", "개조식 2")

d.add_heading("월별 처리 실적", level=1)
para("(단위: 건, 초, 점)", "캡션")
table([["구분", "7월", "8월", "9월", "10월", "11월"],
       ["총 문의(건)", "45,120", "47,890", "46,300", "49,750", "50,210"],
       ["챗봇 처리(건)", "18,050", "21,550", "22,690", "25,370", "26,610"],
       ["평균 대기(초)", "36", "33", "31", "28", "26"],
       ["CSAT(점)", "4.31", "4.36", "4.40", "4.45", "4.49"]],
      [28, 14, 14, 14, 14, 14])
para("출처: 고객지원센터 CTI·챗봇 로그(2026. 7. 1.~11. 30.), 2026. 12. 15. 추출", "캡션")

d.add_heading("주요 이슈", level=1)
para("□ 10월 둘째 주 결제 장애 당일 문의 4,800건, 최대 대기 3분 12초", "개조식 1")
para("- 장애 공지가 앱 푸시보다 40분 늦게 게시되어 문의가 몰림", "개조식 3")
para("□ 환불·교환 문의의 31%가 물류팀 확인을 거쳐 재문의로 이어짐", "개조식 1")

d.add_heading("향후 계획", level=1)
para("□ 장애 공지 SLA 15분 수립(2027. 1., CX운영팀)", "개조식 1")
para("□ 물류 조회 권한을 상담사에게 부여해 첫 통화 해결률 3%p 개선(2027. 2., CX시스템팀)", "개조식 1")

d.save(sys.argv[2])
print("saved", sys.argv[2])
