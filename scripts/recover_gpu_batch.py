#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys

from certify_group import sections
from gp_common import gp_stderr_is_clean, parse_solutions, single_success, verify_solutions

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Recover complete per-n sections after a GPU worker has been stopped')
    parser.add_argument('--out', type=Path, default=Path('work'))
    parser.add_argument('--script-hash', required=True)
    args = parser.parse_args()
    output = args.out.resolve()
    if (output / 'cuberoot_defect_scan.json').exists():
        clearance_path = output / 'cuberoot_clearance.json'
        if not clearance_path.is_file():
            raise RuntimeError('cube-root evidence review must finish before GPU recovery')
        clearance = json.loads(clearance_path.read_text())
        collection_hash = hashlib.sha256((output / 'collection.json').read_bytes()).hexdigest()
        if (clearance.get('status') != 'CUBEROOT_REVALIDATION_COMPLETE' or
                clearance.get('collection_sha256') != collection_hash):
            raise RuntimeError('stale or incomplete cube-root GPU-recovery clearance')
    raw_dir = output / 'gpu_batch_raw'
    retries = output / 'thue_retries'
    report = {'script_sha256': args.script_hash, 'recovered': [], 'skipped_existing': [], 'rejected_files': []}
    for device in range(8):
        status_path = output / f'gpu_worker_{device}_status.json'
        if status_path.exists():
            status = json.loads(status_path.read_text())
            if status['script_sha256'] != args.script_hash:
                raise RuntimeError(f'unexpected solver hash for device {device}')
            report.setdefault('library_sha256', status['library_sha256'])
        for temporary in sorted(raw_dir.glob(f'*_device{device}_*.tmp')):
            if temporary.name.endswith('.log.tmp'):
                continue
            stderr_temporary = temporary.with_name(temporary.name[:-4] + '.log.tmp')
            stderr_text = stderr_temporary.read_text() if stderr_temporary.exists() else ''
            text = temporary.read_text()
            raw = temporary.with_name(temporary.name[:-4] + '.recovered.txt')
            log = temporary.with_name(temporary.name[:-4] + '.recovered.log')
            if raw.exists() or log.exists():
                raise RuntimeError(f'recovery target already exists: {raw}')
            raw_hash = hashlib.sha256(text.encode()).hexdigest()
            os.replace(temporary, raw)
            if stderr_temporary.exists():
                os.replace(stderr_temporary, log)
            if not gp_stderr_is_clean(stderr_text):
                report['rejected_files'].append({'file': raw.name, 'reason': 'stderr'})
                continue
            grouped, unterminated = sections(text)
            for n, section in grouped.items():
                if not single_success(section, n):
                    report['rejected_files'].append({'file': raw.name, 'n': n, 'reason': 'incomplete section'})
                    continue
                verify_solutions(parse_solutions(section))
                directory = retries / f'{n // 10000:06d}'
                directory.mkdir(parents=True, exist_ok=True)
                target = directory / f'{n}_fullgpubatch.txt'
                if target.exists():
                    if target.read_text() != section:
                        raise RuntimeError(f'conflicting existing certificate for {n}')
                    report['skipped_existing'].append(n)
                    continue
                temporary_target = directory / f'{n}_fullgpubatch.tmp'
                temporary_target.write_text(section)
                temporary_target.with_suffix('.log').write_text(stderr_text)
                os.replace(temporary_target, target)
                os.replace(temporary_target.with_suffix('.log'), target.with_suffix('.log'))
                report['recovered'].append({'n': n, 'device': device, 'raw': raw.name,
                                            'source': str(target.relative_to(output)), 'sha256': sha256(target)})
            if unterminated:
                report.setdefault('unterminated_files', []).append(raw.name)
    destination = output / f'gpu_batch_recovery_{args.script_hash[:12]}.json'
    if destination.exists():
        raise RuntimeError(f'recovery report already exists: {destination}')
    destination.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'recovered_n': len(report['recovered']), 'skipped_existing_n': len(report['skipped_existing']),
                      'rejected_files': len(report['rejected_files']), 'report': str(destination)}), flush=True)


if __name__ == '__main__':
    main()
