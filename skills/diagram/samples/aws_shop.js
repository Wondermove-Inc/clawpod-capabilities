// 온라인몰 AWS 구성: 리전, 가용 영역, 서브넷, 요청 경로. node aws_shop.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '온라인몰 AWS 인프라 구성',
  subtitle: '서울 리전의 두 가용 영역에 나누어 한쪽이 멈춰도 주문을 받는다',
  icons: 'aws',
  parts: `
고객 {icon:users}
  웹 = 웹 브라우저 {icon:browser}
  앱 = 모바일 앱 {icon:device-mobile}
AWS 클라우드
  R53 = Route 53 | DNS
  CF = CloudFront | CDN, WAF
  서울 리전 | ap-northeast-2
    VPC | 10.0.0.0/16
      ALB = Application Load Balancer | 퍼블릭 서브넷 2개 {bar}
      가용 영역 A
        앱 A = 프라이빗 앱 | 10.0.11.0/24
          주문A = 주문 서비스 | EKS {icon:aws:EKS}
          상품A = 상품 서비스 | EKS {icon:aws:EKS}
        데이터 A = 프라이빗 데이터 | 10.0.21.0/24
          AuroraA = Aurora | 쓰기 노드
          캐시A = ElastiCache | 주 노드
      가용 영역 C
        앱 C = 프라이빗 앱 | 10.0.12.0/24
          주문C = 주문 서비스 | EKS {icon:aws:EKS}
          상품C = 상품 서비스 | EKS {icon:aws:EKS}
        데이터 C = 프라이빗 데이터 | 10.0.22.0/24
          AuroraC = Aurora | 읽기 노드
          캐시C = ElastiCache | 복제 노드
    리전 서비스 {icon:none}
      S3 | 상품 이미지
      SQS | 주문 이벤트
      Lambda | 알림 발송
      SNS | 앱 푸시, 문자
      CloudWatch | 로그, 지표`,
  areas: `
  웹  R53  ALB  주문A  상품A   AuroraA  캐시A
  앱  CF   ALB  주문C  상품C   AuroraC  캐시C
  .   .    S3   SQS    Lambda  SNS      CloudWatch`,
  links: `
고객 > R53
웹 => CF: 1 WAF 검사를 거쳐 들어온다
앱 => CF: 1
CF > S3: 이미지
CF => ALB: 2 동적 요청만 HTTPS로 넘긴다
ALB => 앱 A, 앱 C: 3 두 영역의 파드에 나눈다
앱 A => 데이터 A: 4 주문은 쓰기 노드에 저장한다
앱 C => AuroraA
AuroraA ..> AuroraC: 복제
VPC ..> SQS
SQS ..> Lambda ..> SNS
VPC ..> CloudWatch`,
};
if (require.main === module) draw(process.argv[2] || 'aws_shop', module.exports);
