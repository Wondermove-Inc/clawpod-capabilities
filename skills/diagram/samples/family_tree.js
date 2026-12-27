// 가계도. node family_tree.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'family',
  title: '김씨 집안 가계도',
  levels: ['조부모','부모','나와 형제','자녀'],
  people: `
김영호 | 1938~2011 {고인} + 이순자 | 1942
  김민수 | 1964 + 박영희 | 1967
    김지훈 | 1992
    김서연 | 1995 {나} + 정우진 | 1993
      정하윤 | 2024
    김태양 | 1999
  김미경 | 1968 + 최정호 | 1965
    최수아 | 1997
    최도윤 | 2001
  김정수 | 1972`,
};
if (require.main === module) draw(process.argv[2] || 'family_tree', module.exports);
