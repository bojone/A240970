#!/usr/bin/env python3
from pathlib import Path
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from collect_results import retry_actions, retry_files, validate_cuberoot_clearance
from gp_common import verify_solutions


def digest(path):
    result = hashlib.sha256()
    with path.open('rb', buffering=0) as handle:
        while True:
            block = handle.read(8 * 1024 * 1024)
            if not block:
                break
            result.update(block)
    return result.hexdigest()


@contextmanager
def binary_lines(path):
    with path.open('rb', buffering=8 * 1024 * 1024) as handle:
        yield (line.decode('utf-8') for line in handle)


def atomic_lines(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, prefix=path.name + '.', delete=False,
                                      buffering=8 * 1024 * 1024) as handle:
            temporary = Path(handle.name)
            for line in lines:
                handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def atomic_text(path, text):
    atomic_lines(path, [text])


@contextmanager
def checkpoint_lock(report_path):
    path = report_path.with_suffix('.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        lock.write(str(os.getpid()))
        lock.flush()
        yield


def linked_path(report_path, report, key, default):
    value = report.get(key)
    path = (ROOT / value).resolve() if value else default.resolve()
    path.relative_to(ROOT)
    return path


def commit_checkpoint(output, report, certified, solutions, previous=None):
    output = output.resolve()
    output.relative_to(ROOT)
    if report.get('checkpoint_format') == 4:
        raise RuntimeError('append checkpoints must use merge_append or the append incremental entry')
    previous = dict(previous) if previous is not None else None
    generation = uuid.uuid4().hex
    evidence_path = output.with_name(f'{output.stem}.{generation}.tsv')
    solutions_path = output.with_name(f'{output.stem}.{generation}.solutions.tsv')

    def index_lines():
        yield 'n\tsource\tsha256\tlog_sha256\tlog_present\tstatus\n'
        for n, row in sorted(certified.items()):
            yield f"{n}\t{row['source']}\t{row['sha256']}\t{row['log_sha256']}\t{row['log_present']}\t{row['status']}\n"

    atomic_lines(evidence_path, index_lines())
    atomic_text(solutions_path, 'n\tk\ty\n' + ''.join(
        f'{n}\t{k}\t{y}\n' for n, k, y in sorted(solutions)))
    report.update({'checkpoint_format': 2, 'generation': generation,
                   'evidence_index': str(evidence_path.relative_to(ROOT)),
                   'evidence_index_sha256': digest(evidence_path),
                   'solutions_index': str(solutions_path.relative_to(ROOT)),
                   'solutions_index_sha256': digest(solutions_path)})
    atomic_text(output, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    if previous and previous.get('checkpoint_format') == 2:
        old_generation = previous['generation']
        for key, name in [('evidence_index', f'{output.stem}.{old_generation}.tsv'),
                          ('solutions_index', f'{output.stem}.{old_generation}.solutions.tsv')]:
            old_path = linked_path(output, previous, key, output)
            if old_path.parent == output.parent and old_path.name == name:
                old_path.unlink(missing_ok=True)


def validation_snapshot(report_path):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    report = json.loads(report_path.read_text())
    index = linked_path(report_path, report, 'evidence_index', report_path.with_suffix('.tsv'))
    solutions_path = linked_path(report_path, report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
    snapshot_path = report_path.with_name(f'{report_path.stem}.validation_{uuid.uuid4().hex}.json')
    snapshot_index = snapshot_path.with_suffix('.tsv')
    snapshot_solutions = snapshot_path.with_suffix('.solutions.tsv')
    snapshot_report = dict(report)
    snapshot_report['evidence_index'] = str(snapshot_index.relative_to(ROOT))
    snapshot_report['solutions_index'] = str(snapshot_solutions.relative_to(ROOT))
    created = []
    try:
        for source, target in ((index, snapshot_index), (solutions_path, snapshot_solutions)):
            os.link(source, target)
            created.append(target)
        snapshot_path.write_text(json.dumps(snapshot_report, indent=2) + '\n')
        created.append(snapshot_path)
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return snapshot_path


def validate_snapshot(snapshot_path, *, check_source_files=False, workers=64):
    if '.validation_' not in snapshot_path.name and '.optimistic_' not in snapshot_path.name:
        raise ValueError('validate_snapshot requires a temporary validation or optimistic snapshot; use validate_checkpoint for a live report')
    try:
        return validate_checkpoint(snapshot_path, check_source_files=check_source_files, workers=workers)
    finally:
        snapshot_path.unlink(missing_ok=True)
        snapshot_path.with_suffix('.tsv').unlink(missing_ok=True)
        snapshot_path.with_suffix('.solutions.tsv').unlink(missing_ok=True)


def intervals(numbers):
    result = []
    for n in sorted(numbers):
        if result and n == result[-1][1] + 1:
            result[-1][1] = n
        else:
            result.append([n, n])
    return result


def inspect_source(path, start, limit):
    path = Path(os.path.abspath(path))
    relative = str(path.relative_to(ROOT))
    try:
        _, file_solutions, actions = retry_actions(path, start, limit)
        accepted = []
        failed = []
        for valid, n, status in actions:
            if not valid:
                failed.append({'n': n, 'source': relative})
                continue
            if any(row[0] != n for row in file_solutions):
                raise ValueError('a witness belongs to a different n')
            log = path.with_suffix('.log')
            accepted.append({'n': n, 'source': relative, 'sha256': digest(path),
                             'log_present': log.is_file(),
                             'log_sha256': digest(log) if log.is_file() else None, 'status': status})
        return accepted, failed, file_solutions if accepted else set()
    except (OSError, ValueError, IndexError) as error:
        return [], [{'source': relative, 'error': str(error)}], set()


def collect_sources(roots, start, limit, workers=64):
    from concurrent.futures import ProcessPoolExecutor
    from itertools import repeat
    import time
    if not roots or not 1 <= start <= limit or workers < 1:
        raise ValueError('require source roots, 1 <= start <= limit, and positive workers')
    certified = {}
    failures = []
    solutions = set()
    for root in roots:
        validate_cuberoot_clearance(root)
        paths = retry_files(root / 'thue_retries', workers=workers)
        if not paths:
            continue
        started = time.monotonic()
        print(json.dumps({'source_root': str(root.relative_to(ROOT)), 'candidate_files': len(paths)}), flush=True)
        with ProcessPoolExecutor(max_workers=min(workers, len(paths))) as pool:
            for offset in range(0, len(paths), 4096):
                batch = paths[offset:offset + 4096]
                for accepted, failed, file_solutions in pool.map(inspect_source, batch, repeat(start), repeat(limit)):
                    failures.extend(failed)
                    for row in accepted:
                        solutions |= file_solutions
                        if row['n'] not in certified:
                            certified[row['n']] = row
                if (offset // 4096 + 1) % 64 == 0:
                    print(json.dumps({'source_root': str(root.relative_to(ROOT)),
                                      'processed_files': offset + len(batch),
                                      'seconds': time.monotonic() - started}), flush=True)
    verify_solutions(solutions)
    missing = sorted(set(range(start, limit + 1)) - set(certified))
    prefix = 0
    for n in range(start, limit + 1):
        if n not in certified:
            break
        prefix += 1
    complete = not missing
    report = {
        'status': 'RANGE_CERTIFIED' if complete else 'SUPPLEMENTARY_EVIDENCE_NOT_A_RANGE_CERTIFICATE',
        'start': start, 'limit': limit, 'certified_n': len(certified),
        'contiguous_prefix': prefix,
        'certified_intervals': intervals(certified),
        'unresolved_count': len(missing),
        'unresolved_sample': missing[:100],
        'invalid_or_incomplete_candidates': failures,
        'conflicts': [], 'solution_rows': len(solutions),
        'good_n': len({n for n, _, _ in solutions}),
        'complete': complete, 'whole_range_classification': complete and start == 1 and limit == 10000000,
    }
    if complete:
        report['unresolved_n'] = []
    return report, certified, solutions


def collect_incremental(report_path, roots, workers=64, frozen_roots=()):
    from concurrent.futures import ThreadPoolExecutor
    report_path = report_path.resolve()
    if os.environ.get('CHECKPOINT_APPEND') == '1':
        from checkpoint_append_candidate import collect_incremental_append
        return collect_incremental_append(report_path, roots, workers, frozen_roots)
    report = json.loads(report_path.read_text())
    index_path = linked_path(report_path, report, 'evidence_index', report_path.with_suffix('.tsv'))
    assert digest(index_path) == report['evidence_index_sha256']
    checkpoint = report_path.stat().st_mtime_ns
    start, limit = report['start'], report['limit']
    if workers < 1 or not 1 <= start <= limit:
        raise ValueError('invalid workers or checkpoint range')
    certified = {}
    with binary_lines(index_path) as handle:
        header = next(handle).rstrip('\n').split('\t')
        assert header == ['n', 'source', 'sha256', 'log_sha256', 'log_present', 'status']
        for line in handle:
            n, source, sha256, log_sha256, log_present, status = line.rstrip('\n').split('\t', 5)
            certified[int(n)] = {'n': int(n), 'source': source, 'sha256': sha256,
                                 'log_sha256': None if log_sha256 == 'None' else log_sha256,
                                 'log_present': log_present == 'True', 'status': status}
    expected_roots = [str(root.relative_to(ROOT)) for root in roots]
    if len(expected_roots) < len(report['source_roots']) or report['source_roots'] != expected_roots[:len(report['source_roots'])]:
        raise ValueError('incremental source roots must preserve the checkpoint order and may only append roots')
    frozen = {Path(root).resolve() for root in frozen_roots}
    if not frozen <= set(roots):
        raise ValueError('frozen roots must be included in source roots')
    previous_sources = {row['source'] for row in certified.values()}
    previous_count = len(certified)
    solutions_path = linked_path(report_path, report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
    solutions = set()
    for line in solutions_path.read_text().splitlines()[1:]:
        if line.strip():
            solutions.add(tuple(map(int, line.split('\t')[:3])))
    failures = list(report['invalid_or_incomplete_candidates'])
    new_failures = []
    processed = set()
    accepted_by_n = {}
    new_count = modified_count = 0
    for root in roots:
        validate_cuberoot_clearance(root)
        if root in frozen:
            if not (root / 'cuberoot_defect_scan.json').is_file():
                raise RuntimeError('frozen roots must have completed the cube-root evidence review')
            continue
        candidates = retry_files(root / 'thue_retries', workers=workers)
        if not candidates:
            continue

        def select(path):
            source = str(path.relative_to(ROOT))
            log = path.with_suffix('.log')
            is_new = source not in previous_sources
            changed = path.stat().st_mtime_ns >= checkpoint
            log_changed = log.is_file() and log.stat().st_mtime_ns >= checkpoint
            prefix = path.name.split('_', 1)[0]
            file_n = int(prefix) if prefix.isdigit() else None
            per_n_file = file_n is not None and path.parent.name == f'{file_n // 10000:06d}'
            needed = changed or log_changed or (is_new and (not per_n_file or file_n not in certified))
            return path, source, is_new, needed

        def inspect(path):
            relative = str(path.relative_to(ROOT))
            try:
                _, file_solutions, actions = retry_actions(path, start, limit)
                accepted = []
                failed = []
                for valid, n, status in actions:
                    if not valid:
                        failed.append({'n': n, 'source': relative})
                        continue
                    if any(row[0] != n for row in file_solutions):
                        raise ValueError('a witness belongs to a different n')
                    log = path.with_suffix('.log')
                    accepted.append({'n': n, 'source': relative, 'sha256': digest(path),
                                     'log_present': log.is_file(),
                                     'log_sha256': digest(log) if log.is_file() else None,
                                     'status': status})
                if not accepted and not failed and relative in previous_sources:
                    failed.append({'source': relative, 'error': 'selected source no longer has a complete proof'})
                return accepted, failed, file_solutions if accepted else set()
            except (OSError, ValueError, IndexError) as error:
                return [], [{'source': relative, 'error': str(error)}], set()

        with ThreadPoolExecutor(max_workers=min(workers, len(candidates))) as pool:
            for offset in range(0, len(candidates), 4096):
                selected = []
                for path, source, is_new, needed in pool.map(select, candidates[offset:offset + 4096]):
                    if not needed:
                        continue
                    selected.append(path)
                    processed.add(source)
                    new_count += is_new
                    modified_count += not is_new
                for accepted, failed, file_solutions in pool.map(inspect, selected):
                    for row in accepted:
                        accepted_by_n.setdefault(row['n'], row)
                        solutions |= file_solutions
                    new_failures.extend(failed)
    for row in failures + new_failures:
        n = row.get('n')
        if n is not None:
            if certified.get(n, {}).get('source') == row['source']:
                certified.pop(n)
        else:
            for old_n, old_row in list(certified.items()):
                if old_row['source'] == row['source']:
                    certified.pop(old_n)
    for n, row in accepted_by_n.items():
        if n not in certified or certified[n]['source'] == row['source']:
            certified[n] = row
    if processed:
        failures = [row for row in failures if row.get('source') not in processed]
    failures.extend(new_failures)
    verify_solutions(solutions)
    missing = sorted(set(range(start, limit + 1)) - set(certified))
    prefix = 0
    for n in range(start, limit + 1):
        if n not in certified:
            break
        prefix += 1
    complete = not missing
    report.update({'status': 'RANGE_CERTIFIED' if complete else 'SUPPLEMENTARY_EVIDENCE_NOT_A_RANGE_CERTIFICATE',
                   'source_roots': expected_roots, 'certified_n': len(certified), 'contiguous_prefix': prefix,
                   'certified_intervals': intervals(certified),
                   'unresolved_count': len(missing), 'unresolved_sample': missing[:100],
                   'invalid_or_incomplete_candidates': failures,
                   'solution_rows': len(solutions), 'good_n': len({n for n, _, _ in solutions}),
                   'complete': complete,
                   'whole_range_classification': complete and start == 1 and limit == 10000000,
                   'incremental_from_mtime_ns': checkpoint,
                   'previous_evidence_index_sha256': report['evidence_index_sha256'],
                   'previous_certified_n': previous_count,
                   'new_source_files': new_count, 'modified_source_files': modified_count})
    if frozen:
        report['frozen_source_roots'] = [str(root.relative_to(ROOT)) for root in roots if root in frozen]
    else:
        report.pop('frozen_source_roots', None)
    if complete:
        report['unresolved_n'] = []
    else:
        report.pop('unresolved_n', None)
    return report, certified, solutions


def validate_checkpoint(report_path, *, check_source_files=True, workers=64):
    from concurrent.futures import ThreadPoolExecutor
    if workers < 1:
        raise ValueError('workers must be positive')
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    report = json.loads(report_path.read_text())
    if report.get('checkpoint_format') == 4:
        from checkpoint_append_candidate import validate_append_checkpoint
        return validate_append_checkpoint(report_path, check_source_files=check_source_files)
    index_path = linked_path(report_path, report, 'evidence_index', report_path.with_suffix('.tsv'))
    solutions_path = linked_path(report_path, report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
    with ThreadPoolExecutor(max_workers=workers if check_source_files else 2) as pool:
        hashes = pool.submit(lambda: (digest(index_path), digest(solutions_path)))
        start, limit = report['start'], report['limit']
        count = prefix = 0
        previous_n = start - 1
        certified_intervals = []
        source_batch = []

        def check_source(source):
            if not (ROOT / source).is_file():
                raise FileNotFoundError(source)

        def check_batch():
            if source_batch:
                list(pool.map(check_source, source_batch))
                source_batch.clear()

        with binary_lines(index_path) as handle:
            assert next(handle).rstrip('\n').split('\t') == ['n', 'source', 'sha256', 'log_sha256', 'log_present', 'status']
            for line in handle:
                n, source, sha256, log_sha256, log_present, status = line.rstrip('\n').split('\t', 5)
                n = int(n)
                assert start <= n <= limit and n > previous_n
                source_path = Path(source)
                assert source and not source_path.is_absolute() and '..' not in source_path.parts
                if check_source_files:
                    source_batch.append(source)
                    if len(source_batch) >= 4096:
                        check_batch()
                assert len(sha256) == 64 and log_present in ('True', 'False')
                assert status.startswith(f'SEARCH_OK {n} ')
                count += 1
                if n == start + prefix:
                    prefix += 1
                if certified_intervals and n == previous_n + 1:
                    certified_intervals[-1][1] = n
                else:
                    certified_intervals.append([n, n])
                previous_n = n
        check_batch()
        assert count == report['certified_n'] and prefix == report['contiguous_prefix']
        assert certified_intervals == report['certified_intervals']
        missing_count = limit - start + 1 - count
        assert missing_count == report['unresolved_count']
        solutions = set()
        for line in solutions_path.read_text().splitlines()[1:]:
            if line.strip():
                solutions.add(tuple(map(int, line.split('\t')[:3])))
        verify_solutions(solutions)
        assert len(solutions) == report['solution_rows']
        assert len({n for n, _, _ in solutions}) == report['good_n']
        assert report['complete'] == (not missing_count and not report['conflicts'])
        assert report['whole_range_classification'] == (report['complete'] and start == 1 and limit == 10000000)
        if report['complete']:
            assert report['unresolved_n'] == []
        assert hashes.result() == (report['evidence_index_sha256'], report['solutions_index_sha256'])
        return {'status': 'CHECKPOINT_CONSISTENT_NOT_A_NEW_MATHEMATICAL_PROOF',
                'certified_n': count, 'contiguous_prefix': prefix, 'solution_rows': len(solutions),
                'generation': report.get('generation'), 'complete': report['complete']}


def main():
    parser = argparse.ArgumentParser(description='Validate and index supplementary per-n proofs without moving active evidence')
    parser.add_argument('--source-root', type=Path, action='append', required=True)
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--limit', type=int, default=10000000)
    parser.add_argument('--workers', type=int, default=64)
    parser.add_argument('--out', type=Path, default=ROOT / 'work/forward_evidence.json')
    parser.add_argument('--require-complete', action='store_true')
    parser.add_argument('--incremental', action='store_true')
    parser.add_argument('--optimistic', action='store_true', default=None)
    parser.add_argument('--no-optimistic', dest='optimistic', action='store_false')
    parser.add_argument('--frozen-root', type=Path, action='append', default=[])
    args = parser.parse_args()
    roots = [path.resolve() for path in args.source_root]
    for root in roots:
        root.relative_to(ROOT)
    if args.frozen_root and not args.incremental:
        parser.error('--frozen-root requires --incremental')
    if args.optimistic and not args.incremental:
        parser.error('--optimistic requires --incremental')
    output = args.out.resolve()
    output.relative_to(ROOT)
    previous = json.loads(output.read_text()) if output.is_file() else None
    if args.incremental:
        if previous['start'] != args.start or previous['limit'] != args.limit:
            parser.error('incremental collection requires the same start and limit as the checkpoint')
        if args.optimistic is not False:
            from collect_optimistic_checkpoint import collect_optimistic
            report, validation = collect_optimistic(output, roots, args.workers, args.frozen_root)
        else:
            if os.environ.get('CHECKPOINT_APPEND') == '1':
                report, certified, solutions = collect_incremental(output, roots, args.workers, args.frozen_root)
                report['source_roots'] = [str(path.relative_to(ROOT)) for path in roots]
                snapshot = validation_snapshot(output)
            else:
                with checkpoint_lock(output):
                    previous = json.loads(output.read_text()) if output.is_file() else None
                    report, certified, solutions = collect_incremental(output, roots, args.workers, args.frozen_root)
                    report['source_roots'] = [str(path.relative_to(ROOT)) for path in roots]
                    report['source_file_validation'] = 'accepted files are read and hashed during collection; inherited entries retain their previously verified hashes'
                    commit_checkpoint(output, report, certified, solutions, previous)
                    snapshot = validation_snapshot(output)
            validation = validate_snapshot(snapshot, check_source_files=False)
    else:
        with checkpoint_lock(output):
            previous = json.loads(output.read_text()) if output.is_file() else None
            report, certified, solutions = collect_sources(roots, args.start, args.limit, args.workers)
            report['source_roots'] = [str(path.relative_to(ROOT)) for path in roots]
            report['source_file_validation'] = 'accepted files are read and hashed during collection; inherited entries retain their previously verified hashes'
            commit_checkpoint(output, report, certified, solutions, previous)
            snapshot = validation_snapshot(output)
        validation = validate_snapshot(snapshot, check_source_files=False)
    print(json.dumps(validation))
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ('certified_intervals', 'invalid_or_incomplete_candidates')}, ensure_ascii=False))
    if args.require_complete and not report['complete']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
