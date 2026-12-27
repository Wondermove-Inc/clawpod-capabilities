// 진행률, 앞선 일, 오늘 선이 있는 일정. node gantt.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'gantt',
  title: '차세대 인사시스템 구축 일정',
  subtitle: '3월 착수, 8월 2일 전사 전환',
  today: '2027-05-12',
  tasks: `
분석
  현행 업무 조사 | 3/2 ~ 3/19 | 인사팀 {done:100}
  요구사항 확정 | 3/22 ~ 4/9 | 인사팀 {done:100, after:현행 업무 조사}
  요구사항 승인 | 4/12 {milestone, after:요구사항 확정}
설계
  화면 설계 | 4/13 ~ 5/7 | 디자인팀 {done:100, after:요구사항 승인}
  데이터 설계 | 4/13 ~ 5/4 | 개발1팀 {done:80, after:요구사항 승인}
  급여 규칙 정의 | 4/19 ~ 5/21 | 급여파트 {done:55}
개발
  인사·조직 모듈 | 5/10 ~ 6/18 | 개발1팀 {done:10, after:데이터 설계+화면 설계}
  급여 모듈 | 5/24 ~ 7/2 | 개발2팀 {after:급여 규칙 정의}
  근태 연동 | 6/7 ~ 6/30 | 개발2팀
  자료 이관 | 6/21 ~ 7/9 | 전산팀 {after:인사·조직 모듈}
시험과 전환
  통합 시험 | 7/5 ~ 7/21 | 품질팀 {after:급여 모듈}
  사용자 교육 | 7/12 ~ 7/28 | 인사팀
  전사 전환 | 8/2 {milestone, focus, after:통합 시험}`,
};
if (require.main === module) draw(process.argv[2] || 'gantt', module.exports);
