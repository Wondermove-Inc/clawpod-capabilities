// 가정통신문: 순서, 서류, 꼭 확인할 것. node parent_notice.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'notice',
  theme: 'warm',
  title: '어린이집 입소 신청',
  subtitle: '학부모님께',
  target: '만 0~5세',
  items: `
아이사랑 접속 | 임신육아종합포털
대기 신청 | 원하는 어린이집 3곳까지
결과 확인 | 문자로 알려 드립니다
등록 | 7일 안에 마치기`,
  whohead: '먼저 입소할 수 있어요',
  who: `맞벌이
다자녀
한부모`,
  papers: `재직증명서
가족관계증명서
주민등록등본`,
  warning: '7일 안에 등록하지 않으면 취소됩니다 | 결과 문자를 받으면 바로 날짜를 적어 두세요.',
  contact: '신청·이용 문의 | 1566-3232',
};
if (require.main === module) draw(process.argv[2] || 'parent_notice', module.exports);
