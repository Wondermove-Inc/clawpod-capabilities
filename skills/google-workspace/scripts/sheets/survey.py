"""설문 집계: 응답(Forms가 쌓는 모양 그대로)에서 평균, 분포, 부서 비교, 의견을 뽑는다. python3 survey.py <출력 폴더>. 가상의 회사."""
import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), "/workspace/skills/google-workspace/scripts"]
from gsheets import *

Q = ["회의가 필요한 만큼만 열린다", "맡은 일의 우선순위가 분명하다", "일할 때 필요한 정보를 쉽게 찾는다", "의견을 편하게 말할 수 있다", "지금 회사를 지인에게 권하겠다"]
TEAM = ["고객지원", "마케팅", "영업", "물류", "경영지원"]
BIAS = {"고객지원": (-1, 0, -1, 1, 0), "마케팅": (-1, 0, 0, 1, 1), "영업": (0, 1, -1, 0, 0), "물류": (1, 0, -1, -1, 0), "경영지원": (0, 1, 0, 0, 0)}
MID = (3, 4, 3, 4, 4)
SAY = {3: "재고 자료가 폴더마다 달라 매번 물어봐야 합니다", 11: "주간 회의를 두 팀이 같이 하면 시간이 절반으로 줄 것 같습니다", 17: "교육 자료를 신입이 찾기 어렵습니다", 24: "점심 직후 회의는 피하면 좋겠습니다", 32: "결정된 내용을 한곳에 모아 주세요",
       40: "팀장님이 의견을 끝까지 들어 줘서 좋습니다", 47: "급한 일이 겹칠 때 무엇부터 할지 정해 주면 좋겠습니다", 53: "물류 화면에서 주문 정보를 바로 보고 싶습니다"}
rows = [[dt.date(2026, 12, 7 + i % 9), TEAM[i % 5]] + [max(1, min(5, MID[q] + BIAS[TEAM[i % 5]][q] + ((i * 7 + q * 3) % 5 in (0,)) - ((i * 3 + q) % 7 in (2,)))) for q in range(5)] + [SAY.get(i, "")] for i in range(64)]
NQ, NT = len(Q), len(TEAM)
SAY_COL, WIDE = col(2 + NQ), max(9, NT + 4)
END = col(1 + WIDE)                    # 요약의 마지막 열
Q1 = 7 + NQ                           # 문항별 점수의 마지막 행
C0 = Q1 + 2; T0 = C0 + 14; T1 = T0 + NQ - 1; W0 = T1 + 3   # 차트, 부서별 평균, 의견이 시작하는 행
b = Book("조직 문화 설문 집계", theme="cobalt")
s = b.sheet("요약", cols=[24, 270] + [84] * WIDE + [24], rows=W0 + 20)
g = b.sheet("응답", cols=[110, 100] + [130] * NQ + [380], rows=1000, freeze=4)
c = b.sheet("계산", cols=[240] + [80] * 5, rows=20, hidden=True)
g.title("응답", "Google Forms의 응답 시트를 여기에 붙여 넣거나, 이 시트를 Forms에 연결합니다. 점수: 1 전혀 아니다 ~ 5 매우 그렇다", at="A1")
g.grid("A4", ["날짜", "부서", *Q, "하고 싶은 말"], rows, fmt=[MD], align="cl" + "c" * NQ + "l")
X = lambda k: f"응답!${k}$5:${k}$1000"
s.title("조직 문화 설문 결과", f'="응답 "&COUNTA({X("B")})&"명 · "&TEXT(MIN({X("A")}),"yyyy. m. d.")&" ~ "&TEXT(MAX({X("A")}),"m. d.")&" · 5점 만점"')
s.put("B4", '="가장 약한 곳은 \'"&INDEX(B8:B' + str(Q1) + ',MATCH(MIN(C8:C' + str(Q1) + '),C8:C' + str(Q1) + ',0))&"\'("&TEXT(MIN(C8:C' + str(Q1) + '),"0.0")&"점)입니다"', bold=True, size=13).fmt(f"B4:{END}4", bg="soft")
s.height(3, 12); s.height(4, 48); s.height(5, 14)
s.section("B6", "문항별 점수", "긍정 = 4점과 5점", end=END)
s.put("B7", [["문항", "평균", "긍정", "부정", "평균 비교", "", "", "응답"]], size=9, bold=True, color="muted").fmt("C7:E7", align="r").fmt("I7", align="r")
for i in range(NQ):
    r, k = 8 + i, X(col(2 + i))
    s.put(f"B{r}", [[f"=응답!{col(2 + i)}4", f"=IFERROR(AVERAGE({k}),0)", f'=IFERROR(COUNTIF({k},">=4")/COUNT({k}),0)', f'=IFERROR(COUNTIF({k},"<=2")/COUNT({k}),0)', "=" + spark(f"C{r}", "bar", b.t["accent"], max=5), None, None, f"=COUNT({k})"]]).fmt(f"F{r}:H{r}", merge=True)
s.fmt(f"B8:B{Q1}", bold=True).fmt(f"C8:C{Q1}", num="0.0", bold=True, align="r").fmt(f"D8:E{Q1}", num=PCT, align="r").fmt(f"I8:I{Q1}", num='0"명"', align="r").line(f"B8:{END}{Q1}", inner=1, bottom=1).rule(f"B8:C{Q1}", f"=$C8=MIN($C$8:$C${Q1})", color="#A8261D", bold=True)
s.height(Q1 + 1, 14)
c.put("A1", [["문항", "1점", "2점", "3점", "4점", "5점"]] + [[f"=응답!{col(2 + i)}4"] + [f"=COUNTIF({X(col(2 + i))},{p})" for p in range(1, 6)] for i in range(NQ)])
s.chart(f"B{C0}", "BAR", "점수 분포", f"계산!A1:A{NQ + 1}", [(f"계산!{col(p)}1:{col(p)}{NQ + 1}", h) for p, h in zip(range(1, 6), ("#C0563F", "#E5B5A5", "#DADFE6", "#8DB0E3", "accent"))], size=(264 + 84 * WIDE, 290), stacked=True, percent=True)
s.section(f"B{T0 - 2}", "부서별 평균", "전체 평균보다 0.5점 넘게 낮으면 붉게, 높으면 푸르게", end=END)
ALL, HIGH = col(2 + NT), col(1 + NT)   # 전체 열과 마지막 부서 열
s.put(f"B{T0 - 1}", [["문항", *TEAM, "전체", "가장 높은 부서", "", "가장 낮은 부서"][:WIDE + 1]], size=9, bold=True, color="muted").fmt(f"C{T0 - 1}:{ALL}{T0 - 1}", align="r")
names = f"$C${T0 - 1}:${HIGH}${T0 - 1}"
for i in range(NQ):
    r, k = T0 + i, X(col(2 + i))
    at = f"C{r}:{HIGH}{r}"
    s.put(f"B{r}", [[f"=B{8 + i}"] + [f'=IFERROR(AVERAGEIF({X("B")},{col(2 + j)}${T0 - 1},{k}),"")' for j in range(NT)] + [f"=C{8 + i}"] + [f'=IFERROR(INDEX({names},MATCH(MAX({at}),{at},0)),"")', None, f'=IFERROR(INDEX({names},MATCH(MIN({at}),{at},0)),"")'][:WIDE - NT - 1]])
s.fmt(f"B{T0}:B{T1}", bold=True).fmt(f"C{T0}:{ALL}{T1}", num="0.0", align="r").fmt(f"{ALL}{T0}:{ALL}{T1}", bold=True).line(f"B{T0}:{END}{T1}", inner=1, bottom=1)
for sign, bg, ink in (("<", "#FBE7E5", "#A8261D"), (">", "#E6EEFA", "#1F5FBF")): s.rule(f"C{T0}:{HIGH}{T1}", f'=AND(C{T0}<>"",C{T0}{sign}${ALL}{T0}{"-" if sign == "<" else "+"}0.5)', bg=bg, color=ink, bold=True)
s.height(T1 + 1, 14)
s.section(f"B{W0 - 1}", "하고 싶은 말", "최근 6개, 부서", end=END)
said = f'{X(SAY_COL)}<>""'
for src, at, none in ((SAY_COL, "B", "의견이 없습니다"), ("B", END, "")):
    s.put(f"{at}{W0}", f'=IFERROR(ARRAY_CONSTRAIN(SORT(FILTER({X(src)},{said}),FILTER({X("A")},{said}),FALSE),6,1),"{none}")')
s.fmt(f"{END}{W0}:{END}{W0 + 5}", align="r", color="muted", size=9).line(f"B{W0}:{END}{W0 + 5}", inner=1, bottom=1)
b.save(outdir(), "survey")
