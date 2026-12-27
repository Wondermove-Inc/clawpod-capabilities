// 총동문회: 위원회와 지역 지부, 지부는 아래에 넓게 막대로. node alumni_org.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'org', title: '총동문회 조직도', subtitle: '다섯 위원회와 여섯 지부', words: ['부회장', '위원회'],
  people: `
회장
  감사 | 2명 {staff}
  고문단 {staff}
  사무국장 | 사무국 3명 {staff}
  기획 부회장
    기획위원회 | 위원장 1, 위원 6
  재정 부회장
    재정위원회 | 위원장 1, 위원 4
  홍보 부회장
    홍보위원회 | 위원장 1, 위원 5
  행사 부회장
    행사위원회 | 위원장 1, 위원 8
  장학 부회장
    장학위원회 | 위원장 1, 위원 4
  지역 지부 | 6곳 {wide, bars}
    서울 | 1200
    부산 | 340
    대구 | 280
    광주 | 210
    대전 | 190
    해외 | 150`,
};
if (require.main === module) draw(process.argv[2] || 'alumni_org', module.exports);
