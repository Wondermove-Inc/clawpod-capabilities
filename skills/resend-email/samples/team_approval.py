"""결재 요청. 무엇을 승인하는지, 얼마, 왜, 언제까지, 안 하면. 읽는 데 20초. 다른 데: 구매, 휴가, 채용, 외주, 예외 승인."""
from mailkit import Mail

m = Mail("clean", sender="구매 요청", brand="#1f5fbf",
         subject="[결재 요청] 창고 지게차 임차 월 1,280,000원, 1월 6일(수)까지", preheader="지금 장비 수리비가 임차료보다 비쌉니다. 계약 12개월")
m.title("창고 지게차 한 대를\n임차하려고 합니다", label="결재 번호 A-2026-0912, 물류팀 정태윤")
m.amount("월 1,280,000원", "12개월, 모두 15,360,000원", "물류팀 장비 예산 안 (남은 예산 21,000,000원)")
m.facts([("이유", "지금 장비가 11월부터 네 번 멈췄고 수리비가 월평균 1,410,000원입니다."), ("견적", "세 곳 비교, 가장 싼 곳은 정비가 별도라 두 번째로 싼 곳을 골랐습니다."), ("하지 않으면", "설 물량(1월 셋째 주부터)에 하역이 하루 3시간 늦어집니다.")])
m.button("승인하기", "https://example.com/approve/A-2026-0912", ("의견 보내기", "https://example.com/approve/A-2026-0912/comment"))
m.text("**1월 6일(수)**까지 승인되면 1월 18일부터 쓸 수 있습니다. [견적 비교표](https://example.com/files/forklift.xlsx)")
m.footer("물류팀 정태윤, 내선 2107")
m.save(from_="정태윤 (물류팀) <taeyun@example.com>", to="director@example.com")
