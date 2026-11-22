#!/usr/bin/env bash
# 单集 v2 一键收尾（通用）：拼接 → 五层混音 → 烧字幕 → 验收 → 抽检
#
# 前提：assets/E01/h3video/E01_S*_h3.mp4 已全部 70 镜生成完毕
#
# 用法：
#   bash scripts/finish_ep_v2.sh E02          # 全流程
#   bash scripts/finish_ep_v2.sh E02 --check  # 只检查是否齐备
set -u

ROOT=/Users/eric/Desktop/hermes/AlComics
D=$ROOT/state/projects/xianxia-12
PY=$ROOT/.venv/bin/python
EP=${1:?用法: finish_ep_v2.sh <EP> [--check]}
shift 2>/dev/null || true
SHOTS=$D/assets/$EP/h3video
KF=$D/assets/$EP/keyframes

say() { echo "[$(date +%H:%M:%S)] $*"; }

# ---------- 0. 前置检查 ----------
NEED=70
HAVE=$(ls "$SHOTS"/${EP}_S*_h3.mp4 2>/dev/null | wc -l | tr -d ' ')
say "镜数 $HAVE/$NEED"
if [ "${1:-}" = "--check" ]; then
  exit 0
fi
if [ "$HAVE" -lt "$NEED" ]; then
  say "❌ 还差 $((NEED-HAVE)) 镜，先跑完生成"
  exit 1
fi
if ps aux | grep -q "[p]ython -m h3stream"; then
  say "⚠️ h3stream 仍在跑，等它结束"
  exit 1
fi

# ---------- 1. 拼接 70 镜 ----------
say "===== 1/5 拼接 70 镜 ====="
CONCAT=$D/runs/$EP/cut/_v2_concat.txt
mkdir -p "$D/runs/$EP/cut"
: > "$CONCAT"
MISSING=0
for i in $(seq 1 70); do
  SID=$(printf "S%02d" "$i")
  F=$SHOTS/${EP}_${SID}_h3.mp4
  if [ -f "$F" ]; then
    echo "file '$F'" >> "$CONCAT"
  else
    say "  ❌ 缺 $SID"
    MISSING=$((MISSING+1))
  fi
done
[ "$MISSING" -gt 0 ] && { say "缺 $MISSING 镜，中止"; exit 1; }

RAW=$D/runs/$EP/cut/${EP}_v2_raw.mp4
ffmpeg -y -hide_banner -loglevel error -f concat -safe 0 -i "$CONCAT" \
  -c copy "$RAW" || { say "❌ 拼接失败"; exit 1; }
DUR=$(ffmpeg -hide_banner -i "$RAW" 2>&1 | grep -o 'Duration: [0-9:.]*' | head -1 | cut -d' ' -f2)
say "  拼接完成: $RAW ($DUR)"

# ---------- 2. 五层混音 ----------
say "===== 2/5 五层混音 ====="
$PY "$ROOT/scripts/match_sfx.py" "$EP" 2>&1 | tail -3
$PY "$ROOT/scripts/mix_all_audio.py" "$EP" || { say "❌ 混音失败"; exit 1; }
AUDIO=$D/runs/$EP/audio_mix/${EP}_final_audio.wav
[ -f "$AUDIO" ] || { say "❌ 缺混音轨"; exit 1; }
say "  混音轨: $AUDIO"

# ---------- 3. 烧字幕合成 ----------
say "===== 3/5 烧字幕合成 ====="
SRT=$D/runs/$EP/cut/${EP}_r2.srt
OUT=$D/runs/$EP/cut/${EP}_v2_final.mp4
STYLE="FontSize=14,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=20"
if [ -f "$SRT" ]; then
  ESC=$(printf '%s' "$SRT" | sed 's/\\/\\\\/g; s/:/\\:/g; s/'"'"'/\\'"'"'/g')
  ffmpeg -y -hide_banner -loglevel error -i "$RAW" -i "$AUDIO" \
    -vf "subtitles='$ESC':force_style='$STYLE'" \
    -c:v libx264 -preset medium -crf 23 -c:a aac -b:a 128k -ar 44100 \
    -t "$(echo "$DUR" | awk -F: '{print $1*3600+$2*60+$3}')" "$OUT" \
    || { say "❌ 合成失败"; exit 1; }
else
  say "  ⚠️ 无字幕文件，跳过烧字幕"
  ffmpeg -y -hide_banner -loglevel error -i "$RAW" -i "$AUDIO" \
    -c:v copy -c:a aac -b:a 128k -ar 44100 "$OUT" || exit 1
fi
say "  成片: $OUT ($(ls -la "$OUT" | awk '{printf "%.1fMB", $5/1048576}'))"

# ---------- 4. 验收 ----------
say "===== 4/5 验收 ====="
$PY "$ROOT/scripts/accept_one.py" "$EP" 2>&1 | tail -16

# ---------- 5. 画质抽检 ----------
say "===== 5/5 画质抽检 ====="
$PY "$ROOT/scripts/qc_episode.py" "$EP" 2>&1 | grep -v Fontconfig | tail -8

# ---------- 汇总 ----------
say "===== 音频指标 ====="
ffmpeg -hide_banner -i "$OUT" -af ebur128 -f null - 2>&1 \
  | grep -E "^\s+I:|^\s+LRA:" | tail -2 | sed 's/^/  /'
SIL=$(ffmpeg -hide_banner -i "$OUT" -af "silencedetect=noise=-40dB:d=0.5" -f null - 2>&1 \
  | grep -o 'silence_duration: [0-9.]*' | cut -d' ' -f2 | awk '{s+=$1} END {print s+0}')
say "  静音总时长: ${SIL}s / 总 $(echo "$DUR" | awk -F: '{printf "%.1f", $1*3600+$2*60+$3}')s"

say "===== 全部完成 ====="
say "  成片: $OUT"
say "  下一步：确认质量后替换 assets/$EP/${EP}_H3_REAL.mp4"
