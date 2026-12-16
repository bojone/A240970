#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import collections
import gzip
import hashlib
import json
import math
import os
import tarfile
from functools import lru_cache

from audit_archive import read_tsv_gzip
from audit_history import audit_group_sources, source_with_hash
from collect_results import retry_files
from gp_common import ROOT, gp_log_is_clean, parse_solutions, single_success, successful_output, verify_solutions
from audit_mordell_integral import validate_mordell_integral_tables
from audit_lut_mutable import validate_incident as validate_lut_mutable_incident
from verify_results import validate_cube_proof


def validate_timing(text):
    assert 'status: COMPLETE' in text.splitlines()
    fields = dict(line.split('=', 1) for line in text.splitlines() if '=' in line)
    try:
        start = datetime.fromisoformat(fields['start_utc'].replace('Z', '+00:00'))
        end = datetime.fromisoformat(fields['end_utc'].replace('Z', '+00:00'))
        total = float(fields['total_seconds'])
    except (KeyError, ValueError) as error:
        raise AssertionError('missing or invalid completion timing') from error
    assert start.utcoffset() is not None and end.utcoffset() is not None
    assert start.utcoffset().total_seconds() == 0 and end.utcoffset().total_seconds() == 0
    elapsed = (end - start).total_seconds()
    assert total >= 0 and abs(total - elapsed) <= 0.001
    return total


def read_ns(path):
    return {int(x) for x in path.read_text().split()} if path.exists() else set()


def validate_group_certificate():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'group_large_d989806.json').read_text())
    assert report['status'] == 'GROUP_CERTIFIED'
    assert report['d'] == 989806 and report['ms'] == [1, 2]
    assert report['ns'] == [989806, 7918448]
    assert report['certified_n'] == report['ns'] and not report['unresolved_n']
    assert report['process_returncode'] == 0 and not report['timed_out']
    assert not report['unterminated_output']
    raw = certificates / 'group_large_d989806.txt'
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == report['raw_sha256']
    source_with_hash(report['script'], report['script_sha256'])
    for n in report['ns']:
        info = report['per_n'][str(n)]
        path = certificates / f'group_large_d989806_{n}.txt'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == info['sha256']
        assert single_success(path.read_text(), n), n
    return {
        'status': report['status'], 'certified_n': report['certified_n'],
        'elapsed_seconds': report['elapsed_seconds'],
        'script_sha256': report['script_sha256'],
    }


def validate_solver_change():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'solver_change.json').read_text())
    assert record['status'] == 'OPTIMIZED_SOLVER_RESUMED'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [
        ('original_solver', 'original_sha256'),
        ('optimized_solver', 'optimized_sha256'),
        ('initial_solver_n_file', 'initial_solver_n_sha256'),
        ('initial_scheduler_log', 'initial_scheduler_sha256'),
    ]:
        path = ROOT / record[path_key]
        assert path.is_file(), path
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    initial = read_ns(ROOT / record['initial_solver_n_file'])
    assert len(initial) == record['initial_certified_n']
    assert all(1 <= n <= 10000000 for n in initial)
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    initial_log = (ROOT / record['initial_scheduler_log']).read_text()
    assert 'CUBIC_CASES_VERIFIED 142' in initial_log
    assert 'initial_certified=0 todo=10000000' in initial_log
    validation = record['validation']
    assert validation['first_1000_solutions_and_branches_equal'] is True
    assert validation['consecutive_range'] == [200001, 200256]
    assert validation['consecutive_checked_n'] >= 256
    assert validation['all_known_noncube_n'] >= 21
    assert validation['all_known_noncube_solutions'] >= 24
    assert validation['balanced_fallback_cases'] == [74561, 92592, 92626]
    assert validation['hard_case_n'] == 989806
    assert validation['hard_case_solutions_and_branches_equal'] is True
    return {
        'status': record['status'], 'switched_utc': record['switched_utc'],
        'initial_certified_n': len(initial), 'initial_continuous_prefix': prefix,
        'original_sha256': record['original_sha256'],
        'optimized_sha256': record['optimized_sha256'],
    }


def validate_descent_change():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'descent_scheduler_change.json').read_text())
    assert record['status'] == 'DESCENT_FALLBACK_RESUMED'
    resumed = datetime.fromisoformat(record['resumed_utc'])
    assert resumed.utcoffset() is not None and resumed.utcoffset().total_seconds() == 0
    for solver_key, hash_key in [('ordinary_solver', 'ordinary_sha256'), ('descent_solver', 'descent_sha256')]:
        path = ROOT / record[solver_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key]
    initial_path = ROOT / record['initial_n_file']
    assert hashlib.sha256(initial_path.read_bytes()).hexdigest() == record['initial_n_sha256']
    initial = read_ns(initial_path)
    assert len(initial) == record['initial_certified_n'] == record['collection']['certified_n']
    assert not record['collection']['conflicts']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    old_log = ROOT / record['old_scheduler_log']
    assert hashlib.sha256(old_log.read_bytes()).hexdigest() == record['old_scheduler_log_sha256']
    assert record['validation']['descent_ok'] >= 1 and record['validation']['complete'] is True
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'descent_sha256': record['descent_sha256']}


def validate_coprime_change():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'coprime_scheduler_change.json').read_text())
    assert record['status'] == 'COPRIME_DESCENT_RESUMED'
    resumed = datetime.fromisoformat(record['resumed_utc'])
    assert resumed.utcoffset() is not None and resumed.utcoffset().total_seconds() == 0
    initial_path = ROOT / record['initial_n_file']
    assert hashlib.sha256(initial_path.read_bytes()).hexdigest() == record['initial_n_sha256']
    initial = read_ns(initial_path)
    assert len(initial) == record['initial_certified_n'] == record['collection']['certified_n']
    assert not record['collection']['conflicts']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    for solver_key, hash_key in [('ordinary_solver', 'ordinary_sha256'),
                                 ('descent_solver', 'descent_sha256'),
                                 ('descent_v2_solver', 'descent_v2_sha256'),
                                 ('scheduler', 'scheduler_sha256')]:
        path = ROOT / record[solver_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key]
    for name, expected in record['historical_solvers'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    recovery = record['recovery']
    assert recovery['incremental'] and recovery['full_final_audit_retained']
    assert recovery['shard_size'] == 10000
    old_log = ROOT / recovery['old_scheduler_log']
    assert hashlib.sha256(old_log.read_bytes()).hexdigest() == recovery['old_scheduler_log_sha256']
    current = record['current_scheduler']
    assert current['workers'] == 288 and current['status'] in {'RUNNING', 'COMPLETED'}
    assert current['shard_size'] == 10000 and current['descent_sha256'] == record['descent_sha256']
    current_log = (ROOT / current['log']).read_text()
    assert 'workers=288 shard_size=10000' in current_log
    assert f"sha256={current['descent_sha256']}" in current_log
    validation = record['validation']
    regression = ROOT / validation['regression_log']
    assert hashlib.sha256(regression.read_bytes()).hexdigest() == validation['regression_log_sha256']
    assert validation['status'] == 'ALL_PARI_REGRESSIONS_PASSED'
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in regression.read_text()
    assert validation['actual_solution_cases'] == 42 and validation['incremental_resume_test']
    assert validation['actual_integer_classes'] == 34 and validation['actual_c_gt1'] == 6
    assert validation['actual_noninteger_c'] == 1
    assert validation['extra_residue_filter_deployed'] is False
    cfix = record['cfix']
    assert cfix['quarantined_n'] == 1871 and cfix['old_solver_rejected_by_regression']
    actual = ROOT / validation['actual_output']
    assert hashlib.sha256(actual.read_bytes()).hexdigest() == validation['actual_output_sha256']
    assert len([line for line in actual.read_text().splitlines() if line.startswith('ACTUAL ')]) == 42
    assert len([line for line in actual.read_text().splitlines() if line.startswith('ACTUAL_CLASS ')]) == 34
    proof = record['production_proof_1195751']
    raw = ROOT / proof['raw_output']
    assert proof['good'] is False and proof['gp_ms'] == 16577
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == proof['raw_sha256']
    assert single_success(raw.read_text(), 1195751) and not parse_solutions(raw.read_text())
    benchmark = record['benchmark_1201393']
    raw = ROOT / benchmark['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == benchmark['raw_sha256']
    assert single_success(raw.read_text(), 1201393)
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'descent_sha256': record['descent_sha256'],
            'actual_solution_cases': 42, 'shard_size': recovery['shard_size']}


def validate_cfix_revalidation():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'cfix_revalidation.json').read_text())
    assert report['status'] == 'CFIX_REVALIDATION_OK' and report['quarantined_n'] == 1871
    ns = read_ns(certificates / 'cfix_quarantine_n.txt')
    assert len(ns) == 1871 and hashlib.sha256((certificates / 'cfix_quarantine_n.txt').read_bytes()).hexdigest() == report['quarantine_sha256']
    sources = certificates / 'cfix_revalidation_sources.tsv'
    assert hashlib.sha256(sources.read_bytes()).hexdigest() == report['sources_sha256']
    lines = sources.read_text().splitlines()
    assert lines[0] == 'n\tordinary_success\tordinary_path\tordinary_sha256\tbalanced_success\tbalanced_path\tbalanced_sha256\tcorrected_success\tcorrected_path\tcorrected_sha256'
    seen = set()
    for line in lines[1:]:
        n, ordinary, ordinary_path, ordinary_hash, balanced, balanced_path, balanced_hash, corrected, corrected_path, corrected_hash = line.split('\t')
        n = int(n)
        assert n in ns and n not in seen
        seen.add(n)
        assert ordinary == 'True' or balanced == 'True' or corrected == 'True'
        for flag, name, expected in [(ordinary, ordinary_path, ordinary_hash), (balanced, balanced_path, balanced_hash)]:
            path = ROOT / name
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
            assert single_success(path.read_text(), n) == (flag == 'True')
        if corrected == 'True':
            path = ROOT / corrected_path
            assert hashlib.sha256(path.read_bytes()).hexdigest() == corrected_hash
            assert single_success(path.read_text(), n)
        else:
            assert corrected == 'False' and not corrected_path and not corrected_hash
    assert seen == ns
    assert report['ordinary_success_n'] + report['balanced_success_n'] - report['both_success_n'] + report['corrected_supplement_n'] == 1871
    for n, item in report['key_corrected_proofs'].items():
        path = ROOT / item['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        assert single_success(path.read_text(), int(n)) and not parse_solutions(path.read_text())
    for item in report['strengthened_actual_outputs'].values():
        path = ROOT / item['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        text = path.read_text()
        assert len([line for line in text.splitlines() if line.startswith('ACTUAL ')]) == 42
        assert len([line for line in text.splitlines() if line.startswith('ACTUAL_CLASS ')]) == 34
    old_log = ROOT / report['old_solver_rejection_log']
    assert hashlib.sha256(old_log.read_bytes()).hexdigest() == report['old_solver_rejection_sha256']
    assert '[3, 3, 37, 27]' in old_log.read_text()
    return {'status': report['status'], 'quarantined_n': len(seen),
            'ordinary_success_n': report['ordinary_success_n'],
            'balanced_success_n': report['balanced_success_n'],
            'trusted_continuous_prefix': report['trusted_continuous_prefix']}


def validate_descent_certificate():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'descent_896001.json').read_text())
    assert record['status'] == 'N_CERTIFIED' and record['n'] == 896001 and record['good'] is False
    raw = ROOT / record['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == record['raw_sha256']
    assert single_success(raw.read_text(), 896001)
    solver = ROOT / record['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == record['solver_sha256']
    audit = ROOT / record['descent_audit']
    assert hashlib.sha256(audit.read_bytes()).hexdigest() == record['descent_audit_sha256']
    descent_audit = json.loads(audit.read_text())
    assert descent_audit['status'] == 'CUBE_DESCENT_GENERIC_PROOF_OK'
    assert descent_audit['n'] == 896001 and not descent_audit['unresolved']
    assert descent_audit['source_sha256'] == record['solver_sha256']
    assert sum(branch['case_count'] for branch in descent_audit['branches'].values()) == 184
    assert all(curve['rank'][0] == 0 and curve['rank'][1] == 0
               for curve in descent_audit['curves'].values())
    cfix = record['cfix_revalidation']
    corrected = ROOT / cfix['raw_output']
    assert hashlib.sha256(corrected.read_bytes()).hexdigest() == cfix['raw_sha256']
    assert single_success(corrected.read_text(), 896001) and not parse_solutions(corrected.read_text())
    corrected_solver = ROOT / cfix['solver']
    assert hashlib.sha256(corrected_solver.read_bytes()).hexdigest() == cfix['solver_sha256']
    return {'n': 896001, 'good': False, 'elapsed_ms': record['elapsed_ms'],
            'descent_cases': 184, 'cfix_revalidated': True}


def validate_descent_v2():
    certificates = ROOT / 'certificates'
    reserve = json.loads((certificates / 'descent_v2_audit.json').read_text())
    assert reserve['status'] == 'DESCENT_V2_RESERVE_VERIFIED'
    assert reserve['actual_solution_cases'] == 43 and reserve['actual_integer_classes'] == 35
    assert reserve['include_even_n'] is True and reserve['historical_cube_root_defect_rejected'] is True
    historical = ROOT / reserve['historical_audit_preserved']
    assert hashlib.sha256(historical.read_bytes()).hexdigest() == reserve['historical_audit_sha256']
    solver = ROOT / reserve['solver']
    source_hash = hashlib.sha256(solver.read_bytes()).hexdigest()
    assert source_hash == reserve['solver_sha256']
    actual = ROOT / reserve['actual_output']
    assert hashlib.sha256(actual.read_bytes()).hexdigest() == reserve['actual_output_sha256']
    assert len([line for line in actual.read_text().splitlines() if line.startswith('ACTUAL ')]) == 43
    assert len([line for line in actual.read_text().splitlines() if line.startswith('ACTUAL_CLASS ')]) == 35
    d8_path = ROOT / reserve['d8_general_audit']
    assert hashlib.sha256(d8_path.read_bytes()).hexdigest() == reserve['d8_general_audit_sha256']
    d8 = json.loads(d8_path.read_text())
    assert d8['status'] == 'CUBE_DESCENT_V2_D8_OK'
    assert d8['case_count'] == 40 and d8['even_g_case_count'] == 32
    assert d8['source_sha256'] == source_hash and not d8['unresolved']
    assert all(curve['rank'][0] == 0 and curve['rank'][1] == 0 for curve in d8['curves'].values())
    limits_path = ROOT / reserve['limit_fallbacks']
    assert hashlib.sha256(limits_path.read_bytes()).hexdigest() == reserve['limit_fallbacks_sha256']
    limits = json.loads(limits_path.read_text())
    assert limits['status'] == 'DESCENT_V2_LIMIT_FALLBACKS_OK'
    assert limits['solver_sha256'] == source_hash and limits['certification_on_limit'] is False
    for path_key, hash_key in [('pair_limit_output', 'pair_limit_sha256'), ('case_limit_output', 'case_limit_sha256')]:
        path = ROOT / limits[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == limits[hash_key]
        text = path.read_text()
        assert text.count('CUBE_DESCENT_DEFER ') == 4 and text.count('expected_zero') == 4
        assert 'SEARCH_UNRESOLVED ' not in text and gp_log_is_clean(path.with_suffix('.log'))
    even_path = ROOT / reserve['even_current_pilot']
    assert hashlib.sha256(even_path.read_bytes()).hexdigest() == reserve['even_current_pilot_sha256']
    even = json.loads(even_path.read_text())
    assert even['status'] == 'DESCENT_V2_EVEN_CURRENT_PILOT_OK' and even['adopt_even_fallback'] is False
    assert even['solver_sha256'] == source_hash and even['noinvert'] is True and len(even['results']) == 4
    for item in even['results']:
        assert item['certified'] and item['descent_gp_ms'] > 0 and item['baseline_gp_ms'] > 0
        assert abs(item['baseline_over_current_gp_time_ratio'] - item['baseline_gp_ms'] / item['descent_gp_ms']) < 1e-12
        for path_key, hash_key in [('raw_output', 'raw_sha256'), ('baseline_source', 'baseline_sha256')]:
            path = ROOT / item[path_key]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == item[hash_key]
        proof = ROOT / item['raw_output']
        text = proof.read_text()
        n = item['n']
        assert single_success(text, n) and text.splitlines().count(f'CHUNK_FINISHED {n} {n}') == 1
        assert not any(marker in text for marker in ('THUE_ERROR ', 'N_ERROR ', 'SEARCH_UNRESOLVED ', 'CUBE_DESCENT_DEFER '))
        assert gp_log_is_clean(proof.with_suffix('.log'))
        solutions = parse_solutions(text)
        assert [list(row) for row in sorted(solutions)] == item['solutions']
        verify_solutions(solutions)
    validation_path = ROOT / reserve['validation_report']
    assert hashlib.sha256(validation_path.read_bytes()).hexdigest() == reserve['validation_report_sha256']
    validation = json.loads(validation_path.read_text())
    assert validation['status'] == 'DESCENT_V2_CURRENT_RESERVE_REVALIDATED'
    assert validation['solver_sha256'] == source_hash and validation['even_results'] == even['results']
    assert validation['actual_output_sha256'] == reserve['actual_output_sha256']
    assert validation['d8_audit_sha256'] == reserve['d8_general_audit_sha256']
    production = ROOT / reserve['production_solver_unchanged']
    assert hashlib.sha256(production.read_bytes()).hexdigest() == reserve['production_solver_sha256']
    return {'actual_solution_cases': 43, 'actual_integer_classes': 35, 'd8_cases': 40, 'even_g_cases': 32,
            'limit_fallbacks': True, 'even_fallback_adopted': False, 'source_sha256': source_hash,
            'historical_cube_root_defect_rejected': True}


def validate_descent_v2_last():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'descent_v2_last_1132057.json').read_text())
    assert report['status'] == 'DESCENT_V2_LAST_FALLBACK_CERTIFIED'
    assert report['n'] == 1132057 and report['good'] is False
    for path_key, hash_key in [('solver', 'solver_sha256'), ('scheduler', 'scheduler_sha256')]:
        path = ROOT / report[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == report[hash_key]
    raw = ROOT / report['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == report['raw_sha256']
    assert single_success(raw.read_text(), report['n'])
    assert report['status_counts']['descent_v2_ok'] == 1
    assert report['status_counts']['retry_ok'] == 1 and report['status_counts']['retry_failed'] == 0
    assert report['collection']['complete']
    cfix = report['cfix_revalidation']
    corrected = ROOT / cfix['source']
    assert hashlib.sha256(corrected.read_bytes()).hexdigest() == cfix['sha256']
    assert single_success(corrected.read_text(), report['n']) and not parse_solutions(corrected.read_text())
    solver = ROOT / cfix['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == cfix['solver_sha256']
    return {'n': report['n'], 'good': False, 'last_fallback': True, 'cfix_revalidated': True}


def validate_million_prefix():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'million_prefix_audit.json').read_text())
    assert report['status'] == 'FIRST_MILLION_CONTINUOUS_CERTIFIED'
    assert report['continuous_million_complete'] is True and report['missing_count'] == 0
    assert report['initial_prefix'] == 989805 and report['checked_through'] == 1000000
    raw = ROOT / report['proof_source_989806']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == report['proof_source_989806_sha256']
    assert single_success(raw.read_text(), 989806)
    return {'certified_through': 1000000, 'missing_count': 0,
            'scope': 'continuous milestone, not full ten-million completion'}


def validate_prefix_1100000():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'prefix_1100000_audit.json').read_text())
    assert report['status'] == 'PREFIX_1100000_CONTINUOUS_CERTIFIED'
    assert report['continuous_through_1100000'] is True and report['missing_count'] == 0
    assert report['range'] == [1000001, 1100000] and len(report['resolved']) == 8
    for item in report['resolved']:
        path = ROOT / item['source']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        assert single_success(path.read_text(), item['n'])
    return {'certified_through': 1100000, 'resolved': len(report['resolved']),
            'missing_count': 0, 'scope': 'continuous milestone, not full ten-million completion'}


def validate_prefix_1150000():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'prefix_1150000_audit.json').read_text())
    assert report['status'] == 'PREFIX_1150000_CONTINUOUS_CERTIFIED'
    assert report['continuous_through'] == 1150000 and report['missing_count'] == 0
    proof = report['completed_by_independent_v2']
    raw = ROOT / proof['source']
    assert proof['n'] == 1146993 and proof['good'] is False
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == proof['sha256']
    assert single_success(raw.read_text(), 1146993)
    assert report['following_range']['complete'] and report['following_range']['first_missing'] is None
    return {'certified_through': 1150000, 'missing_count': 0,
            'scope': 'continuous milestone, not full ten-million completion'}


def linear_index_record(path, n):
    with path.open() as handle:
        next(handle)
        for line in handle:
            fields = line.rstrip('\n').split('\t', 2)
            index_n = int(fields[0])
            if index_n < n:
                continue
            assert index_n == n
            return fields[1], fields[2]
    raise AssertionError(f'no current safe proof for {n}')


def sorted_index_record(path, n):
    import mmap
    with path.open('rb') as handle:
        try:
            index = mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)
        except ValueError:
            return None
        with index:
            def line_start(position):
                if position <= 0:
                    return 0
                previous = index.rfind(b'\n', 0, position)
                return previous + 1

            low = index.find(b'\n') + 1
            if low == 0:
                return None
            high = len(index)
            while low < high:
                middle = (low + high) // 2
                start = line_start(middle)
                tab = index.find(b'\t', start)
                if tab < 0:
                    return None
                index_n = int(index[start:tab])
                if index_n < n:
                    next_line = index.find(b'\n', start)
                    if next_line < 0:
                        return None
                    low = next_line + 1
                else:
                    high = start
            if low >= len(index):
                return None
            end = index.find(b'\n', low)
            if end < 0:
                end = len(index)
            fields = index[low:end].decode().rstrip('\n').split('\t', 2)
            if len(fields) != 3 or int(fields[0]) != n:
                return None
            return fields[1], fields[2]


@lru_cache(maxsize=1)
def global_safe_evidence_index():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from checkpoint_append_candidate import lookup_many
    report = json.loads((ROOT / 'work/global_evidence.json').read_text())
    assert report['complete'] and report['certified_n'] == 10000000
    assert not report['conflicts']
    numbers = {int(path.stem.split('_')[1])
               for path in (ROOT / 'certificates').glob('descent_*_targeted_solver.json')}
    assert numbers
    return report, lookup_many(report, numbers)


@lru_cache(maxsize=None)
def current_safe_proof(n):
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from checkpoint_append_candidate import lookup_n
    from collect_supplementary_evidence import inspect_source
    clearance_path = ROOT / 'work/cuberoot_clearance.json'
    clearance = json.loads(clearance_path.read_text())
    assert clearance['status'] == 'CUBEROOT_REVALIDATION_COMPLETE' and not clearance['conflicts']
    collection_hash = hashlib.sha256((ROOT / 'work/collection.json').read_bytes()).hexdigest()
    assert clearance['collection_sha256'] == collection_hash
    record = sorted_index_record(ROOT / 'work/search_index.tsv', n)
    if record is not None:
        source, status = record
        candidates = [ROOT / 'work/thue_retries' / source,
                      ROOT / 'work/thue_retries' / f'{n // 10000:06d}' / source,
                      ROOT / 'work/thue_groups' / source]
        for path in candidates:
            if not path.is_file():
                continue
            accepted, failed, _ = inspect_source(path, n, n)
            if not failed and len(accepted) == 1 and accepted[0]['status'] == status:
                return path
    global_report, global_rows = global_safe_evidence_index()
    row = global_rows.get(n)
    if row is None:
        row = lookup_n(global_report, n)
    assert row is not None, f'no complete global evidence for {n}'
    source = ROOT / row['source']
    candidates = [source, ROOT / 'certificates/cuberoot_quarantine' / source.relative_to(ROOT)]
    for path in candidates:
        if not path.is_file():
            continue
        accepted, failed, _ = inspect_source(path, n, n)
        if failed or len(accepted) != 1:
            continue
        proof = accepted[0]
        assert proof['sha256'] == row['sha256']
        assert proof['log_sha256'] == row['log_sha256']
        assert proof['log_present'] == row['log_present']
        assert proof['status'] == row['status']
        return path
    raise AssertionError(f'missing current safe source for {n}: {row["source"]}')


def historical_proof(path, n):
    if path.is_file():
        return path
    archived = ROOT / 'certificates/cuberoot_quarantine' / path.relative_to(ROOT)
    assert archived.is_file(), archived
    current_safe_proof(n)
    return archived


def validate_prefix_1200000():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'prefix_1200000_audit.json').read_text())
    assert report['status'] == 'PREFIX_1200000_CONTINUOUS_CERTIFIED'
    assert report['continuous_through'] == 1200000 and report['missing_count'] == 0
    proof = report['completed_by_coprime_descent']
    assert proof['n'] == 1195751 and proof['good'] is False
    assert proof['delta_5_case_count_before_coprime_filter'] == 30
    assert proof['delta_5_case_count_after_coprime_filter'] == 6
    replacements = []
    for item in (proof, report['independent_ordinary_proof']):
        raw = ROOT / item['source']
        if raw.is_file():
            assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['sha256']
        else:
            archived = ROOT / 'certificates/cuberoot_quarantine' / item['source']
            assert hashlib.sha256(archived.read_bytes()).hexdigest() == item['sha256']
            raw = current_safe_proof(1195751)
            replacements.append(str(raw.relative_to(ROOT)))
        assert single_success(raw.read_text(), 1195751)
        assert not parse_solutions(raw.read_text())
    assert report['following_range'] == {
        'range': [1150001, 1200000], 'checked_before_first_missing': 50000,
        'first_missing': None, 'continuous_through': 1200000, 'complete': True,
    }
    return {'certified_through': 1200000, 'missing_count': 0,
            'current_safe_replacements': replacements,
            'scope': 'continuous milestone, not full ten-million completion'}


def validate_reduced_solver():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'reduced_solver_audit.json').read_text())
    assert report['status'] == 'REDUCED_SOLVER_VERIFIED' and report['benchmark_count'] == 12
    source_with_hash(report['solver'], report['solver_sha256'])
    assert hashlib.sha256((ROOT / report['scheduler']).read_bytes()).hexdigest() == report['scheduler_sha256']
    assert 'only for n with a cubic factor' in report['adoption']
    ratios = []
    for item in report['benchmarks']:
        n = item['n']
        ordinary = ROOT / item['ordinary_source']
        reduced = ROOT / item['reduced_source']
        assert hashlib.sha256(ordinary.read_bytes()).hexdigest() == item['ordinary_sha256']
        assert hashlib.sha256(reduced.read_bytes()).hexdigest() == item['reduced_sha256']
        assert single_success(ordinary.read_text(), n) and single_success(reduced.read_text(), n)
        assert not parse_solutions(ordinary.read_text()) and not parse_solutions(reduced.read_text())
        assert item['ordinary_gp_ms'] > item['reduced_gp_ms']
        ratio = item['ordinary_over_reduced']
        assert math.isclose(ratio, item['ordinary_gp_ms'] / item['reduced_gp_ms'])
        ratios.append(ratio)
    assert len(ratios) == 12 and min(ratios) > 1
    geomean = math.exp(sum(math.log(x) for x in ratios) / len(ratios))
    assert math.isclose(report['geomean_speedup'], geomean)
    first = report['first1000']
    raw = ROOT / first['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == first['sha256']
    assert successful_output(raw.read_text(), 1, 1000) and len(parse_solutions(raw.read_text())) == 11
    actual = report['actual_cases']
    raw = ROOT / actual['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == actual['sha256']
    text = raw.read_text()
    assert actual['count'] == 42 and actual['integer_classes'] == 34
    assert actual['c_gt1'] == 6 and actual['noninteger_c'] == 1
    assert len([line for line in text.splitlines() if line.startswith('ACTUAL ')]) == 42
    assert len([line for line in text.splitlines() if line.startswith('ACTUAL_CLASS ')]) == 34
    allgood = report['all_noncube_good']
    raw = ROOT / allgood['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == allgood['sha256']
    solutions = parse_solutions(raw.read_text())
    verify_solutions(solutions)
    assert len(solutions) == 24 and len({n for n, _, _ in solutions}) == 21
    for item in report['dispatch']:
        raw = ROOT / item['raw_output']
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['raw_sha256']
        assert single_success(raw.read_text(), item['n'])
        status = item['status']
        expected = 'reduced_ok' if item['n'] == 56 else 'descent_ok'
        assert status[expected] == 1 and status['retry_failed'] == 0
    production = report['production_1018408']
    raw = ROOT / production['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == production['raw_sha256']
    assert single_success(raw.read_text(), 1018408) and not parse_solutions(raw.read_text())
    assert production['status']['reduced_ok'] == 1 and production['status']['retry_failed'] == 0
    group_revalidation = json.loads((certificates / 'reduced_group_current_revalidation.json').read_text())
    assert group_revalidation['status'] == 'REDUCED_GROUP_CURRENT_REVALIDATED'
    parent = ROOT / group_revalidation['parent_report']
    assert hashlib.sha256(parent.read_bytes()).hexdigest() == group_revalidation['parent_report_sha256']
    assert group_revalidation['historical_group_1018408'] == report['group_1018408']
    group = group_revalidation['group_1018408']
    assert hashlib.sha256((ROOT / group['scheduler']).read_bytes()).hexdigest() == group['scheduler_sha256']
    for source in group_revalidation['actual_sources'].values():
        assert hashlib.sha256((ROOT / source['path']).read_bytes()).hexdigest() == source['sha256']
    assert hashlib.sha256((ROOT / group_revalidation['driver']).read_bytes()).hexdigest() == group_revalidation['driver_sha256']
    raw = ROOT / group['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == group['raw_sha256']
    assert single_success(raw.read_text(), 1018408) and not parse_solutions(raw.read_text())
    assert gp_log_is_clean(raw.with_suffix('.log'))
    assert group['status']['group_retry'] == 1 and group['status']['reduced_ok'] == 1
    assert group['status']['retry_ok'] == 1 and group_revalidation['collection_complete'] is True
    live = report['production_1342888']
    raw = ROOT / live['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == live['raw_sha256']
    assert single_success(raw.read_text(), 1342888) and not parse_solutions(raw.read_text())
    assert live['gp_ms'] == 175466
    live2 = report['production_1354072']
    raw = ROOT / live2['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == live2['raw_sha256']
    assert single_success(raw.read_text(), 1354072) and not parse_solutions(raw.read_text())
    assert live2['gp_ms'] == 110876
    regression = report['full_regression']
    raw = ROOT / regression['log']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == regression['sha256']
    assert regression['status'] == 'ALL_PARI_REGRESSIONS_PASSED'
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in raw.read_text()
    return {'status': report['status'], 'benchmark_count': len(ratios),
            'geomean_speedup': geomean, 'all_noncube_good': 24,
            'reduced_only_for_cubic_factors': True}


def validate_reduced_change():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'reduced_scheduler_change.json').read_text())
    assert record['status'] == 'REDUCED_DESCENT_RESUMED'
    resumed = datetime.fromisoformat(record['resumed_utc'])
    assert resumed.utcoffset() is not None and resumed.utcoffset().total_seconds() == 0
    initial_path = ROOT / record['initial_n_file']
    assert hashlib.sha256(initial_path.read_bytes()).hexdigest() == record['initial_n_sha256']
    initial = read_ns(initial_path)
    assert len(initial) == record['initial_certified_n'] == record['collection']['certified_n']
    assert not record['collection']['conflicts']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    for solver_key, hash_key in [('ordinary_solver', 'ordinary_sha256'),
                                 ('descent_solver', 'descent_sha256'),
                                 ('reduced_solver', 'reduced_sha256'),
                                 ('scheduler', 'scheduler_sha256')]:
        source_with_hash(record[solver_key], record[hash_key])
    audit = ROOT / record['solver_audit']
    assert hashlib.sha256(audit.read_bytes()).hexdigest() == record['solver_audit_sha256']
    solver_audit = validate_reduced_solver()
    validation = record['validation']
    regression = ROOT / validation['log']
    assert hashlib.sha256(regression.read_bytes()).hexdigest() == validation['sha256']
    assert validation['status'] == 'ALL_PARI_REGRESSIONS_PASSED'
    assert validation['benchmark_count'] == 12 and validation['reduced_scheduler_dispatch']
    assert math.isclose(validation['geomean_speedup'], solver_audit['geomean_speedup'])
    current = record['current_scheduler']
    assert current['workers'] == 288 and current['status'] in {'RUNNING', 'COMPLETED'}
    assert current['shard_size'] == 10000
    log = (ROOT / current['log']).read_text()
    assert f"reduced_solver={ROOT / record['reduced_solver']} sha256={record['reduced_sha256']}" in log
    assert 'workers=288 shard_size=10000' in log
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'reduced_sha256': record['reduced_sha256'],
            'geomean_speedup': solver_audit['geomean_speedup']}


def validate_sharded_layout():
    certificates = ROOT / 'certificates'
    report = json.loads((certificates / 'sharded_layout_audit.json').read_text())
    assert report['status'] == 'SHARDED_LAYOUT_VERIFIED'
    raw = ROOT / report['raw_output']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == report['raw_sha256']
    assert single_success(raw.read_text(), 4)
    verify_solutions({tuple(report['solution'])})
    group = report['group_fallback']
    group_raw = ROOT / group['raw_output']
    assert hashlib.sha256(group_raw.read_bytes()).hexdigest() == group['raw_sha256']
    assert single_success(group_raw.read_text(), group['n'])
    assert group['collection']['complete'] and group['group_source_audit_files'] == 3
    assert group_raw in retry_files(group_raw.parents[1])
    files = retry_files(raw.parents[1])
    assert raw in files and report['collection']['complete']
    archive = report['archive_end_to_end']
    assert archive['status'] == 'ARCHIVE_AUDIT_OK' and archive['archive_members_verified'] == 4
    assert archive['nested_member'] == 'original/thue_retries/000004/4_fullcrt16.txt'
    current_path = certificates / 'sharded_layout_current_revalidation.json'
    current = json.loads(current_path.read_text())
    assert current['status'] == 'SHARDED_LAYOUT_CURRENT_REVALIDATED'
    assert hashlib.sha256((ROOT / current['parent']).read_bytes()).hexdigest() == current['parent_sha256']
    assert current['parent_source_sha256'] == report['source_sha256']
    assert current['parent_archive_end_to_end'] == archive
    for name, expected in current['source_sha256'].items():
        assert hashlib.sha256((ROOT / 'scripts' / name).read_bytes()).hexdigest() == expected
    current_n4 = current['n4']
    current_raw = ROOT / current_n4['raw_output']
    assert hashlib.sha256(current_raw.read_bytes()).hexdigest() == current_n4['raw_sha256']
    assert single_success(current_raw.read_text(), 4) and gp_log_is_clean(current_raw.with_suffix('.log'))
    verify_solutions({tuple(current_n4['solution'])})
    assert current_n4['collection']['complete'] and current_n4['resume_raw_unchanged'] is True
    assert current_raw in retry_files(current_raw.parents[1])
    current_group = current['group_fallback']
    current_group_raw = ROOT / current_group['raw_output']
    assert hashlib.sha256(current_group_raw.read_bytes()).hexdigest() == current_group['raw_sha256']
    assert single_success(current_group_raw.read_text(), 999553)
    assert gp_log_is_clean(current_group_raw.with_suffix('.log'))
    assert current_group['collection']['complete'] and current_group['group_source_audit_files'] == 3
    assert current_group['status']['group_retry'] == 1 and current_group['status']['descent_ok'] == 1
    assert current_group['status']['retry_failed'] == 0
    assert current_group_raw in retry_files(current_group_raw.parents[1])
    archive_path = ROOT / current['archive_audit']
    assert hashlib.sha256(archive_path.read_bytes()).hexdigest() == current['archive_audit_sha256']
    current_archive = json.loads(archive_path.read_text())
    assert current_archive['status'] == 'ARCHIVE_AUDIT_OK' and current_archive['whole_range_classification']
    return {'status': report['status'], 'layout': report['layout'],
            'group_fallback_verified': True, 'archive_end_to_end_verified': True,
            'default_layout': report['default_layout'], 'current_scheduler_revalidated': True}


def validate_integral_change():
    record = json.loads((ROOT / 'certificates' / 'integral_scheduler_change.json').read_text())
    assert record['status'] == 'INTEGRAL_DESCENT_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [
        ('previous_solver', 'previous_sha256'), ('production_solver', 'production_sha256'),
        ('reference_solver', 'reference_sha256'), ('initial_n_file', 'initial_n_sha256'),
        ('initial_scheduler_log', 'initial_scheduler_log_sha256'),
    ]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    initial_log = (ROOT / record['initial_scheduler_log']).read_text()
    assert f"descent_solver={ROOT / 'src/thue_crt_descent.gp'} sha256={record['previous_sha256']}" in initial_log
    assert 'workers=288 shard_size=10000' in initial_log
    validation = record['validation']
    for key in ['first1000', 'known_good', 'hard_case_1333583', 'comparison_1392897', 'mordell_audit']:
        path = ROOT / validation[f'{key}_output'] if key in {'first1000', 'known_good'} else ROOT / validation[key]
        expected = validation.get(f'{key}_sha256', validation.get('mordell_audit_sha256') if key == 'mordell_audit' else None)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == validation['first1000_solution_rows']
    known = json.loads((ROOT / validation['known_good_output']).read_text())
    assert len(known) == validation['known_good_n']
    assert all(item['success'] and item['solutions_match'] and item['returncode'] == 0 for item in known)
    for key, n in [('hard_case_1333583', 1333583), ('comparison_1392897', 1392897)]:
        text = (ROOT / validation[key]).read_text()
        assert single_success(text, n) and not parse_solutions(text)
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in (ROOT / validation['mordell_audit']).read_text()
    assert record['integral_curve_K'] == [48, 147, 2352, 21168] and record['delta_limit'] == 100
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256']}


def validate_integral_extended():
    record = json.loads((ROOT / 'certificates' / 'integral_extended_change.json').read_text())
    assert record['status'] == 'INTEGRAL_DESCENT_EXTENDED_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    validation = record['validation']
    for key in ['first1000_output', 'known_good_output', 'comparison_output', 'sage_audit']:
        path = ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else 'sage_audit_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == validation['first1000_solution_rows']
    known = json.loads((ROOT / validation['known_good_output']).read_text())
    assert len(known) == validation['known_good_n']
    assert all(item['success'] and item['solutions_match'] and item['returncode'] == 0 for item in known)
    comparison = (ROOT / validation['comparison_output']).read_text()
    assert single_success(comparison, validation['comparison_n']) and not parse_solutions(comparison)
    assert f"after={validation['extended_after']} time={validation['extended_ms']}" in comparison
    assert validation['previous_after'] == 1 and validation['extended_after'] == 0
    assert validation['previous_ms'] > 5 * validation['extended_ms']
    sage = (ROOT / validation['sage_audit']).read_text()
    for k in record['integral_curve_K']:
        assert f'SAGE_INTEGRAL_TABLE_OK K={k} ' in sage
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in sage
    smoke_path = ROOT / validation['full_smoke_log']
    assert hashlib.sha256(smoke_path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in smoke_path.read_text()
    assert record['new_curve_K'] == [4563, 64827] and record['delta_limit'] == 100
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256'],
            'comparison_speedup': validation['previous_ms'] / validation['extended_ms']}


def validate_integral_batch3():
    record = json.loads((ROOT / 'certificates' / 'integral_batch3_change.json').read_text())
    assert record['status'] == 'INTEGRAL_DESCENT_BATCH3_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    validation = record['validation']
    for key in ['first1000', 'known_good', 'sample_results', 'sage_audit']:
        path = ROOT / validation[f'{key}_output'] if key in {'first1000', 'known_good'} else ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else f'{key}_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == validation['first1000_solution_rows']
    known = json.loads((ROOT / validation['known_good_output']).read_text())
    assert len(known) == validation['known_good_n']
    assert all(item['success'] and item['solutions_match'] and item['returncode'] == 0 for item in known)
    samples = json.loads((ROOT / validation['sample_results']).read_text())
    complete = [item for item in samples if item.get('success')]
    timeouts = [item['n'] for item in samples if item.get('timeout')]
    assert len(complete) == validation['sample_complete_n'] == 11
    assert all(item['returncode'] == 0 for item in complete)
    assert timeouts == validation['sample_timeout_n'] == [1316927, 1419329, 1356641]
    for item in validation['partial_proofs']:
        path = ROOT / item['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        text = path.read_text()
        assert f"PARTIAL_OK {item['n']} D_values=[{item['D']}]" in text
        assert 'MORDELL_INTEGRAL_TABLE' in text and 'THUE_ERROR' not in text
    for key, n in [('empty_table_example', 1300751), ('rank_two_example', 1426671)]:
        path = ROOT / validation[key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[f'{key}_sha256']
        assert single_success(path.read_text(), n)
    sage = (ROOT / validation['sage_audit']).read_text()
    for k in record['integral_curve_K']:
        assert f'SAGE_INTEGRAL_TABLE_OK K={k} ' in sage
    for k in record['empty_curve_K']:
        assert f'SAGE_INTEGRAL_TABLE_OK K={k} points=0' in sage
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in sage
    smoke_path = ROOT / validation['full_smoke_log']
    assert hashlib.sha256(smoke_path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in smoke_path.read_text()
    assert record['new_curve_K'] == [75, 25947, 155952, 1607472, 521667, 73008]
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256'],
            'sample_complete_n': len(complete), 'sample_timeout_n': timeouts}


def validate_prefix_1358470():
    record = json.loads((ROOT / 'certificates' / 'prefix_1358470_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    path = ROOT / record['source_n_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['source_n_sha256']
    values = read_ns(path)
    assert len(values) == record['certified_n']
    prefix = 0
    while prefix + 1 in values:
        prefix += 1
    assert prefix == record['certified_through'] == 1358470
    assert record['first_unresolved_at_checkpoint'] not in values
    assert record['known_good_n'] == 164 and record['noncube_solution_rows'] == 24
    assert not record['conflicts'] and not record['complete']
    return {'status': record['status'], 'certified_through': prefix,
            'certified_n': len(values), 'scope': record['scope']}


def validate_prefix_1522584():
    record = json.loads((ROOT / 'certificates' / 'prefix_1522584_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    path = ROOT / record['source_n_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['source_n_sha256']
    values = read_ns(path)
    assert len(values) == record['certified_n']
    prefix = 0
    while prefix + 1 in values:
        prefix += 1
    assert prefix == record['certified_through'] == 1522584
    assert record['first_unresolved_at_checkpoint'] not in values
    assert record['known_good_n'] == 164 and record['noncube_solution_rows'] == 24
    assert not record['conflicts'] and not record['complete']
    return {'status': record['status'], 'certified_through': prefix,
            'certified_n': len(values), 'scope': record['scope']}


def validate_prefix_1604496():
    record = json.loads((ROOT / 'certificates' / 'prefix_1604496_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    path = ROOT / record['source_n_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['source_n_sha256']
    values = read_ns(path)
    assert len(values) == record['certified_n']
    prefix = 0
    while prefix + 1 in values:
        prefix += 1
    assert prefix == record['certified_through'] == 1604496
    assert record['first_unresolved_at_checkpoint'] not in values
    assert record['known_good_n'] == 164 and record['noncube_solution_rows'] == 24
    assert not record['conflicts'] and not record['complete']
    return {'status': record['status'], 'certified_through': prefix,
            'certified_n': len(values), 'scope': record['scope']}


def validate_live_source_incident():
    record = json.loads((ROOT / 'certificates' / 'live_source_incident.json').read_text())
    assert record['status'] == 'LIVE_SOURCE_INCIDENT_REPAIRED'
    assert record['affected_n'] == 216 and record['quarantined_files'] == 432
    assert record['revalidated_n'] == 31 and record['new_solutions'] == 0
    assert not record['complete'] and record['main_search_status'] == 'RUNNING'
    for item in record['artifacts'].values():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    manifest = json.loads((ROOT / record['artifacts']['quarantine_manifest']['path']).read_text())
    assert len(manifest) == 432 and len({item['n'] for item in manifest}) == 216
    with tarfile.open(ROOT / record['artifacts']['quarantine_archive']['path']) as archive:
        for item in manifest:
            data = archive.extractfile(Path(item['quarantined']).name).read()
            assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']
    snapshot = json.loads((ROOT / record['artifacts']['stderr_snapshot']['path']).read_text())
    assert snapshot['status'] == 'RAW_STDERR_ERRORS_FOUND' and len(snapshot['bad_logs']) == 212
    results = json.loads((ROOT / record['artifacts']['ordinary_revalidation']['path']).read_text())
    assert len(results) == 27 and all(item['certified'] for item in results)
    for item in results:
        attempt = item['attempts'][-1]
        assert attempt['success'] and attempt['stderr_clean']
        assert hashlib.sha256((ROOT / attempt['solver']).read_bytes()).hexdigest() == attempt['solver_sha256']
        text = (ROOT / attempt['stdout']).read_text()
        assert single_success(text, item['n']) and not parse_solutions(text)
        assert gp_log_is_clean(ROOT / attempt['stderr'])
        for key in ['stdout', 'stderr']:
            assert hashlib.sha256((ROOT / attempt[key]).read_bytes()).hexdigest() == attempt[key + '_sha256']
    dual = json.loads((ROOT / record['artifacts']['four_dual_version']['path']).read_text())
    assert len(dual) == 8 and len({item['n'] for item in dual}) == 4
    for item in dual:
        stem = ROOT / 'certificates' / 'live_source_revalidation' / f"anomaly_{item['n']}_{item['solver'][:-3]}"
        text = stem.with_suffix('.txt').read_text()
        assert single_success(text, item['n']) and not parse_solutions(text)
        assert hashlib.sha256(text.encode()).hexdigest() == item['stdout_sha256']
        assert gp_log_is_clean(stem.with_suffix('.log'))
    smoke = (ROOT / record['artifacts']['baseline_smoke']['path']).read_text()
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in smoke
    assert record['prefix'] == json.loads((ROOT / 'certificates' / 'prefix_1604496_audit.json').read_text())
    prefix = validate_prefix_1604496()
    return {'status': record['status'], 'affected_n': 216, 'quarantined_files': 432,
            'revalidated_n': 31, 'continuous_prefix': prefix['certified_through']}


def validate_negative_change():
    record = json.loads((ROOT / 'certificates' / 'negative_scheduler_change.json').read_text())
    assert record['status'] == 'NEGATIVE_CUBE_DESCENT_RESUMED'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    assert record['first_unresolved_at_checkpoint'] not in initial
    validation = record['validation']
    for key in ['first1000_output', 'known_good_output', 'hard_1522585', 'hard_1532134', 'target_d41109795']:
        path = ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else f'{key}_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == validation['first1000_solution_rows']
    known = json.loads((ROOT / validation['known_good_output']).read_text())
    assert len(known) == validation['known_good_n']
    assert all(item['success'] and item['solutions_match'] and item['returncode'] == 0 for item in known)
    for key, n in [('hard_1522585', 1522585), ('hard_1532134', 1532134)]:
        text = (ROOT / validation[key]).read_text()
        assert single_success(text, n) and not parse_solutions(text)
        assert f"time={validation[f'{key}_ms']}" in text
    target = (ROOT / validation['target_d41109795']).read_text()
    assert 'PARTIAL_OK 1522585 D_values=[41109795]' in target
    assert 'INVERTED_DESCENT_OK' in target and 'INVERTED_THUE' not in target
    smoke_path = ROOT / validation['full_smoke_log']
    assert hashlib.sha256(smoke_path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in smoke_path.read_text()
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256']}


def validate_crtwide_change():
    record = json.loads((ROOT / 'certificates' / 'crtwide_scheduler_change.json').read_text())
    assert record['status'] == 'ADAPTIVE_CRT_WIDE_RESUMED'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix']
    assert record['first_unresolved_at_checkpoint'] not in initial
    validation = record['validation']
    for key in ['main_first1000', 'retry_first1000', 'known_good_output', 'hard_1358471', 'hard_1426769', 'small_4']:
        path = ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else f'{key}_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    for key in ['main_first1000', 'retry_first1000']:
        text = (ROOT / validation[key]).read_text()
        assert successful_output(text, 1, 1000) and len(parse_solutions(text)) == validation['first1000_solution_rows']
    known = json.loads((ROOT / validation['known_good_output']).read_text())
    assert len(known) == validation['known_good_n']
    assert all(item['success'] and item['solutions_match'] and item['returncode'] == 0 for item in known)
    for key, n in [('hard_1358471', 1358471), ('hard_1426769', 1426769)]:
        text = (ROOT / validation[key]).read_text()
        assert single_success(text, n) and not parse_solutions(text)
        assert f"time={validation[f'{key}_ms']}" in text
    small = (ROOT / validation['small_4']).read_text()
    assert single_success(small, 4) and (4, 11, 20) in parse_solutions(small)
    assert validation['small_4_ms'] == 64
    scheduler_path = ROOT / validation['scheduler_test_output']
    assert hashlib.sha256(scheduler_path.read_bytes()).hexdigest() == validation['scheduler_test_sha256']
    scheduler_text = scheduler_path.read_text()
    assert single_success(scheduler_text, 1358471) and 'CRT_WIDE_ENABLED' in scheduler_text
    status_path = ROOT / validation['scheduler_status']
    assert hashlib.sha256(status_path.read_bytes()).hexdigest() == validation['scheduler_status_sha256']
    status = json.loads(status_path.read_text())
    assert status['retry_ok'] == 1 and status['retry_failed'] == 0
    log_path = ROOT / validation['scheduler_log']
    assert hashlib.sha256(log_path.read_bytes()).hexdigest() == validation['scheduler_log_sha256']
    assert 'RANGE_CERTIFIED 1358471 1358471' in log_path.read_text()
    smoke_path = ROOT / validation['full_smoke_log']
    assert hashlib.sha256(smoke_path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in smoke_path.read_text()
    assert record['main_split'] == 16 and record['retry_split_min'] == 32
    assert record['wide_split'] == 256 and record['wide_prime_limit'] == 10000 and record['quick_seconds'] == 1
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256']}


def validate_k363_change():
    record = json.loads((ROOT / 'certificates' / 'k363_change.json').read_text())
    assert record['status'] == 'INTEGRAL_DESCENT_K363_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('production_integral_solver', 'production_integral_sha256'),
                               ('previous_inverted_solver', 'previous_inverted_sha256'),
                               ('production_inverted_solver', 'production_inverted_sha256'),
                               ('reference_inverted_solver', 'reference_inverted_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    assert (ROOT / record['production_inverted_solver']).read_bytes() == (ROOT / record['reference_inverted_solver']).read_bytes()
    assert (ROOT / record['production_integral_solver']).read_bytes() == (ROOT / record['production_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix'] == 1604496
    assert record['first_unresolved_at_checkpoint'] not in initial
    assert record['new_curve_K'] == [363] and record['empty_curve_K'] == [75, 363, 521667]
    assert record['integral_curve_count'] == 13 and not record['complete']
    validation = record['validation']
    for key in ['first1000_output', 'known_good_output', 'hard_1541297', 'previous_1541297',
                'sage_audit', 'baseline_smoke', 'candidate_regression']:
        path = ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else key + '_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == 11
    known_text = (ROOT / validation['known_good_output']).read_text()
    known = parse_solutions(known_text)
    assert len(known) == validation['known_good_solution_rows'] == 24
    assert len({n for n, _, _ in known}) == validation['known_good_n'] == 21
    verify_solutions(known)
    assert 'ERROR' not in known_text and 'SEARCH_UNRESOLVED' not in known_text
    for n in {n for n, _, _ in known}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in known_text.splitlines()) == 1
    current = (ROOT / validation['hard_1541297']).read_text()
    previous = (ROOT / validation['previous_1541297']).read_text()
    assert single_success(current, 1541297) and single_success(previous, 1541297)
    assert not parse_solutions(current) and not parse_solutions(previous)
    assert 'MORDELL_INTEGRAL_TABLE K=363 points=0' in current
    assert 'ne=84 after=0' in current and f"time={validation['hard_1541297_ms']}" in current
    assert 'ne=88 after=1' in previous and f"time={validation['previous_1541297_ms']}" in previous
    sage = (ROOT / validation['sage_audit']).read_text()
    assert 'SAGE_INTEGRAL_TABLE_OK K=363 points=0' in sage
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in sage
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in (ROOT / validation['baseline_smoke']).read_text()
    if validation.get('full_smoke'):
        path = ROOT / validation['full_smoke']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in path.read_text()
    tables = validate_mordell_integral_tables()
    assert len(tables['curves']) >= 13
    assert any(item['K'] == 363 and item['integral_points'] == 0 for item in tables['curves'])
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256'],
            'curves': len(tables['curves']),
            'comparison_speedup': validation['previous_1541297_ms'] / validation['hard_1541297_ms']}


def validate_device_redaction():
    forbidden = ['Xeon', 'B200', 'NVIDIA', 'Intel', 'AMD', '6960P',
                 '183359', '3.0 TiB', '580.126', 'sm_100', 'MiB', 'GiB', 'TiB']
    suffixes = {'.md', '.txt', '.py', '.gp', '.cpp', '.cu'}
    checked = 0
    for directory, directories, files in os.walk(ROOT):
        directories[:] = sorted(name for name in directories if name not in {'work', 'build', '__pycache__', '.git'})
        for name in sorted(files):
            path = Path(directory) / name
            if path.resolve() == Path(__file__).resolve() or path.suffix not in suffixes or not path.is_file():
                continue
            text = path.read_text()
            numeric_certificate = all(line.strip().isdigit() for line in text.splitlines() if line.strip())
            for word in forbidden:
                if word.isdigit() and numeric_certificate:
                    continue
                assert word not in text, (path.relative_to(ROOT), word)
            checked += 1
    return {'status': 'DEVICE_REDACTION_SCAN_OK', 'files_checked': checked}


def validate_prefix_1625778():
    record = json.loads((ROOT / 'certificates' / 'prefix_1625778_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    path = ROOT / record['source_n_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['source_n_sha256']
    values = read_ns(path)
    assert len(values) == record['certified_n']
    prefix = 0
    while prefix + 1 in values:
        prefix += 1
    assert prefix == record['certified_through'] == 1625778
    assert record['first_unresolved_at_checkpoint'] not in values
    assert record['known_good_n'] == 164 and record['noncube_solution_rows'] == 24
    assert not record['conflicts'] and not record['complete']
    return {'status': record['status'], 'certified_through': prefix,
            'certified_n': len(values), 'scope': record['scope']}


def validate_k1058065200_change():
    record = json.loads((ROOT / 'certificates' / 'K1058065200_change.json').read_text())
    assert record['status'] == 'INTEGRAL_DESCENT_K1058065200_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('production_integral_solver', 'production_integral_sha256'),
                               ('previous_inverted_solver', 'previous_inverted_sha256'),
                               ('production_inverted_solver', 'production_inverted_sha256'),
                               ('reference_inverted_solver', 'reference_inverted_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    assert (ROOT / record['production_inverted_solver']).read_bytes() == (ROOT / record['reference_inverted_solver']).read_bytes()
    assert (ROOT / record['production_integral_solver']).read_bytes() == (ROOT / record['production_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix'] == 1604496
    assert record['first_unresolved_at_checkpoint'] not in initial
    assert record['new_curve_K'] == [1058065200]
    assert record['empty_curve_K'] == [75, 363, 521667, 1058065200]
    assert record['integral_curve_count'] == 14 and not record['complete']
    validation = record['validation']
    for key in ['first1000_output', 'known_good_output', 'hard_1604751', 'previous_1604751',
                'raw_integral', 'sage_audit', 'baseline_smoke', 'candidate_regression']:
        path = ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else key + '_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == 11
    known_text = (ROOT / validation['known_good_output']).read_text()
    known = parse_solutions(known_text)
    assert len(known) == validation['known_good_solution_rows'] == 24
    assert len({n for n, _, _ in known}) == validation['known_good_n'] == 21
    verify_solutions(known)
    assert 'ERROR' not in known_text and 'SEARCH_UNRESOLVED' not in known_text
    for n in {n for n, _, _ in known}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in known_text.splitlines()) == 1
    current = (ROOT / validation['hard_1604751']).read_text()
    previous = (ROOT / validation['previous_1604751']).read_text()
    assert single_success(current, 1604751) and single_success(previous, 1604751)
    assert not parse_solutions(current) and not parse_solutions(previous)
    assert current.count('MORDELL_INTEGRAL_TABLE K=1058065200 points=0') == 2
    assert 'ne=746 after=0' in current and f"time={validation['hard_1604751_ms']}" in current
    assert 'ne=755 after=3' in previous and f"time={validation['previous_1604751_ms']}" in previous
    sage = (ROOT / validation['sage_audit']).read_text()
    assert 'SAGE_INTEGRAL_TABLE_OK K=1058065200 points=0' in sage
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in sage
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in (ROOT / validation['baseline_smoke']).read_text()
    if validation.get('full_smoke'):
        path = ROOT / validation['full_smoke']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in path.read_text()
    for item in record['supporting_evidence'].values():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    scheduler = json.loads((ROOT / record['supporting_evidence']['scheduler_audit']['path']).read_text())
    assert scheduler['status'] == 'K1058065200_SCHEDULER_CERTIFIED'
    assert scheduler['production_sha256'] == record['production_sha256']
    assert scheduler['descent_ok'] == 1 and scheduler['retry_failed'] == 0 and scheduler['complete']
    big = json.loads((ROOT / record['supporting_evidence']['bigK_experiment']['path']).read_text())
    assert big['status'] == 'ON_DEMAND_INTEGRAL_PROOF_OK' and not big['adopt_into_fixed_table']
    for item in big['artifacts'].values():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    big_sage = (ROOT / big['artifacts']['integral_sage']['path']).read_text()
    assert 'RANK_BOUNDS (1, 1)' in big_sage and 'SATURATION 1' in big_sage
    assert 'INTEGRAL_POINTS []' in big_sage and 'INTEGRAL_ENUMERATION_FINISHED' in big_sage
    big_current = (ROOT / big['artifacts']['current_full']['path']).read_text()
    big_previous = (ROOT / big['artifacts']['previous_full']['path']).read_text()
    assert single_success(big_current, 1604497) and 'ne=489 after=0' in big_current
    assert single_success(big_previous, 1604497) and 'ne=491 after=9' in big_previous
    assert not parse_solutions(big_current) and not parse_solutions(big_previous)
    tables = validate_mordell_integral_tables()
    assert len(tables['curves']) >= 14
    assert any(item['K'] == 1058065200 and item['integral_points'] == 0 for item in tables['curves'])
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256'],
            'curves': len(tables['curves']),
            'comparison_speedup': validation['previous_1604751_ms'] / validation['hard_1604751_ms'],
            'on_demand_bigK_speedup': big['speedup']}


def validate_k8112_change():
    record = json.loads((ROOT / 'certificates' / 'K8112_change.json').read_text())
    assert record['status'] == 'INTEGRAL_DESCENT_K8112_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    for path_key, hash_key in [('previous_solver', 'previous_sha256'),
                               ('production_solver', 'production_sha256'),
                               ('reference_solver', 'reference_sha256'),
                               ('production_integral_solver', 'production_integral_sha256'),
                               ('previous_inverted_solver', 'previous_inverted_sha256'),
                               ('production_inverted_solver', 'production_inverted_sha256'),
                               ('reference_inverted_solver', 'reference_inverted_sha256'),
                               ('initial_n_file', 'initial_n_sha256')]:
        path = ROOT / record[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[hash_key], path
    assert (ROOT / record['production_solver']).read_bytes() == (ROOT / record['reference_solver']).read_bytes()
    assert (ROOT / record['production_inverted_solver']).read_bytes() == (ROOT / record['reference_inverted_solver']).read_bytes()
    assert (ROOT / record['production_integral_solver']).read_bytes() == (ROOT / record['production_solver']).read_bytes()
    initial = read_ns(ROOT / record['initial_n_file'])
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix'] == 1625778
    assert record['first_unresolved_at_checkpoint'] not in initial
    assert record['new_curve_K'] == [8112] and record['nonempty_curve_K'] == [8112]
    assert record['integral_curve_count'] == 15 and not record['complete']
    assert not record['rejected_substitution']['wrong_curve_used_as_certificate']
    validation = record['validation']
    for key in ['first1000_output', 'known_good_output', 'hard_1625779', 'raw_integral',
                'class_check', 'sage_audit', 'baseline_smoke', 'candidate_regression']:
        path = ROOT / validation[key]
        hash_key = key.replace('_output', '_sha256') if key.endswith('_output') else key + '_sha256'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[hash_key], path
    first = (ROOT / validation['first1000_output']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == 11
    known_text = (ROOT / validation['known_good_output']).read_text()
    known = parse_solutions(known_text)
    assert len(known) == validation['known_good_solution_rows'] == 24
    assert len({n for n, _, _ in known}) == validation['known_good_n'] == 21
    verify_solutions(known)
    assert 'ERROR' not in known_text and 'SEARCH_UNRESOLVED' not in known_text
    for n in {n for n, _, _ in known}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in known_text.splitlines()) == 1
    current = (ROOT / validation['hard_1625779']).read_text()
    assert single_success(current, 1625779) and not parse_solutions(current)
    assert 'MORDELL_INTEGRAL_TABLE K=8112 points=2' in current
    assert 'CUBE_DESCENT n=1625779 delta=13 cases=12 unresolved=[]' in current
    assert 'ne=54742 after=0 inverted=4' in current
    assert f"time={validation['hard_1625779_ms']}" in current
    assert validation['previous_status'] == 'UNRESOLVED_AFTER_MULTIPLE_STAGES'
    raw = (ROOT / validation['raw_integral']).read_text()
    assert 'RANK 1 TORSION 1' in raw and 'SATURATION 1' in raw
    assert 'INTEGRAL_POINTS [[52, -364], [52, 364]]' in raw
    assert 'COUNT 2' in raw and 'INTEGRAL_ENUMERATION_FINISHED' in raw
    class_check = (ROOT / validation['class_check']).read_text()
    assert 'K=8112' in class_check and 'EXCLUDE_CLASS=1' in class_check
    sage = (ROOT / validation['sage_audit']).read_text()
    assert 'SAGE_INTEGRAL_TABLE_OK K=8112 points=2' in sage
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in sage
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in (ROOT / validation['baseline_smoke']).read_text()
    if validation.get('full_smoke'):
        path = ROOT / validation['full_smoke']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in path.read_text()
    for item in record['supporting_evidence'].values():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    rejected = json.loads((ROOT / record['supporting_evidence']['rejected_manifest']['path']).read_text())
    assert len(rejected) == 18
    assert all('Wrong substitution: b=1, B=4, K=8112' in item['reason'] for item in rejected)
    with tarfile.open(ROOT / record['supporting_evidence']['rejected_archive']['path']) as archive:
        assert len(archive.getmembers()) >= 18
    if record['supporting_evidence'].get('scheduler_audit'):
        scheduler = json.loads((ROOT / record['supporting_evidence']['scheduler_audit']['path']).read_text())
        assert scheduler['status'] == 'K8112_SCHEDULER_CERTIFIED'
        assert scheduler['production_sha256'] == record['production_sha256']
        assert scheduler['descent_ok'] == 1 and scheduler['retry_failed'] == 0 and scheduler['complete']
    tables = validate_mordell_integral_tables()
    assert len(tables['curves']) >= 15
    assert any(item['K'] == 8112 and item['integral_points'] == 2 for item in tables['curves'])
    assert all(item['K'] != record['rejected_substitution']['wrong_K'] for item in tables['curves'])
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'production_sha256': record['production_sha256'],
            'curves': len(tables['curves']), 'current_seconds': validation['hard_1625779_ms'] / 1000,
            'previous_status': validation['previous_status']}


def validate_prefix_1693793():
    record = json.loads((ROOT / 'certificates' / 'prefix_1693793_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    path = ROOT / record['source_n_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['source_n_sha256']
    values = read_ns(path)
    assert len(values) == record['certified_n']
    prefix = 0
    while prefix + 1 in values:
        prefix += 1
    assert prefix == record['certified_through'] == 1693793
    assert record['first_unresolved_at_checkpoint'] not in values
    assert record['known_good_n'] == 164 and record['noncube_solution_rows'] == 24
    assert not record['conflicts'] and not record['complete']
    return {'status': record['status'], 'certified_through': prefix,
            'certified_n': len(values), 'scope': record['scope']}


def validate_h1_change():
    record = json.loads((ROOT / 'certificates' / 'h1_filter_change.json').read_text())
    assert record['status'] == 'H1_FILTER_LIVE_UPGRADE'
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    assert record['target_D'] == record['target_n'] * (record['target_n'] ** 2 - 1)
    for name, item in record['previous_references'].items():
        path = ROOT / item['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], path
    successor_path = ROOT / 'certificates' / 'lut_filter_change.json'
    successor_sources = None
    if successor_path.is_file():
        successor = json.loads(successor_path.read_text())
        successor_sources = json.loads((ROOT / successor['validation']['source_manifest']).read_text())['sources']
    for item in record['production_sources']:
        if successor_sources is None:
            path = ROOT / item['source']
        else:
            later = next(row for row in successor_sources if row['source'] == item['source'])
            assert later['previous_sha256'] == item['production_sha256']
            path = ROOT / later['previous_path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['production_sha256'], path
        previous = record['previous_references'][Path(item['source']).name]
        assert previous['sha256'] == item['previous_sha256']
    initial = read_ns(ROOT / record['initial_n_file'])
    assert hashlib.sha256((ROOT / record['initial_n_file']).read_bytes()).hexdigest() == record['initial_n_sha256']
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix'] == 1693793
    assert record['first_unresolved_at_checkpoint'] not in initial
    assert not record['complete'] and record['original_balanced_file_unchanged']
    validation = record['validation']
    for key in ['ordinary_first1000', 'descent_first1000', 'ordinary_good', 'descent_good',
                'target_1716934', 'ordinary_partial', 'candidate_regression', 'source_manifest', 'baseline_smoke']:
        path = ROOT / validation[key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[key + '_sha256'], path
    for key in ['ordinary_first1000', 'descent_first1000']:
        text = (ROOT / validation[key]).read_text()
        assert successful_output(text, 1, 1000) and len(parse_solutions(text)) == 11
    for key in ['ordinary_good', 'descent_good']:
        text = (ROOT / validation[key]).read_text()
        solutions = parse_solutions(text)
        assert len(solutions) == 24 and len({n for n, _, _ in solutions}) == 21
        verify_solutions(solutions)
        assert 'ERROR' not in text and 'SEARCH_UNRESOLVED' not in text
        for n in {n for n, _, _ in solutions}:
            assert sum(line.startswith(f'SEARCH_OK {n} ') for line in text.splitlines()) == 1
    target = (ROOT / validation['target_1716934']).read_text()
    assert single_success(target, record['target_n']) and not parse_solutions(target)
    assert f"H1_EXCLUDED n={record['target_n']} D={record['target_D']}" in target
    assert 'ne=220 after=0' in target and f"time={validation['target_ms']}" in target
    assert gp_log_is_clean(ROOT / validation['target_1716934'].replace('.txt', '.log'))
    assert not single_success((ROOT / validation['ordinary_partial']).read_text(), record['target_n'])
    assert validation['ordinary_timeout_is_not_certificate']
    manifest = json.loads((ROOT / validation['source_manifest']).read_text())
    assert manifest['sources'] == record['production_sources']
    assert manifest['original_balanced_file_unchanged']
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in (ROOT / validation['baseline_smoke']).read_text()
    if validation.get('full_smoke'):
        path = ROOT / validation['full_smoke']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation['full_smoke_sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in path.read_text()
    if record['supporting_evidence'].get('scheduler_audit'):
        scheduler = json.loads((ROOT / record['supporting_evidence']['scheduler_audit']['path']).read_text())
        assert scheduler['status'] == 'H1_SCHEDULER_CERTIFIED'
        assert scheduler['ordinary_sha256'] == record['production_sources'][0]['production_sha256']
        assert scheduler['descent_sha256'] == record['production_sources'][1]['production_sha256']
        assert scheduler['descent_ok'] == 1 and scheduler['retry_failed'] == 0 and scheduler['complete']
        for item in scheduler['artifacts'].values():
            assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix, 'target_seconds': validation['target_ms'] / 1000,
            'production_sha256': record['production_sources'][1]['production_sha256'],
            'ordinary_timeout_is_not_certificate': True}


def validate_k529200_change(require_smoke=True):
    record = json.loads((ROOT / 'certificates' / 'K529200_change.json').read_text())
    assert record['status'] == 'K529200_INTEGRAL_TABLE_CERTIFIED' and not record['complete']
    assert record['new_curve_K'] == 529200 and record['integral_curve_count'] == 16
    successor = None
    latest = None
    successor_path = ROOT / 'certificates' / 'K300_change.json'
    if successor_path.is_file():
        successor = json.loads(successor_path.read_text())
        latest = successor
        assert successor['new_curve_K'] == 300 and successor['previous_curve_count'] == 16
        assert successor['integral_curve_count'] == 17 and not successor['complete']
        assert successor['previous_sources'] == record['production_sources']
        for name, item in successor['previous_references'].items():
            assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
        record['production_sources'] = successor['production_sources']
        record['gpu_production'] = successor['gpu_production']
        next_path = ROOT / 'certificates' / 'K5292_change.json'
        if next_path.is_file():
            latest = json.loads(next_path.read_text())
            assert latest['status'] in {'K5292_SOURCE_CHAIN_READY', 'K5292_SOURCE_AND_REGRESSION_CERTIFIED'}
            assert latest['new_curve_K'] == 5292 and latest['previous_curve_count'] == 17
            assert latest['integral_curve_count'] == 18 and not latest['complete']
            assert latest['previous_sources'] == successor['production_sources']
            record['production_sources'] = latest['production_sources']
            record['gpu_production'] = latest['gpu_production']
    source_hashes = {}
    for name, item in record['previous_sources'].items():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
    for name, item in record['production_sources'].items():
        source_hashes[name] = item['sha256']
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
    for name, item in [('gpu_previous', record['gpu_previous']), ('gpu_production', record['gpu_production'])]:
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
    reference = (ROOT / 'experiments/thue_crt_descent_K529200.gp').read_bytes()
    if successor:
        assert reference == (ROOT / successor['previous_references']['main']['path']).read_bytes()
        assert reference == (ROOT / successor['previous_references']['integral']['path']).read_bytes()
    else:
        assert reference == (ROOT / 'src/thue_crt_descent.gp').read_bytes()
        assert reference == (ROOT / 'src/thue_crt_descent_integral.gp').read_bytes()
    for name, item in record['validation'].items():
        if successor and name == 'pari_regression':
            continue
        if successor and name == 'mordell_integral_tables':
            item = latest['validation'][name]
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    tables = validate_mordell_integral_tables()
    assert len(tables['curves']) >= 16
    assert any(item['K'] == 529200 and item['integral_points'] == 4 for item in tables['curves'])
    raw = (ROOT / record['validation']['mordell_k529200_integral_sage']['path']).read_text()
    assert 'RANK 1 TORSION 1' in raw and 'SATURATION 1' in raw
    assert 'COUNT 4 ' in raw and 'INTEGRAL_ENUMERATION_FINISHED' in raw
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in (ROOT / record['validation']['mordell_k529200_full_audit']['path']).read_text()
    class_check = json.loads((ROOT / record['validation']['K529200_class_check']['path']).read_text())
    assert class_check['status'] == 'K529200_CLASS_EXCLUDED' and class_check['EXCLUDE_CLASS'] == 1
    assert class_check['n'] == 1942751 and class_check['K'] == 529200 and len(class_check['point_checks']) == 4
    assert all(row['exclusion'] and row['exclusion'] != 'SURVIVOR' for row in class_check['point_checks'])
    cpu_path = ROOT / record['validation']['K529200_1942751']['path']
    gpu_path = ROOT / record['validation']['K529200_1942751_gpu']['path']
    cpu, gpu = cpu_path.read_text(), gpu_path.read_text()
    assert single_success(cpu, 1942751) and single_success(gpu, 1942751)
    assert gp_log_is_clean(cpu_path.with_suffix('.log')) and gp_log_is_clean(gpu_path.with_suffix('.log'))
    normalize = lambda text: [line.rsplit(' time=', 1)[0] if line.startswith('SEARCH_OK ') else line for line in text.splitlines()]
    assert normalize(cpu) == normalize(gpu)
    assert 'MORDELL_INTEGRAL_TABLE K=529200 points=4' in cpu
    assert 'CUBE_DESCENT n=1942751 delta=35 cases=6 unresolved=[]' in cpu
    assert 'after=0' in cpu and f"time={record['target']['time_ms']}" in cpu
    assert not parse_solutions(cpu) and not parse_solutions(gpu)
    report = json.loads((ROOT / record['validation']['K529200_1942751_report']['path']).read_text())
    assert report['status'] == 'K529200_CLASS_AND_INTEGER_CERTIFIED' and report['solutions'] == []
    target = ROOT / report['source']
    assert hashlib.sha256(target.read_bytes()).hexdigest() == report['sha256'] and target.read_text() == cpu
    recovery = json.loads((ROOT / record['validation']['gpu_batch_recovery_811e4c1962e2']['path']).read_text())
    assert len(recovery['recovered']) == record['recovery']['new_certificates'] == 29
    assert not recovery['rejected_files'] and record['recovery']['total_recovered'] == 75
    if require_smoke and not successor:
        item = record['validation']['pari_regression']
        path = ROOT / item['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in path.read_text()
    result = {'status': record['status'], 'curves': len(tables['curves']),
              'source_hashes': source_hashes, 'target_seconds': record['target']['time_ms'] / 1000}
    if successor:
        result['K300'] = validate_k300_change(require_smoke=require_smoke)
    return result


def validate_k300_change(require_smoke=True):
    record = json.loads((ROOT / 'certificates' / 'K300_change.json').read_text())
    assert record['status'] in {'K300_SOURCE_CHAIN_READY', 'K300_SOURCE_AND_REGRESSION_CERTIFIED'}
    assert record['new_curve_K'] == 300 and record['previous_curve_count'] == 16
    assert record['integral_curve_count'] == 17 and not record['complete']
    previous = json.loads((ROOT / 'certificates' / 'K529200_change.json').read_text())
    assert record['previous_sources'] == previous['production_sources']
    successor = None
    successor_path = ROOT / 'certificates' / 'K5292_change.json'
    if successor_path.is_file():
        successor = json.loads(successor_path.read_text())
        assert successor['status'] in {'K5292_SOURCE_CHAIN_READY', 'K5292_SOURCE_AND_REGRESSION_CERTIFIED'}
        assert successor['new_curve_K'] == 5292 and successor['previous_curve_count'] == 17
        assert successor['integral_curve_count'] == 18 and not successor['complete']
        assert successor['previous_sources'] == record['production_sources']
        for name, item in successor['previous_references'].items():
            assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
        record['production_sources'] = successor['production_sources']
        record['production_group'] = successor['production_group']
        record['gpu_production'] = successor['gpu_production']
    for item in record['previous_references'].values():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    source_hashes = {}
    for name, item in record['production_sources'].items():
        source_hashes[name] = item['sha256']
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
    for name, item in [('production_group', record['production_group']), ('gpu_production', record['gpu_production'])]:
        source_hashes[name] = item['sha256']
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
    snapshot = record['running_snapshot']
    assert snapshot['unchanged'] and snapshot['main_sha256'] == previous['production_sources']['src/thue_crt_descent.gp']['sha256']
    assert snapshot['gpu_sha256'] == previous['gpu_production']['sha256']
    for name, item in record['validation'].items():
        if successor and name == 'mordell_integral_tables':
            item = successor['validation'][name]
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    tables = validate_mordell_integral_tables()
    assert len(tables['curves']) >= 17 and any(item['K'] == 300 and item['integral_points'] == 0 for item in tables['curves'])
    sage = (ROOT / record['validation']['sage_raw']['path']).read_text()
    assert 'RANK 1 TORSION 1' in sage and 'SATURATION 1' in sage
    assert 'INTEGRAL_POINTS []' in sage and 'COUNT 0 ' in sage and 'INTEGRAL_ENUMERATION_FINISHED' in sage
    assert 'MORDELL_INTEGRAL_TABLES_STATIC_OK' in (ROOT / record['validation']['static_audit']['path']).read_text()
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in (ROOT / record['validation']['full_audit']['path']).read_text()
    class_check = json.loads((ROOT / record['validation']['class_check']['path']).read_text())
    assert class_check['status'] == 'K300_EMPTY_INTEGRAL_SET_CLASS_EXCLUDED'
    assert class_check['n'] == record['target']['n'] == 2165249 and class_check['K'] == 300
    assert class_check['B'] == 1 and class_check['C'] == 300 and class_check['integral_points'] == []
    target = json.loads((ROOT / record['validation']['target_certificate']['path']).read_text())
    assert target['status'] == 'INVERTED_THUE_CERTIFIED_WITH_K300_EMPTY_INTEGRAL_SET'
    assert target['n'] == 2165249 and target['after'] == target['inverted'] == 0 and target['solutions'] == []
    assert target['base'] == 140 and target['strong'] == 82 and target['ne'] == 725 and target['time_ms'] == 85107
    raw_path = ROOT / record['validation']['target_raw']['path']
    raw = raw_path.read_text()
    assert single_success(raw, 2165249) and not parse_solutions(raw)
    assert 'MORDELL_INTEGRAL_TABLE K=300 points=0' in raw
    assert 'CUBE_DESCENT n=2165249 delta=20 cases=6 unresolved=[]' in raw
    assert 'after=0' in raw and 'time=85107' in raw
    assert gp_log_is_clean(ROOT / record['validation']['target_log']['path'])
    first = (ROOT / record['validation']['first1000']['path']).read_text()
    assert successful_output(first, 1, 1000) and len(parse_solutions(first)) == 11
    assert gp_log_is_clean(ROOT / record['validation']['first1000']['path'].replace('.txt', '.log'))
    good = (ROOT / record['validation']['good']['path']).read_text()
    solutions = parse_solutions(good)
    assert len(solutions) == 25 and len({n for n, _, _ in solutions}) == 22
    verify_solutions(solutions)
    assert gp_log_is_clean(ROOT / record['validation']['good']['path'].replace('.txt', '.log'))
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good.splitlines()) == 1
    if require_smoke and not successor and record.get('regression_report'):
        item = record['regression_report']
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in (ROOT / item['path']).read_text()
    result = {'status': record['status'], 'curves': len(tables['curves']),
              'source_hashes': source_hashes, 'target_seconds': target['time_ms'] / 1000}
    if successor:
        result['K5292'] = validate_k5292_change(require_smoke=require_smoke)
    return result


def validate_k5292_change(require_smoke=True):
    record = json.loads((ROOT / 'certificates' / 'K5292_change.json').read_text())
    assert record['status'] in {'K5292_SOURCE_CHAIN_READY', 'K5292_SOURCE_AND_REGRESSION_CERTIFIED'}
    assert record['new_curve_K'] == 5292 and record['previous_curve_count'] == 17
    assert record['integral_curve_count'] == 18 and not record['complete']
    if require_smoke:
        assert record['status'] == 'K5292_SOURCE_AND_REGRESSION_CERTIFIED'
    previous = json.loads((ROOT / 'certificates' / 'K300_change.json').read_text())
    assert record['previous_sources'] == previous['production_sources']
    assert record['running_snapshot'] == previous['running_snapshot']
    for key in ('previous_mordell_integral_tables', 'previous_pari_regression'):
        item = record[key]
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
    current_paths = {
        'main': 'src/thue_crt_descent.gp',
        'integral': 'src/thue_crt_descent_integral.gp',
        'inverted': 'src/thue_crt_inverted_descent.gp',
        'group': 'src/thue_group_descent.gp',
        'gpu': 'experiments/thue_descent_gpu_batch.gp',
    }
    source_hashes = {}
    addition = b'  if(K==5292,return([[21,-63],[21,63]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    for name, path in current_paths.items():
        reference = record['previous_references'][name]
        before = (ROOT / reference['path']).read_bytes()
        assert hashlib.sha256(before).hexdigest() == reference['sha256']
        after = (ROOT / path).read_bytes()
        assert after == before.replace(marker, addition + marker, 1), path
        source_hashes[path] = hashlib.sha256(after).hexdigest()
    for name, item in record['production_sources'].items():
        assert source_hashes[name] == item['sha256']
    assert source_hashes[record['production_group']['path']] == record['production_group']['sha256']
    assert source_hashes[record['gpu_production']['path']] == record['gpu_production']['sha256']
    assert record['previous_references']['group']['sha256'] == previous['production_group']['sha256']
    assert record['previous_references']['gpu']['sha256'] == previous['gpu_production']['sha256']
    assert (ROOT / record['experimental_solver']['path']).read_bytes() == (ROOT / current_paths['inverted']).read_bytes()
    for item in record['validation'].values():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    tables = validate_mordell_integral_tables()
    assert len(tables['curves']) == 18
    assert any(item['K'] == 5292 and item['integral_points'] == 2 for item in tables['curves'])
    full_audit = (ROOT / record['validation']['full_audit']['path']).read_text()
    assert 'SAGE_INTEGRAL_TABLE_OK K=5292 points=2' in full_audit
    assert 'MORDELL_INTEGRAL_TABLES_SAGE_OK' in full_audit
    assert 'MORDELL_INTEGRAL_TABLES_STATIC_OK' in (ROOT / record['validation']['static_audit']['path']).read_text()
    curve = json.loads((ROOT / record['validation']['curve_certificate']['path']).read_text())
    assert curve['rank_bounds'] == [1, 1] and curve['torsion_order'] == 1
    assert curve['saturation_index'] == 1 and len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    assert curve['integral_points'] == [[21, -63], [21, 63]]
    for number, table_count, case_count in ((2221953, 2, 8), (2239103, 1, 6)):
        item = record['targets'][str(number)]
        target = json.loads((ROOT / item['path']).read_text())
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
        assert target['status'] == 'K5292_DESCENT_CERTIFIED' and target['n'] == number
        assert target['after'] == 0 and not target['solutions']
        assert target['source_sha256'] == source_hashes[current_paths['inverted']]
        assert target['base_source_sha256'] == record['previous_references']['inverted']['sha256']
        proof = historical_proof(ROOT / target['certificate'], target['n'])
        text = proof.read_text()
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
        assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
        assert single_success(text, number) and gp_log_is_clean(proof.with_suffix('.log'))
        assert not parse_solutions(text)
        assert text.count('MORDELL_INTEGRAL_TABLE K=5292 points=2') == table_count
        assert f'CUBE_DESCENT n={number} delta=28 cases={case_count} unresolved=[]' in text
        class_path = ROOT / target['class_certificate']
        assert hashlib.sha256(class_path.read_bytes()).hexdigest() == target['class_certificate_sha256']
        regression = json.loads((ROOT / target['regression']).read_text())
        assert regression['status'] == 'K5292_EXPERIMENT_REGRESSION_ALL23_PASSED'
        assert regression['known_noncube_good']['n'] == 23
        assert regression['known_noncube_good']['solution_rows'] == 26
        assert hashlib.sha256((ROOT / target['regression']).read_bytes()).hexdigest() == target['regression_sha256']
    main = record['main_good23']
    text = (ROOT / main['path']).read_text()
    assert hashlib.sha256(text.encode()).hexdigest() == main['sha256']
    assert hashlib.sha256((ROOT / main['path'].replace('.txt', '.log')).read_bytes()).hexdigest() == main['log_sha256']
    assert gp_log_is_clean(ROOT / main['path'].replace('.txt', '.log'))
    solutions = parse_solutions(text)
    assert len(solutions) == main['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == main['good_n'] == 23
    assert (1997568, 1108621, 283954536) in solutions
    assert (2249390, 2984768, 551564585) in solutions
    assert text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    assert not any(marker in text for marker in ('SEARCH_UNRESOLVED ', 'THUE_ERROR ', 'N_ERROR ', 'PARTIAL_OK ', 'FILTER_OK '))
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in text.splitlines()) == 1
    verify_solutions(solutions)
    if record.get('gpu_validation'):
        item = record['gpu_validation']
        gpu = json.loads((ROOT / item['path']).read_text())
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
        assert gpu['status'] == 'K5292_GPU_BATCH_CERTIFIED' and gpu['n'] == 2239103
        assert gpu['script_sha256'] == record['gpu_production']['sha256']
        proof = ROOT / gpu['certificate']
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == gpu['certificate_sha256']
        assert single_success(proof.read_text(), 2239103) and not parse_solutions(proof.read_text())
        assert gp_log_is_clean(proof.with_suffix('.log'))
        batch = json.loads((ROOT / gpu['batch_report']).read_text())
        assert batch['status'] == 'GPU_BATCH_COMPLETE' and batch['certified_n'] == [2239103]
        assert not batch['unresolved_n'] and batch['audit'] and batch['stderr_clean']
        assert batch['library_sha256'] == gpu['library_sha256']
        assert batch['per_n']['2239103']['sha256'] == gpu['certificate_sha256']
        assert hashlib.sha256((ROOT / gpu['batch_report']).read_bytes()).hexdigest() == gpu['batch_report_sha256']
    elif require_smoke:
        raise AssertionError('GPU validation is required for production certification')
    if require_smoke:
        final = json.loads((ROOT / 'certificates/final_regression_validation.json').read_text())
        assert final['status'] == 'FINAL_REGRESSION_VALIDATED'
        assert hashlib.sha256((ROOT / final['parent_report']).read_bytes()).hexdigest() == final['parent_report_sha256']
        assert final['historical_regression_report'] == record['regression_report']
        assert final['historical_regression_log'] == record['regression_log']
        for key in ('report', 'log'):
            path = ROOT / final[key]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == final[f'{key}_sha256']
            assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in path.read_text()
        assert hashlib.sha256((ROOT / final['result']).read_bytes()).hexdigest() == final['result_sha256']
        assert hashlib.sha256((ROOT / final['source_report']).read_bytes()).hexdigest() == final['source_report_sha256']
        assert final['internal_seconds'] > 0 and final['wall_seconds'] > 0
        assert record['regression_elapsed_seconds'] > 0
    return {'status': 'K5292_PRODUCTION_CHAIN_OK', 'curves': len(tables['curves']),
            'source_hashes': source_hashes, 'previous_references': record['previous_references'],
            'targets': [2221953, 2239103],
            'main_good_n': 23, 'main_solution_rows': 26,
            'gpu_target': 2239103, 'regression_elapsed_seconds': record.get('regression_elapsed_seconds'),
            'current_regression_validated': require_smoke}


def validate_lut_change(require_smoke=True):
    record = json.loads((ROOT / 'certificates' / 'lut_filter_change.json').read_text())
    assert record['status'] in {'POSSIBLEM_LUT_REGRESSION_RUNNING', 'POSSIBLEM_LUT_PRODUCTION_SMOKE_PASSED'}
    switched = datetime.fromisoformat(record['switched_utc'].replace('Z', '+00:00'))
    assert switched.utcoffset() is not None and switched.utcoffset().total_seconds() == 0
    assert not record['complete']
    validation = record['validation']
    manifest_path = ROOT / validation['source_manifest']
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == validation['source_manifest_sha256']
    manifest = json.loads(manifest_path.read_text())
    assert manifest['switched_utc'] == record['switched_utc']
    rows = manifest['sources']
    assert len(rows) == 9
    old_h1 = json.loads((ROOT / 'certificates' / 'h1_filter_change.json').read_text())
    assert {row['source'] for row in rows} == {row['source'] for row in old_h1['production_sources']}
    previous_hashes = {row['source']: row['production_sha256'] for row in old_h1['production_sources']}
    block = None
    for row in rows:
        current = ROOT / row['source']
        previous = ROOT / row['previous_path']
        current_hash = hashlib.sha256(current.read_bytes()).hexdigest()
        if current_hash != row['production_sha256']:
            upgraded = validate_k529200_change(require_smoke=False)
            assert current_hash == upgraded['source_hashes'][row['source']], current
        assert hashlib.sha256(previous.read_bytes()).hexdigest() == row['previous_sha256'] == previous_hashes[row['source']], previous
        text = current.read_text()
        start = text.index('modcache=vector(730);')
        end = text.index('possibleunit(D,h,n,m)=', start)
        candidate = text[start:end]
        if block is None:
            block = candidate
        assert candidate == block, current
        assert 'H1_EXCLUDED' in text
    for name, expected in record['prototype_sources'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    assert (ROOT / 'experiments/thue_crt_lut.gp').read_bytes() == (ROOT / 'src/thue_crt.gp').read_bytes()
    lut_descent_hash = next(row['production_sha256'] for row in rows if row['source'] == 'src/thue_crt_descent.gp')
    assert hashlib.sha256((ROOT / 'experiments/thue_crt_descent_lut.gp').read_bytes()).hexdigest() == lut_descent_hash
    old_text = (ROOT / 'src/thue_crt_pre_lut.gp').read_text()
    old_block = old_text[old_text.index('possiblem(D,h,n,m)={'):old_text.index('possibleunit(D,h,n,m)=')]
    test = (ROOT / 'experiments/check_possiblem_lut.gp').read_text()
    assert old_block.replace('possiblem(D,h,n,m)=', 'possiblem_old(D,h,n,m)=', 1) in test
    assert block.replace('modcache', 'checkmodcache').replace('possiblem(D,h,n,m)=', 'possiblem_new(D,h,n,m)=', 1) in test
    initial = read_ns(ROOT / record['initial_n_file'])
    assert hashlib.sha256((ROOT / record['initial_n_file']).read_bytes()).hexdigest() == record['initial_n_sha256']
    assert len(initial) == record['initial_certified_n']
    prefix = 0
    while prefix + 1 in initial:
        prefix += 1
    assert prefix == record['initial_continuous_prefix'] == 1784592
    assert record['first_unresolved_at_checkpoint'] not in initial
    for key in ['equivalence', 'gpu_full', 'gpu_memcheck', 'ordinary_first1000',
                'baseline_first1000', 'ordinary_good', 'descent_good', 'target_1716934']:
        path = ROOT / validation[key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == validation[key + '_sha256'], path
        if key + '_log_sha256' in validation:
            log = path.with_suffix('.log')
            assert hashlib.sha256(log.read_bytes()).hexdigest() == validation[key + '_log_sha256'], log
        if key + '_wall_record' in validation:
            timing = ROOT / validation[key + '_wall_record']
            assert hashlib.sha256(timing.read_bytes()).hexdigest() == validation[key + '_wall_record_sha256'], timing
    equivalence = (ROOT / validation['equivalence']).read_text()
    assert equivalence == f"GP_LOOKUP_EQUIVALENCE_OK {validation['equivalence_cases']}\n"
    assert validation['equivalence_cases'] == 164424
    assert gp_log_is_clean(ROOT / validation['equivalence'].replace('.txt', '.log'))
    gpu = (ROOT / validation['gpu_full']).read_text()
    assert f"POSSIBLEM_CASES {validation['gpu_cases']}" in gpu
    assert validation['gpu_cases'] == 3772755
    assert 'CPU_REFERENCE_MISMATCHES 0' in gpu and 'GPU_MISMATCHES 0' in gpu
    assert 'SCOPE primitive necessary filter only; not a complete certificate' in gpu
    assert 'ERROR SUMMARY: 0 errors' in (ROOT / validation['gpu_memcheck']).read_text()
    normalize = lambda text: [line.rsplit(' time=', 1)[0] if line.startswith('SEARCH_OK ') else line
                              for line in text.splitlines()]
    first = (ROOT / validation['ordinary_first1000']).read_text()
    baseline = (ROOT / validation['baseline_first1000']).read_text()
    assert successful_output(first, 2, 1000) and successful_output(baseline, 2, 1000)
    assert len(parse_solutions(first)) == len(parse_solutions(baseline)) == validation['first1000_solutions'] == 11
    assert normalize(first) == normalize(baseline)
    assert gp_log_is_clean(ROOT / validation['ordinary_first1000'].replace('.txt', '.log'))
    assert gp_log_is_clean(ROOT / validation['baseline_first1000'].replace('.txt', '.log'))
    expected = {tuple(map(int, line.split('\t')[:3])) for line in
                (ROOT / 'data/noncube_solutions.tsv').read_text().splitlines()[1:] if line.strip()}
    expected = {row for row in expected if row[0] <= 1000000}
    for key in ['ordinary_good', 'descent_good']:
        text = (ROOT / validation[key]).read_text()
        solutions = parse_solutions(text)
        assert solutions == expected and len(solutions) == validation['known_good_solution_rows'] == 24
        verify_solutions(solutions)
        assert text.count('CHUNK_FINISHED 3 351231') == 1
        assert not any(marker in text for marker in ['SEARCH_UNRESOLVED ', 'THUE_ERROR ', 'N_ERROR ', 'PARTIAL_OK ', 'FILTER_OK '])
        assert all(text.count(f'SEARCH_OK {n} ') == 1 for n, _, _ in solutions)
        assert gp_log_is_clean(ROOT / validation[key].replace('.txt', '.log'))
    target = (ROOT / validation['target_1716934']).read_text()
    assert single_success(target, 1716934) and not parse_solutions(target)
    assert 'H1_EXCLUDED n=1716934 D=5061285113813751570' in target
    assert 'ne=220 after=0' in target and f"time={validation['target_ms']}" in target
    assert gp_log_is_clean(ROOT / validation['target_1716934'].replace('.txt', '.log'))
    if require_smoke:
        assert record['validation_status'] == 'PRODUCTION_SMOKE_PASSED'
        smoke = ROOT / validation['full_smoke']
        assert hashlib.sha256(smoke.read_bytes()).hexdigest() == validation['full_smoke_sha256']
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in smoke.read_text()
        scheduler_path = ROOT / validation['scheduler_audit']
        assert hashlib.sha256(scheduler_path.read_bytes()).hexdigest() == validation['scheduler_audit_sha256']
        scheduler = json.loads(scheduler_path.read_text())
        assert scheduler['complete'] and scheduler['certified_n'] == 1
        assert scheduler['retry_failed'] == 0 and not scheduler['conflicts']
        assert scheduler['ordinary_sha256'] == rows[0]['production_sha256']
        assert scheduler['descent_sha256'] == rows[1]['production_sha256']
        for item in scheduler['artifacts'].values():
            assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    coverage_review = record.get('coverage_review')
    if coverage_review:
        assert coverage_review['status'] == 'STALE_CACHE_REPAIRED'
        assert coverage_review['invalid_certifications'] == 184
        incident_report = validate_lut_mutable_incident(require_revalidated=True)
        assert incident_report['complete']
        incident = json.loads((ROOT / coverage_review['incident']).read_text())
        repaired = incident['repaired_collection']
        assert repaired['continuous_prefix'] == coverage_review['restored_prefix']
        summary = json.loads((ROOT / repaired['summary']['path']).read_text())
        assert summary['certified_n'] == coverage_review['restored_certified_n']
        assert summary['continuous_prefix'] == coverage_review['restored_prefix']
    return {'status': record['status'], 'initial_certified_n': len(initial),
            'initial_continuous_prefix': prefix,
            'first1000_speedup': validation['baseline_first1000_wall_seconds'] / validation['first1000_wall_seconds'],
            'target_speedup': validation['target_previous_ms'] / validation['target_ms'],
            'ordinary_sha256': rows[0]['production_sha256'], 'descent_sha256': rows[1]['production_sha256'],
            'coverage_review': coverage_review}


def validate_k5292_experiment():
    certificates = ROOT / 'certificates'
    experiment = json.loads((certificates / 'K5292_experiment.json').read_text())
    assert experiment['status'] == 'K5292_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert experiment['n'] == 2221953 and experiment['delta'] == 28
    assert not experiment['production_changed'] and experiment['fixed_table_size_unchanged'] == 17
    change = validate_k5292_change(require_smoke=False)
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and any(item['K'] == 5292 for item in tables)
    curve = json.loads((certificates / 'mordell_K5292_integral.json').read_text())
    assert curve['K'] == 5292 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert points == [[21, -63], [21, 63]]
    assert all(Y * Y == X ** 3 - 5292 for X, Y in points)
    raw_curve = certificates / 'mordell_K5292_integral_sage.txt'
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    classes = json.loads((certificates / 'K5292_class_check.json').read_text())
    assert classes['status'] == 'K5292_TWO_CLASSES_EXCLUDED'
    assert classes['EXCLUDE_CLASS'] == 2 and not classes['whole_integer_certificate']
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    assert hashlib.sha256((certificates / 'mordell_K5292_integral.json').read_bytes()).hexdigest() == classes['curve_certificate_sha256']
    assert [item['class_g_a_b_c'] for item in classes['classes']] == [[1, 740651, 3, 1], [3, 6665859, 1, 3]]
    for item in classes['classes']:
        g, a, b, c = item['class_g_a_b_c']
        assert (item['A'], item['B'], item['C'], item['K']) == (g * a, 3, 588, 5292)
        assert item['off'] == 42 and not item['survivors']
        assert [[row['X'], row['Y']] for row in item['point_checks']] == points
        for row in item['point_checks']:
            assert row['s'] == row['X'] // 3 == 7
            assert row['U'] == row['Y'] // 3
            assert row['U_minus_offset'] == row['U'] - 42 < 0
            assert row['exclusion'] == 'nonpositive_N'
    record = json.loads((certificates / 'descent_2221953_K5292.json').read_text())
    assert record['status'] == 'K5292_DESCENT_CERTIFIED' and record['n'] == 2221953
    assert record['mode'] == 'NOINVERT=1' and record['after'] == 0 and not record['solutions']
    proof = historical_proof(ROOT / record['certificate'], record['n'])
    text = proof.read_text()
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == record['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == record['log_sha256']
    assert single_success(text, 2221953) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=5292 points=2') == 2
    assert 'CUBE_DESCENT n=2221953 delta=28 cases=8 unresolved=[]' in text
    assert f"SEARCH_OK 2221953 base={record['base']} strong={record['strong']} ne={record['ne']} after=0 inverted=0 time={record['time_ms']}" in text
    solver = ROOT / record['source']
    base = ROOT / change['previous_references']['inverted']['path']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == record['source_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == record['base_source_sha256']
    addition = b'  if(K==5292,return([[21,-63],[21,63]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key, certificate_key in [('class_certificate', 'class_certificate_sha256'), ('curve_certificate', 'curve_certificate_sha256'), ('regression', 'regression_sha256')]:
        assert hashlib.sha256((ROOT / record[key]).read_bytes()).hexdigest() == record[certificate_key]
    regression = json.loads((ROOT / record['regression']).read_text())
    assert regression['status'] == 'K5292_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == record['source_sha256']
    assert regression['known_noncube_good'] == {
        'n': 23, 'solution_rows': 26, 'all_complete_and_equal': True,
        'coverage': 'Previous 22-integer run plus a separate complete run for 2249390',
    }
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert hashlib.sha256(small_text.encode()).hexdigest() == small['sha256']
    assert successful_output(small_text, 1, 1000)
    static = {tuple(map(int, line.split('\t')[:3])) for line in (ROOT / 'data' / 'noncube_solutions.tsv').read_text().splitlines()[1:]}
    assert parse_solutions(small_text) == {row for row in static if row[0] <= 1000}
    previous = regression['previous_known_noncube_good']
    previous_text = (ROOT / previous['file']).read_text()
    assert hashlib.sha256(previous_text.encode()).hexdigest() == previous['sha256']
    previous_solutions = parse_solutions(previous_text)
    expected_previous = (static - {(2249390, 2984768, 551564585)}) | {(1997568, 1108621, 283954536)}
    expected_current = static | {(1997568, 1108621, 283954536), (2249390, 2984768, 551564585)}
    assert previous_solutions == expected_previous or previous_solutions == expected_current
    assert previous['n'] == len({n for n, _, _ in previous_solutions})
    assert previous['solution_rows'] == len(previous_solutions)
    assert (previous['n'], previous['solution_rows']) in ((22, 25), (23, 26))
    latest = regression['latest_witness']
    latest_text = (ROOT / latest['file']).read_text()
    assert hashlib.sha256(latest_text.encode()).hexdigest() == latest['sha256']
    assert single_success(latest_text, 2249390) and gp_log_is_clean(ROOT / latest['file'].replace('.txt', '.log'))
    assert parse_solutions(latest_text) == {(2249390, 2984768, 551564585)}
    solutions = previous_solutions | parse_solutions(latest_text)
    assert len(solutions) == 26 and len({n for n, _, _ in solutions}) == 23
    verify_solutions(solutions)
    witness = json.loads((certificates / 'witness_2249390.json').read_text())
    assert witness['status'] == 'SOLUTION_WITNESS_CERTIFIED'
    assert (witness['n'], witness['k'], witness['y']) == (2249390, 2984768, 551564585)
    assert witness['direct_sum_verified'] and witness['closed_form_verified']
    assert witness['known_good_n_including_cube_cases'] == 166
    assert not witness['final_classification_complete']
    original = ROOT / witness['certificate']
    assert single_success(original.read_text(), 2249390) and gp_log_is_clean(original.with_suffix('.log'))
    assert (2249390, 2984768, 551564585) in parse_solutions(original.read_text())
    assert hashlib.sha256(original.read_bytes()).hexdigest() == witness['certificate_sha256']
    assert hashlib.sha256(original.with_suffix('.log').read_bytes()).hexdigest() == witness['log_sha256']
    assert hashlib.sha256((ROOT / witness['source']).read_bytes()).hexdigest() == witness['source_sha256']
    checkpoint = json.loads((certificates / 'prefix_2221952_audit.json').read_text())
    assert checkpoint['certified_n'] == 2267929 and checkpoint['continuous_prefix'] == 2221952
    assert checkpoint['first_unresolved'] == 2221953 and checkpoint['good_n'] == 23
    assert checkpoint['solution_rows'] == 26 and not checkpoint['conflicts'] and not checkpoint['complete']
    prefix_path = ROOT / checkpoint['prefix_n_file']
    assert hashlib.sha256(prefix_path.read_bytes()).hexdigest() == checkpoint['prefix_n_sha256']
    values = read_ns(prefix_path)
    assert len(values) == checkpoint['continuous_prefix']
    assert all(n in values for n in range(1, 2221953)) and 2221953 not in values
    snapshot = json.loads((ROOT / checkpoint['checkpoint']).read_text())
    for key in ('certified_n', 'continuous_prefix', 'first_unresolved', 'good_n', 'solution_rows', 'complete'):
        assert snapshot[key] == checkpoint[key]
    assert hashlib.sha256((ROOT / checkpoint['checkpoint']).read_bytes()).hexdigest() == checkpoint['checkpoint_sha256']
    return {'status': 'K5292_EXPERIMENT_AUDIT_OK', 'n': 2221953,
            'curve_integral_points': len(points), 'known_good_n': 166,
            'noncube_solution_rows': len(solutions), 'continuous_prefix': 2221952,
            'production_changed': False}


def validate_k124848_experiment():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K124848_experiment.json').read_text())
    assert record['status'] == 'K124848_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2279633 and record['delta'] == 17
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 124848 for item in tables)
    curve = json.loads((certificates / 'mordell_K124848_integral.json').read_text())
    assert curve['K'] == 124848 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert points == [[84, -684], [84, 684]]
    assert all(Y * Y == X ** 3 - 124848 for X, Y in points)
    raw_curve = certificates / 'mordell_K124848_integral_sage.txt'
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    classes = json.loads((certificates / 'K124848_class_check.json').read_text())
    assert classes['status'] == 'K124848_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [3, 6838899, 1, 3]
    assert (classes['A'], classes['off'], classes['B'], classes['C'], classes['K']) == (41033394, 51, 12, 867, 124848)
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    assert [[row['X'], row['Y']] for row in classes['point_checks']] == points
    assert [row['U_minus_offset'] for row in classes['point_checks']] == [-108, 6]
    assert all(row['s'] == 7 for row in classes['point_checks'])
    assert classes['point_checks'][0]['exclusion'] == 'nonpositive_N'
    assert classes['point_checks'][1]['exclusion'] == 'N_not_divisible_by_A'
    assert 6 % classes['A'] != 0
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K124848_DESCENT_CERTIFIED' and target['n'] == 2279633
    assert target['after'] == 0 and not target['solutions']
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (169, 122, 548, 68927)
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2279633) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=124848 points=2') == 1
    assert 'CUBE_DESCENT n=2279633 delta=17 cases=6 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==124848,return([[84,-684],[84,684]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    baseline_path = ROOT / record['baseline']['certificate']
    baseline = json.loads(baseline_path.read_text())
    assert hashlib.sha256(baseline_path.read_bytes()).hexdigest() == record['baseline']['certificate_sha256']
    assert baseline['base'] == target['base'] and baseline['strong'] == target['strong']
    assert baseline['ne'] == 550 and baseline['after'] == 1 and baseline['time_ms'] == 997191
    baseline_proof = historical_proof(ROOT / baseline['certificate'], 2279633)
    assert single_success(baseline_proof.read_text(), 2279633)
    assert not parse_solutions(baseline_proof.read_text())
    assert gp_log_is_clean(baseline_proof.with_suffix('.log'))
    assert math.isclose(record['gp_time_ratio'], 997191 / 68927)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K124848_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    assert regression['known_noncube_good']['n'] == 23
    assert regression['known_noncube_good']['solution_rows'] == 26
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(ROOT / small['file'].replace('.txt', '.log'))
    assert hashlib.sha256(small_text.encode()).hexdigest() == small['sha256']
    expected = {tuple(map(int, line.split('\t')[:3])) for line in (ROOT / 'data' / 'noncube_solutions.tsv').read_text().splitlines()[1:]}
    assert parse_solutions(small_text) == {row for row in expected if row[0] <= 1000}
    good = regression['known_noncube_good']
    good_text = (ROOT / good['file']).read_text()
    assert hashlib.sha256(good_text.encode()).hexdigest() == good['sha256']
    assert gp_log_is_clean(ROOT / good['file'].replace('.txt', '.log'))
    solutions = parse_solutions(good_text)
    expected.update(((1997568, 1108621, 283954536), (2249390, 2984768, 551564585)))
    assert solutions == expected and len(solutions) == 26
    assert len({n for n, _, _ in solutions}) == 23
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K124848_EXPERIMENT_AUDIT_OK', 'n': 2279633,
            'curve_integral_points': len(points), 'gp_time_ratio': record['gp_time_ratio'],
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_k243_experiment():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K243_experiment.json').read_text())
    assert record['status'] == 'K243_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2297807 and record['delta'] == 18
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 243 for item in tables)
    curve = json.loads((certificates / 'mordell_K243_integral.json').read_text())
    assert curve['K'] == 243 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert points == [[7, -10], [7, 10]]
    assert all(Y * Y == X ** 3 - 243 for X, Y in points)
    raw_curve = certificates / 'mordell_K243_integral_sage.txt'
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    classes = json.loads((certificates / 'K243_class_check.json').read_text())
    assert classes['status'] == 'K243_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [1, 2297807, 1, 1]
    assert (classes['A'], classes['off'], classes['B'], classes['C'], classes['K']) == (2297807, 27, 1, 243, 243)
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    assert [[row['X'], row['Y']] for row in classes['point_checks']] == points
    assert [row['U_minus_offset'] for row in classes['point_checks']] == [-37, -17]
    assert all(row['s'] == 7 and row['exclusion'] == 'nonpositive_N' for row in classes['point_checks'])
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K243_DESCENT_CERTIFIED' and target['n'] == 2297807
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (119, 119, 3156, 55531)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2297807) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=243 points=2') == 1
    assert 'CUBE_DESCENT n=2297807 delta=18 cases=2 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==243,return([[7,-10],[7,10]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K243_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(ROOT / small['file'].replace('.txt', '.log'))
    assert hashlib.sha256(small_text.encode()).hexdigest() == small['sha256']
    expected = {tuple(map(int, line.split('\t')[:3])) for line in (ROOT / 'data' / 'noncube_solutions.tsv').read_text().splitlines()[1:]}
    assert parse_solutions(small_text) == {row for row in expected if row[0] <= 1000}
    good = regression['known_noncube_good']
    good_text = (ROOT / good['file']).read_text()
    assert hashlib.sha256(good_text.encode()).hexdigest() == good['sha256']
    assert gp_log_is_clean(ROOT / good['file'].replace('.txt', '.log'))
    solutions = parse_solutions(good_text)
    expected.update(((1997568, 1108621, 283954536), (2249390, 2984768, 551564585)))
    assert solutions == expected and len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    comparison = json.loads((certificates / 'K243_standard_comparison.json').read_text())
    assert comparison['status'] == 'EXPERIMENT_COMPLETE_BASELINE_TIMEOUT_NOT_A_CERTIFICATE'
    baseline = comparison['baseline']
    baseline_path = ROOT / baseline['output']
    assert not single_success(baseline_path.read_text(), 2297807)
    assert gp_log_is_clean(baseline_path.with_suffix('.log'))
    assert hashlib.sha256(baseline_path.read_bytes()).hexdigest() == baseline['output_sha256']
    assert hashlib.sha256(baseline_path.with_suffix('.log').read_bytes()).hexdigest() == baseline['log_sha256']
    assert baseline['timeout_seconds'] == 1800 and not baseline['used_for_classification']
    assert comparison['experiment']['certificate'] == record['target_certificate']
    assert comparison['experiment']['certificate_sha256'] == record['target_certificate_sha256']
    assert comparison['experiment']['used_for_classification']
    return {'status': 'K243_EXPERIMENT_AUDIT_OK', 'n': 2297807,
            'curve_integral_points': len(points), 'time_ms': target['time_ms'],
            'baseline_timeout_seconds': baseline['timeout_seconds'],
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_k243_2461103_experiment():
    validate_k243_experiment()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K243_2461103_experiment.json').read_text())
    assert record['status'] == 'K243_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2461103 and record['delta'] == 18
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 243 for item in tables)
    curve = json.loads((certificates / 'mordell_K243_integral.json').read_text())
    assert curve['rank_bounds'] == [1, 1] and curve['torsion_order'] == 1
    assert curve['saturation_index'] == 1 and len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert points == [[7, -10], [7, 10]]
    raw_curve = certificates / 'mordell_K243_integral_sage.txt'
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    classes = json.loads((certificates / 'K243_2461103_class_check.json').read_text())
    assert classes['status'] == 'K243_2461103_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [1, 2461103, 1, 1]
    assert (classes['A'], classes['off'], classes['B'], classes['C'], classes['K']) == (2461103, 27, 1, 243, 243)
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    assert [[row['X'], row['Y']] for row in classes['point_checks']] == points
    assert [row['U_minus_offset'] for row in classes['point_checks']] == [-37, -17]
    assert all(row['s'] == 7 and row['exclusion'] == 'nonpositive_N' for row in classes['point_checks'])
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K243_DESCENT_CERTIFIED' and target['n'] == 2461103
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (148, 148, 8636, 81488)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2461103) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=243 points=2') == 1
    assert 'CUBE_DESCENT n=2461103 delta=18 cases=2 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==243,return([[7,-10],[7,10]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K243_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(ROOT / small['file'].replace('.txt', '.log'))
    good = regression['known_noncube_good']
    good_text = (ROOT / good['file']).read_text()
    assert gp_log_is_clean(ROOT / good['file'].replace('.txt', '.log'))
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K243_2461103_EXPERIMENT_AUDIT_OK', 'n': 2461103,
            'time_ms': target['time_ms'], 'noncube_solution_rows': len(solutions),
            'production_changed': False}


def validate_experimental_union():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'experimental_union_regression.json').read_text())
    assert record['status'] == 'EXPERIMENTAL_UNION_REGRESSION_ALL23_PASSED'
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    expected = [124848, 243, 121203, 1005723, 59862267, 5483457027,
                293907, 3984495408, 109191267, 41381388, 8993016003]
    assert record['experimental_curve_count'] == len(expected) == 11
    assert [item['K'] for item in record['curves']] == expected
    for item in record['curves']:
        path = ROOT / item['certificate']
        curve = json.loads(path.read_text())
        K = item['K']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        assert curve['K'] == K and curve['rank_bounds'] == [item['rank'], item['rank']]
        assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
        assert len(curve['saturated_basis']) == item['rank']
        assert len(curve['integral_points']) == item['integral_points']
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert all(y * y == x ** 3 - K for x, y in curve['integral_points'])
        raw = path.with_name(path.stem + '_sage.txt')
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').read_text()
    solver = ROOT / record['solver']
    base = ROOT / record['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == record['base_source_sha256']
    addition = b'''  if(K==124848,return([[84,-684],[84,684]]));
  if(K==243,return([[7,-10],[7,10]]));
  if(K==121203,return(-1));
  if(K==1005723,return([[579,-13896],[579,13896]]));
  if(K==59862267,return(-1));
  if(K==5483457027,return(-1));
  if(K==293907,return(-1));
  if(K==3984495408,return(-1));
  if(K==109191267,return(-1));
  if(K==41381388,return(-1));
  if(K==8993016003,return(-1));
'''
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    small = record['first1000']
    small_path = ROOT / small['file']
    small_text = small_path.read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = record['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'EXPERIMENTAL_UNION_AUDIT_OK', 'experimental_curve_count': 11,
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_k243_2544209_experiment():
    validate_k243_2461103_experiment()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K243_2544209_experiment.json').read_text())
    assert record['status'] == 'K243_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2544209 and record['delta'] == 18
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    assert not record['baseline_used_for_speedup'] and record['gp_time_ratio'] is None
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 243 for item in tables)
    curve = json.loads((certificates / 'mordell_K243_integral.json').read_text())
    assert curve['rank_bounds'] == [1, 1] and curve['torsion_order'] == 1
    assert curve['saturation_index'] == 1 and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert points == [[7, -10], [7, 10]]
    classes = json.loads((certificates / 'K243_2544209_class_check.json').read_text())
    assert classes['status'] == 'K243_2544209_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [1, 2544209, 1, 1]
    assert (classes['A'], classes['off'], classes['B'], classes['C'], classes['K']) == (2544209, 27, 1, 243, 243)
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    assert [[row['X'], row['Y']] for row in classes['point_checks']] == points
    assert [row['U_minus_offset'] for row in classes['point_checks']] == [-37, -17]
    assert all(row['s'] == 7 and row['exclusion'] == 'nonpositive_N' for row in classes['point_checks'])
    previous = ROOT / classes['previous_unresolved_source']
    previous_text = previous.read_text()
    assert previous_text.count('CUBE_DESCENT n=2544209 delta=18 cases=2 unresolved=[[1, 2544209, 1, 1]]') == 1
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
    raw_curve = certificates / 'mordell_K243_integral_sage.txt'
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K243_DESCENT_CERTIFIED' and target['n'] == 2544209
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (76, 76, 1889, 40833)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2544209) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=243 points=2') == 1
    assert 'CUBE_DESCENT n=2544209 delta=18 cases=2 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==243,return([[7,-10],[7,10]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K243_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    return {'status': 'K243_2544209_EXPERIMENT_AUDIT_OK', 'n': 2544209,
            'time_ms': target['time_ms'], 'newly_certified': True,
            'shared_regression_verified': True, 'production_changed': False}


def validate_experimental_union2():
    validate_experimental_union()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'experimental_union2_regression.json').read_text())
    assert record['status'] == 'EXPERIMENTAL_UNION2_REGRESSION_ALL23_PASSED'
    assert record['experimental_curve_count'] == 13 and record['added_curve_count'] == 2
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    assert [(item['K'], item['rank']) for item in record['curves']] == [(17328, 1), (1083, 2)]
    for item in record['curves']:
        path = ROOT / item['certificate']
        curve = json.loads(path.read_text())
        K = item['K']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        assert curve['K'] == K and curve['rank_bounds'] == [item['rank'], item['rank']]
        assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == item['rank']
        assert len(curve['integral_points']) == item['integral_points'] == 2
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert all(y * y == x ** 3 - K for x, y in curve['integral_points'])
        raw = path.with_name(path.stem + '_sage.txt')
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').read_text()
    solver = ROOT / record['solver']
    base = ROOT / record['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == record['base_source_sha256']
    addition = (b'  if(K==17328,return([[28,-68],[28,68]]));\n'
                b'  if(K==1083,return([[19,-76],[19,76]]));\n')
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    small = record['first1000']
    small_path = ROOT / small['file']
    small_text = small_path.read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = record['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'EXPERIMENTAL_UNION2_AUDIT_OK', 'experimental_curve_count': 13,
            'added_curve_count': 2, 'noncube_solution_rows': len(solutions),
            'production_changed': False}


def validate_family_dual(K, n):
    validate_even_delta_family()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / f'K{K}_{n}_experiment.json').read_text())
    assert record['status'] == f'K{K}_{n}_DUAL_PATH_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == n and record['K'] == K
    assert not record['newly_certified'] and record['baseline_used_for_speedup']
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    selector_path = ROOT / record['selector']
    assert hashlib.sha256(selector_path.read_bytes()).hexdigest() == record['selector_sha256']
    selector = json.loads(selector_path.read_text())
    entry = next(item for item in selector['candidates'] if item['n'] == n)
    assert K in {item['K'] for item in entry['matching_classes']}
    classes_path = ROOT / record['class_certificate']
    assert hashlib.sha256(classes_path.read_bytes()).hexdigest() == record['class_certificate_sha256']
    classes = json.loads(classes_path.read_text())
    assert classes['status'] == 'FAMILY_CLASSES_EXCLUDED' and classes['n'] == n
    assert not classes['whole_integer_certificate']
    previous = ROOT / classes['previous_unresolved_source']
    assert previous == ROOT / entry['source']
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256'] == entry['source_sha256']
    previous_text = previous.read_text()

    def cube_value(value):
        low, high = 0, 1
        while high ** 3 < value:
            high *= 2
        while high - low > 1:
            middle = (low + high) // 2
            if middle ** 3 < value:
                low = middle
            else:
                high = middle
        return low if low ** 3 == value else high

    assert K in {item['K'] for item in classes['classes']}
    for item in classes['classes']:
        delta = item['delta']
        g, a, b, c = item['class_g_a_b_c']
        if delta % 2 == 0:
            expected = (g * a, 3 * delta // 2, g * b, 3 * delta ** 2 // 4)
        else:
            expected = (2 * g * a, 3 * delta, 4 * g * b, 3 * delta ** 2)
        assert (item['A'], item['off'], item['B'], item['C']) == expected
        assert item['K'] == item['B'] ** 2 * item['C']
        prefix = f'CUBE_DESCENT n={n} delta={delta} '
        lines = [line for line in previous_text.splitlines() if line.startswith(prefix)]
        assert len(lines) == 1
        assert item['class_g_a_b_c'] in json.loads(lines[0].split(' unresolved=', 1)[1])
        curve_path = ROOT / item['curve_certificate']
        assert hashlib.sha256(curve_path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(curve_path.read_text())
        rank = curve['rank_bounds'][1]
        assert curve['K'] == item['K'] and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        raw = curve_path.with_name(curve_path.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').read_text()
        points = curve['integral_points']
        assert [[row['X'], row['Y']] for row in item['point_checks']] == points
        survivors = []
        for X, Y in points:
            B, A, offset = item['B'], item['A'], item['off']
            if X % B or Y % B:
                continue
            s, U = X // B, Y // B
            N = U - offset
            if s <= 0 or N <= 0 or N % A:
                continue
            r = N // A
            if cube_value(r) ** 3 != r:
                continue
            p, q = delta + g * a * r, c * cube_value(r) * s
            if p ** 3 - n * q ** 3 == delta ** 3:
                survivors.append((r, s, p, q))
        assert not survivors and not item['survivors'] and item['EXCLUDE_CLASS'] == 1
        for row in item['point_checks']:
            X, Y = row['X'], row['Y']
            assert Y * Y == X ** 3 - item['K']
            if X % item['B'] or Y % item['B']:
                assert row['exclusion'] == 'coordinate_not_divisible_by_B'
                continue
            assert (row['s'], row['U'], row['U_minus_offset']) == (X // item['B'], Y // item['B'], Y // item['B'] - item['off'])
            if row['U_minus_offset'] <= 0:
                assert row['exclusion'] in ('nonpositive_s', 'nonpositive_N')
            elif row['U_minus_offset'] % item['A']:
                assert row['exclusion'] == 'N_not_divisible_by_A'
            else:
                r = row['U_minus_offset'] // item['A']
                if cube_value(r) ** 3 != r:
                    assert row['exclusion'] == 'N_over_A_not_cube'
                else:
                    assert row['exclusion'] == 'original_descent_equation_not_reconstructed'
    target_path = ROOT / record['target_certificate']
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    target = json.loads(target_path.read_text())
    assert target['status'] == 'FAMILY_DUAL_PATH_CERTIFIED' and target['n'] == n and target['K'] == K
    assert not target['newly_certified'] and target['after'] == 0 and not target['solutions']
    assert target['class_certificate_sha256'] == record['class_certificate_sha256']
    assert target['source'] == record['solver'] and target['source_sha256'] == record['solver_sha256']
    assert target['regression'] == record['family_regression']
    assert target['regression_sha256'] == record['family_regression_sha256']
    assert hashlib.sha256((ROOT / target['family_certificate']).read_bytes()).hexdigest() == target['family_certificate_sha256']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, n) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    line = next(line for line in text.splitlines() if line.startswith(f'SEARCH_OK {n} '))
    actual = {key: int(value) for key, value in (field.split('=', 1) for field in line.split()[2:] if '=' in field)}
    assert (actual['base'], actual['strong'], actual['ne'], actual['after'], actual['time']) == (target['base'], target['strong'], target['ne'], target['after'], target['time_ms'])
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    baseline = record['baseline']
    baseline_proof = historical_proof(ROOT / baseline['certificate'], target['n'])
    baseline_text = baseline_proof.read_text()
    assert single_success(baseline_text, n) and gp_log_is_clean(baseline_proof.with_suffix('.log'))
    assert not parse_solutions(baseline_text)
    line = next(line for line in baseline_text.splitlines() if line.startswith(f'SEARCH_OK {n} '))
    before = {key: int(value) for key, value in (field.split('=', 1) for field in line.split()[2:] if '=' in field)}
    assert all(baseline[key] == before[key] for key in ('base', 'strong', 'ne', 'after', 'time'))
    assert before['base'] == actual['base'] and before['strong'] == actual['strong']
    assert hashlib.sha256(baseline_proof.read_bytes()).hexdigest() == baseline['certificate_sha256']
    assert hashlib.sha256(baseline_proof.with_suffix('.log').read_bytes()).hexdigest() == baseline['log_sha256']
    assert math.isclose(record['gp_time_ratio'], before['time'] / actual['time'])
    return {'status': f'K{K}_{n}_DUAL_PATH_AUDIT_OK', 'n': n, 'K': K,
            'baseline_ms': before['time'], 'family_ms': actual['time'],
            'gp_time_ratio': record['gp_time_ratio'], 'newly_certified': False}


def validate_even_delta_extended():
    validate_even_delta_family()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'even_delta_extended_regression.json').read_text())
    assert record['status'] == 'EXTENDED_FAMILY_REGRESSION_ALL23_PASSED'
    assert record['curve_count'] == 16 and not record['used_for_classification']
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    base_path = ROOT / record['base_certificate']
    assert hashlib.sha256(base_path.read_bytes()).hexdigest() == record['base_certificate_sha256']
    base = json.loads(base_path.read_text())
    assert base['status'] == 'EXTENDED_FAMILY_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] + base['nonempty_integral_curves'] == 16
    assert (base['empty_integral_curves'], base['nonempty_integral_curves']) == (15, 1)
    assert base['total_experimental_curve_count'] == 59 and base['total_table_entries'] == 77
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    assert hashlib.sha256((ROOT / base['base_certificate']).read_bytes()).hexdigest() == base['base_certificate_sha256']
    rank_scan = ROOT / 'work' / 'even_delta_extended_rank_scan.txt'
    lines = rank_scan.read_text().splitlines()
    assert len([line for line in lines if line.startswith('SMALLK t=')]) == 39
    assert lines.count('SMALLK_SCAN_FINISHED') == 1
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    scan_path = ROOT / 'work' / 'even_delta_extended_integral_scan.json'
    scan = json.loads(scan_path.read_text())
    assert scan['status'] == 'CANDIDATE_SCAN_NOT_A_CLASSIFICATION'
    assert scan['finished'] == 17 and scan['incomplete'] == 1 and scan['reused_certificates'] == 17
    assert not scan['production_changed']
    assert hashlib.sha256(scan_path.read_bytes()).hexdigest() == base['integral_scan_sha256']
    incomplete = next(item for item in scan['curves'] if item['K'] == 31827)
    assert incomplete['status'] == 'incomplete' and not incomplete['used_for_classification']
    assert not (certificates / 'mordell_K31827_integral.json').exists()
    assert (certificates / 'mordell_K31827_integral_sage.txt').read_text().splitlines()[0] == 'RANK_BOUNDS (0, 2)'
    candidate_path = ROOT / base['candidate_file']
    assert hashlib.sha256(candidate_path.read_bytes()).hexdigest() == base['candidate_file_sha256']
    candidates = json.loads(candidate_path.read_text())
    assert candidates['status'] == 'EXTENDED_CURVE_CANDIDATES_NOT_A_CLASSIFICATION'
    assert candidates['rank_scan_sha256'] == base['rank_scan_sha256']
    assert candidates['integral_scan_sha256'] == base['integral_scan_sha256']
    assert [item['K'] for item in candidates['not_universally_excluded']] == [34992]
    expected_K = [20172, 22707, 23232, 23763, 26508, 27075, 30603, 31212,
                  33075, 33708, 34347, 36300, 38307, 39675, 41067, 42483]
    assert [item['K'] for item in base['curves']] == expected_K
    addition = b''
    for item in base['curves']:
        t, K = item['t'], item['K']
        delta = 2 * t
        assert 82 <= t <= 120 and item['delta'] == delta and K == item['C'] == 3 * t * t
        assert item['A'] == 'n' and item['B'] == 1 and item['offset'] == 3 * t
        assert item['class_g_a_b_c'] == '[1,n,1,1]' and not item['whole_integer_certificate']
        path = ROOT / item['curve_certificate']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(path.read_text())
        rank = item['rank']
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        points = curve['integral_points']
        assert len(points) == item['integral_points']
        assert all(X > 0 and Y * Y == X ** 3 - K for X, Y in points)
        positive = sorted(Y - 3 * t for X, Y in points if Y - 3 * t > 0)
        assert positive == item['positive_offsets']
        assert not positive or max(positive) <= delta
        raw = path.with_name(path.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert f'INTEGRAL_POINTS {points}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').read_text()
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    previous = ROOT / base['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256'] == record['solver_sha256']
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    small = record['first1000']
    small_path = ROOT / small['file']
    assert successful_output(small_path.read_text(), 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_path.read_text())) == small['solution_rows'] == 11
    good = record['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'EXTENDED_FAMILY_AUDIT_OK', 'curve_count': 16,
            'empty_integral_curves': 15, 'nonempty_integral_curves': 1,
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_targeted_family():
    validate_even_delta_extended()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'targeted_family_regression.json').read_text())
    assert record['status'] == 'TARGETED_FAMILY_REGRESSION_ALL23_PASSED'
    assert record['curve_count'] == 11 and not record['used_for_classification']
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    base_path = ROOT / record['base_certificate']
    assert hashlib.sha256(base_path.read_bytes()).hexdigest() == record['base_certificate_sha256']
    base = json.loads(base_path.read_text())
    assert base['status'] == 'TARGETED_FAMILY_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] + base['nonempty_integral_curves'] == 11
    assert (base['empty_integral_curves'], base['nonempty_integral_curves']) == (3, 8)
    assert base['total_experimental_curve_count'] == 70 and base['total_table_entries'] == 88
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    assert hashlib.sha256((ROOT / base['base_certificate']).read_bytes()).hexdigest() == base['base_certificate_sha256']
    histogram = json.loads((ROOT / base['histogram']).read_text())
    assert histogram['status'] == 'DESCENT_CONSTANT_HISTOGRAM_NOT_A_CLASSIFICATION'
    assert histogram['examined_n'] == 500000 and histogram['distinct_K'] == 5049
    assert not histogram['used_for_classification']
    assert hashlib.sha256((ROOT / base['histogram']).read_bytes()).hexdigest() == base['histogram_sha256']
    rank_scan = ROOT / base['rank_scan']
    lines = rank_scan.read_text().splitlines()
    assert len([line for line in lines if line.startswith('TARGET_K ')]) == 10
    assert lines.count('TARGET_RANK_SCAN_FINISHED') == 1
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    scan_path = ROOT / base['integral_scan']
    scan = json.loads(scan_path.read_text())
    assert scan['status'] == 'CANDIDATE_SCAN_NOT_A_CLASSIFICATION'
    assert scan['finished'] == 10 and scan['incomplete'] == 0 and scan['reused_certificates'] == 1
    assert not scan['production_changed']
    assert hashlib.sha256(scan_path.read_bytes()).hexdigest() == base['integral_scan_sha256']
    expected_K = [13467, 286443, 415152, 665523, 798768, 1037232, 1202067,
                  1939248, 2162403, 2696112, 3577392]
    assert [item['K'] for item in base['curves']] == expected_K
    assert 31827 not in expected_K and 'if(K==31827' not in (ROOT / base['solver']).read_text()
    addition = b''
    for item in base['curves']:
        K = item['K']
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        path = ROOT / item['curve_certificate']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(path.read_text())
        rank = item['rank']
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        points = curve['integral_points']
        assert len(points) == item['integral_points']
        assert all(X > 0 and Y * Y == X ** 3 - K for X, Y in points)
        raw = path.with_name(path.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert f'INTEGRAL_POINTS {points}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').is_file() or not raw.with_suffix('.log').read_text()
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    previous = ROOT / base['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256'] == record['solver_sha256']
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    small = record['first1000']
    small_path = ROOT / small['file']
    assert successful_output(small_path.read_text(), 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_path.read_text())) == small['solution_rows'] == 11
    good = record['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'TARGETED_FAMILY_AUDIT_OK', 'curve_count': 11,
            'empty_integral_curves': 3, 'nonempty_integral_curves': 8,
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_targeted_family_v2():
    validate_targeted_family()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base_path = certificates / 'targeted_family_v2.json'
    base = json.loads(base_path.read_text())
    assert base['status'] == 'TARGETED_FAMILY_V2_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] + base['nonempty_integral_curves'] == 9
    assert (base['empty_integral_curves'], base['nonempty_integral_curves']) == (4, 5)
    assert base['total_experimental_curve_count'] == 79 and base['total_table_entries'] == 97
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    histogram = json.loads((ROOT / base['histogram']).read_text())
    assert histogram['status'] == 'DESCENT_CONSTANT_HISTOGRAM_NOT_A_CLASSIFICATION'
    assert histogram['examined_n'] == 500000 and histogram['distinct_K'] == 771
    assert not histogram['used_for_classification']
    assert hashlib.sha256((ROOT / base['histogram']).read_bytes()).hexdigest() == base['histogram_sha256']
    rank_scan = ROOT / base['rank_scan']
    lines = rank_scan.read_text().splitlines()
    assert len([line for line in lines if line.startswith('TARGET_K ')]) == 10
    assert not any(line.startswith(('TARGET_K_UNCERTAIN', 'TARGET_K_ERROR')) for line in lines)
    assert lines.count('TARGET_RANK_SCAN_FINISHED') == 1
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    scan_path = ROOT / base['integral_scan']
    scan = json.loads(scan_path.read_text())
    assert scan['status'] == 'CANDIDATE_SCAN_NOT_A_CLASSIFICATION'
    assert scan['finished'] == 9 and scan['incomplete'] == 1 and scan['reused_certificates'] == 1
    assert scan['source'] == base['rank_scan'] and scan['source_sha256'] == base['rank_scan_sha256']
    assert not scan['production_changed']
    assert hashlib.sha256(scan_path.read_bytes()).hexdigest() == base['integral_scan_sha256']
    incomplete = next(item for item in scan['curves'] if item['status'] != 'finished')
    assert incomplete['K'] == 118803 and not incomplete['used_for_classification']
    unresolved = certificates / 'mordell_K118803_integral_sage.txt'
    assert unresolved.read_text().splitlines()[0] == 'RANK_BOUNDS (0, 2)'
    assert not (certificates / 'mordell_K118803_integral.json').exists()
    expected_K = sorted([13872, 401868, 591408, 433200, 1415907, 2312652,
                         4064688, 4583088, 224571312])
    assert [item['K'] for item in base['curves']] == expected_K
    assert 118803 not in expected_K and 'if(K==118803' not in (ROOT / base['solver']).read_text()
    addition = b''
    for item in base['curves']:
        K = item['K']
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        path = ROOT / item['curve_certificate']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(path.read_text())
        rank = item['rank']
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        points = curve['integral_points']
        assert len(points) == item['integral_points']
        assert all(X > 0 and Y * Y == X ** 3 - K for X, Y in points)
        raw = path.with_name(path.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert f'INTEGRAL_POINTS {points}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression()
    return {'status': 'TARGETED_FAMILY_V2_AUDIT_OK', 'curve_count': 9,
            'empty_integral_curves': 4, 'nonempty_integral_curves': 5,
            'total_experimental_curve_count': 79, 'total_table_entries': 97,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v3():
    validate_targeted_family_v2()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    from certify_targeted_n import cube_value
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v3.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V3_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 0
    assert base['nonempty_integral_curves'] == 1
    assert base['total_experimental_curve_count'] == 80 and base['total_table_entries'] == 98
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    assert hashlib.sha256((ROOT / base['histogram']).read_bytes()).hexdigest() == base['histogram_sha256']
    rank_scan = ROOT / base['rank_scan']
    lines = rank_scan.read_text().splitlines()
    assert len(lines) == 2 and lines[0].startswith('TARGET_K 49923 [2, 2, 0, ')
    assert lines[1] == 'TARGET_RANK_SCAN_FINISHED'
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    assert len(base['curves']) == 1
    item = base['curves'][0]
    assert item['K'] == 49923 and item['rank'] == 2 and item['integral_points'] == 4
    assert not item['generic_minimal_class_excluded'] and item['generic_exception_n'] == [432107]
    assert not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert hashlib.sha256(certificate.read_bytes()).hexdigest() == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == 49923 and curve['rank_bounds'] == [2, 2]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis']
    assert len(curve['saturated_basis']) == 2 and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert all(Y * Y == X ** 3 - 49923 for X, Y in points)
    raw = certificate.with_name(certificate.stem + '_sage.txt')
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
    assert f'INTEGRAL_POINTS {points}' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
    exception_path = ROOT / base['generic_exception_certificate']
    assert hashlib.sha256(exception_path.read_bytes()).hexdigest() == base['generic_exception_certificate_sha256']
    exception = json.loads(exception_path.read_text())
    assert exception['status'] == 'FINITE_MINIMAL_CLASS_EXCEPTIONS_NOT_UNIVERSAL'
    assert exception['K'] == 49923 and exception['t'] == 129 and exception['delta'] == 258
    assert exception['offset'] == 387 and exception['integral_points'] == points
    assert exception['exception_analysis_complete']
    assert not exception['generic_minimal_class_excluded'] and not exception['whole_integer_certificate']
    positive = sorted(Y - 387 for X, Y in points if Y - 387 > 0)
    assert positive == exception['positive_offsets'] == [432107]
    candidates = []
    for N in positive:
        for n in range(1, N + 1):
            if N % n or n <= 258:
                continue
            r = N // n
            if cube_value(r) ** 3 != r:
                continue
            s = next(X for X, Y in points if Y - 387 == N)
            p, q = 258 + n * r, r * s
            if p ** 3 - n * q ** 3 == 258 ** 3:
                candidates.append({'n': n, 'N': N, 'r': r, 's': s, 'p': p, 'q': q,
                                   'equation_lhs': p ** 3 - n * q ** 3 - 258 ** 3})
    assert candidates == exception['exception_candidates']
    assert candidates == [{'n': 432107, 'N': 432107, 'r': 1, 's': 5719,
                           'p': 432365, 'q': 5719, 'equation_lhs': 0}]
    assert exception['minimal_class_excluded_except_n'] == [432107]
    table = str(points).replace(' ', '')
    addition = f'  if(K==49923,return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v3')
    return {'status': 'TARGETED_FAMILY_V3_AUDIT_OK', 'curve_count': 1,
            'generic_minimal_class_excluded': False, 'exception_n': [432107],
            'total_experimental_curve_count': 80, 'total_table_entries': 98,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v4():
    validate_targeted_family_v3()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v4.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V4_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] + base['nonempty_integral_curves'] == 8
    assert (base['empty_integral_curves'], base['nonempty_integral_curves']) == (5, 3)
    assert base['total_experimental_curve_count'] == 88 and base['total_table_entries'] == 106
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    assert hashlib.sha256((ROOT / base['histogram']).read_bytes()).hexdigest() == base['histogram_sha256']
    candidates_path = ROOT / base['candidate_file']
    candidates = json.loads(candidates_path.read_text())
    assert candidates['status'] == 'CANDIDATES_NOT_A_CLASSIFICATION'
    assert len(candidates['candidates']) == 10
    assert hashlib.sha256(candidates_path.read_bytes()).hexdigest() == base['candidate_file_sha256']
    rank_scan = ROOT / base['rank_scan']
    lines = rank_scan.read_text().splitlines()
    assert len([line for line in lines if line.startswith('TARGET_K ')]) == 10
    assert not any(line.startswith(('TARGET_K_UNCERTAIN', 'TARGET_K_ERROR')) for line in lines)
    assert lines.count('TARGET_RANK_SCAN_FINISHED') == 1
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    scan_path = ROOT / base['integral_scan']
    scan = json.loads(scan_path.read_text())
    assert scan['status'] == 'CANDIDATE_SCAN_NOT_A_CLASSIFICATION'
    assert scan['finished'] == 8 and scan['incomplete'] == 2 and scan['reused_certificates'] == 0
    assert scan['source'] == base['rank_scan'] and scan['source_sha256'] == base['rank_scan_sha256']
    assert not scan['production_changed']
    assert hashlib.sha256(scan_path.read_bytes()).hexdigest() == base['integral_scan_sha256']
    incomplete = {item['K'] for item in scan['curves'] if item['status'] != 'finished'}
    assert incomplete == {747003, 8803107}
    for K, bounds in ((747003, '(0, 2)'), (8803107, '(1, 3)')):
        raw = certificates / f'mordell_K{K}_integral_sage.txt'
        assert raw.read_text().splitlines()[0] == f'RANK_BOUNDS {bounds}'
        assert not (certificates / f'mordell_K{K}_integral.json').exists()
        assert f'if(K=={K}' not in (ROOT / base['solver']).read_text()
    expected_K = sorted([2544723, 3066363, 4516587, 4922883, 5787963, 6723027,
                         6967728, 8346672])
    assert [item['K'] for item in base['curves']] == expected_K
    addition = b''
    for item in base['curves']:
        K = item['K']
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        path = ROOT / item['curve_certificate']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(path.read_text())
        rank = item['rank']
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        points = curve['integral_points']
        assert len(points) == item['integral_points']
        assert all(X > 0 and Y * Y == X ** 3 - K for X, Y in points)
        raw = path.with_name(path.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert f'INTEGRAL_POINTS {points}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v4')
    return {'status': 'TARGETED_FAMILY_V4_AUDIT_OK', 'curve_count': 8,
            'empty_integral_curves': 5, 'nonempty_integral_curves': 3,
            'total_experimental_curve_count': 88, 'total_table_entries': 106,
            'incomplete_K': sorted(incomplete), 'regression': regression,
            'production_changed': False}


def validate_targeted_family_v5():
    validate_targeted_family_v4()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v5.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V5_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 0
    assert base['nonempty_integral_curves'] == 1
    assert base['total_experimental_curve_count'] == 89 and base['total_table_entries'] == 107
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    assert len(base['curves']) == 1
    item = base['curves'][0]
    assert item['K'] == 118803 and item['rank'] == 2 and item['integral_points'] == 2
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert hashlib.sha256(certificate.read_bytes()).hexdigest() == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == 118803 and curve['rank_bounds'] == [2, 2]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis']
    assert len(curve['saturated_basis']) == 2
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    assert curve['rank_source'] == 'PARI ellrank exact lower and upper bounds; Sage saturation and integral enumeration'
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / curve['pari_rank_evidence']
    assert hashlib.sha256(evidence.read_bytes()).hexdigest() == base['pari_rank_evidence_sha256'] == curve['pari_rank_evidence_sha256']
    assert curve['pari_rank_line'].startswith('TARGET_K 118803 [2, 2, 0,')
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    points = curve['integral_points']
    assert points == [[199, -2786], [199, 2786]]
    assert all(Y * Y == X ** 3 - 118803 for X, Y in points)
    raw = certificate.with_name(certificate.stem + '_sage.txt')
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
    assert raw.read_text().splitlines()[0] == 'PARI_RANK_BOUNDS (2, 2)'
    assert f'INTEGRAL_POINTS {points}' in raw.read_text()
    assert 'SATURATION 1 ' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
    old_raw = ROOT / base['previous_incomplete_raw']
    assert old_raw.read_text().splitlines()[0] == 'RANK_BOUNDS (0, 2)'
    assert hashlib.sha256(old_raw.read_bytes()).hexdigest() == base['previous_incomplete_raw_sha256']
    assert not (certificates / 'mordell_K118803_integral.json').exists()
    addition = f'  if(K==118803,return({str(points).replace(" ", "")}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v5')
    return {'status': 'TARGETED_FAMILY_V5_AUDIT_OK', 'curve_count': 1,
            'rank_source': 'PARI_exact_bounds_and_Sage_saturation',
            'total_experimental_curve_count': 89, 'total_table_entries': 107,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v6():
    validate_targeted_family_v5()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v6.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V6_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 90 and base['total_table_entries'] == 108
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    rank_scan = ROOT / base['rank_scan']
    lines = rank_scan.read_text().splitlines()
    assert len(lines) == 2 and lines[0].startswith('TARGET_K 93141552 [1, 1, 0,')
    assert lines[1] == 'TARGET_RANK_SCAN_FINISHED'
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    assert len(base['curves']) == 1
    item = base['curves'][0]
    assert item['K'] == 93141552 and item['rank'] == 1 and item['integral_points'] == 0
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert hashlib.sha256(certificate.read_bytes()).hexdigest() == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == 93141552 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis']
    assert len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    assert curve['integral_points'] == []
    raw = certificate.with_name(certificate.stem + '_sage.txt')
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
    assert raw.read_text().splitlines()[0] == 'RANK_BOUNDS (1, 1)'
    assert 'INTEGRAL_POINTS []' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
    addition = b'  if(K==93141552,return(-1));\n'
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v6')
    return {'status': 'TARGETED_FAMILY_V6_AUDIT_OK', 'curve_count': 1,
            'empty_integral_curves': 1, 'total_experimental_curve_count': 90,
            'total_table_entries': 108, 'regression': regression,
            'production_changed': False}


def validate_targeted_family_v7():
    validate_targeted_family_v6()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v7.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V7_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 2 and base['empty_integral_curves'] == 2
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 92 and base['total_table_entries'] == 110
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    evidence = ROOT / base['pari_rank_evidence']
    assert hashlib.sha256(evidence.read_bytes()).hexdigest() == base['pari_rank_evidence_sha256']
    assert not evidence.with_suffix('.log').read_text()
    assert [item['K'] for item in base['curves']] == [747003, 8803107]
    addition = b''
    for item in base['curves']:
        K, rank = item['K'], item['rank']
        assert item['integral_points'] == 0
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        certificate = ROOT / item['curve_certificate']
        assert hashlib.sha256(certificate.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert curve['integral_points'] == []
        assert curve['rank_source'] == 'PARI ellrank exact lower and upper bounds; Sage saturation and integral enumeration'
        assert ROOT / curve['pari_rank_evidence'] == evidence
        assert hashlib.sha256(evidence.read_bytes()).hexdigest() == curve['pari_rank_evidence_sha256']
        assert curve['pari_rank_line'].startswith(f'TARGET_K {K} [{rank}, {rank}, 0,')
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        raw = certificate.with_name(certificate.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert raw.read_text().splitlines()[0] == f'PARI_RANK_BOUNDS ({rank}, {rank})'
        assert 'INTEGRAL_POINTS []' in raw.read_text()
        assert 'SATURATION 1 ' in raw.read_text()
        assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
        assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
        old = base['previous_incomplete_raw'][str(K)]
        old_raw = ROOT / old['path']
        assert hashlib.sha256(old_raw.read_bytes()).hexdigest() == old['sha256']
        expected_bounds = '(0, 2)' if K == 747003 else '(1, 3)'
        assert old_raw.read_text().splitlines()[0] == f'RANK_BOUNDS {expected_bounds}'
        assert not (certificates / f'mordell_K{K}_integral.json').exists()
        addition += f'  if(K=={K},return(-1));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v7')
    return {'status': 'TARGETED_FAMILY_V7_AUDIT_OK', 'curve_count': 2,
            'rank_source': 'PARI_exact_bounds_and_Sage_saturation',
            'total_experimental_curve_count': 92, 'total_table_entries': 110,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v8():
    validate_targeted_family_v7()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v8.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V8_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 2 and base['empty_integral_curves'] == 2
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 94 and base['total_table_entries'] == 112
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    assert [item['K'] for item in base['curves']] == [231018144136443, 15093185416914276]
    addition = b''
    for item in base['curves']:
        K, rank = item['K'], item['rank']
        assert item['integral_points'] == 0
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        certificate = ROOT / item['curve_certificate']
        assert hashlib.sha256(certificate.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert curve['integral_points'] == []
        raw = ROOT / item['curve_raw'] if item.get('curve_raw') else certificate.with_name(certificate.stem + '_sage.txt')
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        assert raw.read_text().splitlines()[0] == f'PARI_RANK_BOUNDS ({rank}, {rank})'
        assert 'INTEGRAL_POINTS []' in raw.read_text()
        assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
        assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
        evidence_record = base['pari_rank_evidence'][str(K)]
        evidence = ROOT / evidence_record['path']
        assert hashlib.sha256(evidence.read_bytes()).hexdigest() == evidence_record['sha256']
        assert evidence_record['line'] == curve['pari_rank_line']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert ROOT / curve['pari_rank_evidence'] == evidence
        assert hashlib.sha256(evidence.read_bytes()).hexdigest() == curve['pari_rank_evidence_sha256']
        assert not evidence.with_suffix('.log').read_text()
        if rank == 1:
            assert curve['rank_source'] == 'PARI ellrank exact lower and upper bounds; Sage saturation and integral enumeration'
            assert curve['rank_bounds'] == [1, 1]
        else:
            assert curve['rank_source'] == 'PARI ellrank exact zero bounds and PARI torsion'
            script = ROOT / item['pari_integral_script']
            assert hashlib.sha256(script.read_bytes()).hexdigest() == item['pari_integral_script_sha256'] == curve['pari_integral_script_sha256']
        addition += f'  if(K=={K},return(-1));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    for K in (231018144136443, 15093185416914276):
        for suffix in ('txt', 'log'):
            key = f'{K}.{suffix}'
            old = base['previous_incomplete_raw'][key]
            old_path = ROOT / old['path']
            assert hashlib.sha256(old_path.read_bytes()).hexdigest() == old['sha256']
    old_sage = certificates / 'mordell_K231018144136443_integral_sage.txt'
    assert old_sage.read_text().splitlines()[0] == 'RANK_BOUNDS (1, 1)'
    assert old_sage.read_text().splitlines()[-1] != 'INTEGRAL_ENUMERATION_FINISHED'
    assert 'PARI stack overflows' in (certificates / 'mordell_K15093185416914276_integral_sage.log').read_text()
    regression = validate_regression('targeted_family_v8')
    return {'status': 'TARGETED_FAMILY_V8_AUDIT_OK', 'curve_count': 2,
            'total_experimental_curve_count': 94, 'total_table_entries': 112,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v9():
    validate_targeted_family_v8()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v9.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V9_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 95 and base['total_table_entries'] == 113
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert hashlib.sha256(base_certificate.read_bytes()).hexdigest() == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == base['builder_sha256']
    target = base['target_class']
    n = target['n']
    assert n == 2925103 and target['delta'] == 7
    assert target['class_g_a_b_c'] == [3, 3, n, 3]
    assert (target['A'], target['off'], target['B'], target['C']) == (18, 21, 35101236, 147)
    assert target['K'] == target['B'] ** 2 * target['C'] == 21168 * n * n == 181118225002971312
    assert base['unrelated_curve_experiment_not_used_for_n'] == 15093185416914276
    assert len(base['curves']) == 1
    item = base['curves'][0]
    assert item['K'] == target['K'] and item['rank'] == 0 and item['integral_points'] == 0
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert hashlib.sha256(certificate.read_bytes()).hexdigest() == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == target['K'] and curve['rank_bounds'] == [0, 0]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    assert curve['integral_points'] == []
    assert curve['rank_source'] == 'PARI ellrank exact zero bounds and PARI torsion'
    raw = ROOT / item['curve_raw']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
    assert raw.read_text().splitlines() == ['PARI_RANK_BOUNDS (0, 0)', 'TORSION 1',
                                            'INTEGRAL_POINTS []', 'INTEGRAL_ENUMERATION_FINISHED']
    assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / curve['pari_rank_evidence']
    assert hashlib.sha256(evidence.read_bytes()).hexdigest() == base['pari_rank_evidence_sha256'] == curve['pari_rank_evidence_sha256']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    script = ROOT / item['pari_integral_script']
    assert hashlib.sha256(script.read_bytes()).hexdigest() == item['pari_integral_script_sha256'] == curve['pari_integral_script_sha256']
    addition = f'  if(K=={target["K"]},return(-1));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v9')
    return {'status': 'TARGETED_FAMILY_V9_AUDIT_OK', 'curve_count': 1,
            'target_K': target['K'], 'total_experimental_curve_count': 95,
            'total_table_entries': 113, 'regression': regression,
            'production_changed': False}


def validate_targeted_family_v10():
    validate_targeted_family_v9()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v10.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V10_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 2 and base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 1
    assert base['total_experimental_curve_count'] == 97 and base['total_table_entries'] == 115
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    expected = [(20719152, 2, 9, 83086, 27, 292, 243), (1294947, 1, 18, 41543, 27, 73, 243)]
    assert len(base['target_classes']) == len(expected) == len(base['curves'])
    addition = b''
    tables = table_map()
    assert len(tables) >= 81
    for item, (K, rank, delta, A, off, B, C) in zip(base['curves'], expected):
        target = next(target for target in base['target_classes'] if target['K'] == K)
        assert item['K'] == K and item['rank'] == rank
        assert target['n'] == 3032639 and target['delta'] == delta
        assert target['class_g_a_b_c'] == [1, 41543, 73, 1]
        assert (target['A'], target['off'], target['B'], target['C']) == (A, off, B, C)
        assert target['K'] == B * B * C == K
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert len(curve['integral_points']) == item['integral_points']
        assert tables[K][2] == curve
        points = curve['integral_points']
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
        evidence_record = base['pari_rank_evidence'][str(K)]
        evidence = ROOT / evidence_record['path']
        assert evidence == ROOT / curve['pari_rank_evidence']
        assert digest(evidence) == evidence_record['sha256'] == curve['pari_rank_evidence_sha256']
        assert evidence_record['line'] == curve['pari_rank_line']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert not evidence.with_suffix('.log').read_text()
    assert digest(ROOT / base['solver']) == base['solver_sha256']
    assert digest(ROOT / base['base_certificate']) == base['base_certificate_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert (ROOT / base['solver']).read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    assert digest(ROOT / base['solver']) == base['solver_sha256']
    unrelated = ROOT / base['unrelated_curve_certificate']
    assert digest(unrelated) == base['unrelated_curve_certificate_sha256']
    curve = json.loads(unrelated.read_text())
    assert curve['K'] == base['unrelated_curve_experiment_not_used_for_n'] == 5179788
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED' and curve['integral_points'] == []
    assert curve['K'] not in tables
    raw = unrelated.with_name(unrelated.stem + '_sage.txt')
    assert digest(raw) == base['unrelated_curve_raw_sha256']
    assert 'INTEGRAL_POINTS []' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    regression = validate_regression('targeted_family_v10')
    return {'status': 'TARGETED_FAMILY_V10_AUDIT_OK', 'curve_count': 2,
            'total_experimental_curve_count': 97, 'total_table_entries': 115,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v11():
    validate_targeted_family_v10()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v11.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V11_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 98 and base['total_table_entries'] == 116
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    target = base['target_class']
    n = target['n']
    assert n == 3041749 and target['delta'] == 115
    assert target['class_g_a_b_c'] == [1, n, 1, 1]
    assert (target['A'], target['off'], target['B'], target['C']) == (6083498, 345, 4, 39675)
    K = target['K']
    assert K == target['B'] ** 2 * target['C'] == 634800
    item = base['curves'][0]
    assert item['K'] == K and item['rank'] == 1 and item['integral_points'] == 0
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert digest(certificate) == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == K and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1 and curve['integral_points'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    raw = ROOT / item['curve_raw']
    assert digest(raw) == item['curve_raw_sha256']
    assert 'INTEGRAL_POINTS []' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / curve['pari_rank_evidence']
    assert digest(evidence) == base['pari_rank_evidence_sha256'] == curve['pari_rank_evidence_sha256']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    addition = f'  if(K=={K},return(-1));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    tables = table_map()
    assert len(tables) >= 82 and K in tables
    repair_path = certificates / 'targeted_family_v11_precision_source_repair.json'
    repair = json.loads(repair_path.read_text())
    assert repair['status'] == 'PRECISION_FAILURE_SOURCE_RECOVERED_NOT_A_NEW_CERTIFICATE'
    assert repair['family_certificate'] == 'certificates/targeted_family_v11.json'
    assert repair['family_certificate_sha256'] == digest(certificates / 'targeted_family_v11.json')
    assert repair['label'] == 'default' and not repair['used_for_classification']
    selector = json.loads((ROOT / repair['selector']).read_text())
    assert digest(ROOT / repair['selector']) == repair['selector_sha256']
    classes = json.loads((ROOT / repair['class_certificate']).read_text())
    assert digest(ROOT / repair['class_certificate']) == repair['class_certificate_sha256']
    for label, failure in base['precision_failures'].items():
        path = ROOT / failure['path']
        if label == repair['label']:
            assert failure['path'] == repair['original_reference']['path']
            preserved = repair['preserved_reference']
            assert failure['sha256'] == preserved['sha256']
            path = ROOT / preserved['path']
            entry = selector['candidates'][0]
            assert entry['source'] == preserved['path'] and entry['source_sha256'] == preserved['sha256']
            assert classes['previous_unresolved_source'] == preserved['path']
            assert classes['previous_unresolved_sha256'] == preserved['sha256']
        assert digest(path) == failure['sha256']
        text = path.read_text()
        assert 'THUE_ERROR n=3041749 D=1520875 e_PREC' in text
        assert 'SEARCH_UNRESOLVED 3041749' in text and 'SEARCH_OK 3041749 ' not in text
        assert not failure['used_for_classification'] and gp_log_is_clean(path.with_suffix('.log'))
    regression = validate_regression('targeted_family_v11')
    return {'status': 'TARGETED_FAMILY_V11_AUDIT_OK', 'curve_count': 1,
            'target_K': K, 'total_experimental_curve_count': 98,
            'total_table_entries': 116, 'regression': regression,
            'production_changed': False}


def validate_targeted_family_v12():
    validate_targeted_family_v11()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v12.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V12_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 0
    assert base['nonempty_integral_curves'] == 1
    assert base['total_experimental_curve_count'] == 99 and base['total_table_entries'] == 117
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    K = 20342448
    item = base['curves'][0]
    assert item['K'] == K and item['rank'] == 2 and item['integral_points'] == 10
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert digest(certificate) == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == K and curve['rank_bounds'] == [2, 2]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis']
    assert len(curve['saturated_basis']) == 2 and len(curve['integral_points']) == 10
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    raw = ROOT / item['curve_raw']
    assert digest(raw) == item['curve_raw_sha256']
    assert f'INTEGRAL_POINTS {curve["integral_points"]}' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / curve['pari_rank_evidence']
    assert digest(evidence) == base['pari_rank_evidence_sha256'] == curve['pari_rank_evidence_sha256']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    assert len(base['target_classes']) == 2
    for target, (g, a, b, c) in zip(base['target_classes'], ((1, 32987, 93, 1), (3, 296883, 31, 3))):
        assert target['n'] == 3067791 and target['delta'] == 7
        assert target['class_g_a_b_c'] == [g, a, b, c]
        A, off, C, B = 2 * g * a, 21, 147, 4 * g * b
        assert (target['A'], target['off'], target['B'], target['C']) == (A, off, B, C)
        assert target['K'] == B * B * C == K
    table = str(curve['integral_points']).replace(' ', '')
    addition = f'  if(K=={K},return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    tables = table_map()
    assert len(tables) >= 83 and K in tables
    regression = validate_regression('targeted_family_v12')
    return {'status': 'TARGETED_FAMILY_V12_AUDIT_OK', 'curve_count': 1,
            'target_K': K, 'total_experimental_curve_count': 99,
            'total_table_entries': 117, 'regression': regression,
            'production_changed': False}


def validate_targeted_family_v13():
    validate_targeted_family_v12()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v13.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V13_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 2 and base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 1
    assert base['total_experimental_curve_count'] == 101 and base['total_table_entries'] == 119
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    expected = [(470448, 1, 3117203, 99, 6234406, 297, 4, 29403),
                (1169817154203, 0, 3122255, 2, 5, 3, 624451, 3)]
    assert len(base['target_classes']) == len(expected) == len(base['curves'])
    addition = b''
    tables = table_map()
    assert len(tables) >= 85
    for item, (K, rank, n, delta, A, off, B, C) in zip(base['curves'], expected):
        target = next(target for target in base['target_classes'] if target['K'] == K)
        assert item['K'] == K and item['rank'] == rank
        assert target['n'] == n and target['delta'] == delta
        assert target['class_g_a_b_c'] == ([1, n, 1, 1] if n == 3117203 else [1, 5, 624451, 1])
        assert (target['A'], target['off'], target['B'], target['C']) == (A, off, B, C)
        assert target['K'] == B * B * C == K
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert len(curve['integral_points']) == item['integral_points']
        assert tables[K][2] == curve
        points = curve['integral_points']
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
        evidence_record = base['pari_rank_evidence'][str(K)]
        evidence = ROOT / evidence_record['path']
        assert evidence == ROOT / curve['pari_rank_evidence']
        assert digest(evidence) == evidence_record['sha256'] == curve['pari_rank_evidence_sha256']
        assert evidence_record['line'] == curve['pari_rank_line']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert not evidence.with_suffix('.log').read_text()
        if rank == 0:
            script = ROOT / item['pari_integral_script']
            assert digest(script) == item['pari_integral_script_sha256'] == curve['pari_integral_script_sha256']
    assert digest(ROOT / base['solver']) == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert (ROOT / base['solver']).read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v13')
    return {'status': 'TARGETED_FAMILY_V13_AUDIT_OK', 'curve_count': 2,
            'total_experimental_curve_count': 101, 'total_table_entries': 119,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v14():
    validate_targeted_family_v13()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v14.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V14_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 1 and base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 102 and base['total_table_entries'] == 120
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    target = base['target_class']
    assert target['n'] == 3125249 and target['delta'] == 2
    assert target['class_g_a_b_c'] == [1, 16193, 193, 1]
    assert (target['A'], target['off'], target['B'], target['C']) == (16193, 3, 193, 3)
    K = target['K']
    assert K == target['B'] ** 2 * target['C'] == 111747
    item = base['curves'][0]
    assert item['K'] == K and item['rank'] == 2 and item['integral_points'] == 0
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert digest(certificate) == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == K and curve['rank_bounds'] == [2, 2]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis']
    assert len(curve['saturated_basis']) == 2 and curve['integral_points'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    raw = ROOT / item['curve_raw']
    assert digest(raw) == item['curve_raw_sha256']
    assert 'INTEGRAL_POINTS []' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / curve['pari_rank_evidence']
    assert digest(evidence) == base['pari_rank_evidence_sha256'] == curve['pari_rank_evidence_sha256']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    addition = f'  if(K=={K},return(-1));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    tables = table_map()
    assert len(tables) >= 86 and K in tables
    regression = validate_regression('targeted_family_v14')
    return {'status': 'TARGETED_FAMILY_V14_AUDIT_OK', 'curve_count': 1,
            'target_K': K, 'total_experimental_curve_count': 102,
            'total_table_entries': 120, 'regression': regression,
            'production_changed': False}


def validate_targeted_family_v15():
    validate_targeted_family_v14()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v15.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V15_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == 3 and base['empty_integral_curves'] == 3
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 105 and base['total_table_entries'] == 123
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    expected = [(16091568, 3, 32386, 9, 772, 27), (1787952, 8, 16193, 12, 193, 48),
                (2793675, 10, 16193, 15, 193, 75)]
    assert len(base['target_classes']) == len(expected) == len(base['curves'])
    addition = b''
    tables = table_map()
    assert len(tables) >= 89
    for item, (K, delta, A, off, B, C) in zip(base['curves'], expected):
        target = next(target for target in base['target_classes'] if target['K'] == K)
        assert item['K'] == K and item['rank'] == 1 and item['integral_points'] == 0
        assert target['n'] == 3125249 and target['delta'] == delta
        assert target['class_g_a_b_c'] == [1, 16193, 193, 1]
        assert (target['A'], target['off'], target['B'], target['C']) == (A, off, B, C)
        assert target['K'] == B * B * C == K
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [1, 1]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert len(curve['saturated_basis']) == 1 and curve['integral_points'] == []
        assert tables[K][2] == curve
        addition += f'  if(K=={K},return(-1));\n'.encode()
        evidence_record = base['pari_rank_evidence'][str(K)]
        evidence = ROOT / evidence_record['path']
        assert evidence == ROOT / curve['pari_rank_evidence']
        assert digest(evidence) == evidence_record['sha256'] == curve['pari_rank_evidence_sha256']
        assert evidence_record['line'] == curve['pari_rank_line']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert not evidence.with_suffix('.log').read_text()
    assert digest(ROOT / base['solver']) == base['solver_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert (ROOT / base['solver']).read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    assert base['unrelated_curve_experiment_not_used_for_n'] == 1006209
    assert base['unrelated_curve_experiments_not_used_for_n'] == [1006209, 7156608, 11180700, 1789152, 2795175]
    for K in base['unrelated_curve_experiments_not_used_for_n']:
        assert K not in tables and all(target['K'] != K for target in base['target_classes'])
    unrelated = ROOT / base['unrelated_curve_certificate']
    assert digest(unrelated) == base['unrelated_curve_certificate_sha256']
    curve = json.loads(unrelated.read_text())
    assert curve['K'] == 1006209 and curve['integral_points'] == []
    raw = unrelated.with_suffix('.txt')
    assert digest(raw) == base['unrelated_curve_raw_sha256']
    assert 'INTEGRAL_POINTS []' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    regression = validate_regression('targeted_family_v15')
    return {'status': 'TARGETED_FAMILY_V15_AUDIT_OK', 'curve_count': 3,
            'total_experimental_curve_count': 105, 'total_table_entries': 123,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v16():
    validate_targeted_family_v15()
    import sys
    from fractions import Fraction
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v16.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V16_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 106 and base['total_table_entries'] == 124
    assert base['total_distinct_certificate_constants'] == 90
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    K = 206719803
    target = base['target_class']
    assert target == {'n': 3184817, 'delta': 2, 'class_g_a_b_c': [3, 3453, 2767, 3],
                      'A': 10359, 'off': 3, 'B': 8301, 'C': 3, 'K': K}
    item = base['curves'][0]
    assert item['K'] == K and item['rank'] == 1 and item['integral_points'] == 0
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert digest(certificate) == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == K and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis'] == [['464393911/5929', '10007594084242/456533']]
    assert curve['integral_points'] == [] and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    x, y = map(Fraction, curve['input_points'][0])
    assert y * y == x ** 3 - K
    raw = ROOT / item['curve_raw']
    assert digest(raw) == item['curve_raw_sha256']
    assert 'INTEGRAL_POINTS []' in raw.read_text()
    assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    evidence_record = base['pari_rank_evidence'][str(K)]
    evidence = ROOT / evidence_record['path']
    assert evidence == ROOT / curve['pari_rank_evidence']
    assert digest(evidence) == evidence_record['sha256'] == curve['pari_rank_evidence_sha256']
    assert evidence_record['line'] == curve['pari_rank_line']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    assert len(table_map()) >= 90 and table_map()[K][2] == curve
    addition = f'  if(K=={K},return(-1));\n'.encode()
    marker = b'  return([]);\n};\ncube_descent_mordell'
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v16')
    return {'status': 'TARGETED_FAMILY_V16_AUDIT_OK', 'curve_count': 1,
            'total_experimental_curve_count': 106, 'total_table_entries': 124,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v17():
    validate_targeted_family_v16()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v17.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V17_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] == 1
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 107 and base['total_table_entries'] == 125
    assert base['total_distinct_certificate_constants'] == 91
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    K = 1237119955707
    assert base['target_class'] == {'n': 3210815, 'delta': 2,
                                   'class_g_a_b_c': [1, 5, 642163, 1],
                                   'A': 5, 'off': 3, 'B': 642163, 'C': 3, 'K': K}
    assert base['rank_one_curve_without_generator_not_used_here'] == 11134079601363
    item = base['curves'][0]
    assert item['K'] == K and item['rank'] == item['integral_points'] == 0
    assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
    certificate = ROOT / item['curve_certificate']
    assert digest(certificate) == item['curve_certificate_sha256']
    curve = json.loads(certificate.read_text())
    assert curve['K'] == K and curve['rank_bounds'] == [0, 0]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis'] == []
    assert curve['integral_points'] == [] and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    raw = ROOT / item['curve_raw']
    assert digest(raw) == item['curve_raw_sha256']
    assert raw.read_text().splitlines() == ['PARI_RANK_BOUNDS (0, 0)', 'TORSION 1',
                                            'INTEGRAL_POINTS []', 'INTEGRAL_ENUMERATION_FINISHED']
    assert not raw.with_suffix('.log').read_text()
    evidence = ROOT / curve['pari_rank_evidence']
    assert digest(evidence) == base['pari_rank_evidence_sha256'] == curve['pari_rank_evidence_sha256']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert f'RANK_DATA {K} [0, 0, 0, []]' in evidence.read_text().splitlines()
    assert f'TORSION {K} [1, [], []]' in evidence.read_text().splitlines()
    assert not evidence.with_suffix('.log').read_text()
    script = ROOT / curve['pari_integral_script']
    assert digest(script) == curve['pari_integral_script_sha256']
    tables = table_map()
    assert len(tables) >= 91 and tables[K][2] == curve
    addition = f'  if(K=={K},return(-1));\n'.encode()
    marker = b'  return([]);\n};\ncube_descent_mordell'
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v17')
    return {'status': 'TARGETED_FAMILY_V17_AUDIT_OK', 'curve_count': 1,
            'total_experimental_curve_count': 107, 'total_table_entries': 125,
            'regression': regression, 'production_changed': False}


@lru_cache(maxsize=None)
def validate_targeted_family_v18():
    validate_targeted_family_v17()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v18.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V18_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] == 2
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 109 and base['total_table_entries'] == 127
    assert base['total_distinct_certificate_constants'] == 93
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    n = 3232657
    expected = [(3, 4514430792808368, 2, 9, 4 * n, 27),
                (6, 282151924550523, 1, 9, n, 27)]
    evidence = ROOT / base['pari_rank_evidence']
    assert digest(evidence) == base['pari_rank_evidence_sha256']
    assert not evidence.with_suffix('.log').read_text()
    tables = table_map()
    assert len(tables) >= 93
    addition = b''
    for item, target, (delta, K, A, off, B, C) in zip(base['curves'], base['target_classes'], expected):
        assert item['K'] == K and item['rank'] == item['integral_points'] == 0
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        assert target == {'n': n, 'delta': delta, 'class_g_a_b_c': [1, 1, n, 1],
                          'A': A, 'off': off, 'B': B, 'C': C, 'K': K}
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [0, 0]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis'] == []
        assert curve['integral_points'] == [] and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert tables[K][2] == curve
        raw = ROOT / item['curve_raw']
        assert digest(raw) == item['curve_raw_sha256']
        assert raw.read_text().splitlines() == ['PARI_RANK_BOUNDS (0, 0)', 'TORSION 1',
                                                'INTEGRAL_POINTS []', 'INTEGRAL_ENUMERATION_FINISHED']
        assert not raw.with_suffix('.log').read_text()
        assert ROOT / curve['pari_rank_evidence'] == evidence
        assert digest(evidence) == curve['pari_rank_evidence_sha256']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert f'RANK_DATA {K} [0, 0, 0, []]' in evidence.read_text().splitlines()
        assert f'TORSION {K} [1, [], []]' in evidence.read_text().splitlines()
        script = ROOT / curve['pari_integral_script']
        assert digest(script) == curve['pari_integral_script_sha256']
        addition += f'  if(K=={K},return(-1));\n'.encode()
    K = base['undetermined_delta2_curve_not_used']
    assert K == 31350213838947 and base['undetermined_delta2_rank_bounds'] == [0, 2]
    delta2_evidence = ROOT / base['undetermined_delta2_evidence']
    assert digest(delta2_evidence) == base['undetermined_delta2_evidence_sha256']
    assert f'RANK_DATA {K} [0, 2, 0, []]' in delta2_evidence.read_text().splitlines()
    assert not delta2_evidence.with_suffix('.log').read_text()
    assert K not in tables
    marker = b'  return([]);\n};\ncube_descent_mordell'
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    assert f'if(K=={K}' not in solver.read_text()
    regression = validate_regression('targeted_family_v18')
    return {'status': 'TARGETED_FAMILY_V18_AUDIT_OK', 'curve_count': 2,
            'total_experimental_curve_count': 109, 'total_table_entries': 127,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v19():
    validate_targeted_family_v18()
    import sys
    from fractions import Fraction
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v19.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V19_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] == 2
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 111 and base['total_table_entries'] == 129
    assert base['total_distinct_certificate_constants'] == 95
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / 'work/targeted_3286001_rank_evidence.txt'
    assert digest(evidence) == base['pari_rank_evidence_sha256']
    assert 'CHUNK_FINISHED 3286001 3286001' not in evidence.read_text()
    assert gp_log_is_clean(evidence.with_suffix('.log'))
    expected = [(2, 3544707, [1, 3023, 1087, 1], 3023, 3, 1087, 3, 2),
                (5, 12760945200, [3, 9069, 1087, 3], 54414, 15, 13044, 75, 1)]
    tables = table_map()
    assert len(tables) >= 95
    addition = b''
    for item, target, (delta, K, class_gabc, A, off, B, C, rank) in zip(base['curves'], base['target_classes'], expected):
        assert item['K'] == K and item['rank'] == rank and item['integral_points'] == 0
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        assert target == {'n': 3286001, 'delta': delta, 'class_g_a_b_c': class_gabc,
                          'A': A, 'off': off, 'B': B, 'C': C, 'K': K}
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert len(curve['input_points']) == len(curve['saturated_basis']) == rank
        assert curve['input_points'] == curve['saturated_basis']
        assert curve['integral_points'] == [] and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert tables[K][2] == curve
        for raw_x, raw_y in curve['input_points']:
            x, y = Fraction(raw_x), Fraction(raw_y)
            assert y * y == x ** 3 - K
        if rank == 2:
            assert curve['sage_rank_bounds'] == [0, 2]
        raw = ROOT / item['curve_raw']
        assert digest(raw) == item['curve_raw_sha256']
        assert 'INTEGRAL_POINTS []' in raw.read_text()
        assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
        assert not raw.with_suffix('.log').read_text()
        if rank == 2:
            assert raw.read_text().splitlines()[:2] == ['SAGE_RANK_BOUNDS (0, 2)', 'PARI_RANK_BOUNDS (2, 2)']
        else:
            assert raw.read_text().splitlines()[0] == 'RANK_BOUNDS (1, 1)'
        assert ROOT / curve['pari_rank_evidence'] == evidence
        assert digest(evidence) == curve['pari_rank_evidence_sha256']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert f'rank_data=[{rank}, {rank},' in curve['pari_rank_line']
        addition += f'  if(K=={K},return(-1));\n'.encode()
    recovery_path = ROOT / 'certificates/targeted_family_v19_integral_script_recovery.json'
    recovery = json.loads(recovery_path.read_text())
    assert recovery['status'] == 'TARGETED_FAMILY_V19_HELPER_SOURCE_RECOVERED'
    assert recovery['original_record_sha256'] == digest(ROOT / 'certificates/targeted_family_v19.json')
    assert recovery['previous_integral_script_path'] == base['integral_script']
    assert recovery['integral_script_sha256'] == base['integral_script_sha256']
    integral_script = ROOT / recovery['integral_script']
    assert digest(integral_script) == base['integral_script_sha256']
    smoke = ROOT / base['default_entry_smoke']
    assert digest(smoke) == base['default_entry_smoke_sha256']
    assert 'INTEGRAL_POINTS []' in smoke.read_text()
    assert smoke.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
    assert not smoke.with_suffix('.log').read_text()
    failed = ROOT / base['failed_sage_rank_bounds_attempt']
    assert digest(failed) == base['failed_sage_rank_bounds_attempt_sha256']
    assert 'UNRESOLVED_NOT_A_NONEXISTENCE_PROOF' in failed.read_text()
    marker = b'  return([]);\n};\ncube_descent_mordell'
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v19')
    return {'status': 'TARGETED_FAMILY_V19_AUDIT_OK', 'curve_count': 2,
            'total_experimental_curve_count': 111, 'total_table_entries': 129,
            'regression': regression, 'production_changed': False}


def validate_targeted_family_v20():
    validate_targeted_family_v19()
    import sys
    from fractions import Fraction
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest, table_map
    from regress_targeted_family_v2 import validate_regression
    certificates = ROOT / 'certificates'
    base = json.loads((certificates / 'targeted_family_v20.json').read_text())
    assert base['status'] == 'TARGETED_FAMILY_V20_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] == 2
    assert base['nonempty_integral_curves'] == 0
    assert base['total_experimental_curve_count'] == 113 and base['total_table_entries'] == 131
    assert base['total_distinct_certificate_constants'] == 97
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    base_certificate = ROOT / base['base_certificate']
    assert digest(base_certificate) == base['base_certificate_sha256']
    previous = ROOT / base['base_source']
    previous_record = json.loads(base_certificate.read_text())
    assert digest(previous) == base['base_source_sha256'] == previous_record['solver_sha256']
    builder = ROOT / base['builder']
    assert digest(builder) == base['builder_sha256']
    evidence = ROOT / base['pari_rank_evidence']
    assert evidence == ROOT / 'work/targeted_3286001_more_rank.txt'
    assert digest(evidence) == base['pari_rank_evidence_sha256']
    assert not evidence.with_suffix('.log').read_text()
    assert 'CHUNK_FINISHED' not in evidence.read_text()
    tables = table_map()
    assert len(tables) >= 97
    addition = b''
    for item, target, delta, K, off, C in zip(base['curves'], base['target_classes'],
                                             [10, 30], [88617675, 797559075], [15, 45], [75, 675]):
        assert item['K'] == K and item['rank'] == 1 and item['integral_points'] == 0
        assert not item['generic_minimal_class_excluded'] and not item['whole_integer_certificate']
        assert target == {'n': 3286001, 'delta': delta, 'class_g_a_b_c': [1, 3023, 1087, 1],
                          'A': 3023, 'off': off, 'B': 1087, 'C': C, 'K': K}
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [1, 1]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert len(curve['input_points']) == len(curve['saturated_basis']) == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert curve['integral_points'] == [] and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        assert tables[K][2] == curve
        x, y = map(Fraction, curve['input_points'][0])
        assert y * y == x ** 3 - K
        raw = ROOT / item['curve_raw']
        assert digest(raw) == item['curve_raw_sha256']
        assert raw.read_text().splitlines()[0] == 'RANK_BOUNDS (1, 1)'
        assert 'INTEGRAL_POINTS []' in raw.read_text()
        assert raw.read_text().splitlines()[-1:] == ['INTEGRAL_ENUMERATION_FINISHED']
        assert not raw.with_suffix('.log').read_text()
        assert ROOT / curve['pari_rank_evidence'] == evidence
        assert digest(evidence) == curve['pari_rank_evidence_sha256']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        addition += f'  if(K=={K},return(-1));\n'.encode()
    K = base['delta15_reuses_curve_K']
    assert K == 12760945200 and (4 * 1087) ** 2 * (3 * 15 ** 2) == K
    assert K in tables and tables[K][2]['integral_points'] == []
    marker = b'  return([]);\n};\ncube_descent_mordell'
    solver = ROOT / base['solver']
    assert digest(solver) == base['solver_sha256']
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    regression = validate_regression('targeted_family_v20')
    return {'status': 'TARGETED_FAMILY_V20_AUDIT_OK', 'curve_count': 2,
            'total_experimental_curve_count': 113, 'total_table_entries': 131,
            'regression': regression, 'production_changed': False}


def validate_targeted_dual_v20():
    validate_targeted_family_v20()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_dual import validate_dual
    return validate_dual(ROOT / 'certificates/K88617675_3286001_experiment.json')


@lru_cache(maxsize=None)
def validate_big_rank_family():
    validate_targeted_family_v18()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_big_rank import validate_big_rank
    pilot = validate_big_rank()
    family = json.loads((ROOT / 'certificates/big_rank_family.json').read_text())
    assert family['status'] == 'BIG_RANK_FAMILY_TABLES_NOT_A_CLASSIFICATION'
    assert family['curve_count'] == 0 and family['curves'] == []
    assert family['total_experimental_curve_count'] == 106
    assert family['total_table_entries'] == 124
    source = json.loads((ROOT / family['source_certificate']).read_text())
    assert hashlib.sha256((ROOT / family['source_certificate']).read_bytes()).hexdigest() == family['source_certificate_sha256']
    assert family['solver'] == source['solver'] and family['solver_sha256'] == source['solver_sha256']
    assert family['base_certificate'] == source['base_family']
    assert family['base_certificate_sha256'] == source['base_family_sha256']
    assert family['base_source'] == source['base_solver']
    assert family['base_source_sha256'] == source['base_solver_sha256']
    assert hashlib.sha256((ROOT / family['base_certificate']).read_bytes()).hexdigest() == family['base_certificate_sha256']
    assert family['big_rank_seconds'] == source['pilot_seconds'] == 2
    assert hashlib.sha256((ROOT / family['regression']).read_bytes()).hexdigest() == family['regression_sha256']
    assert not family['used_for_classification'] and not family['production_changed']
    assert not family['running_snapshots_changed'] and family['fixed_table_size_unchanged'] == 18
    builder = ROOT / family['builder']
    assert hashlib.sha256(builder.read_bytes()).hexdigest() == family['builder_sha256']
    return {'status': 'BIG_RANK_FAMILY_AUDIT_OK', 'big_rank_seconds': 2,
            'pilot': pilot, 'production_changed': False}


def validate_big_rank_second_hit():
    validate_big_rank_family()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_big_rank_hit import validate_hit
    return validate_hit(ROOT / 'certificates/big_rank_3263989_hit.json')


def validate_big_rank_queue_x():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_x_16.json',
                        ROOT / 'certificates/big_rank_queue_x_review.json')


def validate_big_rank_queue_y():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from copy import deepcopy
    from review_big_rank_queue import review_queue
    previous_path = ROOT / 'certificates/big_rank_queue_y_review.json'
    previous = json.loads(previous_path.read_text())
    result = review_queue(ROOT / 'work/big_rank_queue_y_16.json',
                          ROOT / 'certificates/big_rank_queue_y_review_v2.json')
    stripped = deepcopy(result)
    assert len(stripped['large_rank_zero_hits']) == len(previous['large_rank_zero_hits'])
    for old_hit, new_hit in zip(previous['large_rank_zero_hits'], stripped['large_rank_zero_hits']):
        for key in ('independent_rank_zero_certificate', 'independent_rank_zero_certificate_sha256'):
            assert key not in old_hit
            new_hit.pop(key, None)
    assert stripped == previous
    result['previous_review'] = str(previous_path.relative_to(ROOT))
    result['previous_review_sha256'] = hashlib.sha256(previous_path.read_bytes()).hexdigest()
    result['review_extension'] = 'independent_rank_zero_certificate_provenance_only'
    return result


def validate_big_rank_queue_z():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_z_16.json',
                        ROOT / 'certificates/big_rank_queue_z_review.json')


def validate_big_rank_queue_aa():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_aa_16.json',
                        ROOT / 'certificates/big_rank_queue_aa_review.json')


def validate_big_rank_queue_ab():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ab_16.json',
                        ROOT / 'certificates/big_rank_queue_ab_review.json')


def validate_big_rank_queue_ac():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ac_16.json',
                        ROOT / 'certificates/big_rank_queue_ac_review.json')


def validate_big_rank_queue_ad():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ad_16.json',
                        ROOT / 'certificates/big_rank_queue_ad_review.json')


def validate_big_rank_queue_ae():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ae_16.json',
                        ROOT / 'certificates/big_rank_queue_ae_review.json')


def validate_big_rank_queue_af():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_af_16.json',
                        ROOT / 'certificates/big_rank_queue_af_review.json')


def validate_big_rank_queue_ag():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ag_16.json',
                        ROOT / 'certificates/big_rank_queue_ag_review.json')


def validate_big_rank_queue_ah():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ah_16.json',
                        ROOT / 'certificates/big_rank_queue_ah_review_v2.json')


def validate_big_rank_new_hits():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_big_rank_hit import validate_hit
    return [validate_hit(ROOT / f'certificates/big_rank_{n}_hit.json')
            for n in (3375119, 3376001, 3386671, 3399631, 3403055, 3425281, 3495553,
                      3537151)]


def validate_big_rank_queue_al():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_al_16.json',
                        ROOT / 'certificates/big_rank_queue_al_review_v2.json')


def validate_big_rank_queue_am():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_am_16.json',
                        ROOT / 'certificates/big_rank_queue_am_review.json')


def validate_big_rank_queue_aj():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_aj_16.json',
                        ROOT / 'certificates/big_rank_queue_aj_review_v2.json')


def validate_big_rank_queue_ai():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ai_16.json',
                        ROOT / 'certificates/big_rank_queue_ai_review_v2.json')


def validate_big_rank_queue_ak():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ak_16.json',
                        ROOT / 'certificates/big_rank_queue_ak_review.json')


def validate_big_rank_queue_an():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_an_16.json',
                        ROOT / 'certificates/big_rank_queue_an_review.json')


def validate_big_rank_queue_ao():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_ao_16.json',
                             ROOT / 'certificates/big_rank_queue_ao_supplement_v2.json')


def validate_big_rank_queue_ap():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_ap_16.json',
                        ROOT / 'certificates/big_rank_queue_ap_review_v2.json')


def validate_big_rank_queue_aq():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_aq_16.json',
                        ROOT / 'certificates/big_rank_queue_aq_review.json')


def validate_big_rank_queue_ar():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_ar_16.json',
                             ROOT / 'certificates/big_rank_queue_ar_supplement.json',
                             ROOT / 'certificates/big_rank_queue_ar_review_v2.json')


def validate_big_rank_queue_as():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_as_16.json',
                             ROOT / 'certificates/big_rank_queue_as_supplement_v2.json')


def validate_big_rank_queue_at():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_big_rank_queue import review_queue
    return review_queue(ROOT / 'work/big_rank_queue_at_16.json',
                        ROOT / 'certificates/big_rank_queue_at_review.json')


def validate_big_rank_queue_au():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_au_16.json',
                             ROOT / 'certificates/big_rank_queue_au_supplement.json')


def validate_big_rank_queue_av():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_av_16.json',
                             ROOT / 'certificates/big_rank_queue_av_supplement.json',
                             ROOT / 'certificates/big_rank_queue_av_review_v2.json')


def validate_big_rank_queue_aw():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_aw_16.json',
                             ROOT / 'certificates/big_rank_queue_aw_supplement_v2.json')


def validate_big_rank_queue_ax():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_ax_16.json',
                             ROOT / 'certificates/big_rank_queue_ax_supplement.json')


def validate_big_rank_queue_ay():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_ay_16.json',
                             ROOT / 'certificates/big_rank_queue_ay_supplement_v3.json')


def validate_big_rank_queue_az():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_az_16.json',
                             ROOT / 'certificates/big_rank_queue_az_supplement.json')


def validate_big_rank_queue_ba():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_ba_16.json',
                             ROOT / 'certificates/big_rank_queue_ba_supplement_v2.json')


def validate_big_rank_queue_bb():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bb_16.json',
                             ROOT / 'certificates/big_rank_queue_bb_supplement_v2.json')


def validate_big_rank_queue_bc():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bc_16.json',
                             ROOT / 'certificates/big_rank_queue_bc_supplement.json')


def validate_big_rank_queue_bd():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bd_16.json',
                             ROOT / 'certificates/big_rank_queue_bd_supplement.json')


def validate_big_rank_queue_be():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_be_16.json',
                             ROOT / 'certificates/big_rank_queue_be_supplement_v2.json')


def validate_big_rank_queue_bf():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bf_16.json',
                             ROOT / 'certificates/big_rank_queue_bf_supplement.json')


def validate_big_rank_queue_bg():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bg_16.json',
                             ROOT / 'certificates/big_rank_queue_bg_supplement.json')


def validate_big_rank_queue_bh():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bh_16.json',
                             ROOT / 'certificates/big_rank_queue_bh_supplement.json')


def validate_big_rank_queue_bi():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    return review_supplement(ROOT / 'work/big_rank_queue_bi_16.json',
                             ROOT / 'certificates/big_rank_queue_bi_supplement.json')


def validate_big_rank_queue_bi_v2():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    result = review_supplement(ROOT / 'work/big_rank_queue_bi_16.json',
                               ROOT / 'certificates/big_rank_queue_bi_supplement_v2.json')
    assert result['supplement_finished'] and result['unresolved_after_supplement'] == []
    assert result['requested_count'] == 16
    return result


def validate_big_rank_queue_bj():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    result = review_supplement(ROOT / 'work/big_rank_queue_bj_16.json',
                               ROOT / 'certificates/big_rank_queue_bj_supplement.json')
    assert result['supplement_finished'] and result['requested_count'] == 16
    return result


def validate_big_rank_queue_bk():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_queue_supplement import review_supplement
    result = review_supplement(ROOT / 'work/big_rank_queue_bk_16.json',
                               ROOT / 'certificates/big_rank_queue_bk_supplement.json')
    assert result['supplement_finished'] and result['requested_count'] == 16
    assert len(result['supplements']) == 2
    return result


def validate_balanced_split_certificates():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_balanced_split import validate_certificate
    paths = sorted((ROOT / 'certificates').glob('balanced_split_*.json'))
    return [validate_certificate(int(path.stem.rsplit('_', 1)[1])) for path in paths]


def validate_gap_candidate_selection():
    import subprocess
    record = json.loads((ROOT / 'certificates/gap_candidate_selection.json').read_text())
    assert record['status'] == 'GAP_SELECTION_SCHEDULING_VERIFIED'
    script = ROOT / record['script']
    assert hashlib.sha256(script.read_bytes()).hexdigest() == record['script_sha256']
    selection = json.loads((ROOT / record['selection_report']).read_text())
    assert hashlib.sha256((ROOT / record['selection_report']).read_bytes()).hexdigest() == record['selection_report_sha256']
    assert len(selection['selected']) == record['candidate_count'] == 16
    assert record['selection_seconds'] == selection['selection_seconds']
    assert selection['proof_recheck_at_solver_start'] and record['proof_recheck_at_solver_start']
    result = subprocess.run(['python3', str(script), '--self-test'], text=True, capture_output=True)
    assert result.returncode == 0 and result.stdout.strip() == 'GAP_SELECTION_SELF_TEST_OK'
    text = (ROOT / record['regression_log']).read_text().lstrip()
    reports = []
    decoder = json.JSONDecoder()
    while text:
        item, end = decoder.raw_decode(text)
        reports.append(item)
        text = text[end:].lstrip()
    assert reports[-1]['status'] == 'ALL_PARI_REGRESSIONS_PASSED'
    assert reports[-1]['checks']['parallel_gap_candidate_selection'] is True
    assert hashlib.sha256((ROOT / record['regression_log']).read_bytes()).hexdigest() == record['regression_log_sha256']
    assert record['serial_parallel_order_identical'] and not record['production_changed']
    assert not record['whole_range_classification']
    return {'status': 'GAP_SELECTION_SCHEDULING_AUDIT_OK',
            'selection_seconds': record['selection_seconds'], 'proof_recheck_at_solver_start': True}


def validate_big_rank_3473983_pair():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_big_rank_hit import validate_hit
    return [validate_hit(ROOT / f'certificates/big_rank_3473983_K{K}_hit.json')
            for K in (36205673652867, 325851062875803)]


def validate_inverted_3432001():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import fields
    from gp_common import gp_stderr_is_clean
    record = json.loads((ROOT / 'certificates/inverted_3432001.json').read_text())
    n = record['n']
    assert n == 3432001 and record['status'] == 'COMPLETE_INVERTED_SOLVER_CERTIFIED'
    proof = historical_proof(ROOT / record['certificate'], record['n'])
    text = proof.read_text()
    assert single_success(text, n) and gp_stderr_is_clean(proof.with_suffix('.log').read_text())
    assert fields(text, n) == record['fields']
    solutions = parse_solutions(text)
    verify_solutions(solutions)
    assert [list(row) for row in sorted(solutions)] == record['solutions'] == []
    assert record['fields']['inverted'] == 0 and not record['inverse_used']
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == record['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == record['log_sha256']
    solver = ROOT / record['source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == record['source_sha256']
    driver = ROOT / record['driver_log']
    assert hashlib.sha256(driver.read_bytes()).hexdigest() == record['driver_log_sha256']
    assert driver.read_text().splitlines() == ['RETURN_CODE 0', f'COMPLETE_CERTIFICATE {record["certificate"]}']
    assert record['newly_certified'] and not record['baseline_used_for_speedup']
    assert not single_success((ROOT / record['previous_timeout_not_a_certificate']).read_text(), n)
    assert 'INTEGRAL_ENUMERATION_FINISHED' not in (ROOT / record['curve_attempt_not_used']).read_text()
    assert not record['production_changed']
    return {'status': 'INVERTED_SOLVER_COMPLETE_AUDIT_OK', 'n': n,
            'newly_certified': True, 'inverse_used': False}


def validate_inverted_3498249():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import fields
    from gp_common import gp_stderr_is_clean
    record = json.loads((ROOT / 'certificates/inverted_3498249.json').read_text())
    n = record['n']
    assert n == 3498249 and record['status'] == 'COMPLETE_INVERTED_SOLVER_CERTIFIED'
    proof = historical_proof(ROOT / record['certificate'], record['n'])
    text = proof.read_text()
    assert single_success(text, n) and gp_stderr_is_clean(proof.with_suffix('.log').read_text())
    assert fields(text, n) == record['fields']
    solutions = parse_solutions(text)
    verify_solutions(solutions)
    assert [list(row) for row in sorted(solutions)] == record['solutions'] == []
    assert record['fields']['inverted'] == 2 and record['inverse_used']
    assert text.count('INVERTED_DESCENT_OK') == 2
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == record['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == record['log_sha256']
    solver = ROOT / record['source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == record['source_sha256']
    driver = ROOT / record['driver_log']
    assert hashlib.sha256(driver.read_bytes()).hexdigest() == record['driver_log_sha256']
    assert driver.read_text().splitlines() == ['RETURN_CODE 0', f'COMPLETE_CERTIFICATE {record["certificate"]}']
    baseline = ROOT / record['baseline']['certificate']
    baseline_text = baseline.read_text()
    assert single_success(baseline_text, n)
    assert gp_stderr_is_clean(baseline.with_suffix('.log').read_text())
    assert fields(baseline_text, n) == record['baseline']['fields']
    assert hashlib.sha256(baseline.read_bytes()).hexdigest() == record['baseline']['certificate_sha256']
    assert hashlib.sha256(baseline.with_suffix('.log').read_bytes()).hexdigest() == record['baseline']['log_sha256']
    assert record['baseline']['fields']['base'] == record['fields']['base']
    assert record['baseline']['fields']['strong'] == record['fields']['strong']
    assert parse_solutions(baseline_text) == solutions
    assert record['gp_time_ratio'] == record['baseline']['fields']['time'] / record['fields']['time']
    assert record['baseline_used_for_speedup'] and not record['newly_certified']
    assert not single_success((ROOT / record['previous_timeout_not_a_certificate']).read_text(), n)
    assert 'INTEGRAL_ENUMERATION_FINISHED' not in (ROOT / record['curve_attempt_not_used']).read_text()
    assert not record['production_changed']
    return {'status': 'INVERTED_SOLVER_DUAL_PATH_AUDIT_OK', 'n': n,
            'newly_certified': False, 'inverse_used': True, 'gp_time_ratio': record['gp_time_ratio']}


def validate_parallel_queue_review():
    import sys
    import subprocess
    import time
    previous_path = ROOT / 'certificates/review_queue_process_parallel.json'
    previous = json.loads(previous_path.read_text())
    assert previous['status'] == 'REVIEW_QUEUE_PROCESS_PARALLEL_EQUIVALENT'
    script = ROOT / previous['script']
    script_sha256 = hashlib.sha256(script.read_bytes()).hexdigest()
    assert script_sha256 != previous['script_sha256']
    queue_path = ROOT / previous['queue_report']
    assert hashlib.sha256(queue_path.read_bytes()).hexdigest() == previous['queue_report_sha256']
    original_path = ROOT / previous['original_review']
    original_bytes = original_path.read_bytes()
    assert hashlib.sha256(original_bytes).hexdigest() == previous['original_review_sha256']
    assert (ROOT / previous['serial_output']).read_bytes() == original_bytes
    assert (ROOT / previous['process_output']).read_bytes() == original_bytes
    timings = {}
    for mode, workers in (('serial', 1), ('process', 4)):
        output = ROOT / f'work/review_aq_{mode}_v3.json'
        command = [sys.executable, str(script), '--queue', str(queue_path),
                   '--out', str(output), '--workers', str(workers),
                   '--backend', 'thread' if mode == 'serial' else 'process']
        started = time.monotonic()
        result = subprocess.run(command, text=True, capture_output=True, check=False)
        timings[mode] = time.monotonic() - started
        assert result.returncode == 0, result.stderr
        assert output.read_bytes() == original_bytes
    record = dict(previous)
    process_path = ROOT / 'work/review_aq_process_v3.json'
    superseded_path = ROOT / 'certificates/review_queue_process_parallel_v2.json'
    record.update({
        'script_sha256': script_sha256,
        'serial_output': 'work/review_aq_serial_v3.json',
        'process_output': str(process_path.relative_to(ROOT)),
        'output_sha256': hashlib.sha256(process_path.read_bytes()).hexdigest(),
        'serial_seconds': timings['serial'],
        'process_seconds': timings['process'],
        'time_ratio': timings['serial'] / timings['process'],
        'previous_certificate': str(previous_path.relative_to(ROOT)),
        'previous_certificate_sha256': hashlib.sha256(previous_path.read_bytes()).hexdigest(),
        'previous_script_sha256': previous['script_sha256'],
        'supersedes_certificate': str(superseded_path.relative_to(ROOT)),
        'supersedes_certificate_sha256': hashlib.sha256(superseded_path.read_bytes()).hexdigest(),
        'thread_timing_source': 'previous_certificate',
        'timing_cache_isolation': 'separate_fresh_python_interpreters',
        'source_revision_revalidated': True,
    })
    record['adopt_for_progress'] = record['time_ratio'] >= 1.5
    assert record['byte_identical'] and record['proof_semantics_unchanged']
    assert record['workers'] == 4 and record['backend'] == 'process'
    assert record['default_workers'] == 1 and record['default_backend'] == 'thread'
    assert not record['whole_range_classification'] and not record['production_changed']
    (ROOT / 'certificates/review_queue_process_parallel_v3.json').write_text(
        json.dumps(record, indent=2) + '\n')
    return {'status': 'PROCESS_REVIEW_EQUIVALENCE_AUDIT_OK',
            'time_ratio': record['time_ratio'], 'adopt_for_progress': record['adopt_for_progress'],
            'previous_certificate': record['previous_certificate'],
            'previous_certificate_sha256': record['previous_certificate_sha256'],
            'supersedes_certificate': record['supersedes_certificate'],
            'timing_cache_isolation': record['timing_cache_isolation'],
            'source_revision_revalidated': True}


def validate_directory_mtime():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_directory_mtime import review_directory_mtime
    previous_path = ROOT / 'certificates/directory_mtime_filter.json'
    previous = json.loads(previous_path.read_text())
    record = review_directory_mtime(out_path=ROOT / 'certificates/directory_mtime_filter_v2.json')
    changed = {key for key in set(previous) | set(record) if previous.get(key) != record.get(key)}
    assert changed == {'source_sha256'}
    revalidation = validate_sharded_layout()
    assert revalidation['current_scheduler_revalidated']
    return {'status': record['status'], 'stable_prefix': record['stable_prefix'],
            'wall_time_ratio': record['wall_time_ratio'],
            'mathematical_payload_equal': record['mathematical_payload_equal'],
            'previous_report': str(previous_path.relative_to(ROOT)),
            'previous_report_sha256': hashlib.sha256(previous_path.read_bytes()).hexdigest(),
            'source_revision_validation': revalidation}


def validate_hybrid_collection():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from review_hybrid_collection import review_hybrid_collection
    previous_v2_path = ROOT / 'certificates/hybrid_directory_filter_v2.json'
    previous_v2 = json.loads(previous_v2_path.read_text())
    record = review_hybrid_collection(out_path=ROOT / 'certificates/hybrid_directory_filter_v3.json')
    assert record['previous_collector_sha256'] == previous_v2['collector_sha256']
    comparison = dict(record)
    previous_collector = comparison.pop('previous_collector_sha256')
    comparison['collector_sha256'] = previous_collector
    assert comparison == previous_v2
    revalidation = validate_sharded_layout()
    assert revalidation['current_scheduler_revalidated']
    repair = json.loads((ROOT / 'certificates/hybrid_directory_filter_metadata_repair.json').read_text())
    previous = json.loads((ROOT / repair['previous_certificate']).read_text())
    assert hashlib.sha256((ROOT / repair['previous_certificate']).read_bytes()).hexdigest() == repair['previous_sha256']
    assert hashlib.sha256((ROOT / repair['current_certificate']).read_bytes()).hexdigest() == repair['current_sha256']
    assert repair['current_certificate'] == 'certificates/hybrid_directory_filter_v2.json'
    assert previous['regression_log'] == repair['previous_regression_log'] != repair['regression_log']
    assert previous['regression_log_sha256'] == repair['regression_log_sha256'] == record['regression_log_sha256']
    assert repair['regression_log'] == record['regression_log']
    assert hashlib.sha256((ROOT / repair['regression_log']).read_bytes()).hexdigest() == repair['regression_log_sha256']
    assert not repair['mathematical_evidence_changed']
    return {'status': record['status'], 'stable_prefix': record['stable_prefix'],
            'mathematical_payload_equal': record['mathematical_payload_equal'],
            'alternative_index_audit': record['file_mtime_control']['alternative_index_audit'],
            'metadata_path_repair': True,
            'previous_report': str(previous_v2_path.relative_to(ROOT)),
            'previous_report_sha256': hashlib.sha256(previous_v2_path.read_bytes()).hexdigest(),
            'source_revision_validation': revalidation}


def validate_frozen_prefix(prefix):
    record = json.loads((ROOT / f'certificates/prefix_{prefix}_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    assert record['continuous_prefix'] == prefix and record['first_unresolved'] == prefix + 1
    assert not record['conflicts'] and not record['complete'] and record['certified_n'] >= prefix
    path = ROOT / record['prefix_n_file']
    with path.open() as handle:
        for n, line in enumerate(handle, 1):
            assert line == f'{n}\n'
        assert n == prefix
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['prefix_n_sha256']
    checkpoint = ROOT / record['checkpoint']
    assert hashlib.sha256(checkpoint.read_bytes()).hexdigest() == record['checkpoint_sha256']
    saved = json.loads(checkpoint.read_text())
    for key in ('certified_n', 'continuous_prefix', 'first_unresolved', 'good_n',
                'solution_rows', 'conflicts', 'complete', 'collection_sha256'):
        assert saved[key] == record[key]
    return {'status': 'FROZEN_PREFIX_AUDIT_OK', 'continuous_prefix': prefix,
            'certified_n': record['certified_n']}


def validate_incomplete_curve_attempts():
    certificates = ROOT / 'certificates'
    for K in (26405119296867, 4460010724541307):
        curve = json.loads((certificates / f'mordell_K{K}_pari_rank0.json').read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [0, 0]
        assert curve['rank_source'] == 'PARI ellrank exact zero bounds and PARI torsion'
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis'] == []
        assert curve['integral_points'] == [] and curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        raw = certificates / f'mordell_K{K}_pari_rank0.txt'
        assert raw.read_text().splitlines() == ['PARI_RANK_BOUNDS (0, 0)', 'TORSION 1',
                                                'INTEGRAL_POINTS []', 'INTEGRAL_ENUMERATION_FINISHED']
        assert not raw.with_suffix('.log').read_text()
        evidence = ROOT / curve['pari_rank_evidence']
        assert hashlib.sha256(evidence.read_bytes()).hexdigest() == curve['pari_rank_evidence_sha256']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
        assert not evidence.with_suffix('.log').read_text()
        script = ROOT / curve['pari_integral_script']
        assert hashlib.sha256(script.read_bytes()).hexdigest() == curve['pari_integral_script_sha256']
    solver = ROOT / json.loads((certificates / 'targeted_family_v9.json').read_text())['solver']
    for K in (40140096520871763, 237515364028827):
        record = json.loads((certificates / f'K{K}_incomplete.json').read_text())
        assert record['K'] == K and record['status'] == 'UNRESOLVED_NOT_A_NONEXISTENCE_PROOF'
        assert not record['used_for_classification'] and not record['production_changed']
        assert record['saturated_basis'] is None and record['integral_points'] is None
        assert not record['integral_enumeration_finished']
        assert f'if(K=={K}' not in solver.read_text()
        for key in ('effort100', 'heegner'):
            if key not in record:
                continue
            attempt = record[key]
            path = ROOT / attempt['path']
            assert hashlib.sha256(path.read_bytes()).hexdigest() == attempt['sha256']
            assert not attempt['completed'] and attempt['timeout_seconds'] > 0
            assert not path.read_text()
        scan = ROOT / record['rank_scan']['path']
        assert hashlib.sha256(scan.read_bytes()).hexdigest() == record['rank_scan']['sha256']
    K = 94217595267
    record = json.loads((certificates / f'K{K}_incomplete.json').read_text())
    assert record['status'] == 'UNRESOLVED_NOT_A_NONEXISTENCE_PROOF' and record['K'] == K
    assert record['n'] == 3012689 and record['rank_bounds'] == [2, 2]
    assert record['B'] ** 2 * record['C'] == K
    assert record['saturated_basis'] is None and record['integral_points'] is None
    assert not record['integral_enumeration_finished']
    assert not record['used_for_classification'] and not record['production_changed']
    assert f'if(K=={K}' not in solver.read_text()
    for attempt in record['rank_attempts']:
        path = ROOT / attempt['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == attempt['sha256']
        script = ROOT / attempt['script']
        assert hashlib.sha256(script.read_bytes()).hexdigest() == attempt['script_sha256']
        assert not path.with_suffix('.log').read_text()
        lines = [line for line in path.read_text().splitlines() if line.startswith(f'TARGET_K_UNCERTAIN {K} ')]
        assert len(lines) == 1
        import re
        rank = json.loads(re.sub(r'(-?\d+)/(\d+)', r'[\1,\2]', lines[0].split(' ', 2)[2]))
        assert rank[:2] == [2, 2] and len(rank[3]) == 1
    from fractions import Fraction
    x, y = map(Fraction, record['known_independent_points'][0])
    assert y * y == x ** 3 - K
    attempt = record['sage_attempt']
    path = ROOT / attempt['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == attempt['sha256']
    assert hashlib.sha256((ROOT / attempt['log']).read_bytes()).hexdigest() == attempt['log_sha256']
    assert attempt['returncode'] == 124 and attempt['timeout_seconds'] == 600 and not attempt['completed']
    assert 'INTEGRAL_ENUMERATION_FINISHED' not in path.read_text()
    assert not (certificates / f'mordell_K{K}_integral.json').exists()
    prefix = json.loads((ROOT / record['prefix_audit']).read_text())
    assert hashlib.sha256((ROOT / record['prefix_audit']).read_bytes()).hexdigest() == record['prefix_audit_sha256']
    assert prefix['first_unresolved'] == record['n']
    proof = ROOT / 'work/thue_retries/000296/2965951_fullcrthp.txt'
    assert single_success(proof.read_text(), 2965951) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(proof.read_text())
    return {'status': 'INCOMPLETE_CURVE_ATTEMPTS_AUDIT_OK',
            'incomplete_K': [40140096520871763, 237515364028827, K],
            'original_n_certified': 2965951, 'used_for_classification': False}


def validate_incomplete_timeout_source():
    record = json.loads((ROOT / 'certificates/3088259_incomplete_timeout_source.json').read_text())
    n = record['n']
    assert record['status'] == 'INCOMPLETE_OUTPUT_QUARANTINED_AFTER_COMPLETE_REPROOF'
    assert n == 3088259 and record['original_not_a_certificate'] and record['missing_terminal_marker']
    assert not record['used_for_classification']
    original = record['original']
    text_path = ROOT / record['quarantined_to'][0]
    log_path = ROOT / record['quarantined_to'][1]
    assert hashlib.sha256(text_path.read_bytes()).hexdigest() == original['text_sha256']
    assert hashlib.sha256(log_path.read_bytes()).hexdigest() == original['log_sha256']
    text = text_path.read_text()
    assert f'SEARCH_OK {n} ' in text and f'CHUNK_FINISHED {n} {n}' not in text
    assert not single_success(text, n) and not parse_solutions(text)
    assert gp_log_is_clean(log_path)
    replacement = record['replacement']
    proof = ROOT / replacement['certificate']
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == replacement['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == replacement['log_sha256']
    assert single_success(proof.read_text(), n) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(proof.read_text())
    def fields(text):
        line = next(line for line in text.splitlines() if line.startswith(f'SEARCH_OK {n} '))
        return {key: int(value) for key, value in
                (field.split('=', 1) for field in line.split()[2:] if '=' in field)}
    actual = fields(proof.read_text())
    for key, value in record['matching_fields'].items():
        assert actual[key] == value == fields(text)[key]
    return {'status': 'INCOMPLETE_OUTPUT_REPAIR_AUDIT_OK', 'n': n,
            'replacement_certificate': replacement['certificate'],
            'original_used_for_classification': False}


def validate_incremental_quarantine_fix():
    from collect_results import collect, collect_incremental
    previous_path = ROOT / 'certificates/incremental_conflict_quarantine_fix.json'
    previous = json.loads(previous_path.read_text())
    assert previous['status'] == 'INCREMENTAL_CONFLICT_QUARANTINE_FIX_VERIFIED'
    source = ROOT / previous['source']
    source_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    assert source_sha256 != previous['source_sha256']
    assert previous['required_rule'] in source.read_text()
    assert validate_incomplete_timeout_source()['original_used_for_classification'] is False
    regressions = []
    for mode in ('file_mtime', 'directory_mtime'):
        output = ROOT / 'work/incremental_quarantine_regression_v2' / mode
        retries = output / 'thue_retries'
        retries.mkdir(parents=True, exist_ok=True)
        (output / 'thue_groups').mkdir(exist_ok=True)
        bad = retries / '1_bad.txt'
        bad.write_text('SEARCH_OK 1 incomplete=1\n')
        bad.with_suffix('.log').write_text('')
        initial = collect(output, 1, 1)
        assert initial['certified_n'] == 0 and initial['unresolved_n'] == [1]
        assert initial['conflicts'] == [{'file': bad.name, 'n': 1}]
        quarantine = output / 'quarantine'
        quarantine.mkdir(exist_ok=True)
        for path in (bad, bad.with_suffix('.log')):
            os.replace(path, quarantine / path.name)
        incremental = collect_incremental(output, 1, 1,
                                          directory_mtime=mode == 'directory_mtime')
        assert incremental['certified_n'] == 0
        assert incremental['unresolved_n'] == [1] and incremental['conflicts'] == []
        full = collect(output, 1, 1)
        incremental_comparison = {key: value for key, value in incremental.items()
                                  if key != 'incremental_from_mtime_ns'}
        assert incremental_comparison == full
        regressions.append({'mode': mode, 'initial_conflicts': initial['conflicts'],
                            'incremental': incremental_comparison, 'full_collection': full,
                            'quarantined_files': [
                                {'path': str((quarantine / name).relative_to(ROOT)),
                                 'sha256': hashlib.sha256((quarantine / name).read_bytes()).hexdigest()}
                                for name in (bad.name, bad.with_suffix('.log').name)]})
    record = {'status': 'INCREMENTAL_CONFLICT_QUARANTINE_FIX_VERIFIED',
              'source': previous['source'], 'source_sha256': source_sha256,
              'required_rule': previous['required_rule'],
              'regression': {key: regressions[0]['incremental'][key]
                             for key in ('certified_n', 'unresolved_n', 'conflicts')},
              'regressions': regressions, 'full_collection_matches': True,
              'incomplete_repair': previous['incomplete_repair'],
              'previous_certificate': str(previous_path.relative_to(ROOT)),
              'previous_certificate_sha256': hashlib.sha256(previous_path.read_bytes()).hexdigest(),
              'previous_source_sha256': previous['source_sha256'],
              'production_changed': False}
    assert record['regression'] == previous['regression']
    (ROOT / 'certificates/incremental_conflict_quarantine_fix_v2.json').write_text(
        json.dumps(record, indent=2) + '\n')
    return {'status': 'INCREMENTAL_CONFLICT_QUARANTINE_FIX_AUDIT_OK',
            'source_sha256': source_sha256,
            'quarantined_conflict_sources_removed': True,
            'previous_certificate': record['previous_certificate'],
            'previous_certificate_sha256': record['previous_certificate_sha256'],
            'source_revision_revalidated': True}


def validate_class_source_diagnostic(K, n, path=None):
    certificates = ROOT / 'certificates'
    path = path or certificates / f'K{K}_{n}_class_source.json'
    record = json.loads(path.read_text())
    assert record['status'] == 'DESCENT_CLASS_SOURCE_REVIEWED_NOT_A_CLASSIFICATION'
    assert record['kind'] == 'DISABLE_MORDELL_ONLY' and record['n'] == n
    delta = record['delta']
    source = ROOT / record['source']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == record['source_sha256']
    marker = b'\nnlist=eval(getenv("NLIST"));'
    prefix, separator, _ = source.read_bytes().partition(marker)
    assert separator
    addition = (f'\ncube_descent_mordell(n,g,a,b,c,delta)=0;\n'
                f'cube_descent_filter({n},{delta},1,1);\n').encode()
    script = ROOT / record['script']
    assert script.read_bytes() == prefix + addition
    assert hashlib.sha256(script.read_bytes()).hexdigest() == record['script_sha256']
    raw = ROOT / record['raw']
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == record['raw_sha256']
    assert hashlib.sha256(raw.with_suffix('.log').read_bytes()).hexdigest() == record['raw_log_sha256']
    assert gp_log_is_clean(raw.with_suffix('.log'))
    lines = raw.read_text().splitlines()
    assert len(lines) == 1 and lines[0].startswith(f'CUBE_DESCENT n={n} delta={delta} cases=')
    class_path = ROOT / record['class_certificate']
    assert hashlib.sha256(class_path.read_bytes()).hexdigest() == record['class_certificate_sha256']
    classes = json.loads(class_path.read_text())
    assert classes['previous_unresolved_source'] == record['raw']
    assert classes['previous_unresolved_sha256'] == record['raw_sha256']
    assert not classes['whole_integer_certificate']
    assert [item['class_g_a_b_c'] for item in classes['classes']] == json.loads(lines[0].split(' unresolved=', 1)[1])
    assert classes['classes'] and all(item['delta'] == delta for item in classes['classes'])
    assert any(item['K'] == K and item['EXCLUDE_CLASS'] for item in classes['classes'])
    if not classes['covered_all_previous_classes']:
        target_path = certificates / f'descent_{n}_family.json'
        target = json.loads(target_path.read_text())
        assert target['n'] == n and target['class_certificate'] == str(class_path.relative_to(ROOT))
        assert target['class_certificate_sha256'] == hashlib.sha256(class_path.read_bytes()).hexdigest()
        proof = historical_proof(ROOT / target['certificate'], target['n'])
        assert single_success(proof.read_text(), n) and gp_log_is_clean(proof.with_suffix('.log'))
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    if 'diagnostic' in record:
        diagnostic_path = ROOT / record['diagnostic']
        assert hashlib.sha256(diagnostic_path.read_bytes()).hexdigest() == record['diagnostic_sha256']
        diagnostic = json.loads(diagnostic_path.read_text())
        assert diagnostic['status'] == 'DESCENT_CLASS_DIAGNOSTIC_COMPLETE_NOT_A_CLASSIFICATION'
        assert diagnostic['kind'] == record['kind'] and diagnostic['n'] == n and diagnostic['delta'] == delta
        for key in ('source', 'source_sha256', 'script', 'script_sha256', 'raw', 'raw_sha256', 'raw_log_sha256'):
            assert diagnostic[key] == record[key]
        assert not diagnostic['whole_integer_certificate'] and not diagnostic['used_for_classification']
        assert diagnostic['classes'] == [item['class_g_a_b_c'] for item in classes['classes']]
    return {'status': 'DESCENT_CLASS_SOURCE_AUDIT_OK', 'n': n, 'K': K, 'delta': delta,
            'source_sha256': record['source_sha256'], 'whole_integer_certificate': False}


def validate_descent_class_diagnostic_tool():
    record = json.loads((ROOT / 'certificates/descent_class_diagnostic_tool.json').read_text())
    assert record['status'] == 'DESCENT_CLASS_DIAGNOSTIC_TOOL_REGRESSION_OK'
    assert record['n'] == 2999999 and record['K'] == 1875 and record['delta'] == 50
    assert not record['production_changed'] and not record['whole_integer_certificate']
    for key in ('tool', 'diagnostic', 'raw', 'script', 'class_certificate', 'class_source'):
        path = ROOT / record[key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record[key + '_sha256']
    assert record['matches_original_raw']
    assert record['matches_original_script']
    assert (ROOT / record['raw']).read_bytes() == (ROOT / 'work/targeted_2999999_delta50_no_mordell.txt').read_bytes()
    assert (ROOT / record['script']).read_bytes() == (ROOT / 'work/inspect_2999999_delta50_no_mordell.gp').read_bytes()
    result = validate_class_source_diagnostic(record['K'], record['n'], ROOT / record['class_source'])
    actual = record['actual_case']
    actual_path = ROOT / actual['class_source']
    assert hashlib.sha256(actual_path.read_bytes()).hexdigest() == actual['class_source_sha256']
    actual_result = validate_class_source_diagnostic(actual['K'], actual['n'], actual_path)
    mixed = record['mixed_case']
    mixed_path = ROOT / mixed['class_source']
    assert hashlib.sha256(mixed_path.read_bytes()).hexdigest() == mixed['class_source_sha256']
    mixed_result = validate_class_source_diagnostic(mixed['K'], mixed['n'], mixed_path)
    return {'status': 'DESCENT_CLASS_DIAGNOSTIC_TOOL_AUDIT_OK', 'n': record['n'],
            'K': record['K'], 'class_source': result, 'actual_case': actual_result,
            'mixed_case': mixed_result, 'whole_integer_certificate': False}


def validate_targeted_n(K, n, extra_curve_records=()):
    validate_targeted_family()
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import check_proof_classes, entry_class_checks, digest, fields, table_map
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / f'K{K}_{n}_experiment.json').read_text())
    assert record['n'] == n and record['K'] == K
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    selector_path = ROOT / record['selector']
    assert digest(selector_path) == record['selector_sha256']
    selector = json.loads(selector_path.read_text())
    assert digest(ROOT / selector['family_certificate']) == selector['family_certificate_sha256']
    entry = next(item for item in selector['candidates'] if item['n'] == n)
    assert K in {item['K'] for item in entry['matching_classes']}
    class_path = ROOT / record['class_certificate']
    assert digest(class_path) == record['class_certificate_sha256']
    classes = json.loads(class_path.read_text())
    assert classes['status'] == 'FAMILY_CLASSES_EXCLUDED' and classes['n'] == n
    assert not classes['whole_integer_certificate']
    if (certificates / f'K{K}_{n}_class_source.json').is_file():
        validate_class_source_diagnostic(K, n)
    previous = ROOT / classes['previous_unresolved_source']
    assert previous == ROOT / entry['source']
    assert digest(previous) == classes['previous_unresolved_sha256'] == entry['source_sha256']
    expected = entry_class_checks(n, entry, table_map(extra_curve_records))
    assert classes == expected and K in {item['K'] for item in classes['classes'] if item['EXCLUDE_CLASS']}
    covered = [item for item in classes['classes'] if item['EXCLUDE_CLASS']]
    assert len(covered) == len(entry['matching_classes'])
    assert sum(not item['EXCLUDE_CLASS'] for item in classes['classes']) == entry['nonmatching_classes']
    assert classes['covered_all_previous_classes'] == entry['all_remaining_classes_covered']
    if record['status'] == f'K{K}_{n}_PARTIAL_CLASS_EXCLUDED_NOT_N_CERTIFIED':
        assert not record['newly_certified'] and not record['whole_integer_certificate']
        assert record['baseline'] is None and record['gp_time_ratio'] is None
        assert not record['baseline_used_for_speedup'] and not classes['covered_all_previous_classes']
        proof = ROOT / record['partial_attempt']
        text = proof.read_text()
        assert not single_success(text, n) and gp_log_is_clean(proof.with_suffix('.log'))
        assert 'THUE_ERROR ' not in text and 'N_ERROR ' not in text
        assert digest(proof) == record['partial_attempt_sha256']
        assert digest(proof.with_suffix('.log')) == record['partial_log_sha256']
        check_proof_classes(text, n, classes)
        assert not (ROOT / 'certificates' / f'descent_{n}_family.json').exists()
        return {'status': 'TARGETED_PARTIAL_CLASS_AUDIT_OK', 'n': n, 'K': K,
                'covered_classes': len(covered), 'whole_integer_certificate': False}
    has_baseline = record['baseline'] is not None
    expected_status = 'DUAL_PATH_CERTIFIED_NOT_DEPLOYED' if has_baseline else 'TARGETED_CERTIFIED_NOT_DEPLOYED'
    assert record['status'] == f'K{K}_{n}_{expected_status}'
    target_path = ROOT / record['target_certificate']
    assert digest(target_path) == record['target_certificate_sha256']
    target = json.loads(target_path.read_text())
    assert target['n'] == n and target['K'] == K
    assert target['newly_certified'] == record['newly_certified']
    assert target['status'] == ('FAMILY_DUAL_PATH_CERTIFIED' if has_baseline else 'FAMILY_TARGETED_CERTIFIED')
    for key, record_key in [('source', 'solver'), ('source_sha256', 'solver_sha256'),
                            ('family_certificate', 'family_certificate'),
                            ('family_certificate_sha256', 'family_certificate_sha256'),
                            ('regression', 'family_regression'),
                            ('regression_sha256', 'family_regression_sha256'),
                            ('class_certificate', 'class_certificate'),
                            ('class_certificate_sha256', 'class_certificate_sha256')]:
        assert target[key] == record[record_key]
    for key in ('solver', 'family_certificate', 'family_regression'):
        path = ROOT / record[key]
        assert digest(path) == record[key + '_sha256']
    safe = current_safe_proof(n)
    proof = historical_proof(ROOT / target['certificate'], n)
    text = proof.read_text()
    assert single_success(text, n) and gp_log_is_clean(proof.with_suffix('.log'))
    assert digest(proof) == target['certificate_sha256']
    assert digest(proof.with_suffix('.log')) == target['log_sha256']
    solutions = parse_solutions(text)
    verify_solutions(solutions)
    assert [list(row) for row in sorted(solutions)] == target['solutions']
    assert parse_solutions(safe.read_text()) == solutions
    actual = fields(text, n)
    for key in ('base', 'strong', 'ne', 'after'):
        assert target[key] == actual[key]
    assert target['time_ms'] == actual['time'] and target['inverted'] == actual.get('inverted', 0)
    assert target['mode'] == 'NOINVERT=1'
    check_proof_classes(text, n, classes)
    previous = record.get('preexisting_complete_certificates', [])
    for item in previous:
        previous_path = historical_proof(ROOT / item['certificate'], n)
        previous_text = previous_path.read_text()
        assert single_success(previous_text, n) and gp_log_is_clean(previous_path.with_suffix('.log'))
        assert digest(previous_path) == item['certificate_sha256']
        assert parse_solutions(previous_text) == solutions
    baseline = record['baseline']
    if baseline is None:
        assert record['newly_certified'] == (not previous)
        assert not record['baseline_used_for_speedup']
        assert record['gp_time_ratio'] is None
        before = None
    else:
        assert not record['newly_certified'] and record['baseline_used_for_speedup']
        baseline_proof = historical_proof(ROOT / baseline['certificate'], n)
        baseline_text = baseline_proof.read_text()
        assert single_success(baseline_text, n) and gp_log_is_clean(baseline_proof.with_suffix('.log'))
        assert digest(baseline_proof) == baseline['certificate_sha256']
        assert digest(baseline_proof.with_suffix('.log')) == baseline['log_sha256']
        assert parse_solutions(baseline_text) == solutions
        before = fields(baseline_text, n)
        assert before['base'] == actual['base'] and before['strong'] == actual['strong']
        assert all(baseline[key] == before[key] for key in ('base', 'strong', 'ne', 'after', 'time'))
        assert math.isclose(record['gp_time_ratio'], before['time'] / actual['time'])
    result = {'status': 'TARGETED_N_AUDIT_OK', 'n': n, 'K': K,
              'newly_certified': record['newly_certified'], 'family_ms': actual['time'],
              'baseline_ms': before['time'] if before else None, 'gp_time_ratio': record['gp_time_ratio']}
    comparison_path = certificates / f'K{K}_{n}_comparison.json'
    if comparison_path.is_file():
        from compare_targeted_baseline import validate_comparison
        result['comparison'] = validate_comparison(K, n)
    return result


def validate_curve_pair_3624641():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from bind_curve_pair_3624641 import OUT, build_report
    from build_curve_pair_3624641 import main as validate_curve_pair_source
    from certify_targeted_n import digest
    from regress_curve_pair_3624641 import validate as validate_regression
    validate_curve_pair_source()
    family = json.loads((ROOT / 'certificates/curve_pair_3624641.json').read_text())
    assert family['curve_count'] == 2 and not family['production_changed']
    assert not family['running_snapshots_changed'] and not family['whole_range_classification']
    targeted = validate_targeted_n(20766483, 3624641, family['curves'])
    assert not targeted['newly_certified'] and targeted['baseline_ms'] == 1048350
    assert targeted['family_ms'] == 86594
    assert math.isclose(targeted['gp_time_ratio'], 12.10649698593436)
    regression = validate_regression()
    provenance = json.loads(OUT.read_text())
    assert provenance == build_report()
    assert provenance['rank0_classes'] == 4 and not provenance['original_used_as_whole_certificate']
    assert not provenance['whole_integer_certificate'] and provenance['complete_after'] == 0
    assert sum(len(row['integral_table_exclusions']) for row in provenance['sources']) == 3
    correction = json.loads((ROOT / 'certificates/curve_pair_3624641_correction.json').read_text())
    assert correction['status'] == 'AFTER_SEMANTICS_DUAL_PATH_CORRECTION_REVIEWED'
    assert correction['n'] == 3624641 and correction['raw_proofs_unchanged']
    assert not correction['newly_certified'] and not correction['production_changed']
    assert correction['current_after'] == 0 and correction['baseline']['after'] == 3
    assert math.isclose(correction['gp_time_ratio'], targeted['gp_time_ratio'])
    for item in correction['superseded_metadata']:
        path = ROOT / item['path']
        assert digest(path) == item['sha256'] and not item['used_for_current_classification']
        assert json.loads(path.read_text())['newly_certified'] is True
    for key in ('current_target', 'current_experiment'):
        assert digest(ROOT / correction[key]) == correction[key + '_sha256']
    baseline = ROOT / correction['baseline']['certificate']
    assert digest(baseline) == correction['baseline']['certificate_sha256']
    assert digest(baseline.with_suffix('.log')) == correction['baseline']['log_sha256']
    assert single_success(baseline.read_text(), 3624641) and gp_log_is_clean(baseline.with_suffix('.log'))
    return {'status': 'CURVE_PAIR_3624641_COMPLETE_BADNESS_AUDIT_OK',
            'n': 3624641, 'good': False, 'after': 0,
            'targeted': targeted, 'regression': regression,
            'rank0_classes': 4, 'integral_table_classes': 3,
            'after_semantics_corrected': True, 'newly_certified': False,
            'production_changed': False, 'whole_range_classification': False}


def validate_curve_pair_3677185():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from build_curve_pair_3677185 import FAMILY, main as validate_family
    from certify_targeted_n import digest
    from regress_curve_pair_3677185 import validate as validate_regression
    from review_queue_supplement import review_supplement
    validate_family()
    family = json.loads(FAMILY.read_text())
    assert family['curve_count'] == 2 and not family['production_changed']
    assert family['total_experimental_curve_count'] == 108 and family['total_table_entries'] == 126
    targeted = validate_targeted_n(89832677808, 3677185, family['curves'])
    regression = validate_regression()
    experiment = json.loads((ROOT / 'certificates/K89832677808_3677185_experiment.json').read_text())
    selector = json.loads((ROOT / experiment['selector']).read_text())
    entry = selector['candidates'][0]
    assert len(entry['matching_classes']) == 3 and entry['nonmatching_classes'] == 0
    assert entry['all_remaining_classes_covered']
    classes = json.loads((ROOT / experiment['class_certificate']).read_text())
    assert len(classes['classes']) == 3 and classes['covered_all_previous_classes']
    expected = {(8, 89832677808), (3, 808494100272), (24, 808494100272)}
    assert {(row['delta'], row['K']) for row in classes['classes']} == expected
    assert all(row['EXCLUDE_CLASS'] and not row['survivors'] for row in classes['classes'])
    for K in (89832677808, 808494100272):
        curve = json.loads((ROOT / f'certificates/mordell_K{K}_integral.json').read_text())
        assert curve['rank_bounds'] == curve['sage_rank_bounds'] == [1, 1]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis'] and curve['integral_points'] == []
        evidence = ROOT / curve['pari_rank_evidence']
        assert digest(evidence) == curve['pari_rank_evidence_sha256']
        assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    assert classes['previous_unresolved_sha256'] == '94789ce23d907396a7549423e993aaf0526d7855820f14ecc24ab03f59cc2b4d'
    assert len(classes['additional_unresolved_sources']) == 1
    second = ROOT / classes['additional_unresolved_sources'][0]['source']
    assert digest(second) == classes['additional_unresolved_sources'][0]['sha256']
    assert not single_success(second.read_text(), 3677185)
    target = json.loads((ROOT / 'certificates/descent_3677185_family.json').read_text())
    text = historical_proof(ROOT / target['certificate'], 3677185).read_text()
    assert text.splitlines().count('MORDELL_INTEGRAL_TABLE K=89832677808 points=0') == 1
    assert text.splitlines().count('MORDELL_INTEGRAL_TABLE K=808494100272 points=0') == 2
    historical = json.loads((ROOT / 'certificates/big_rank_queue_bl_supplement.json').read_text())
    assert historical['status'] == 'QUEUE_SUPPLEMENT_COMPLETE_NOT_A_RANGE_CLASSIFICATION'
    assert historical['supplements'][0]['certificate'] == target['certificate']
    assert historical['supplements'][0]['certificate_sha256'] == target['certificate_sha256']
    supplement = review_supplement(ROOT / 'work/big_rank_queue_bl_16.json',
                                   ROOT / 'certificates/big_rank_queue_bl_supplement_v2.json')
    assert supplement['requested_count'] == 16 and supplement['raw_newly_certified'] == 14
    assert supplement['raw_already_certified'] == 1 and supplement['raw_unresolved'] == 1
    assert not supplement['raw_queue_finished'] and supplement['supplement_finished']
    assert supplement['unresolved_after_supplement'] == []
    assert len(supplement['supplements']) == 1
    later = supplement['supplements'][0]
    assert later['n'] == 3677185 and later['later_complete_proof']
    assert later['certificate'] == 'work/thue_retries/000367/3677185_fullCuberoot.txt'
    assert later['certificate_sha256'] == digest(ROOT / later['certificate'])
    queue = json.loads((ROOT / 'work/big_rank_queue_bl_16.json').read_text())
    original = next(row for row in queue['results'] if row['n'] == 3677185)
    assert original['returncode'] == 124 and original['status'] == 'unresolved_not_a_certificate'
    assert original['proof_sha256'] == classes['previous_unresolved_sha256']
    return {'status': 'CURVE_PAIR_3677185_COMPLETE_BADNESS_AUDIT_OK', 'n': 3677185,
            'good': False, 'after': target['after'], 'curve_classes_excluded': 3,
            'targeted': targeted, 'regression': regression,
            'bl_supplement_finished': True, 'two_timeout_attempts_preserved': True,
            'production_changed': False, 'whole_range_classification': False}


def validate_K89832677808_3677185():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from build_K89832677808_family import FAMILY, main as validate_family
    from certify_targeted_n import digest
    from regress_K89832677808 import validate as validate_regression
    from review_queue_supplement import review_supplement
    validate_family()
    family = json.loads(FAMILY.read_text())
    assert family['curve_count'] == 1 and not family['production_changed']
    assert family['total_experimental_curve_count'] == 107 and family['total_table_entries'] == 125
    targeted = validate_targeted_n(89832677808, 3677185, family['curves'])
    regression = validate_regression()
    experiment = json.loads((ROOT / 'certificates/K89832677808_3677185_experiment.json').read_text())
    selector = json.loads((ROOT / experiment['selector']).read_text())
    entry = selector['candidates'][0]
    assert len(entry['matching_classes']) == 1 and entry['nonmatching_classes'] == 1
    assert not entry['all_remaining_classes_covered']
    classes = json.loads((ROOT / experiment['class_certificate']).read_text())
    assert len(classes['classes']) == 2 and not classes['covered_all_previous_classes']
    fallback = next(row for row in classes['classes'] if row['K'] == 808494100272)
    assert fallback['delta'] == 3 and not fallback['EXCLUDE_CLASS']
    assert fallback['reason'] == 'no_complete_integral_table'
    curve = json.loads((ROOT / 'certificates/mordell_K89832677808_integral.json').read_text())
    assert curve['rank_bounds'] == curve['sage_rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == curve['saturation_index'] == 1
    assert curve['input_points'] == curve['saturated_basis'] and curve['integral_points'] == []
    evidence = ROOT / curve['pari_rank_evidence']
    assert evidence == ROOT / 'work/targeted_family_3677185_rank_evidence.txt'
    assert digest(evidence) == curve['pari_rank_evidence_sha256'] == classes['previous_unresolved_sha256']
    assert curve['pari_rank_line'] in evidence.read_text().splitlines()
    supplement = review_supplement(ROOT / 'work/big_rank_queue_bl_16.json',
                                   ROOT / 'certificates/big_rank_queue_bl_supplement.json')
    assert supplement['requested_count'] == 16 and supplement['raw_newly_certified'] == 14
    assert supplement['raw_already_certified'] == 1 and supplement['raw_unresolved'] == 1
    assert not supplement['raw_queue_finished'] and supplement['supplement_finished']
    assert supplement['unresolved_after_supplement'] == []
    target = json.loads((ROOT / 'certificates/descent_3677185_family.json').read_text())
    assert len(supplement['supplements']) == 1
    later = supplement['supplements'][0]
    assert later['n'] == 3677185 and later['later_complete_proof']
    assert later['certificate'] == target['certificate']
    assert experiment['target_certificate'] == 'certificates/descent_3677185_family.json'
    assert later['certificate_sha256'] == target['certificate_sha256']
    queue = json.loads((ROOT / 'work/big_rank_queue_bl_16.json').read_text())
    original = next(row for row in queue['results'] if row['n'] == 3677185)
    assert original['returncode'] == 124 and original['status'] == 'unresolved_not_a_certificate'
    assert original['proof_sha256'] == digest(evidence)
    return {'status': 'K89832677808_3677185_COMPLETE_AUDIT_OK', 'n': 3677185,
            'good': False, 'delta8_curve_classes_excluded': 1,
            'exact_fallback_classes_retained': 1, 'targeted': targeted,
            'regression': regression, 'bl_supplement_finished': True,
            'original_timeout_preserved': True, 'production_changed': False,
            'whole_range_classification': False}


def validate_review_progress_backends():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest
    thread = json.loads((ROOT / 'certificates/review_progress_parallel_bj_bk.json').read_text())
    process = json.loads((ROOT / 'certificates/review_progress_process_bj_bk.json').read_text())
    assert thread.get('backend', 'thread') == 'thread' and process['backend'] == 'process'
    for record in (thread, process):
        assert record['status'] == 'REVIEW_PROGRESS_PARALLEL_IDENTICAL_RESULTS'
        assert record['queues'] == ['bj', 'bk'] and record['workers'] == 2
        assert record['identical_results'] and record['result_order_preserved']
        assert record['all_proof_checks_repeated'] and not record['production_changed']
        assert not record['whole_range_classification']
        assert [row['queue'] for row in record['reports']] == record['queues']
        for row in record['reports']:
            assert row['supplement_finished'] and row['requested_count'] == 16
            for key in ('base_review', 'supplement'):
                assert digest(ROOT / row[key]) == row[key + '_sha256']
    for index, queue in enumerate(('bj', 'bk')):
        for key in ('base_review_sha256', 'supplement_sha256'):
            assert thread['reports'][index][key] == process['reports'][index][key]
    assert thread['wall_time_ratio'] < 1.5 < process['wall_time_ratio']
    return {'status': 'REVIEW_PROCESS_BACKEND_VERIFIED',
            'thread_wall_time_ratio': thread['wall_time_ratio'],
            'process_wall_time_ratio': process['wall_time_ratio'],
            'thread_adopted': False, 'process_adopted': True,
            'identical_results': True, 'all_proof_checks_repeated': True,
            'benchmark_script_sha256': digest(ROOT / 'experiments/benchmark_progress_parallel.py'),
            'process_helper_sha256': digest(ROOT / 'experiments/process_operations.py'),
            'whole_range_classification': False}


def validate_high_precision_3650401():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_targeted_n import digest
    result = validate_targeted_solver_complete(3650401)
    assert result['newly_certified'] and not result['new_integral_table_used']
    record = json.loads((ROOT / 'certificates/descent_3650401_targeted_solver.json').read_text())
    family_path = ROOT / record['family_certificate']
    family = json.loads(family_path.read_text())
    assert family['realprecision'] == record['realprecision'] == 8192
    assert family['solver'] == record['solver'] == 'src/thue_crt.gp'
    assert digest(family_path) == record['family_certificate_sha256']
    assert digest(ROOT / family['solver']) == family['solver_sha256'] == record['solver_sha256']
    assert not family['production_changed'] and not family['whole_range_classification']
    text = (ROOT / record['certificate']).read_text()
    assert 'e_PREC' not in text and 'THUE_ERROR ' not in text and 'N_ERROR ' not in text
    assert record['fields']['time'] == 645571 and record['fields']['after'] == 3
    incomplete = json.loads((ROOT / 'certificates/incomplete_curves_3650401.json').read_text())
    assert incomplete['status'] == 'INCOMPLETE_CURVES_NOT_A_NONEXISTENCE_PROOF'
    assert incomplete['n'] == 3650401 and not incomplete['whole_integer_certificate']
    assert digest(ROOT / incomplete['independent_certificate']) == incomplete['independent_certificate_sha256']
    assert incomplete['independent_proof_realprecision'] == 8192
    evidence = (ROOT / 'work/targeted_family_3650401.txt').read_text()
    for item in incomplete['curves']:
        raw = ROOT / item['raw']
        assert digest(raw) == item['raw_sha256']
        assert digest(raw.with_suffix('.log')) == item['log_sha256']
        raw_text = raw.read_text()
        assert f'SAGE_RANK_BOUNDS {tuple(item["sage_rank_bounds"])}' in raw_text
        rank = item['pari_rank_bounds'][0]
        assert item['pari_rank_bounds'] == [rank, rank]
        assert f'PARI_RANK_BOUNDS ({rank}, {rank})' in raw_text
        assert f'DESCENT_MORDELL_DATA K={item["K"]} rank_data=[{rank}, {rank}, 0,' in evidence
        assert 'INPUT_POINTS' not in raw_text and 'INTEGRAL_ENUMERATION_FINISHED' not in raw_text
        assert item['timeout_seconds'] == 1200 and not item['generator_complete']
        assert not item['saturated_basis_complete'] and not item['integral_points_complete']
        assert not item['used_for_classification']
    return {'status': 'HIGH_PRECISION_3650401_COMPLETE_AUDIT_OK', 'n': 3650401,
            'realprecision': 8192, 'time_ms': 645571, 'after': 3,
            'incomplete_curves_not_used': len(incomplete['curves']),
            'newly_certified': True, 'whole_range_classification': False}


def validate_targeted_solver_complete(n):
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / f'descent_{n}_targeted_solver.json').read_text())
    assert record['status'] == 'TARGETED_SOLVER_COMPLETE_CERTIFIED'
    assert record['n'] == n and not record['new_integral_table_used']
    if 'realprecision' in record:
        assert isinstance(record['realprecision'], int) and record['realprecision'] >= 38
    proof = historical_proof(ROOT / record['certificate'], n)
    text = proof.read_text()
    assert single_success(text, n) and gp_log_is_clean(proof.with_suffix('.log'))
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == record['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == record['log_sha256']
    solutions = parse_solutions(text)
    assert [list(row) for row in sorted(solutions)] == record['solutions']
    verify_solutions(solutions)
    assert parse_solutions(current_safe_proof(n).read_text()) == solutions
    assert hashlib.sha256((ROOT / record['solver']).read_bytes()).hexdigest() == record['solver_sha256']
    family_path = ROOT / record['family_certificate']
    assert hashlib.sha256(family_path.read_bytes()).hexdigest() == record['family_certificate_sha256']
    targeted_ks = {item['K'] for item in json.loads(family_path.read_text())['curves']}
    used_ks = {int(line.split()[1].split('=')[1]) for line in text.splitlines()
               if line.startswith('MORDELL_INTEGRAL_TABLE K=')}
    assert not used_ks & targeted_ks
    previous = record.get('previous_complete_certificates', [])
    assert record['newly_certified'] == (not previous)
    for item in previous:
        path = historical_proof(ROOT / item['certificate'], n)
        assert single_success(path.read_text(), n) and gp_log_is_clean(path.with_suffix('.log'))
        assert parse_solutions(path.read_text()) == solutions
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['certificate_sha256']
    line = next(line for line in text.splitlines() if line.startswith(f'SEARCH_OK {n} '))
    actual = {key: int(value) for key, value in (field.split('=', 1) for field in line.split()[2:] if '=' in field)}
    assert actual == record['fields']
    return {'status': 'TARGETED_SOLVER_COMPLETE_AUDIT_OK', 'n': n,
            'new_integral_table_used': False, 'newly_certified': record['newly_certified']}


def validate_even_delta_family():
    validate_experimental_union2()
    validate_mordell_integral_tables()
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'even_delta_family_regression.json').read_text())
    assert record['status'] == 'EVEN_DELTA_FAMILY_REGRESSION_ALL23_PASSED'
    assert record['curve_count'] == 30 and not record['used_for_classification']
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    base_path = ROOT / record['base_certificate']
    assert hashlib.sha256(base_path.read_bytes()).hexdigest() == record['base_certificate_sha256']
    base = json.loads(base_path.read_text())
    assert base['status'] == 'EVEN_DELTA_FAMILY_TABLES_NOT_A_CLASSIFICATION'
    assert base['curve_count'] == base['empty_integral_curves'] + base['nonempty_integral_curves'] == 30
    assert (base['empty_integral_curves'], base['nonempty_integral_curves']) == (23, 7)
    assert base['total_experimental_curve_count'] == 43 and base['total_table_entries'] == 61
    assert not base['used_for_classification'] and not base['production_changed']
    assert not base['running_snapshots_changed'] and base['fixed_table_size_unchanged'] == 18
    rank_scan = ROOT / base['rank_scan']
    rank_lines = rank_scan.read_text().splitlines()
    assert len([line for line in rank_lines if line.startswith('SMALLK t=')]) == 81
    assert rank_lines.count('SMALLK_SCAN_FINISHED') == 1
    assert not rank_scan.with_suffix('.log').read_text()
    assert hashlib.sha256(rank_scan.read_bytes()).hexdigest() == base['rank_scan_sha256']
    scan_path = ROOT / base['candidate_scan']
    scan = json.loads(scan_path.read_text())
    assert scan['status'] == 'CANDIDATE_SCAN_NOT_A_CLASSIFICATION'
    assert scan['finished'] == 39 and scan['incomplete'] == 0 and not scan['production_changed']
    assert scan['source_sha256'] == base['rank_scan_sha256']
    assert hashlib.sha256(scan_path.read_bytes()).hexdigest() == base['candidate_scan_sha256']
    assert base['candidate_scan_json_sha256'] == base['candidate_scan_sha256']
    expected_t = [17, 18, 22, 23, 25, 26, 29, 30, 33, 34, 35, 40, 41, 45, 46,
                  47, 50, 51, 53, 58, 59, 63, 65, 70, 71, 72, 74, 75, 77, 80]
    assert [item['t'] for item in base['curves']] == expected_t
    addition = b''
    for item in base['curves']:
        t, K = item['t'], item['K']
        delta = 2 * t
        assert item['delta'] == delta and K == item['C'] == 3 * t * t
        assert item['A'] == 'n' and item['B'] == 1 and item['offset'] == 3 * t
        assert item['class_g_a_b_c'] == '[1,n,1,1]' and not item['whole_integer_certificate']
        assert item['generic_minimal_class_excluded']
        path = ROOT / item['curve_certificate']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(path.read_text())
        rank = item['rank']
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        points = curve['integral_points']
        assert len(points) == item['integral_points']
        assert all(X > 0 and Y * Y == X ** 3 - K for X, Y in points)
        positive = sorted(Y - 3 * t for X, Y in points if Y - 3 * t > 0)
        assert positive == item['positive_offsets']
        assert not positive or max(positive) <= delta
        raw = path.with_name(path.stem + '_sage.txt')
        assert f'INTEGRAL_POINTS {points}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').read_text()
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['curve_raw_sha256']
        table = str(points).replace(' ', '') if points else '-1'
        addition += f'  if(K=={K},return({table}));\n'.encode()
    assert hashlib.sha256(addition).hexdigest() == base['addition_sha256']
    solver = ROOT / base['solver']
    previous = ROOT / base['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == base['solver_sha256'] == record['solver_sha256']
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == base['base_source_sha256']
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == previous.read_bytes().replace(marker, addition + marker, 1)
    small = record['first1000']
    small_path = ROOT / small['file']
    assert successful_output(small_path.read_text(), 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_path.read_text())) == small['solution_rows'] == 11
    good = record['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    target = json.loads((certificates / 'descent_2694639_even_delta_family.json').read_text())
    assert target['status'] == 'EVEN_DELTA_FAMILY_COMPLETE_N_CERTIFIED' and target['n'] == 2694639
    assert target['family_certificate_sha256'] == record['base_certificate_sha256']
    assert target['source_sha256'] == record['solver_sha256']
    assert target['regression_sha256'] == hashlib.sha256((ROOT / target['regression']).read_bytes()).hexdigest()
    assert target['regression'] == str((certificates / 'even_delta_family_regression.json').relative_to(ROOT))
    assert (target['base'], target['strong'], target['ne'], target['after']) == (127, 34, 257, 1)
    assert target['inverted'] == 0 and target['time_ms'] == 407658
    assert not target['solutions'] and not target['family_used_for_class_exclusion']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    proof_text = proof.read_text()
    assert single_success(proof_text, 2694639) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(proof_text)
    assert 'CUBE_DESCENT n=2694639 delta=2 cases=8 unresolved=[[1, 1, 2694639, 1], [3, 9, 898213, 3]]' in proof_text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    return {'status': 'EVEN_DELTA_FAMILY_AUDIT_OK', 'curve_count': 30,
            'empty_integral_curves': 23, 'nonempty_integral_curves': 7,
            'noncube_solution_rows': len(solutions), 'target_n': 2694639,
            'target_time_ms': target['time_ms'], 'family_used_for_class_exclusion': False,
            'production_changed': False}


def validate_k17328_k1083_experiment():
    from fractions import Fraction

    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K17328_K1083_experiment.json').read_text())
    assert record['status'] == 'K17328_K1083_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2675009 and not record['production_changed']
    assert record['fixed_table_size_unchanged'] == 18
    assert not record['baseline_used_for_speedup'] and record['gp_time_ratio'] is None
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] not in (17328, 1083) for item in tables)
    assert [(item['K'], item['delta']) for item in record['classes']] == [(17328, 19), (1083, 38)]
    for item in record['classes']:
        K, delta, rank = item['K'], item['delta'], item['rank']
        curve_path = ROOT / item['curve_certificate']
        assert hashlib.sha256(curve_path.read_bytes()).hexdigest() == item['curve_certificate_sha256']
        curve = json.loads(curve_path.read_text())
        assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        for x_text, y_text in curve['saturated_basis']:
            x, y = Fraction(x_text), Fraction(y_text)
            assert y * y == x ** 3 - K
        raw = certificates / f'mordell_K{K}_integral_sage.txt'
        assert f'INTEGRAL_POINTS {curve["integral_points"]}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert not raw.with_suffix('.log').read_text()
        class_path = ROOT / item['class_certificate']
        assert hashlib.sha256(class_path.read_bytes()).hexdigest() == item['class_certificate_sha256']
        classes = json.loads(class_path.read_text())
        assert classes['status'] == f'K{K}_CLASS_EXCLUDED'
        assert classes['n'] == record['n'] and classes['delta'] == delta
        assert classes['EXCLUDE_CLASS'] == 1 and not classes['survivors']
        assert not classes['whole_integer_certificate']
        assert classes['class_g_a_b_c'] == [1, record['n'], 1, 1]
        if delta % 2 == 0:
            expected = (record['n'], 3 * delta // 2, 1, 3 * delta ** 2 // 4)
        else:
            expected = (2 * record['n'], 3 * delta, 4, 3 * delta ** 2)
        assert (classes['A'], classes['off'], classes['B'], classes['C']) == expected
        assert classes['K'] == classes['B'] ** 2 * classes['C'] == K
        assert [[row['X'], row['Y']] for row in classes['point_checks']] == curve['integral_points']
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == classes['curve_raw_sha256']
        for row in classes['point_checks']:
            X, Y, N = row['X'], row['Y'], row['U_minus_offset']
            assert Y * Y == X ** 3 - K and X % classes['B'] == Y % classes['B'] == 0
            assert (row['s'], row['U']) == (X // classes['B'], Y // classes['B'])
            assert N == row['U'] - classes['off']
            if N <= 0:
                assert row['exclusion'] == 'nonpositive_N'
            else:
                assert N % classes['A'] != 0 and row['exclusion'] == 'N_not_divisible_by_A'
        previous = ROOT / classes['previous_unresolved_source']
        assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
        prefix = f'CUBE_DESCENT n={record["n"]} delta={delta} cases=6 unresolved='
        lines = [line for line in previous.read_text().splitlines() if line.startswith(prefix)]
        assert len(lines) == 1
        assert json.loads(lines[0][len(prefix):]) == [classes['class_g_a_b_c']]
    rank_search = record['rank_search']
    rank_path = ROOT / rank_search['file']
    assert 'CLASS_K 1083' in rank_path.read_text()
    assert '[2, 2, 0, [[19, 76], [817/4, 23351/8]]]' in rank_path.read_text()
    assert hashlib.sha256(rank_path.read_bytes()).hexdigest() == rank_search['sha256']
    assert hashlib.sha256(rank_path.with_suffix('.log').read_bytes()).hexdigest() == rank_search['log_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K17328_K1083_DESCENT_CERTIFIED' and target['n'] == record['n']
    assert target['time_ms'] == record['time_ms'] and target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, record['n']) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=17328 points=2') == 1
    assert text.count('MORDELL_INTEGRAL_TABLE K=1083 points=2') == 1
    assert f'CUBE_DESCENT n={record["n"]} delta=19 cases=6 unresolved=[]' in text
    assert f'CUBE_DESCENT n={record["n"]} delta=38 cases=6 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = (b'  if(K==17328,return([[28,-68],[28,68]]));\n'
                b'  if(K==1083,return([[19,-76],[19,76]]));\n')
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificates', 'curve_certificates'):
        for index, path in enumerate(target[key]):
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == target[key[:-1] + '_sha256'][index]
    assert hashlib.sha256((ROOT / target['regression']).read_bytes()).hexdigest() == target['regression_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K17328_K1083_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_path = ROOT / small['file']
    assert successful_output(small_path.read_text(), 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_path.read_text())) == small['solution_rows'] == 11
    good = regression['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K17328_K1083_EXPERIMENT_AUDIT_OK', 'n': record['n'],
            'time_ms': target['time_ms'], 'curve_integral_points': [2, 2],
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_empty_curve_experiment(K, n):
    from fractions import Fraction

    certificates = ROOT / 'certificates'
    record = json.loads((certificates / f'K{K}_experiment.json').read_text())
    assert record['status'] == f'K{K}_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == n and not record['production_changed']
    assert record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != K for item in tables)
    curve = json.loads((certificates / f'mordell_K{K}_integral.json').read_text())
    rank = record['curve']['rank']
    assert curve['K'] == K and curve['rank_bounds'] == [rank, rank]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == rank and curve['integral_points'] == []
    assert curve['input_points'] == curve['saturated_basis']
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    for x_text, y_text in curve['saturated_basis']:
        x, y = Fraction(x_text), Fraction(y_text)
        assert y * y == x ** 3 - K
    raw_curve = certificates / f'mordell_K{K}_integral_sage.txt'
    assert 'INTEGRAL_POINTS []' in raw_curve.read_text()
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    rank_record = record['rank_search']
    rank_path = ROOT / rank_record['file']
    rank_text = rank_path.read_text()
    assert f'[{rank}, {rank}, 0, [[' in rank_text
    assert all(coordinate in rank_text for point in curve['saturated_basis'] for coordinate in point)
    assert hashlib.sha256(rank_path.read_bytes()).hexdigest() == rank_record['sha256']
    assert hashlib.sha256(rank_path.with_suffix('.log').read_bytes()).hexdigest() == rank_record['log_sha256']
    classes = json.loads((certificates / f'K{K}_class_check.json').read_text())
    assert classes['status'] == f'K{K}_CLASS_EXCLUDED'
    assert classes['n'] == n and classes['delta'] == record['delta']
    assert classes['EXCLUDE_CLASS'] == 1 and classes['empty_integral_set']
    assert not classes['point_checks']
    delta = record['delta']
    partial = record.get('partial_curve')
    remaining = classes.get('remaining_classes', classes.get('survivors', []))
    if partial is None:
        assert not remaining
    else:
        assert remaining == [partial['class_g_a_b_c']]
        pg, pa, pb, pc = partial['class_g_a_b_c']
        if delta % 2 == 0:
            partial_expected = (pg * pa, 3 * delta // 2, pg * pb, 3 * delta ** 2 // 4)
        else:
            partial_expected = (2 * pg * pa, 3 * delta, 4 * pg * pb, 3 * delta ** 2)
        assert (partial['A'], partial['off'], partial['B'], partial['C']) == partial_expected
        assert partial['K'] == partial['B'] ** 2 * partial['C']
        assert partial['rank_bounds'] == [1, 1] and not partial['candidate_points']
        assert not partial['curve_complete'] and not partial['used_for_class_exclusion']
        assert partial['fallback'] == 'exact Thue in the complete integer proof'
        secondary = partial['rank_search']
        assert secondary['effort'] == 5
        secondary_path = ROOT / secondary['file']
        assert secondary_path.read_text().strip() == 'RANK_DATA_EFFORT5 [1, 1, 0, []]'
        assert hashlib.sha256(secondary_path.read_bytes()).hexdigest() == secondary['sha256']
        assert hashlib.sha256(secondary_path.with_suffix('.log').read_bytes()).hexdigest() == secondary['log_sha256']
    assert not classes['whole_integer_certificate']
    g, a, b, c = classes['class_g_a_b_c']
    if delta % 2 == 0:
        expected = (g * a, 3 * delta // 2, g * b, 3 * delta ** 2 // 4)
    else:
        expected = (2 * g * a, 3 * delta, 4 * g * b, 3 * delta ** 2)
    assert (classes['A'], classes['off'], classes['B'], classes['C']) == expected
    assert classes['K'] == classes['B'] ** 2 * classes['C'] == K
    assert (record['curve']['A'], record['curve']['B'], record['curve']['C']) == (classes['A'], classes['B'], classes['C'])
    previous = certificates / f'K{K}_previous_unresolved.txt'
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
    matching = []
    for line in previous.read_text().splitlines():
        if not line.startswith('CUBE_DESCENT ') or ' unresolved=' not in line:
            continue
        head, raw = line.split(' unresolved=', 1)
        fields = head.split()
        if fields[1] == f'n={n}' and fields[2] == f'delta={delta}':
            matching.append(json.loads(raw))
    assert len(matching) == 1 and classes['class_g_a_b_c'] in matching[0]
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == f'K{K}_DESCENT_CERTIFIED' and target['n'] == n
    assert target['after'] == (1 if partial is not None else 0) and not target['solutions']
    assert target['time_ms'] == record['experiment_timing']['time_ms']
    assert target['ne'] == record['experiment_timing']['ne']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, n) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count(f'MORDELL_INTEGRAL_TABLE K={K} points=0') == 1
    assert f'CUBE_DESCENT n={n} delta={delta}' in text
    if partial is None:
        assert ' unresolved=[]' in text
    else:
        assert f' unresolved={remaining}' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert solver == ROOT / record['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = f'  if(K=={K},return(-1));\n'.encode()
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == f'K{K}_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_path = ROOT / small['file']
    small_text = small_path.read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = regression['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({value for value, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for value in {value for value, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {value} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    ratio = None
    if 'baseline' in record:
        baseline = record['baseline']
        baseline_proof = historical_proof(ROOT / baseline['certificate'], target['n'])
        baseline_text = baseline_proof.read_text()
        assert single_success(baseline_text, n) and not parse_solutions(baseline_text)
        assert gp_log_is_clean(baseline_proof.with_suffix('.log'))
        line = next(line for line in baseline_text.splitlines() if line.startswith(f'SEARCH_OK {n} '))
        fields = dict(field.split('=') for field in line.split()[2:] if '=' in field)
        assert (int(fields['base']), int(fields['strong'])) == (target['base'], target['strong'])
        assert (int(fields['ne']), int(fields['after']), int(fields['time'])) == (baseline['ne'], baseline['after'], baseline['time_ms'])
        assert baseline['after'] == 1 and baseline['ne'] - target['ne'] == 2
        assert hashlib.sha256(baseline_proof.read_bytes()).hexdigest() == baseline['certificate_sha256']
        assert hashlib.sha256(baseline_proof.with_suffix('.log').read_bytes()).hexdigest() == baseline['log_sha256']
        ratio = baseline['time_ms'] / target['time_ms']
        assert math.isclose(record['gp_time_ratio'], ratio)
    else:
        assert not record['baseline_used_for_speedup'] and record['gp_time_ratio'] is None
    return {'status': f'K{K}_EXPERIMENT_AUDIT_OK', 'n': n,
            'time_ms': target['time_ms'], 'curve_integral_points': 0, 'curve_rank': rank,
            'noncube_solution_rows': len(solutions), 'newly_certified': 'baseline' not in record,
            'gp_time_ratio': ratio, 'production_changed': False}


def validate_k8993016003_experiment():
    return validate_empty_curve_experiment(8993016003, 2573297)


def validate_k41381388_experiment():
    return validate_empty_curve_experiment(41381388, 2573183)


def validate_k109191267_experiment():
    return validate_empty_curve_experiment(109191267, 2568047)


def validate_k293907_experiment():
    from fractions import Fraction

    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K293907_experiment.json').read_text())
    assert record['status'] == 'K293907_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2551889 and record['delta'] == 2
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    assert not record['baseline_used_for_speedup'] and record['gp_time_ratio'] is None
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 293907 for item in tables)
    curve = json.loads((certificates / 'mordell_K293907_integral.json').read_text())
    assert curve['K'] == 293907 and curve['rank_bounds'] == [2, 2]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 2 and curve['integral_points'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    for x_text, y_text in curve['saturated_basis']:
        x, y = Fraction(x_text), Fraction(y_text)
        assert y * y == x ** 3 - 293907
    raw_curve = certificates / 'mordell_K293907_integral_sage.txt'
    assert 'INTEGRAL_POINTS []' in raw_curve.read_text()
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    rank = record['rank_search']
    assert rank['effort'] == 1
    rank_path = ROOT / rank['file']
    rank_text = rank_path.read_text()
    assert 'RANK_DATA [2, 2, 0, [[' in rank_text
    assert all(coordinate in rank_text for point in curve['saturated_basis'] for coordinate in point)
    assert hashlib.sha256(rank_path.read_bytes()).hexdigest() == rank['sha256']
    assert hashlib.sha256(rank_path.with_suffix('.log').read_bytes()).hexdigest() == rank['log_sha256']
    classes = json.loads((certificates / 'K293907_class_check.json').read_text())
    assert classes['status'] == 'K293907_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [1, 8153, 313, 1]
    assert (classes['A'], classes['off'], classes['B'], classes['C']) == (8153, 3, 313, 3)
    assert classes['K'] == classes['B'] ** 2 * classes['C'] == 293907
    assert classes['empty_integral_set'] and not classes['point_checks']
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    previous = ROOT / classes['previous_unresolved_source']
    assert previous.read_text().count('CUBE_DESCENT n=2551889 delta=2 cases=24 unresolved=[[1, 8153, 313, 1]]') == 1
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K293907_DESCENT_CERTIFIED' and target['n'] == 2551889
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (2048, 400, 5298, 39064)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2551889) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=293907 points=0') == 1
    assert 'CUBE_DESCENT n=2551889 delta=2 cases=24 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==293907,return(-1));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K293907_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_path = ROOT / small['file']
    small_text = small_path.read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = regression['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K293907_EXPERIMENT_AUDIT_OK', 'n': 2551889,
            'time_ms': target['time_ms'], 'curve_integral_points': 0, 'curve_rank': 2,
            'noncube_solution_rows': len(solutions), 'newly_certified': True,
            'production_changed': False}


def validate_k3984495408_experiment():
    from fractions import Fraction

    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K3984495408_experiment.json').read_text())
    assert record['status'] == 'K3984495408_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2548043 and record['delta'] == 3
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    assert not record['baseline_used_for_speedup'] and record['gp_time_ratio'] is None
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 3984495408 for item in tables)
    curve = json.loads((certificates / 'mordell_K3984495408_integral.json').read_text())
    assert curve['K'] == 3984495408 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1 and curve['integral_points'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    x, y = map(Fraction, curve['saturated_basis'][0])
    assert y * y == x ** 3 - 3984495408
    raw_curve = certificates / 'mordell_K3984495408_integral_sage.txt'
    assert 'INTEGRAL_POINTS []' in raw_curve.read_text()
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    rank = record['rank_search']
    assert rank['effort'] == 5
    rank_path = ROOT / rank['file']
    rank_text = rank_path.read_text()
    assert 'RANK_DATA_EFFORT5 [1, 1, 0, [[' in rank_text
    assert all(coordinate in rank_text for coordinate in curve['saturated_basis'][0])
    assert hashlib.sha256(rank_path.read_bytes()).hexdigest() == rank['sha256']
    assert hashlib.sha256(rank_path.with_suffix('.log').read_bytes()).hexdigest() == rank['log_sha256']
    classes = json.loads((certificates / 'K3984495408_class_check.json').read_text())
    assert classes['status'] == 'K3984495408_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [1, 839, 3037, 1]
    assert (classes['A'], classes['off'], classes['B'], classes['C']) == (1678, 9, 12148, 27)
    assert classes['K'] == classes['B'] ** 2 * classes['C'] == 3984495408
    assert classes['empty_integral_set'] and not classes['point_checks']
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    previous = ROOT / classes['previous_unresolved_source']
    assert previous.read_text().strip() == 'CUBE_DESCENT n=2548043 delta=3 cases=4 unresolved=[[1, 839, 3037, 1]]'
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K3984495408_DESCENT_CERTIFIED' and target['n'] == 2548043
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (36, 15, 240, 18697)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2548043) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=3984495408 points=0') == 1
    assert 'CUBE_DESCENT n=2548043 delta=3 cases=4 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==3984495408,return(-1));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K3984495408_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_path = ROOT / small['file']
    small_text = small_path.read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = regression['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K3984495408_EXPERIMENT_AUDIT_OK', 'n': 2548043,
            'time_ms': target['time_ms'], 'curve_integral_points': 0,
            'noncube_solution_rows': len(solutions), 'newly_certified': True,
            'production_changed': False}


def validate_k5483457027_experiment():
    from fractions import Fraction

    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K5483457027_experiment.json').read_text())
    assert record['status'] == 'K5483457027_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2550929 and record['delta'] == 2
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    assert not record['baseline_used_for_speedup'] and record['gp_time_ratio'] is None
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 5483457027 for item in tables)
    curve = json.loads((certificates / 'mordell_K5483457027_integral.json').read_text())
    assert curve['K'] == 5483457027 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1 and curve['integral_points'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    x, y = map(Fraction, curve['saturated_basis'][0])
    assert y * y == x ** 3 - 5483457027
    raw_curve = certificates / 'mordell_K5483457027_integral_sage.txt'
    assert 'INTEGRAL_POINTS []' in raw_curve.read_text()
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    rank = record['rank_search']
    rank_path = ROOT / rank['file']
    rank_text = rank_path.read_text()
    assert 'RANK_DATA [1, 1, 0, [[' in rank_text
    assert all(coordinate in rank_text for coordinate in curve['saturated_basis'][0])
    assert hashlib.sha256(rank_path.read_bytes()).hexdigest() == rank['sha256']
    assert hashlib.sha256(rank_path.with_suffix('.log').read_bytes()).hexdigest() == rank['log_sha256']
    classes = json.loads((certificates / 'K5483457027_class_check.json').read_text())
    assert classes['status'] == 'K5483457027_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [3, 537, 14251, 3]
    assert (classes['A'], classes['off'], classes['B'], classes['C']) == (1611, 3, 42753, 3)
    assert classes['K'] == classes['B'] ** 2 * classes['C'] == 5483457027
    assert classes['empty_integral_set'] and not classes['point_checks']
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    previous = ROOT / classes['previous_unresolved_source']
    assert previous.read_text().strip() == 'CUBE_DESCENT n=2550929 delta=2 cases=12 unresolved=[[3, 537, 14251, 3]]'
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K5483457027_DESCENT_CERTIFIED' and target['n'] == 2550929
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (345, 101, 348, 27049)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2550929) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=5483457027 points=0') == 1
    assert 'CUBE_DESCENT n=2550929 delta=2 cases=12 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==5483457027,return(-1));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K5483457027_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_path = ROOT / small['file']
    small_text = small_path.read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(small_path.with_suffix('.log'))
    assert hashlib.sha256(small_path.read_bytes()).hexdigest() == small['sha256']
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = regression['known_noncube_good']
    good_path = ROOT / good['file']
    good_text = good_path.read_text()
    assert gp_log_is_clean(good_path.with_suffix('.log'))
    assert hashlib.sha256(good_path.read_bytes()).hexdigest() == good['sha256']
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K5483457027_EXPERIMENT_AUDIT_OK', 'n': 2550929,
            'time_ms': target['time_ms'], 'curve_integral_points': 0,
            'noncube_solution_rows': len(solutions), 'newly_certified': True,
            'production_changed': False}


def validate_k59862267_experiment():
    from fractions import Fraction

    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K59862267_experiment.json').read_text())
    assert record['status'] == 'K59862267_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2526833 and record['delta'] == 2
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 59862267 for item in tables)
    curve = json.loads((certificates / 'mordell_K59862267_integral.json').read_text())
    assert curve['K'] == 59862267 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1 and curve['integral_points'] == []
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    x, y = map(Fraction, curve['saturated_basis'][0])
    assert y * y == x ** 3 - 59862267
    raw_curve = certificates / 'mordell_K59862267_integral_sage.txt'
    assert 'INTEGRAL_POINTS []' in raw_curve.read_text()
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    rank = record['rank_search']
    rank_path = ROOT / rank['file']
    rank_text = rank_path.read_text()
    assert 'RANK_DATA [1, 1, 0, [[' in rank_text
    assert all(coordinate in rank_text for coordinate in curve['saturated_basis'][0])
    assert hashlib.sha256(rank_path.read_bytes()).hexdigest() == rank['sha256']
    assert hashlib.sha256(rank_path.with_suffix('.log').read_bytes()).hexdigest() == rank['log_sha256']
    classes = json.loads((certificates / 'K59862267_class_check.json').read_text())
    assert classes['status'] == 'K59862267_CLASS_EXCLUDED' and classes['EXCLUDE_CLASS'] == 1
    assert classes['class_g_a_b_c'] == [3, 5091, 1489, 3]
    assert (classes['A'], classes['off'], classes['B'], classes['C']) == (15273, 3, 4467, 3)
    assert classes['K'] == classes['B'] ** 2 * classes['C'] == 59862267
    assert classes['empty_integral_set'] and not classes['point_checks']
    assert not classes['survivors'] and not classes['whole_integer_certificate']
    previous = ROOT / classes['previous_unresolved_source']
    assert previous.read_text().strip() == 'CUBE_DESCENT n=2526833 delta=2 cases=12 unresolved=[[3, 5091, 1489, 3]]'
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == classes['previous_unresolved_sha256']
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K59862267_DESCENT_CERTIFIED' and target['n'] == 2526833
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (206, 138, 865, 50548)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2526833) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=59862267 points=0') == 1
    assert 'CUBE_DESCENT n=2526833 delta=2 cases=12 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==59862267,return(-1));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K59862267_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(ROOT / small['file'].replace('.txt', '.log'))
    assert len(parse_solutions(small_text)) == small['solution_rows'] == 11
    good = regression['known_noncube_good']
    good_text = (ROOT / good['file']).read_text()
    assert gp_log_is_clean(ROOT / good['file'].replace('.txt', '.log'))
    solutions = parse_solutions(good_text)
    assert len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert solutions == parse_solutions((ROOT / 'work' / 'K243_good23.txt').read_text())
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    baseline = record['baseline']
    baseline_proof = historical_proof(ROOT / baseline['certificate'], target['n'])
    assert single_success(baseline_proof.read_text(), 2526833)
    assert not parse_solutions(baseline_proof.read_text())
    assert gp_log_is_clean(baseline_proof.with_suffix('.log'))
    assert 'SEARCH_OK 2526833 base=206 strong=138 ne=867 after=1 time=379829' in baseline_proof.read_text()
    assert hashlib.sha256(baseline_proof.read_bytes()).hexdigest() == baseline['certificate_sha256']
    assert hashlib.sha256(baseline_proof.with_suffix('.log').read_bytes()).hexdigest() == baseline['log_sha256']
    assert math.isclose(record['gp_time_ratio'], 379829 / 50548)
    return {'status': 'K59862267_EXPERIMENT_AUDIT_OK', 'n': 2526833,
            'curve_integral_points': 0, 'gp_time_ratio': record['gp_time_ratio'],
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_k751047365403_incomplete():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K751047365403_incomplete.json').read_text())
    assert record['status'] == 'INCOMPLETE_NOT_A_CERTIFICATE'
    assert record['K'] == 751047365403 and record['n'] == 2501745
    assert record['rank_bounds'] == [1, 1] and record['torsion_order'] == 1
    assert record['saturated_basis'] is None and record['integral_points'] is None
    assert not record['used_for_classification'] and not record['production_changed']
    assert record['tool_task_timeout_seconds'] == 600
    assert record['configured_inner_timeout_seconds'] == 900
    raw = ROOT / record['raw']
    text = raw.read_text()
    assert 'RANK_BOUNDS (1, 1)' in text and 'TORSION 1' in text
    assert 'SATURATION' not in text and 'INTEGRAL_ENUMERATION_FINISHED' not in text
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == record['raw_sha256']
    assert hashlib.sha256(raw.with_suffix('.log').read_bytes()).hexdigest() == record['raw_log_sha256']
    helper = ROOT / record['helper']
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == record['helper_sha256']
    assert len(record['pari_rank_attempts']) == 2
    for attempt, effort in zip(record['pari_rank_attempts'], (1, 5)):
        assert attempt['effort'] == effort and attempt['rank_bounds'] == [1, 1]
        assert attempt['candidate_points'] == []
        attempt_raw = ROOT / attempt['raw']
        assert '[1, 1, 0, []]' in attempt_raw.read_text()
        assert hashlib.sha256(attempt_raw.read_bytes()).hexdigest() == attempt['raw_sha256']
        assert hashlib.sha256(attempt_raw.with_suffix('.log').read_bytes()).hexdigest() == attempt['raw_log_sha256']
    proof = historical_proof(ROOT / record['classification_certificate'], record['n'])
    assert single_success(proof.read_text(), 2501745)
    assert not parse_solutions(proof.read_text())
    assert gp_log_is_clean(proof.with_suffix('.log'))
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == record['classification_certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == record['classification_log_sha256']
    return {'status': 'K751047365403_INCOMPLETE_AUDIT_OK', 'n': 2501745,
            'used_for_classification': False, 'complete_primary_proof': True}


def validate_k1005723_experiment():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K1005723_experiment.json').read_text())
    assert record['status'] == 'K1005723_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2396481 and record['delta'] == 2
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 1005723 for item in tables)
    curve = json.loads((certificates / 'mordell_K1005723_integral.json').read_text())
    assert curve['K'] == 1005723 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    points = curve['integral_points']
    assert points == [[579, -13896], [579, 13896]]
    assert all(Y * Y == X ** 3 - 1005723 for X, Y in points)
    raw_curve = certificates / 'mordell_K1005723_integral_sage.txt'
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    classes = json.loads((certificates / 'K1005723_class_check.json').read_text())
    assert classes['status'] == 'K1005723_CLASSES_EXCLUDED' and classes['EXCLUDE_CLASS'] == 2
    assert not classes['whole_integer_certificate']
    for item, A in zip(classes['classes'], (4139, 111753)):
        assert item['A'] == A and item['B'] == 579 and item['C'] == 3 and item['K'] == 1005723
        assert [[row['X'], row['Y']] for row in item['point_checks']] == points
        assert not item['survivors']
        for row in item['point_checks']:
            assert row['s'] == 1 and row['U'] in (-24, 24)
            assert row['U_minus_offset'] == row['U'] - 3
            if row['U_minus_offset'] > 0:
                assert row['U_minus_offset'] == 21 and 21 % A != 0
                assert row['exclusion'] == 'N_not_divisible_by_A'
            else:
                assert row['exclusion'] == 'nonpositive_N'
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K1005723_DESCENT_CERTIFIED' and target['n'] == 2396481
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (123, 80, 639, 38367)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2396481) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=1005723 points=2') == 2
    assert 'CUBE_DESCENT n=2396481 delta=2 cases=16 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==1005723,return([[579,-13896],[579,13896]]));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    baseline_path = ROOT / record['baseline']['certificate']
    baseline = json.loads(baseline_path.read_text())
    assert hashlib.sha256(baseline_path.read_bytes()).hexdigest() == record['baseline']['certificate_sha256']
    assert baseline['base'] == target['base'] and baseline['strong'] == target['strong']
    assert baseline['ne'] == 641 and baseline['after'] == 1 and baseline['time_ms'] == 273069
    baseline_proof = historical_proof(ROOT / baseline['certificate'], target['n'])
    assert single_success(baseline_proof.read_text(), 2396481)
    assert not parse_solutions(baseline_proof.read_text())
    assert gp_log_is_clean(baseline_proof.with_suffix('.log'))
    assert math.isclose(record['gp_time_ratio'], 273069 / 38367)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K1005723_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(ROOT / small['file'].replace('.txt', '.log'))
    assert hashlib.sha256(small_text.encode()).hexdigest() == small['sha256']
    expected = {tuple(map(int, line.split('\t')[:3])) for line in (ROOT / 'data' / 'noncube_solutions.tsv').read_text().splitlines()[1:]}
    assert parse_solutions(small_text) == {row for row in expected if row[0] <= 1000}
    good = regression['known_noncube_good']
    good_text = (ROOT / good['file']).read_text()
    assert hashlib.sha256(good_text.encode()).hexdigest() == good['sha256']
    assert gp_log_is_clean(ROOT / good['file'].replace('.txt', '.log'))
    solutions = parse_solutions(good_text)
    expected.update(((1997568, 1108621, 283954536), (2249390, 2984768, 551564585)))
    assert solutions == expected and len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K1005723_EXPERIMENT_AUDIT_OK', 'n': 2396481,
            'curve_integral_points': len(points), 'gp_time_ratio': record['gp_time_ratio'],
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_k121203_experiment():
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'K121203_experiment.json').read_text())
    assert record['status'] == 'K121203_COMPLETE_N_CERTIFIED_NOT_DEPLOYED'
    assert record['n'] == 2378031 and record['delta'] == 2
    assert not record['production_changed'] and record['fixed_table_size_unchanged'] == 18
    tables = json.loads((certificates / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 121203 for item in tables)
    curve = json.loads((certificates / 'mordell_K121203_integral.json').read_text())
    assert curve['K'] == 121203 and curve['rank_bounds'] == [1, 1]
    assert curve['torsion_order'] == 1 and curve['saturation_index'] == 1
    assert len(curve['saturated_basis']) == 1
    assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
    assert curve['integral_points'] == []
    raw_curve = certificates / 'mordell_K121203_integral_sage.txt'
    assert 'INTEGRAL_ENUMERATION_FINISHED' in raw_curve.read_text()
    assert not raw_curve.with_suffix('.log').read_text()
    classes = json.loads((certificates / 'K121203_class_check.json').read_text())
    assert classes['status'] == 'K121203_EMPTY_INTEGRAL_SET_CLASSES_EXCLUDED'
    assert classes['EXCLUDE_CLASS'] == 2 and not classes['whole_integer_certificate']
    assert [item['class_g_a_b_c'] for item in classes['classes']] == [[1, 11831, 201, 1], [3, 106479, 67, 3]]
    for item in classes['classes']:
        assert item['B'] == 201 and item['C'] == 3 and item['K'] == 121203
        assert item['off'] == 3 and not item['complete_integral_points'] and not item['survivors']
    assert hashlib.sha256(raw_curve.read_bytes()).hexdigest() == classes['curve_raw_sha256']
    target_path = ROOT / record['target_certificate']
    target = json.loads(target_path.read_text())
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == record['target_certificate_sha256']
    assert target['status'] == 'K121203_DESCENT_CERTIFIED' and target['n'] == 2378031
    assert (target['base'], target['strong'], target['ne'], target['time_ms']) == (87, 62, 145, 32725)
    assert target['after'] == 0 and not target['solutions']
    proof = historical_proof(ROOT / target['certificate'], target['n'])
    text = proof.read_text()
    assert single_success(text, 2378031) and gp_log_is_clean(proof.with_suffix('.log'))
    assert not parse_solutions(text)
    assert text.count('MORDELL_INTEGRAL_TABLE K=121203 points=0') == 2
    assert 'CUBE_DESCENT n=2378031 delta=2 cases=16 unresolved=[]' in text
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == target['certificate_sha256']
    assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == target['log_sha256']
    solver = ROOT / target['source']
    base = ROOT / target['base_source']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == target['source_sha256'] == record['solver_sha256']
    assert hashlib.sha256(base.read_bytes()).hexdigest() == target['base_source_sha256']
    addition = b'  if(K==121203,return(-1));\n'
    marker = b'  return([]);\n};\ncube_descent_mordell'
    assert solver.read_bytes() == base.read_bytes().replace(marker, addition + marker, 1)
    for key in ('class_certificate', 'curve_certificate', 'regression'):
        assert hashlib.sha256((ROOT / target[key]).read_bytes()).hexdigest() == target[key + '_sha256']
    regression = json.loads((ROOT / target['regression']).read_text())
    assert regression['status'] == 'K121203_EXPERIMENT_REGRESSION_ALL23_PASSED'
    assert regression['solver_sha256'] == target['source_sha256']
    small = regression['first1000']
    small_text = (ROOT / small['file']).read_text()
    assert successful_output(small_text, 1, 1000)
    assert gp_log_is_clean(ROOT / small['file'].replace('.txt', '.log'))
    assert hashlib.sha256(small_text.encode()).hexdigest() == small['sha256']
    expected = {tuple(map(int, line.split('\t')[:3])) for line in (ROOT / 'data' / 'noncube_solutions.tsv').read_text().splitlines()[1:]}
    assert parse_solutions(small_text) == {row for row in expected if row[0] <= 1000}
    good = regression['known_noncube_good']
    good_text = (ROOT / good['file']).read_text()
    assert hashlib.sha256(good_text.encode()).hexdigest() == good['sha256']
    assert gp_log_is_clean(ROOT / good['file'].replace('.txt', '.log'))
    solutions = parse_solutions(good_text)
    expected.update(((1997568, 1108621, 283954536), (2249390, 2984768, 551564585)))
    assert solutions == expected and len(solutions) == good['solution_rows'] == 26
    assert len({n for n, _, _ in solutions}) == good['n'] == 23
    assert good_text.splitlines().count('CHUNK_FINISHED 1 10000000') == 1
    for n in {n for n, _, _ in solutions}:
        assert sum(line.startswith(f'SEARCH_OK {n} ') for line in good_text.splitlines()) == 1
    verify_solutions(solutions)
    return {'status': 'K121203_EXPERIMENT_AUDIT_OK', 'n': 2378031,
            'curve_integral_points': 0, 'time_ms': target['time_ms'],
            'noncube_solution_rows': len(solutions), 'production_changed': False}


def validate_scaled_K27_rejection():
    manifest = json.loads((ROOT / 'certificates' / 'scaled_K27_rejected_manifest.json').read_text())
    assert manifest['status'] == 'REJECTED_SCALING_ERROR_NOT_CERTIFICATES'
    assert manifest['affected_n'] == [2343793, 2345809]
    assert manifest['accepted_affected_n'] == []
    assert manifest['missing_witness_detected_by_regression'] == [49, 291, 1155]
    assert not manifest['production_changed']
    assert 'y^2=n*x^3-27' in manifest['error']
    for item in manifest['quarantined_files']:
        assert not (ROOT / item['original']).exists(), item['original']
        quarantined = ROOT / item['quarantine']
        assert quarantined.exists(), item['quarantine']
        if item['sha256'] is not None:
            assert hashlib.sha256(quarantined.read_bytes()).hexdigest() == item['sha256'], item['quarantine']
        if item['sha256'] is None:
            solver = quarantined / 'thue_crt_inverted_descent_scaled_K27.gp'
            assert hashlib.sha256(solver.read_bytes()).hexdigest() == manifest['rejected_solver_sha256']
    archive = ROOT / manifest['archive']
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == manifest['archive_sha256']
    with tarfile.open(archive, 'r:gz') as tar:
        for item in manifest['quarantined_files']:
            if item['sha256'] is not None:
                payload = tar.extractfile(item['original']).read()
                assert hashlib.sha256(payload).hexdigest() == item['sha256'], item['original']
            else:
                member = item['original'] + '/thue_crt_inverted_descent_scaled_K27.gp'
                assert hashlib.sha256(tar.extractfile(member).read()).hexdigest() == manifest['rejected_solver_sha256']
    tables = json.loads((ROOT / 'certificates' / 'mordell_integral_tables.json').read_text())['curves']
    assert len(tables) == 18 and all(item['K'] != 27 for item in tables)
    for n in (2343793, 2345809):
        assert not (ROOT / 'work' / 'thue_retries' / f'{n // 10000:06d}' / f'{n}_fullscaledK27.txt').exists()
    baseline = json.loads((ROOT / manifest['valid_independent_proof']).read_text())
    assert baseline['n'] == 2343793 and baseline['after'] == 1 and not baseline['solutions']
    proof = ROOT / baseline['certificate']
    assert single_success(proof.read_text(), 2343793)
    assert not parse_solutions(proof.read_text())
    assert gp_log_is_clean(proof.with_suffix('.log'))
    assert manifest['repair_status'] == 'REPAIRED_WITH_INDEPENDENT_STANDARD_PROOFS'
    assert manifest['repaired_n'] == [2343793, 2345809]
    for n in manifest['repaired_n']:
        repaired = json.loads((ROOT / manifest['repair_certificates'][str(n)]).read_text())
        repaired_proof = ROOT / repaired['certificate']
        assert single_success(repaired_proof.read_text(), n)
        assert not parse_solutions(repaired_proof.read_text())
        assert gp_log_is_clean(repaired_proof.with_suffix('.log'))
        assert repaired['source_sha256'] == '5c55a1292cf252c075510fa7538fe8dcb984df751ef655b8e040b394408844e7'
    good = (ROOT / 'work' / 'K5292_main_good23.txt').read_text()
    assert (49, 291, 1155) in parse_solutions(good)
    verify_solutions({(49, 291, 1155)})
    return {'status': 'SCALED_K27_REJECTION_AUDIT_OK', 'quarantined_files': len(manifest['quarantined_files']),
            'repaired_n': manifest['repaired_n'], 'production_changed': False}


def validate_prefix_1750334():
    record = json.loads((ROOT / 'certificates' / 'prefix_1750334_audit.json').read_text())
    assert record['status'] == 'CONTINUOUS_PREFIX_CERTIFIED'
    path = ROOT / record['source_n_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['source_n_sha256']
    values = read_ns(path)
    assert len(values) == record['certified_n']
    prefix = 0
    while prefix + 1 in values:
        prefix += 1
    assert prefix == record['certified_through'] == 1750334
    assert record['first_unresolved_at_checkpoint'] not in values
    assert record['known_good_n'] == 164 and record['noncube_solution_rows'] == 24
    assert not record['conflicts'] and not record['complete']
    return {'status': record['status'], 'certified_through': prefix,
            'certified_n': len(values), 'scope': record['scope']}


def validate_mordell_cuberoot_fix():
    import hashlib
    import os
    import subprocess
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from build_mordell_cuberoot import build
    manifest, family = build()
    assert 73 ** 3 - 7 * 38 ** 3 == 17 ** 3
    gp = ROOT.parent / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta'
    env = dict(os.environ, NMIN='1', NMAX='1', NLIST='[]', CUBELIMIT='10000000',
               DESCENTTRACE='1', DESCENTBIGRANK='2')
    outputs = {}
    for name, solver, command in [
        ('rejected_old', 'experiments/thue_crt_inverted_descent_divisor.gp',
         'print("OLD_FILTER ",cube_descent_filter(7,17,2,0));'),
        ('fixed', 'experiments/thue_crt_inverted_descent_big_rank_cuberoot.gp',
         'print("FIXED_FILTER ",cube_descent_filter(7,17,2,0));'),
    ]:
        result = subprocess.run([str(gp), '-q', str(ROOT / solver)], input=command + '\n',
                                cwd=ROOT, env=env, text=True, capture_output=True, timeout=300)
        assert result.returncode == 0, result.stderr
        path = ROOT / 'work' / f'cuberoot_defect_{name}.txt'
        path.write_text(result.stdout)
        path.with_suffix('.log').write_text(result.stderr)
        outputs[name] = {'solver': solver, 'output': str(path.relative_to(ROOT)),
                         'output_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    old_text = (ROOT / outputs['rejected_old']['output']).read_text()
    fixed_text = (ROOT / outputs['fixed']['output']).read_text()
    assert 'OLD_FILTER 1' in old_text and 'DESCENT_DIVISOR_EXCLUDED n=7 delta=17' in old_text
    assert 'FIXED_FILTER 0' in fixed_text
    assert 'CUBE_DESCENT_TORSION_SURVIVOR n=7 delta=17 g=1 a=7 b=1 r=8 s=19' in fixed_text
    assert 'unresolved=[[1, 7, 1, 1]]' in fixed_text
    regressions = []
    for solver in ('thue_crt_descent_cuberoot.gp', 'thue_crt_descent_v2_cuberoot.gp',
                   'thue_crt_reduced_cuberoot.gp', '../experiments/thue_crt_inverted_descent_big_rank_cuberoot.gp'):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/check_cube_descent.py'),
                                 '--solver', solver, '--even', '--max-delta', '100',
                                 '--out', f'work/review_cuberoot_{Path(solver).stem}'],
                                cwd=ROOT, text=True, capture_output=True, timeout=300)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'DESCENT_ACTUAL_SOLUTIONS_OK 43 integer_classes=35' in result.stdout
        regressions.append({'solver': solver, 'cases': 43, 'integer_classes': 35})
    return {'status': 'MORDELL_CUBEROOT_FIX_REGRESSION_OK', 'manifest': manifest,
            'family_sha256': family['solver_sha256'], 'counterexample_outputs': outputs,
            'regressions': regressions, 'finite_cube_divisor_method_revoked': True,
            'whole_range_classification': False}


def validate_divisor_descent():
    import sys
    sys.path.insert(0, str(ROOT / 'experiments'))
    from certify_divisor_n import validate_common, validate_n
    from compare_divisor_baseline import compare
    from check_divisor_gp import check_gp_unit
    from run_divisor_queue import self_test as queue_self_test
    common = validate_common()
    gp_unit = check_gp_unit()
    queue_self_test()
    targets = []
    for path in sorted((ROOT / 'certificates').glob('divisor_*_audit.json')):
        n = int(path.stem.split('_')[1])
        record = json.loads(path.read_text())
        targets.append(validate_n(n, ROOT / record['class_certificate']))
    comparisons = []
    for path in sorted((ROOT / 'certificates').glob('divisor_*_comparison.json')):
        n = int(path.stem.split('_')[1])
        record = json.loads(path.read_text())
        comparisons.append(compare(n, ROOT / record['baseline']))
    assert targets or not comparisons
    return {'status': 'DIVISOR_DESCENT_REGRESSION_AUDIT_OK', 'common': common,
            'gp_unit': gp_unit, 'queue_cancellation': 'DIVISOR_QUEUE_REDUNDANT_CANCELLATION_OK',
            'targets': targets, 'comparisons': comparisons,
            'production_changed': False, 'fixed_table_size_unchanged': 18,
            'running_snapshots_changed': False, 'whole_range_classification': False}


def main():
    certificates = ROOT / 'certificates'
    rows = read_tsv_gzip(certificates / 'search_index.tsv.gz')
    index = {int(item['n']): item for item in rows}
    kinds = collections.Counter(item['kind'] for item in rows)
    assert len(index) == 10000000 and set(index) == set(range(1, 10000001))
    assert 'legacy_ne' not in kinds
    original = json.loads((certificates / 'original_evidence_audit.json').read_text())
    global_archive = original.get('archive_format') == 'global_evidence_v4_streaming_v1'
    assert set(kinds) <= ({'global_full'} if global_archive else
                          {'strict_chunk', 'retry_full', 'retry_group', 'equation_recovery', 'recheck_full'})
    rejected = read_ns(certificates / 'rejected_legacy_n.txt')
    recheck = read_ns(certificates / 'recheck_n.txt')
    global_evidence_audit = None
    global_source_repair = None
    if global_archive:
        assert original['status'] == 'GLOBAL_EVIDENCE_INDEXED'
        assert original['whole_range_classification'] and not recheck
        global_evidence_audit = json.loads((ROOT / original['source_audit']).read_text())
        assert hashlib.sha256((ROOT / original['source_audit']).read_bytes()).hexdigest() == original['source_audit_sha256']
        assert global_evidence_audit['status'] == 'GLOBAL_EVIDENCE_COMPLETE_SOURCE_AUDIT'
        assert global_evidence_audit['source_records_rechecked'] == len(index)
        assert global_evidence_audit['checkpoint_generation'] == original['checkpoint_generation']
        assert global_evidence_audit['checkpoint_sha256'] == original['checkpoint_sha256']
        archive_audit = json.loads((certificates / 'archive_audit.json').read_text())
        assert archive_audit['status'] == 'ARCHIVE_AUDIT_OK' and archive_audit['streaming_verification']
        assert archive_audit['certified_n'] == len(index)
        assert archive_audit['archive_members_verified'] == original['archive_members']
        assert archive_audit['archive_sha256'] == original['archive_sha256']
        consistency = json.loads((certificates / 'source_consistency_review.json').read_text())
        assert consistency['current_records_checked'] == len(index)
        assert consistency['valid_records'] + consistency['mismatch_count'] == len(index)
        assert consistency['mismatch_count'] == 41553
        assert consistency['direct_current_valid'] == 31654
        assert consistency['recovery_or_reproof_required'] == 9899
        assert consistency['legacy_duplicate_records_excluded'] == 209
        assert consistency['prefix_equal'] and consistency['safe_prefix'] == 5492736
        assert global_evidence_audit['auditor'] == consistency['sequential_auditor']
        assert global_evidence_audit['auditor_sha256'] == consistency['sequential_auditor_sha256']
        assert hashlib.sha256((ROOT / consistency['sequential_auditor']).read_bytes()).hexdigest() == consistency['sequential_auditor_sha256']
        diagnostic_path = ROOT / 'experiments/diagnose_global_source_mismatches.py'
        assert hashlib.sha256(diagnostic_path.read_bytes()).hexdigest() == consistency['diagnostic_sha256']
        assert hashlib.sha256((ROOT / consistency['scan']).read_bytes()).hexdigest() == consistency['scan_sha256']
        assert hashlib.sha256((ROOT / consistency['order_review']).read_bytes()).hexdigest() == consistency['order_review_sha256']
        repair = json.loads((certificates / 'global_source_consistency_repair.json').read_text())
        assert repair['status'] == 'GLOBAL_SOURCE_INDEX_REPAIRED_ALL_CURRENT_PROOFS_VERIFIED'
        assert repair['scan_sha256'] == consistency['scan_sha256']
        assert repair['checkpoint_before_sha256'] == consistency['checkpoint_before_sha256']
        assert repair['generation_before'] == consistency['generation_before']
        assert repair['direct_revalidation_count'] == consistency['direct_current_valid']
        assert repair['reproof_required_count'] == consistency['recovery_or_reproof_required']
        assert not repair['original_proof_bytes_modified'] and not repair['history_segments_rewritten']
        assert repair['checkpoint_after_sha256'] == global_evidence_audit['checkpoint_sha256']
        assert repair['generation_after'] == global_evidence_audit['checkpoint_generation']
        assert repair['validation']['certified_n'] == len(index)
        assert repair['validation']['complete']
        reproof = json.loads((ROOT / repair['reproof_report']).read_text())
        assert reproof['status'] == 'GLOBAL_SOURCE_REPROOFS_READY'
        assert reproof['scan_sha256'] == consistency['scan_sha256']
        assert len(reproof['selected_n']) == len(reproof['completed_reproofs']) == 9899
        assert not reproof['failed_attempts']
        assert all(row['new_record']['source'].startswith('work/global_source_repairs/thue_retries/')
                   for row in reproof['completed_reproofs'])
        global_source_repair = {
            'review': 'certificates/source_consistency_review.json',
            'repair': 'certificates/global_source_consistency_repair.json',
            'repair_sha256': hashlib.sha256((certificates / 'global_source_consistency_repair.json').read_bytes()).hexdigest(),
            'mismatch_count': 41553, 'direct_revalidation_count': 31654,
            'reproof_or_alternate_recovery_count': 9899,
        }
    else:
        assert rejected <= recheck
        assert {n for n, item in index.items() if item['kind'] == 'recheck_full'} == recheck
        assert all(index[n]['kind'] == 'recheck_full' for n in rejected)
        hashes = {item['path']: item['sha256'] for item in read_tsv_gzip(certificates / 'source_hashes.tsv.gz')}
        for n in recheck:
            assert index[n]['source'].startswith('extra/')
            assert f'extra/{n}_recheck_full.txt' in hashes, n
            assert f'extra/{n}_recheck_balanced.txt' in hashes, n
        for n in rejected:
            assert f'original/thue_retries/{n}_fullne.txt' not in hashes, n
            assert f'original/thue_retries/{n}_fullne.log' not in hashes, n
    with gzip.open(certificates / 'legacy_ne_index.tsv.gz', 'rt') as handle:
        assert handle.readline().strip() == 'n\tD'
        assert not handle.read().strip()
    with gzip.open(certificates / 'certified_n.txt.gz', 'rt') as handle:
        assert {int(x) for x in handle.read().split()} == set(index)
    hashes = {item['path']: item['sha256'] for item in read_tsv_gzip(certificates / 'source_hashes.tsv.gz')}
    assert original['archive_members'] == len(hashes)
    assert original['source_kinds'] == dict(kinds)
    witnesses = [tuple(map(int, line.split('\t')[:3]))
                 for line in (ROOT / 'data' / 'good_witnesses.tsv').read_text().splitlines()[1:]]
    assert len(witnesses) == len({n for n, _, _ in witnesses})
    verify_solutions(witnesses)
    cube_count = len(validate_cube_proof())
    assert cube_count == 142
    timing = (certificates / 'timing.txt').read_text()
    elapsed_seconds = validate_timing(timing)
    solver_change = validate_solver_change()
    group_certificate = validate_group_certificate()
    descent_change = validate_descent_change()
    coprime_change = validate_coprime_change()
    cfix_revalidation = validate_cfix_revalidation()
    descent_certificate = validate_descent_certificate()
    descent_v2 = validate_descent_v2()
    descent_v2_last = validate_descent_v2_last()
    million_prefix = validate_million_prefix()
    prefix_1100000 = validate_prefix_1100000()
    prefix_1150000 = validate_prefix_1150000()
    prefix_1200000 = validate_prefix_1200000()
    prefix_1358470 = validate_prefix_1358470()
    prefix_1522584 = validate_prefix_1522584()
    reduced_solver = validate_reduced_solver()
    reduced_change = validate_reduced_change()
    sharded_layout = validate_sharded_layout()
    mordell_integral = validate_mordell_integral_tables()
    integral_change = validate_integral_change()
    integral_extended = validate_integral_extended()
    integral_batch3 = validate_integral_batch3()
    crtwide_change = validate_crtwide_change()
    negative_change = validate_negative_change()
    prefix_1604496 = validate_prefix_1604496()
    live_source_incident = validate_live_source_incident()
    k363_change = validate_k363_change()
    prefix_1625778 = validate_prefix_1625778()
    k1058065200_change = validate_k1058065200_change()
    k8112_change = validate_k8112_change()
    prefix_1693793 = validate_prefix_1693793()
    prefix_1750334 = validate_prefix_1750334()
    h1_change = validate_h1_change()
    lut_change = validate_lut_change()
    k529200_change = validate_k529200_change()
    k5292_experiment = validate_k5292_experiment()
    lut_mutable_incident = validate_lut_mutable_incident(require_revalidated=True)
    device_redaction = validate_device_redaction()
    report = {
        'status': 'FULL_PROJECT_REVIEW_OK', 'certified_n': len(index),
        'source_kinds': dict(kinds), 'archive_members': len(hashes),
        'recheck_full': len(recheck), 'rejected_legacy_n': len(rejected),
        'good_n': len(witnesses), 'cube_proof_verified': cube_count,
        'elapsed_seconds': elapsed_seconds, 'solver_change': solver_change,
        'group_certificate': group_certificate,
        'descent_change': descent_change, 'coprime_change': coprime_change,
        'cfix_revalidation': cfix_revalidation,
        'descent_certificate': descent_certificate,
        'descent_v2': descent_v2, 'million_prefix': million_prefix,
        'descent_v2_last': descent_v2_last,
        'prefix_1100000': prefix_1100000, 'prefix_1150000': prefix_1150000,
        'prefix_1200000': prefix_1200000, 'prefix_1358470': prefix_1358470,
        'prefix_1522584': prefix_1522584, 'prefix_1604496': prefix_1604496,
        'prefix_1625778': prefix_1625778, 'prefix_1693793': prefix_1693793,
        'prefix_1750334': prefix_1750334,
        'live_source_incident': live_source_incident,
        'reduced_solver': reduced_solver,
        'reduced_change': reduced_change, 'sharded_layout': sharded_layout,
        'mordell_integral': mordell_integral, 'integral_change': integral_change,
        'integral_extended': integral_extended, 'integral_batch3': integral_batch3,
        'crtwide_change': crtwide_change, 'negative_change': negative_change,
        'k363_change': k363_change, 'k1058065200_change': k1058065200_change,
        'k8112_change': k8112_change, 'h1_change': h1_change,
        'lut_change': lut_change, 'k529200_change': k529200_change,
        'lut_mutable_incident': lut_mutable_incident,
        'device_redaction': device_redaction,
        'global_evidence_archive': global_evidence_audit,
        'global_source_repair': global_source_repair,
        'checks': [
            'no_uncertified_legacy_ne_sources', 'two_path_rechecks_complete',
            'rejected_sources_removed_from_archive', 'legacy_coverage_diagnostic_empty',
            'all_witnesses_recomputed', 'timing_totals_consistent',
            'solver_switch_provenance', 'group_certification_provenance',
            'descent_fallback_provenance', 'coprime_descent_provenance',
            'cfix_independent_revalidation_complete', 'descent_certificate_and_rank_zero_audit',
            'descent_v2_even_generalization_provenance', 'descent_v2_last_fallback_provenance',
            'first_million_continuous_certificate', 'prefix_1100000_continuous_certificate',
            'prefix_1150000_continuous_certificate', 'prefix_1200000_continuous_certificate',
            'prefix_1358470_continuous_certificate', 'prefix_1522584_continuous_certificate',
            'prefix_1604496_continuous_certificate', 'prefix_1625778_continuous_certificate',
            'prefix_1693793_continuous_certificate', 'prefix_1750334_continuous_certificate',
            'live_source_incident_repaired',
            'reduced_solver_provenance', 'reduced_scheduler_provenance',
            'sharded_layout_provenance', 'integral_curve_tables_and_live_upgrade_provenance',
            'integral_extended_curve_tables_and_live_upgrade_provenance',
            'integral_batch3_tables_and_timeout_provenance',
            'adaptive_crtwide_provenance', 'negative_cube_descent_provenance',
            'k363_integral_table_provenance', 'k1058065200_integral_table_provenance',
            'k8112_integral_table_provenance', 'h1_filter_provenance',
            'possiblem_lut_provenance', 'k529200_integral_table_provenance',
            'lut_mutable_quarantine_and_revalidation',
            'no_cpu_gpu_model_or_device_memory_capacity',
        ],
    }
    report['k5292_experiment'] = k5292_experiment
    report['k124848_experiment'] = validate_k124848_experiment()
    report['k243_experiment'] = validate_k243_experiment()
    report['scaled_K27_rejection'] = validate_scaled_K27_rejection()
    report['k121203_experiment'] = validate_k121203_experiment()
    report['k1005723_experiment'] = validate_k1005723_experiment()
    report['k243_2461103_experiment'] = validate_k243_2461103_experiment()
    report['checks'].append('k5292_experimental_curve_and_witness_provenance')
    report['checks'].append('k5292_integral_table_production_provenance')
    report['checks'].append('k124848_experimental_curve_provenance')
    report['checks'].append('k243_experimental_curve_provenance')
    report['checks'].append('scaled_K27_rejection_quarantined_and_repaired')
    report['checks'].append('k121203_empty_integral_curve_provenance')
    report['checks'].append('k1005723_integral_curve_and_dual_proof_provenance')
    report['checks'].append('k243_second_use_provenance')
    report['experimental_union'] = validate_experimental_union()
    report['checks'].append('experimental_union_tables_regression_provenance')
    report['k243_2544209_experiment'] = validate_k243_2544209_experiment()
    report['checks'].append('k243_third_use_provenance')
    report['k41381388_experiment'] = validate_k41381388_experiment()
    report['checks'].append('k41381388_empty_integral_curve_and_new_certificate_provenance')
    report['k109191267_experiment'] = validate_k109191267_experiment()
    report['checks'].append('k109191267_empty_integral_curve_and_dual_proof_provenance')
    report['k8993016003_experiment'] = validate_k8993016003_experiment()
    report['checks'].append('k8993016003_partial_curve_and_exact_thue_completion_provenance')
    report['k293907_experiment'] = validate_k293907_experiment()
    report['checks'].append('k293907_rank_two_empty_integral_curve_provenance')
    report['k3984495408_experiment'] = validate_k3984495408_experiment()
    report['checks'].append('k3984495408_empty_integral_curve_and_new_certificate_provenance')
    report['k5483457027_experiment'] = validate_k5483457027_experiment()
    report['checks'].append('k5483457027_empty_integral_curve_and_new_certificate_provenance')
    report['k59862267_experiment'] = validate_k59862267_experiment()
    report['checks'].append('k59862267_empty_integral_curve_and_dual_proof_provenance')
    report['k751047365403_incomplete'] = validate_k751047365403_incomplete()
    report['checks'].append('k751047365403_incomplete_curve_not_used_for_classification')
    report['k17328_k1083_experiment'] = validate_k17328_k1083_experiment()
    report['checks'].append('k17328_k1083_two_class_integral_curve_and_complete_n_provenance')
    report['experimental_union2'] = validate_experimental_union2()
    report['checks'].append('experimental_union2_complete_integral_table_regression_provenance')
    report['even_delta_family'] = validate_even_delta_family()
    report['checks'].append('even_delta_generic_integral_tables_and_complete_fallback_provenance')
    report['family_dual'] = [validate_family_dual(2028, 2703233), validate_family_dual(11907, 2730833)]
    report['checks'].append('family_dual_complete_proofs_and_gp_time_ratios')
    report['even_delta_extended'] = validate_even_delta_extended()
    report['checks'].append('even_delta_extended_generic_integral_tables_provenance')
    report['targeted_family'] = validate_targeted_family()
    report['checks'].append('targeted_high_frequency_integral_tables_provenance')
    report['targeted_family_v2'] = validate_targeted_family_v2()
    report['checks'].append('targeted_family_v2_complete_integral_tables_regression_and_incomplete_rank_boundary')
    report['targeted_family_v3'] = validate_targeted_family_v3()
    report['checks'].append('targeted_family_v3_finite_exception_integral_table_and_regression')
    report['targeted_family_v4'] = validate_targeted_family_v4()
    report['checks'].append('targeted_family_v4_eight_integral_tables_and_incomplete_rank_boundaries')
    report['targeted_family_v5'] = validate_targeted_family_v5()
    report['checks'].append('targeted_family_v5_pari_rank_and_sage_saturation_provenance')
    report['targeted_family_v6'] = validate_targeted_family_v6()
    report['checks'].append('targeted_family_v6_empty_curve_and_joint_class_provenance')
    report['targeted_family_v7'] = validate_targeted_family_v7()
    report['checks'].append('targeted_family_v7_two_pari_sage_empty_curve_proofs')
    report['targeted_family_v8'] = validate_targeted_family_v8()
    report['checks'].append('targeted_family_v8_large_empty_curve_proofs')
    report['targeted_family_v9'] = validate_targeted_family_v9()
    report['checks'].append('targeted_family_v9_correct_class_constant_and_deduplicated_sources')
    report['targeted_family_v10'] = validate_targeted_family_v10()
    report['checks'].append('targeted_family_v10_parity_checked_curves_and_unrelated_curve_exclusion')
    report['targeted_family_v11'] = validate_targeted_family_v11()
    report['checks'].append('targeted_family_v11_empty_curve_bypasses_precision_failures')
    report['targeted_family_v12'] = validate_targeted_family_v12()
    report['checks'].append('targeted_family_v12_shared_curve_excludes_two_classes')
    report['targeted_family_v13'] = validate_targeted_family_v13()
    report['checks'].append('targeted_family_v13_rank_zero_and_two_point_dual_paths')
    report['targeted_family_v14'] = validate_targeted_family_v14()
    report['checks'].append('targeted_family_v14_rank_two_empty_curve_new_proof')
    report['targeted_family_v15'] = validate_targeted_family_v15()
    report['checks'].append('targeted_family_v15_four_correct_empty_curves_and_unrelated_constants')
    report['targeted_family_v16'] = validate_targeted_family_v16()
    report['checks'].append('targeted_family_v16_rank_one_empty_curve_complete_saturation')
    report['targeted_family_v17'] = validate_targeted_family_v17()
    report['checks'].append('targeted_family_v17_large_rank_zero_empty_curve')
    report['targeted_family_v18'] = validate_targeted_family_v18()
    report['checks'].append('targeted_family_v18_two_large_rank_zero_empty_curves')
    report['targeted_family_v19'] = validate_targeted_family_v19()
    report['checks'].append('targeted_family_v19_pari_rank_two_sage_saturation_and_default_entry')
    report['targeted_family_v20'] = validate_targeted_family_v20()
    report['checks'].append('targeted_family_v20_two_more_empty_curves_and_delta15_reuse')
    report['targeted_dual_v20'] = validate_targeted_dual_v20()
    report['checks'].append('targeted_dual_v20_actual_three_curve_speedup')
    report['big_rank_family'] = validate_big_rank_family()
    report['checks'].append('bounded_big_rank_success_and_complete_fallback')
    report['big_rank_second_hit'] = validate_big_rank_second_hit()
    report['checks'].append('second_big_rank_dual_path_and_independent_rank_zero_curve')
    report['big_rank_queue_x'] = validate_big_rank_queue_x()
    report['checks'].append('big_rank_first_queue_complete_evidence_and_new_count')
    report['big_rank_queue_y'] = validate_big_rank_queue_y()
    report['checks'].append('big_rank_second_queue_complete_evidence_and_new_count')
    report['big_rank_queue_z'] = validate_big_rank_queue_z()
    report['checks'].append('big_rank_third_queue_complete_evidence_and_new_count')
    report['big_rank_queue_aa'] = validate_big_rank_queue_aa()
    report['checks'].append('big_rank_fourth_queue_complete_evidence_and_new_count')
    report['big_rank_queue_ab'] = validate_big_rank_queue_ab()
    report['checks'].append('big_rank_fifth_queue_complete_evidence_and_new_count')
    report['big_rank_queue_ac'] = validate_big_rank_queue_ac()
    report['checks'].append('big_rank_sixth_queue_complete_evidence_and_new_count')
    report['big_rank_queue_ad'] = validate_big_rank_queue_ad()
    report['checks'].append('big_rank_seventh_queue_complete_evidence_and_new_count')
    report['big_rank_queue_ae'] = validate_big_rank_queue_ae()
    report['checks'].append('big_rank_eighth_queue_complete_evidence_and_new_count')
    report['big_rank_queue_af'] = validate_big_rank_queue_af()
    report['checks'].append('big_rank_ninth_queue_complete_evidence_and_new_count')
    report['big_rank_queue_ag'] = validate_big_rank_queue_ag()
    report['checks'].append('big_rank_tenth_queue_complete_evidence_and_new_count')
    report['big_rank_queue_ah'] = validate_big_rank_queue_ah()
    report['checks'].append('big_rank_eleventh_queue_complete_evidence_and_new_count')
    report['big_rank_new_hits'] = validate_big_rank_new_hits()
    report['checks'].append('eight_new_big_rank_dual_paths_and_independent_rank_zero_curves')
    report['big_rank_queue_ai'] = validate_big_rank_queue_ai()
    report['checks'].append('big_rank_twelfth_queue_complete_evidence_and_explicit_timeout')
    report['big_rank_queue_aj'] = validate_big_rank_queue_aj()
    report['checks'].append('big_rank_thirteenth_queue_and_two_more_dual_paths')
    report['big_rank_queue_ak'] = validate_big_rank_queue_ak()
    report['checks'].append('big_rank_fourteenth_queue_complete_evidence')
    report['big_rank_queue_al'] = validate_big_rank_queue_al()
    report['checks'].append('big_rank_fifteenth_queue_and_sixth_dual_path')
    report['big_rank_queue_am'] = validate_big_rank_queue_am()
    report['checks'].append('big_rank_sixteenth_queue_timeout_and_class_supplement')
    report['big_rank_queue_an'] = validate_big_rank_queue_an()
    report['checks'].append('big_rank_seventeenth_queue_complete_evidence')
    report['big_rank_queue_ao'] = validate_big_rank_queue_ao()
    report['checks'].append('big_rank_eighteenth_queue_all_supplements_complete')
    report['big_rank_queue_ap'] = validate_big_rank_queue_ap()
    report['checks'].append('big_rank_nineteenth_queue_complete_evidence')
    report['big_rank_queue_aq'] = validate_big_rank_queue_aq()
    report['checks'].append('big_rank_twentieth_queue_complete_evidence')
    report['big_rank_queue_ar'] = validate_big_rank_queue_ar()
    report['checks'].append('big_rank_twenty_first_queue_supplements')
    report['big_rank_queue_as'] = validate_big_rank_queue_as()
    report['checks'].append('big_rank_twenty_second_queue_supplements')
    report['big_rank_queue_at'] = validate_big_rank_queue_at()
    report['checks'].append('big_rank_twenty_third_queue_complete_evidence')
    report['big_rank_queue_au'] = validate_big_rank_queue_au()
    report['checks'].append('big_rank_twenty_fourth_queue_supplements')
    report['big_rank_queue_av'] = validate_big_rank_queue_av()
    report['checks'].append('big_rank_twenty_fifth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_aw_16.json').is_file():
        report['big_rank_queue_aw'] = validate_big_rank_queue_aw()
        report['checks'].append('big_rank_twenty_sixth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_ax_16.json').is_file():
        report['big_rank_queue_ax'] = validate_big_rank_queue_ax()
        report['checks'].append('big_rank_twenty_seventh_queue_supplements')
    if (ROOT / 'work/big_rank_queue_ay_16.json').is_file():
        report['big_rank_queue_ay'] = validate_big_rank_queue_ay()
        report['checks'].append('big_rank_twenty_eighth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_az_16.json').is_file():
        report['big_rank_queue_az'] = validate_big_rank_queue_az()
        report['checks'].append('big_rank_twenty_ninth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_ba_16.json').is_file():
        report['big_rank_queue_ba'] = validate_big_rank_queue_ba()
        report['checks'].append('big_rank_thirtieth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bb_16.json').is_file():
        report['big_rank_queue_bb'] = validate_big_rank_queue_bb()
        report['checks'].append('big_rank_thirty_first_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bc_16.json').is_file():
        report['big_rank_queue_bc'] = validate_big_rank_queue_bc()
        report['checks'].append('big_rank_thirty_second_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bd_16.json').is_file():
        report['big_rank_queue_bd'] = validate_big_rank_queue_bd()
        report['checks'].append('big_rank_thirty_third_queue_supplements')
    if (ROOT / 'work/big_rank_queue_be_16.json').is_file():
        report['big_rank_queue_be'] = validate_big_rank_queue_be()
        report['checks'].append('big_rank_thirty_fourth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bf_16.json').is_file():
        report['big_rank_queue_bf'] = validate_big_rank_queue_bf()
        report['checks'].append('big_rank_thirty_fifth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bg_16.json').is_file():
        report['big_rank_queue_bg'] = validate_big_rank_queue_bg()
        report['checks'].append('big_rank_thirty_sixth_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bh_16.json').is_file():
        report['big_rank_queue_bh'] = validate_big_rank_queue_bh()
        report['checks'].append('big_rank_thirty_seventh_queue_supplements')
    if (ROOT / 'work/big_rank_queue_bi_16.json').is_file():
        report['big_rank_queue_bi'] = validate_big_rank_queue_bi()
        report['checks'].append('big_rank_thirty_eighth_queue_supplements')
    report['big_rank_3473983_pair'] = validate_big_rank_3473983_pair()
    report['checks'].append('big_rank_3473983_two_independent_rank_zero_curves_one_baseline')
    report['inverted_3432001'] = validate_inverted_3432001()
    report['checks'].append('inverted_solver_3432001_complete_fallback_not_curve_guess')
    report['inverted_3498249'] = validate_inverted_3498249()
    report['checks'].append('inverted_3498249_actual_inverse_descent_dual_path')
    report['balanced_split_certificates'] = validate_balanced_split_certificates()
    report['checks'].append('balanced_split_exhaustive_branch_composition_verified')
    report['directory_mtime'] = validate_directory_mtime()
    report['checks'].append('directory_mtime_stable_prefix_outputs_match_except_checkpoint_timestamp')
    report['hybrid_collection'] = validate_hybrid_collection()
    report['checks'].append('hybrid_collection_and_alternative_proof_semantics_verified')
    report['gap_candidate_selection'] = validate_gap_candidate_selection()
    report['checks'].append('parallel_gap_candidate_selection_order_and_proof_recheck')
    report['parallel_queue_review'] = validate_parallel_queue_review()
    report['checks'].append('process_parallel_review_byte_equivalence_and_measured_benefit')
    report['frozen_prefix'] = validate_frozen_prefix(3624640)
    report['checks'].append('frozen_prefix_3624640_and_checkpoint_hashes')
    report['incomplete_timeout_source'] = validate_incomplete_timeout_source()
    report['checks'].append('complete_reproof_before_incomplete_output_quarantine')
    report['incremental_quarantine_fix'] = validate_incremental_quarantine_fix()
    report['checks'].append('missing_conflict_sources_removed_incrementally')
    report['incomplete_curve_attempts'] = validate_incomplete_curve_attempts()
    report['checks'].append('incomplete_curve_attempts_not_used_for_classification')
    report['targeted_n'] = [validate_targeted_n(665523, 2819249),
                            validate_targeted_n(798768, 2821015),
                            validate_targeted_n(1939248, 2823715),
                            validate_targeted_n(286443, 2830337),
                            validate_targeted_n(286443, 2843727),
                            validate_targeted_n(4583088, 2882249),
                            validate_targeted_n(49923, 2888783),
                            validate_targeted_n(286443, 2898111),
                            validate_targeted_n(1202067, 2901039),
                            validate_targeted_n(2028, 2921087),
                            validate_targeted_n(665523, 2918159),
                            validate_targeted_n(93141552, 2892863),
                            validate_targeted_n(1415907, 2946543),
                            validate_targeted_n(3577392, 2945683),
                            validate_targeted_n(798768, 2946833),
                            validate_targeted_n(231018144136443, 2925103),
                            validate_targeted_n(118803, 2994751),
                            validate_targeted_n(1875, 2999999),
                            validate_targeted_n(2700, 3024001),
                            validate_targeted_n(20719152, 3032639),
                            validate_targeted_n(634800, 3041749),
                            validate_targeted_n(4516587, 3079361),
                            validate_targeted_n(20342448, 3067791),
                            validate_targeted_n(1939248, 3102569),
                            validate_targeted_n(972, 3112831),
                            validate_targeted_n(470448, 3117203),
                            validate_targeted_n(1169817154203, 3122255),
                            validate_targeted_n(16091568, 3125249),
                            validate_targeted_n(3675, 3172751),
                            validate_targeted_n(798768, 3185999),
                            validate_targeted_n(206719803, 3184817),
                            validate_targeted_n(1237119955707, 3210815),
                            validate_targeted_n(4514430792808368, 3232657),
                            validate_targeted_n(3544707, 3286001),
                            validate_targeted_n(665523, 3334209),
                            validate_targeted_n(3066363, 3331919),
                            validate_targeted_n(286443, 3341423),
                            validate_targeted_n(4064688, 3357073),
                            validate_targeted_n(111747, 3436751),
                            validate_targeted_n(972, 3452543),
                            validate_targeted_n(286443, 3465023),
                            validate_targeted_n(13872, 3498055),
                            validate_targeted_n(286443, 3502927),
                            validate_targeted_n(5787963, 3541487),
                            validate_targeted_n(1452, 3577727)]
    report['curve_pair_3624641'] = validate_curve_pair_3624641()
    report['checks'].append('K20766483_K332263728_3624641_complete_badness_and_provenance')
    report['curve_pair_3677185'] = validate_curve_pair_3677185()
    report['checks'].append('K89832677808_K808494100272_3677185_complete_badness_and_bl_supplement')
    report['big_rank_queue_bi_v2'] = validate_big_rank_queue_bi_v2()
    report['big_rank_queue_bj'] = validate_big_rank_queue_bj()
    report['big_rank_queue_bk'] = validate_big_rank_queue_bk()
    report['checks'].append('big_rank_queue_bi_v2_bj_bk_complete_with_immutable_raw_history')
    report['high_precision_3650401'] = validate_high_precision_3650401()
    report['checks'].append('ordinary_8192_3650401_complete_and_incomplete_curves_not_used')
    report['review_backends'] = validate_review_progress_backends()
    report['checks'].append('review_process_backend_identical_results_and_measured_speedup')
    from review_new_cube_fallbacks import validate_recent_curve_experiments, validate_quotient_filters
    report['recent_cube_family_complete_dual_paths'] = validate_recent_curve_experiments()
    report['quotient_and_cubic_local_filters'] = validate_quotient_filters()
    report['checks'].append('recent_cube_family_dual_paths_and_guarded_local_filter_regressions')
    report['class_source_3436751'] = validate_class_source_diagnostic(111747, 3436751)
    report['class_source_3452543'] = validate_class_source_diagnostic(972, 3452543)
    report['class_source_3465023'] = validate_class_source_diagnostic(286443, 3465023)
    report['class_source_3498055'] = validate_class_source_diagnostic(13872, 3498055)
    report['class_source_3502927'] = validate_class_source_diagnostic(286443, 3502927)
    report['class_source_3541487'] = validate_class_source_diagnostic(5787963, 3541487)
    report['class_source_3577727'] = validate_class_source_diagnostic(1452, 3577727)
    report['checks'].append('K111747_3436751_existing_curve_dual_path_and_class_source')
    report['checks'].append('K972_3452543_and_K286443_3465023_existing_curve_class_sources')
    report['checks'].append('K5787963_3541487_complete_class_certificate_and_source')
    report['checks'].append('K1452_3577727_complete_class_certificate_and_source')
    targeted_solver_records = sorted(certificates.glob('descent_*_targeted_solver.json'))
    assert len(targeted_solver_records) >= 14
    report['targeted_solver_complete'] = [validate_targeted_solver_complete(int(path.stem.split('_')[1]))
                                          for path in targeted_solver_records]
    report['checks'].append('targeted_n_complete_or_explicitly_partial_back_substitution_provenance')
    report['descent_class_diagnostic_tool'] = validate_descent_class_diagnostic_tool()
    report['checks'].append('descent_class_diagnostic_source_and_binding_regression')
    report['mordell_cuberoot_fix'] = validate_mordell_cuberoot_fix()
    report['checks'].append('mordell_cuberoot_fix_and_finite_cube_divisor_revocation')
    (certificates / 'review_audit.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
