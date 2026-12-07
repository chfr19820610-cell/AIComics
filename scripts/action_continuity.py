#!/usr/bin/env python3
"""动作连续性判断（v6 链式策略的第 3 道判据）。

背景（2026-11-27 实测）：
    S55->S56（弯腰撑起 -> 站直）用末帧承接 -> 静11.1%/跳0/后22.2%，三项全过
    S56->S57（站直特写 -> 弯腰捡布）用末帧承接 -> 静15.3%/跳6/后36.1%，反而比无首帧差
结论：链式只对「同一动作线」有效；动作跳变时首帧姿态与动作冲突，等价于跳切。

本模块判定相邻两镜是否属于同一动作线，供 v6 决定「末帧承接」还是「重锚定」。

用法:
    python3 scripts/action_continuity.py E01
    python3 scripts/action_continuity.py E01 --json
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")

# 动作链：同一链内的动作视为连续（上一镜的终点是本镜的起点）
# 有序动作链：索引小的动作在时间上先发生。
# 只有「上一镜动作索引 <= 本镜动作索引」才算同一动作线的延续。
# 反向（如 standing -> bends）是新动作开始，不能盲接末帧
# （2026-11-27 实测：S56 standing -> S57 bends 盲接失败，静止 15.3%/后半 36.1% 反比无首帧差）。
CHAINS = [
    ["bend", "rise", "stand", "straighten"],          # 弯 -> 起 -> 站
    ["kneel", "rise", "stand"],                        # 跪 -> 起 -> 站
    ["walk", "approach", "step", "stride", "stop", "halt", "arrive"],   # 走 -> 近 -> 停
    ["draw", "raise", "lift", "swing", "strike", "thrust", "slash"],    # 拔 -> 举 -> 挥
    ["turn", "face", "look", "stare", "glance", "peer"],                # 转 -> 视
    ["grip", "hold", "clutch", "release"],                              # 抓 -> 握 -> 放
    ["run", "dash", "sprint", "charge", "chase"],                       # 跑 -> 冲
    ["fall", "collapse", "drop", "land", "hit"],                        # 落 -> 倒
]

CONT = re.compile(r"\b(still|continues?|remains?|keeps?|maintains?|ongoing)\b", re.I)

# 2026-11-28 扩充：原白名单只有 37 个动作词，导致大量动作镜被误判"无动作"。
# 反例 E02/S01 "eyes **snapping** open"、S12 "**throwing** his head back and **screaming**"、
#        S08 "fingernails **digging** into wooden" —— 全部 findall 为空。
# 后果：这些镜被判"静立"→给定妆照→跳切风险。
# 教训：白名单式词表永远覆盖不全，只能持续补；更彻底的方案是词性标注或 LLM。
VERB_PAT = re.compile(
    r"\b(bend\w*|rise\w*|rises|stand\w*|straighten\w*|kneel\w*|walk\w*|approach\w*|"
    r"step\w*|stride\w*|stop\w*|halt\w*|arrive\w*|draw\w*|raise\w*|lift\w*|swing\w*|"
    r"strik\w*|thrust\w*|slash\w*|turn\w*|face\w*|look\w*|star\w*|glanc\w*|peer\w*|"
    r"grip\w*|hold\w*|clutch\w*|releas\w*|fall\w*|collaps\w*|drop\w*|land\w*|hit\w*|"
    r"runs?|running|ran|dash\w*|sprint\w*|charg\w*|chas\w*|"
    # —— 2026-11-28 新增 ——
    r"snap\w*|digs?|digging|dug|throw\w*|scream\w*|shout\w*|cry|cries|yell\w*|roar\w*|"
    r"laugh\w*|smil\w*|frown\w*|grimac\w*|winc\w*|sigh\w*|gasp\w*|breath\w*|pant\w*|"
    r"wipe\w*|rub\w*|press\w*|push\w*|pull\w*|open\w*|(?<!-)closes?(?!-up)|closing|closed|shut\w*|lock\w*|"
    r"shak\w*|nod\w*|tilt\w*|lean\w*|crouch\w*|sprawl\w*|stumbl\w*|stagger\w*|"
    r"sway\w*|trembl\w*|shiver\w*|twist\w*|spin\w*|whirl\w*|dart\w*|fle\w*|escap\w*|"
    r"pursu\w*|chas\w*|scrambl\w*|crawl\w*|climb\w*|jump\w*|leap\w*|hop\w*|"
    r"set\w*|lay\w*|plac\w*|put\w*|toss\w*|tosses|catche\w*|caught|grab\w*|"
    r"tighten\w*|loosen\w*|wraps?|wrap\w*|unwrap\w*|ties|untie\w*|"
    r"pour\w*|drip\w*|seep\w*|spill\w*|flow\w*|surge\w*|burst\w*|explod\w*)\b", re.I)


def body(prompt: str) -> str:
    b = prompt.split("animation frames,", 1)[1] if "animation frames," in prompt else prompt
    return re.split(r"Sound:", b)[0]


# 2026-11-28 修正：状态词不是"动作"，不应触发"动作镜→无首帧"。
# 反例 S07："Wide shot ... Lin Zhao kneeling at center, disciples forming a circle"
#        kneeling/standing 是静态姿态，画面是多人静态构图；
#        判成"有动作"→无首帧→模型不知人物位置→静止 61.1%（项目版仅 30.6%）。
#        这类 wide + 状态词的镜应当用定妆照锚定人物。
STATE_WORDS = {
    "kneeling", "kneel", "standing", "stand", "sitting", "sit",
    "lying", "leaning", "lean", "waiting", "look", "looking",
    "stare", "staring", "glance", "glancing", "face", "facing",
}


def verbs(prompt: str) -> set:
    return {m.lower() for m in VERB_PAT.findall(body(prompt))}


def action_verbs(prompt: str) -> set:
    """只返回真正的"动作过程"动词，排除静态姿态词。"""
    return {v for v in verbs(prompt) if v not in STATE_WORDS}


def _index_in(chain, verb):
    """返回动词在该有序链里的最小索引；不在链里返回 None。"""
    for i, w in enumerate(chain):
        if verb.startswith(w[:5]):
            return i
    return None


def same_chain(a: set, b: set):
    """只有当 prev 的动作索引 <= cur 的动作索引，才算同一动作线延续。"""
    for ch in CHAINS:
        pa = [_index_in(ch, v) for v in a]
        pb = [_index_in(ch, v) for v in b]
        pa = [i for i in pa if i is not None]
        pb = [i for i in pb if i is not None]
        if not pa or not pb:
            continue
        # 允许相同索引（同状态延续，如 stand -> standing）或向前推进
        if max(pb) >= min(pa):
            return True, "同动作链且方向一致(idx %d -> %d)" % (min(pa), max(pb))
        else:
            return False, "同链但反向(idx %d -> %d，新动作)" % (min(pa), max(pb))
    return False, ""


def continuity(prev_prompt: str, cur_prompt: str) -> dict:
    vp, vc = verbs(prev_prompt), verbs(cur_prompt)
    ok, why = same_chain(vp, vc)
    if ok:
        return {"chain": True, "layer": "rule", "reason": why,
                "prev_verbs": sorted(vp), "cur_verbs": sorted(vc)}
    if CONT.search(body(cur_prompt)):
        return {"chain": True, "layer": "keyword", "reason": "含延续词",
                "prev_verbs": sorted(vp), "cur_verbs": sorted(vc)}
    return {"chain": False, "layer": "fallback", "reason": "动作不同链，应重锚定",
            "prev_verbs": sorted(vp), "cur_verbs": sorted(vc)}


LLM_SYS = "你是漫剧分镜连贯性审查员。判断镜B能否直接用镜A的最后一帧作为本镜首帧生成。判断标准：YES=镜B的动作姿态是镜A的自然延续（人物位置、朝向、动作阶段能接上）；NO=镜B是新动作开始、场景变化或时间跳跃。只输出一行：YES 或 NO，然后一个破折号和不超过15字的理由。"


def _load_env():
    envf = Path("/Users/eric/Desktop/hermes/AlComics/.env.local")
    if not envf.exists():
        return
    import os as _os
    for line in envf.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        _os.environ.setdefault(k.strip(), v.strip().strip(chr(34)).strip(chr(39)))


def llm_continuity(prev_prompt: str, cur_prompt: str, timeout: float = 20.0):
    """LLM 语义判断（规则层不够宽时的第二层）。失败返回 None，由调用方兜底。"""
    import os
    import urllib.request
    _load_env()
    key = os.environ.get("AICOMIC_OPENAI_API_KEY", "")
    base = os.environ.get("AICOMIC_OPENAI_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("AICOMIC_SELF_REVIEW_MODEL", "deepseek-chat")
    if not key:
        return None
    user = "镜A: " + body(prev_prompt)[:600] + "  ||  镜B: " + body(cur_prompt)[:600]
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": LLM_SYS}, {"role": "user", "content": user}],
        "temperature": 0.0,
        "max_tokens": 60,
    }).encode("utf-8")
    req = urllib.request.Request(
        base + "/chat/completions", data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"].strip()
        return {"chain": text.upper().startswith("YES"), "layer": "llm", "reason": text[:60]}
    except Exception as e:
        return {"chain": None, "layer": "llm", "reason": "LLM失败:" + str(e)[:40]}


def continuity_full(prev_prompt: str, cur_prompt: str, use_llm: bool = False) -> dict:
    """完整三层：规则 -> LLM（可选）-> 兜底。"""
    r = continuity(prev_prompt, cur_prompt)
    if r["chain"] or not use_llm:
        return r
    lr = llm_continuity(prev_prompt, cur_prompt)
    if lr and lr.get("chain") is not None:
        return {"chain": bool(lr["chain"]), "layer": "llm", "reason": lr["reason"],
                "rule_reason": r["reason"]}
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    prompts = json.loads((D / "prompts" / (a.ep + "_70_en_v2.json")).read_text(encoding="utf-8"))
    sids = sorted(prompts, key=lambda s: int(s[1:]))
    out = []
    for i in range(1, len(sids)):
        r = continuity(prompts[sids[i - 1]], prompts[sids[i]])
        out.append({"prev": sids[i - 1], "cur": sids[i], "chain": r["chain"],
                    "layer": r["layer"], "reason": r["reason"]})
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    n = sum(1 for x in out if x["chain"])
    print("%s 相邻镜动作连续性（%d 对）：可链式 %d 对 / 需重锚定 %d 对" % (a.ep, len(out), n, len(out) - n))
    print("-" * 88)
    for x in out:
        mark = "链式" if x["chain"] else "重锚定"
        print("  %s->%s  %-8s%s" % (x["prev"], x["cur"], mark, x["reason"][:56]))
    return 0


if __name__ == "__main__":
    sys.exit(main())