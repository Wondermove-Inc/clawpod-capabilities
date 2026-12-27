// 주 경로와 여유를 계산하는 공정표. node pert.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'pert',
  theme: 'night',
  title: '매장 개점 네트워크 공정표',
  subtitle: '내부 공사가 하루 늦으면 개점도 하루 늦는다',
  tasks: `
A = 점포 계약 | 5 | 총무팀
B = 인허가 신청 | 12 | 법무팀 {after:A}
C = 설계 확정 | 8 | 디자인팀 {after:A}
D = 내부 공사 | 25 | 시공사 {after:C}
E = 집기 발주 | 14 | 구매팀 {after:C}
F = 직원 채용 | 20 | 인사팀 {after:A}
G = 직원 교육 | 7 | 운영팀 {after:F}
H = 집기 설치 | 4 | 시공사 {after:D+E}
I = 상품 입고 | 3 | 물류팀 {after:H}
J = 개점 점검 | 2 | 운영팀 {after:I+G+B}`,
};
if (require.main === module) draw(process.argv[2] || 'pert', module.exports);
