#!/usr/bin/env python3
from pathlib import Path
import argparse
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from checkpoint_append_candidate import lookup_n
from run_delta4_new_prime_square_batch import active_candidates
from certify_targeted_n import digest


def main():
    parser = argparse.ArgumentParser(description='Run and independently accept the next complete direct Thue prefix proof')
    parser.add_argument('--n', type=int)
    parser.add_argument('--version', type=int, default=6)
    parser.add_argument('--timeout', type=int, default=10800)
    args = parser.parse_args()
    manifests = {1: 'work/direct_balanced_solver_v1_manifest.json',
                 2: 'work/compact_filtered_direct_v1_manifest.json',
                 3: 'work/compact_filtered_direct_v3_manifest.json',
                 4: 'work/compact_filtered_direct_v4_manifest.json',
                 5: 'work/compact_filtered_direct_v5_manifest.json',
                 6: 'work/compact_filtered_direct_v6_manifest.json',
                 7: 'work/compact_filtered_direct_v7_manifest.json',
                 9: 'work/compact_filtered_direct_v9_inv_manifest.json',
                 11: 'work/compact_filtered_direct_v11_hiprec_manifest.json'}
    assert args.version in manifests and args.timeout > 0
    evidence = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
    n = args.n or evidence['start'] + evidence['contiguous_prefix']
    if lookup_n(evidence, n) is not None:
        print('EARLY_DIRECT_ALREADY_IN_INDEX', n, flush=True)
        return
    if n in active_candidates({n}):
        print('EARLY_DIRECT_ACTIVE_ELSEWHERE', n, flush=True)
        return
    manifest = json.loads((ROOT / manifests[args.version]).read_text())
    solver = ROOT / manifest['solver']
    assert digest(solver) == manifest['solver_sha256']
    selection_path = ROOT / f'work/early_{n}_direct_v{args.version}_selection.json'
    report_path = ROOT / f'work/extension_12m_early_{n}_direct_v{args.version}.json'
    out = ROOT / f'work/extension_12m_early_{n}/direct_v{args.version}'
    for path in (selection_path, report_path, out):
        assert not path.exists(), f'refusing to overwrite {path}'
    selection = {
        'status': 'EARLY_DIRECT_FULL_REPROOF_SELECTION_NOT_CERTIFICATE', 'n': n,
        'evidence_generation': evidence['generation'], 'contiguous_prefix': evidence['contiguous_prefix'],
        'solver': str(solver.relative_to(ROOT)), 'solver_sha256': digest(solver),
        'precision': 512, 'timeout': args.timeout, 'whole_range_classification': False,
    }
    selection_path.write_text(json.dumps(selection, indent=2) + '\n')
    subprocess.run([
        sys.executable, '-u', 'experiments/run_cuberoot_reproof.py', str(n),
        '--workers', '1', '--timeout', str(args.timeout), '--precision', '512',
        '--solver', str(solver.relative_to(ROOT)), '--out', str(out.relative_to(ROOT)),
        '--archive-root', 'work/extension_12m_gpu_retry/thue_retries',
        '--report', str(report_path.relative_to(ROOT)),
    ], cwd=ROOT, check=True)
    report = json.loads(report_path.read_text())
    if report['complete_n'] != [n]:
        print(json.dumps({'status': 'DIRECT_PROOF_UNRESOLVED_NOT_A_CERTIFICATE', 'n': n,
                          'report': str(report_path.relative_to(ROOT))}, indent=2), flush=True)
        return
    subprocess.run([sys.executable, '-u', 'experiments/accept_early_direct.py', str(n),
                    '--version', str(args.version)], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
