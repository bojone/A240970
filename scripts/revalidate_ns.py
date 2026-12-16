#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import time

from gp_common import gp_stderr_is_clean, parse_solutions, resolve_gp, run_gp, single_success, verify_solutions


def main():
    parser = argparse.ArgumentParser(description='Recompute complete certificates for explicit n values')
    parser.add_argument('--n-file', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=240)
    parser.add_argument('--gp', default=None)
    args = parser.parse_args()
    if args.workers < 1 or args.timeout < 1:
        parser.error('workers and timeout must be positive')
    ns = sorted({int(value) for value in args.n_file.read_text().split()})
    if not ns or ns[0] < 1:
        parser.error('n-file must contain positive integers')
    args.out.mkdir(parents=True, exist_ok=True)
    gp = resolve_gp(args.gp)

    def revalidate(n):
        attempts = []
        for solver, numsplit, tag in [
            ('thue_crt.gp', 16, 'ordinary16'),
            ('thue_crt.gp', 32, 'ordinary32'),
            ('thue_crt_descent.gp', 32, 'descent32'),
        ]:
            started = time.time()
            try:
                result = run_gp(gp, solver, n, n, numsplit=numsplit, timeout=args.timeout)
                stdout, stderr = result.stdout, result.stderr
                returncode = result.returncode
                error = None
            except subprocess.TimeoutExpired as exc:
                stdout = exc.stdout or ''
                stderr = exc.stderr or ''
                if isinstance(stdout, bytes):
                    stdout = stdout.decode(errors='replace')
                if isinstance(stderr, bytes):
                    stderr = stderr.decode(errors='replace')
                returncode = None
                error = 'subprocess timeout; not a certificate'
            stem = args.out / f'{n}_{tag}'
            text_path = stem.with_suffix('.txt')
            log_path = stem.with_suffix('.log')
            text_path.write_text(stdout)
            log_path.write_text(stderr)
            success = (returncode == 0 and gp_stderr_is_clean(stderr) and single_success(stdout, n))
            if success:
                solutions = parse_solutions(stdout)
                verify_solutions(solutions)
            else:
                solutions = set()
            source = Path(__file__).resolve().parents[1] / 'src' / solver
            attempt = {
                'n': n, 'solver': str(source.relative_to(source.parents[1])),
                'solver_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                'numsplit': numsplit, 'tag': tag, 'success': success,
                'seconds': round(time.time() - started, 3), 'returncode': returncode,
                'stderr_clean': gp_stderr_is_clean(stderr), 'error': error,
                'stdout': str(text_path), 'stderr': str(log_path),
                'solution_rows': len(solutions),
            }
            attempts.append(attempt)
            if success:
                return {'n': n, 'certified': True, 'attempts': attempts}
        return {'n': n, 'certified': False, 'attempts': attempts}

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(revalidate, n): n for n in ns}
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            results.sort(key=lambda item: item['n'])
            temporary = args.out / 'results.tmp'
            temporary.write_text(json.dumps(results, indent=2) + '\n')
            os.replace(temporary, args.out / 'results.json')
            print(json.dumps({'n': result['n'], 'certified': result['certified'],
                              'attempts': len(result['attempts'])}), flush=True)
    assert len(results) == len(ns)
    if not all(item['certified'] for item in results):
        raise SystemExit(2)
    print(json.dumps({'status': 'REVALIDATION_OK', 'certified_n': len(results)}), flush=True)


if __name__ == '__main__':
    main()
