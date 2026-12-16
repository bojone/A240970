#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import os
import queue
import subprocess
import threading
import time

from collect_results import collect, collect_incremental
from gp_common import gp_command, gp_environment, gp_stderr_is_clean, resolve_gp, single_success
from verify_results import validate_cube_proof

PRODUCTION_SCRIPT_FIX = {
    'thue_crt_descent.gp': os.environ.get('MAIN_SOLVER_OVERRIDE', 'thue_crt_descent_cuberoot_joint_tables_v53_compact_class1_v70_bulk_tables.gp'),
    'thue_crt_reduced.gp': 'thue_crt_reduced_cuberoot.gp',
    'thue_crt_descent_v2.gp': 'thue_crt_descent_v2_cuberoot.gp',
    'thue_crt_inverted_descent.gp': 'thue_crt_inverted_descent_cuberoot.gp',
    'thue_group_descent.gp': 'thue_group_descent_cuberoot.gp',
}


def has_cubic_factor(n):
    divisor = 2
    while divisor ** 3 <= n:
        if n % divisor ** 3 == 0:
            return True
        divisor = 3 if divisor == 2 else divisor + 2
    return False


def quota_self_test():
    import sys
    import tempfile
    from types import SimpleNamespace
    from unittest.mock import patch

    retry_started = threading.Event()
    release_retry = threading.Event()

    def fake_run(command, **kwargs):
        n = int(kwargs['env']['NMIN'])
        tag = Path(kwargs['stdout'].name).name.split('_', 1)[1][:-4]
        if n == 1 and tag == 'fulldescent16':
            kwargs['stdout'].write('SEARCH_UNRESOLVED 1\n')
            return SimpleNamespace(returncode=1)
        if n == 1 and tag == 'fullcrt32':
            retry_started.set()
            assert release_retry.wait(10), 'test did not release the controlled retry'
        kwargs['stdout'].write(f'SEARCH_OK {n} base=0 strong=0 ne=0 after=0 inverted=0 time=1\nCHUNK_FINISHED {n} {n}\n')
        return SimpleNamespace(returncode=0)

    def fake_collect(output, start, limit, workers):
        assert (start, limit) == (1, 3)
        return {'complete': True, 'certified_n': 3, 'conflicts': []}

    with tempfile.TemporaryDirectory(prefix='balanced_scheduler_test_', dir=Path(__file__).resolve().parents[1] / 'work') as directory:
        output = Path(directory)
        argv = ['run_search_balanced.py', '--gp', 'fake-gp', '--start', '1', '--limit', '3',
                '--cube-limit', '12000000', '--workers', '2', '--main-workers', '1',
                '--main-script', 'thue_crt_descent.gp', '--shard-size', '10000', '--out', str(output)]
        errors = []
        replacements = {'validate_cube_proof': lambda cube_limit: [],
                        'resolve_gp': lambda gp: 'fake-gp',
                        'gp_command': lambda gp, script, precision: ['fake-gp'],
                        'collect': fake_collect}
        with patch.dict(os.environ, {'PYTHONDONTWRITEBYTECODE': '1'}), \
                patch.object(sys, 'argv', argv), patch.dict(globals(), replacements), \
                patch.object(subprocess, 'run', fake_run):
            def run_main():
                try:
                    main()
                except BaseException as error:
                    errors.append(error)
            thread = threading.Thread(target=run_main)
            thread.start()
            try:
                assert retry_started.wait(10), 'controlled retry did not start'
                deadline = time.monotonic() + 10
                expected = [output / f'thue_retries/000000/{n}_fulldescent16.txt' for n in (2, 3)]
                while not all(path.is_file() for path in expected) and time.monotonic() < deadline:
                    time.sleep(0.01)
                assert all(path.is_file() for path in expected), 'reserved new-n lane was blocked by the retry'
                assert json.loads((output / 'status.json').read_text())['main_worker_slots'] == 1
            finally:
                release_retry.set()
                thread.join(10)
            assert not thread.is_alive(), 'scheduler did not exit after releasing the controlled retry'
            assert not errors, errors
    print('BALANCED_SCHEDULER_QUOTA_TEST_OK')


def main():
    parser = argparse.ArgumentParser(description='Resumable multi-stage cubic-Thue search through ten million')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--main-script', choices=['thue_crt.gp', 'thue_crt_descent.gp', 'thue_crt_descent_joint_tables_v53.gp', 'thue_crt_descent_cuberoot_joint_tables_v53.gp'], default='thue_crt.gp')
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--limit', type=int, default=10000000)
    parser.add_argument('--cube-limit', type=int, default=10000000)
    parser.add_argument('--workers', type=int, default=min(32, os.cpu_count() or 1))
    parser.add_argument('--out', type=Path, default=Path('work'))
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--resume-incremental', action='store_true', help='Recover from the last collection checkpoint and changed raw logs instead of a full scan')
    parser.add_argument('--resume-index-only', action='store_true', help='Reuse a conflict-free checkpoint directly; later raw logs may be recomputed and are fully collected at exit')
    parser.add_argument('--main-timeout', type=int, default=180)
    parser.add_argument('--hp-timeout', type=int, default=1200)
    parser.add_argument('--repair-timeout', type=int, default=1800)
    parser.add_argument('--inverted', action='store_true', help='Try the inverted small-RHS Thue solver before ordinary fallbacks')
    parser.add_argument('--inverted-timeout', type=int, default=180)
    parser.add_argument('--descent', action='store_true', help='Try the certified cubic-RHS descent solver before ordinary fallbacks')
    parser.add_argument('--descent-timeout', type=int, default=180)
    parser.add_argument('--reduced', action='store_true', help='Use reduced descent only for n with a cubic factor')
    parser.add_argument('--reduced-timeout', type=int, default=180)
    parser.add_argument('--descent-v2', action='store_true', help='Try generalized cubic-RHS descent as a last fallback')
    parser.add_argument('--descent-v2-timeout', type=int, default=600)
    parser.add_argument('--shard-size', type=int, default=0, help='Store logs in one-level n//SHARD_SIZE directories; 0 keeps the flat layout')
    parser.add_argument('--main-workers', type=int, default=0, help='Reserve this many workers for new n; 0 preserves retry-first scheduling')
    parser.add_argument('--self-test', action='store_true', help='Test reserved-lane scheduling with a controlled fake subprocess')
    args = parser.parse_args()
    if args.start < 1 or args.limit < args.start or args.workers < 1 or args.inverted_timeout < 1 or args.descent_timeout < 1 or args.reduced_timeout < 1 or args.descent_v2_timeout < 1 or args.shard_size < 0:
        parser.error('invalid range, worker count, fallback timeout, or shard size')
    if not 0 <= args.main_workers <= args.workers:
        parser.error('main-workers must be between zero and workers')
    if args.self_test:
        quota_self_test()
        return
    if args.cube_limit < args.limit or args.cube_limit > 100000000:
        parser.error('require limit <= cube-limit <= 100000000')
    cube_count = len(validate_cube_proof(cube_limit=args.cube_limit))
    print(f'CUBIC_CASES_VERIFIED {cube_count}', flush=True)
    gp = resolve_gp(args.gp)
    output = args.out.resolve()
    if args.resume and (output / 'cuberoot_defect_scan.json').exists():
        clearance_path = output / 'cuberoot_clearance.json'
        if not clearance_path.is_file():
            raise RuntimeError('cube-root defect review must finish before resuming this evidence directory')
        clearance = json.loads(clearance_path.read_text())
        collection_hash = hashlib.sha256((output / 'collection.json').read_bytes()).hexdigest()
        if (clearance.get('status') != 'CUBEROOT_REVALIDATION_COMPLETE' or
                clearance.get('collection_sha256') != collection_hash):
            raise RuntimeError('stale or incomplete cube-root revalidation clearance')
    retries = output / 'thue_retries'
    retries.mkdir(parents=True, exist_ok=True)
    certified = set()
    if args.resume_index_only and not args.resume:
        parser.error('--resume-index-only requires --resume')
    if args.resume_index_only:
        checkpoint = json.loads((output / 'collection.json').read_text())
        if checkpoint.get('start') != args.start or checkpoint.get('limit') != args.limit or checkpoint.get('conflicts') != []:
            raise RuntimeError('index-only recovery requires a conflict-free checkpoint for the same range')
    elif args.resume and (any(retries.glob('*.txt')) or any(retries.glob('*/*.txt'))):
        recovered = (collect_incremental if args.resume_incremental else collect)(
            output, args.start, args.limit, workers=min(16, args.workers))
        if recovered['conflicts']:
            raise RuntimeError(f"conflicting raw certificates: {recovered['conflicts'][:10]}")
        print(f"RAW_LOGS_RECOLLECTED certified={recovered['certified_n']} unresolved={len(recovered['unresolved_n'])}", flush=True)
    if args.resume and (output / 'certified_n.txt').exists():
        certified = {int(x) for x in (output / 'certified_n.txt').read_text().split() if args.start <= int(x) <= args.limit}
    if args.resume_index_only:
        print(f'INDEX_ONLY_RECOVERY certified={len(certified)}', flush=True)
    todo = [n for n in range(args.start, args.limit + 1) if n not in certified]
    index = 0
    active = 0
    retry_queue = queue.Queue()
    done = set()
    counts = {'main_ok': 0, 'main_retry': 0, 'inverted_ok': 0, 'descent_ok': 0, 'reduced_ok': 0, 'descent_v2_ok': 0, 'retry_ok': 0, 'retry_failed': 0}
    lock = threading.Lock()
    started = time.time()

    def report(force=False):
        if not force and sum(counts.values()) % 100:
            return
        with lock:
            state = {
                'initial_certified': len(certified), 'new_certified': len(done),
                'remaining_main_queue': len(todo) - index,
                'retry_queue': retry_queue.qsize(), 'active': active,
                'main_worker_slots': args.main_workers,
                'elapsed_seconds': round(time.time() - started, 1), **counts,
            }
        temporary = output / 'status.tmp'
        temporary.write_text(json.dumps(state) + '\n')
        os.replace(temporary, output / 'status.json')
        print(state, flush=True)

    def run_one(n, precision, timeout, tag, numsplit=16, script='thue_crt.gp'):
        script = PRODUCTION_SCRIPT_FIX.get(script, script)
        directory = retries if args.shard_size == 0 else retries / f'{n // args.shard_size:06d}'
        directory.mkdir(parents=True, exist_ok=True)
        final = directory / f'{n}_{tag}.txt'
        log = directory / f'{n}_{tag}.log'
        temporary = directory / f'{n}_{tag}.tmp'
        errtmp = directory / f'{n}_{tag}.log.tmp'
        completed = None
        try:
            with temporary.open('w') as stdout, errtmp.open('w') as stderr:
                completed = subprocess.run(
                    gp_command(gp, script, precision),
                    env=gp_environment(n, n, numsplit=numsplit, cube_limit=args.cube_limit),
                    stdout=stdout, stderr=stderr, timeout=timeout, check=False,
                )
        except subprocess.TimeoutExpired:
            pass
        text = temporary.read_text()
        stderr_text = errtmp.read_text()
        os.replace(temporary, final)
        os.replace(errtmp, log)
        success = (completed is not None and completed.returncode == 0
                   and gp_stderr_is_clean(stderr_text) and single_success(text, n))
        if success:
            with lock:
                done.add(n)
        return success

    def worker(worker_index):
        nonlocal index, active
        while True:
            with lock:
                if index >= len(todo) and retry_queue.empty() and active == 0:
                    return
                active += 1
            retry = False
            n = None
            if worker_index >= args.main_workers:
                try:
                    n = retry_queue.get_nowait()
                    retry = True
                except queue.Empty:
                    pass
            if not retry:
                with lock:
                    if index < len(todo):
                        n = todo[index]
                        index += 1
                if n is None and worker_index < args.main_workers:
                    try:
                        n = retry_queue.get_nowait()
                        retry = True
                    except queue.Empty:
                        pass
                if n is None:
                    with lock:
                        active -= 1
                    time.sleep(0.05)
                    continue
            if retry:
                ok = run_one(n, 0, min(90, args.hp_timeout), 'fullcrt32', 32)
                if not ok:
                    ok = run_one(n, 512, min(300, args.hp_timeout), 'fullcrtbalanced', 16, 'thue_balanced.gp')
                if not ok:
                    ok = run_one(n, 512, args.hp_timeout, 'fullcrthp')
                if not ok:
                    ok = run_one(n, 0, args.repair_timeout, 'fullcrtlong32', 32)
                if not ok and args.descent_v2:
                    ok = run_one(n, 0, args.descent_v2_timeout, 'fulldescentv2', 32, 'thue_crt_descent_v2.gp')
                    if ok:
                        with lock:
                            counts['descent_v2_ok'] += 1
                if not ok:
                    ok = run_one(n, 4096, min(900, args.repair_timeout), 'fullcrtbalanced4096', 16, 'thue_balanced.gp')
                with lock:
                    counts['retry_ok' if ok else 'retry_failed'] += 1
            else:
                main_tag = 'fullcrt16' if args.main_script == 'thue_crt.gp' else 'fulldescent16'
                ok = run_one(n, 0, args.main_timeout, main_tag, 16, args.main_script)
                if not ok and args.inverted:
                    ok = run_one(n, 0, min(args.inverted_timeout, args.hp_timeout), 'fullinverted', 32, 'thue_crt_inverted_descent.gp')
                    if ok:
                        with lock:
                            counts['inverted_ok'] += 1
                if not ok and args.reduced and has_cubic_factor(n):
                    ok = run_one(n, 0, min(args.reduced_timeout, args.hp_timeout), 'fullreduced', 32, 'thue_crt_reduced.gp')
                    if ok:
                        with lock:
                            counts['reduced_ok'] += 1
                if not ok and args.descent:
                    ok = run_one(n, 0, min(args.descent_timeout, args.hp_timeout), 'fulldescent', 32, 'thue_crt_descent.gp')
                    if ok:
                        with lock:
                            counts['descent_ok'] += 1
                with lock:
                    counts['main_ok' if ok else 'main_retry'] += 1
                    if not ok:
                        retry_queue.put(n)
            with lock:
                active -= 1
            report()

    solver_logs = [(True, 'main', args.main_script),
                   (args.inverted, 'inverted', 'thue_crt_inverted_descent.gp'),
                   (args.descent, 'descent', 'thue_crt_descent.gp'),
                   (args.reduced, 'reduced', 'thue_crt_reduced.gp'),
                   (args.descent_v2, 'descent_v2', 'thue_crt_descent_v2.gp')]
    for enabled, label, script in solver_logs:
        if not enabled:
            continue
        script = PRODUCTION_SCRIPT_FIX.get(script, script)
        solver_path = Path(__file__).resolve().parents[1] / 'src' / script
        solver_hash = hashlib.sha256(solver_path.read_bytes()).hexdigest()
        print(f'{label}_solver={solver_path} sha256={solver_hash}', flush=True)
    print(f'gp={gp} initial_certified={len(certified)} todo={len(todo)} workers={args.workers} shard_size={args.shard_size}', flush=True)
    report(force=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(worker, worker_index) for worker_index in range(args.workers)]
        for future in futures:
            future.result()
    report(force=True)
    result = collect(output, args.start, args.limit, workers=min(16, args.workers))
    print(json.dumps(result, ensure_ascii=False), flush=True)
    if result['complete']:
        print(f'RANGE_CERTIFIED {args.start} {args.limit}', flush=True)
    else:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
