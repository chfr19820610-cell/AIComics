#!/usr/bin/env python3
"""批量抢救 H3 原生音频（一次性加载 audio VAE，遍历多镜）。

背景见 rescue_audio.py。这里做批量化：
  - audio_decoder_lease 只加载一次 VAE，避免每镜重复 load（577MB）
  - 输出到各 run 目录的 rescued_audio.wav
  - 支持 --episode 只跑某集

用法（必须用 h3stream 的 venv）：
  cd tools/minimax-h3-stream-mac
  .venv/bin/python /Users/eric/Desktop/hermes/AlComics/scripts/batch_rescue_audio.py --episode E01
"""
import argparse
import json
import sys
import time
import wave
from pathlib import Path

H3_ROOT = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac")
sys.path.insert(0, str(H3_ROOT / "src"))

import numpy as np  # noqa: E402
import mlx.core as mx  # noqa: E402

from h3stream.mlx_vae_stage import audio_decoder_lease  # noqa: E402
from minimax_h3_mlx.packing import unpack_audio_tokens  # noqa: E402


def final_step_npz(run_dir: Path):
    files = sorted(run_dir.glob("latents-step-*.npz"))
    if not files:
        return None
    best = None
    for f in files:
        with np.load(f) as d:
            step = int(d["completed_step"])
        if best is None or step > best[0]:
            best = (step, f)
    return best


def write_wav(path: Path, waveform: np.ndarray, sr: int):
    if waveform.ndim == 1:
        waveform = waveform[None]
    data = np.clip(waveform.T, -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(pcm.shape[1])
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(pcm.tobytes())


def collect_runs(episode: str | None):
    runs = sorted([p for p in (H3_ROOT / "runs").iterdir() if p.is_dir()])
    if episode:
        runs = [p for p in runs if p.name.startswith(f"p6_{episode}_")]
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", help="只跑某集，如 E01")
    ap.add_argument("--limit", type=int, default=0, help="最多跑几镜（调试）")
    ap.add_argument("--force", action="store_true", help="已有 wav 也重跑")
    args = ap.parse_args()

    runs = collect_runs(args.episode)
    if args.limit:
        runs = runs[: args.limit]
    print(f"待处理 {len(runs)} 个 run", flush=True)

    vae_path = str(H3_ROOT / "models" / "audio_vae.safetensors")
    ok = fail = skip = 0
    t_all = time.time()

    with audio_decoder_lease(vae_path) as vae:
        cfg = vae.config
        sr = cfg.sampling_rate
        mean = mx.array(np.array(cfg.latents_mean, np.float32)).reshape(1, -1, 1)
        std = mx.array(np.array(cfg.latents_std, np.float32)).reshape(1, -1, 1)

        for i, run_dir in enumerate(runs, 1):
            wav_path = run_dir / "rescued_audio.wav"
            if wav_path.exists() and not args.force:
                skip += 1
                continue
            try:
                st = json.loads((run_dir / "state.json").read_text())
                n_lat = int(st.get("request", {}).get("audio_latent_frames") or 0)
                hit = final_step_npz(run_dir)
                if hit is None:
                    fail += 1
                    continue
                step, npz = hit
                with np.load(npz) as d:
                    rows = mx.array(d["audio_rows"].astype(np.float32))
                if not n_lat:
                    n_lat = rows.shape[0] // 2
                latents = unpack_audio_tokens(rows, n_lat)
                wav = np.array(vae.decode((latents * std + mean).astype(mx.float32)))[:, 0, :]
                write_wav(wav_path, wav.astype(np.float32), sr)
                ok += 1
                if i % 10 == 0 or i == len(runs):
                    el = time.time() - t_all
                    print(f"  [{i}/{len(runs)}] ok={ok} skip={skip} fail={fail} "
                          f"用时{el:.0f}s", flush=True)
            except Exception as e:
                fail += 1
                print(f"  ❌ {run_dir.name}: {type(e).__name__}: {str(e)[:100]}", flush=True)

    el = time.time() - t_all
    print(f"\n完成: ok={ok} skip={skip} fail={fail} 总用时 {el:.0f}s "
          f"({el/max(ok+skip,1):.1f}s/镜)", flush=True)


if __name__ == "__main__":
    main()
