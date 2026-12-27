// 기댓값을 계산하는 의사결정 나무. node decision_tree.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'decision',
  title: '새 매장, 지금 낼까 기다릴까',
  subtitle: '지금 여는 쪽의 기대 이익이 9,500만 원 더 크다',
  unit: '백만 원',
  tree: `
매장을 낼까? {choice}
  지금 연다
    수요 큼 | 60% | 420
    수요 보통 | 25% | 120
    수요 작음 | 15% | -180
  1년 기다린다
    자리 유지 | 40% | 310
    자리 뺏김 | 60% | 60
  내지 않는다 | 0`,
};
if (require.main === module) draw(process.argv[2] || 'decision_tree', module.exports);
