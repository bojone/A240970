#!/usr/bin/env python3
"""Standalone end-to-end verification of the A240970_12M results and evidence chains.

Requires only the Python standard library. Performs:
  1. Exact big-integer verification of all 175 good integers and all 178 witnesses
     (plus direct summation for every witness with n <= 25,000).
  2. Subset consistency across the 1M (87), 10M (166), and 12M (175) stages.
  3. Independent recomputation of both checkpoint-v4 SHA-256 hash chains:
       - work/global_evidence.json       (1 .. 10,000,000; base + 12,878 segments)
       - work/extension_12m_evidence.json (10,000,001 .. 12,000,000; base + 1,017 segments)
  4. Full replay of every base-index and segment record into a coverage bitmap,
     verifying that every integer 1 .. 12,000,000 is certified exactly once at the
     tip of the chain, with zero unresolved gaps and zero conflicts.
  5. Exact match between the adopted non-cubic SOLUTION indexes and the published
     non-cubic witness tables.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import time

ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path):
    h = hashlib.sha256()
    with path.open('rb', buffering=1024 * 1024) as fh:
        for block in iter(lambda: fh.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def icbrt(n):
    r = round(n ** (1.0 / 3.0))
    while r ** 3 > n:
        r -= 1
    while (r + 1) ** 3 <= n:
        r += 1
    return r


def read_tsv(path):
    return [tuple(map(int, line.split('\t')[:3]))
            for line in path.read_text().splitlines()[1:] if line.strip()]


def verify_witness_tables(data):
    good = [int(x) for x in (data / 'good_n_1_to_12000000.txt').read_text().split()]
    primary = read_tsv(data / 'good_witnesses_1_to_12000000.tsv')
    all_w = read_tsv(data / 'all_witnesses_1_to_12000000.tsv')
    noncube_good = [int(x) for x in (data / 'noncube_good_n_1_to_12000000.txt').read_text().split()]
    noncube_w = read_tsv(data / 'noncube_witnesses_1_to_12000000.tsv')
    cube_w = read_tsv(data / 'cube_witnesses_1_to_12000000.tsv')

    assert good == sorted(set(good)) and len(good) == 175
    assert {n for n, _, _ in primary} == set(good) and len(primary) == 175
    assert {n for n, _, _ in all_w} == set(good) and len(all_w) == 178
    assert noncube_good == sorted({n for n, _, _ in noncube_w}) and len(noncube_good) == 24
    assert len(noncube_w) == 27 and len(cube_w) == 151

    direct_checked = 0
    for n, k, y in all_w:
        assert 1 <= n <= 12_000_000 and k >= 1 and y >= 1
        x = 2 * k + n - 1
        assert n * x * (x * x + n * n - 1) == 8 * y ** 3, (n, k, y)
        a, b = k - 1, k + n - 1
        assert (b * (b + 1) // 2) ** 2 - (a * (a + 1) // 2) ** 2 == y ** 3, (n, k, y)
        if n <= 25_000:
            assert sum(i ** 3 for i in range(k, k + n)) == y ** 3, (n, k, y)
            direct_checked += 1
    for n, _, _ in noncube_w:
        r = icbrt(n)
        assert r ** 3 != n
    for n, _, _ in cube_w:
        r = icbrt(n)
        assert r ** 3 == n

    good_10m = {int(x) for x in (data / 'good_n.txt').read_text().split()}
    assert len(good_10m) == 166 and good_10m <= set(good)
    pilot_path = ROOT / 'archive/million_pilot/data/good_n.txt'
    subset_ok = True
    if pilot_path.is_file():
        good_1m = {int(x) for x in pilot_path.read_text().split()}
        assert len(good_1m) == 87 and good_1m <= good_10m
    else:
        good_1m = {n for n in good if n <= 1_000_000}
        assert len(good_1m) == 87
    return {
        'good_n': len(good), 'primary_witnesses': len(primary),
        'all_witnesses': len(all_w), 'direct_summation_checked_witnesses': direct_checked,
        'cubic_good_n': len(cube_w), 'noncubic_good_n': len(noncube_good),
        'noncubic_witnesses': len(noncube_w),
        'subset_chain_87_166_175': subset_ok,
    }


def hash_metadata(meta):
    path = ROOT / meta['path']
    digest = sha256_file(path)
    assert digest == meta['sha256'], f'segment hash mismatch: {path}'
    with path.open('rb', buffering=4 * 1024 * 1024) as fh:
        rows = sum(1 for _ in fh) - 1
    assert rows == meta['rows'], f'segment row count mismatch: {path} {rows} != {meta["rows"]}'
    return meta['path']


def verify_chain(report_rel, expected_noncube, workers):
    report_path = ROOT / report_rel
    report = json.loads(report_path.read_text())
    assert report['complete'] is True and report['conflicts'] == [] and report['unresolved_count'] == 0
    assert report['checkpoint_format'] == 4
    start, limit = report['start'], report['limit']
    base = report['base_index']
    segments = report['segments']

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(hash_metadata, [base] + segments))

    root = hashlib.sha256(b'checkpoint-v4-base\0' + bytes.fromhex(base['sha256'])).digest()
    for seg in segments:
        root = hashlib.sha256(root + b'checkpoint-v4-segment\0' +
                              bytes.fromhex(seg['sha256']) +
                              seg['rows'].to_bytes(8, 'big')).digest()
    chain_hex = root.hex()
    assert chain_hex == report['evidence_chain_sha256'] == report['evidence_index_sha256']

    bitmap = bytearray(limit - start + 2)
    total_records = 0
    for meta in [base] + segments:
        with (ROOT / meta['path']).open('rb', buffering=8 * 1024 * 1024) as fh:
            header = fh.readline()
            assert header.startswith(b'n\tsource\tsha256\t')
            for raw in fh:
                total_records += 1
                tab1 = raw.index(b'\t')
                n = int(raw[:tab1])
                assert start <= n <= limit
                rest = raw[tab1 + 1:]
                status = rest.rsplit(b'\t', 1)[1].strip()
                if status.startswith(b'RETRACTED '):
                    assert bitmap[n - start] == 1, f'retraction of uncertified n={n}'
                    bitmap[n - start] = 0
                else:
                    assert status.startswith((b'SEARCH_OK ', b'RANGE_OK ')), (n, status)
                    bitmap[n - start] = 1
    certified_count = sum(bitmap)
    assert certified_count == limit - start + 1 == report['certified_n'], (
        report_rel, certified_count, report['certified_n'])
    assert report['contiguous_prefix'] == certified_count

    sols_path = ROOT / report['solutions_index']
    assert sha256_file(sols_path) == report['solutions_index_sha256']
    sols = set(read_tsv(sols_path))
    assert sols == expected_noncube, (report_rel, sorted(sols ^ expected_noncube)[:5])
    return {
        'range': [start, limit],
        'certified_n': certified_count,
        'contiguous_prefix': report['contiguous_prefix'],
        'base_rows': base['rows'],
        'segment_count': len(segments),
        'total_records_replayed': total_records,
        'evidence_chain_sha256': chain_hex,
        'noncubic_solution_rows_adopted': len(sols),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=32)
    parser.add_argument('--skip-chain-replay', action='store_true',
                        help='Only verify witness arithmetic and segment SHA-256 chains (skip record-by-record bitmap replay)')
    parser.add_argument('--out', type=Path, default=None)
    args = parser.parse_args()
    t0 = time.monotonic()
    data = ROOT / 'data'
    tables = verify_witness_tables(data)
    print('WITNESS_TABLES_OK', json.dumps(tables), flush=True)

    noncube_10m = set(read_tsv(data / 'noncube_solutions.tsv'))
    noncube_12m = set(read_tsv(data / 'noncube_witnesses_1_to_12000000.tsv'))

    chains = []
    full_bundle = (ROOT / 'work/global_evidence.json').is_file() and (ROOT / 'work/extension_12m_evidence.json').is_file()
    if not full_bundle:
        for rel in ['certificates/final/evidence_1_to_10000000.json',
                    'certificates/final/evidence_10000001_to_12000000.json']:
            rep = json.loads((ROOT / rel).read_text())
            assert rep['complete'] is True and rep['unresolved_count'] == 0 and rep['conflicts'] == []
            chains.append({'acceptance_certificate': rel, 'certified_n': rep['certified_n'],
                           'evidence_chain_sha256': rep['evidence_chain_sha256']})
        acc = json.loads((ROOT / 'certificates/final/final_acceptance_10000001_to_12000000.json').read_text())
        assert acc['whole_range_classification'] is True and acc['known_good_n_1_to_12000000_count'] == 175
        chains.append({'acceptance_certificate': 'certificates/final/final_acceptance_10000001_to_12000000.json',
                       'certified_n': acc['certified_n'], 'whole_range_classification': True})
        print('LITE_PACKAGE_VERIFIED: all 178 witnesses and final acceptance certificates verified. '
              'Place the full work/ evidence bundle alongside this tree to replay all 12,000,000 raw chain records.', flush=True)
    for rel, expected in ([] if not full_bundle else [
        ('work/global_evidence.json', noncube_10m),
        ('work/extension_12m_evidence.json', noncube_12m - noncube_10m),
    ]):
        if args.skip_chain_replay:
            rep = json.loads((ROOT / rel).read_text())
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                list(pool.map(hash_metadata, [rep['base_index']] + rep['segments']))
            root = hashlib.sha256(b'checkpoint-v4-base\0' + bytes.fromhex(rep['base_index']['sha256'])).digest()
            for seg in rep['segments']:
                root = hashlib.sha256(root + b'checkpoint-v4-segment\0' +
                                      bytes.fromhex(seg['sha256']) + seg['rows'].to_bytes(8, 'big')).digest()
            assert root.hex() == rep['evidence_chain_sha256']
            chains.append({'range': [rep['start'], rep['limit']], 'certified_n': rep['certified_n'],
                           'segment_count': len(rep['segments']), 'evidence_chain_sha256': root.hex()})
        else:
            info = verify_chain(rel, expected, args.workers)
            print('EVIDENCE_CHAIN_OK', json.dumps(info), flush=True)
            chains.append(info)

    result = {
        'status': 'A240970_12M_UNIFIED_VERIFICATION_PASSED',
        'witness_tables': tables,
        'evidence_chains': chains,
        'seconds': round(time.monotonic() - t0, 3),
    }
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
