"""Brand and strategy talk, 10 slides, 14 minutes. 파도채 운영 회의: 방을 늘릴까, 계절을 늘릴까.
Idea: the water line. The page mark is a tank that fills as the talk nears its decision; the occupancy chart is drawn as one tide, and photographs of the real place carry the rest."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from figkit import Deck

P = lambda name: f'{HERE}/photos/{name}.jpg'


def water(d, w, h, t, sea='art3', line='ink'):
    """The motif: water standing at t of the height, with one slow wave."""
    y, a = h * (1 - t), max(1.5, h * .035)
    top = 'L'.join(f'{w * i / 24:.1f} {y + math.sin(i / 24 * math.pi * 4) * a:.1f}' for i in range(25))
    return d.free(w, h, d.path(f'M{top}V{h}H0Z', fill=sea, name='물'), d.path(f'M{top}', stroke=line, weight=max(2, h / 60), name='수면'), name='물높이', clip=True)


def tank(d, w, h, t):
    """The same water in a frame, for the corner of each slide."""
    n = water(d, w, h, t)
    n.p.update(stroke=d._c('ink'), strokeWeight=2, strokeAlign='inside')
    return n


d = Deck('gallery', name='파도채', motif=tank, footer='파도채 2027 운영 회의')

d.cover('방을 늘릴까,\n계절을 늘릴까', '2027년 파도채가 고를 한 가지', kind='운영 회의', meta='2027. 1. 18.   윤서진', look='full', ink='#FFFFFF', size=150, art=lambda d, w, h: d.photo(P('sea-calm'), w=w, h=h, scrim='full'), notes='사진은 지난주 월요일 아침 마당에서 찍었다. 오늘 결정할 것은 하나다.', minutes=1)
d.statement('우리는 방을 파는 집이 아니라\n바다의 시간을 파는 집입니다', '손님 후기 214건 가운데 131건이 물때를 이야기했습니다. 방 이야기는 38건입니다.', size=68, art=lambda d, w, h: d.photo(P('room-window'), w=w, h=880), section='우리가 파는 것', notes='후기 두 개를 소리 내어 읽는다. 아이가 물이 언제 오냐고 물었다는 후기를 고른다.', minutes=1.5)
d.chart('바다가 추운 다섯 달, 방의 절반이 비었습니다', lambda d, w, h: d.lines([f'{m}월' for m in range(1, 13)], [('채운 밤', [31, 38, 52, 71, 84, 90, 96, 98, 91, 88, 57, 40], 'brandText')], w, h, fmt=lambda v: f'{v}%', fs=26, zero=True, ticks=[50, 100], dots=[(0, 7, '8월 98%')]), so=('44%', '11월에서 3월까지 채운 밤의 비율입니다. 나머지 일곱 달은 88%입니다.'),
        source='파도채 예약 장부, 2026년, 두 방 합계', section='비어 있는 때', notes='다섯 달 평균은 31, 38, 52, 57, 40을 더해 다섯으로 나눈 43.6이다.', minutes=2)
d.image(P('sea-rocks'), '겨울 바다는\n비수기가 아닙니다', '11월에 온 손님의 재방문은 41%, 8월에 온 손님은 12%입니다.', section='비어 있는 때', notes='잠깐 말을 멈추고 사진을 보게 한다.', minutes=1)
d.compare('방을 늘리면 여름이, 계절을 늘리면 겨울이 바뀝니다', ('방을 하나 더 짓는다', ['공사비 1억 8천만 원', '여름 석 달에만 더 팔림', '아침상을 세 팀이 나눔'], '11년 뒤 회수'), ('겨울을 판다', ['마루 난방과 창 교체 2,600만 원', '다섯 달 동안 하루 한 팀 더', '아침상은 지금 그대로'], '14개월 뒤 회수'), section='두 가지 길', source='시공 견적 2곳 평균과 2026년 객단가 27만 원 기준', notes='방을 늘리자는 의견을 낸 분이 먼저 말하게 한다.', minutes=2)
d.table_slide('겨울에만 하는 일을 네 가지로 좁혔습니다', [('무엇을', 'fill'), ('언제', 380), ('하루 비용', 260, 'r'), ('기대하는 밤', 260, 'r')], [['해 뜨는 물때 산책', '12월에서 2월', '0원', 34], ['굴 까는 저녁', '11월에서 2월', '38,000원', 41], ['돌방 벽난로와 책', '11월에서 3월', '12,000원', 29], ['혼자 오는 평일', '1월과 2월', '0원', 22]], selected=1, source='기대하는 밤은 후기 요청 수와 문의 전화 기록으로 어림한 값, 합계 126밤', section='겨울을 파는 법', notes='굴 까는 저녁부터 시작한다. 마을 어촌계와 이야기가 끝났다.', minutes=2)
with d.ui('web'):
    site = d.browser(d.col(d.photo(P('room-window'), d.text('창밖이 가장 조용한 달', 'display', '#FFFFFF', size=52), d.text('겨울 파도채, 11월 1일부터', 'body', '#FFFFFF'), h=430, scrim='full', pad=(36, 44)), d.row([d.col(d.text(a, 'h3'), d.text(b, 'label', 'ink2'), gap=4) for a, b in (('굴 까는 저녁', '금요일과 토요일, 두 사람 38,000원'), ('해 뜨는 물때 산책', '내일 오전 7:41에 나갑니다'), ('혼자 오는 평일', '1박 17만 원부터'))], gap=36, pad=(34, 44), align='min'), d.row(d.button('겨울 빈 날 보기', 'inverse', 'M'), pad=(0, 44)), gap=0, w='fill'), url='padochae.example/winter', w=1100, h=720)
d.product('첫 화면부터\n겨울로 바꿉니다', [site], [('지금', '여름 사진 한 장과 요금표'), ('11월부터', '그날의 물때와 겨울에만 하는 일')], section='겨울을 파는 법', notes='시안이다. 사진은 물방 창에서 찍은 것으로 바꾼다.', minutes=1)
d.quote('겨울에 가면 심심할 줄 알았는데\n물 들어오는 소리가\n이렇게 큰지 처음 알았어요.', '김하린', '2026년 11월, 이틀 묵음', photo=P('cliff'), notes='후기 원문 그대로다. 이름을 쓰는 데 동의를 받았다.', minutes=1)
d.roadmap('9월까지 고치고 11월에 엽니다', ['3-4월', '5-6월', '7-8월', '9-10월', '11-12월'], [('집', [(0, 2, '창 교체'), (3, 1, '마루 난방', True)]), ('마을', [(.5, 1.5, '어촌계 약속'), (3, 1, '굴 까기 연습')]), ('알리기', [(3, 1, '첫 화면 교체'), (4, 1, '겨울 문 열기', True)])], section='할 일', notes='7월과 8월에는 공사를 하지 않는다. 손님이 가장 많은 때다.', minutes=1.5)
d.close('올해는 방 대신\n겨울을 짓겠습니다', [('창 교체 견적 확정', '윤서진, 2월 5일'), ('어촌계와 굴 까기 일정', '이도현, 2월 12일'), ('첫 화면 시안 확정', '모두, 3월 회의')], bg='canvas', art=lambda d, w, h: d.photo(P('room-concrete'), w=w, h=h), notes='반대가 있으면 지금 말해 달라고 한다. 없으면 2월 5일까지 견적을 확정한다.', minutes=1)
d.save(sys.argv[1] if len(sys.argv) > 1 else 'out/deck_brand.figcraft')
