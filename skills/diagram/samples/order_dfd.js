// 자료 흐름도. node order_dfd.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'dfd',
  title: '주문 처리 자료 흐름도',
  subtitle: '1수준: 주문에서 배송까지 네 처리와 세 저장소',
  parts: `
[고객]
[결제대행사]
[택배사]
(1 주문 접수)
(2 결제 처리)
(3 출고 지시)
(4 정산)
주문 원장
재고 원장
매출 원장`,
  links: `
고객 > 주문 접수: 주문서
주문 접수 > 주문 원장: 주문 내역
주문 접수 > 결제 처리: 결제 금액
결제 처리 <> 결제대행사: 승인
결제 처리 > 출고 지시: 결제 완료
출고 지시 > 재고 원장: 차감 수량
출고 지시 > 택배사: 송장
결제 처리 > 정산: 결제 내역
정산 > 매출 원장: 일 매출`,
};
if (require.main === module) draw(process.argv[2] || 'order_dfd', module.exports);
