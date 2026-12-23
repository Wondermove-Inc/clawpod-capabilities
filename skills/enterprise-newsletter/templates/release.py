"""제품 업데이트·릴리스 소식: 제일 큰 변화 하나를 화면으로, 나머지는 꼬리표 붙은 목록으로, 알려진 문제도 적는다. (가상의 현장 일지 앱 예시)"""
from kit import Mail

m = Mail("product",
         subject="하루기록 3.4: 사진 한 장이면 작업일지가 됩니다",
         preheader="인터넷이 끊겨도 쓸 수 있고, 결재는 한 번에. 12월 28일부터 차례로 열립니다.")

m.masthead("하루기록", date="3.4 업데이트")
m.hero("사진을 찍으면\n작업일지가 채워집니다", image="art/photo-to-log.svg", alt="공사 현장 사진이 공종·인원·장비·날씨가 적힌 작업일지로 바뀌는 화면", layout="inset", kicker="새 기능",
       text="현장 사진에서 공종, 인원, 장비를 읽어 일지 칸에 넣습니다. 맞는지 보고 ‘맞아요’만 누르세요. 시험에 참여한 현장 23곳에서 일지 쓰는 시간이 하루 18분에서 7분으로 줄었습니다.",
       button=("2분 사용법 보기", "https://harurok.example/34"))

m.section("함께 달라진 것")
m.stories([
    dict(title="인터넷이 끊겨도 씁니다", text="지하나 산속에서도 그대로 쓰세요. 신호가 잡히면 저절로 올라갑니다."),
    dict(title="밀린 결재를 한 번에", text="소장님 화면에서 여러 날짜를 골라 한꺼번에 승인합니다."),
])

m.section("고친 것과 아직 남은 것")
m.dates([
    ("고침", "아이폰에서 사진이 옆으로 눕던 문제"),
    ("고침", "공종 이름이 40자를 넘으면 저장되지 않던 문제"),
    ("고침", "엑셀로 받을 때 비 오는 날 표시가 빠지던 문제"),
    ("남음", "안드로이드 11 이하에서는 사진 인식이 10초 넘게 걸립니다", "1월 업데이트에서 고칩니다. 그때까지는 와이파이에서 써 주세요."),
], style="tag", hl=[3])

with m.on("tint"):
    m.section("언제 쓸 수 있나요")
    m.facts([("12월 28일", "본사 관리자 계정"), ("1월 4일", "모든 현장 계정"), ("요금", "지금 요금제 그대로입니다")])

m.poll("사진 인식, 얼마나 맞던가요?", [("거의 다 맞아요", "https://harurok.example/s?a=3"), ("반쯤 맞아요", "https://harurok.example/s?a=2"), ("많이 틀려요", "https://harurok.example/s?a=1")])

m.footer("하루기록", ["도움말: help@harurok.example · 평일 9~18시 02-000-0000"], links=[("전체 변경 내역", "https://harurok.example/log")], unsubscribe="https://harurok.example/unsubscribe", why="하루기록 관리자 계정으로 보내는 업데이트 안내입니다.")
m.save()
