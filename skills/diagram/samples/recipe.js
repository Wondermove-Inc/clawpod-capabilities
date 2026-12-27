// 재료가 섞이는 순서. node recipe.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'recipe',
  theme: 'warm',
  title: '떡볶이, 섞이는 순서',
  serves: '2인분',
  ingredients: `
고추장 | 2큰술
고춧가루 | 1큰술
설탕 | 1½큰술
간장 | 1큰술
물 | 500mL
다시마 | 한 조각
떡 | 300g
어묵 | 2장
대파 | 1대
삶은 달걀 | 2개`,
  steps: `
양념 섞기 | 고추장 + 고춧가루 + 설탕 + 간장 | 2분 {icon:bowl-chopsticks}
육수 끓이기 | 물 + 다시마 | 8분 {icon:flame}
떡 불리기 | 떡 | 10분 {icon:droplet}
함께 끓이기 | 양념 섞기 + 육수 끓이기 + 떡 불리기 | 6분 {icon:soup}
졸여서 완성 | 함께 끓이기 + 어묵 + 대파 + 삶은 달걀 | 4분 {icon:tools-kitchen-2}`,
};
if (require.main === module) draw(process.argv[2] || 'recipe', module.exports);
