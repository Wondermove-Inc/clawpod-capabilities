// 가치사슬. node value_chain.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'valuechain',
  title: '커피 회사의 가치사슬',
  subtitle: '차별화는 산지 직거래와 로스팅에서 나옵니다',
  support: `
기업 인프라 | 재무 / 품질 인증 / 매장 개발
인적 자원 | 바리스타 교육 / 산지 구매 담당 육성
기술 개발 | 로스팅 프로필 데이터 / 주문 앱
조달 | 산지 직거래 / 포장재 공동 구매`,
  profit: '이윤 | 영업이익률 14%',
  main: `
입고 물류 | 생두 검사 / 온습도 창고
*운영 | 소량 로스팅 / 블렌딩 / 품질 시음
출고 물류 | 당일 배송 / 매장 보충
마케팅·판매 | 구독 / 산지 이야기 / 기업 납품
서비스 | 추출 상담 / 기기 수리`,
};
if (require.main === module) draw(process.argv[2] || 'value_chain', module.exports);
