#!/usr/bin/env python3
"""840 镜生成监控 + 自愈

每 5 分钟检查一次：
1. h3stream 进程是否活着（死了 → 重启批量）
2. 当前镜是否卡住（同一镜超过 40 分钟无新 output → kill 并重试）
3. 连续失败（≥3 次 → 告警并跳过）

用法: python scripts/watch_840.py
"""
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"
H3 = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac")
PY = BASE / ".venv" / "bin" / "python"
LOG = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12/logs/watch.log")
BATCH_SCRIPT = Path("/Users/eric/Desktop/hermes/AlComics/scripts/batch_p6_align.sh")
STALL_MINUTES = 40
CHECK_INTERVAL = 300

EPS = ["E01", "E02", "E03", "E04", "E05", "E06",
       "E07", "E08", "E09", "E10", "E11", "E12"]


def log(msg):
    line = f"[{datetime.now().strftime('%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def count_done():
    total = 0
    per_ep = {}
    for ep in EPS:
        d = D / "assets" / ep / "h3video"
        n = len(list(d.glob("*.mp4"))) if d.exists() else 0
        per_ep[ep] = n
        total += n
    return total, per_ep


def h3_running():
    r = subprocess.run(["pgrep", "-f", "h3stream generate"],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def batch_running():
    r = subprocess.run(["pgrep", "-f", "batch_p6_align"],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def current_shot():
    """从 h3stream 进程的 --run-dir 参数找当前镜（最可靠）

    进程命令行含: --run-dir runs/p6_E01_S05
    """
    # macOS 的 `pgrep -a` 只给 PID、不给命令行，因此必须走 ps。
    # 这个 bug 会让 current_shot() 永远返回 None，进而使"同一镜卡住 40 分钟"
    # 的检测彻底失效（last_output_mtime(None) 直接 return None）。
    try:
        import re
        r = subprocess.run(["ps", "-axo", "pid=,command="],
                           capture_output=True, text=True)
        for line in r.stdout.splitlines():
            if "h3stream generate" not in line or "watch_840" in line:
                continue
            m = re.search(r"p6_(E\d{2})_(S\d{2,3})", line)
            if m:
                return f"{m.group(1)}/{m.group(2)}"
    except Exception:
        pass
    # 回退：从日志找
    try:
        log = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12/logs/p6_align.log")
        if log.exists():
            lines = log.read_text(encoding="utf-8", errors="ignore").splitlines()
            for line in reversed(lines[-300:]):
                if "🎬" in line:
                    parts = line.split("🎬")
                    if len(parts) > 1:
                        return parts[1].strip().split()[0]
    except Exception:
        pass
    return None


def last_output_mtime(shot):
    """当前镜的 run-dir 最近文件时间"""
    if not shot:
        return None
    ep, sid = shot.split("/")
    rundir = H3 / "runs" / f"p6_{ep}_{sid}"
    if not rundir.exists():
        return None
    mtimes = [f.stat().st_mtime for f in rundir.rglob("*") if f.is_file()]
    return max(mtimes) if mtimes else None


def kill_h3():
    """先优雅 SIGTERM（保住 checkpoint），5 秒后还在才 SIGKILL

    2026-11-16 实测：
    - kill -9（SIGKILL）→ checkpoint 损坏 → 重启从头跑（Round 15 压力测试）
    - kill（SIGTERM）→ h3stream 保存 state.json → 续传生效（Round 17 重启）
    """
    log("⚠️ kill h3stream（先优雅 SIGTERM）")
    subprocess.run(["pkill", "-f", "h3stream generate"], capture_output=True)
    time.sleep(5)
    r = subprocess.run(["pgrep", "-f", "h3stream generate"],
                       capture_output=True, text=True)
    if r.stdout.strip():
        log("  ⚠️ 优雅退出失败，强制 kill -9（checkpoint 可能损坏）")
        subprocess.run(["pkill", "-9", "-f", "h3stream generate"],
                       capture_output=True)
    time.sleep(2)


def start_batch():
    log("🚀 重启批量脚本")
    subprocess.Popen(["bash", str(BATCH_SCRIPT)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    time.sleep(5)


AUDIT_DIR = D / "logs" / "audit"


def audit_ready_episodes():
    """某集 70 镜齐 + 成片已生成 → 自动跑一次 accept_one 深度审核。

    用 marker 文件（logs/audit/<EP>.txt 是否存在）避免重复审核，
    脚本重启后依然记得审过哪些集。不通过时逐条打 ❌ 便于 grep。
    """
    if not AUDIT_DIR.exists():
        AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    for ep in EPS:
        shots = D / "assets" / ep / "h3video"
        n = len(list(shots.glob("*.mp4"))) if shots.exists() else 0
        if n < 70:
            continue
        final = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
        if not final.exists():
            continue
        report = AUDIT_DIR / f"{ep}.txt"
        if report.exists():
            continue
        try:
            r = subprocess.run([str(PY), str(BASE / "scripts" / "accept_one.py"), ep],
                               capture_output=True, text=True, timeout=600)
            out = (r.stdout or "") + (r.stderr or "")
            report.write_text(out, encoding="utf-8")
            if "结论: ✅ 通过" in out:
                log(f"🔍 审核 {ep}: ✅ 通过")
            else:
                log(f"🔍 审核 {ep}: ❌ 不通过（详见 logs/audit/{ep}.txt）")
                for line in out.splitlines():
                    if "❌" in line:
                        log(f"    {line.strip()}")
        except Exception as exc:
            log(f"🔍 审核 {ep} 异常: {type(exc).__name__}: {exc}")


def main():
    log("========== 840 镜监控启动 ==========")
    consecutive_fail = 0
    same_shot_checks = 0
    last_shot = None
    loop_errors = 0

    while True:
        try:
            # 返回新状态：参数是值传递，不接回来 consecutive_fail 永远是 0，
            # "连续 3 次异常才长等待"的分支就永远不触发。
            consecutive_fail, same_shot_checks, last_shot = _tick(
                consecutive_fail, same_shot_checks, last_shot)
        except Exception as exc:
            loop_errors += 1
            log(f"🔴 主循环异常 #{loop_errors}: {type(exc).__name__}: {exc}")
            if loop_errors >= 5:
                log("🔴 连续 5 次循环异常，退出（让外部重启）")
                raise
            time.sleep(60)
            continue
        loop_errors = 0


def _tick(consecutive_fail, same_shot_checks, last_shot):
        total, per_ep = count_done()
        shot = current_shot()

        # 全完成？
        if total >= 840:
            log("🎉 全部 840 镜完成！")
            raise SystemExit(0)

        # 记录
        if shot != last_shot:
            last_shot = shot
            same_shot_checks = 0
        else:
            same_shot_checks += 1

        status = "✅" if h3_running() else "❌"
        log(f"进度 {total}/840 | 当前 {shot or '无'} | h3stream {status} | 连续{consecutive_fail}次异常")

        # 1) h3stream 死了但批量还在 → 重启批量（会跳过已存在的）
        if not h3_running() and batch_running():
            log("⚠️ h3stream 进程消失但批量脚本还在，重启批量")
            kill_h3()
            time.sleep(5)
            start_batch()
            consecutive_fail += 1

        # 2) 批量脚本也死了 → 重启
        if not h3_running() and not batch_running():
            log("⚠️ h3stream 和批量脚本都没了，重启批量")
            start_batch()
            consecutive_fail += 1

        # 3) 同一镜超过 40 分钟无新文件 → 判定卡住
        mtime = last_output_mtime(shot)
        if mtime:
            stall = (time.time() - mtime) / 60
            if stall > STALL_MINUTES:
                log(f"⚠️ {shot} 已 {stall:.0f} 分钟无新文件，判定卡住，kill 重试")
                kill_h3()
                time.sleep(5)
                start_batch()
                consecutive_fail += 1

        # 连续异常 3 次 → 长等待
        if consecutive_fail >= 3:
            log("🔴 连续 3 次异常，等待 5 分钟后继续")
            consecutive_fail = 0
            time.sleep(300)

        # 每集跑完就自动深度审核（自愈之外的质量闭环）
        try:
            audit_ready_episodes()
        except Exception as exc:
            log(f"🔍 审核调度异常: {type(exc).__name__}: {exc}")

        time.sleep(CHECK_INTERVAL)
        return consecutive_fail, same_shot_checks, last_shot


if __name__ == "__main__":
    main()
