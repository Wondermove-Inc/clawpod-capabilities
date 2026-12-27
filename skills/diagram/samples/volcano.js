// 자른 화산과 폭발 순서. node volcano.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'volcano',
  title: '화산은 어떻게 폭발할까?',
  subtitle: '화산을 반으로 자른 모습 (크기 비율은 실제와 다름)',
  parts: `
마그마 방 | 마그마가 모인 곳
화도 | 마그마가 오르는 길
분화구 | 밖으로 나오는 입구
용암 | 땅 위로 나온 마그마
화산재 | 잘게 부서진 암석 가루
화산 가스 | 대부분 수증기
지각 | 단단한 겉 부분
맨틀 | 지각 아래층`,
  steps: `
마그마가 모인다 | 맨틀에서 생긴 마그마는 둘레 암석보다 가벼워서 떠올라 마그마 방에 고인다.
압력이 커진다 | 마그마에 녹아 있던 가스가 거품이 되어 부풀고, 위쪽 암석을 밀어 올린다.
터져 나온다 | 마그마가 화도를 따라 솟구쳐 용암, 화산재, 화산 가스로 나온다.`,
};
if (require.main === module) draw(process.argv[2] || 'volcano', module.exports);
