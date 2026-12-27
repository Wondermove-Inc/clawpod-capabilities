// 돌수록 커지는 바퀴. node flywheel.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'flywheel',
  title: '중고 서점이 커지는 원리',
  subtitle: '책이 많아질수록 더 빨리 돈다',
  center: '거래량',
  items: `
책이 많아진다 | 등록 32만 권
원하는 책을 찾는다 | 검색 성공률 81%
자주 들른다 | 월 3.4회
팔 사람도 모인다 | 판매자 1.8만 명
배송비가 내려간다 | 권당 1,900원`,
};
if (require.main === module) draw(process.argv[2] || 'flywheel', module.exports);
