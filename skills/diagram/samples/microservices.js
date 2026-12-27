// 마이크로서비스: 게이트웨이와 Kafka는 막대, 상대가 둘인 서비스는 두 줄. node microservices.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: '쇼핑몰 마이크로서비스 구성도',
  icons: 'brand',
  subtitle: '서비스마다 자기 DB를 두고, 주문이 끝나면 Kafka가 결제, 배송, 알림에 알린다',
  mainLabel: '요청',
  sideLabel: '저장, 외부 호출',
  dashLabel: '주문 완료 이벤트',
  parts: `
채널
  웹 {icon:world}
  앱 = 모바일 앱 {icon:device-mobile}
쿠버네티스 클러스터
  GW = API 게이트웨이 | 인증, 경로, 요청 제한 {bar, icon:router}
  회원 = 회원 서비스 {icon:user}
  상품 = 상품 서비스 {icon:package}
  검색 = 검색 서비스 {icon:search}
  주문 = *주문 서비스 | 접수, 취소 {icon:shopping-cart}
  회원DB = 회원 DB | MySQL {icon:brand:mysql}
  상품DB = 상품 DB | MongoDB {icon:brand:mongodb}
  색인 = 검색 색인 | Elasticsearch {icon:brand:elasticsearch}
  주문DB = 주문 DB | PostgreSQL {icon:brand:postgresql}
  Kafka | 주문 완료 이벤트 {bar, icon:brand:apachekafka}
  결제 = 결제 서비스 {icon:credit-card}
  배송 = 배송 서비스 {icon:truck}
  알림 = 알림 서비스 {icon:bell}
  결제DB = 결제 DB | PostgreSQL {icon:brand:postgresql}
  배송DB = 배송 DB | MySQL {icon:brand:mysql}
  운영 {strip}
    Prometheus | 모든 서비스의 지표
    Grafana | 대시보드
    Argo CD | 모든 서비스의 배포 {icon:brand:argo}
외부 시스템
  결제대행사 {icon:building-bank}
  택배사 {icon:truck-delivery}
  알림톡 = 카카오 알림톡 {icon:message}`,
  areas: `
  웹  GW    회원  회원DB  Kafka  결제  결제DB  .
  웹  GW    상품  상품DB  Kafka  결제  .       결제대행사
  .   GW    검색  색인    Kafka  배송  배송DB  .
  앱  GW    주문  주문DB  Kafka  배송  .       택배사
  앱  GW    주문  .       Kafka  알림  .       알림톡
  .   운영  운영  운영    운영   운영  운영    .`,
  links: `
웹 => GW
앱 => GW
GW => 회원, 상품, 검색, 주문
회원 > 회원DB
상품 > 상품DB
검색 > 색인
주문 > 주문DB
주문 ..> Kafka: 발행
Kafka ..> 결제, 배송, 알림
결제 > 결제DB
결제 > 결제대행사
배송 > 배송DB
배송 > 택배사
알림 > 알림톡`,
};
if (require.main === module) draw(process.argv[2] || 'microservices', module.exports);
