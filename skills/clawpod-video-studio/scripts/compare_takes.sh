#!/usr/bin/env bash
# Put a generated take next to its previs: compare.png (same seconds, one row per file) and compare.mp4 (side by side).
# usage: compare_takes.sh OUTDIR PREVIS.mp4 TAKE.mp4 [TAKE2.mp4 ...]
set -euo pipefail
out=${1:?usage: compare_takes.sh OUTDIR PREVIS.mp4 TAKE.mp4 [TAKE2.mp4 ...]}; shift
[ $# -ge 2 ] || { echo "give the previs clip and at least one take" >&2; exit 1; }
mkdir -p "$out"; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
length() { ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$1"; }
dur=$(length "$1"); columns=6; row=0; rows=(); inputs=(); graph=""
IFS=x read -r w h < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$1")
W=320; [ "$h" -gt "$w" ] && W=200
H=$(( W * h / w / 2 * 2 ))
for file in "$@"; do
  name=$([ $row = 0 ] && echo previs || basename "$file" | tr -cd 'A-Za-z0-9._-')
  long=$(length "$file"); cells=()
  for i in $(seq 0 $((columns - 1))); do
    t=$(awk -v d="$dur" -v i="$i" -v n="$columns" 'BEGIN{printf "%.2f", (d-0.12)*i/(n-1)}')
    cell="$tmp/$row-$i.png"; cells+=(-i "$cell")
    if awk -v t="$t" -v l="$long" 'BEGIN{exit !(t<l-0.05)}'; then
      ffmpeg -v error -y -ss "$t" -i "$file" -frames:v 1 -vf "scale=$W:$H:force_original_aspect_ratio=decrease,pad=$W:$H:(ow-iw)/2:(oh-ih)/2,drawtext=text='$name  ${t}s':x=6:y=6:fontsize=15:fontcolor=white:box=1:boxcolor=black@0.65" "$cell"
    else  # the take is shorter than the previs
      ffmpeg -v error -y -f lavfi -i "color=0x333333:s=${W}x$H" -frames:v 1 "$cell"
    fi
  done
  ffmpeg -v error -y "${cells[@]}" -filter_complex "hstack=inputs=$columns" "$tmp/row$row.png"
  rows+=(-i "$tmp/row$row.png"); inputs+=(-i "$file")
  graph+="[$row:v]fps=24,scale=-2:480,setsar=1,setpts=PTS-STARTPTS[v$row];"
  row=$((row + 1))
done
ffmpeg -v error -y "${rows[@]}" -filter_complex "vstack=inputs=$row" "$out/compare.png"
for i in $(seq 0 $((row - 1))); do graph+="[v$i]"; done
ffmpeg -v error -y "${inputs[@]}" -filter_complex "${graph}hstack=inputs=$row[v]" -map "[v]" -t "$dur" -c:v libx264 -crf 23 -pix_fmt yuv420p "$out/compare.mp4"
echo "$out/compare.png $out/compare.mp4"
