"""정기 점검 예고. 언제 얼마나, 무엇이 안 되고 무엇은 되는지. 다른 데: 단수·정전, 휴무, 시스템 전환."""
from mailkit import Mail

m = Mail("alert", sender="페이노트", status="점검 예정", tone="info",
         subject="[페이노트] 1월 10일(일) 새벽 2시~4시 점검: 결제와 로그인이 멈춥니다", preheader="예약해 둔 청구서는 점검이 끝난 뒤 차례로 나갑니다")
m.title("1월 10일(일) 새벽 두 시간\n서비스가 멈춥니다")
m.facts([("시간", "1월 10일(일) 02:00~04:00"), ("멈추는 것", "로그인, 결제, 청구서 보내기"), ("그대로인 것", "이미 보낸 청구서 열람, 고객 결제 페이지"), ("까닭", "저장 장비 교체. 끝나면 목록 화면이 두 배쯤 빨라집니다.")])
m.note("그 시간에 예약한 청구서는 04:00부터 차례로 나갑니다. 정해진 시각에 꼭 나가야 하면 1월 9일(토)까지 예약을 옮겨 주세요.", "warn", "미리 해 두실 일")
m.button("예약한 청구서 보기", "https://example.com/scheduled")
m.text("일찍 끝나거나 늦어지면 [상태 페이지](https://status.example.com)에 바로 적겠습니다.")
m.footer("페이노트 운영팀 [ops@example.com](mailto:ops@example.com)", why="서비스를 쓰는 모든 분께 보내는 안내입니다.")
m.save(from_="페이노트 운영팀 <ops@example.com>", recipientsFile="/workspace/out/customers.csv")
