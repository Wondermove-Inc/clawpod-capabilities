# HOP GUI (.hwp 저장과 헤드리스로 안 되는 편집)

HOP(`golbin/hop`, rhwp 편집기를 감싼 Linux 데스크톱 앱)을 Compute `computer` 도구로 조작한다. 헤드리스 경로(`scripts/render.py`, python-hwpx)로 되는 일은 그쪽으로 한다.

## 설치·실행

- 앱 위치: `/workspace/application/hop/current`(→ `versions/<버전>/HOP-linux-<arch>.AppImage`), 출처와 SHA-256은 `provenance.json`.
- 없거나 깨졌으면 GitHub `golbin/hop` 릴리스에서 받아 `versions/<버전>/`에 두고 SHA-256을 `provenance.json`에 적은 뒤 `current` 링크를 바꾼다. 새 버전이 안 뜨면 이전 버전으로 `current`를 되돌린다.
- AppImage가 FUSE 없이 안 뜨면 `./HOP-*.AppImage --appimage-extract-and-run`, 그래도 안 되면 릴리스의 `.deb`를 설치한다.
- 실행 문제는 따로 본다: FUSE/AppImage, WebKitGTK, display/D-Bus/AT-SPI, IME(한글 입력), font, crash.

## 조작

- 매 동작: 스크린샷으로 창·포커스 확인 → 메뉴·단축키·클릭 → 새 스크린샷으로 결과 확인. 결과를 보기 전에 다음 입력을 보내지 않고, 불확실한 저장·닫기를 반복 입력하지 않는다.
- 한국어 내용은 클립보드에 넣고 붙여 넣은 뒤 화면에 그 글자가 보이는지 확인한다. 파일 경로를 클립보드에 쓰기 전에 붙여넣기를 끝낸다.
- 파일이 Synology 마운트에 있으면 마운트가 살아 있는지 먼저 보고, 끊겼으면 `synology-smb-storage`의 `mount.restore`로 다시 붙인다.
- 끝낼 때 저장 여부 대화상자를 처리하고 창과 프로세스가 닫혔는지 확인한다. `Alt+F`를 종료로 쓰지 않는다.

## .hwp로 저장

1. HWPX(또는 원본)를 연다: 파일 ▸ 열기, 전체 경로 입력.
2. 파일 ▸ 다른 이름으로 저장 → 형식 HWP → 새 파일 이름. 형식 목록에 원하는 형식이 없으면 이 버전에서는 못 쓰는 것이니 HWPX와 PDF로 납품하고 그렇게 알린다.
3. 닫고 `python3 scripts/render.py out.hwp review/`로 다시 렌더해 HWPX 렌더와 쪽 수·표·글자를 비교한다.

rhwp PDF에서 글자가 빠지면 파일 ▸ PDF로 내보내기를 쓰고 `pdffonts`·`pdftoppm`으로 확인한다.

## 기능 지도 (메뉴에서 찾을 것)

아래는 찾아볼 기능 목록이다. 설치된 HOP 버전마다 메뉴가 다를 수 있으니 실제 메뉴는 화면에서 확인하고, 없는 기능은 헤드리스 경로로 하거나 없다고 알린다.

- 파일: New, New Window, Open, Open Recent, Save, Save As(HWP/HWPX), Export PDF, Print, Page Setup, multi-window, drag/drop, file association.
- 편집: undo/redo, cut/copy/paste, find/find again/find-replace, go to, format copy/paste, compare documents, document history.
- 문자·문단: 굵게·기울임·밑줄·취소선·위/아래 첨자, font size, character ratio/spacing, 정렬, 줄 간격, style dialog/apply style, bullets/numbering/outline levels.
- 표: create/delete, select cells, rows/columns, merge/split, equal width/height, cell properties, border/background, caption, formula/block formula, transpose copy/paste.
- 쪽·구역: page and column breaks, section setup, columns, page border, page number, Header/Footer(page/total/file name).
- 삽입·개체: image, shape, textbox, equation/create/edit, symbols, bookmark, field, footnote/endnote, rotate/flip, arrange front/back, group/ungroup.
- 보기: zoom/fit, grid and grid settings, paragraph/control marks, form mode, toolboxes, options.
