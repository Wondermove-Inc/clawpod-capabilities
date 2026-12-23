"""고객 뉴스레터(브랜드·매장): 제철 물건 하나를 크게, 그다음 살 것과 쓸모 있는 이야기 하나. 광고 메일이다. (가상의 귤 농장 예시)"""
from kit import Mail

m = Mail("market",
         subject="(광고) 못생긴 귤이 먼저 달아집니다",
         preheader="한라봉 첫 수확, 12월 30일까지 주문하면 새해 첫 주에 도착해요.")

m.masthead("돌담귤밭", tagline="제주 남원, 3대째 귤 농사", date="12월 넷째 주")
m.hero("못생긴 귤이\n먼저 달아집니다", image="photos/hallabong.jpg", ratio="5:4", alt="꼭지가 볼록 솟은 한라봉이 상자에 가득 담긴 모습",
       text="꼭지가 볼록하고 껍질이 울퉁불퉁할수록 볕을 오래 받은 한라봉이에요. 올해 첫 상자를 이번 주에 땄습니다. 3kg 한 상자(8~11과) 38,000원.",
       button=("한라봉 3kg 주문하기", "https://doldam.example/hallabong"))

m.section("같이 담으면 좋은 것")
m.products([
    ("조생 감귤 5kg", "24,000원", "껍질이 얇은 지금이 제일 맛있어요.", "photos/clementine.jpg", "https://doldam.example/josaeng"),
    ("바구니 선물", "46,000원", "감귤과 한라봉을 반씩, 손편지를 넣어 드려요.", "photos/basket.jpg", "https://doldam.example/gift"),
])

with m.on("deep"):
    m.section("언제 무엇이 맛있을까", "진한 칸이 가장 맛있는 때예요.")
    m.strip(["10월", "11월", "12월", "1월", "2월", "3월", "4월"], [
        ("조생 감귤", [1, 2, 2, 1, 0, 0, 0]),
        ("한라봉", [0, 0, 1, 2, 2, 1, 0]),
        ("레드향", [0, 0, 0, 2, 2, 0, 0]),
        ("천혜향", [0, 0, 0, 0, 2, 2, 1]),
    ])

m.side("귤이 시다면 주물러 보세요", """따뜻한 손으로 귤을 굴리면 신맛이 조금 누그러져요. 냉장고보다 바람 드는 베란다가 좋아요.

상자째 받으셨다면 맨 아래 귤부터 드세요. 눌린 귤이 먼저 상합니다.""",
       image="photos/tangerine-tree.jpg", alt="나무에 달린 잘 익은 귤 두 알", ratio="1:1", share=.42)

with m.on("tint"):
    m.dates([("12. 30.", "올해 마지막 주문 마감", "낮 12시까지 주문하면 1월 2일에 보내요."), ("1. 1.", "귤밭도 하루 쉽니다")], style="big")

m.footer("돌담귤밭", ["제주 서귀포시 남원읍 돌담길 00 · 전화 064-000-0000 · hello@doldam.example"], links=[("주문 확인", "https://doldam.example/orders")],
         unsubscribe="hello@doldam.example", why="소식 받기에 동의하신 분께 2주에 한 번 보내는 광고 메일입니다.")
m.save()
