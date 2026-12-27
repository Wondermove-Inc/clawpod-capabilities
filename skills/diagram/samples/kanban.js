// 한도가 있는 작업판. node kanban.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'kanban',
  title: '모바일 앱 5월 2주차 작업',
  subtitle: '진행 칸이 한도를 넘어 검토부터 비운다',
  today: '2027-05-12',
  cards: `
대기
  위젯 화면 개선 | 이서준 | 5/28 {tag:디자인}
  푸시 문구 정리 | 박지우 | 5/21 {tag:기획}
  접근성 점검 | 최유진 | 5/31 {tag:품질}
진행 {max:3}
  결제 화면 개편 | 김하늘 | 5/18 {tag:개발, focus}
  로그인 오류 수정 | 정민호 | 5/10 {tag:개발}
  상품 목록 속도 개선 | 한예슬 | 5/20 {tag:개발}
  쿠폰함 디자인 시안 | 이서준 | 5/14 {tag:디자인}
검토 {max:2}
  주소 검색 교체 | 정민호 | 5/13 {tag:개발}
  약관 개정 반영 | 박지우 | 5/14 {tag:기획, block:법무 확인 대기}
완료
  앱 서명 갱신 | 김하늘 | 5/6 {tag:개발}
  회원 등급 배지 | 이서준 | 5/7 {tag:디자인}
  4월 오류 분석 | 최유진 | 5/4 {tag:품질}`,
};
if (require.main === module) draw(process.argv[2] || 'kanban', module.exports);
