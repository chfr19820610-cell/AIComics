#!/usr/bin/env python3
"""从分镜表批量生成 prompt 与字幕（SOP v1.0）"""
from __future__ import annotations
import json, sys
from pathlib import Path

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, animation frames, ")
KIND = {"wide": "Wide shot of ", "medium": "Medium shot of ", "close": "Close-up of "}
# 2026-11-29 关键修复：剧本用中文名，character_bible 用英文名，两边没对上，
# 导致 12 集 prompt 里只有 6% 含角色外貌（实测 26/420）。
# 这里建立中→英映射。无定妆照的角色（苏璃/墨鳞蛟/金袍人形/天道使者/长老）不加外貌。
CN2EN = {
    "林昭": "Lin Zhao", "赵乾": "Zhao Qian", "老墨": "Lao Mo",
    "严崇": "Yan Chong", "玄尘子": "Xuan Chenzi",
    "青冥弟子": "disciple_a", "执法弟子": "disciple_b",
    # 2026-11-29 补齐（用 ARK 生成定妆照后加入）
    "墨鳞蛟": "Mo Linjiao", "金袍人形": "Golden Figure", "天道使者": "Heavenly Envoy",
}

NAME_CN = {"Lin Zhao": "林昭", "Zhao Qian": "赵乾", "Lao Mo": "老墨",
           "Yan Chong": "严崇", "Su Qingyin": "苏清音", "Xuan Chenzi": "玄尘子",
           "disciple_a": "杂役弟子", "disciple_b": "弟子"}


def ts(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s2 = sec % 60
    return ("%02d:%02d:%06.3f" % (h, m, s2)).replace(".", ",")


def build(ep):
    # 2026-11-30: 优先读长版（若有），否则读标准版
    sbp = D / "storyboards" / (ep + "_v1_long.json")
    if not sbp.exists():
        sbp = D / "storyboards" / (ep + "_v1.json")
    cbp = D / "character_bible.json"
    if not sbp.exists():
        return None
    sb = json.loads(sbp.read_text(encoding="utf-8"))
    bible = json.loads(cbp.read_text(encoding="utf-8")) if cbp.exists() else {}

    # 从剧本补角色到镜（分镜表的 characters 是空，需从描述推断）
    sp = D / "scripts" / (ep + ".json")
    chars_tbl = {}
    if sp.exists():
        sc = json.loads(sp.read_text(encoding="utf-8"))
        for c in sc.get("character_table", []):
            for sid in c.get("shot_ids", []):
                chars_tbl.setdefault(sid, []).append(c["character"])

    prompts = {}
    subs = []
    for s in sb["shots"]:
        sid = s["shot_id"]
        seg = s.get("segment", "")
        # 角色：优先分镜表，其次从 segment（剧本 shot_id）继承
        who_list = s.get("characters") or chars_tbl.get(seg, [])
        who = who_list[0] if who_list else ""
        # 中文名转英文（否则 bible.get 取不到）
        who = CN2EN.get(who, who)
        look = bible.get(who, {}).get("canonical", "") if who else ""
        prefix = KIND.get(s.get("shot_kind", "medium"), "Medium shot of ")
        # 2026-11-29 第 9 缺陷修复：分镜表的 description 是中文，直接拼进 prompt 会导致中英混杂。
        # 优先用翻译后的 description_en，没有才退回中文（会报警）。
        desc = s.get("description_en") or s.get("description", "")
        if desc and __import__("re").search(r"[\u4e00-\u9fff]", desc):
            desc = s.get("description_en", "")
        body = prefix + (look + ", " if look else "") + desc
        neg = ""
        if any(w in desc for w in ["血", "呕", "嘶", "吼", "扭曲", "狰狞"]):
            neg = " no fangs, no demon face, no horns, human face only,"
        sound = {"环境": "ambient wind", "动作": "cloth rustle", "对话": "quiet voice"}.get(
            s.get("category", ""), "quiet breath")
        prompts[sid] = ("%s%s%s fixed camera, muted light. Sound: %s. No music, no continuous drone, no dialogue."
                        % (STYLE, body, neg, sound))
        if s.get("line"):
            subs.append({"shot_id": sid, "speaker": s.get("speaker", ""),
                         "line": s["line"], "start": s["start_sec"], "end": s["end_sec"]})
    return prompts, subs


def main():
    eps = sys.argv[1:] or ["E02"]
    for ep in eps:
        r = build(ep)
        if not r:
            print(ep + ": 分镜表不存在")
            continue
        prompts, subs = r
        pp = D / "prompts" / (ep + "_35_en_v1.json")
        pp.parent.mkdir(parents=True, exist_ok=True)
        pp.write_text(json.dumps(prompts, ensure_ascii=False, indent=1), encoding="utf-8")
        lines = []
        for i, sub in enumerate(subs, 1):
            lines.append(str(i))
            lines.append(ts(sub["start"]) + " --> " + ts(sub["end"]))
            nm = NAME_CN.get(sub["speaker"], sub["speaker"])
            txt = sub["line"]
            # 补充台词里常自带「角色：」前缀，避免出现双冒号
            if nm and txt.startswith(nm + "："):
                lines.append(txt)
            elif nm:
                lines.append(nm + "：" + txt)
            else:
                lines.append(txt)
            lines.append("")
        sp = D / "storyboards" / (ep + "_v1.srt")
        sp.write_text(chr(10).join(lines), encoding="utf-8")
        print("%s: %d prompt + %d 字幕" % (ep, len(prompts), len(subs)))


if __name__ == "__main__":
    main()