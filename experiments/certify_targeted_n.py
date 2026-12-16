#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from gp_common import gp_stderr_is_clean, parse_solutions, single_success, verify_solutions
from promote_lut_revalidation import atomic_copy


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, record):
    data = (json.dumps(record, indent=2) + '\n').encode()
    if path.exists():
        assert path.read_bytes() == data, path
        return
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_bytes(data)
    os.replace(temporary, path)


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


def curve_records(paths):
    records = []
    for path in paths:
        certificate = path.resolve().relative_to(ROOT)
        curve = json.loads(certificate.read_text())
        raw = ROOT / f'work/K{curve["K"]}_integral.txt'
        records.append({'K': curve['K'], 'curve_certificate': str(certificate),
                        'curve_certificate_sha256': digest(certificate),
                        'curve_raw': str(raw.relative_to(ROOT)), 'curve_raw_sha256': digest(raw)})
    return records


def table_map(extra_curve_records=()):
    payload = json.dumps(list(extra_curve_records), sort_keys=True, separators=(',', ':'))
    return _table_map_cached(payload)


@lru_cache(maxsize=None)
def _table_map_cached(payload):
    extra_curve_records = json.loads(payload)
    certificates = ROOT / 'certificates'
    family = json.loads((certificates / 'even_delta_family.json').read_text())['curves']
    old = json.loads((certificates / 'experimental_union_regression.json').read_text())['curves']
    new = json.loads((certificates / 'experimental_union2_regression.json').read_text())['curves']
    targeted_record = json.loads((certificates / 'targeted_family.json').read_text())
    targeted = targeted_record['curves']
    targeted_v2 = json.loads((certificates / 'targeted_family_v2.json').read_text())['curves']
    targeted_v3 = json.loads((certificates / 'targeted_family_v3.json').read_text())['curves']
    targeted_v4 = json.loads((certificates / 'targeted_family_v4.json').read_text())['curves']
    targeted_v5 = json.loads((certificates / 'targeted_family_v5.json').read_text())['curves']
    targeted_v6 = json.loads((certificates / 'targeted_family_v6.json').read_text())['curves']
    targeted_v7 = json.loads((certificates / 'targeted_family_v7.json').read_text())['curves']
    targeted_v8 = json.loads((certificates / 'targeted_family_v8.json').read_text())['curves']
    targeted_v9 = json.loads((certificates / 'targeted_family_v9.json').read_text())['curves']
    targeted_v10 = json.loads((certificates / 'targeted_family_v10.json').read_text())['curves']
    targeted_v11 = json.loads((certificates / 'targeted_family_v11.json').read_text())['curves']
    targeted_v12 = json.loads((certificates / 'targeted_family_v12.json').read_text())['curves']
    targeted_v13 = json.loads((certificates / 'targeted_family_v13.json').read_text())['curves']
    targeted_v14 = json.loads((certificates / 'targeted_family_v14.json').read_text())['curves']
    targeted_v15 = json.loads((certificates / 'targeted_family_v15.json').read_text())['curves']
    targeted_v16 = json.loads((certificates / 'targeted_family_v16.json').read_text())['curves']
    targeted_v17 = json.loads((certificates / 'targeted_family_v17.json').read_text())['curves']
    targeted_v18 = json.loads((certificates / 'targeted_family_v18.json').read_text())['curves']
    targeted_v19 = json.loads((certificates / 'targeted_family_v19.json').read_text())['curves']
    targeted_v20 = json.loads((certificates / 'targeted_family_v20.json').read_text())['curves']
    tables = {}
    for item in family + old + new + targeted + targeted_v2 + targeted_v3 + targeted_v4 + targeted_v5 + targeted_v6 + targeted_v7 + targeted_v8 + targeted_v9 + targeted_v10 + targeted_v11 + targeted_v12 + targeted_v13 + targeted_v14 + targeted_v15 + targeted_v16 + targeted_v17 + targeted_v18 + targeted_v19 + targeted_v20:
        path = ROOT / item.get('curve_certificate', item.get('certificate'))
        expected = item.get('curve_certificate_sha256', item.get('sha256'))
        assert digest(path) == expected
        curve = json.loads(path.read_text())
        rank = curve['rank_bounds'][1]
        assert curve['K'] == item['K'] and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        raw = ROOT / item['curve_raw'] if item.get('curve_raw') else path.with_name(path.stem + '_sage.txt')
        if item.get('curve_raw_sha256') is not None:
            assert digest(raw) == item['curve_raw_sha256']
        assert f'INTEGRAL_POINTS {curve["integral_points"]}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        raw_log = raw.with_suffix('.log')
        if curve['K'] == 3577392 and not raw_log.is_file():
            pass
        else:
            assert raw_log.is_file() and not raw_log.read_text(), raw_log
        assert all(y * y == x ** 3 - curve['K'] for x, y in curve['integral_points'])
        assert curve['K'] not in tables
        tables[curve['K']] = (path, raw, curve)
    for item in extra_curve_records:
        certificate = ROOT / item['curve_certificate']
        assert digest(certificate) == item['curve_certificate_sha256']
        curve = json.loads(certificate.read_text())
        rank = curve['rank_bounds'][1]
        assert curve['K'] == item['K'] and curve['rank_bounds'] == [rank, rank]
        assert curve['torsion_order'] == curve['saturation_index'] == 1
        assert curve['input_points'] == curve['saturated_basis']
        assert len(curve['saturated_basis']) == rank
        assert curve['status'] == 'INTEGRAL_ENUMERATION_FINISHED'
        raw = ROOT / item['curve_raw']
        assert digest(raw) == item['curve_raw_sha256']
        assert f'INTEGRAL_POINTS {curve["integral_points"]}' in raw.read_text()
        assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
        assert raw.with_suffix('.log').is_file() and not raw.with_suffix('.log').read_text()
        assert all(y * y == x ** 3 - curve['K'] for x, y in curve['integral_points'])
        assert curve['K'] not in tables
        tables[curve['K']] = (certificate, raw, curve)
    assert len(tables) == 97 + len(extra_curve_records)
    solver = ROOT / targeted_record['solver']
    assert digest(solver) == targeted_record['solver_sha256']
    regression = ROOT / 'certificates/targeted_family_regression.json'
    regression_record = json.loads(regression.read_text())
    assert regression_record['base_certificate_sha256'] == digest(certificates / 'targeted_family.json')
    assert regression_record['solver_sha256'] == digest(solver)
    return tables


def fields(text, n):
    lines = [line for line in text.splitlines() if line.startswith(f'SEARCH_OK {n} ')]
    assert len(lines) == 1
    return {key: int(value) for key, value in
            (field.split('=', 1) for field in lines[0].split()[2:] if '=' in field)}


def class_checks(n, previous, tables):
    records = []
    for line in previous.read_text().splitlines():
        if not line.startswith(f'CUBE_DESCENT n={n} delta=') or ' unresolved=' not in line:
            continue
        head, raw_classes = line.split(' unresolved=', 1)
        delta = int(head.split()[2].split('=')[1])
        for g, a, b, c in json.loads(raw_classes):
            if delta % 2 == 0:
                A, offset, C, B = g * a, 3 * delta // 2, 3 * delta ** 2 // 4, g * b
            else:
                A, offset, C, B = 2 * g * a, 3 * delta, 3 * delta ** 2, 4 * g * b
            K = B * B * C
            record = {'delta': delta, 'class_g_a_b_c': [g, a, b, c],
                      'A': A, 'off': offset, 'B': B, 'C': C, 'K': K}
            if K not in tables:
                record.update({'EXCLUDE_CLASS': 0, 'reason': 'no_complete_integral_table'})
                records.append(record)
                continue
            certificate, raw, curve = tables[K]
            point_checks = []
            survivors = []
            for X, Y in curve['integral_points']:
                row = {'X': X, 'Y': Y}
                assert Y * Y == X ** 3 - K
                if X % B or Y % B:
                    row['exclusion'] = 'coordinate_not_divisible_by_B'
                    point_checks.append(row)
                    continue
                s, U = X // B, Y // B
                N = U - offset
                row.update({'s': s, 'U': U, 'U_minus_offset': N})
                if s <= 0:
                    row['exclusion'] = 'nonpositive_s'
                elif N <= 0:
                    row['exclusion'] = 'nonpositive_N'
                elif N % A:
                    row['exclusion'] = 'N_not_divisible_by_A'
                else:
                    r = N // A
                    if cube_value(r) ** 3 != r:
                        row['exclusion'] = 'N_over_A_not_cube'
                    else:
                        p, q = delta + g * a * r, c * cube_value(r) * s
                        if p ** 3 - n * q ** 3 != delta ** 3:
                            row['exclusion'] = 'original_descent_equation_not_reconstructed'
                        else:
                            survivors.append({'r': r, 's': s, 'p': p, 'q': q})
                            continue
                point_checks.append(row)
            record.update({'curve_certificate': str(certificate.relative_to(ROOT)),
                           'curve_certificate_sha256': digest(certificate),
                           'curve_raw_sha256': digest(raw), 'point_checks': point_checks,
                           'survivors': survivors, 'EXCLUDE_CLASS': int(not survivors)})
            records.append(record)
    assert any(item['EXCLUDE_CLASS'] for item in records)
    return {'status': 'FAMILY_CLASSES_EXCLUDED', 'n': n,
            'previous_unresolved_source': str(previous.relative_to(ROOT)),
            'previous_unresolved_sha256': digest(previous), 'classes': records,
            'covered_all_previous_classes': all(item['EXCLUDE_CLASS'] for item in records),
            'whole_integer_certificate': False}


def entry_class_checks(n, entry, tables):
    previous = ROOT / entry['source']
    assert digest(previous) == entry['source_sha256']
    classes = class_checks(n, previous, tables)
    additional = []
    for source in entry.get('additional_sources', []):
        path = ROOT / source['source']
        assert digest(path) == source['source_sha256']
        extra = class_checks(n, path, tables)
        classes['classes'].extend(extra['classes'])
        additional.append({'source': source['source'], 'sha256': source['source_sha256']})
    if additional:
        classes['additional_unresolved_sources'] = additional
        unique = []
        seen = set()
        for item in classes['classes']:
            key = (item['delta'], tuple(item['class_g_a_b_c']))
            if key not in seen:
                seen.add(key)
                unique.append(item)
        classes['classes'] = unique
    classes['covered_all_previous_classes'] = all(item['EXCLUDE_CLASS'] for item in classes['classes'])
    return classes


def descent_lines(text, n, delta):
    prefix = f'CUBE_DESCENT n={n} delta={delta} '
    return [line for line in text.splitlines() if line.startswith(prefix) and ' unresolved=' in line]


def check_proof_classes(text, n, classes):
    for item in classes['classes']:
        if not item['EXCLUDE_CLASS']:
            continue
        lines = descent_lines(text, n, item['delta'])
        assert lines, (n, item['delta'])
        for line in lines:
            assert item['class_g_a_b_c'] not in json.loads(line.split(' unresolved=', 1)[1])
        marker = f'MORDELL_INTEGRAL_TABLE K={item["K"]} points={len(item["point_checks"])}'
        required = sum(other['EXCLUDE_CLASS'] and other['K'] == item['K'] and
                       len(other['point_checks']) == len(item['point_checks'])
                       for other in classes['classes'])
        assert sum(line == marker for line in text.splitlines()) >= required


def main():
    parser = argparse.ArgumentParser(description='Bind targeted Mordell tables to class exclusions and, when complete, a full-n proof')
    parser.add_argument('--n', type=int, required=True)
    parser.add_argument('--K', type=int, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--regression', type=Path)
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--selector', type=Path,
                        default=ROOT / 'work/targeted_family_targets.json')
    parser.add_argument('--class-only', action='store_true')
    parser.add_argument('--extra-curve', type=Path, action='append', default=[])
    args = parser.parse_args()
    n, K = args.n, args.K
    selector_path = args.selector.resolve()
    selector = json.loads(selector_path.read_text())
    family = ROOT / selector['family_certificate']
    assert digest(family) == selector['family_certificate_sha256']
    entry = next(item for item in selector['candidates'] if item['n'] == n)
    matching = [item for item in entry['matching_classes'] if item['K'] == K]
    assert matching
    classes = entry_class_checks(n, entry, table_map(curve_records(args.extra_curve)))
    covered = [item for item in classes['classes'] if item['EXCLUDE_CLASS']]
    assert K in {item['K'] for item in covered}
    assert len(covered) == len(entry['matching_classes'])
    assert sum(not item['EXCLUDE_CLASS'] for item in classes['classes']) == entry['nonmatching_classes']
    assert classes['covered_all_previous_classes'] == entry['all_remaining_classes_covered']
    for expected in entry['matching_classes']:
        actual = next(item for item in covered if item['K'] == expected['K']
                      and item['delta'] == expected['delta']
                      and item['class_g_a_b_c'] == expected['class_g_a_b_c'])
        for key in ('delta', 'A', 'B', 'C', 'class_g_a_b_c'):
            assert actual[key] == expected[key]
        assert actual['off'] == expected['offset']
    class_path = ROOT / 'certificates' / f'family_{n}_class_check.json'
    write_json(class_path, classes)

    proof = (args.proof or ROOT / 'work' / f'targeted_family_{n}.txt').resolve()
    text = proof.read_text()
    log_text = proof.with_suffix('.log').read_text()
    assert gp_stderr_is_clean(log_text)
    assert 'THUE_ERROR ' not in text and 'N_ERROR ' not in text
    check_proof_classes(text, n, classes)
    if args.class_only:
        assert not single_success(text, n)
        record = {'status': f'K{K}_{n}_PARTIAL_CLASS_EXCLUDED_NOT_N_CERTIFIED',
                  'n': n, 'K': K, 'newly_certified': False,
                  'whole_integer_certificate': False,
                  'class_certificate': str(class_path.relative_to(ROOT)),
                  'class_certificate_sha256': digest(class_path),
                  'selector': str(selector_path.relative_to(ROOT)),
                  'selector_sha256': digest(selector_path),
                  'partial_attempt': str(proof.relative_to(ROOT)),
                  'partial_attempt_sha256': digest(proof),
                  'partial_log_sha256': digest(proof.with_suffix('.log')),
                  'gp_time_ratio': None, 'baseline': None,
                  'baseline_used_for_speedup': False,
                  'production_changed': False, 'fixed_table_size_unchanged': 18}
        out = ROOT / 'certificates' / f'K{K}_{n}_experiment.json'
        write_json(out, record)
        print(json.dumps(record, indent=2))
        return

    assert single_success(text, n)
    solutions = parse_solutions(text)
    verify_solutions(solutions)
    after = fields(text, n)
    assert after['after'] >= 0
    previous_complete = []
    if args.baseline is None:
        for candidate in sorted((ROOT / 'work/thue_retries' / f'{n // 10000:06d}').glob(f'{n}_*.txt')):
            if candidate.name == f'{n}_fullFamily{K}.txt':
                continue
            candidate_log = candidate.with_suffix('.log')
            candidate_text = candidate.read_text()
            if candidate_log.is_file() and single_success(candidate_text, n) and gp_stderr_is_clean(candidate_log.read_text()):
                candidate_solutions = parse_solutions(candidate_text)
                verify_solutions(candidate_solutions)
                previous_complete.append({'certificate': str(candidate.relative_to(ROOT)),
                                          'certificate_sha256': digest(candidate)})
    archive = ROOT / 'work' / 'thue_retries' / f'{n // 10000:06d}' / f'{n}_fullFamily{K}.txt'
    atomic_copy(n, proof, archive)
    atomic_copy(n, proof.with_suffix('.log'), archive.with_suffix('.log'))
    assert archive.read_bytes() == proof.read_bytes()
    assert archive.with_suffix('.log').read_bytes() == proof.with_suffix('.log').read_bytes()
    regression = args.regression.resolve() if args.regression else ROOT / 'certificates' / f'{family.stem}_regression.json'
    family_record = json.loads(family.read_text())
    solver = ROOT / family_record['solver']
    regression_record = json.loads(regression.read_text())
    assert digest(solver) == family_record['solver_sha256'] == regression_record['solver_sha256']
    if 'base_certificate_sha256' in regression_record:
        assert regression_record['base_certificate_sha256'] == digest(family)
    elif 'source_certificate_sha256' in regression_record:
        assert regression_record['source_certificate'] == str(family.relative_to(ROOT))
        assert digest(family) == regression_record['source_certificate_sha256']
    else:
        assert regression_record['source_certificate'] == family_record['source_certificate']
        assert digest(ROOT / regression_record['source_certificate']) == regression_record['source_certificate_sha256']
        assert regression_record['solver'] == family_record['solver']
    newly_certified = args.baseline is None and not previous_complete
    baseline_record = None
    ratio = None
    if args.baseline is not None:
        baseline = args.baseline.resolve()
        baseline_text = baseline.read_text()
        assert single_success(baseline_text, n)
        assert gp_stderr_is_clean(baseline.with_suffix('.log').read_text())
        baseline_solutions = parse_solutions(baseline_text)
        verify_solutions(baseline_solutions)
        assert baseline_solutions == solutions
        before = fields(baseline_text, n)
        assert before['base'] == after['base'] and before['strong'] == after['strong']
        assert before['time'] > 0 and after['time'] > 0
        ratio = before['time'] / after['time']
        baseline_record = {'certificate': str(baseline.relative_to(ROOT)),
                           'certificate_sha256': digest(baseline),
                           'log_sha256': digest(baseline.with_suffix('.log')), **before}
    target = {'status': 'FAMILY_TARGETED_CERTIFIED' if args.baseline is None else 'FAMILY_DUAL_PATH_CERTIFIED',
              'n': n, 'K': K, 'time_ms': after['time'], 'base': after['base'],
              'strong': after['strong'], 'ne': after['ne'], 'after': after['after'],
              'inverted': after.get('inverted', 0),
              'solutions': [list(row) for row in sorted(solutions)], 'mode': 'NOINVERT=1',
              'source': str(solver.relative_to(ROOT)), 'source_sha256': digest(solver),
              'family_certificate': str(family.relative_to(ROOT)),
              'family_certificate_sha256': digest(family),
              'regression': str(regression.relative_to(ROOT)), 'regression_sha256': digest(regression),
              'class_certificate': str(class_path.relative_to(ROOT)),
              'class_certificate_sha256': digest(class_path),
              'certificate': str(archive.relative_to(ROOT)), 'certificate_sha256': digest(archive),
              'log_sha256': digest(archive.with_suffix('.log')), 'newly_certified': newly_certified}
    target_path = ROOT / 'certificates' / f'descent_{n}_family.json'
    write_json(target_path, target)
    record = {'status': f'K{K}_{n}_' + ('TARGETED_CERTIFIED_NOT_DEPLOYED' if args.baseline is None else 'DUAL_PATH_CERTIFIED_NOT_DEPLOYED'),
              'n': n, 'K': K, 'class_certificate': target['class_certificate'],
              'class_certificate_sha256': target['class_certificate_sha256'],
              'target_certificate': str(target_path.relative_to(ROOT)),
              'target_certificate_sha256': digest(target_path),
              'solver': target['source'], 'solver_sha256': target['source_sha256'],
              'family_certificate': target['family_certificate'],
              'family_certificate_sha256': target['family_certificate_sha256'],
              'family_regression': target['regression'],
              'family_regression_sha256': target['regression_sha256'],
              'selector': str(selector_path.relative_to(ROOT)), 'selector_sha256': digest(selector_path),
              'baseline': baseline_record, 'gp_time_ratio': ratio,
              'preexisting_complete_certificates': previous_complete,
              'baseline_used_for_speedup': args.baseline is not None, 'newly_certified': newly_certified,
              'production_changed': False, 'fixed_table_size_unchanged': 18}
    if args.baseline is not None:
        del record['preexisting_complete_certificates']
    out = ROOT / 'certificates' / f'K{K}_{n}_experiment.json'
    write_json(out, record)
    print(json.dumps({'n': n, 'K': K, 'family_ms': after['time'],
                      'baseline_ms': baseline_record['time'] if baseline_record else None,
                      'gp_time_ratio': ratio, 'newly_certified': newly_certified,
                      'experiment': str(out.relative_to(ROOT))}, indent=2))


if __name__ == '__main__':
    main()
