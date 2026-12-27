// 확인한 것과 뺀 것이 보이는 이슈 트리. node issue_tree.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'issue',
  title: '왜 온라인 매출이 줄었나',
  subtitle: '방문이 아니라 결제 단계에서 새고 있다',
  items: `
온라인 매출 14% 감소
  방문이 줄었나? | −2%, 거의 그대로 {no}
    검색 유입
    광고 유입
    직접 방문
  사는 비율이 낮아졌나? | 3.1% → 2.4% {yes}
    상품 화면 | 이탈 변화 없음 {no}
    장바구니 | 담는 비율 그대로 {no}
    결제 화면 | 인증 오류 3배 {yes, focus}
  한 번에 사는 금액이 줄었나? | 58,000원, 그대로 {no}
    묶음 구매
    무료 배송 기준`,
};
if (require.main === module) draw(process.argv[2] || 'issue_tree', module.exports);
