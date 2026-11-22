#!/usr/bin/env bash
# E01 v2 重制：fl2va 链式生成 70 镜（首帧锚定 + 原生音频）
#
# 关键差异（相对旧版）：
#   1. 每镜都带 --audio（旧版漏了，导致 93% 静音）
#   2. S01 用 ComfyUI 生成的环境图作首帧，保证风格起点正确
#   3. S02 起用「上一镜末帧」作首帧（fl2va 链，角色跨镜一致）
#   4. prompt 用 E01_70_en_v2.json（含角色锚定 + 声音描述 + 无 Q 版词）
#
# 用法：
#   bash scripts/gen_e01_v2_chain.sh            # 全 70 镜
#   bash scripts/gen_e01_v2_chain.sh 1 5        # 只跑 S01-S05
set -u

ROOT=/Users/eric/Desktop/hermes
H3=$ROOT/tools/minimax-h3-stream-mac
D=$ROOT/AlComics/state/projects/xianxia-12
OUT=$D/assets/E01/h3video
KF_DIR=$D/runs/E01/keyframes
LOG=$D/logs/e01_v2_gen.log
mkdir -p "$OUT" "$KF_DIR" "$(dirname "$LOG")"

ENV_KF=$ROOT/AlComics/state/comfyui_real_output/e01_s01_env_00001_.png
COURT_KF=$ROOT/AlComics/state/comfyui_real_output/e01_s02_court_00001_.png
START=${1:-1}
END=${2:-70}

cd "$H3" || exit 1
echo "=== E01 v2 链式生成 S$(printf %02d $START) - S$(printf %02d $END) ===" | tee -a "$LOG"

for i in $(seq "$START" "$END"); do
  SID=$(printf "S%02d" "$i")
  MP4=$OUT/E01_${SID}_h3.mp4
  if [ -f "$MP4" ]; then
    echo "[$(date +%H:%M:%S)] $SID 已存在，跳过" | tee -a "$LOG"
    continue
  fi

  # 首帧策略（关键）：场景切换点用独立环境图，同场景内才链式承接。
  # 若在切换点也接上一镜末帧，fl2va 会把新场景"锁死"在旧场景里
  # （实测 S02 本该切到演武场，接了 S01 末帧后仍是山门云海，已归档）。
  if [ "$i" -eq 1 ]; then
    FF="$ENV_KF"
  elif [ "$i" -eq 2 ]; then
    FF="$COURT_KF"        # 场景切换：山门外景 → 演武场
  else
    PREV=$(printf "S%02d" $((i-1)))
    PREV_MP4=$OUT/E01_${PREV}_h3.mp4
    FF=$KF_DIR/E01_${PREV}_last.png
    if [ ! -f "$FF" ]; then
      ffmpeg -y -hide_banner -loglevel error -sseof -0.1 -i "$PREV_MP4" \
        -frames:v 1 "$FF" 2>/dev/null
    fi
    if [ ! -f "$FF" ]; then
      echo "[$(date +%H:%M:%S)] ⚠️ $SID 缺上一镜末帧，退回无首帧" | tee -a "$LOG"
      FF=""
    fi
  fi

  # 取 frames 与 prompt
  read -r FRAMES PROMPT <<<"$(/usr/bin/env python3 - "$SID" <<'PY'
import json, sys
sid = sys.argv[1]
D = "/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12"
align = json.load(open(f"{D}/runs/E01/alignment.json", encoding="utf-8"))
p = next(x for x in align["plan"] if x["shot_id"] == sid)
frames = int(round(float(p["actual_sec"]) * 24))
# H3 要求 17n+5 网格
while frames % 17 != 5:
    frames += 1
pr = json.load(open(f"{D}/prompts/E01_70_en_v2.json", encoding="utf-8"))[sid]
print(frames, pr.replace("\n", " "))
PY
)"
  SECS=$(/usr/bin/env python3 -c "print(f'{$FRAMES/24:.4f}')")

  # 清掉旧 run 目录：prompt 或首帧变化后，残留 state 会导致
  # "existing run state belongs to a different request" 而直接失败
  if [ -d "runs/e01v2_$SID" ]; then
    rm -rf "runs/e01v2_$SID"
    echo "[$(date +%H:%M:%S)] 🧹 清理旧 run: e01v2_$SID" | tee -a "$LOG"
  fi

  echo "[$(date +%H:%M:%S)] 🎬 $SID frames=$FRAMES (${SECS}s) first_frame=${FF:-none}" | tee -a "$LOG"
  ARGS=(generate --model-dir models --width 512 --height 384
        --seconds "$SECS" --steps 8 --i-understand-experimental --audio
        --prompt "$PROMPT" --output "$MP4" --run-dir "runs/e01v2_$SID")
  if [ -n "$FF" ]; then
    ARGS+=(--first-frame "$FF")
  fi
  if .venv/bin/python -m h3stream.cli "${ARGS[@]}" >>"$LOG" 2>&1; then
    echo "[$(date +%H:%M:%S)] ✅ $SID 完成" | tee -a "$LOG"
  else
    echo "[$(date +%H:%M:%S)] ❌ $SID 失败" | tee -a "$LOG"
  fi
done

echo "=== 全部结束 ===" | tee -a "$LOG"
ls -la "$OUT"/E01_S*_h3.mp4 2>/dev/null | wc -l | xargs echo "已生成镜数:"
