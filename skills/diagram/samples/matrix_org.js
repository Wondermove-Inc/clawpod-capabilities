// 매트릭스 조직. node matrix_org.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'matrixorg',
  title: '프로젝트 매트릭스 조직',
  subtitle: '부서에 속한 채 프로젝트를 맡는 12명',
  across: `
기획 | 정하늘 팀장
개발 | 문태호 팀장
디자인 | 서가은 팀장
품질 | 노지훈 팀장`,
  down: `
모바일 개편 | 책임 정하늘
데이터 플랫폼 | 책임 문태호
고객 포털 | 책임 서가은`,
  people: `
이수빈 | 기획 | 모바일 개편 | 요구사항 {lead}
강민재 | 개발 | 모바일 개편 | iOS
오유진 | 개발 | 모바일 개편 | Android
한소라 | 디자인 | 모바일 개편 | UX
임도현 | 품질 | 모바일 개편 | 테스트
조아라 | 기획 | 데이터 플랫폼 | 정책
백승우 | 개발 | 데이터 플랫폼 | 파이프라인 {lead}
신예은 | 품질 | 데이터 플랫폼 | 검증
권태윤 | 기획 | 고객 포털 | 운영
남지수 | 개발 | 고객 포털 | 백엔드
유채원 | 디자인 | 고객 포털 | UI {lead}
허준서 | 품질 | 고객 포털 | 접근성`,
};
if (require.main === module) draw(process.argv[2] || 'matrix_org', module.exports);
