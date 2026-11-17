#!/bin/bash
# P6 音画对齐批量生成：按 alignment.json 的精确 frames 生成
# 特性：先 TTS 定时长 → 按帧生成 → 字幕天然对齐 → 逐集合成
set -u

H3=/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac
D=/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12
B=/Users/eric/Desktop/hermes/AlComics
PY=$B/.venv/bin/python
# 日志放项目内：原先在 /tmp，机器重启即丢，事后无法复盘失败原因。
mkdir -p "$D/logs"
LOG="$D/logs/p6_align.log"

STYLE="2d anime, flat cel shading, bold black outlines, hand-drawn animation, Japanese anime style, xianxia wuxia, animation frames"
ANTI="serious tone, dramatic, not chibi, realistic proportional anatomy, mature anime proportions"

log() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

main() {
  log "========== P6 音画对齐批量开始 =========="
  local done=0 fail=0

  for ep in E01 E02 E03 E04 E05 E06 E07 E08 E09 E10 E11 E12; do
    log ""
    log "===== $ep 对齐准备 ====="
    local align="$D/runs/$ep/alignment.json"
    # 1) 生成对齐计划（已有则跳过，避免重复加载 TTS 模型 2m53s）
    if [ -f "$align" ]; then
      log "  ⏭ 对齐计划已存在，跳过 TTS 重算"
    else
      # TTS 必须离线运行：piper 的 g2pw 会经 transformers 尝试连 huggingface.co，
      # 直连无路由 → 卡到超时才落盘，且留下残缺 wav。HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE
      # 让它在本地解析，实测 2m19s 完成（对比 600s 超时）。
      # 重试 3 次而不是一次就跳：对齐失败会连带跳过该集全部 70 镜。
      local a_try=0
      while [ ! -f "$align" ] && [ "$a_try" -lt 3 ]; do
        a_try=$((a_try+1))
        log "  🔧 生成对齐计划（第 $a_try/3 次）"
        HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
          $PY "$B/scripts/align_episode.py" "$ep" --tts >> "$LOG" 2>&1
        [ -f "$align" ] || sleep 10
      done
    fi
    if [ ! -f "$align" ]; then
      log "  ❌❌ $ep 对齐失败（重试 3 次）——整集 70 镜被跳过，需人工介入"
      fail=$((fail+1)); continue
    fi

    mkdir -p "$D/assets/$ep/h3video"
    local count=$($PY -c "import json;print(len(json.load(open('$align'))['plan']))")
    log "  $ep: $count 镜待生成"

    # 生成前风险扫描（§23 元语言→假字幕 / §26 Q版内容词 / §17 无人物特写→3D）。
    # 每镜 12 分钟，7 小时内无法回看，所以把已知坑前置到生成之前。
    if ! $PY "$B/scripts/precheck_generation.py" "$ep" >> "$LOG" 2>&1; then
      log "  ⚠️ $ep 生成前扫描有阻塞项，详见日志（仍继续生成）"
    fi

    # 2) 按 alignment 的 frames 逐镜生成
    for i in $(seq 0 $((count-1))); do
      local row=$($PY -c "
import json
p=json.load(open('$align'))['plan'][$i]
pr=json.load(open('$D/prompts/${ep}_70_en.json'))
print(f\"{p['shot_id']}\t{p['frames']}\t{pr.get(p['shot_id'],'')}\")
" 2>/dev/null)
      local sid=$(echo "$row" | cut -f1)
      local frames=$(echo "$row" | cut -f2)
      local en=$(echo "$row" | cut -f3-)
      [ -z "$sid" ] && continue
      [ -z "$en" ] && { log "  ⚠️ $sid 无 prompt"; continue; }

      local out="$D/assets/$ep/h3video/${ep}_${sid}_h3.mp4"
      [ -s "$out" ] && { log "  ⏭ $sid 已有"; continue; }

      log "🎬 $ep/$sid frames=$frames ($((i+1))/$count)"
      local attempt=0
      local max_attempts=3
      while [ $attempt -lt $max_attempts ]; do
        attempt=$((attempt+1))
        [ $attempt -gt 1 ] && log "  🔄 第 $attempt 次尝试（续传）"
        cd "$H3" && .venv/bin/h3stream generate --model-dir models \
          --width 512 --height 384 --frames "$frames" --steps 8 \
          --i-understand-experimental \
          --prompt "$STYLE, $ANTI, $en" \
          --output "$out" --run-dir "runs/p6_${ep}_${sid}" >> "$LOG" 2>&1
        if [ -s "$out" ]; then
          break
        fi
        log "  ⚠️ 第 $attempt 次失败"
        sleep 5
      done
      if [ -s "$out" ]; then
        done=$((done+1)); log "  ✅ $(du -h "$out" | cut -f1)"
      else
        fail=$((fail+1)); log "  ❌ 最终失败（已试 $max_attempts 次）"
      fi
    done

    # 2.5) 合成前补漏（本集缺失镜补跑）
    log "===== $ep 补漏检查 ====="
    $PY "$B/scripts/fill_gaps.py" --ep "$ep" --run >> "$LOG" 2>&1
    local gap_rc=$?
    [ $gap_rc -ne 0 ] && log "  ⚠️ 补漏后仍有缺失（继续合成，缺镜会被跳过）"

    # 3) 合成
    log "===== $ep 合成 ====="
    # 合成前置检查：一集 70 镜跑约 14 小时，若到合成才发现缺镜/时长错位就白跑一半
    if ! $PY "$B/scripts/precheck_episode.py" "$ep" >> "$LOG" 2>&1; then
      log "  ⚠️ $ep 合成前置检查有未通过项（详见日志），仍尝试合成"
    fi
    $PY "$B/scripts/rebuild_episode.py" "$ep" >> "$LOG" 2>&1
    if [ -f "$D/runs/$ep/cut/final_r2.mp4" ]; then
      cp "$D/runs/$ep/cut/final_r2.mp4" "$D/assets/$ep/${ep}_H3_REAL.mp4"
      log "  ✅ 成片: assets/$ep/${ep}_H3_REAL.mp4"
    fi
  done

  log ""
  log "========== P6 结束: 成功 $done 失败 $fail =========="
}

main
