#!/usr/bin/env python3
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re

from gp_common import ROOT, parse_solutions, single_success, verify_solutions


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    certificates = ROOT / 'certificates'
    quarantine = json.loads((certificates / 'cfix_quarantine.json').read_text())
    ns = [int(x) for x in (certificates / 'cfix_quarantine_n.txt').read_text().split()]
    assert len(ns) == quarantine['quarantined_n'] == 1871
    assert sha256(certificates / 'cfix_quarantine_n.txt') == quarantine['quarantine_sha256']
    output = ROOT / 'work' / 'cfix_revalidation'
    completion_path = output / 'completion_report.json'
    completion = json.loads(completion_path.read_text())
    assert completion['status'] in {'COMPLETION_RECHECK_OK', 'INCOMPLETE'}
    unresolved = set(completion['unresolved_n'])
    key_ns = {896001, 1132057, 1146993, 1195751}
    supplement_ns = set()
    for path in (ROOT / 'work' / 'cfix_supplement').glob('*_cfix.txt'):
        n = int(path.name.split('_', 1)[0])
        if single_success(path.read_text(), n):
            supplement_ns.add(n)
    assert unresolved <= key_ns | supplement_ns
    assert set(completion['results']) == {str(n) for n in ns}
    rows = []
    solutions = set()
    for n in ns:
        result = completion['results'][str(n)]
        corrected = n in unresolved
        assert result['certified'] == (result['ordinary'] or result['balanced'])
        assert result['certified'] or corrected
        item = {'n': n, 'ordinary_success': result['ordinary'], 'balanced_success': result['balanced'],
                'corrected_success': corrected, 'corrected_path': '', 'corrected_sha256': ''}
        for key, tag in [('ordinary', 'recheck_full'), ('balanced', 'recheck_balanced')]:
            path = output / 'thue_retries' / f'{n}_{tag}.txt'
            text = path.read_text()
            solutions |= parse_solutions(text)
            assert single_success(text, n) == result[key], (n, key)
            item[f'{key}_path'] = str(path.relative_to(ROOT))
            item[f'{key}_sha256'] = sha256(path)
        if corrected:
            path = ROOT / 'work' / f'cfix_{n}.txt'
            if n not in key_ns:
                path = ROOT / 'work' / 'cfix_supplement' / f'{n}_cfix.txt'
            text = path.read_text()
            solutions |= parse_solutions(text)
            assert single_success(text, n)
            item['corrected_path'] = str(path.relative_to(ROOT))
            item['corrected_sha256'] = sha256(path)
        rows.append(item)
    verify_solutions(solutions)
    source_path = certificates / 'cfix_revalidation_sources.tsv'
    fields = ['n', 'ordinary_success', 'ordinary_path', 'ordinary_sha256',
              'balanced_success', 'balanced_path', 'balanced_sha256',
              'corrected_success', 'corrected_path', 'corrected_sha256']
    with source_path.open('w') as handle:
        handle.write('\t'.join(fields) + '\n')
        for item in rows:
            handle.write('\t'.join(str(item[field]) for field in fields) + '\n')
    certified = {int(x) for x in (ROOT / 'work' / 'certified_n.txt').read_text().split()}
    prefix = 0
    while prefix + 1 in certified:
        prefix += 1
    keys = {}
    for n in (896001, 1132057, 1146993, 1195751):
        path = ROOT / 'work' / f'cfix_{n}.txt'
        text = path.read_text()
        assert single_success(text, n) and not parse_solutions(text)
        keys[str(n)] = {
            'path': str(path.relative_to(ROOT)), 'sha256': sha256(path),
            'gp_ms': int(re.search(r'\btime=(\d+)', text).group(1)),
        }
    actual = {}
    for name in ('v1', 'v2'):
        path = ROOT / 'work' / f'cfix_actual_{name}' / 'descent_actual_solutions.txt'
        text = path.read_text()
        assert len([line for line in text.splitlines() if line.startswith('ACTUAL ')]) == 42
        assert len([line for line in text.splitlines() if line.startswith('ACTUAL_CLASS ')]) == 34
        actual[name] = {'path': str(path.relative_to(ROOT)), 'sha256': sha256(path)}
    old_log = ROOT / 'work' / 'cfix_old_actual.log'
    assert '[3, 3, 37, 27]' in old_log.read_text()
    report = {
        'status': 'CFIX_REVALIDATION_OK',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'quarantined_n': len(ns),
        'quarantine_sha256': quarantine['quarantine_sha256'],
        'quarantine_report_sha256': sha256(certificates / 'cfix_quarantine.json'),
        'completion_report_sha256': sha256(completion_path),
        'ordinary_success_n': sum(item['ordinary_success'] for item in rows),
        'balanced_success_n': sum(item['balanced_success'] for item in rows),
        'both_success_n': sum(item['ordinary_success'] and item['balanced_success'] for item in rows),
        'corrected_supplement_n': sum(item['corrected_success'] for item in rows),
        'solution_rows': len(solutions),
        'sources': 'certificates/cfix_revalidation_sources.tsv',
        'sources_sha256': sha256(source_path),
        'trusted_certified_n': len(certified),
        'trusted_continuous_prefix': prefix,
        'key_corrected_proofs': keys,
        'strengthened_actual_outputs': actual,
        'old_solver_rejection_log': str(old_log.relative_to(ROOT)),
        'old_solver_rejection_sha256': sha256(old_log),
        'scope': 'All descent-derived sources in the quarantine have independent ordinary or balanced full-n certificates, or an explicitly audited corrected-descent supplement after the strengthened regression; this is not full ten-million completion',
    }
    destination = certificates / 'cfix_revalidation.json'
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({key: report[key] for key in (
        'status', 'quarantined_n', 'ordinary_success_n', 'balanced_success_n',
        'both_success_n', 'corrected_supplement_n', 'trusted_continuous_prefix')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
