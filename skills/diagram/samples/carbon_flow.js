// 풍경 속 탄소의 흐름. node carbon_flow.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'scenery',
  title: '탄소는 어디로 오가나',
  subtitle: '내보내는 곳과 거두어들이는 곳',
  view: '해, 구름, 산, 나무, 바다, 공장, 도시, 논밭',
  steps: `
공장 > 하늘: 공장 배출 | 석탄과 기름을 태울 때 나와요
도시 > 하늘: 도시 배출 | 차와 난방에서 나와요
하늘 > 나무: 광합성 | 나무가 이산화탄소를 거두어요 {color:green}
하늘 > 바다: 바다에 녹기 | 바닷물도 이산화탄소를 녹여요 {color:blue}`,
};
if (require.main === module) draw(process.argv[2] || 'carbon_flow', module.exports);
