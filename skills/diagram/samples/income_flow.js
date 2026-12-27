// 매출이 이익이 되기까지. node income_flow.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sankey',
  theme: 'night',
  title: '매출 100원이 이익 9원이 되기까지',
  subtitle: '한빛유통 2026년, 단위 억 원',
  unit: '억 원',
  ends: false,
  flows: `
온라인 > 매출: 540
매장 > 매출: 310
기업 납품 > 매출: 150
매출 > 매출원가: 620
매출 > 매출총이익: 380
매출총이익 > 인건비: 142
매출총이익 > 물류비: 78
매출총이익 > 광고비: 41
매출총이익 > 임차료·기타: 29
매출총이익 > 영업이익: 90`,
  nodes: `
영업이익 {focus}
매출원가 {color:gray}`,
};
if (require.main === module) draw(process.argv[2] || 'income_flow', module.exports);
