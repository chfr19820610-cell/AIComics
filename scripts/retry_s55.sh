#!/usr/bin/env bash
# S55 专项重跑：用 v5 prompt 重生成，对比三版选最优
# 用法: bash scripts/retry_s55.sh
#   前提: E01 批量已结束（h3stream 不能并行）
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

EP=E01
SID=S55
PY=/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/.venv/bin/python
OUT=/tmp/s55_retry
mkdir -p "$OUT"

# 并行保护
if pgrep -f "h3stream.cli generate" >/dev/null; then
  echo "❌ h3stream 正在跑，不能并行。等批量结束再来。"
  exit 1
fi

echo "=== 1) 抽出 S54 末帧作为 S55 的承接首帧 ==="
python3 - <<PY
import subprocess, sys
from pathlib import Path
src = Path("/tmp/chain_E01/E01_S54_16s.mp4")
dst = Path("$OUT/S54_last.png")
if not src.exists():
    print("S54 产物不存在，改用无首帧"); sys.exit(0)
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-sseof","-0.1",
                "-i",str(src),"-frames:v","1","-update","1",str(dst)], check=True)
print("末帧已抽:", dst, dst.stat().st_size if dst.exists() else "FAIL")
PY

FF="--first-frame $OUT/S54_last.png"
[ -f "$OUT/S54_last.png" ] || FF=""

echo
echo "=== 2) 用 v5 prompt 重生成 S55 ==="
$PY -m h3stream.cli generate \
  --model-dir /Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/models \
  --width 640 --height 384 --seconds 3.0417 --steps 16 \
  --i-understand-experimental --audio \
  --prompt "$(python3 -c "import json;print(json.load(open('state/projects/xianxia-12/prompts/E01_70_en_v5.json'))['S55'])")" \
  $FF \
  --output "$OUT/E01_S55_v5.mp4" \
  --run-dir /Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/runs/s55_v5

echo
echo "=== 3) 四版本对比 ==="
.venv/bin/python - <<PY
import sys, os
sys.path.insert(0, "scripts")
from analyze_any import analyze
cands = [("v5(新prompt)", "$OUT/E01_S55_v5.mp4"),
         ("v6.1(本轮)", "/tmp/chain_E01/E01_S55_16s.mp4"),
         ("项目当前", "state/projects/xianxia-12/assets/E01/h3video/E01_S55_h3.mp4"),
         ("FL2VA", "/tmp/fl2va_test/E01_S55_fl2va.mp4")]
print(f"{'版本':<16}{'静止':<8}{'跳变':<8}{'后半':<8}判定")
for name, p in cands:
    if not os.path.exists(p):
        print(f"{name:<16}(无文件)"); continue
    m = analyze(p)
    if not m: continue
    print(f"{name:<16}{m['static_pct']:>5}%  {m['jumps']:<6}{m['tail_static_pct']:>5}%  {','.join(m['flags']) or '通过'}")
PY
echo
echo "最佳版确定后：替换到项目并重跑门禁"