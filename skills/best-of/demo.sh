#!/usr/bin/env bash
# best-of demo —— 造两个候选目录，演示取优
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${1:-}"

if [ -z "$SRC" ]; then
  echo "用法: bash demo.sh <含多个mp4的目录>"
  echo
  echo "示例："
  echo "  bash demo.sh ../../../state/projects/xianxia-12/assets/E01/h3video"
  exit 2
fi

TMP=$(mktemp -d)
mkdir -p "$TMP/a" "$TMP/b"
# 把前 3 个复制成两份候选（真实场景是同镜不同版本，这里演示分组逻辑）
i=0
for f in "$SRC"/*.mp4; do
  i=$((i+1))
  [ $i -gt 3 ] && break
  cp "$f" "$TMP/a/"
  cp "$f" "$TMP/b/"
done

echo "候选目录: $TMP/a  $TMP/b"
python3 "$HERE/scripts/best_of.py" "$TMP/a" "$TMP/b" -o "$TMP/out" --dry-run
rm -rf "$TMP"
