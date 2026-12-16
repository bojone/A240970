#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import time

from gp_common import gp_command, gp_environment, gp_stderr_is_clean, parse_solutions, resolve_gp, single_success, verify_solutions
from verify_results import validate_cube_proof


def cube_free(n):
    x = n
    p = 2
    while p * p * p <= x:
        e = 0
        while x % p == 0:
            x //= p
            e += 1
        if e >= 3:
            return False
        p = 3 if p == 2 else p + 2
    return True


def sections(text):
    result = {}
    current = []
    for line in text.splitlines(keepends=True):
        current.append(line)
        if not line.startswith('CHUNK_FINISHED '):
            continue
        fields = line.split()
        if len(fields) != 3 or fields[1] != fields[2]:
            raise ValueError(f'invalid per-n completion marker: {line}')
        n = int(fields[1])
        if n in result:
            raise ValueError(f'duplicate n in group output: {n}')
        result[n] = ''.join(current)
        current = []
    return result, ''.join(current)


def main():
    parser = argparse.ArgumentParser(description='Certify n=d*m^3 in one GP process while preserving per-n proof logs')
    parser.add_argument('d', type=int)
    parser.add_argument('ms', type=int, nargs='+')
    parser.add_argument('--balanced', action='store_true')
    parser.add_argument('--descent', action='store_true')
    parser.add_argument('--numsplit', type=int, default=16)
    parser.add_argument('--timeout', type=int, default=600)
    parser.add_argument('--gp', default=None)
    parser.add_argument('--cube-limit', type=int, default=10000000)
    parser.add_argument('--out', type=Path, default=Path('work/group_cert'))
    args = parser.parse_args()
    if args.balanced and args.descent:
        parser.error('--balanced and --descent are mutually exclusive')
    if args.d < 1 or not cube_free(args.d):
        parser.error('d must be a positive cube-free integer')
    if any(m < 1 for m in args.ms):
        parser.error('all m values must be positive')
    if not 1 <= args.cube_limit <= 100000000:
        parser.error('cube-limit must be between 1 and 100000000')
    ns = [args.d * m ** 3 for m in args.ms]
    if len(set(ns)) != len(ns) or any(n > args.cube_limit for n in ns):
        parser.error('n values must be distinct and at most cube-limit')
    if args.d == 1:
        cube_count = len(validate_cube_proof(cube_limit=args.cube_limit))
        print(f'CUBIC_CASES_VERIFIED {cube_count}', flush=True)
    else:
        print('CUBIC_CASES_NOT_APPLICABLE d>1', flush=True)
    gp = resolve_gp(args.gp)
    output = args.out.resolve()
    retries = output / 'thue_retries'
    raw_dir = output / 'thue_groups'
    retries.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    script = 'thue_group_descent.gp' if args.descent else ('thue_group_balanced.gp' if args.balanced else 'thue_group.gp')
    precision = 512 if args.balanced else None
    nlist = '[' + ','.join(map(str, ns)) + ']'
    stem = f'd{args.d}_m' + '_'.join(map(str, args.ms))
    raw = raw_dir / f'{stem}.txt'
    log = raw_dir / f'{stem}.log'
    started = time.time()
    timed_out = False
    try:
        with raw.open('w') as stdout, log.open('w') as stderr:
            result = subprocess.run(
                gp_command(gp, script, precision),
                env=gp_environment(min(ns), max(ns), numsplit=args.numsplit, nlist=nlist, cube_limit=args.cube_limit),
                stdout=stdout, stderr=stderr, timeout=args.timeout, check=False,
            )
        returncode = result.returncode
    except subprocess.TimeoutExpired:
        returncode = None
        timed_out = True
    elapsed = time.time() - started
    text = raw.read_text()
    grouped, unterminated = sections(text)
    if not set(grouped) <= set(ns):
        raise ValueError('group output contains an unexpected n')
    certified = []
    unresolved = []
    per_n = {}
    stderr = log.read_text()
    for n in ns:
        section = grouped.get(n, '')
        solutions = parse_solutions(section)
        verify_solutions(solutions)
        ok = gp_stderr_is_clean(stderr) and single_success(section, n)
        target = retries / f'{n}_fullgroup.txt'
        target.write_text(section)
        target.with_suffix('.log').write_text(stderr)
        if ok:
            certified.append(n)
            per_n[str(n)] = {
                'source': str(target.relative_to(output)),
                'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
            }
        else:
            unresolved.append(n)
    script_path = Path(__file__).resolve().parents[1] / 'src' / script
    complete = not unresolved and not unterminated and not timed_out and returncode == 0
    report = {
        'status': 'GROUP_CERTIFIED' if complete else 'GROUP_INCOMPLETE',
        'd': args.d, 'ms': args.ms, 'ns': ns,
        'script': script,
        'script_sha256': hashlib.sha256(script_path.read_bytes()).hexdigest(),
        'raw_output': str(raw.relative_to(output)),
        'raw_sha256': hashlib.sha256(raw.read_bytes()).hexdigest(),
        'raw_log': str(log.relative_to(output)),
        'process_returncode': returncode,
        'timed_out': timed_out,
        'unterminated_output': bool(unterminated),
        'elapsed_seconds': round(elapsed, 3),
        'certified_n': certified,
        'unresolved_n': unresolved,
        'per_n': per_n,
    }
    (output / 'group_report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)
    if not complete:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
