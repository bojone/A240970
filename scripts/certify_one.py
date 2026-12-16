#!/usr/bin/env python3
from pathlib import Path
import argparse
import os
import subprocess

from gp_common import gp_command, gp_environment, parse_solutions, resolve_gp, single_success, verify_solutions
from verify_results import validate_cube_proof


def main():
    parser = argparse.ArgumentParser(description='Run a complete single-n certification with both solvers')
    parser.add_argument('n', type=int)
    parser.add_argument('--gp', default=None)
    parser.add_argument('--timeout', type=int, default=600)
    parser.add_argument('--numsplit', type=int, default=32)
    parser.add_argument('--cube-limit', type=int, default=10000000)
    parser.add_argument('--out', type=Path, default=Path('work/single'))
    parser.add_argument('--balanced-only', action='store_true')
    args = parser.parse_args()
    if args.n < 1 or args.n > args.cube_limit or args.cube_limit > 100000000:
        parser.error('require 1 <= n <= cube-limit <= 100000000')
    gp = resolve_gp(args.gp)
    cube_count = len(validate_cube_proof(cube_limit=args.cube_limit))
    print(f'CUBIC_CASES_VERIFIED {cube_count}')
    args.out.mkdir(parents=True, exist_ok=True)
    scripts = ['thue_crt.gp'] if not args.balanced_only else []
    scripts += ['thue_balanced.gp']
    successes = []
    for script in scripts:
        stem = args.out / f'{args.n}_{script.removesuffix(".gp")}'
        with stem.with_suffix('.txt').open('w') as stdout, stem.with_suffix('.log').open('w') as stderr:
            try:
                subprocess.run(
                    gp_command(gp, script), env=gp_environment(args.n, args.n, numsplit=args.numsplit, cube_limit=args.cube_limit),
                    stdout=stdout, stderr=stderr, timeout=args.timeout, check=False,
                )
            except subprocess.TimeoutExpired:
                pass
        text = stem.with_suffix('.txt').read_text()
        ok = single_success(text, args.n)
        verify_solutions(parse_solutions(text))
        print(f'{script}: success={ok} output={stem.with_suffix(".txt")}')
        successes.append(ok)
    if not any(successes):
        raise SystemExit(f'UNRESOLVED {args.n}; no badness conclusion is allowed')
    print(f'N_CERTIFIED {args.n}')


if __name__ == '__main__':
    main()
