# Korean Word documents

Start from `scripts/examples/report_ko.js`: it sets the house style below (Normal 10.5pt / 1.5 lines, Title, Heading 1–2 with keep-with-next, Caption, Source), 개조식 bullets (□ ○ -), a table helper (header row repeats, rows don't split, text left / numbers right, column widths checked against the A4 text width), a cover, a "목차" TOC and a page-number footer. Replace the content block; keep the helpers.

## 한국어 문서 기본값
- 납품 폰트는 맑은 고딕(Malgun Gothic) 한 가지로 제목·본문·숫자를 통일한다. 한글에 영문 전용·고정폭 폰트를 쓰지 않는다.
- 미리보기 환경에 맑은 고딕이 없으면 렌더러가 몰래 다른 폰트로 바꾼다. 미리보기용 사본에서만 폰트를 Noto Sans CJK KR로 바꿔 렌더하고, 납품 파일의 폰트 지정은 그대로 둔다. `pdffonts`로 실제 쓰인 폰트를 확인한다.
- 용지는 A4(210×297mm), 여백 20mm 안팎에서 시작한다. 넓은 표가 있는 구역만 가로로 돌린다.
- 금액 표시 형식: 원 단위 `#,##0`. 단위는 표 위 "(단위: 백만원)"이나 머리글에 한 번만 쓰고 셀에는 숫자만 둔다. 숫자는 오른쪽, 텍스트는 왼쪽 정렬.
- 날짜 표기는 문서 안에서 하나로 통일한다(2026. 12. 17. 또는 2026-12-17).
- 개조식: □ 1단계, ○ 2단계, - 3단계. "~함/~임"으로 끝내고 한 항목은 두 줄 이내로 쓴다.
- 결론을 첫 문단에 쓰고, 숫자에는 출처와 기준 기간을 붙인다. 제목은 주장형으로("문의는 늘었지만 대기시간은 줄었다"), 예상치·추정치는 그렇다고 표시한다.
- 제목·표 제목·캡션은 다음 문단과 같은 쪽에 둔다("다음 문단과 함께", docx-js `keepNext: true`). 쪽을 넘는 표는 머리글 행을 반복한다(`tableHeader: true`).
- 본문 줄 간격은 1.5줄 안팎(`spacing.line: 360`)에서 시작하고, 본문은 10pt 이상으로 쓴다.
- 확인: PDF·PNG로 렌더해 모든 쪽을 직접 본다. 한글이 빈 네모(tofu)·물음표로 나오거나, 다른 폰트로 바뀌었거나, 굵게가 사라졌으면 그 렌더 경로를 바꿔(폰트를 바꾼 미리보기 사본 등) 다시 본다.

## Font-swapped preview copy

```bash
rm -rf pv preview.docx && mkdir pv && (cd pv && unzip -q ../report.docx \
  && sed -i 's/Malgun Gothic/Noto Sans CJK KR/g; s/맑은 고딕/Noto Sans CJK KR/g' word/*.xml && zip -qXr ../preview.docx .)
wordcraft-cli convert preview.docx preview.pdf --strict && pdffonts preview.pdf   # expect NotoSansCJKkr Regular and Bold
pdftoppm -png -r 80 preview.pdf page
```

Judge layout, bold and fit on the preview; deliver `report.docx` unchanged.

## Line breaking

The WordCraft preview may break inside a Korean word (e.g. "늘었/다") whatever the paragraph settings. If every other check passes, treat that as the previewer's wrapping, not the file's: don't insert manual breaks or spaces to fix it, and leave `wordWrap` unset.
