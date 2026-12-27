// 예산이 들어와 나가는 길. node budget_flow.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sankey',
  title: '시립도서관 2027년 예산은 어디서 와서 어디로 가나',
  subtitle: '열에 여섯은 사람과 책에 쓴다',
  unit: '억 원',
  flows: `
시 보조금 > 예산: 62
국비 > 예산: 18
이용료·대관 > 예산: 7
기부금 > 예산: 3
예산 > 인건비: 34
예산 > 자료 구입: 21
예산 > 건물 운영: 17
예산 > 프로그램: 11
예산 > 전산: 7
자료 구입 > 종이책: 12
자료 구입 > 전자책: 6
자료 구입 > 잡지·신문: 3
건물 운영 > 전기·난방: 9
건물 운영 > 청소·경비: 8`,
  nodes: '자료 구입 {focus}',
  heads: '들어오는 돈 | 예산 | 쓰는 곳 | 세부',
};
if (require.main === module) draw(process.argv[2] || 'budget_flow', module.exports);
