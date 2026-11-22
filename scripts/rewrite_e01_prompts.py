#!/usr/bin/env python3
"""把旧 E01 prompt 批量改写成 v2：加角色外貌锚定 + 声音描述 + 去 Q 版诱导词。

改写规则（依据 characters_v2.json 与 SOP §25/§26/§28）：
  1. 角色名 → 完整外貌锚定（首次出现用长描述，之后用短描述）
  2. 移除 Q 版诱导词：deformed / squeezed / grimace / distorted / bulge
  3. 末尾加 Sound: 描述（按镜头动作给不同声场）
  4. 全局风格词放最前（H3 对 prompt 前段注意力更强）

用法：
  python3 scripts/rewrite_e01_prompts.py            # 生成 E01_70_en_v2.json
  python3 scripts/rewrite_e01_prompts.py --show 5   # 只看前 5 条效果
"""
import argparse
import json
import re
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, animation frames,")

# 角色锚定：长描述用于首次出现，短描述用于后续
ENTITY = {
    "Lin Zhao": (
        "Lin Zhao, a lean 17-year-old male cultivator in a worn white linen short robe, "
        "black hair tied back with a rough cord, cold dark eyes",
        "Lin Zhao",
    ),
    "Zhao Qian": (
        "Zhao Qian, a tall 19-year-old male cultivator in a crimson brocade disciple robe "
        "with gold trim, black high ponytail fastened with a silver ring, cruel sneering face",
        "Zhao Qian",
    ),
    "Qingming disciples": (
        "two Qingming outer sect disciples in plain grey-blue robes",
        "the disciples",
    ),
    "menial Qingming disciples": (
        "two menial disciples in patched grey robes",
        "the menials",
    ),
}

# Q 版/变形诱导词（SOP §26）—— 必须替换掉
Q_VERSION_WORDS = {
    "deformed": "pressed",
    "squeezed": "gripped",
    "grimace": "tight expression",
    "distorted": "tense",
    "bulge": "tighten",
    "snicker": "exchange a quiet mocking look",
    "snickers": "exchange quiet mocking looks",
    "sneer": "cold look",
    "smirk": "faint cold smile",
    "sneers": "cold looks",
}

# 声音：按镜头里的关键动作/场景匹配（按顺序取第一个命中）
SOUND_RULES = [
    (r"sea of clouds|mountain gate|wide distant|pull back", 
     "high wind over the peaks, distant temple bell once, vast open space"),
    (r"snicker|mocking|pointing|dismissive",
     "stifled laughter, low mocking whispers, cloth shifting"),
    (r"water|basin|splash|puddle|droplet|dripping",
     "water splashing onto stone, dripping runoff, wet slaps"),
    (r"squeez|grip|chin|jaw|grabbing",
     "fabric rustle from the grip, one short sharp breath, tense silence"),
    (r"wipe|palm|robe",
     "cloth brushing against cloth, a soft disgusted exhale"),
    (r"trip|foot|footsteps|step",
     "sandals scraping stone, a stumble, gravel crunch"),
    (r"stand|still|stairs|jaw tight",
     "quiet wind, faint breathing held still, distant courtyard ambience"),
]

# 统一加在声音描述后的排除项（H3 的自然语言"negative"）
EXCLUDE = "No music, no continuous drone, no dialogue."


def rewrite_one(text: str, used: set) -> str:
    out = text

    # 1) 角色锚定（先长后短）
    for name, (long_desc, short_desc) in ENTITY.items():
        if name in out:
            desc = short_desc if name in used else long_desc
            out = out.replace(name, desc, 1)
            used.add(name)

    # 2) 去 Q 版词
    for bad, good in Q_VERSION_WORDS.items():
        out = re.sub(rf"\b{bad}\b", good, out, flags=re.I)

    # 3) 声音
    sound = "quiet courtyard ambience, faint wind"
    for pat, snd in SOUND_RULES:
        if re.search(pat, out, re.I):
            sound = snd
            break

    # 4) 组装：风格在前，声音在后
    return f"{STYLE} {out} Sound: {sound}. {EXCLUDE}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", type=int, default=0)
    args = ap.parse_args()

    src = D / "prompts" / "E01_70_en.json"
    old = json.loads(src.read_text(encoding="utf-8"))
    new = {}
    used = set()
    for k in sorted(old.keys(), key=lambda x: int(x[1:])):
        new[k] = rewrite_one(old[k], used)

    out_path = D / "prompts" / "E01_70_en_v2.json"
    out_path.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ 已生成 {out_path}（{len(new)} 条）")

    if args.show:
        for k in list(new)[: args.show]:
            print(f"\n{k}:\n  {new[k]}")

    # 自检：还有没有 Q 版词
    bad = []
    for k, v in new.items():
        for w in Q_VERSION_WORDS:
            if re.search(rf"\b{w}\b", v, re.I):
                bad.append((k, w))
    print(f"\nQ 版词残留: {bad if bad else '无 ✅'}")
    # 检查每条都有声音
    no_sound = [k for k, v in new.items() if "Sound:" not in v]
    print(f"缺声音描述: {no_sound if no_sound else '无 ✅'}")


if __name__ == "__main__":
    main()
