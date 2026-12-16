#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import subprocess

from audit_cube_descent import cases, coefficients, exact_cube, local_reason, witness_checks
from gp_common import ROOT, resolve_gp

DELTAS = (2, 4, 5, 8, 10, 20, 40)


def curve_driver(constants):
    header = '''points(E,T)={
  my(G=T[3],O=T[2]);
  if(T[1]==1,return([]));
  if(#G==1,return(vector(T[1],i,ellpow(E,G[1],i-1))));
  if(#G==2,return(vector(T[1],i,elladd(E,ellpow(E,G[1],(i-1)%O[1]),ellpow(E,G[2],(i-1)\\O[1])))));
  return(-1);
};
test(K)={
  my(E,R,T,P);
  E=ellinit([0,0,0,0,-K]);R=ellrank(E);T=elltors(E);P=points(E,T);
  print("CURVE ",K);print(R);print(T);print(P)
};
'''
    return header + ''.join(f'test({K});\n' for K in constants)


def parse_curves(text, constants):
    lines = text.splitlines()
    curves = {}
    index = 0
    for K in constants:
        assert lines[index] == f'CURVE {K}', (K, lines[index:index + 4])
        rank = json.loads(lines[index + 1])
        torsion = json.loads(lines[index + 2])
        points = json.loads(lines[index + 3])
        curves[K] = {'rank': rank, 'torsion': torsion, 'points': points}
        index += 4
    assert index == len(lines), lines[index:]
    return curves


def torsion_survivor(n, delta, g, a, b, c, curve):
    _, offset, _, B = coefficients(g, a, b, delta)
    for point in curve['points']:
        if not isinstance(point, list) or len(point) != 2:
            continue
        X, Y = point
        if not isinstance(X, int) or not isinstance(Y, int) or X % B or Y % B:
            continue
        s, U = X // B, Y // B
        numerator = U - offset
        A = coefficients(g, a, b, delta)[0]
        if s <= 0 or numerator <= 0 or numerator % A:
            continue
        r = exact_cube(numerator // A)
        if r is None:
            continue
        p, q = delta + g * a * r ** 3, c * r * s
        if p ** 3 - n * q ** 3 == delta ** 3:
            return {'r': r, 's': s, 'p': p, 'q': q}
    return None


def main():
    parser = argparse.ArgumentParser(description='Independently audit local and rank-zero torsion descent for n=896001')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--out', type=Path, default=ROOT / 'certificates' / 'cube_descent_896001_generic.json')
    args = parser.parse_args()
    n = 896001
    branches = {}
    curve_constants = set()
    for delta in DELTAS:
        records = []
        for g, a, b, c in cases(n, delta):
            reason = local_reason(g, a, b, delta)
            _, _, C, B = coefficients(g, a, b, delta)
            record = {'g': g, 'a': a, 'b': b, 'c': c,
                      'local_elimination': reason, 'K': B ** 2 * C}
            if reason is None and record['K'] <= 10 ** 12:
                curve_constants.add(record['K'])
            records.append(record)
        branches[delta] = records
    constants = sorted(curve_constants)
    driver = ROOT / 'work' / 'descent_generic_curves.gp'
    driver.parent.mkdir(parents=True, exist_ok=True)
    driver.write_text(curve_driver(constants))
    result = subprocess.run([resolve_gp(args.gp), '-q', str(driver)], cwd=ROOT,
                            text=True, capture_output=True, timeout=300)
    (ROOT / 'work' / 'descent_generic_curves.txt').write_text(result.stdout)
    (ROOT / 'work' / 'descent_generic_curves.log').write_text(result.stderr)
    assert result.returncode == 0, result.stderr[-2000:]
    curves = parse_curves(result.stdout, constants)
    unresolved = []
    for delta, records in branches.items():
        for record in records:
            if record['local_elimination'] is not None:
                continue
            K = record['K']
            if K > 10 ** 12:
                unresolved.append({'delta': delta, **record, 'reason': 'conservative curve-size fallback'})
                continue
            curve = curves[K]
            if curve['rank'][0] != 0 or curve['rank'][1] != 0:
                unresolved.append({'delta': delta, **record, 'reason': 'rank not proved zero'})
                continue
            survivor = torsion_survivor(n, delta, record['g'], record['a'], record['b'], record['c'], curve)
            if survivor is not None:
                unresolved.append({'delta': delta, **record, 'reason': 'torsion reconstructed', 'survivor': survivor})
                continue
            record['rank_elimination'] = {'kind': 'rank0_torsion', 'K': K}
    assert not unresolved, unresolved[:5]
    counts = {delta: len(records) for delta, records in branches.items()}
    assert counts == {2: 8, 4: 8, 5: 40, 8: 8, 10: 40, 20: 40, 40: 40}, counts
    report = {
        'status': 'CUBE_DESCENT_GENERIC_PROOF_OK', 'n': n,
        'scope': 'All cube-RHS D=delta^3 dividing n(n^2-1), delta=2,4,5,8,10,20,40; full n still needs every other D.',
        'source': 'src/thue_crt_descent.gp',
        'source_sha256': hashlib.sha256((ROOT / 'src' / 'thue_crt_descent.gp').read_bytes()).hexdigest(),
        'branches': {str(delta ** 3): {'delta': delta, 'case_count': len(records), 'cases': records}
                     for delta, records in branches.items()},
        'curves': {str(K): curves[K] for K in constants},
        'actual_solution_reconstructions': witness_checks(),
        'unresolved': unresolved,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(f'CUBE_DESCENT_GENERIC_PROOF_OK n={n} cases={sum(counts.values())} curves={len(constants)}')


if __name__ == '__main__':
    main()
