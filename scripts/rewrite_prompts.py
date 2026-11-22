#!/usr/bin/env python3
"""通用 prompt 改写器：给任意集加「动漫风格前缀 + 角色锚定 + 声音描述 + 去 Q 版词」。

背景（SOP §30）：12 集的 `E*_70_en.json` 全部缺失动漫风格前缀，
导致 H3 默认走写实/3D CG。E01 用专用脚本修好了，本脚本把它通用化。

改写四件事：
  1. 前置风格段（必须有：2d anime / flat cel shading / bold black outlines …）
  2. 角色名 → 完整外貌锚定（首次长描述，之后短描述）
  3. 末尾加 `Sound: <具体声音>. No music, no continuous drone, no dialogue.`
  4. 替换 Q 版/变形诱导词（SOP §26）

用法：
  python3 scripts/rewrite_prompts.py --ep E02
  python3 scripts/rewrite_prompts.py --ep E02 --show 5
  python3 scripts/rewrite_prompts.py --all            # 全部 11 集（E01 已有 v2）
  python3 scripts/rewrite_prompts.py --verify         # 只校验现有文件是否合规
"""
import argparse
import json
import re
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
BIBLE = D / "assets" / "characters" / "characters_v2.json"

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, animation frames,")
EXCLUDE = "No music, no continuous drone, no dialogue."

# Q 版/变形诱导词（SOP §26 落地表）
Q_WORDS = {
    "deformed": "pressed",
    "squeezed": "gripped",
    "distorted": "tense",
    "grimace": "tight expression",
    "grimaces": "tight expressions",
    "bulge": "tighten",
    "snicker": "exchange a quiet mocking look",
    "snickers": "exchange quiet mocking looks",
    "sneer": "cold look",
    "sneers": "cold looks",
    "smirk": "faint cold smile",
    "smirks": "faint cold smiles",
}

# 声音规则：按画面动作匹配（顺序即优先级，具体的放前面）
SOUND_RULES = [
    (r"blood|wound|cut|bleed", "wet dripping, a sharp inhale through teeth"),
    (r"water|basin|splash|puddle|droplet|dripping|rain",
     "water splashing onto stone, dripping runoff, wet slaps"),
    (r"lightning|thunder|bolt|electric",
     "a thunderclap, low rumble rolling across stone"),
    (r"chain|shackle|lock", "chain links clinking, metal scraping"),
    (r"sword|blade|unsheath", "metal sliding from a scabbard, a clean ring"),
    (r"altar|rite|ceremony|bell", "a deep temple bell, low resonant hum"),
    (r"squeez|grip|chin|jaw|grabbing|throat", 
     "fabric rustle from the grip, one short sharp breath, tense silence"),
    (r"wipe|palm|robe|sleeve", "cloth brushing against cloth, a soft exhale"),
    (r"trip|stumble|foot|footsteps|step|kneel|kneeling",
     "sandals scraping stone, gravel crunch, a stumble"),
    (r"sea of clouds|mountain gate|wide distant|pull back|mountain range",
     "high wind over the peaks, distant temple bell once, vast open space"),
    (r"torch|flame|fire|candle", "flame flicker, soft crackle, warm air"),
    (r"corridor|hall|room|indoor|pillar", "footsteps echoing in a long corridor, quiet air"),
    (r"crowd|disciples|onlookers|bystanders",
     "many quiet breaths, cloth shifting, low murmurs"),
    (r"stare|eyes|gaze|pupil", "held breath, a faint heartbeat, near silence"),
]


def load_bible():
    """返回 [(英文长描述, 英文短名)] 列表，从 characters_v2.json 提取。"""
    if not BIBLE.exists():
        return []
    d = json.loads(BIBLE.read_text(encoding="utf-8"))
    out = []
    for key, c in d.get("characters", {}).items():
        p = c.get("prompt_h3", "").strip()
        if not p:
            continue
        # prompt_h3 形如 "Lin Zhao, a lean 17-year-old ... , wearing ..."
        # 用第一个逗号前的内容作短名
        short = p.split(",")[0].strip()
        out.append((short, p))
    # 长名优先替换（避免先替换短名把长名切碎）
    out.sort(key=lambda x: -len(x[0]))
    return out


def rewrite_one(text: str, entities, used: set):
    out = text

    # 1) 角色锚定：不替换原文（替换会破坏 "Lin Zhao's eyes" 的所有格语法），
    #    改为在句首追加 Cast 段，只列本镜出场的角色。这样既保留原文语序，
    #    又给模型足够的外貌锚定。
    appeared = [full for short, full in entities
                if re.search(rf"\b{re.escape(short)}\b", out)]
    if appeared:
        out = "Cast: " + " | ".join(appeared) + ". " + out

    # 2) 去 Q 版词
    for bad, good in Q_WORDS.items():
        out = re.sub(rf"\b{bad}\b", good, out, flags=re.I)

    # 3) 声音
    sound = "quiet ambience, faint wind"
    for pat, snd in SOUND_RULES:
        if re.search(pat, out, re.I):
            sound = snd
            break

    # 4) 组装（风格在最前，H3 对前段注意力更强）
    return f"{STYLE} {out} Sound: {sound}. {EXCLUDE}"


def verify(ep_filter=None):
    """校验每集 prompt 是否合规，返回不合规清单。"""
    bad = []
    # 优先校验 v2 文件（那才是实际拿去生成的），没有 v2 才退回原始文件
    for ep in [f"E{i:02d}" for i in range(1, 13)]:
        if ep_filter and ep != ep_filter:
            continue
        v2 = D / "prompts" / f"{ep}_70_en_v2.json"
        raw = D / "prompts" / f"{ep}_70_en.json"
        f = v2 if v2.exists() else raw
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        miss_style = sum(1 for v in d.values()
                         if "flat cel shading" not in v.lower())
        miss_sound = sum(1 for v in d.values() if "Sound:" not in v)
        qbanned = []
        for w in Q_WORDS:
            if any(re.search(rf"\b{w}\b", v, re.I) for v in d.values()):
                qbanned.append(w)
        if miss_style or miss_sound or qbanned:
            bad.append((ep, miss_style, miss_sound, qbanned))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--show", type=int, default=0)
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()

    if args.verify:
        bad = verify(args.ep)
        if not bad:
            print("✅ 全部合规（风格词齐全、声音描述齐全、无 Q 版词）")
        else:
            print(f"❌ {len(bad)} 集不合规：")
            for ep, ms, msd, qw in bad:
                print(f"  {ep}: 缺风格词 {ms} 条 / 缺声音 {msd} 条 / Q版词 {qw}")
        return 0 if not bad else 1

    entities = load_bible()
    if not entities:
        print(f"❌ 缺角色档案 {BIBLE}")
        return 1
    print(f"角色锚定: {len(entities)} 个")
    for short, _ in entities:
        print(f"  - {short}")

    eps = []
    if args.all:
        eps = [f"E{i:02d}" for i in range(2, 13)]     # E01 已有 v2
    elif args.ep:
        eps = [args.ep]
    else:
        print("需要 --ep E02 或 --all 或 --verify")
        return 1

    for ep in eps:
        src = D / "prompts" / f"{ep}_70_en.json"
        if not src.exists():
            print(f"  ⚠️ 缺 {src.name}")
            continue
        old = json.loads(src.read_text(encoding="utf-8"))
        used = set()
        new = {k: rewrite_one(old[k], entities, used)
               for k in sorted(old.keys(), key=lambda x: int(x[1:]))}
        out = D / "prompts" / f"{ep}_70_en_v2.json"
        out.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
        n_style = sum(1 for v in new.values() if "flat cel shading" in v.lower())
        n_sound = sum(1 for v in new.values() if "Sound:" in v)
        print(f"  ✅ {ep}: {len(new)} 条 → 风格词 {n_style}/{len(new)} / "
              f"声音 {n_sound}/{len(new)}")
        if args.show:
            for k in list(new)[: args.show]:
                print(f"\n    {k}: {new[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
