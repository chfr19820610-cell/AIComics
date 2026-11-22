#!/usr/bin/env python3
"""角色定妆照生成器（ComfyUI + SDXL + anime-cel-shaded LoRA）。

用途：为 xianxia-12 各角色生成赛璐璐风格定妆照，作为 h3stream 首帧锚定素材。
已验证：林昭 front_cel.png (768x1152 竖版) / front_cel_wide.png (1024x768 横版)
        —— 横版 4:3 是 h3stream 正确规格（竖版会被拉伸变形）。

用法：
  python3 scripts/gen_char_cel.py linzhao wide      # 林昭横版 1024x768
  python3 scripts/gen_char_cel.py linzhao portrait  # 林昭竖版 768x1152
  python3 scripts/gen_char_cel.py --list            # 列出全部角色

注意：
  - ComfyUI 必须独占 GPU（不可与 h3stream 并行，实测会挤掉页缓存导致去噪停滞）
  - 单张约 90 秒（与封面同规格）
"""
import json
import sys
import time
import urllib.error
import urllib.request

API = "http://127.0.0.1:8188"

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, character reference sheet, "
         "full body standing pose, clean simple background, neutral expression")

NEG = ("3d, cgi, photorealistic, realistic skin texture, render, subsurface scattering, "
       "blurry, low quality, watermark, signature, logo, text, letters, "
       "distorted face, extra limbs, mutated hands, bad anatomy, chibi, super deformed, "
       "exaggerated big head, child proportions")

# 角色定义：与 docs/character_bible.json 对齐，补足外貌细节
CHARACTERS = {
    "linzhao": {
        "name": "林昭",
        "prompt": ("a lean young male cultivator, 17 years old, mature anime proportions, "
                   "sharp cold eyes, black hair tied in a high ponytail, "
                   "white inner robe with dark blue outer robe and black sash, "
                   "faint glowing chain runes on his chest, "
                   "standing straight, calm defiant expression"),
    },
    "zhaoqian": {
        "name": "赵乾",
        "prompt": ("an arrogant young male cultivator, 19 years old, mature anime proportions, "
                   "crimson brocade robe with gold trim, jade crown, "
                   "sneering confident expression, arms crossed, "
                   "sharp handsome features"),
    },
    "yanchong": {
        "name": "严崇",
        "prompt": ("a stern middle-aged male sect elder, 50 years old, mature anime proportions, "
                   "grey-streaked beard, dark green ceremonial robe with bronze patterns, "
                   "imposing upright posture, cold judgmental gaze"),
    },
    "laomo": {
        "name": "老墨",
        "prompt": ("an ancient white-haired elder, hunched but dignified, "
                   "long white beard reaching his chest, tattered grey robe, "
                   "wise piercing eyes, wooden staff, "
                   "mysterious knowing smile"),
    },
}

SIZES = {
    "wide": (1024, 768),      # 4:3 横版 —— h3stream 首帧锚定正确规格
    "portrait": (768, 1152),  # 3:4 竖版 —— 仅用于展示，h3stream 用会拉伸
}


def build_wf(pos, width, height, seed=7):
    return {
        "1": {"class_type": "CheckpointLoaderSimple",
              "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {
            "lora_name": "anime-cel-shaded.safetensors",
            "strength_model": 1.0, "strength_clip": 1.0,
            "model": ["1", 0], "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode",
              "inputs": {"text": STYLE + ", " + pos, "clip": ["2", 1]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["2", 1]}},
        "5": {"class_type": "EmptyLatentImage",
              "inputs": {"width": width, "height": height, "batch_size": 1}},
        "6": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": 28, "cfg": 7.0,
            "sampler_name": "euler_ancestral", "scheduler": "normal", "denoise": 1.0,
            "model": ["2", 0], "positive": ["3", 0], "negative": ["4", 0],
            "latent_image": ["5", 0]}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage",
              "inputs": {"filename_prefix": "char", "images": ["7", 0]}},
    }


def generate(key, form="wide", seed=7):
    if key not in CHARACTERS:
        print(f"未知角色: {key}。可用: {', '.join(CHARACTERS)}")
        return False
    if form not in SIZES:
        print(f"未知规格: {form}。可用: {', '.join(SIZES)}")
        return False
    c = CHARACTERS[key]
    w, h = SIZES[form]
    wf = build_wf(c["prompt"], w, h, seed)
    prefix = f"cel_char_{key}_{form}"
    wf["8"]["inputs"]["filename_prefix"] = prefix

    req = urllib.request.Request(
        f"{API}/prompt",
        data=json.dumps({"prompt": wf, "client_id": "h-charcels"}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=30).read())
    except urllib.error.HTTPError as e:
        print(f"{c['name']}: HTTP {e.code} {e.read().decode()[:200]}")
        return False
    pid = r["prompt_id"]
    print(f"{c['name']} ({form} {w}x{h}): queued {pid}")
    t0 = time.time()
    while time.time() - t0 < 600:
        time.sleep(5)
        try:
            hist = json.loads(urllib.request.urlopen(f"{API}/history/{pid}", timeout=10).read())
        except Exception:
            continue
        if pid in hist:
            for _, v in hist[pid].get("outputs", {}).items():
                for im in v.get("images", []):
                    print(f"  ✅ {im['filename']} ({time.time() - t0:.0f}s)")
                    return True
            return False
    print(f"  ⏱ 超时")
    return False


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    if sys.argv[1] == "--list":
        for k, v in CHARACTERS.items():
            print(f"  {k}: {v['name']}")
        return
    key = sys.argv[1]
    form = sys.argv[2] if len(sys.argv) > 2 else "wide"
    ok = generate(key, form)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
