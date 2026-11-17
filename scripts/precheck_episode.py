#!/usr/bin/env python3
"""单集合成前置检查（run before rebuild_episode.py）

为什么需要：一集 70 镜要跑 14 小时，合成是最后一步。若此时才发现某镜缺失、
时长错位、或 prompt 缺条，前面 14 小时就白跑一半。本脚本在合成前把
"合成到底需不需要这些东西"逐项验证一遍。

检查项（全部通过才 exit 0）：
  1. alignment.json 存在且有 70 镜
  2. prompts/<EP>_70_en.json 有 70 条，且 plan 里每镜都能取到 prompt
  3. 每镜 mp4 存在、非空、含视频流、时长与 alignment.frames 一致（±0.3s）
  4. has_dialogue 与 dialogue 字段自洽（有台词的一定有对话文本）
  5. 台词镜的 frames 是否够容纳台词（按中文字数 × 0.28s 粗估 + 0.4s 留白）
  6. alignment 总时长在 180-240s 合理区间

用法:
    python scripts/precheck_episode.py E04
    python scripts/precheck_episode.py E04 E05 E06
"""
import json
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "state", "projects", "xianxia-12")
FFMPEG = "/Users/eric/.local/bin/ffmpeg"
if not os.path.exists(FFMPEG):
    FFMPEG = "ffmpeg"

TOLERANCE = 0.3          # 秒
TARGET_MIN, TARGET_MAX = 180.0, 240.0
SEC_PER_CHAR = 0.266     # 中文语速：按 E01 九句实测 TTS 校准（0.243-0.299 s/字）
LEAD_OUT = 0.2           # 每句最少留白


def video_duration(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path],
                       capture_output=True, text=True)
    if "Video:" not in r.stderr:
        return None
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            try:
                t = line.split("Duration:")[1].split(",")[0].strip()
                h, m, s = t.split(":")
                return int(h) * 3600 + int(m) * 60 + float(s)
            except Exception:
                return None
    return None


def check(ep):
    problems = []
    warns = []

    align_p = os.path.join(D, "runs", ep, "alignment.json")
    shots_p = os.path.join(D, "prompts", f"{ep}_70_en.json")
    vid_dir = os.path.join(D, "assets", ep, "h3video")

    if not os.path.exists(align_p):
        return [f"{ep}: alignment.json 缺失"], []
    if not os.path.exists(shots_p):
        return [f"{ep}: prompts/{ep}_70_en.json 缺失"], []

    align = json.load(open(align_p, encoding="utf-8"))
    plan = align.get("plan", [])
    prompts = json.load(open(shots_p, encoding="utf-8"))

    # 1) 镜数
    if len(plan) != 70:
        problems.append(f"{ep}: alignment 只有 {len(plan)} 镜（应 70）")
    if len(prompts) != 70:
        problems.append(f"{ep}: prompts 只有 {len(prompts)} 条（应 70）")

    # 6) 总时长
    total = sum(p["frames"] for p in plan) / 24.0
    if not (TARGET_MIN <= total <= TARGET_MAX):
        problems.append(f"{ep}: 总时长 {total:.1f}s 超出 {TARGET_MIN}-{TARGET_MAX}s")

    missing, mismatched, speech_tight = [], [], []
    for p in plan:
        sid = p["shot_id"]

        # 2) prompt
        if sid not in prompts or not str(prompts.get(sid, "")).strip():
            missing.append(f"{sid}(无prompt)")

        # 4) 台词自洽
        has = bool(p.get("has_dialogue"))
        text = (p.get("dialogue") or "").strip()
        if has and not text:
            problems.append(f"{ep}/{sid}: has_dialogue=True 但 dialogue 为空")

        # 3) 视频
        f = os.path.join(vid_dir, f"{ep}_{sid}_h3.mp4")
        if not os.path.exists(f) or os.path.getsize(f) < 10000:
            missing.append(sid)
            continue
        act = video_duration(f)
        exp = p["frames"] / 24.0
        if act is None:
            problems.append(f"{ep}/{sid}: 无法读取时长（可能损坏）")
        elif abs(act - exp) > TOLERANCE:
            mismatched.append(f"{sid}(期望{exp:.2f}s 实际{act:.2f}s)")

        # 5) 台词容量
        if has and text:
            # TTS 只读正文，「角色：」前缀不计入时长
            body = text.split("：", 1)[-1] if "：" in text else text
            need = len(body) * SEC_PER_CHAR + LEAD_OUT
            if exp < need:
                speech_tight.append(f"{sid}({exp:.2f}s < 需{need:.2f}s, {len(text)}字)")

    if missing:
        problems.append(f"{ep}: 缺视频/缺 prompt {len(missing)} 镜: {missing[:8]}")
    if mismatched:
        problems.append(f"{ep}: 时长不一致 {len(mismatched)} 镜: {mismatched[:6]}")
    if speech_tight:
        warns.append(f"{ep}: 台词可能偏挤 {len(speech_tight)} 镜: {speech_tight[:5]}")

    return problems, warns


def main(argv):
    eps = [a for a in argv if not a.startswith("-")]
    if not eps:
        print(__doc__)
        return 2
    all_ok = True
    for ep in eps:
        problems, warns = check(ep)
        if problems:
            all_ok = False
            print(f"❌ {ep} 合成前置检查未通过:")
            for p in problems:
                print(f"   - {p}")
        else:
            print(f"✅ {ep} 合成前置检查通过")
        for w in warns:
            print(f"   ⚠️ {w}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
