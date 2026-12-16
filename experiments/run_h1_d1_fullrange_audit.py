#!/usr/bin/env python3
"""Resumable full-range unconditional audit of the H1 (D=A) and D1 (D=1, non-square n)
Thue branches, closing the two optional fast-pruning rules over the entire range.

Each worker keeps its own append-only certified/journal/log files open (no global I/O
lock) and processes integers in chunks to amortize GP startup. Any chunk timeout is
split into single integers for the slow queue; process groups are killed on timeout.

Multiple pools (e.g. one forward and one --reverse --tag top) can run concurrently on
the same branch: a shared completion bitmap is refreshed incrementally from append-only
certified*.txt byte offsets, so chunks already closed by another pool are skipped.

Usage:
  python3 experiments/run_h1_d1_fullrange_audit.py --branch D1 --start 100001 --end 12000000 --workers 112 --chunk-size 128
  python3 experiments/run_h1_d1_fullrange_audit.py --branch H1 --start 100001 --end 12000000 --workers 112 --chunk-size 64
  python3 experiments/run_h1_d1_fullrange_audit.py --branch H1 --start 100001 --end 12000000 --workers 64 --chunk-size 64 --reverse --tag top
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import queue
import re
import signal
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
GP = os.environ.get('GP_BIN', str((ROOT.parent / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta').resolve()))
SOLVER = ROOT / 'experiments/audit_h1_d1_fullrange.gp'
OK_RE = re.compile(r'^BRANCH_OK\s+(\d+)\b', re.M)
SOL_RE = re.compile(r'^SOLUTION\s+(\d+)\s+(\d+)\s+(\d+)\b', re.M)


def icbrt(n):
    r = round(n ** (1.0 / 3.0))
    while r ** 3 > n:
        r -= 1
    while (r + 1) ** 3 <= n:
        r += 1
    return r


def applicable(branch, n):
    if icbrt(n) ** 3 == n:
        return False
    if branch == 'D1' and round(n ** 0.5) ** 2 == n:
        return False
    return True


class SharedDone:
    def __init__(self, out_dir, limit=12000002):
        self.out_dir = out_dir
        self.bits = bytearray(limit)
        self.offsets = {}
        self.lock = threading.Lock()

    def mark_many(self, ns):
        lim = len(self.bits)
        with self.lock:
            for n in ns:
                if 0 <= n < lim:
                    self.bits[n] = 1

    def refresh(self):
        lim = len(self.bits)
        for p in self.out_dir.glob('certified*.txt'):
            try:
                sz = p.stat().st_size
            except OSError:
                continue
            off = self.offsets.get(p, 0)
            if sz <= off:
                continue
            try:
                with p.open('rb') as fh:
                    fh.seek(off)
                    data = fh.read(min(sz - off, 64 * 1024 * 1024))
            except OSError:
                continue
            last_nl = data.rfind(b'\n')
            if last_nl < 0:
                continue
            self.offsets[p] = off + last_nl + 1
            ns = [int(t) for t in data[:last_nl].split()]
            with self.lock:
                for n in ns:
                    if 0 <= n < lim:
                        self.bits[n] = 1

    def filter_pending(self, ns):
        bits = self.bits
        with self.lock:
            return [n for n in ns if not bits[n]]


class Driver:
    def __init__(self, args):
        self.args = args
        self.branch = args.branch
        self.tag = args.tag.strip()
        self.pfx = f'{self.tag}_' if self.tag else ''
        self.label = f'{self.branch}:{self.tag}' if self.tag else self.branch
        self.out = ROOT / f'work/branch_audit_{self.branch}'
        self.out.mkdir(parents=True, exist_ok=True)
        self.deferred_path = self.out / (f'deferred_{self.tag}.json' if self.tag else 'deferred.json')
        self.status_path = self.out / (f'status_{self.tag}.json' if self.tag else 'status.json')
        self.summary_path = self.out / (f'final_summary_{self.tag}.json' if self.tag else 'final_summary.json')
        self.lock = threading.Lock()
        self.certified = set()
        self.solutions = []
        self.deferred = set()
        self.started = time.monotonic()
        self.shared = SharedDone(self.out)
        self.load_state()
        self.resumed_count = len(self.certified)

    def load_state(self):
        for p in sorted(self.out.glob('certified*.txt')):
            if p.is_file():
                self.certified.update(int(x) for x in p.read_text().split() if x.strip())
        self.shared.mark_many(self.certified)
        print(f'[{self.label}] resumed with {len(self.certified)} already certified', flush=True)

    def run_gp(self, ns, timeout, log_fh):
        env = dict(os.environ,
                   NMIN=str(min(ns)), NMAX=str(max(ns)),
                   NLIST='[' + ','.join(map(str, ns)) + ']',
                   AUDIT_BRANCH=self.branch, CUBELIMIT='12000000',
                   NOINVERT='1', NOINVERTEDCUBEDESCENT='1',
                   NUMSPLIT='16', SPLITLIM='10000', NESELECT='4',
                   UNITCERTWORKERS='1', CLASSCERTWORKERS='1')
        proc = subprocess.Popen([GP, '-q', '-s', '64000000', str(SOLVER)],
                                cwd=ROOT, env=env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                start_new_session=True)
        try:
            out, _ = proc.communicate(timeout=timeout)
            text = out
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            out, _ = proc.communicate()
            text = out or ''
        log_fh.write(f'=== NLIST {ns[0]}..{ns[-1]} timeout={timeout} ===\n{text}\n')
        log_fh.flush()
        ok_ns = sorted({int(m.group(1)) for m in OK_RE.finditer(text)})
        sols = [(int(m.group(1)), int(m.group(2)), int(m.group(3))) for m in SOL_RE.finditer(text)]
        return ok_ns, sols

    def worker(self, wid, work_queue, slow_mode=False):
        timeout = self.args.slow_timeout if slow_mode else self.args.timeout
        with (self.out / f'worker_{self.pfx}{wid:03d}.log').open('a', buffering=1) as log_fh, \
             (self.out / f'certified_{self.pfx}w{wid:03d}.txt').open('a', buffering=1) as cert_fh, \
             (self.out / f'journal_{self.pfx}w{wid:03d}.jsonl').open('a', buffering=1) as jour_fh:
            while True:
                try:
                    if slow_mode:
                        ns = work_queue.get(timeout=2.0)
                    else:
                        ns = work_queue.get_nowait()
                except queue.Empty:
                    if slow_mode and not self.main_done.is_set():
                        continue
                    return
                try:
                    if not slow_mode and not self.args.no_shared_skip:
                        ns = self.shared.filter_pending(ns)
                        if not ns:
                            continue
                    ok_ns, sols = self.run_gp(ns, timeout, log_fh)
                    ok_set = set(ok_ns)
                    missing = [n for n in ns if n not in ok_set]
                    if ok_ns:
                        cert_fh.write(''.join(f'{n}\n' for n in ok_ns))
                        cert_fh.flush()
                        jour_fh.write(json.dumps({'ts': time.time(), 'ns': ok_ns, 'solutions': sols}) + '\n')
                        self.shared.mark_many(ok_ns)
                        for n, k, y in sols:
                            x = 2 * k + n - 1
                            assert n * x * (x * x + n * n - 1) == 8 * y ** 3, f'invalid solution {(n, k, y)}'
                        with self.lock:
                            self.certified.update(ok_ns)
                            self.deferred.difference_update(ok_ns)
                            if sols:
                                self.solutions.extend(sols)
                                print(f'[{self.label}] !!! SOLUTION FOUND {sols} !!!', flush=True)
                    if missing:
                        if slow_mode:
                            with self.lock:
                                self.deferred.update(missing)
                                (self.out / f'.deferred_{self.pfx}.tmp').write_text(json.dumps(sorted(self.deferred)))
                                os.replace(self.out / f'.deferred_{self.pfx}.tmp', self.deferred_path)
                        else:
                            for n in missing:
                                self.slow_queue.put([n])
                finally:
                    work_queue.task_done()

    def refresh_loop(self):
        while not self.stop_event.is_set():
            try:
                self.shared.refresh()
            except Exception:
                pass
            time.sleep(15)

    def status_loop(self, total_target):
        while not self.stop_event.is_set():
            time.sleep(60)
            with self.lock:
                c = len(self.certified)
                el = time.monotonic() - self.started
                rate = (c - self.resumed_count) / el if el > 0 else 0
                status = {
                    'branch': self.branch, 'tag': self.tag, 'certified': c, 'target': total_target,
                    'elapsed_seconds': round(el, 1), 'rate_per_sec': round(rate, 2),
                    'solutions_found': self.solutions, 'deferred': len(self.deferred),
                }
                self.status_path.write_text(json.dumps(status, indent=2))
                print(f'[{self.label}] {c}/{total_target} ({100*c/total_target:.2f}%) rate={rate:.1f}/s deferred={len(self.deferred)} sols={len(self.solutions)}', flush=True)

    def run(self):
        total_target = sum(1 for n in range(self.args.start, self.args.end + 1)
                           if applicable(self.branch, n))
        rng = range(self.args.end, self.args.start - 1, -1) if self.args.reverse \
            else range(self.args.start, self.args.end + 1)
        pending = [n for n in rng if applicable(self.branch, n) and n not in self.certified]
        work_queue = queue.Queue()
        for i in range(0, len(pending), self.args.chunk_size):
            work_queue.put(pending[i:i + self.args.chunk_size])
        self.slow_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.main_done = threading.Event()
        st = threading.Thread(target=self.status_loop, args=(total_target,), daemon=True)
        rf = threading.Thread(target=self.refresh_loop, daemon=True)
        st.start()
        rf.start()
        try:
            with ThreadPoolExecutor(max_workers=self.args.workers + self.args.slow_workers) as pool:
                futs = [pool.submit(self.worker, w, work_queue, False) for w in range(self.args.workers)]
                slow_futs = [pool.submit(self.worker, self.args.workers + w, self.slow_queue, True)
                             for w in range(self.args.slow_workers)]
                for f in futs:
                    f.result()
                self.main_done.set()
                self.slow_queue.join()
                self.stop_event.set()
                for f in slow_futs:
                    f.result()
        finally:
            self.main_done.set()
            self.stop_event.set()
        st.join(timeout=5)
        with self.lock:
            summary = {
                'status': 'BRANCH_AUDIT_DRIVER_FINISHED',
                'branch': self.branch, 'tag': self.tag, 'range': [self.args.start, self.args.end],
                'certified': len(self.certified), 'target': total_target,
                'solutions_found': self.solutions, 'deferred': sorted(self.deferred),
                'elapsed_seconds': round(time.monotonic() - self.started, 1),
            }
            self.summary_path.write_text(json.dumps(summary, indent=2) + '\n')
        print(f'[{self.label}] FINISHED certified={len(self.certified)}/{total_target} solutions={self.solutions} deferred={sorted(self.deferred)}', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--branch', choices=['D1', 'H1'], required=True)
    ap.add_argument('--start', type=int, default=100001)
    ap.add_argument('--end', type=int, default=12000000)
    ap.add_argument('--workers', type=int, default=96)
    ap.add_argument('--slow-workers', type=int, default=16)
    ap.add_argument('--chunk-size', type=int, default=128)
    ap.add_argument('--timeout', type=float, default=90)
    ap.add_argument('--slow-timeout', type=float, default=900)
    ap.add_argument('--reverse', action='store_true')
    ap.add_argument('--tag', type=str, default='')
    ap.add_argument('--no-shared-skip', action='store_true')
    Driver(ap.parse_args()).run()


if __name__ == '__main__':
    main()
