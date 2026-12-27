// 연계 허브. node integration_hub.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  mainLabel: '업무 연계',
  dashLabel: '적재, 알림',
  title: '기간계 연계 구성 (목표)',
  subtitle: '1대1로 얽힌 31개 연계를 허브 하나로 모은다',
  stats: [["31 → 8","연계 접점"],["하루 46만 건","처리량"],["3회","실패 때 자동 재전송"]],
  parts: `
사내 시스템
  ERP | SAP S/4HANA {icon:building-bank}
  그룹웨어 | 전자결재 {icon:mail-opened}
  인사 | 자체 개발 {icon:id-badge-2}
  생산 = 생산 관리 | MES {icon:building-factory}
가운데 {plain}
  허브 = *연계 허브 | 변환, 재전송, 기록 {bar, icon:arrows-exchange}
  분석과 관제
    DW = 데이터 웨어하우스 | 매시간 적재 {icon:database}
    관제 | 실패 알림 {icon:bell-ringing}
대외
  은행 | 펌뱅킹 {icon:building-bank}
  국세청 | 전자세금계산서 {icon:receipt-tax}
  협력사 | EDI 42곳 {icon:truck}
  관세청 | 수입 신고 {icon:ship}`,
  areas: `
  ERP       허브  허브  은행
  그룹웨어  허브  허브  국세청
  인사      허브  허브  협력사
  생산      허브  허브  관세청
  .         DW    관제  .`,
  links: `
ERP <> 허브
그룹웨어 <> 허브
인사 <> 허브
생산 <> 허브
허브 <> 은행
허브 <> 국세청
허브 <> 협력사
허브 <> 관세청
허브 ..> DW
허브 ..> 관제`,
};
if (require.main === module) draw(process.argv[2] || 'integration_hub', module.exports);
