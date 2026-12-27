// 모듈 의존 관계와 서로 물고 도는 곳. node dependency_loop.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'depend',
  title: '주문 모듈 의존 관계',
  subtitle: '결제와 쿠폰이 서로를 부르고 있어 먼저 끊어야 한다',
  links: `
웹 > 주문
관리자 > 상품
주문 > 결제, 재고
상품 > 재고
결제 > 쿠폰
쿠폰 > 결제
쿠폰 > 공통
재고 > 공통`,
};
if (require.main === module) draw(process.argv[2] || 'dependency_loop', module.exports);
