"""Low-fidelity set that looks deliberate: 구민 체육센터 수영 강습 신청.
Idea: grey says 'not decided', one blue says 'talk about this'. Numbered blue notes carry the questions for the meeting, handwriting keeps anyone from reviewing the colours."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import Kit

k = Kit('wire', name='수영 강습 신청')


def bars(*widths, h=10):
    """Copy that is not written yet."""
    return k.col([k.rect(w, h, 'art2', 3, name='글 자리') for w in widths], gap=8, name='글 자리')


def picture(w, h, what):
    return k.free(w, h, k.path(f'M0 0L{w} {h}M{w} 0L0 {h}', stroke='art2', weight=1, name='엑스'), k.row(k.text(what, 'caption', 'ink2'), pad=(4, 8), fill='canvas', name='무엇').at(12, h - 38), fill='sunken', name=f'그림: {what}')


def pin(n):
    return k.row(k.text(str(n), 'label', 'onAccent', weight='bold'), w=26, h=26, justify='center', fill='accent', radius='full', name=f'메모 {n}')


def step(name, notes, *kids, to=None, action=None, **o):
    """A screen with its notes under it."""
    s = k.phone_screen(name, *kids, header=k.appbar(name[3:], to='back'), footer=k.dock(k.button(action, w='fill', to=to)) if action else None, fixed=True, **o)
    s.p.update(stroke=k._c('lineStrong'), strokeWeight=1.5, strokeAlign='inside')
    memo = k.col([k.row(pin(n), k.text(t, 'note', 'accentText', w='fill'), gap=10, align='min', name=f'메모 {n}') for n, t in notes], gap=10, w=393, name='메모')
    return s, memo


flow = [
    step('1. 강습 찾기', [(1, '첫 화면에서 자리 남은 반만 보여줄까? 마감된 반도 보여주고 대기를 받을까?'), (2, '나이는 회원 정보에서 자동으로')], k.search('반 이름, 요일'), k.row(k.chips(['초급', '중급', '어린이'], 0), pin(2), gap=8),
         [k.card(k.row(k.col(k.text(a, 'strong'), k.text(b, 'label', 'ink2'), gap=2, w='fill'), k.badge(c, 'neutral'), gap=8), k.row(bars(150, 110), k.spacer(), pin(1) if i == 0 else None), pad=16, to='2. 반 살펴보기') for i, (a, b, c) in enumerate((('초급 새벽반', '월수금 06:00', '3자리'), ('초급 저녁반', '화목 19:00', '마감'), ('주말 초급반', '토 10:00', '11자리'), ('주말 가족반', '일 14:00', '6자리')))], gap=14),
    step('2. 반 살펴보기', [(3, '강사 사진 동의를 못 받으면 이 자리는?'), (4, '환불 규정은 신청 단추 바로 위에. 작년 민원 1위')], picture(353, 170, '수영장 사진'), k.text('초급 새벽반', 'h1'), k.keyvals([('요일', '월수금 06:00'), ('기간', '2월 1일부터 4주'), ('수강료', '62,000원')], gap=8), k.row(k.avatar('강사', 44), bars(170, 120), k.spacer(), pin(3), gap=12), k.row(k.text('환불 규정', 'strong', w='fill'), pin(4)), bars(340, 340, 210), action='신청하기', to='3. 신청서', gap=16),
    step('3. 신청서', [(5, '건강 질문은 최소한으로. 보건소 확인 필요'), (6, '감면 대상은 서류 없이 자동 확인이 목표')], k.steps(['신청서', '결제', '완료'], 0), k.input('이름', '회원 정보에서 채움', state='Disabled'), k.input('비상 연락처', placeholder='010-0000-0000'), k.row(k.text('건강 확인', 'strong', w='fill'), pin(5)), k.check('심장 질환이나 천식이 없습니다', False), k.row(k.check('수강료 감면을 받습니다', True, sub='다자녀, 65세 이상, 국가유공자'), pin(6), gap=8), action='결제로', to='4. 결제', gap=16),
    step('4. 결제', [(7, '10분 안에 결제하지 않으면 다음 대기자에게. 시계를 보여줄지 정하기')], k.steps(['신청서', '결제', '완료'], 1), k.row(k.icon('clock', 20), k.text('09:41 남음', 'h2', w='fill'), pin(7), gap=8), k.check('신용카드', True, round=True), k.check('지역사랑상품권', False, round=True), k.keyvals([('수강료', '62,000원'), ('감면 30%', '-18,600원')], ('낼 금액', '43,400원')), action='43,400원 결제', to='5. 완료', gap=18),
    step('5. 완료', [(8, '준비물 안내가 핵심. 수모 색이 반마다 다름')], k.spacer(24), k.row(k.icon('circle-check', 56), justify='center'), k.text('신청을 마쳤습니다', 'h1', align='center'), k.text('첫 수업은 2월 1일 월요일 06:00입니다', 'body', 'ink2', align='center'), k.card(k.row(k.text('챙겨 올 것', 'strong', w='fill'), pin(8)), k.listrow('노란 수모', '초급반 색', trailing=None), k.listrow('수영복과 물안경', trailing=None, line=False), gap=4), action='달력에 넣기', gap=16),
]
k.page('화면 흐름', '#FFFFFF')
k.section('수영 강습 신청, 처음부터 끝까지', '회색은 아직 정하지 않은 것, 파란 번호는 1월 20일 회의에서 정할 것입니다. 색과 글꼴은 보지 말아 주세요.', gap=90)
for s, memo in flow:
    k.place(s, s.name)
k.section('회의에서 정할 것', gap=90)
for i, (s, memo) in enumerate(flow):
    k.place(memo, f'{i + 1}번 화면 메모')

k.page('길 지도', '#FFFFFF')
box = lambda t, tone='surface', w=170: k.row(k.text(t, 'strong', align='center', w='fill'), w=w, h=64, justify='center', pad=(0, 12), fill=tone, stroke='lineStrong', radius='md', name=t)
line = lambda d: k.path(d, stroke='lineStrong', weight=2, name='길')
no = lambda d: k.path(d, stroke='accent', weight=2, dashes=[7, 6], name='다른 길')
k.frame('신청이 갈라지는 곳', 1250, 470, box('강습 찾기').at(40, 120), box('반 살펴보기').at(290, 120), box('신청서').at(540, 120), box('결제').at(790, 120), box('완료', 'sunken').at(1040, 120), box('대기 신청').at(290, 320), box('자리 나면 문자').at(540, 320), box('10분 지나면 취소').at(790, 320),
        [line(f'M{x} 152H{x + 74}M{x + 64} 146L{x + 76} 152L{x + 64} 158') for x in (212, 462, 712, 962)], no('M375 186V314M369 304L375 316L381 304'), no('M462 352H534M524 346L536 352L524 358'), no('M625 318V192M619 202L625 190L631 202'), no('M875 186V314M869 304L875 316L881 304'), no('M788 366H716M726 360L714 366L726 372'),
        k.text('자리가 없으면', 'note', 'accentText').at(388, 236), k.text('문자를 받으면 신청서부터', 'note', 'accentText').at(640, 236), k.text('시간이 지나면 다음 대기자에게', 'note', 'accentText').at(800, 396), k.text('실선은 대부분의 사람이 가는 길, 파란 점선은 갈라지는 길입니다.', 'label', 'ink2').at(40, 40), layout=None)
k.save(sys.argv[1] if len(sys.argv) > 1 else 'out/wireframe.figcraft', foundations=False)
