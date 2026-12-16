#!/usr/bin/env python3
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import tarfile

from gp_common import ROOT, gp_stderr_is_clean, parse_solutions, single_success, verify_solutions


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def tsv_gzip(path, fields):
    with gzip.open(path, 'rt') as handle:
        assert handle.readline().rstrip('\n').split('\t') == fields
        for line in handle:
            if line.strip():
                values = line.rstrip('\n').split('\t')
                assert len(values) == len(fields)
                yield dict(zip(fields, values))


def take(iterator):
    return next(iterator, None)


def audit(certificates, archive, output=None):
    certificates = certificates.resolve()
    archive = archive.resolve()
    metadata = json.loads((certificates / 'original_evidence_audit.json').read_text())
    assert metadata['archive_format'] == 'global_evidence_v4_streaming_v1'
    complete = metadata['whole_range_classification']
    assert complete == (metadata['status'] == 'GLOBAL_EVIDENCE_INDEXED')
    assert metadata['archive'] == archive.name
    assert metadata['archive_sha256'] == digest(archive)
    assert metadata['archive_compressed_bytes'] == archive.stat().st_size
    checkpoint = ROOT / metadata['checkpoint']
    assert metadata['checkpoint_sha256'] == digest(checkpoint)
    if complete:
        source_audit = ROOT / metadata['source_audit']
        assert metadata['source_audit_sha256'] == digest(source_audit)
        audit = json.loads(source_audit.read_text())
        assert audit['status'] == 'GLOBAL_EVIDENCE_COMPLETE_SOURCE_AUDIT'
        assert audit['complete'] and audit['whole_range_classification']
        assert audit['checkpoint_generation'] == metadata['checkpoint_generation']
        assert audit['checkpoint_sha256'] == metadata['checkpoint_sha256']
        assert audit['source_records_rechecked'] == metadata['certified_n'] == 10000000
        assert audit['evidence_chain_sha256'] == metadata['evidence_chain_sha256']
    index = iter(tsv_gzip(certificates / 'search_index.tsv.gz', ['n', 'kind', 'source', 'detail']))
    hashes = iter(tsv_gzip(certificates / 'source_hashes.tsv.gz', ['path', 'sha256']))
    certified = gzip.open(certificates / 'certified_n.txt.gz', 'rt')
    legacy = tsv_gzip(certificates / 'legacy_ne_index.tsv.gz', ['n', 'D'])
    assert take(legacy) is None
    assert (certificates / 'recheck_n.txt').read_text() == ''
    coverage = bytearray(10000000)
    solutions = set()
    members = uncompressed_bytes = proof_count = 0
    previous_proof = None
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar:
            assert member.isfile() and not Path(member.name).is_absolute()
            assert '..' not in Path(member.name).parts
            assert member.name.startswith('original/')
            assert member.name != previous_proof
            expected_hash = take(hashes)
            assert expected_hash is not None and member.name == expected_hash['path']
            payload = tar.extractfile(member).read()
            assert len(payload) == member.size
            assert hashlib.sha256(payload).hexdigest() == expected_hash['sha256']
            members += 1
            uncompressed_bytes += member.size
            if member.name.endswith('.txt'):
                assert not member.name.endswith('_fullne.txt'), member.name
                row = take(index)
                assert row is not None and row['kind'] == 'global_full'
                assert row['source'] == member.name
                n = int(row['n'])
                assert 1 <= n <= 10000000 and not coverage[n - 1]
                coverage[n - 1] = 1
                text = payload.decode()
                assert single_success(text, n), n
                assert f"SEARCH_OK {n} " in text and row['detail'] in text.splitlines()
                witnesses = parse_solutions(text)
                assert all(solution_n == n for solution_n, _, _ in witnesses)
                solutions.update(witnesses)
                proof_count += 1
                previous_proof = member.name
            else:
                assert member.name.endswith('.log') and previous_proof is not None
                assert member.name == previous_proof[:-4] + '.log'
                assert gp_stderr_is_clean(payload.decode()), member.name
                previous_proof = None
    assert take(index) is None and take(hashes) is None
    assert members == metadata['archive_members']
    assert uncompressed_bytes == metadata['archive_uncompressed_bytes']
    assert proof_count == metadata['certified_n']
    assert metadata['source_kinds'] == {'global_full': proof_count}
    assert metadata['noncube_solution_rows'] == len(solutions)
    expected = {tuple(map(int, line.split('\t')[:3]))
                for line in (ROOT / 'data/noncube_solutions.tsv').read_text().splitlines()[1:] if line.strip()}
    if complete:
        assert all(coverage)
        assert solutions == expected
    else:
        assert metadata['coverage'] is None
        assert solutions <= expected
    verify_solutions(solutions)
    with certified:
        for line in certified:
            if not line.strip():
                continue
            n = int(line)
            assert 1 <= n <= 10000000 and coverage[n - 1] == 1
            coverage[n - 1] = 2
    if complete:
        assert all(value == 2 for value in coverage)
    else:
        assert sum(value == 2 for value in coverage) == proof_count
    report = {
        'status': 'ARCHIVE_AUDIT_OK' if complete else 'GLOBAL_EVIDENCE_PARTIAL_ARCHIVE_AUDIT_NOT_A_RANGE_CERTIFICATE',
        'archive_format': metadata['archive_format'],
        'certified_n': proof_count,
        'archive_members_verified': members,
        'archive_uncompressed_bytes': uncompressed_bytes,
        'archive_sha256': metadata['archive_sha256'],
        'checkpoint_generation': metadata['checkpoint_generation'],
        'checkpoint_sha256': metadata['checkpoint_sha256'],
        'source_kinds': metadata['source_kinds'],
        'noncube_solution_rows': len(solutions),
        'hash_index_rebuilt_from_archive': False,
        'streaming_verification': True,
        'whole_range_classification': complete,
    }
    destination = output or certificates / 'archive_audit.json'
    if destination.exists():
        assert json.loads(destination.read_text()) == report, destination
    else:
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description='Verify a global-evidence archive without retaining all proof texts in memory')
    parser.add_argument('--certificates', type=Path, default=ROOT / 'certificates')
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    certificates = args.certificates.resolve()
    archive = args.archive or certificates / 'original_success_logs.tar.gz'
    report = audit(certificates, archive, args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
