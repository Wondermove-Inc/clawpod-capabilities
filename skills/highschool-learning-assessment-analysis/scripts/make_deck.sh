#!/bin/bash
# One-shot pipeline: build -> render (layout check + PNG + PDF + sheets + no-JS shot) -> QA.
# usage: make_deck.sh DATA.json OUTDIR
# Exit code = 2/3 only if build/render could not produce the deck; QA findings are advisory (exit 0). Sequential, one chromium at a time.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
data="$1"; out="$2"
mkdir -p "$out"
python3 -c 'import PIL' 2>/dev/null || pip install --user -q pillow  # render.py needs Pillow for the PDF and sheets
timeout 60 python3 "$here/build_deck.py" "$data" "$out" || { echo "BUILD FAILED"; exit 2; }
timeout 900 python3 "$here/render.py" "$out" --nojs || { echo "RENDER FAILED (see $out/_layout.json)"; exit 3; }
timeout 60 python3 "$here/qa.py" "$data" "$out" > "$out/qa.json" || echo "QA did not run (advisory; deck is ready)"
python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print('QA notes (advisory):', 'none' if d['ok'] else {k:v['fails'] for k,v in d['checks'].items() if v['fails']})" "$out/qa.json" 2>/dev/null
exit 0
