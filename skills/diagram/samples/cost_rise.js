// 비용이 늘어난 까닭, 할 일까지. node cost_rise.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'drivers',
  title: '공장 전기료가 왜 늘었나',
  subtitle: '2026년 3분기와 4분기',
  from: '3분기 | 8,200만 원',
  to: '4분기 | 9,650만 원',
  items: `요금 인상 | +610만 | 10월 단가 조정
생산량 | +420만 | 12% 늘어남
난방 | +680만 | 11월부터 {focus}
조명 교체 | -260만 | LED 전환`,
  why: '난방에 왜 많이 들었나 | 680만 원 가운데',
  causes: `문 열린 하역장 | 52% | 에어커튼 달기, 12월 안에 {icon:door}
낡은 히터 | 31% | 두 대 먼저 교체 {icon:flame}
밤 난방 | 17% | 22시에 자동으로 끄기 {icon:moon}`,
  split: true,
  ending: `먼저 할 일 | 하역장 에어커튼
비용 | 견적 두 곳 받기
확인 | 1월 전기료로 비교`,
};
if (require.main === module) draw(process.argv[2] || 'cost_rise', module.exports);
