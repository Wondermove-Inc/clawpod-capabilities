// 목표와 핵심 결과, 기간보다 늦은 것. node goals.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'goals',
  title: '2027년 회사 목표와 핵심 결과',
  subtitle: '6월 말 기준, 영업이익률만 뒤처졌다',
  passed: '50%',
  items: `
재구매로 크는 회사 | {focus}
  고객이 다시 찾게 한다 | 상품본부
    재구매율 | 28% → 40% | 34%
    첫 배송 만족도 | 4.1 → 4.6 | 4.5
    고객 문의 응답 | 9시간 → 2시간 | 5시간
  수익이 남게 판다 | 영업본부
    영업이익률 | 3.2% → 6% | 4.1%
    반품률 | 11% → 7% | 7.4%
  일하기 좋은 팀 | 인사팀
    자발적 퇴사 | 18% → 10% | 12%
    1대1 면담 | 40% → 95% | 88%`,
};
if (require.main === module) draw(process.argv[2] || 'goals', module.exports);
