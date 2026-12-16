#!/usr/bin/env python3
from pathlib import Path
import argparse
import collections
import gzip
import json
import os
import re
import subprocess
import tarfile
import time

from gp_common import ROOT


def main():
    parser = argparse.ArgumentParser(description='Independently recompute the local D coverage of legacy NE logs')
    parser.add_argument('--checker', type=Path, default=ROOT / 'build' / 'legacy_filter_check')
    parser.add_argument('--workers', type=int, default=min(32, os.cpu_count() or 1))
    parser.add_argument('--archive', type=Path, default=ROOT / 'certificates' / 'original_success_logs.tar.gz')
    args = parser.parse_args()
    started = time.time()
    legacy = {}
    with gzip.open(ROOT / 'certificates' / 'search_index.tsv.gz', 'rt') as handle:
        header = handle.readline().rstrip('\n').split('\t')
        for line in handle:
            item = dict(zip(header, line.rstrip('\n').split('\t')))
            if item['kind'] == 'legacy_ne':
                legacy[int(item['n'])] = item['source']
    targets = {source if source.startswith('original/') else 'original/' + source: n for n, source in legacy.items()}
    actual = collections.defaultdict(set)
    with tarfile.open(args.archive, 'r:gz') as tar:
        for member in tar:
            if member.name not in targets:
                continue
            n = targets[member.name]
            text = tar.extractfile(member).read().decode()
            assert f'SEARCH_OK {n}' in text and f'NE_FINISHED {n}' in text
            actual[n] = {int(match.group(1)) for match in re.finditer(rf'^NE n={n} D=(\d+) ', text, re.M)}
    assert set(actual) == set(legacy)
    env = os.environ.copy()
    env['OMP_NUM_THREADS'] = str(args.workers)
    result = subprocess.run([str(args.checker.resolve())], input=''.join(f'{n}\n' for n in sorted(legacy)),
                            text=True, capture_output=True, env=env, timeout=600)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    expected = {n: set() for n in legacy}
    for line in result.stdout.splitlines():
        tag, n, d = line.split()
        assert tag == 'LOCAL'
        expected[int(n)].add(int(d))
    assert set(expected) == set(legacy)
    mismatches = []
    for n in sorted(legacy):
        if expected[n] != actual[n]:
            mismatches.append({'n': n, 'missing_in_log': sorted(expected[n]-actual[n]),
                               'unexpected_in_log': sorted(actual[n]-expected[n])})
    if mismatches:
        (ROOT / 'work' / 'legacy_mismatches.json').write_text(json.dumps(mismatches, indent=2, ensure_ascii=False) + '\n')
        rejected = sorted({item['n'] for item in mismatches})
        (ROOT / 'certificates' / 'rejected_legacy_n.txt').write_text(''.join(f'{n}\n' for n in rejected))
        raise RuntimeError(json.dumps(mismatches[:20], ensure_ascii=False))
    with gzip.open(ROOT / 'certificates' / 'legacy_ne_index.tsv.gz', 'rt') as handle:
        header = handle.readline().rstrip('\n').split('\t')
        recorded = {n: set() for n in legacy}
        for line in handle:
            item = dict(zip(header, line.rstrip('\n').split('\t')))
            recorded[int(item['n'])].add(int(item['D']))
    assert recorded == actual
    report = {
        'status': 'LEGACY_LOCAL_COVERAGE_OK', 'legacy_n': len(legacy),
        'survivor_branches': sum(map(len, expected.values())),
        'mismatches': mismatches, 'elapsed_seconds': round(time.time()-started, 3),
        'checker_stderr': result.stderr.strip(),
    }
    (ROOT / 'certificates' / 'legacy_audit.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
