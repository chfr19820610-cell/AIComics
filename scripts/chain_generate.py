#!/usr/bin/env python3
"""链式生成（Chain Generation）—— 修正 v3「无首帧导致镜头间无承接」的缺陷。

SOP 第 2137 行的正确做法：
    每集第一镜用定妆照（身份基准）
    后续镜用上一镜真实末帧（动作连续）
    "只靠定妆照串不起动作；只靠末帧会丢失身份基准（误差沿链累积）"

但 SOP §29.4 也警告过「盲接会在景别突变时崩坏」。所以本脚本按镜序串联，
并在相邻两镜景别突变时改用定妆照/场景图重新锚定。

用法:
    python3 scripts/chain_generate.py E01 S55 S56 S57
    python3 scripts/chain_generate.py E01 S55 S56 S57 --anchor-first
输出: /tmp/chain_<ep>/<ep>_<sid>_16s.mp4  + 每镜末帧 <sid>_last.png
"""
from __future__ import annotations
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from action_continuity import continuity as action_continuity  # noqa: E402
from action_continuity import continuity_full, verbs as _verbs, action_verbs as _action_verbs  # noqa: E402
from analyze_any import analyze as _analyze  # noqa: E402

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"
H3 = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac")
CEL = BASE / "state" / "comfyui_real_output"
# h3stream 装在它自己的 venv 里，不能用 AlComics 的 .venv（2026-11-27 修）
PY = H3 / ".venv" / "bin" / "python"

NAMES = ["lin zhao", "zhao qian", "li muchen", "bai ling", "mo yuan",
         "su qing", "gu han", "cang wu", "xuan ming"]
# 2026-11-27 补全：Lao Mo(78次) 与 Yan Chong(38次) 本来就有定妆照，只是没映射进来
# 2026-11-30 补第 12 缺陷：原表只有 7 个角色，缺 disciple_a/b 和后来 ARK 生成的 3 个，
# 导致 S14（Disciple B）等镜"无定妆照可用"。
CHAR_KEYS = {
    "lin zhao": "linzhao",
    "zhao qian": "zhaoqian",
    "lao mo": "laomo",
    "yan chong": "yanchong",
    "li muchen": "limuchen",
    "su qingyin": "suqingyin",
    "xuan chenzi": "xuanchenzi",
    # prompt 里写的是 "Disciple A/B"（空格），不是下划线，两种都登记
    "disciple_a": "disciple_a",
    "disciple_b": "disciple_b",
    "disciple a": "disciple_a",
    "disciple b": "disciple_b",
    "mo linjiao": "molinjiao",
    "golden figure": "jinpaorenxing",
    "heavenly envoy": "tiandaoshizhe",
}


def shot_kind(prompt: str) -> str:
    b = prompt.split("animation frames,", 1)[1] if "animation frames," in prompt else prompt
    low = re.split(r"Sound:", b)[0].lower()
    if re.search(r"extreme close-up of|\bmacro\b", low) and not any(n in low for n in NAMES):
        return "micro"
    if re.search(r"(extreme close-up|close-up|close up|macro|medium close-up|pov shot)", low):
        return "close"
    if re.search(r"(medium shot|medium-wide|medium wide|full shot|two-shot)", low):
        return "medium"
    if re.search(r"(wide shot|extreme wide|establishing|distant view|environment shot|aerial|overhead|panoramic|long shot)", low):
        return "wide"
    return "unmarked"


def scene_key(prompt: str) -> str:
    low = prompt.lower()
    for k, pat in [("gate", r"mountain gate|sea of clouds"), ("court", r"training ground|courtyard|stone arena"),
                   ("hall", r"great hall|inner hall|corridor|stone hall"), ("altar", r"altar|sacrificial"),
                   ("forest", r"forest|woodland|bamboo"), ("cave", r"cave|cavern"),
                   ("cliff", r"cliff|precipice|ridge"), ("steps", r"bluestone steps|stone steps|stairs")]:
        if re.search(pat, low):
            return k
    return "unknown"


def find_scene(ep: str, key: str):
    """找场景图：本集 keyframes → 通用 scenes → E01/keyframes（通用场景库）。

    2026-11-28 补：SOP 设计上"通用场景图放 E01 目录，其他集可复用"，
    但原实现只查本集，导致 E02-E12 场景图命中率为 0。
    """
    for d in (D / "assets" / ep / "keyframes", D / "assets" / "scenes", D / "assets" / "E01" / "keyframes"):
        if not d.exists():
            continue
        hits = sorted(d.glob("*" + key + "*.png"))
        if hits:
            return hits[-1]
    return None


def extract_last(video: Path, out_png: Path) -> bool:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-sseof", "-0.25", "-i", str(video), "-frames:v", "1", "-update", "1", str(out_png)],
                       capture_output=True, text=True)
    return out_png.exists() and out_png.stat().st_size > 0


def frames_for(ep: str, sid: str) -> int:
    # 2026-11-30 修：优先读分镜表的 duration（长版 183s / 标准版 103s）
    # 原实现只读 runs/{ep}/alignment.json（70 镜时代的旧对齐文件），
    # 导致长版分镜表的 5-6 秒被无视，仍然按 3 秒生成。
    for suffix in ("_v1_long.json", "_v1.json"):
        sbp = D / "storyboards" / (ep + suffix)
        if not sbp.exists():
            continue
        sb = json.loads(sbp.read_text(encoding="utf-8"))
        shot = next((s for s in sb["shots"] if s["shot_id"] == sid), None)
        if shot and shot.get("duration"):
            n = int(round(float(shot["duration"]) * 24))
            while n % 17 != 5:
                n += 1
            return n
    # 回退：旧 alignment
    align = json.loads((D / "runs" / ep / "alignment.json").read_text(encoding="utf-8"))
    p = next(x for x in align["plan"] if x["shot_id"] == sid)
    n = int(round(float(p["actual_sec"]) * 24))
    while n % 17 != 5:
        n += 1
    return n


def char_ref(prompt: str):
    low = prompt.lower()
    for n, k in CHAR_KEYS.items():
        if n in low:
            hits = sorted(CEL.glob(f"cel_v2_{k}_*.png"))
            if hits:
                return hits[-1]
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("shots", nargs="+")
    ap.add_argument("--anchor-first", action="store_true", help="首镜用定妆照锚定身份")
    ap.add_argument("--use-llm", action="store_true",
                    help="动作连续性判定启用 LLM 语义层（更准，每对约0.3s）")
    a = ap.parse_args()

    # 2026-11-29：优先读 35 镜新版（SOP v1.0 重构版），没有才回退 70 镜旧版。
    # 旧版 70 镜的问题：特写 76%、对话 0%、无叙事结构。
    # 2026-12-05：优先 v2（按 SOP 22 节重写，特写镜保留原样）
    p_new = D / "prompts" / f"{a.ep}_35_en_v2.json"
    if not p_new.exists():
        p_new = D / "prompts" / f"{a.ep}_35_en_v1.json"
    p_old = D / "prompts" / f"{a.ep}_70_en_v2.json"
    p_use = p_new if p_new.exists() else p_old
    prompts = json.loads(p_use.read_text(encoding="utf-8"))
    print(f"[prompt] 使用 {p_use.name}（{len(prompts)} 镜）", flush=True)

    # 2026-12-07：生成前 prompt 体检（接线 skills/prompt-doctor）
    # 只警告不阻断 —— 已知有误报，硬拦会误杀
    _reviewer = Path(__file__).parent / "preflight_prompts.py"
    if _reviewer.exists():
        _r = subprocess.run([sys.executable, str(_reviewer), a.ep, "--quiet"],
                            capture_output=True, text=True)
        for _ln in (_r.stdout or "").splitlines():
            if _ln.strip():
                print(f"[预检] {_ln.strip()}", flush=True)
        if _r.returncode != 0:
            print("[预检] ⚠️ 有已知问题，仍继续生成（误报存在，须人工判断）", flush=True)

    outdir = Path(f"/tmp/chain_{a.ep}")
    outdir.mkdir(parents=True, exist_ok=True)

    prev_video = None
    prev_kind = None
    prev_scene = None
    prev_prompt = None
    prev_ok = True   # 2026-11-28 新增：上一镜的 v6.1 检测是否通过（控制误差传递）
    prev_flags = []  # 2026-11-30 新增：上一镜的异常标记
    prev_static_pct = None  # 2026-11-30 新增：上一镜的静止率（用于 60% 阈值判断）

    for i, sid in enumerate(a.shots, 1):
        prompt = prompts.get(sid)
        if not prompt:
            print(f"❌ {sid} 无 prompt"); return 1
        kind, scene = shot_kind(prompt), scene_key(prompt)

        # 决定本镜首帧（2026-11-28 补第 3 个缺口：环境镜优先用场景图）
        ff = None
        why = ""
        # 2026-11-28 修正：环境镜判定必须"无主角且无动作"。
        # 反例 S54：prompt 写 "an old sweeping servant glances over then keeps sweeping"，
        # 有具体人物和动作，却被判成环境镜 → 用纯建筑场景图当首帧 → 静止 70.8%（原本 8 步静 0%）。
        # 纯建筑图与"有人在动"的指令冲突，模型干脆不动。
        # 2026-11-28 第5个缺陷修正：场景图只能用于「纯静态环境描述」。
        # 反例 S02：prompt 有 "a basin of dirty water splashing in"，但 court.png 是空练武场，
        # 首帧与指令不符 → 静止 44.4%（原 8 步版 27.8% 通过）。S54 同因（70.8%）。
        # 数据：场景图 3 次使用 2 次变差；而无首帧典型只有 9.7%。
        # ⇒ 只要 prompt 里有动态元素，就不用场景图。
        _DYN = re.compile(r"\b(splash\w*|wind\w*|fire|flame\w*|dust\w*|flicker\w*|glow\w*|"
                          r"flow\w*|moving|blow\w*|crackl\w*|drift\w*|swirl\w*|rippl\w*|"
                          r"sweep\w*|billow\w*|shimmer\w*|pour\w*|cascad\w*|burst\w*|"
                          r"sparks?|embers?|mist\w*|smoke|steam)\b", re.I)
        # 2026-11-28 二次修正：上一版加的 DYN 动态词过滤太粗暴，会误杀有效场景图。
        # 反例 S06："stone railings ... banners swaying, panning camera" 用 court.png 得到 静0%/跳0 完美；
        # 而 S02 "水盆溅入"（图里没有水盆）才变差到 44.4%。
        # 真正判据是「prompt 元素是否都在首帧图里」，无法用正则判断 → 交给 best_of.py 逐镜取优兜底。
        _named = [n for n in CHAR_KEYS if n.lower() in prompt.lower()]
        _is_env = (not _named) and not _verbs(prompt)
        if _is_env and scene != "unknown":
            _sc_img = find_scene(a.ep, scene)
            if _sc_img:
                ff = _sc_img
                why = f"环境镜:场景图({scene})"
        if ff is not None:
            pass
        elif prev_video is None:
            if a.anchor_first:
                ff = char_ref(prompt)
                why = "首镜锚定:定妆照" if ff else "首镜:无可用定妆照"
            else:
                why = "首镜:无首帧"
        elif prev_scene not in ("unknown", scene) and scene != "unknown":
            ff = char_ref(prompt)
            why = f"场景切换({prev_scene}→{scene}):定妆照重锚定" if ff else "场景切换:无首帧"
        elif prev_kind in ("wide", "unmarked") and kind in ("close", "medium"):
            why = f"景别突变({prev_kind}→{kind}):无首帧(避免SOP §29.4 巨脸崩坏)"
        elif not continuity_full(prev_prompt or "", prompt, use_llm=a.use_llm)["chain"]:
            # 2026-11-28 实测修正：动作不连续时不能一律给定妆照。
            #   S57 定妆照 → 跳变 20（JUMPY 失败）；同一镜无首帧 → 跳变 7（通过）。
            #   定妆照是静态站姿，与"有动作"的镜天然冲突；无动作的静立/对话镜才适合定妆照。
            _r = continuity_full(prev_prompt or "", prompt, use_llm=a.use_llm)
            # 用 action_verbs 而非 verbs：kneeling/standing/face 是静态姿态，不算动作，
            # 否则 S07 这类"多人静态构图"会被判无首帧 → 静止 61.1%（2026-11-28 实测）
            _has_action = bool(_action_verbs(prompt))
            if _has_action:
                ff = None
                why = f"动作不连续[{_r['layer']}]·有动作:无首帧(定妆照会跳切)"
            else:
                ff = char_ref(prompt)
                why = (f"动作不连续[{_r['layer']}]·静立:定妆照" if ff
                       else f"动作不连续[{_r['layer']}]·静立:无定妆照可用")
        else:
            # 2026-11-30 第三次修正（数据细分）：异常末帧是否污染，取决于异常类型。
            #   FROZEN/STALLED 型（有运动但中途停滞）：可以承接。
            #     S03(FROZEN 40.3%)→S04 通过 13.9%；S08(FROZEN+STALLED 45.8%)→S09 通过 4.2%
            #   2026-11-30 第 4 次修正：不是按"类型"区分，而是按"严重程度"。
            #   实测：
            #     上游 <50%  → 承接安全：S03 40.3%→S04 ✅；S08 45.8%→S09 ✅
            #     上游 >60%  → 承接污染：S16 64.0%→S17 ❌；S25 75.0%→S26 ❌（86.1%）
            #   所以用静止率阈值 60% 判断，而不是看有没有 BLANK 标记。
            # 2026-11-30 第 5 次修正：阈值 60% -> 25%
            # 长版实测推翻了 60%：
            #   上游 0.0%(S03)   -> 下游 10.6%(S04) ✅ 安全
            #   上游 10.6%(S04)  -> 下游 31.2%(S05) ⚠️ 尚可
            #   上游 31.2%(S05)  -> 下游 47.2%(S06) ❌ 污染（三重异常）
            # 结论：31.2% 就已污染，阈值必须降到 25%。
            _prev_static = prev_static_pct if prev_static_pct is not None else 0
            if i >= 2 and _prev_static >= 25:
                ff = None
                why = f"上一镜({a.shots[i-2]})静止{_prev_static}%>25%,末帧不可用(防污染)"
            else:
                ff = outdir / f"{a.shots[i-2]}_last.png" if i >= 2 else None
                why = (f"链式承接:上一镜末帧({a.shots[i-2]})" if ff and ff.exists()
                       else "承接帧缺失:无首帧")
                if i >= 2 and _prev_static > 0:
                    why += f"(上游静{_prev_static}%)"

        n = frames_for(a.ep, sid)
        secs = n / 24
        out = outdir / f"{a.ep}_{sid}_16s.mp4"
        cmd = [str(PY), "-m", "h3stream.cli", "generate",
               "--model-dir", "models",
               "--width", os.environ.get("H3_W", "640"),
               "--height", os.environ.get("H3_H", "384"),
               "--seconds", f"{secs:.4f}", "--steps", "16", "--i-understand-experimental", "--audio",
               "--prompt", prompt, "--output", str(out),
               "--run-dir", f"runs/chainv6_{a.ep}_{sid}"]
        # 2026-12-03 峰哥决策：全部纯文生（H3_NO_FIRST_FRAME=1 时忽略所有首帧）
        if os.environ.get("H3_NO_FIRST_FRAME") == "1":
            ff = None
            why = "纯文生(无首帧·峰哥决策)"
        if ff and Path(ff).exists():
            cmd += ["--first-frame", str(ff)]

        print(f"[{i}/{len(a.shots)}] {sid} frames={n} kind={kind} scene={scene} | {why}", flush=True)
        r = subprocess.run(cmd, cwd=str(H3), capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            print(f"  ❌ 生成失败: {(r.stderr or '')[-300:]}", flush=True)
            return 1
        print(f"  ✅ 完成 {out.stat().st_size//1024}KB", flush=True)

        last_png = outdir / f"{sid}_last.png"
        if extract_last(out, last_png):
            print(f"  📸 末帧已抽出 {last_png.name}", flush=True)
        else:
            print(f"  ⚠️ 末帧抽取失败，下一镜将无承接", flush=True)
        # 检测本镜并打印（用于事后取优对比）。
        # 2026-11-28 注意：曾试图用"上游未通过就不用其末帧"阻断误差传递，
        # 但 E01 16 镜数据反驳了该假设——上游不通过的 5 镜下游平均静止仅 8.6%，
        # 上游通过的 11 镜下游平均 26.7%（更差）。故不阻断，只记录。
        _m = _analyze(str(out))
        prev_ok = bool(_m) and not _m["flags"]
        prev_flags = _m["flags"] if _m else []
        prev_static_pct = _m["static_pct"] if _m else None
        if _m:
            _tag = "通过" if prev_ok else ",".join(_m["flags"])
            print(f"  检测: 静{_m['static_pct']}% 跳{_m['jumps']} -> {_tag}"
                  + ("" if prev_ok else "  ⚠️ 末帧将不用于下一镜"), flush=True)
        prev_video, prev_kind, prev_scene, prev_prompt = out, kind, scene, prompt

    print("=== 链式生成完成 ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
