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

from certify_group import sections
from collect_results import collect, retry_files
from gp_common import gp_command, gp_environment, gp_stderr_is_clean, parse_solutions, resolve_gp, single_success, verify_solutions
from verify_results import validate_cube_proof
from run_search import has_cubic_factor, PRODUCTION_SCRIPT_FIX


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Grouped same-d Thue search with per-n proof sections and ordinary fallbacks')
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--limit', type=int, default=10000000)
    parser.add_argument('--cube-limit', type=int, default=10000000)
    parser.add_argument('--workers', type=int, default=32)
    parser.add_argument('--max-groups', type=int)
    parser.add_argument('--batch-groups', type=int, default=1)
    parser.add_argument('--out', type=Path, default=Path('work/group_run'))
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--resume-index-only', action='store_true', help='Reuse a conflict-free collection index without rescanning raw logs')
    parser.add_argument('--group-script', choices=['thue_group.gp', 'thue_group_descent.gp'], default='thue_group.gp')
    parser.add_argument('--collect-workers', type=int, default=1)
    parser.add_argument('--gp', default=None)
    parser.add_argument('--group-timeout', type=int, default=180)
    parser.add_argument('--hp-timeout', type=int, default=1200)
    parser.add_argument('--repair-timeout', type=int, default=1800)
    parser.add_argument('--descent', action='store_true')
    parser.add_argument('--descent-timeout', type=int, default=180)
    parser.add_argument('--reduced', action='store_true')
    parser.add_argument('--reduced-timeout', type=int, default=180)
    parser.add_argument('--descent-v2', action='store_true')
    parser.add_argument('--descent-v2-timeout', type=int, default=600)
    parser.add_argument('--shard-size', type=int, default=0)
    args = parser.parse_args()
    args.group_script = PRODUCTION_SCRIPT_FIX.get(args.group_script, args.group_script)
    if args.start < 1 or args.limit < args.start or args.workers < 1 or args.collect_workers < 1 or args.group_timeout < 1 or args.descent_timeout < 1 or args.reduced_timeout < 1 or args.descent_v2_timeout < 1 or args.shard_size < 0:
        parser.error('invalid range, worker count, group timeout, descent timeout, or shard size')
    if args.cube_limit < args.limit or args.cube_limit > 100000000:
        parser.error('require limit <= cube-limit <= 100000000')
    if args.max_groups is not None and args.max_groups < 1:
        parser.error('max-groups must be positive')
    if args.batch_groups < 1:
        parser.error('batch-groups must be positive')
    if args.resume_index_only and not args.resume:
        parser.error('--resume-index-only requires --resume')
    cube_count = len(validate_cube_proof(cube_limit=args.cube_limit))
    print(f'CUBIC_CASES_VERIFIED {cube_count}', flush=True)
    gp = resolve_gp(args.gp)
    output = args.out.resolve()
    if args.resume and (output / 'cuberoot_defect_scan.json').exists():
        clearance_path = output / 'cuberoot_clearance.json'
        if not clearance_path.is_file():
            raise RuntimeError('cube-root evidence review must finish before grouped resume')
        clearance = json.loads(clearance_path.read_text())
        collection_hash = hashlib.sha256((output / 'collection.json').read_bytes()).hexdigest()
        if (clearance.get('status') != 'CUBEROOT_REVALIDATION_COMPLETE' or
                clearance.get('collection_sha256') != collection_hash):
            raise RuntimeError('stale or incomplete cube-root grouped-resume clearance')
    retries = output / 'thue_retries'
    raw_dir = output / 'thue_groups'
    retries.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    initial_certified = 0
    certified = bytearray(args.cube_limit + 1)
    if args.resume_index_only:
        checkpoint = json.loads((output / 'collection.json').read_text())
        if checkpoint.get('start') != args.start or checkpoint.get('limit') != args.limit or checkpoint.get('conflicts') != []:
            raise RuntimeError('index-only recovery requires a conflict-free checkpoint for the same range')
    elif args.resume and (any(retry_files(retries)) or any(raw_dir.glob('*.txt'))):
        recovered = collect(output, args.start, args.limit, workers=args.collect_workers)
        if recovered['conflicts']:
            raise RuntimeError('conflicting raw group certificates')
        print(f'RAW_LOGS_RECOLLECTED certified={recovered["certified_n"]}', flush=True)
    if args.resume and (output / 'certified_n.txt').exists():
        for value in (output / 'certified_n.txt').read_text().split():
            n = int(value)
            if args.start <= n <= args.limit:
                certified[n] = 1
                initial_certified += 1
    if args.resume_index_only:
        print(f'INDEX_ONLY_RECOVERY certified={initial_certified}', flush=True)

    def group_records():
        with args.manifest.open() as handle:
            for line in handle:
                if not line.strip() or line.startswith('#'):
                    continue
                yield tuple(map(int, line.split()))

    records = group_records()
    index = 0
    manifest_exhausted = False
    active = 0
    retry_queue = queue.Queue()
    counts = {'group_ok': 0, 'group_retry': 0, 'descent_ok': 0, 'reduced_ok': 0, 'descent_v2_ok': 0, 'retry_ok': 0, 'retry_failed': 0}
    lock = threading.Lock()
    started = time.time()

    def report(force=False):
        if not force and sum(counts.values()) % 100:
            return
        with lock:
            state = {
                'initial_certified': initial_certified,
                'new_certified': counts['group_ok'] + counts['retry_ok'],
                'remaining_groups': None if not manifest_exhausted else 0,
                'scheduled_groups': index, 'manifest_exhausted': manifest_exhausted,
                'retry_queue': retry_queue.qsize(),
                'active': active, 'elapsed_seconds': round(time.time() - started, 1), **counts,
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
        try:
            with temporary.open('w') as stdout, errtmp.open('w') as stderr:
                subprocess.run(gp_command(gp, script, precision), env=gp_environment(n, n, numsplit=numsplit, cube_limit=args.cube_limit),
                               stdout=stdout, stderr=stderr, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            pass
        text = temporary.read_text()
        os.replace(temporary, final)
        os.replace(errtmp, log)
        return single_success(text, n)

    def run_batch(batch, serial):
        ns = [n for _, _, _, group_ns in batch for n in group_ns]
        assert len(ns) == len(set(ns))
        if len(batch) == 1:
            d, first, last, _ = batch[0]
            stem = f'd{d}_m{first}_{last}'
        else:
            stem = f'batch{serial:09d}_d{batch[0][0]}_{batch[-1][0]}'
        raw = raw_dir / f'{stem}.txt'
        if raw.exists():
            stem += f'_resume{int(time.time())}'
            raw = raw_dir / f'{stem}.txt'
        log = raw.with_suffix('.log')
        temporary = raw.with_suffix('.tmp')
        errtmp = raw.with_suffix('.log.tmp')
        nlist = '[' + ','.join(map(str, ns)) + ']'
        started_group = time.time()
        timed_out = False
        try:
            with temporary.open('w') as stdout, errtmp.open('w') as stderr:
                result = subprocess.run(
                    gp_command(gp, args.group_script),
                    env=gp_environment(min(ns), max(ns), numsplit=16, nlist=nlist, cube_limit=args.cube_limit),
                    stdout=stdout, stderr=stderr,
                    timeout=args.group_timeout * len(ns), check=False,
                )
            returncode = result.returncode
        except subprocess.TimeoutExpired:
            returncode = None
            timed_out = True
        elapsed = time.time() - started_group
        text = temporary.read_text()
        stderr_text = errtmp.read_text()
        clean_log = gp_stderr_is_clean(stderr_text)
        os.replace(temporary, raw)
        os.replace(errtmp, log)
        grouped, unterminated = sections(text)
        if not set(grouped) <= set(ns):
            raise ValueError('batch output contains an unscheduled n')
        succeeded = []
        failed = []
        for n in ns:
            section = grouped.get(n, '')
            verify_solutions(parse_solutions(section))
            ok = clean_log and single_success(section, n)
            if ok:
                succeeded.append(n)
            else:
                failed.append(n)
        report_data = {
            'status': 'GROUP_CERTIFIED' if not failed and not unterminated and not timed_out and returncode == 0 else 'GROUP_INCOMPLETE',
            'd': batch[0][0] if len(batch) == 1 else None,
            'm_start': batch[0][1] if len(batch) == 1 else None,
            'm_end': batch[0][2] if len(batch) == 1 else None,
            'batch_groups': len(batch),
            'groups': [[d, first, last, group_ns] for d, first, last, group_ns in batch],
            'ns': ns,
            'script': args.group_script,
            'script_sha256': sha256(Path(__file__).resolve().parents[1] / 'src' / args.group_script),
            'raw_output': str(raw.relative_to(output)),
            'raw_sha256': sha256(raw),
            'process_returncode': returncode, 'timed_out': timed_out,
            'unterminated_output': bool(unterminated), 'elapsed_seconds': round(elapsed, 3),
            'certified_n': succeeded, 'unresolved_n': failed,
        }
        with lock:
            with (raw_dir / 'reports.jsonl').open('a') as handle:
                handle.write(json.dumps(report_data) + '\n')
        for n in failed:
            retry_queue.put(n)
        with lock:
            counts['group_ok'] += len(succeeded)
            counts['group_retry'] += len(failed)
        if failed:
            report(force=True)

    def next_batch():
        nonlocal index, manifest_exhausted
        batch = []
        while len(batch) < args.batch_groups and not manifest_exhausted:
            if args.max_groups is not None and index >= args.max_groups:
                manifest_exhausted = True
                break
            try:
                d, first, last = next(records)
            except StopIteration:
                manifest_exhausted = True
                break
            if d > args.limit:
                manifest_exhausted = True
                break
            ns = [d * m ** 3 for m in range(first, last + 1)
                  if args.start <= d * m ** 3 <= args.limit and not certified[d * m ** 3]]
            if ns:
                index += 1
                batch.append((d, first, last, ns))
        if not batch:
            return None
        return batch, index

    def worker():
        nonlocal index, active
        while True:
            with lock:
                if manifest_exhausted and retry_queue.empty() and active == 0:
                    return
                active += 1
            try:
                n = retry_queue.get_nowait()
                retry = True
            except queue.Empty:
                retry = False
            if retry:
                ok = False
                if args.reduced and has_cubic_factor(n):
                    ok = run_one(n, 0, min(args.reduced_timeout, args.hp_timeout), 'fullreduced', 32, 'thue_crt_reduced.gp')
                    if ok:
                        with lock:
                            counts['reduced_ok'] += 1
                if not ok and args.descent:
                    ok = run_one(n, 0, min(args.descent_timeout, args.hp_timeout), 'fulldescent', 32, 'thue_crt_descent.gp')
                    if ok:
                        with lock:
                            counts['descent_ok'] += 1
                if not ok:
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
                with lock:
                    batch = next_batch()
                if batch is None:
                    with lock:
                        active -= 1
                    time.sleep(0.05)
                    continue
                run_batch(*batch)
            with lock:
                active -= 1
            report()

    for enabled, label, script in [(args.descent, 'descent', 'thue_crt_descent.gp'),
                                   (args.reduced, 'reduced', 'thue_crt_reduced.gp'),
                                   (args.descent_v2, 'descent_v2', 'thue_crt_descent_v2.gp')]:
        if not enabled:
            continue
        script = PRODUCTION_SCRIPT_FIX.get(script, script)
        solver_path = Path(__file__).resolve().parents[1] / 'src' / script
        solver_hash = hashlib.sha256(solver_path.read_bytes()).hexdigest()
        print(f'{label}_solver={solver_path} sha256={solver_hash}', flush=True)
    group_path = Path(__file__).resolve().parents[1] / 'src' / args.group_script
    group_hash = hashlib.sha256(group_path.read_bytes()).hexdigest()
    print(f'group_solver={group_path} sha256={group_hash}', flush=True)
    print(f'gp={gp} initial_certified={initial_certified} workers={args.workers} batch_groups={args.batch_groups} shard_size={args.shard_size}', flush=True)
    report(force=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(worker) for _ in range(args.workers)]
        for future in futures:
            future.result()
    report(force=True)
    result = collect(output, args.start, args.limit, workers=args.collect_workers)
    print(json.dumps(result, ensure_ascii=False), flush=True)
    if result['complete']:
        print(f'GROUP_RANGE_CERTIFIED {args.start} {args.limit}', flush=True)
    else:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
