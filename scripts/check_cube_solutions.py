#!/usr/bin/env python3
"""Independently re-enumerate all cubic branches n = m^3 (2 <= m <= 228) and compare
against data/cube_witnesses_1_to_12000000.tsv (which also includes n = 1).
"""
from pathlib import Path
import argparse
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cube-exe', type=Path, default=ROOT / 'build/cube_scan')
    parser.add_argument('--mmax', type=int, default=228)
    args = parser.parse_args()
    assert args.cube_exe.is_file(), f'cube scanner not built: {args.cube_exe}'

    t0 = time.monotonic()
    proc = subprocess.run([str(args.cube_exe), str(args.mmax)], text=True,
                          capture_output=True, check=True)
    found = set()
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        fields = dict(item.split('=') for item in line.split())
        n, k, y = int(fields['n']), int(fields['k']), int(fields['y'])
        x = 2 * k + n - 1
        assert k >= 1 and y >= 1 and n * x * (x * x + n * n - 1) == 8 * y ** 3, (n, k, y)
        found.add((n, k, y))

    expected = set()
    for line in (ROOT / 'data/cube_witnesses_1_to_12000000.tsv').read_text().splitlines()[1:]:
        if line.strip():
            n, k, y = map(int, line.split('\t')[:3])
            if n > 1:
                expected.add((n, k, y))
    assert found == expected, f'cubic enumeration mismatch: only_scan={sorted(found - expected)[:5]} only_table={sorted(expected - found)[:5]}'
    print(f'CUBE_CHECK_OK m=2..{args.mmax} good_branches={len(found)} plus_n_1=1 total_cubic_good_n={len(found) + 1} seconds={time.monotonic() - t0:.3f}')


if __name__ == '__main__':
    main()
