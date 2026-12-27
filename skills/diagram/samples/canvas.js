// 비즈니스 모델 캔버스. node canvas.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'canvas',
  theme: 'editorial',
  title: '반려견 유치원 「멍스쿨」 사업 모델',
  items: `
고객 | 맞벌이 1~2인 가구, 강아지 첫 해 보호자, 반경 4km 아파트 단지
가치 | 낮 동안 돌봄과 사회화 교육, 하루 세 번 사진 알림, 수의사가 짠 활동표
채널 | 단지 게시판, 동물병원 소개, 인스타그램
관계 | 월간 성장 기록, 보호자 모임
수익 | 월 정기권 68만 원, 1일권 4만 원, 픽업 월 9만 원
자원 | 훈련사 5명, 실내 놀이터 180㎡
활동 | 안전 관리, 교육 과정 운영, 픽업 운행
협력 | 동물병원 6곳, 사료 회사, 보험사
비용 | 인건비 52%, 임차료 21%, 차량·보험 11%`,
};
if (require.main === module) draw(process.argv[2] || 'canvas', module.exports);
