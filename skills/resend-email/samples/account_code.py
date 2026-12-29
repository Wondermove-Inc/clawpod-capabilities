"""인증 번호. 번호, 몇 분 동안 쓰는지, 내가 요청하지 않았을 때. 다른 데: 비밀번호 재설정, 결제 확인."""
from mailkit import Mail

m = Mail("clean", sender="페이노트", brand="#2348c7",
         subject="[페이노트] 인증 번호 482913", preheader="10분 동안 쓸 수 있습니다")
m.title("로그인 인증 번호")
m.code("482913", "오후 2시 14분까지 쓸 수 있습니다")
m.text("로그인 화면에 이 번호를 넣어 주세요. 페이노트 직원은 전화나 메신저로 이 번호를 묻지 않습니다.",
       "요청한 적이 없다면 누군가 비밀번호를 알고 있을 수 있습니다. [비밀번호를 바꿔 주세요](https://example.com/password).")
m.footer("페이노트 고객지원 [help@example.com](mailto:help@example.com)", why="로그인을 시도한 계정으로 보냅니다.")
m.save(from_="페이노트 <no-reply@example.com>", to="kim@example.com")
