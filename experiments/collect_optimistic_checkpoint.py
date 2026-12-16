#!/usr/bin/env python3
from pathlib import Path
import json
import os
import uuid

from collect_candidate_checkpoint import load_checkpoint
from collect_supplementary_evidence import (ROOT, checkpoint_lock, collect_incremental, commit_checkpoint,
                                            digest, inspect_source, intervals, linked_path)
from gp_common import verify_solutions


def scan_snapshot(report_path, roots, workers, frozen_roots):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    temporary_paths = []
    with checkpoint_lock(report_path):
        baseline_report, baseline_certified, baseline_solutions = load_checkpoint(report_path)
        index = linked_path(report_path, baseline_report, 'evidence_index', report_path.with_suffix('.tsv'))
        solutions_path = linked_path(report_path, baseline_report, 'solutions_index', report_path.with_suffix('.solutions.tsv'))
        snapshot_path = report_path.with_name(f'{report_path.stem}.optimistic_{uuid.uuid4().hex}.json')
        snapshot_index = snapshot_path.with_suffix('.tsv')
        snapshot_solutions = snapshot_path.with_suffix('.solutions.tsv')
        snapshot_report = dict(baseline_report)
        snapshot_report['evidence_index'] = str(snapshot_index.relative_to(ROOT))
        snapshot_report['solutions_index'] = str(snapshot_solutions.relative_to(ROOT))
        snapshot_report['_snapshot_path'] = str(snapshot_path.relative_to(ROOT))
        snapshot_report['_baseline_segment_paths'] = [row['path'] for row in baseline_report.get('segments', [])]
        try:
            for source, target in ((index, snapshot_index), (solutions_path, snapshot_solutions)):
                os.link(source, target)
                temporary_paths.append(target)
            snapshot_path.write_text(json.dumps(snapshot_report, indent=2) + '\n')
            temporary_paths.append(snapshot_path)
            checkpoint = report_path.stat().st_mtime_ns
            os.utime(snapshot_path, ns=(checkpoint, checkpoint))
        except Exception:
            for path in temporary_paths:
                path.unlink(missing_ok=True)
            raise
    try:
        candidate_report, candidate_certified, candidate_solutions = collect_incremental(
            snapshot_path, roots, workers, frozen_roots)
    finally:
        for path in temporary_paths:
            path.unlink(missing_ok=True)
    changed = {n: row for n, row in candidate_certified.items()
               if baseline_certified.get(n) != row}
    removed = {n: row for n, row in baseline_certified.items()
               if n not in candidate_certified}
    return candidate_report, changed, removed, candidate_solutions


def source_matches(row):
    path = ROOT / row['source']
    if not path.is_file() or digest(path) != row['sha256']:
        return False
    log = path.with_suffix('.log')
    return row['log_present'] == log.is_file() and (not log.is_file() or digest(log) == row['log_sha256'])


def collect_optimistic(report_path, roots, workers=64, frozen_roots=(), after_scan=None):
    report_path = report_path.resolve()
    report_path.relative_to(ROOT)
    if os.environ.get('CHECKPOINT_APPEND') == '1':
        from checkpoint_append_candidate import merge_append, migrate_if_needed
        from collect_supplementary_evidence import atomic_text, validate_checkpoint
        candidate_report, changed, removed, candidate_solutions = scan_snapshot(
            report_path, roots, workers, frozen_roots)
        try:
            if after_scan is not None:
                after_scan()
        finally:
            baseline_segment_paths = set(candidate_report.get('_baseline_segment_paths', []))
            for segment in candidate_report.get('segments', []):
                if segment['path'] not in baseline_segment_paths:
                    (ROOT / segment['path']).unlink(missing_ok=True)
            (ROOT / candidate_report['solutions_index']).unlink(missing_ok=True)
            (ROOT / candidate_report['_snapshot_path']).with_suffix('.lock').unlink(missing_ok=True)
        migrate_if_needed(report_path)
        sources = ({ROOT / row['source'] for row in changed.values()} |
                   {ROOT / row['source'] for row in removed.values()} |
                   {ROOT / row['source'] for row in candidate_report['invalid_or_incomplete_candidates']
                    if row.get('source')})
        result = merge_append(report_path, sorted(sources), workers,
                              source_roots=candidate_report['source_roots'],
                              frozen_source_roots=candidate_report.get('frozen_source_roots', []),
                              incremental_from=candidate_report['incremental_from_mtime_ns'])
        validation = validate_checkpoint(report_path, check_source_files=False)
        result['validation'] = validation
        report = json.loads(report_path.read_text())
        report['source_file_validation'] = 'incremental sources are validated against an immutable snapshot; changed candidates are rehashed and revalidated before atomic rebase'
        atomic_text(report_path, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        return report, validation
    candidate_report, changed, removed, candidate_solutions = scan_snapshot(
        report_path, roots, workers, frozen_roots)
    if after_scan is not None:
        after_scan()
    with checkpoint_lock(report_path):
        current_report, certified, solutions = load_checkpoint(report_path)
        if current_report['conflicts']:
            raise ValueError('conflicting checkpoint requires review before optimistic collection')
        start, limit = current_report['start'], current_report['limit']
        expected_roots = [str(root.resolve().relative_to(ROOT)) for root in roots]
        if (len(expected_roots) < len(current_report['source_roots']) or
                current_report['source_roots'] != expected_roots[:len(current_report['source_roots'])]):
            raise ValueError('optimistic collection requires the checkpoint source-root order')
        previous_count = len(certified)
        solutions |= candidate_solutions
        processed_sources = set()
        fresh_failures = []

        def revalidate(source):
            accepted, failed, file_solutions = inspect_source(ROOT / source, start, limit)
            if not accepted and not failed:
                failed = [{'source': source, 'error': 'selected source no longer has a complete proof action'}]
            processed_sources.add(source)
            solutions.update(file_solutions)
            for row in accepted:
                n = row['n']
                if n not in certified or certified[n]['source'] == row['source']:
                    certified[n] = row
            fresh_failures.extend(failed)
            for row in failed:
                n = row.get('n')
                if n is not None:
                    if certified.get(n, {}).get('source') == row['source']:
                        del certified[n]
                else:
                    for old_n, old_row in list(certified.items()):
                        if old_row['source'] == row['source']:
                            del certified[old_n]

        for n, row in sorted(changed.items()):
            if n in certified and certified[n]['source'] != row['source']:
                continue
            if source_matches(row):
                certified[n] = row
                processed_sources.add(row['source'])
            else:
                revalidate(row['source'])
        for row in removed.values():
            revalidate(row['source'])
        for row in candidate_report['invalid_or_incomplete_candidates']:
            if row.get('source'):
                revalidate(row['source'])
        retained_failures = [row for row in current_report.get('invalid_or_incomplete_candidates', [])
                             if row.get('source') not in processed_sources]
        unique_failures = []
        seen = set()
        for row in retained_failures + fresh_failures:
            key = json.dumps(row, sort_keys=True)
            if key not in seen:
                seen.add(key)
                unique_failures.append(row)
        verify_solutions(solutions)
        missing_count = limit - start + 1 - len(certified)
        prefix = 0
        for n in range(start, limit + 1):
            if n not in certified:
                break
            prefix += 1
        unresolved = [n for n in range(start + prefix, min(limit, start + prefix + 99) + 1)
                      if n not in certified]
        complete = not missing_count
        report = dict(current_report)
        report.update({
            'status': 'RANGE_CERTIFIED' if complete else 'SUPPLEMENTARY_EVIDENCE_NOT_A_RANGE_CERTIFICATE',
            'source_roots': candidate_report['source_roots'],
            'certified_n': len(certified), 'contiguous_prefix': prefix,
            'certified_intervals': intervals(certified), 'unresolved_count': missing_count,
            'unresolved_sample': unresolved, 'invalid_or_incomplete_candidates': unique_failures,
            'solution_rows': len(solutions), 'good_n': len({n for n, _, _ in solutions}),
            'complete': complete,
            'whole_range_classification': complete and start == 1 and limit == 10000000,
            'incremental_from_mtime_ns': candidate_report['incremental_from_mtime_ns'],
            'previous_evidence_index_sha256': current_report['evidence_index_sha256'],
            'previous_certified_n': previous_count,
            'new_source_files': candidate_report['new_source_files'],
            'modified_source_files': candidate_report['modified_source_files'],
            'source_file_validation': 'incremental sources are validated against an immutable snapshot; changed candidates are rehashed and revalidated before atomic rebase',
        })
        if candidate_report.get('frozen_source_roots'):
            report['frozen_source_roots'] = candidate_report['frozen_source_roots']
        else:
            report.pop('frozen_source_roots', None)
        if complete:
            report['unresolved_n'] = []
        else:
            report.pop('unresolved_n', None)
        commit_checkpoint(report_path, report, certified, solutions, current_report)
        from collect_supplementary_evidence import validation_snapshot, validate_snapshot
        snapshot = validation_snapshot(report_path)
    validation = validate_snapshot(snapshot, check_source_files=False)
    return report, validation
