#!/usr/bin/env python3
"""逐镜取优：v6.1 与项目当前版逐镜对比，每镜选更好的那个。

为什么需要（2026-11-28 实测）：v6.1 并非普遍改进。
  S03 静13.9%→11.1%（改善）、S04 31.9%→12.5%（改善）
  S02 27.8%→44.4%（变差）、S05 0%→31.9%（变差）
盲目全量替换会让本来好的镜变差，所以按镜择优。

判据（优先级从高到低）：
  1. 一边无 flags、另一边有 flags  → 选无 flags 的
  2. 两边都无 flags                → 比静止率，选低的
  3. 两边都有 flags               → 比 flag 数，再比静止率

用法:
  python3 scripts/best_of.py E01 /tmp/chain_E01                 # 只报告
  python3 scripts/best_of.py E01 /tmp/chain_E01 --apply         # 复制择优结果到 outdir
"""
from __future__ import annotations
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_any import analyze  # noqa: E402

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"

# 2026-11-28 新增：wide/micro 的 flags 是检测器局限（远景静止本就合理、
# 极特写如"布条滑落"本就不该有大动作），不能当取优的强判据。
# 实测 E01：取优后仍异常的 6 镜里 4 个是 wide/micro 的假阳性。
_FORGIVING_KINDS = {"wide", "micro", "unmarked"}


def _kind_of(ep: str, sid: str) -> str:
    """取该镜景别；读不到时按 unmarked 处理（即放宽）。"""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from chain_generate import shot_kind
        # 2026-11-29：优先 35 镜新版
        pf = D / "prompts" / f"{ep}_35_en_v1.json"
        if not pf.exists():
            pf = D / "prompts" / f"{ep}_70_en_v2.json"
        if pf.exists():
            prompts = json.loads(pf.read_text(encoding="utf-8"))
            return shot_kind(prompts.get(sid, ""))
    except Exception:
        pass
    return "unmarked"


def pick(new, old):
    """返回 (选哪边, 理由)。new/old 是 analyze() 的结果或 None。"""
    if new is None and old is None:
        return None, "两边都无文件"
    if old is None:
        return "new", "旧版缺失"
    if new is None:
        return "old", "新版缺失"
    nf, of = bool(new["flags"]), bool(old["flags"])
    if nf != of:
        return ("old" if nf else "new"), f"flags: 新={nf} 旧={of}"
    if not nf:
        # 2026-11-28 改进：都通过时不能只看静止率。
        # 反例 S08：v6.1 静16.7%/跳0 vs 项目版 静0%/跳10 —— 只比静止会选旧版，
        # 但旧版有 10 次跳变（离 12 的阈值只差 2），观感上跳切比轻微静止更伤。
        # 综合分 = 静止率 + 跳变数×2（跳变权重更高）
        def score(m):
            return m["static_pct"] + m["jumps"] * 2.0
        sn, so = score(new), score(old)
        if sn < so - 1.0:
            return "new", f"都通过, 综合分 {sn:.1f} < {so:.1f}(静{new['static_pct']}%/跳{new['jumps']})"
        if so < sn - 1.0:
            return "old", f"都通过, 综合分 {so:.1f} < {sn:.1f}(静{old['static_pct']}%/跳{old['jumps']})"
        return "old", f"都通过且综合分接近({sn:.1f} vs {so:.1f}), 保守留旧"
    if len(new["flags"]) < len(old["flags"]):
        return "new", f"flag 更少({len(new['flags'])} < {len(old['flags'])})"
    if len(old["flags"]) < len(new["flags"]):
        return "old", f"flag 更少({len(old['flags'])} < {len(new['flags'])})"
    if new["static_pct"] < old["static_pct"] - 2:
        return "new", f"flag 同数, 静止更低({new['static_pct']}% vs {old['static_pct']}%)"
    return "old", "flag 同数且静止接近, 保守留旧"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("newdir")
    ap.add_argument("--apply", action="store_true", help="把择优结果复制到 newdir/bestof/")
    a = ap.parse_args()

    newdir = Path(a.newdir)
    olddir = D / "assets" / a.ep / "h3video"
    outdir = newdir / "bestof"

    rows = []
    for nf in sorted(newdir.glob(f"{a.ep}_S*_16s.mp4")):
        sid = nf.stem.split("_")[1]
        of = olddir / f"{a.ep}_{sid}_h3.mp4"
        mnew = analyze(str(nf))
        mold = analyze(str(of)) if of.exists() else None
        # wide/micro 放宽：flags 转为软提示，改用综合分比较
        kind = _kind_of(a.ep, sid)
        if kind in _FORGIVING_KINDS and mnew and mold:
            def _score(x):
                return x["static_pct"] + x["jumps"] * 2.0
            sn, so = _score(mnew), _score(mold)
            if sn < so - 1.0:
                side, why = "new", f"[{kind}]放宽判据, 综合分 {sn:.1f} < {so:.1f}"
            elif so < sn - 1.0:
                side, why = "old", f"[{kind}]放宽判据, 综合分 {so:.1f} < {sn:.1f}"
            else:
                side, why = "old", f"[{kind}]放宽判据, 综合分接近({sn:.1f} vs {so:.1f})"
        else:
            side, why = pick(mnew, mold)
        rows.append({"shot": sid, "pick": side, "why": why,
                     "new": mnew, "old": mold, "newfile": nf, "oldfile": of})

    use_new = sum(1 for r in rows if r["pick"] == "new")
    use_old = sum(1 for r in rows if r["pick"] == "old")
    print(f"{a.ep} 逐镜取优：共 {len(rows)} 镜")
    print(f"  用 v6.1 新版: {use_new}")
    print(f"  保留项目旧版: {use_old}")
    print("-" * 96)
    print(f"{'镜':<6}{'选择':<6}{'新版(静/跳/后)':<22}{'旧版(静/跳/后)':<22}理由")
    for r in rows:
        def fmt(m):
            return f"{m['static_pct']:>5}/{m['jumps']:<2}/{m['tail_static_pct']:>5}" if m else "n/a"
        print(f"{r['shot']:<6}{r['pick']:<6}{fmt(r['new']):<22}{fmt(r['old']):<22}{r['why'][:42]}")

    # 汇总预期效果
    fin = []
    for r in rows:
        m = r["new"] if r["pick"] == "new" else r["old"]
        if m:
            fin.append(m)
    if fin:
        bad = sum(1 for m in fin if m["flags"])
        avg = sum(m["static_pct"] for m in fin) / len(fin)
        print("-" * 96)
        print(f"取优后预期：异常 {bad}/{len(fin)}，平均静止 {avg:.1f}%")

    if a.apply:
        outdir.mkdir(exist_ok=True)
        n = 0
        for r in rows:
            src = r["newfile"] if r["pick"] == "new" else r["oldfile"]
            if not src.exists():
                continue
            shutil.copy2(src, outdir / f"{a.ep}_{r['shot']}_best.mp4")
            n += 1
        (outdir / "bestof_report.json").write_text(
            json.dumps([{"shot": r["shot"], "pick": r["pick"], "why": r["why"]} for r in rows],
                       ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n已复制 {n} 个择优文件到 {outdir}，报告同目录")
    return 0


if __name__ == "__main__":
    sys.exit(main())