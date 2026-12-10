#!/usr/bin/env bash
# 全量重跑 35 镜 —— 串行、断点续跑、单镜失败不影响后续
#
# 用法：
#   bash scripts/rerun_all.sh E01              # 从 S01 跑到 S35
#   bash scripts/rerun_all.sh E01 S16 S27      # 只跑指定几镜
#   bash scripts/rerun_all.sh E01 --from S20   # 从 S20 开始
#
# 特性：
# - h3stream 必须串行（Apple M4 32GB 内存约束），脚本强制单线程
# - 断点续跑：已有产物且非空的镜直接跳过（除非 --force）
# - 单镜失败不中断（记录后继续下一镜）
# - 每镜完成立即复制到 best_of / normalized / h3video
set -uo pipefail

ROOT="/Users/eric/Desktop/hermes/AlComics"
H3="/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac"
DEST="$ROOT/state/projects/xianxia-12/assets/E01"
PY="$ROOT/.venv/bin/python"

EP="${1:-E01}"
shift || true

FORCE=0
FROM=""
SHOTS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --force) FORCE=1; shift ;;
    --from) FROM="$2"; shift 2 ;;
    *) SHOTS+=("$1"); shift ;;
  esac
done

# 默认全 35 镜
if [ ${#SHOTS[@]} -eq 0 ]; then
  for i in $(seq -w 1 35); do SHOTS+=("S$i"); done
fi

# --from 过滤
if [ -n "$FROM" ]; then
  FILTERED=()
  HIT=0
  for s in "${SHOTS[@]}"; do
    [ "$s" = "$FROM" ] && HIT=1
    [ $HIT -eq 1 ] && FILTERED+=("$s")
  done
  SHOTS=("${FILTERED[@]}")
fi

LOG="$ROOT/state/projects/xianxia-12/logs/rerun_all_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$(dirname "$LOG")"

say() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG"; }

export H3_W=768 H3_H=448 H3_NO_FIRST_FRAME=1

say "===== 全量重跑 ${EP}：${#SHOTS[@]} 镜 ====="
say "日志: $LOG"

OK=0; SKIP=0; FAIL=0
TOTAL=${#SHOTS[@]}
IDX=0

for sid in "${SHOTS[@]}"; do
  IDX=$((IDX+1))
  RUN_DIR="$H3/runs/chainv6_${EP}_${sid}"
  OUT="$ROOT/state/projects/xianxia-12/runs/${EP}/shots/${sid}.mp4"

  # 断点续跑：已有产物且非空就跳过
  if [ $FORCE -eq 0 ] && [ -s "$OUT" ]; then
    say "[$IDX/$TOTAL] $sid 已有产物，跳过（--force 可强制重跑）"
    SKIP=$((SKIP+1))
    continue
  fi

  say "[$IDX/$TOTAL] $sid 开始"
  rm -rf "$RUN_DIR"

  cd "$ROOT"
  if ! $PY scripts/chain_generate.py "$EP" "$sid" >> "$LOG" 2>&1; then
    say "[$IDX/$TOTAL] $sid ❌ 生成失败"
    FAIL=$((FAIL+1))
    continue
  fi

  SRC="/tmp/chain_${EP}/${EP}_${sid}_16s.mp4"
  if [ ! -s "$SRC" ]; then
    say "[$IDX/$TOTAL] $sid ❌ 产物缺失: $SRC"
    FAIL=$((FAIL+1))
    continue
  fi

  # 立即落到三处产物目录
  mkdir -p "$ROOT/state/projects/xianxia-12/runs/${EP}/shots"
  cp "$SRC" "$OUT"
  cp "$SRC" "$DEST/best_of/${EP}_${sid}_best.mp4"
  cp "$SRC" "$DEST/h3video/${EP}_${sid}_h3.mp4"
  OK=$((OK+1))
  say "[$IDX/$TOTAL] $sid ✅ 完成（累计 成功$OK 跳过$SKIP 失败$FAIL）"
done

say "===== 结束：成功 $OK / 跳过 $SKIP / 失败 $FAIL / 共 $TOTAL ====="
say "下一步：python scripts/normalize_resolution.py && bash scripts/finish_ep_v2.sh $EP"
exit 0
