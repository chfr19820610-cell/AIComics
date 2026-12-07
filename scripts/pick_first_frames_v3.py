#!/usr/bin/env python3
"""首帧策略 v3 —— 修掉 v2 的核心缺陷：「动作镜配静态定妆照 ⇒ 跳切」。

v2 的问题（2026-11-25 定量取证）
--------------------------------
E01 70 镜里 37 镜共用同一张林昭定妆照（53%），15 个 JUMPY 中 14 个出自定妆照首帧。
按首帧类型回归：
    无首帧   → 静止 48.2%，JUMPY 0
    定妆照   → 静止 10.3%，JUMPY 14   ← 锚死了站姿，模型硬做动作就跳
    场景图   → 静止 19.0%，JUMPY 1
结论：首帧给「运动锚点」能压静止，但姿态与动作冲突就产生跳切。
所以不是「要不要首帧」，而是「哪类镜给哪种首帧」。

v3 规则（按优先级）
------------------
1. 环境镜（无角色名 或 明确 Environment/wide establishing）
     → 场景图（gate/court/hall/forest/cave/cliff/altar）；缺图则无首帧
2. 人物动作镜（有动作动词 或 真运镜词，fixed camera 不算）
     → 无首帧（让模型自由发挥，避免被站姿锁死）
3. 人物静立/对话镜（无动作无运镜）
     → 角色定妆照（保一致性，且静止风险低）
4. 其余 → 无首帧

用法
  python3 scripts/pick_first_frames_v3.py E01            # 生成 first_frame_plan_v3.json
  python3 scripts/pick_first_frames_v3.py E01 --show     # 同时打印分类统计与明细
  python3 scripts/pick_first_frames_v3.py E01 --dry-run  # 只统计不写文件
"""
from __future__ import annotations
import argparse
import json
import re
from collections import Counter
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")

CHAR_KEYS = {
    "Lin Zhao": "linzhao",
    "Zhao Qian": "zhaoqian",
    "Li Muchen": "limuchen",
    "Bai Ling": "bailing",
    "Mo Yuan": "moyuan",
    "Su Qing": "suqing",
    "Gu Han": "guhan",
    "Cang Wu": "cangwu",
    "Xuan Ming": "xuanming",
}
# 非主角的群演定妆照
EXTRA_CHAR = {
    r"disciple": "disciple_a",
    r"elder": "laomo",
    r"yan chong": "yanchong",
}

SCENE_PATTERNS = [
    ("gate",   r"mountain gate|sea of clouds|Sword Sect gate|stone plaque"),
    ("court",  r"training ground|training courtyard|stone arena|bluestone (courtyard|training)"),
    ("hall",   r"great hall|inner hall|main hall|corridor|throne room|stone hall"),
    ("altar",  r"altar|sacrificial|ritual platform"),
    ("forest", r"forest|woodland|bamboo grove|pine trees"),
    ("cave",   r"cave|cavern|grotto|underground"),
    ("cliff",  r"cliff|precipice|mountain ridge|summit"),
    ("steps",  r"bluestone (steps|stairs)|stone steps|stone stairs|stone staircase"),
]

ACT = re.compile(
    r"\b(grips?|gripping|stands?|standing|bends?|bending|picks?|picking|shakes?|shaking|"
    r"folds?|folding|tucks?|tucking|pauses?|pausing|turns?|turning|rewraps?|rewrapping|"
    r"curls?|curling|steps?|stepping|walks?|walking|runs?|running|raises?|raising|lifts?|"
    r"lifting|draws?|drawing|pushes?|pushing|pulls?|pulling|swings?|swinging|strikes?|"
    r"striking|thrusts?|thrusting|slashes?|drops?|dropping|falls?|falling|rises?|rising|"
    r"kneels?|kneeling|leans?|leaning|breathes?|swallows?|tightens?|tightening|charges?|"
    r"charging|leaps?|leaping|dodges?|dodging|blocks?|blocking|explodes?|shatters?|erupts?|"
    r"clashes?|barely avoids|staggers?|collapses?)\b", re.I)

CAM = re.compile(
    r"(push-in|pull-back|push in|pull back|\bpan\b|pans|\btrack\b|tracking|\bzoom\b|"
    r"dolly|crane|orbit|handheld|slow push|sweeping shot|tilt up|tilt down|whip pan)", re.I)

FIXED_CAM = re.compile(r"\bfixed camera\b|\bstatic camera\b|\blocked camera\b", re.I)


def find_scene(ep: str, key: str):
    d1 = D / "assets" / ep / "keyframes"
    d2 = D / "assets" / "scenes"
    for d in (d1, d2):
        if not d.exists():
            continue
        hits = sorted(d.glob(f"*{key}*.png"))
        if hits:
            return hits[-1]
    return None


def find_cel(key: str):
    d = Path("/Users/eric/Desktop/hermes/AlComics/state/comfyui_real_output")
    hits = sorted(d.glob(f"cel_v2_{key}_*.png"))
    return hits[-1] if hits else None


def body_of(p: str) -> str:
    b = p.split("animation frames,", 1)[1] if "animation frames," in p else p
    return re.split(r"Sound:", b)[0]


def decide(ep: str, sid: str, prompt: str) -> dict:
    b = body_of(prompt)
    low = b.lower()

    # 0) 群演镜优先：有 disciple/crowd/onlooker 但无主角名 → 用群演定妆照
    #    （bug 修复 2026-11-26：原逻辑环境镜判定在前，导致 S10/S17/S31 群像镜被当环境镜、
    #     白白丢掉首帧，静止风险徒增）
    named = [n for n in CHAR_KEYS if n.lower() in low]
    if not named and re.search(r"\b(disciples?|crowd|onlookers?|servants?|elders?|bystanders?)\b", low):
        img = find_cel("disciple_a")
        if img:
            return {"type": "char", "path": str(img), "reason": "群演镜·弟子定妆照"}

    # 1) 环境镜：无角色名且能匹配场景
    is_env = (not named) or bool(re.search(r"\benvironment shot\b", low))
    if is_env:
        for key, pat in SCENE_PATTERNS:
            if re.search(pat, low):
                img = find_scene(ep, key)
                if img:
                    return {"type": "env", "path": str(img), "reason": f"环境镜·{key}"}
                return {"type": "none", "path": None, "reason": f"环境镜·缺{key}场景图"}
        return {"type": "none", "path": None, "reason": "环境镜·无匹配场景图"}

    # 2) 人物动作镜：动作词 或 真运镜
    acts = ACT.findall(low)
    has_cam = bool(CAM.search(low)) and not FIXED_CAM.search(low)
    if acts or has_cam:
        why = []
        if acts:
            why.append(f"动作×{len(acts)}")
        if has_cam:
            why.append("运镜")
        # 多阶段动作额外提示
        if len(set(acts)) >= 3:
            why.append("多阶段")
        return {"type": "none", "path": None, "reason": "动作镜不用静态首帧（" + "+".join(why) + "）"}

    # 3) 人物静立 → 定妆照
    for n in CHAR_KEYS:
        if n.lower() in low:
            img = find_cel(CHAR_KEYS[n])
            if img:
                return {"type": "char", "path": str(img), "reason": f"静立镜·{n}定妆照"}
    for pat, key in EXTRA_CHAR.items():
        if re.search(pat, low):
            img = find_cel(key)
            if img:
                return {"type": "char", "path": str(img), "reason": f"静立镜·群演{key}"}

    return {"type": "none", "path": None, "reason": "无匹配"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    prompts = json.loads((D / "prompts" / f"{a.ep}_70_en_v2.json").read_text(encoding="utf-8"))
    plan = {}
    for sid, p in prompts.items():
        plan[sid] = decide(a.ep, sid, p)

    kinds = Counter(v["type"] for v in plan.values())
    print(f"{a.ep} 首帧策略 v3：共 {len(plan)} 镜")
    for k in ("env", "char", "none"):
        print(f"  {k:<5}: {kinds.get(k, 0)}")
    reasons = Counter(v["reason"] for v in plan.values())
    print("\n理由分布：")
    for r, n in reasons.most_common(12):
        print(f"  {n:>3}  {r}")

    if a.show:
        print("\n明细：")
        for sid in sorted(plan):
            v = plan[sid]
            p = (v["path"] or "-").split("/")[-1][:40]
            print(f"  {sid}  {v['type']:<5} {p:<42} {v['reason']}")

    if not a.dry_run:
        out = D / "runs" / a.ep / "first_frame_plan_v3.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n写出 {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
