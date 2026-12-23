"""Symbols, each written once as a real block. A floor symbol is drawn in mm facing south (S): its back is at the top.
origin 'back': 0,0 is the middle of the back edge (put it on the wall); 'center': 0,0 is the middle.
Paper symbols (electrical, fire, piping signs) are in paper mm and keep their printed size at every scale."""
import difflib
import math

from canvas import Canvas, arc_pts, bounds, points, rect, round_rect, text_width

SYMBOLS = {}
FINE = .09
RED, GREEN, WHITE = '#d22626', '#0a7a4b', '255,255,255'


class Symbol:
    def __init__(self, name, label, layer, paper, origin, canvas, base):
        self.name, self.label, self.layer, self.paper, self.origin, self.items, self.base = name, label, layer, paper, origin, canvas.items, base
        self.marks = getattr(canvas, 'marks', [])
        self.flat_items = [d for d in self.items if d['k'] not in ('text', 'fill', 'mask')]
        self.box = bounds([p for d in self.items for p in points(d)])
        self.hub = ((self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2)


def symbol(name, label, layer='furn', paper=False, origin=None, group=''):
    def deco(fn):
        SYMBOLS[name] = dict(fn=fn, label=label, layer=layer, paper=paper, origin=origin or ('center' if paper else 'back'), group=group)
        return fn
    return deco


_made = {}


def get_symbol(name, params):
    if name not in SYMBOLS:
        parts = [p for p in name.split('_') if len(p) > 2]
        near = [n for n, q in SYMBOLS.items() if any(p in n for p in parts) or name in q['label']]
        near += [n for n in difflib.get_close_matches(name, SYMBOLS, 5, .5) if n not in near]
        raise ValueError(f"기호 '{name}'이 없습니다. 비슷한 이름: {', '.join(near[:8]) or '없음'}. 전체 목록: references/symbols.md. 없는 장비는 v.equip('이름', x, y, w=, d=)로 그립니다.")
    s = SYMBOLS[name]
    key = name.upper() + ''.join(f'_{v:g}' if isinstance(v, (int, float)) and not isinstance(v, bool) else f'_{v}' for k, v in sorted(params.items()))
    key = ''.join(ch if ch.isalnum() or ch in '_-' else '-' for ch in key)
    if key not in _made:
        c = Canvas()
        c.layer = '0'
        s['fn'](c, **params)
        _made[key] = Symbol(key, getattr(c, 'label', s['label']), s['layer'], s['paper'], s['origin'], c, name)
    return _made[key]


def sub(c, name, x, y, rot=0, **params):
    """A symbol inside a symbol."""
    c.add('insert', '0', sym=get_symbol(name, params), at=(x, y), rot=rot, sx=1, sy=1, pscale=False, name=name)


def mark(c, x, y, s, h):
    """Letters on a floor symbol: put() writes them upright whichever way the symbol faces."""
    c.marks = [*getattr(c, 'marks', []), (x, y, s, h)]


_mark = mark


def t(c, x, y, s, h, **k):
    c.text(x, y, s, h, real=True, layer='0', **k)


# ======================================================================== openings (drawn by door() and window())
def _leaf(c, x, w, s):
    c.poly([(x, 0), (x + s * 40, 0), (x + s * 40, w), (x, w)], lw=.18)
    c.arc(x, 0, w, *((0, 90) if s > 0 else (90, 180)), lw=FINE)


@symbol('door_swing', '여닫이문', 'door', origin='center', group='문·창')
def _(c, w=900, t=100):
    _leaf(c, -w / 2, w, 1)


@symbol('door_double', '양여닫이문', 'door', origin='center', group='문·창')
def _(c, w=1800, t=100):
    _leaf(c, -w / 2, w / 2, 1)
    _leaf(c, w / 2, w / 2, -1)


@symbol('door_slide', '미닫이문', 'door', origin='center', group='문·창')
def _(c, w=900, t=100):
    c.rect(-w / 2, -t / 2 - 45, w, 35)
    c.rect(w / 2, -t / 2 - 45, w * .95, 35, ltype='HIDDEN', lw=FINE)


@symbol('door_double_slide', '양미닫이문', 'door', origin='center', group='문·창')
def _(c, w=1800, t=100):
    c.rect(-w / 2, -t / 2 - 45, w / 2, 35)
    c.rect(0, -t / 2 - 45, w / 2, 35)
    for s in (-1, 1):
        c.rect(s * w / 2 if s > 0 else -w, -t / 2 - 45, w / 2, 35, ltype='HIDDEN', lw=FINE)


@symbol('door_auto', '자동문', 'door', origin='center', group='문·창')
def _(c, w=1800, t=100):
    c.rect(-w / 2, 5, w / 2 + 30, 35)
    c.rect(-30, -40, w / 2 + 30, 35)
    for s in (-1, 1):
        c.line((s * 60, 120), (s * w * .3, 120), lw=FINE)
        c.poly([(s * w * .3, 95), (s * w * .3 + s * 70, 120), (s * w * .3, 145)], fill='90,90,90', lw=FINE)


@symbol('door_folding', '접이문', 'door', origin='center', group='문·창')
def _(c, w=1800, t=100):
    n = max(2, round(w / 600)) * 2
    c.line(*[(-w / 2 + w * .75 * i / n, 0 if i % 2 == 0 else w / n * .85) for i in range(n + 1)])
    c.line((-w / 2, 0), (w / 2, 0), ltype='HIDDEN', lw=FINE)


@symbol('door_shutter', '셔터', 'door', origin='center', group='문·창')
def _(c, w=3000, t=100):
    c.line((-w / 2, 0), (w / 2, 0), ltype='HIDDEN')
    c.rect(-w / 2, -t / 2 - 260, w, 240, ltype='HIDDEN', lw=FINE)


@symbol('window_slide', '미닫이창', 'glass', origin='center', group='문·창')
def _(c, w=1800, t=200):
    for y in (-t / 2, t / 2):
        c.line((-w / 2, y), (w / 2, y))
    d = min(30, t / 5)
    c.rect(-w / 2, 0, w / 2 + 25, d)
    c.rect(-25, -d, w / 2 + 25, d)


@symbol('window_fix', '고정창', 'glass', origin='center', group='문·창')
def _(c, w=1800, t=200):
    for y in (-t / 2, t / 2):
        c.line((-w / 2, y), (w / 2, y))
    c.line((-w / 2, 12), (w / 2, 12))
    c.line((-w / 2, -12), (w / 2, -12))


# ======================================================================== furniture
@symbol('chair', '의자', origin='center', group='가구')
def _(c, w=460, d=460):
    c.rect(-w / 2, -d / 2, w, d * .86, 90)
    c.line(*[(p[0], p[1]) for p in arc_pts(0, d * .1, w * .52, 25, 155, 10)], lw=.18)


@symbol('chair_office', '사무용 의자', origin='center', group='가구')
def _(c, w=520):
    c.rect(-w / 2 + 40, -w / 2, w - 80, w - 90, 110)
    c.poly(arc_pts(0, -20, w * .5, 40, 140, 12) + arc_pts(0, -20, w * .41, 40, 140, 12)[::-1])
    for s in (-1, 1):
        c.rect(s * w / 2 - (40 if s > 0 else 0), -120, 40, 230, 18, lw=FINE)


@symbol('stool', '스툴', origin='center', group='가구')
def _(c, d=380):
    c.circle(0, 0, d / 2)
    c.circle(0, 0, d / 2 - 35, lw=FINE)


@symbol('desk', '책상(의자 포함)', group='가구')
def _(c, w=1400, d=700, chair=True, pc=True):
    c.rect(-w / 2, -d, w, d, 15)
    if pc:
        c.rect(-280, -190, 560, 50, 10, lw=FINE)
        c.rect(-40, -140, 80, 40, lw=FINE)
        c.rect(-220, -480, 440, 140, 15, lw=FINE)
        c.rect(270, -470, 65, 110, 30, lw=FINE)
    if chair:
        sub(c, 'chair_office', 0, -d - 230, 180)


@symbol('desk_l', 'L형 책상(의자 포함)', group='가구')
def _(c, w=1800, d=800, side=1600, sd=500):
    c.poly([(-w / 2, 0), (w / 2, 0), (w / 2, -d), (-w / 2 + sd, -d), (-w / 2 + sd, -side), (-w / 2, -side)])
    c.rect(-150, -200, 600, 50, 10, lw=FINE)
    c.rect(-100, -520, 460, 150, 15, lw=FINE)
    sub(c, 'chair_office', 150, -d - 260, 180)


@symbol('meeting_table', '회의 테이블(의자 포함)', origin='center', group='가구')
def _(c, w=2400, d=1200, n=8, ends=True):
    """n = number of chairs"""
    c.rect(-w / 2, -d / 2, w, d, 60)
    c.rect(-w * .18, -60, w * .36, 120, 20, lw=FINE)
    side = (n - (2 if ends and n % 2 == 0 and n > 4 else n % 2)) // 2
    for i in range(side):
        x = -w / 2 + w * (i + .5) / side
        sub(c, 'chair_office', x, d / 2 + 260, 0)
        sub(c, 'chair_office', x, -d / 2 - 260, 180)
    if n - 2 * side > 0:
        sub(c, 'chair_office', -w / 2 - 260, 0, 90)
    if n - 2 * side > 1:
        sub(c, 'chair_office', w / 2 + 260, 0, 270)


@symbol('round_table', '원형 테이블(의자 포함)', origin='center', group='가구')
def _(c, d=1800, n=8):
    c.circle(0, 0, d / 2)
    c.circle(0, 0, d / 2 - 40, lw=FINE)
    for i in range(n):
        a = 90 + 360 * i / n
        sub(c, 'chair', (d / 2 + 190) * math.cos(math.radians(a)), (d / 2 + 190) * math.sin(math.radians(a)), a - 90)


@symbol('cafe_table', '카페 테이블(의자 포함)', origin='center', group='가구')
def _(c, w=700, d=700, n=2, round=False):
    c.circle(0, 0, w / 2) if round else c.rect(-w / 2, -d / 2, w, d, 30)
    pos = [(0, 1), (0, -1), (-1, 0), (1, 0)] if n <= 2 or w <= 1000 else None
    if pos:
        for dx, dy in pos[:n]:
            sub(c, 'chair', dx * (w / 2 + 170), dy * (d / 2 + 170), {(0, 1): 0, (0, -1): 180, (-1, 0): 90, (1, 0): 270}[dx, dy])
    else:
        for i in range((n + 1) // 2):
            x = -w / 2 + w * (i + .5) / ((n + 1) // 2)
            sub(c, 'chair', x, d / 2 + 170, 0)
            if 2 * i + 1 < n:
                sub(c, 'chair', x, -d / 2 - 170, 180)


@symbol('table', '테이블', origin='center', group='가구')
def _(c, w=1800, d=600):
    c.rect(-w / 2, -d / 2, w, d, 20)


@symbol('seminar_desk', '강의용 책상(의자 포함)', group='가구')
def _(c, w=1500, d=500, n=2):
    """the audience looks north"""
    c.rect(-w / 2, -d, w, d, 10)
    for i in range(n):
        sub(c, 'chair', -w / 2 + w * (i + .5) / n, -d - 200, 180)


@symbol('sofa', '소파', group='가구')
def _(c, w=2000, d=850, n=3):
    c.rect(-w / 2, -d, w, d, 60)
    c.line((-w / 2 + 130, -d), (-w / 2 + 130, -200), (w / 2 - 130, -200), (w / 2 - 130, -d))
    for i in range(1, n):
        x = -w / 2 + 130 + (w - 260) * i / n
        c.line((x, -d), (x, -200), lw=FINE)


@symbol('bench_seat', '붙박이 벤치석', group='가구')
def _(c, w=3000, d=600):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -140), (w / 2, -140))
    n = max(1, round(w / 600))
    for i in range(1, n):
        c.line((-w / 2 + w * i / n, -d), (-w / 2 + w * i / n, -140), lw=FINE)


@symbol('bookshelf', '책장', group='가구')
def _(c, w=900, d=350):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -30), (w / 2, -30), lw=FINE)
    c.line((-w / 2, -d), (w / 2, 0), lw=FINE)


@symbol('cabinet', '수납장', group='가구')
def _(c, w=900, d=450):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 25), (w / 2, -d + 25), lw=FINE)
    c.line((0, -d), (0, -d + 25), lw=FINE)
    c.line((-w / 2, 0), (w / 2, -d + 25), lw=FINE)
    c.line((-w / 2, -d + 25), (w / 2, 0), lw=FINE)


@symbol('locker', '사물함', group='가구')
def _(c, w=900, d=500, n=3):
    c.rect(-w / 2, -d, w, d)
    for i in range(n):
        x = -w / 2 + w * i / n
        c.line((x, 0), (x, -d))
        c.line((x, -d), (x + w / n, -d + 60), lw=FINE)


@symbol('bed', '침대', group='가구')
def _(c, w=1500, d=2000):
    c.rect(-w / 2, -d, w, d, 40)
    n = 2 if w >= 1400 else 1
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        c.rect(x - 280, -430, 560, 340, 70, lw=FINE)
    c.line((-w / 2, -650), (w / 2, -650))
    c.line((w / 2 - 450, -650), (w / 2, -1000), lw=FINE)


@symbol('wardrobe', '옷장·행거', group='가구')
def _(c, w=1800, d=600):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d / 2), (w / 2, -d / 2), lw=FINE)
    for i in range(int(w / 110)):
        x = -w / 2 + 80 + i * 110
        c.line((x, -80), (x + 30, -d + 80), lw=FINE)


@symbol('reception', '안내 데스크', group='가구')
def _(c, w=2400, d=750, seats=1):
    c.rect(-w / 2, -d, w, d, 40)
    c.line((-w / 2, -d + 280), (w / 2, -d + 280))
    for i in range(seats):
        sub(c, 'chair_office', -w / 2 + w * (i + .5) / seats, 260, 0)


@symbol('lectern', '연단', origin='center', group='가구')
def _(c, w=650, d=500):
    c.poly([(-w / 2, d / 2), (w / 2, d / 2), (w * .38, -d / 2), (-w * .38, -d / 2)])
    c.rect(-190, -60, 380, 220, lw=FINE)


@symbol('whiteboard', '화이트보드', group='가구')
def _(c, w=1800):
    c.rect(-w / 2, -60, w, 60)
    c.rect(-w / 2 + 80, -110, w - 160, 50, lw=FINE)


@symbol('screen', '스크린·대형 모니터', group='가구')
def _(c, w=2000, d=80):
    c.rect(-w / 2, -d, w, d, fill='170,170,170')


@symbol('plant', '화분', origin='center', group='가구')
def _(c, d=500):
    c.circle(0, 0, d * .28, lw=FINE)
    for i in range(9):
        a = math.radians(40 * i)
        r = d / 2
        c.poly([(0, 0, .35), (r * math.cos(a), r * math.sin(a), .35)], lw=FINE)


@symbol('stage', '무대', group='가구')
def _(c, w=6000, d=2400):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w / 2 + 60, -d + 60, w - 120, d - 120, lw=FINE)
    for s in (-1, 1):
        for i in range(3):
            c.line((s * w * .3 - 450, -d - 280 * i), (s * w * .3 + 450, -d - 280 * i), lw=FINE)
        for e in (-450, 450):
            c.line((s * w * .3 + e, -d), (s * w * .3 + e, -d - 560), lw=FINE)


@symbol('booth', '행사 부스(3×3 m)', origin='center', group='가구')
def _(c, w=3000, d=3000, counter=True):
    """open to the south"""
    c.rect(-w / 2, -d / 2, w, d, lw=FINE, ltype='HIDDEN')
    c.line((-w / 2, -d / 2 + 900), (-w / 2, d / 2), (w / 2, d / 2), (w / 2, -d / 2 + 900), lw=.35)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.rect(sx * w / 2 - (50 if sx > 0 else 0), sy * d / 2 - (50 if sy > 0 else 0), 50, 50, fill='60,60,60')
    if counter:
        c.rect(-w * .3, -d / 2 + 250, w * .6, 500, 20)
        sub(c, 'chair', -w * .12, -d / 2 + 1050, 0)
        sub(c, 'chair', w * .12, -d / 2 + 1050, 0)


@symbol('partition_screen', '파티션', origin='center', group='가구')
def _(c, w=1200, t=40):
    c.rect(-w / 2, -t / 2, w, t, fill='190,190,190')


# ======================================================================== office, shop, kitchen, clinic
@symbol('printer', '복합기', 'equip', group='사무·매장')
def _(c, w=650, d=700):
    c.rect(-w / 2, -d, w, d, 30)
    c.rect(-w / 2 + 60, -d + 170, w - 120, d - 260, lw=FINE)
    c.rect(-w / 2 + 60, -d + 50, 230, 80, lw=FINE)
    c.rect(w / 2, -d + 230, 200, 330, 20, lw=FINE)


@symbol('water', '정수기', 'equip', group='사무·매장')
def _(c, w=350, d=450):
    c.rect(-w / 2, -d, w, d, 30)
    c.circle(0, -d * .45, 90, lw=FINE)


@symbol('rack_plan', '서버랙', 'comm', group='사무·매장')
def _(c, w=600, d=1000):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d), (w / 2, 0), lw=FINE)
    c.line((-w / 2, 0), (w / 2, -d), lw=FINE)
    c.line((-w / 2, -d + 40), (w / 2, -d + 40), lw=.35)


@symbol('phone_booth', '1인 부스', group='사무·매장')
def _(c, w=1000, d=1000):
    c.rect(-w / 2, -d, w, d, lw=.35)
    c.rect(-w / 2 + 50, -d + 50, w - 100, d - 100, lw=FINE)
    c.rect(-w / 2 + 50, -350, w - 100, 300, lw=FINE)
    sub(c, 'stool', 0, -600)


@symbol('gondola', '곤돌라 진열대', 'equip', origin='center', group='사무·매장')
def _(c, w=2700, d=900, unit=900):
    c.rect(-w / 2, -d / 2, w, d)
    c.rect(-w / 2, -25, w, 50, lw=FINE)
    for i in range(1, round(w / unit)):
        c.line((-w / 2 + i * unit, -d / 2), (-w / 2 + i * unit, d / 2), lw=FINE)


@symbol('wall_shelf', '벽면 진열대', 'equip', group='사무·매장')
def _(c, w=1800, d=450, unit=900):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -50), (w / 2, -50), lw=FINE)
    for i in range(1, round(w / unit)):
        c.line((-w / 2 + i * unit, 0), (-w / 2 + i * unit, -d), lw=FINE)


@symbol('checkout', '계산대', 'equip', group='사무·매장')
def _(c, w=1500, d=650):
    c.rect(-w / 2, -d, w, d, 20)
    c.rect(-190, -d + 120, 380, 330, 20, lw=FINE)
    c.rect(w / 2 - 330, -d + 90, 220, 160, 10, lw=FINE)


@symbol('hanger_rack', '행거', 'equip', origin='center', group='사무·매장')
def _(c, w=1500, d=500):
    c.line((-w / 2, 0), (w / 2, 0), lw=.25)
    for i in range(int(w / 90)):
        c.line((-w / 2 + 45 + i * 90, -d / 2), (-w / 2 + 75 + i * 90, d / 2), lw=FINE)
    for s in (-1, 1):
        c.line((s * w / 2, -d / 2), (s * w / 2, d / 2))


@symbol('fitting_room', '탈의실', 'equip', group='사무·매장')
def _(c, w=1000, d=1100):
    c.line((-w / 2, -d), (-w / 2, 0), (w / 2, 0), (w / 2, -d), lw=.35)
    c.rect(-w / 2 + 40, -340, w - 80, 300, lw=FINE)
    c.curve((-w / 2, -d), (-w * .3, -d - 60), (-w * .1, -d + 40), (w * .1, -d - 50), (w * .3, -d + 40), (w / 2, -d))


@symbol('showcase', '냉장 쇼케이스', 'equip', group='사무·매장')
def _(c, w=1200, d=700):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 60), (w / 2, -d + 60))
    c.line((-w / 2, -d + 230), (w / 2, -d + 230), lw=FINE)
    mark(c, 0, -d * .35, 'REF', 110)


@symbol('kiosk', '키오스크', 'equip', group='사무·매장')
def _(c, w=500, d=400):
    c.rect(-w / 2, -d, w, d, 30)
    c.rect(-w / 2 + 60, -d + 40, w - 120, 60, fill='150,150,150', lw=FINE)


@symbol('counter', '카운터·작업대', 'equip', group='사무·매장')
def _(c, w=1800, d=700):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -40), (w / 2, -40), lw=FINE)


@symbol('sink', '싱크대', 'sanitary', group='주방')
def _(c, w=1200, d=600, bowls=1):
    c.rect(-w / 2, -d, w, d)
    bw = min(500, (w - 80) / bowls - 40)
    for i in range(bowls):
        x = -w / 2 + w * (i + .5) / bowls
        c.rect(x - bw / 2, -d + 70, bw, d - 200, 50)
        c.circle(x, -d / 2 - 20, 25, lw=FINE)
        c.line((x, -50), (x, -210), lw=.25)


@symbol('stove', '가스·인덕션 레인지', 'equip', group='주방')
def _(c, w=900, d=600, n=2):
    c.rect(-w / 2, -d, w, d)
    rows = 1 if n <= 3 else 2
    cols = math.ceil(n / rows)
    r = min(w / cols, d / rows) * .36
    for i in range(n):
        x, y = -w / 2 + w * (i % cols + .5) / cols, -d * (i // cols + .5) / rows
        c.circle(x, y, r)
        c.circle(x, y, r * .45, lw=FINE)


@symbol('fridge', '냉장고', 'equip', group='주방')
def _(c, w=1200, d=800):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 60), (w / 2, -d + 60))
    c.line((0, -d), (0, -d + 60))
    c.line((-w / 2, -d + 60), (w / 2, 0), lw=FINE)
    mark(c, -w * .22, -d * .3, '냉장', 110)


@symbol('ice_maker', '제빙기', 'equip', group='주방')
def _(c, w=600, d=650):
    c.rect(-w / 2, -d, w, d)
    mark(c, 0, -d / 2, 'ICE', 130)


@symbol('dishwasher', '식기세척기', 'equip', group='주방')
def _(c, w=600, d=650):
    c.rect(-w / 2, -d, w, d)
    c.circle(0, -d / 2, w * .32, lw=FINE)
    mark(c, 0, -d / 2, 'DW', 120)


@symbol('oven', '오븐', 'equip', group='주방')
def _(c, w=900, d=800):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w / 2 + 80, -d + 110, w - 160, d - 190, lw=FINE)
    c.line((-w / 2 + 100, -d + 50), (w / 2 - 100, -d + 50), lw=.25)


@symbol('espresso', '에스프레소 머신', 'equip', group='주방')
def _(c, w=750, d=550):
    c.rect(-w / 2, -d, w, d, 40)
    for s in (-1, 1):
        c.circle(s * w * .23, -d + 90, 55, lw=FINE)
        c.line((s * w * .23, -d + 35), (s * w * .23, -d - 60), lw=.25)
    c.rect(-w / 2 + 70, -200, w - 140, 130, lw=FINE)


@symbol('grinder', '그라인더', 'equip', group='주방')
def _(c, d=230):
    c.rect(-d / 2, -d * 1.6, d, d * 1.6, 30)
    c.circle(0, -d * .6, d * .38, lw=FINE)


@symbol('hood', '배기 후드(상부)', 'above', group='주방')
def _(c, w=1200, d=800):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d), (w / 2, 0), lw=FINE)
    c.line((-w / 2, 0), (w / 2, -d), lw=FINE)


@symbol('exam_bed', '진찰대', 'equip', group='병의원·동물병원')
def _(c, w=650, d=1850):
    c.rect(-w / 2, -d, w, d, 60)
    c.rect(-w / 2 + 110, -330, w - 220, 240, 50, lw=FINE)
    c.line((-w / 2, -430), (w / 2, -430), lw=FINE)


@symbol('dental_chair', '치과 유니트체어', 'equip', origin='center', group='병의원·동물병원')
def _(c):
    c.rect(-300, -950, 600, 1250, 160)
    c.rect(-190, 330, 380, 330, 110)
    c.rect(330, -250, 330, 420, 40)
    c.circle(520, 420, 110, lw=FINE)
    c.line((300, 100), (520, 420), lw=FINE)
    sub(c, 'stool', -560, 330)


@symbol('medical_cabinet', '약품장', 'equip', group='병의원·동물병원')
def _(c, w=900, d=400):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 30), (w / 2, -d + 30), lw=FINE)
    c.line((-60, -d / 2), (60, -d / 2), lw=.35)
    c.line((0, -d / 2 - 60), (0, -d / 2 + 60), lw=.35)


@symbol('patient_bed', '환자 침대', 'equip', group='병의원·동물병원')
def _(c, w=1000, d=2100):
    c.rect(-w / 2, -d, w, d, 40)
    c.rect(-280, -430, 560, 330, 70, lw=FINE)
    for s in (-1, 1):
        c.line((s * (w / 2 + 40), -500), (s * (w / 2 + 40), -1300))
    c.line((-w / 2, -600), (w / 2, -600), lw=FINE)


@symbol('waiting_chairs', '대기 의자', group='병의원·동물병원')
def _(c, n=4, pitch=560):
    for i in range(n):
        sub(c, 'chair', (i - (n - 1) / 2) * pitch, -270)


@symbol('wheelchair', '휠체어', 'equip', origin='center', group='병의원·동물병원')
def _(c):
    c.rect(-230, -300, 460, 560, 60)
    for s in (-1, 1):
        c.rect(s * 290 - 35, -180, 70, 560, 30)
    c.rect(-200, -540, 400, 160, 40, lw=FINE)


# ======================================================================== medical, dental, animal clinic
@symbol('operating_table', '수술대', 'equip', origin='center', group='병의원·동물병원')
def _(c, w=600, d=1900):
    c.rect(-w / 2, -d / 2, w, d, 50)
    c.line((-w / 2, d * .28), (w / 2, d * .28), lw=FINE)
    c.line((-w / 2, -d * .2), (w / 2, -d * .2), lw=FINE)
    c.rect(-w * .32, d * .31, w * .64, d * .14, 40, lw=FINE)
    c.rect(-90, -170, 180, 340, 30, lw=FINE)


@symbol('exam_table', '진찰대(소동물)', 'equip', origin='center', group='병의원·동물병원')
def _(c, w=1200, d=600):
    c.rect(-w / 2, -d / 2, w, d, 60)
    c.rect(-w / 2 + 50, -d / 2 + 50, w - 100, d - 100, 40, lw=FINE)
    c.circle(0, 0, 90, lw=FINE)


@symbol('surgical_light', '무영등(상부)', 'above', origin='center', group='병의원·동물병원')
def _(c, d=700):
    c.circle(0, 0, d / 2)
    for i in range(6):
        c.circle(d * .3 * math.cos(math.radians(60 * i)), d * .3 * math.sin(math.radians(60 * i)), d * .09, lw=FINE)
    c.circle(0, 0, d * .09, lw=FINE)


@symbol('anesthesia', '마취기', 'equip', group='병의원·동물병원')
def _(c, w=650, d=650):
    c.rect(-w / 2, -d, w, d, 40)
    c.circle(-w * .2, -d * .3, w * .13, lw=FINE)
    c.circle(w * .2, -d * .3, w * .13, lw=FINE)
    c.rect(-w * .35, -d + 60, w * .7, d * .3, lw=FINE)


@symbol('xray_table', 'X-ray 촬영대', 'equip', group='병의원·동물병원')
def _(c, w=1500, d=750):
    c.rect(-w / 2, -d, w, d, 60)
    c.rect(-w * .3, -d + 90, w * .6, d - 180, lw=FINE)
    c.line((-w * .3, -d / 2), (w * .3, -d / 2), lw=FINE, ltype='CENTER')
    c.line((0, -d + 90), (0, -90), lw=FINE, ltype='CENTER')
    c.rect(-140, -d / 2 - 140, 280, 280, 40)
    c.rect(w / 2 - 260, -90, 200, 180, 20)


@symbol('xray_stand', '흉부 촬영 스탠드', 'equip', group='병의원·동물병원')
def _(c, w=600, d=350):
    c.rect(-90, -150, 180, 150)
    c.rect(-w / 2, -d, w, 110, fill='210,210,210')


@symbol('lead_screen', '방사선 차폐 칸막이', 'equip', origin='center', group='병의원·동물병원')
def _(c, w=1000, t=80):
    c.rect(-w / 2, -t / 2, w, t, fill='70,70,70')
    c.rect(-w * .15, -t / 2, w * .3, t, fill='255,255,255')


@symbol('cage', '입원장(케이지)', 'equip', group='병의원·동물병원')
def _(c, w=1800, d=700, n=3):
    """n doors in the front"""
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 60), (w / 2, -d + 60), lw=FINE)
    for i in range(n):
        x = -w / 2 + w * i / n
        c.line((x, 0), (x, -d))
        for k in range(1, 7):
            c.line((x + w / n * k / 7, -d), (x + w / n * k / 7, -d + 60), lw=FINE)
        c.arc(x + 40, -d, w / n * .35, 270, 330, lw=FINE)


@symbol('treatment_cart', '드레싱 카트', 'equip', origin='center', group='병의원·동물병원')
def _(c, w=700, d=480):
    c.rect(-w / 2, -d / 2, w, d, 30)
    c.rect(-w / 2 + 40, -d / 2 + 40, w - 80, d - 80, 20, lw=FINE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.circle(sx * (w / 2 - 25), sy * (d / 2 - 25), 25, lw=FINE)
    c.circle(-w * .2, 0, 70, lw=FINE)


@symbol('autoclave', '고압멸균기', 'equip', group='병의원·동물병원')
def _(c, w=600, d=650):
    c.rect(-w / 2, -d, w, d, 40)
    c.circle(0, -d * .45, w * .36)
    c.circle(0, -d * .45, w * .28, lw=FINE)
    c.line((-w * .3, -d + 45), (w * .3, -d + 45), lw=.25)


@symbol('ultrasound', '초음파 진단기', 'equip', group='병의원·동물병원')
def _(c, w=550, d=800):
    c.rect(-w / 2, -d, w, d, 80)
    c.rect(-w * .38, -d * .32, w * .76, 70, fill='180,180,180')
    c.rect(-w * .4, -d + 80, w * .8, d * .38, 30, lw=FINE)
    c.circle(0, -d + 210, 45, lw=FINE)


@symbol('iv_stand', '수액걸이', 'equip', origin='center', group='병의원·동물병원')
def _(c, d=450):
    for i in range(5):
        a = math.radians(90 + 72 * i)
        c.line((0, 0), (d / 2 * math.cos(a), d / 2 * math.sin(a)))
    c.circle(0, 0, 40, fill=True)


@symbol('scale', '체중계', 'equip', group='병의원·동물병원')
def _(c, w=1000, d=600):
    c.rect(-w / 2, -d, w, d, 30)
    c.rect(-w / 2 + 50, -d + 50, w - 100, d - 100, lw=FINE)
    mark(c, 0, -d / 2, 'kg', 150)


@symbol('dental_console', '치과 진료장', 'equip', group='병의원·동물병원')
def _(c, w=1800, d=500):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w * .1, -d + 70, 400, d - 160, 60, lw=FINE)
    for i in (1, 3):
        c.line((-w / 2 + w * i / 4, -d), (-w / 2 + w * i / 4, 0), lw=FINE)


# ======================================================================== beauty, fitness
@symbol('salon_chair', '미용 의자(거울 앞)', 'equip', group='미용·운동')
def _(c, w=900):
    """mirror and shelf on the wall, chair in front"""
    c.rect(-w / 2, -50, w, 50, fill='190,190,190')
    c.rect(-w / 2 + 60, -330, w - 120, 280, 20)
    c.rect(-280, -1050, 560, 520, 120)
    c.rect(-330, -930, 70, 330, 25, lw=FINE)
    c.rect(260, -930, 70, 330, 25, lw=FINE)
    c.circle(0, -790, 90, lw=FINE)
    c.rect(-150, -520, 300, 110, 30, lw=FINE)


@symbol('shampoo_bed', '샴푸 의자', 'sanitary', group='미용·운동')
def _(c, w=650, d=1650):
    c.rect(-w / 2, -480, w, 480, 60)
    c.ellipse(0, -250, w * .32, 160, layer='0', lw=FINE)
    c.circle(0, -250, 22, lw=FINE)
    c.rect(-w * .42, -d, w * .84, d - 500, 100)
    c.line((-w * .42, -850), (w * .42, -850), lw=FINE)


@symbol('massage_bed', '관리 베드', 'equip', origin='center', group='미용·운동')
def _(c, w=700, d=1900):
    c.rect(-w / 2, -d / 2, w, d, 60)
    c.ellipse(0, d / 2 - 210, 130, 90, layer='0', lw=FINE)
    c.line((-w / 2, d / 2 - 420), (w / 2, d / 2 - 420), lw=FINE)


@symbol('nail_table', '네일 테이블(의자 포함)', 'equip', origin='center', group='미용·운동')
def _(c, w=1000, d=450):
    c.rect(-w / 2, -d / 2, w, d, 30)
    c.rect(-150, -80, 300, 160, 30, lw=FINE)
    sub(c, 'chair', 0, d / 2 + 210)
    sub(c, 'chair', 0, -d / 2 - 210, 180)


@symbol('treadmill', '러닝머신', 'equip', group='미용·운동')
def _(c, w=850, d=2000):
    c.rect(-w / 2, -d, w, d, 60)
    c.rect(-w / 2 + 130, -d + 60, w - 260, d - 500, lw=FINE)
    c.rect(-w / 2 + 60, -330, w - 120, 200, 60)
    for s in (-1, 1):
        c.line((s * (w / 2 - 65), -330), (s * (w / 2 - 65), -1050), lw=.25)


@symbol('spin_bike', '실내 자전거', 'equip', origin='center', group='미용·운동')
def _(c, w=550, d=1150):
    c.ellipse(0, d * .28, 70, 230, layer='0')
    c.line((0, d * .4), (0, -d * .35), lw=.25)
    c.line((-w / 2, d * .3), (-w * .3, d * .38), (w * .3, d * .38), (w / 2, d * .3), lw=.25)
    c.ellipse(0, -d * .25, 110, 140, layer='0')
    c.line((-w * .4, -d / 2), (w * .4, -d / 2), lw=.25)
    c.line((-w * .4, d / 2), (w * .4, d / 2), lw=.25)


@symbol('weight_machine', '웨이트 기구', 'equip', origin='center', group='미용·운동')
def _(c, w=1300, d=1600):
    c.rect(-w / 2, d / 2 - 350, w, 350)
    for i in range(1, 6):
        c.line((-w * .22, d / 2 - 350 + i * 58), (w * .22, d / 2 - 350 + i * 58), lw=FINE)
    c.rect(-230, -d / 2, 460, 650, 60)
    c.line((-w * .4, d / 2 - 350), (-w * .4, -d * .1), (-w * .2, -d * .1), lw=.25)
    c.line((w * .4, d / 2 - 350), (w * .4, -d * .1), (w * .2, -d * .1), lw=.25)


@symbol('dumbbell_rack', '덤벨 랙', 'equip', group='미용·운동')
def _(c, w=2200, d=600):
    c.rect(-w / 2, -d, w, d)
    n = int(w / 220)
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        for y in (-d * .28, -d * .72):
            c.line((x, y - 90), (x, y + 90), lw=FINE)
            c.rect(x - 55, y + 60, 110, 60, 15, lw=FINE)
            c.rect(x - 55, y - 120, 110, 60, 15, lw=FINE)


@symbol('yoga_mat', '매트', 'furn', origin='center', group='미용·운동')
def _(c, w=610, d=1830):
    c.rect(-w / 2, -d / 2, w, d, 30)
    c.line((-w / 2, d / 2 - 90), (w / 2, d / 2 - 90), lw=FINE)


# ======================================================================== school, academy
@symbol('student_desk', '학생 책상(의자 포함)', group='학교·학원')
def _(c, w=650, d=450):
    """the pupil looks north"""
    c.rect(-w / 2, -d, w, d, 15)
    sub(c, 'chair', 0, -d - 170, 180)


@symbol('teacher_desk', '교탁', group='학교·학원')
def _(c, w=1200, d=600):
    c.rect(-w / 2, -d, w, d, 20)
    c.rect(-w * .35, -d + 90, 380, 260, 15, lw=FINE)
    c.rect(w * .15, -d + 90, 300, 210, lw=FINE)


@symbol('study_booth', '독서실 칸막이 책상', group='학교·학원')
def _(c, w=900, d=700):
    c.line((-w / 2, -d), (-w / 2, 0), (w / 2, 0), (w / 2, -d), lw=.35)
    c.line((-w / 2, -d * .85), (w / 2, -d * .85))
    c.rect(-w / 2 + 40, -200, w - 80, 160, lw=FINE)
    sub(c, 'chair', 0, -d - 110, 180)


@symbol('piano', '업라이트 피아노', group='학교·학원')
def _(c, w=1500, d=600):
    c.rect(-w / 2, -d, w, d, 20)
    c.line((-w / 2, -d + 240), (w / 2, -d + 240))
    for i in range(1, 26):
        c.line((-w / 2 + w * i / 26, -d + 40), (-w / 2 + w * i / 26, -d + 200), lw=FINE)
    c.rect(-350, -d - 520, 700, 330, 30)


@symbol('lab_table', '실험대', 'equip', origin='center', group='학교·학원')
def _(c, w=2400, d=1200):
    c.rect(-w / 2, -d / 2, w, d, 20)
    c.line((-w / 2, 0), (w / 2 - 550, 0), lw=FINE)
    c.rect(w / 2 - 520, -220, 420, 440, 50, lw=FINE)
    c.circle(w / 2 - 310, 0, 25, lw=FINE)


@symbol('podium_screen', '전자칠판', group='학교·학원')
def _(c, w=2000, d=130):
    c.rect(-w / 2, -d, w, d, fill='200,200,200')
    c.rect(-w * .25, -d - 40, w * .5, 40, lw=FINE)


# ======================================================================== factory, warehouse
@symbol('machine_tool', '공작기계(머시닝센터)', 'equip', group='공장·창고')
def _(c, w=2600, d=2300):
    """operator stands in front (south)"""
    c.poly([(-w / 2, 0), (w / 2, 0), (w / 2, -d * .82), (w * .3, -d), (-w * .3, -d), (-w / 2, -d * .82)], lw=.25)
    c.rect(-w * .3, -d * .92, w * .6, d * .42, lw=FINE)
    c.line((0, -d * .92), (0, -d * .5), lw=FINE)
    c.rect(-w * .2, -d * .3, w * .4, d * .24)
    c.rect(w * .36, -d * .98, w * .13, d * .1, fill='150,150,150')


@symbol('lathe', '선반(CNC)', 'equip', group='공장·창고')
def _(c, w=2800, d=1600):
    c.rect(-w / 2, -d, w, d, 40, lw=.25)
    c.rect(-w * .42, -d * .8, w * .22, d * .5)
    c.circle(-w * .15, -d * .55, d * .14)
    c.line((-w * .06, -d * .55), (w * .4, -d * .55), lw=FINE, ltype='CENTER')
    c.rect(w * .22, -d * .68, w * .16, d * .26, lw=FINE)
    c.line((-w * .1, -d + 60), (w * .4, -d + 60), lw=.25)


@symbol('press', '프레스', 'equip', group='공장·창고')
def _(c, w=1500, d=1800):
    c.rect(-w / 2, -d, w, d, lw=.25)
    c.rect(-w * .32, -d * .85, w * .64, d * .45)
    c.line((-w * .32, -d * .85), (w * .32, -d * .4), lw=FINE)
    c.line((-w * .32, -d * .4), (w * .32, -d * .85), lw=FINE)
    c.circle(0, -d * .2, w * .14)


@symbol('compressor_unit', '공기압축기', 'equip', group='공장·창고')
def _(c, w=1300, d=900):
    c.rect(-w / 2, -d, w, d, 30, lw=.25)
    c.circle(-w * .22, -d / 2, d * .27)
    for a in range(0, 360, 45):
        a = math.radians(a)
        c.line((-w * .22, -d / 2), (-w * .22 + d * .22 * math.cos(a), -d / 2 + d * .22 * math.sin(a)), lw=FINE)
    c.rect(w * .1, -d * .8, w * .3, d * .6, lw=FINE)
    mark(c, w * .25, -d / 2, 'AIR', 120)


@symbol('air_tank', '에어 탱크', 'equip', origin='center', group='공장·창고')
def _(c, d=800):
    c.circle(0, 0, d / 2, lw=.25)
    c.circle(0, 0, d * .08, lw=FINE)
    c.circle(0, 0, d * .42, lw=FINE)


@symbol('workbench', '작업대(바이스)', 'equip', group='공장·창고')
def _(c, w=1800, d=750):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -120), (w / 2, -120), lw=FINE)
    c.rect(w * .22, -d - 60, 160, 260, 20)
    c.line((w * .22 - 60, -d - 60), (w * .22 + 220, -d - 60), lw=.25)


@symbol('conveyor', '컨베이어', 'equip', origin='center', group='공장·창고')
def _(c, w=4000, d=700):
    c.rect(-w / 2, -d / 2, w, d, lw=.25)
    c.line((-w / 2, -d / 2 + 60), (w / 2, -d / 2 + 60), lw=FINE)
    c.line((-w / 2, d / 2 - 60), (w / 2, d / 2 - 60), lw=FINE)
    n = max(4, int(w / 200))
    for i in range(1, n):
        c.line((-w / 2 + w * i / n, -d / 2 + 60), (-w / 2 + w * i / n, d / 2 - 60), lw=FINE)
    c.poly([(w * .1, -90), (w * .1, 90), (w * .1 + 260, 0)], fill='90,90,90')


@symbol('robot', '산업용 로봇', 'equip', origin='center', group='공장·창고')
def _(c, reach=1600):
    c.circle(0, 0, 260, lw=.25)
    c.circle(0, 0, reach, ltype='HIDDEN', lw=FINE)
    c.poly([(-90, 0), (90, 0), (60, -reach * .55), (-60, -reach * .55)])
    c.circle(0, -reach * .55, 110)
    c.poly([(-45, -reach * .55 - 60), (45, -reach * .55 - 60), (30, -reach * .85), (-30, -reach * .85)])


@symbol('forklift', '지게차', 'equip', origin='center', group='공장·창고')
def _(c, w=1150, d=3300):
    """forks look south"""
    c.rect(-w / 2, -d * .12, w, d * .62, 160, lw=.25)
    c.rect(-w * .3, d * .02, w * .6, d * .24, 60, lw=FINE)
    c.rect(-w * .42, -d * .17, w * .84, d * .05)
    for s in (-1, 1):
        c.rect(s * w * .24 - 60, -d / 2, 120, d * .33)
        for y in (-d * .05, d * .32):
            c.rect(s * w / 2 - (0 if s > 0 else 90), y, 90, 420, 20, lw=FINE)


@symbol('pallet', '파렛트', 'equip', origin='center', group='공장·창고')
def _(c, w=1100, d=1100):
    c.rect(-w / 2, -d / 2, w, d)
    for i in range(1, 7):
        c.line((-w / 2, -d / 2 + d * i / 7), (w / 2, -d / 2 + d * i / 7), lw=FINE)


@symbol('pallet_rack', '파렛트 랙', 'equip', origin='center', group='공장·창고')
def _(c, w=5400, d=1000, bays=2):
    """bays side by side; posts at the ends of each bay"""
    c.rect(-w / 2, -d / 2, w, d, lw=.25)
    for i in range(bays + 1):
        x = -w / 2 + w * i / bays
        for y in (-d / 2, d / 2 - 90):
            c.rect(min(max(x - 45, -w / 2), w / 2 - 90), y, 90, 90, fill='90,90,90', lw=FINE)
        if i < bays:
            c.line((x, -d / 2), (x + w / bays, d / 2), lw=FINE)
            c.line((x, d / 2), (x + w / bays, -d / 2), lw=FINE)


@symbol('shelf_rack', '경량 선반', 'equip', origin='center', group='공장·창고')
def _(c, w=1800, d=450, bays=2):
    c.rect(-w / 2, -d / 2, w, d)
    for i in range(1, bays):
        c.line((-w / 2 + w * i / bays, -d / 2), (-w / 2 + w * i / bays, d / 2))
    for i in range(bays):
        c.line((-w / 2 + w * i / bays, -d / 2), (-w / 2 + w * (i + 1) / bays, d / 2), lw=FINE)


@symbol('dock_leveler', '도크 레벨러', 'equip', group='공장·창고')
def _(c, w=2000, d=2500):
    """back at the dock door, inside the building"""
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -350), (w / 2, -350))
    c.poly([(-250, -d * .55), (250, -d * .55), (0, -d * .35)], fill='130,130,130')


@symbol('air_shower', '에어샤워', 'equip', origin='center', group='공장·창고')
def _(c, w=1400, d=1600):
    for s in (-1, 1):
        c.rect(s * w / 2 - (200 if s > 0 else 0), -d / 2, 200, d, lw=.25)
        for i in range(5):
            y = -d / 2 + d * (i + .5) / 5
            c.line((s * (w / 2 - 200), y), (s * (w / 2 - 330), y), lw=FINE)
    mark(c, 0, 0, 'A/S', 160)


# ======================================================================== restaurant kitchen
@symbol('wok_range', '중화 레인지', 'equip', group='주방')
def _(c, w=1800, d=900, n=2):
    c.rect(-w / 2, -d, w, d)
    r = min(w / n, d) * .33
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        c.circle(x, -d * .55, r)
        c.circle(x, -d * .55, r * .75, lw=FINE)
        c.circle(x, -d * .55, r * .3, lw=FINE)
        c.line((x, -30), (x, -190), lw=.25)


@symbol('grill', '그릴·철판', 'equip', group='주방')
def _(c, w=900, d=750):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w / 2 + 60, -d + 110, w - 120, d - 200, 20, lw=FINE)
    n = int((w - 160) / 70)
    for i in range(n + 1):
        c.line((-w / 2 + 80 + i * (w - 160) / n, -d + 130), (-w / 2 + 80 + i * (w - 160) / n, -110), lw=FINE)


@symbol('fryer', '튀김기', 'equip', group='주방')
def _(c, w=600, d=750, n=2):
    c.rect(-w / 2, -d, w, d)
    bw = (w - 60) / n - 30
    for i in range(n):
        x = -w / 2 + 45 + i * (bw + 30)
        c.rect(x, -d + 130, bw, d - 280, 20)
        for k in range(1, 6):
            c.line((x, -d + 130 + (d - 280) * k / 6), (x + bw, -d + 130 + (d - 280) * k / 6), lw=FINE)


@symbol('rice_cooker', '취반기', 'equip', group='주방')
def _(c, w=750, d=700):
    c.rect(-w / 2, -d, w, d)
    c.circle(0, -d / 2, w * .33)
    c.circle(0, -d / 2, w * .27, lw=FINE)
    c.line((-60, -d / 2), (60, -d / 2), lw=.25)


@symbol('prep_fridge', '테이블 냉장고', 'equip', group='주방')
def _(c, w=1500, d=700):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 50), (w / 2, -d + 50), lw=FINE)
    c.line((0, -d), (0, -d + 50), lw=FINE)
    n = int(w / 250)
    for i in range(n):
        c.rect(-w / 2 + 40 + i * (w - 80) / n, -230, (w - 80) / n - 20, 180, 15, lw=FINE)
    mark(c, 0, -d * .55, '냉장', 100)


@symbol('worktable', '스테인리스 작업대', 'equip', origin='center', group='주방')
def _(c, w=1800, d=750):
    c.rect(-w / 2, -d / 2, w, d)
    c.rect(-w / 2 + 35, -d / 2 + 35, w - 70, d - 70, lw=FINE)


@symbol('grease_trap', '그리스 트랩', 'sanitary', origin='center', group='주방')
def _(c, w=700, d=450):
    c.rect(-w / 2, -d / 2, w, d, ltype='HIDDEN')
    c.line((-w / 6, -d / 2), (-w / 6, d / 2), lw=FINE)
    c.line((w / 6, -d / 2), (w / 6, d / 2), lw=FINE)
    mark(c, 0, 0, 'GT', 130)


@symbol('booth_seat', '마주 보는 부스석(4인)', origin='center', group='가구')
def _(c, w=1200, d=1900):
    c.rect(-w / 2, -375, w, 750, 30)
    for s in (-1, 1):
        y0, y1 = (d / 2 - 520, d / 2) if s > 0 else (-d / 2, -d / 2 + 520)
        c.rect(-w / 2, y0, w, y1 - y0, 40)
        yb = d / 2 - 130 if s > 0 else -d / 2 + 130
        c.line((-w / 2, yb), (w / 2, yb), lw=FINE)
        c.line((0, y0), (0, y1), lw=FINE)


# ======================================================================== home
@symbol('dining_table', '식탁(의자 포함)', origin='center', group='주거')
def _(c, w=1500, d=800, n=4):
    sub(c, 'cafe_table', 0, 0, w=w, d=d, n=n)


@symbol('sofa_corner', 'ㄱ자 소파', group='주거')
def _(c, w=2800, d=1700, seat=900):
    c.poly([(-w / 2, 0), (w / 2, 0), (w / 2, -seat), (-w / 2 + seat, -seat), (-w / 2 + seat, -d), (-w / 2, -d)])
    c.line((-w / 2 + 180, -d), (-w / 2 + 180, -180), (w / 2, -180), lw=FINE)
    c.line((-w / 2 + seat, -180), (-w / 2 + seat, -seat), lw=FINE)
    c.line((w / 2 - (w - seat) / 2, -180), (w / 2 - (w - seat) / 2, -seat), lw=FINE)


@symbol('kitchen_unit', '싱크·가스 일체 주방', 'sanitary', group='주거')
def _(c, w=2700, d=600):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w * .33, -d + 80, w * .24, d - 200, 50)
    c.circle(-w * .21, -d / 2, 25, lw=FINE)
    c.line((-w * .21, -50), (-w * .21, -200), lw=.25)
    c.rect(w * .15, -d + 60, 600, d - 120, 20, lw=FINE)
    for x, y in ((150, -200), (450, -200), (300, -400)):
        c.circle(w * .15 + x, y, 85)


@symbol('washer', '세탁기·건조기', 'equip', group='주거')
def _(c, w=650, d=700):
    c.rect(-w / 2, -d, w, d, 30)
    c.circle(0, -d * .5, w * .34)
    c.circle(0, -d * .5, w * .24, lw=FINE)
    c.line((-w / 2, -d + 70), (w / 2, -d + 70), lw=FINE)


@symbol('fridge_home', '가정용 냉장고', 'equip', group='주거')
def _(c, w=910, d=920):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d + 110), (w / 2, -d + 110))
    c.line((0, -d), (0, -d + 110))
    mark(c, 0, -d * .42, 'REF', 130)


@symbol('tv_stand', 'TV장', group='주거')
def _(c, w=2000, d=400):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w * .36, -d * .55, w * .72, 60, fill='150,150,150')


@symbol('shoe_cabinet', '신발장', group='주거')
def _(c, w=1200, d=350):
    c.rect(-w / 2, -d, w, d)
    for i in range(1, 3):
        c.line((-w / 2 + w * i / 3, 0), (-w / 2 + w * i / 3, -d), lw=FINE)
    c.line((-w / 2, 0), (w / 2, -d), lw=FINE)


@symbol('crib', '유아 침대', group='주거')
def _(c, w=700, d=1300):
    c.rect(-w / 2, -d, w, d, 40)
    c.rect(-w / 2 + 50, -d + 50, w - 100, d - 100, 60, lw=FINE)
    c.rect(-170, -300, 340, 190, 50, lw=FINE)


@symbol('boiler', '보일러', 'equip', group='주거')
def _(c, w=450, d=350):
    c.rect(-w / 2, -d, w, d)
    c.circle(0, -d / 2, d * .3, lw=FINE)
    mark(c, 0, -d / 2, 'B', 110)


@symbol('aircon_unit', '에어컨 실외기', 'equip', group='주거')
def _(c, w=950, d=360):
    c.rect(-w / 2, -d, w, d)
    c.circle(-w * .15, -d / 2, d * .42)
    c.line((-w * .15 - d * .3, -d * .8), (-w * .15 + d * .3, -d * .2), lw=FINE)
    c.line((-w * .15 - d * .3, -d * .2), (-w * .15 + d * .3, -d * .8), lw=FINE)
    c.line((w * .28, -d), (w * .28, 0), lw=FINE)


@symbol('aircon_ceiling', '천장형 냉난방기(4방향)', 'above', origin='center', group='전기 평면')
def _(c, w=950):
    c.rect(-w / 2, -w / 2, w, w)
    c.rect(-w * .28, -w * .28, w * .56, w * .56, lw=FINE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.line((sx * w * .28, sy * w * .28), (sx * w / 2, sy * w / 2), lw=FINE)


@symbol('body', '이름을 쓰는 일반 장비(v.equip이 씀)', 'equip', group='기타')
def _(c, w=1000, d=600, round=False):
    """used by equip(): a machine body with its front marked"""
    if round:
        c.circle(0, -d / 2, w / 2, lw=.25)
        c.circle(0, -d / 2, w / 2 - min(60, w * .06), lw=FINE)
        return
    m = min(45, w * .06, d * .06)
    c.rect(-w / 2, -d, w, d, min(40, w * .05, d * .05), lw=.25)
    c.rect(-w / 2 + m, -d + 2 * m, w - 2 * m, d - 3 * m, lw=FINE)
    k = min(w * .12, 160)
    c.poly([(-k / 2, -d + m * 1.6), (k / 2, -d + m * 1.6), (0, -d + m * .4)], fill='120,120,120', lw=FINE)


# ======================================================================== sanitary
@symbol('toilet', '양변기', 'sanitary', group='위생')
def _(c, w=400, d=700):
    c.rect(-w / 2, -200, w, 200, 30)
    c.poly([(-w * .46, -330, 0), (-w * .32, -205), (w * .32, -205), (w * .46, -330), (w * .46, -d + w * .46, -1), (-w * .46, -d + w * .46)])
    c.poly([(-w * .32, -340), (w * .32, -340, 0), (w * .32, -d + w * .46, -1), (-w * .32, -d + w * .46)], lw=FINE)


@symbol('urinal', '소변기', 'sanitary', group='위생')
def _(c, w=380, d=340):
    c.poly([(-w / 2, 0), (w / 2, 0), (w / 2, -d + w / 2, -1), (-w / 2, -d + w / 2)])
    c.circle(0, -d * .52, w * .27, lw=FINE)


@symbol('basin', '세면대', 'sanitary', group='위생')
def _(c, w=550, d=460):
    c.rect(-w / 2, -d, w, d, 60)
    c.ellipse(0, -d * .55, w * .36, d * .3, layer='0', lw=FINE)
    c.line((0, -40), (0, -150), lw=.25)


@symbol('vanity', '세면 카운터', 'sanitary', group='위생')
def _(c, w=1800, d=550, bowls=2):
    c.rect(-w / 2, -d, w, d)
    for i in range(bowls):
        x = -w / 2 + w * (i + .5) / bowls
        c.ellipse(x, -d * .55, 230, 160, layer='0')
        c.circle(x, -d * .55, 20, lw=FINE)
        c.line((x, -40), (x, -150), lw=.25)


@symbol('toilet_accessible', '장애인용 변기·손잡이', 'sanitary', group='위생')
def _(c):
    sub(c, 'toilet', 0, 0)
    c.rect(-450, -820, 35, 780, 15)
    c.rect(415, -700, 35, 660, 15)


@symbol('cubicle', '화장실 칸(변기 포함)', 'sanitary', group='위생')
def _(c, w=900, d=1500):
    c.line((-w / 2, 0), (-w / 2, -d), lw=.25)
    c.line((w / 2, 0), (w / 2, -d), lw=.25)
    c.line((-w / 2, -d), (-w / 2 + (w - 600) / 2, -d), lw=.25)
    c.line((w / 2 - (w - 600) / 2, -d), (w / 2, -d), lw=.25)
    c.line((-300, -d), (-300, -d + 600), lw=FINE)
    c.arc(-300, -d, 600, 0, 90, lw=FINE)
    sub(c, 'toilet', 0, -20)


@symbol('mop_sink', '청소용 싱크', 'sanitary', group='위생')
def _(c, w=550, d=550):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w / 2 + 50, -d + 50, w - 100, d - 100, 40, lw=FINE)
    c.circle(0, -d / 2, 35, lw=FINE)


@symbol('shower', '샤워기', 'sanitary', group='위생')
def _(c, w=900, d=900):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, 0), (w / 2, -d), lw=FINE)
    c.line((-w / 2, -d), (w / 2, 0), lw=FINE)
    c.circle(0, -d / 2, 60)


@symbol('bathtub', '욕조', 'sanitary', group='위생')
def _(c, w=1600, d=750):
    c.rect(-w / 2, -d, w, d)
    c.rect(-w / 2 + 70, -d + 70, w - 140, d - 140, 200)
    c.circle(-w / 2 + 230, -d / 2, 30, lw=FINE)


@symbol('elevator', '엘리베이터', 'floor', group='건축')
def _(c, w=1600, d=1500):
    c.rect(-w / 2, -d, w, d)
    c.line((-w / 2, -d), (w / 2, 0), lw=FINE)
    c.line((-w / 2, 0), (w / 2, -d), lw=FINE)
    c.rect(-450, -d - 60, 900, 40)


# ======================================================================== site
@symbol('car', '승용차', 'parking', group='외부')
def _(c, w=1850, d=4700):
    """front looks south"""
    c.rect(-w / 2, -d, w, d, 420, lw=.13)
    c.poly([(-w * .4, -d * .33), (w * .4, -d * .33), (w * .34, -d * .43), (-w * .34, -d * .43)][::-1], lw=FINE)
    c.rect(-w * .36, -d * .79 + d * .02, w * .72, d * .34, 120, lw=FINE)
    c.poly([(-w * .36, -d * .13), (w * .36, -d * .13), (w * .4, -d * .22), (-w * .4, -d * .22)], lw=FINE)
    for s in (-1, 1):
        c.rect(s * w / 2 - (0 if s > 0 else 130), -d * .66, 130, 90, 30, lw=FINE)


@symbol('truck', '트럭(5톤)', 'parking', group='외부')
def _(c, w=2300, d=8300):
    c.rect(-w / 2, -d + 1900, w, d - 1900, 40, lw=.13)
    c.rect(-w / 2 + 60, -d, w - 120, 1750, 200, lw=.13)
    c.line((-w / 2 + 120, -d + 500), (w / 2 - 120, -d + 500), lw=FINE)


@symbol('wheelchair_mark', '장애인 표시', 'parking', origin='center', group='외부')
def _(c, d=1100):
    k = d / 1100
    c.circle(-60 * k, 420 * k, 90 * k, fill='90,90,90')
    c.line((-60 * k, 290 * k), (-30 * k, -40 * k), (230 * k, -40 * k), (330 * k, -400 * k), (430 * k, -360 * k), lw=.3)
    c.line((-45 * k, 130 * k), (190 * k, 130 * k), lw=.3)
    c.line(*[p for p in arc_pts(0, -170 * k, 300 * k, 130, 375, 18)], lw=.3)


@symbol('tree', '교목', 'plant', origin='center', group='외부')
def _(c, d=3500):
    n = 14
    r = d / 2
    c.poly([(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), .55) for i in range(n)])
    c.circle(0, 0, d * .035, fill='110,110,110')
    for i in range(7):
        a = 2 * math.pi * i / 7
        c.line((d * .06 * math.cos(a), d * .06 * math.sin(a)), (r * .72 * math.cos(a + .12), r * .72 * math.sin(a + .12)), lw=FINE)


@symbol('conifer', '상록교목', 'plant', origin='center', group='외부')
def _(c, d=3000):
    n, r = 20, d / 2
    c.poly([((r if i % 2 else r * .82) * math.cos(math.pi * i / n), (r if i % 2 else r * .82) * math.sin(math.pi * i / n)) for i in range(2 * n)])
    for i in range(n):
        a = 2 * math.pi * i / n
        c.line((r * .15 * math.cos(a), r * .15 * math.sin(a)), (r * .8 * math.cos(a), r * .8 * math.sin(a)), lw=FINE)


@symbol('shrub', '관목', 'plant', origin='center', group='외부')
def _(c, d=1000):
    n, r = 8, d / 2
    c.poly([(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), .6) for i in range(n)])
    c.circle(0, 0, r * .12, lw=FINE)


@symbol('bench', '벤치', 'plant', group='외부')
def _(c, w=1600, d=450):
    c.rect(-w / 2, -d, w, d)
    for i in range(1, 4):
        c.line((-w / 2, -d * i / 4), (w / 2, -d * i / 4), lw=FINE)


@symbol('bike', '자전거 거치대', 'parking', group='외부')
def _(c, n=5, pitch=500):
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch
        c.line((x, 0), (x, -1700), lw=FINE)
        c.ellipse(x, -400, 40, 330, layer='0', lw=FINE)
        c.ellipse(x, -1350, 40, 330, layer='0', lw=FINE)
        c.line((x - 220, -1000), (x + 220, -1000), lw=FINE)
    c.rect(-n * pitch / 2, -60, n * pitch, 60)


@symbol('lamp', '보안등', 'light', origin='center', group='외부')
def _(c, d=700):
    c.circle(0, 0, d / 2)
    c.circle(0, 0, d * .18, fill=True)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c.line((d / 2 * math.cos(a), d / 2 * math.sin(a)), (d * .8 * math.cos(a), d * .8 * math.sin(a)))


@symbol('manhole', '맨홀', 'road', origin='center', group='외부')
def _(c, d=900):
    c.circle(0, 0, d / 2)
    c.circle(0, 0, d * .38, lw=FINE)
    mark(c, 0, 0, 'MH', d * .25)


# ======================================================================== electrical plan (paper mm)
def _p(name, label, layer, group):
    return symbol(name, label, layer, True, 'center', group)


def _outlet(c, n=2, sign=''):
    """stands on the wall at 0,0"""
    c.circle(0, -3.2, 1.8)
    for i in range(n):
        x = (i - (n - 1) / 2) * .9
        c.line((x, -3.2 + math.sqrt(1.8 ** 2 - x * x)), (x, 0))
    c.line((-1.8, -3.2), (1.8, -3.2))
    if sign:
        mark(c, 3.2, -4.4, sign, 1.6)


for _n, _l, _k, _m in (('outlet', '콘센트 2구', 2, ''), ('outlet_1', '콘센트 1구', 1, ''), ('outlet_wp', '방수 콘센트', 2, 'WP'), ('outlet_gnd', '전용 콘센트(접지)', 2, 'E'), ('outlet_floor', '바닥 콘센트', 2, 'F')):
    symbol(_n, _l, 'power', True, 'back', '전기 평면')(lambda c, k=_k, m=_m: _outlet(c, k, m))


@symbol('switch', '스위치', 'power', True, 'back', '전기 평면')
def _(c, n=1, mark=''):
    """on the wall at 0,0; n = gangs, mark = letters of the lights it switches"""
    c.circle(0, -.8, .8, fill=True)
    c.line((0, -.8), (3, -3.8))
    for i in range(n):
        c.line((3 - i * .75, -3.8 + i * .75), (3.8 - i * .75, -3 + i * .75))
    if mark:
        _mark(c, -1.1 - text_width(mark, 1.8) / 2, -3, mark, 1.8)


@_p('light', '매입등', 'light', '전기 평면')
def _(c):
    c.circle(0, 0, 1.6)
    c.line((-1.13, -1.13), (1.13, 1.13))
    c.line((-1.13, 1.13), (1.13, -1.13))


@symbol('light_wall', '벽부등', 'light', True, 'back', '전기 평면')
def _(c):
    c.circle(0, -2.8, 1.5)
    c.line((0, -1.3), (0, 0))
    c.line((-1.4, 0), (1.4, 0))


@_p('light_emergency', '비상조명등', 'light', '전기 평면')
def _(c):
    c.circle(0, 0, 1.7)
    c.poly(arc_pts(0, 0, 1.7, 90, 270, 12), fill=True)


@symbol('light_panel', 'LED 평판등', 'light', origin='center', group='전기 평면')
def _(c, w=600, d=600):
    c.rect(-w / 2, -d / 2, w, d)
    c.line((-w / 2, -d / 2), (w / 2, d / 2), lw=FINE)
    c.line((-w / 2, d / 2), (w / 2, -d / 2), lw=FINE)


@symbol('light_line', 'LED 라인등', 'light', origin='center', group='전기 평면')
def _(c, w=1200, d=80):
    c.rect(-w / 2, -d / 2, w, d)
    c.line((-w / 2, 0), (w / 2, 0), lw=FINE)


@symbol('board', '분전반', 'panel', True, 'back', '전기 평면')
def _(c):
    c.poly([(-3.2, -2.6), (3.2, -2.6), (3.2, 0)], fill='90,90,90')
    c.rect(-3.2, -2.6, 6.4, 2.6)


@symbol('board_control', '제어반', 'panel', True, 'back', '전기 평면')
def _(c):
    c.rect(-3.2, -2.6, 6.4, 2.6)
    c.line((-3.2, -2.6), (3.2, 0))
    c.line((-3.2, 0), (3.2, -2.6))


@_p('motor', '전동기', 'power', '전기 평면')
def _(c, mark='M'):
    c.circle(0, 0, 2.2)
    t(c, 0, 0, mark, 1.9)


@_p('aircon', '냉난방기 전원', 'power', '전기 평면')
def _(c):
    c.rect(-2.6, -1.5, 5.2, 3)
    t(c, 0, 0, 'AC', 1.7)


@_p('junction', '정션박스', 'power', '전기 평면')
def _(c):
    c.rect(-1.4, -1.4, 2.8, 2.8)
    t(c, 0, 0, 'J', 1.6)


@_p('sensor_motion', '동작 감지기', 'comm', '전기 평면')
def _(c):
    c.circle(0, 0, 1.8)
    t(c, 0, 0, 'S', 1.7)


# ---------------------------------------------------------------------- single line diagram: x = middle, top at y = 0, bottom at y = -H
def _sld(name, label):
    return symbol(name, label, 'panel', True, 'center', '단선결선도')


@_sld('sld_mccb', '배선용차단기(MCCB)')
def _(c):
    c.line((0, 0), (0, -2.6))
    c.line((0, -7.4), (0, -10))
    c.circle(0, -3, .4)
    c.circle(0, -7, .4)
    c.line(*arc_pts(-.1, -5, 1.95, -72, 72, 10))


@_sld('sld_elb', '누전차단기(ELB)')
def _(c):
    sub(c, 'sld_mccb', 0, 0)
    c.circle(1.85, -5, .75)


@_sld('sld_mc', '전자접촉기(MC)')
def _(c):
    c.line((0, 0), (0, -3))
    c.line((0, -7), (0, -10))
    c.line((-1.3, -3), (1.3, -3))
    c.line((-1.3, -7), (1.3, -7))
    c.line((-1.3, -3), (-1.3, -3.9), lw=.18)
    c.line((1.3, -7), (1.3, -6.1), lw=.18)


@_sld('sld_thr', '열동계전기(THR)')
def _(c):
    c.line((0, 0), (0, -3.4))
    c.line((0, -6.6), (0, -10))
    c.rect(-1.6, -6.6, 3.2, 3.2)
    c.line((0, -3.4), (0, -4.2), (.9, -4.2), (.9, -5.8), (0, -5.8), (0, -6.6), lw=.18)


@_sld('sld_fuse', '퓨즈')
def _(c):
    c.line((0, 0), (0, -10))
    c.rect(-.9, -7, 1.8, 4)


@_sld('sld_ds', '단로기·부하개폐기')
def _(c, mark=''):
    c.line((0, 0), (0, -3))
    c.line((0, -7), (0, -10))
    c.line((0, -7), (-2, -3.2))
    c.line((-.8, -3), (.8, -3))
    if mark:
        t(c, 1.8, -5, mark, 1.6, a='ML')


@_sld('sld_cb', '차단기(VCB·ACB)')
def _(c, mark='VCB'):
    c.line((0, 0), (0, -2.6))
    c.line((0, -7.4), (0, -10))
    c.rect(-2.4, -7.4, 4.8, 4.8)
    t(c, 0, -5, mark, 1.35)


@_sld('sld_tr', '변압기')
def _(c):
    c.line((0, 0), (0, -1.4))
    c.circle(0, -3.9, 2.5)
    c.circle(0, -7.3, 2.5)
    c.line((0, -9.8), (0, -11))


@_sld('sld_ct', '변류기(CT)')
def _(c):
    c.line((0, 0), (0, -10))
    c.circle(0, -5, 1.3)
    c.line((1.3, -5), (3.4, -5), lw=.18)


@_sld('sld_wh', '전력량계')
def _(c, mark='WH'):
    c.line((0, 0), (0, -2.4))
    c.line((0, -7.6), (0, -10))
    c.rect(-2.6, -7.6, 5.2, 5.2)
    t(c, 0, -5, mark, 1.7)


@_sld('sld_la', '피뢰기·서지보호기')
def _(c, mark='SPD'):
    c.line((0, 0), (0, -2.6))
    c.rect(-1.3, -7.4, 2.6, 4.8)
    c.poly([(-.7, -4), (.7, -4), (0, -6)], fill=True)
    c.line((0, -7.4), (0, -10))
    t(c, 1.9, -5, mark, 1.6, a='ML')


@_sld('sld_ground', '접지')
def _(c):
    c.line((0, 0), (0, -2))
    for i, w in enumerate((2.2, 1.4, .6)):
        c.line((-w, -2 - i * .8), (w, -2 - i * .8))


@_sld('sld_generator', '발전기')
def _(c, mark='G'):
    c.circle(0, -4, 4)
    t(c, 0, -4, mark, 3)


@_sld('sld_motor', '전동기')
def _(c, mark='M'):
    c.line((0, 0), (0, -2))
    c.circle(0, -5, 3)
    t(c, 0, -5, mark, 2.6)


@_sld('sld_ats', '자동절체스위치(ATS)')
def _(c):
    c.rect(-5, -9, 10, 7)
    c.line((-3, 0), (-3, -4))
    c.line((3, 0), (3, -4))
    c.line((0, -7), (0, -10))
    c.line((0, -7), (-2.4, -4.2))
    t(c, 6, -5.5, 'ATS', 1.8, a='ML')


@_sld('sld_meter', '계기')
def _(c, mark='V'):
    c.circle(0, 0, 2.2)
    t(c, 0, 0, mark, 1.9)


@_sld('sld_out', '부하로 나가는 회로')
def _(c):
    c.line((0, 0), (0, -5))
    c.poly([(-.9, -5), (.9, -5), (0, -7)], fill=True)


# ======================================================================== network, cctv
@symbol('lan', '통신 콘센트(LAN)', 'comm', True, 'back', '통신·CCTV')
def _(c, n=2):
    c.poly([(-1.9, -3.2), (1.9, -3.2), (0, 0)])
    mark(c, 0, -2.3, str(n), 1.3)


@symbol('phone', '전화', 'comm', True, 'back', '통신·CCTV')
def _(c):
    c.poly([(-1.9, -3.2), (1.9, -3.2), (0, 0)], fill=True)


@_p('ap', '무선 AP', 'comm', '통신·CCTV')
def _(c):
    c.circle(0, 0, .7, fill=True)
    for r in (1.5, 2.4):
        c.arc(0, 0, r, 35, 145)
        c.arc(0, 0, r, 215, 325)


@_p('cam_dome', '돔 카메라', 'cctv', '통신·CCTV')
def _(c):
    c.circle(0, 0, 1.8)
    c.poly(arc_pts(0, 0, 1.8, 180, 360, 12), fill=True)


@_p('cam_bullet', '불릿 카메라', 'cctv', '통신·CCTV')
def _(c):
    """looks south"""
    c.rect(-1, -1.6, 2, 3.4)
    c.poly([(-1, -1.6), (1, -1.6), (1.7, -2.9), (-1.7, -2.9)], fill=True)
    c.line((0, 1.8), (0, 2.8))
    c.line((-1, 2.8), (1, 2.8))


def _box(c, mark, w=11, h=6, wide=None):
    c.rect(-w / 2, -h / 2, w, h, .8)
    t(c, 0, 0, mark, 1.9)


for _n, _l, _m in (('net_router', '라우터', 'Router'), ('net_firewall', '방화벽', 'F/W'), ('net_core', '백본 스위치', 'L3 SW'), ('net_switch', '액세스 스위치', 'L2 SW'), ('net_poe', 'PoE 스위치', 'PoE'),
                   ('net_server', '서버', 'Server'), ('net_nvr', 'NVR 녹화기', 'NVR'), ('net_nas', '저장장치', 'NAS'), ('net_pc', 'PC', 'PC'), ('net_monitor', '관제 모니터', 'Monitor')):
    symbol(_n, _l, 'comm', True, 'center', '통신·CCTV')(lambda c, m=_m: _box(c, m))


@_p('net_cloud', '인터넷 회선', 'comm', '통신·CCTV')
def _(c):
    c.poly([(-6, -2.2, 0), (6, -2.2, 1), (6.2, 1, .7), (2.6, 2.6, .9), (-3, 2.8, .7), (-6.4, 1, .9)])
    t(c, 0, .2, 'Internet', 1.8)


# ======================================================================== fire (paper mm); colours follow the usual red / green
def _sign(c, col, r=2.6):
    c.rect(-r, -r, 2 * r, 2 * r, .3, fill=col, color=col, lw=.05)


@_p('extinguisher', '소화기', 'fire', '소방·피난')
def _(c):
    _sign(c, RED)
    c.poly(round_rect(-.75, -2, 1.7, 3, .5), fill=WHITE, color=WHITE, lw=.05)
    c.poly([(-.2, 1), (.4, 1), (.4, 1.5), (-.2, 1.5)], fill=WHITE, color=WHITE, lw=.05)
    c.line((-.9, 1.9), (1.1, 1.6), color=WHITE, lw=.3)
    c.line((-.2, 1.5), (-1.6, 1), (-1.6, -.4), color=WHITE, lw=.3)


@_p('hydrant', '옥내소화전', 'fire', '소방·피난')
def _(c):
    _sign(c, RED)
    c.circle(0, .1, 1.7, color=WHITE, lw=.35)
    c.circle(0, .1, .9, color=WHITE, lw=.3)
    c.line((1.7, .1), (1.7, -1.9), (.6, -1.9), color=WHITE, lw=.35)


@_p('call_point', '발신기', 'fire', '소방·피난')
def _(c):
    _sign(c, RED)
    c.circle(0, 0, 1.6, color=WHITE, lw=.3)
    c.circle(0, 0, .7, fill=WHITE, color=WHITE)


@_p('alarm_bell', '경종(비상벨)', 'fire', '소방·피난')
def _(c):
    c.circle(0, 0, 2)
    t(c, 0, 0, 'B', 1.9)


@_p('smoke', '연기감지기', 'fire', '소방·피난')
def _(c):
    c.rect(-1.8, -1.8, 3.6, 3.6)
    t(c, 0, 0, 'S', 1.9)


@_p('heat', '열감지기', 'fire', '소방·피난')
def _(c):
    c.circle(0, 0, 1.8)
    c.poly(arc_pts(0, 0, 1.8, 0, 180, 12), fill=True)


@_p('sprinkler', '스프링클러 헤드', 'fire', '소방·피난')
def _(c):
    c.circle(0, 0, 1.1)
    c.circle(0, 0, .35, fill=True)
    for a in (0, 90, 180, 270):
        a = math.radians(a)
        c.line((1.1 * math.cos(a), 1.1 * math.sin(a)), (1.9 * math.cos(a), 1.9 * math.sin(a)))


def _runner(c, x, y, k, col=WHITE):
    """running figure"""
    c.circle(x + .55 * k, y + 1.5 * k, .33 * k, fill=col, color=col, lw=.05)
    c.line((x + .25 * k, y + 1.0 * k), (x - .15 * k, y - .1 * k), color=col, lw=.5)
    c.line((x - .15 * k, y - .1 * k), (x + .55 * k, y - .6 * k), (x + .35 * k, y - 1.5 * k), color=col, lw=.4)
    c.line((x - .15 * k, y - .1 * k), (x - .6 * k, y - .95 * k), (x - 1.35 * k, y - .95 * k), color=col, lw=.4)
    c.line((x + .25 * k, y + .95 * k), (x + 1.0 * k, y + .35 * k), (x + 1.4 * k, y + .7 * k), color=col, lw=.35)
    c.line((x + .25 * k, y + .95 * k), (x - .6 * k, y + .85 * k), (x - .9 * k, y + .25 * k), color=col, lw=.35)


@_p('exit', '비상구', 'exit', '소방·피난')
def _(c):
    c.rect(-4, -2.5, 8, 5, .3, fill=GREEN, color=GREEN, lw=.05)
    c.rect(.6, -2, 2.8, 4, fill=WHITE, color=WHITE, lw=.05)
    _runner(c, -1.5, 0, 1.2)


@_p('stairs_exit', '피난계단', 'exit', '소방·피난')
def _(c):
    c.rect(-4, -2.5, 8, 5, .3, fill=GREEN, color=GREEN, lw=.05)
    c.line((-1, -1.9), (0, -1.9), (0, -1.1), (1, -1.1), (1, -.3), (2, -.3), (2, .5), (3.3, .5), color=WHITE, lw=.45)
    _runner(c, -1.9, -.2, 1.05)


@_p('exit_light', '유도등', 'exit', '소방·피난')
def _(c):
    c.rect(-2.6, -1.1, 5.2, 2.2, fill=GREEN, color=GREEN, lw=.05)
    c.line((-1.7, 0), (1.2, 0), color=WHITE, lw=.35)
    c.poly([(1, .6), (2, 0), (1, -.6)], fill=WHITE, color=WHITE, lw=.05)


@_p('descender', '완강기', 'exit', '소방·피난')
def _(c):
    _sign(c, GREEN)
    c.line((-1.7, 1.9), (1.7, 1.9), color=WHITE, lw=.4)
    c.line((0, 1.9), (0, .9), color=WHITE, lw=.3)
    c.circle(0, .6, .4, fill=WHITE, color=WHITE, lw=.05)
    c.line((0, .2), (0, -.9), color=WHITE, lw=.5)
    c.line((0, 0), (-.8, .9), color=WHITE, lw=.3)
    c.line((-.6, -2), (0, -.9), (.6, -2), color=WHITE, lw=.35)


@_p('aed', '자동심장충격기(AED)', 'exit', '소방·피난')
def _(c):
    _sign(c, GREEN)
    c.poly([(0, -1.9), (-1.7, -.1, 0), (-1.75, .95, -.7), (0, 1.0, -.7), (1.75, .95, 0), (1.7, -.1)], fill=WHITE, color=WHITE, lw=.05)
    c.poly([(.35, .95), (-.7, -.35), (-.05, -.35), (-.35, -1.35), (.7, 0), (.05, 0)], fill=GREEN, color=GREEN, lw=.05)


@_p('first_aid', '구급함', 'exit', '소방·피난')
def _(c):
    _sign(c, GREEN)
    c.poly([(-.55, -1.7), (.55, -1.7), (.55, -.55), (1.7, -.55), (1.7, .55), (.55, .55), (.55, 1.7), (-.55, 1.7), (-.55, .55), (-1.7, .55), (-1.7, -.55), (-.55, -.55)], fill=WHITE, color=WHITE, lw=.05)


@_p('assembly', '집결지', 'exit', '소방·피난')
def _(c):
    c.rect(-3, -3, 6, 6, .3, fill=GREEN, color=GREEN, lw=.05)
    for x, y in ((-.7, .3), (.7, .3), (0, .75)):
        c.circle(x, y, .33, fill=WHITE, color=WHITE, lw=.05)
        c.poly([(x - .4, y - 1.6), (x + .4, y - 1.6), (x + .3, y - .45), (x - .3, y - .45)], fill=WHITE, color=WHITE, lw=.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.line((sx * 2.5, sy * 2.5), (sx * 1.5, sy * 1.6), color=WHITE, lw=.35)
            c.line((sx * 1.4, sy * 2.2), (sx * 1.4, sy * 1.5), (sx * 2.1, sy * 1.5), color=WHITE, lw=.3)


@_p('here', '현재 위치', 'fire', '소방·피난')
def _(c):
    c.circle(0, 0, 3.2, fill=WHITE, color=RED, lw=.6)
    c.poly([(1.9 * math.cos(math.radians(90 + 72 * i / 2)) * (1 if i % 2 == 0 else .42) * 1.15, 1.9 * math.sin(math.radians(90 + 36 * i)) * (1 if i % 2 == 0 else .42) * 1.15) for i in range(10)], fill=RED, color=RED, lw=.05)


# ======================================================================== piping: pipe runs along x through 0,0
def _v(name, label, layer='valve', group='배관·계장'):
    return symbol(name, label, layer, True, 'center', group)


def _bow(c, fill=None, w=3, h=1.7):
    c.poly([(-w, -h), (-w, h), (0, 0)], fill=fill)
    c.poly([(w, -h), (w, h), (0, 0)], fill=fill)


@_v('valve_gate', '게이트 밸브')
def _(c):
    _bow(c)


@_v('valve_globe', '글로브 밸브')
def _(c):
    _bow(c)
    c.circle(0, 0, .75, fill=True)


@_v('valve_ball', '볼 밸브')
def _(c):
    k = 1.05
    c.poly([(-3, -1.7), (-3, 1.7), (-k * .87, k * .5), (-k * .87, -k * .5)])
    c.poly([(3, -1.7), (3, 1.7), (k * .87, k * .5), (k * .87, -k * .5)])
    c.circle(0, 0, k)


@_v('valve_butterfly', '버터플라이 밸브')
def _(c):
    c.line((-1.5, -1.8), (-1.5, 1.8))
    c.line((1.5, -1.8), (1.5, 1.8))
    c.line((-1.5, -1.8), (1.5, 1.8))
    c.circle(0, 0, .5, fill=True)


@_v('valve_check', '체크 밸브')
def _(c):
    c.line((-3, -1.7), (-3, 1.7))
    c.line((3, -1.7), (3, 1.7))
    c.line((-3, 1.7), (3, -1.7))
    c.poly([(3, -1.7), (1.2, -1.45), (2.1, -.35)], fill=True)


@_v('valve_control', '조절 밸브')
def _(c):
    _bow(c)
    c.line((0, 0), (0, 3))
    c.poly([(-1.9, 3), (1.9, 3, .9)])


@_v('valve_solenoid', '솔레노이드 밸브')
def _(c):
    _bow(c)
    c.line((0, 0), (0, 2.4))
    c.rect(-1.4, 2.4, 2.8, 2.6)
    t(c, 0, 3.7, 'S', 1.6)


@_v('valve_motor', '전동 밸브')
def _(c):
    _bow(c)
    c.line((0, 0), (0, 2.4))
    c.circle(0, 3.9, 1.5)
    t(c, 0, 3.9, 'M', 1.5)


@_v('valve_relief', '안전 밸브')
def _(c):
    """inlet from below at 0,0, outlet to the right"""
    c.poly([(-1.7, 0), (1.7, 0), (0, 3)])
    c.poly([(3, 1.3), (3, 4.7), (0, 3)])
    c.line((0, 3), (0, 6.4))
    for i in range(3):
        c.line((-1, 4 + i * .8), (1, 4.4 + i * .8))


@_v('strainer', 'Y형 스트레이너')
def _(c):
    c.line((-3, -1.4), (-3, 1.4))
    c.line((3, -1.4), (3, 1.4))
    c.line((-3, 0), (3, 0), lw=.5)
    c.line((-.6, 0), (1.6, -2.6))
    c.line((.9, -3), (2.3, -2.1))


@_v('reducer', '레듀서')
def _(c):
    c.poly([(-2, -1.6), (-2, 1.6), (2, .8), (2, -.8)])


@_v('flange', '플랜지')
def _(c):
    c.line((-.4, -1.6), (-.4, 1.6))
    c.line((.4, -1.6), (.4, 1.6))


@_v('flex', '플렉시블 조인트')
def _(c):
    c.line((-3, -1.4), (-3, 1.4))
    c.line((3, -1.4), (3, 1.4))
    c.curve((-3, 0), (-2, 1), (-1, -1), (0, 1), (1, -1), (2, 1), (3, 0))


@_v('flowmeter', '유량계')
def _(c):
    c.rect(-3, -1.8, 6, 3.6)
    c.line((-3, -1.8), (3, 1.8))


@_v('gauge', '압력계')
def _(c, mark='P'):
    """stands on the pipe at 0,0"""
    c.line((0, 0), (0, 2.6))
    c.circle(0, 4.8, 2.2)
    t(c, 0, 4.8, mark, 1.9)


@symbol('instrument', '계기(현장)', 'inst', True, 'center', '배관·계장')
def _(c, kind='PI', no='101', panel=False):
    """instrument bubble; panel=True: on the control panel"""
    c.circle(0, 0, 4.2)
    t(c, 0, 1.35, kind, 2)
    t(c, 0, -1.6, no, 1.8)
    if panel:
        c.label = '계기(제어반)'
        c.line((-4.2, 0), (4.2, 0))


@_v('pump', '원심 펌프', 'vessel')
def _(c, r=5):
    """suction at -r, 0; discharge to the right at r*1.3, r*0.68"""
    c.circle(0, 0, r)
    c.line((0, r), (r * 1.3, r), (r * 1.3, r * .35), (r * .93, r * .35))
    c.line((-r * .6, -r * .8), (-r, -r * 1.35), (r, -r * 1.35), (r * .6, -r * .8))
    c.poly([(-r * .45, r * .55), (-r * .45, -r * .55), (r * .7, 0)])


@_v('blower', '송풍기', 'vessel')
def _(c, r=5):
    """suction at -r, 0; discharge to the right at r*1.4, r*0.68"""
    c.circle(0, 0, r)
    c.line((0, r), (r * 1.4, r), (r * 1.4, r * .35), (r * .93, r * .35))
    for a in range(0, 360, 60):
        a = math.radians(a)
        c.line((0, 0), (r * .6 * math.cos(a), r * .6 * math.sin(a)), lw=.18)


@_v('tank', '저장 탱크', 'vessel')
def _(c, w=30, d=36, cone=False, name=''):
    """vertical tank, 0,0 = middle of the body"""
    b = w * .12
    c.poly([(-w / 2, -d / 2, b * 2 / w * 1.0 if not cone else 0), *([(0, -d / 2 - w * .4)] if cone else []), (w / 2, -d / 2), (w / 2, d / 2, b * 2 / w), (-w / 2, d / 2)])
    c.line((-w / 2, d / 2), (w / 2, d / 2), lw=.13)
    c.line((-w / 2, -d / 2), (w / 2, -d / 2), lw=.13)


@_v('tank_open', '개방형 수조', 'vessel')
def _(c, w=36, d=22, level=.7):
    c.line((-w / 2, d / 2), (-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2))
    y = -d / 2 + d * level
    c.line((-w / 2, y), (w / 2, y), lw=.18, ltype='DASHED')
    c.poly([(w * .3, y), (w * .3 - 1.2, y + 2), (w * .3 + 1.2, y + 2)], lw=.18)


@_v('drum', '횡형 탱크', 'vessel')
def _(c, w=40, d=16):
    k = .5
    c.poly([(-w / 2 + d * .2, -d / 2), (w / 2 - d * .2, -d / 2, k), (w / 2 - d * .2, d / 2), (-w / 2 + d * .2, d / 2, k)])


@_v('heat_exchanger', '열교환기', 'vessel')
def _(c, w=30, d=12):
    c.rect(-w / 2, -d / 2, w, d)
    c.line((-w / 2 + 4, -d / 2), (-w / 2 + 4, d / 2), lw=.18)
    c.line((w / 2 - 4, -d / 2), (w / 2 - 4, d / 2), lw=.18)
    c.line((-w / 2 + 4, 0), (-w * .2, 0), (-w * .1, d * .3), (w * .1, -d * .3), (w * .2, 0), (w / 2 - 4, 0), lw=.25)


@_v('agitator', '교반기', 'vessel')
def _(c, d=24):
    """motor on top at 0,0; shaft goes down d"""
    c.rect(-2.4, 0, 4.8, 5)
    t(c, 0, 2.5, 'M', 2.2)
    c.line((0, 0), (0, -d))
    c.poly([(0, -d), (-4, -d - 1), (-4, -d + 1)])
    c.poly([(0, -d), (4, -d - 1), (4, -d + 1)])


@_v('filter', '여과기', 'vessel')
def _(c, w=14, d=18):
    c.poly([(-w / 2, -d / 2, .3), (w / 2, -d / 2), (w / 2, d / 2, .3), (-w / 2, d / 2)])
    c.line((-w / 2, -d * .15), (w / 2, -d * .15), ltype='HIDDEN', lw=.18)
    for i in range(5):
        c.circle(-w * .32 + i * w * .16, d * .05, .5, lw=.13)
        c.circle(-w * .32 + i * w * .16, d * .16, .5, lw=.13)


@_v('compressor', '압축기', 'vessel')
def _(c, r=5):
    c.circle(0, 0, r)
    c.line((-r * .82, r * .57), (r * .96, r * .27))
    c.line((-r * .82, -r * .57), (r * .96, -r * .27))


@_v('drain', '배수', 'pipe2')
def _(c):
    c.line((0, 0), (0, -2))
    c.poly([(-2.2, -2), (2.2, -2), (0, -4.6)])
