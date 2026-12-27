// 원탁 자리 배치. node seating.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'seating',
  title: '창립 20주년 저녁 자리',
  front: '무대',
  tables: `
1 대표단 | 김도현, 서지원, 윤태호, 이준호, 박서연, 최동훈, 정수진, 강현우 {focus}
2 연구소 | 임재혁, 한지민, 오세훈, 신유나, 권나연, 황병철, 안상민, 송미경
3 영업 | 류성진, 홍기범, 조은지, 김민정, 문가영, 배수현, 남궁민, 고은별
4 생산 | 장태영, 백승호, 노지훈, 유하나, 심은우, 차민석, 방소연, 주현우
5 협력사 | 오하늘, 전보람, 하정우, 마동훈, 표예진, 진서윤, 공유진, 선우현
6 축하 손님 | 나윤서, 곽도원, 구민재, 도지한, 석진우, 엄지원, 추소정, 길하준`,
};
if (require.main === module) draw(process.argv[2] || 'seating', module.exports);
