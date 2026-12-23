#!/bin/bash
# Installs the two reading engines and their Korean data under /workspace/.ocr, which survives a pod restart.
# Run it again any time: what is already there and works is left alone. Without network it keeps what it finds.
H=${OCR_HOME:-}
[ -n "$H" ] || { [ -w /workspace ] && H=/workspace/.ocr || H=$HOME/.cache/clawpod-ocr; }
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$H/tess"
rapid() { PYTHONPATH="$H/py" python3 -c "import rapidocr, onnxruntime, cv2" 2>/dev/null; }
tess() { t="$H/tess/usr"; LD_LIBRARY_PATH=$(echo "$t"/lib/*-linux-gnu) "$t/bin/tesseract" --tessdata-dir "$(echo "$t"/share/tesseract-ocr/*/tessdata)" --list-langs 2>/dev/null | grep -q Hangul; }
(
  rapid || { rm -rf "$H/py"; PIP_USER=0 python3 -m pip install -q --break-system-packages --target "$H/py" rapidocr onnxruntime opencv-python-headless 2>&1 | grep -i "^error"; }
  # the reading models (about 20 MB) come down on first use
  rapid && OCR_HOME="$H" python3 -c "import sys; sys.path.insert(0, '$here'); import reading; reading.fetch()" || echo "읽기 모델을 받지 못했습니다. 네트워크가 있을 때 다시 실행합니다."
) &
(
  tess && exit
  d=$(mktemp -d); mkdir "$d/partial"
  apt-get update -qq 2>/dev/null
  apt-get install -y -qq --reinstall --download-only -o Dir::Cache::archives="$d" -o APT::Sandbox::User=root tesseract-ocr tesseract-ocr-script-hang tesseract-ocr-eng tesseract-ocr-osd libtesseract5 liblept5 >/dev/null 2>&1
  for f in "$d"/*.deb; do [ -e "$f" ] && dpkg -x "$f" "$H/tess"; done
  rm -rf "$d"
) &
# the word skill's library, for Word files and the result report
( NODE_PATH=$(npm root -g 2>/dev/null) node -e "require('docx/charts')" 2>/dev/null || npm install -g docx@latest >/dev/null 2>&1 ) &
wait
rapid && echo "읽기 엔진(RapidOCR 한국어): 준비됨" || echo "읽기 엔진(RapidOCR 한국어): 설치하지 못함. 네트워크를 확인하고 다시 실행한다"
tess && echo "대조 엔진(Tesseract 한글): 준비됨" || { command -v tesseract >/dev/null && echo "대조 엔진: 시스템의 Tesseract를 씀" || echo "대조 엔진(Tesseract 한글): 설치하지 못함. 엔진 하나로 읽는다"; }
rapid
