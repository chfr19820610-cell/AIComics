#!/usr/bin/env bash
# E01 全量跑完后的一键交付流程
# 用法: bash scripts/finish_e01.sh [--apply]
#   不带 --apply: 只做体检与取优报告（零修改）
#   带 --apply:   取优 -> 回灌 -> 合成 -> 门禁
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

EP="${EP:-E01}"
NEWDIR="${NEWDIR:-/tmp/chain_E01}"
APPLY=0
[ "${1:-}" = "--apply" ] && APPLY=1

echo "=========================================="
echo " $EP 交付流程  ($(date +%H:%M:%S))"
echo "=========================================="

# 0) 完整性检查（2026-11-29：镜数动态读分镜表，不再硬编码 70）
EXPECT=70
SB="state/projects/xianxia-12/storyboards/${EP}_v1.json"
if [ -f "$SB" ]; then
  EXPECT=$(.venv/bin/python -c "import json;print(len(json.load(open('$SB'))['shots']))" 2>/dev/null || echo 70)
fi
N=$(ls "$NEWDIR"/${EP}_S*_16s.mp4 2>/dev/null | wc -l | tr -d " ")
echo "[0] 产物完整性: $N / $EXPECT"
if [ "$N" -lt "$EXPECT" ]; then
  echo "    ⚠️ 未跑完，后续步骤需等全部 $EXPECT 镜就绪"
  [ "$APPLY" = "1" ] && { echo "    已中止（--apply 要求 $EXPECT/$EXPECT）"; exit 1; }
fi

# 1) 取优报告
echo
echo "[1] 逐镜取优报告"
.venv/bin/python scripts/best_of.py "$EP" "$NEWDIR" | tail -6

# 2) 落盘取优结果
if [ "$APPLY" = "1" ]; then
  echo
  echo "[2] 落盘取优结果"
  .venv/bin/python scripts/best_of.py "$EP" "$NEWDIR" --apply | tail -3
  BEST="$NEWDIR/bestof"
  # 改名 _best.mp4 -> _16s.mp4 以适配 replace_shots
  TMP=$(mktemp -d)
  for f in "$BEST"/${EP}_S*_best.mp4; do
    b=$(basename "$f" _best.mp4)
    cp "$f" "$TMP/${b}_16s.mp4"
  done
  echo "    已改名 $(ls "$TMP"/*.mp4 | wc -l | tr -d " ") 个文件到临时目录"

  # 3) 回灌
  echo
  echo "[3] 回灌到项目（自动备份）"
  bash scripts/replace_shots.sh "$EP" "$TMP" --apply | tail -6

  # 4) 合成
  echo
  echo "[4] 合成成片"
  bash scripts/finish_ep_v2.sh "$EP" 2>&1 | tail -8

  # 5) 门禁
  echo
  echo "[5] 交付门禁"
  .venv/bin/python scripts/preflight_delivery.py "$EP" --ack-manual 2>&1 | tail -20

  rm -rf "$TMP"
else
  echo
  echo "（未加 --apply，以上仅为体检。确认后执行：bash scripts/finish_e01.sh --apply）"
fi

echo
echo "全部完成 $(date +%H:%M:%S)"