// 신청 절차와 걸리는 시간. node application_guide.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'guide',
  theme: 'public',
  title: '전입신고, 집에서 끝내기',
  subtitle: '이사한 날부터 14일 안에 신고합니다',
  items: `
정부24 접속 | '전입신고'를 찾아 들어간다 | 2분 {icon:device-mobile}
본인 확인 | 간편 인증이나 공동 인증서 | 3분 {icon:fingerprint, need:휴대폰}
새 주소 적기 | 도로명 주소, 동·호수, 이사한 날 | 5분 {icon:map-pin, need:임대차 계약서}
가족 고르기 | 모두 옮기는지 일부만 옮기는지 | 2분 {icon:users}
신청 | 접수 번호를 적어 둔다 | 1분 {icon:send}
처리 확인 | 주민센터가 확인하면 문자로 알려 준다 | 3시간 {icon:message-2, focus}`,
};
if (require.main === module) draw(process.argv[2] || 'application_guide', module.exports);
