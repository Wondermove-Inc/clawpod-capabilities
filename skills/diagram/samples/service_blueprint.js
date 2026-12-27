// 서비스 블루프린트: 고객이 보는 일과 뒤에서 하는 일, 세 개의 선. node service_blueprint.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'process', title: '호텔 체크인 서비스 블루프린트', subtitle: '도착부터 객실 입장까지 12분, 기다림은 두 곳에서 생깁니다', theme: 'clean',
  steps: `
고객이 만나는 것 {icon:device-mobile}
  확인문자 = 예약 확인 문자
  안내판 = 로비 안내판
  카드키 = 카드키와 지도
고객 행동 {icon:user, line:상호작용선}
  도착
  줄서기 = 프런트 대기
  신분 = 신분증 제시
  결제 = 보증금 결제
  입장 = 객실 입장
직원 응대 {icon:mood-smile, line:가시선}
  인사 = 인사와 짐 받기
  조회 = *예약 조회 | 평균 3분
  배정 = 객실 안내
보이지 않는 일 {icon:eye-off, line:내부 상호작용선}
  준비 = 객실 정비 확인
  배치 = 층과 전망 배정
지원 시스템 {icon:server}
  예약DB = 예약 시스템
  결제망 = 카드 결제망
  키 = 카드키 발급기`,
  links: `
확인문자 > 도착
도착 => 줄서기 => 신분 => 결제 => 입장
도착 > 인사
안내판 > 줄서기
신분 > 조회
조회 > 예약DB
조회 > 준비
준비 > 배치
배치 > 배정
결제 > 결제망
배정 > 키
키 > 카드키
카드키 > 입장`,
};
if (require.main === module) draw(process.argv[2] || 'service_blueprint', module.exports);
