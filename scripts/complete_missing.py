#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import subprocess

from gp_common import gp_command, gp_environment, parse_solutions, resolve_gp, single_success, verify_solutions


def main():
    parser = argparse.ArgumentParser(description='Re-certify n values whose historical logs lack complete proof semantics')
    parser.add_argument('--list', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=Path('work/completion'))
    parser.add_argument('--gp', default=None)
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    ns = [int(x) for x in args.list.read_text().split()]
    assert ns and len(ns) == len(set(ns))
    assert all(1 <= n <= 10000000 for n in ns)
    gp = resolve_gp(args.gp)
    output = args.out.resolve()
    retries = output / 'thue_retries'
    retries.mkdir(parents=True, exist_ok=True)

    def run_one(n, script, tag):
        final = retries / f'{n}_{tag}.txt'
        log = retries / f'{n}_{tag}.log'
        temporary = retries / f'{n}_{tag}.tmp'
        errtmp = retries / f'{n}_{tag}.log.tmp'
        try:
            with temporary.open('w') as stdout, errtmp.open('w') as stderr:
                subprocess.run(gp_command(gp, script, None), env=gp_environment(n, n, numsplit=32),
                               stdout=stdout, stderr=stderr, timeout=args.timeout, check=False)
        except subprocess.TimeoutExpired:
            pass
        text = temporary.read_text()
        os.replace(temporary, final)
        os.replace(errtmp, log)
        solutions = parse_solutions(text)
        verify_solutions(solutions)
        return single_success(text, n)

    def check(n):
        ordinary = run_one(n, 'thue_crt.gp', 'recheck_full')
        balanced = run_one(n, 'thue_balanced.gp', 'recheck_balanced')
        return n, {'ordinary': ordinary, 'balanced': balanced, 'certified': ordinary or balanced}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check, ns))
    report = {'results': {str(n): result for n, result in results}}
    unresolved = [n for n, result in results if not result['certified']]
    report['unresolved_n'] = unresolved
    report['certified_n'] = len(ns) - len(unresolved)
    report['status'] = 'COMPLETION_RECHECK_OK' if not unresolved else 'INCOMPLETE'
    (output / 'completion_report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    if unresolved:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
