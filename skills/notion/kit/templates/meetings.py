"""회의록: 회의마다 결론과 결정, 할 일이 남고 할 일은 따로 모인다."""
import sys
sys.path.insert(0, __file__.rsplit("/", 2)[0])
from notion_kit import *

p = Plan(sys.argv[1])
home = p.page('회의록', 'meeting_blue', cover='teal', markdown='''
<callout icon="💡" color="gray_bg">
회의가 끝나면 **결론 한 줄**을 맨 위에 적습니다. 할 일은 담당과 날짜가 있어야 할 일입니다.
</callout>
''')
meet = p.database(home, '회의', 'meeting_blue', {
    '회의': title, '일시': date, '종류': select('주간', '프로젝트', '고객', '1:1'), '참석': multi('김민수', '이서연', '박준호', '최유나', '정하늘'), '결론': text,
})
todo = p.database(home, '후속 할 일', 'checklist_green', {
    '할 일': title, '상태': status(['시작 전:gray'], ['진행 중:blue'], ['완료:green']), '담당': text, '마감': date, '나온 회의': relation(meet, '후속 할 일'),
})
one, two, three = p.rows(meet, [
    {'회의': '1월 배포일 정하기', '일시': day(-1), '종류': '프로젝트', '참석': ['김민수', '최유나', '정하늘'], '결론': '1월 배포는 12일(화) 오전 10시', '아이콘': 'rocket_blue', '본문': '''
<callout icon="✅" color="green_bg">
**결론** 1월 배포는 12일(화) 오전 10시로 확정했고, 결제 화면 개편은 2월로 미룹니다.
</callout>

## 결정한 것
<table fit-page-width="true" header-row="true">
<colgroup><col width="260" /><col width="240" /><col width="200" /></colgroup>
<tr color="gray_bg"><th>결정</th><th>이유</th><th>다시 볼 때</th></tr>
<tr><td>배포는 1월 12일(화) 10:00</td><td>주간 이용이 가장 적은 시간</td><td>11일까지 시험이 안 끝나면 14일</td></tr>
<tr><td>결제 화면은 2월 배포</td><td>작은 화면에서 버튼이 접힘</td><td>1월 20일 시안 검토 때</td></tr>
</table>

## 나눈 이야기
<toggle heading="h3">배포 범위

알림 설정은 개발이 끝났습니다. 운영 환경 설정 한 가지가 남았고, 하루면 됩니다.
</toggle>
<toggle heading="h3">시험 결과

142건 가운데 138건이 통과했습니다. 나머지 4건은 시험 자료 문제라 다시 돌립니다.
</toggle>

## 다음 회의
1월 11일(월) 오후 2시. 시험 결과를 보고 배포를 최종 확인합니다.
'''},
    {'회의': '주간 회의', '일시': day(-4), '종류': '주간', '참석': ['김민수', '이서연', '박준호'], '결론': '창고 이전 일정이 가장 급하다', '아이콘': 'calendar_gray'},
    {'회의': '한빛상사 요구사항 듣기', '일시': day(2), '종류': '고객', '참석': ['이서연', '박준호'], '아이콘': 'people_orange', '본문': '''
## 물어볼 것
- [ ] 지금 주문은 누가, 어떤 순서로 넣나요?
- [ ] 가장 자주 틀리는 곳은 어디인가요?
- [ ] 언제부터 쓰고 싶으신가요? 그날이 정해진 이유는요?

## 들은 것

## 우리가 약속한 것
'''},
])
p.rows(todo, [
    {'할 일': '운영 환경 알림 설정', '상태': '진행 중', '담당': '정하늘', '마감': workday(1), '나온 회의': one},
    {'할 일': '시험 4건 다시 돌리고 공유', '상태': '시작 전', '담당': '최유나', '마감': workday(3), '나온 회의': one},
    {'할 일': '배포 공지 초안', '상태': '시작 전', '담당': '김민수', '마감': workday(5), '나온 회의': one},
    {'할 일': '창고 전기 공사 업체와 통화', '상태': '완료', '담당': '박준호', '마감': workday(-2), '나온 회의': two},
])
p.view(meet, '최근 회의', show=['일시', '종류', '결론', '참석'], width={'회의': 220, '결론': 280}, sort='-일시')
p.view(meet, '달력', 'calendar', date='일시', show=['종류'])
p.view(meet, '종류별', 'board', by='종류', show=['일시', '결론'])
p.view(todo, '남은 일', show=['상태', '담당', '마감', '나온 회의'], width={'할 일': 260}, filter=open_(), sort='마감')
p.view(todo, '담당별', 'table', by='담당', show=['상태', '마감', '나온 회의'], sort='마감')
p.write(home, '## 최근 회의')
p.show(home, meet, '최근 회의', 'gallery', show=['일시', '종류', '결론'], sort='-일시', size='small')
p.write(home, '## 회의에서 나온 할 일')
p.show(home, todo, '남은 일', 'table', filter=open_(), sort='마감', show=['상태', '담당', '마감', '나온 회의'], width={'할 일': 230, '상태': 100, '담당': 90, '마감': 110, '나온 회의': 170})
p.save(sys.argv[2])
