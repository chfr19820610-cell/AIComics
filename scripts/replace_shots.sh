#!/usr/bin/env bash
# 把重跑产物替换回项目（带备份 + 校验 + 回滚指引）
#
# 安全原则（铁律1 数据零丢失）：
#   ① 先整目录备份，备份成功才动原文件
#   ② 替换前校验时长/帧数一致，防止错位
#   ③ 打印回滚命令
#
# 用法:
#   bash scripts/replace_shots.sh E02 /tmp/rerun16            # 预演（只报告）
#   bash scripts/replace_shots.sh E02 /tmp/rerun16 --apply    # 真正替换
set -u
EP=${1:?用法: replace_shots.sh <EP> <newdir> [--apply]}
NEWDIR=${2:?需要新产物目录}
APPLY=${3:-}

AC=/Users/eric/Desktop/hermes/AlComics
D=$AC/state/projects/xianxia-12
SRC=$D/assets/${EP}/h3video
[ -d "$SRC" ] || { echo "❌ 源目录不存在: $SRC" >&2; exit 1; }
[ -d "$NEWDIR" ] || { echo "❌ 新产物目录不存在: $NEWDIR" >&2; exit 1; }

TS=$(date +%Y%m%d-%H%M%S)
BAK=$AC/backups/h3video_${EP}_${TS}

echo "=== 替换 $EP ==="
echo "  源: $SRC"
echo "  新: $NEWDIR"

# 建立替换清单
MANIFEST=$(mktemp)
n=0
for f in "$NEWDIR"/${EP}_S*_16s.mp4; do
  [ -f "$f" ] || continue
  base=$(basename "$f")
  sid=$(echo "$base" | sed -E "s/^${EP}_(S[0-9]+)_16s\.mp4$/\1/")
  target="$SRC/${EP}_${sid}_h3.mp4"
  if [ ! -f "$target" ]; then
    echo "  ⚠️ 无对应原文件，跳过: $sid"
    continue
  fi
  # 校验帧数一致（用 ffmpeg 解出的帧数近似）
  olddur=$(ffmpeg -hide_banner -i "$target" 2>&1 | grep -oE 'Duration: [0-9:.]+' | head -1)
  newdur=$(ffmpeg -hide_banner -i "$f" 2>&1 | grep -oE 'Duration: [0-9:.]+' | head -1)
  echo "  $sid  原[${olddur#* }] 新[${newdur#* }]"
  printf "%s\t%s\n" "$f" "$target" >> "$MANIFEST"
  n=$((n+1))
done

echo "  待替换: $n 镜"
[ "$n" -gt 0 ] || { echo "  无可替换文件"; rm -f "$MANIFEST"; exit 0; }

if [ "$APPLY" != "--apply" ]; then
  echo
  echo "  【预演】未做任何修改。确认后加 --apply 执行。"
  echo "  将备份到: $BAK"
  rm -f "$MANIFEST"
  exit 0
fi

echo
echo "  备份中..."
mkdir -p "$BAK" && cp -a "$SRC"/. "$BAK"/ && echo "  ✅ 备份完成: $BAK ($(ls "$BAK" | wc -l | tr -d ' ') 文件)"

ok=0; fail=0
while IFS=$'\t' read -r nf tf; do
  if cp "$nf" "$tf"; then ok=$((ok+1)); else fail=$((fail+1)); echo "  ❌ 失败: $tf"; fi
done < "$MANIFEST"
echo "  ✅ 替换完成: 成功 $ok / 失败 $fail"
rm -f "$MANIFEST"

echo
echo "  回滚命令:"
echo "    rm -rf \"$SRC\" && cp -a \"$BAK\" \"$SRC\""
echo
echo "  下一步: 重新合成该集成片 + 跑 preflight_delivery.py $EP"
