// 플랫폼 생태계. node ecosystem.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'ecosystem',
  title: '전기차 충전 플랫폼 생태계',
  center: '충전ON | 회원 42만 명',
  groups: `
충전 사업자 {icon:plug}
  이브이링크 | 1,200기
  한빛차지
  도심충전
  휴게소충전
자동차 회사 {icon:car}
  A모빌리티
  B자동차
  C오토
결제 {icon:credit-card}
  카드사 8곳
  간편결제 3곳
  포인트
공간 {icon:building}
  아파트 | 2,300단지
  대형마트
  공영주차장
전력 {icon:bolt}
  전력공급사
  태양광 발전소
  ESS 운영사
공공 {icon:building-bank}
  환경부 보조금
  지자체 조례`,
};
if (require.main === module) draw(process.argv[2] || 'ecosystem', module.exports);
