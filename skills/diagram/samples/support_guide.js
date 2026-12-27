// 지원금 안내: 금액, 조건, 서류, 문의. node support_guide.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'guide',
  theme: 'public',
  title: '청년 월세 지원, 이렇게 신청하세요',
  subtitle: '우리 시에 사는 19~34세 청년에게 매달 월세를 보태 드립니다',
  fact: '월 20만 원 | 최대 12개월, 모두 240만 원',
  items: `
대상 확인 | 셋 다 맞아야 해요 {icon:user-check}
  v 19~34세
  v 무주택
  v 중위소득 60% 이하
서류 준비 | 미리 찍어 두세요 {icon:files}
  - 임대차계약서
  - 월세 이체 내역
  - 가족관계증명서
온라인 신청 | 복지로에서 {icon:device-laptop, focus}
  = 1~20일 | 매월 접수 기간
심사 | 시에서 확인합니다 {icon:search}
  = 30일 | 걸리는 시간
결과 확인 | 문자로 알려 드려요 {icon:message-2}
입금 | 신청한 계좌로 {icon:cash}
  = 25일 | 매달 20만 원`,
  contact: `문의 | 120 | 우리 시 콜센터
온라인 신청 | 복지로 {icon:world}`,
};
if (require.main === module) draw(process.argv[2] || 'support_guide', module.exports);
