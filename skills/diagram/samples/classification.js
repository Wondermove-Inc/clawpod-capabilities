// 갈래와 특징. node classification.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'classify',
  title: '우리 동네 동물 나누기',
  subtitle: '등뼈가 있는지부터 묻는다. 박쥐는 날지만 새가 아니다',
  levels: '큰 갈래 | 무리 | 동물 | 몸을 덮은 것 | 태어나는 법 | 숨 쉬는 곳',
  items: `
척추동물 | 등뼈가 있음
  포유류
    고양이 | 털 | 새끼로 태어나 젖을 먹는다 | 허파
    박쥐 | 털, 날개는 피부막 | 새끼로 태어나 젖을 먹는다 | 허파 {focus}
  조류
    까치 | 깃털 | 단단한 껍데기의 알 | 허파
    오리 | 깃털 | 단단한 껍데기의 알 | 허파
  양서류
    청개구리 | 축축한 피부 | 물속의 알, 올챙이 | 아가미, 자라면 허파와 피부
  어류
    붕어 | 비늘 | 물속의 알 | 아가미
무척추동물 | 등뼈가 없음
  곤충류
    개미 | 단단한 겉껍질 | 알, 애벌레, 번데기 | 숨관
    나비 | 단단한 겉껍질, 날개 네 장 | 알, 애벌레, 번데기 | 숨관
  거미류
    호랑거미 | 단단한 겉껍질 | 알주머니 속의 알 | 책허파와 숨관`,
};
if (require.main === module) draw(process.argv[2] || 'classification', module.exports);
