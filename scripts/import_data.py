#!/usr/bin/env python3
from pathlib import Path
import argparse
import gzip

from gp_common import ROOT, verify_solutions


def rows_from_tsv(path):
    return [tuple(map(int, line.split('\t')[:3])) for line in path.read_text().splitlines()[1:] if line.strip()]


def write_tsv(path, rows):
    with path.open('w') as handle:
        handle.write('n\tk\ty\n')
        for n, k, y in rows:
            handle.write(f'{n}\t{k}\t{y}\n')


def main():
    parser = argparse.ArgumentParser(description='Import and independently check the original result files')
    parser.add_argument('--source-root', type=Path, default=ROOT.parent)
    args = parser.parse_args()
    source = args.source_root.resolve()
    data = ROOT / 'data'
    certificates = ROOT / 'certificates'
    data.mkdir(exist_ok=True)
    certificates.mkdir(exist_ok=True)
    good = rows_from_tsv(source / 'final_good.tsv')
    verify_solutions(good)
    assert len(good) == len({n for n, _, _ in good}) == 87
    write_tsv(data / 'good_witnesses.tsv', good)
    (data / 'good_n.txt').write_text(''.join(f'{n}\n' for n, _, _ in good))
    strict = rows_from_tsv(source / 'strict_solutions.tsv')
    verify_solutions(strict)
    assert len(strict) == 24 and len({n for n, _, _ in strict}) == 21
    write_tsv(data / 'noncube_solutions.tsv', strict)
    cube_lines = (source / 'cube_solutions.txt').read_text().splitlines()
    cubes = []
    for line in cube_lines:
        fields = dict(item.split('=') for item in line.split())
        assert {'m', 'n', 'k', 'y'} <= set(fields), line
        n, k, y = (int(fields[key]) for key in ('n', 'k', 'y'))
        assert int(fields['m']) ** 3 == n
        if 'x' in fields:
            assert int(fields['x']) == 2 * k + n - 1
        if 'a' in fields:
            assert int(fields['a']) == 2 * y // int(fields['m']) - int(fields['x'])
        cubes.append((n, k, y))
    verify_solutions(cubes)
    assert len(cubes) == 65
    (data / 'cube_solutions.txt').write_text('\n'.join(cube_lines) + '\n')
    assert set(cubes) == {row for row in good if row[0] in {m ** 3 for m in range(2, 101)}}
    gpu = sorted({tuple(map(int, line.split()[:3])) for line in (source / 'gpu_r100_all.tsv').read_text().splitlines()
                  if line.strip() and int(line.split()[0]) > 1})
    verify_solutions(gpu)
    assert all(k <= 100 * n for n, k, _ in gpu)
    write_tsv(data / 'gpu_r100_bounded.tsv', gpu)
    integral = sorted({tuple(map(int, line.split()[1:4])) for line in (source / 'integral_million.tsv').read_text().splitlines()
                       if line.startswith('SOLUTION ')})
    verify_solutions(integral)
    assert len(integral) == 88 and len({n for n, _, _ in integral}) == 85
    write_tsv(data / 'integral_million.tsv', integral)
    certified = {int(x) for x in (source / 'certified_n.txt').read_text().split()}
    assert certified == set(range(1, 1000001))
    with gzip.open(certificates / 'certified_n.txt.gz', 'wt') as handle:
        for n in sorted(certified):
            handle.write(f'{n}\n')
    print(f'IMPORT_OK good={len(good)} noncube_solutions={len(strict)} cube_n={len(cubes)} gpu_rows={len(gpu)} integral_rows={len(integral)}')


if __name__ == '__main__':
    main()
