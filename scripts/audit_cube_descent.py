#!/usr/bin/env python3
from pathlib import Path
from functools import lru_cache
import argparse
import hashlib
import json
import math
import subprocess

from gp_common import ROOT, resolve_gp

MODULI = [3, 4, 5, 7, 8, 9, 11, 13, 16, 17, 19, 23, 25, 27, 31, 37, 49]


@lru_cache(maxsize=None)
def factor_int(x):
    factors = {}
    p = 2
    while p * p <= x:
        while x % p == 0:
            factors[p] = factors.get(p, 0) + 1
            x //= p
        p = 3 if p == 2 else p + 2
    if x > 1:
        factors[x] = factors.get(x, 0) + 1
    return factors


def divisors(x):
    result = [1]
    for p, exponent in factor_int(x).items():
        result = [d * p ** e for d in result for e in range(exponent + 1)]
    return sorted(result)


def cube_free(x):
    return max(factor_int(x).values(), default=0) <= 2


def exact_cube(x):
    low, high = 1, x
    while low <= high:
        middle = (low + high) // 2
        value = middle ** 3
        if value == x:
            return middle
        if value < x:
            low = middle + 1
        else:
            high = middle - 1
    return None


def cases(n, delta, general=False):
    if n < 3 or (n % 2 == 0 and not general):
        return []
    result = []
    for g in divisors(3 * delta ** 2):
        if g % 2 == 0 and not general:
            continue
        ds = divisors(n * g ** 2)
        for a in ds:
            if not cube_free(a):
                continue
            for b in ds:
                if math.gcd(a, b) != 1 or not cube_free(b):
                    continue
                numerator = g ** 2 * a * b
                if numerator % n:
                    continue
                c = exact_cube(numerator // n)
                if c is not None:
                    result.append((g, a, b, c))
    return result


def coefficients(g, a, b, delta):
    if delta % 2 == 0:
        return g * a, 3 * delta // 2, 3 * delta ** 2 // 4, g * b
    return 2 * g * a, 3 * delta, 3 * delta ** 2, 4 * g * b


def local_reason(g, a, b, delta):
    A, offset, C, B = coefficients(g, a, b, delta)
    for prime in factor_int(B):
        if prime > 2 and C % prime and pow((-C) % prime, (prime - 1) // 2, prime) == prime - 1:
            return {'kind': 'odd_prime_nonresidue', 'prime': prime, 'constant': C}
    for modulus in MODULI:
        targets = {((A * r ** 3 + offset) ** 2 + C) % modulus for r in range(modulus)}
        cubes = {B * s ** 3 % modulus for s in range(modulus)}
        if targets.isdisjoint(cubes):
            return {'kind': 'empty_modular_condition', 'modulus': modulus,
                    'A': A, 'offset': offset, 'C': C, 'B': B}
    return None


def rank_reason(g, a, b, delta):
    if delta == 2 and g * b == 3 and (g * a) % 3 == 0:
        return {'kind': 'rank0_minus27', 'equation': 's^3=3*v^2+1',
                'transformation': 'X=3*s,Y=9*v', 'positive_boundary': 'v>0'}
    if delta == 5:
        A, offset, _, B = coefficients(g, a, b, delta)
        w = math.gcd(A, offset)
        if 75 % (w ** 2) == 0 and 75 // w ** 2 == 3 and B % (w ** 2) == 0 and B // w ** 2 == 12:
            return {'kind': 'rank0_minus432', 'equation': 'v^2+3=12*s^3',
                    'transformation': 'X=12*s,Y=12*v', 'positive_boundary': f'v>{offset // w}'}
        if w ** 2 % 75 == 0 and w ** 2 // 75 == 3 and B % 75 == 0 and B // 75 == 4:
            return {'kind': 'rank0_minus432', 'equation': '3*v^2+1=4*s^3',
                    'transformation': 'X=12*s,Y=36*v', 'positive_boundary': f'v>{offset // w}'}
    if delta == 8 and g * b == 3:
        return {'kind': 'rank0_minus432', 'equation': 's^3=3*v^2+16',
                'transformation': 'X=3*s,Y=9*v', 'positive_boundary': 'v>4 after any required r=3*t substitution'}
    return None


def witness_checks():
    rows = [
        (7, 17, 73, 38, 1, 7, 1, 2, 19),
        (19, 2, 3, 1, 1, 1, 19, 1, 1),
        (91, 5, 6, 1, 1, 1, 91, 1, 1),
        (117, 2, 5, 1, 3, 1, 13, 1, 1),
        (217, 8, 9, 1, 1, 1, 217, 1, 1),
        (7875, 5, 20, 1, 15, 1, 35, 1, 1),
    ]
    result = []
    for n, delta, p, q, g, a, b, r, s in rows:
        numerator = g ** 2 * a * b
        assert numerator % n == 0
        c = exact_cube(numerator // n)
        A, offset, C, B = coefficients(g, a, b, delta)
        U = A * r ** 3 + offset
        assert p == delta + g * a * r ** 3 and q == c * r * s
        assert p ** 3 - n * q ** 3 == delta ** 3
        assert U ** 2 + C == B * s ** 3
        assert local_reason(g, a, b, delta) is None
        result.append({'n': n, 'delta': delta, 'p': p, 'q': q,
                       'g': g, 'a': a, 'b': b, 'r': r, 's': s, 'U': U})
    return result


def main():
    parser = argparse.ArgumentParser(description='Independently audit all cube-RHS descent exclusions for n=896001')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--out', type=Path, default=ROOT / 'certificates' / 'cube_descent_896001.json')
    args = parser.parse_args()
    gp = resolve_gp(args.gp)
    result = subprocess.run([gp, '-q', str(ROOT / 'experiments' / 'mordell_d8.gp')],
                            cwd=ROOT, text=True, capture_output=True, timeout=300)
    assert result.returncode == 0, result.stderr
    rank_output = result.stdout
    assert 'ELL_RANK [0, 0, 0, []]' in rank_output
    assert 'ELL_TORSION [2, [2], [[3, 0]]]' in rank_output
    assert 'ELL432_RANK [0, 0, 0, []]' in rank_output
    assert 'ELL432_TORSION [3, [3], [[12, 36]]]' in rank_output
    n = 896001
    branches = {}
    unresolved = []
    for delta in (2, 5, 8):
        records = []
        for g, a, b, c in cases(n, delta):
            reason = rank_reason(g, a, b, delta) or local_reason(g, a, b, delta)
            record = {'g': g, 'a': a, 'b': b, 'c': c, 'elimination': reason}
            records.append(record)
            if reason is None:
                unresolved.append({'delta': delta, **record})
        branches[str(delta ** 3)] = {'delta': delta, 'case_count': len(records), 'cases': records}
    assert not unresolved, unresolved
    assert [branches[str(D)]['case_count'] for D in (8, 125, 512)] == [8, 40, 8]
    report = {
        'status': 'CUBE_DESCENT_PROOF_OK', 'n': n,
        'scope': 'Independent normalized proof for D=8,125,512; the full n certificate additionally requires all other D branches.',
        'source': 'scripts/audit_cube_descent.py',
        'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'branches': branches,
        'elliptic_output': rank_output,
        'actual_solution_reconstructions': witness_checks(),
        'unresolved': unresolved,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(f'CUBE_DESCENT_PROOF_OK n={n} cases={sum(item["case_count"] for item in branches.values())}')


if __name__ == '__main__':
    main()
