#!/usr/bin/env python3
from pathlib import Path
import argparse
import json

from certify_group import sections
from collect_supplementary_evidence import (ROOT, atomic_text, digest, inspect_source,
                                            validate_checkpoint)
from gp_common import verify_solutions

SOLVER = ROOT / 'experiments/thue_gpu_batch_v81.gp'
LIBRARY = ROOT / 'build/libgpu_batch_survivors.so'
EXPECTED_SOLVER_HASH = '98f6bdf89471a6f75df9898dea8be167edb19fa0e54bba36cec6853fbe2b8bdc'
EXPECTED_LIBRARY_HASH = '3047be23a68d185bb355c79865d68f54ffc1bd9e6743356d7310e3617e1fe438'


def read_rows(path):
    while True:
        before = path.stat()
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns):
            return rows


def main():
    parser = argparse.ArgumentParser(description='Recheck complete per-n proofs from GPU v81 reverse-scan batches')
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    output = (ROOT / args.out).resolve()
    output.relative_to(ROOT / 'work')
    if output.exists():
        raise FileExistsError(output)
    assert digest(SOLVER) == EXPECTED_SOLVER_HASH
    assert digest(LIBRARY) == EXPECTED_LIBRARY_HASH
    old_sources = {}
    previous_sha = None
    if args.previous:
        previous_path = (ROOT / args.previous).resolve()
        previous = json.loads(previous_path.read_text())
        assert previous['solver_sha256'] == EXPECTED_SOLVER_HASH
        previous_sha = digest(previous_path)
        old_sources = {row['source']: row['sha256'] for row in previous['accepted']}

    checks = []
    batches = []
    solutions = set()
    pending = set()
    for device in range(8):
        report_path = ROOT / f'work/forward_cuberoot_12m_c/gpu_batch_v80_raw_d{device}/reports.jsonl'
        if not report_path.is_file():
            continue
        rows = read_rows(report_path)
        for row in rows:
            assert row['status'] == 'GPU_V80_BATCH' and row['device'] == device
            assert row['solver_sha256'] == EXPECTED_SOLVER_HASH
            assert row['library_sha256'] == EXPECTED_LIBRARY_HASH
            assert row['stderr_clean'] is True
            raw = ROOT / row['raw_output']
            raw_log = raw.with_suffix('.log')
            assert digest(raw) == row['raw_sha256']
            grouped, unterminated = sections(raw.read_text())
            assert bool(unterminated) == row['unterminated_output']
            assert set(grouped) <= set(row['ns'])
            certified = sorted(row['certified_n'])
            assert set(certified) <= set(row['ns'])
            assert set(row['unresolved_n']) == set(row['ns']) - set(certified)
            pending.update(row['unresolved_n'])
            for n in certified:
                proof = ROOT / f'work/forward_cuberoot_12m_c/thue_retries/{n // 10000:06d}/{n}_fullgpubatchv81.txt'
                assert proof.read_text() == grouped[n]
                assert proof.with_suffix('.log').read_bytes() == raw_log.read_bytes()
                accepted, failed, proof_solutions = inspect_source(proof, n, n)
                assert not failed and len(accepted) == 1 and accepted[0]['n'] == n
                verify_solutions(proof_solutions)
                solutions.update(proof_solutions)
                rel = str(proof.relative_to(ROOT))
                checks.append({'n': n, 'source': rel, 'sha256': accepted[0]['sha256'],
                               'log_sha256': accepted[0]['log_sha256'], 'status': accepted[0]['status'],
                               'raw': row['raw_output'], 'raw_sha256': row['raw_sha256'],
                               'already_accepted': old_sources.get(rel) == accepted[0]['sha256']})
            batches.append({'device': device, 'raw': row['raw_output'], 'scheduled_n': len(row['ns']),
                            'certified_n': len(certified), 'unresolved_n': row['unresolved_n'],
                            'timed_out': row['timed_out'], 'batch_elapsed_seconds': row['elapsed_seconds']})
    assert len({row['source'] for row in checks}) == len(checks)
    for rel, sha in old_sources.items():
        assert (ROOT / rel).is_file() and digest(ROOT / rel) == sha
    checkpoint = validate_checkpoint(ROOT / 'work/extension_12m_evidence.json', check_source_files=False)
    report = {
        'status': 'GPU_V81_PRODUCTION_PROOFS_ACCEPTED',
        'previous': str(args.previous) if args.previous else None,
        'previous_sha256': previous_sha,
        'solver': str(SOLVER.relative_to(ROOT)),
        'solver_sha256': EXPECTED_SOLVER_HASH,
        'library_sha256': EXPECTED_LIBRARY_HASH,
        'batch_reports_checked': len(batches),
        'complete_proof_count': len(checks),
        'new_complete_proof_count': sum(not row['already_accepted'] for row in checks),
        'new_noncube_solution_rows': len([s for s in solutions if not _iscube(s[0])]),
        'new_good_n': sorted({s[0] for s in solutions if not _iscube(s[0])}),
        'unresolved_n_pending_cpu_fallback': len(pending),
        'batch_summaries': batches,
        'accepted': checks,
        'checkpoint_validation': checkpoint,
        'whole_range_classification': False,
    }
    atomic_text(output, json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'batch_reports_checked', 'complete_proof_count',
                                             'new_complete_proof_count', 'new_good_n',
                                             'unresolved_n_pending_cpu_fallback')}, indent=2))
    print('ACCEPTANCE_SHA256', digest(output))


def _iscube(n):
    if n <= 0:
        return False
    lo, hi = 1, 1 << ((n.bit_length() + 2) // 3 + 1)
    while lo <= hi:
        mid = (lo + hi) // 2
        c = mid * mid * mid
        if c == n:
            return True
        if c < n:
            lo = mid + 1
        else:
            hi = mid - 1
    return False


if __name__ == '__main__':
    main()
