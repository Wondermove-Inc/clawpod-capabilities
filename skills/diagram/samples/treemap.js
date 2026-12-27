// 넓이로 보는 몫. node treemap.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'treemap',
  title: '전기 사용량, 어디서 많이 쓰나',
  subtitle: '본사 건물 2026년 한 해',
  unit: 'MWh',
  items: `
냉난방
  중앙 냉방기 | 412 {focus}
  보일러 급수 | 138
  실내기 | 96
  환기 | 71
전산실
  서버 | 236
  냉각 | 124
  무정전 장치 | 22
사무 공간
  조명 | 148
  컴퓨터 | 117
  복합기 | 24
  정수기·냉장고 | 19
공용
  승강기 | 63
  주차장 조명 | 38
  급수 펌프 | 17
  간판 | 9`,
};
if (require.main === module) draw(process.argv[2] || 'treemap', module.exports);
