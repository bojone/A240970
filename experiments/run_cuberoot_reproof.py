#!/usr/bin/env python3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from gp_common import gp_log_is_clean, single_success, parse_solutions, verify_solutions
from certify_targeted_n import digest, write_json

GP = ROOT.parent / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta'
SOLVER = ROOT / 'experiments/thue_crt_inverted_descent_big_rank_cuberoot.gp'


def defer_falls_through_to_exact_thue(solver):
    source = Path(solver).read_text()
    return ('print("CUBE_DESCENT_DEFER n=",n," delta=",delta," tested=",tested);return(0)' in source
            and 'if(ispower(D,3,&delta) && cube_descent_filter(d,delta,m,n%2,n),next);' in source)


def has_blocking_marker(text, solver):
    if any(marker in text for marker in ('THUE_ERROR ', 'N_ERROR ', 'SEARCH_UNRESOLVED ',
                                         'DESCENT_DIVISOR_EXCLUDED', 'DESCENT_GCD_EXCLUDED')):
        return True
    if 'CUBE_DESCENT_DEFER ' in text and not defer_falls_through_to_exact_thue(solver):
        return True
    return False


def reprove(n, out, timeout, archive_root, solver=SOLVER, precision=0, allow_inverted=False, lock_fd=None):
    solver = Path(solver).resolve()
    solver.relative_to(ROOT)
    if precision < 0:
        raise ValueError('precision must be nonnegative')
    if lock_fd is None and os.environ.get('MORDELL_LOCK_FD') is not None:
        lock_fd = int(os.environ['MORDELL_LOCK_FD'])
    if lock_fd is not None and lock_fd < 0:
        raise ValueError('lock_fd must be nonnegative')
    directory = out / f'{n // 10000:06d}'
    directory.mkdir(parents=True, exist_ok=True)
    proof = directory / f'{n}_cuberoot.txt'
    log = proof.with_suffix('.log')
    env = os.environ.copy()
    env.update({'NMIN': str(n), 'NMAX': str(n), 'NLIST': '0', 'NESELECT': '1',
                'COUNTONLY': '0', 'NUMSPLIT': '32', 'SPLITLIM': '10000', 'PROFILE': '1',
                'DLIST': '0', 'CUBELIMIT': os.environ.get('CUBELIMIT', '12000000'), 'DESCENTTRACE': '1',
                'NOINVERT': '0' if allow_inverted else '1',
                'DESCENTBIGRANK': '2', 'DESCENTPAIRS': '2000000', 'DESCENTCASES': '100000'})
    started = time.monotonic()
    returncode = 0
    reused = False
    if proof.is_file() and log.is_file():
        existing = proof.read_text()
        reused = (gp_log_is_clean(log) and single_success(existing, n) and
                  existing.splitlines().count(f'CHUNK_FINISHED {n} {n}') == 1 and
                  not has_blocking_marker(existing, solver))
    if not reused:
        command = ['timeout', str(timeout), str(GP), '-q']
        if precision:
            command += ['-D', f'realprecision={precision}']
        command.append(str(solver))
        with proof.open('w') as stdout, log.open('w') as stderr:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, check=False,
                                    pass_fds=() if lock_fd is None else (lock_fd,))
        returncode = result.returncode
    text = proof.read_text()
    solutions = parse_solutions(text)
    verify_solutions(solutions)
    valid = (returncode == 0 and gp_log_is_clean(log) and single_success(text, n) and
             text.splitlines().count(f'CHUNK_FINISHED {n} {n}') == 1 and
             not has_blocking_marker(text, solver))
    record = {'n': n, 'status': 'COMPLETE_CUBEROOT_PROOF' if valid else 'UNRESOLVED_NOT_A_CERTIFICATE',
              'proof': str(proof.relative_to(ROOT)), 'proof_sha256': digest(proof),
              'log_sha256': digest(log), 'solver': str(solver.relative_to(ROOT)),
              'solver_sha256': digest(solver), 'precision': precision,
              'allow_inverted': allow_inverted, 'seconds': time.monotonic() - started,
              'reused_existing': reused, 'solutions': [list(row) for row in sorted(solutions)]}
    if valid:
        archive = archive_root / f'{n // 10000:06d}' / f'{n}_fullCuberoot.txt'
        archive.parent.mkdir(parents=True, exist_ok=True)
        proof_bytes = proof.read_bytes()
        log_bytes = log.read_bytes()
        if archive.exists() and archive.read_bytes() != proof_bytes:
            archive = archive.with_name(f'{n}_fullCuberoot_{record["proof_sha256"][:16]}.txt')
        for data, target in ((log_bytes, archive.with_suffix('.log')), (proof_bytes, archive)):
            if target.exists() and target.read_bytes() == data:
                continue
            temporary = target.with_suffix(f'{target.suffix}.{os.getpid()}.{time.time_ns()}.tmp')
            try:
                temporary.write_bytes(data)
                os.link(temporary, target)
            except FileExistsError:
                if target.read_bytes() != data:
                    raise
            finally:
                temporary.unlink(missing_ok=True)
        record['certificate'] = str(archive.relative_to(ROOT))
        record['certificate_sha256'] = digest(archive)
    elif allow_inverted:
        markers = [marker for marker in ('CUBE_DESCENT_DEFER ', 'DESCENT_DIVISOR_EXCLUDED',
                                         'DESCENT_GCD_EXCLUDED') if marker in text]
        if markers:
            preserved_directory = out / 'optional_inverted' / f'{n // 10000:06d}'
            preserved_directory.mkdir(parents=True, exist_ok=True)
            preserved = preserved_directory / f'{n}_{time.time_ns()}_cuberoot.txt'
            preserved_log = preserved.with_suffix('.log')
            for source, target in ((proof, preserved), (log, preserved_log)):
                temporary = target.with_suffix(target.suffix + '.tmp')
                temporary.write_bytes(source.read_bytes())
                os.replace(temporary, target)
            assert digest(preserved) == record['proof_sha256']
            assert digest(preserved_log) == record['log_sha256']
            record['preserved_proof'] = str(preserved.relative_to(ROOT))
            record['preserved_log'] = str(preserved_log.relative_to(ROOT))
            record['retry_reasons'] = markers
            retried = reprove(n, out, timeout, archive_root, solver, precision, False, lock_fd)
            retried['optional_inverted_attempt'] = record
            return retried
    return record


def main():
    parser = argparse.ArgumentParser(description='Full corrected-solver reproof for integers without a safe independent certificate')
    parser.add_argument('n', type=int, nargs='*')
    parser.add_argument('--list', type=Path, default=ROOT / 'work/divisor_reproof_n.txt')
    parser.add_argument('--out', type=Path, default=ROOT / 'work/cuberoot_reproofs')
    parser.add_argument('--report', type=Path, default=ROOT / 'work/cuberoot_reproof_report.json')
    parser.add_argument('--archive-root', type=Path, default=ROOT / 'work/thue_retries')
    parser.add_argument('--solver', type=Path, default=SOLVER)
    parser.add_argument('--precision', type=int, default=0)
    parser.add_argument('--allow-inverted', action='store_true')
    parser.add_argument('--workers', type=int, default=64)
    parser.add_argument('--timeout', type=int, default=1800)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.archive_root = args.archive_root.resolve()
    args.archive_root.relative_to(ROOT)
    args.solver = args.solver.resolve()
    args.solver.relative_to(ROOT)
    if args.workers < 1 or args.timeout < 1 or args.precision < 0:
        parser.error('positive workers/timeout and nonnegative precision are required')
    numbers = args.n or [int(value) for value in args.list.read_text().split()]
    if not numbers or len(set(numbers)) != len(numbers):
        parser.error('distinct positive n values are required')
    started = time.monotonic()
    records = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(reprove, n, args.out, args.timeout, args.archive_root,
                               args.solver, args.precision, args.allow_inverted): n for n in numbers}
        for future in as_completed(futures):
            record = future.result()
            records.append(record)
            print(json.dumps({'n': record['n'], 'status': record['status'],
                              'seconds': round(record['seconds'], 3), 'solutions': record['solutions']}), flush=True)
    records.sort(key=lambda item: item['n'])
    report = {'status': 'CUBEROOT_WHOLE_REPROOF_BATCH_NOT_A_RANGE_CLASSIFICATION',
              'requested_n': numbers, 'complete_n': [r['n'] for r in records if 'certificate' in r],
              'unresolved_n': [r['n'] for r in records if 'certificate' not in r],
              'seconds': time.monotonic() - started, 'results': records,
              'solver': str(args.solver.relative_to(ROOT)), 'solver_sha256': digest(args.solver),
              'precision': args.precision, 'whole_range_classification': False}
    write_json(args.report.resolve(), report)
    print(json.dumps({'complete': len(report['complete_n']), 'unresolved_n': report['unresolved_n'],
                      'seconds': report['seconds']}, indent=2))


if __name__ == '__main__':
    main()
