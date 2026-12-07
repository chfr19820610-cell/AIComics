#!/usr/bin/env bash
# 监控 E01 批量：检测完成 / 进程死亡 / 进度停滞，三种异常都告警。绝不自动回灌。
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

EP="${EP:-E01}"
NEWDIR="${NEWDIR:-/tmp/chain_E01}"
LOG=/tmp/watch_${EP}.log
RPT=/tmp/${EP}_ready_report.txt
ALERT=/tmp/${EP}_ALERT.txt

echo "[$(date +%H:%M:%S)] 监控启动（含进程存活检测）" >> "$LOG"

LAST_N=-1
STALL_MIN=0
while true; do
  N=$(ls "$NEWDIR"/${EP}_S*_16s.mp4 2>/dev/null | wc -l | tr -d " ")
  ALIVE=$(pgrep -f "chain_generate.py ${EP}" | head -1 || true)
  H3=$(pgrep -f "h3stream.cli generate" | head -1 || true)

  if [ "$N" -ge 70 ]; then
    echo "[$(date +%H:%M:%S)] 全部 $N 镜就绪，开始体检" >> "$LOG"
    {
      echo "=========================================="
      echo " $EP 就绪报告  $(date "+%Y-%m-%d %H:%M:%S")"
      echo "=========================================="
      bash scripts/finish_e01.sh 2>&1
      echo
      echo "下一步（需人工确认）：bash scripts/finish_e01.sh --apply"
    } > "$RPT" 2>&1
    echo "[$(date +%H:%M:%S)] 报告已写入 $RPT" >> "$LOG"
    exit 0
  fi

  if [ -z "$ALIVE" ] && [ -z "$H3" ]; then
    {
      echo "[$(date +%H:%M:%S)] 进程已退出但只完成 $N/70"
      echo "chain_generate PID: ${ALIVE:-无}"
      echo "h3stream PID: ${H3:-无}"
    } > "$ALERT"
    echo "[$(date +%H:%M:%S)] 已写告警 $ALERT" >> "$LOG"
    exit 2
  fi

  if [ "$N" -eq "$LAST_N" ]; then
    STALL_MIN=$((STALL_MIN + 2))
    # 2026-11-29 调整：原阈值 30 分钟太敏感——单镜生成需 25.4 分钟，
    # 连续 30 分钟无新产物是正常现象（还在跑同一镜），会误报。
    # 改为 45 分钟（一个镜的完整周期 + 20 分钟缓冲）。
    if [ "$STALL_MIN" -ge 45 ]; then
      echo "[$(date +%H:%M:%S)] 进度停滞 ${STALL_MIN} 分钟（$N/70），进程 ${ALIVE:-无}" >> "$LOG"
      STALL_MIN=0
    fi
  else
    LAST_N=$N
    STALL_MIN=0
  fi

  sleep 120
done