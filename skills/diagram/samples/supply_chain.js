// 공급망. node supply_chain.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'supply',
  title: '배터리 팩 공급망',
  subtitle: '2026년 3분기 기준. 굵은 선이 전체 물량의 70%',
  stages: `
원료
  리튬 | 칠레 {risk}
  니켈 | 인도네시아
  흑연 | 중국 {risk}
소재
  양극재 | 포항
  음극재 | 세종
  분리막 | 청주
셀
  셀 공장 | 오창 {focus}
  외주 셀 | 난징
팩
  팩 조립 | 충주
고객
  완성차 A
  완성차 B
  ESS 사업부`,
  links: `
리튬 => 양극재
니켈 => 양극재
흑연 > 음극재
양극재 => 셀 공장
음극재 => 셀 공장
분리막 > 셀 공장
음극재 > 외주 셀
셀 공장 => 팩 조립
외주 셀 > 팩 조립
팩 조립 => 완성차 A
팩 조립 > 완성차 B
팩 조립 > ESS 사업부`,
};
if (require.main === module) draw(process.argv[2] || 'supply_chain', module.exports);
