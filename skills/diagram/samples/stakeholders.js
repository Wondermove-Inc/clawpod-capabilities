// 이해관계자 지도. node stakeholders.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'stakeholders',
  title: '공장 이전 사업의 이해관계자',
  subtitle: '영향력과 관심이 큰 쪽부터 만납니다',
  people: `
대표이사 | 5 | 5 | 최종 결정 {지지}
공장 노조 | 4 | 5 | 통근과 고용 {반대}
이전 지역 시청 | 5 | 4 | 인허가 {지지}
주거래 은행 | 4 | 3 | 자금 {중립}
협력업체 | 2 | 5 | 납품 거리 {중립}
현 지역 주민 | 2 | 3 | 상권 {반대}
이전 지역 주민 | 3 | 4 | 소음, 교통 {중립}
주요 고객사 | 4 | 2 | 납기 {중립}
환경단체 | 3 | 2 | 하천 {반대}
물류 회사 | 1 | 2 | 노선 {지지}`,
};
if (require.main === module) draw(process.argv[2] || 'stakeholders', module.exports);
