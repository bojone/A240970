#!/usr/bin/env python3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import hashlib
import json
import uuid

from collect_supplementary_evidence import (ROOT, atomic_lines, atomic_text,
                                            checkpoint_lock, digest, inspect_source,
                                            linked_path, validate_checkpoint)
from collect_results import retry_files, validate_cuberoot_clearance
from gp_common import verify_solutions


def chain_root(base, segments):
    root = hashlib.sha256(b'checkpoint-v4-base\0' + bytes.fromhex(base['sha256'])).digest()
    for segment in segments:
        root = hashlib.sha256(root + b'checkpoint-v4-segment\0' +
                              bytes.fromhex(segment['sha256']) +
                              segment['rows'].to_bytes(8, 'big')).digest()
    return root.hex()


def index_lines(rows):
    yield 'n\tsource\tsha256\tlog_sha256\tlog_present\tstatus\n'
    for row in sorted(rows, key=lambda row: (row['n'], not row['status'].startswith('RETRACTED '))):
        yield (f"{row['n']}\t{row['source']}\t{row['sha256']}\t{row['log_sha256']}\t"
               f"{row['log_present']}\t{row['status']}\n")


def interval_contains(report, n):
    for left, right in report['certified_intervals']:
        if n < left:
            return False
        if n <= right:
            return True
    return False


def interval_add(intervals, n):
    intervals = [list(row) for row in intervals]
    index = 0
    while index < len(intervals) and intervals[index][1] < n:
        index += 1
    if index < len(intervals) and intervals[index][0] <= n <= intervals[index][1]:
        return intervals
    left = index > 0 and intervals[index - 1][1] + 1 == n
    right = index < len(intervals) and intervals[index][0] - 1 == n
    if left and right:
        intervals[index - 1][1] = intervals[index][1]
        del intervals[index]
    elif left:
        intervals[index - 1][1] = n
    elif right:
        intervals[index][0] = n
    else:
        intervals.insert(index, [n, n])
    return intervals


def interval_remove(intervals, n):
    result = []
    for left, right in intervals:
        if right < n or left > n:
            result.append([left, right])
        elif left <= n <= right:
            if left < n:
                result.append([left, n - 1])
            if n < right:
                result.append([n + 1, right])
        else:
            raise ValueError(f'cannot retract n={n} outside the certified intervals')
    return result


def number_intervals(numbers):
    result = []
    for n in sorted(numbers):
        if result and n == result[-1][1] + 1:
            result[-1][1] = n
        else:
            result.append([n, n])
    return result


def prefix_from_intervals(intervals, start):
    if intervals and intervals[0][0] == start:
        return intervals[0][1] - start + 1
    return 0


def unresolved_sample(report, count=100):
    start = report['start']
    prefix = report['contiguous_prefix']
    return [n for n in range(start + prefix, min(report['limit'], start + prefix + count - 1) + 1)
            if not interval_contains(report, n)][:count]


def iter_records(path, start, limit, check_source_files=False, expected_sha256=None):
    hasher = hashlib.sha256() if expected_sha256 is not None else None
    previous = start - 1
    previous_retracted = False
    count = 0
    with path.open('rb', buffering=8 * 1024 * 1024) as handle:
        header = next(handle)
        if hasher is not None:
            hasher.update(header)
        assert header.decode('utf-8').rstrip('\n').split('\t') == [
            'n', 'source', 'sha256', 'log_sha256', 'log_present', 'status']
        for raw in handle:
            if hasher is not None:
                hasher.update(raw)
            n, source, sha256, log_sha256, log_present, status = raw.decode('utf-8').rstrip('\n').split('\t', 5)
            n = int(n)
            retracted = status == f'RETRACTED {n}'
            assert start <= n <= limit
            assert n > previous or (count > 0 and previous_retracted)
            assert source and not source.startswith('/') and '..' not in source.split('/')
            if check_source_files and not retracted:
                assert (ROOT / source).is_file(), source
            assert len(sha256) == 64 and log_present in ('True', 'False')
            if retracted:
                assert sha256 == '0' * 64 and log_sha256 == 'None' and log_present == 'False'
            else:
                assert status.startswith(f'SEARCH_OK {n} ')
            yield {'n': n, 'source': source, 'sha256': sha256,
                   'log_sha256': log_sha256, 'log_present': log_present, 'status': status}
            previous = n
            previous_retracted = retracted
            count += 1
    if hasher is not None:
        assert hasher.hexdigest() == expected_sha256


def read_records(path, start, limit, check_source_files=False):
    return list(iter_records(path, start, limit, check_source_files))


def lookup_many(report, numbers):
    targets = set(numbers)
    start, limit = report['start'], report['limit']
    found = {}
    for metadata in list(reversed(report['segments'])) + [report['base_index']]:
        segment_found = {}
        for row in read_records(ROOT / metadata['path'], start, limit):
            n = row['n']
            if n in targets:
                segment_found[n] = row
        for n, row in segment_found.items():
            if n not in found:
                found[n] = row
        if len(found) == len(targets):
            break
    result = {}
    for n in targets:
        row = found.get(n)
        if row is None or row['status'] == f'RETRACTED {n}':
            result[n] = None
            continue
        row['log_present'] = row['log_present'] == 'True'
        if row['log_sha256'] == 'None':
            row['log_sha256'] = None
        result[n] = row
    return result


def lookup_n(report, n):
    return lookup_many(report, [n])[n]


def migrate_if_needed(report_path, check_source_files=False, locked=False):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    with checkpoint_lock(report_path) if not locked else nullcontext():
        report = json.loads(report_path.read_text())
        if report['checkpoint_format'] == 2:
            migrate(report_path, report_path, check_source_files)
        elif report['checkpoint_format'] != 4:
            raise ValueError(f'unsupported checkpoint format: {report["checkpoint_format"]}')


def load_append_checkpoint(report_path, check_source_files=False):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    report = json.loads(report_path.read_text())
    assert report['checkpoint_format'] == 4
    base = report['base_index']
    segments = report['segments']
    assert chain_root(base, segments) == report['evidence_chain_sha256'] == report['evidence_index_sha256']
    start, limit = report['start'], report['limit']
    certified = {}
    for metadata in [base] + segments:
        path = ROOT / metadata['path']
        for row in iter_records(path, start, limit, check_source_files,
                                expected_sha256=metadata['sha256']):
            n = row['n']
            if row['status'] == f'RETRACTED {n}':
                assert n in certified and certified[n]['source'] == row['source']
                del certified[n]
            else:
                assert n not in certified
                row['log_present'] = row['log_present'] == 'True'
                if row['log_sha256'] == 'None':
                    row['log_sha256'] = None
                certified[n] = row
    assert len(certified) == report['certified_n']
    solutions_path = linked_path(report_path, report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
    assert digest(solutions_path) == report['solutions_index_sha256']
    solutions = set()
    for line in solutions_path.read_text().splitlines()[1:]:
        if line.strip():
            solutions.add(tuple(map(int, line.split('\t')[:3])))
    verify_solutions(solutions)
    return report, certified, solutions


def migrate(base_checkpoint, output_checkpoint, check_source_files=True):
    base_checkpoint = base_checkpoint.resolve()
    output_checkpoint = output_checkpoint.resolve()
    base_checkpoint.relative_to(ROOT)
    output_checkpoint.relative_to(ROOT)
    base = json.loads(base_checkpoint.read_text())
    assert base['checkpoint_format'] == 2
    validate_checkpoint(base_checkpoint, check_source_files=check_source_files)
    index = linked_path(base_checkpoint, base, 'evidence_index', base_checkpoint.with_suffix('.tsv'))
    metadata = {'path': str(index.relative_to(ROOT)),
                'sha256': base['evidence_index_sha256'], 'rows': base['certified_n']}
    root = chain_root(metadata, [])
    report = dict(base)
    report.update({'checkpoint_format': 4, 'generation': uuid.uuid4().hex,
                   'previous_generation': base['generation'],
                   'migration_source': str(base_checkpoint.relative_to(ROOT)),
                   'migration_source_sha256': digest(base_checkpoint),
                   'base_index': metadata, 'segments': [],
                   'evidence_index': metadata['path'],
                   'evidence_index_sha256': root,
                   'evidence_chain_sha256': root,
                   'previous_evidence_index_sha256': base['evidence_index_sha256']})
    output_checkpoint.parent.mkdir(parents=True, exist_ok=True)
    atomic_text(output_checkpoint, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def validate_append_checkpoint(report_path, check_source_files=False):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    report = json.loads(report_path.read_text())
    assert report['checkpoint_format'] == 4
    base = report['base_index']
    segments = report['segments']
    root = chain_root(base, segments)
    assert root == report['evidence_chain_sha256'] == report['evidence_index_sha256']
    start, limit = report['start'], report['limit']
    sources = {}
    for metadata in [base] + segments:
        path = ROOT / metadata['path']
        rows = 0
        for row in iter_records(path, start, limit, check_source_files,
                                expected_sha256=metadata['sha256']):
            rows += 1
            n = row['n']
            if row['status'] == f'RETRACTED {n}':
                assert n in sources and sources[n] == row['source'], f'invalid retraction source for n={n}'
                del sources[n]
            else:
                assert n not in sources, f'duplicate n in append chain: {n}'
                sources[n] = row['source']
        assert rows == metadata['rows']
    count = len(sources)
    intervals = number_intervals(sources)
    prefix = prefix_from_intervals(intervals, start)
    assert count == report['certified_n']
    assert prefix == report['contiguous_prefix']
    assert intervals == report['certified_intervals']
    missing_count = limit - start + 1 - count
    assert missing_count == report['unresolved_count']
    solutions_path = linked_path(report_path, report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
    assert digest(solutions_path) == report['solutions_index_sha256']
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
    return {'status': 'CHECKPOINT_APPEND_CHAIN_CONSISTENT_NOT_A_NEW_MATHEMATICAL_PROOF',
            'certified_n': count, 'contiguous_prefix': prefix,
            'solution_rows': len(solutions), 'generation': report['generation'],
            'segment_count': len(segments), 'chain_sha256': root,
            'complete': report['complete']}


def apply_collection_metadata(report, source_roots, frozen_source_roots, incremental_from):
    if source_roots is not None:
        report['source_roots'] = list(source_roots)
    if frozen_source_roots is not None:
        if frozen_source_roots:
            report['frozen_source_roots'] = list(frozen_source_roots)
        else:
            report.pop('frozen_source_roots', None)
    if incremental_from is not None:
        report['incremental_from_mtime_ns'] = incremental_from


def merge_append(report_path, candidates, workers=16, locked=False, source_roots=None,
                 frozen_source_roots=None, incremental_from=None):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    if workers < 1:
        raise ValueError('workers must be positive')
    candidates = sorted({path.resolve() for path in candidates})
    for path in candidates:
        path.relative_to(ROOT)
    with checkpoint_lock(report_path) if not locked else nullcontext():
        report = json.loads(report_path.read_text())
        assert report['checkpoint_format'] == 4
        assert not report['conflicts']
        assert chain_root(report['base_index'], report['segments']) == report['evidence_chain_sha256']
        previous_count = report['certified_n']
        previous_chain = report['evidence_chain_sha256']
        allowed_roots = report['source_roots'] if source_roots is None else source_roots
        allowed = [(ROOT / source / 'thue_retries').resolve() for source in allowed_roots]
        paths = []
        skipped_unchanged = 0
        checkpoint_mtime = report_path.stat().st_mtime_ns
        candidate_numbers = set()
        for path in candidates:
            prefix = path.name.split('_', 1)[0]
            if prefix.isdigit():
                n = int(prefix)
                if (path.parent.name == f'{n // 10000:06d}' and
                        interval_contains(report, n)):
                    candidate_numbers.add(n)
        lookup_cache = lookup_many(report, candidate_numbers)

        def lookup(n):
            if n not in lookup_cache:
                lookup_cache.update(lookup_many(report, [n]))
            return lookup_cache[n]

        for path in candidates:
            if not any(path == root or root in path.parents for root in allowed):
                raise ValueError(f'candidate is outside declared evidence roots: {path}')
            prefix = path.name.split('_', 1)[0]
            file_n = int(prefix) if prefix.isdigit() else None
            if file_n is not None and path.parent.name == f'{file_n // 10000:06d}' and interval_contains(report, file_n):
                assert lookup(file_n) is not None
                log = path.with_suffix('.log')
                try:
                    unchanged = (path.stat().st_mtime_ns < checkpoint_mtime and
                                 (not log.is_file() or log.stat().st_mtime_ns < checkpoint_mtime))
                except FileNotFoundError:
                    unchanged = False
                if unchanged:
                    skipped_unchanged += 1
                    continue
            paths.append(path)
        start, limit = report['start'], report['limit']
        accepted = []
        failures = []
        solutions_path = linked_path(report_path, report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
        old_solutions = set()
        for line in solutions_path.read_text().splitlines()[1:]:
            if line.strip():
                old_solutions.add(tuple(map(int, line.split('\t')[:3])))
        solutions = set(old_solutions)

        def inspect_candidate(path):
            prefix = path.name.split('_', 1)[0]
            file_n = int(prefix) if prefix.isdigit() else None
            per_n_file = file_n is not None and path.parent.name == f'{file_n // 10000:06d}'
            valid, failed, file_solutions = inspect_source(path, start, limit)
            if per_n_file:
                for failure in failed:
                    if failure.get('n') is None:
                        failure['n'] = file_n
            if not valid and not failed:
                failed = [{'n': file_n, 'source': str(path.relative_to(ROOT)),
                           'error': 'candidate has no complete proof action'}]
            return valid, failed, file_solutions

        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(paths)))) as pool:
            for valid, failed, file_solutions in pool.map(inspect_candidate, paths):
                accepted.extend(valid)
                failures.extend(failed)
                solutions |= file_solutions
        verify_solutions(solutions)
        retractions = []
        retraction_sources = {}
        for row in accepted:
            n = row['n']
            if interval_contains(report, n):
                existing = lookup(n)
                assert existing is not None
                if (existing['source'] == row['source'] and existing != row and
                        n not in retraction_sources):
                    retraction_sources[n] = row['source']
                    retractions.append({'n': n, 'source': row['source'], 'sha256': '0' * 64,
                                        'log_sha256': None, 'log_present': False,
                                        'status': f'RETRACTED {n}'})
        for row in failures:
            n = row.get('n')
            if n is not None and interval_contains(report, n):
                existing = lookup(n)
                assert existing is not None
                if existing['source'] == row['source'] and n not in retraction_sources:
                    retraction_sources[n] = row['source']
                    retractions.append({'n': n, 'source': row['source'], 'sha256': '0' * 64,
                                        'log_sha256': None, 'log_present': False,
                                        'status': f'RETRACTED {n}'})
        selected_sources = {str(path.relative_to(ROOT)) for path in paths}
        old_failures = report.get('invalid_or_incomplete_candidates', [])
        retained = [row for row in old_failures if row.get('source') not in selected_sources]
        unique_failures = []
        seen_failures = set()
        for row in retained + failures:
            key = json.dumps(row, sort_keys=True)
            if key not in seen_failures:
                seen_failures.add(key)
                unique_failures.append(row)
        new_source_count = 0
        for row in accepted + failures:
            n = row.get('n')
            if n is not None and interval_contains(report, n):
                existing = lookup(n)
                if existing is not None and existing['source'] != row['source']:
                    new_source_count += 1
            else:
                new_source_count += 1
        new_rows = []
        new_numbers = set()
        duplicates = 0
        for row in accepted:
            if row['n'] in retraction_sources and row['source'] == retraction_sources[row['n']]:
                if row['n'] in new_numbers:
                    duplicates += 1
                else:
                    new_numbers.add(row['n'])
                    new_rows.append(row)
            elif interval_contains(report, row['n']) or row['n'] in new_numbers:
                duplicates += 1
            else:
                new_numbers.add(row['n'])
                new_rows.append(row)
        replacement_numbers = {row['n'] for row in new_rows if row['n'] in retraction_sources}
        for n in retraction_sources:
            if n not in replacement_numbers:
                solutions = {solution for solution in solutions if solution[0] != n}
        if not new_rows and not retractions:
            changed = unique_failures != old_failures or solutions != old_solutions
            if not changed:
                return {'status': 'APPEND_CANDIDATES_REVALIDATED_NO_CHECKPOINT_CHANGE',
                        'candidate_files': len(paths), 'accepted_rows': len(accepted),
                        'duplicate_candidates_validated': duplicates,
                        'rejected_candidates': failures, 'skipped_unchanged_certified': skipped_unchanged, 'committed': False,
                        'newly_certified_n': 0, 'new_source_files': new_source_count,
                        'modified_source_files': len(paths) - new_source_count,
                        'whole_range_classification': False}
            report['invalid_or_incomplete_candidates'] = unique_failures
            if solutions != old_solutions:
                generation = uuid.uuid4().hex
                solutions_path = report_path.with_name(f'{report_path.stem}.{generation}.solutions.tsv')
                atomic_text(solutions_path, 'n\tk\ty\n' + ''.join(
                    f'{n}\t{k}\t{y}\n' for n, k, y in sorted(solutions)))
                report['solutions_index'] = str(solutions_path.relative_to(ROOT))
                report['solutions_index_sha256'] = digest(solutions_path)
                report['solution_rows'] = len(solutions)
                report['good_n'] = len({n for n, _, _ in solutions})
            report['new_source_files'] = new_source_count
            report['modified_source_files'] = len(paths) - new_source_count
            apply_collection_metadata(report, source_roots, frozen_source_roots, incremental_from)
            atomic_text(report_path, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            return {'status': 'APPEND_METADATA_COMMITTED', 'candidate_files': len(paths),
                    'accepted_rows': len(accepted), 'duplicate_candidates_validated': duplicates,
                    'rejected_candidates': failures, 'skipped_unchanged_certified': skipped_unchanged, 'committed': True,
                    'newly_certified_n': 0, 'new_source_files': new_source_count,
                    'modified_source_files': len(paths) - new_source_count,
                    'whole_range_classification': report['whole_range_classification']}
        verify_solutions(solutions)
        generation = uuid.uuid4().hex
        segment_rows = retractions + new_rows
        segment_path = report_path.parent / 'segments' / f'{generation}.tsv'
        atomic_lines(segment_path, index_lines(segment_rows))
        segment = {'path': str(segment_path.relative_to(ROOT)),
                   'sha256': digest(segment_path), 'rows': len(segment_rows)}
        assert len(read_records(segment_path, start, limit)) == len(segment_rows)
        segments = report['segments'] + [segment]
        root = chain_root(report['base_index'], segments)
        intervals = report['certified_intervals']
        for row in retractions:
            intervals = interval_remove(intervals, row['n'])
        for row in new_rows:
            intervals = interval_add(intervals, row['n'])
        solutions_path = report_path.with_name(f'{report_path.stem}.{generation}.solutions.tsv')
        atomic_text(solutions_path, 'n\tk\ty\n' + ''.join(
            f'{n}\t{k}\t{y}\n' for n, k, y in sorted(solutions)))
        count = previous_count - len(retractions) + len(new_rows)
        report.update({'generation': generation, 'segments': segments,
                       'evidence_chain_sha256': root, 'evidence_index_sha256': root,
                       'previous_evidence_chain_sha256': previous_chain,
                       'previous_certified_n': previous_count,
                       'certified_n': count, 'certified_intervals': intervals,
                       'contiguous_prefix': prefix_from_intervals(intervals, start),
                       'unresolved_count': limit - start + 1 - count,
                       'invalid_or_incomplete_candidates': unique_failures,
                       'solutions_index': str(solutions_path.relative_to(ROOT)),
                       'solutions_index_sha256': digest(solutions_path),
                       'solution_rows': len(solutions),
                       'good_n': len({n for n, _, _ in solutions}),
                       'new_source_files': new_source_count,
                       'modified_source_files': len(paths) - new_source_count,
                       'source_file_validation': 'every selected candidate is re-read and hashed; retractions require an exact current-source match; historical segments are not rewritten or rehashed on a normal merge'})
        report['contiguous_prefix'] = prefix_from_intervals(intervals, start)
        report['unresolved_sample'] = unresolved_sample(report)
        complete = report['unresolved_count'] == 0 and not report['conflicts']
        report.update({'status': 'RANGE_CERTIFIED' if complete else 'SUPPLEMENTARY_EVIDENCE_NOT_A_RANGE_CERTIFICATE',
                       'complete': complete,
                       'whole_range_classification': complete and start == 1 and limit == 10000000})
        if complete:
            report['unresolved_n'] = []
        else:
            report.pop('unresolved_n', None)
        apply_collection_metadata(report, source_roots, frozen_source_roots, incremental_from)
        atomic_text(report_path, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        return {'status': 'APPEND_CHECKPOINT_COMMITTED', 'candidate_files': len(paths),
                'accepted_rows': len(accepted), 'duplicate_candidates_validated': duplicates,
                'rejected_candidates': failures, 'skipped_unchanged_certified': skipped_unchanged, 'committed': True,
                'newly_certified_n': count - previous_count,
                'new_source_files': new_source_count,
                'modified_source_files': len(paths) - new_source_count,
                'retracted_n': sorted(retraction_sources), 'segment': segment,
                'chain_sha256': root, 'whole_range_classification': report['whole_range_classification']}



def collect_incremental_append(report_path, roots, workers=64, frozen_roots=()):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    roots = [Path(root).resolve() for root in roots]
    for root in roots:
        root.relative_to(ROOT)
    if workers < 1:
        raise ValueError('workers must be positive')
    report = json.loads(report_path.read_text())
    expected_roots = [str(root.relative_to(ROOT)) for root in roots]
    if (len(expected_roots) < len(report['source_roots']) or
            report['source_roots'] != expected_roots[:len(report['source_roots'])]):
        raise ValueError('incremental source roots must preserve the checkpoint order and may only append roots')
    frozen = {Path(root).resolve() for root in frozen_roots}
    if not frozen <= set(roots):
        raise ValueError('frozen roots must be included in source roots')
    checkpoint = report_path.stat().st_mtime_ns
    previous_count = report['certified_n']
    previous_chain = report['evidence_index_sha256']
    migrate_if_needed(report_path)
    paths = []

    def select(path):
        log = path.with_suffix('.log')
        changed = path.stat().st_mtime_ns >= checkpoint
        log_changed = log.is_file() and log.stat().st_mtime_ns >= checkpoint
        prefix = path.name.split('_', 1)[0]
        file_n = int(prefix) if prefix.isdigit() else None
        per_n_file = file_n is not None and path.parent.name == f'{file_n // 10000:06d}'
        certified = file_n is not None and interval_contains(report, file_n)
        needed = changed or log_changed or not per_n_file or not certified
        return path, needed

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for root in roots:
            validate_cuberoot_clearance(root)
            if root in frozen:
                if not (root / 'cuberoot_defect_scan.json').is_file():
                    raise RuntimeError('frozen roots must have completed the cube-root evidence review')
                continue
            candidates = retry_files(root / 'thue_retries', workers=workers)
            for path, needed in pool.map(select, candidates):
                if needed:
                    paths.append(path)
    result = merge_append(report_path, paths, workers, source_roots=expected_roots,
                          frozen_source_roots=[str(root.relative_to(ROOT)) for root in roots if root in frozen],
                          incremental_from=checkpoint)
    with checkpoint_lock(report_path):
        report = json.loads(report_path.read_text())
        report['new_source_files'] = result['new_source_files']
        report['modified_source_files'] = result['modified_source_files']
        report['previous_certified_n'] = previous_count
        report['previous_evidence_index_sha256'] = previous_chain
        report['incremental_from_mtime_ns'] = checkpoint
        report['source_roots'] = expected_roots
        frozen_names = [str(root.relative_to(ROOT)) for root in roots if root in frozen]
        if frozen_names:
            report['frozen_source_roots'] = frozen_names
        else:
            report.pop('frozen_source_roots', None)
        atomic_text(report_path, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return load_append_checkpoint(report_path)
