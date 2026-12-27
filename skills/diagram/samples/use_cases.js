// 유스케이스. node use_cases.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'usecase',
  title: '도서 대출 시스템 유스케이스',
  system: '도서 대출 시스템',
  actors: `
회원 {icon:user}
사서 {icon:user-star}
문자 서비스 | 외부 {right, icon:message}`,
  cases: `
도서 검색
도서 대출
대출 연장
도서 예약
반납 처리
연체료 부과
회원 확인
알림 보내기`,
  links: `
회원 > 도서 검색, 도서 대출, 대출 연장, 도서 예약
사서 > 반납 처리, 연체료 부과
도서 대출 ..> 회원 확인: 포함
도서 예약 ..> 회원 확인: 포함
알림 보내기 ..> 도서 예약: 확장
문자 서비스 > 알림 보내기`,
};
if (require.main === module) draw(process.argv[2] || 'use_cases', module.exports);
