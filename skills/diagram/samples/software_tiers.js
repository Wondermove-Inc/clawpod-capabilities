// 계층 구조. node software_tiers.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'tiers',
  title: '차세대 업무 시스템 소프트웨어 구조',
  subtitle: '위 계층은 바로 아래 계층만 부르고, 보안과 관찰은 모든 계층에 걸친다',
  layers: `
표현 계층 | 사용자가 만나는 곳
  업무 포털 | React {icon:browser}
  모바일 앱 | Flutter {icon:device-mobile}
  관리자 화면 | React {icon:layout-dashboard}
연계 계층 | 인증, 경로, 제한
  API 게이트웨이 | Spring Cloud Gateway {icon:api}
  외부 연계 | 행정망, 카드사 {icon:plug-connected}
*업무 계층 | 업무 규칙
  계약 | Spring Boot {icon:contract}
  청구 | Spring Boot {icon:receipt}
  정산 | Spring Batch {icon:calculator}
  고객 | Spring Boot {icon:users}
데이터 계층 | 저장과 검색
  업무 DB | PostgreSQL {icon:database}
  캐시 | Redis {icon:bolt}
  검색 | OpenSearch {icon:search}
  파일 | 오브젝트 스토리지 {icon:folder}
기반 계층 | 실행 환경
  쿠버네티스 | 3개 노드 그룹 {icon:topology-star-3}
  메시지 큐 | Kafka {icon:stack-3}`,
  side: `
보안
  통합 인증
  권한 관리
  암호화
관찰
  로그
  지표
  추적`,
};
if (require.main === module) draw(process.argv[2] || 'software_tiers', module.exports);
