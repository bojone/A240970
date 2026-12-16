#!/usr/bin/env python3
"""Re-prove key integers from scratch with the bundled final PARI/GP solver (v11_hiprec).

Uses the exact production CRT/certification parameters from experiments/run_cuberoot_reproof.py.
Requires PARI/GP 2.19.0 (GMP kernel) and the compiled C helper libraries under build/.
Set GP_BIN to override the PARI/GP binary path (default: ../pari-2.19.0-gmp/Olinux-x86_64/gp-sta,
falling back to 'gp' on PATH).

Example:
  python3 scripts/reprove_showcase.py --workers 4 --out work/reprove_showcase
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
SOL_RE = re.compile(r'^SOLUTION\s+(\d+)\s+(\d+)\s+(\d+)\b', re.M)
OK_RE = re.compile(r'^SEARCH_OK\s+(\d+)\b[^\n]*', re.M)

DEFAULT_N = [3, 4, 20, 1849, 351231, 1997568, 2249390, 11476977, 11859210, 11995719]


def find_gp():
    env = os.environ.get('GP_BIN')
    if env and Path(env).is_file():
        return env
    for base in list(ROOT.parents)[:4]:
        bundled = (base / 'pari-2.19.0-gmp/Olinux-x86_64/gp-sta').resolve()
        if bundled.is_file():
            return str(bundled)
    which = shutil.which('gp-sta') or shutil.which('gp')
    if which:
        return which
    raise SystemExit('PARI/GP binary not found; set GP_BIN=/path/to/gp-sta')


LIB_ENV_VARS = {
    'pari_unit_certify_parallel': 'UNITCERTLIB',
    'pari_unit_certify_compact_parallel': 'UNITCERTCOMPACTLIB',
    'pari_unit_certify_compact_v3': 'UNITCERTV3LIB',
    'pari_unit_certify_compact_v4': 'UNITCERTV4LIB',
    'pari_unit_certify_compact_v5': 'UNITCERTV5LIB',
    'pari_cubic_class_certify_parallel': 'CLASSCERTLIB',
    'pari_cubic_class_certify_bigfb_fastlll': 'CLASSCERTBIGFBLIB',
    'pari_cubic_class_certify_purecubic_v2': 'CLASSCERTPUREV2LIB',
    'pari_cubic_class_certify_purecubic_v5': 'CLASSCERTPUREV5LIB',
    'pari_cubic_class_certify_purecubic_v6': 'CLASSCERTPUREV6LIB',
    'pari_thue_purecubic_safe': 'THUESAFELIB',
}


def reprove_one(n, gp, solver, out_dir, timeout):
    env = dict(os.environ)
    manifest_path = ROOT / 'build/extensions_env.json'
    if manifest_path.is_file():
        for lib, rel in json.loads(manifest_path.read_text()).items():
            var = LIB_ENV_VARS.get(lib)
            if var and var not in env and (ROOT / rel).is_file():
                env[var] = './' + rel
    env.update({
        'NMIN': str(n), 'NMAX': str(n), 'NLIST': '0',
        'NESELECT': '1', 'COUNTONLY': '0', 'NUMSPLIT': '32', 'SPLITLIM': '10000',
        'PROFILE': '1', 'DLIST': '0', 'CUBELIMIT': '12000000', 'DESCENTTRACE': '0',
        'NOINVERT': '1', 'NOINVERTEDCUBEDESCENT': '1',
        'DESCENTBIGRANK': '2', 'DESCENTPAIRS': '2000000', 'DESCENTCASES': '100000',
        'UNITCERTWORKERS': '4', 'CLASSCERTWORKERS': '4',
    })
    t0 = time.monotonic()
    proc = subprocess.run([gp, '-q', '-s', '512000000', str(solver)],
                          cwd=ROOT, env=env, text=True, capture_output=True,
                          timeout=timeout, check=False)
    elapsed = time.monotonic() - t0
    (out_dir / f'{n}_proof.txt').write_text(proc.stdout)
    (out_dir / f'{n}_stderr.log').write_text(proc.stderr)
    ok = OK_RE.search(proc.stdout)
    sols = sorted({(int(m.group(1)), int(m.group(2)), int(m.group(3))) for m in SOL_RE.finditer(proc.stdout)})
    return {
        'n': n, 'returncode': proc.returncode,
        'status_line': ok.group(0) if ok else None,
        'solutions': sols, 'seconds': round(elapsed, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--n', type=int, nargs='*', default=DEFAULT_N)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=1800)
    parser.add_argument('--out', type=Path, default=ROOT / 'work/reprove_showcase')
    args = parser.parse_args()
    gp = find_gp()
    solver = ROOT / 'experiments/thue_compact_filtered_direct_v11_hiprec.gp'
    assert solver.is_file()
    args.out.mkdir(parents=True, exist_ok=True)

    expected = {}
    for line in (ROOT / 'data/all_witnesses_1_to_12000000.tsv').read_text().splitlines()[1:]:
        if line.strip():
            n, k, y = map(int, line.split('\t')[:3])
            expected.setdefault(n, set()).add((n, k, y))

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda n: reprove_one(n, gp, solver, args.out, args.timeout), args.n))
    elapsed = time.monotonic() - t0

    for item in results:
        n = item['n']
        assert item['returncode'] == 0 and item['status_line'], f'proof failed for n={n}'
        found = {tuple(s) for s in item['solutions']}
        for sn, k, y in found:
            x = 2 * k + n - 1
            assert n * x * (x * x + n * n - 1) == 8 * y ** 3
        assert found == expected.get(n, set()), f'solution mismatch for n={n}: {found} vs {expected.get(n, set())}'
        print(f"REPROVED n={n} seconds={item['seconds']} solutions={item['solutions']}", flush=True)

    report = {
        'status': 'SHOWCASE_FRESH_REPROOF_PASSED',
        'gp_binary': gp,
        'solver': str(solver.relative_to(ROOT)),
        'results': results,
        'wall_seconds': round(elapsed, 3),
    }
    (args.out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print('SHOWCASE_FRESH_REPROOF_PASSED wall_seconds=', round(elapsed, 3), flush=True)


if __name__ == '__main__':
    main()
