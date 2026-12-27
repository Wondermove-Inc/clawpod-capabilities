// 제로 트러스트 접속 경로. node zero_trust.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '제로 트러스트 접속 경로',
  subtitle: '어디서 접속하든 사람, 기기, 권한을 매번 확인한 뒤 한 시스템만 연다',
  sideLabel: '접속 전 확인',
  parts: `
확인
  신원 = 신원 확인 | SSO, 다중 인증 {icon:fingerprint}
  정책 = *정책 결정 | 요청마다 판단 {icon:scale}
  기기 = 기기 확인 | 보안 패치, 등록 {icon:device-laptop}
길 {plain}
  접속하는 곳
    사무실 | 320명 {icon:building}
    재택 | 85명 {icon:home}
    협력사 | 6곳 {icon:friends}
  관문 = 접속 관문 | 허용된 세션만 8시간 {icon:door-enter}
  업무 시스템
    ERP | 재무팀만 {icon:building-bank}
    소스 = 소스 저장소 | 개발팀만 {icon:code}
    고객정보 = 고객 정보 | 화면 복사 차단 {icon:users}
기록 = 접속 기록 | 1년 보관 {icon:file-text}
탐지 = 이상 행위 탐지 {icon:bell-ringing}
점검 = 권한 점검 | 분기마다 {icon:user-check}`,
  areas: `
  .       신원  정책  기기      탐지
  사무실  관문  관문  ERP       탐지
  재택    관문  관문  소스      탐지
  협력사  관문  관문  고객정보  탐지
  .       점검  기록  기록      기록`,
  links: `
사무실, 재택, 협력사 => 관문
관문 > 정책: 허용?
정책 > 신원
정책 > 기기
관문 => ERP, 소스, 고객정보
관문 ..> 기록
기록 ..> 탐지
기록 ..> 점검
탐지 ..> 정책: 의심되면 차단`,
};
if (require.main === module) draw(process.argv[2] || 'zero_trust', module.exports);
