#!/usr/bin/env python3
from pathlib import Path
import argparse
import math
import os
import subprocess
from fractions import Fraction

from gp_common import ROOT, gp_environment, resolve_gp


def actual_cases(max_delta, include_even=False):
    cases = set()
    for n in range(3, 200, 1 if include_even else 2):
        for delta in range(1, max_delta + 1):
            for q in range(1, 21):
                if math.gcd(delta, q) != 1:
                    continue
                value = n * q ** 3 + delta ** 3
                approximate = round(value ** (1 / 3))
                for p in range(max(1, approximate - 2), approximate + 3):
                    if p ** 3 == value and math.gcd(p, q) == 1:
                        cases.add((n, delta, p, q))
    cases.add((7, 17, 73, 38))
    cases.add((7875, 5, 20, 1))
    cases.add((331, 10, 11, 1))
    cases.add((1261, 20, 21, 1))
    cases.add((4921, 40, 41, 1))
    cases.add((5167, 41, 42, 1))
    cases.add((7651, 50, 51, 1))
    cases.add((30301, 100, 101, 1))
    return sorted(cases)


def cube_free(n):
    x = n
    divisor = 2
    while divisor * divisor <= x:
        exponent = 0
        while x % divisor == 0:
            exponent += 1
            x //= divisor
        if exponent > 2:
            return False
        divisor = 3 if divisor == 2 else divisor + 2
    return True


def cube_kernel(x):
    kernel, root = 1, 1
    divisor = 2
    while divisor * divisor <= x:
        exponent = 0
        while x % divisor == 0:
            exponent += 1
            x //= divisor
        kernel *= divisor ** (exponent % 3)
        root *= divisor ** (exponent // 3)
        divisor = 3 if divisor == 2 else divisor + 2
    if x > 1:
        kernel *= x
    return kernel, root


def decompose(n, delta, p, q):
    f = p - delta
    h = p ** 2 + delta * p + delta ** 2
    g = math.gcd(f, h)
    a, r = cube_kernel(f // g)
    b, s = cube_kernel(h // g)
    c = Fraction(q, r * s)
    assert c ** 3 == Fraction(g ** 2 * a * b, n)
    assert p == delta + g * a * r ** 3 and q == c * r * s
    return g, a, b, c, r, s


def main():
    parser = argparse.ArgumentParser(description='Cross-check cube-RHS descent against actual small integer solutions')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--solver', default='thue_crt_descent.gp')
    parser.add_argument('--max-delta', type=int, default=40)
    parser.add_argument('--even', action='store_true')
    parser.add_argument('--out', type=Path, default=ROOT / 'work')
    parser.add_argument('--timeout', type=int, default=300)
    args = parser.parse_args()
    if not 1 <= args.max_delta <= 1000:
        parser.error('require 1 <= max-delta <= 1000')
    gp = resolve_gp(args.gp)
    cases = actual_cases(args.max_delta, include_even=args.even)
    records = [(n, delta, p, q, *decompose(n, delta, p, q)) for n, delta, p, q in cases]
    args.out.mkdir(parents=True, exist_ok=True)
    driver = args.out / 'descent_actual_cases.gp'
    commands = []
    integer_classes = 0
    for n, delta, _, _, g, a, b, c, _, _ in records:
        commands.append(f'print("ACTUAL {n} {delta} ",cube_descent_filter({n},{delta}));')
        if cube_free(n):
            assert c.denominator == 1, (n, delta, c)
            integer_classes += 1
            commands.append(
                f'print("ACTUAL_CLASS {n} {delta} {g} {a} {b} {c.numerator} "'
                f' "local=",cube_descent_local({g},{a},{b},{delta}),'
                f' " mordell=",cube_descent_mordell({n},{g},{a},{b},{c.numerator},{delta}));'
            )
    driver.write_text('\n'.join(commands) + '\n')
    env = gp_environment(1, 1, nlist='[]')
    result = subprocess.run([gp, '-q', str(ROOT / 'src' / args.solver), str(driver)],
                            env=env, cwd=ROOT, text=True, capture_output=True, timeout=args.timeout)
    (args.out / 'descent_actual_solutions.txt').write_text(result.stdout)
    (args.out / 'descent_actual_solutions.log').write_text(result.stderr)
    assert result.returncode == 0, result.stderr[-2000:]
    lines = [line for line in result.stdout.splitlines() if line.startswith('ACTUAL ')]
    class_lines = [line for line in result.stdout.splitlines() if line.startswith('ACTUAL_CLASS ')]
    assert len(lines) == len(cases) and len(class_lines) == integer_classes
    summaries = {}
    for line in result.stdout.splitlines():
        if line.startswith('CUBE_DESCENT n='):
            fields = dict(field.split('=', 1) for field in line.split()[1:3])
            summaries[int(fields['n']), int(fields['delta'])] = line
    class_index = 0
    for (n, delta, p, q, g, a, b, c, _, _), line in zip(records, lines):
        assert math.gcd(p, q) == 1
        assert p ** 3 - n * q ** 3 == delta ** 3
        assert line.startswith(f'ACTUAL {n} {delta} ') and int(line.split()[-1]) == 0, (n, delta, p, q, line)
        if cube_free(n):
            if n % 2 == 1 or 'v2' in args.solver:
                expected = f'[{g}, {a}, {b}, {c.numerator}]'
                assert expected in summaries[n, delta], (n, delta, expected, summaries.get((n, delta)))
            class_line = class_lines[class_index]
            prefix = f'ACTUAL_CLASS {n} {delta} {g} {a} {b} {c.numerator} '
            assert class_line.startswith(prefix) and class_line.endswith('local=0 mordell=0'), class_line
            class_index += 1
    c_gt1 = sum(c > 1 for *_, c, _, _ in records)
    noninteger_c = sum(c.denominator != 1 for *_, c, _, _ in records)
    assert c_gt1 >= 6
    if args.even:
        assert noninteger_c >= 1
    print(f'DESCENT_ACTUAL_SOLUTIONS_OK {len(cases)} integer_classes={integer_classes} c_gt1={c_gt1} noninteger_c={noninteger_c}')


if __name__ == '__main__':
    main()
