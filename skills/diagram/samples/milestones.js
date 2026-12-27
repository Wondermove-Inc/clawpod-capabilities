// 계획일과 예상일의 차이. node milestones.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'milestones',
  title: '신공장 건설 마일스톤 점검',
  subtitle: '설비 반입이 밀려 시운전 날짜를 다시 잡았다',
  today: '2027-06-10',
  stones: `
토목 공사 완료 | 2027-02-15 | 2027-02-12 | 기초와 배수
골조 완료 | 2027-04-10 | 2027-04-21 | 우천 7일
전기 인입 | 2027-05-20 | 2027-05-20 | 한전 협의 완료
주요 설비 반입 | 2027-06-15 | 2027-07-11 | 독일 공급사 출하 지연 {focus}
시운전 | 2027-08-01 | 2027-08-24 | 두 라인 순차
소방·환경 인허가 | 2027-09-10 | 2027-09-10
양산 개시 | 2027-10-01 | 2027-10-15`,
};
if (require.main === module) draw(process.argv[2] || 'milestones', module.exports);
