#!/usr/bin/env python3
"""为每镜挑选最合适的 fl2va 首帧（不再盲目链式承接）。

为什么放弃链式（2026-11-22 E01 v2 实测教训）：
  E01 是「电影化快切」分镜——70 镜里有 33 个景别突变
  （特写↔中景↔环境频繁跳，如 S04 极端特写 → S05 中景）。
  fl2va 的像素首帧会强烈锚定「上一镜的画面」，导致：
    - 景别突变时崩坏（实测 S05 变成"巨脸占满屏、人缩成小点"）
    - 场景切换时锁死（S02 本该切演武场，接了山门末帧后仍是山门）
  但链式对「同场景同景别」确实有效（角色不漂）。

所以改为按内容选首帧：
  1. 该镜有明确角色（林昭/赵乾/…）  → 用该角色定妆照
  2. 该镜是环境/全景镜              → 用对应场景的环境图
  3. 找不到匹配                     → 无首帧（纯文生）
这样人物一致性靠「定妆照」，景别自由，不会被上一镜绑死。

用法：
  python3 scripts/pick_first_frames.py E01          # 生成首帧方案 json
  python3 scripts/pick_first_frames.py E01 --show   # 打印并检查
"""
import argparse
import json
import re
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
CEL = Path("/Users/eric/Desktop/hermes/AlComics/state/comfyui_real_output")
# 环境图：优先用 assets/{ep}/keyframes/*.png（每集自己的场景图），
# 找不到再退回 ComfyUI 输出目录里带该集前缀的图。
# 这样 E02-E12 只要往 keyframes/ 放图就能复用本脚本，无需改代码。
ENV_KEYWORDS = {
    "gate": r"mountain gate|sea of clouds|Qingming Sword Sect gate|pull back",
    "court": r"training ground|training courtyard|stone arena|bluestone (courtyard|training)",
    "hall": r"corridor|great hall|inner hall|main hall",
    "altar": r"altar|sacrificial|ritual platform",
}


def find_env_image(ep: str, scene_key: str):
    """找该集该场景的环境图：先查 keyframes/，再查 ComfyUI 输出。"""
    kf = D / "assets" / ep / "keyframes"
    if kf.exists():
        for pat in (f"*{scene_key}*.png", f"{ep.lower()}_{scene_key}*.png"):
            hits = sorted(kf.glob(pat))
            if hits:
                return hits[-1]
    # 回落到 ComfyUI 输出（E01 的历史图）
    for pat in (f"{ep.lower()}_*{scene_key}*.png", f"*{scene_key}*.png"):
        hits = sorted(CEL.glob(pat))
        if hits:
            return hits[-1]
    return None

# 角色 → 定妆照（取最新的 cel_v2_*）
CHAR_KEYS = {
    "林昭": "linzhao",
    "赵乾": "zhaoqian",
    "弟子甲": "disciple_a",
    "弟子乙": "disciple_b",
    "老墨": "laomo",
    "严崇": "yanchong",
}

# prompt 里的角色英文名 → 中文名
NAME_MAP = {
    "Lin Zhao": "林昭",
    "Zhao Qian": "赵乾",
}

# 环境镜判定（按顺序匹配，命中即用对应环境图）
ENV_PATTERNS = [
    (r"mountain gate|sea of clouds|Qingming Sword Sect gate|pull back", "gate"),
    (r"training ground|training courtyard|stone arena|bluestone (courtyard|training)",
     "court"),
]


def latest_cel(key: str):
    files = sorted(CEL.glob(f"cel_v2_{key}_*.png"))
    return files[-1] if files else None


def pick(ep: str):
    prompts = json.loads((D / "prompts" / f"{ep}_70_en_v2.json").read_text(encoding="utf-8"))
    align = json.loads((D / "runs" / ep / "alignment.json").read_text(encoding="utf-8"))

    plan = {}
    for p in align["plan"]:
        sid = p["shot_id"]
        t = prompts.get(sid, "")

        # 1) 环境镜优先（环境图）
        for key, pat in ENV_KEYWORDS.items():
            if re.search(pat, t, re.I):
                img = find_env_image(ep, key)
                if img:
                    plan[sid] = {"type": "env", "path": str(img), "reason": key}
                # 环境镜找不到专属图时，落到下面的角色/无首帧逻辑
                break
        if sid in plan:
            continue

        # 2) 人物镜。判据优先级（2026-11-25 修正）：
        #    a) 「shot of <Name>」的真正主语 —— 最可靠
        #    b) "<Name>'s <部位>" 所有格 —— 次之（该镜主体是此角色的局部）
        #    c) 谁先出现 —— 兜底
        #
        # 为什么不能「所有格优先」：S24 的 prompt 是
        #   "Action shot of Zhao Qian thrusting a palm strike,
        #    cyan light blasting into Lin Zhao's chest"
        # 林昭是**被击中的宾语**（有所有格），赵乾才是主语。
        # 旧逻辑优先所有格 → 配了林昭定妆照 → 首帧与动作主语矛盾
        # → 模型在"保持林昭"和"画赵乾攻击"之间摇摆 → 画面跳切。
        found = None
        # a) "shot of <Name>" 主语
        for en, cn in NAME_MAP.items():
            if re.search(rf"(?:shot|frame)\s+of\s+{re.escape(en)}\b", t, re.I):
                found = cn
                break
        # b) 所有格
        if not found:
            for en, cn in NAME_MAP.items():
                if re.search(rf"{re.escape(en)}'s\b", t):
                    found = cn
                    break
        # c) 先出现
        if not found:
            first_pos = {}
            for en, cn in NAME_MAP.items():
                m = re.search(re.escape(en), t)
                if m:
                    first_pos[m.start()] = cn
            if first_pos:
                found = first_pos[min(first_pos)]
        if not found:
            # 道具/群体镜：看有没有 disciples
            if re.search(r"disciples?", t, re.I):
                found = "弟子甲"
        if found:
            cel = latest_cel(CHAR_KEYS[found])
            if cel:
                plan[sid] = {"type": "char", "path": str(cel), "reason": found}
                continue

        # 3) 兜底：无首帧
        plan[sid] = {"type": "none", "path": None, "reason": "no match"}

    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()

    plan = pick(args.ep)
    out = D / "runs" / args.ep / "first_frame_plan.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

    stat = {"env": 0, "char": 0, "none": 0}
    for v in plan.values():
        stat[v["type"]] += 1
    print(f"✅ {out.name}：环境图 {stat['env']} 镜 / 定妆照 {stat['char']} 镜 / 无首帧 {stat['none']} 镜")

    if args.show:
        for sid, v in plan.items():
            print(f"  {sid}: {v['type']:4s} ({v['reason']})")
    missing = [sid for sid, v in plan.items() if v["type"] == "none"]
    if missing:
        print(f"  ⚠️ 无首帧的镜（纯文生）: {missing}")


if __name__ == "__main__":
    main()
