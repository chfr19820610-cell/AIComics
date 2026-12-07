#!/usr/bin/env python3
"""把分镜表的中文 description 翻译成英文（修第 9 缺陷：prompt 中英混杂）"""
from __future__ import annotations
import json, re, sys, urllib.request
from pathlib import Path

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"


def load_env():
    env = {}
    p = BASE / ".env.local"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def translate_batch(ep, items):
    """items: [(shot_id, cn_desc), ...] -> {shot_id: en_desc}"""
    env = load_env()
    key = env.get("AICOMIC_OPENAI_API_KEY", "")
    url = env.get("AICOMIC_OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    model = env.get("AICOMIC_SELF_REVIEW_MODEL", "deepseek-chat")
    if not key:
        return None
    payload = [{"id": sid, "cn": cn} for sid, cn in items]
    prompt = (
        "你是动画分镜师。把下面的中文镜头描述翻译成简洁的英文视觉描述（用于 AI 视频生成 prompt）。"
        + chr(10)
        + "要求：" + chr(10)
        + "1. 只翻译画面内容，不要加解释" + chr(10)
        + "2. 每条 15-40 个英文单词" + chr(10)
        + "3. 保留具体动作、姿态、表情、景物细节" + chr(10)
        + "4. 不要出现中文" + chr(10)
        + "5. 输出 JSON 数组：[{id, en}, ...]" + chr(10) + chr(10)
        + json.dumps(payload, ensure_ascii=False)
    )
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 4000, "temperature": 0.3}).encode()
    req = urllib.request.Request(url + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + key})
    raw = urllib.request.urlopen(req, timeout=120).read()
    resp = json.loads(raw)
    txt = resp["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", txt, re.S)
    if not m:
        print("  " + ep + ": LLM 无 JSON，返回 " + str(len(txt)) + " 字符")
        return None
    arr = json.loads(m.group(0))
    return {x["id"]: x["en"] for x in arr if "id" in x and "en" in x}


def main():
    eps = sys.argv[1:] or ["E01"]
    for ep in eps:
        sbp = D / "storyboards" / (ep + "_v1.json")
        if not sbp.exists():
            print(ep + ": 分镜表不存在")
            continue
        sb = json.loads(sbp.read_text(encoding="utf-8"))
        # 收集所有中文 description（去重）
        items = [(s["shot_id"], s["description"]) for s in sb["shots"]
                 if re.search(r"[\u4e00-\u9fff]", s.get("description", ""))]
        if not items:
            print(ep + ": 无中文描述，跳过")
            continue
        print(ep + ": 待翻译 " + str(len(items)) + " 条")
        tr = translate_batch(ep, items)
        if not tr:
            print("  翻译失败")
            continue
        n = 0
        for s in sb["shots"]:
            sid = s["shot_id"]
            if sid in tr and tr[sid]:
                s["description_en"] = tr[sid]
                n += 1
        sbp.write_text(json.dumps(sb, ensure_ascii=False, indent=1), encoding="utf-8")
        print("  翻译 " + str(n) + " 条 -> " + sbp.name)


if __name__ == "__main__":
    main()