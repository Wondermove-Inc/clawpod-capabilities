// 네이버 클라우드 공공 서비스. node ncloud_public.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '공공 서비스 네이버 클라우드 구성',
  subtitle: '공공기관용 존에 두고 관리자 접속은 SSL VPN으로만 받는다',
  parts: `
국민 | 신청하고 조회한다 {icon:users}
관리자 = 담당 공무원 | 12명 {icon:user-shield}
네이버 클라우드 | 공공기관용 {type:cloud}
  VPC | 10.50.0.0/16
    LB = Application Load Balancer | HTTPS, 전용 서브넷 2개 {bar, icon:arrows-split-2}
    KR-1 | Private 10.50.11.0/24 {type:az}
      웹1 = 웹 서버 | Server 2대 {icon:server-2}
      앱1 = 업무 서버 | Server 2대 {icon:server}
      DB1 = Cloud DB for PostgreSQL | 주 {icon:database}
    KR-2 | Private 10.50.12.0/24 {type:az}
      웹2 = 웹 서버 | Server 2대 {icon:server-2}
      앱2 = 업무 서버 | Server 2대 {icon:server}
      DB2 = Cloud DB for PostgreSQL | 대기 {icon:database}
    VPN = SSL VPN | 인증 뒤 접속 {icon:lock}
    관리 = 관리 서버 | 작업 기록 {icon:terminal-2}
  공통 서비스
    저장 = Object Storage | 첨부 파일 {icon:folder}
    관제 = Security Monitoring | 관제, 백신 {icon:shield-check}
    기록 = Cloud Log Analytics | 접속 기록 {icon:report-analytics}`,
  areas: `
  국민    LB   웹1   앱1   DB1
  .       LB   웹2   앱2   DB2
  관리자  VPN  관리  .     .
  .       .    저장  관제  기록`,
  links: `
국민 => LB => 웹1, 웹2
웹1 => 앱1 => DB1
웹2 => 앱2 => DB1
DB1 ..> DB2: 복제
관리자 > VPN > 관리
관리 > KR-2: 점검
VPC > 저장: 첨부
VPC ..> 관제
VPC ..> 기록`,
};
if (require.main === module) draw(process.argv[2] || 'ncloud_public', module.exports);
