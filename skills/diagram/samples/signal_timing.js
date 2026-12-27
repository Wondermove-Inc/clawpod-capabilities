// 신호 타이밍. node signal_timing.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'timing',
  title: 'SPI 통신 타이밍',
  subtitle: 'CS가 내려가면 첫 비트를 내보내고, 클럭이 올라갈 때 읽고, 내려갈 때 다음 비트로 바꾼다 (모드 0)',
  signals: `
CS | 1000000001 | 칩 선택
SCLK | 0010101010 | 클럭
MOSI | - D3 D3 D2 D2 D1 D1 D0 D0 - | 주 장치 송신
MISO | - Q3 Q3 Q2 Q2 Q1 Q1 Q0 Q0 - | 부 장치 송신`,
  marks: '2: 첫 읽기',
};
if (require.main === module) draw(process.argv[2] || 'signal_timing', module.exports);
