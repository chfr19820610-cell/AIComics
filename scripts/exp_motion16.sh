#!/usr/bin/env bash
# 16 步对照实验：验证"静态类崩坏镜"能否被 16 步/640x384 修复
# 背景：整季 840 镜用 --steps 8 生成，E01 交付被判不合格；全季检出 287 镜运动异常。
# 本脚本只读原产物、输出到 /tmp/exp16，绝不覆盖 assets/E*/h3video/ 下的原文件。
# 用法: bash scripts/exp_motion16.sh E02/S51 E02/S64 E03/S12 E03/S18 E04/S29 E09/S45
set -u
ROOT=/Users/eric/Desktop/hermes
H3=$ROOT/tools/minimax-h3-stream-mac
AC=$ROOT/AlComics
D=$AC/state/projects/xianxia-12
OUT=/tmp/exp16
LOG=$OUT/exp.log
mkdir -p "$OUT" "$OUT/runs"

cd "$H3" || exit 1

# 参数门禁（低于官方基线直接拒跑）
"$AC/.venv/bin/python" "$AC/scripts/validate_gen_params.py" \
  --steps 16 --width 640 --height 384 || { echo "❌ 参数不合规" >&2; exit 1; }

echo "=== 16步对照实验 开始 $(date) ===" | tee -a "$LOG"
for item in "$@"; do
  EP=${item%%/*}
  SID=${item##*/}
  MP4=$OUT/${EP}_${SID}_16s.mp4
  if [ -f "$MP4" ]; then echo "[$(date +%H:%M:%S)] $item 已存在，跳过" | tee -a "$LOG"; continue; fi

  read -r FRAMES PROMPT <<<"$(/usr/bin/env python3 - "$EP" "$SID" <<'PY'
import json, sys
EP, sid = sys.argv[1], sys.argv[2]
D = "/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12"
align = json.load(open(D+"/runs/"+EP+"/alignment.json", encoding="utf-8"))
p = next(x for x in align["plan"] if x["shot_id"] == sid)
frames = int(round(float(p["actual_sec"]) * 24))
while frames % 17 != 5:
    frames += 1
pr = json.load(open(D+"/prompts/"+EP+"_70_en_v2.json", encoding="utf-8"))[sid]
print(frames, pr.replace("\n", " "))
PY
)"
  SECS=$(/usr/bin/env python3 -c "print(f'{$FRAMES/24:.4f}')")
  echo "[$(date +%H:%M:%S)] 🎬 $item frames=$FRAMES (${SECS}s) steps=16 640x384 audio=on" | tee -a "$LOG"

  ARGS=(generate --model-dir models --width 640 --height 384
        --seconds "$SECS" --steps 16 --i-understand-experimental --audio
        --prompt "$PROMPT" --output "$MP4" --run-dir "runs/exp16_${EP}_${SID}")
  if .venv/bin/python -m h3stream.cli "${ARGS[@]}" >>"$LOG" 2>&1; then
    echo "[$(date +%H:%M:%S)] ✅ $item done size=$(du -h "$MP4" 2>/dev/null | cut -f1)" | tee -a "$LOG"
  else
    echo "[$(date +%H:%M:%S)] ❌ $item FAILED" | tee -a "$LOG"
  fi
done
echo "=== 全部结束 $(date) ===" | tee -a "$LOG"
