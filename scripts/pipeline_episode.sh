#!/usr/bin/env bash
# AIComics 单集全流程流水线（E01 v2 经验固化）
#
# 阶段：
#   0. 环境检查（ComfyUI 必须停、h3stream 必须空闲）
#   1. 角色档案校验
#   2. 定妆照（缺失则用 ComfyUI 出，出完立刻停 ComfyUI）
#   3. 场景首帧（按 alignment 的 Environment shot 检测场景切换点）
#   4. prompt 改写（角色锚定 + 声音描述 + 去 Q 版词）
#   5. H3 fl2va 链式生成（切换点用独立首帧）
#   6. 五层音频混音
#   7. 重合成 + 验收
#
# 用法：
#   bash scripts/pipeline_episode.sh E02              # 全流程
#   bash scripts/pipeline_episode.sh E02 --from 5     # 从第 5 阶段开始
#   bash scripts/pipeline_episode.sh E02 --only 6     # 只跑第 6 阶段
set -u

ROOT=/Users/eric/Desktop/hermes
AC=$ROOT/AlComics
H3=$ROOT/tools/minimax-h3-stream-mac
EP=${1:?用法: pipeline_episode.sh <EP> [--from N] [--only N]}
D=$AC/state/projects/xianxia-12
PY=$AC/.venv/bin/python
FROM=0; ONLY=0
shift
while [ $# -gt 0 ]; do
  case "$1" in
    --from) FROM=$2; shift 2 ;;
    --only) ONLY=$2; shift 2 ;;
    *) shift ;;
  esac
done

say() { echo "[$(date +%H:%M:%S)] $*"; }
stage() {
  local n=$1 name=$2
  if [ "$ONLY" -ne 0 ] && [ "$ONLY" -ne "$n" ]; then return 1; fi
  if [ "$FROM" -ne 0 ] && [ "$n" -lt "$FROM" ]; then return 1; fi
  say "===== 阶段 $n: $name ====="
  return 0
}

# ---------- 0. 环境检查 ----------
if stage 0 "环境检查"; then
  if ps aux | grep -qi "[c]omfyui.*main.py"; then
    say "⚠️ ComfyUI 在跑，会拖慢 h3stream 2.5 倍（SOP §29.5）。先停："
    say "   pkill -TERM -f 'comfyui.*main.py'"
    exit 1
  fi
  if ps aux | grep -q "[h]3stream generate"; then
    say "⚠️ h3stream 已有任务在跑，必须串行。退出。"
    exit 1
  fi
  say "✅ 环境干净（ComfyUI 已停、h3stream 空闲）"
fi

# ---------- 1. 角色档案 ----------
if stage 1 "角色档案"; then
  BIBLE=$D/assets/characters/characters_v2.json
  if [ ! -f "$BIBLE" ]; then
    say "❌ 缺 $BIBLE"
    exit 1
  fi
  $PY - "$BIBLE" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
need = ["prompt_h3", "prompt_sdxl"]
bad = [k for k, v in d["characters"].items() if any(n not in v for n in need)]
print(f"  角色 {len(d['characters'])} 个，缺字段的: {bad if bad else '无 ✅'}")
PY
fi

# ---------- 2. 定妆照 ----------
if stage 2 "定妆照"; then
  CEL_DIR=$AC/state/comfyui_real_output
  MISSING=""
  for k in linzhao zhaoqian disciple_a disciple_b laomo yanchong; do
    ls "$CEL_DIR"/cel_v2_${k}_*.png >/dev/null 2>&1 || MISSING="$MISSING $k"
  done
  if [ -n "$MISSING" ]; then
    say "  缺定妆照:$MISSING"
    say "  → 需要先启动 ComfyUI 生成，生成后立刻停掉"
    say "     bash scripts/gen_char_from_bible.py$MISSING"
    say "     pkill -TERM -f 'comfyui.*main.py'"
  else
    say "  ✅ 6 个角色定妆照齐备"
  fi
fi

# ---------- 3. 场景首帧 ----------
if stage 3 "场景首帧"; then
  $PY - "$EP" <<'PY'
import json, re, sys
ep = sys.argv[1]
D = "/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12"
align = json.load(open(f"{D}/runs/{ep}/alignment.json", encoding="utf-8"))
pr_path = f"{D}/prompts/{ep}_70_en_v2.json"
try:
    prompts = json.load(open(pr_path, encoding="utf-8"))
except FileNotFoundError:
    print(f"  ⚠️ 缺 {pr_path}（先跑阶段 4）")
    sys.exit(0)
ENV = r"\b(Environment shot|Wide shot of \w+ (training|courtyard|hall)|mountain gate|pull back)\b"
cuts = []
for p in align["plan"]:
    t = prompts.get(p["shot_id"], "")
    if re.search(ENV, t, re.I):
        cuts.append(p["shot_id"])
print(f"  场景切换候选（Environment/Wide 镜）: {cuts}")
print(f"  建议：这些镜各配一张独立环境图作首帧，其余链式承接")
PY
fi

# ---------- 4. prompt 改写 ----------
if stage 4 "prompt 改写"; then
  if [ -f "$AC/scripts/rewrite_${EP,,}_prompts.py" ]; then
    $PY "$AC/scripts/rewrite_${EP,,}_prompts.py"
  else
    say "  ⚠️ 缺 rewrite_${EP,,}_prompts.py（E01 已有 rewrite_e01_prompts.py，可复制改造）"
  fi
fi

# ---------- 5. H3 链式生成 ----------
if stage 5 "H3 fl2va 链式生成"; then
  CHAIN=$AC/scripts/gen_${EP,,}_v2_chain.sh
  if [ -f "$CHAIN" ]; then
    say "  → bash $CHAIN"
  else
    say "  ⚠️ 缺 $CHAIN（E01 已有 gen_e01_v2_chain.sh，可复制改造）"
  fi
fi

# ---------- 6. 五层音频混音 ----------
if stage 6 "五层音频混音"; then
  $PY "$AC/scripts/match_sfx.py" "$EP" 2>/dev/null
  $PY "$AC/scripts/mix_all_audio.py" "$EP"
fi

# ---------- 7. 重合成 + 验收 ----------
if stage 7 "重合成与验收"; then
  $PY "$AC/scripts/resynth_episode.py" "$EP"
  $PY "$AC/scripts/accept_one.py" "$EP" 2>&1 | tail -14
fi

# ---------- 8. 画质抽检（联系表 + 可疑镜检测）----------
if stage 8 "画质抽检"; then
  $PY "$AC/scripts/qc_episode.py" "$EP" 2>&1 | grep -v Fontconfig
fi

say "===== 流水线结束 ====="
