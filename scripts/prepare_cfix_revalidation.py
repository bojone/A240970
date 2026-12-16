#!/usr/bin/env python3
from pathlib import Path
import collections
import hashlib
import json

from gp_common import ROOT


def main():
    work = ROOT / 'work'
    certificates = ROOT / 'certificates'
    quarantined = {896001, 1132057, 1146993, 1195751}
    source_counts = collections.Counter()
    for line in (work / 'search_index.tsv').read_text().splitlines()[1:]:
        if not line.strip():
            continue
        n, source, _ = line.split('\t', 2)
        if 'descent' in source or 'coprime' in source:
            quarantined.add(int(n))
            source_counts[source.rsplit('_', 1)[-1]] += 1
    ordered = sorted(quarantined)
    destination = certificates / 'cfix_quarantine_n.txt'
    destination.write_text(''.join(f'{n}\n' for n in ordered))
    certified = {int(x) for x in (work / 'certified_n.txt').read_text().split()}
    trusted = certified - quarantined
    prefix = 0
    while prefix + 1 in trusted:
        prefix += 1
    collection = json.loads((work / 'collection.json').read_text())
    assert not collection['conflicts']
    solvers = {}
    for name in ('thue_crt.gp', 'thue_balanced.gp', 'thue_crt_descent.gp', 'thue_crt_descent_v2.gp'):
        solvers[name] = hashlib.sha256((ROOT / 'src' / name).read_bytes()).hexdigest()
    report = {
        'status': 'REVALIDATION_REQUIRED',
        'reason': [
            'The historical GP enumerator retained c^3 in c instead of replacing it by its cube root.',
            'Integer-c enumeration is complete only for cube-free n; other n must use the ordinary Thue fallback.',
        ],
        'source_collection': 'work/collection.json',
        'certified_n_before_quarantine': len(certified),
        'quarantine_n_file': 'certificates/cfix_quarantine_n.txt',
        'quarantine_sha256': hashlib.sha256(destination.read_bytes()).hexdigest(),
        'quarantined_n': len(ordered),
        'source_counts': dict(source_counts),
        'trusted_n_before_revalidation': len(trusted),
        'trusted_continuous_prefix_before_revalidation': prefix,
        'required_proof': 'Independent ordinary or balanced full-n success for every listed n, or a later corrected-descent certificate after the strengthened regression.',
        'current_solvers_sha256': solvers,
        'completion_report': 'work/cfix_revalidation/completion_report.json',
        'scope': 'Quarantine and revalidation scope; not a badness assertion for any listed n',
    }
    (certificates / 'cfix_quarantine.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({key: report[key] for key in (
        'status', 'certified_n_before_quarantine', 'quarantined_n',
        'trusted_n_before_revalidation', 'trusted_continuous_prefix_before_revalidation')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
