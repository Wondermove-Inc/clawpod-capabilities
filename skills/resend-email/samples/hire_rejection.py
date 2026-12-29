"""불합격. 짧고 분명하게, 결과를 첫 문단에. 빈말 대신 서류를 어떻게 하는지. 다른 데: 공모 탈락, 제안 거절, 대출·입점 심사."""
from mailkit import Mail

m = Mail("plain",
         subject="[페이노트] 프런트엔드 개발자 서류 결과를 알려 드립니다", preheader="이번에는 함께하지 못하게 되었습니다")
m.text("{{이름}} 님, 안녕하세요. 페이노트 채용 담당 이수빈입니다.",
       "이번 프런트엔드 개발자 자리에는 함께하지 못하게 되었습니다. 한 명을 뽑는 자리에 214분이 지원하셨고, 결제 화면을 직접 만들어 본 분들을 먼저 모시기로 했습니다.",
       "시간을 들여 지원해 주신 것에 감사드립니다. 비슷한 자리가 열릴 때 연락받고 싶으시면 [여기를 눌러 주세요](https://example.com/keep/{{지원번호}}). 누르지 않으시면 지원 서류는 6월 28일에 지웁니다. 보내 주신 원본 서류는 그 전까지 답장으로 요청하시면 돌려드립니다.")
m.person("이수빈", "페이노트 채용 담당", "[jobs@example.com](mailto:jobs@example.com)")
m.save(from_="이수빈 (페이노트 채용) <jobs@example.com>", recipientsFile="/workspace/out/applicants.csv")
