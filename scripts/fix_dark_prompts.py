#!/usr/bin/env python3
"""过暗镜 prompt 可见性修正：把「纯暗调」改成「暗但可辨识」。

背景（2026-11-25 分诊）：
71 个过暗镜中 59 个(83%)的 prompt 明确写了 black/dark/faint/silhouette，
模型忠实执行 → 画面黑到看不清。这是提示词设计问题，不是模型缺陷。

原则：不改叙事需要的暗调，只补「可见性」定语。

用法:
  python3 scripts/fix_dark_prompts.py --dry-run          # 预览
  python3 scripts/fix_dark_prompts.py                    # 写出 v3 文件
输出: state/projects/xianxia-12/prompts/{EP}_70_en_v3.json（不覆盖 v2）
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
TRIAGE = Path("/tmp/brightness_triage.json")

VIS_PHRASE = "Readable shadow detail, rim light defining the silhouette, one strong key light"
ALREADY = re.compile(r"readable shadow|rim light|dim but visible", re.I)
DARK_WORDS = re.compile(r"\b(black|pitch-black|dark|faint|gloom|shadowed|silhouette|murky|unlit)\b", re.I)


def enhance(p: str) -> tuple[str, bool]:
    if ALREADY.search(p):
        return p, False
    if not DARK_WORDS.search(p):
        return p, False
    if "Sound:" in p:
        head, tail = p.split("Sound:", 1)
        head = head.rstrip()
        if not head.endswith((".", ",", ";")):
            head += "."
        return head + " " + VIS_PHRASE + ". Sound:" + tail, True
    return p.rstrip().rstrip(".") + ". " + VIS_PHRASE + ".", True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    # 优先用 v2 清单（已按景别过滤，只含特写/中景），回退到旧 triage
    v2 = Path("/Users/eric/Desktop/hermes/AlComics/lists/v2_fix_close_medium.json")
    if v2.exists():
        rows = json.loads(v2.read_text(encoding="utf-8"))
        dark = [r for r in rows if r.get("bright") == "过暗/内容不足"]
    else:
        rows = json.loads(TRIAGE.read_text(encoding="utf-8"))
        dark = [r for r in rows if r["verdict"] == "过暗/内容不足"]
    by_ep: dict[str, list[str]] = {}
    for r in dark:
        by_ep.setdefault(r["ep"], []).append(r["shot"])

    total_changed = 0
    out_files = []
    for ep, sids in sorted(by_ep.items()):
        src = D / "prompts" / f"{ep}_70_en_v2.json"
        src_data = json.loads(src.read_text(encoding="utf-8"))
        new_data = dict(src_data)
        changed = []
        for sid in sids:
            if sid not in src_data:
                continue
            np_, did = enhance(src_data[sid])
            if did:
                new_data[sid] = np_
                changed.append(sid)
        total_changed += len(changed)
        print(f"{ep}: 过暗 {len(sids)} 镜，修正 {len(changed)} 镜  {changed[:8]}{'...' if len(changed) > 8 else ''}")
        if not a.dry_run and changed:
            dst = D / "prompts" / f"{ep}_70_en_v3.json"
            dst.write_text(json.dumps(new_data, ensure_ascii=False, indent=1), encoding="utf-8")
            out_files.append(str(dst))
    print(f"\n合计修正 {total_changed} 镜")
    if a.dry_run:
        # 展示 3 条样例
        shown = 0
        for ep, sids in sorted(by_ep.items()):
            src_data = json.loads((D / "prompts" / f"{ep}_70_en_v2.json").read_text(encoding="utf-8"))
            for sid in sids:
                np_, did = enhance(src_data.get(sid, ""))
                if not did:
                    continue
                print(f"\n--- {ep}/{sid} ---")
                print("  旧:", re.split(r"Sound:", src_data[sid])[0].strip()[:200])
                print("  新:", re.split(r"Sound:", np_)[0].strip()[:260])
                shown += 1
                if shown >= 3:
                    return 0
    else:
        print("写出:", out_files)
    return 0


if __name__ == "__main__":
    sys.exit(main())
