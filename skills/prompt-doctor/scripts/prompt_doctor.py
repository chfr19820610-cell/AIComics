#!/usr/bin/env python3
"""prompt-doctor — AI 视频 prompt 体检（自包含，可单独拷走）

检查 7 类会让镜头「不动」的写法，每类都给实测依据。

来源：AIComics E01 35 镜的真实失败归因（全部有对照数据）

用法：
    python prompt_doctor.py "Medium shot of Zhao Qian turns and strides off"
    python prompt_doctor.py --file prompts.json
    python prompt_doctor.py --text "..." --json

退出码：0 = 无问题；1 = 有问题
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# (规则 ID, 严重度, 正则, 问题描述, 建议改法, 实测依据)
RULES = [
    # ── 致命：字面静止 ──────────────────────────
    ("FREEZE", "high", r"\b(freezes?|frozen|stands? still|motionless|lies? on his back|lies? on the ground)\b",
     "prompt 直接要求「静止/冻住」，模型会照做",
     "改成原地爆发动作：arches his back / props himself up / slams his palm down",
     "E01/S29 写 freezes in surprise → 静 93.6%（全片最差）"),

    # ── 高：位移动作（人物会走出画面）──────────────
    ("MOVE_OFF", "high",
     r"\b(turns? and strides? (off|away)|strides? (off|out|away)|walks? (off|away)|"
     r"pushes? (his|her|their) way through|stumbles? backward|breaks? into a run)\b",
     "位移动作会让人物走出画面，后段变空镜 → STALLED",
     "改成原地爆发：plants his feet and thrusts out a palm strike",
     "E01/S15 turns and strides off → 66.9%；改站定出掌 → 25.5%"),

    # ── 高：入场式写法（前几帧是空的）─────────────
    ("ENTER_LATE", "high",
     r"\b(steps? out|strides? out|emerges? from|walks? in|"
     r"(steps?|strides?|walks?) (out )?from behind)\b",
     "「从某处走出来」会让模型先画空场景，前几帧没有主体 → 静止率高",
     "改成 already standing / already beside（已经在场）",
     "E01/S27 step out → 40.1%；改 already standing → 28.0%"),

    # ── 中：复合动作冲突 ────────────────────────
    ("COMPOUND", "mid",
     r"\b(spot him|spots him|notices? him|stops? and|turns to look|turns and looks?)\b",
     "「位移 + 停下看」两个动作在时间上冲突，模型会选「停」",
     "删掉「停下看」，改成边走边看：eyes sweeping the corridor",
     "E01/S27 emerge... spot him → 80.9%"),

    # ── 中：微动作 ─────────────────────────────
    ("MICRO", "mid",
     r"\b(half a step|knees? buckle|retracts? his (palm|hand))\b",
     "幅度太小的动作常常不动（仅保留实测证实有害的词）",
     "换成整步 + 环境响应：strides forward three full paces, robe sweeping, dust bursting",
     "E01/S29 half a step → 67.5%；改 two full paces → 40.8%"),

    # ── 中：高频细节（JUMPY 来源）────────────────
    ("HIGH_FREQ", "mid",
     r"\b((hair|strands?) whipping)\b",
     "高频细节会让帧差频繁突变 → JUMPY（跳切）（仅保留实测证实有害的词）",
     "改成低频大形变：robe billowing / sleeves snapping / dust bursting",
     "E01/S11 hair whipping → 跳变 5；删掉后 → 跳变 0，通过"),

    # ── 低：多人同时做同一动作 ───────────────────
    ("TOGETHER", "low",
     r"\b(together|simultaneously|in unison|both .{0,20}(same|identical))\b",
     "多人同时做同一动作容易被画成静止的对称构图",
     "改成相对关系：one advances while the other retreats",
     "E01/S27 palm strikes together → 45.9%（比单人写法差 5.8 点）"),
]


def shot_kind(text: str) -> str:
    """识别景别：close / medium / wide / unmarked"""
    low = text.lower()
    if re.search(r"(extreme close-up|close-up|close up|macro|medium close-up)", low):
        return "close"
    if re.search(r"(medium shot|medium-wide|medium wide|full shot|two-shot)", low):
        return "medium"
    if re.search(r"(wide shot|long shot|establishing)", low):
        return "wide"
    return "unmarked"


def scan(text: str) -> list:
    """返回命中的问题列表（景别感知：MICRO 在特写镜里不判）"""
    low = text.lower()
    kind = shot_kind(text)
    hits = []
    for rid, sev, pat, problem, fix, evidence in RULES:
        m = re.search(pat, low)
        if not m:
            continue
        if rid == "MICRO" and kind == "close":
            continue
        hits.append({
            "rule": rid,
            "severity": sev,
            "matched": m.group(0),
            "shot_kind": kind,
            "problem": problem,
            "fix": fix,
            "evidence": evidence,
        })
    # 严重度排序
    order = {"high": 0, "mid": 1, "low": 2}
    return sorted(hits, key=lambda x: order[x["severity"]])


def report(text: str, as_json: bool) -> int:
    hits = scan(text)
    if as_json:
        print(json.dumps({"input": text[:200], "problems": hits, "count": len(hits)},
                         ensure_ascii=False, indent=1))
        return 0 if not hits else 1

    print()
    if not hits:
        print("PASS —— 没检出已知的「不动」写法")
        print()
        return 0

    print(f"检出 {len(hits)} 个问题：")
    print("=" * 74)
    for i, h in enumerate(hits, 1):
        sev = {"high": "致命", "mid": "中", "low": "低"}[h["severity"]]
        print(f"{i}. [{sev}] {h['rule']}  —— 命中 \"{h['matched']}\"")
        print(f"   问题：{h['problem']}")
        print(f"   改法：{h['fix']}")
        print(f"   实测：{h['evidence']}")
        print()
    return 1


def main():
    ap = argparse.ArgumentParser(description="AI 视频 prompt 体检")
    ap.add_argument("text", nargs="?", help="要检查的 prompt")
    ap.add_argument("--file", help="JSON 文件（{sid: prompt} 或 [prompt, ...]）")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    a = ap.parse_args()

    if a.file:
        p = Path(a.file)
        if not p.exists():
            print(f"文件不存在：{p}", file=sys.stderr)
            return 2
        data = json.loads(p.read_text(encoding="utf-8"))
        items = data.items() if isinstance(data, dict) else [(str(i), t) for i, t in enumerate(data)]
        bad = 0
        for key, txt in items:
            hits = scan(txt)
            if hits:
                bad += 1
                if a.json:
                    print(json.dumps({"id": key, "problems": hits}, ensure_ascii=False))
                else:
                    print(f"\n[{key}] {len(hits)} 个问题：")
                    for h in hits:
                        print(f"   - {h['rule']}: {h['fix']}")
        print(f"\n共 {len(list(data))} 条，有问题 {bad} 条")
        return 0 if bad == 0 else 1

    if a.text is None and not a.json:
        # 从 stdin 读
        txt = sys.stdin.read().strip()
    else:
        txt = a.text or ""
    if not txt:
        ap.print_help()
        return 2
    return report(txt, a.json)


if __name__ == "__main__":
    sys.exit(main())
