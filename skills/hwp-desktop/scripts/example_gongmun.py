"""Fill templates/report.hwpx with a Korean 공문 (official letter; verified example; copy and change the content).

Usage: python3 example_gongmun.py templates/report.hwpx out.hwpx
Layout: 기관명 → 수신·(경유) → 제목 → 1./가. 본문 → 붙임 … 끝. → 발신 명의 → 기안·시행·주소 lines.
"""
import sys

from hwpx import HwpxDocument

d = HwpxDocument.open(sys.argv[1])
S = d.styles


def para(text, style):
    return d.add_paragraph(text, style=style)


head = d.paragraphs[0]  # the template's first paragraph becomes the 기관명 line
st = S.resolve("기관명")
head.text = "주식회사 한빛테크놀로지"
head.para_pr_id_ref, head.char_pr_id_ref, head.style_id_ref = st.para_pr_id_ref, st.char_pr_id_ref, st.id

para("수신  각 본부장 및 팀장", "수신")
para("(경유)", "수신")
para("제목  2027년 상반기 전 직원 정보보안 교육 실시 안내", "공문 제목")
para("1. 관련: 정보보호 관리 규정 제14조(교육), 2026년 4분기 정보보안 점검 결과 보고(정보보호팀-1187, 2026. 12. 17.)", "개조식 1")
para("2. 위 규정에 따라 2027년 상반기 정보보안 교육을 아래와 같이 실시하오니, 소속 직원이 기한 안에 모두 이수하도록 협조하여 주시기 바랍니다.", "개조식 1")
para("가. 대상: 전 직원 1,284명(파견·계약직 포함, 2026. 12. 1. 인사 시스템 기준)", "개조식 2")
para("나. 기간: 2027. 1. 11.(월)~2. 5.(금), 4주간", "개조식 2")
para("다. 방법: 사내 학습 시스템(LMS) 온라인 2시간, 본부별 집합 교육 1시간", "개조식 2")
para("3. 미이수자는 2027. 2. 19.(금)까지 보충 교육을 이수해야 합니다.", "개조식 1")
para("4. 문의: 정보보호팀 박서연 책임(내선 4127)", "개조식 1")
para("붙임  1. 2027년 상반기 정보보안 교육 계획(안) 1부.", "수신")
para("      2. 본부별 교육 대상자 명단 1부.  끝.", "수신")
para("", "수신")  # one blank line before the 발신 명의
para("주식회사 한빛테크놀로지 대표이사", "기관명")
para("기안자 책임 박서연    검토자 정보보호팀장 이정훈    결재권자 경영지원본부장 최민호", "캡션")
para("시행 정보보호팀-1203 (2026. 12. 17.)    접수", "캡션")
para("우 06236 서울특별시 강남구 테헤란로 152, 21층  /  전화 02-555-4127  /  대내 공개", "캡션")

d.save(sys.argv[2])
print("saved", sys.argv[2])
