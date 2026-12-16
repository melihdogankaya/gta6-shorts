#!/usr/bin/env bash
# spec.json -> finished Short (voice + visuals + ambient bed + watermark)
# usage: engine/make_short.sh path/to/spec.json out_dir
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
SPEC="$1"; OUT="$2"; mkdir -p "$OUT"
python3 -I "$HERE/tts.py" "$SPEC" "$OUT"
python3 -I "$HERE/render.py" "$SPEC" "$OUT/timings.json" "$OUT/video.mp4"
D=$(python3 -c "import json;print(json.load(open('$OUT/timings.json'))['duration'])")
E=$(python3 -c "print($D-1.5)")
ffmpeg -y -loglevel error -i "$OUT/video.mp4" -i "$OUT/vo.wav" \
  -f lavfi -i "anoisesrc=color=brown:amplitude=0.5:duration=$D" -f lavfi -i "sine=frequency=55:duration=$D" -f lavfi -i "sine=frequency=82.5:duration=$D" \
  -filter_complex "[2]lowpass=f=300,volume=0.10[n];[3]volume=0.05,tremolo=f=0.2:d=0.6[s1];[4]volume=0.03,tremolo=f=0.13:d=0.6[s2];[n][s1][s2]amix=inputs=3:normalize=0,afade=t=in:d=1.5,afade=t=out:st=$E:d=1.5[bed];[1][bed]amix=inputs=2:normalize=0,alimiter=limit=0.95,aresample=48000[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest "$OUT/short.mp4"
ffprobe -v error -show_entries format=duration,size -of default=nw=1 "$OUT/short.mp4"
