"""앱 소개 (8초, 세로): 화면을 코드로 그린 휴대폰 두 대. App film, screens drawn as art."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import packs as pk
s = Studio('앱 소개', '9:16', seconds=8)
INK, SUB, KEY, BG = '#14201B', '#6C7A73', '#12A150', '#F5F8F5'

def screen(name):
    return s.art('화면 ' + name, 390, 844, BG, px=2532).text('9:41', 34, 39, 16, INK, 'SemiBold')

home = screen('홈').text('안녕하세요, 서윤 님', 24, 108, 17, SUB, 'Medium').text('오늘 텃밭 소식', 24, 144, 28, INK, 'Bold')
home.rect(24, 172, 342, 196, KEY, 24).text('방울토마토', 48, 214, 20, '#FFFFFF', 'SemiBold').text('수확 3일 전', 48, 258, 34, '#FFFFFF', 'Bold').text('물은 내일 아침에 주세요', 48, 338, 16, '#D5F5E1', 'Medium')
home.circle(306, 284, 92, '#0C8841').circle(306, 288, 62, '#FF5A3C').poly([(300, 262), (306, 246), (312, 262), (328, 256), (314, 270), (298, 270), (284, 256)], '#BDF0CF')
for i, (a, b, c, d) in enumerate((('흙 습도', '62%', '적당해요', '#3D8BFF'), ('햇빛', '5.4시간', '어제보다 40분 많아요', '#FFB020'), ('기온', '21도', '오늘 밤 12도까지', '#FF6A4D'))):
    y = 396 + i * 100
    home.rect(24, y, 342, 84, '#FFFFFF', 20).circle(66, y + 42, 44, d, 24).text(a, 104, y + 37, 16, SUB, 'Medium').text(b, 104, y + 64, 22, INK, 'Bold').text(c, 346, y + 51, 14, SUB, 'Medium', 'right')
home.rect(24, 726, 342, 60, INK, 30).text('물 주기 예약', 195, 763, 18, '#FFFFFF', 'SemiBold', 'center')

pick = screen('기록').text('이번 주 수확', 24, 118, 28, INK, 'Bold').text('4.2 kg', 24, 176, 46, KEY, 'ExtraBold').text('지난주보다 1.1 kg 늘었어요', 24, 206, 16, SUB, 'Medium')
for i, (d, v) in enumerate(zip('월화수목금토일', (.3, .5, .4, .7, .6, 1., .7))):
    pick.rect(30 + i * 49, 470 - 210 * v, 34, 210 * v, KEY if v == 1 else '#CFE9D8', 10).text(d, 47 + i * 49, 496, 15, SUB, 'Medium', 'center')
for i, (a, b) in enumerate((('상추', '1.6 kg'), ('방울토마토', '1.5 kg'), ('오이', '1.1 kg'))):
    pick.rect(24, 536 + i * 80, 342, 66, '#FFFFFF', 18).text(a, 48, 576 + i * 80, 18, INK, 'SemiBold').text(b, 342, 576 + i * 80, 18, INK, 'Bold', 'right')

a, pa = pk.phone(s, '폰 1', screen=home, turn=-24)
b, pb = pk.phone(s, '폰 2', (52, 46, 0), screen=pick, turn=16)
both = s.group('폰', a, b, at=(0, 0, 0))
s.stage('soft', a, color='#BFE6CC')
s.drop(a, (-.25, 1.0), 190, ease='land'); s.turn(a, (-.2, 1.7), frm=170, ease='land')
s.move(b, (2.5, 3.7), frm=(150, 40, 0), ease='heavy'); s.turn(b, (2.5, 3.9), frm=-120, ease='land')
s.camera(a, lens=85, turn=-20, up=4, fill=.66, place=(.5, .44), fstop=8, time=(0, 2.5), to={'turn': -10, 'fill': .72}, ease='even')
s.camera(both, lens=85, turn=6, up=6, fill=.86, place=(.5, .43), fstop=11, time=(2.5, 5.2), to={'turn': -4}, ease='even')
s.camera(pa['screen'], lens=100, turn=-34, up=2, fill=1.55, place=(.60, .30), fstop=5.6, time=(5.2, 6.4), to={'turn': -26, 'place': (.60, .38)}, ease='even')
s.camera(both, lens=85, turn=-12, up=5, fill=.90, place=(.5, .40), fstop=11, time=(6.4, 8), to={'turn': -2, 'fill': .84}, ease='land')
for t in ((.5, 2.5), (6.6, 8)):
    s.title('베란다 텃밭이\n말을 걸어요', (.5, .90), 5.4, '#123A25', 'ExtraBold', time=t, leading=1.25)
s.title('텃밭일기 앱', (.5, .055), 2.6, '#123A25', 'Bold', time=(6.8, 8))
s.render()
