#!/usr/bin/env python3
from pathlib import Path
import argparse
import fcntl
import json
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from checkpoint_append_candidate import lookup_n
from run_delta4_new_prime_square_batch import active_candidates


def process_alive(pid):
    result = subprocess.run(['ps', '-p', str(pid), '-o', 'stat='], text=True,
                            capture_output=True, check=False)
    state = result.stdout.strip()
    return bool(state) and not state.startswith('Z')


def paths_for(n, version):
    return (ROOT / f'work/extension_12m_early_{n}_direct_v{version}.json',
            ROOT / f'work/extension_12m_early_{n}_direct_v{version}_acceptance.json',
            ROOT / f'work/extension_12m_early_{n}_direct_v{version}_index_closure.json')


def finish_one(n, interval, version):
    report_path, acceptance_path, closure_path = paths_for(n, version)
    if not report_path.is_file():
        print('DIRECT_DRIVER_EXITED_WITHOUT_REPORT', n, flush=True)
        return False
    report = json.loads(report_path.read_text())
    if report['complete_n'] != [n]:
        print('DIRECT_PREFIX_PROOF_UNRESOLVED_NOT_A_CERTIFICATE', n,
              str(report_path.relative_to(ROOT)), flush=True)
        return False
    if not acceptance_path.exists():
        subprocess.run([sys.executable, '-u', 'experiments/accept_early_direct.py', str(n),
                        '--version', str(version)], cwd=ROOT, check=True)
    if not closure_path.exists():
        subprocess.run([sys.executable, '-u', 'experiments/close_early_direct_index.py', str(n),
                        '--version', str(version), '--interval', str(interval)], cwd=ROOT, check=True)
    return True


def main():
    parser = argparse.ArgumentParser(description='Single-instance continuous early-prefix proof, acceptance, and index closure')
    parser.add_argument('--adopt-pid', type=int)
    parser.add_argument('--adopt-n', type=int)
    parser.add_argument('--version', type=int, default=6)
    parser.add_argument('--interval', type=int, default=60)
    parser.add_argument('--timeout', type=int, default=10800)
    args = parser.parse_args()
    assert (args.adopt_pid is None) == (args.adopt_n is None)
    assert args.version > 0 and args.interval > 0 and args.timeout > 0
    lock_path = ROOT / 'work/early_direct_prefix_watch_v1.lock'
    with lock_path.open('a+') as lock_handle:
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('EARLY_PREFIX_WATCH_ALREADY_RUNNING', flush=True)
            return
        if args.adopt_pid is not None:
            selection = ROOT / f'work/early_{args.adopt_n}_direct_v{args.version}_selection.json'
            assert selection.is_file()
            if process_alive(args.adopt_pid):
                cmdline = Path(f'/proc/{args.adopt_pid}/cmdline').read_bytes()
                assert b'run_early_direct.py' in cmdline, (args.adopt_pid, cmdline)
                print('ADOPTING_EXISTING_PREFIX_DRIVER', args.adopt_pid, args.adopt_n, flush=True)
                while process_alive(args.adopt_pid):
                    time.sleep(args.interval)
            if not finish_one(args.adopt_n, args.interval, args.version):
                return
        while True:
            evidence = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
            assert not evidence['conflicts']
            if evidence['complete']:
                print('EXTENSION_RANGE_COMPLETE', flush=True)
                return
            n = evidence['start'] + evidence['contiguous_prefix']
            if lookup_n(evidence, n) is not None:
                time.sleep(args.interval)
                continue
            active = active_candidates({n})
            if active:
                print('PREFIX_GAP_ACTIVE_ELSEWHERE', n, active, flush=True)
                time.sleep(args.interval)
                continue
            report_path, _, _ = paths_for(n, args.version)
            if report_path.exists():
                existing = json.loads(report_path.read_text())
                if existing['complete_n'] != [n]:
                    from collect_supplementary_evidence import inspect_source
                    archive_dir = ROOT / f'work/extension_12m_gpu_retry/thue_retries/{n // 10000:06d}'
                    archived_ok = False
                    for candidate in sorted(archive_dir.glob(f'{n}_fullCuberoot*.txt')):
                        good, bad, _ = inspect_source(candidate, n, n)
                        if not bad and len(good) == 1:
                            archived_ok = True
                            break
                    if archived_ok:
                        print('WAITING_FOR_PEER_ARCHIVE_ADOPTION', n, flush=True)
                        time.sleep(args.interval)
                        continue
                    selection_path = ROOT / f'work/early_{n}_direct_v{args.version}_selection.json'
                    for stale_path in (report_path, selection_path):
                        if stale_path.exists():
                            stale_path.rename(stale_path.with_name(stale_path.stem + '_superseded.json'))
                    print('SUPERSEDED_STALE_UNRESOLVED_REPORT', n, flush=True)
                else:
                    print('RESUMING_COMPLETED_PREFIX_PROOF', n, 'VERSION', args.version, flush=True)
                    if not finish_one(n, args.interval, args.version):
                        return
                    continue
            print('STARTING_NEXT_PREFIX_PROOF', n, 'CERTIFIED', evidence['certified_n'],
                  'PREFIX', evidence['contiguous_prefix'], 'VERSION', args.version, flush=True)
            result = subprocess.run([sys.executable, '-u', 'experiments/run_early_direct.py',
                                     '--n', str(n), '--version', str(args.version),
                                     '--timeout', str(args.timeout)],
                                    cwd=ROOT, check=False)
            if result.returncode != 0:
                print('DIRECT_PREFIX_DRIVER_NONZERO_EXIT', n, result.returncode, flush=True)
                return
            latest = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
            if lookup_n(latest, n) is not None and not report_path.exists():
                print('PREFIX_GAP_CERTIFIED_BY_PEER', n, flush=True)
                continue
            if not report_path.exists():
                print('PREFIX_GAP_PEER_IN_FLIGHT_OR_NO_REPORT_RETRY', n, flush=True)
                time.sleep(args.interval)
                continue
            if not finish_one(n, args.interval, args.version):
                return


if __name__ == '__main__':
    main()
