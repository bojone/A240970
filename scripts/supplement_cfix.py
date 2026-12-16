#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import subprocess

from gp_common import ROOT, gp_command, gp_environment, parse_solutions, resolve_gp, single_success, verify_solutions


def main():
    parser = argparse.ArgumentParser(description='Complete unresolved cfix revalidation entries with the corrected descent solver')
    parser.add_argument('--report', type=Path, default=ROOT / 'work' / 'cfix_revalidation' / 'completion_report.json')
    parser.add_argument('--out', type=Path, default=ROOT / 'work' / 'cfix_supplement')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--workers', type=int, default=64)
    parser.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    if args.workers < 1 or args.timeout < 1:
        parser.error('require positive workers and timeout')
    report = json.loads(args.report.read_text())
    ns = sorted(set(report['unresolved_n']))
    gp = resolve_gp(args.gp)
    args.out.mkdir(parents=True, exist_ok=True)

    def run_one(n):
        key = ROOT / 'work' / f'cfix_{n}.txt'
        if key.is_file() and single_success(key.read_text(), n):
            return n, {'certified': True, 'source': str(key.relative_to(ROOT)), 'reused': True}
        final = args.out / f'{n}_cfix.txt'
        if final.is_file() and single_success(final.read_text(), n):
            return n, {'certified': True, 'source': str(final.relative_to(ROOT)), 'reused': True}
        log = args.out / f'{n}_cfix.log'
        temporary = args.out / f'{n}_cfix.tmp'
        errtmp = args.out / f'{n}_cfix.log.tmp'
        script = 'thue_crt_descent.gp' if n % 2 else 'thue_crt_descent_v2.gp'
        env = gp_environment(n, n, numsplit=32)
        env['DESCENTTRACE'] = '0'
        try:
            with temporary.open('w') as stdout, errtmp.open('w') as stderr:
                subprocess.run(gp_command(gp, script), env=env, stdout=stdout, stderr=stderr,
                               timeout=args.timeout, check=False)
        except subprocess.TimeoutExpired:
            pass
        text = temporary.read_text()
        os.replace(temporary, final)
        os.replace(errtmp, log)
        solutions = parse_solutions(text)
        verify_solutions(solutions)
        return n, {'certified': single_success(text, n), 'source': str(final.relative_to(ROOT)), 'reused': False}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(pool.map(run_one, ns))
    unresolved = [n for n in ns if not results[n]['certified']]
    output = {'status': 'CFIX_SUPPLEMENT_OK' if not unresolved else 'INCOMPLETE',
              'requested_n': len(ns), 'certified_n': len(ns) - len(unresolved),
              'unresolved_n': unresolved, 'results': results}
    destination = args.out / 'supplement_report.json'
    destination.write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(output, indent=2, ensure_ascii=False))
    if unresolved:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
