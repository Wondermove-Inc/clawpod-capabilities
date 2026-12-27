// 한 해 요약 포스터. node poster_report.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'poster',
  theme: 'editorial',
  page: 'a4',
  title: '한빛물류 2026년 한눈에',
  hero: {
    big: '98.4%',
    text: `약속한 날에 도착한 비율.
2025년보다 2.1%p 올랐습니다.`,
    icon: 'truck',
  },
  sections: [
    [
      {
        title: '한 해의 숫자',
        numbers: `312만 건 | 배송
1,480억 원 | 매출 {focus}
86명 | 새로 온 동료`,
        h: 0.62,
      },
    ],
    [
      {
        title: '돈의 흐름',
        kind: 'sankey',
        unit: '억 원',
        ends: false,
        flows: `택배 > 매출: 820
보관 > 매출: 390
해외 > 매출: 270
매출 > 인건비: 610
매출 > 운송비: 540
매출 > 기타: 210
매출 > 영업이익: 120`,
        nodes: '영업이익 {focus}',
        h: 1.25,
        scale: 0.85,
      },
    ],
    [
      {
        title: '지역별 물량 비중',
        bars: `수도권 | 54 {focus}
영남 | 22
충청 | 13
호남 | 8
강원·제주 | 3`,
        unit: '%',
      },
      { title: '다시 찾은 고객', people: 8, of: 10, icon: 'mood-smile', text: '한 번 맡긴 회사가 다음 해에도 맡겼습니다.' },
    ],
  ],
  source: '한빛물류 경영기획실, 2026년 12월 말 기준',
};
if (require.main === module) draw(process.argv[2] || 'poster_report', module.exports);
