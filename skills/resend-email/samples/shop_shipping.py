"""배송 출발. 지금 어디쯤인지와 못 받을 때 할 일. 다른 데: 수리 진행, 심사 진행, 제작 진행."""
from mailkit import Mail

m = Mail("clean", sender="다온스토어", brand="#0f6b5c",
         subject="[다온스토어] 상품이 출발했습니다. 31일(목) 오후 도착 예정", preheader="운송장 5820-1140-3391, 공동현관 앞에 두어 달라고 전했습니다")
m.title("상품이 출발했습니다", label="주문 번호 D-10482")
m.progress(["주문 확인", "포장", "배송 중", "도착"], at=3)
m.facts([("도착 예정", "12월 31일(목) 14시~18시"), ("택배사", "한빛택배"), ("운송장 번호", "5820-1140-3391"), ("배송 요청", "공동현관 앞에 두어 주세요")])
m.button("배송 위치 보기", "https://example.com/track/582011403391", ("요청 사항 바꾸기", "https://example.com/orders/D-10482/request"))
m.note("도마는 나무 제품이라 받으시면 바로 상자에서 꺼내 바람이 통하는 곳에 두세요. 식기세척기는 피해 주세요.", "info", "받으신 뒤에")
m.footer("다온스토어 고객센터 02-000-0000 (평일 10:00~17:00)", why="주문하신 분께 보내는 안내입니다.")
m.save(from_="다온스토어 <order@example.com>", to="kim@example.com", replyTo="help@example.com")
