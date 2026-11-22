#!/usr/bin/env python3
"""按 prompt 关键词匹配动态音效，输出每集的音效事件表。

给 mix_all_audio.py 用：在指定镜头的起始时刻叠加对应音效。

匹配策略（宁缺勿滥）：
  - 每镜最多 1 个主音效，避免声音打架
  - 优先级：thunder > beast_roar > shatter > sword_hit > sword_draw > chain
  - 只匹配动词性的"事件"，纯名词不算（例如场景里提到 sword 不一定有剑击）

用法：
  python3 scripts/match_sfx.py E08            # 打印该集匹配结果
  python3 scripts/match_sfx.py --all          # 生成全季 events json
"""
import argparse
import json
import re
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")

# (音效名, 正则, 说明) —— 顺序即优先级
RULES = [
    ("thunder",     r"\b(lightning|thunder|bolt)\b", "雷劈/闪电"),
    ("beast_roar",  r"\b(beast|monster|roar|howl)\b", "妖兽吼"),
    ("shatter",     r"\b(shatter|shatters|burst|bursts|explode|crack|cracks|crumbles)\b", "碎裂/爆裂"),
    ("sword_hit",   r"\b(blades? (clash|meet|lock)|sword (strike|clash|slash)|clashes?)\b", "剑击/交击"),
    ("sword_draw",  r"\b(draws? (his )?(sword|blade)|unsheath\w*|blade (slides|leaves))\b", "剑出鞘"),
    ("chain",       r"\b(chains?|shackles?)\b", "锁链"),
    ("footstep",    r"\b(footsteps?|strides? in|steps? forward)\b", "脚步"),
]

# 每镜音效音量（相对）
GAIN = {
    "thunder": 0.42,
    "beast_roar": 0.38,
    "shatter": 0.34,
    "sword_hit": 0.36,
    "sword_draw": 0.30,
    "chain": 0.28,
    "footstep": 0.22,
}


def load_prompts(ep: str):
    """返回 {shot_id: prompt_text}。"""
    for name in (f"{ep}_70_en.json", f"{ep}_en.json", f"{ep}.json"):
        p = D / "prompts" / name
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return {k: (v if isinstance(v, str) else str(v)) for k, v in d.items()}
    return {}


# 同类型音效的最小间隔（秒）——避免连续轰炸成噪音
MIN_GAP = {
    "thunder": 7.0,
    "beast_roar": 6.0,
    "shatter": 3.0,
    "sword_hit": 2.0,
    "sword_draw": 3.0,
    "chain": 2.5,
    "footstep": 1.5,
}


def match_episode(ep: str):
    prompts = load_prompts(ep)
    if not prompts:
        return []
    align = json.loads((D / "runs" / ep / "alignment.json").read_text(encoding="utf-8"))
    plan = align["plan"]

    events = []
    last_by_type = {}
    for p in plan:
        sid = p["shot_id"]
        text = prompts.get(sid, "")
        if not text:
            continue
        chosen = None
        for name, pat, _ in RULES:
            if re.search(pat, text, re.I):
                chosen = name
                break
        if chosen:
            start = float(p["start"])
            last = last_by_type.get(chosen, -999)
            if start - last < MIN_GAP[chosen]:
                continue          # 距上次同类音效太近，跳过
            last_by_type[chosen] = start
            events.append({
                "shot": sid,
                "start": round(start, 3),
                "sfx": chosen,
                "gain": GAIN[chosen],
            })
    return events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep", nargs="?")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    eps = [f"E{i:02d}" for i in range(1, 13)] if args.all else [args.ep]
    if eps == [None]:
        print("需要 ep 或 --all")
        return 1

    summary = {}
    for ep in eps:
        events = match_episode(ep)
        summary[ep] = events
        out = D / "runs" / ep / "audio_mix"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{ep}_sfx_events.json").write_text(
            json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8")
        counts = {}
        for e in events:
            counts[e["sfx"]] = counts.get(e["sfx"], 0) + 1
        print(f"  {ep}: {len(events)} 个音效事件  {counts}")
    total = sum(len(v) for v in summary.values())
    print(f"\n全季共 {total} 个音效事件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
