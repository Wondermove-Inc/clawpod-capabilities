// 이미 아는 지연과 밀리는 날, 확인할 일. node gantt_delay.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'gantt',
  title: '신사옥 이전: 골조 2주 지연, 개소식까지 밀릴 수 있다',
  subtitle: '2027년 6월 10일 기준',
  today: '2027-06-10',
  tasks: `
준비
  부지 계약 완료 {milestone} | 1/31 | 총무팀
  설계 | 2/1 ~ 4/30 | 설계사 {done:100}
  인허가 | 3/1 ~ 5/31 | 설계사 {done:100}
공사
  골조 | 5/1 ~ 8/31 | 시공사 {delay:2주}
  내장 | 8/1 ~ 11/30 | 시공사 {after:골조}
입주 준비
  IT 설비 | 10/1 ~ 11/30 | IT팀
  가구 | 11/1 ~ 11/30 | 총무팀
이전
  부서별 이사 | 12/1 ~ 12/12 | 총무팀 {after:내장}
  개소식 | 12/15 | 총무팀 {milestone, after:부서별 이사}`,
  ending: `지금 확인할 일
시공사 | 골조 만회 공정표를 6월 안에 받기
총무팀 | 만회가 어려우면 이사 날짜 조정안 준비`,
};
if (require.main === module) draw(process.argv[2] || 'gantt_delay', module.exports);
