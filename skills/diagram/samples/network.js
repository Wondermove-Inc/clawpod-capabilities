// 협업 관계망. node network.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'network',
  title: '신사업 TF의 협업 관계',
  subtitle: '최근 석 달 동안 함께한 회의와 문서',
  nodes: `
기획
  정하늘 | 총괄 {focus}
  이수빈 | 시장 조사
  조아라 | 정책
개발
  문태호 | 리드
  강민재 | iOS
  오유진 | Android
  백승우 | 데이터
디자인
  서가은 | 리드
  한소라 | UX
사업
  노지훈 | 제휴
  신예은 | 영업
  권태윤 | 마케팅`,
  links: `
정하늘 => 문태호
정하늘 => 서가은
정하늘 => 노지훈
정하늘 -- 이수빈
정하늘 -- 조아라
문태호 -- 강민재
문태호 -- 오유진
문태호 -- 백승우
강민재 -- 오유진
서가은 -- 한소라
한소라 -- 강민재
한소라 -- 이수빈
노지훈 -- 신예은
노지훈 -- 권태윤
권태윤 -- 서가은
백승우 -- 이수빈`,
};
if (require.main === module) draw(process.argv[2] || 'network', module.exports);
