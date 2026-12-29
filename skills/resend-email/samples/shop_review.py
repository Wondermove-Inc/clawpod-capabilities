"""써 본 뒤 후기 부탁. 한 번 눌러서 답하게. 다른 데: 진료·상담·수업·숙박 뒤 만족도."""
from mailkit import Mail

m = Mail("warm", sender="다온스토어", brand="#8a5a2b",
         subject="도마는 손에 잘 맞으시나요?", preheader="별점만 눌러 주셔도 됩니다. 10초면 끝납니다")
m.title("도마는 손에 잘 맞으시나요?", sub="받으신 지 2주가 되었습니다.")
m.text("{{이름|고객}}님, 별점만 눌러 주셔도 다음에 고르시는 분께 큰 도움이 됩니다.")
m.choices(("1점", "https://example.com/r?o={{주문번호}}&s=1"), ("2점", "https://example.com/r?o={{주문번호}}&s=2"), ("3점", "https://example.com/r?o={{주문번호}}&s=3"),
          ("4점", "https://example.com/r?o={{주문번호}}&s=4"), ("5점", "https://example.com/r?o={{주문번호}}&s=5"), low="아쉬워요", high="마음에 들어요")
m.note("칼자국이 깊어지면 고운 사포로 결 방향으로 문지른 뒤 식용 오일을 얇게 발라 하루 말리세요. 한 달에 한 번이면 충분합니다.", "good", "오래 쓰는 법")
m.text("불편한 점이 있으면 후기 대신 이 메일에 바로 답장해 주세요. 교환이나 수리를 도와드리겠습니다.")
m.footer("다온스토어 고객센터 02-000-0000", why="상품을 받으신 분께 한 번만 보냅니다.")
m.save(from_="다온스토어 <hello@example.com>", to=[{"email": "kim@example.com", "이름": "김민수", "주문번호": "D-10482"}, {"email": "lee@example.com", "이름": "이서연", "주문번호": "D-10491"}])
