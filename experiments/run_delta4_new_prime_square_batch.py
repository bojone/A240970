#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from checkpoint_append_candidate import lookup_many
from collect_supplementary_evidence import inspect_source
from gp_common import verify_solutions

SOLVER = ROOT / 'experiments/thue_crt_joint_descent_delta4_new_prime_square_v2.gp'
SOLVER_SHA256 = 'c9a0ef972393bedd11a31d9e6393005db16c60587a287b0bf21716ca6b71fa5d'
SCAN = ROOT / 'work/delta4_local_prefilter_new_families_v3.json'
AUDIT = ROOT / 'work/delta4_new_prime_square_audit_v1.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def active_candidates(candidates):
    active = {}
    if not candidates:
        return active
    for pid in os.listdir('/proc'):
        if not pid.isdigit():
            continue
        try:
            stat = Path(f'/proc/{pid}/stat').read_text()
            comm = stat[stat.find('(') + 1:stat.rfind(')')]
            state = stat[stat.rfind(')') + 2:].split()[0]
            if not comm.startswith('gp') or state in ('Z', 'T'):
                continue
            target = os.readlink(f'/proc/{pid}/fd/1')
        except (OSError, IndexError):
            continue
        name = Path(target).name
        batch = re.match(r'(\d+)_(\d+)_device\d+_\d+\.tmp$', name)
        if batch:
            for n in range(int(batch.group(1)), int(batch.group(2)) + 1):
                if n in candidates:
                    active[n] = target
            continue
        match = re.match(r'(\d+)_', name)
        if match and int(match.group(1)) in candidates:
            active[int(match.group(1))] = target
    return active


def select_numbers(per_family):
    scan = json.loads(SCAN.read_text())
    families = [scan['mod361_new_36_candidates'], scan['mod1369_new_72_candidates']]
    union = sorted(set().union(*map(set, families)))
    evidence = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
    rows = lookup_many(evidence, union)
    active = active_candidates(set(union))
    selected, certified, busy = [], [], []
    for family in families:
        count = 0
        for n in family:
            if count == per_family:
                break
            if n in selected:
                continue
            if rows[n] is not None:
                certified.append(n)
            elif n in active:
                busy.append(n)
            else:
                selected.append(n)
                count += 1
    return scan, evidence, selected, certified, busy, active


def main():
    parser = argparse.ArgumentParser(description='Select, reprove and accept new-prime-square candidates')
    parser.add_argument('--tag', required=True)
    parser.add_argument('--per-family', type=int, default=4)
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    assert re.fullmatch(r'[a-z0-9_]+', args.tag)
    assert args.per_family > 0 and args.workers > 0 and args.timeout > 0
    assert digest(SOLVER) == SOLVER_SHA256
    audit = json.loads(AUDIT.read_text())
    assert audit['status'] == 'NEW_DELTA4_PRIME_SQUARE_RESIDUE_FAMILIES_INDEPENDENTLY_VERIFIED'
    r361 = set(audit['families']['19']['new_obstruction_residues'])
    r1369 = set(audit['families']['37']['new_obstruction_residues'])
    scan, evidence, numbers, certified, busy, active = select_numbers(args.per_family)
    selection_path = ROOT / f'work/delta4_new_prime_square_{args.tag}_selection.json'
    report_path = ROOT / f'work/extension_12m_new_prime_square_{args.tag}.json'
    acceptance_path = ROOT / f'work/extension_12m_new_prime_square_{args.tag}_acceptance.json'
    for path in (selection_path, report_path, acceptance_path):
        assert not path.exists(), f'refusing to overwrite {path}'
    selection = {
        'status': 'NEW_PRIME_SQUARE_FULL_PROOF_BATCH_SELECTION_NOT_CERTIFICATES',
        'source_scan': str(SCAN.relative_to(ROOT)), 'source_scan_sha256': digest(SCAN),
        'evidence_generation': evidence['generation'], 'selected_n': numbers,
        'skipped_certified_n': certified, 'skipped_active_n': busy,
        'active_sources': active, 'gpu_batch_ranges_expanded': True,
        'whole_range_classification': False,
    }
    selection_path.write_text(json.dumps(selection, indent=2) + '\n')
    print(json.dumps({key: value for key, value in selection.items() if key != 'active_sources'}, indent=2), flush=True)
    if not numbers:
        acceptance = {'status': 'NO_ELIGIBLE_INACTIVE_CANDIDATES', 'selection': str(selection_path.relative_to(ROOT)),
                      'verified_complete_n': [], 'unresolved_n': [], 'whole_range_classification': False}
        acceptance_path.write_text(json.dumps(acceptance, indent=2) + '\n')
        print(json.dumps(acceptance, indent=2))
        return
    started = time.monotonic()
    subprocess.run([
        sys.executable, '-u', 'experiments/run_cuberoot_reproof.py', *map(str, numbers),
        '--workers', str(args.workers), '--timeout', str(args.timeout), '--solver', str(SOLVER),
        '--out', f'work/extension_12m_new_prime_square_runs/{args.tag}',
        '--archive-root', 'work/extension_12m_gpu_retry/thue_retries', '--report', str(report_path),
    ], cwd=ROOT, check=True)
    report = json.loads(report_path.read_text())
    assert set(report['requested_n']) == set(numbers)
    assert report['solver_sha256'] == SOLVER_SHA256
    rows, unresolved = {}, []
    for item in report['results']:
        n = item['n']
        if item['status'] != 'COMPLETE_CUBEROOT_PROOF':
            unresolved.append({'n': n, 'status': item['status'], 'proof': item['proof'],
                               'proof_sha256': item['proof_sha256']})
            continue
        proof, certificate = Path(item['proof']), Path(item['certificate'])
        assert not item['reused_existing']
        assert digest(proof) == item['proof_sha256']
        assert digest(certificate) == item['certificate_sha256'] == item['proof_sha256']
        assert certificate.read_bytes() == proof.read_bytes()
        assert digest(proof.with_suffix('.log')) == item['log_sha256']
        assert certificate.with_suffix('.log').read_bytes() == proof.with_suffix('.log').read_bytes()
        accepted, failed, file_solutions = inspect_source(certificate, n, n)
        assert not failed and len(accepted) == 1 and accepted[0]['n'] == n
        verify_solutions(file_solutions)
        assert file_solutions == {tuple(row) for row in item['solutions']}
        text = proof.read_text()
        markers = re.findall(rf'^DESCENT_JOINT_NEW_PRIME_SQUARE_EXCLUDED n={n} residue361=(\d+) residue1369=(\d+)$', text, re.M)
        assert all((int(a), int(b)) == (n % 361, n % 1369) for a, b in markers)
        applicable = []
        if n % 361 in r361:
            applicable.append(361)
        if n % 1369 in r1369:
            applicable.append(1369)
        assert applicable
        rows[n] = {
            'status': 'COMPLETE_FULL_CHAIN_PROOF', 'certificate': str(certificate),
            'certificate_sha256': item['certificate_sha256'], 'seconds': item['seconds'],
            'residue361': n % 361, 'residue1369': n % 1369,
            'applicable_new_obstruction_moduli': applicable,
            'guard_triggered': len(markers) == 1, 'guard_marker_count': len(markers),
            'solutions': item['solutions'],
        }
    acceptance = {
        'status': 'NEW_PRIME_SQUARE_BATCH_ACCEPTANCE_NOT_A_RANGE_CLASSIFICATION',
        'source_report': str(report_path.relative_to(ROOT)), 'source_report_sha256': digest(report_path),
        'selection_report': str(selection_path.relative_to(ROOT)), 'selection_report_sha256': digest(selection_path),
        'residue_audit': str(AUDIT.relative_to(ROOT)), 'residue_audit_sha256': digest(AUDIT),
        'solver': str(SOLVER.relative_to(ROOT)), 'solver_sha256': SOLVER_SHA256,
        'class_test': 'work/delta4_new_prime_square_class_test_v2.json',
        'smoke_report': 'work/delta4_new_prime_square_smoke_report_v2.json',
        'verified_complete_n': sorted(rows), 'guard_triggered_n': sorted(n for n, row in rows.items() if row['guard_triggered']),
        'unresolved_n': [row['n'] for row in unresolved], 'results': rows,
        'unresolved_details': unresolved,
        'verified_solutions': {str(n): rows[n]['solutions'] for n in sorted(rows)},
        'seconds_including_acceptance': time.monotonic() - started,
        'production_solver_changed': False, 'whole_range_classification': False,
    }
    acceptance_path.write_text(json.dumps(acceptance, indent=2) + '\n')
    print(json.dumps({'status': acceptance['status'], 'verified_complete_n': acceptance['verified_complete_n'],
                      'guard_triggered_n': acceptance['guard_triggered_n'], 'unresolved_n': acceptance['unresolved_n'],
                      'acceptance': str(acceptance_path.relative_to(ROOT))}, indent=2))


if __name__ == '__main__':
    main()
