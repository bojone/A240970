#!/usr/bin/env python3
from pathlib import Path
import argparse
import json
import subprocess

from gp_common import ROOT, verify_solutions
from verify_results import independent_cube_scan
from audit_history import representative_witnesses


def read_tsv(path):
    return {tuple(map(int, line.split('\t')[:3])) for line in path.read_text().splitlines()[1:] if line.strip()}


def write_tsv(path, rows):
    with path.open('w') as handle:
        handle.write('n\tk\ty\n')
        for n, k, y in sorted(rows):
            handle.write(f'{n}\t{k}\t{y}\n')


def main():
    parser = argparse.ArgumentParser(description='Build the initial ten-million cubic-case data and verify it independently')
    parser.add_argument('--cxx', default='g++')
    args = parser.parse_args()
    build = ROOT / 'build'
    build.mkdir(exist_ok=True)
    subprocess.run([args.cxx, '-O2', '-std=c++17', '-fopenmp', str(ROOT / 'src' / 'cube_scan.cpp'), '-o', str(build / 'cube_scan')], check=True)
    raw = subprocess.run([str(build / 'cube_scan'), '215'], text=True, capture_output=True, check=True).stdout
    (ROOT / 'data' / 'cube_solutions.txt').write_text(raw)
    cubes = set()
    for line in raw.splitlines():
        fields = dict(item.split('=') for item in line.split())
        cubes.add(tuple(int(fields[key]) for key in ('n', 'k', 'y')))
    computed = independent_cube_scan()
    assert len(cubes) == 142 and cubes == set(computed)
    base = read_tsv(ROOT.parent / 'A240970' / 'data' / 'good_witnesses.tsv')
    strict = read_tsv(ROOT.parent / 'A240970' / 'data' / 'noncube_solutions.tsv')
    supplemental = {
        (1997568, 1108621, 283954536),
        (2249390, 2984768, 551564585),
    }
    assert len(base) == 87 and len(strict) == 24
    strict |= supplemental
    all_solutions = base | cubes | strict
    verify_solutions(all_solutions)
    witnesses = representative_witnesses(all_solutions)
    assert len(base | cubes) == 164
    assert len(strict) == 26 and len({n for n, _, _ in strict}) == 23
    assert len(witnesses) == 166
    write_tsv(ROOT / 'data' / 'good_witnesses.tsv', witnesses)
    write_tsv(ROOT / 'data' / 'noncube_solutions.tsv', strict)
    (ROOT / 'data' / 'good_n.txt').write_text(''.join(f'{n}\n' for n, _, _ in sorted(witnesses)))
    (ROOT / 'data' / 'integral_million.tsv').write_text((ROOT.parent / 'A240970' / 'data' / 'integral_million.tsv').read_text())
    (ROOT / 'data' / 'gpu_r100_bounded.tsv').write_text((ROOT.parent / 'A240970' / 'data' / 'gpu_r100_bounded.tsv').read_text())
    (ROOT / 'certificates' / 'initial_cube_audit.json').write_text(json.dumps({
        'status': 'CUBE_PROOF_215_OK', 'cube_n': len(cubes),
        'previous_cube_n': 65, 'new_cube_n': len(cubes) - 65,
        'initial_good_n': len(base | cubes), 'initial_noncube_n': 21,
        'supplemental_noncube_solutions': sorted(supplemental),
        'good_n': len(witnesses), 'noncube_n': len({n for n, _, _ in strict}),
        'noncube_solution_rows': len(strict),
        'independent_implementations': ['C++', 'Python'],
    }, indent=2, ensure_ascii=False) + '\n')
    print('INITIAL_DATA_VERIFIED cube_n=142 good_n=166 noncube_solutions=26')


if __name__ == '__main__':
    main()
