#!/usr/bin/env python3
"""Build and arithmetically verify the unified 1..12,000,000 result tables.

Sources (all preserved in this repository):
  - data/good_n.txt, data/good_witnesses.tsv, data/noncube_solutions.tsv (1..10^7 final audit)
  - data/cube_solutions_100m.txt (independent cubic discriminant enumeration, m <= 464)
  - work/extension_12m_evidence.json -> solutions_index (Thue solutions in 10^7+1..1.2*10^7)
  - work/extension_12m_final_acceptance.json (merged acceptance output)
"""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 12_000_000


def icbrt(n):
    if n <= 0:
        return 0
    r = round(n ** (1.0 / 3.0))
    while r ** 3 > n:
        r -= 1
    while (r + 1) ** 3 <= n:
        r += 1
    return r


def is_cube(n):
    r = icbrt(n)
    return r ** 3 == n


def check_witness(n, k, y):
    assert 1 <= n <= LIMIT and k >= 1 and y >= 1, (n, k, y)
    x = 2 * k + n - 1
    assert n * x * (x * x + n * n - 1) == 8 * y ** 3, (n, k, y)
    a, b = k - 1, k + n - 1
    assert (b * (b + 1) // 2) ** 2 - (a * (a + 1) // 2) ** 2 == y ** 3, (n, k, y)


def read_tsv(path):
    rows = []
    for line in path.read_text().splitlines()[1:]:
        if line.strip():
            n, k, y = map(int, line.split('\t')[:3])
            rows.append((n, k, y))
    return rows


def main():
    data = ROOT / 'data'
    good_10m = {int(x) for x in (data / 'good_n.txt').read_text().split()}
    primary_10m = set(read_tsv(data / 'good_witnesses.tsv'))
    noncube_10m = set(read_tsv(data / 'noncube_solutions.tsv'))

    cube_all = []
    for line in (data / 'cube_solutions_100m.txt').read_text().splitlines():
        if not line.strip():
            continue
        fields = dict(item.split('=') for item in line.split())
        n, k, y = int(fields['n']), int(fields['k']), int(fields['y'])
        if n <= LIMIT:
            cube_all.append((n, k, y))
    cube_12m = sorted(set(cube_all) | {(1, 1, 1)})

    ext_acc = json.loads((ROOT / 'work/extension_12m_final_acceptance.json').read_text())
    assert ext_acc['whole_range_classification'] is True
    primary_12m = set(read_tsv(ROOT / 'work/good_witnesses_through_12m.tsv'))
    good_12m = {int(x) for x in (ROOT / 'work/good_n_through_12m.txt').read_text().split()}

    ext_noncube = set()
    ev12 = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
    ext_noncube |= set(read_tsv(ROOT / ev12['solutions_index']))

    good_1m = {int(x) for x in (ROOT / 'archive/million_pilot/data/good_n.txt').read_text().split()}
    assert len(good_1m) == 87 and good_1m <= good_10m <= good_12m
    assert len(good_10m) == 166 and len(good_12m) == 175
    assert {n for n, _, _ in primary_12m} == good_12m

    noncube_12m = sorted(noncube_10m | ext_noncube)
    all_witnesses = sorted(primary_12m | set(noncube_12m) | set(cube_12m))
    for n, k, y in all_witnesses:
        check_witness(n, k, y)
    for n, k, y in primary_10m:
        assert (n, k, y) in primary_12m
    assert {n for n, _, _ in all_witnesses} == good_12m
    assert all(not is_cube(n) for n, _, _ in noncube_12m)
    assert all(is_cube(n) for n, _, _ in cube_12m)

    noncube_good = sorted({n for n, _, _ in noncube_12m})
    assert len(noncube_good) == 24 and len(noncube_12m) == 27
    assert len(cube_12m) == 151

    outputs = {
        'good_n_1_to_12000000.txt': ''.join(f'{n}\n' for n in sorted(good_12m)),
        'good_witnesses_1_to_12000000.tsv': 'n\tk\ty\n' + ''.join(f'{n}\t{k}\t{y}\n' for n, k, y in sorted(primary_12m)),
        'all_witnesses_1_to_12000000.tsv': 'n\tk\ty\n' + ''.join(f'{n}\t{k}\t{y}\n' for n, k, y in all_witnesses),
        'noncube_good_n_1_to_12000000.txt': ''.join(f'{n}\n' for n in noncube_good),
        'noncube_witnesses_1_to_12000000.tsv': 'n\tk\ty\n' + ''.join(f'{n}\t{k}\t{y}\n' for n, k, y in noncube_12m),
        'cube_witnesses_1_to_12000000.tsv': 'n\tk\ty\n' + ''.join(f'{n}\t{k}\t{y}\n' for n, k, y in cube_12m),
    }
    for name, content in outputs.items():
        (data / name).write_text(content)

    final_dir = ROOT / 'certificates/final'
    final_dir.mkdir(parents=True, exist_ok=True)
    for src, dst in [
        ('work/global_evidence.json', 'evidence_1_to_10000000.json'),
        ('work/global_evidence_complete_source_audit_v3.json', 'source_audit_1_to_10000000.json'),
        ('work/extension_12m_evidence.json', 'evidence_10000001_to_12000000.json'),
        ('work/extension_12m_final_acceptance.json', 'final_acceptance_10000001_to_12000000.json'),
        ('work/gpu_v81_fortyeighth_acceptance.json', 'gpu_v81_acceptance_12m.json'),
    ]:
        shutil.copyfile(ROOT / src, final_dir / dst)

    summary = {
        'status': 'UNIFIED_RESULTS_1_TO_12000000_VERIFIED',
        'range': [1, LIMIT],
        'good_n_total': len(good_12m),
        'good_n_1_to_1000000': len(good_1m),
        'good_n_1_to_10000000': len(good_10m),
        'good_n_10000001_to_12000000': len(good_12m - good_10m),
        'cubic_good_n': len(cube_12m),
        'noncubic_good_n': len(noncube_good),
        'primary_witnesses': len(primary_12m),
        'all_distinct_witnesses': len(all_witnesses),
        'noncubic_witnesses': len(noncube_12m),
        'files': sorted(outputs),
    }
    (final_dir / 'unified_results_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
