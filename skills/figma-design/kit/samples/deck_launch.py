"""Product launch keynote, 10 slides, about 12 minutes. 상담사용 헤드셋 '고요'.
Idea: the talk itself gets quieter. One line runs through the deck: noise on the cover, almost still on the last slide. It is the page mark, the process picture and the chart."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import Deck


def noise(d, w, h, t, color='brand', weight=None, n=90, fade=False):
    """The motif: a line of noise that calms as t goes to 1. fade=True calms from left to right instead."""
    rng, pts = random.Random(7), []
    for i in range(n + 1):
        u = i / n
        loud = (1 - u) ** 1.6 if fade else 1 - t
        jag = rng.uniform(-1, 1) * loud
        calm = math.sin(u * math.pi * 6) * .10 * (1 - loud * .6)
        pts.append((u * w, h / 2 + (jag * .92 + calm) * h / 2))
    line = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
    return d.free(w, h, d.path(line, stroke=color, weight=weight or max(3, h / 40), name='소리'), name='소리 선', clip=False)


def headset(d, w, h):
    """The product, drawn large: band, cushion, ear cup with a light ring, microphone arm."""
    s = min(w, h) / 100
    shapes = [('l', 'M20 56V46C20 4 80 4 80 46V56', '#2B2E36', 8), ('l', 'M22 40C26 12 74 12 78 40', '#4A4E59', 2.4), ('r', 11, 48, 20, 36, 10, '#3A3D47'), ('r', 69, 48, 20, 36, 10, '#3A3D47'),
              ('r', 25, 51, 8, 30, 4, '#1A1C21'), ('r', 67, 51, 8, 30, 4, '#1A1C21'), ('o', 17.5, 66, 5, 9, 'brand'), ('o', 17.5, 66, 3.4, 7, '#3A3D47'), ('l', 'M16 82C18 94 34 96 45 91', '#3A3D47', 3), ('r', 43, 86.5, 11, 7, 3.5, 'brand')]
    return d.free(w, h, d.oval(round(84 * s), fill='#1C1F26', name='받침 빛').at(round((w - 84 * s) / 2), round((h - 84 * s) / 2)), d._shapes(shapes, s, (w - 100 * s) / 2, (h - 100 * s) / 2), name='고요 헤드셋', clip=False)


d = Deck('night', name='고요', motif=noise, footer='고요 출시 발표')

d.cover('조용해야\n들립니다', '상담사를 위한 첫 헤드셋, 고요', meta='2027. 3. 9.   귀담 주식회사', look='full', size=190,
        art=lambda d, w, h: d.free(w, h, noise(d, w + 40, 400, 0, fade=True, weight=7, n=150).at(-20, 60)),
        notes='불이 꺼지고 콜센터 녹음이 10초 흐른다. 소리가 멎은 뒤 말을 시작한다.\n"방금 들으신 건 어제 오후 세 시, 저희 고객사 상담실 소리입니다."', minutes=1)

d.number('6.7', '시간', '상담사가 하루에 듣는\n다른 사람의 목소리', '옆자리 통화, 키보드, 냉난방기. 고객 목소리는 그 사이로 들어옵니다.', section='소음',
         side=lambda d, w, h: noise(d, w, h, .1, 'accent', 6), source='귀담 측정, 2026년 9월, 상담센터 3곳 상담사 48명의 근무일 평균',
         notes='6.7시간은 근무 시간 8시간에서 식사와 휴식을 뺀 거의 전부다. 숫자를 말한 뒤 잠깐 쉰다.', minutes=1)

d.statement('볼륨을 키우면\n소음도 커집니다', '지금까지의 헤드셋은 고객 목소리와 옆자리 목소리를 함께 키웠습니다.', extra=[noise(d, 1960, 420, .25, 'accent', 6, n=170).at(-20, 60)], notes='청중에게 묻는다. "통화가 안 들릴 때 무엇을 하시나요?" 대부분 볼륨을 올린다고 답한다.', minutes=1)

stage = d.slide('고요 공개', headset(d, 980, 980).at(840, 50), d.col(d.text('고요', 'display', size=230, name='제품 이름'), d.text('옆자리 소리는 지우고\n고객 목소리만 남깁니다', 'h2'), gap=20, w=800).at(120, 300), d.text('무게 128g · 한 번 충전 22시간 · 유무선 겸용', 'label', 'ink2').at(120, 860),
                section='고요', notes='무대 조명이 실제 제품을 비춘다. 제품을 들고 10초 동안 말하지 않는다. 무게와 배터리는 읽지 않고 화면에 맡긴다.', minutes=1.5)

d.process('목소리의 주인을 가려내는 데 0.02초가 걸립니다', [('듣는다', '마이크 여섯 개가 방향과 거리를 함께 잽니다.'), ('가른다', '통화 상대와 주변 사람의 목소리를 나눕니다.'), ('지운다', '주변 목소리만 뒤집어 상쇄합니다.')],
          mark=lambda d, w, h, t: noise(d, 420, 150, t * .98, weight=5, n=60), notes='선을 가리키며 설명한다. 기술 용어는 쓰지 않는다. 질문이 나오면 시연 부스로 안내한다.', minutes=1.5)

hours = ['9시', '10시', '11시', '12시', '13시', '14시', '15시', '16시', '17시']
d.chart('오후 세 시에도 귀에 닿는 소음은 38dB입니다', lambda d, w, h: d.lines(hours, [('일반 헤드셋', [58, 61, 64, 60, 62, 66, 69, 67, 63], 'ink3', False), ('고요', [37, 37, 38, 36, 37, 38, 38, 38, 37], 'brandText')], w, h, fmt=lambda v: f'{v}dB', fs=26, zero=False, dots=[(0, 6, '가장 시끄러운 시각 69dB')]),
        so=('-31dB', '같은 자리, 같은 시각의 차이입니다. 시끄러운 식당이 도서관이 되는 만큼입니다.'), source='귀담 측정, 2026년 11월, 상담센터 한 곳에서 이틀 동안 착용. 귀 안쪽 마이크 기준', section='증거',
        notes='69와 38만 읽는다. 31dB는 소리 에너지로 천 배가 넘는 차이라고 덧붙인다.', minutes=1.5)

with d.ui():        # parts at phone size, then enlarged so the back row can read them
    ear = d.closeup(d.row(d.col(d.text('지금 내 귀', 'label', 'ink2'), d.row(d.text('37', 'num', size=92, height=110), d.text('dB', 'h2', 'ink2'), gap=6, align='baseline'), gap=0), d.badge('고요 켜짐', 'brand'), align='min'), noise(d, 410, 70, .9, weight=4),
                    d.segmented(['끄기', '주변 듣기', '고요'], 2), d.keyvals([('오늘 통화', '64건'), ('지운 소음', '5시간 12분')], gap=10), d.notice('다음 휴식까지 25분 남았습니다', 'brand', icon='clock'), w=880, h=860, zoom=1.95)
d.product('귀를 쉬게 할 때를\n알려 줍니다', [ear], [('상담사는', '지금 듣는 소리와 쉴 시간을 봅니다.'), ('팀장은', '동의한 사람의 소음만 봅니다. 통화 내용은 저장하지 않습니다.')], section='앱',
          notes='화면은 두 배로 키운 것이다. 개인별 소음은 본인 동의가 있을 때만 팀장에게 보인다는 점을 꼭 말한다.', minutes=1.5)

d.quote('퇴근하고 집에 가면\n텔레비전을 못 켰어요.\n요즘은 음악을 들어요.', '이하윤', '7년 차 상담사, 시범 사용 5주', face=9, bg='canvas', notes='본인 허락을 받은 인터뷰다. 이름은 가명이라고 밝힌다.', minutes=1)

d.table_slide('가격은 그대로, 귀는 훨씬 조용합니다', [('', 'fill'), ('일반 업무용', 420, 'r'), ('고요', 420, 'r')], [['가격', '179,000원', '179,000원'], ['귀에 닿는 소음', '69dB', '38dB'], ['무게', '165g', '128g'], ['연속 사용', '14시간', '22시간'], ['이어 패드 교체', '유상', '2년 무상']], selected=1, focus=2, source='일반 업무용은 국내 판매 상위 3개 제품의 평균, 2026년 12월 귀담 조사',
              section='가격', notes='가격을 먼저 읽고, 강조한 줄로 넘어간다. 도매가 문의는 발표 뒤에 받는다.', minutes=1)

d.close('3월 23일,\n상담실이 조용해집니다', [('헤드셋 30개까지 2주 무료 체험', '오늘부터 신청'), ('기업 구매 상담', '3월 12일부터')], 'goyo@gwidam.example   02-0000-0000', bg='canvas', extra=[noise(d, 1960, 170, 1, weight=7, n=170).at(-20, 700)],
        notes='마지막 선은 거의 움직이지 않는다. 신청 화면을 띄운 채 질문을 받는다.', minutes=1)

d.save(sys.argv[1] if len(sys.argv) > 1 else 'out/deck_launch.figcraft')
