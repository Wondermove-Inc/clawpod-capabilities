// 전사 데이터 흐름: 단계, 전체에 걸치는 띠, 실시간과 배치. node data_flow.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: '전사 데이터 흐름도',
  subtitle: '원천 네 곳에서 모아 한 번 정제하고 세 곳에서 꺼내 쓴다',
  lines: `
실시간 {color:accent}
야간 배치 {dash}`,
  parts: `
메타데이터 관리 | 데이터 카탈로그 | 업무 용어 사전 | 계보 | 품질 지표 {band, icon:list-details}
원천
  ERP | SAP | 회계, 구매, 재고 {icon:building-bank}
  CRM | 고객, 영업 {icon:users}
  MES | 생산, 설비, 품질 {icon:building-factory}
  웹로그 | 방문, 클릭 {icon:world}
수집
  야간 배치 | 하루 한 번 적재 {icon:calendar-time}
  Kafka | 실시간 스트림 {icon:stack-3}
저장
  데이터레이크 | S3 | 원본 그대로 보관 {icon:archive}
정제
  Spark | 표준화, 결합, 집계 {icon:filter}
적재
  DW = *DW | Redshift | 분석용 마트 {icon:database}
활용
  BI | Tableau | 셀프 분석, 보고서 {icon:chart-bar}
  수요예측 모델 | 판매, 생산 계획 {icon:brain}
  분석 노트북 | Jupyter | 심층 분석 {icon:notebook}
  임원 대시보드 | 핵심 경영 지표 {icon:presentation}
권한 관리 | 역할별 접근 | 개인정보 가림 | 접근 기록 감사 {band, icon:lock}`,
  areas: `
  ERP      야간_배치  데이터레이크  Spark  DW  BI
  CRM      야간_배치  데이터레이크  Spark  DW  수요예측_모델
  MES      Kafka      데이터레이크  Spark  DW  분석_노트북
  웹로그   Kafka      데이터레이크  Spark  DW  임원_대시보드`,
  links: `
ERP, CRM => 야간 배치 [야간 배치]
MES, 웹로그 => Kafka [실시간]
야간 배치 => 데이터레이크 [야간 배치]
Kafka => 데이터레이크 [실시간]
데이터레이크 => Spark => DW
DW => BI, 수요예측 모델, 분석 노트북, 임원 대시보드`,
  note: 'MES와 웹로그를 실시간, ERP와 CRM을 야간 배치로 받는 것은 가정입니다.',
  stages: true,
};
if (require.main === module) draw(process.argv[2] || 'data_flow', module.exports);
