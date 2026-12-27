// 무게를 단 SWOT과 방향. node swot.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'swot',
  title: '동네빵집 온라인 진출 SWOT',
  subtitle: '무게는 사장과 점장이 5점 만점으로 매겼다',
  items: `
강점
  당일 생산, 당일 판매 | 5
  천연 발효종 기술 | 4
  단골 1,200명 | 3
약점
  배송 경험 없음 | 4
  직원 4명, 여유 인력 부족 | 3
  온라인 주문 창구 없음 | 2
기회
  새벽 배송 이용 가구 증가 | 5
  지역 화폐 온라인 결제 시작 | 2
위협
  대형 플랫폼의 자체 빵 브랜드 | 4
  밀가루 값 상승 | 2`,
};
if (require.main === module) draw(process.argv[2] || 'swot', module.exports);
