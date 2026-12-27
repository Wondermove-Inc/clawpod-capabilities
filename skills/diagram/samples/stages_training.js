// 순서대로 자라는 12개월 과정. node stages_training.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'stages',
  title: '신규 간호사 12개월 교육 로드맵',
  subtitle: '함께 배우고, 혼자 서고, 밤 근무까지',
  items: `
오리엔테이션 | 1개월 | 병원과 부서 익히기 {icon:school}
  - 전산과 기록
  - 감염 예방
  - 환자 확인 절차
프리셉터 1대1 | 2~3개월 | 선배와 짝을 이뤄 근무 {icon:users}
  - 투약 5원칙
  - 활력징후 판단
  - 인수인계 연습
독립 근무 | 4~6개월 | 혼자 맡고 선배가 확인 {icon:user-check, focus}
  - 담당 환자 늘리기
  - 돌발 상황 보고
전문 술기 | 7~9개월 | 실습실에서 먼저, 병동에서 {icon:heartbeat}
  - 정맥주사
  - 심폐소생술
  - 인공호흡기
야간 근무 적응 | 10~11개월 | 선배와 함께 시작 {icon:moon}
  - 밤 근무 6회
  - 수면 관리 상담
마무리 | 12개월 | 배운 것을 나누기 {icon:award}
  - 사례 발표
  - 다음 해 목표`,
  marks: `월 1회 면담 | 4개월, 5개월, 6개월
중간 평가 | 6개월
최종 평가 | 12개월 {focus}`,
};
if (require.main === module) draw(process.argv[2] || 'stages_training', module.exports);
