"""신청서 양식(빈칸 채우기): 병합 칸, 선택 칸 □, 제출 서류, 동의, 서명. python3 application_form.py out.hwpx"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from hwpkit import Kit

k = Kit('mono', title='소상공인 에너지 효율 개선 지원 신청서', header=False, footer=None, size=11, margin=(18, 18, 6, 6))
k.text('[별지 제1호 서식]', '작은 글')
k.text('소상공인 에너지 효율 개선 지원 신청서', '문서 제목', align='CENTER', size=19)
k.text('※ 색이 있는 칸은 쓰지 않습니다. 해당하는 □에 ■ 또는 √ 표시를 하십시오.', '작은 글')
k.form([
    [dict(text='접수', label=True, bold=True), ('접수 번호',), dict(text='', fill='F0F0F0'), ('접수일',), dict(text='', fill='F0F0F0')],
    [dict(text='신청인', label=True, rows=3), ('성명(대표자)',), '', ('생년월일',), ''],
    [('휴대전화',), '', ('전자우편',), ''],
    [('주소',), dict(text='(우           )', span=3)],
    [dict(text='사업장', label=True, rows=4), ('상호',), '', ('사업자등록번호',), '         -        -'],
    [('소재지',), dict(text='(우           )', span=3)],
    [('업종',), dict(text='□ 음식점   □ 소매점   □ 숙박   □ 이·미용   □ 제조   □ 기타(          )', span=3)],
    [('영업장 면적',), dict(text='㎡', align='r'), ('월평균 전기 요금',), dict(text='원', align='r')],
    [dict(text='신청\n내용', label=True, rows=3), ('지원 항목',), dict(text='□ 냉난방기   □ LED 조명   □ 진열대 문 달기   □ 단열 창호', span=3)],
    [('총공사비',), dict(text='원', align='r'), ('신청 금액',), dict(text='원', align='r')],
    [('공사 예정일',), dict(text='20     .      .      .  ~  20     .      .      .', span=3)]],
    widths=[9, 17, 30, 18, 26], heights=[9] + [10] * 10)
k.table(['제출 서류', '제출 확인'],
        [['사업자등록증 사본 1부', '□'], ['최근 12개월 전기 요금 청구서 1부', '□'], ['공사 견적서 2부(업체 두 곳)', '□'], ['임차 사업장은 건물주 동의서 1부', '□ 제출   □ 해당 없음']],
        widths=[74, 26], align='lc', row_height=7.2)
k.text('개인정보 수집·이용 동의', '개요 3')
k.p('한빛시는 지원 대상 심사와 결과 안내를 위해 성명, 생년월일, 연락처, 주소, 사업자 정보를 수집하며 사업이 끝난 뒤 5년 동안 보관합니다. 동의하지 않을 수 있으나, 이 경우 신청이 접수되지 않습니다.', size=9.5)
k.text('□ 동의함        □ 동의하지 않음', '본문', align='RIGHT')
k.p('위와 같이 지원을 신청하며, 적은 내용이 사실과 다르면 지원금을 돌려줄 것을 약속합니다.', align='CENTER')
k.signatures([('신청인', '')])
k.text('한빛시장 귀하', '문서 제목', size=15)
k.save(sys.argv[1] if len(sys.argv) > 1 else 'application_form.hwpx')
