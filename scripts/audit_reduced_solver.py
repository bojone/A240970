#!/usr/bin/env python3
from pathlib import Path
import hashlib
import json
import math
import re

from gp_common import ROOT, parse_solutions, single_success, successful_output, verify_solutions


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gp_ms(text, n):
    return int(re.search(rf'^SEARCH_OK {n} .* time=(\d+)$', text, re.M).group(1))


def main():
    certificates = ROOT / 'certificates'
    baseline = [1162888, 1146328, 1131976, 1222824, 1018408, 1092328,
                1245784, 1238376, 1216312, 1128856, 1159864, 1151032]
    benchmarks = []
    for n in baseline:
        ordinary_path = ROOT / 'work' / 'thue_retries' / f'{n}_fullcrt16.txt'
        if not ordinary_path.is_file():
            ordinary_path = ROOT / 'work' / 'thue_retries' / f'{n // 10000:06d}' / f'{n}_fullcrt16.txt'
        reduced_path = ROOT / 'work' / f'reduced_bench_{n}.txt'
        ordinary = ordinary_path.read_text()
        reduced = reduced_path.read_text()
        assert single_success(ordinary, n) and single_success(reduced, n)
        assert not parse_solutions(ordinary) and not parse_solutions(reduced)
        old_ms = gp_ms(ordinary, n)
        new_ms = gp_ms(reduced, n)
        assert old_ms > new_ms, (n, old_ms, new_ms)
        benchmarks.append({
            'n': n, 'ordinary_gp_ms': old_ms, 'reduced_gp_ms': new_ms,
            'ordinary_over_reduced': old_ms / new_ms,
            'ordinary_source': str(ordinary_path.relative_to(ROOT)),
            'ordinary_sha256': sha256(ordinary_path),
            'reduced_source': str(reduced_path.relative_to(ROOT)),
            'reduced_sha256': sha256(reduced_path),
        })
    first_path = ROOT / 'work' / 'reduced_first1000_v2.txt'
    first_text = first_path.read_text()
    first_solutions = parse_solutions(first_text)
    assert successful_output(first_text, 1, 1000) and len(first_solutions) == 11
    verify_solutions(first_solutions)
    actual_path = ROOT / 'work' / 'reduced_actual' / 'descent_actual_solutions.txt'
    actual_text = actual_path.read_text()
    assert len([line for line in actual_text.splitlines() if line.startswith('ACTUAL ')]) == 42
    assert len([line for line in actual_text.splitlines() if line.startswith('ACTUAL_CLASS ')]) == 34
    allgood_path = ROOT / 'work' / 'reduced_allgood.txt'
    allgood = parse_solutions(allgood_path.read_text())
    verify_solutions(allgood)
    assert len({n for n, _, _ in allgood}) == 21 and len(allgood) == 24
    dispatch = []
    for n, directory, expected_count, tag in [(56, 'reduced_scheduler_56_forced', 'reduced_ok', 'fullreduced'),
                                               (999553, 'reduced_cubefree_999553', 'descent_ok', 'fulldescent')]:
        output = ROOT / 'work' / directory
        status = json.loads((output / 'status.json').read_text())
        assert status[expected_count] == 1 and status['retry_failed'] == 0
        raw = output / 'thue_retries' / f'{n:06d}' / f'{n}_{tag}.txt'
        if not raw.is_file():
            raw = output / 'thue_retries' / f'{n}_{tag}.txt'
        assert single_success(raw.read_text(), n)
        dispatch.append({'n': n, 'status': status, 'raw_output': str(raw.relative_to(ROOT)),
                         'raw_sha256': sha256(raw)})
    production_output = ROOT / 'work' / 'reduced_production_1018408'
    production_status = json.loads((production_output / 'status.json').read_text())
    assert production_status['reduced_ok'] == 1 and production_status['retry_failed'] == 0
    production_raw = production_output / 'thue_retries' / '000101' / '1018408_fullreduced.txt'
    production_text = production_raw.read_text()
    assert single_success(production_text, 1018408) and not parse_solutions(production_text)
    production = {'n': 1018408, 'status': production_status,
                  'raw_output': str(production_raw.relative_to(ROOT)),
                  'raw_sha256': sha256(production_raw), 'gp_ms': gp_ms(production_text, 1018408)}
    group_output = ROOT / 'work' / 'reduced_group_1018408'
    group_status = json.loads((group_output / 'status.json').read_text())
    assert group_status['group_retry'] == 1 and group_status['reduced_ok'] == 1 and group_status['retry_ok'] == 1
    group_raw = group_output / 'thue_retries' / '000101' / '1018408_fullreduced.txt'
    group_text = group_raw.read_text()
    assert single_success(group_text, 1018408) and not parse_solutions(group_text)
    group = {'n': 1018408, 'status': group_status,
             'scheduler': 'scripts/run_group_search.py',
             'scheduler_sha256': sha256(ROOT / 'scripts' / 'run_group_search.py'),
             'raw_output': str(group_raw.relative_to(ROOT)),
             'raw_sha256': sha256(group_raw), 'gp_ms': gp_ms(group_text, 1018408)}
    live_path = ROOT / 'work' / 'thue_retries' / '000134' / '1342888_fullreduced.txt'
    live_text = live_path.read_text()
    assert single_success(live_text, 1342888) and not parse_solutions(live_text)
    live = {'n': 1342888, 'raw_output': str(live_path.relative_to(ROOT)),
            'raw_sha256': sha256(live_path), 'gp_ms': gp_ms(live_text, 1342888)}
    live2_path = ROOT / 'work' / 'thue_retries' / '000135' / '1354072_fullreduced.txt'
    live2_text = live2_path.read_text()
    assert single_success(live2_text, 1354072) and not parse_solutions(live2_text)
    live2 = {'n': 1354072, 'raw_output': str(live2_path.relative_to(ROOT)),
             'raw_sha256': sha256(live2_path), 'gp_ms': gp_ms(live2_text, 1354072)}
    regression_path = ROOT / 'work' / 'regression_reduced_group.log'
    regression_text = regression_path.read_text()
    assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in regression_text
    ratios = [item['ordinary_over_reduced'] for item in benchmarks]
    report = {
        'status': 'REDUCED_SOLVER_VERIFIED',
        'solver': 'src/thue_crt_reduced.gp',
        'solver_sha256': sha256(ROOT / 'src' / 'thue_crt_reduced.gp'),
        'scheduler': 'scripts/run_search.py',
        'scheduler_sha256': sha256(ROOT / 'scripts' / 'run_search.py'),
        'adoption': 'Use reduced descent only for n with a cubic factor; keep existing descent and all ordinary fallbacks otherwise',
        'benchmark_count': len(benchmarks),
        'all_benchmarks_faster': True,
        'min_speedup': min(ratios),
        'max_speedup': max(ratios),
        'geomean_speedup': math.exp(sum(math.log(x) for x in ratios) / len(ratios)),
        'benchmarks': benchmarks,
        'first1000': {'solutions': len(first_solutions), 'raw_output': str(first_path.relative_to(ROOT)),
                      'sha256': sha256(first_path)},
        'actual_cases': {'count': 42, 'integer_classes': 34, 'c_gt1': 6, 'noninteger_c': 1,
                         'raw_output': str(actual_path.relative_to(ROOT)), 'sha256': sha256(actual_path)},
        'all_noncube_good': {'n': 21, 'solutions': 24, 'raw_output': str(allgood_path.relative_to(ROOT)),
                             'sha256': sha256(allgood_path)},
        'dispatch': dispatch,
        'production_1018408': production,
        'group_1018408': group,
        'production_1342888': live,
        'production_1354072': live2,
        'full_regression': {'status': 'ALL_PARI_REGRESSIONS_PASSED',
                            'log': str(regression_path.relative_to(ROOT)),
                            'sha256': sha256(regression_path)},
        'scope': 'Correctness and difficult-instance pilot for optional reduced descent, not full ten-million completion',
    }
    destination = certificates / 'reduced_solver_audit.json'
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({key: report[key] for key in (
        'status', 'benchmark_count', 'min_speedup', 'max_speedup', 'geomean_speedup')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
