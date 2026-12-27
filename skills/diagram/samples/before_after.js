// 지금과 바꾼 뒤. node before_after.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'before',
  title: '경비 정산, 이렇게 달라집니다',
  subtitle: '7월 1일부터 전 직원 적용',
  heads: '지금 | 바꾼 뒤',
  items: `
영수증 | 종이에 풀로 붙임 | 휴대폰으로 찍기 {icon:receipt}
승인 | 팀장, 본부장, 재무 3단계 | 20만 원까지 팀장만 {icon:user-check}
입금까지 | 14일 | 3일 {icon:clock, focus}
한 달 손일 | 1인 95분 | 1인 10분 {icon:hourglass}
잘못 청구 | 월 41건 | 월 6건 {icon:alert-circle}`,
};
if (require.main === module) draw(process.argv[2] || 'before_after', module.exports);
