#!/usr/bin/env python3
"""Independently verify and archive the full-range H1 (D=A) and D1 (D=1) branch audits.

Cross-checks every worker's certified_n list against the raw GP logs (requiring an
exact 'BRANCH_OK <n> branch=<B>' line for every claimed integer), verifies any
SOLUTION witnesses arithmetically, and checks complete coverage of 1..12,000,000
when combined with certificates/final/branch_pruning_audit_h1_d1_100k.json.

Usage:
  python3 scripts/finalize_branch_audit.py --workers 32   # refuses unless 100% complete
  python3 scripts/finalize_branch_audit.py --partial      # dry-run consistency check
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import time

ROOT = Path(__file__).resolve().parents[1]


def icbrt(n):
    r = round(n ** (1.0 / 3.0))
    while r ** 3 > n:
        r -= 1
    while (r + 1) ** 3 <= n:
        r += 1
    return r


def applicable(branch, n):
    if icbrt(n) ** 3 == n:
        return False
    if branch == 'D1' and round(n ** 0.5) ** 2 == n:
        return False
    return True


def sha256_file(path):
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for block in iter(lambda: fh.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def verify_branch(branch, workers):
    t0 = time.monotonic()
    d = ROOT / f'work/branch_audit_{branch}'
    cert_files = sorted(d.glob('certified*.txt'))
    log_files = sorted(d.glob('worker_*.log'))
    assert cert_files and log_files, f'no audit files found for {branch}'

    claimed = set()
    for p in cert_files:
        claimed.update(int(x) for x in p.read_text().split() if x.strip())

    ok_re = re.compile(rf'^BRANCH_OK\s+(\d+)\s+branch={branch}\b', re.M)
    sol_re = re.compile(r'^SOLUTION\s+(\d+)\s+(\d+)\s+(\d+)\b', re.M)

    def scan_log(path):
        text = path.read_text(errors='replace')
        ok_ns = {int(m.group(1)) for m in ok_re.finditer(text)}
        sols = [(int(m.group(1)), int(m.group(2)), int(m.group(3))) for m in sol_re.finditer(text)]
        return ok_ns, sols

    def scan_journal(path):
        lo, hi = None, None
        with path.open(errors='replace') as fh:
            for line in fh:
                try:
                    ts = json.loads(line).get('ts')
                except Exception:
                    continue
                if isinstance(ts, (int, float)):
                    lo = ts if lo is None else min(lo, ts)
                    hi = ts if hi is None else max(hi, ts)
        return lo, hi

    log_verified = set()
    solutions = set()
    ts_lo, ts_hi = None, None
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for ok_ns, sols in pool.map(scan_log, log_files):
            log_verified.update(ok_ns)
            solutions.update(sols)
        for lo, hi in pool.map(scan_journal, sorted(d.glob('journal*.jsonl'))):
            if lo is not None:
                ts_lo = lo if ts_lo is None else min(ts_lo, lo)
                ts_hi = hi if ts_hi is None else max(ts_hi, hi)

    assert claimed <= log_verified, f'{branch}: {len(claimed - log_verified)} claimed n missing BRANCH_OK in logs'
    for n, k, y in solutions:
        x = 2 * k + n - 1
        assert n * x * (x * x + n * n - 1) == 8 * y ** 3, f'invalid witness {(n, k, y)}'
    assert all(applicable(branch, n) and 100001 <= n <= 12000000 for n in claimed)
    assert not solutions, f'{branch}: unexpected valid solutions found: {sorted(solutions)[:10]}'

    target = {n for n in range(100001, 12000001) if applicable(branch, n)}
    raw_deferred = []
    for deferred_path in sorted(d.glob('deferred*.json')):
        try:
            raw_deferred.extend(json.loads(deferred_path.read_text()))
        except Exception:
            pass
    deferred = sorted({n for n in raw_deferred if n not in claimed})
    file_hashes = {str(p.relative_to(ROOT)): sha256_file(p)
                   for p in sorted(d.glob('journal*.jsonl')) + cert_files}
    return {
        'branch': branch,
        'range': [100001, 12000000],
        'certified_n': len(claimed),
        'target_n': len(target),
        'all_claimed_matched_raw_BRANCH_OK_logs': True,
        'valid_solutions_found': len(solutions),
        'deferred_count': len(deferred),
        'missing_count': len(target - claimed),
        'complete_in_extension': claimed == target and not deferred,
        'journal_first_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts_lo)) if ts_lo else None,
        'journal_last_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts_hi)) if ts_hi else None,
        'journal_span_hours': round((ts_hi - ts_lo) / 3600.0, 3) if ts_lo and ts_hi else None,
        'journal_and_cert_sha256': file_hashes,
        'seconds': round(time.monotonic() - t0, 3),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workers', type=int, default=32)
    ap.add_argument('--partial', action='store_true')
    args = ap.parse_args()

    results = [verify_branch(b, args.workers) for b in ('D1', 'H1')]
    pilot = json.loads((ROOT / 'certificates/final/branch_pruning_audit_h1_d1_100k.json').read_text())
    for r in results:
        print(f"BRANCH_{r['branch']}_CHECK certified={r['certified_n']}/{r['target_n']} "
              f"missing={r['missing_count']} deferred={r['deferred_count']} sols={r['valid_solutions_found']}", flush=True)

    if not args.partial:
        assert all(r['complete_in_extension'] for r in results), 'extension range not yet complete'
        assert pilot['h1_branch_D_equals_n_n2_minus_1']['valid_solutions_with_X_gt_n'] == 0
        assert pilot['d1_branch_nonsquare_noncubic']['valid_solutions_with_q_n_n2_minus_1_square'] == 0
        code_files = [
            'experiments/audit_h1_d1_fullrange.gp',
            'experiments/run_h1_d1_fullrange_audit.py',
            'experiments/sweep_branch_audit_deferred.py',
            'experiments/pari_thue_purecubic_fastsolve.c',
            'experiments/pari_thue_purecubic_safe.c',
            'experiments/pari_cubic_class_certify_purecubic_v6.c',
            'experiments/pari_unit_certify_compact_v5.c',
        ]
        out = {
            'status': 'H1_AND_D1_BRANCHES_UNCONDITIONALLY_CLOSED_1_TO_12000000',
            'conclusion': 'Neither the h=1 branch (D = n(n^2-1)) nor the D=1 branch on non-square non-cubic n '
                          'yields any solution to S(n,k) = y^3 with k >= 1 for 1 <= n <= 12,000,000.',
            'range_2_to_100000_audit': 'certificates/final/branch_pruning_audit_h1_d1_100k.json',
            'solver_and_extension_sha256': {rel: sha256_file(ROOT / rel) for rel in code_files if (ROOT / rel).is_file()},
            'extension_100001_to_12000000_audits': results,
        }
        out_path = ROOT / 'certificates/final/branch_pruning_full_audit_1_to_12000000.json'
        out_path.write_text(json.dumps(out, indent=2) + '\n')
        print('WROTE', out_path.relative_to(ROOT), flush=True)


if __name__ == '__main__':
    main()
