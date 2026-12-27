// 주 센터와 재해 복구 센터. node dr_site.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  mainLabel: '평소 요청',
  sideLabel: '전환 뒤 요청',
  dashLabel: '전환, 복제',
  title: '재해 복구 구성',
  subtitle: '서울이 멈추면 부산에서 업무를 잇는다',
  stats: [["30분","RTO, 다시 여는 시간"],["5분","RPO, 잃는 자료"],["연 2회","전환 훈련"]],
  parts: `
서울 = 서울 주 센터 | 운영 {focus}
  서울LB = 로드 밸런서 | 2대 {icon:arrows-split-2}
  서울WEB = 웹 서버 | 4대 {icon:server-2}
  서울WAS = 업무 서버 | 6대 {icon:server}
  서울DB = 데이터베이스 | 주, 3.2TB {icon:database}
DNS = 글로벌 DNS | 상태 확인 30초 {icon:world}
부산 = 부산 재해 복구 센터 | 대기
  부산LB = 로드 밸런서 | 1대 {icon:arrows-split-2}
  부산WEB = 웹 서버 | 2대 {icon:server-2}
  부산WAS = 업무 서버 | 2대 {icon:server}
  부산DB = 데이터베이스 | 복제본 {icon:database}`,
  areas: `
  DNS  서울LB  서울WEB  서울WAS  서울DB
  DNS  부산LB  부산WEB  부산WAS  부산DB`,
  links: `
DNS => 서울LB => 서울WEB => 서울WAS => 서울DB
DNS ..> 부산LB: 장애 때 전환
부산LB > 부산WEB > 부산WAS > 부산DB
서울DB ..> 부산DB: 비동기 복제`,
};
if (require.main === module) draw(process.argv[2] || 'dr_site', module.exports);
