// 세 안의 비교와 추천. node compare.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'compare',
  title: '새 회의실 화면, 무엇을 살까',
  subtitle: '설치가 쉽고 5년 비용이 가장 낮은 B안을 권한다',
  heads: '항목 | A 전자칠판 86형 | B 벽걸이 TV와 무선 공유 {focus} | C 빔프로젝터',
  items: `
5년 총비용 | 780만 원 | 410만 원 | 520만 원
화면 밝기 | ●●●● | ●●● | ●●
판서 | ○ | △ | ×
설치 | 벽 보강 필요 | 반나절 | 천장 공사
고장 때 | 제조사 방문 | 당일 교체 | 램프 2년마다 교체
무선 연결 | ○ | ○ | △`,
};
if (require.main === module) draw(process.argv[2] || 'compare', module.exports);
