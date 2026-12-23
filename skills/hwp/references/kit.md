# 키트 구성 요소

`k = Kit(theme, title, org, size=None, numbered=True, header=True, footer='page', margin=None)`. 부르는 순서대로 문서 끝에 붙는다. `title`과 `org`는 머리말과 문서 정보에 쓰인다. `header=False`·`footer=None`이면 머리말·쪽 번호가 없고, `footer='사내용'`이면 쪽 번호 앞에 적힌다. `margin=(왼, 오른, 위, 아래)` mm. 글에는 `**굵게**`, `[^1]`(각주, `notes={1: '…'}`), `\n`을 쓸 수 있다.

## 테마

| 이름 | 쓰임 | 모양 |
|---|---|---|
| `navy` | 정부·공공 계획, 보고 | 남색, 함초롬바탕 12pt, Ⅰ. 1. 번호, 좌우가 트인 표 |
| `mono` | 공문, 신청서, 규정 | 흑백, 함초롬바탕 12pt |
| `pine` | 경영진 보고, 분석 | 짙은 녹색, 맑은 고딕 10.5pt, 밑줄 제목, 가로줄 표 |
| `ember` | 제안서, 신사업 | 주홍, 큰 제목, 색 머리글 표 |
| `wine` | 재무, 감사, 회의록 | 자주, 밑줄 제목, 좌우가 트인 표 |
| `ochre` | 교육, 문화, 지역 행사 | 황토, 큰 제목 |
| `cobalt` | 업무 안내, IT, 보도자료 | 파랑, 번호 없는 제목과 가는 밑줄, 촘촘한 간격 |

회사 색: `from hwpkit import themes` 뒤 `Kit({**themes['pine'], 'accent': 'C8102E', 'mid': 'E08A98', 'pale': 'FBF0F2'}, …)`. `accent`는 흰 글자가 읽힐 만큼 짙게. 글꼴도 `'body'`, `'head'`로 바꾼다(한글 사용자가 가진 글꼴만).

한글 스타일 목록에 바탕글, 본문, 개요 1~3, 요지, 개조식 1~4, 글머리, 항목 1~5, 표 머리글·본문·가운데·숫자, 캡션, 출처, 각주, 차례 1~3이 생긴다. 사용자가 스타일을 고치면 문서 전체가 바뀐다.

## 첫 쪽

- `cover(look, title=, kind=, subtitle=, message=, meta=[(이름, 값)…], date=, org=, mark=, numbers=[…])`: `official`(두 줄 사이 제목, 기관명 아래), `block`(위쪽 색 면), `side`(왼쪽 색 기둥), `editorial`(큰 제목과 숫자 3개까지). 맨 처음에 부른다. `mark`는 오른쪽 위 "대외비" 같은 표시다.
- `toc(title='목 차', levels=2)`: 쪽 번호가 있는 한글 차례. 이어지는 내용은 같은 쪽에 온다.
- `signoff(['담당', '팀장', '과장'], names={'담당': '김도윤'})`: 오른쪽 결재란.
- `masthead(title, kind=, meta=[…], sign=[…], names=)`: 표지 없는 한두 쪽 문서의 머리. `sign`은 결재란.

## 글

- `h1`, `h2`, `h3`(`number=False`, `new_page=True`), `lead`(제목 아래 요지 한 문장), `p`, `small`, `note('…')`(※), `text(글, 스타일 이름, align='CENTER', size=, color=, bold=)`.
- `list(항목, 'bullet' | 'gaejo' | 'official' | 'number', start=1)`: 목록 안의 목록이 한 수준 아래다.
- `attachments(['계획서 1부'])`(붙임 … 끝.), `signatures([('신청인', '')], date='')`(서명 줄, `date=None`이면 날짜 없음), `gap(pt)`, `page_break()`.
- `with k.landscape():` 안의 내용은 가로 쪽에 놓인다.

## 상자

- `summary(결론, [(이름, 글)…], ask=, label='요약', ask_label='요청')`, `kpis([dict(label=, value=, unit=, note=, tone='bad')…])` 3~4개, `callout(이름, 글)`.
- `split([1, 1], lambda: …, lambda: …)`: 나란히 놓기.

## 표

`table(head, rows, title=, unit=, source=, note=, total=True, emphasis=행, pick=열, merge=(열,…), widths=[…], align='lcr', row_height=mm, size=pt)`

- 숫자는 천 단위 쉼표가 붙고 준 소수 자리를 그대로 쓴다. `None`은 –, `''`는 빈칸이다. 머리글이 연도·년도·년이거나 첫 열이 모두 연도이면 쉼표를 붙이지 않는다. 다른 자리의 연도는 문자열로 준다.
- 칸은 글, 숫자, 또는 `dict(text=, span=, rows=, bold=, color=, fill=, align='r')`. 칸이 하나뿐인 행은 묶음 제목이 된다. `head`에 행의 목록을 주면 두 줄 머리글이다. `merge=(0,)`은 첫 열에서 같은 값이 이어진 칸을 합친다. 행·열 번호는 머리글을 빼고 0부터.
- `total=2`면 마지막 두 행이 합계다. 합계는 직접 계산해서 넣는다.
- 긴 표는 쪽을 넘어가며 머리글이 되풀이된다.
- `form(rows, widths=, heights=9)`: 양식. `('성명',)`은 이름표 칸, 문자열은 채운 값이나 빈칸, `dict(text=, span=, rows=, label=True, fill=, align=, top=True)`.
- `schedule(['1월', …], [dict(name=, bars=[(시작, 끝, 글, True)…], owner=)…], title=)`: 기간은 1부터, `True`는 진한 막대. 두 해면 `[('2027년', ['1분기', …]), ('2028년', […])]`. 기간 밖의 막대는 경고를 내고 뺀다.

## 그림과 차트

`figure(차트 또는 image='경로', title=, unit=, source=, note=, aside=dict(big='+47%', text='…', tone='bad'), height=62, width_mm=, alt=)`

| 차트 | 인자 |
|---|---|
| `k.column(cats, values, highlight=, target=dict(name=, value=))` | 여러 계열은 `series=[dict(name=, values=)…]` |
| `k.bar(cats, values, highlight=)` | 보일 순서대로. 막대 하나에 `height` 9~13mm |
| `k.line(cats, [dict(name=, values=, strong=True)…], target=, zero=False)` | 선 끝에 이름과 값이 붙는다 |
| `k.stack(cats, [dict(name=, values=)…], percent=True)` | 가로 누적 막대. 글자는 준 값 그대로 |
| `k.waterfall(cats, values)` | 첫 값, 증감…, 합계 자리는 `None` |

음수와 0은 그대로, `None`은 빈자리로 그린다. `fmt='{:.1f}'`이나 함수로 숫자 모양을 바꾼다. `picture('로고.png', 30)`은 제목 없는 그림이다(PNG, JPEG, GIF, BMP).

## 문서 전체

- `letter(agency=, to=, subject=, body=[…], slogan=, via=, attachments=, sender=, signers=[(직위, 이름)…], cooperation=, doc_no=, date=, received=, address=, homepage=, contact=, disclosure=, recipients=[…])`: 공문. `body`는 `official` 목록이고, 사이에 `lambda: k.table(…)`를 넣을 수 있다. `recipients`를 주면 "수신자 참조"와 수신자 목록이 된다. 결문은 마지막 쪽 아래에 놓인다. 모르는 칸은 비워 두면 줄이 빠진다.
- `press(title=, subtitle=[…], body=[문단 또는 lambda…], release=, embargo=, contacts=[(부서, 구분, 이름, 전화)…], attachments=, org=)`: 보도자료.

`k.doc`은 python-hwpx 문서다. 키트에 없는 것은 거기에 직접 더한다(예: 메모, 수식, 하이퍼링크). `ensure_run`으로 글자 모양을 만들 때는 `base_char_pr_id_ref`나 `font`를 준다. 안 주면 문서 기본 글꼴로 돌아간다.
