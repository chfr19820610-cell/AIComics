#!/usr/bin/env bash
# E01 失败镜专项重跑
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

# 18 个失败镜（2026-11-30 首次生成结果）
FAILED="S03 S06 S08 S12 S14 S16 S17 S18 S21 S23 S25 S26 S27 S28 S29 S30 S31 S33"

DRY=0
[ "${1:-}" = "--dry" ] && DRY=1

echo "=== E01 失败镜专项重跑 ==="
echo "失败镜: $FAILED"
echo

MV=0
for sid in $FAILED; do
  MV=$((MV + 1))
  echo "[$MV] $sid"
  if [ "$DRY" = "1" ]; then
    echo "  (dry)"
    continue
  fi
  OLD="/tmp/chain_E01/E01_${sid}_16s.mp4"
  if [ -f "$OLD" ]; then
    mv "$OLD" "/tmp/chain_E01/E01_${sid}_16s.mp4.bak1"
  fi
  .venv/bin/python scripts/chain_generate.py E01 "$sid" --anchor-first --use-llm 2>&1 | tail -6
  echo
done

echo "=== 完成 ==="
for sid in $FAILED; do
  N="/tmp/chain_E01/E01_${sid}_16s.mp4"
  B="/tmp/chain_E01/E01_${sid}_16s.mp4.bak1"
  [ -f "$N" ] && echo "  $sid 新 $(du -h "$N" | cut -f1)  旧 $([ -f "$B" ] && du -h "$B" | cut -f1 || echo -)"
done