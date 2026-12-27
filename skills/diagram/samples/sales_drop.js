// 매출이 떨어진 까닭과 원인 비중. node sales_drop.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'drivers',
  title: '지난달 매출 2.2억 감소, 가장 큰 까닭은 구매율',
  from: '이전 달 | 12억',
  to: '지난달 | 9.8억',
  items: `방문자 | 41만 → 40만
구매율 | 2.9% → 2.3%
객단가 | 10.1만 → 10.6만`,
  why: '구매율은 왜 떨어졌나 | 전체 이탈에서 차지하는 비중',
  causes: `결제 오류 | 45% {icon:credit-card}
배송비 인상 | 30% {icon:truck}
품절 | 15% {icon:package}
기타 | 10% {icon:help-circle}`,
};
if (require.main === module) draw(process.argv[2] || 'sales_drop', module.exports);
