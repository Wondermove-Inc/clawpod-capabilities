// 접종 안내문: 순서, 가져올 것, 큰 전화번호. node clinic_notice.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'notice',
  theme: 'public',
  title: '독감 예방접종',
  subtitle: '우리 구 어르신과 보호자께',
  target: '65세 이상',
  fact: '무료 | 신분증만 가져오세요',
  itemshead: '맞는 순서',
  items: `
예약 | 전화나 누리집 {icon:phone}
  = 10월 11일 | 접수 시작
방문 | 가까운 지정 의원 {icon:building-hospital}
  = 5곳 | 우리 동네 지정 의원
접종 | 예진표를 쓰고 맞습니다 {icon:vaccine}
  = 10분 | 걸리는 시간
쉬었다 가기 | 어지러우면 바로 알리세요 {icon:armchair}
  = 30분 | 의원에서 쉬기`,
  papershead: '가져올 것',
  papers: `신분증
먹는 약 이름
예약 문자`,
  warning: '열이 나면 다음에 맞으세요 | 37.5도가 넘으면 예약을 바꿔 드립니다.',
  contact: `예약과 문의 | 02-555-0110 | 평일 9~18시
오시는 곳 | 구 보건소 1층`,
};
if (require.main === module) draw(process.argv[2] || 'clinic_notice', module.exports);
