#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from checkpoint_append_candidate import lookup_n
from collect_supplementary_evidence import inspect_source
from gp_common import verify_solutions


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': digest(path)}


def main():
    parser = argparse.ArgumentParser(description='Independently accept one early-prefix direct full proof')
    parser.add_argument('n', type=int)
    parser.add_argument('--version', type=int, default=6)
    args = parser.parse_args()
    manifests = {1: ('work/direct_balanced_solver_v1_manifest.json', 'work/direct_balanced_smoke_report_v1.json'),
                 2: ('work/compact_filtered_direct_v1_manifest.json', 'work/compact_filtered_direct_v1_smoke_report.json'),
                 3: ('work/compact_filtered_direct_v3_manifest.json', 'work/compact_filtered_direct_v3_smoke_report.json'),
                 4: ('work/compact_filtered_direct_v4_manifest.json', 'work/compact_filtered_direct_v4_smoke_report.json'),
                 5: ('work/compact_filtered_direct_v5_manifest.json', 'work/compact_filtered_direct_v5b_smoke_report.json'),
                 6: ('work/compact_filtered_direct_v6_manifest.json', 'work/compact_filtered_direct_v6_smoke_report.json'),
                 7: ('work/compact_filtered_direct_v7_manifest.json', 'work/compact_filtered_direct_v7_smoke_report.json'),
                 9: ('work/compact_filtered_direct_v9_inv_manifest.json', 'work/compact_filtered_direct_v9_inv_smoke_report.json'),
                 11: ('work/compact_filtered_direct_v11_hiprec_manifest.json', 'work/compact_filtered_direct_v11_hiprec_smoke_report.json')}
    assert args.version in manifests
    n = args.n
    report_path = ROOT / f'work/extension_12m_early_{n}_direct_v{args.version}.json'
    selection_path = ROOT / f'work/early_{n}_direct_v{args.version}_selection.json'
    manifest_path = ROOT / manifests[args.version][0]
    smoke_path = ROOT / manifests[args.version][1]
    output = ROOT / f'work/extension_12m_early_{n}_direct_v{args.version}_acceptance.json'
    assert not output.exists()
    report = json.loads(report_path.read_text())
    selection = json.loads(selection_path.read_text())
    smoke = json.loads(smoke_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    assert report['requested_n'] == report['complete_n'] == [n] and not report['unresolved_n']
    assert selection['n'] == n
    assert selection['solver'] == report['solver'] == manifest['solver']
    assert selection['precision'] == report['precision'] == 512
    assert selection['solver_sha256'] == report['solver_sha256'] == manifest['solver_sha256'] == digest(ROOT / report['solver'])
    item = report['results'][0]
    assert item['n'] == n and item['status'] == 'COMPLETE_CUBEROOT_PROOF'
    assert not item['reused_existing'] and not item['allow_inverted']
    proof = ROOT / item['proof']
    certificate = ROOT / item['certificate']
    assert digest(proof) == item['proof_sha256'] == item['certificate_sha256'] == digest(certificate)
    assert proof.read_bytes() == certificate.read_bytes()
    assert digest(proof.with_suffix('.log')) == item['log_sha256'] == digest(certificate.with_suffix('.log'))
    accepted, failed, solutions = inspect_source(certificate, n, n)
    assert not failed and len(accepted) == 1 and accepted[0]['n'] == n
    assert accepted[0]['sha256'] == item['proof_sha256'] and accepted[0]['log_sha256'] == item['log_sha256']
    assert solutions == {tuple(row) for row in item['solutions']}
    verify_solutions(solutions)
    for test in smoke['results']:
        assert test['status'] == 'COMPLETE_CUBEROOT_PROOF' and not test['reused_existing']
        test_proof = ROOT / test['proof']
        test_certificate = ROOT / test['certificate']
        assert test_proof.read_bytes() == test_certificate.read_bytes()
        assert test_proof.with_suffix('.log').read_bytes() == test_certificate.with_suffix('.log').read_bytes()
        good, bad, test_solutions = inspect_source(test_certificate, test['n'], test['n'])
        assert not bad and len(good) == 1
        assert test_solutions == {tuple(row) for row in test['solutions']}
        verify_solutions(test_solutions)
    assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
    evidence = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
    index = lookup_n(evidence, n)
    alternate = None
    if index is not None:
        assert index['log_present']
        assert evidence['contiguous_prefix'] >= n - evidence['start'] + 1
        if index['sha256'] != item['certificate_sha256']:
            adopted, failed, adopted_solutions = inspect_source(ROOT / index['source'], n, n)
            assert not failed and len(adopted) == 1 and adopted[0]['n'] == n
            assert adopted[0]['sha256'] == index['sha256']
            assert adopted[0]['log_sha256'] == index['log_sha256']
            verify_solutions(adopted_solutions)
            alternate = {'source': index['source'], 'sha256': index['sha256'],
                         'log_sha256': index['log_sha256'],
                         'solutions': [list(row) for row in sorted(adopted_solutions)]}
    result = {
        'status': 'EARLY_DIRECT_FULL_CHAIN_ACCEPTED_NOT_A_RANGE_CLASSIFICATION',
        'source_report': record(report_path), 'selection_report': record(selection_path),
        'smoke_report': record(smoke_path), 'solver_manifest': record(manifest_path),
        'n': n, 'certificate': item['certificate'], 'certificate_sha256': item['certificate_sha256'],
        'seconds': item['seconds'], 'seconds_kind': item.get('seconds_kind', 'FULL_PYTHON_DRIVER_WALL_TIME'),
        'precision': 512, 'solutions': item['solutions'],
        'evidence_generation': evidence['generation'], 'index_verified': index is not None,
        'index_alternate_source': alternate,
        'production_solver_changed': False, 'whole_range_classification': False,
    }
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
