"""신제품·출시 안내: 물건 하나만 무대에 올린다. 장면 → 왜 다른가 하나 → 제원 → 사는 방법. (가상의 조명 브랜드 예시)"""
from kit import Mail

m = Mail("stage",
         subject="저녁이 되면 스스로 어두워지는 등",
         preheader="‘저녁등’을 오늘 공개합니다. 1월 11일까지 먼저 주문하면 159,000원.")

with m.on("deep"):
    m.masthead("온빛", tagline="밤을 위한 조명")
    m.hero("저녁이 되면\n스스로 어두워집니다", image="art/lamp.svg", alt="어두운 방, 책과 찻잔이 놓인 탁자 위에서 노란빛을 내는 ‘저녁등’", layout="bottom",
           text="새 스탠드 ‘저녁등’은 해가 진 뒤부터 잠들 때까지, 빛의 색과 밝기를 천천히 바꿉니다. 스위치를 찾을 일이 없습니다.")

m.section("한 시간마다, 조금씩 촛불에 가깝게")
hours = [("18시", "#fff1dc", "4000K"), ("19시", "#ffe6c0", ""), ("20시", "#ffd79f", "3000K"), ("21시", "#fdc47f", ""), ("22시", "#f3a85e", "2200K"), ("23시", "#d98446", ""), ("24시", "#a95c33", "1800K")]
cells = "".join(f'<td bgcolor="{c}" height="92" valign="bottom" align="center" style="background-color:{c};height:92px;padding:0 0 8px;font-family:sans-serif;font-size:12px;color:{"#2a2026" if i < 6 else "#ffffff"}">{k or "&nbsp;"}</td>' for i, (_, c, k) in enumerate(hours))
labels = "".join(f'<td align="center" class="s" style="padding:8px 0 0;font-family:sans-serif;font-size:13px;color:{m.p["sub"]}">{h}</td>' for h, _, _ in hours)
m.raw(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="table-layout:fixed"><tr>{cells}</tr><tr>{labels}</tr></table>',
      "18시 4000K, 20시 3000K, 22시 2200K, 24시 1800K")
m.text("낮의 흰빛은 몸에 아직 일할 시간이라고 말합니다. 저녁등은 밤 10시에 백열등보다 노란 2200K까지 내려가고, 자정에는 책 한 쪽을 읽을 만큼만 남깁니다.", align="center")

with m.on("tint"):
    m.section("숫자로 보면")
    m.facts([("밝기", "20~420루멘, 손잡이를 돌려 언제든 바꿀 수 있음"), ("빛의 색", "4000K → 1800K 자동"), ("크기", "높이 41cm, 갓 지름 23cm, 1.6kg"), ("전원", "USB-C, 전선 2m 포함"), ("보증", "3년. 전구만 따로 바꿀 수 있음")])

m.ask("159,000원, 1월 11일까지", "먼저 주문하는 기간이 지나면 189,000원입니다. 1월 19일부터 주문한 순서대로 보냅니다.", button=("저녁등 먼저 주문하기", "https://onbit.example/evening"))

m.footer("온빛", ["서울 성동구 불빛로 00 · 02-000-0000 · hi@onbit.example"], unsubscribe="hi@onbit.example", why="신제품 소식을 신청하신 분께 보냅니다.")
m.save()
