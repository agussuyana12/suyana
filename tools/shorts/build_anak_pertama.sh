#!/usr/bin/env bash
# Rebuild "Anak Pertama" end to end from output/anak-pertama/voiceover.wav.
# Needs: ffmpeg, python3, numpy, skia-python (pip install skia-python; apt libegl1).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROJ="$HERE/../../output/anak-pertama"
WORK="$(mktemp -d)"
cd "$HERE"

python3 align.py "$PROJ/voiceover.wav" "$PROJ/phrases.json" "$PROJ/timings.json"
python3 anak_pertama.py render

python3 - "$WORK/shots.json" <<'EOF'
import json, sys, importlib.util
spec = importlib.util.spec_from_file_location("ap", "anak_pertama.py"); ap = importlib.util.module_from_spec(spec); spec.loader.exec_module(ap)
PH = ap.PH
k = [i for i, s in enumerate(ap.SHOTS) if s[1].__name__ == "s_payung"][0]
json.dump({"chapter_times": [p["start"] for i, p in enumerate(PH) if i and PH[i-1]["label"] != p["label"]],
           "rain": list(ap.BOUNDS[k]), "climax": ap.T(32) - 0.5, "total": ap.TOTAL}, open(sys.argv[1], "w"))
EOF
TOTAL=$(python3 -c "import json;print(json.load(open('$WORK/shots.json'))['total'])")
python3 music.py "$TOTAL" x "$WORK/shots.json" "$WORK/music.wav" "$WORK/sfx.wav"

cd "$PROJ"
mkdir -p audio final
ffmpeg -v error -y -i "$WORK/music.wav" -c:a libmp3lame -b:a 192k audio/background_music.mp3
ffmpeg -v error -y -i "$WORK/sfx.wav" -c:a libmp3lame -b:a 192k audio/sfx.mp3
ffmpeg -v error -y -i voiceover.wav -af "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 -c:a libmp3lame -b:a 192k voiceover.mp3

ls animations/scene_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > "$WORK/list.txt"
sed -i "s#file '#file '$PWD/#" "$WORK/list.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$WORK/list.txt" -c copy "$WORK/video.mp4"

ffmpeg -v error -y -i "$WORK/video.mp4" -i voiceover.mp3 -i audio/background_music.mp3 -i audio/sfx.mp3 -filter_complex \
"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur=$TOTAL,asplit=2[vo][sc];\
[2:a]volume=0.22[m];[m][sc]sidechaincompress=threshold=0.03:ratio=4:attack=80:release=600[mduck];\
[3:a]volume=0.10[fx];[vo][mduck][fx]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95[out]" \
  -map 0:v -map "[out]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t "$TOTAL" -movflags +faststart final/final_video.mp4
echo "done: $PROJ/final/final_video.mp4"
