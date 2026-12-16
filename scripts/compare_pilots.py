#!/usr/bin/env python3
from pathlib import Path
import argparse
import json
import re

from audit_history import audit_group_sources
from certify_group import sections
from gp_common import parse_solutions, single_success, verify_solutions


def certificates(directory, start, limit):
    records = {n: [] for n in range(start, limit + 1)}
    for path in sorted((directory / 'thue_retries').glob('*.txt')):
        text = path.read_text()
        ns = {int(line.split()[1]) for line in text.splitlines() if line.startswith('SEARCH_OK ')}
        for n in ns:
            if start <= n <= limit and single_success(text, n):
                records[n].append((str(path.relative_to(directory)), text))
    for path in sorted((directory / 'thue_groups').glob('*.txt')):
        grouped, _ = sections(path.read_text())
        for n, text in grouped.items():
            if start <= n <= limit and single_success(text, n):
                records[n].append((str(path.relative_to(directory)), text))
    return records


def table_solutions(path):
    return {tuple(map(int, line.split('\t')[:3])) for line in path.read_text().splitlines()[1:] if line.strip()}


def canonical(text, n):
    solutions = sorted(row for row in parse_solutions(text) if row[0] == n)
    statuses = []
    for line in text.splitlines():
        if line.startswith(f'SEARCH_OK {n} '):
            line = re.sub(r' time=\d+$', '', line)
            statuses.append(re.sub(r' after=\d+', ' after=*', line))
    assert len(statuses) == 1, (n, statuses)
    return statuses[0], tuple(solutions)


def after_counts(text, n):
    values = []
    for line in text.splitlines():
        if line.startswith(f'SEARCH_OK {n} '):
            match = re.search(r' after=(\d+)', line)
            if match:
                values.append(int(match.group(1)))
    return tuple(values)


def main():
    parser = argparse.ArgumentParser(description='Compare complete grouped and ordinary pilot certificates')
    parser.add_argument('--group', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--limit', type=int, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--group-seconds', type=float)
    parser.add_argument('--original-seconds', type=float)
    args = parser.parse_args()
    if (args.group_seconds is None) != (args.original_seconds is None):
        parser.error('provide both measured wall times or neither')
    if args.group_seconds is not None and min(args.group_seconds, args.original_seconds) <= 0:
        parser.error('measured wall times must be positive')
    directories = {'group': args.group.resolve(), 'original': args.original.resolve()}
    for kind, directory in directories.items():
        collection = json.loads((directory / 'collection.json').read_text())
        assert collection['start'] == args.start and collection['limit'] == args.limit
        assert collection['certified_n'] == args.limit - args.start + 1
        assert collection['complete'] and not collection['unresolved_n'] and not collection['conflicts']
    audit_group_sources(directories['group'])
    records = {kind: certificates(directory, args.start, args.limit)
               for kind, directory in directories.items()}
    mismatches = []
    after_differences = []
    for n in range(args.start, args.limit + 1):
        left = records['group'][n]
        right = records['original'][n]
        assert left and right, n
        grouped = {canonical(text, n) for _, text in left}
        original = {canonical(text, n) for _, text in right}
        if len(grouped) != 1 or len(original) != 1 or grouped != original:
            mismatches.append({'n': n, 'group': sorted(grouped), 'original': sorted(original)})
        grouped_after = {after_counts(text, n) for _, text in left}
        original_after = {after_counts(text, n) for _, text in right}
        if grouped_after != original_after:
            after_differences.append({'n': n, 'group': sorted(grouped_after), 'original': sorted(original_after)})
    solutions = {kind: table_solutions(directory / 'solutions.tsv')
                 for kind, directory in directories.items()}
    assert solutions['group'] == solutions['original']
    verify_solutions(solutions['group'])
    assert not mismatches, mismatches[:5]
    statuses = {kind: json.loads((directory / 'status.json').read_text())
                for kind, directory in directories.items()}
    for status in statuses.values():
        assert status['retry_failed'] == 0
    report = {
        'status': 'PILOT_COMPARISON_OK',
        'start': args.start, 'limit': args.limit,
        'certified_n': args.limit - args.start + 1,
        'mismatches': mismatches,
        'after_count_differences': after_differences,
        'after_note': 'The after count can depend on split-prime data and the successful fallback stage; solutions and base/strong/ne must match exactly.',
        'solution_rows': len(solutions['group']),
        'scheduler_checkpoints': statuses,
        'timing_note': 'Scheduler checkpoints may precede the last fallback. Wall times, when supplied, come from the task monitor and include startup and collection under simultaneous load.',
    }
    if args.group_seconds is not None:
        report['wall_seconds'] = {'group': args.group_seconds, 'original': args.original_seconds}
        report['wall_speedup_original_over_group'] = args.original_seconds / args.group_seconds
    text = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
