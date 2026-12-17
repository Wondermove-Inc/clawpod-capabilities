---
name: "hwp-desktop"
description: "Use when the user wants an HWP or HWPX (Hancom) document opened, created, edited, saved, or converted to PDF or images. For OCR of scans use clawpod-ocr."
---

# HWP Desktop

HWP·HWPX 문서를 만들고 고치고 PDF·PNG·텍스트로 바꾼다. 기본은 창 없이 하는 헤드리스 경로다. HOP 데스크톱 앱(Compute `computer` 도구)은 HWP 바이너리(.hwp)로 저장하거나 헤드리스 API에 없는 편집을 할 때만 쓴다. HOP을 한컴 공식 제품으로 표현하지 않는다. 경로는 이 스킬 디렉터리 기준이다.

| 할 일 | 경로 |
|---|---|
| HWP/HWPX 미리보기·PDF·PNG·텍스트 | `python3 scripts/render.py in.hwpx out/` (rhwp-python) |
| HWP → HWPX 변환 | `render.py`가 `out/<이름>.hwpx`도 쓴다 |
| 새 HWPX 문서 | `templates/report.hwpx` + python-hwpx. 보고서는 `scripts/example_report.py`, 공문은 `scripts/example_gongmun.py`를 복사해 내용만 바꾼다 |
| 기존 HWPX 편집 | python-hwpx `HwpxDocument.open(path)` |
| .hwp로 저장, 헤드리스로 안 되는 편집 | HOP GUI: [references/hop-gui.md](references/hop-gui.md) |
| 스캔·사진 글자 인식 | `clawpod-ocr` |

## 설치 (세션마다, 있으면 건너뜀)

```bash
python3 -c "import hwpx" 2>/dev/null || pip install -q python-hwpx
pip show -q rhwp-python 2>/dev/null || pip install -q rhwp-python
```

`render.py`는 rhwp가 요구하는 FreeType을 알아서 맞춘다. rhwp를 직접 부를 때는 명령 앞에 `LD_PRELOAD=$(ldconfig -p | awk '/libfreetype.so.6 /{print $NF; exit}')`를 붙인다(없으면 `undefined symbol: FT_Palette_Data_Get`). rhwp 패키지 안의 `rhwp_python.libs/libfreetype*`를 preload하면 셸 명령이 모두 깨지니 쓰지 않는다.

## 순서

1. 원본은 그대로 두고 새 출력 경로에 쓴다(사용자가 덮어쓰기를 요청한 경우만 예외).
2. 새 문서는 템플릿 스타일(제목, 개요 1·2, 개조식 1·2·3, 표 머리글·본문·숫자, 캡션; 공문은 기관명, 수신, 공문 제목)로 쓰고 문단마다 글꼴·크기를 박지 않는다. 내용은 [references/korean-document-style.md](references/korean-document-style.md)를 따른다.
3. `python3 scripts/render.py out.hwpx review/`로 렌더하고, 납품할 PDF도 `pdftoppm -png -r 80 review/<이름>.pdf review/<이름>-pdf`로 그려 `review/<이름>-N.png`와 `review/<이름>-pdf-N.png`를 모두 열어 본다(아래 확인).
4. 고칠 것이 있으면 생성 스크립트를 고쳐 다시 만든다. .hwp로 내야 하면 HWPX를 HOP에서 열어 HWP로 저장하고, 저장본을 다시 `render.py`로 렌더해 본다.
5. 납품: .hwpx(또는 .hwp)와 `render.py`가 만든 PDF. Room 업로드가 원본 .hwp를 HTTP 415로 거부하면 .hwp 하나만 든 ZIP으로 보내고 PDF는 그대로 보낸다.

## 확인 (렌더해서 본다)

- 빈 네모(tofu)·사라진 글자·겹친 글자가 없고, 표와 글이 쪽 밖으로 넘치지 않는다. 본문 10pt 이상, 숫자에 단위·출처·기준 기간이 있다.
- 줄바꿈: 템플릿 스타일의 문단 모양은 어절 단위(`header.xml`의 `breakNonLatinWord="KEEP_WORD"`)다. rhwp PNG는 이 설정과 상관없이 단어 중간에서 끊기도 하는데, 미리보기의 한계이니 수동 줄바꿈이나 공백을 넣지 않는다. 본문용 스타일은 모두 이 값이고, 머리말·차례·쪽 번호 같은 기본 스타일만 `BREAK_WORD`다.
- `pdffonts review/<이름>.pdf`로 한국어 폰트가 임베드됐는지 본다. rhwp PDF는 이 기계에 없는 글꼴(맑은 고딕 등)의 글자를 빼먹으므로, `render.py`는 HWPX의 PDF를 그 글꼴만 Noto CJK KR로 바꾼 사본에서 만든다. 납품 HWPX의 글꼴 지정은 그대로다. PNG는 rhwp가 글꼴을 대체해 그린다.
- .hwp 입력은 PDF와 PNG를 비교한다. PNG에 있는 글자가 PDF에 없으면 `render.py`가 쓴 `.hwpx` 사본으로 다시 돌리거나(번호·배치가 조금 달라질 수 있다) HOP에서 PDF로 내보낸다.

## python-hwpx 요점

- `d = HwpxDocument.open("templates/report.hwpx")`, 첫 문단이 제목이다: `d.paragraphs[0].text = "…"`.
- `d.add_heading("요약", level=1)`은 "1. 요약"처럼 자동 번호를 단다. 글머리는 `d.add_paragraph("□ …", style="개조식 1")`(○는 2, -는 3).
- 표: `d.add_table(rows, cols, header_rows=1, treat_as_char=False, height=rows * 2000, in_margins=CellMargins(...))`, `set_column_widths([...])`, `set_shading("A1:F1", color="#DCE6F1")`. 셀 문단에 스타일을 거는 법은 `example_report.py`의 `table()`.
- 스타일 바꾸기: `d.styles.set_style_format("바탕글", size=11, font="맑은 고딕", line_spacing=160)`. 새 모양은 `styles.ensure_run`·`ensure_paragraph_format`·`ensure_style`, 글꼴 일괄 교체는 `styles.replace_font(a, b)`. 템플릿 다시 만들기: `python3 scripts/make_template.py templates/report.hwpx`.
- 그 밖의 API(찾아 바꾸기, 머리말, 그림, 각주 등)는 `python3 -c "from hwpx import HwpxDocument; help(HwpxDocument)"`.

라이선스: [THIRD_PARTY.md](THIRD_PARTY.md).
