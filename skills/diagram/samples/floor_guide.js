// 층별 안내. node floor_guide.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'floors',
  title: '한빛문화센터 층별 안내',
  lifts: `엘리베이터 | B1~4
에스컬레이터 | 1~3`,
  floors: `
4층
  하늘 정원 | 10시~일몰 {icon:trees}
  강당 | 320석 {icon:presentation}
3층
  강의실 301~306 {icon:school}
  자료실 {icon:books}
  수유실 {icon:baby-carriage}
2층
  전시실 가, 나 {icon:photo, focus}
  공예 작업실 | 예약제 {icon:palette}
1층 {here}
  안내 데스크 {icon:info-circle}
  카페 {icon:coffee}
  물품 보관함 {icon:luggage}
  화장실 {icon:man}
지하1층
  주차장 | 84대, 2시간 무료 {icon:parking}
  수영장 {icon:swimming}`,
};
if (require.main === module) draw(process.argv[2] || 'floor_guide', module.exports);
