#!/usr/bin/env bash
# motion-gate demo —— 用仓库自带的一镜做示例
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VIDEO="${1:-}"

if [ -z "$VIDEO" ]; then
  echo "用法: bash demo.sh <某个mp4>"
  echo
  echo "示例（用 AIComics 里的一镜）："
  echo "  bash demo.sh ../../../state/projects/xianxia-12/assets/E01/h3video/E01_S09_h3.mp4"
  exit 2
fi

python3 "$HERE/scripts/motion_gate.py" "$VIDEO"
