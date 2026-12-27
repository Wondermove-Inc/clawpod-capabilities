// 큰 연도로 읽는 연혁. node history.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'timeline',
  title: '한빛산업이 걸어온 길',
  subtitle: '부품 가공에서 자동화 설비까지',
  events: `
1998 | 한빛정밀 설립 | 직원 7명, 안산 공장
2005 | 첫 수출 | 일본 가전사에 모터 부품 공급
2011 | 연구소 설립 | 자체 설계로 전환
2018 | 자동화 설비 진출 | 로봇 팔 HR-1 출시 {focus}
2023 | 매출 1,000억 원 | 수출 비중 46%
2027 | 베트남 공장 가동 | 연 12만 대 생산`,
};
if (require.main === module) draw(process.argv[2] || 'history', module.exports);
