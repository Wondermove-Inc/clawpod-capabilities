// 풍경 속 전기 만들기. node power_sources.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'scenery',
  title: '마을로 오는 전기',
  subtitle: '바람, 햇빛, 물로 만드는 전기',
  view: '해, 구름, 산, 강, 풍력, 태양광, 댐, 마을',
  steps: `
풍력 > 마을: 풍력 | 바람이 날개를 돌려요
태양광 > 마을: 태양광 | 햇빛을 전기로 바꿔요
댐 > 마을: 수력 | 떨어지는 물이 터빈을 돌려요`,
};
if (require.main === module) draw(process.argv[2] || 'power_sources', module.exports);
