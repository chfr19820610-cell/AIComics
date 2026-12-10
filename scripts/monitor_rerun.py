#!/usr/bin/env python3
"""全量重跑进度监控 —— 56 小时期间随时看跑到哪了。

用法：
    python scripts/monitor_rerun.py E01
    python scripts/monitor_rerun.py E01 --watch 60    # 每 60 秒刷新
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DEST = BASE / "state" / "projects" / "xianxia-12" / "assets" / "E01"
H3RUNS = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/runs")
LOGS = BASE / "state" / "projects" / "xiaxia-12" / "logs"


def probe_latest_run(ep: str):
    """找最新的 chainv6_<ep>_S* 目录，返回 (sid, phase, step, latents_age_sec, alive)"""
    dirs = sorted(H3RUNS.glob(f"chainv6_{ep}_S*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not dirs:
        return None
    d = dirs[0]
    sid = d.name.replace(f"chainv6_{ep}_", "")
    st = d / "state.json"
    phase, step, total = "?", 0, 0
    if st.exists():
        try:
            s = json.loads(st.read_text())
            phase = s.get("phase", "?")
            step = s.get("completed_step", 0)
            total = s.get("total_steps", 0)
        except Exception:
            pass
    lats = sorted(d.glob("latents-step-*.npz"), key=lambda p: p.stat().st_mtime)
    age = None
    if lats:
        age = int(time.time() - lats[-1].stat().st_mtime)
    # ETA 估算：用第一步耗时 × 剩余步数 + 解码预留
    eta = None
    if len(lats) >= 2:
        try:
            t0 = lats[0].stat().st_mtime
            t1 = lats[-1].stat().st_mtime
            per_step = (t1 - t0) / (len(lats) - 1)
            remain = max(0, total - step) * per_step
            eta = int(remain + 480)  # 解码约 8 分钟
        except Exception:
            eta = None
    # 进程是否活着
    try:
        out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
        alive = "h3stream" in out
    except Exception:
        alive = False
    return sid, phase, step, total, age, alive, len(lats), eta


def count_done(ep: str):
    """统计已完成的镜（h3video 里今天之后的文件）"""
    files = sorted(DEST.glob("h3video/*.mp4"))
    return len(files)


def report(ep: str):
    print(f"\n=== {ep} 全量重跑监控  {time.strftime('%H:%M:%S')} ===")
    info = probe_latest_run(ep)
    if not info:
        print("  没有正在进行的 run 目录")
    else:
        sid, phase, step, total, age, alive, nlat, eta = info
        print(f"  当前镜: {sid}")
        print(f"  阶段:   {phase}  {step}/{total}")
        print(f"  latents: {nlat} 个" + (f"，最新 {age} 秒前" if age is not None else "（无）"))
        print(f"  进程:   {'✅ 活着' if alive else '❌ 死了'}")
        if eta is not None:
            h, m = divmod(eta // 60, 60)
            print(f"  预计剩余: {h}小时{m}分" if h else f"  预计剩余: {m}分")
        # 判活建议
        if not alive:
            print("  ⚠️ 进程不在，可能已完成或崩溃，看日志确认")
        elif age is not None and age > 480:
            print(f"  ⚠️ latents {age} 秒没更新（>8分钟），可能真卡了")

    print(f"  已产出: {count_done(ep)}/35 镜")

    # 最近日志
    logs = sorted((BASE / "state" / "projects" / "xianxia-12" / "logs").glob("rerun_all_*.log"))
    if logs:
        print(f"  最新日志: {logs[-1].name}")
        try:
            tail = logs[-1].read_text(encoding="utf-8").splitlines()[-3:]
            for ln in tail:
                print(f"    {ln}")
        except Exception:
            pass
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep", nargs="?", default="E01")
    ap.add_argument("--watch", type=int, default=0, help="每 N 秒刷新")
    a = ap.parse_args()

    if a.watch <= 0:
        report(a.ep)
        return 0
    try:
        while True:
            report(a.ep)
            time.sleep(a.watch)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
