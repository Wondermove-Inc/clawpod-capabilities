"""Brand, social and print from one idea: 골목재즈 2027, a two-day jazz festival in old alleys.
Idea: the alley is the staff. Five lines run through every piece and the notes sit in the windows of the houses. The same drawing is the logo, the poster, the posts and the ticket."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import Kit

k = Kit('pop', name='골목재즈', platform='web', theme_changes=dict(light='FFF6E9 FFFFFF FFE7C7 171A3A 2D35C9 F2452E', art='FFC43D F2452E 2D35C9 171A3A FFF6E9 F79BB4', radius=(0, 0, 0, 0)))
SONG = [(0, 3.2, 1), (1, 2.1, 0), (2, 4.0, 1), (3, 1.2, 0), (4, 2.7, 1), (5, 3.6, 0), (6, 0.9, 1), (7, 2.3, 0)]        # (house, height on the staff, open window)
WALL = ['art1', 'art6', 'art2', 'art3', 'art1', 'art2', 'art6', 'art3']
ON_BLUE = ['art1', 'art6', 'art2', 'art5', 'art1', 'art2', 'art6', 'art5']        # no blue house on a blue ground


def alley(w, h, houses=8, line='art4', wall=WALL):
    """The motif: houses with gabled roofs, a note in each window, five staff lines running through all of them."""
    step, gap, kids = w / houses, h * .115, []
    base = h * .96
    y = lambda n: base - h * .16 - n * gap
    lw = max(2, round(h * .008))
    for i in range(houses):
        n, x = SONG[i % 8][1], i * step
        top = y(n) - h * .20
        kids.append(k.path(f'M{x:.1f} {base:.1f}V{top + step * .30:.1f}L{x + step / 2:.1f} {top:.1f}L{x + step:.1f} {top + step * .30:.1f}V{base:.1f}Z', fill=wall[i % 8], name='집'))
    kids += [k.rect(round(w), lw, line, name='오선').at(0, round(y(n))) for n in range(5)]
    for i in range(houses):
        n, x = SONG[i % 8][1], (i + .5) * step
        r = min(gap * .62, step * .24)
        kids += [k.oval(round(r * 2.3), round(r * 1.7), line, name='음표 머리', rotation=18).at(round(x - r * 1.15), round(y(n) - r * .85)), k.rect(max(3, round(r * .24)), round(gap * 2.4), line, name='음표 기둥').at(round(x + r * .82), round(y(n) - gap * 2.4))]
    return k.free(w, h, kids, name='골목 오선', clip=False)


def mark(size, ink='ink', stacked=True):
    """Wordmark with a small two-house staff."""
    word = k.text('골목\n재즈' if stacked else '골목재즈', 'display', ink, size=size, height=96, w=None)
    return k.row(alley(size * 2, size * 1.9, 2), word, gap=round(size * .28), align='max' if stacked else 'center', name='로고')


when, where = '10. 9.(토) - 10. 10.(일)', '바람동 옛 골목 여섯 곳'
k.page('인쇄', '#C9CBD0')
k.frame('포스터 A3', 842, 1191, k.text('골목\n재즈', 'display', size=336, height=92, track=-4, w=790).at(36, 20), alley(842 + 18, 470, 8).at(-9, 602), k.rect(860, 160, 'ink', name='바닥').at(-9, 1052),
        k.row(k.text('2027', 'display', 'art1', size=68, height=100, w=190), k.col(k.text(when, 'h2', 'onInverse', size=26), k.text(where, 'strong', 'onInverse', size=16), gap=2, w='fill'), k.col(k.text('무료 · 비가 와도 엽니다', 'strong', 'onInverse', size=16, align='right'), k.text('golmokjazz.example', 'label', 'onInverse', size=14, align='right'), gap=2, w=210), gap=20, w=766).at(38, 1086), layout=None)
k.frame('입장권 앞', 510, 198, k.rect(520, 208, 'brand', name='바탕').at(-5, -5), alley(330, 150, 5, line='art4', wall=ON_BLUE).at(0, 52), k.text('골목재즈', 'display', 'onBrand', size=54, height=100).at(24, 8), k.col(k.text('토요일', 'h2', size=26), k.text('10. 9. 오후 4시부터', 'label', size=13), k.spacer(), k.text('여섯 골목 어디든', 'label', weight='bold', size=13), k.text('No. 0427', 'caption', size=12), w=180, h=198, pad=20, gap=0, fill='art1').at(330, 0), layout=None)
k.frame('명함 앞', 255, 156, mark(44, 'onAccent').at(24, 42), layout=None, fill='accent')
k.frame('명함 뒤', 255, 156, k.text('오태경', 'h2', size=20).at(20, 18), k.text('공연 기획', 'label', size=11).at(20, 48), k.text('010-0000-0000\nhello@golmokjazz.example', 'caption', size=10).at(20, 104), layout=None)

k.page('소셜', '#C9CBD0')
k.frame('게시물 1 알림', 1080, 1350, k.text('이번 가을,\n골목이\n악보가 됩니다', 'display', 'onBrand', size=164, height=106, w=1000).at(64, 64), alley(1100, 680, 7, line='art4', wall=ON_BLUE).at(-10, 698), layout=None, fill='brand')
line_up = [('토 16:00', '우물 골목', '이수연 트리오'), ('토 18:30', '빨래터', '남산 브라스 여덟 사람'), ('토 20:00', '감나무집 마당', '정하늘 & 친구들'), ('일 15:00', '계단 골목', '바람동 주민 합주단'), ('일 17:30', '우물 골목', '김로운 콰르텟')]
k.frame('게시물 2 순서', 1080, 1350, k.text('어느 골목에서\n들을까요', 'display', size=112, height=108), k.col([k.row(k.text(t, 'h3', size=34, w=190), k.col(k.text(who, 'h2', size=44, lines=1), k.text(place, 'body', size=30), gap=0, w='fill'), gap=24, pad=(24, 0), align='min', stroke='ink', strokeSides=[3, 0, 0, 0], name=who) for t, place, who in line_up], gap=0), pad=64, gap=52, fill='art1')
k.frame('게시물 3 약속', 1080, 1350, k.text('주민이\n먼저입니다', 'display', 'onAccent', size=196, height=106), k.spacer(), [k.row(k.text(a, 'h2', 'onAccent', size=64, w=330), k.text(b, 'body', 'onAccent', size=40, w='fill'), gap=20, pad=[26, 0, 0, 0], stroke='onAccent', strokeSides=[4, 0, 0, 0]) for a, b in (('밤 9시', '마지막 곡이 끝납니다'), ('골목마다', '80명까지만 들어갑니다'), ('쓰레기', '가져온 분이 가져갑니다'))], pad=64, gap=28, fill='accent')
k.frame('스토리', 1080, 1920, k.text('내일\n4시', 'display', size=380, height=92, track=-4, w=1000).at(64, 260), k.text('우물 골목에서 첫 곡이 시작됩니다', 'h2', size=48, w=900).at(72, 990), alley(1100, 640, 6).at(-10, 1130), k.rect(1080, 180, 'ink').at(0, 1745), layout=None, fill='art6')

k.page('온라인', '#C9CBD0')
k.frame('링크 미리보기 1200x630', 1200, 630, k.text('골목재즈 2027', 'display', size=128, height=100, w=1100).at(56, 48), k.text(f'{when}   {where}', 'h2', size=34).at(60, 196), alley(1220, 360, 10).at(-10, 280), layout=None)
k.frame('띠 광고 728x90', 728, 90, alley(300, 100, 6, line='art4', wall=ON_BLUE).at(0, -6), k.text('골목이 악보가 됩니다', 'display', 'onBrand', size=30, height=110).at(320, 14), k.text(when, 'label', 'onBrand', size=15).at(320, 52), k.row(k.text('순서 보기', 'label', 'ink', weight='bold', size=15), w=104, h=44, justify='center', fill='art1').at(604, 23), layout=None, fill='brand')
k.frame('광고 300x250', 300, 250, k.text('골목이\n악보가 됩니다', 'display', size=44, height=108, w=280).at(18, 14), alley(310, 130, 5).at(-5, 122), k.row(k.text('순서 보기', 'label', 'onInverse', weight='bold', size=13), w=88, h=34, justify='center', fill='ink').at(196, 20), layout=None, fill='art1')
k.frame('광고 160x600', 160, 600, k.text('골목이\n악보가\n됩니다', 'display', 'onBrand', size=44, height=108, w=144).at(14, 18), k.text(when.replace(' - ', '\n'), 'label', 'onBrand', size=15).at(16, 180), k.row(k.text('순서 보기', 'label', 'ink', weight='bold', size=15), w=128, h=44, justify='center', fill='art1').at(16, 238), alley(170, 300, 2, wall=ON_BLUE).at(-5, 304), layout=None, fill='brand')
k.frame('광고 320x50', 320, 50, k.text('골목재즈', 'display', 'onAccent', size=26, height=100).at(12, 11), k.text('10. 9. 토요일부터', 'label', 'onAccent', size=13).at(124, 16), k.row(k.text('보기', 'label', 'onInverse', weight='bold', size=13), w=56, h=34, justify='center', fill='ink').at(256, 8), layout=None, fill='accent')
k.frame('로고', 640, 300, mark(104).at(70, 48), layout=None, fill='surface')
k.frame('로고 어두운 바탕', 640, 300, mark(104, 'onInverse').at(70, 48), layout=None, fill='brand')
out = k.save(sys.argv[1] if len(sys.argv) > 1 else 'out/brand_festival.figcraft')
subprocess.run(['figcraft-cli', 'export', str(out), '-o', str(out.with_suffix('')) + '-인쇄.pdf', '--page', '인쇄', '--bleed', '3mm', '--crop-marks', '--cmyk'], capture_output=True)      # for the print shop
