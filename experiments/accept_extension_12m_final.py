#!/usr/bin/env python3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from checkpoint_append_candidate import load_append_checkpoint
from collect_supplementary_evidence import digest, inspect_source
from gp_common import verify_solutions
from verify_results import tsv_rows, validate_cube_proof

EXT_EVIDENCE = ROOT / 'work/extension_12m_evidence.json'
TEN_M_GOOD = ROOT / 'data/good_n.txt'
TEN_M_WITNESSES = ROOT / 'data/good_witnesses.tsv'


def load_ten_m_good():
    good = [int(x) for x in TEN_M_GOOD.read_text().split()]
    assert good == sorted(set(good)) and len(good) == 166 and 1 <= good[0] and good[-1] <= 10000000
    witnesses = tsv_rows(TEN_M_WITNESSES)
    assert {n for n, _, _ in witnesses} == set(good)
    verify_solutions(set(witnesses))
    return good, witnesses


def is_cube(n):
    r = round(n ** (1 / 3))
    for c in (r - 1, r, r + 1):
        if c > 0 and c ** 3 == n:
            return c
    return 0


def verify_index_row(row):
    n = row['n']
    assert row['log_present'], f'missing log for {n}'
    accepted, failed, sols = inspect_source(ROOT / row['source'], n, n)
    if failed or len(accepted) != 1 or accepted[0]['sha256'] != row['sha256'] or accepted[0]['log_sha256'] != row['log_sha256']:
        raise AssertionError(f'certificate mismatch for {n}: {row["source"]} {failed}')
    verify_solutions(sols)
    return sols


def main():
    parser = argparse.ArgumentParser(description='Final full-range acceptance of 10000001--12000000 and merged 1--12000000 good-n list')
    parser.add_argument('--final', action='store_true', help='Require complete 2,000,000-integer evidence and re-hash every source file')
    parser.add_argument('--dry-run', action='store_true', help='Sample-check certificates on an incomplete checkpoint without claiming range completion')
    parser.add_argument('--workers', type=int, default=64)
    parser.add_argument('--sample', type=int, default=500)
    args = parser.parse_args()
    assert args.final != args.dry_run, 'choose exactly one of --final or --dry-run'
    started = time.monotonic()

    ten_m_good, ten_m_witnesses = load_ten_m_good()
    cube_all = validate_cube_proof(cube_limit=12000000)
    cube_ext = [row for row in cube_all if 10000001 <= row[0] <= 12000000]
    cube_ext_by_n = {}
    for n, k, y in cube_ext:
        cube_ext_by_n.setdefault(n, []).append((n, k, y))

    live, certified, ext_solutions = load_append_checkpoint(EXT_EVIDENCE, check_source_files=False)
    assert live['start'] == 10000001 and live['limit'] == 12000000 and not live['conflicts']
    ext_witnesses = sorted(ext_solutions)
    assert all(10000001 <= n <= 12000000 for n, _, _ in ext_witnesses)
    ext_by_n = {}
    for n, k, y in ext_witnesses:
        ext_by_n.setdefault(n, []).append((n, k, y))

    if args.dry_run:
        assert not live['complete'], 'range is complete; use --final'
        rows = list(certified.values())
        rng = random.Random(12000000)
        sample = rng.sample(rows, min(args.sample, len(rows)))
        with ThreadPoolExecutor(max_workers=min(32, args.workers)) as pool:
            list(pool.map(verify_index_row, sample))
        out = ROOT / 'work/extension_12m_prefinal_dryrun.json'
        report = {
            'status': 'EXTENSION_12M_PREFINAL_DRYRUN_NOT_A_RANGE_CLASSIFICATION',
            'evidence_generation': live['generation'],
            'segment_count': len(live['segments']),
            'evidence_chain_sha256': live['evidence_chain_sha256'],
            'certified_n': live['certified_n'],
            'unresolved_count': live['unresolved_count'], 'contiguous_prefix': live['contiguous_prefix'],
            'sampled_certificates_verified': len(sample),
            'ten_m_good_n_count': len(ten_m_good),
            'extension_cube_good_n': sorted(cube_ext_by_n),
            'extension_noncube_solutions_in_index_so_far': [row for row in ext_witnesses if not is_cube(row[0])],
            'seconds': time.monotonic() - started,
            'whole_range_classification': False,
        }
        out.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))
        return

    from gp_common import parse_solutions

    assert live['complete'] and live['certified_n'] == 2000000 and live['unresolved_count'] == 0
    assert live['contiguous_prefix'] == 2000000
    all_rows = [certified[n] for n in range(10000001, 12000001)]
    selected_sources = {row['source'] for row in all_rows}
    assert len(selected_sources) == 2000000

    alt_candidates = live.get('invalid_or_incomplete_candidates', [])
    assert all(row.get('source') not in selected_sources for row in alt_candidates), (
        'an invalid/incomplete candidate is a selected certificate source')
    alt_sources = sorted({row['source'] for row in alt_candidates if row.get('source')})

    def scan_alt_solutions(source):
        path = ROOT / source
        if not path.is_file():
            return set()
        try:
            sols = parse_solutions(path.read_text(errors='replace'))
        except (ValueError, IndexError):
            return set()
        verify_solutions(sols)
        return sols

    revalidated_solutions = set()
    alt_solutions = set()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for offset in range(0, len(all_rows), 20000):
            for sols in pool.map(verify_index_row, all_rows[offset:offset + 20000]):
                revalidated_solutions |= sols
        for offset in range(0, len(alt_sources), 20000):
            for sols in pool.map(scan_alt_solutions, alt_sources[offset:offset + 20000]):
                alt_solutions |= sols
    assert revalidated_solutions == ext_solutions
    assert alt_solutions <= ext_solutions | set(cube_ext), (
        f'witnesses in non-selected files missing from verified set: {sorted(alt_solutions - ext_solutions - set(cube_ext))[:5]}')

    cube_ns_in_range = [m ** 3 for m in range(216, 229)]
    for n in cube_ns_in_range:
        cert_text = (ROOT / certified[n]['source']).read_text()
        assert f'SEARCH_OK {n} cube' in cert_text or n in ext_by_n, f'cube n={n} lacks cube-class or Thue certificate'
    for n, rows in ext_by_n.items():
        if is_cube(n):
            assert set(rows) <= set(cube_ext), f'cube witness mismatch for {n}'
    all_ext_witnesses = sorted(set(ext_witnesses) | set(cube_ext))
    ext_good_all = sorted({n for n, _, _ in all_ext_witnesses})
    noncube_ext = sorted({n for n, _, _ in all_ext_witnesses if not is_cube(n)})
    all_good = sorted(set(ten_m_good) | set(ext_good_all))
    all_witnesses = sorted(set(ten_m_witnesses) | set(all_ext_witnesses))
    verify_solutions(set(all_witnesses))

    good_path = ROOT / 'work/good_n_through_12m.txt'
    witnesses_path = ROOT / 'work/good_witnesses_through_12m.tsv'
    good_path.write_text(''.join(f'{n}\n' for n in all_good))
    witnesses_path.write_text('n\tk\ty\n' + ''.join(f'{n}\t{k}\t{y}\n' for n, k, y in all_witnesses))

    report = {
        'status': 'EXTENSION_12M_FULL_RANGE_AND_MERGED_1_TO_12M_ACCEPTED',
        'range': [10000001, 12000000], 'certified_n': len(all_rows),
        'evidence_generation': live['generation'],
        'segment_count': len(live['segments']),
        'evidence_chain_sha256': live['evidence_chain_sha256'],
        'all_2000000_source_files_rehashed_and_revalidated': True,
        'nonselected_incomplete_alternative_files_audited': len(alt_sources),
        'extension_cube_good_n': sorted(cube_ext_by_n),
        'extension_solution_rows': len(all_ext_witnesses),
        'extension_good_n': ext_good_all,
        'extension_noncube_good_n': noncube_ext,
        'known_good_n_1_to_12000000_count': len(all_good),
        'good_n_file': str(good_path.relative_to(ROOT)), 'good_n_file_sha256': digest(good_path),
        'witnesses_file': str(witnesses_path.relative_to(ROOT)), 'witnesses_file_sha256': digest(witnesses_path),
        'seconds': time.monotonic() - started,
        'whole_range_classification': True,
    }
    out = ROOT / 'work/extension_12m_final_acceptance.json'
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
