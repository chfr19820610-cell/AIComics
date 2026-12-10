#!/usr/bin/env python3
"""生成前 prompt 体检 —— 在烧 GPU 之前拦截已知的「呆板」写法。

这是 prompt-doctor 接进流水线的入口。
chain_generate.py 生成前会调用它；也可以单独跑。

用法：
    python scripts/preflight_prompts.py E01
    python scripts/preflight_prompts.py E01 --strict   # 有问题直接退出 1

退出码：0 无问题 / 1 有问题（--strict 时）/ 2 找不到 prompt
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SKILL = BASE / "skills" / "prompt-doctor" / "scripts"

# 直接 import skill 里的规则，不复制一份（单一真相源）
sys.path.insert(0, str(SKILL))
try:
    from prompt_doctor import scan, shot_kind
except ImportError as e:
    print(f"找不到 prompt-doctor：{e}", file=sys.stderr)
    print(f"预期路径：{SKILL}/prompt_doctor.py", file=sys.stderr)
    sys.exit(2)


def find_prompts(ep: str) -> Path | None:
    d = BASE / "state" / "projects" / "xianxia-12" / "prompts"
    for name in (f"{ep}_35_en_v2.json", f"{ep}_35_en_v1.json", f"{ep}_70_en_v2.json"):
        p = d / name
        if p.exists():
            return p
    return None


def main():
    ap = argparse.ArgumentParser(description="生成前 prompt 体检")
    ap.add_argument("ep", help="集号，如 E01")
    ap.add_argument("--strict", action="store_true", help="有问题时退出码 1")
    ap.add_argument("--quiet", action="store_true", help="只打印汇总")
    a = ap.parse_args()

    p = find_prompts(a.ep)
    if not p:
        print(f"找不到 {a.ep} 的 prompt 文件", file=sys.stderr)
        return 2

    data = json.loads(p.read_text(encoding="utf-8"))
    print(f"  读取: {p.name}  ({len(data)} 条)")

    bad = {}
    for sid in sorted(data):
        hits = scan(data[sid])
        if hits:
            bad[sid] = hits

    if not bad:
        print(f"  ✅ 全部 {len(data)} 条无「呆板」写法")
        return 0

    print(f"  ⚠️ {len(bad)}/{len(data)} 条命中已知问题：")
    by_rule = {}
    for sid, hits in bad.items():
        for h in hits:
            by_rule.setdefault(h["rule"], []).append(sid)

    for rule, sids in sorted(by_rule.items(), key=lambda x: -len(x[1])):
        print(f"    {rule:12} {len(sids):2} 镜  {', '.join(sids[:6])}{' ...' if len(sids) > 6 else ''}")

    if not a.quiet:
        print()
        print("  明细（前 5 条）：")
        for sid in list(bad)[:5]:
            h = bad[sid][0]
            print(f"    {sid} [{h['severity']}] {h['rule']}: {h['matched']}")
            print(f"          → {h['fix']}")

    print()
    print("  完整改法见 skills/prompt-doctor/SKILL.md")
    return 1 if a.strict else 0


if __name__ == "__main__":
    sys.exit(main())
