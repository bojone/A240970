#!/usr/bin/env python3
from pathlib import Path
import argparse
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def records():
    return json.loads((ROOT / 'certificates' / 'mordell_integral_tables.json').read_text())['curves']


def validate_mordell_integral_tables():
    pattern = re.compile(r'if\(K==(\d+),return\((\[\[.*?\]\])\)\);')
    empty_pattern = re.compile(r'if\(K==(\d+),return\(-1\)\);')
    solver_maps = []
    empty_maps = []
    for name in ['thue_crt_descent.gp', 'thue_crt_descent_integral.gp', 'thue_crt_inverted_descent.gp']:
        source = (ROOT / 'src' / name).read_text()
        solver_maps.append({int(k): ast.literal_eval(value) for k, value in pattern.findall(source)})
        empty_maps.append({int(k) for k in empty_pattern.findall(source)})
    checked = []
    for item in records():
        k = item['K']
        points = item['integral_points']
        assert len(points) == len({tuple(point) for point in points})
        for x, y in points:
            assert y * y == x ** 3 - k, (k, x, y)
        if points:
            assert all(point_map[k] == points for point_map in solver_maps), k
        else:
            assert all(k in empty_set for empty_set in empty_maps), k
        raw = ROOT / item['raw_output']
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == item['raw_sha256']
        text = raw.read_text()
        assert f"RANK {item['rank']}" in text and f"TORSION {item['torsion_order']}" in text
        saturation = next(line for line in text.splitlines() if line.startswith('SATURATION'))
        assert int(saturation.split()[1]) == item['saturation_index']
        assert len(item['saturated_basis']) == item['rank'] == len(item['input_points'])
        assert 'INTEGRAL_ENUMERATION_FINISHED' in text
        assert f"COUNT {len(points)} " in text
        checked.append({'K': k, 'rank': item['rank'], 'integral_points': len(points)})
    return {'status': 'MORDELL_INTEGRAL_TABLES_STATIC_OK', 'curves': checked}


def sage_check():
    import sage.rings.integer
    import sage.rings.polynomial.laurent_polynomial_ring
    from sage.rings.qqbar import _init_qqbar
    _init_qqbar()
    from sage.schemes.elliptic_curves.constructor import EllipticCurve
    from sage.rings.rational_field import QQ
    for item in records():
        k = item['K']
        curve = EllipticCurve([0, 0, 0, 0, -k])
        assert curve.rank() == item['rank']
        assert curve.torsion_order() == item['torsion_order']
        generators = [curve.point([QQ(x), QQ(y)]) for x, y in item['input_points']]
        basis, index, _ = curve.saturation(generators)
        assert index == item['saturation_index'] and len(basis) == item['rank']
        points = curve.integral_points(mw_base=basis, both_signs=True)
        actual = [[int(point[0]), int(point[1])] for point in points]
        assert actual == item['integral_points'], (k, actual)
        print(f'SAGE_INTEGRAL_TABLE_OK K={k} points={len(actual)}', flush=True)
    print('MORDELL_INTEGRAL_TABLES_SAGE_OK', flush=True)


def main():
    parser = argparse.ArgumentParser(description='Verify fixed Mordell-curve integral-point tables')
    parser.add_argument('--sage', action='store_true', help='Recompute rank, saturation, and all integral points with Sage')
    args = parser.parse_args()
    print(json.dumps(validate_mordell_integral_tables()), flush=True)
    if args.sage:
        sage_check()


if __name__ == '__main__':
    main()
