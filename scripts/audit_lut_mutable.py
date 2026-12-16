#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import tarfile

from gp_common import ROOT, gp_log_is_clean, gp_stderr_is_clean, parse_solutions, single_success, verify_solutions


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_solver_version(entry):
    current = ROOT / entry['solver']
    current_hash = digest(current)
    if current_hash == entry['solver_sha256']:
        return
    if entry['solver'] == 'src/thue_crt_descent.gp':
        from review_project import validate_k529200_change
        upgraded = validate_k529200_change(require_smoke=False)
        assert current_hash == upgraded['source_hashes'][entry['solver']], current
    else:
        assert current_hash == entry['solver_sha256'], current


def validate_incident(require_revalidated=False):
    certificates = ROOT / 'certificates'
    record = json.loads((certificates / 'lut_mutable_incident.json').read_text())
    assert record['status'] in {'QUARANTINED_PENDING_REVALIDATION', 'SEARCH_RESUMED_REVALIDATING', 'LUT_MUTABLE_REPAIRED'}
    ns = {int(value) for value in (ROOT / record['affected_n_file']).read_text().split()}
    assert len(ns) == record['affected_n_count'] == 110
    assert set(record['affected_n']) == ns
    assert record['conflict_rows'] == 198
    assert digest(ROOT / record['affected_n_file']) == record['affected_n_file_sha256']
    assert record['prior_trusted_prefix'] == 1448157
    assert record['superseded_prefix'] == 1784592
    additional_path = ROOT / record['additional_revalidation_n_file']
    additional_ns = {int(value) for value in additional_path.read_text().split()}
    assert len(additional_ns) == 184
    assert digest(additional_path) == record['additional_revalidation_n_sha256']
    review_path = ROOT / record['additional_source_review']
    assert digest(review_path) == record['additional_source_review_sha256']
    review = json.loads(review_path.read_text())
    assert review['status'] == 'BASELINE_SUPERSEDED_NOT_A_REPLACEMENT_CHECKPOINT'
    assert review['historical_invalid_n'] == len(additional_ns)
    assert review['historical_invalid_all_confirmed'] and not review['conflicts']
    assert set(review['missing_from_parallel']) == additional_ns
    assert set(review['extra_from_parallel']) <= ns
    historical_files = review['historical_files']
    assert len(historical_files) == 2 * len(additional_ns)
    for item in historical_files:
        assert digest(ROOT / item['path']) == item['sha256'], item['path']
        assert (ROOT / item['path']).stat().st_size == item['bytes']
    if record.get('additional_source_archive'):
        item = record['additional_source_archive']
        archive_path = ROOT / item['path']
        assert digest(archive_path) == item['sha256']
        with tarfile.open(archive_path) as archive:
            assert set(archive.getnames()) == {Path(row['path']).name for row in historical_files}
            for row in historical_files:
                data = archive.extractfile(Path(row['path']).name).read()
                assert hashlib.sha256(data).hexdigest() == row['sha256'], row['path']
    rows = record['files']
    assert len(rows) == 254
    assert {row['n'] for row in rows} == ns
    assert sum(row['source_read_error'] for row in rows) == 110
    archive_path = ROOT / record['archive']
    assert digest(archive_path) == record['archive_sha256']
    with tarfile.open(archive_path) as archive:
        assert set(archive.getnames()) == {row['original'] for row in rows}
        for row in rows:
            data = archive.extractfile(row['original']).read()
            assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'], row['original']
            original = ROOT / 'work' / 'thue_retries' / row['original']
            assert not original.exists(), original
            quarantined = ROOT / row['quarantined']
            assert digest(quarantined) == row['sha256'], quarantined
            if row['source_read_error']:
                text = data.decode()
                assert 'syntax error' in text or 'not a function' in text or 'unexpected' in text or 'incorrect type' in text or 'domain error' in text
    racefix = ROOT / record['racefix_source']
    assert digest(racefix) == record['racefix_sha256']
    text = racefix.read_text()
    assert 'initial_signature != current_signature' in text
    assert 'sha256(snapshot.read_bytes()).hexdigest() != digest' in text
    assert '@functools.lru_cache' not in text
    previous = ROOT / record['previous_gp_common']
    assert previous.is_file() and digest(previous) == record['previous_gp_common_sha256']
    if record.get('post_quarantine_summary'):
        summary_path = ROOT / record['post_quarantine_summary']['path']
        assert digest(summary_path) == record['post_quarantine_summary']['sha256']
        summary = json.loads(summary_path.read_text())
        assert not summary['conflicts'] and not summary['complete']
        assert summary['continuous_prefix'] >= record['prior_trusted_prefix']
    if record.get('revalidation_snapshot_processes'):
        item = record['revalidation_snapshot_processes']
        path = ROOT / item['path']
        assert digest(path) == item['sha256']
        text = path.read_text()
        assert '/build/gp_snapshots/' in text and '/src/thue_' not in text
    if record.get('restart'):
        restart = record['restart']
        log = ROOT / restart['log']['path']
        assert digest(log) == restart['log']['sha256']
        text = log.read_text()
        assert restart['ordinary_sha256'] in text and restart['descent_sha256'] in text
        assert 'initial_certified=' in text and 'workers=288' in text
        assert restart['ordinary_sha256'] == digest(ROOT / 'src/thue_crt.gp')
        current_descent = digest(ROOT / 'src/thue_crt_descent.gp')
        if current_descent != restart['descent_sha256']:
            from review_project import validate_k529200_change
            upgraded = validate_k529200_change(require_smoke=False)
            assert current_descent == upgraded['source_hashes']['src/thue_crt_descent.gp']
    if record.get('snapshot_smoke'):
        item = record['snapshot_smoke']
        path = ROOT / item['path']
        assert digest(path) == item['sha256']
        text = path.read_text()
        assert '"gp_source_race_rejected": true' in text
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in text
    if record.get('collection_smoke'):
        item = record['collection_smoke']
        path = ROOT / item['path']
        assert digest(path) == item['sha256']
        text = path.read_text()
        assert '"parallel_full_collection": true' in text
        assert '"deleted_source_forces_full_collection": true' in text
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in text
    if record.get('final_smoke'):
        item = record['final_smoke']
        path = ROOT / item['path']
        assert digest(path) == item['sha256']
        text = path.read_text()
        assert '"status": "LUT_MUTABLE_REPAIRED"' in text
        assert '"status": "ALL_PARI_REGRESSIONS_PASSED"' in text
    revalidated = set(record.get('revalidated_n', []))
    assert revalidated <= ns
    assert set(record.get('pending_n', [])) == ns - revalidated
    additional_revalidated = set(record.get('additional_revalidated_n', []))
    assert additional_revalidated <= additional_ns
    additional_pending = set(record.get('additional_pending_n', []))
    assert additional_pending == additional_ns - additional_revalidated
    if record.get('additional_revalidation_report'):
        item = record['additional_revalidation_report']
        path = ROOT / item['path']
        assert digest(path) == item['sha256']
        report = json.loads(path.read_text())
        assert set(report['revalidated_n']) == additional_revalidated
        assert set(report['pending_n']) == additional_pending
        assert report['complete'] == (not additional_pending)
        assert report['archive'] == record['additional_archive']
        source_results = ROOT / report['source_results']['path']
        assert digest(source_results) == report['source_results']['sha256']
    if record.get('additional_archive'):
        item = record['additional_archive']
        archive_path = ROOT / item['path']
        assert digest(archive_path) == item['sha256']
        with tarfile.open(archive_path) as archive:
            for n in additional_revalidated:
                entry = record['additional_artifacts'][str(n)]
                assert entry['solver'] in {'src/thue_crt.gp', 'src/thue_crt_descent.gp', 'src/thue_crt_descent_v2.gp', 'src/thue_crt_reduced.gp', 'src/thue_balanced.gp'}
                validate_solver_version(entry)
                proof = archive.extractfile(entry['proof']).read().decode()
                log = archive.extractfile(entry['log']).read().decode()
                assert single_success(proof, n), n
                assert gp_stderr_is_clean(log), n
                verify_solutions(parse_solutions(proof))
    if record.get('revalidation_report'):
        item = record['revalidation_report']
        path = ROOT / item['path']
        assert digest(path) == item['sha256']
        report_rows = json.loads(path.read_text())
        assert {row['n'] for row in report_rows if row['certified']} == revalidated
        assert all(row['n'] in ns for row in report_rows)
    if record.get('revalidation_archive'):
        item = record['revalidation_archive']
        archive_path = ROOT / item['path']
        assert digest(archive_path) == item['sha256']
        with tarfile.open(archive_path) as archive:
            for n in revalidated:
                entry = record['revalidation_artifacts'][str(n)]
                assert entry['solver'] in {'src/thue_crt.gp', 'src/thue_crt_descent.gp', 'src/thue_crt_descent_v2.gp'}
                validate_solver_version(entry)
                proof = archive.extractfile(entry['proof']).read().decode()
                log = archive.extractfile(entry['log']).read().decode()
                assert single_success(proof, n), n
                assert gp_stderr_is_clean(log), n
                verify_solutions(parse_solutions(proof))
    if require_revalidated or record['complete']:
        assert record['status'] == 'LUT_MUTABLE_REPAIRED'
        assert record['complete'] and revalidated == ns and not record['pending_n']
        assert not additional_pending
        assert record.get('revalidation_archive')
        assert record.get('snapshot_smoke')
        assert record.get('restart')
        repaired = record['repaired_collection']
        summary_path = ROOT / repaired['summary']['path']
        assert digest(summary_path) == repaired['summary']['sha256']
        summary = json.loads(summary_path.read_text())
        assert not summary['conflicts']
        assert summary['complete'] == (summary['certified_n'] == 10000000)
        certified_path = ROOT / repaired['certified_n_file']['path']
        assert digest(certified_path) == repaired['certified_n_file']['sha256']
        certified = {int(value) for value in certified_path.read_text().split()}
        assert ns | additional_ns <= certified and summary['continuous_prefix'] == repaired['continuous_prefix']
        assert repaired['continuous_prefix'] >= record['prior_trusted_prefix']
    else:
        assert not record['complete']
    return {'status': record['status'], 'affected_n': len(ns),
            'quarantined_files': len(rows), 'revalidated_n': len(revalidated),
            'pending_n': len(ns - revalidated),
            'additional_revalidated_n': len(additional_revalidated),
            'additional_pending_n': len(additional_pending),
            'complete': record['complete']}


def main():
    parser = argparse.ArgumentParser(description='Audit quarantine and revalidation for the mutable-source incident')
    parser.add_argument('--require-revalidated', action='store_true')
    args = parser.parse_args()
    report = validate_incident(args.require_revalidated)
    if args.require_revalidated:
        path = ROOT / 'certificates' / 'lut_mutable_audit.json'
        path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
