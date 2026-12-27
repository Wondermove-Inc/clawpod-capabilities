// SIPOC. node sipoc.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sipoc',
  title: '급여 지급 프로세스 SIPOC',
  suppliers: '각 부서, 인사팀, 국세청, 4대보험 공단',
  inputs: '근태 기록, 인사 발령, 세율표, 보험 요율',
  process: '근태 마감, 급여 계산, 검증, 승인, 이체',
  outputs: '급여 이체, 급여 명세서, 원천세 신고서, 회계 전표',
  customers: '임직원, 국세청, 재무팀',
};
if (require.main === module) draw(process.argv[2] || 'sipoc', module.exports);
