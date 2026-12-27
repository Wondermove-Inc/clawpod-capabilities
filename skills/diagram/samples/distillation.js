// 증류 장치. node distillation.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'setup',
  title: '소금물에서 물 얻기',
  subtitle: '끓은 물이 냉각기에서 다시 물이 된다',
  items: `
소금물 | 물 200mL, 소금 20g {is:둥근 플라스크, level:0.42, boil, on:버너, thermo:100}
버너 | 약한 불 {is:버너}
냉각기 | 찬물이 아래에서 위로 {is:냉각기}
받는 비커 | 모인 물 {is:비커, level:0.25}`,
  tubes: `소금물 > 냉각기: 수증기
냉각기 > 받는 비커`,
};
if (require.main === module) draw(process.argv[2] || 'distillation', module.exports);
