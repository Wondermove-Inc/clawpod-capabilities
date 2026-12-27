// 두께대로 그린 흙의 단면. node soil_layers.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'strata',
  theme: 'warm',
  title: '숲 흙을 1m 파 보면',
  unit: 'cm',
  items: `
낙엽층 | 6 | 떨어진 잎과 가지, 벌레의 집 {color:orange}
겉흙 | 24 | 뿌리와 양분이 가장 많은 검은 흙 {color:#2E211A}
속흙 | 40 | 위에서 씻겨 온 점토가 쌓인 층 {color:brown}
모질물 | 30 | 부서지고 있는 바위 조각 {color:gray}`,
};
if (require.main === module) draw(process.argv[2] || 'soil_layers', module.exports);
