"""Investor pitch, 12 slides, 10 minutes. '가득': 돌아오는 빈 트럭에 짐을 싣는 서비스.
Idea: a truck that starts empty and is full at the last slide. It is the page mark, the step pictures and the chart: a load rate of 57% is a truck drawn 57% full."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import Deck


def truck(d, w, h, t, line='ink', load='brand', cab='ink'):
    """The motif: a cargo box that holds t of its load. Works from 88 px to the full width of a slide."""
    s = min(w / 200, h / 100)
    ox, oy = (w - 200 * s) / 2, (h - 100 * s) / 2
    X, Y, R = (lambda v: round(ox + v * s, 2)), (lambda v: round(oy + v * s, 2)), (lambda v: max(1, round(v * s, 2)))
    n = 18
    boxes = [d.rect(R(20.3), R(17.3), load, R(1.2), name='짐').at(X(9 + (i // 3) * 22), Y(12 + (2 - i % 3) * 19)) for i in range(n) if i < round(t * n)]
    return d.free(w, h, d.rect(R(138), R(62), 'surface', R(3), name='짐칸', stroke=d._c(line), strokeWeight=max(2, R(2)), strokeAlign='inside').at(X(5), Y(9)), boxes,
                  d.path(f'M{X(147)} {Y(71)}V{Y(26)}H{X(172)}L{X(192)} {Y(48)}V{Y(71)}Z', fill=cab, name='운전석'), d.path(f'M{X(167)} {Y(32)}H{X(171)}L{X(184)} {Y(47)}H{X(167)}Z', fill='art1', name='창'), d.rect(R(190), R(6), cab, R(2), name='차대').at(X(4), Y(70)),
                  [part for cx in (32, 52, 166) for part in (d.oval(R(22), fill=cab, name='바퀴').at(X(cx - 11), Y(70)), d.oval(R(8), fill='surface', name='휠').at(X(cx - 4), Y(77)))], name='트럭', clip=False)


d = Deck('civic', name='가득', motif=truck, footer='가득 투자 설명', theme_changes=dict(light='F1EEE8 FFFFFF E4DFD5 1E1B17 FF5A1F 1F4FD8', art='E4DFD5 FFB08A FF5A1F 1E1B17 FFFFFF 1F4FD8', display=('Gothic A1', 'Black', 'Noto Sans CJK KR', 'Black'), radius=(4, 8, 12, 8), shape='line'))
road = lambda y: [d.rect(1920, 6, 'ink', 0, name='길').at(0, y)]

d.cover('돌아오는 트럭은\n비어 있습니다', '돌아가는 길에 짐을 싣는 화물 연결 서비스, 가득', kind='시리즈 A 투자 설명', meta='2027. 1. 21.   대표 한지석', look='type', size=150,
        art=lambda d, w, h: d.free(w, h, road(912), truck(d, 860, 430, 0).at(950, 516), name='빈 트럭'),
        notes='인사하고 바로 시작한다. "어젯밤 부산에서 서울로 올라온 트럭 열 대 가운데 네 대는 비어 있었습니다."', minutes=.5)
d.number('43', '%', '화물차가 빈 채로\n달리는 거리', '서울과 부산을 오가는 5톤 이상 트럭 기준입니다. 갈 때 싣고, 올 때 비웁니다.', side=lambda d, w, h: d.col(truck(d, 640, 320, 1), truck(d, 640, 320, 0), gap=20, w=700), section='문제',
         source='가득 운행 기록 분석, 2026년 1월에서 11월, 트럭 612대', notes='위 트럭은 내려가는 길, 아래 트럭은 올라오는 길이다. 손으로 짚어 준다.', minutes=1)
d.chart('빈 차로 돌아오면 기사 몫의 절반이 사라집니다', lambda d, w, h: d.waterfall([('받은 운임', 62), ('기름', -21), ('통행료', -6), ('빈 차 회송', -18), ('남는 돈', None)], w, h, 28, fmt=lambda v: f'{v:+}만'), so=('18만 원', '돌아오는 길에 그냥 쓰는 돈입니다. 짐만 있으면 남는 돈이 35만 원이 됩니다.'),
        source='서울-부산 왕복 1회, 5톤 트럭 평균, 만 원. 가득 운행 기록 2026년 11월', notes='62에서 시작해 17에서 끝난다. 18만 원을 되찾는 것이 우리 사업이다.', minutes=1)
d.process('짐을 내리기 전에 돌아갈 짐이 정해집니다', [('떠날 때', '도착지와 도착 시각만 알려 주면 됩니다.'), ('가는 동안', '돌아오는 길목의 짐 세 건을 골라 보냅니다.'), ('내린 뒤', '30분 안에 실을 수 있는 짐만 남깁니다.')], section='해법', mark=lambda d, w, h, t: truck(d, 420, 260, t),
          notes='기사는 도착지만 말한다. 나머지는 우리가 한다. 고르는 기준은 우회 15분 이내다.', minutes=1)
with d.ui():
    pick = d.phone(d.text('부산에서 돌아가는 길', 'label', 'ink2'), d.text('실을 수 있는 짐 3건', 'h1'), d.map(353, 210, [(.18, .78, '부산'), (.46, .45, '칠곡', True), (.82, .16, '서울')], [0, 1, 2]),
                   d.card(d.row(d.col(d.text('칠곡 → 이천', 'strong'), d.text('종이 상자 6팔레트 · 우회 9분', 'label', 'ink2'), gap=2, w='fill'), d.text('24만 원', 'h3', 'brandText'), gap=8), d.button('이 짐 싣기', w='fill', size='M'), pad=16), d.card(d.row(d.col(d.text('김천 → 용인', 'strong'), d.text('음료 4팔레트 · 우회 14분', 'label', 'ink2'), gap=2, w='fill'), d.text('19만 원', 'h3'), gap=8), pad=16), header=d.appbar('', right='bell'), gap=14)
    done = d.phone(truck(d, 353, 180, .86), d.text('이번 달 86% 채웠어요', 'h1'), d.keyvals([('돌아오는 길에 실은 짐', '11번'), ('더 번 돈', '231만 원'), ('아낀 기름', '310L')]), d.bars(['8월', '9월', '10월', '11월'], [57, 68, 79, 86], 353, 170, highlight=3, fmt=lambda v: f'{v}%'), header=d.appbar('내 트럭', big=True))
d.product('기사는 한 번만 고릅니다', [pick, done], [('짐 고르기', '우회 거리와 운임을 함께 보여 주고, 한 번 누르면 배차가 끝납니다.'), ('내 트럭', '얼마나 채웠고 얼마를 더 벌었는지 달마다 보여 줍니다.')], section='제품', notes='실제 앱 화면이다. 시연은 질문 시간에 한다.', minutes=1)
d.chart('가득을 쓴 트럭은 넉 달 만에 86%를 채웁니다', lambda d, w, h: d.marks(['쓰기 전', '한 달', '두 달', '넉 달'], [57, 68, 79, 100 * .86], w, h, highlight=3, fmt=lambda v: f'{v:.0f}%', mark=lambda d, w, h, t: truck(d, w, h, t * .86), aspect=.5), section='성과',
        source='2026년 7월에 가입한 트럭 148대의 거리 기준 적재율. 그림의 짐칸은 비율대로 그렸습니다.', notes='트럭 그림의 짐이 곧 수치다. 같은 148대를 넉 달 동안 따라간 결과라는 점을 강조한다.', minutes=1)
d.chart('연결 건수는 다섯 달에 여섯 배가 됐습니다', lambda d, w, h: d.bars(['7월', '8월', '9월', '10월', '11월'], [310, 520, 890, 1340, 1870], w, h, highlight=4, fs=28), so=('74%', '한 번 쓴 기사가 다음 달에도 씁니다.'), source='월 연결 건수, 가득, 2026년', notes='광고비는 쓰지 않았다. 새 기사의 61%는 동료 소개로 왔다.', minutes=1)
d.diagram('운임의 8%만 받습니다', {'shipper': (0, 40, 340, 150, '화주', '짐과 날짜를 올립니다'), 'gadeuk': (650, 210, 380, 200, '가득', '길목과 시각으로 짝을 찾습니다', 'brand'), 'driver': (1340, 40, 340, 150, '기사', '돌아가는 길에 싣습니다'), 'pay': (650, 480, 380, 120, '안심 결제', '도착하면 다음 날 지급', 'dashed')},
          [('shipper', 'gadeuk', '운임 24만'), ('gadeuk', 'driver', '22만 800원'), ('gadeuk', 'pay', '')], section='사업', notes='화주가 낸 24만 원 가운데 1만 9,200원이 우리 매출이다. 기사는 다음 날 돈을 받는다. 지금 업계는 평균 40일이다.', minutes=1)
d.table_slide('전화 배차보다 빠르고, 떼는 돈은 절반입니다', [('', 'fill'), ('전화 배차', 330, 'r'), ('화물 게시판', 330, 'r'), ('가득', 330, 'r')], [['짐을 찾는 시간', '2시간 10분', '1시간 20분', '6분'], ['수수료', '15%', '월 9만 원', '8%'], ['돈 받는 날', '40일 뒤', '30일 뒤', '다음 날'], ['돌아오는 길 추천', None, None, '있음']], focus=3, source='기사 57명 면접, 2026년 10월', notes='비어 있는 칸은 그 기능이 없다는 뜻이다.', minutes=.5)
d.roadmap('투자금은 길을 늘리는 데 씁니다', ['2027년 상반기', '하반기', '2028년 상반기', '하반기'], [('노선', [(0, 1, '경부선', True), (1, 1.5, '호남선, 중앙선'), (2.5, 1.5, '전국')]), ('기사', [(0, 1, '2,000명'), (1, 1, '5,000명'), (2, 2, '12,000명', True)]), ('제품', [(.3, 1.2, '냉장 화물'), (1.7, 1.6, '화주 정산 연동')])], section='계획', now=.1, notes='호남선은 이미 화주 세 곳과 이야기가 끝났다.', minutes=1)
d.team('트럭과 데이터를 모두 아는 사람들입니다', [('한지석', '대표', '화물 운송 12년. 직접 25톤을 몰았습니다.', 2), ('유나경', '기술', '길 찾기 서비스에서 도착 시각 예측을 만들었습니다.', 3), ('도재민', '화주 영업', '제조사 물류팀에서 운송사 80곳을 관리했습니다.', 5)], section='팀', notes='세 사람 모두 전일 근무하고 있다.', minutes=.5)
d.close('빈 트럭을\n함께 채워 주세요', [('시리즈 A 30억 원', '3월 말까지'), ('화주 소개', '식품, 종이, 음료'), ('다음 만남', '실제 배차 현장에서')], 'jiseok@gadeuk.example   010-0000-0000', bg='brand', art=lambda d, w, h: d.free(w, h, truck(d, 780, 390, 1, line='onBrand', load='art2', cab='onBrand').at(-80, 500), d.rect(800, 6, 'onBrand', 0, name='길').at(-80, 860)), notes='트럭이 가득 찼다. 금액보다 화주 소개를 먼저 부탁한다.', minutes=.5)
d.save(sys.argv[1] if len(sys.argv) > 1 else 'out/deck_pitch.figcraft')
