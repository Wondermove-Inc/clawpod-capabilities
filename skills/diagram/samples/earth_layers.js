// 비율대로 자른 지구. node earth_layers.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'strata',
  form: 'ball',
  title: '지구 속은 네 겹',
  subtitle: '반지름 6,371km를 비율 그대로 자른 모습',
  unit: 'km',
  items: `
지각 | 35 | 우리가 딛고 선 단단한 암석, 대륙 평균 두께
맨틀 | 2855 | 전체 부피의 약 84%, 아주 천천히 흐르는 암석
외핵 | 2260 | 녹은 철과 니켈, 지구 자기장을 만든다
내핵 | 1221 | 압력이 커서 고체로 남은 철, 약 5,000℃`,
};
if (require.main === module) draw(process.argv[2] || 'earth_layers', module.exports);
