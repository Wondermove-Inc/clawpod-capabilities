// 랙 실장도. node server_rack.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'rack',
  page: 'a4',
  title: '본사 전산실 랙 실장도',
  subtitle: '랙 두 대, 전원은 좌우로 나누어 받는다',
  racks: `
랙 A | 네트워크, 업무 서버 42U
  패치 패널 | 48포트 {u:42, h:1, icon:layout-grid}
  케이블 정리대 {u:41, h:1, icon:minus}
  백본 스위치 1 | L3 {u:40, h:1, color:0, icon:switch-3}
  방화벽 1 | Active {u:38, h:1, color:4, icon:wall}
  L4 스위치 1 {u:36, h:1, color:0, icon:switch-3}
  업무 서버 1 | 가상화 호스트 {u:30, h:2, icon:server}
  업무 서버 2 | 가상화 호스트 {u:28, h:2, icon:server}
  업무 서버 3 | 가상화 호스트 {u:26, h:2, icon:server}
  관리 서버 {u:24, h:1, icon:server-cog}
  무정전 전원 장치 | 5kVA {u:1, h:4, icon:battery-charging}
랙 B | 저장, 백업 42U
  패치 패널 | 48포트 {u:42, h:1, icon:layout-grid}
  케이블 정리대 {u:41, h:1, icon:minus}
  백본 스위치 2 | L3 {u:40, h:1, color:0, icon:switch-3}
  방화벽 2 | Standby {u:38, h:1, color:4, icon:wall}
  L4 스위치 2 {u:36, h:1, color:0, icon:switch-3}
  스토리지 컨트롤러 | 이중화 {u:28, h:3, color:1, icon:database}
  디스크 선반 1 | 12베이 {u:26, h:2, color:1, icon:database}
  디스크 선반 2 | 12베이 {u:24, h:2, color:1, icon:database}
  백업 서버 {u:20, h:2, icon:database-export}
  테이프 장치 | LTO-9 {u:16, h:3, icon:archive}
  무정전 전원 장치 | 5kVA {u:1, h:4, icon:battery-charging}`,
};
if (require.main === module) draw(process.argv[2] || 'server_rack', module.exports);
