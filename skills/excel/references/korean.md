# Korean workbooks

Start from `scripts/example_kpi_ko.py` (2027 사업계획 KPI: 가정 → 월별 손익 → KPI 요약, combo chart). It was run, recalculated with GridCraft (0 error cells, `gridcraft-cli check` ok) and rendered as below. Copy its helpers (`width`, `a4_landscape`, `title`, `header`) rather than rewriting them.

## 한국어 문서 기본값
- 납품 폰트는 맑은 고딕(Malgun Gothic) 한 가지로 제목·본문·숫자를 통일한다. 한글에 영문 전용·고정폭 폰트를 쓰지 않는다. (openpyxl은 셀마다 `Font(name="Malgun Gothic")`를 준다.)
- 미리보기 환경에 맑은 고딕이 없으면 렌더러가 몰래 다른 폰트로 바꾼다. 미리보기는 모양 확인용이고, 납품 파일의 폰트 지정은 그대로 둔다. 실제 지정은 openpyxl로 확인한다: `{c.font.name for ws in wb for r in ws.iter_rows() for c in r if c.value is not None}`.
- 용지는 A4. 넓은 표는 가로 방향, 너비 1쪽 맞춤, 머리글 행 반복(예시의 `a4_landscape`).
- 금액 표시 형식: 원 단위 `#,##0`, 백만원 단위 `#,##0,,`(값은 원으로 저장). 단위는 표 위 "(단위: 백만원)"이나 머리글에 한 번만 쓰고 셀에는 숫자만 둔다. 숫자는 오른쪽, 텍스트는 왼쪽 정렬.
- 날짜 표기는 문서 안에서 하나로 통일한다(2026. 12. 17. 또는 2026-12-17).
- 결론(KPI 요약)을 첫 시트에 두고, 입력 숫자에는 출처와 기준 기간을 옆 열에 붙인다.
- 열 너비: 한글은 영문보다 글자당 약 2배 폭이 든다. 가장 긴 값의 글자 수 × 2 + 2에서 시작하고 머리글 행은 틀 고정한다(`ws.freeze_panes = "B4"`).
- 제목·주석처럼 옆 칸으로 넘치는 긴 글은 그 폭만큼 셀 병합한다. 병합하지 않으면 HTML 미리보기와 일부 뷰어가 잘라 보인다.
- 확인: 렌더해 모든 시트를 직접 본다(SKILL.md "Look at it"). 한글이 빈 네모(tofu)·물음표로 나오거나, 다른 폰트로 바뀌었거나, 열이 `###`로 잘렸으면 그 렌더 경로를 바꿔(시트 HTML → Chromium) 다시 본다. HTML 미리보기는 `###`를 쓰지 않는다: 열이 좁으면 숫자·글자가 칸 경계에서 잘리거나 옆 칸으로 넘쳐 보이니, 그것을 열 너비 부족으로 읽고 너비를 늘린다.

## Charts
- Combo for amount + rate: `BarChart` (columns) plus `LineChart` on a secondary axis (`line.y_axis.axId = 200`, `line.y_axis.crosses = "max"`, then `bar += line`).
- Axis number formats: `#,##0` (원), `#,##0,,` with axis title "백만원", `0%` for rates. Don't leave raw 1250000000 on an axis.
- One dark series colour plus one accent (`series.graphicalProperties.solidFill` / `.line.solidFill`); legend at the bottom (`chart.legend.position = "b"`).
- Put the chart's name in a merged cell above it and set `chart.title = None`; a built-in title crowds the plot and is drawn differently by every renderer.
- Set `axis.delete = False` on every axis: with openpyxl 3.1+ Excel is known to show charts without axes otherwise, and GridCraft draws the axes either way, so the preview won't tell you.
