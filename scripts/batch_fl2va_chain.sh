#!/bin/bash
# fl2va 串行承接批量：每镜的首帧 = 上一镜的真实末帧
#
# 为什么需要它：P6 主批量（batch_p6_align.sh）是 text-only，每镜独立生成，
# 于是角色外观会跨镜漂移（实测 E04 S52→S57 衣袍走完 蓝→白→黑→绿）。
# fl2va 首帧锚定把上一镜的真实末帧作为条件，外观沿链连续传递。
#
# 代价：每镜约 +35% 耗时（94.4s/步 vs 69.7s/步），且断链后必须从断点重接。
#
# 用法:
#   bash scripts/batch_fl2va_chain.sh E05              # 单集
#   bash scripts/batch_fl2va_chain.sh E05 E06          # 多集（各自独立起链）
#   CHAIN_ACROSS=1 bash scripts/batch_fl2va_chain.sh E05 E06   # 跨集接链
set -u

H3=/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac
D=/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12
B=/Users/eric/Desktop/hermes/AlComics
PY=$B/.venv/bin/python
mkdir -p "$D/logs"
LOG="$D/logs/fl2va_chain.log"
KEYFRAME_DIR="$D/assets/_keyframes"
mkdir -p "$KEYFRAME_DIR"

STYLE="2d anime, flat cel shading, bold black outlines, hand-drawn animation, Japanese anime style, xianxia wuxia, animation frames"
ANTI="serious tone, dramatic, not chibi, realistic proportional anatomy, mature anime proportions"

log() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

# 抽视频末帧（-sseof 从结尾往前找，取最后一帧）
last_frame() {
  local video="$1" out="$2"
  rm -f "$out"
  ffmpeg -hide_banner -loglevel error -y -sseof -0.15 -i "$video" \
    -frames:v 1 -update 1 "$out" 2>/dev/null
  [ -s "$out" ]
}

main() {
  log "========== fl2va 串行承接开始（集: $*） =========="
  local done=0 fail=0
  local carry=""   # 跨集接链时沿用的首帧

  for ep in "$@"; do
    local align="$D/runs/$ep/alignment.json"
    if [ ! -f "$align" ]; then
      log "❌ $ep 无对齐计划，跳过（先跑 align_episode.py $ep --tts）"
      fail=$((fail+1)); continue
    fi
    mkdir -p "$D/assets/$ep/h3video"
    local count=$($PY -c "import json;print(len(json.load(open('$align'))['plan']))")
    log ""
    log "===== $ep: $count 镜 ====="

    local prev_last=""
    # 跨集接链：用上一集最后一镜的末帧开局
    if [ "${CHAIN_ACROSS:-0}" = "1" ] && [ -n "$carry" ]; then
      prev_last="$carry"
      log "  🔗 跨集接链：首帧来自上一集末帧"
    fi

    # 本集首镜用主角定妆照锚定身份（§24.11）。
    # 定妆照规格必须按 §24.9：4:3 横版、纯色背景、上半身 —— 竖版拉伸会在
    # 画面底部生成条纹，H3 会把条纹读成文字并续写成伪字幕。
    if [ -z "$prev_last" ]; then
      local portrait="$D/assets/characters/林昭/front_cel_wide.png"
      if [ -s "$portrait" ]; then
        prev_last="$portrait"
        log "  🎨 首镜使用定妆照锚定身份"
      else
        log "  ⚠️ 无定妆照，首镜退化为 text-only"
      fi
    fi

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
      local kf="$KEYFRAME_DIR/${ep}_${sid}_prevlast.png"

      # 已生成：跳过，但首帧链必须继续往前推进（否则下一镜接错锚点）
      if [ -s "$out" ]; then
        if last_frame "$out" "$kf"; then prev_last="$kf"; fi
        log "  ⏭ $sid 已有（链锚点已更新）"
        continue
      fi

      log "🎬 $ep/$sid frames=$frames ($((i+1))/$count)${prev_last:+ [有首帧]}"
      local attempt=0
      while [ $attempt -lt 3 ]; do
        attempt=$((attempt+1))
        [ $attempt -gt 1 ] && log "  🔄 第 $attempt 次尝试（续传）"
        cd "$H3" || exit 1
        if [ -n "$prev_last" ] && [ -s "$prev_last" ]; then
          .venv/bin/h3stream generate --model-dir models \
            --width 512 --height 384 --frames "$frames" --steps 8 \
            --i-understand-experimental \
            --prompt "$STYLE, $ANTI, $en" \
            --first-frame "$prev_last" \
            --output "$out" --run-dir "runs/fl2va_${ep}_${sid}" >> "$LOG" 2>&1
        else
          .venv/bin/h3stream generate --model-dir models \
            --width 512 --height 384 --frames "$frames" --steps 8 \
            --i-understand-experimental \
            --prompt "$STYLE, $ANTI, $en" \
            --output "$out" --run-dir "runs/fl2va_${ep}_${sid}" >> "$LOG" 2>&1
        fi
        [ -s "$out" ] && break
      done

      if [ -s "$out" ]; then
        done=$((done+1))
        if last_frame "$out" "$kf"; then
          prev_last="$kf"
        else
          log "  ⚠️ $sid 末帧抽取失败 —— 下一镜将退化为 text-only"
          prev_last=""
        fi
      else
        fail=$((fail+1))
        log "  ❌ $sid 生成失败（3 次）—— 链在此断开，下一镜退化为 text-only"
        prev_last=""
      fi
    done

    # 供跨集接链使用
    [ -n "$prev_last" ] && carry="$prev_last"

    log "  🔧 $ep 合成"
    $PY "$B/scripts/rebuild_episode.py" "$ep" >> "$LOG" 2>&1
    if [ -f "$D/runs/$ep/cut/final_r2.mp4" ]; then
      cp "$D/runs/$ep/cut/final_r2.mp4" "$D/assets/$ep/${ep}_H3_REAL.mp4"
      log "  ✅ 成片: assets/$ep/${ep}_H3_REAL.mp4"
    else
      log "  ⚠️ $ep 合成未产出 final_r2.mp4"
    fi
  done

  log ""
  log "========== fl2va 结束: 成功 $done 失败 $fail =========="
}

main "$@"
