#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

from certify_group import sections
from gp_common import gp_environment, gp_stderr_is_clean, parse_solutions, resolve_gp, single_success, verify_solutions
from verify_results import validate_cube_proof

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def immutable_snapshot(source, directory):
    initial = source.stat()
    data = source.read_bytes()
    current = source.stat()
    signature = lambda stat: (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    if signature(initial) != signature(current):
        raise RuntimeError(f'source changed while reading: {source}')
    digest = hashlib.sha256(data).hexdigest()
    target = directory / digest / source.name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, prefix=source.name + '.', delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(data)
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    if target.read_bytes() != data:
        raise RuntimeError(f'snapshot mismatch: {target}')
    return target, digest


def stack_limit_snapshot(source, stack_limit, directory):
    first, separator, rest = source.read_bytes().partition(b'\n')
    if separator != b'\n' or first != b'default(parisizemax,1000000000);':
        raise RuntimeError(f'unexpected GP stack-limit declaration: {source}')
    data = f'default(parisizemax,{stack_limit});\n'.encode() + rest
    digest = hashlib.sha256(data).hexdigest()
    target = directory / 'stack_limits' / digest / source.name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, prefix=source.name + '.', delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(data)
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    if target.read_bytes() != data:
        raise RuntimeError(f'stack-limit snapshot mismatch: {target}')
    return target, digest


def main():
    parser = argparse.ArgumentParser(description='Supplementary persistent-batch GPU worker with per-n certificates')
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--end', type=int, required=True)
    parser.add_argument('--device', type=int, required=True)
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--batch-timeout', type=int, default=180, help='Timeout per n in a batch; completed per-n sections remain valid')
    parser.add_argument('--out', type=Path, default=Path('work'))
    parser.add_argument('--global-evidence', type=Path, default=ROOT / 'work/global_evidence.json')
    parser.add_argument('--no-global-evidence', action='store_true')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--gp-stack-size', type=int, default=1000000000)
    parser.add_argument('--gp-stack-max-size', type=int, default=8000000000)
    parser.add_argument('--solver', choices=['thue_group_gpu_batch.gp', 'thue_descent_gpu_batch.gp', 'thue_descent_gpu_batch_cuberoot.gp', 'thue_gpu_batch_big_rank_cuberoot.gp', 'thue_gpu_batch_big_rank_v52_cuberoot.gp', 'thue_gpu_batch_big_rank_cuberoot_bulk_tables.gp', 'thue_gpu_batch_big_rank_cuberoot_v70_bulk_tables.gp', 'thue_gpu_batch_big_rank_cuberoot_v75_bulk_tables.gp'], default='thue_group_gpu_batch.gp')
    parser.add_argument('--cube-limit', type=int, default=10000000)
    parser.add_argument('--certificate-tag', choices=['fullgpubatch', 'fullgpubatchv75'], default='fullgpubatch')
    parser.add_argument('--audit', action='store_true', help='Check every GPU filter decision against the original GP possiblem')
    parser.add_argument('--numsplit', type=int, default=16)
    parser.add_argument('--split-limit', type=int, default=1000)
    parser.add_argument('--max-batches', type=int)
    args = parser.parse_args()
    if args.solver == 'thue_descent_gpu_batch.gp':
        args.solver = 'thue_descent_gpu_batch_cuberoot.gp'
    if not 1 <= args.start <= args.end <= args.cube_limit <= 100000000:
        parser.error('require 1 <= start <= end <= cube-limit <= 100000000')
    if args.device < 0 or args.batch_size < 1 or args.batch_timeout < 1:
        parser.error('invalid device, batch size, or timeout')
    if not 1 <= args.gp_stack_size <= args.gp_stack_max_size:
        parser.error('require 1 <= GP stack size <= GP maximum stack size')
    if args.numsplit < 1 or args.split_limit < 1:
        parser.error('numsplit and split-limit must be positive')
    if args.max_batches is not None and args.max_batches < 1:
        parser.error('max-batches must be positive')
    cube_count = len(validate_cube_proof(cube_limit=args.cube_limit))
    print(f'CUBIC_CASES_VERIFIED {cube_count}', flush=True)
    gp = resolve_gp(args.gp)
    snapshots = ROOT / 'build' / 'gpu_batch_runtime'
    script, source_script_hash = immutable_snapshot(ROOT / 'experiments' / args.solver, snapshots)
    script, script_hash = stack_limit_snapshot(script, args.gp_stack_max_size, snapshots)
    library, library_hash = immutable_snapshot(ROOT / 'build' / 'libgpu_batch_survivors.so', snapshots)
    output = args.out.resolve()
    if (output / 'cuberoot_defect_scan.json').exists():
        clearance_path = output / 'cuberoot_clearance.json'
        if not clearance_path.is_file():
            raise RuntimeError('cube-root evidence review must finish before GPU work')
        clearance = json.loads(clearance_path.read_text())
        collection_hash = hashlib.sha256((output / 'collection.json').read_bytes()).hexdigest()
        if (clearance.get('status') != 'CUBEROOT_REVALIDATION_COMPLETE' or
                clearance.get('collection_sha256') != collection_hash):
            raise RuntimeError('stale or incomplete cube-root GPU clearance')
    retries = output / 'thue_retries'
    raw_dir = output / 'gpu_batch_raw'
    retries.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    skip = set()
    certified_path = output / 'certified_n.txt'
    if certified_path.exists():
        skip = {int(x) for x in certified_path.read_text().split() if args.start <= int(x) <= args.end}
    counts = {'batches': 0, 'certified': 0, 'unresolved': 0, 'skipped': 0, 'global_evidence_skipped': 0}
    started = time.time()
    report_path = raw_dir / f'reports_device{args.device}.jsonl'
    status_path = output / f'gpu_worker_{args.device}_status.json'
    global_generation = None

    def refresh_global_skip():
        nonlocal global_generation
        global_generation = None
        if args.no_global_evidence or not args.global_evidence.is_file():
            return set()
        record = json.loads(args.global_evidence.read_text())
        if record.get('start', 1) > args.start or record.get('limit', 0) < args.end:
            raise RuntimeError('global evidence does not cover the scheduled range')
        global_skip = set()
        previous_end = 0
        for start, end in record['certified_intervals']:
            if not 1 <= start <= end or start <= previous_end:
                raise RuntimeError('invalid certified intervals in global evidence')
            previous_end = end
            if end < args.start:
                continue
            if start > args.end:
                break
            global_skip.update(range(max(start, args.start), min(end, args.end) + 1))
        global_generation = record.get('generation')
        return global_skip

    def report_status():
        state = {'device': args.device, 'range': [args.start, args.end], 'counts': counts,
                 'elapsed_seconds': round(time.time() - started, 1),
                 'script_sha256': script_hash, 'library_sha256': library_hash,
                 'numsplit': args.numsplit, 'split_limit': args.split_limit,
                 'gp_stack_size': args.gp_stack_size, 'gp_stack_max_size': args.gp_stack_max_size,
                 'global_evidence_generation': global_generation,
                 'no_invert': os.environ.get('NOINVERT') == '1',
                 'big_rank_seconds': int(os.environ.get('DESCENTBIGRANK', '0')),
                 'audit': args.audit}
        temporary = status_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(state) + '\n')
        os.replace(temporary, status_path)
        print(state, flush=True)

    report_status()
    batch_count = 0
    for first in range(args.start, args.end + 1, args.batch_size):
        if args.max_batches is not None and batch_count >= args.max_batches:
            break
        last = min(args.end, first + args.batch_size - 1)
        global_skip = refresh_global_skip()
        ns = []
        for n in range(first, last + 1):
            if n in global_skip:
                counts['global_evidence_skipped'] += 1
                counts['skipped'] += 1
                continue
            if n in skip:
                counts['skipped'] += 1
                continue
            directory = retries / f'{n // 10000:06d}'
            target = directory / f'{n}_{args.certificate_tag}.txt'
            if target.exists():
                if single_success(target.read_text(), n):
                    counts['skipped'] += 1
                    continue
                raise RuntimeError(f'invalid existing GPU certificate: {target}')
            ns.append(n)
        if not ns:
            report_status()
            continue
        batch_count += 1
        raw = raw_dir / f'{first}_{last}_device{args.device}_{time.time_ns()}.txt'
        log = raw.with_suffix('.log')
        temporary = raw.with_suffix('.tmp')
        errtmp = raw.with_suffix('.log.tmp')
        env = gp_environment(ns[0], ns[-1], numsplit=args.numsplit, nlist='[' + ','.join(map(str, ns)) + ']',
                             cube_limit=args.cube_limit)
        env['SPLITLIM'] = str(args.split_limit)
        env.update({'GPU_BATCH_SURVIVORS': '1', 'GPU_CPU_REFERENCE': '0',
                    'GPU_BATCH_AUDIT': '1' if args.audit else '0',
                    'GPU_BATCH_LIBRARY': str(library), 'GPU_DEVICE': str(args.device)})
        batch_started = time.time()
        timed_out = False
        try:
            with temporary.open('w') as stdout, errtmp.open('w') as stderr:
                result = subprocess.run([gp, '-s', str(args.gp_stack_size), '-q', str(script)], env=env, cwd=ROOT,
                                        stdout=stdout, stderr=stderr, timeout=args.batch_timeout * len(ns), check=False)
            returncode = result.returncode
        except subprocess.TimeoutExpired:
            returncode = None
            timed_out = True
        elapsed = time.time() - batch_started
        text = temporary.read_text()
        stderr_text = errtmp.read_text()
        os.replace(temporary, raw)
        os.replace(errtmp, log)
        grouped, unterminated = sections(text)
        if not set(grouped) <= set(ns):
            raise RuntimeError('GPU batch output contains an unscheduled n')
        clean = gp_stderr_is_clean(stderr_text)
        succeeded, failed = [], []
        published = {}
        for n in ns:
            section = grouped.get(n, '')
            verify_solutions(parse_solutions(section))
            ok = clean and single_success(section, n)
            if ok:
                directory = retries / f'{n // 10000:06d}'
                directory.mkdir(parents=True, exist_ok=True)
                target = directory / f'{n}_{args.certificate_tag}.txt'
                temporary_target = directory / f'{n}_{args.certificate_tag}.tmp'
                temporary_target.write_text(section)
                temporary_target.with_suffix('.log').write_text(stderr_text)
                os.replace(temporary_target, target)
                os.replace(temporary_target.with_suffix('.log'), target.with_suffix('.log'))
                published[str(n)] = {'source': str(target.relative_to(output)), 'sha256': sha256(target)}
                succeeded.append(n)
            else:
                failed.append(n)
        report = {'status': 'GPU_BATCH_COMPLETE' if not failed and not unterminated and not timed_out and returncode == 0 else 'GPU_BATCH_PARTIAL',
                  'device': args.device, 'ns': ns, 'certified_n': succeeded, 'unresolved_n': failed,
                  'script_sha256': script_hash, 'library_sha256': library_hash,
                  'source_solver': args.solver, 'source_script_sha256': source_script_hash,
                  'global_evidence_generation': global_generation,
                  'numsplit': args.numsplit, 'split_limit': args.split_limit,
                  'gp_stack_size': args.gp_stack_size, 'gp_stack_max_size': args.gp_stack_max_size,
                  'no_invert': os.environ.get('NOINVERT') == '1',
                  'big_rank_seconds': int(os.environ.get('DESCENTBIGRANK', '0')),
                  'raw_output': str(raw.relative_to(output)), 'raw_sha256': sha256(raw),
                  'process_returncode': returncode, 'timed_out': timed_out,
                  'unterminated_output': bool(unterminated), 'stderr_clean': clean,
                  'audit': args.audit, 'elapsed_seconds': round(elapsed, 3), 'per_n': published}
        with report_path.open('a') as handle:
            handle.write(json.dumps(report) + '\n')
        counts['batches'] += 1
        counts['certified'] += len(succeeded)
        counts['unresolved'] += len(failed)
        if sha256(script) != script_hash or sha256(library) != library_hash:
            raise RuntimeError('immutable GPU snapshot changed')
        report_status()


if __name__ == '__main__':
    main()
