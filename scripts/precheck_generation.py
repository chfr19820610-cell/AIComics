#!/usr/bin/env python3
"""生成前风险扫描（run before an episode is generated）

把散落在 SOP 各节的"踩过的坑"固化成一次自动检查，在**生成前**就暴露出
会在 12 分钟后才发现的问题：

  §17  风格：无人物特写 → 3D CG；双人互动 + 表情动作 → Q 版
  §23  元语言：speaking / lips moving 等会诱导模型画出假字幕
  §26  内容词：deformed / squeezed / snicker 等诱导 Q 版，风格词压不住
  §24  prompt 过长会被选择性注意（实测 S61 四要素只画出一个）

用法:
    python scripts/precheck_generation.py E04            # 扫某集未生成镜次
    python scripts/precheck_generation.py E04 E05 E06
    python scripts/precheck_generation.py --all          # 扫全部 12 集
"""
import glob
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "state", "projects", "xianxia-12")

# §23 元语言：会诱导模型画出假字幕的措辞
META_LANGUAGE = re.compile(
    r"\b(speaking|speaks|says|saying|muttering|murmur\w*|whisper\w*|shouting|shouts|"
    r"lips? (?:barely )?moving|voice (?:pressed|caught|trailing)|sound of|"
    r"words? (?:coming|leaving)|talking|talks|mouth opens|mouth forming)\b", re.I)

# §26 内容词：诱导 Q 版（注意 grin 要避免误配 grinding —— 用 \b 且排除 ing 形态）
Q_VERSION = re.compile(
    r"\b(deformed|squeezed|distorted|snicker\w*|giggle\w*|sneer\w*|"
    r"grin(?:s|ned|ning)?|smirk\w*|comic|exaggerat\w*)\b", re.I)

# 人物元素（判定"无人物特写"）
HUMAN = re.compile(
    r"林昭|赵乾|严崇|玄尘子|老墨|苏璃|弟子|他|她|人|身|手|腕|指|脚|臂|胸|脸|眼|口|唇|肩|掌|拳|膝|"
    r"Lin Zhao|Zhao Qian|Yan Chong|Xuan Chen|Lao Mo|disciple|cultivator|"
    r"\bhis\b|\bher\b|\bhand\b|\bwrist\b|finger|\barm\b|\bface\b|\beye\b|\blips?\b|"
    r"shoulder|palm|\bfist\b|knee|\bbody\b|\bfeet\b|\bfoot\b", re.I)

CLOSE_TYPES = {"closeup", "extreme_closeup", "close-up", "extreme close-up"}
LONG_PROMPT_TOKENS = 120     # 超过这个词数就提示可能被选择性注意
WORDS = re.compile(r"[A-Za-z']+")


def scan(ep):
    shots_p = os.path.join(D, "shots", f"{ep}_70.json")
    prompts_p = os.path.join(D, "prompts", f"{ep}_70_en.json")
    vid_dir = os.path.join(D, "assets", ep, "h3video")
    if not (os.path.exists(shots_p) and os.path.exists(prompts_p)):
        return None, [f"{ep}: 缺 shots 或 prompts"], []

    shots = {x["shot_id"]: x for x in json.load(open(shots_p))["shots"]}
    prompts = json.load(open(prompts_p))
    done = {os.path.basename(f).replace(f"{ep}_", "").replace("_h3.mp4", "")
            for f in glob.glob(os.path.join(vid_dir, "*.mp4"))}

    issues, warns = [], []
    todo = [sid for sid in shots if sid not in done]
    for sid in todo:
        s = shots[sid]
        en = str(prompts.get(sid, ""))
        scene = str(s.get("scene", ""))
        st = str(s.get("shot_type", "")).lower().replace("_", " ")
        label = f"{ep}/{sid}"

        # §17 无人物特写 → 3D CG
        if st in CLOSE_TYPES and not HUMAN.search(scene) and not HUMAN.search(en):
            warns.append(f"{label} [{st}] 无人物特写 → 预期 3D CG：{scene[:34]}")

        # §23 元语言 → 假字幕
        m = META_LANGUAGE.search(en)
        if m:
            issues.append(f"{label} 元语言「{m.group(0)}」可能诱导假字幕：{en[:70]}")

        # §26 Q 版内容词
        m = Q_VERSION.search(en)
        if m:
            warns.append(f"{label} Q版诱导词「{m.group(0)}」：{en[:70]}")

        # 长 prompt 选择性注意
        n = len(WORDS.findall(en))
        if n > LONG_PROMPT_TOKENS:
            warns.append(f"{label} prompt {n} 词（>{LONG_PROMPT_TOKENS}）可能被选择性注意")

    return done, issues, warns, todo


def main(argv):
    eps = [a for a in argv if a.startswith("E")]
    if "--all" in argv or not eps:
        eps = [f"E{i:02d}" for i in range(1, 13)]

    grand_todo = grand_issue = grand_warn = 0
    for ep in eps:
        res = scan(ep)
        if res[0] is None:
            print(f"❌ {res[1][0]}")
            continue
        done, issues, warns, todo = res
        grand_todo += len(todo); grand_issue += len(issues); grand_warn += len(warns)
        status = "✅" if not issues else "⚠️"
        print(f"\n{status} {ep}: 未生成 {len(todo)} 镜 | 阻塞问题 {len(issues)} | 预警 {len(warns)}")
        for i in issues:
            print(f"   ❌ {i}")
        for w in warns[:6]:
            print(f"   ⚠️ {w}")
        if len(warns) > 6:
            print(f"   … 另有 {len(warns)-6} 条预警")

    print(f"\n合计：未生成 {grand_todo} 镜 | 阻塞问题 {grand_issue} | 预警 {grand_warn}")
    print("阻塞问题（元语言）应改词后再生成；预警项按需处理。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
