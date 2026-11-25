#!/usr/bin/env bash
# ${EP} v2 生成（按 first_frame_plan.json 选首帧，不再盲目链式）
#
# 为什么不用链式（SOP §29.4/§29.11）：
#   ${EP} 是电影化快切分镜，70 镜有 33 个景别突变。盲接上一镜末帧会导致
#   S05「巨脸占满屏、人缩成小点」这类崩坏，也会把场景切换镜锁死在旧场景。
#   改为每镜按内容选首帧：有角色→定妆照，环境镜→场景图，其余→无首帧。
#
# 用法：
#   bash scripts/gen_e01_v2_plan.sh              # 全部未生成的镜
#   bash scripts/gen_e01_v2_plan.sh 5 12         # 只跑 S05-S12
#   bash scripts/gen_e01_v2_plan.sh --force 3 3  # 强制重做 S03
set -u

EP=${1:?用法: gen_ep_v2_plan.sh <EP> [START] [END] [--force]}
shift

ROOT=/Users/eric/Desktop/hermes
H3=$ROOT/tools/minimax-h3-stream-mac
AC=$ROOT/AlComics
D=$AC/state/projects/xianxia-12
OUT=$D/assets/${EP}/h3video
PLAN=$D/runs/${EP}/first_frame_plan.json
LOG=$D/logs/${EP}_v2_gen.log
mkdir -p "$OUT" "$(dirname "$LOG")"

FORCE=0
if [ "${1:-}" = "--force" ]; then FORCE=1; shift; fi
START=${1:-1}
END=${2:-70}

cd "$H3" || exit 1

# 参数门禁：低于官方推荐值直接拒绝开跑（2026-11-25 事故后加）
"$AC/.venv/bin/python" "$AC/scripts/validate_gen_params.py" \
  --steps 16 --width 640 --height 384 || {
  echo "❌ 参数不合规，中止" >&2; exit 1; }
echo "=== ${EP} v2（首帧方案版）S$(printf %02d $START)-S$(printf %02d $END) force=$FORCE ===" | tee -a "$LOG"

for i in $(seq "$START" "$END"); do
  SID=$(printf "S%02d" "$i")
  MP4=$OUT/${EP}_${SID}_h3.mp4
  if [ -f "$MP4" ] && [ "$FORCE" -eq 0 ]; then
    echo "[$(date +%H:%M:%S)] $SID 已存在，跳过" | tee -a "$LOG"
    continue
  fi

  # 从方案取首帧
  FF=$(/usr/bin/env python3 - "$PLAN" "$SID" <<'PY'
import json, sys
plan = json.load(open(sys.argv[1], encoding="utf-8"))
v = plan.get(sys.argv[2], {})
p = v.get("path")
print(p if p else "")
PY
)
  REASON=$(/usr/bin/env python3 - "$PLAN" "$SID" <<'PY'
import json, sys
plan = json.load(open(sys.argv[1], encoding="utf-8"))
print(plan.get(sys.argv[2], {}).get("reason", "?"))
PY
)

  read -r FRAMES PROMPT <<<"$(/usr/bin/env python3 - "$SID" <<'PY'
import json, sys
sid = sys.argv[1]
D = "/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12"
align = json.load(open(f"{D}/runs/${EP}/alignment.json", encoding="utf-8"))
p = next(x for x in align["plan"] if x["shot_id"] == sid)
frames = int(round(float(p["actual_sec"]) * 24))
while frames % 17 != 5:
    frames += 1
pr = json.load(open(f"{D}/prompts/${EP}_70_en_v2.json", encoding="utf-8"))[sid]
print(frames, pr.replace("\n", " "))
PY
)"
  SECS=$(/usr/bin/env python3 -c "print(f'{$FRAMES/24:.4f}')")

  if [ -d "runs/${EP}v2_$SID" ]; then rm -rf "runs/${EP}v2_$SID"; fi

  echo "[$(date +%H:%M:%S)] 🎬 $SID frames=$FRAMES (${SECS}s) first_frame=${REASON} (${FF:-none})" | tee -a "$LOG"
  ARGS=(generate --model-dir models --width 640 --height 384
        --seconds "$SECS" --steps 16 --i-understand-experimental --audio
        --prompt "$PROMPT" --output "$MP4" --run-dir "runs/${EP}v2_$SID")
  if [ -n "$FF" ]; then ARGS+=(--first-frame "$FF"); fi
  if .venv/bin/python -m h3stream.cli "${ARGS[@]}" >>"$LOG" 2>&1; then
    echo "[$(date +%H:%M:%S)] ✅ $SID 完成" | tee -a "$LOG"
  else
    echo "[$(date +%H:%M:%S)] ❌ $SID 失败" | tee -a "$LOG"
  fi
done

echo "=== 结束 ===" | tee -a "$LOG"
ls "$OUT"/${EP}_S*_h3.mp4 2>/dev/null | wc -l | xargs echo "镜数:"
