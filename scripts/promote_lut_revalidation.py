#!/usr/bin/env python3
from pathlib import Path
import hashlib
import json
import os
import tarfile

from audit_lut_mutable import validate_incident
from gp_common import ROOT, gp_stderr_is_clean, parse_solutions, single_success, verify_solutions


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_attempt(attempt, n):
    attempt = dict(attempt)
    proof = Path(attempt['stdout'])
    log = Path(attempt['stderr'])
    text = proof.read_text()
    solutions = parse_solutions(text)
    success = (attempt['returncode'] == 0 and gp_stderr_is_clean(log.read_text())
               and single_success(text, n))
    if success:
        verify_solutions(solutions)
    attempt['success'] = success
    attempt['stderr_clean'] = gp_stderr_is_clean(log.read_text())
    attempt['solution_rows'] = len(solutions)
    attempt['error'] = None if success else 'not a certificate'
    solver = ROOT / attempt['solver']
    assert digest(solver) == attempt['solver_sha256']
    return attempt, proof, log


def atomic_copy(n, source, destination):
    data = source.read_bytes()
    if destination.exists():
        if destination.suffix == '.txt':
            text = destination.read_text()
            assert single_success(text, n), destination
            assert gp_stderr_is_clean(destination.with_suffix('.log').read_text()), destination
            verify_solutions(parse_solutions(text))
        else:
            assert gp_stderr_is_clean(destination.read_text()), destination
        return
    temporary = destination.with_name(destination.name + '.tmp')
    temporary.write_bytes(data)
    os.replace(temporary, destination)


def main():
    source = ROOT / 'work' / 'lut_mutable_revalidation'
    results = json.loads((source / 'results.json').read_text())
    supplemental = ROOT / 'work' / 'lut_mutable_v2' / 'results.json'
    if supplemental.is_file():
        extra = json.loads(supplemental.read_text())
        for result in extra:
            n = result['n']
            attempts = [checked_attempt(attempt, n) for attempt in result['attempts']]
            result = dict(result)
            result['attempts'] = [attempt for attempt, _, _ in attempts]
            result['certified'] = any(attempt['success'] for attempt, _, _ in attempts)
            results.append(result)
    incident_path = ROOT / 'certificates' / 'lut_mutable_incident.json'
    record = json.loads(incident_path.read_text())
    affected = set(record['affected_n'])
    selected = {}
    for result in results:
        n = result['n']
        assert n in affected
        if not result['certified'] or n in selected:
            continue
        successes = [attempt for attempt in result['attempts'] if attempt['success']]
        assert successes, n
        attempt = successes[0]
        assert attempt['returncode'] == 0 and attempt['stderr_clean']
        proof = Path(attempt['stdout'])
        log = Path(attempt['stderr'])
        text = proof.read_text()
        assert single_success(text, n) and gp_stderr_is_clean(log.read_text())
        verify_solutions(parse_solutions(text))
        solver = ROOT / attempt['solver']
        assert digest(solver) == attempt['solver_sha256']
        selected[n] = (attempt, proof, log)
    assert selected and set(selected) <= affected
    archive_path = ROOT / 'certificates' / 'lut_mutable_revalidation.tar.gz'
    artifacts = {}
    with tarfile.open(archive_path, 'w:gz') as archive:
        for n, (attempt, proof, log) in sorted(selected.items()):
            tag = attempt['tag']
            proof_name = f'{n}_{tag}.txt'
            log_name = f'{n}_{tag}.log'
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
    report_path = ROOT / 'certificates' / 'lut_mutable_revalidation_results.json'
    report_path.write_text(json.dumps(results, indent=2) + '\n')
    record['revalidated_n'] = sorted(selected)
    record['pending_n'] = sorted(affected - set(selected))
    record['complete'] = False
    record['revalidation_artifacts'] = artifacts
    record['revalidation_archive'] = {'path': str(archive_path.relative_to(ROOT)),
                                     'sha256': digest(archive_path)}
    record['revalidation_report'] = {'path': str(report_path.relative_to(ROOT)),
                                    'sha256': digest(report_path)}
    incident_path.write_text(json.dumps(record, indent=2) + '\n')
    report = validate_incident()
    print(json.dumps({'promoted_n': len(selected), 'pending_n': record['pending_n'],
                      'audit': report}, indent=2))


if __name__ == '__main__':
    main()
