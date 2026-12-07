#!/usr/bin/env bash
# 12 集批量生成（SOP v1.0 35 镜版）
# 用法: bash scripts/run_batch_v1.sh [起始集] [结束集]
# 默认 E01→E12 串行（h3stream 不能并行）
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

FROM="${1:-01}"
TO="${2:-12}"

echo "=== 12 集批量生成（SOP v1.0）==="
echo "范围: E$FROM → E$TO"
echo

for n in $(seq -f "%02g" "$FROM" "$TO"); do
  EP="E$n"
  echo "=========================================="
  echo " [$EP] $(date +%H:%M:%S)"
  echo "=========================================="

  # 1) 三项检查
  .venv/bin/python scripts/check_storyboard.py "$EP" --all >/dev/null 2>&1
  if [ $? -ne 0 ]; then
    echo "  ✗ 检查未通过，跳过"
    continue
  fi
  echo "  ✓ 检查通过"

  # 2) 并行保护
  if pgrep -f "h3stream.cli generate" >/dev/null; then
    echo "  ⚠️ h3stream 忙，最多等 30 分钟..."
    WAITED=0
    while pgrep -f "h3stream.cli generate" >/dev/null; do
      sleep 60
      WAITED=$((WAITED + 1))
      if [ "$WAITED" -ge 30 ]; then
        echo "  ✗ 等待超时，跳过 $EP"
        continue 2
      fi
    done
  fi

  # 3) 生成
  SHOT=$(ls state/projects/xianxia-12/prompts/${EP}_35_en_v1.json >/dev/null 2>&1 && echo 35 || echo 70)
  echo "  开始生成 $SHOT 镜"
  .venv/bin/python scripts/chain_generate.py "$EP" $(seq -f "S%02g" 1 "$SHOT") --anchor-first --use-llm

  # 4) 取优
  echo
  echo "  取优:"
  .venv/bin/python scripts/best_of.py "$EP" "/tmp/chain_$EP" 2>&1 | tail -3
  echo
  echo "  [$EP] 生成完成 $(date +%H:%M:%S)"
  echo
done

echo "=========================================="
echo " 全部完成 $(date +%H:%M:%S)"
echo "=========================================="