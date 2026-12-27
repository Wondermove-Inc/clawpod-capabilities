// 읽으면 문장이 되는 개념도. node concept_map.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'concept',
  theme: 'warm',
  title: '광합성은 어떻게 이어지나',
  subtitle: '화살표를 따라 읽으면 문장이 됩니다',
  ideas: `
광합성 {focus}
빛에너지 {color:orange}
물 {color:sky}
이산화탄소 {color:gray}
포도당 {color:green}
산소 {color:sky}`,
  links: `
빛에너지 > 광합성: 를 받아 일어나는
물 > 광합성: 을 재료로 쓰는
이산화탄소 > 광합성: 를 재료로 쓰는
엽록체 > 광합성: 에서 일어나는
광합성 => 포도당: 이 만드는
광합성 => 산소: 이 내보내는
포도당 > 녹말: 이 모여서 된
뿌리 > 물: 가 빨아들인
기공 > 이산화탄소: 으로 들어온`,
};
if (require.main === module) draw(process.argv[2] || 'concept_map', module.exports);
