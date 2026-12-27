// 다섯 힘. node five_forces.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'forces',
  title: '배달 커피 시장의 다섯 힘',
  subtitle: '손님이 쉽게 옮겨 가는 것이 가장 큰 부담',
  items: `
경쟁 | 5 | 저가 브랜드 4곳이 반경 500m 안에
신규 | 4 | 창업비 7천만 원, 무인 매장 등장
대체 | 3 | 편의점 커피, 캡슐 커피
공급자 | 2 | 원두 수입사 다수, 우유만 과점
구매자 | 5 | 앱에서 한 번에 비교, 옮기는 비용 없음`,
};
if (require.main === module) draw(process.argv[2] || 'five_forces', module.exports);
