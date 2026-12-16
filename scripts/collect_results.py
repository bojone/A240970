#!/usr/bin/env python3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
import os
import sys

from gp_common import gp_log_is_clean, parse_solutions, single_success, verify_solutions
from certify_group import sections


def validate_cuberoot_clearance(output):
    if os.environ.get('CUBEROOT_FINALIZER_ALLOW') == '1' or not (output / 'cuberoot_defect_scan.json').is_file():
        return
    path = output / 'cuberoot_clearance.json'
    if not path.is_file():
        raise RuntimeError('cube-root evidence review must finish before collection')
    clearance = json.loads(path.read_text())
    collection_hash = hashlib.sha256((output / 'collection.json').read_bytes()).hexdigest()
    if (clearance.get('status') != 'CUBEROOT_REVALIDATION_COMPLETE' or
            clearance.get('collection_sha256') != collection_hash):
        raise RuntimeError('stale or incomplete cube-root collection clearance')


def retry_files(directory, workers=1):
    if workers < 1:
        raise ValueError('workers must be positive')
    if workers == 1:
        return sorted((*directory.glob('*.txt'), *directory.glob('*/*.txt')))
    names = []
    shards = []
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.is_dir():
                shards.append(Path(entry.path))
            if entry.name.endswith('.txt'):
                names.append(entry.name)

    def shard_names(shard):
        with os.scandir(shard) as entries:
            return [f'{shard.name}/{entry.name}' for entry in entries if entry.name.endswith('.txt')]

    if shards:
        with ThreadPoolExecutor(max_workers=min(workers, len(shards))) as pool:
            for shard_names_list in pool.map(shard_names, shards):
                names.extend(shard_names_list)
    names.sort()
    return [directory / name for name in names]


def retry_actions(path, start, limit):
    text = path.read_text()
    clean_log = gp_log_is_clean(path.with_suffix('.log'))
    solutions = parse_solutions(text)
    actions = []
    for line in text.splitlines():
        if not line.startswith('SEARCH_OK '):
            continue
        try:
            n = int(line.split()[1])
        except (ValueError, IndexError):
            actions.append((False, None, line))
            continue
        if not start <= n <= limit:
            continue
        actions.append((bool(clean_log and single_success(text, n)), n, line))
    return path.name, solutions, actions


def modified_retry_paths(paths, previous_sources, checkpoint_mtime, workers=1):
    if workers < 1:
        raise ValueError('workers must be positive')
    if workers == 1:
        return [path for path in paths
                if path.name not in previous_sources or path.stat().st_mtime_ns >= checkpoint_mtime]
    paths = list(paths)
    selected = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(paths), 4096):
            batch = paths[start:start + 4096]
            timestamps = pool.map(lambda path: path.stat().st_mtime_ns, batch)
            selected.extend(path for path, timestamp in zip(batch, timestamps)
                            if path.name not in previous_sources or timestamp >= checkpoint_mtime)
    return selected


def modified_retry_paths_by_directory(paths, previous_sources, checkpoint_mtime, workers=1):
    if workers < 1:
        raise ValueError('workers must be positive')
    selected = [path for path in paths if path.name not in previous_sources]
    directories = {}
    for path in paths:
        if path.name in previous_sources:
            directories.setdefault(path.parent, []).append(path)

    def is_changed(directory):
        return directory.stat().st_mtime_ns >= checkpoint_mtime

    if workers == 1:
        changed = {directory for directory in directories if is_changed(directory)}
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            changed = {directory for directory, flag in zip(directories, pool.map(is_changed, directories)) if flag}
    for directory in sorted(changed):
        selected.extend(directories[directory])
    return sorted(selected)


def collect(output, start, limit, workers=1, *, paths=None):
    validate_cuberoot_clearance(output)
    if workers < 1:
        raise ValueError('workers must be positive')
    retries = output / 'thue_retries'
    retries.mkdir(parents=True, exist_ok=True)
    certified = {}
    solutions = set()
    conflicts = []
    paths = retry_files(retries, workers=workers) if paths is None else list(paths)

    def results():
        if workers == 1:
            for path in paths:
                yield retry_actions(path, start, limit)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                yield from pool.map(lambda path: retry_actions(path, start, limit), paths)

    for name, file_solutions, actions in results():
        solutions |= file_solutions
        for success, n, line in actions:
            if success:
                certified[n] = {'source': name, 'status': line}
            else:
                conflicts.append({'file': name, 'line': line} if n is None else {'file': name, 'n': n})
                if n is not None:
                    certified.pop(n, None)
    for path in sorted((output / 'thue_groups').glob('*.txt')):
        clean_log = gp_log_is_clean(path.with_suffix('.log'))
        grouped, _ = sections(path.read_text())
        for n, section in grouped.items():
            if not start <= n <= limit:
                continue
            solutions |= parse_solutions(section)
            status = next((line for line in section.splitlines() if line.startswith('SEARCH_OK ')), '')
            if clean_log and single_success(section, n):
                certified[n] = {'source': path.name, 'status': status}
            elif status:
                conflicts.append({'file': path.name, 'n': n})
                certified.pop(n, None)
    return write_results(output, start, limit, certified, solutions, conflicts)


def write_text_atomic(path, text):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(text)
    os.replace(temporary, path)


def write_results(output, start, limit, certified, solutions, conflicts, incremental_from=None):
    verify_solutions(solutions)
    output.mkdir(parents=True, exist_ok=True)
    write_text_atomic(output / 'certified_n.txt', ''.join(f'{n}\n' for n in sorted(certified)))
    solution_text = 'n\tk\ty\n' + ''.join(f'{n}\t{k}\t{y}\n' for n, k, y in sorted(solutions))
    write_text_atomic(output / 'solutions.tsv', solution_text)
    missing = sorted(set(range(start, limit + 1)) - set(certified))
    write_text_atomic(output / 'unresolved_n.txt', ''.join(f'{n}\n' for n in missing))
    report = {
        'start': start, 'limit': limit, 'certified_n': len(certified),
        'unresolved_n': missing, 'solution_rows': len(solutions),
        'good_n': len({n for n, _, _ in solutions}), 'conflicts': conflicts,
        'complete': not missing and not conflicts,
    }
    if incremental_from is not None:
        report['incremental_from_mtime_ns'] = incremental_from
    index_text = 'n\tsource\tstatus\n' + ''.join(
        f"{n}\t{certified[n]['source']}\t{certified[n]['status']}\n" for n in sorted(certified))
    write_text_atomic(output / 'search_index.tsv', index_text)
    write_text_atomic(output / 'collection.json', json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    return report


def collect_incremental(output, start, limit, workers=1, *, directory_mtime=False):
    validate_cuberoot_clearance(output)
    if workers < 1:
        raise ValueError('workers must be positive')
    checkpoint = output / 'collection.json'
    index_path = output / 'search_index.tsv'
    solutions_path = output / 'solutions.tsv'
    if not checkpoint.is_file() or not index_path.is_file() or not solutions_path.is_file():
        return collect(output, start, limit, workers=workers)
    previous = json.loads(checkpoint.read_text())
    if previous.get('start') != start or previous.get('limit') != limit:
        return collect(output, start, limit, workers=workers)
    checkpoint_mtime = checkpoint.stat().st_mtime_ns
    certified = {}
    for line in index_path.read_text().splitlines()[1:]:
        n, source, status = line.split('\t', 2)
        n = int(n)
        if start <= n <= limit:
            certified[n] = {'source': source, 'status': status}
    solutions = {tuple(map(int, line.split('\t')[:3]))
                 for line in solutions_path.read_text().splitlines()[1:] if line.strip()}
    conflicts = list(previous.get('conflicts', []))
    previous_sources = {item['source'] for item in certified.values()}
    all_retries = retry_files(output / 'thue_retries', workers=workers)
    current_sources = {path.name for path in all_retries}
    current_sources |= {path.name for path in (output / 'thue_groups').glob('*.txt')}
    conflicts = [item for item in conflicts if item.get('file') in current_sources]
    if previous_sources - current_sources:
        return collect(output, start, limit, workers=workers, paths=all_retries)
    if directory_mtime:
        paths = modified_retry_paths_by_directory(all_retries, previous_sources, checkpoint_mtime, workers=workers)
    else:
        paths = modified_retry_paths(all_retries, previous_sources, checkpoint_mtime, workers=workers)

    def results():
        if workers == 1:
            for path in paths:
                yield retry_actions(path, start, limit)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                yield from pool.map(lambda path: retry_actions(path, start, limit), paths)

    for name, file_solutions, actions in results():
        conflicts = [item for item in conflicts if item.get('file') != name]
        solutions |= file_solutions
        for success, n, line in actions:
            if success:
                certified[n] = {'source': name, 'status': line}
            else:
                conflicts.append({'file': name, 'line': line} if n is None else {'file': name, 'n': n})
                if n is not None:
                    certified.pop(n, None)
    for path in sorted((output / 'thue_groups').glob('*.txt')):
        if path.name in previous_sources and path.stat().st_mtime_ns < checkpoint_mtime:
            continue
        conflicts = [item for item in conflicts if item.get('file') != path.name]
        clean_log = gp_log_is_clean(path.with_suffix('.log'))
        grouped, _ = sections(path.read_text())
        for n, section in grouped.items():
            if not start <= n <= limit:
                continue
            solutions |= parse_solutions(section)
            status = next((line for line in section.splitlines() if line.startswith('SEARCH_OK ')), '')
            if clean_log and single_success(section, n):
                certified[n] = {'source': path.name, 'status': status}
            elif status:
                conflicts.append({'file': path.name, 'n': n})
                certified.pop(n, None)
    return write_results(output, start, limit, certified, solutions, conflicts, checkpoint_mtime)


def main():
    parser = argparse.ArgumentParser(description='Collect complete per-n PARI results; partial and failed runs are not certificates.')
    parser.add_argument('--out', type=Path, default=Path('work'))
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--limit', type=int, default=10000000)
    parser.add_argument('--require-complete', action='store_true')
    parser.add_argument('--incremental', action='store_true', help='Read only logs created or modified after the previous checkpoint')
    parser.add_argument('--workers', type=int, default=1, help='Parallel log readers for full or incremental collection')
    parser.add_argument('--directory-mtime', action='store_true',
                        help='Recheck old logs in directories changed by atomic replacement instead of every file')
    args = parser.parse_args()
    if args.start < 1 or args.limit < args.start or args.workers < 1:
        parser.error('require 1 <= start <= limit and positive workers')
    report = collect_incremental(args.out, args.start, args.limit, workers=args.workers,
                                 directory_mtime=args.directory_mtime) if args.incremental else collect(args.out, args.start, args.limit, workers=args.workers)
    print(json.dumps(report, ensure_ascii=False))
    if report['complete']:
        print(f'RANGE_CERTIFIED {args.start} {args.limit}')
    if args.require_complete and not report['complete']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
