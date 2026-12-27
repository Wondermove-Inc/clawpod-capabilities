// 테이블 정의서. node table_definition.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'tabledef',
  page: 'a4-wide',
  title: '테이블 정의서',
  subtitle: '주문 영역 두 개 표',
  tables: `
주문 | orders
  order_id | bigint | PK | N | 주문 번호, 자동 증가
  member_id | bigint | FK | N | 주문한 회원 (member)
  address_id | bigint | FK | N | 배송지 (address)
  status | varchar(10) | | N | 대기, 준비, 배송, 완료, 취소
  total_amount | int | | N | 할인 뒤 결제 금액 (원)
  ordered_at | datetime | | N | 주문한 시각
주문항목 | order_item
  order_item_id | bigint | PK | N | 항목 번호
  order_id | bigint | FK | N | 주문 (orders)
  option_id | bigint | FK | N | 상품 옵션 (product_option)
  quantity | int | | N | 수량, 1 이상
  unit_price | int | | N | 주문 시점의 단가 (원)`,
};
if (require.main === module) draw(process.argv[2] || 'table_definition', module.exports);
