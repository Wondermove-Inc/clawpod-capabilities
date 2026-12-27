// Azure와 전산실을 잇는 하이브리드. node hybrid_azure.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '하이브리드 클라우드 목표 구성',
  subtitle: '기간계는 전산실에 두고 대외 서비스만 Azure로 옮긴다',
  icons: 'azure',
  parts: `
이용자 {icon:users}
  웹 = 웹 | 시민, 기업 {icon:world}
  앱 = 모바일 앱 | 시민 {icon:device-mobile}
Azure 구독 | Korea Central
  FD = Front Door | 전역 진입점
  허브 = 허브 VNet | 10.1.0.0/16 {type:vpc}
    AFW = Azure Firewall | 출입 통제
    ER = ExpressRoute | 전용선, VPN 예비
  서비스 = 서비스 VNet | 10.2.0.0/16 {type:vpc}
    AGW = Application Gateway | WAF 포함
    AKS = *AKS | 노드 6대
    연결점 = 프라이빗 엔드포인트 | 2개 {icon:azure:Private Link}
  관리형 = 관리형 서비스 {icon:none}
    SQL = Azure SQL | 회원, 신청
    Storage | 첨부 1.4TB {icon:azure:Storage}
    KV = Key Vault | 비밀값
전산실 = 본사 전산실 {type:site}
  L4 = L4 스위치 {icon:switch-3}
  기간계 = 기간계 서버 | ERP, 인사 {icon:server}
  Oracle = Oracle DB | 원장 {icon:database}
  백업 = 백업 스토리지 | 30일 보관 {icon:database-export}`,
  areas: `
  웹  FD  AFW  AGW     AKS     연결점  SQL
  앱  FD  .    .       AKS     연결점  Storage
  .   .   ER   .       .       연결점  KV
  .   .   L4   기간계  Oracle  백업    .`,
  links: `
웹, 앱 => FD
FD => AFW => AGW => AKS => 연결점 => SQL
연결점 > Storage
연결점 > KV
AKS > ER
ER > L4 > 기간계 > Oracle
Oracle ..> 백업: 매일 02시`,
};
if (require.main === module) draw(process.argv[2] || 'hybrid_azure', module.exports);
