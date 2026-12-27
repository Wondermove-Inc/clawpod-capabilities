// 두 축으로 놓는 우선순위. node priority_matrix.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'matrix',
  title: '하반기 과제 우선순위',
  subtitle: '효과가 크고 쉬운 일부터, 큰일은 나누어서',
  x: '실행 난이도 | 쉬움 | 어려움',
  y: '기대 효과 | 작음 | 큼',
  zones: '바로 하기 | 나누어 하기 | 틈날 때 | 하지 않기',
  items: `
재고 자동 발주 | 2 | 8.5 {focus}
영수증 사진 정산 | 3 | 6.8
회의실 예약 통합 | 1.6 | 4
ERP 교체 | 8.6 | 8.8
물류센터 이전 | 9.2 | 6.4
사내 앱 개편 | 6.2 | 5.6
종이 결재 없애기 | 3.6 | 7.9
사무실 배치 변경 | 5.8 | 2.4
명함 교체 | 2.8 | 1.5`,
};
if (require.main === module) draw(process.argv[2] || 'priority_matrix', module.exports);
