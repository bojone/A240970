#!/usr/bin/env python3
from pathlib import Path
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'work/extension_12m_evidence.json'
SEGMENTS = {
    '12m_ab': {'pid': 454119, 'range': (10000001, 11500000), 'workers': 88},
    '12m_d': {'pid': 454120, 'range': (11500001, 12000000), 'workers': 136},
}
STATE = ROOT / 'work/cpu_rebalance_state.json'


def gaps_in(start, end):
    ev = json.loads(EVIDENCE.read_text())
    gaps = []
    cursor = start
    for a, b in ev['certified_intervals']:
        if b < start:
            continue
        if a > end:
            break
        if a > cursor:
            gaps.append((cursor, min(a - 1, end)))
        cursor = max(cursor, b + 1)
        if cursor > end:
            break
    if cursor <= end:
        gaps.append((cursor, end))
    return gaps


def upper_half_start(gaps):
    total = sum(b - a + 1 for a, b in gaps)
    half = total // 2
    acc = 0
    for a, b in gaps:
        if acc + (b - a + 1) >= half:
            return a
        acc += b - a + 1
    return gaps[-1][1]


def main():
    env = os.environ.copy()
    env.update({'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': 'experiments:scripts',
                'NOINVERT': '1', 'NOINVERTEDCUBEDESCENT': '1'})
    launched = []
    while True:
        for done_tag, info in SEGMENTS.items():
            other_tag = '12m_d' if done_tag == '12m_ab' else '12m_ab'
            other_lo, other_hi = SEGMENTS[other_tag]['range']
            done_lo, done_hi = info['range']
            if Path(f'/proc/{info["pid"]}').exists() or gaps_in(done_lo, done_hi):
                continue
            other_gaps = gaps_in(other_lo, other_hi)
            if not other_gaps:
                continue
            if any(row['source_segment'] == done_tag for row in launched):
                continue
            split_n = upper_half_start(other_gaps)
            tag = f'{other_tag}_from_{done_tag}'
            log = (ROOT / f'work/fast_segment_{tag}_driver.log').open('w')
            cmd = [sys.executable, '-u', 'experiments/run_fast_segment_v80.py',
                   '--start', str(split_n), '--end', str(other_hi), '--workers', str(info['workers']),
                   '--chunk-size', '8', '--main-timeout', '25', '--fallback-timeout', '240',
                   '--refresh', '120', '--tag', tag]
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            row = {'status': 'CPU_REBALANCED', 'source_segment': done_tag, 'target_segment': other_tag,
                   'range': [split_n, other_hi], 'workers': info['workers'], 'pid': proc.pid, 'tag': tag}
            launched.append(row)
            STATE.write_text(json.dumps({'launched': launched}, indent=2) + '\n')
            print(json.dumps(row), flush=True)
        if not gaps_in(10000001, 12000000):
            print('ALL_RANGES_COMPLETE', flush=True)
            return
        time.sleep(120)


if __name__ == '__main__':
    main()
