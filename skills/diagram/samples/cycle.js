// 돌고 도는 네 단계. node cycle.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'cycle',
  title: '개선 활동 한 바퀴',
  subtitle: '3주마다 한 번 돈다',
  center: `3주
한 바퀴`,
  items: `
계획 | 문제 하나, 목표 하나 {icon:target}
실행 | 한 라인에서 먼저 {icon:tools}
확인 | 수치로 비교 {icon:chart-bar}
개선 | 표준으로 바꾸기 {icon:refresh, focus}`,
};
if (require.main === module) draw(process.argv[2] || 'cycle', module.exports);
