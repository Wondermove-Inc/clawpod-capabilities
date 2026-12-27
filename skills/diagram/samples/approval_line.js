// 결재선과 전결 기준. node approval_line.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'approval',
  title: '구매 품의 결재선',
  subtitle: '사무용 노트북 40대, 5,200만 원',
  steps: `
기안 | 이서준 대리 | 품의서, 견적 3곳 {done}
검토 | 박지영 과장 | 예산 항목 확인 {done}
합의 | 최민호 팀장 | 재무팀, 자금 일정 {running}
검토 승인 | 한지훈 본부장 | 투자 우선순위 {planned}
최종 승인 | 김도현 대표 | 5천만 원 이상 전결 {planned}`,
  cc: '총무팀, IT지원팀, 정보보안팀',
  remark: '합의가 끝나면 두 영업일 안에 최종 승인까지 갑니다.',
  amounts: `
500만 원 미만 | 팀장
500만 원 ~ 5천만 원 | 본부장
*5천만 원 이상 | 대표이사`,
};
if (require.main === module) draw(process.argv[2] || 'approval_line', module.exports);
