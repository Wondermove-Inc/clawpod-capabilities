// 풍경 속 물의 순환. node water_cycle.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'scenery',
  title: '물은 돌고 돌아요',
  subtitle: '바다에서 올라간 물이 비와 눈이 되어 다시 바다로 돌아옵니다',
  view: '해, 구름, 비구름, 산, 강, 나무, 지하수, 바다',
  steps: `
바다 > 구름: 증발 | 햇볕에 데워진 물이 수증기가 돼요
나무 > 구름: 증산 | 잎에서도 수증기가 나와요
구름: 구름 | 식은 수증기가 작은 물방울로 모여요
비구름 > 산: 비와 눈 | 무거워진 물방울이 떨어져요
강 > 바다: 강 | 빗물과 녹은 눈이 모여 흘러요
땅 > 지하수: 스며들기 | 일부는 흙 사이로 내려가요
지하수 > 바다: 지하수 | 땅속에서 천천히 바다로 가요`,
};
if (require.main === module) draw(process.argv[2] || 'water_cycle', module.exports);
