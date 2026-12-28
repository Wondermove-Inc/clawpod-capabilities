"""프로젝트 관리: 프로젝트와 할 일, 일정표, 보드, 한눈에 보는 현황판. python3 project.py <부모 페이지> <plan.json>"""
import sys
sys.path.insert(0, __file__.rsplit('/', 2)[0])
from notion_kit import *

p = Plan(sys.argv[1])
home = p.page('프로젝트 관리', 'rocket_blue', cover='blue', markdown='''
<callout icon="🎯" color="blue_bg">
**이번 분기 목표** 신규 고객 앱을 2월 안에 열고, 첫 달 가입자 5,000명을 만듭니다.
</callout>
''')

projects = p.database(home, '프로젝트', 'rocket_blue', {
    '프로젝트': title,
    '상태': status(['준비:gray'], ['진행 중:blue', '위험:red'], ['완료:green']),
    '기간': date,
    '담당': text,
    '분야': select('제품', '마케팅', '운영'),
    '목표': text,
}, about='하나의 결과를 만드는 일의 묶음')
tasks = p.database(home, '할 일', 'checklist_blue', {
    '할 일': title,
    '상태': status(['시작 전:gray'], ['진행 중:blue', '검토:purple', '막힘:red'], ['완료:green']),
    '마감': date,
    '담당': text,
    '중요도': select('높음:red', '보통:yellow', '낮음:gray'),
    '프로젝트': relation(projects, '할 일'),
    '예상 시간': number(),
})

a, b, c = p.rows(projects, [
    {'프로젝트': '고객 앱 2.0 출시', '상태': '진행 중', '기간': day(-20, 45), '담당': '김민수', '분야': '제품', '목표': '첫 달 가입 5,000명', '아이콘': 'computer_blue', '본문': '''
<callout icon="📌" color="gray_bg">
**끝났다고 말하는 기준** 앱스토어 심사를 통과하고, 가입부터 첫 주문까지 오류 없이 됩니다.
</callout>

## 왜 하나요
지금 앱은 가입 화면에서 38%가 나갑니다. 가입 단계를 5개에서 2개로 줄입니다.

## 범위
| 이번에 합니다 | 다음에 합니다 |
| --- | --- |
| 간편 가입, 새 홈, 알림 | 정기 구독, 선물하기 |

## 위험과 대비
- **심사 지연**: 출시 2주 전에 제출합니다.
- **결제사 점검**: 2월 셋째 주를 피합니다.
'''},
    {'프로젝트': '봄 시즌 캠페인', '상태': '준비', '기간': day(15, 60), '담당': '이서연', '분야': '마케팅', '목표': '재구매율 18% → 23%', '아이콘': 'megaphone_orange'},
    {'프로젝트': '물류 창고 이전', '상태': '위험', '기간': day(-35, 12), '담당': '박준호', '분야': '운영', '목표': '출고 중단 0일', '아이콘': 'map_red'},
])
p.rows(tasks, [
    {'할 일': '가입 화면 시안 확정', '상태': '완료', '마감': workday(-3), '담당': '최유나', '중요도': '높음', '프로젝트': a, '예상 시간': 16},
    {'할 일': '간편 로그인 개발', '상태': '진행 중', '마감': workday(2), '담당': '정하늘', '중요도': '높음', '프로젝트': a, '예상 시간': 24},
    {'할 일': '푸시 알림 문구 정하기', '상태': '검토', '마감': workday(1), '담당': '최유나', '중요도': '보통', '프로젝트': a, '예상 시간': 4},
    {'할 일': '앱스토어 심사 자료 준비', '상태': '시작 전', '마감': workday(9), '담당': '김민수', '중요도': '높음', '프로젝트': a, '예상 시간': 8},
    {'할 일': '창고 전기 공사 일정 확정', '상태': '막힘', '마감': workday(0), '담당': '박준호', '중요도': '높음', '프로젝트': c, '예상 시간': 3, '본문': '<callout icon="🚧" color="red_bg">\n**막힌 이유** 건물주 승인을 기다립니다. 오늘 오후 3시에 다시 통화합니다.\n</callout>'},
    {'할 일': '재고 이동 순서 정하기', '상태': '진행 중', '마감': workday(3), '담당': '한지우', '중요도': '보통', '프로젝트': c, '예상 시간': 10},
    {'할 일': '캠페인 대표 문장 3안', '상태': '시작 전', '마감': workday(6), '담당': '이서연', '중요도': '보통', '프로젝트': b, '예상 시간': 6},
    {'할 일': '작년 봄 성과 정리', '상태': '시작 전', '마감': workday(4), '담당': '오태경', '중요도': '낮음', '프로젝트': b, '예상 시간': 5},
])

p.view(projects, '진행 현황', show=['상태', '분야', '담당', '기간', '목표'], width={'프로젝트': 220, '목표': 220}, sort='기간')
p.view(projects, '일정', 'timeline', date='기간', zoom='quarter', show=['담당', '상태'])
p.view(projects, '분야별', 'board', by='분야', show=['상태', '담당', '기간'])
p.view(tasks, '보드', 'board', by='상태', show=['담당', '마감', '중요도', '프로젝트'], sort='마감')
p.view(tasks, '전체', show=['상태', '중요도', '마감', '담당', '프로젝트', '예상 시간'], width={'할 일': 260}, sort='마감', quick=['상태', '담당'])
p.view(tasks, '달력', 'calendar', date='마감', show=['상태', '담당'])

p.write(home, '## 먼저 볼 것')
p.show(home, tasks, '막혔거나 급한 일', 'list', filter=either(is_('상태', '막힘'), both(open_(), before('마감', workday(2)))), sort='마감', show=['상태', '마감', '담당'])
p.write(home, '## 프로젝트 일정')
p.show(home, projects, '일정', 'timeline', date='기간', zoom='quarter', show=['상태', '담당'])
p.write(home, '## 누가 무엇을 하나')
if CHARTS: p.show(home, tasks, '담당별 남은 시간', 'chart', chart='bar', by='담당', sum='예상 시간', filter=open_(), show_data_labels=True, height='small')
p.show(home, tasks, '담당별', 'table', by='담당', show=['상태', '마감', '중요도'], width={'할 일': 300}, filter=open_(), sort='마감')
p.save(sys.argv[2])
