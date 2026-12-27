// 데이터 플랫폼. node data_platform.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: '전사 데이터 플랫폼',
  subtitle: '원천에서 모은 데이터를 세 단계로 다듬어 한 곳에서 꺼내 쓴다',
  parts: `
원천
  ERP | Oracle {icon:building-bank}
  쇼핑몰 DB | MySQL {icon:shopping-cart}
  앱 로그 | 하루 2억 건 {icon:device-mobile}
  외부 자료 | 날씨, 환율 {icon:world}
수집
  CDC 수집 | 1분 간격 {icon:database-import}
  스트림 수집 | Kafka {icon:stack-3}
  배치 수집 | 매일 01시 {icon:calendar-time}
레이크하우스
  원본 구역 | 그대로 보관 {icon:archive}
  정제 구역 | 표준 코드, 중복 제거 {icon:filter}
  활용 구역 | 주제별 마트 {icon:star}
활용
  경영 대시보드 {icon:chart-bar}
  분석가 노트북 {icon:notebook}
  추천 모델 {icon:brain}
  외부 제공 API {icon:api}
관리 {strip}
  데이터 카탈로그
  품질 규칙
  권한, 비식별
  작업 관리 Airflow`,
  areas: `
  ERP       | CDC 수집    | 원본 구역 | 정제 구역 | 활용 구역 | 경영 대시보드
  쇼핑몰 DB | CDC 수집    | 원본 구역 | 정제 구역 | 활용 구역 | 분석가 노트북
  앱 로그   | 스트림 수집 | 원본 구역 | 정제 구역 | 활용 구역 | 추천 모델
  외부 자료 | 배치 수집   | 원본 구역 | 정제 구역 | 활용 구역 | 외부 제공 API
  관리      | 관리        | 관리      | 관리      | 관리      | 관리`,
  links: `
ERP, 쇼핑몰 DB > CDC 수집
앱 로그 > 스트림 수집
외부 자료 > 배치 수집
CDC 수집, 스트림 수집, 배치 수집 => 원본 구역
원본 구역 => 정제 구역 => 활용 구역
활용 구역 => 경영 대시보드, 분석가 노트북, 추천 모델, 외부 제공 API`,
};
if (require.main === module) draw(process.argv[2] || 'data_platform', module.exports);
