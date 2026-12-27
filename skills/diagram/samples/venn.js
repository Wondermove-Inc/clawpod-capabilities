// 세 원의 겹침. node venn.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'venn',
  theme: 'warm',
  title: '우리가 할 일은 어디에 있나',
  items: `
좋아하는 일 | 손으로 만들기, 가르치기
잘하는 일 | 목공 12년, 설계 도면
돈이 되는 일 | 맞춤 가구, 기업 교육`,
  overlaps: `
좋아하는 일 + 잘하는 일 | 주말 공방
잘하는 일 + 돈이 되는 일 | 가구 제작 대행
좋아하는 일 + 돈이 되는 일 | 온라인 강의
좋아하는 일 + 잘하는 일 + 돈이 되는 일 | 목공 교실 {focus}`,
};
if (require.main === module) draw(process.argv[2] || 'venn', module.exports);
