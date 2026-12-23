"""사내 교육 7장: 글이 적고 큰 화면, 직접 해 보기. python3 training.py <출력 폴더> <created.json> [got.json]. 가상의 회사."""
import pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gslides import *

d = Deck("처음 쓰는 업무 보고", theme="wine", created=arg(2))
d.cover("신입 교육 2교시", "읽는 사람이 바로\n결정하는 보고", "50분, 직접 고쳐 보며 배웁니다", "경영지원팀  |  2027. 1. 5.", style="light", notes="노트북을 열어 두세요. 오늘은 듣는 시간보다 고쳐 쓰는 시간이 깁니다.")

p = d.page(bg="soft", notes="정답은 '그래서 어떻게 할까요'입니다. 두세 명에게 먼저 물어봅니다.")
p.text(M, 96, 640, "보고를 받은 사람이 가장 먼저 묻는 말", 15, True, "accent")
p.text(M, 130, 640, "“그래서 제가\n무엇을 정하면 되나요?”", 38, True, spacing=110)
p.text(M, 268, 600, "이 질문의 답을 첫 문장에 씁니다.", 16, color="muted")

p = d.slide("같은 내용도 순서만 바꾸면 결정이 빨라집니다", "고치기 전과 후", notes="왼쪽을 10초 보여 주고 무엇을 요청하는지 묻습니다. 그다음 오른쪽을 봅니다.")
for x, head, body, tone in ((M, "고치기 전", "11월부터 원지 가격이 올라 공급사에서 단가 인상을 알려 왔습니다. 여러 공급사를 알아보았고 비교한 결과 장단점이 있었습니다. 검토 부탁드립니다.", "muted"),
                            (370, "고친 뒤", "**두 번째 공급사와 계약을 승인해 주세요.** 그대로 두면 내년 비용이 1억 800만 원 늘고, 나누면 3,600만 원에 그칩니다. 24일까지 정해 주시면 1월에 시작합니다.", "accent")):
    p.hline(x, TOP, 310, tone, 1.5)
    p.text(x, TOP + 12, 310, head, 13, True, tone)
    p.text(x, TOP + 42, 306, body, 15, spacing=125)
p.text(370, 300, 310, "요청 → 이유 → 숫자 → 기한", 14, True, "accent")

p = d.slide("첫 문단에는 네 가지만 넣습니다", "기억할 것", notes="네 칸을 외우게 하지 말고, 다음 실습에서 빈칸으로 쓰게 합니다.")
for i, (n, head, body) in enumerate((("1", "요청", "무엇을 정해\n달라는가"), ("2", "이유", "안 하면\n무슨 일이 생기나"), ("3", "숫자", "얼마가\n얼마로 바뀌나"), ("4", "기한", "언제까지\n필요한가"))):
    x = M + i * 163
    p.text(x, TOP + 6, 140, n, 48, True, "accent", spacing=100)
    p.hline(x, TOP + 88, 143, "ink", 1)
    p.text(x, TOP + 102, 143, head, 22, True)
    p.text(x, TOP + 142, 143, body, 14, color="muted", spacing=120)

p = d.slide("숫자 뒤에는 비교할 기준을 붙입니다", "숫자 쓰기", notes="'많이 늘었다'를 쓴 사람이 있으면 함께 고쳐 봅니다.")
p.table(M, TOP, 640, ["이렇게 쓰면", "묻게 되는 말", "이렇게 고칩니다"], [["문의가 많이 늘었습니다", "얼마나요?", "문의가 148건에서 212건으로 늘었습니다"], ["비용은 3,600만 원입니다", "비싼 건가요?", "그대로 둘 때의 3분의 1인 3,600만 원입니다"], ["만족도가 높습니다", "누가 답했나요?", "317명이 평균 4.6점(5점 만점)을 줬습니다"]], widths=[1.6, 1.1, 2.5], hi_col=2, row_h=58, size=13, bold_first=False)

p = d.slide("이제 직접 고쳐 봅시다", "실습 15분", notes="7분에 한 번, 12분에 한 번 남은 시간을 알려 줍니다. 두 조만 발표합니다.")
p.text(M, TOP, 300, "15분", 60, True, "accent", spacing=100)
p.points(M, 210, 270, [("준비물", "지난주에 쓴 보고 메일 한 통")], size=15)
p.table(360, TOP, 320, ["순서", "할 일", "시간"], [["1", "첫 문장을 요청으로 바꾸기", "3분"], ["2", "숫자에 비교 기준 붙이기", "5분"], ["3", "반으로 줄이기", "4분"], ["4", "옆 사람과 바꿔 읽기", "3분"]], widths=[.6, 2.8, .8], align="clr", row_h=48, size=13)

p = d.page(bg="ink", notes="설문 주소는 메일로 보냅니다. 다음 시간은 회의록 쓰기입니다.")
p.text(M, 96, 640, "오늘 하나만 기억한다면", 15, True, "line")
p.text(M, 132, 640, "첫 문장에\n요청을 쓴다", 48, True, "white", spacing=108)
p.text(M, 320, 640, "다음 시간: 결정과 할 일이 남는 회의록", 14, color="line")
d.save(outdir(), "training_deck", got=arg(3))
