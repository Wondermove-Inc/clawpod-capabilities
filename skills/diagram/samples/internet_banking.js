// 인터넷뱅킹: 채널계, MCI, 계정계, 재해복구센터까지 층마다. node internet_banking.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '인터넷뱅킹 시스템 구성도',
  subtitle: '고객 요청은 DMZ와 채널계를 지나 MCI에서 계정계, 정보계, 대외계로 나뉜다',
  mainLabel: '거래',
  sideLabel: '인증, 로그',
  dashLabel: '실시간 복제, 탐지',
  parts: `
고객
  브라우저 = 웹 브라우저 | PC 뱅킹 {icon:browser}
  앱 = 모바일 앱 | 스마트폰 뱅킹 {icon:device-mobile}
주센터 {icon:building-bank}
  방화벽 | 이중화 {bar, icon:wall}
  L7 = L7 스위치 | 부하 분산, 이중화 {bar, icon:arrows-split-2}
  DMZ | 웹 서버
    웹1 = 웹 서버 1 {icon:server-2}
    웹2 = 웹 서버 2 {icon:server-2}
    웹3 = 웹 서버 3 {icon:server-2}
  인증
    인증서 = 공동인증서 {icon:certificate}
    FIDO = FIDO 서버 | 생체 인증 {icon:fingerprint}
  채널계 | WAS
    WAS1 = WAS 1 {icon:server}
    WAS2 = WAS 2 {icon:server}
    WAS3 = WAS 3 {icon:server}
    WAS4 = WAS 4 {icon:server}
  FDS = 이상거래탐지 | FDS {icon:shield-check}
  로그 = 통합로그시스템 | 웹, WAS, MCI의 기록 {icon:file-text}
  MCI | 대내외 연계 {bar, icon:arrows-exchange}
  대외FW = 대외 방화벽 | 전용회선, 이중화 {bar, icon:wall}
  DW | 정보계 {icon:chart-bar}
  코어 = *코어뱅킹 | 계정계 {icon:database}
대외기관
  금결원 = 금융결제원 {icon:building-bank}
  신평사 = 신용평가사 {icon:report}
  카드사 {icon:credit-card}
재해복구센터 | 대기 {icon:building}
  예비웹 = 웹 서버 | 대기 {icon:server-2}
  예비WAS = 채널계 WAS | 대기 {icon:server}
  예비MCI = MCI | 대기 {icon:arrows-exchange}
  예비코어 = 코어뱅킹 | 복제본 {icon:database}
  예비DW = DW | 복제본 {icon:chart-bar}`,
  areas: `
  브라우저  방화벽  L7    웹1     WAS1     MCI      대외FW    금결원
  앱        방화벽  L7    웹2     WAS2     MCI      대외FW    신평사
  .         .       L7    웹3     WAS3     MCI      대외FW    카드사
  .         인증서  FIDO  .       WAS4     MCI      DW        .
  .         .       FDS   로그    로그     MCI      코어      .
  .         .       .     예비웹  예비WAS  예비MCI  예비코어  예비DW`,
  links: `
브라우저, 앱 => 방화벽
방화벽 => L7
L7 => 웹1, 웹2, 웹3
DMZ => 채널계
채널계 > 인증: 인증 확인
채널계 ..> FDS: 거래 실시간
DMZ > 로그
채널계 > 로그
MCI > 로그
채널계 <=> MCI
MCI <=> 코어
MCI <=> DW
MCI <=> 대외FW
대외FW <=> 금결원, 신평사, 카드사
코어 ..> 예비코어: 실시간 복제
DW ..> 예비DW
예비웹 -- 예비WAS
예비WAS -- 예비MCI
예비MCI -- 예비코어
예비코어 -- 예비DW`,
};
if (require.main === module) draw(process.argv[2] || 'internet_banking', module.exports);
