#!/usr/bin/env python3
from pathlib import Path
import argparse
import fcntl
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from gp_common import gp_stderr_is_clean, parse_solutions, single_success, verify_solutions
from run_cuberoot_reproof import reprove
from run_delta4_new_prime_square_batch import active_candidates

GP = ROOT.parent / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta'
CHUNK_SOLVER = ROOT / 'experiments/thue_v82_chunk_runner.gp'
FALLBACK_SOLVER = ROOT / 'experiments/thue_compact_filtered_direct_v9_inv.gp'
ARCHIVE = ROOT / 'work/extension_12m_gpu_retry/thue_retries'
EVIDENCE = ROOT / 'work/extension_12m_evidence.json'
SECTION_RE = re.compile(r'^BEGIN_N (\d+)\n(.*?)^END_N \1\s*$', re.M | re.S)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def uncertified_intervals(start, end):
    evidence = json.loads(EVIDENCE.read_text())
    assert not evidence['conflicts']
    gaps = []
    cursor = start
    for a, b in evidence['certified_intervals']:
        if b < start:
            continue
        if a > end:
            break
        if a > cursor:
            gaps.append((cursor, min(a - 1, end)))
        cursor = max(cursor, b + 1)
        if cursor > end:
            break
    if cursor <= end:
        gaps.append((cursor, end))
    return gaps, evidence['complete']


def archive_certificate(n, text, stderr_text, require_chunk_finished):
    solutions = parse_solutions(text)
    verify_solutions(solutions)
    if not (gp_stderr_is_clean(stderr_text) and single_success(text, n)
            and (not require_chunk_finished or text.splitlines().count(f'CHUNK_FINISHED {n} {n}') == 1)
            and not any(m in text for m in ('THUE_ERROR ', 'N_ERROR ', 'SEARCH_UNRESOLVED ',
                                            'DESCENT_DIVISOR_EXCLUDED', 'DESCENT_GCD_EXCLUDED'))):
        return False
    target = ARCHIVE / f'{n // 10000:06d}' / f'{n}_fullCuberoot.txt'
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return True
    for suffix, content in (('.log', stderr_text), ('.txt', text)):
        dst = target.with_suffix(suffix)
        tmp = dst.with_suffix(suffix + f'.{os.getpid()}.{threading.get_ident()}.tmp')
        try:
            tmp.write_text(content)
            os.link(tmp, dst)
        except FileExistsError:
            if dst.read_text() != content:
                raise
        finally:
            tmp.unlink(missing_ok=True)
    jdir = Path(os.environ.get('JOURNAL_DIR', str(ROOT / 'work/journals_100m')))
    jdir.mkdir(parents=True, exist_ok=True)
    status_line = next((ln for ln in text.splitlines() if ln.startswith(f'SEARCH_OK {n} ')), f'SEARCH_OK {n}')
    jrec = {'n': n, 'source': str(target.relative_to(ROOT)), 'sha256': digest(target),
            'log_sha256': digest(target.with_suffix('.log')), 'status': status_line}
    with (jdir / f'journal_{os.getpid()}.jsonl').open('a') as jout:
        jout.write(json.dumps(jrec) + '\n')
    return True


def fallback_one(n, fallback_timeout, run_root):
    record = reprove(n, run_root / 'v3_fallback', fallback_timeout, ARCHIVE, FALLBACK_SOLVER, precision=512)
    return {'n': n, 'stage': 'v3' if 'certificate' in record else 'deferred',
            'seconds': round(record['seconds'], 3)}


def process_chunk(ns, per_n_timeout, fallback_timeout, run_root):
    env = os.environ.copy()
    env.update({'NMIN': str(ns[0]), 'NMAX': str(ns[-1]),
                'NLIST': '[' + ','.join(map(str, ns)) + ']', 'CUBELIMIT': os.environ.get('CUBELIMIT', '100000000'),
                'NESELECT': '1', 'COUNTONLY': '0', 'NUMSPLIT': '32', 'SPLITLIM': '10000',
                'PROFILE': '0', 'DLIST': '0', 'NOINVERT': '1', 'NOINVERTEDCUBEDESCENT': '1',
                'DESCENTBIGRANK': '0', 'CLASSCERTWORKERS': '2', 'UNITCERTWORKERS': '2'})
    shard_dir = run_root / f'{ns[0] // 10000:06d}'
    shard_dir.mkdir(parents=True, exist_ok=True)
    proof = shard_dir / f'{ns[0]}_{ns[-1]}_{os.getpid()}_{threading.get_ident()}_v80chunk.txt'
    log = proof.with_suffix('.log')
    timeout = per_n_timeout * len(ns)
    try:
        with proof.open('w') as out, log.open('w') as err:
            subprocess.run([str(GP), '-s', '512000000', '-q', '-D', 'realprecision=128', str(CHUNK_SOLVER)], env=env, cwd=ROOT,
                           stdout=out, stderr=err, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        pass
    text = proof.read_text()
    stderr_text = log.read_text()
    clean_err = gp_stderr_is_clean(stderr_text)
    sections = {int(m.group(1)): m.group(0) for m in SECTION_RE.finditer(text)}
    results = []
    for n in ns:
        section = sections.get(n)
        if clean_err and section and archive_certificate(n, section, stderr_text, require_chunk_finished=False):
            results.append({'n': n, 'stage': 'v76'})
        else:
            results.append(fallback_one(n, fallback_timeout, run_root))
    return results


def main():
    parser = argparse.ArgumentParser(description='Cooperative chunked v76 + v3 fallback CPU segment driver')
    parser.add_argument('--start', type=int, default=11500001)
    parser.add_argument('--end', type=int, default=12000000)
    parser.add_argument('--workers', type=int, default=48)
    parser.add_argument('--chunk-size', type=int, default=16)
    parser.add_argument('--main-timeout', type=int, default=25, help='Per-n budget inside a Stage-1 chunk')
    parser.add_argument('--fallback-timeout', type=int, default=240)
    parser.add_argument('--refresh', type=int, default=120)
    parser.add_argument('--tag', default='100m_a')
    parser.add_argument('--journal-dir', type=Path, default=ROOT / 'work/journals_100m')
    parser.add_argument('--avoid-gpu', action='store_true')
    args = parser.parse_args()
    assert args.workers > 0 and args.chunk_size > 0 and args.main_timeout > 0 and args.fallback_timeout > 0
    assert args.tag.replace('_', '').isalnum()
    manifest = json.loads((ROOT / 'work/compact_filtered_direct_v9_inv_manifest.json').read_text())
    assert digest(FALLBACK_SOLVER) == manifest['solver_sha256']
    assert digest(CHUNK_SOLVER) == 'e58fdea4b38c1e5adfda158a78b5e4d63320ba1f870e87e79afd5e3f4c99b130'
    run_root = ROOT / f'work/fast_segment_{args.tag}_runs'
    run_root.mkdir(parents=True, exist_ok=True)
    lock_path = ROOT / f'work/fast_segment_{args.tag}.lock'
    status_path = ROOT / f'work/fast_segment_{args.tag}_status.json'
    with lock_path.open('a+') as lock_handle:
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('FAST_SEGMENT_ALREADY_RUNNING', args.tag, flush=True)
            return
        counts = {'v76': 0, 'v3': 0, 'deferred': 0}
        deferred = set()
        scheduled = set()
        tasks = queue.Queue()
        queued_n = 0
        stop_flag = threading.Event()
        lock = threading.Lock()
        started = time.monotonic()

        def refill():
            nonlocal queued_n
            gaps, complete = uncertified_intervals(args.start, args.end)
            if complete:
                stop_flag.set()
                return
            candidates = []
            for a, b in gaps:
                for n in range(a, b + 1):
                    if n not in scheduled:
                        candidates.append(n)
            active = active_candidates(set(candidates)) if args.avoid_gpu else {}
            chunk = []
            added = 0
            for n in candidates:
                if n in active:
                    continue
                scheduled.add(n)
                chunk.append(n)
                added += 1
                if len(chunk) == args.chunk_size:
                    tasks.put(tuple(chunk))
                    queued_n += len(chunk)
                    chunk = []
            if chunk:
                tasks.put(tuple(chunk))
                queued_n += len(chunk)
            print(json.dumps({'status': 'FAST_SEGMENT_REFILL', 'tag': args.tag, 'gaps': len(gaps),
                              'added': added, 'queued_n': queued_n,
                              'counts': counts}, ensure_ascii=False), flush=True)

        def worker():
            nonlocal queued_n
            while not stop_flag.is_set():
                try:
                    chunk = tasks.get(timeout=5)
                except queue.Empty:
                    if stop_flag.is_set():
                        return
                    time.sleep(1)
                    continue
                todo = [n for n in chunk
                        if not (ARCHIVE / f'{n // 10000:06d}' / f'{n}_fullCuberoot.txt').exists()]
                results = process_chunk(todo, args.main_timeout, args.fallback_timeout, run_root) if todo else []
                with lock:
                    queued_n -= len(chunk)
                    for result in results:
                        counts[result['stage']] += 1
                        if result['stage'] == 'deferred':
                            deferred.add(result['n'])
                    state = {'status': 'FAST_SEGMENT_PROGRESS_NOT_A_CERTIFICATE', 'tag': args.tag,
                             'range': [args.start, args.end], 'counts': counts,
                             'deferred_n': sorted(deferred),
                             'remaining_queue': max(0, queued_n),
                             'elapsed_seconds': round(time.monotonic() - started, 1)}
                    status_path.write_text(json.dumps(state, indent=2) + '\n')
                for result in results:
                    if result['stage'] != 'v76':
                        print(json.dumps(result, ensure_ascii=False), flush=True)
                tasks.task_done()

        refill()
        threads = [threading.Thread(target=worker, daemon=True) for _ in range(args.workers)]
        for t in threads:
            t.start()
        while not stop_flag.is_set():
            time.sleep(args.refresh)
            with lock:
                low = queued_n < args.workers * args.chunk_size * 2
            if low:
                refill()
        for t in threads:
            t.join(timeout=600)
        print(json.dumps({'status': 'FAST_SEGMENT_FINISHED', 'tag': args.tag, 'counts': counts,
                          'deferred_n': sorted(deferred)}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
