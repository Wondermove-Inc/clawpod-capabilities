// 산출물 분해도. node wbs.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'wbs',
  title: '사내 업무포털 구축 WBS',
  subtitle: '산출물 기준으로 나눈 네 단계',
  parts: `
업무포털 구축 | 총 34주
  분석 | 6주
    현황 조사
      부서별 면담
      기존 시스템 목록
    요구사항 정의
      요구사항 정의서
      우선순위 합의
  설계 | 8주
    화면 설계
      화면 흐름도
      시안 3종
      사용성 점검
    시스템 설계
      연계 정의서
      보안 설계서
  개발 | 14주
    공통 기능
      로그인·권한
      통합 검색
    업무 기능
      전자결재 연계
      일정·회의실
      게시판
    시험
      단위 시험
      통합 시험
  이행 | 6주
    자료 이관
      문서 이관
      검증 보고서
    안정화
      사용자 교육
      운영 매뉴얼
      한 달 집중 지원`,
};
if (require.main === module) draw(process.argv[2] || 'wbs', module.exports);
