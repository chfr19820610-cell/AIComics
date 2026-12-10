#!/usr/bin/env bash
# 回滚到 v2 备份 —— 全量重做失败时一键恢复
#
# 用法：
#   bash scripts/rollback_v2.sh            # 列出可用备份
#   bash scripts/rollback_v2.sh 20261210_115045   # 恢复到指定时间戳
set -uo pipefail

DEST="/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12/assets/E01"
cd "$DEST" || exit 1

if [ $# -eq 0 ]; then
  echo "可用的 v2 备份："
  ls -d h3video_v2_bak_* 2>/dev/null | sed 's/h3video_v2_bak_/  /' || echo "  （无）"
  echo
  echo "用法: bash scripts/rollback_v2.sh <时间戳>"
  exit 0
fi

TS="$1"
H3="h3video_v2_bak_$TS"
BO="best_of_v2_bak_$TS"
MV="E01_H3_REAL_v2_bak_$TS.mp4"

echo "=== 确认备份存在 ==="
[ -d "$H3" ] || { echo "  ❌ 缺 $H3"; exit 1; }
echo "  ✅ $H3 ($(ls "$H3"/*.mp4 2>/dev/null | wc -l | tr -d ' ') 个)"
[ -d "$BO" ] && echo "  ✅ $BO ($(ls "$BO"/*.mp4 2>/dev/null | wc -l | tr -d ' ') 个)"
[ -f "$MV" ] && echo "  ✅ $MV ($(du -h "$MV" | cut -f1))"

echo
echo "=== 当前产物先另存（防二次事故）==="
SAFE="pre_rollback_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$SAFE"
cp -a h3video "$SAFE/h3video_current" 2>/dev/null
[ -f E01_H3_REAL.mp4 ] && cp -a E01_H3_REAL.mp4 "$SAFE/"
echo "  已存到 $SAFE/"

echo
echo "=== 恢复 ==="
rm -rf h3video && cp -a "$H3" h3video
echo "  h3video: $(ls h3video/*.mp4 2>/dev/null | wc -l | tr -d ' ') 个"

if [ -d "$BO" ]; then
  rm -rf best_of && cp -a "$BO" best_of
  echo "  best_of: $(ls best_of/*.mp4 2>/dev/null | wc -l | tr -d ' ') 个"
fi

if [ -f "$MV" ]; then
  cp -a "$MV" E01_H3_REAL.mp4
  echo "  成片: $(du -h E01_H3_REAL.mp4 | cut -f1)"
fi

echo
echo "=== 验证 ==="
cd /Users/eric/Desktop/hermes/AlComics
.venv/bin/python scripts/best_of_e01.py --dry-run 2>&1 | tail -2
echo
echo "回滚完成。如需撤销，产物在 $SAFE/"
