#!/usr/bin/env python3
"""从 characters_v2.json 生成角色定妆照（ComfyUI + SDXL + anime-cel-shaded）。"""
import json, sys, time, urllib.request, urllib.error
from pathlib import Path

API = "http://127.0.0.1:8188"
D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
BIBLE = D / "assets" / "characters" / "characters_v2.json"

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, character reference sheet, "
         "upper body portrait, facing viewer, neutral expression, clean simple background")
NEG = ("3d, cgi, photorealistic, realistic skin texture, render, subsurface scattering, "
       "blurry, low quality, watermark, signature, logo, text, letters, "
       "distorted face, extra limbs, mutated hands, bad anatomy, "
       "chibi, super deformed, exaggerated big head, child proportions")


def build_wf(pos, w, h, seed):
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
              "inputs": {"width": w, "height": h, "batch_size": 1}},
        "6": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": 28, "cfg": 7.0,
            "sampler_name": "euler_ancestral", "scheduler": "normal", "denoise": 1.0,
            "model": ["2", 0], "positive": ["3", 0], "negative": ["4", 0],
            "latent_image": ["5", 0]}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage",
              "inputs": {"filename_prefix": "cel_v2", "images": ["7", 0]}},
    }


def main():
    bible = json.loads(BIBLE.read_text(encoding="utf-8"))
    keys = sys.argv[1:] or ["linzhao"]
    for key in keys:
        c = bible["characters"].get(key)
        if not c:
            print(f"  ⚠️ 无角色 {key}")
            continue
        w, h = 1024, 768          # 4:3 横版（h3stream fl2va 首帧正确规格）
        wf = build_wf(c["prompt_sdxl"], w, h, seed=7)
        wf["8"]["inputs"]["filename_prefix"] = f"cel_v2_{key}"
        req = urllib.request.Request(
            f"{API}/prompt",
            data=json.dumps({"prompt": wf, "client_id": "h-cel2"}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            r = json.loads(urllib.request.urlopen(req, timeout=30).read())
        except urllib.error.HTTPError as e:
            print(f"  ❌ {key}: HTTP {e.code} {e.read().decode()[:150]}")
            continue
        pid = r["prompt_id"]
        print(f"  {key} ({c['name_cn']}): queued")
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
                        print(f"    ✅ {im['filename']} ({time.time()-t0:.0f}s)")
                break
        else:
            print(f"    ⏱ {key} 超时")


if __name__ == "__main__":
    main()
