// 가능성과 영향, 대응까지. node risk_map.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'risk',
  title: '신공장 프로젝트 위험 지도',
  subtitle: '설비 반입 지연과 환율이 가장 급하다',
  items: `
설비 반입 지연 | 4 | 5 | 예비 공급사 2곳 확보
환율 급등 | 4 | 4 | 분할 환전
인허가 보완 요구 | 3 | 4 | 사전 협의 월 1회
숙련공 부족 | 3 | 3 | 협력사 인력 풀
전력 인입 지연 | 2 | 4 | 한전 주간 점검
우천으로 공사 중단 | 4 | 2 | 공정 여유 7일
도난 | 1 | 2 | 출입 통제`,
};
if (require.main === module) draw(process.argv[2] || 'risk_map', module.exports);
