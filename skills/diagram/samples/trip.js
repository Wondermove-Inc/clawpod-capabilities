// 2박 3일 여행길. node trip.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'trip',
  title: '강릉·속초 2박 3일',
  subtitle: '기차와 버스, 짧은 길은 택시로',
  days: `
첫날 | 9/12 토
  09:22 | 서울역 | KTX 타기
  11:20 | 강릉역 | 짐 맡기기 {by:기차, take:1시간 58분}
  12:00 | 초당 순두부 마을 | 점심 {by:택시, take:15분}
  14:00 | 안목 해변 | 커피 거리 {by:버스, take:25분, focus}
  18:30 | 숙소 | 강문 해변 {by:택시, take:12분}
둘째 날 | 9/13 일
  09:30 | 오죽헌
  11:40 | 강릉 터미널 {by:버스, take:20분}
  13:00 | 속초 중앙시장 | 닭강정, 늦은 점심 {by:버스, take:1시간 10분, focus}
  16:00 | 영금정 | 해 지기 전 바다 {by:걷기, take:20분}
마지막 날 | 9/14 월
  08:30 | 설악산 권금성 | 케이블카 {by:버스, take:35분, focus}
  13:30 | 속초 터미널 {by:버스, take:30분}
  16:00 | 서울 고속터미널 {by:버스, take:2시간 20분}`,
};
if (require.main === module) draw(process.argv[2] || 'trip', module.exports);
