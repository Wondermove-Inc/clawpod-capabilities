// 배달 주문 시퀀스: 시간 초과, 반복 안의 갈래. node sequence_delivery.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sequence',
  title: '배달 앱 주문 순서',
  subtitle: '가게가 3분 안에 받지 않으면 결제를 되돌리고, 라이더가 거절하면 다음 라이더에게 묻는다',
  actors: `
고객 = 고객 앱 {icon:device-mobile}
주문 = 주문 서버 {icon:server}
PG = 결제사 {icon:credit-card}
가게 = 가게 태블릿 {icon:building-store}
라이더 = 라이더 앱 {icon:bike}`,
  steps: `
고객 => 주문: 주문
주문 => PG: 결제 승인 요청
PG ..> 주문: 승인 결과
opt 결제가 거절되면
주문 ..> 고객: 결제 실패, 주문 종료
end
주문 => 가게: 새 주문 알림
alt 3분 안에 수락
가게 ..> 주문: 수락, 조리 예상 시간
주문 ..> 고객: 주문 접수 알림
else 3분이 지나면
주문 => PG: 승인 취소, 환불
PG ..> 주문: 환불 완료
주문 > 가게: 주문 취소 표시
주문 ..> 고객: 취소와 환불 알림, 주문 종료
end
loop 라이더가 정해질 때까지
주문 => 라이더: 배차 요청
alt 수락
라이더 ..> 주문: 배차 수락
else 거절
라이더 ..> 주문: 거절, 다음 라이더에게
end
end
가게 > 주문: 조리 완료
라이더 > 주문: 픽업 완료
라이더 => 주문: 배달 완료
주문 ..> 고객: 배달 완료 알림`,
};
if (require.main === module) draw(process.argv[2] || 'sequence_delivery', module.exports);
