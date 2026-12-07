#!/usr/bin/env bash
# 坏镜批量重跑器（支持 prompt 版本切换 / 断点续传）
# 与 rerun_broken.sh 的区别：多一个 prompt 版本参数，便于 batch1b 用过暗镜的 _v3 提示词。
# 用法: bash scripts/rerun_broken_pv.sh <list.json> <outdir> [limit] [v2|v3]
set -u
LIST_ARG=${1:?用法: rerun_broken_pv.sh <list.json> <outdir> [limit] [v2|v3]}
OUT=${2:?需要输出目录}
LIMIT=${3:-0}
PROMPT_VER=${4:-v2}
LIST=$(cd "$(dirname "$LIST_ARG")" && pwd)/$(basename "$LIST_ARG")
mkdir -p "$OUT" && OUT=$(cd "$OUT" && pwd)
[ -f "$LIST" ] || { echo "❌ 清单不存在: $LIST" >&2; exit 1; }

ROOT=/Users/eric/Desktop/hermes
H3=$ROOT/tools/minimax-h3-stream-mac
AC=$ROOT/AlComics
D=$AC/state/projects/xianxia-12
LOG=$OUT/rerun_${PROMPT_VER}.log
STATE=$OUT/state_${PROMPT_VER}.tsv
[ -f "$STATE" ] || printf "ep\tshot\tstatus\tsecs\tsize\tts\n" > "$STATE"

cd "$H3" || exit 1
"$AC/.venv/bin/python" "$AC/scripts/validate_gen_params.py" --steps 16 --width 640 --height 384 \
  || { echo "❌ 参数不合规" >&2; exit 1; }

TOTAL=$(/usr/bin/env python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))))" "$LIST")
echo "=== 批量重跑 开始 $(date) 清单 $LIST 共 $TOTAL 镜 prompt=$PROMPT_VER 输出 $OUT ===" | tee -a "$LOG"

i=0
while IFS=$'\t' read -r EP SID; do
  i=$((i+1))
  if [ "$LIMIT" -gt 0 ] && [ "$i" -gt "$LIMIT" ]; then echo "[限流] 到达 $LIMIT 镜，停止"; break; fi
  MP4=$OUT/${EP}_${SID}_16s.mp4
  if [ -f "$MP4" ] && [ -s "$MP4" ]; then
    echo "[$(date +%H:%M:%S)] $i/$TOTAL $EP/$SID 已存在，跳过" | tee -a "$LOG"; continue
  fi
  read -r FRAMES PROMPT <<<"$(/usr/bin/env python3 - "$EP" "$SID" "$PROMPT_VER" <<'PY'
import json, sys
EP, sid, pv = sys.argv[1], sys.argv[2], sys.argv[3]
D = "/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12"
align = json.load(open(D+"/runs/"+EP+"/alignment.json", encoding="utf-8"))
p = next(x for x in align["plan"] if x["shot_id"] == sid)
frames = int(round(float(p["actual_sec"]) * 24))
while frames % 17 != 5:
    frames += 1
pr = json.load(open(D+"/prompts/"+EP+"_70_en_"+pv+".json", encoding="utf-8"))[sid]
print(frames, pr.replace("\n", " "))
PY
)"
  SECS=$(/usr/bin/env python3 -c "print(f'{$FRAMES/24:.4f}')")
  T0=$(date +%s)
  echo "[$(date +%H:%M:%S)] 🎬 $i/$TOTAL $EP/$SID frames=$FRAMES (${SECS}s) pv=$PROMPT_VER" | tee -a "$LOG"
  ARGS=(generate --model-dir models --width 640 --height 384
        --seconds "$SECS" --steps 16 --i-understand-experimental --audio
        --prompt "$PROMPT" --output "$MP4" --run-dir "runs/rerun16${PROMPT_VER}_${EP}_${SID}")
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
awk -F'\t' 'NR>1{c[$3]++} END{for(k in c) print k": "c[k]}' "$STATE"
