#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'experiments'))
from checkpoint_append_candidate import lookup_n


def main():
    parser = argparse.ArgumentParser(description='Close an accepted early direct proof after standard index adoption')
    parser.add_argument('n', type=int)
    parser.add_argument('--version', type=int, default=1)
    parser.add_argument('--interval', type=int, default=60)
    parser.add_argument('--timeout', type=int, default=86400)
    args = parser.parse_args()
    assert args.version > 0 and args.interval > 0 and args.timeout > 0
    n = args.n
    acceptance_path = ROOT / f'work/extension_12m_early_{n}_direct_v{args.version}_acceptance.json'
    output = ROOT / f'work/extension_12m_early_{n}_direct_v{args.version}_index_closure.json'
    assert not output.exists()
    acceptance = json.loads(acceptance_path.read_text())
    assert acceptance['n'] == n
    deadline = time.monotonic() + args.timeout
    while True:
        evidence = json.loads((ROOT / 'work/extension_12m_evidence.json').read_text())
        assert not evidence['conflicts']
        index = lookup_n(evidence, n)
        if index is not None:
            break
        assert time.monotonic() < deadline, 'index adoption timeout; not a mathematical result'
        print('WAITING_FOR_STANDARD_INDEX_COLLECTOR', n, flush=True)
        time.sleep(args.interval)
    allowed = {acceptance['certificate_sha256']}
    if acceptance.get('index_alternate_source'):
        allowed.add(acceptance['index_alternate_source']['sha256'])
    assert index['log_present']
    if index['sha256'] not in allowed:
        from collect_supplementary_evidence import inspect_source
        from gp_common import verify_solutions
        adopted, failed, adopted_solutions = inspect_source(ROOT / index['source'], n, n)
        assert not failed and len(adopted) == 1 and adopted[0]['n'] == n
        assert adopted[0]['sha256'] == index['sha256'] and adopted[0]['log_sha256'] == index['log_sha256']
        verify_solutions(adopted_solutions)
        assert [list(row) for row in sorted(adopted_solutions)] == acceptance['solutions']
    result = {
        'status': 'EARLY_DIRECT_INDEX_CHAIN_CLOSED_NOT_A_RANGE_CLASSIFICATION',
        'acceptance': str(acceptance_path.relative_to(ROOT)),
        'acceptance_sha256': hashlib.sha256(acceptance_path.read_bytes()).hexdigest(),
        'n': n, 'certificate_sha256': acceptance['certificate_sha256'],
        'index_source': index['source'], 'index_sha256': index['sha256'],
        'index_verified': True, 'evidence_generation': evidence['generation'],
        'contiguous_prefix': evidence['contiguous_prefix'], 'solutions': acceptance['solutions'],
        'whole_range_classification': False,
    }
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
