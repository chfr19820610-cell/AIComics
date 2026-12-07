#!/usr/bin/env bash
# E01 v3 重跑器：按 first_frame_plan_v3.json 选首帧 + 16 步/640x384
#
# 为什么单独一个脚本：
#   ① E01 是唯一有首帧方案的集，其余 11 集是纯文生视频
#   ② v3 策略把「动作镜」从定妆照改成无首帧，需要读 plan 才能知道该不该传 --first-frame
#   ③ 输出到 /tmp/rerun_e01/，绝不覆盖原产物
#
# 用法: bash scripts/rerun_e01_v3.sh [list.json]
set -u
LIST_ARG=${1:-/Users/eric/Desktop/hermes/AlComics/lists/e01_must_fix.json}
LIST=$(cd "$(dirname "$LIST_ARG")" && pwd)/$(basename "$LIST_ARG")
[ -f "$LIST" ] || { echo "❌ 清单不存在: $LIST" >&2; exit 1; }

ROOT=/Users/eric/Desktop/hermes
H3=$ROOT/tools/minimax-h3-stream-mac
AC=$ROOT/AlComics
D=$AC/state/projects/xianxia-12
PLAN=$D/runs/E01/first_frame_plan_v3.json
OUT=/tmp/rerun_e01
LOG=$OUT/rerun.log
STATE=$OUT/state.tsv
mkdir -p "$OUT"
[ -f "$PLAN" ] || { echo "❌ 缺 v3 首帧方案: $PLAN" >&2; exit 1; }
[ -f "$STATE" ] || printf "ep\tshot\tftype\tstatus\tsecs\tsize\tts\n" > "$STATE"

cd "$H3" || exit 1
"$AC/.venv/bin/python" "$AC/scripts/validate_gen_params.py" --steps 16 --width 640 --height 384 \
  || { echo "❌ 参数不合规" >&2; exit 1; }

TOTAL=$(/usr/bin/env python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))))" "$LIST")
echo "=== E01 v3 重跑 开始 $(date) 共 $TOTAL 镜 ===" | tee -a "$LOG"

i=0
while IFS=$'\t' read -r SID; do
  i=$((i+1))
  MP4=$OUT/E01_${SID}_16s.mp4
  if [ -f "$MP4" ] && [ -s "$MP4" ]; then
    echo "[$(date +%H:%M:%S)] $i/$TOTAL $SID 已存在，跳过" | tee -a "$LOG"; continue
  fi

  IFS=$'\t' read -r FRAMES PROMPT FTYPE FF <<<"$(/usr/bin/env python3 - "$SID" "$PLAN" "$D" <<'PY'
import json, sys
sid, planp, D = sys.argv[1], sys.argv[2], sys.argv[3]
align = json.load(open(D+"/runs/E01/alignment.json", encoding="utf-8"))
p = next(x for x in align["plan"] if x["shot_id"] == sid)
frames = int(round(float(p["actual_sec"]) * 24))
while frames % 17 != 5:
    frames += 1
pr = json.load(open(D+"/prompts/E01_70_en_v2.json", encoding="utf-8"))[sid]
plan = json.load(open(planp, encoding="utf-8")).get(sid, {})
ff = plan.get("path") or ""
print(f"{frames}\t{pr.replace(chr(10), ' ')}\t{plan.get('type','none')}\t{ff}")
PY
)"
  SECS=$(/usr/bin/env python3 -c "print(f'{$FRAMES/24:.4f}')")
  T0=$(date +%s)
  echo "[$(date +%H:%M:%S)] 🎬 $i/$TOTAL $SID frames=$FRAMES (${SECS}s) first_frame=$FTYPE (${FF:-none})" | tee -a "$LOG"

  ARGS=(generate --model-dir models --width 640 --height 384
        --seconds "$SECS" --steps 16 --i-understand-experimental --audio
        --prompt "$PROMPT" --output "$MP4" --run-dir "runs/e01v3_${SID}")
  if [ -n "$FF" ] && [ -f "$FF" ]; then ARGS+=(--first-frame "$FF"); fi

  if .venv/bin/python -m h3stream.cli "${ARGS[@]}" >>"$LOG" 2>&1; then
    T1=$(date +%s); DT=$((T1-T0)); SZ=$(du -k "$MP4" 2>/dev/null | cut -f1)
    printf "E01\t%s\t%s\tOK\t%s\t%s\t%s\n" "$SID" "$FTYPE" "$DT" "${SZ:-0}" "$(date +%Y-%m-%dT%H:%M:%S)" >> "$STATE"
    echo "[$(date +%H:%M:%S)] ✅ $SID done ${DT}s ${SZ}KB" | tee -a "$LOG"
  else
    T1=$(date +%s); DT=$((T1-T0))
    printf "E01\t%s\t%s\tFAIL\t%s\t0\t%s\n" "$SID" "$FTYPE" "$DT" "$(date +%Y-%m-%dT%H:%M:%S)" >> "$STATE"
    echo "[$(date +%H:%M:%S)] ❌ $SID FAILED after ${DT}s" | tee -a "$LOG"
  fi
done < <(/usr/bin/env python3 - "$LIST" <<'PY'
import json, sys
for x in json.load(open(sys.argv[1])):
    print(x["shot"])
PY
)
echo "=== E01 v3 重跑 结束 $(date) ===" | tee -a "$LOG"
awk -F'\t' 'NR>1{c[$4]++} END{for(k in c) print k": "c[k]}' "$STATE"
