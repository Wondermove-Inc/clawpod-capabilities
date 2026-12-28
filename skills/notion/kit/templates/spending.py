"""지출 관리: 쓴 돈을 적으면 갈래별, 달별로 모인다."""
import sys
sys.path.insert(0, __file__.rsplit("/", 2)[0])
from notion_kit import *

p = Plan(sys.argv[1])
home = p.page('지출 관리', 'receipt_green', cover='green', markdown='''
<callout icon="💳" color="green_bg">
**이번 달 예산 300만 원.** 쓴 날 바로 적습니다. 영수증이 없으면 "확인 필요"로 둡니다.
</callout>
''')
spend = p.database(home, '지출', 'receipt_green', {
    '쓴 곳': title, '날짜': date, '금액': number('won'), '갈래': select('인건비:purple', '재료:orange', '광고:pink', '임차·공과:blue', '소모품:gray', '식대:green'),
    '낸 방법': select('법인카드', '계좌이체', '개인카드'), '영수증': select('있음:green', '확인 필요:yellow'), '메모': text, '달': formula('formatDate(prop("날짜"), "YYYY-MM")'),
})
p.rows(spend, [
    {'쓴 곳': '새벽시장 채소', '날짜': day(-1), '금액': 184000, '갈래': '재료', '낸 방법': '법인카드', '영수증': '있음'},
    {'쓴 곳': '인스타그램 광고', '날짜': day(-2), '금액': 320000, '갈래': '광고', '낸 방법': '법인카드', '영수증': '있음', '메모': '겨울 메뉴 2주'},
    {'쓴 곳': '포장 상자 500개', '날짜': day(-4), '금액': 145000, '갈래': '소모품', '낸 방법': '계좌이체', '영수증': '확인 필요', '메모': '거래명세서 요청함'},
    {'쓴 곳': '전기 요금', '날짜': day(-6), '금액': 212400, '갈래': '임차·공과', '낸 방법': '계좌이체', '영수증': '있음'},
    {'쓴 곳': '직원 점심', '날짜': day(-7), '금액': 58000, '갈래': '식대', '낸 방법': '개인카드', '영수증': '있음', '메모': '이서연에게 돌려줌'},
    {'쓴 곳': '주말 아르바이트', '날짜': day(-9), '금액': 640000, '갈래': '인건비', '낸 방법': '계좌이체', '영수증': '있음'},
    {'쓴 곳': '원두 20kg', '날짜': day(-12), '금액': 396000, '갈래': '재료', '낸 방법': '법인카드', '영수증': '있음'},
    {'쓴 곳': '가게 임차료', '날짜': day(-27), '금액': 1500000, '갈래': '임차·공과', '낸 방법': '계좌이체', '영수증': '있음'},
    {'쓴 곳': '연말 전단', '날짜': day(-33), '금액': 88000, '갈래': '광고', '낸 방법': '법인카드', '영수증': '있음'},
])
p.view(spend, '최근', show=['날짜', '금액', '갈래', '낸 방법', '영수증', '메모'], width={'쓴 곳': 190, '메모': 180}, sort='-날짜')
p.view(spend, '달별', by='날짜', unit='month', show=['날짜', '금액', '갈래'], sort='-날짜')
p.view(spend, '영수증 확인', filter=is_('영수증', '확인 필요', kind='select'), show=['날짜', '금액', '메모'])
p.view(spend, '달력', 'calendar', date='날짜', show=['금액', '갈래'])
p.write(home, '## 어디에 썼나')
if CHARTS: p.show(home, spend, '갈래별 금액', 'chart', chart='donut', by='갈래', sum='금액', color='auto', donut_labels='name_and_value', legend_position='side', height='medium')
else: p.show(home, spend, '갈래별', 'board', by='갈래', show=['금액', '날짜'], sort='-금액')
p.write(home, '## 최근 지출')
p.show(home, spend, '최근', 'table', show=['날짜', '금액', '갈래', '영수증'], width={'쓴 곳': 220}, sort='-날짜')
p.save(sys.argv[2])
