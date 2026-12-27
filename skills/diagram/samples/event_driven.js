// 이벤트로 잇는 마이크로서비스. node event_driven.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: '이벤트로 이어지는 주문 플랫폼',
  subtitle: '주문이 들어오면 각 서비스가 제 몫만 처리하고 서로 기다리지 않는다',
  parts: `
채널
  앱 = 고객 앱 {icon:device-mobile}
  판매자 = 판매자 센터 {icon:building-store}
GW = API 게이트웨이 | 인증, 속도 제한 {bar, icon:router}
핵심 서비스
  주문 = 주문 서비스 | Java {icon:shopping-cart}
  상품 = 상품 서비스 | Go {icon:package}
  회원 = 회원 서비스 | Java {icon:user-circle}
  주문DB = 주문 DB {icon:database}
  상품DB = 상품 DB {icon:database}
  회원DB = 회원 DB {icon:database}
Kafka = *Kafka | 주문 이벤트 {bar, icon:stack-3}
이벤트를 받는 서비스
  결제 = 결제 서비스 | Java {icon:credit-card}
  배송 = 배송 서비스 | Node.js {icon:truck}
  정산 = 정산 서비스 | Python {icon:report-money}
  알림 = 알림 서비스 | Node.js {icon:bell}
  결제DB = 결제 DB {icon:database}
  배송DB = 배송 DB {icon:database}
  정산DB = 정산 DB {icon:database}`,
  areas: `
  앱      GW  주문  .       Kafka  결제  결제DB
  앱      GW  주문  주문DB  Kafka  배송  배송DB
  판매자  GW  상품  상품DB  Kafka  정산  정산DB
  판매자  GW  회원  회원DB  Kafka  알림  .`,
  links: `
앱 => GW
판매자 => GW
GW => 주문, 상품, 회원
주문 > 주문DB
상품 > 상품DB
회원 > 회원DB
주문 ..> Kafka: 주문 접수됨
Kafka ..> 결제, 배송, 정산, 알림
결제 > 결제DB
배송 > 배송DB
정산 > 정산DB`,
  dashLabel: '이벤트',
};
if (require.main === module) draw(process.argv[2] || 'event_driven', module.exports);
