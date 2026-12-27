// 업무 분장 RACI. node raci.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'raci',
  title: '신규 시스템 도입 업무 분장',
  subtitle: '도입위원회 12월 회의에서 확정',
  roles: '사업 책임자, 프로젝트 관리자, IT팀, 현업 부서, 구매팀, 정보보안팀',
  tasks: `
준비
  요구사항 정리 | A | R | C | R | I | C
  예산 확보 | A/R | C | I | I | C | I
  제안 요청서 작성 | I | A | R | C | C | C
선정
  공급사 평가 | A | R | C | C | R | C
  계약 체결 | A | C | I | I | R | C
구축
  설치와 연동 | I | A | R | C | I | C
  보안 점검 | I | C | C | I | I | A/R
  사용자 시험 | I | A | C | R | I | I
  전사 전환 | A | R | R | C | I | I`,
};
if (require.main === module) draw(process.argv[2] || 'raci', module.exports);
