// RAG 에이전트. node rag_agent.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  dashLabel: '기록과 개선',
  title: '사내 규정 상담 AI 에이전트 구조',
  subtitle: '답은 사내 문서에서 찾은 근거로만 만들고, 근거가 없으면 담당자에게 넘긴다',
  parts: `
질문과 답
  직원 = 직원 | 규정을 묻는다 {icon:users}
  관문 = API 게이트웨이 | 로그인, 사용량 제한 {icon:shield-lock}
  에이전트 = *에이전트 | 계획, 도구 선택 {icon:robot}
  LLM | 답변 생성 {icon:brain}
  검증 = 답변 검증 | 근거, 개인정보 {icon:shield-check}
찾기 = 검색 {icon:search}
  검색 = 하이브리드 검색 | 벡터 + 키워드 {icon:search}
  리랭커 | 상위 5건 {icon:sort-ascending}
업무 도구 {icon:tools}
  인사 = 인사 시스템 | 연차, 급여 조회 {icon:id-badge-2}
  담당자 = 담당자 연결 | 상담 티켓 {icon:headset}
문서 준비 {icon:files}
  원본 = 원본 문서 | 규정, 매뉴얼, FAQ {icon:files}
  추출 = 추출, 정제 | PDF, HWP, OCR {icon:filter}
  조각 = 조각 나누기 | 500토큰, 권한 표시 {icon:scissors}
  임베딩 | 야간 배치 {icon:vector-triangle}
  벡터DB = 벡터 DB | 조각 12만 건 {icon:database}
운영
  기록 = 대화 기록 {icon:message}
  평가 = 평가 세트 {icon:list-check}
  프롬프트 = 프롬프트 버전 {icon:git-branch}`,
  areas: `
  원본  추출    조각        임베딩    벡터DB
  인사  담당자  .           리랭커    검색
  직원  관문    에이전트    LLM       검증
  직원  .       .           .         검증
  .     .       프롬프트    평가      기록`,
  links: `
직원 => 관문: 1 질문을 보낸다
관문 => 에이전트: 2 신원과 권한을 붙여 넘긴다
에이전트 => 검색: 3 볼 수 있는 문서에서만 찾는다
검색 => 리랭커
리랭커 => 에이전트: 4 근거 다섯 건을 돌려준다
에이전트 => LLM: 5 근거를 붙여 답을 만든다
LLM => 검증: 6 근거 없는 문장을 거른다
검증 => 직원: 7 출처를 붙여 답한다
에이전트 > 인사, 담당자
검색 > 벡터DB
검증 ..> 기록 ..> 평가 ..> 프롬프트 ..> 에이전트
원본 > 추출 > 조각 > 임베딩 > 벡터DB`,
};
if (require.main === module) draw(process.argv[2] || 'rag_agent', module.exports);
