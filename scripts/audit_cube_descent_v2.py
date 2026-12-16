#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import subprocess

from audit_cube_descent import cases, coefficients, exact_cube, local_reason
from audit_cube_descent_generic import curve_driver, parse_curves, torsion_survivor
from gp_common import ROOT, resolve_gp


def even_witnesses():
    rows = [
        (56, 2, 4, 1, 2, 1, 14, 1, 1),
        (98, 3, 5, 1, 1, 2, 49, 1, 1),
        (152, 4, 6, 1, 2, 1, 38, 1, 1),
        (208, 2, 6, 1, 4, 1, 13, 1, 1),
    ]
    result = []
    for n, delta, p, q, g, a, b, r, s in rows:
        c = exact_cube(g ** 2 * a * b // n)
        A, offset, C, B = coefficients(g, a, b, delta)
        U = A * r ** 3 + offset
        assert c == 1 and p == delta + g * a * r ** 3 and q == c * r * s
        assert p ** 3 - n * q ** 3 == delta ** 3 and U ** 2 + C == B * s ** 3
        assert local_reason(g, a, b, delta) is None
        result.append({'n': n, 'delta': delta, 'p': p, 'q': q,
                       'g': g, 'a': a, 'b': b, 'r': r, 's': s, 'U': U})
    return result


def main():
    parser = argparse.ArgumentParser(description='Audit the generalized even-g D=8 descent for n=896001')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--out', type=Path, default=ROOT / 'certificates' / 'cube_descent_896001_v2.json')
    args = parser.parse_args()
    n, delta = 896001, 2
    records = []
    constants = set()
    for g, a, b, c in cases(n, delta, general=True):
        reason = local_reason(g, a, b, delta)
        _, _, C, B = coefficients(g, a, b, delta)
        record = {'g': g, 'a': a, 'b': b, 'c': c,
                  'local_elimination': reason, 'K': B ** 2 * C}
        if reason is None and record['K'] <= 10 ** 12:
            constants.add(record['K'])
        records.append(record)
    assert len(records) == 40 and sum(record['g'] % 2 == 0 for record in records) == 32
    constants = sorted(constants)
    driver = ROOT / 'work' / 'descent_v2_curves.gp'
    driver.parent.mkdir(parents=True, exist_ok=True)
    driver.write_text(curve_driver(constants))
    result = subprocess.run([resolve_gp(args.gp), '-q', str(driver)], cwd=ROOT,
                            text=True, capture_output=True, timeout=300)
    (ROOT / 'work' / 'descent_v2_curves.txt').write_text(result.stdout)
    (ROOT / 'work' / 'descent_v2_curves.log').write_text(result.stderr)
    assert result.returncode == 0, result.stderr[-2000:]
    curves = parse_curves(result.stdout, constants)
    unresolved = []
    for record in records:
        if record['local_elimination'] is not None:
            continue
        K = record['K']
        if K > 10 ** 12 or curves[K]['rank'][0] != 0 or curves[K]['rank'][1] != 0:
            unresolved.append(record)
            continue
        survivor = torsion_survivor(n, delta, record['g'], record['a'], record['b'], record['c'], curves[K])
        if survivor is not None:
            unresolved.append({**record, 'survivor': survivor})
            continue
        record['rank_elimination'] = {'kind': 'rank0_torsion', 'K': K}
    assert not unresolved, unresolved[:5]
    report = {
        'status': 'CUBE_DESCENT_V2_D8_OK', 'n': n, 'delta': delta,
        'scope': 'D=8 for n=896001, including even g; not a full-n certificate.',
        'source': 'src/thue_crt_descent_v2.gp',
        'source_sha256': hashlib.sha256((ROOT / 'src' / 'thue_crt_descent_v2.gp').read_bytes()).hexdigest(),
        'case_count': len(records), 'even_g_case_count': sum(r['g'] % 2 == 0 for r in records),
        'cases': records, 'curves': {str(K): curves[K] for K in constants},
        'even_solution_reconstructions': even_witnesses(), 'unresolved': unresolved,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('CUBE_DESCENT_V2_D8_OK cases=40 even_g=32')


if __name__ == '__main__':
    main()
