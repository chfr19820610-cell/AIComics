#!/usr/bin/env bash
# prompt-doctor demo —— 零依赖，直接用系统 python3
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== 反面例子（会被检出）==="
python3 "$HERE/scripts/prompt_doctor.py" \
  "Medium shot of Zhao Qian turns and strides off fixed camera" || true

echo
echo "=== 正面例子（应该 PASS）==="
python3 "$HERE/scripts/prompt_doctor.py" \
  "Medium shot of Zhao Qian plants his feet and thrusts out a palm strike, robe hem snapping outward" || true
