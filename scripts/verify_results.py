#!/usr/bin/env python3
from pathlib import Path
import argparse
import gzip
import json
import math
import multiprocessing
import os
import subprocess
import tempfile
import time

from gp_common import ROOT, original_sum, closed_sum, verify_solutions


def tsv_rows(path):
    return [tuple(map(int, line.split('\t')[:3])) for line in path.read_text().splitlines()[1:] if line.strip()]


def cube_rows(path):
    rows = []
    for line in path.read_text().splitlines():
        fields = dict(item.split('=') for item in line.split())
        rows.append(tuple(int(fields[key]) for key in ('n', 'k', 'y')))
    return rows


SQUARE_MOD64 = frozenset({0, 1, 4, 9, 16, 17, 25, 33, 36, 41, 49, 57})
SQUARE_MOD9 = frozenset({0, 1, 4, 7})


def _cube_scan_range(bounds):
    start, end = bounds
    found = []
    for m in range(start, end + 1):
        c = m ** 6 - 1
        for a in range(1, c // (3 * m ** 3) + 1):
            delta = c * c - 6 * c * a * a - 3 * a ** 4
            if delta < 0:
                break
            if (delta & 63) not in SQUARE_MOD64 or delta % 9 not in SQUARE_MOD9:
                continue
            root = math.isqrt(delta)
            if root * root != delta:
                continue
            base = c - 3 * a * a
            for sign in (-1, 1):
                numerator = base + sign * root
                if numerator <= 0 or numerator % (6 * a):
                    continue
                x = numerator // (6 * a)
                if x <= m ** 3:
                    continue
                z = x + a
                if (m * z) % 2 or (x - m ** 3 + 1) % 2:
                    continue
                y = m * z // 2
                k = (x - m ** 3 + 1) // 2
                if k > 0 and y > 0:
                    found.append((m ** 3, k, y))
    return found


def independent_cube_scan(max_m=215, workers=None):
    assert 2 <= max_m <= 464
    workers = int(os.environ.get('CUBE_SCAN_WORKERS', '32') if workers is None else workers)
    workers = max(1, min(workers, max_m - 1, 64))
    if workers == 1:
        return _cube_scan_range((2, max_m))
    with multiprocessing.Pool(workers) as pool:
        results = pool.map(_cube_scan_range, [(m, m) for m in range(2, max_m + 1)])
    return [row for rows in results for row in rows]


def validate_cube_proof(fresh_python=False, cube_limit=10000000):
    if not 1 <= cube_limit <= 100000000:
        raise ValueError('cube_limit must be between 1 and 100000000')
    max_m = int(cube_limit ** (1 / 3))
    while max_m ** 3 > cube_limit:
        max_m -= 1
    while (max_m + 1) ** 3 <= cube_limit:
        max_m += 1
    source = ROOT / 'data' / ('cube_solutions.txt' if cube_limit <= 10000000 else 'cube_solutions_100m.txt')
    expected = [row for row in cube_rows(source) if row[0] <= cube_limit]
    executable = ROOT / 'build' / 'cube_scan'
    if not fresh_python and executable.is_file():
        result = subprocess.run([str(executable), str(max_m)], text=True, capture_output=True, check=True)
        destination = ROOT / 'certificates' / f'cube_rerun_{max_m}.txt'
        destination.parent.mkdir(exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=destination.parent,
                                             prefix=destination.name + '.', delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(result.stdout)
            os.replace(temporary, destination)
            computed = cube_rows(destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    else:
        computed = independent_cube_scan(max_m)
    assert computed == expected
    assert cube_limit != 10000000 or len(expected) == 142
    assert cube_limit != 100000000 or len(expected) > 142
    verify_solutions(expected, direct=False)
    return expected


def main():
    parser = argparse.ArgumentParser(description='Independent arithmetic and result-set audit through ten million')
    parser.add_argument('--cube-scan', action='store_true', help='repeat the complete finite cube-n proof in Python')
    parser.add_argument('--cube-exe', type=Path, help='also compare the C++ cube scanner output')
    args = parser.parse_args()
    started = time.time()
    rows = tsv_rows(ROOT / 'data' / 'good_witnesses.tsv')
    assert len(rows) == len({n for n, _, _ in rows})
    assert all(1 <= n <= 10000000 for n, _, _ in rows)
    verify_solutions(rows)
    strict = set(tsv_rows(ROOT / 'data' / 'noncube_solutions.tsv'))
    verify_solutions(strict)
    cubes = cube_rows(ROOT / 'data' / 'cube_solutions.txt')
    verify_solutions(cubes)
    assert len(strict) == 26 and len({n for n, _, _ in strict}) == 23
    assert len(cubes) == 142 and len({n for n, _, _ in cubes}) == 142
    cube_ns = {m ** 3 for m in range(2, 216)}
    assert {n for n, _, _ in strict} == {n for n, _, _ in rows if n not in cube_ns and n != 1}
    assert set(cubes) == {row for row in rows if row[0] in cube_ns}
    assert (1, 1, 1) in rows
    for n, _, _ in cubes:
        m = round(n ** (1 / 3))
        assert m ** 3 == n and 4 <= m <= 215 and m % 3 != 0
    if args.cube_scan:
        assert validate_cube_proof(fresh_python=True) == cubes
    if args.cube_exe:
        result = subprocess.run([str(args.cube_exe.resolve()), '215'], text=True, capture_output=True, check=True)
        temporary = ROOT / 'certificates' / 'cube_rerun.txt'
        temporary.parent.mkdir(exist_ok=True)
        temporary.write_text(result.stdout)
        assert cube_rows(temporary) == cubes
    auxiliary = {}
    integral_path = ROOT / 'data' / 'integral_million.tsv'
    if integral_path.exists():
        integral = set(tsv_rows(integral_path))
        verify_solutions(integral)
        assert len(integral) == 88 and len({n for n, _, _ in integral}) == 85
        base_ns = {n for n, _, _ in rows if n <= 1000000}
        assert {n for n, _, _ in integral} <= base_ns
        assert base_ns - {n for n, _, _ in integral} == {1849, 49776}
        auxiliary['integral_chart'] = {'rows': len(integral), 'n': 85, 'not_covered': [1849, 49776]}
    gpu_path = ROOT / 'data' / 'gpu_r100_bounded.tsv'
    if gpu_path.exists():
        gpu = set(tsv_rows(gpu_path))
        verify_solutions(gpu)
        assert all(k <= 100 * n for n, k, _ in gpu)
        assert {n for n, _, _ in gpu} <= {n for n, _, _ in rows}
        auxiliary['gpu_bounded'] = {'rows': len(gpu), 'n': len({n for n, _, _ in gpu}), 'bound': 'k <= 100*n'}
    certified_path = ROOT / 'certificates' / 'certified_n.txt.gz'
    certified_n = None
    if certified_path.exists():
        with gzip.open(certified_path, 'rt') as handle:
            certified = {int(line) for line in handle.read().split()}
        assert certified == set(range(1, 10000001))
        certified_n = len(certified)
    index_path = ROOT / 'certificates' / 'search_index.tsv.gz'
    if index_path.exists():
        with gzip.open(index_path, 'rt') as handle:
            header = handle.readline().rstrip('\n').split('\t')
            index = [dict(zip(header, line.rstrip('\n').split('\t'))) for line in handle if line.strip()]
        assert len(index) == 10000000
        assert {int(item['n']) for item in index} == set(range(1, 10000001))
    complete = certified_n == 10000000
    report = {
        'good_n': len(rows), 'noncube_n': len({n for n, _, _ in strict}),
        'noncube_solution_rows': len(strict), 'cube_n': len(cubes),
        'certified_n': certified_n, 'complete': complete, 'auxiliary': auxiliary,
        'independent_cube_scan': args.cube_scan,
        'elapsed_seconds': round(time.time() - started, 3),
        'status': 'RESULT_AUDIT_OK' if complete else 'INITIAL_DATA_AUDIT_OK',
    }
    destination = ROOT / 'certificates' / 'result_audit.json'
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
