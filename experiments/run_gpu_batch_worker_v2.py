#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from certify_group import sections
from gp_common import gp_environment, gp_stderr_is_clean, parse_solutions, single_success, verify_solutions

GP = ROOT.parent / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta'
SOLVER = ROOT / 'experiments/thue_gpu_batch_v81.gp'
GPU_LIB = ROOT / 'build/libgpu_batch_survivors.so'
SOLVER_SHA256 = None


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_global_skip(evidence_path, start, end):
    if not evidence_path.is_file():
        return set(), None
    record = json.loads(evidence_path.read_text())
    if record.get('conflicts'):
        raise RuntimeError('global evidence reports conflicts')
    skip = set()
    for a, b in record.get('certified_intervals', []):
        if b < start:
            continue
        if a > end:
            break
        skip.update(range(max(a, start), min(b, end) + 1))
    return skip, record.get('generation')


def archive_write_once(target, content):
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + f'.{os.getpid()}.{threading.get_ident()}.tmp')
    try:
        tmp.write_text(content)
        os.link(tmp, target)
    except FileExistsError:
        if target.read_text() != content:
            raise RuntimeError(f'conflicting certificate already exists: {target}')
    finally:
        tmp.unlink(missing_ok=True)


def run_batch(ns, device, per_n_timeout, thue_alarm, cube_limit, raw_dir):
    raw = raw_dir / f'{ns[0]}_{ns[-1]}_device{device}_{time.time_ns()}.txt'
    log = raw.with_suffix('.log')
    env = gp_environment(ns[0], ns[-1], numsplit=32, nlist='[' + ','.join(map(str, ns)) + ']',
                         cube_limit=cube_limit)
    env.update({'SPLITLIM': '10000', 'NESELECT': '1', 'COUNTONLY': '0', 'PROFILE': '0', 'DLIST': '0',
                'NOINVERT': '1', 'NOINVERTEDCUBEDESCENT': '1', 'DESCENTBIGRANK': '0',
                'GPU_BATCH_SURVIVORS': '1', 'GPU_CPU_REFERENCE': '0', 'GPU_BATCH_AUDIT': '0',
                'GPU_BATCH_LIBRARY': str(GPU_LIB), 'GPU_DEVICE': str(device),
                'CLASSCERTWORKERS': '2', 'UNITCERTWORKERS': '2',
                'THUEALARM': str(thue_alarm)})
    timeout = per_n_timeout * len(ns)
    started = time.time()
    timed_out = False
    returncode = None
    proc = subprocess.Popen([str(GP), '-s', '1000000000', '-q', str(SOLVER)], env=env, cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        out_bytes, err_bytes = proc.communicate(timeout=timeout)
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out_bytes, err_bytes = proc.communicate()
    raw.write_bytes(out_bytes)
    log.write_bytes(err_bytes)
    text = out_bytes.decode('utf-8', errors='replace')
    stderr_text = err_bytes.decode('utf-8', errors='replace')
    return text, stderr_text, raw, log, returncode, timed_out, time.time() - started


def main():
    global SOLVER_SHA256
    parser = argparse.ArgumentParser(description='GPU batch worker v2: reverse scan, per-n thue alarm, process-group timeout')
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--end', type=int, required=True)
    parser.add_argument('--device', type=int, required=True)
    parser.add_argument('--batch-size', type=int, default=16)
    parser.add_argument('--per-n-timeout', type=int, default=25)
    parser.add_argument('--thue-alarm', type=int, default=0)
    parser.add_argument('--cube-limit', type=int, default=12000000)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--max-batches', type=int)
    parser.add_argument('--audit', action='store_true')
    parser.add_argument('--out', type=Path, default=ROOT / 'work/forward_cuberoot_12m_c')
    parser.add_argument('--global-evidence', type=Path, default=ROOT / 'work/extension_12m_evidence.json')
    args = parser.parse_args()
    assert 1 <= args.start <= args.end <= args.cube_limit
    SOLVER_SHA256 = sha256(SOLVER)
    output = args.out.resolve()
    retries = output / 'thue_retries'
    cpu_archive = ROOT / 'work/extension_12m_gpu_retry/thue_retries'
    raw_dir = output / f'gpu_batch_v80_raw_d{args.device}'
    raw_dir.mkdir(parents=True, exist_ok=True)
    report_path = raw_dir / 'reports.jsonl'
    status_path = output / f'gpu_v80_worker_{args.device}_status.json'
    counts = {'batches': 0, 'certified': 0, 'unresolved': 0, 'skipped': 0}
    started = time.time()
    batches = []
    if args.reverse:
        last = args.end
        while last >= args.start:
            first = max(args.start, last - args.batch_size + 1)
            batches.append((first, last))
            last = first - 1
    else:
        for first in range(args.start, args.end + 1, args.batch_size):
            batches.append((first, min(args.end, first + args.batch_size - 1)))

    for first, last in batches:
        if args.max_batches is not None and counts['batches'] >= args.max_batches:
            break
        global_skip, generation = load_global_skip(args.global_evidence, args.start, args.end)
        ns = []
        for n in range(first, last + 1):
            target = retries / f'{n // 10000:06d}' / f'{n}_fullgpubatchv81.txt'
            cube_target = retries / f'{n // 10000:06d}' / f'{n}_fullCuberoot.txt'
            cpu_target = cpu_archive / f'{n // 10000:06d}' / f'{n}_fullCuberoot.txt'
            if n in global_skip or target.exists() or cube_target.exists() or cpu_target.exists():
                counts['skipped'] += 1
                continue
            ns.append(n)
        if not ns:
            continue
        text, stderr_text, raw, log, returncode, timed_out, elapsed = run_batch(
            ns, args.device, args.per_n_timeout, args.thue_alarm, args.cube_limit, raw_dir)
        grouped, unterminated = sections(text)
        if not set(grouped) <= set(ns):
            raise RuntimeError('GPU batch output contains an unscheduled n')
        clean = gp_stderr_is_clean(stderr_text)
        succeeded, failed = [], []
        for n in ns:
            section = grouped.get(n, '')
            verify_solutions(parse_solutions(section))
            ok = (clean and single_success(section, n)
                  and not any(m in section for m in ('THUE_ERROR ', 'N_ERROR ', 'SEARCH_UNRESOLVED ',
                                                     'DESCENT_DIVISOR_EXCLUDED', 'DESCENT_GCD_EXCLUDED')))
            if ok:
                target = retries / f'{n // 10000:06d}' / f'{n}_fullgpubatchv81.txt'
                archive_write_once(target, section)
                archive_write_once(target.with_suffix('.log'), stderr_text)
                succeeded.append(n)
            else:
                failed.append(n)
        counts['batches'] += 1
        counts['certified'] += len(succeeded)
        counts['unresolved'] += len(failed)
        report = {'status': 'GPU_V80_BATCH', 'device': args.device, 'ns': ns,
                  'certified_n': succeeded, 'unresolved_n': failed,
                  'solver_sha256': SOLVER_SHA256, 'library_sha256': sha256(GPU_LIB),
                  'global_evidence_generation': generation, 'timed_out': timed_out,
                  'process_returncode': returncode, 'stderr_clean': clean,
                  'unterminated_output': bool(unterminated), 'elapsed_seconds': round(elapsed, 3),
                  'raw_output': str(raw.relative_to(ROOT)), 'raw_sha256': sha256(raw)}
        with report_path.open('a') as handle:
            handle.write(json.dumps(report) + '\n')
        state = {'device': args.device, 'range': [args.start, args.end], 'reverse': args.reverse,
                 'counts': counts, 'elapsed_seconds': round(time.time() - started, 1),
                 'solver_sha256': SOLVER_SHA256}
        status_path.write_text(json.dumps(state) + '\n')
    print(json.dumps({'status': 'GPU_V80_WORKER_FINISHED', 'device': args.device, 'counts': counts,
                      'elapsed_seconds': round(time.time() - started, 1)}), flush=True)


if __name__ == '__main__':
    main()
