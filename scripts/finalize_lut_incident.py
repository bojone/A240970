#!/usr/bin/env python3
from pathlib import Path
import hashlib
import json

from audit_lut_mutable import validate_incident
from collect_results import collect_incremental
from gp_common import ROOT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    certificates = ROOT / 'certificates'
    incident_path = certificates / 'lut_mutable_incident.json'
    record = json.loads(incident_path.read_text())
    assert set(record['revalidated_n']) == set(record['affected_n'])
    assert set(record['additional_revalidated_n']) == set(record['additional_revalidation_n'])
    assert record.get('restart') and record.get('snapshot_smoke')
    report = collect_incremental(ROOT / 'work', 1, 10000000)
    assert not report['conflicts'], report['conflicts'][:10]
    certified = {int(value) for value in (ROOT / 'work' / 'certified_n.txt').read_text().split()}
    required = set(record['affected_n']) | set(record['additional_revalidation_n'])
    assert required <= certified, sorted(required - certified)
    prefix = report['unresolved_n'][0] - 1 if report['unresolved_n'] else report['limit']
    prefix_path = certificates / f'prefix_{prefix}_n.txt'
    prefix_path.write_text(''.join(f'{n}\n' for n in sorted(certified)))
    summary = {'certified_n': report['certified_n'], 'continuous_prefix': prefix,
               'conflicts': report['conflicts'], 'good_n': report['good_n'],
               'solution_rows': report['solution_rows'], 'complete': report['complete']}
    summary_path = certificates / 'lut_mutable_repaired_summary.json'
    summary_path.write_text(json.dumps(summary, indent=2) + '\n')
    record['repaired_collection'] = {
        'summary': {'path': str(summary_path.relative_to(ROOT)), 'sha256': digest(summary_path)},
        'certified_n_file': {'path': str(prefix_path.relative_to(ROOT)), 'sha256': digest(prefix_path)},
        'continuous_prefix': prefix,
    }
    smoke = certificates / 'collection_integrity_smoke_log.txt'
    record['collection_smoke'] = {'path': str(smoke.relative_to(ROOT)), 'sha256': digest(smoke)}
    record['status'] = 'LUT_MUTABLE_REPAIRED'
    record['complete'] = True
    record['pending_n'] = []
    record['additional_pending_n'] = []
    incident_path.write_text(json.dumps(record, indent=2) + '\n')
    try:
        report = validate_incident(require_revalidated=True)
    except Exception:
        record['status'] = 'SEARCH_RESUMED_REVALIDATING'
        record['complete'] = False
        incident_path.write_text(json.dumps(record, indent=2) + '\n')
        raise
    audit_path = certificates / 'lut_mutable_audit.json'
    audit_path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'incident': report, 'prefix': prefix,
                      'certified_n': summary['certified_n']}, indent=2))


if __name__ == '__main__':
    main()
