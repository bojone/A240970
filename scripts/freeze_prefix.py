#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os

from gp_common import ROOT, verify_solutions


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Freeze an incomplete continuous certification prefix')
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--previous-audit', type=Path, required=True)
    parser.add_argument('--collection', type=Path, default=ROOT / 'work' / 'collection.json')
    parser.add_argument('--certified-n', type=Path, default=ROOT / 'work' / 'certified_n.txt')
    parser.add_argument('--solutions', type=Path, default=ROOT / 'work' / 'solutions.tsv')
    parser.add_argument('--out', type=Path, default=ROOT / 'certificates')
    args = parser.parse_args()
    for key in ('checkpoint', 'previous_audit', 'collection', 'certified_n', 'solutions', 'out'):
        setattr(args, key, getattr(args, key).resolve())
    result = json.loads(args.collection.read_text())
    checkpoint = json.loads(args.checkpoint.read_text())
    prefix = checkpoint['continuous_prefix']
    missing = result['unresolved_n']
    assert missing and missing[0] == checkpoint['first_unresolved'] == prefix + 1
    assert result['certified_n'] == checkpoint['certified_n']
    assert result['good_n'] == checkpoint['good_n']
    assert result['solution_rows'] == checkpoint['solution_rows']
    assert not result['conflicts'] and not checkpoint['conflicts']
    assert not result['complete'] and not checkpoint['complete']
    certified = {int(value) for value in args.certified_n.read_text().split()}
    assert len(certified) == result['certified_n']
    assert all(n in certified for n in range(1, prefix + 1)) and prefix + 1 not in certified
    solutions = {tuple(map(int, line.split('\t')[:3]))
                 for line in args.solutions.read_text().splitlines()[1:] if line.strip()}
    verify_solutions(solutions)
    assert len(solutions) == result['solution_rows']
    assert len({n for n, _, _ in solutions}) == result['good_n']
    args.out.mkdir(parents=True, exist_ok=True)
    prefix_path = args.out / f'prefix_{prefix}_n.txt'
    temporary = prefix_path.with_suffix('.tmp')
    with temporary.open('w') as handle:
        for n in range(1, prefix + 1):
            handle.write(f'{n}\n')
    os.replace(temporary, prefix_path)
    previous = json.loads(args.previous_audit.read_text())
    sources = [path for directory in (ROOT / 'src', ROOT / 'experiments')
               for path in directory.glob('*.gp')]
    sources += list((ROOT / 'build' / 'gp_snapshots').glob('*/*.gp'))
    source_hashes = [digest(path) for path in sources]
    for key in ('main_solver_sha256', 'gpu_solver_sha256'):
        assert previous[key] in source_hashes
    running = {}
    for key in ('running_main_solver_sha256', 'running_gpu_solver_sha256'):
        value = previous[key]
        assert value in source_hashes
        running[key] = value
    report = {'status': 'CONTINUOUS_PREFIX_CERTIFIED',
              'certified_n': result['certified_n'], 'continuous_prefix': prefix,
              'first_unresolved': missing[0], 'conflicts': result['conflicts'],
              'good_n': result['good_n'], 'solution_rows': result['solution_rows'],
              'complete': result['complete'],
              'prefix_n_file': str(prefix_path.relative_to(ROOT)),
              'prefix_n_sha256': digest(prefix_path),
              'collection_sha256': digest(args.collection),
              'checkpoint': str(args.checkpoint.relative_to(ROOT)),
              'checkpoint_sha256': digest(args.checkpoint),
              'main_solver_sha256': previous['main_solver_sha256'],
              'gpu_solver_sha256': previous['gpu_solver_sha256'], **running}
    out = args.out / f'prefix_{prefix}_audit.json'
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
