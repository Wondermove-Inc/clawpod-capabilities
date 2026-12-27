// 불이 났을 때. node fire_safety.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'safety',
  theme: 'public',
  title: '불이 나면 이렇게',
  subtitle: '우리 층 비상구는 복도 양 끝 두 곳',
  do: `
"불이야!" 외치기 | 비상벨을 함께 누른다 {icon:speakerphone}
119에 신고 | 주소와 층을 먼저 말한다 {icon:phone-call}
젖은 수건으로 코와 입 막기 | 자세를 낮춘다 {icon:droplet}
계단으로 내려가기 | 문은 닫고 나온다 {icon:stairs}
주차장 앞에 모이기 | 팀장이 사람 수를 센다 {icon:users-group}`,
  dont: `
엘리베이터 타기 | 멈추면 갇힙니다 {icon:elevator}
짐 챙기러 돌아가기 {icon:briefcase}
뜨거운 문 열기 | 손등으로 먼저 대 본다 {icon:door}`,
  call: `
119 | 소방서
02-555-0119 | 건물 방재실`,
};
if (require.main === module) draw(process.argv[2] || 'fire_safety', module.exports);
