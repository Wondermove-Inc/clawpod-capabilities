// 시대 구간과 실제 간격의 연표. node eras.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'timeline',
  theme: 'public',
  scale: true,
  title: '전기가 우리나라에 들어온 뒤',
  subtitle: '1887년 첫 전등에서 2020년 해상풍력까지',
  events: `
개항기 | 1876 ~ 1910 {color:brown}
  1887 | 경복궁에 첫 전등 | 건청궁 점등
  1898 | 한성전기회사 설립
  1899 | 서울 전차 개통 | 서대문~청량리
일제강점기 | 1910 ~ 1945 {color:gray}
  1929 | 부전강 수력발전 시작
  1941 | 수풍발전소 송전 시작
1948 | 5·14 단전 | 북쪽에서 오던 전기가 끊김
한국전력 한 회사 시기 | 1961 ~ 2001 {color:blue}
  1961 | 한국전력 발족 | 세 회사 통합 {focus}
  1964 | 제한 송전 해제
  1978 | 고리 1호기 상업 운전 | 첫 원자력 발전
발전 회사 분리 이후 {color:green}
  2001 | 발전 자회사로 분리
  2011 | 9·15 순환 정전
  2017 | 고리 1호기 영구 정지
  2020 | 서남해 해상풍력 60MW`,
};
if (require.main === module) draw(process.argv[2] || 'eras', module.exports);
