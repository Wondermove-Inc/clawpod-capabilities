"""재고와 발주: 기준보다 적어지면 "발주할 것"에 저절로 모인다."""
import sys
sys.path.insert(0, __file__.rsplit("/", 2)[0])
from notion_kit import *

p = Plan(sys.argv[1])
home = p.page('재고와 발주', 'clipping_brown', cover='sand', markdown='''
<callout icon="📦" color="brown_bg">
**문 닫을 때 남은 수량만 고칩니다.** 기준보다 적으면 "발주할 것"에 저절로 나옵니다.
</callout>
''')
shops = p.database(home, '거래처', 'people_brown', {'거래처': title, '맡은 분': text, '전화': phone, '주문 마감': text, '오는 날': text})
stock = p.database(home, '재고', 'clipping_brown', {
    '품목': title, '남은 수량': number(), '발주 기준': number(), '한 번에 주문': number(), '단위': select('kg:gray', 'L:gray', '개:gray', '상자:gray'), '거래처': relation(shops, '품목'),
    '상태': formula('ifs(format(prop("남은 수량")) == "", "수량 입력", prop("남은 수량") <= prop("발주 기준"), "지금 발주", prop("남은 수량") <= prop("발주 기준") * 1.5, "곧 발주", "넉넉함")'),
})
orders = p.database(home, '발주 기록', 'receipt_brown', {'발주': title, '상태': status(['주문 전:gray'], ['오는 중:blue'], ['받음:green']), '주문한 날': date, '오는 날': date, '품목': relation(stock, '발주'), '수량': number(), '금액': number('won')})
mill, dairy = p.rows(shops, [
    {'거래처': '한들제분', '맡은 분': '오민석', '전화': '02-555-0119', '주문 마감': '오후 3시', '오는 날': '다음 날'},
    {'거래처': '푸른목장', '맡은 분': '송가영', '전화': '031-555-0136', '주문 마감': '오전 11시', '오는 날': '월, 수, 금'},
])
flour, butter, milk, *_ = p.rows(stock, [
    {'품목': '강력분', '남은 수량': 60, '발주 기준': 40, '한 번에 주문': 100, '단위': 'kg', '거래처': mill},
    {'품목': '버터', '남은 수량': 4, '발주 기준': 5, '한 번에 주문': 10, '단위': 'kg', '거래처': dairy},
    {'품목': '우유', '남은 수량': 12, '발주 기준': 10, '한 번에 주문': 30, '단위': 'L', '거래처': dairy},
    {'품목': '설탕', '남은 수량': 25, '발주 기준': 10, '한 번에 주문': 30, '단위': 'kg', '거래처': mill},
])
p.rows(orders, [
    {'발주': '버터 10kg', '상태': '오는 중', '주문한 날': day(-1), '오는 날': workday(1), '품목': butter, '수량': 10, '금액': 148000},
    {'발주': '강력분 100kg', '상태': '받음', '주문한 날': day(-8), '오는 날': day(-7), '품목': flour, '수량': 100, '금액': 132000},
])
low = lambda *words: either(*[{'property': '상태', 'formula': {'string': {'equals': w}}} for w in words])
p.view(stock, '재고', show=['남은 수량', '단위', '상태', '발주 기준', '한 번에 주문', '거래처'], width={'품목': 130, '남은 수량': 100, '단위': 70, '상태': 110, '발주 기준': 100, '한 번에 주문': 110})
p.view(orders, '발주', show=['상태', '오는 날', '품목', '수량', '금액'], width={'발주': 170}, sort='-주문한 날')
p.view(shops, '거래처', show=['맡은 분', '전화', '주문 마감', '오는 날', '품목'])
p.write(home, '## 발주할 것')
p.show(home, stock, '발주할 것', 'list', filter=low('지금 발주', '곧 발주'), sort='남은 수량', show=['상태', '남은 수량', '단위', '거래처'])
p.write(home, '## 오는 중')
p.show(home, orders, '오는 중', 'list', filter=is_('상태', '오는 중'), sort='오는 날', show=['오는 날', '수량'])
p.write(home, '## 전체 재고')
p.show(home, stock, '재고', 'table', show=['남은 수량', '단위', '상태', '발주 기준', '거래처'], width={'품목': 130, '남은 수량': 100, '단위': 70, '상태': 110, '발주 기준': 100, '거래처': 150})
p.save(sys.argv[2])
