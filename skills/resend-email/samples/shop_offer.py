"""할인 안내(광고). (광고) 표시, 보낸 곳의 주소와 전화, 수신 거부까지 갖춘 것. 다른 데: 재입고, 회원 혜택, 시즌 상품."""
from mailkit import Mail

m = Mail("bold", sender="다온스토어", brand="#0f6b5c", ad=True,
         subject="겨울 주방용품 30%, 1월 4일 밤까지", preheader="회원 쿠폰 DAON30, 도마와 앞치마 42종")
m.title("겨울 주방용품\n30% 할인", label="1월 4일(월) 밤 12시까지", sub="도마, 앞치마, 무쇠 냄비까지 42종")
m.code("DAON30", "결제할 때 넣으세요. 다른 쿠폰과 함께 쓸 수 없습니다")
m.items([("참나무 도마 중형", "가장 많이 찾는 크기", "36,000원 → **25,200원**"), ("리넨 앞치마", "네이비, 오트밀", "42,000원 → **29,400원**"), ("무쇠 냄비 22cm", "인덕션 가능", "98,000원 → **68,600원**")])
m.button("할인 상품 모두 보기", "https://example.com/winter")
m.footer("다온스토어 (대표 이지현)", "서울시 마포구 월드컵로 00, 02-000-0000, news@example.com", why="광고 메일 받기에 동의하신 분께 보냅니다.", unsubscribe="https://example.com/unsubscribe?u={{수신거부번호}}")
m.save(from_="다온스토어 <news@example.com>", recipientsFile="/workspace/out/members.csv")
