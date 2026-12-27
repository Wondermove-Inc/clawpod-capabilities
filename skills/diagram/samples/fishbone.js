// 원인 찾기. node fishbone.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'fishbone',
  title: '도장 불량이 늘어난 까닭',
  subtitle: '6월 불량 412건, 습도 관리가 가장 큰 원인',
  effect: '도장 불량률 1.2% → 3.8%',
  items: `
사람
  신규 작업자 6명
  교육 기록 없음
설비
  스프레이 노즐 마모
  건조로 온도 편차 | ±9℃
재료
  도료 배합 변경 | 5/28
  희석제 공급사 교체
방법
  세척 주기 2배 연장
  검사 기준 모호
환경
  습도 78%까지 상승 {focus}
  환기 필터 막힘
측정
  도막 두께계 보정 지남`,
};
if (require.main === module) draw(process.argv[2] || 'fishbone', module.exports);
