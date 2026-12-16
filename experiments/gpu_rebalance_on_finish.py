#!/usr/bin/env python3
from pathlib import Path
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'work/extension_12m_evidence.json'
STATE = ROOT / 'work/gpu_rebalance_state.json'
BLOCK = 25000


def active_gpu_workers():
    workers = {}
    for entry in os.listdir('/proc'):
        if not entry.isdigit():
            continue
        try:
            st = Path(f'/proc/{entry}/stat').read_text()
            comm = st[st.find('(') + 1:st.rfind(')')]
            state = st[st.rfind(')') + 2:].split()[0]
            if not comm.startswith('python') or state in ('Z', 'T'):
                continue
            parts = Path(f'/proc/{entry}/cmdline').read_bytes().split(b'\0')
            if any(b'run_gpu_batch_worker_v2.py' in p for p in parts):
                dev = start = end = None
                for i, p in enumerate(parts[:-1]):
                    if p == b'--device':
                        dev = int(parts[i + 1])
                    elif p == b'--start':
                        start = int(parts[i + 1])
                    elif p == b'--end':
                        end = int(parts[i + 1])
                if dev is not None:
                    workers[dev] = (start, end)
        except (OSError, ValueError):
            continue
    return workers


def uncertified_gaps(start, end):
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


def main():
    launched = []
    if STATE.is_file():
        launched = json.loads(STATE.read_text()).get('launched', [])
    env = os.environ.copy()
    env.update({'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': 'experiments:scripts',
                'NOINVERT': '1', 'NOINVERTEDCUBEDESCENT': '1'})
    while True:
        ev = json.loads(EVIDENCE.read_text())
        if ev.get('complete'):
            print('RANGE_COMPLETE_STOP_REBALANCER', flush=True)
            return
        workers = active_gpu_workers()
        busy_ranges = set(workers.values())
        d_gaps = uncertified_gaps(11500001, 12000000)
        ab_gaps = uncertified_gaps(10000001, 11500000)
        all_gaps = d_gaps + ab_gaps
        for d in range(8):
            if d in workers:
                continue
            chosen = None
            for gap_lo, gap_hi in reversed(all_gaps):
                lo = gap_lo + ((gap_hi - gap_lo) // BLOCK) * BLOCK
                while lo >= gap_lo:
                    hi = min(gap_hi, lo + BLOCK - 1)
                    if (lo, hi) not in busy_ranges and hi - lo + 1 >= 1000:
                        chosen = (lo, hi)
                        break
                    lo -= BLOCK
                if chosen:
                    break
            if not chosen:
                break
            lo, hi = chosen
            log_path = ROOT / f'work/gpu_v81_reverse_d{d}_gap_{lo}.log'
            log = log_path.open('w')
            cmd = [sys.executable, '-u', 'experiments/run_gpu_batch_worker_v2.py',
                   '--start', str(lo), '--end', str(hi), '--device', str(d),
                   '--batch-size', '16', '--per-n-timeout', '25', '--reverse']
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            workers[d] = chosen
            busy_ranges.add(chosen)
            launched.append({'device': d, 'range': [lo, hi], 'pid': proc.pid})
            print(json.dumps({'status': 'GPU_ASSIGNED_TO_TOP_GAP', 'device': d,
                              'range': [lo, hi], 'pid': proc.pid}), flush=True)
            STATE.write_text(json.dumps({'launched': launched}, indent=2) + '\n')
        time.sleep(120)


if __name__ == '__main__':
    main()
