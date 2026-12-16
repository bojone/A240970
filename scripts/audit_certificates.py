#!/usr/bin/env python3
"""Audit raw per-integer proof and log files referenced by the A240970_12M evidence chains.

Examples:
  # Audit specific integers across 1 .. 12,000,000:
  python3 scripts/audit_certificates.py --n 3 20 1849 1997568 2249390 11859210 11476977

  # Deterministically sample 64 integers uniformly across 1 .. 12,000,000:
  python3 scripts/audit_certificates.py --sample 64 --seed 20261215

  # Re-hash and re-parse every adopted source file in 1 .. 12,000,000 (takes ~1-2 hours):
  python3 scripts/audit_certificates.py --full --workers 128
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import random
import re
import time

ROOT = Path(__file__).resolve().parents[1]
SOL_RE = re.compile(r'^SOLUTION\s+(\d+)\s+(\d+)\s+(\d+)\b', re.M)
OK_RE = re.compile(r'^(SEARCH_OK|RANGE_OK)\s+(\d+)\b(.*)$', re.M)
BAD_TOKENS = ('THUE_ERROR', 'SEARCH_UNRESOLVED', 'precision too low', 'bug in gc')


def sha256_file(path):
    h = hashlib.sha256()
    with path.open('rb', buffering=1024 * 1024) as fh:
        for block in iter(lambda: fh.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def iter_meta(report):
    # Newest segments first so lookups find the tip-of-chain record quickly.
    for meta in reversed(report['segments']):
        yield meta
    yield report['base_index']


def load_targets(report, targets):
    remaining = set(targets)
    found = {}
    for meta in iter_meta(report):
        if not remaining:
            break
        with (ROOT / meta['path']).open('rb', buffering=8 * 1024 * 1024) as fh:
            fh.readline()
            for raw in fh:
                parts = raw.decode().rstrip('\n').split('\t')
                n = int(parts[0])
                if n in remaining:
                    found[n] = {
                        'n': n, 'source': parts[1], 'sha256': parts[2],
                        'log_sha256': None if parts[3] == 'None' else parts[3],
                        'log_present': parts[4] == 'True', 'status': parts[5],
                    }
        for n in list(remaining):
            if n in found and found[n]['status'] != f'RETRACTED {n}':
                remaining.remove(n)
    assert not remaining, f'integers not certified at chain tip: {sorted(remaining)[:10]}'
    return [found[n] for n in targets]


def iter_all_tip_records(report):
    tip = {}
    for meta in [report['base_index']] + report['segments']:
        with (ROOT / meta['path']).open('rb', buffering=8 * 1024 * 1024) as fh:
            fh.readline()
            for raw in fh:
                parts = raw.decode().rstrip('\n').split('\t')
                n = int(parts[0])
                if parts[5] == f'RETRACTED {n}':
                    tip.pop(n, None)
                else:
                    tip[n] = {
                        'n': n, 'source': parts[1], 'sha256': parts[2],
                        'log_sha256': None if parts[3] == 'None' else parts[3],
                        'log_present': parts[4] == 'True', 'status': parts[5],
                    }
    return list(tip.values())


def audit_row(row):
    n = row['n']
    proof = ROOT / row['source']
    assert proof.is_file(), f'missing proof for n={n}: {proof}'
    assert sha256_file(proof) == row['sha256'], f'proof hash mismatch for n={n}'
    text = proof.read_text(errors='replace')
    assert row['status'] in text, f'status mismatch for n={n}: {row["status"]!r}'
    for token in BAD_TOKENS:
        assert token not in text, f'error token {token!r} in adopted proof n={n}'
    sols = []
    for m in SOL_RE.finditer(text):
        sn, k, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        assert sn == n
        x = 2 * k + n - 1
        assert k >= 1 and y >= 1 and n * x * (x * x + n * n - 1) == 8 * y ** 3, (n, k, y)
        sols.append((sn, k, y))
    if row['log_present'] and row['log_sha256']:
        log_path = proof.with_suffix('.log')
        assert log_path.is_file(), f'missing log for n={n}: {log_path}'
        assert sha256_file(log_path) == row['log_sha256'], f'log hash mismatch for n={n}'
    return {'n': n, 'source': row['source'], 'status': row['status'], 'solutions': sols}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--n', type=int, nargs='*', default=[])
    parser.add_argument('--sample', type=int, default=0)
    parser.add_argument('--seed', type=int, default=20261215)
    parser.add_argument('--full', action='store_true')
    parser.add_argument('--workers', type=int, default=32)
    parser.add_argument('--out', type=Path, default=None)
    args = parser.parse_args()
    t0 = time.monotonic()

    rep10 = json.loads((ROOT / 'work/global_evidence.json').read_text())
    rep12 = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())

    if args.full:
        rows = iter_all_tip_records(rep10) + iter_all_tip_records(rep12)
    else:
        targets = sorted(set(args.n))
        if args.sample > 0:
            rng = random.Random(args.seed)
            targets = sorted(set(targets) | set(rng.sample(range(1, 12_000_001), args.sample)))
        if not targets:
            targets = [3, 4, 20, 1849, 351231, 1997568, 2249390, 9938375, 10218313, 11476977, 11859210, 11970685, 11995719]
        t10 = [n for n in targets if n <= 10_000_000]
        t12 = [n for n in targets if n > 10_000_000]
        rows = (load_targets(rep10, t10) if t10 else []) + (load_targets(rep12, t12) if t12 else [])

    audited = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for offset in range(0, len(rows), 20000):
            audited.extend(pool.map(audit_row, rows[offset:offset + 20000]))
            if args.full and (offset // 20000) % 25 == 0:
                print(f'AUDIT_PROGRESS {offset + len(rows[offset:offset + 20000])}/{len(rows)}', flush=True)

    all_sols = sorted({s for row in audited for s in row['solutions']})
    result = {
        'status': 'RAW_CERTIFICATE_AUDIT_PASSED',
        'mode': 'full' if args.full else 'targeted_or_sampled',
        'certificates_audited': len(audited),
        'good_n_in_audit': sorted({n for n, _, _ in all_sols}),
        'solution_rows_in_audit': len(all_sols),
        'seconds': round(time.monotonic() - t0, 3),
    }
    if not args.full:
        result['sample'] = audited
    print(json.dumps(result, indent=2), flush=True)
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
