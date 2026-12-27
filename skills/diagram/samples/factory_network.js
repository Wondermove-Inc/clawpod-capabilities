// 스마트공장: 업무망과 제어망 분리, 산업용 DMZ. node factory_network.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '스마트공장 네트워크 구성도',
  subtitle: '업무망과 제어망 사이에 산업용 DMZ를 두어 설비로 바로 들어가는 길을 없앤다',
  mainLabel: '업무 통신',
  sideLabel: '설비 자료',
  dashLabel: '원격 정비',
  parts: `
본사 {icon:building}
  본사ERP = 본사 ERP | SAP {icon:building-bank}
클라우드 {icon:cloud}
  분석 = 설비 분석 서비스 | 진동, 전류 {icon:chart-line}
외부 {icon:tool}
  정비업체 = 정비 업체 | 설비 제조사 {icon:tool}
공장 = 천안 공장 {icon:building-factory}
  업무망 | IT
    사무PC = 사무 PC | 180대 {icon:device-desktop}
    MES = MES 서버 | 2대 {icon:server}
    품질 = 품질 서버 {icon:list-check}
    메일 = 그룹웨어 서버 {icon:mail}
  IT백본 = 업무망 백본 스위치 | 10G {bar, icon:switch-3}
  IT방화벽 = IT 방화벽 {icon:wall}
  DMZ = 산업용 DMZ {type:public}
    이력 = 이력 저장 서버 | 1년 {icon:database}
    중계 = 중계 서버 | OPC UA {icon:arrows-exchange}
    패치 = 패치 서버 {icon:refresh}
    원격 = 원격 접속 서버 | 작업 녹화 {icon:device-desktop}
  OT방화벽 = OT 방화벽 {icon:wall}
  OT백본 = 제어망 백본 스위치 | 링 이중화 {bar, icon:switch-3}
  제어망 | OT
    SCADA | 2대 {icon:layout-dashboard}
    PLC1 = 1라인 PLC {icon:cpu}
    센서1 = 1라인 센서 | 240점 {icon:antenna}
    PLC2 = 2라인 PLC {icon:cpu}
    로봇2 = 2라인 로봇 | 12대 {icon:robot}
    안전 = 안전 제어기 | 따로 배선 {icon:shield-check}`,
  areas: `
  .        사무PC  MES     품질    메일    .         .
  본사ERP  IT백본  IT백본  IT백본  IT백본  IT방화벽  .
  분석     이력    중계    패치    .       원격      정비업체
  .        OT백본  OT백본  OT백본  OT백본  OT방화벽  .
  .        SCADA   PLC1    PLC2    안전    .         .
  .        .       센서1   로봇2   .       .         .`,
  links: `
본사ERP <> IT백본
사무PC => IT백본
MES => IT백본
품질 => IT백본
메일 => IT백본
IT백본 => IT방화벽
IT방화벽 => DMZ
DMZ > OT방화벽
OT방화벽 > OT백본
OT백본 > SCADA
OT백본 > PLC1
OT백본 > PLC2
OT백본 > 안전
PLC1 > 센서1
PLC2 > 로봇2
이력 > 분석
정비업체 ..> 원격: VPN`,
};
if (require.main === module) draw(process.argv[2] || 'factory_network', module.exports);
