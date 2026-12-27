// 실제 비율의 깔때기. node funnel.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'funnel',
  title: '무료 체험에서 유료 고객까지',
  subtitle: '첫 문서를 만든 사람은 셋 중 하나가 결제한다',
  note: '떠난 까닭: 떠난 고객 설문에서 가장 많이 나온 답',
  items: `
홈페이지 방문 | 48,200명 | 무엇을 하는 곳인지 한눈에 안 보였다
가입 | 6,270명 | 빈 화면에서 시작하기 막막했다
첫 문서 작성 | 2,130명 | 혼자 써도 충분했다 {focus}
팀원 초대 | 1,080명 | 결재를 받을 자료가 없었다
유료 전환 | 702명`,
};
if (require.main === module) draw(process.argv[2] || 'funnel', module.exports);
