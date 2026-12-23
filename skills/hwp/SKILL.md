---
name: "hwp"
description: "Use when the user wants an HWP or HWPX (Hancom) document opened, created, edited, saved, or converted to PDF or images. For OCR of scans use clawpod-ocr."
---

# HWP·HWPX(한글) 문서

| 할 일 | 방법 |
|---|---|
| **새 문서** 만들기 | 아래 키트: `scripts/kit/hwpkit.py` (표지, 결재란, 목차, 표, 예산, 일정, 차트, 공문, 보도자료, 신청서) |
| **받은 양식 채우기·고치기**, 내용 읽기 | `scripts/edit.py show` → `apply` ([아래](#받은-문서-읽기채우기고치기)) |
| **PDF·PNG·텍스트** | `node scripts/render.mjs 문서.hwpx out/` (.hwp도 된다) |
| **.hwp ↔ .hwpx** | `python3 scripts/edit.py convert 문서.hwpx 문서.hwp` (창 없이) |
| 화면으로 보면서 고치기 | HOP 편집기: [references/hop-gui.md](references/hop-gui.md) |
| 스캔·사진 글자 인식 | `clawpod-ocr` |

경로는 이 스킬 폴더 기준이다. 스크립트를 만들 때는 절대 경로를 쓴다. 예전 `skills/hwp-desktop` 폴더가 남아 있으면 쓰지 말고 이 스킬을 쓴다.

## 설치 직후

묻지 않고 바로 실행한다. HOP 편집기와 라이브러리 두 개(python-hwpx, @rhwp/core)를 받으며, 몇 초면 끝나고 다시 실행해도 된다.

```bash
bash scripts/install_hop.sh
setsid /workspace/application/hop/hop >/dev/null 2>&1 & sleep 6; pgrep -x hop-desktop && pkill -x hop-desktop     # 창이 뜨는지 한 번 확인하고 닫는다
```

그다음 사용자에게 준비가 끝났다고 알리고, 이제 부탁할 수 있는 일을 짧게 적는다: 사업계획서·보고서·공문·보도자료·회의록·신청서를 한글 파일로 만들기, 보내 준 한글 양식 채우기, 한글 문서를 PDF로 바꾸기, .hwp와 .hwpx 서로 바꾸기. 바탕 화면의 "HOP (한글 문서)" 아이콘으로 직접 열어 볼 수도 있다고 알린다.

HOP을 받지 못해도 나머지는 모두 된다. **처음 쓸 때** `/workspace/application/hop/hop`이나 라이브러리가 없으면 위 스크립트를 먼저 실행한다.

## 새 문서 만들기

1. **먼저 정한다.** 누가 읽고 무엇을 결정하는가? 그 답을 첫 쪽에 둔다. 쓰는 법과 배치 규칙은 [references/craft.md](references/craft.md).
2. **가장 가까운 견본을 본다.** `references/previews/`의 그림을 보고 `scripts/examples/`의 스크립트를 읽는다.

| 견본 | 그림 | 들어 있는 것 |
|---|---|---|
| `business_plan.py` 정부·공공 사업계획서 | `business_plan.jpg` | 표지, 결재란, 목차, 병합 표, 예산, 연차 일정, 가로 붙임 |
| `analysis_report.py` 기업 분석 보고서 | `analysis_report.jpg` | 숫자가 있는 표지, 폭포·꺾은선 차트, 투자안 비교 |
| `summary_report.py` 요약 보고(개조식 2쪽) | `reports.jpg` | 결재란, □ ○ -, 대안 표 |
| `minutes.py` 회의록 | `reports.jpg` | 결정 먼저, 할 일 표 |
| `official_letter.py` 공문(시행문) | `letter_press_form.jpg` | 두문·본문·결문, 수신자 목록 |
| `press_release.py` 보도자료 | `letter_press_form.jpg` | 제목·부제, 차트, 담당자 표 |
| `application_form.py` 신청서 양식 | `letter_press_form.jpg` | 병합 칸, □ 선택, 서명 |

   견본은 구성과 밀도를 보는 용도다. 제목과 장은 사용자의 내용에 맞게 새로 짠다.
3. **테마와 표지는 이 문서에 맞춰 따로 고른다.** 견본의 색을 그대로 가져오지 않는다. `references/previews/covers.jpg`에 조합이 있다.

| 문서와 독자 | 테마 | 어울리는 표지 |
|---|---|---|
| 정부·공공 계획서와 보고 | `navy` (함초롬바탕) | `official` |
| 공문, 신청서, 규정 | `mono` (함초롬바탕, 흑백) | `official`, 없음 |
| 경영진 보고, 분석 | `pine` | `editorial`, `side` |
| 제안서, 영업, 신사업 | `ember` | `block`, `editorial` |
| 재무, 감사, 인사, 회의록 | `wine` | `side`, `editorial` |
| 교육, 문화, 복지, 지역 행사 | `ochre` | `block`, `editorial` |
| 업무 안내, IT, 보도자료 | `cobalt` | `side`, `block` |

   기관이나 회사의 색을 알면 그 색이 먼저다(kit.md). 글꼴은 한글 사용자가 가진 함초롬바탕·함초롬돋움·맑은 고딕만 쓴다.
4. **스크립트 하나로 쓴다.** 구성 요소와 옵션은 [references/kit.md](references/kit.md).

```python
import sys; sys.path.insert(0, '/abs/path/to/hwp/scripts/kit')
from hwpkit import Kit
k = Kit('cobalt', title='고객 문의 분석', org='고객지원팀')
k.cover('side', kind='분석 보고', title='고객 문의\n분석', subtitle='결론 한 문장', meta=[('기준', '2026. 1. ~ 11.')], date='2026. 12.')
k.toc()
k.summary('문의의 절반은 배송 조회다', [('근거', '48,200건 가운데 24,100건')], ask='1월에 배송 알림을 시작한다')
k.h1('문의의 절반은 배송 조회다')
k.p('본문은 **강조**와 각주[^1]를 쓸 수 있다.', notes={1: '각주 내용'})
k.figure(k.bar(['배송', '환불', '기타'], [24100, 13500, 10600], highlight=0), title='배송 문의가 가장 많다', unit='건', height=40, source='상담 기록, 2026. 1. ~ 11.')
k.table(['유형', '건수'], [['배송', 24100], ['환불', 13500], ['기타', 10600], ['합계', 48200]], title='유형별 건수', unit='건', total=True)
k.save('문의분석.hwpx')        # '문의분석.hwp'로 적으면 두 형식을 모두 만든다
```

5. **한 번 렌더해서 본다.** `node scripts/render.mjs 문의분석.hwpx out/`이 `out/문의분석.pdf`와 모든 쪽을 모은 `out/문의분석-pages.png`를 만든다. PNG는 그 PDF에서 뽑으므로 보이는 것이 곧 납품할 PDF다. 쪽의 4분의 1 넘게 빈 곳, 한 단어만 넘어간 줄, 요점이 안 보이는 차트를 고친다.
6. **보낸다.** 기본은 `.hwpx`와 PDF다. 한글 2014 이후 버전은 .hwpx를 열고 저장한다. 사용자나 제출처가 .hwp를 원하면 .hwp도 만든다. Room이 .hwp 올리기를 거부하면(HTTP 415) ZIP에 넣어 보낸다.

## 받은 문서 읽기·채우기·고치기

.hwp와 .hwpx를 똑같이 다룬다. 원본은 그대로 두고 새 이름으로 저장한다.

```bash
python3 scripts/edit.py show 양식.hwp        # 문단 id, 표:행:열과 내용, 누름틀, 체크박스, 그림 번호
cat > 채움.json <<'JSON'
{"labels":   {"성명": "김도윤", "아래:품목": "노트북"},
 "cells":    {"0:3:2": "(우 12345) 한빛시 중앙로 100"},
 "fields":   {"신청일": "2026. 12. 18."},
 "check":    ["음식점", "동의함"],
 "replace":  {"2025년": "2026년"},
 "pictures": {"0": "새로고.png"},
 "rows":     [{"table": 2, "after": 3, "values": [["추가 품목", "2", "1,500,000"]]}]}
JSON
python3 scripts/edit.py apply 양식.hwp 양식_작성.hwp 채움.json
node scripts/render.mjs 양식_작성.hwp out/     # 채운 결과를 눈으로 본다
```

- `labels`는 이름표 칸의 오른쪽(또는 `아래:`) 칸을 채운다. 같은 이름표가 여럿이면 주소를 알려 주므로 `cells`로 적는다. `check`는 □를 ■로 바꾸고 `"mark": "√"`로 표시를 바꿀 수 있다. 본문 문단은 `"text": {"s0p4": "…"}`로 바꾼다.
- 글자 모양, 칸 크기, 테두리는 그대로 남는다. 새 행은 `after` 행의 모양을 따른다. 바꾼 것은 `옛 글 -> 새 글`로, 찾지 못한 것은 끝의 `NOT DONE`에 나온다. 사용자가 주지 않은 칸은 비워 두고 무엇이 비었는지 전달할 때 알린다.
- 새 행에는 합계가 다시 계산되지 않는다. 합계 칸도 `cells`로 고친다.
- `WARNING: not carried over …`는 .hwp에서 옮기지 못한 항목이다. 원본과 렌더를 나란히 보고, 눈에 띄면 HOP에서 원본을 직접 고친다.
- 그 밖의 편집(문단 추가, 병합, 메모, 변경 내용 추적)은 python-hwpx로 한다: `from hwpx import HwpxDocument; d = HwpxDocument.open('양식.hwp')`. 이름은 `python3 -m hwpx.capabilities --find "행 추가"`로 찾는다. 저장은 `hwpkit.write(d, '새파일.hwp')`.
- 암호가 걸린 .hwpx는 `HwpxDocument.open(path, password='…')`(`pip install "python-hwpx[crypto]"`)로 연다. 암호나 배포용 .hwp는 열리지 않으니 풀린 파일을 받는다.

## 알아 둘 것

- **.hwp 저장**은 python-hwpx의 실험 기능이다. 견본 전부와 실제 공공 문서에서 쪽 수·글·표·그림이 같게 다시 열렸지만 한글에서 직접 열어 보지는 못했다. 그래서 .hwp를 낼 때도 .hwpx를 함께 보낸다. 담을 수 없는 내용이 있으면 이유를 알리고 .hwpx만 만든다.
- **PDF 글꼴**: 이 기계에 없는 한글 글꼴은 Noto Sans/Serif CJK KR로 그린다. 문서 파일의 글꼴 지정은 그대로다. 줄과 쪽이 나뉘는 곳은 한글과 거의 같다.
- **차트**는 300dpi 그림이다. 한글에서 숫자를 고칠 수 없으니 바꿀 때는 스크립트를 고쳐 다시 만든다. 사용자가 한글 차트를 꼭 원하면 `k.doc.shapes.add_chart(ChartML)`이 있지만 여기서는 모양을 확인할 수 없다.
- **목차** 쪽 번호는 저장할 때 채워진다. 사용자가 한글에서 글을 고쳤다면 목차에서 마우스 오른쪽 단추 → 차례 새로 고침을 하라고 알린다.
- **어절 줄바꿈**은 문단 모양의 `breakNonLatinWord="BREAK_WORD"`다. 이름과 반대로 `KEEP_WORD`가 단어를 자른다.
- HOP은 한컴 제품이 아니다. 라이선스: [THIRD_PARTY.md](THIRD_PARTY.md).
