// 조직도: 본부 4개, 팀 17개, 직속 부서. node org_chart.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'org',
  title: '한빛산업 조직도',
  subtitle: '2027년 1월 1일 시행',
  people: `
대표이사 | 김도현
  감사실 | 실장 윤태호 | 2 {staff}
  전략기획실 | 실장 서지원 | 4 {staff}
  경영지원본부
    인사팀 | 김민정 | 6
    재무팀 | 이준호 | 5
    총무팀 | 박서연 | 4
  영업본부
    국내영업1팀 | 최동훈 | 8
    국내영업2팀 | 정수진 | 7
    해외영업팀 | 강현우 | 6
    영업지원팀 | 조은지 | 3
  연구개발본부
    플랫폼팀 | 임재혁 | 9
    앱개발팀 | 한지민 | 8
    데이터팀 | 오세훈 | 6
    QA팀 | 신유나 | 5
    디자인팀 | 권나연 | 4
  생산본부
    생산1팀 | 황병철 | 14
    생산2팀 | 안상민 | 12
    품질관리팀 | 송미경 | 6
    구매팀 | 류성진 | 4
    물류팀 | 홍기범 | 7`,
};
if (require.main === module) draw(process.argv[2] || 'org_chart', module.exports);
