"""把 best_of 的混合分辨率统一到 768x448（取优后置步骤）。

为什么要统一：门禁 preflight_delivery 的 G1 拒绝「同集内分辨率混拼」，
而且成片按最小分辨率输出会让 768x448 的优势被抹平。
选 768x448 而不是 640x384：多数镜是 768，且放大对小图观感影响小于缩小对大图的损失。
"""
import argparse, shutil, subprocess, sys
from pathlib import Path

ROOT = Path('/Users/eric/Desktop/hermes/AlComics')
SRC = ROOT / 'state/projects/xianxia-12/assets/E01/best_of'
DST = ROOT / 'state/projects/xianxia-12/assets/E01/normalized'
W, H = 768, 448


def probe_res(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p)], capture_output=True, text=True)
    import re
    m = re.search(r'(\d{3,4})x(\d{3,4})', r.stderr)
    return m.group(0) if m else '?'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if not SRC.exists():
        print(f'源目录不存在: {SRC}')
        return 1
    files = sorted(SRC.glob('*.mp4'))
    if not files:
        print('没有文件')
        return 1
    DST.mkdir(parents=True, exist_ok=True)
    changed, passthrough = 0, 0
    for f in files:
        res = probe_res(f)
        out = DST / f.name
        if res == f'{W}x{H}':
            print(f'  {f.name:26} {res}  已是目标分辨率，直通')
            if not a.dry_run:
                shutil.copy2(f, out)
            passthrough += 1
            continue
        print(f'  {f.name:26} {res} -> {W}x{H}  缩放')
        if not a.dry_run:
            cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
                   '-i', str(f),
                   '-vf', f'scale={W}:{H}:flags=lanczos',
                   '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
                   '-c:a', 'copy',
                   str(out)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                print(f'    ❌ {r.stderr[-200:]}')
                continue
        changed += 1
    print()
    print(f'缩放 {changed} 个，直通 {passthrough} 个 -> {DST}')
    return 0


if __name__ == '__main__':
    sys.exit(main())