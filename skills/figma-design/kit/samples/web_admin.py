"""B2B operations product, 5 frames at 1440. '충전 관제': 전기차 충전소 운영.
Idea: every charger carries its last 24 hours as a strip of 24 cells, in the list, on the detail and on the home screen. The eye finds the broken one without reading."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from figkit import Kit

k = Kit('steel', name='충전 관제', platform='web')
STATE = {'c': 'brand', 'i': 'art1', 'f': 'accent', 'x': 'line'}        # charging, idle, fault, no signal


def strip(hours, w=240, h=20):
    """24 cells, one per hour: c charging, i idle, f fault, x no signal."""
    cell = (w - 23 * 2) / 24
    return k.free(w, h, [k.rect(round(cell, 2), h, STATE[c], 1, name=f'{i}시').at(round(i * (cell + 2), 2), 0) for i, c in enumerate(hours)], name='24시간 띠')


def key():
    return k.row([k.row(k.rect(12, 12, STATE[c], 2), k.text(t, 'caption', 'ink2'), gap=6) for c, t in (('c', '충전'), ('i', '대기'), ('f', '고장'), ('x', '신호 없음'))], gap=16, name='범례')


def shell(name, active, *body, h=820):
    logo = k.row(k.row(k.icon('zap', 18, 'onBrand', solid=True), w=30, h=30, justify='center', fill='brand', radius='sm'), k.text('충전 관제', 'strong', 'onInverse'), gap=10, pad=(0, 10))
    me = k.row(k.avatar('정수민', 34), k.col(k.text('정수민', 'label', 'onInverse', weight='bold'), k.text('중부 운영팀', 'caption', 'onInverse'), gap=0), gap=10, pad=(0, 10))
    nav = k.sidebar(logo, [('관제 홈', 'layout-dashboard', '01 관제 홈'), ('충전기', 'zap', '02 충전기 목록', 7), ('정비 요청', 'clock', '04 정비 요청', 3), ('정산', 'wallet'), ('보고서', 'chart-column')], active, me)
    return k.frame(name, 1440, h, nav, k.col(*body, w='fill', h='fill', pad=(28, 32), gap=22, name='본문'), layout='horizontal')


def bar(title, sub, *actions):
    return k.row(k.col(k.text(title, 'h2'), k.text(sub, 'label', 'ink2'), gap=0, w='fill'), *actions, gap=10, name='페이지 머리')


rows = [('DJ-0412', '대전 유성 공영주차장', 'cccccciiiiccccffffffffff', ('고장', 'bad'), '10시간 12분', 0), ('DJ-0388', '대전역 환승센터', 'ciciccccfcccfccccfccciff', ('고장', 'bad'), '1시간 40분', 31.2), ('CJ-0107', '청주 오창 테크노파크 제3주차장 지하 2층', 'iiiiiicccccccxxxxxxxxxxx', ('신호 없음', 'warn'), '11시간', None),
        ('CJ-0110', '청주 시외버스터미널', 'iiiciiicccccciicccccccci', ('충전', 'brand'), None, 284.5), ('SJ-0021', '세종 호수공원', 'iiiiiiiicccciicccciiccii', ('대기', 'neutral'), None, 146), ('SJ-0034', '세종 정부청사 7동', 'iiiiiiccccccccccccciiiii', ('대기', 'neutral'), None, 212.8), ('GJ-0009', '공주 산성시장', 'iiiiiiiiiciiiiiciiiiiiii', ('대기', 'neutral'), None, 18.4)]

shell('01 관제 홈', '관제 홈', bar('지금 손봐야 할 충전기 3대', '중부권 충전기 128대 · 1월 14일 목요일 오후 6시', k.button('정비 요청', 'primary', 'M', icon='plus', to='04 정비 요청')),
      k.row(k.card(k.heading('먼저 갈 곳', '충전기 전체', to='02 충전기 목록', role='h3'), [k.row(k.col(k.text(r[1], 'strong', lines=1), k.text(f'{r[0]} · {r[4]}째 멈춤', 'caption', 'ink2'), gap=0, w=250), strip(r[2], 300), k.spacer(), k.badge(*r[3]), k.button('담당 정하기', 'outline', 'S'), gap=18, pad=(12, 0), line='top') for r in rows[:3]], gap=8, w='fill', name='먼저 갈 곳'),
            k.col(k.kpi('가동률', '94.6', '%', '-0.6%p', False, '어제보다, 목표 97%', [97, 97.2, 96.8, 97.1, 96.4, 95.2, 94.6]), k.kpi('오늘 충전량', '18.4', 'MWh', '+6.3%', True, '지난주 목요일보다', [14, 15, 15.6, 16, 17.2, 17.3, 18.4]), w=300, gap=14), gap=16, align='min'),
      k.row(k.card(k.col(k.text('저녁 7시에 빈자리가 가장 적습니다', 'h3'), k.text('시간대별 사용 중인 충전기, 대', 'caption', 'ink2'), gap=0), k.lines([f'{h}시' for h in range(8, 23)], [('오늘', [22, 31, 38, 41, 47, 52, 55, 58, 66, 79, 92, None, None, None, None], 'brandText'), ('4주 평균', [20, 28, 34, 39, 45, 49, 51, 55, 63, 77, 90, 97, 88, 70, 48], 'ink3', False)], 780, 250, fs=13, dots=[(1, 11, '19시 97대')], ticks=[0, 50, 100], zero=True), gap=14, w='fill'),
            k.card(k.text('고장 원인, 최근 30일', 'h3'), k.hbars([('커넥터 걸림', 21), ('통신 끊김', 14), ('결제 단말', 6), ('화면', 3)], 260, 13, highlight=0, fmt=lambda v: f'{v}건'), k.text('커넥터 걸림의 절반은 영하 8도 아래에서 생겼습니다.', 'caption', 'ink2'), gap=16, w=300), gap=16, align='min'))

shell('02 충전기 목록', '충전기', bar('충전기', '최근에 본 7대, 멈춘 것부터', k.button('내려받기', 'outline', 'M', icon='download'), k.button('정비 요청', 'primary', 'M', icon='plus', to='04 정비 요청')),
      k.row(k.search('이름이나 번호').set(w=300), k.chip('최근에 본 것', True), k.chip('대전'), k.chip('세종'), k.spacer(), key(), gap=8),
      k.row(k.col(k.table([('번호', 84), ('위치', 'fill'), ('지난 24시간', 240), ('상태', 92), ('충전량 kWh', 96, 'r')], [[r[0], r[1], strip(r[2]), k.badge(*r[3]), r[5]] for r in rows], selected=0, density=52), k.row(k.text('1-7 / 7', 'label', 'ink2', w='fill'), k.pager(1, 1)), gap=14, w='fill'),
            k.card(k.row(k.col(k.text('DJ-0412', 'caption', 'ink2'), k.text('대전 유성 공영주차장', 'h3'), gap=0, w='fill'), k.icon('x', 20, 'ink2')), k.badge('10시간째 멈춤', 'bad'), strip(rows[0][2], 268, 28), k.keyvals([('원인 추정', '커넥터 걸림'), ('마지막 충전', '오전 7:52'), ('놓친 충전', '약 14건'), ('담당', '아직 없음')], gap=8), k.timeline([('08:01', '커넥터 오류 E-14', '차량에서 빠지지 않음', 'done'), ('08:03', '원격 재시작 실패', None, 'done'), ('지금', '현장 방문이 필요합니다', None, 'now')], 48), k.button('담당 정하기', 'primary', 'M', w='fill', to='04 정비 요청'), w=308, gap=16, pad=20, name='상세'), gap=16, align='min'))

shell('03 여러 대 고르기', '충전기', bar('충전기', '두 대를 골라 한 번에 처리하는 모습', k.button('내려받기', 'outline', 'M', icon='download')),
      k.row(k.col(k.select('상태', '전체 상태'), k.select('지역', '중부권 전체', ['중부권 전체', '대전', '세종', '충북'], open=True), w=220, gap=16, clip=False), k.col(k.bulkbar(2, [('담당 정하기', 'user'), ('원격 재시작', 'refresh-cw'), '정비 요청'], unit='대'), k.table([('번호', 84), ('위치', 'fill'), ('지난 24시간', 240), ('상태', 92), ('충전량 kWh', 96, 'r')], [[r[0], r[1], strip(r[2]), k.badge(*r[3]), r[5]] for r in rows], selected=(0, 1), density=52, checks=True), gap=12, w='fill', name='표'), gap=16, align='min'))

shell('05 목록 상태', '충전기', bar('빈 목록, 불러오는 중, 연결 끊김', '같은 자리에서 바뀌는 세 가지 상태'),
      k.row([k.card(k.text(t, 'label', 'ink2'), body, w='fill', h=560, gap=20) for t, body in (('조건에 맞는 것이 없을 때', k.empty(k.scene(220, 170, 'bulb', back='circle'), '주의할 충전기가 없습니다', '128대가 모두 정상입니다.\n마지막 확인 오후 6:00', '전체 보기', kind='outline')), ('불러오는 중', k.skeleton(5)), ('연결이 끊겼을 때', k.col(k.notice('오후 5:42 이후 새 신호가 없습니다. 아래는 마지막으로 받은 내용입니다.', 'warn', '관제 서버와 연결이 끊겼습니다'), [k.listrow(r[1], f'{r[0]} · 오후 5:42 기준', trailing=None) for r in rows[3:6]], k.button('다시 연결', 'secondary', 'M', icon='refresh-cw'), gap=8)))], gap=16, align='min'))

shell('04 정비 요청', '정비 요청', bar('정비 요청 만들기', '대전 유성 공영주차장 · DJ-0412'), k.steps(['무엇이 문제인가요', '누가 언제 가나요', '확인'], 1),
      k.row(k.col(k.text('누가 언제 가나요', 'h3'), k.row(k.input('담당 업체', '한빛전기 유성점').set(w='fill'), k.input('담당자 휴대전화', '010-0000-12', help='숫자 11자리를 넣어 주세요', state='Error').set(w='fill'), gap=16, align='min'), k.row(k.input('방문 날짜', '2027. 1. 15. 금요일', icon='calendar').set(w='fill'), k.input('도착 시각', '오전 9:00', icon='clock').set(w='fill'), gap=16),
                  k.input('전달할 말', placeholder='출입 방법, 주차 위치처럼 현장에서 필요한 것'), k.check('도착 30분 전에 주차장 관리실에 알리기', True), k.row(k.button('이전', 'outline', 'M'), k.spacer(), k.button('임시 저장', 'ghost', 'M'), k.button('확인으로', 'primary', 'M', state='Disabled'), gap=8), gap=20, w='fill', name='입력'),
            k.card(k.text('요청 요약', 'h3'), strip(rows[0][2], 268, 28), k.keyvals([('증상', '커넥터가 빠지지 않음'), ('부품', '커넥터 잠금 핀 1개'), ('예상 시간', '40분')], ('예상 비용', '86,000원'), gap=10), k.notice('내일 오전에 고치면 놓치는 충전을 9건쯤 줄일 수 있습니다.', 'brand'), w=308), gap=32, align='min'))

k.save(sys.argv[1] if len(sys.argv) > 1 else 'out/web_admin.figcraft')
