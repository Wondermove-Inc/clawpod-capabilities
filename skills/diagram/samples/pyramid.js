// 층이 있는 피라미드. node pyramid.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'pyramid',
  theme: 'editorial',
  title: '재해 예방의 하인리히 피라미드',
  subtitle: '큰 사고를 막으려면 아래층부터 줄인다',
  note: '층의 넓이는 건수 비율이 아닙니다.',
  items: `
중대 재해 | 1건 | 사망·장기 요양 {focus}
경상 사고 | 29건 | 치료가 필요한 부상
아차 사고 | 300건 | 다칠 뻔한 일, 신고 대상
불안전한 행동과 상태 | 셀 수 없음 | 보호구 미착용, 정리 불량`,
};
if (require.main === module) draw(process.argv[2] || 'pyramid', module.exports);
