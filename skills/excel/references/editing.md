# 이미 있는 파일 고치기, PDF로 바꾸기

## 무엇으로 고칠까
같은 파일로 셀 하나를 고쳐 본 결과(ClawPod 이미지의 openpyxl·GridCraft):

| 파일에 든 것 | `xlkit.edit()` | `gridcraft-cli run … --out` | openpyxl 열기→저장 |
|---|---|---|---|
| 그림 | 유지 | 유지 | **사라짐**(경고 없음). `pip install pillow` 뒤에는 유지 |
| 도형·텍스트 상자 | 유지 | 유지 | **사라짐** |
| 그룹으로 묶은 도형 | 유지 | **사라짐**(경고가 나옴) | **사라짐** |
| 스파크라인 | 유지 | 유지 | **사라짐** |
| 차트 | 유지 | 유지 | 남지만 다시 쓰여 서식 일부를 잃을 수 있음 |
| 피벗, 메모, 목록 선택, 조건부 서식 | 유지 | 유지 | 유지(엑셀 2010 이후 확장 서식은 사라짐) |

- **값이나 수식 몇 칸**이면 `edit()`. 고친 시트의 그 칸과 계산 결과 말고는 파일이 그대로다. 표 아래에 새로 쓰는 칸은 바로 위 칸의 서식을 물려받고, 날짜는 날짜로 보인다.

```python
import sys; sys.path.insert(0, "<이 스킬>/scripts")
import datetime as dt
from xlkit import edit
edit("원본.xlsx", "수정본.xlsx", {"입력!C5": 1200000, "입력!C6": dt.date(2026, 12, 1), "요약!B3": "=SUM(입력!C5:C9)"})
```

- **행 삽입, 서식, 차트·표 추가**면 GridCraft. 경고 문구가 나오면 무엇이 빠졌는지 사용자에게 알린다.

```bash
gridcraft-cli info in.xlsx --json                      # 시트, 표, 차트, 이름
gridcraft-cli commands --search insertRows             # 명령과 매개변수 찾기
gridcraft-cli run --in in.xlsx --cmd 'sheet.activate={"sheet":"자료"}' --cmd 'home.insertRows={"rows":"8:9"}' --out out.xlsx
```

- 표(엑셀 [표])의 범위를 늘릴 때는 표 이름과 원래 머리글 행을 넣는다: `--cmd 'table.resize={"table":"실적","range":"B5:I780"}'`. 이름은 `info --json`에 나온다.
- openpyxl은 그림·도형·스파크라인이 없는 파일이거나 새 파일일 때. 확인: `unzip -l in.xlsx | grep -E "media|drawing"`.
- 행을 코드로 표 아래에 붙이면 수식(이름 범위)에는 들어가지만 표의 범위와 필터는 늘지 않는다: `table.resize`.
- 피벗은 자료를 고쳐도 저절로 바뀌지 않는다. GridCraft에서 `pivot.refresh`, 엑셀에서는 [모두 새로 고침].
- 파일의 방식을 따른다: 글꼴, 색, 이름, 수식 모양. 부탁받지 않은 칸은 건드리지 않는다. 원본은 남기고 새 이름으로 저장한다.

## 재계산
`python3 scripts/xlkit.py recalc file.xlsx`는 어떤 xlsx·xlsm에도 쓸 수 있다. GridCraft가 사본을 계산하고 결과 값만 원래 파일에 넣으므로 나머지가 바뀌지 않는다. 매크로 함수나 다른 파일을 쓰는 칸(`[1]시트!A1`)은 GridCraft가 계산하지 못하면 원래 값을 그대로 두고 어느 칸인지 알려 준다. 입력을 고쳤다면 그 칸은 엑셀에서 열어야 새 값이 된다.

## PDF
```bash
python3 scripts/xlsx_to_pdf.py book.xlsx book.pdf                              # 보이는 시트. 키트로 만든 파일이면 데이터·계산 시트는 빼고, 뺀 이름을 알려 준다
python3 scripts/xlsx_to_pdf.py book.xlsx book.pdf --all                        # 데이터·계산 시트까지
python3 scripts/xlsx_to_pdf.py book.xlsx 보고.pdf --sheet 요약 --sheet 매장별   # 고른 시트만
```
시트마다 정해 둔 인쇄 영역·방향·한 장 맞춤·바닥글을 따르고 조건부 서식·차트·스파크라인이 함께 나온다. 한글은 Noto Sans CJK KR로 문서에 넣어 어디서나 같고 검색·복사가 된다. `gridcraft-cli convert x.xlsx x.pdf`를 직접 쓰면 첫 시트만 나오고 한글이 네모로 찍힌다.
- `fonttools`와 `pypdf`를 처음 한 번 내려받는다. 인터넷이 안 되면 그렇다고 알리고, 조건부 색과 바닥글이 빠진 단순한 모양으로라도 만든다.
- 아이콘 집합 조건부 서식은 PDF에 나오지 않는다. 키트의 `status()`는 글자라서 나온다.
- 모양을 볼 때는 `--png`를 붙이고 `book-1.png`, `book-2.png` …를 읽는다.
