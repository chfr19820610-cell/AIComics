#!/usr/bin/env python3
"""生成前确认闸：把所有"即将花钱/花时间"的镜逐条列出，确认后才开跑。

为什么需要（行业调研 2026-08-19 short-drama-pipelines）：
  "真正拉开差距的不是视频模型，而是生成前的确认闸——业界一致把
   先批准并冻结角色圣经、再去生成几十个镜头当成短剧的 make-or-break；
   跳过这步 = 主角脸漂移、25% 镜头要重跑、烧掉额度。"

本脚本只做预演与报告，不生成任何视频。

用法:
  python3 scripts/preflight_plan.py E02            # 打印待跑清单
  python3 scripts/preflight_plan.py E02 --json     # 机器可读
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chain_generate import CHAR_KEYS, find_scene, shot_kind, scene_key  # noqa: E402
from action_continuity import continuity_full, action_verbs  # noqa: E402

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"


def decide(ep: str, sid: str, prompt: str, prev: dict | None, use_llm: bool = False):
    named = [n for n in CHAR_KEYS if n.lower() in prompt.lower()]
    kind, scene = shot_kind(prompt), scene_key(prompt)
    is_env = (not named) and not action_verbs(prompt)

    if is_env and scene != "unknown":
        img = find_scene(ep, scene)
        if img:
            return "场景图", f"环境镜({scene}): {img.name}"
    if prev is None:
        return "定妆照", "镜1: 身份基准"
    if prev["scene"] not in ("unknown", scene) and scene != "unknown":
        img = find_scene(ep, scene)
        return ("场景图", f"场景切换 {prev['scene']}->{scene}") if img else ("无首帧", "场景切换但无场景图")
    if prev["kind"] in ("wide", "unmarked") and kind in ("close", "medium"):
        return "无首帧", f"景别突变 {prev['kind']}->{kind}"
    r = continuity_full(prev["prompt"], prompt, use_llm=use_llm)
    if r["chain"]:
        return "末帧承接", f"动作连续({r['layer']})"
    if action_verbs(prompt):
        return "无首帧", f"动作不连续+有动作({r['layer']})"
    return "定妆照", f"动作不连续+静立({r['layer']})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--use-llm", action="store_true")
    a = ap.parse_args()

    # 2026-11-29：优先 35 镜新版
    pf = D / "prompts" / f"{a.ep}_35_en_v1.json"
    if not pf.exists():
        pf = D / "prompts" / f"{a.ep}_70_en_v2.json"
    if not pf.exists():
        print(f"❌ 无 prompt 文件: {pf}")
        return 1
    prompts = json.loads(pf.read_text(encoding="utf-8"))
    align = json.loads((D / "runs" / a.ep / "alignment.json").read_text(encoding="utf-8"))
    secs = {p["shot_id"]: float(p["actual_sec"]) for p in align["plan"]}

    bible = json.loads((D / "character_bible.json").read_text(encoding="utf-8")) if (D / "character_bible.json").exists() else {}

    sids = sorted(prompts, key=lambda s: int(s[1:]))
    prev = None
    rows = []
    for sid in sids:
        p = prompts[sid]
        t, why = decide(a.ep, sid, p, prev, use_llm=a.use_llm)
        rows.append({"shot": sid, "type": t, "why": why, "secs": round(secs.get(sid, 3.0), 2)})
        prev = {"prompt": p, "kind": shot_kind(p), "scene": scene_key(p)}

    c = Counter(r["type"] for r in rows)
    total_min = sum(r["secs"] for r in rows) / 60
    gen_hours = len(rows) * 25 / 60

    print(f"=== {a.ep} 生成前确认清单（{len(rows)} 镜）===")
    print(f"成片时长: {total_min:.1f} 分钟")
    print(f"预计生成: {gen_hours:.1f} 小时（按 25 分钟/镜）")
    print()
    print("首帧策略分布：")
    for t, n in c.most_common():
        print(f"  {t:<10}{n:>3} 镜")
    print()

    # 角色圣经检查
    used = set()
    for sid in sids:
        for n in CHAR_KEYS:
            if n.lower() in prompts[sid].lower():
                used.add(n)
    # 2026-11-28 修：bible 的 key 是 "Lin Zhao"，CHAR_KEYS 的 key 是小写 "lin zhao"
    bible_lower = {k.lower(): v for k, v in bible.items()}
    missing_bible = [n for n in used if bible_lower.get(n.lower(), {}).get("status") != "frozen"]
    print("角色圣经检查：")
    print(f"  本集涉及角色: {len(used)} 个")
    if missing_bible:
        print(f"  ⚠️ 未冻结: {missing_bible}（生成时可能面貌漂移）")
    else:
        print("  ✅ 全部已冻结")
    print()

    print("参数确认：")
    print("  步数 16 / 分辨率 640x384 / 带音频 / 单镜约 25 分钟")
    print()
    print("逐镜清单：")
    print(f"  {'镜':<5}{'首帧策略':<10}{'时长':<7}理由")
    for r in rows:
        print(f"  {r['shot']:<5}{r['type']:<10}{r['secs']:<7}{r['why'][:52]}")

    if a.json:
        print()
        print(json.dumps(rows, ensure_ascii=False, indent=1))

    print()
    print("=" * 60)
    print(f"确认后执行：")
    print(f"  python3 scripts/chain_generate.py {a.ep} " + " ".join(sids) + " --anchor-first --use-llm")
    return 0


if __name__ == "__main__":
    sys.exit(main())