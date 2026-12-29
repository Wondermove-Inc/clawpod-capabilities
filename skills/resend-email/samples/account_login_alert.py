"""새 기기 로그인 알림. 본인인지 1초 만에 판단할 사실만. 다른 데: 비밀번호 변경, 큰 금액 결제, 권한 변경."""
from mailkit import Mail

m = Mail("alert", sender="페이노트", status="새 기기에서 로그인", tone="warn",
         subject="[페이노트] 새 기기에서 로그인했습니다: 부산, Windows", preheader="12월 29일(화) 오후 1:58, 본인이 아니면 바로 막을 수 있습니다")
m.title("본인이 로그인하셨나요?", sub="평소와 다른 기기에서 비밀번호로 로그인했습니다.")
m.facts([("시각", "12월 29일(화) 13:58"), ("기기", "Windows, Chrome"), ("지역", "부산 (접속 주소 기준이라 다를 수 있습니다)")])
m.text("본인이 맞다면 그대로 두셔도 됩니다.")
m.button("내가 아닙니다. 계정 잠그기", "https://example.com/lock", ("로그인 기록 보기", "https://example.com/sessions"))
m.text("버튼이 걱정되면 누르지 말고 주소창에 example.com을 직접 입력해 들어가셔도 같은 화면이 있습니다.")
m.footer("페이노트 보안팀 [security@example.com](mailto:security@example.com)", why="계정 보안을 위해 끌 수 없는 알림입니다.")
m.save(from_="페이노트 보안 <security@example.com>", to="kim@example.com")
