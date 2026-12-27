// 24개 표 ERD. node erd_shop.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'erd',
  title: '온라인몰 데이터베이스 ERD',
  subtitle: '회원, 상품, 주문, 배송, 마케팅 다섯 영역의 24개 표',
  tables: `
회원
  회원등급 | grade
    *grade_id bigint
    grade_name varchar(20)
    point_rate decimal(4,2)
    min_amount int
  회원 | member
    *member_id bigint
    grade_id bigint > 회원등급
    email varchar(120)
    name varchar(40)
    phone varchar(20)
    joined_at datetime
  배송지 | address
    *address_id bigint
    member_id bigint > 회원
    receiver varchar(40)
    zipcode char(5)
    address varchar(200)
  적립금 | point_ledger
    *point_id bigint
    member_id bigint > 회원
    order_id bigint > 주문
    amount int
    created_at datetime
상품
  카테고리 | category
    *category_id bigint
    parent_id bigint > 카테고리
    name varchar(40)
    sort_no int
  브랜드 | brand
    *brand_id bigint
    name varchar(60)
    country char(2)
  상품 | product
    *product_id bigint
    category_id bigint > 카테고리
    brand_id bigint > 브랜드
    name varchar(100)
    price int
    status varchar(10)
  상품이미지 | product_image
    *image_id bigint
    product_id bigint > 상품
    url varchar(300)
    sort_no int
  상품옵션 | product_option
    *option_id bigint
    product_id bigint > 상품
    option_name varchar(60)
    extra_price int
  창고 | warehouse
    *warehouse_id bigint
    name varchar(40)
    address varchar(200)
  재고 | stock
    *stock_id bigint
    option_id bigint > 상품옵션
    warehouse_id bigint > 창고
    quantity int
주문
  장바구니 | cart
    *cart_id bigint
    member_id bigint > 회원 {1:1}
    updated_at datetime
  장바구니항목 | cart_item
    *cart_item_id bigint
    cart_id bigint > 장바구니
    option_id bigint > 상품옵션
    quantity int
  주문 | orders
    *order_id bigint
    member_id bigint > 회원
    address_id bigint > 배송지
    coupon_issue_id bigint > 쿠폰발급
    total_amount int
    status varchar(10)
    ordered_at datetime
  주문항목 | order_item
    *order_item_id bigint
    order_id bigint > 주문
    option_id bigint > 상품옵션
    quantity int
    unit_price int
  결제 | payment
    *payment_id bigint
    order_id bigint > 주문 {1:1}
    method varchar(10)
    amount int
    paid_at datetime
  환불 | refund
    *refund_id bigint
    payment_id bigint > 결제
    amount int
    refunded_at datetime
배송
  택배사 | carrier
    *carrier_id bigint
    name varchar(40)
    tracking_url varchar(200)
  배송 | shipment
    *shipment_id bigint
    order_id bigint > 주문
    carrier_id bigint > 택배사
    invoice_no varchar(30)
    status varchar(10)
  반품 | return_request
    *return_id bigint
    order_item_id bigint > 주문항목
    reason varchar(200)
    status varchar(10)
마케팅
  쿠폰 | coupon
    *coupon_id bigint
    name varchar(60)
    discount int
    expires_on date
  쿠폰발급 | coupon_issue
    *issue_id bigint
    coupon_id bigint > 쿠폰
    member_id bigint > 회원
    used_at datetime
  리뷰 | review
    *review_id bigint
    order_item_id bigint > 주문항목 {1:1}
    rating tinyint
    content text
  상품문의 | product_qna
    *qna_id bigint
    product_id bigint > 상품
    member_id bigint > 회원
    question text
    answer text`,
};
if (require.main === module) draw(process.argv[2] || 'erd_shop', module.exports);
