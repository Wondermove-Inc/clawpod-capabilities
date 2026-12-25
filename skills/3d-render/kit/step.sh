#!/bin/sh
# sh 3d-kit/kit/step.sh NAME < code    send a step to the live session and print the answer
# sh 3d-kit/kit/step.sh NAME -         go on waiting for a step that takes long
# WAIT=100 (seconds) before the call: how long to wait for the answer
L="$(cd "$(dirname "$0")/.." && pwd)/live"; n="$1"
pid=$(sed 's/.*pid //' "$L/ready" 2>/dev/null)
if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
  echo "no live session is running. Start it (its steps come back by themselves):"
  echo "  nohup <Blender> -b --factory-startup -P 3d-kit/kit/live.py > 3d-kit/live.log 2>&1 &"
  tail -3 "$L/../live.log" 2>/dev/null; exit 1
fi
if [ "$2" != "-" ]; then
  mkdir -p "$L/in"
  cat > "$L/in/$n.part" && mv "$L/in/$n.part" "$L/in/$n.py"
fi
i=0; end=$(( ${WAIT:-100} * 5 ))
while { [ -f "$L/in/$n.py" ] || [ ! -f "$L/out/$n.txt" ]; } && [ $i -lt $end ]; do
  kill -0 "$pid" 2>/dev/null || { echo "the session ended while it worked on this step (memory? see 3d-kit/live.log). Start it again: all earlier steps come back"; exit 1; }
  sleep .2; i=$((i+1))
done
if [ ! -f "$L/in/$n.py" ] && [ -f "$L/out/$n.txt" ]; then cat "$L/out/$n.txt"; else
  echo "still working. Go on waiting: sh $0 $n -"
  echo "Hung? kill -9 $pid, start the session again: all earlier steps come back"
fi
