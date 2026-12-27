// 마인드맵. node mindmap.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'mindmap',
  theme: 'warm',
  title: '여름휴가 준비',
  items: `
제주 4박 5일
  교통
    항공권 | 7/21 아침
    렌터카 | 전기차
    공항 주차
  숙소
    애월 2박
    서귀포 2박
  일정
    한라산 영실 코스
    우도 자전거
    시장 저녁
    비 오는 날: 미술관
  예산
    1인 85만 원
    공동 경비 통장
  준비물
    수영복
    우비
    상비약
  역할
    민지 예약
    도윤 운전`,
};
if (require.main === module) draw(process.argv[2] || 'mindmap', module.exports);
