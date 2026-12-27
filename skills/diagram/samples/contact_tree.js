// 비상연락망. node contact_tree.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'contacts',
  title: '물류센터 비상연락망',
  subtitle: '위에서 아래로 한 명이 다음 사람에게 전화합니다',
  people: `
박정우 | 센터장 | 010-2000-1100
  김선미 | 운영팀장 | 010-2000-1201
    이현수 | 입고 반장 | 010-2000-1211
    최은영 | 출고 반장 | 010-2000-1212
    정우성 | 야간 반장 | 010-2000-1213
  한기태 | 시설팀장 | 010-2000-1301
    오상철 | 전기 | 010-2000-1311
    윤미래 | 소방 | 010-2000-1312
  서동욱 | 안전관리자 | 010-2000-1401
    장보라 | 보건 | 010-2000-1411`,
};
if (require.main === module) draw(process.argv[2] || 'contact_tree', module.exports);
