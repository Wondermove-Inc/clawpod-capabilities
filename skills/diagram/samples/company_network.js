// 전사 네트워크: 회선, 방화벽, 백본, DMZ, 망분리. node company_network.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'topology',
  title: '전사 네트워크 구성도',
  subtitle: '업무망과 인터넷망을 물리적으로 나누고 망연계 서버로만 자료를 주고받는다',
  parts: `
지사 {icon:building}
  부산 = 부산 지사 | 10.20.0.0/16 {icon:router}
  대전 = 대전 공장 | 10.30.0.0/16 {icon:router}
회선 = 인터넷 회선 {icon:world}
  KT = KT 전용회선 | 1G, 주 {icon:world-www}
  LGU = LG U+ 회선 | 500M, 예비 {icon:world-www}
회선2 = 인터넷망 회선 {icon:world}
  SKB = SK 회선 | 1G {icon:world-www}
본사 {icon:building-skyscraper}
  DMZ | 172.16.0.0/24 {icon:shield-half}
    웹 = 웹 서버 | 2대 {icon:server-2}
    메일 = 메일 게이트웨이 | 스팸 차단 {icon:mail}
  경계 = 경계 구간 {icon:wall}
    FW1 = 방화벽 1 | Active {icon:wall}
    FW2 = 방화벽 2 | Standby {icon:wall}
  업무 = 업무망 | 10.10.0.0/16 {icon:briefcase}
    L3A = 백본 1 | L3, Active {icon:switch-3}
    L3B = 백본 2 | L3, Standby {icon:switch-3}
    서버팜 | VLAN 100 {icon:server}
      SSW = 서버 스위치 | 10G {bar, icon:switch-3}
      ERP | 서버 2대 {icon:server}
      그룹웨어 | 서버 2대 {icon:mail-opened}
      DB | 이중화, 백업 {icon:database}
    사무실 | VLAN 10–14 {icon:users}
      L2 = 층 스위치 | L2, 1–5층 {bar, icon:switch-3}
      AP = 무선 AP | 24대 {icon:wifi}
      PC = 업무 PC | 320대 {icon:device-desktop}
  망연계 = *망연계 서버 | 자료 전송, 승인 {icon:arrows-exchange}
  인터넷 = 인터넷망 | 192.168.0.0/16 {color:2, icon:world-www}
    FW3 = 인터넷망 방화벽 | 이중화 {icon:wall}
    L3C = 인터넷망 스위치 | L3 {icon:switch-3}
    VDI = 인터넷 PC | VDI 350석 {icon:device-desktop}`,
  areas: `
  부산  대전      KT   LGU  .   .       SKB
  웹    메일      FW1  FW2  .   .       FW3
  .     .         L3A  L3B  .   망연계  L3C
  SSW   SSW       SSW  L2   L2  .       VDI
  ERP   그룹웨어  DB   AP   PC  .       VDI`,
  links: `
KT > FW1
LGU ..> FW2
SKB > FW3
FW1 -- FW2: HA
FW1 > DMZ
FW1 => L3A: 10G
FW2 => L3B: 10G
L3A => L3B: 40G
L3A => SSW: 10G
L3B => L2
SSW > ERP
SSW > 그룹웨어
SSW > DB
L2 > AP
L2 > PC
지사 ..> KT: IPsec VPN
FW3 > L3C > VDI
L3B > 망연계 > L3C`,
};
if (require.main === module) draw(process.argv[2] || 'company_network', module.exports);
