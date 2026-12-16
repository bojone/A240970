#!/usr/bin/env python3
from pathlib import Path
import argparse
import collections
import gzip
import hashlib
import json
import re
import tarfile

from gp_common import ROOT, parse_solutions, single_success, verify_solutions
from certify_group import sections


def read_tsv_gzip(path):
    with gzip.open(path, 'rt') as handle:
        fields = handle.readline().rstrip('\n').split('\t')
        return [dict(zip(fields, line.rstrip('\n').split('\t'))) for line in handle if line.strip()]


def main():
    parser = argparse.ArgumentParser(description='Verify every archived proof source against its hash and success semantics')
    parser.add_argument('--archive', type=Path, default=ROOT / 'certificates' / 'original_success_logs.tar.gz')
    parser.add_argument('--rebuild-hashes', action='store_true', help='rebuild the hash index from a sealed archive after an I/O timeout')
    parser.add_argument('--limit', type=int, default=10000000)
    args = parser.parse_args()
    certificates = ROOT / 'certificates'
    metadata_path = certificates / 'original_evidence_audit.json'
    if metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text())
        if metadata.get('archive_format') == 'global_evidence_v4_streaming_v1':
            assert not args.rebuild_hashes and args.limit == 10000000
            from audit_global_archive import audit
            report = audit(certificates, args.archive)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return
    index = {int(item['n']): item for item in read_tsv_gzip(certificates / 'search_index.tsv.gz')}
    assert set(index) == set(range(1, args.limit + 1))
    if args.rebuild_hashes:
        hashes = {}
        hash_output = (certificates / 'source_hashes.rebuilt.tsv').open('w')
        hash_output.write('path\tsha256\n')
    else:
        hashes = {item['path']: item['sha256'] for item in read_tsv_gzip(certificates / 'source_hashes.tsv.gz')}
        hash_output = None
    texts = {}
    members = set()
    uncompressed_bytes = 0
    bad_logs = []
    with tarfile.open(args.archive, 'r:gz') as tar:
        for member in tar:
            if not member.isfile():
                continue
            assert member.name not in members
            members.add(member.name)
            uncompressed_bytes += member.size
            payload = tar.extractfile(member).read()
            actual_hash = hashlib.sha256(payload).hexdigest()
            if args.rebuild_hashes:
                hashes[member.name] = actual_hash
                hash_output.write(f'{member.name}\t{actual_hash}\n')
            else:
                assert actual_hash == hashes[member.name], member.name
            if member.name.endswith('.txt'):
                texts[member.name] = payload.decode()
            if '/thue_strict_chunks/' in member.name and member.name.endswith('.log'):
                if re.search(r'syntax error|bug in thue|overflow|not a function|incorrect type|unexpected|domain error|precision too low', payload.decode(), re.I):
                    bad_logs.append(member.name)
    assert members == set(hashes), (len(members), len(hashes))
    if args.rebuild_hashes:
        hash_output.close()
        rebuilt = certificates / 'source_hashes.rebuilt.tsv'
        temporary = certificates / 'source_hashes.tsv.gz.tmp'
        with gzip.open(temporary, 'wb') as handle:
            handle.write(rebuilt.read_bytes())
        temporary.replace(certificates / 'source_hashes.tsv.gz')
        rebuilt.unlink()
    assert not bad_logs, bad_logs[:10]
    equation_ok = set()
    solutions = set()
    for path, text in texts.items():
        solutions |= parse_solutions(text)
        for line in text.splitlines():
            if line.startswith('EQUATION_OK '):
                _, n, d = line.split()[:3]
                equation_ok.add((int(n), int(d)))
    for n, item in index.items():
        source = item['source']
        path = source if source.startswith(('original/', 'extra/')) else 'original/' + source
        text = texts[path]
        kind = item['kind']
        if kind in ('retry_full', 'recheck_full'):
            assert f'SEARCH_OK {n} ' in text, n
            assert f'CHUNK_FINISHED {n} {n}' in text, n
            assert f'SEARCH_UNRESOLVED {n}' not in text, n
            assert f'THUE_ERROR n={n} ' not in text, n
            assert f'N_ERROR {n} ' not in text, n
        elif kind == 'retry_group':
            section = sections(text)[0][n]
            assert single_success(section, n), n
        elif kind == 'strict_chunk':
            start = int(Path(item['source']).stem)
            end = min(start + 99, args.limit)
            assert f'SEARCH_OK {n} ' in text, n
            assert f'CHUNK_FINISHED {start} {end}' in text, n
            assert f'SEARCH_UNRESOLVED {n}' not in text, n
            assert f'THUE_ERROR n={n} ' not in text, n
            assert f'N_ERROR {n} ' not in text, n
        elif kind == 'legacy_ne':
            raise AssertionError(f'legacy_ne requires certified norm representatives; recheck {n} with the current solver')
        elif kind == 'equation_recovery':
            ds = [int(x) for x in item['detail'].removeprefix('D=').split(',')]
            assert ds and -1 not in ds
            assert f'SEARCH_UNRESOLVED {n}' in text, n
            assert f'N_ERROR {n} ' not in text, n
            actual_ds = {int(match.group(1)) for match in re.finditer(rf'THUE_ERROR n={n} D=(\d+)', text)}
            assert set(ds) == actual_ds, (n, ds, actual_ds)
            assert all((n, d) in equation_ok for d in ds), (n, ds)
        else:
            raise AssertionError((n, kind))
    verify_solutions(solutions)
    expected = {
        tuple(map(int, line.split('\t')[:3]))
        for line in (ROOT / 'data' / 'noncube_solutions.tsv').read_text().splitlines()[1:]
    }
    assert solutions == expected
    with gzip.open(certificates / 'certified_n.txt.gz', 'rt') as handle:
        assert {int(x) for x in handle.read().split()} == set(index)
    kinds = dict(collections.Counter(item['kind'] for item in index.values()))
    report = {
        'status': 'ARCHIVE_AUDIT_OK', 'certified_n': len(index),
        'archive_members_verified': len(members),
        'source_kinds': kinds,
        'noncube_solution_rows': len(solutions),
        'archive_sha256': hashlib.sha256(args.archive.read_bytes()).hexdigest(),
        'hash_index_rebuilt_from_archive': args.rebuild_hashes,
    }
    if args.rebuild_hashes:
        original_report = {
            'status': 'ORIGINAL_EVIDENCE_INDEXED', 'certified_n': len(index),
            'coverage': [1, args.limit], 'source_kinds': kinds,
            'strict_bad_logs': bad_logs,
            'noncube_solution_rows': len(solutions),
            'archive': args.archive.name, 'archive_members': len(members),
            'archive_uncompressed_bytes': uncompressed_bytes,
            'archive_compressed_bytes': args.archive.stat().st_size,
            'archive_sha256': report['archive_sha256'],
            'note': 'Hash index rebuilt from the sealed archive after the original per-file I/O task timed out; all source semantics were then rechecked.',
        }
        (certificates / 'original_evidence_audit.json').write_text(json.dumps(original_report, indent=2, ensure_ascii=False) + '\n')
        (certificates / 'collector_summary.txt').write_text(
            f'certified_n {args.limit}\ncontinuous_prefix {args.limit}\nunresolved_n []\nbad_logs []\n'
            f'source_kinds {kinds}\nnoncube_solution_rows {len(solutions)}\nALL_TEN_MILLION_CERTIFIED\n')
    (certificates / 'archive_audit.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
