// 기체 모으기. node gas_collection.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'setup',
  theme: 'blueprint',
  title: '산소를 만들어 모으고 확인하기',
  subtitle: '번호 순서대로 한다',
  items: `
가루 달기 | 이산화망가니즈 {is:저울, heap, show:1.0 g, no:1}
기체 만들기 | 과산화수소수와 만나 거품이 인다 {is:삼각 플라스크, level:0.35, boil, stopper, no:2}
물속에서 모으기 | 물이 밀려 내려간다 {is:집기병, level:0.4, no:3}
향불로 확인 | 불꽃이 다시 살아난다 {is:시험관, level:0, stick, no:4}`,
  tubes: '기체 만들기 > 물속에서 모으기: 산소',
};
if (require.main === module) draw(process.argv[2] || 'gas_collection', module.exports);
