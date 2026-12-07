#!/usr/bin/env bash
# 坏镜批量重跑器（断点续传版）
#
# 用途：按清单文件逐镜重跑，已完成的自动跳过，可随时中断再续。
# 与 exp_motion16.sh 的区别：本脚本面向生产，输出到独立目录，验收后才替换原产物。
#
# 清单格式（JSON 数组）：
#   [{"ep":"E02","shot":"S51","flags":["FROZEN"]}, ...]
#
# 用法：
#   bash scripts/rerun_broken.sh lists/broken_static.json /tmp/rerun16
#   bash scripts/rerun_broken.sh lists/broken_static.json /tmp/rerun16 20   # 只跑前20个
set -u
LIST_ARG=${1:?用法: rerun_broken.sh <list.json> <outdir> [limit]}
OUT=${2:?需要输出目录}
LIMIT=${3:-0}
# 转绝对路径：脚本后面会 cd 到 h3stream 目录，相对路径会失效（2026-11-26 修复）
LIST=$(cd "$(dirname "$LIST_ARG")" && pwd)/$(basename "$LIST_ARG")
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd)
[ -f "$LIST" ] || { echo "❌ 清单不存在: $LIST" >&2; exit 1; }
ROOT=/Users/eric/Desktop/hermes
H3=$ROOT/tools/minimax-h3-stream-mac
AC=$ROOT/AlComics
D=$AC/state/projects/xianxia-12
LOG=$OUT/rerun.log
STATE=$OUT/state.tsv
mkdir -p "$OUT"

cd "$H3" || exit 1
"$AC/.venv/bin/python" "$AC/scripts/validate_gen_params.py" --steps 16 --width 640 --height 384 \
  || { echo "❌ 参数不合规" >&2; exit 1; }

[ -f "$STATE" ] || printf "ep\tshot\tstatus\tsecs\tsize\tts\n" > "$STATE"

TOTAL=$(/usr/bin/env python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))))" "$LIST")
echo "=== 批量重跑 开始 $(date) 清单 $LIST 共 $TOTAL 镜 输出 $OUT ===" | tee -a "$LOG"

i=0
while IFS=$'\t' read -r EP SID; do
  i=$((i+1))
  if [ "$LIMIT" -gt 0 ] && [ "$i" -gt "$LIMIT" ]; then echo "[限流] 到达 $LIMIT 镜，停止"; break; fi
  MP4=$OUT/${EP}_${SID}_16s.mp4
  if [ -f "$MP4" ] && [ -s "$MP4" ]; then
    echo "[$(date +%H:%M:%S)] $i/$TOTAL $EP/$SID 已存在，跳过" | tee -a "$LOG"; continue
  fi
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
  T0=$(date +%s)
  echo "[$(date +%H:%M:%S)] 🎬 $i/$TOTAL $EP/$SID frames=$FRAMES (${SECS}s)" | tee -a "$LOG"
  ARGS=(generate --model-dir models --width 640 --height 384
        --seconds "$SECS" --steps 16 --i-understand-experimental --audio
        --prompt "$PROMPT" --output "$MP4" --run-dir "runs/rerun16_${EP}_${SID}")
  if .venv/bin/python -m h3stream.cli "${ARGS[@]}" >>"$LOG" 2>&1; then
    T1=$(date +%s); DT=$((T1-T0)); SZ=$(du -k "$MP4" 2>/dev/null | cut -f1)
    printf "%s\t%s\tOK\t%s\t%s\t%s\n" "$EP" "$SID" "$DT" "${SZ:-0}" "$(date +%Y-%m-%dT%H:%M:%S)" >> "$STATE"
    echo "[$(date +%H:%M:%S)] ✅ $EP/$SID done ${DT}s ${SZ}KB" | tee -a "$LOG"
  else
    T1=$(date +%s); DT=$((T1-T0))
    printf "%s\t%s\tFAIL\t%s\t0\t%s\n" "$EP" "$SID" "$DT" "$(date +%Y-%m-%dT%H:%M:%S)" >> "$STATE"
    echo "[$(date +%H:%M:%S)] ❌ $EP/$SID FAILED after ${DT}s" | tee -a "$LOG"
  fi
done < <(/usr/bin/env python3 - "$LIST" <<'PY'
import json, sys
for x in json.load(open(sys.argv[1])):
    print(str(x["ep"])+"\t"+str(x["shot"]))
PY
)
echo "=== 批量重跑 结束 $(date) ===" | tee -a "$LOG"
echo "--- 统计 ---"
awk -F'\t' 'NR>1{c[$3]++} END{for(k in c) print k": "c[k]}' "$STATE"
