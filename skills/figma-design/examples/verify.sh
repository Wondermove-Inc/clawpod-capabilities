#!/usr/bin/env bash
# Runs every example script and every kit sample against the installed FigCraft, renders each result and runs check_layout.py on it.
# Use it after FigCraft is updated, or to see what an example produces.
#   bash verify.sh [folder]     results go to the folder (default: a new temporary one); this folder is never written to
# Exit code 1 only if an example or sample fails to run; layout findings are printed as advice.
src="$(cd "$(dirname "$0")" && pwd)" || exit 1
work="${1:-$(mktemp -d)}"; mkdir -p "$work" || exit 1
tar -C "$src" --exclude=./out --exclude=./enterprise -cf - . | tar -C "$work" -xf - || exit 1
cd "$work" || exit 1
mkdir -p out/kit; fail=0
for s in "$src"/../kit/samples/*.py; do python3 "$s" "out/kit/$(basename "$s" .py).figcraft" > "out/kit/$(basename "$s" .py).log" 2>&1 || touch "out/kit/$(basename "$s" .py).failed" & done      # side by side with the scripts below
for f in */*.jsonl; do
  n=$(basename "$f" .jsonl); in=$(sed -n 's#^// in: ##p' "$f"); args=()
  if [ -n "$in" ]; then case "$in" in *.figcraft) args=(--in "$in");; *) args=(--in "out/$(basename "$in").figcraft");; esac; fi
  if o=$(figcraft-cli run "$f" "${args[@]}" --out "out/$n.figcraft" 2>&1); then
    figcraft-cli render "out/$n.figcraft" -o "out/$n.png" >/dev/null 2>&1
    c=$(python3 check_layout.py "out/$n.figcraft" 2>&1)
    echo "ok    $f   $(echo "$c" | head -1 | cut -c1-200)"; echo "$c" | tail -n +2
  else fail=1; echo "FAIL  $f"; grep -E '"ok":false' <<<"$o" | cut -c1-400 | head -1; fi
done
wait
for l in out/kit/*.log; do if [ -e "${l%.log}.failed" ]; then fail=1; echo "FAIL  ${l%.log}"; else echo "ok    kit/samples/$(basename "$l" .log).py"; fi; grep -vE '^note: (wrote|[0-9]+ Korean)|match the|written|: ok$|slides:' "$l"; done
echo "results: $work/out"
exit $fail
