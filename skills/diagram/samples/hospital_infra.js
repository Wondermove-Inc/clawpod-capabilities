// 병원 전산 인프라: 방화벽 이중화, 백본 막대, 분리된 망. node hospital_infra.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '병원 전산 인프라 구성도',
  subtitle: '병동과 의료장비를 따로 나누고, 모든 망은 방화벽 뒤 백본에서 만난다',
  mainLabel: '진료 업무',
  dashLabel: '원격 접속, 백업',
  sideLabel: '내부 연결',
  parts: `
원격 = 원격 유지보수 | 업체 접속 {icon:user}
외부 연계 | 전용선 {icon:building-bank}
  심평원 {icon:building-hospital}
  보험사 {icon:building}
인터넷 회선 {icon:world}
  회선1 = 회선 1 | 통신사 A {icon:world-www}
  회선2 = 회선 2 | 통신사 B {icon:world-www}
본원 = 본원 전산실 {icon:building-hospital}
  원격 통제 {icon:shield-lock}
    VPN = VPN 장비 {icon:lock}
    접근통제 | 작업 기록 {icon:user-shield}
  경계 {icon:none}
    FW1 = 방화벽 1 | Active {icon:wall}
    FW2 = 방화벽 2 | Standby {icon:wall}
  DMZ {icon:shield-half}
    홈페이지 {icon:world}
    앱서버 = 모바일 앱 서버 {icon:device-mobile}
  백본 = 내부 백본 스위치 | 망마다 VLAN 분리 {bar, icon:switch-3}
  병동망 {icon:bed}
    병동PC = 병동 PC {icon:device-desktop}
  의료장비망 {icon:heartbeat}
    의료장비 | 영상, 검사 {icon:heartbeat}
  EMR
    L4 = L4 스위치 | 부하 분산, 이중화 {bar, icon:arrows-split-2}
    웹1 = EMR 웹 1 {icon:server-2}
    웹2 = EMR 웹 2 {icon:server-2}
    WAS1 = EMR WAS 1 {icon:server}
    WAS2 = EMR WAS 2 {icon:server}
    DB1 = Oracle RAC 1 {icon:database}
    DB2 = Oracle RAC 2 {icon:database}
  OCS = OCS 서버 | 처방 전달 {icon:clipboard-text}
  PACS {icon:photo}
    PACS서버 = PACS 서버 {icon:server}
    PACS저장 = PACS 스토리지 | 200TB {icon:database}
  백업 = 백업 서버 | 제2센터로 소산 {icon:database-export}`,
  areas: `
  원격    .         심평원    보험사  회선1  회선2  .
  VPN     접근통제  홈페이지  앱서버  FW1    FW2    OCS
  백본    백본      백본      백본    백본   백본   백본
  병동PC  의료장비  PACS서버  L4      웹1    WAS1   DB1
  .       백업      PACS저장  L4      웹2    WAS2   DB2`,
  links: `
회선1 > FW1
회선1 > FW2
회선2 > FW1
회선2 > FW2
FW1 <> FW2: HA
FW1 > DMZ
원격 ..> VPN: VPN
VPN > 접근통제
접근통제 ..> 백본
외부 연계 <> FW1
경계 => 백본
병동PC => 백본
의료장비 > 백본
백본 => L4 => 웹1, 웹2
웹1 => WAS1 => DB1
웹2 => WAS2 => DB2
DB1 <> DB2
백본 > OCS
백본 > PACS서버
PACS서버 > PACS저장
PACS저장 ..> 백업
DB2 ..> 백업`,
};
if (require.main === module) draw(process.argv[2] || 'hospital_infra', module.exports);
