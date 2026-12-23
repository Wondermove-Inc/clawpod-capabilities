# HOP 편집기 (창에서 보면서 고칠 때)

HOP(`golbin/hop`, MIT)은 HWP·HWPX를 여는 데스크톱 편집기다. 한컴 제품이 아니다. 명령줄 변환 기능은 없고, 저장과 PDF 내보내기는 창에서만 된다. 문서를 만들고 채우고 변환하는 일은 스크립트가 빠르고 정확하다. HOP은 사용자가 화면으로 보거나, 눈으로 위치를 잡아 고치거나, 스크립트의 .hwp 저장이 안 될 때 쓴다.

## 설치와 실행

```bash
bash scripts/install_hop.sh                                   # 몇 초, 다시 실행해도 된다
setsid /workspace/application/hop/hop /절대/경로/문서.hwpx &   # 창이 뜨기까지 5초쯤
```

설치하면 바탕 화면과 프로그램 메뉴(Office)에 "HOP (한글 문서)"가 생기고, .hwp·.hwpx 파일을 두 번 눌러도 HOP으로 열린다. 아이콘이 없어졌으면 `install_hop.sh`를 다시 실행한다. 창이 안 뜨면 `/workspace/application/hop/hop.log`의 끝을 본다.

![파일 메뉴](previews/hop-menu.jpg)

## 꼭 알 것

- **HOP은 .hwpx로 저장하지 못한다.** 다른 이름으로 저장은 .hwp만 만들고, .hwpx를 연 채 `Ctrl+S`를 누르면 "HWPX 원본 저장은 아직 안전하게 지원하지 않습니다"가 뜬다. HWPX로 내야 하면 HOP에서 .hwp로 저장한 뒤 `python3 scripts/edit.py convert 문서.hwp 문서.hwpx`로 바꾼다.
- 제목 줄의 `•`는 저장 안 한 변경이 있다는 표시다. 이때 창을 닫으면 저장 / 저장 안 함 / 취소를 묻는다. 저장이 끝나면 왼쪽 아래에 "저장 완료"가 나온다.
- 저장한 파일은 권한이 600이다. 다른 사람과 나누는 폴더에 두면 `chmod 644`를 한다.
- `Ctrl+F2`(찾아 바꾸기)는 XFCE가 가로채 작업 공간을 바꾼다. 편집 메뉴에서 연다. 화면이 비어 보이면 `Ctrl+F1`로 돌아온다.
- 단축키가 안 먹으면 본문을 한 번 클릭한다. 다른 창이나 메뉴를 쓴 뒤에는 커서가 본문에서 빠져 있다.
- PDF 내보내기에는 단축키가 없다(`Ctrl+E`는 지우기). 내보낸 뒤 PDF 보기 창이 함께 뜬다. 한글은 빠지지 않지만 맑은 고딕의 굵은 글자가 굵은 글꼴이 아니라 보통 굵기를 두껍게 그린 것이므로, 납품용 PDF는 `scripts/render.mjs`로 만든다.

## 메뉴

| 메뉴 | 들어 있는 것 |
|---|---|
| 파일 | 새로 만들기 `Alt+N`, 새 창 `Ctrl+Shift+N`, 열기 `Ctrl+O`, 최근 문서 `Ctrl+Alt+O`, 저장 `Ctrl+S`, 다른 이름으로 저장 `Ctrl+Shift+S`, PDF 내보내기, 편집 용지 `F7`, 인쇄 `Ctrl+P` |
| 편집 | 되돌리기 `Ctrl+Z`, 다시 실행 `Ctrl+Shift+Z`, 모양 복사 `Alt+C`, 찾기 `Ctrl+F`, 찾아 바꾸기, 찾아가기 `Alt+G` |
| 보기 | 확대·축소, 조판 부호, 문단 부호, 투명 선, 언어(한국어·영어), 테마 |
| 입력 | 도형, 그림, 글상자, 필드 `Ctrl+K,E`, 캡션, 각주, 미주, 문자표 `Alt+F10`, 하이퍼링크 `Ctrl+K,H`, 책갈피 |
| 서식 | 글자 모양 `Alt+L`, 문단 모양 `Alt+T`, 문단 번호, 글머리표, 정렬, 줄 간격, 스타일 `F6` |
| 쪽 | 머리말, 꼬리말, 새 번호로 시작, 현재 쪽만 감추기, 쪽 나누기 `Ctrl+Enter`, 단, 구역 설정 |
| 표 (셀 안에 커서) | 표 만들기, 표/셀 속성, 셀 테두리/배경, 줄·칸 추가와 지우기, 셀 나누기·합치기, 블록 계산식·합계·평균, 자릿점 |

## 화면 조작

`computer` 도구로 하거나 셸에서 `xdotool`로 한다. 한글을 입력하려면 `LC_ALL=C.UTF-8`이 꼭 있어야 한다(없으면 `Invalid multi-byte sequence`로 아무것도 안 들어간다). 동작 하나마다 `import -window root 화면.png`로 확인한다.

.hwp로 저장 (HWPX와 HWP 입력, 한글 파일 이름에서 확인):

```bash
export LC_ALL=C.UTF-8 DISPLAY=${DISPLAY:-:99}
in=$(realpath 문서.hwpx); out=$(realpath -m 문서.hwp)     # out은 아직 없는 이름으로 (있으면 덮어쓰기 창이 뜬다)
setsid /workspace/application/hop/hop "$in" &
W=$(timeout 40 xdotool search --sync --onlyvisible --name -- "$(basename "$in") - HOP$" | tail -1); sleep 3
xdotool windowactivate --sync $W key ctrl+shift+s
timeout 20 xdotool search --sync --onlyvisible --name '^Save File$' >/dev/null; sleep 1
xdotool key ctrl+a type --delay 20 "$out"; xdotool key Return; sleep 3; ls -l "$out"
```

PDF 내보내기는 파일 메뉴를 눌러 고르면 같은 `Save File` 창이 뜨고, 이름을 같은 방법으로 넣는다. 긴 글은 클립보드로 붙여 넣는다. `xclip`이 없으므로 GTK를 쓴다:

```bash
python3 - "붙여 넣을 글" <<'PY'
import sys, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
c = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); c.set_text(sys.argv[1], -1); c.store()
GLib.timeout_add(200, Gtk.main_quit); Gtk.main()
PY
xdotool key ctrl+v
```
