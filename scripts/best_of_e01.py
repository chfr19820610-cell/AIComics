"""E01 取优：扫描所有候选产物，按静止率+跳变选最优。

用法: python3 scripts/best_of_e01.py [--dry-run]
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from analyze_any import analyze

# 2026-12-07：阈值从 skills/best-of 导入（单一真相源，避免两份漂移）
_BO_DIR = Path(__file__).parent.parent / "skills" / "best-of" / "scripts"
if _BO_DIR.exists():
    sys.path.insert(0, str(_BO_DIR))
    from best_of import DEFAULTS as _BO_TH
else:
    _BO_TH = {"frozen_pct": 40.0, "jumpy_cnt": 12}

ROOT = Path('/Users/eric/Desktop/hermes/AlComics')
STATE = ROOT / 'state/projects/xianxia-12'
CANDIDATES = [
    ('768x448-新', Path('/tmp/chain_E01')),
    ('640x384-旧', ROOT / 'state/e01_long_backup'),
]
OUT = STATE / 'assets/E01/best_of'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    rows = {}
    for label, d in CANDIDATES:
        if not d.exists():
            continue
        files = sorted(d.glob('E01_S*_16s.mp4')) + sorted(d.glob('S*_16s.mp4'))
        for f in files:
            parts = f.stem.split('_')
            sid = parts[1] if parts[0] == 'E01' else parts[0]
            try:
                m = analyze(str(f))
            except Exception as e:
                continue
            rows.setdefault(sid, []).append({
                'label': label, 'path': str(f),
                'static': m['static_pct'], 'jumps': m['jumps'],
                'tail': m.get('tail_static_pct', 0),
                'flags': m['flags'],
            })

    def score(c):
        # 通过优先；否则按静止率+跳变距离惩罚
        ok = (not c['flags']) and c['static'] < _BO_TH['frozen_pct'] and c['jumps'] <= _BO_TH['jumpy_cnt']
        return (0 if ok else 1, c['static'] + c['jumps'] * 2)

    print(f'{"镜":4} {"候选":3} 最优版本      静%   跳  结果')
    print('-' * 70)
    picked = {}
    for sid in sorted(rows):
        cs = sorted(rows[sid], key=score)
        best = cs[0]
        ok = (not best['flags']) and best['static'] < 40 and best['jumps'] <= 12
        picked[sid] = best
        print(f"{sid:4} {len(cs):3} {best['label']:12} {best['static']:5.1f} {best['jumps']:3} "
              f"{'PASS' if ok else 'FAIL (' + ','.join(best['flags']) + ')'}")

    passed = sum(1 for c in picked.values()
                 if (not c['flags']) and c['static'] < 40 and c['jumps'] <= 12)
    print()
    print(f'已覆盖 {len(picked)}/35 镜，通过 {passed}，缺失 {35 - len(picked)}')

    if a.dry_run:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for sid, c in picked.items():
        dst = OUT / f'E01_{sid}_best.mp4'
        shutil.copy2(c['path'], dst)
    print(f'已复制 {len(picked)} 个到 {OUT}')


if __name__ == '__main__':
    main()