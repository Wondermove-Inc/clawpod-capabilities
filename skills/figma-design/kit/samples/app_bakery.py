"""Consumer app, 9 screens. '갓구움': order bread for the moment it leaves the oven.
Idea: the oven window. Photos sit behind an arched opening, and the home screen is a timetable of what comes out next, not a list of shops."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from figkit import Kit

P = lambda name: f'{HERE}/photos/{name}.jpg'
k = Kit('butter', name='갓구움')
k.tabs([('오븐', 'clock', '02 오븐 시간표'), ('지도', 'map-pin', '03 지도'), ('주문', 'shopping-bag', '09 주문 없음'), ('나', 'user')])


def window(photo, w, h, *kids, **o):
    """The oven window: round at the top, almost square at the bottom."""
    r = min(w, h) / 2
    return k.photo(P(photo), *kids, w=w, h=h, radius=[r, r, 14, 14], **o)


@k.component('빵 시간')
def bake(time, bread, shop, left, photo, now=False):
    return k.col(k.photo(P(photo), w=132, h=150, radius=[66, 66, 12, 12], pad=0), k.col(k.text(time, 'h3', name='나오는 시각'), k.text(bread, 'strong', name='빵', lines=1), k.text(shop, 'caption', 'ink2', name='가게', lines=1), gap=0), k.badge(left, 'accent' if now else 'neutral'), w=132, gap=10)


@k.component('가게')
def shop(name, sub, next_bake, photo):
    return k.row(k.photo(P(photo), w=76, h=88, radius=[38, 38, 10, 10], pad=0), k.col(k.text(name, 'strong', name='가게 이름', lines=1), k.text(sub, 'label', 'ink2', name='거리와 별점', lines=1), k.text(next_bake, 'label', 'accentText', weight='bold', name='다음 빵', lines=1), gap=3, w='fill'), k.icon('chevron-right', 18, 'ink3'), gap=14)


@k.component('메뉴')
def menu(name, desc, price, photo, soldout=False):
    return k.row(k.col(k.text(name, 'strong', 'ink3' if soldout else 'ink', name='메뉴 이름', lines=1), k.text(desc, 'label', 'ink3' if soldout else 'ink2', name='소개', lines=2), k.text(price, 'strong', 'ink3' if soldout else 'ink', name='가격'), gap=3, w='fill'), k.photo(P(photo), w=92, h=92, radius='md', pad=0), gap=16, pad=(14, 0), line='bottom')


k.screen('01 시작', k.spacer(), k.text('방금 나온 빵,\n식기 전에', 'display', size=42), k.text('동네 빵집의 오븐 시간을 알려 드려요.\n나오는 시각에 맞춰 찾으러 가세요.', 'body', 'ink'),
         bleed=k.col(window('croissant', 313, 372), h=452, pad=[80, 40, 0, 40], align='center', fill='brand', name='오븐 창'), fill='brand', gap=14,
         footer=k.col(k.col(k.button('내 동네 빵집 찾기', 'inverse', w='fill', to='02 오븐 시간표'), k.text('이미 계정이 있어요', 'strong', align='center', to='02 오븐 시간표'), pad=[0, 20, 12, 20], gap=18), k.homebar(), name='하단 고정'))

k.screen('02 오븐 시간표',
         k.card(k.row(k.col(k.text('가장 먼저 나와요', 'label', 'onBrand', weight='bold'), k.row(k.text('12', 'num', 'onBrand', size=76, height=100), k.text('분 뒤', 'h2', 'onBrand'), gap=4, align='baseline'), k.text('소금빵 · 밀밭제빵소', 'strong', 'onBrand'), k.text('11:30에 24개', 'label', 'onBrand'), gap=2, w='fill'), window('croissant', 118, 150), gap=12), k.button('자리 맡기', 'inverse', w='fill', to='05 찾는 시간'), fill='brand', pad=20, gap=16),
         k.heading('오늘 나올 빵', '전체', role='h2'),
         k.row(bake('11:30', '소금빵', '밀밭제빵소', '12분 뒤', 'croissant', True), bake('12:00', '우유식빵', '하루식빵', '42분 뒤', 'loaf'), bake('13:30', '통밀 캉파뉴', '느린오븐', '2시간 뒤', 'campagne'), gap=14, align='min', w=373, overflow='horizontal', name='시간표'),
         k.heading('걸어서 갈 수 있어요'),
         k.col(shop('밀밭제빵소', '350m · 별점 4.8', '11:30 소금빵', 'bakery-counter'), shop('느린오븐 성북점', '620m · 별점 4.9', '13:30 통밀 캉파뉴', 'bakery-room'), gap=14),
         header=k.appbar('성북동 오븐', big=True, right=[('search', '03 지도'), 'bell']), tab='오븐', gap=22)

k.screen('03 지도', k.free(393, 640, k.map(393, 640, [(.24, .20, '하루식빵'), (.52, .42, '밀밭제빵소', True), (.78, .60, '느린오븐'), (.38, .74)], [3, 1], radius=0).at(0, 0), k.search('동네나 빵 이름').set(w=353, fill='#FFFFFF', effectStyle='Elevation/1 card').at(20, 12)), k.col(shop('밀밭제빵소', '350m · 걸어서 5분', '11:30 소금빵 24개', 'bakery-counter').set(to='04 빵집'), pad=(16, 20), fill='surface'), pad=0, gap=0, top=0, tab='지도')

k.screen('04 빵집',
         k.col(k.row(k.text('밀밭제빵소', 'h1', w='fill'), k.iconbutton('heart', 'sunken')), k.row(k.rating(4.8, 312), k.text('성북동 · 오늘 19시까지', 'label', 'ink2'), gap=10), gap=6),
         k.col(k.text('오늘 오븐', 'h3'), k.timeline([('10:00', '크루아상', '모두 나갔어요', 'done'), ('11:30', '소금빵 24개', '12분 뒤에 나와요', 'now'), ('14:00', '바게트 16개', None, 'next')]), gap=12),
         k.col(k.text('메뉴', 'h3'), menu('소금빵', '게랑드 소금과 발효 버터. 겉은 바삭하고 속은 비어 있어요.', '3,200원', 'croissant'), menu('바게트', '하루 숙성한 반죽으로 두 번만 구워요.', '4,800원', 'baguettes'), menu('브리오슈', '오늘은 모두 나갔어요.', '7,500원', 'braided', soldout=True), gap=0),
         bleed=k.photo(P('bakery-counter'), h=290, scrim='top', name='가게 사진'), status='#FFFFFF', gap=26, top=22, footer=k.dock(k.button('소금빵 자리 맡기', w='fill', to='05 찾는 시간')))

k.screen('05 찾는 시간', k.text('언제 찾으러\n오시겠어요?', 'h1'), k.dates([('목', 14), ('금', 15), ('토', 16), ('일', 17), ('월', 18)], 0, off=[3]),
         k.col(k.heading('빵이 나오는 시각', role='h3'), k.slots([('11:30', '갓 나와요'), '11:45', '12:00', ('12:15', '마감'), '12:30', ('14:00', '3개 남음')], '11:30'), gap=12),
         k.row(k.col(k.text('소금빵', 'strong'), k.text('한 사람이 6개까지', 'label', 'ink2'), gap=2, w='fill'), k.stepper(4), gap=12),
         k.notice('나온 뒤 30분까지 자리를 지켜 드려요.', 'accent', icon='clock'), header=k.appbar('찾는 시간', to='back'), gap=26,
         footer=k.dock(k.button('4개, 12,800원 주문하기', w='fill', to='06 주문 확인')))

k.screen('06 주문 확인', k.row(window('croissant', 92, 108), k.col(k.text('소금빵 4개', 'h2'), k.text('밀밭제빵소 · 성북로 24', 'label', 'ink2'), k.text('1월 14일 목요일 11:30', 'strong', 'accentText'), gap=3, w='fill'), gap=16),
         k.col(k.text('결제 수단', 'h3'), k.check('가온카드 1234', True, round=True), k.check('계좌 이체', False, round=True), gap=2), k.input('쿠폰 번호', 'GOODBREAD', help='1,000원을 깎았어요'),
         k.keyvals([('소금빵 3,200원 × 4', '12,800원'), ('쿠폰', '-1,000원'), ('봉투', None)], ('낼 금액', '11,800원')), header=k.appbar('주문 확인', to='back'), gap=28,
         footer=k.dock(k.text('나온 뒤에는 취소할 수 없어요.', 'caption', 'ink2', align='center'), k.button('11,800원 결제하기', w='fill', to='07 찾는 번호')))

k.screen('07 찾는 번호', k.spacer(8), k.text('27', 'num', 'onBrand', size=190, align='center', height=100), k.text('찾는 번호', 'strong', 'onBrand', align='center'),
         k.card(k.row(k.icon('clock', 22), k.text('11:30에 오븐에서 나와요', 'strong', w='fill'), gap=10), k.progress(.7, 313, tone='accent'), k.keyvals([('빵', '소금빵 4개'), ('가게', '밀밭제빵소'), ('자리', '12:00까지 지켜 드려요')]), gap=16), k.text('계산대에서 번호만 말씀해 주세요.', 'label', 'onBrand', align='center'), fill='brand', gap=18,
         footer=k.dock(k.button('길 찾기', 'inverse', w='fill', icon='map-pin', to='03 지도'), k.button('시간표로 돌아가기', 'ghost', w='fill', to='02 오븐 시간표')))

k.screen('08 자리 놓침', k.search('동네나 빵 이름', '소금빵'), k.notice('방금 다른 분이 마지막 자리를 맡으셨어요.', 'bad'), k.text('비슷한 시각에 나와요', 'h2'), k.col(shop('하루식빵', '480m · 별점 4.7', '12:00 우유식빵 9개', 'loaf'), shop('느린오븐 성북점', '620m · 별점 4.9', '13:30 통밀 캉파뉴 12개', 'campagne'), gap=14), k.button('밀밭제빵소 다음 소금빵 알림 받기', 'secondary', w='fill', icon='bell'), header=k.appbar('다시 고르기', to='back'), tab='오븐')
k.screen('09 주문 없음', k.spacer(), k.empty(k.scene(260, 210, 'bread', back='arch'), '아직 맡은 자리가 없어요', '오늘 11:30에 소금빵이 나와요.\n지금 맡으면 줄을 서지 않아요.', '시간표 보기', '02 오븐 시간표', 'inverse'), k.spacer(), header=k.appbar('주문', big=True), tab='주문')

k.handoff({'02 오븐 시간표': ['맨 위 시간은 1분마다 줄어든다. 0이 되면 "지금 나왔어요"로 바꾸고 목록의 첫 빵으로 넘어간다.', '시간표 줄은 옆으로 넘긴다. 가장 이른 빵이 왼쪽.'], '03 지도': '지도는 그림이다. 지도 SDK로 바꾸고 핀 모양만 가져간다.',
           '05 찾는 시간': ['마감된 칸은 누를 수 없다.', '수량은 1에서 6까지, 남은 개수보다 많으면 줄인다.'], '07 찾는 번호': '뒤로 가기는 02로 간다. 결제 화면으로 돌아가지 않는다.', '08 자리 놓침': '결제 직전에 자리가 없어졌을 때만 보인다.'})
k.save(sys.argv[1] if len(sys.argv) > 1 else 'out/app_bakery.figcraft')
