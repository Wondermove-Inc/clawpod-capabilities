// 주문 상태. node order_states.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'state',
  title: '주문 상태 변화',
  subtitle: '배송을 시작하기 전까지는 바로 취소되고, 그 뒤에는 반품으로 처리한다',
  links: `
시작 => 결제 대기: 주문
결제 대기 => 상품 준비: 결제 승인
결제 대기 > 취소됨: 30분 지남
상품 준비 => 배송 중: 송장 등록
상품 준비 > 취소됨: 고객 취소
배송 중 => 배송 완료: 배달
배송 완료 => 구매 확정: 7일 지남
배송 완료 > 반품 중: 반품 신청
반품 중 > 환불됨: 검수 통과
구매 확정 => 끝`,
};
if (require.main === module) draw(process.argv[2] || 'order_states', module.exports);
