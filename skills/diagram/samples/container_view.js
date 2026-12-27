// C4 컨테이너 구성. node container_view.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'arch',
  title: '병원 예약 시스템 컨테이너 구성',
  subtitle: 'C4 2단계: 실행 단위와 그 사이의 통신',
  dashLabel: '예약됨 이벤트',
  parts: `
사람 {plain}
  직원 = 원무과 직원 | 예약을 확인하고 바꾼다 {icon:user-star}
  환자 | 예약하고 이력을 본다 {icon:user}
예약 시스템 {icon:none, focus}
  화면 {plain}
    웹 = 웹 앱 | React {icon:browser}
    앱 = 모바일 앱 | Kotlin, Swift {icon:device-mobile}
  뒤 {plain}
    DB = 예약 DB | PostgreSQL {icon:database}
    API = 예약 API | Java, Spring Boot {icon:api}
    알림 = 알림 처리 | Node.js {icon:bell}
밖 {plain}
  EMR = 전자의무기록 | 기존 시스템 {icon:file-text}
  문자 = 문자 서비스 | 외부 {icon:message}`,
  areas: `
  직원  환자  .
  웹    앱    .
  API   API   알림
  DB    .     .
  .     EMR   문자`,
  links: `
직원 => 웹
환자 > 웹
환자 => 앱
웹 => API: HTTPS
앱 => API: HTTPS
API => DB: SQL
API > EMR: HL7 FHIR
API ..> 알림
알림 > 문자`,
};
if (require.main === module) draw(process.argv[2] || 'container_view', module.exports);
