// 산에서 집과 논밭까지 물이 오는 길. node water_supply.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'scenery',
  title: '우리 집 물이 오는 길',
  view: '해, 구름, 비구름, 산, 강, 댐, 나무, 도시, 논밭, 바다, 배',
  steps: `
비구름 > 산: 비 | 산에 내린 비가 골짜기로 모여요
댐: 댐 | 물을 모아 두었다가 나누어 보내요
댐 > 도시: 수돗물 | 깨끗이 거른 물이 집으로 가요
강 > 논밭: 농업용수 | 벼와 채소를 키워요 {color:green}
강 > 바다: 남은 물 | 쓰고 거른 물이 바다로 가요`,
};
if (require.main === module) draw(process.argv[2] || 'water_supply', module.exports);
