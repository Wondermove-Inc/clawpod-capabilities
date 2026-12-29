"""설문 부탁. 한 번 누르면 첫 답이 들어가게, 걸리는 시간과 마감. 다른 데: 고객 추천 지수, 교육 만족도, 임직원 조사."""
from mailkit import Mail

m = Mail("clean", sender="페이노트", brand="#0b7285",
         subject="페이노트를 동료에게 권하시겠어요? 질문 하나입니다", preheader="0에서 10까지 하나만 눌러 주세요")
m.title("페이노트를 동료에게\n권하시겠어요?")
m.text("{{이름|고객}}님, 지난 석 달 동안 쓰시면서 느낀 대로 눌러 주세요. 누르면 바로 저장됩니다.")
m.choices(*[(n, f"https://example.com/nps?u={{{{회원번호}}}}&s={n}") for n in range(11)], low="권하지 않겠다", high="꼭 권하겠다")
m.text("지난번에는 412분이 답해 주셨고, 가장 많았던 '엑셀 내려받기가 느리다'는 11월에 고쳤습니다. 이번 결과도 2월 안에 알려 드리겠습니다.")
m.footer("페이노트 제품팀 [product@example.com](mailto:product@example.com)", why="석 달 넘게 쓰신 분께 1년에 두 번 보냅니다. 1월 15일(금)까지 받습니다.", unsubscribe="https://example.com/survey-off?u={{회원번호}}")
m.save(from_="페이노트 제품팀 <product@example.com>", recipientsFile="/workspace/out/users.csv")
