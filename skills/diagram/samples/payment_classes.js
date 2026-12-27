// 클래스. node payment_classes.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'classes',
  title: '결제 모듈 클래스',
  classes: `
결제수단 | «interface»
  +승인(금액: 원): 영수증
  +취소(번호: String)
카드결제
  -가맹점번호: String
  +승인(금액: 원): 영수증
간편결제
  -토큰: String
  +승인(금액: 원): 영수증
주문
  -번호: Long
  -상태: 주문상태
  +합계(): 원
주문항목
  -수량: int
  -단가: 원
영수증
  -승인번호: String
  -승인시각: LocalDateTime`,
  links: `
카드결제 implements 결제수단
간편결제 implements 결제수단
주문 owns 주문항목: 1..*
주문 uses 결제수단
주문 has 영수증: 0..1`,
};
if (require.main === module) draw(process.argv[2] || 'payment_classes', module.exports);
