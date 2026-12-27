// 줄기별 분기 로드맵. node roadmap.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'roadmap',
  theme: 'editorial',
  title: '2027 제품 로드맵',
  subtitle: '상반기는 결제 안정, 하반기는 해외 확장',
  today: '2027-05-10',
  items: `
결제 2.0 | 6월 {focus}
일본 출시 | 11월
고객 경험 | 모바일·웹 {icon:device-mobile}
  간편 가입 | 1분기 | 이탈률 32%에서 18%로 {done}
  맞춤 추천 | 2분기 ~ 3분기 | 구매 이력 기반 {now}
  음성 상담 | 4분기 | 콜센터 연동 {idea}
결제와 정산 | {icon:credit-card}
  결제 2.0 전환 | 1분기 ~ 2분기 | 승인 실패 0.3% 이하 {focus}
  정기 결제 | 3분기 | 구독 상품 지원
  해외 카드 | 3분기 ~ 4분기 | 엔화·달러 정산
운영 기반 | {icon:server}
  이중화 구축 | 1분기 | 두 센터 운영 {done}
  자동 확장 | 2분기 | 행사 때 서버 자동 증설 {now}
  데이터 통합 | 2분기 ~ 4분기 | 주문·회원·정산 한 곳으로
해외 진출 | {icon:world}
  현지화 | 3분기 | 일본어, 주소, 세금
  일본 시범 운영 | 4분기 | 제휴몰 5곳`,
};
if (require.main === module) draw(process.argv[2] || 'roadmap', module.exports);
