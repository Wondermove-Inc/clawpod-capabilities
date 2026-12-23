"""Marketing page at 1440 and 390 from one script. '파도채', a two-room house by the sea.
Idea: the horizon. One hairline runs across the page at the height of the sea, headings hang from it, and the tide table replaces the usual row of feature cards."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from figkit import Kit

P = lambda name: f'{HERE}/photos/{name}.jpg'
k = Kit('gallery', name='파도채', platform='web')
TIDE = [('06:12', '만조', 6.8), ('12:40', '간조', 1.1), ('18:55', '만조', 7.2), ('01:03', '간조', 0.8)]


def tide(w, h, fs=14):
    """Tomorrow's tide as one curve; the numbers sit on the turning points."""
    n = len(TIDE)
    X, Y = (lambda i: w * (i + .5) / n), (lambda v: h * .30 + (7.6 - v) / 7.6 * h * .42)
    pts = [(0, Y(4))] + [(X(i), Y(t[2])) for i, t in enumerate(TIDE)] + [(w, Y(4))]
    d = f'M{pts[0][0]:.0f} {pts[0][1]:.0f}' + ''.join(f'C{(a + c) / 2:.0f} {b:.0f} {(a + c) / 2:.0f} {e:.0f} {c:.0f} {e:.0f}' for (a, b), (c, e) in zip(pts, pts[1:]))
    kids = [k.path(d + f'V{h}H0Z', fill='art1', name='바다'), k.path(d, stroke='art3', weight=2, name='물결')]
    for i, (time, name, v) in enumerate(TIDE):
        top = Y(v) - fs * 3.6 if name == '만조' else Y(v) + fs * .8        # high tide above the line, low tide in the water
        kids += [k.oval(9, fill='accent').at(round(X(i) - 4), round(Y(v) - 4)), k.col(k.text(f'{time} {name}', 'label', weight='bold', size=fs, align='center'), k.text(f'{v}m', 'caption', 'ink2', align='center'), w=round(w / n), gap=0, name=time).at(round(X(i) - w / n / 2), round(top))]
    return k.free(w, h, kids, name='물때표')


def page(name, W):
    big = W > 900
    M = 120 if big else 24
    two = (lambda *c, **o: k.row(*c, gap=80, align='min', **o)) if big else (lambda *c, **o: k.col(*c, gap=28, **o))
    h = lambda s, size=None: k.text(s, 'h1', size=size or (48 if big else 30))
    logo = k.text('파도채', 'h2', '#FFFFFF', weight='display')
    nav = k.row(logo, k.spacer(), [k.text(t, 'label', '#FFFFFF', size=15) for t in ('집', '바다', '가는 길')] if big else k.icon('menu', 24, '#FFFFFF'), k.button('빈 날짜 보기', 'light', 'M') if big else None, gap=36, name='메뉴')
    hero = k.photo(P('sea-calm'), nav, k.spacer(), k.text('물이 빠지면\n마당이 넓어집니다', 'display', '#FFFFFF', size=104 if big else 46), k.row(k.text('서해 끝 마을, 하루 두 팀만 묵는 집', 'body', '#FFFFFF', size=20 if big else 16, w='fill'), k.text('↓ 내일의 물때', 'label', '#FFFFFF') if big else None, gap=24), h=820 if big else 620, scrim='full', pad=(32, M) if big else (24, M), gap=20, name='첫 화면')
    fact = lambda n, u, s: k.col(k.row(k.text(n, 'num', size=56 if big else 40), k.text(u, 'label', 'ink2'), gap=6, align='baseline'), k.text(s, 'body', 'ink2'), gap=4)
    sea = k.col(two(h('바다의 시간에 맞춰\n하루가 갑니다').set(w=560 if big else 'fill'), k.text('간조에는 마당 앞 갯벌로 걸어 나가고, 만조에는 마루에 앉아 물이 차오르는 것을 봅니다. 아침 식사는 그날의 물때에 맞춰 드립니다.', 'body', size=18 if big else None)), tide(W - 2 * M, 300 if big else 240, 16 if big else 13), k.text('1월 15일 금요일, 파도채 앞바다. 바다 상태에 따라 실제와 다를 수 있습니다.', 'caption', 'ink2'), pad=(120, M) if big else (64, M), gap=48 if big else 28, name='물때')
    room = lambda photo, name, text, price, H: k.col(k.photo(P(photo), h=H, name=name), k.row(k.text(name, 'h2', w='fill'), k.text(price, 'strong'), gap=16, align='baseline'), k.text(text, 'body', 'ink2'), gap=12, name=name)
    a, b = room('room-window', '물방', '마루에서 바다까지 스물네 걸음. 창 하나에 바다만 들어옵니다. 두 사람.', '1박 24만 원', 520 if big else 260), room('room-concrete', '돌방', '옛 소금 창고의 벽을 그대로 두었습니다. 긴 책상과 벽난로. 네 사람까지.', '1박 31만 원', 380 if big else 260)
    rooms = k.col(h('방은 둘입니다'), k.row(a.set(w=690), k.col(k.spacer(120), b), gap=60, align='min') if big else [a, b], pad=[0, M, 120, M] if big else [0, M, 64, M], gap=48 if big else 28, name='방')
    morning = two(k.photo(P('breakfast'), w=600 if big else 'fill', h=460 if big else 240), k.col(h('아침은 아홉 시,\n물때가 이르면 여덟 시'), k.text('마을 방앗간의 쌀과 앞바다에서 난 것으로 차립니다. 알레르기가 있으면 예약할 때 적어 주세요. 재료를 바꿔 드립니다.', 'body', size=18 if big else None), k.divider(), k.row(fact('2', '팀', '하루에 받는 손님'), fact('24', '걸음', '마루에서 바다까지'), gap=32, align='min'), gap=24), pad=(100, M) if big else (56, M), fill='sunken', name='아침')
    voice = k.col(k.text('“아이가 물이 언제 오냐고\n열 번쯤 물었어요.”', 'display', size=56 if big else 30), k.text('김하린, 2026년 11월에 이틀 묵음', 'label', 'ink2'), pad=(120, M) if big else (64, M), gap=24, name='손님 말')
    faq = k.col([k.col(k.row(k.text(q, 'h3', w='fill'), k.icon('minus' if ans else 'plus', 20), gap=16), k.text(ans, 'body', 'ink2') if ans else None, pad=(20, 0), gap=8, line='bottom', name=q) for q, ans in (('물때를 모르고 가도 되나요?', '네. 도착하는 날 저녁과 다음 날의 물때를 문자로 보내 드립니다.'), ('차 없이 갈 수 있나요?', None), ('취소하면 어떻게 되나요?', None))], gap=0, w='fill')
    ask = two(h('자주 묻는 것').set(w=420 if big else 'fill'), faq, pad=[0, M, 120, M] if big else [0, M, 64, M], name='질문')
    end = k.photo(P('sea-rocks'), k.text('2월은 여섯 밤 남았습니다', 'display', '#FFFFFF', size=64 if big else 34), k.text('가장 가까운 빈 날은 2월 3일 수요일입니다.', 'body', '#FFFFFF'), k.spacer(8), k.button('2월 3일 예약하기', 'light', 'L'), h=520 if big else 440, scrim='full', pad=(80, M) if big else (40, M), gap=14, name='예약')
    foot = (k.row if big else k.col)(k.text('파도채', 'strong', 'onInverse'), k.text('충남 바다군 끝마을길 7 · 대표 윤서진 · 041-000-0000', 'caption', 'onInverse', **({'w': 'fill'} if big else {})), k.text('이용 약관 · 개인정보 처리방침', 'caption', 'onInverse'), pad=(40, M), gap=24 if big else 8, fill='inverse', name='바닥글', **({} if big else {'align': 'min'}))
    k.frame(name, W, 'hug', hero, sea, rooms, morning, voice, ask, end, foot)


page('파도채 1440', 1440)
page('파도채 390', 390)
k.save(sys.argv[1] if len(sys.argv) > 1 else 'out/web_landing.figcraft', scale=1)
