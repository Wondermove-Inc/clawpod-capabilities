"""한 묶음의 일을 스프린트까지: 에픽, 스토리와 작업, 막는 관계. python3 sprint.py <project key> <board id> <plan.json> [epic story task type names]"""
import datetime
import sys
sys.path.insert(0, __file__.rsplit('/', 2)[0])
from atlassian_kit import *

project, board, out = sys.argv[1:4]
EPIC, STORY, TASK = sys.argv[4:7] or ('Epic', 'Story', 'Task')
POINTS = 'customfield_10016'      # 이 사이트의 점수 칸: /rest/api/3/issue/createmeta/<project>/issuetypes/<id>
monday = datetime.date.today() + datetime.timedelta(7 - datetime.date.today().weekday()); day = lambda n: (monday + datetime.timedelta(n)).isoformat()
p = Plan()

epic = p.issue(project, EPIC, '간편 결제로 결제 화면에서 나가는 손님 줄이기', '''
:::info
**목표:** 결제 화면에서 나간 비율 38% → 20%, {2027-02-15}까지
:::

카드 번호를 넣지 않고 지문 한 번으로 결제하게 합니다. 정기 결제와 해외 카드는 이번에 하지 않습니다.
''', labels=['결제'])


def item(kind, summary, why, done, due, points=None, priority='Medium'):
    return p.issue(project, kind, summary, f'{why}\n\n### 됐다고 말하는 조건\n' + '\n'.join(f'- [ ] {d}' for d in done), parent=epic, due=due, priority=priority, labels=['결제'], **({POINTS: points} if points and '--points' in sys.argv else {}))


contract = item(TASK, '결제사와 시험 계정 열기', '모든 개발이 이 계정을 기다립니다.', ['시험 계정으로 100원 결제와 취소가 된다'], day(1), 1, 'High')
pay = item(STORY, '간편 결제 두 가지로 결제한다', '카드가 옆에 없는 손님도 바로 삽니다.', ['두 방법 모두 결제와 취소가 된다', '두 번 눌러도 한 번만 결제된다'], day(7), 5, 'High')
last = item(STORY, '지난번에 쓴 결제 방법이 먼저 보인다', '다시 온 손님의 82%가 같은 방법을 고릅니다.', ['마지막 방법이 맨 위에 고른 상태로 보인다'], day(9), 3)
fail = item(STORY, '결제가 안 되면 다른 방법을 권한다', '실패한 손님의 절반이 그대로 나갑니다.', ['까닭을 한 줄로 알려 준다', '장바구니가 그대로 남는다'], day(10), 3)
stats = item(TASK, '결제 단계마다 나간 비율을 잰다', '줄었는지 알려면 먼저 재야 합니다.', ['단계별 숫자가 상황판에 보인다'], day(3), 2)
p.link(contract, pay, 'Blocks'); p.link(pay, last, 'Blocks'); p.link(pay, fail, 'Blocks')
p.sprint(board, '간편 결제 1', '간편 결제로 첫 주문이 끝까지 된다', day(0), day(11), [contract, stats, pay])
p.save(out)
