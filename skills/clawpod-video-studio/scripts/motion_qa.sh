#!/usr/bin/env bash
# Pacing and motion QA for a rendered video: cuts per minute, longest shot, frozen
# stretches, average motion, and a frame sheet to open. Needs ffmpeg/ffprobe.
# usage: motion_qa.sh VIDEO [OUTDIR] [SCENE_THRESHOLD=10]
set -euo pipefail
v=${1:?usage: motion_qa.sh VIDEO [OUTDIR] [SCENE_THRESHOLD]}; out=${2:-qa-motion}; thr=${3:-10}
mkdir -p "$out"
dur=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$v")
# Cut times (scdet score 0-100; ~10 catches hard cuts, lower it for soft dissolves).
ffmpeg -hide_banner -nostats -i "$v" -vf "scdet=threshold=$thr" -an -f null - 2>&1 \
  | sed -n 's/.*lavfi.scd.time: *\([0-9.]*\).*/\1/p' > "$out/cuts.txt"
# Frozen stretches: picture practically unchanged for 1 s or more.
ffmpeg -hide_banner -nostats -i "$v" -vf "freezedetect=n=0.003:d=1" -an -f null - 2>&1 \
  | sed -n 's/.*freeze_duration: *\([0-9.]*\).*/\1/p' > "$out/freezes.txt"
# Average luma change between frames (0 = still). Sampled at 10 fps.
ffmpeg -hide_banner -nostats -i "$v" -vf "fps=10,signalstats,metadata=print:key=lavfi.signalstats.YDIF" -an -f null - 2>&1 \
  | sed -n 's/.*lavfi.signalstats.YDIF=\([0-9.]*\).*/\1/p' > "$out/ydif.txt"
# Frame sheet: one frame every second (every 2 s for videos over 60 s), 6 per row.
step=1; awk -v d="$dur" 'BEGIN{exit !(d>60)}' && step=2
n=$(awk -v d="$dur" -v s="$step" 'BEGIN{print int(d/s)+1}')
ffmpeg -hide_banner -loglevel error -y -i "$v" -vf "fps=1/$step,scale=320:-2,drawtext=text='%{pts\:hms}':x=6:y=6:fontcolor=white:box=1:boxcolor=black@0.6:fontsize=16,tile=6x$(( (n+5)/6 )):padding=4:color=gray" -frames:v 1 "$out/frames.png"
python3 - "$dur" "$out" "$v" <<'PY'
import json, sys
dur, out, video = float(sys.argv[1]), sys.argv[2], sys.argv[3]
read = lambda f: [float(x) for x in open(f"{out}/{f}").read().split()]
cuts, freezes, ydif = read("cuts.txt"), read("freezes.txt"), read("ydif.txt")
bounds = [0.0] + [c for c in cuts if 0 < c < dur] + [dur]
shots = [b - a for a, b in zip(bounds, bounds[1:])]
report = {"video": video, "durationS": round(dur, 2), "shots": len(shots),
          "cutsPerMinute": round(len(cuts) / dur * 60, 1) if dur else 0,
          "averageShotS": round(sum(shots) / len(shots), 2), "longestShotS": round(max(shots), 2),
          "frozenStretches": len(freezes), "longestFreezeS": round(max(freezes, default=0), 2),
          "meanMotionYDIF": round(sum(ydif) / len(ydif), 2) if ydif else 0, "frameSheet": f"{out}/frames.png"}
json.dump(report, open(f"{out}/motion.json", "w"), indent=1); print(json.dumps(report))
PY
