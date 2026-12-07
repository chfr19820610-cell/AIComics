#!/usr/bin/env bash
# E01 35 镜新版生成（SOP v1.0）
# 用法: bash scripts/run_e01_v1.sh
# 前提: h3stream 空闲（E02 跑完后）
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

EP=E01
# 2026-11-30: 优先用长版分镜表（183s），没有则用标准版
SB=state/projects/xianxia-12/storyboards/${EP}_v1_long.json
[ -f "$SB" ] || SB=state/projects/xianxia-12/storyboards/${EP}_v1.json
PF=state/projects/xianxia-12/prompts/${EP}_35_en_v1.json

echo "=== E01 35 镜生成（SOP v1.0）==="

# 1) 并行保护
if pgrep -f "h3stream.cli generate" >/dev/null; then
  echo "h3stream 正在跑，不能并行。等 E02 跑完再来。"
  exit 1
fi

# 2) 前置检查
echo "[1] 前置检查"
.venv/bin/python scripts/check_storyboard.py "$EP" --all || { echo "检查未通过，中止"; exit 1; }

# 3) 生成
echo
echo "[2] 开始生成 35 镜"
.venv/bin/python scripts/chain_generate.py "$EP" $(seq -f "S%02g" 1 35) --anchor-first --use-llm

echo
echo "[3] 生成完成"
ls /tmp/chain_${EP}/*.mp4 2>/dev/null | wc -l | xargs echo "  产物: "
echo
echo "下一步: 取优与交付"
echo "  .venv/bin/python scripts/best_of.py $EP /tmp/chain_$EP"
echo "  EP=$EP NEWDIR=/tmp/chain_$EP bash scripts/finish_e01.sh"