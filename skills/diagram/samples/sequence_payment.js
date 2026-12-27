// 결제 승인 시퀀스. node sequence_payment.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sequence',
  title: '간편결제 승인 순서',
  subtitle: '승인이 실패하면 재고를 되돌리고 다른 결제 수단을 안내한다',
  actors: `
고객 = 고객 앱 {icon:device-mobile}
주문 = 주문 서비스 {icon:shopping-cart}
재고 = 재고 서비스 {icon:package}
결제 = 결제 서비스 {icon:credit-card}
PG = 결제대행사 | 외부 {icon:building-bank}`,
  steps: `
고객 => 주문: 주문 요청
주문 > 재고: 재고 확보
재고 ..> 주문: 확보 완료, 10분 유지
주문 => 결제: 결제 요청
결제 => PG: 승인 요청
PG ..> 결제: 승인 결과
alt 승인 성공
결제 ..> 주문: 결제 완료
주문 > 재고: 재고 차감 확정
주문 ..> 고객: 주문 완료 화면
else 승인 실패
결제 ..> 주문: 실패 사유
주문 > 재고: 재고 되돌림
주문 ..> 고객: 다른 결제 수단 안내
end`,
};
if (require.main === module) draw(process.argv[2] || 'sequence_payment', module.exports);
