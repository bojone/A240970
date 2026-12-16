#!/usr/bin/env python3
"""Companion sweeper for the full-range H1/D1 branch audits.

Periodically checks work/branch_audit_{D1,H1}/deferred.json and re-proves any
deferred integer with wide CRT parameters (NUMSPLIT=32, SPLITLIM=10000), writing
certified_sweeper.txt and worker_sweeper.log in the same format as the main driver.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
GP = os.environ.get('GP_BIN', str((ROOT.parent / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta').resolve()))
SOLVER = ROOT / 'experiments/audit_h1_d1_fullrange.gp'


def load_certified(d):
    done = set()
    for p in d.glob('certified*.txt'):
        done.update(int(x) for x in p.read_text().split() if x.strip())
    return done


def reprove(branch, n, timeout=900):
    env = dict(os.environ, NMIN=str(n), NMAX=str(n), NLIST=f'[{n}]', AUDIT_BRANCH=branch,
               CUBELIMIT='12000000', NOINVERT='1', NOINVERTEDCUBEDESCENT='1',
               NUMSPLIT='32', SPLITLIM='10000', NESELECT='1',
               UNITCERTWORKERS='2', CLASSCERTWORKERS='2')
    try:
        p = subprocess.run([GP, '-q', '-s', '256000000', str(SOLVER)],
                           cwd=ROOT, env=env, text=True, capture_output=True, timeout=timeout)
        out = p.stdout
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or '') if isinstance(exc.stdout, str) else ''
    d = ROOT / f'work/branch_audit_{branch}'
    with (d / 'worker_sweeper.log').open('a') as fh:
        fh.write(f'=== SWEEP {branch} n={n} ===\n{out}\n')
    if f'BRANCH_OK {n} branch={branch}' in out:
        with (d / 'certified_sweeper.txt').open('a') as fh:
            fh.write(f'{n}\n')
        with (d / 'journal_sweeper.jsonl').open('a') as fh:
            fh.write(json.dumps({'ts': time.time(), 'ns': [n], 'solutions': []}) + '\n')
        return n, True
    return n, False


def main():
    while True:
        for branch in ('D1', 'H1'):
            d = ROOT / f'work/branch_audit_{branch}'
            deferred = set()
            for dp in sorted(d.glob('deferred*.json')):
                try:
                    deferred.update(json.loads(dp.read_text()))
                except Exception:
                    continue
            if not deferred:
                continue
            done = load_certified(d)
            todo = sorted(deferred - done)
            if not todo:
                continue
            print(f'[SWEEPER] {branch} sweeping {len(todo)} deferred integers: {todo[:10]}', flush=True)
            with ThreadPoolExecutor(max_workers=4) as pool:
                for n, ok in pool.map(lambda n: reprove(branch, n), todo[:64]):
                    print(f'[SWEEPER] {branch} n={n} ok={ok}', flush=True)
        time.sleep(120)


if __name__ == '__main__':
    main()
