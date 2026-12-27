// 사내 시스템 AWS 구성: 3계층, 사내 VPN, 파일, 로그, 백업까지 모두 이은 그림. node aws_groupware.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '사내 그룹웨어 AWS 인프라 구성도',
  subtitle: '한 영역이 멈춰도 업무를 잇고, 백업은 도쿄 리전에 하나 더 둔다',
  icons: 'aws',
  mainLabel: '사용자 요청',
  sideLabel: '내부 연결',
  dashLabel: '로그, 백업, 복제',
  parts: `
외부 = 외부 사용자 | 인터넷 {icon:users}
본사 | 온프레미스
  임직원 | 사내망 {icon:users}
  AD = 사내 AD | 계정, 인증 {icon:key}
  CGW = 고객 게이트웨이 | VPN 장비
AWS 클라우드
  CF = CloudFront | 외부 접속, WAF
  서울 리전 | ap-northeast-2
    VPC
      ALB = Application Load Balancer | 퍼블릭 서브넷 2개 {bar}
      VGW = VPN 게이트웨이 | 터널 2개
      가용 영역 A
        웹 A = 프라이빗 | 웹
          웹A = 웹 서버 | EC2 {icon:aws:EC2, frame:Auto Scaling 그룹}
        앱 A = 프라이빗 | WAS
          WAS1 = WAS 1 | EC2 {icon:aws:EC2}
          WAS2 = WAS 2 | EC2 {icon:aws:EC2}
        데이터 A = 프라이빗 | 데이터
          DBA = RDS MySQL | 주
          배치 = 배치 서버 | EC2 1대 {icon:aws:EC2}
      가용 영역 C
        웹 C = 프라이빗 | 웹
          웹C = 웹 서버 | EC2 {icon:aws:EC2, frame:Auto Scaling 그룹}
        앱 C = 프라이빗 | WAS
          WAS3 = WAS 3 | EC2 {icon:aws:EC2}
          WAS4 = WAS 4 | EC2 {icon:aws:EC2}
        데이터 C = 프라이빗 | 데이터
          DBC = RDS MySQL | 대기, 자동 전환
      EFS | 공유 파일, 두 영역에 마운트
    리전 서비스 {icon:none}
      CloudWatch | 로그, 지표
      S3 | 첨부 파일
      Backup = AWS Backup | RDS, EFS, S3
  도쿄 리전 | ap-northeast-1
    볼트 = 백업 볼트 | 복사본 {icon:aws:AWS Backup}`,
  areas: `
  외부    .    CF  ALB  웹A         WAS1  배치    .
  외부    .    CF  ALB  웹A         WAS2  DBA     .
  .       .    CF  ALB  웹C         WAS3  DBC     .
  .       .    .   ALB  웹C         WAS4  .       .
  임직원  CGW  .   VGW  .           EFS   EFS     .
  AD      CGW  .   .    CloudWatch  S3    Backup  볼트`,
  links: `
외부 => CF => ALB => 웹A, 웹C
웹A => 앱 A
웹C => 앱 C
앱 A => DBA
앱 C => DBA
DBA ..> DBC: 동기 복제
배치 > DBA
배치 > EFS
앱 C > EFS: 공유 파일
VPC > S3: 첨부
VPC ..> CloudWatch
VPC ..> Backup
Backup ..> 볼트: 리전 간 복제
CGW <> VGW: Site-to-Site VPN
임직원 > CGW
AD <> CGW
VGW <> 앱 C: 사내 접속, AD 인증`,
  page: 'a3-wide',
};
if (require.main === module) draw(process.argv[2] || 'aws_groupware', module.exports);
