#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import json
import tarfile

from audit_lut_mutable import validate_incident
from gp_common import ROOT, gp_stderr_is_clean, single_success
from promote_lut_revalidation import checked_attempt, atomic_copy, digest


def main_attempt(n, record):
    shard = ROOT / 'work' / 'thue_retries' / f'{n // 10000:06d}'
    paths = sorted(shard.glob(f'{n}_*.txt')) + sorted((ROOT / 'work' / 'thue_retries').glob(f'{n}_*.txt'))
    threshold = datetime.fromisoformat(record['quarantined_utc']).timestamp()
    for path in paths:
        if path.stat().st_mtime < threshold:
            continue
        tag = path.stem.split('_', 1)[1]
        if 'balanced' in tag:
            solver = 'src/thue_balanced.gp'
        elif 'reduced' in tag:
            solver = 'src/thue_crt_reduced.gp'
        elif 'descentv2' in tag:
            solver = 'src/thue_crt_descent_v2.gp'
        elif 'descent' in tag:
            solver = 'src/thue_crt_descent.gp'
        else:
            solver = 'src/thue_crt.gp'
        attempt = {'n': n, 'solver': solver, 'solver_sha256': digest(ROOT / solver),
                   'numsplit': 0, 'tag': 'main_' + tag, 'success': True,
                   'seconds': None, 'returncode': 0, 'stderr_clean': True,
                   'error': None, 'stdout': str(path), 'stderr': str(path.with_suffix('.log')),
                   'solution_rows': 0}
        attempt, _, _ = checked_attempt(attempt, n)
        if attempt['success']:
            return {'n': n, 'certified': True, 'attempts': [attempt]}
    return None


def main():
    source = ROOT / 'work' / 'historical_revalidation'
    results = json.loads((source / 'results.json').read_text())
    incident_path = ROOT / 'certificates' / 'lut_mutable_incident.json'
    record = json.loads(incident_path.read_text())
    affected = set(record['additional_revalidation_n'])
    selected = {}
    if (ROOT / 'work' / 'full_10m_snapshot.log').is_file():
        reported = {result['n'] for result in results if result['certified']}
        for n in sorted(affected - reported):
            result = main_attempt(n, record)
            if result:
                results.append(result)
    for result in results:
        n = result['n']
        assert n in affected
        if not result['certified'] or n in selected:
            continue
        attempts = [attempt for attempt in result['attempts'] if attempt['success']]
        assert attempts, n
        attempt, proof, log = checked_attempt(attempts[0], n)
        assert attempt['success']
        selected[n] = (attempt, proof, log)
    if not selected:
        print('NO_NEW_CERTIFICATES')
        return
    archive_path = ROOT / 'certificates' / 'historical_revalidation.tar.gz'
    artifacts = {}
    with tarfile.open(archive_path, 'w:gz') as archive:
        for n, (attempt, proof, log) in sorted(selected.items()):
            proof_name = f"{n}_{attempt['tag']}.txt"
            log_name = f"{n}_{attempt['tag']}.log"
            archive.add(proof, arcname=proof_name)
            archive.add(log, arcname=log_name)
            artifacts[str(n)] = {'proof': proof_name, 'log': log_name,
                                 'solver': attempt['solver'], 'solver_sha256': attempt['solver_sha256']}
            directory = ROOT / 'work' / 'thue_retries' / f'{n // 10000:06d}'
            directory.mkdir(parents=True, exist_ok=True)
            destination = directory / f'{n}_fullcrtverified.txt'
            atomic_copy(n, proof, destination)
            atomic_copy(n, log, destination.with_suffix('.log'))
            assert single_success(destination.read_text(), n)
            assert gp_stderr_is_clean(destination.with_suffix('.log').read_text())
    revalidated = sorted(selected)
    pending = sorted(affected - set(selected))
    report_path = ROOT / 'certificates' / 'historical_revalidation_results.json'
    report_path.write_text(json.dumps(results, indent=2) + '\n')
    summary = {'status': 'HISTORICAL_REVALIDATION_COMPLETE' if not pending else 'HISTORICAL_REVALIDATION_IN_PROGRESS',
               'revalidated_n': revalidated, 'pending_n': pending, 'complete': not pending,
               'source_results': {'path': str(report_path.relative_to(ROOT)), 'sha256': digest(report_path)},
               'archive': {'path': str(archive_path.relative_to(ROOT)), 'sha256': digest(archive_path)}}
    summary_path = ROOT / 'certificates' / 'historical_revalidation.json'
    summary_path.write_text(json.dumps(summary, indent=2) + '\n')
    record['additional_revalidated_n'] = revalidated
    record['additional_pending_n'] = pending
    record['additional_artifacts'] = artifacts
    record['additional_archive'] = summary['archive']
    record['additional_revalidation_report'] = {'path': str(summary_path.relative_to(ROOT)),
                                               'sha256': digest(summary_path)}
    incident_path.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(validate_incident(), indent=2))


if __name__ == '__main__':
    main()
