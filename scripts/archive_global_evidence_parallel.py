#!/usr/bin/env python3
from pathlib import Path
import argparse
import gzip
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import hashlib
import io
import json
import os
import sys
import tarfile

from gp_common import ROOT, verify_solutions
sys.path.insert(0, str(ROOT / 'experiments'))
from audit_final_source_hashes import adopted_records
from collect_supplementary_evidence import inspect_source


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def read_payload(row, start, limit):
    source = ROOT / row['source']
    accepted, failed, witnesses = inspect_source(source, start, limit)
    normalized = dict(row)
    normalized['log_present'] = normalized['log_present'] is True or normalized['log_present'] == 'True'
    if normalized['log_sha256'] == 'None':
        normalized['log_sha256'] = None
    assert normalized in accepted and not failed, row
    assert all(solution_n == normalized['n'] for solution_n, _, _ in witnesses)
    payloads = {source: source.read_bytes()}
    assert hashlib.sha256(payloads[source]).hexdigest() == row['sha256']
    if normalized['log_present']:
        log = source.with_suffix('.log')
        payloads[log] = log.read_bytes()
        assert hashlib.sha256(payloads[log]).hexdigest() == row['log_sha256']
    return row, payloads, witnesses, normalized['log_present']


def checked_configuration(report, source_audit, complete):
    assert report['start'] == 1 and report['limit'] == 10000000
    assert report['checkpoint_format'] == 4 and report['conflicts'] == []
    if complete:
        assert report['complete'] and report['whole_range_classification']
        audit_bytes = source_audit.read_bytes()
        audit = json.loads(audit_bytes)
        assert audit['status'] == 'GLOBAL_EVIDENCE_COMPLETE_SOURCE_AUDIT'
        assert audit['complete'] and audit['whole_range_classification']
        assert audit['checkpoint_generation'] == report['generation']
        assert audit['source_records_rechecked'] == 10000000
        assert audit['checkpoint_unchanged_at_chain_validation']
        assert audit['checkpoint_unchanged_at_completion']
        assert audit['checkpoint_sha256'] == digest(ROOT / audit['checkpoint'])
        return audit, hashlib.sha256(audit_bytes).hexdigest()
    return None, None


def main():
    parser = argparse.ArgumentParser(description='Archive the adopted global-evidence chain with a streaming, verifiable index')
    parser.add_argument('--checkpoint', type=Path, default=ROOT / 'work/global_evidence.json')
    parser.add_argument('--source-audit', type=Path, default=ROOT / 'work/global_evidence_complete_source_audit.json')
    parser.add_argument('--out', type=Path, default=ROOT / 'certificates')
    parser.add_argument('--max-records', type=int)
    parser.add_argument('--allow-incomplete', action='store_true')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--batch-size', type=int, default=256)
    args = parser.parse_args()
    complete = not args.allow_incomplete
    if args.max_records is not None and (not args.allow_incomplete or args.max_records < 1):
        parser.error('--max-records requires --allow-incomplete and a positive count')
    if args.workers < 1 or args.batch_size < 1:
        parser.error('workers and batch size must be positive')
    checkpoint = args.checkpoint.resolve()
    source_audit = args.source_audit.resolve()
    out = args.out.resolve()
    checkpoint.relative_to(ROOT)
    out.relative_to(ROOT)
    original_bytes = checkpoint.read_bytes()
    report = json.loads(original_bytes)
    audit, audit_sha256 = checked_configuration(report, source_audit, complete)
    if args.max_records is None and not complete:
        parser.error('an incomplete archive requires an explicit --max-records')
    names = ['original_success_logs.tar.gz', 'search_index.tsv.gz', 'source_hashes.tsv.gz',
             'certified_n.txt.gz', 'legacy_ne_index.tsv.gz', 'recheck_n.txt',
             'original_evidence_audit.json', 'collector_summary.txt']
    assert not any((out / name).exists() for name in names), 'refusing to overwrite an existing archive'
    out.mkdir(parents=True, exist_ok=True)
    temporary = {name: out / (name + '.tmp') for name in names}
    archive_path = out / names[0]
    coverage = bytearray(report['limit'] - report['start'] + 1)
    solutions = set()
    seen_sources = set()
    count = members = uncompressed_bytes = 0
    try:
        with gzip.GzipFile(filename='', mode='wb', fileobj=temporary[names[0]].open('wb'), mtime=0) as compressed, \
                tarfile.open(fileobj=compressed, mode='w', format=tarfile.PAX_FORMAT) as tar, \
                gzip.open(temporary[names[1]], 'wt') as index, \
                gzip.open(temporary[names[2]], 'wt') as hashes, \
                ThreadPoolExecutor(max_workers=args.workers) as pool:
            index.write('n\tkind\tsource\tdetail\n')
            hashes.write('path\tsha256\n')
            records = adopted_records(report)
            if args.max_records is not None:
                records = islice(records, args.max_records)
            batches = iter(lambda: list(islice(records, args.batch_size)), [])
            for batch in batches:
                for row, payloads, witnesses, log_present in pool.map(
                        lambda item: read_payload(item, report['start'], report['limit']), batch):
                    n = int(row['n'])
                    assert report['start'] <= n <= report['limit']
                    source = ROOT / row['source']
                    assert not coverage[n - report['start']], f'duplicate adopted n: {n}'
                    coverage[n - report['start']] = 1
                    count += 1
                    solutions.update(witnesses)
                    label = 'original/' + row['source']
                    assert label not in seen_sources, f'duplicate proof source: {label}'
                    seen_sources.add(label)
                    index.write(f"{n}\tglobal_full\t{label}\t{row['status']}\n")
                    for path, expected_hash in [(source, row['sha256'])] + (
                            [(source.with_suffix('.log'), row['log_sha256'])] if log_present else []):
                        payload = payloads[path]
                        assert hashlib.sha256(payload).hexdigest() == expected_hash
                        member_label = label if path == source else label[:-4] + '.log'
                        info = tarfile.TarInfo(member_label)
                        info.size = len(payload)
                        info.mode = 0o444
                        info.mtime = info.uid = info.gid = 0
                        info.uname = info.gname = ''
                        tar.addfile(info, __import__('io').BytesIO(payload))
                        members += 1
                        uncompressed_bytes += len(payload)
                        hashes.write(f'{member_label}\t{expected_hash}\n')
                    if count % 4096 == 0:
                        print(json.dumps({'archived_proof_records': count}), flush=True)
        assert checkpoint.read_bytes() == original_bytes, 'checkpoint changed during archival'
        assert count == (args.max_records if args.max_records is not None else report['certified_n'])
        if complete:
            assert all(coverage) and count == report['limit'] - report['start'] + 1
            assert audit['adopted_noncube_solution_rows_in_selection'] == len(solutions)
        verify_solutions(solutions)
        with gzip.open(temporary[names[3]], 'wt') as handle:
            if complete:
                for n in range(report['start'], report['limit'] + 1):
                    handle.write(f'{n}\n')
            else:
                for n, present in enumerate(coverage, report['start']):
                    if present:
                        handle.write(f'{n}\n')
        with gzip.open(temporary[names[4]], 'wt') as handle:
            handle.write('n\tD\n')
        temporary[names[5]].write_text('')
        metadata = {
            'status': 'GLOBAL_EVIDENCE_INDEXED' if complete else 'GLOBAL_EVIDENCE_PARTIAL_ARCHIVE_NOT_A_RANGE_CERTIFICATE',
            'archive_format': 'global_evidence_v4_streaming_v1',
            'certified_n': count, 'coverage': [report['start'], report['limit']] if complete else None,
            'source_kinds': {'global_full': count}, 'strict_bad_logs': [],
            'contradictory_retry_successes': [], 'noncube_solution_rows': len(solutions),
            'archive': archive_path.name, 'archive_members': members,
            'archive_uncompressed_bytes': uncompressed_bytes,
            'archive_compressed_bytes': temporary[names[0]].stat().st_size,
            'archive_sha256': digest(temporary[names[0]]),
            'checkpoint': str(checkpoint.relative_to(ROOT)),
            'checkpoint_sha256': hashlib.sha256(original_bytes).hexdigest(),
            'checkpoint_generation': report['generation'],
            'evidence_chain_sha256': report['evidence_chain_sha256'],
            'base_index': report['base_index'], 'segment_count': len(report['segments']),
            'source_audit': str(source_audit.relative_to(ROOT)) if complete else None,
            'source_audit_sha256': audit_sha256,
            'note': 'Every adopted source was reparsed with its log and hash. The tar stream, index, and hash index have matching order for bounded-memory independent verification.',
            'whole_range_classification': complete,
        }
        temporary[names[6]].write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')
        temporary[names[7]].write_text(
            f'certified_n {count}\ncontinuous_prefix {report["limit"] if complete else "NOT_CERTIFIED"}\n'
            f'unresolved_n {"[]" if complete else "NOT_EVALUATED_IN_PARTIAL_ARCHIVE"}\nbad_logs []\n'
            f'source_kinds {metadata["source_kinds"]}\nnoncube_solution_rows {len(solutions)}\n'
            f'{"ALL_TEN_MILLION_CERTIFIED" if complete else "PARTIAL_ARCHIVE_NOT_A_CERTIFICATE"}\n')
        for name in names:
            os.replace(temporary[name], out / name)
    finally:
        for path in temporary.values():
            path.unlink(missing_ok=True)
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
