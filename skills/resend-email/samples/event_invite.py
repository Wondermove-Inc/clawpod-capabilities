"""행사 초대. 왜 올 만한지, 언제 어디, 참석 버튼. 다른 데: 설명회, 개업, 전시, 세미나, 기념식."""
from mailkit import Mail

m = Mail("bold", sender="페이노트", brand="#3b2fb5",
         subject="1월 21일(목) 저녁, 월말 청구를 하루에 끝낸 세 회사의 이야기", preheader="성수동, 60석, 참가비 없음")
m.title("월말 청구를\n하루에 끝낸 회사들", label="사용자 모임, 1월 21일(목) 저녁 7시", sub="운수, 도매, 병원의 총무 담당자가 실제 화면을 열고 보여 드립니다.")
m.text("{{이름|고객}}님을 초대합니다.")
m.event("페이노트 사용자 모임", "2027-01-21 19:00", "2027-01-21 21:00", "성수 이음홀 2층", "서울시 성동구 연무장길 00", url="https://example.com/meetup")
m.timeline([("19:00", "**한결여객**: 거래처 140곳, 이틀에서 두 시간으로"), ("19:30", "**다온도매**: 미수금을 절반으로 줄인 문자 한 통"), ("20:00", "**푸른내과**: 보험 청구와 섞지 않는 법"), ("20:30", "샌드위치와 이야기")], title="순서")
m.button("참석 신청", "https://example.com/meetup?m={{회원번호}}")
m.text("1월 18일(월)까지 받고, 자리가 차면 먼저 닫습니다. 못 오시는 분께는 영상을 보내 드립니다.")
m.footer("페이노트 사용자 모임 담당 서지안 02-000-0000", "서울시 성동구 아차산로 00", why="행사 소식 받기에 동의하신 분께 보냅니다.", unsubscribe="mailto:events@example.com?subject=unsubscribe")
m.save(from_="페이노트 사용자 모임 <events@example.com>", recipientsFile="/workspace/out/members.csv")
