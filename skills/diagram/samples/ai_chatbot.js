// AI 상담 챗봇: 답이 돌아가는 길과 매주 개선하는 고리까지 닫은 그림. node ai_chatbot.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: 'AI 상담 챗봇 구성도',
  subtitle: '답은 개인정보 필터를 거쳐 나가고, 매주 평가한 결과가 문서와 프롬프트로 돌아간다',
  mainLabel: '질문과 답',
  sideLabel: '조회, 상담원 연결',
  dashLabel: '기록과 개선',
  parts: `
고객
  홈페이지 | 채팅창 {icon:world}
  카카오톡 | 채널 상담 {icon:message}
챗봇 = 의도 분류 | 챗봇 서버 {bar, icon:robot}
의도별 처리
  FAQ = FAQ 검색 | 간단한 질문 {icon:help-circle}
  주문API = 주문 API | 주문 조회 {icon:package}
  LLM | 그 밖의 질문 {icon:brain}
  벡터DB = 벡터 DB | 상품 문서 {icon:database}
필터 = *개인정보 필터 | 모든 답변 {icon:shield-check}
확신도 = 확신도 판단 | 기준보다 낮은가 {icon:scale}
상담원 | CTI 연결 {icon:headset}
기록과 개선
  수정 = 문서, 프롬프트 수정 {icon:pencil}
  평가 = 주간 평가 | 답변 품질 {icon:list-check}
  로그 = 로그 DB | 모든 대화 {icon:database}`,
  areas: `
  홈페이지  챗봇  FAQ      필터    .
  홈페이지  챗봇  주문API  필터    .
  카카오톡  챗봇  LLM      필터    .
  카카오톡  .     벡터DB   필터    .
  카카오톡  .     확신도   확신도  상담원
  .         수정  평가     로그    로그`,
  links: `
홈페이지, 카카오톡 => 챗봇
챗봇 => FAQ, 주문API, LLM
LLM <> 벡터DB: 근거
FAQ => 필터
주문API => 필터
LLM => 필터
필터 => 확신도
확신도 => 고객: 충분하면 답변
확신도 > 상담원: 낮으면
확신도 ..> 로그: 대화 저장
상담원 ..> 로그
로그 ..> 평가: 매주
평가 ..> 수정
수정 ..> 벡터DB: 문서
수정 ..> LLM: 프롬프트`,
};
if (require.main === module) draw(process.argv[2] || 'ai_chatbot', module.exports);
