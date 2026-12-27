// 배포 파이프라인. node cicd_pipeline.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: '배포 자동화 흐름',
  subtitle: '운영 배포만 사람이 승인하고 나머지는 멈추지 않는다',
  icons: 'brand',
  mainLabel: '배포 경로',
  sideLabel: '검사',
  stats: [["38분","커밋에서 운영까지"],["하루 12회","평균 배포"],["1.8%","되돌린 배포"]],
  parts: `
만들기 | 14분
  개발자 {icon:code}
  GitHub | 풀 리퀘스트, 리뷰 1명
  Actions = GitHub Actions | 빌드, 시험 9분
  Sonar = SonarQube | 정적 분석 3분
  Trivy | 이미지 취약점 2분 {icon:brand:trivy}
  저장소 = 이미지 저장소 | Harbor, 30일 보관 {icon:brand:harbor}
내보내기 | 24분
  선언 = 배포 선언 저장소 | Git, 버전 기록 {icon:brand:git}
  Argo = Argo CD | 선언과 비교 1분 {icon:brand:argo}
  개발 | 바로 반영 {icon:test-pipe}
  검증 | 통합 시험 12분 {icon:list-check}
  운영 = *운영 | 카나리 10%, 11분 {icon:rocket}`,
  areas: `
  개발자  GitHub  Actions  Sonar   Sonar
  개발자  GitHub  Actions  Trivy   Trivy
  개발자  GitHub  Actions  저장소  저장소
  선언    Argo    개발     검증    운영`,
  links: `
개발자 => GitHub => Actions
Actions > Sonar
Actions > Trivy
Actions => 저장소: 이미지
Actions => 선언: 새 버전
선언 => Argo => 개발 => 검증
검증 => 운영: 승인
운영 ..> 선언: 이상이 있으면 앞 버전으로`,
  dashLabel: '되돌리기',
};
if (require.main === module) draw(process.argv[2] || 'cicd_pipeline', module.exports);
