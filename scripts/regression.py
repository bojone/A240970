#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import time

from gp_common import ROOT, gp_command, gp_environment, gp_stderr_is_clean, parse_solutions, resolve_gp, run_gp, single_success, successful_output, verify_solutions
from verify_results import validate_cube_proof
from review_project import validate_timing, validate_solver_change, validate_coprime_change, validate_cfix_revalidation, validate_prefix_1200000, validate_live_source_incident, validate_k363_change, validate_k1058065200_change, validate_k8112_change, validate_h1_change, validate_lut_change, validate_k529200_change, validate_device_redaction
import audit_archive
import audit_history
from audit_history import audit_group_sources, representative_witnesses
from audit_lut_mutable import validate_incident as validate_lut_mutable_incident
from certify_group import sections, cube_free
from collect_results import collect, collect_incremental, retry_files, modified_retry_paths, modified_retry_paths_by_directory
sys.path.insert(0, str(ROOT / 'experiments'))
from hybrid_directory_collection import modified_retry_paths_hybrid
import collect_supplementary_evidence as supplementary_evidence
from certify_balanced_split import validate_certificate as validate_balanced_split_certificate
import run_balanced_branch_queue as balanced_branch_queue
from audit_balanced_branch_group import audit_group as audit_balanced_group
from review_project import validate_curve_pair_3624641
from unittest.mock import patch
from tempfile import TemporaryDirectory


def read_rows(path):
    return {tuple(map(int, line.split('\t')[:3])) for line in path.read_text().splitlines()[1:] if line.strip()}


def main():
    parser = argparse.ArgumentParser(description='Real PARI regression tests for the packaged solvers')
    parser.add_argument('--gp', default=None)
    parser.add_argument('--timeout', type=int, default=300)
    args = parser.parse_args()
    gp = resolve_gp(args.gp)
    strict = read_rows(ROOT / 'data' / 'noncube_solutions.tsv')
    expected_small = {row for row in strict if row[0] <= 1000}
    good_n = sorted({n for n, _, _ in strict})
    checks = {}
    started = time.time()
    cube_solutions = set(validate_cube_proof())
    checks['independent_cube_proof'] = len(cube_solutions)
    representatives = representative_witnesses(strict | cube_solutions | {(1, 1, 1)})
    assert representatives == read_rows(ROOT / 'data' / 'good_witnesses.tsv')
    assert len(representatives) == len({n for n, _, _ in representatives})
    checks['one_witness_per_good_n'] = len(representatives)
    checks['all_noncube_solutions_retained'] = len(strict)
    for script, precision in [
        ('thue_crt.gp', None), ('thue_crt_descent.gp', None),
        ('thue_crt_descent_integral.gp', None), ('thue_crt_inverted_descent.gp', None),
        ('thue_crt_reduced.gp', None), ('thue_balanced.gp', '512'),
    ]:
        result = run_gp(gp, script, 1, 1000, precision=precision, numsplit=16, timeout=args.timeout)
        solutions = parse_solutions(result.stdout)
        verify_solutions(solutions)
        assert result.returncode == 0, (script, result.stderr[-2000:])
        assert successful_output(result.stdout, 1, 1000), script
        assert solutions == expected_small, (script, solutions ^ expected_small)
        checks[f'{script}_first1000'] = {'certified': 1000, 'solutions': len(solutions)}
    main_cuberoot_override = os.environ.get('REGRESSION_MAIN_CUBEROOT_SOLVER')
    if main_cuberoot_override:
        override_path = (ROOT / main_cuberoot_override).resolve()
        override_path.relative_to(ROOT / 'src')
        assert override_path.suffix == '.gp'
        assert hashlib.sha256(override_path.read_bytes()).hexdigest() == os.environ['REGRESSION_MAIN_CUBEROOT_SOLVER_SHA256']
        result = run_gp(gp, override_path.name, 1, 1000, numsplit=16, timeout=args.timeout)
        solutions = parse_solutions(result.stdout)
        verify_solutions(solutions)
        assert result.returncode == 0, (override_path.name, result.stderr[-2000:])
        assert successful_output(result.stdout, 1, 1000)
        assert solutions == expected_small
        checks[f'{override_path.name}_first1000'] = {'certified': 1000, 'solutions': len(solutions)}
        result = run_gp(gp, override_path.name, 1, 10000000, numsplit=16,
                        nlist='[' + ','.join(map(str, good_n)) + ']', timeout=args.timeout)
        solutions = parse_solutions(result.stdout)
        verify_solutions(solutions)
        assert result.returncode == 0 and solutions == strict
        assert 'ERROR' not in result.stdout and 'SEARCH_UNRESOLVED' not in result.stdout
        assert 'CHUNK_FINISHED 1 10000000' in result.stdout
        for n in good_n:
            assert f'SEARCH_OK {n} ' in result.stdout
        checks[f'{override_path.name}_all_noncube_good'] = {'n': len(good_n), 'solutions': len(solutions)}
    for script, precision, ns, expected in [
        ('thue_group.gp', None, [16, 128, 1024], set()),
        ('thue_group_balanced.gp', '512', [3, 24], {(3, 3, 6)}),
        ('thue_group_descent.gp', None, [3, 24, 81], {(3, 3, 6)}),
    ]:
        result = run_gp(gp, script, min(ns), max(ns), precision=precision, numsplit=16,
                        nlist='[' + ','.join(map(str, ns)) + ']', timeout=args.timeout)
        grouped, unterminated = sections(result.stdout)
        assert result.returncode == 0 and not unterminated
        assert set(grouped) == set(ns)
        assert all(single_success(grouped[n], n) for n in ns)
        assert parse_solutions(result.stdout) == expected
        verify_solutions(expected)
        with TemporaryDirectory(dir=ROOT / 'work') as temporary:
            raw_dir = Path(temporary) / 'thue_groups'
            raw_dir.mkdir()
            (raw_dir / 'raw.txt').write_text(result.stdout)
            collected = collect(Path(temporary), min(ns), max(ns))
            assert {int(x) for x in (Path(temporary) / 'certified_n.txt').read_text().split()} == set(ns)
            assert not collected['conflicts'] and collected['solution_rows'] == len(expected)
            (raw_dir / 'raw.log').write_text('  ***   syntax error, unexpected end of file\n')
            rejected = collect(Path(temporary), min(ns), max(ns))
            assert rejected['conflicts'] and not rejected['complete']
            assert not (Path(temporary) / 'certified_n.txt').read_text().split()
        checks[f'{script}_raw_only_collection'] = len(ns)
        checks[f'{script}_per_n_certificates'] = len(ns)
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'thue_retries').mkdir()

        def write_log(name, lines):
            (temporary / 'thue_retries' / name).write_text('\n'.join(lines) + '\n')

        write_log('1_full.txt', ['SEARCH_OK 1 cube', 'CHUNK_FINISHED 1 1'])
        write_log('2_full.txt', ['SEARCH_OK 2 base=1 strong=1 ne=0 after=0 time=1', 'CHUNK_FINISHED 2 2'])
        write_log('3_partial.txt', ['SOLUTION 3 3 6 D=3 p=3 q=2'])
        first = collect(temporary, 1, 3)
        assert first['certified_n'] == 2 and first['solution_rows'] == 1 and first['unresolved_n'] == [3]
        checkpoint = (temporary / 'collection.json').stat().st_mtime_ns
        write_log('3_partial.txt', ['SOLUTION 3 3 6 D=3 p=3 q=2',
                                    'SEARCH_OK 3 base=1 strong=1 ne=1 after=1 time=1', 'CHUNK_FINISHED 3 3'])
        second = collect_incremental(temporary, 1, 3)
        assert second['complete'] and second['certified_n'] == 3 and second['solution_rows'] == 1
        assert second['incremental_from_mtime_ns'] == checkpoint
        write_log('4_full.txt', ['SEARCH_OK 4 base=1 strong=1 ne=0 after=0 time=1', 'CHUNK_FINISHED 4 4'])
        os.utime(temporary / 'thue_retries' / '4_full.txt', (1, 1))
        write_log('2_full.txt', ['SEARCH_OK 2 base=1 strong=1 ne=0 after=0 time=1',
                                 'SEARCH_UNRESOLVED 2', 'CHUNK_FINISHED 2 2'])
        third = collect_incremental(temporary, 1, 4)
        full = collect(temporary, 1, 4)
        assert third['conflicts'] == full['conflicts'] == [{'file': '2_full.txt', 'n': 2}]
        assert third['certified_n'] == full['certified_n'] and third['solution_rows'] == full['solution_rows']
        assert not third['complete'] and not full['complete']
        assert 4 in {int(x) for x in (temporary / 'certified_n.txt').read_text().split()}
        full_index = (temporary / 'search_index.tsv').read_text()
        parallel = collect(temporary, 1, 4, workers=4)
        assert parallel == full and (temporary / 'search_index.tsv').read_text() == full_index
        checks['parallel_full_collection'] = True
        parallel_incremental = collect_incremental(temporary, 1, 4, workers=4)
        parallel_index = (temporary / 'search_index.tsv').read_text()
        serial_incremental = collect_incremental(temporary, 1, 4, workers=1)
        assert parallel_incremental['certified_n'] == serial_incremental['certified_n'] == full['certified_n']
        assert parallel_incremental['solution_rows'] == serial_incremental['solution_rows'] == full['solution_rows']
        assert parallel_incremental['conflicts'] == serial_incremental['conflicts'] == full['conflicts']
        assert parallel_index == (temporary / 'search_index.tsv').read_text() == full_index
        checks['parallel_incremental_collection'] = True
        mismatched = collect_incremental(temporary, 1, 2)
        assert mismatched['start'] == 1 and mismatched['limit'] == 2 and 'incremental_from_mtime_ns' not in mismatched
        checks['incremental_collection_and_conflict_invalidation'] = True
        checks['incremental_range_mismatch_falls_back_full'] = True
        (temporary / 'thue_retries' / '4_full.txt').unlink()
        deleted = collect_incremental(temporary, 1, 4)
        assert deleted['certified_n'] == 2 and deleted['conflicts'] == [{'file': '2_full.txt', 'n': 2}]
        assert 'incremental_from_mtime_ns' not in deleted
        assert 4 not in {int(x) for x in (temporary / 'certified_n.txt').read_text().split()}
        assert deleted == collect(temporary, 1, 4)
        parallel_deleted = collect_incremental(temporary, 1, 4, workers=4)
        full_deleted = collect(temporary, 1, 4, workers=4,
                               paths=retry_files(temporary / 'thue_retries', workers=4))
        assert {key: value for key, value in parallel_deleted.items() if key != 'incremental_from_mtime_ns'} == deleted == full_deleted
        checks['parallel_incremental_deleted_source_semantics'] = True
        (temporary / 'thue_retries' / '3_partial.txt').unlink()
        parallel_fallback = collect_incremental(temporary, 1, 4, workers=4)
        assert 'incremental_from_mtime_ns' not in parallel_fallback
        assert parallel_fallback == collect(temporary, 1, 4, workers=4)
        checks['parallel_incremental_fallback_collection'] = True
        checks['deleted_source_forces_full_collection'] = True
        (temporary / 'thue_retries' / '2_full.txt').unlink()
        quarantined = collect_incremental(temporary, 1, 4, workers=4)
        full_quarantined = collect(temporary, 1, 4, workers=4)
        assert quarantined['conflicts'] == full_quarantined['conflicts'] == []
        assert quarantined['certified_n'] == full_quarantined['certified_n']
        assert quarantined['solution_rows'] == full_quarantined['solution_rows']
        checks['quarantined_conflict_source_removed'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        root = Path(temporary)
        for name in ('root.txt', 'a/two.txt', 'b/one.txt', 'a/nested/ignored.txt', 'a/ignored.log'):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('')
        expected = retry_files(root)
        assert retry_files(root, workers=4) == expected
        assert [str(path.relative_to(root)) for path in expected] == ['a/two.txt', 'b/one.txt', 'root.txt']
        checks['parallel_retry_file_enumeration'] = True
        cutoff = 2000000000000000
        files = retry_files(root, workers=4)
        os.utime(root / 'root.txt', (1, 1))
        os.utime(root / 'a' / 'two.txt', (1, 1))
        expected = modified_retry_paths(files, {'root.txt'}, cutoff)
        assert expected == modified_retry_paths(files, {'root.txt'}, cutoff, workers=4)
        assert [str(path.relative_to(root)) for path in expected] == ['a/two.txt', 'b/one.txt']
        os.utime(root / 'root.txt', ns=(cutoff + 1, cutoff + 1))
        expected = modified_retry_paths(files, {'root.txt'}, cutoff)
        assert expected == modified_retry_paths(files, {'root.txt'}, cutoff, workers=4)
        assert [str(path.relative_to(root)) for path in expected] == ['a/two.txt', 'b/one.txt', 'root.txt']
        checks['parallel_mtime_filter'] = True
        os.utime(root, (1, 1))
        os.utime(root / 'a', (1, 1))
        os.utime(root / 'b', (1, 1))
        os.utime(root / 'root.txt', (1, 1))
        expected = modified_retry_paths(files, {'root.txt'}, cutoff)
        assert modified_retry_paths_by_directory(files, {'root.txt'}, cutoff, workers=4) == expected
        os.utime(root, ns=(cutoff + 1, cutoff + 1))
        expected = modified_retry_paths(files, {'root.txt'}, cutoff)
        fast = modified_retry_paths_by_directory(files, {'root.txt'}, cutoff, workers=4)
        assert set(expected) <= set(fast)
        checks['directory_mtime_filter_atomic_replacement'] = True
        for i in range(6):
            (root / 'dense' / f'old{i}.txt').parent.mkdir(exist_ok=True)
            (root / 'dense' / f'old{i}.txt').write_text('')
            os.utime(root / 'dense' / f'old{i}.txt', (1, 1))
        for i in range(2):
            (root / 'sparse' / f'old{i}.txt').parent.mkdir(exist_ok=True)
            (root / 'sparse' / f'old{i}.txt').write_text('')
            os.utime(root / 'sparse' / f'old{i}.txt', (1, 1))
        (root / 'sparse' / 'new.txt').write_text('')
        os.utime(root / 'sparse' / 'new.txt', (1, 1))
        os.utime(root / 'dense' / 'old5.txt', ns=(cutoff + 1, cutoff + 1))
        os.utime(root / 'dense', ns=(cutoff + 1, cutoff + 1))
        os.utime(root / 'sparse', ns=(cutoff + 1, cutoff + 1))
        files = retry_files(root, workers=4)
        previous = {'root.txt'} | {f'old{i}.txt' for i in range(6)}
        expected = modified_retry_paths(files, previous, cutoff, workers=4)
        statistics = {}
        hybrid = modified_retry_paths_hybrid(files, previous, cutoff, workers=4,
                                             threshold=4, statistics=statistics)
        assert set(expected) <= set(hybrid)
        assert hybrid == modified_retry_paths_hybrid(files, previous, cutoff, workers=1, threshold=4)
        assert modified_retry_paths_hybrid(files, previous, cutoff, workers=4, threshold=1) == expected
        assert {path for path in hybrid if path.parent == root / 'dense'} == {root / 'dense/old5.txt'}
        assert {path for path in hybrid if path.parent == root / 'sparse'} == {
            root / 'sparse/old0.txt', root / 'sparse/old1.txt', root / 'sparse/new.txt'}
        assert statistics['new_paths'] == sum(path.name not in previous for path in files)
        checks['hybrid_dense_file_and_sparse_directory_selection'] = True
        result = subprocess.run([sys.executable, str(ROOT / 'experiments/select_gap_candidates.py'),
                                 '--self-test'], text=True, capture_output=True, timeout=60)
        assert result.returncode == 0 and result.stdout.strip() == 'GAP_SELECTION_SELF_TEST_OK', result.stderr
        checks['parallel_gap_candidate_selection'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        output = Path(temporary) / 'sharded'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_search.py'),
                   '--start', '4', '--limit', '4', '--workers', '1',
                   '--shard-size', '1', '--gp', gp, '--out', str(output)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert (output / 'thue_retries' / '000004' / '4_fullcrt16.txt').is_file()
        collected = collect(output, 4, 4)
        assert collected['complete'] and collected['solution_rows'] == 1
        assert len(retry_files(output / 'thue_retries')) == 1
        result = subprocess.run(command + ['--resume'], text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'initial_certified=1 todo=0' in result.stdout
        result = subprocess.run(command + ['--resume', '--resume-incremental'], text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'initial_certified=1 todo=0' in result.stdout
        checks['sharded_search_collect_resume'] = True
        checks['sharded_incremental_resume'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        for n, extra, tag, expected_count in [(56, ['--reduced'], 'fullreduced', 'reduced_ok'),
                                               (999553, ['--descent', '--reduced'], 'fulldescent', 'descent_ok')]:
            output = Path(temporary) / str(n)
            command = [sys.executable, str(ROOT / 'scripts' / 'run_search.py'),
                       '--start', str(n), '--limit', str(n), '--workers', '1', '--main-timeout', '0',
                       '--shard-size', '1', '--gp', gp, '--out', str(output)] + extra
            result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
            assert result.returncode == 0, result.stdout + result.stderr
            status = json.loads((output / 'status.json').read_text())
            assert status[expected_count] == 1 and status['retry_failed'] == 0, status
            if n == 999553:
                assert status['reduced_ok'] == 0
            directory = f'{n:06d}'
            assert (output / 'thue_retries' / directory / f'{n}_{tag}.txt').is_file()
            assert collect(output, n, n)['complete']
        checks['reduced_scheduler_dispatch'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        manifest = temporary / 'group_manifest.tsv'
        manifest.write_text('1018408 1 1\n')
        output = temporary / 'reduced_group'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_group_search.py'),
                   '--manifest', str(manifest), '--start', '1018408', '--limit', '1018408',
                   '--workers', '1', '--batch-groups', '1', '--group-timeout', '1',
                   '--reduced', '--shard-size', '10000', '--gp', gp, '--out', str(output)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        status = json.loads((output / 'status.json').read_text())
        assert status['group_retry'] == 1 and status['reduced_ok'] == 1 and status['retry_ok'] == 1
        assert (output / 'thue_retries' / '000101' / '1018408_fullreduced.txt').is_file()
        assert collect(output, 1018408, 1018408)['complete']
        checks['reduced_group_fallback'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        manifest = temporary / 'group_manifest.tsv'
        manifest.write_text('999553 1 1\n')
        output = temporary / 'group_sharded'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_group_search.py'),
                   '--manifest', str(manifest), '--start', '999553', '--limit', '999553',
                   '--workers', '1', '--batch-groups', '16', '--group-timeout', '1',
                   '--descent', '--shard-size', '1', '--gp', gp, '--out', str(output)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        raw = output / 'thue_retries' / '999553' / '999553_fulldescent.txt'
        assert raw.is_file()
        assert collect(output, 999553, 999553)['complete']
        assert len(retry_files(output / 'thue_retries')) == 1
        assert len(audit_group_sources(output)) == 3
        result = subprocess.run(command + ['--resume'], text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'initial_certified=1 ' in result.stdout
        checks['group_sharded_fallback_audit_resume'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        manifest = temporary / 'group_manifest.tsv'
        manifest.write_text('999553 1 1\n')
        output = temporary / 'group_descent_v2'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_group_search.py'),
                   '--manifest', str(manifest), '--start', '999553', '--limit', '999553',
                   '--workers', '1', '--batch-groups', '16', '--group-timeout', '1',
                   '--hp-timeout', '1', '--repair-timeout', '1',
                   '--descent-v2', '--descent-v2-timeout', '60', '--gp', gp, '--out', str(output)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        status = json.loads((output / 'status.json').read_text())
        assert status['group_retry'] == 1 and status['descent_v2_ok'] == 1 and status['retry_ok'] == 1
        assert (output / 'thue_retries' / '999553_fulldescentv2.txt').is_file()
        assert len(audit_group_sources(output)) == 3
        assert collect(output, 999553, 999553)['complete']
        checks['descent_v2_last_fallback'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        root = Path(temporary)
        source = root / 'source'
        (source / 'thue_retries' / '000004').mkdir(parents=True)
        (root / 'data').mkdir()
        (root / 'data' / 'cube_solutions.txt').write_text('')

        def write_log(name, text):
            path = source / 'thue_retries' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        write_log('1_full.txt', 'SEARCH_OK 1 cube\nCHUNK_FINISHED 1 1\n')
        write_log('2_full.txt', 'SEARCH_OK 2 base=1 strong=1 ne=0 after=0 time=1\nCHUNK_FINISHED 2 2\n')
        write_log('3_full.txt', 'SOLUTION 3 3 6 D=3 p=3 q=2\nSEARCH_OK 3 base=1 strong=1 ne=1 after=1 time=1\nCHUNK_FINISHED 3 3\n')
        write_log('000004/4_fullcrt16.txt', 'SOLUTION 4 11 20 D=12 p=8 q=5\nSEARCH_OK 4 base=1 strong=1 ne=1 after=1 time=1\nCHUNK_FINISHED 4 4\n')
        assert collect(source, 1, 4)['complete']
        old_root_h = audit_history.ROOT
        old_limit_h = audit_history.LIMIT
        old_root_a = audit_archive.ROOT
        old_argv = sys.argv[:]
        try:
            audit_history.ROOT = root
            audit_history.LIMIT = 4
            sys.argv = ['audit_history.py', '--source-root', str(source), '--out', str(root / 'certificates')]
            audit_history.main()
            audit_archive.ROOT = root
            sys.argv = ['audit_archive.py', '--archive', str(root / 'certificates' / 'original_success_logs.tar.gz'), '--limit', '4']
            audit_archive.main()
            sys.argv = ['audit_history.py', '--source-root', str(source), '--out', str(root / 'parallel_certificates'), '--workers', '2']
            audit_history.main()
            serial_report = json.loads((root / 'certificates' / 'original_evidence_audit.json').read_text())
            parallel_report = json.loads((root / 'parallel_certificates' / 'original_evidence_audit.json').read_text())
            for key in ['certified_n', 'source_kinds', 'strict_bad_logs', 'strict_unresolved_after_recovery',
                        'contradictory_retry_successes', 'noncube_solution_rows', 'archive_members',
                        'archive_uncompressed_bytes']:
                assert parallel_report[key] == serial_report[key], key
            for name in ['certified_n.txt.gz', 'search_index.tsv.gz', 'source_hashes.tsv.gz']:
                assert audit_archive.read_tsv_gzip(root / 'parallel_certificates' / name) == audit_archive.read_tsv_gzip(root / 'certificates' / name)
            with tarfile.open(root / 'certificates' / 'original_success_logs.tar.gz', 'r:gz') as original_tar, tarfile.open(root / 'parallel_certificates' / 'original_success_logs.tar.gz', 'r:gz') as parallel_tar:
                assert set(parallel_tar.getnames()) == set(original_tar.getnames())
            checks['parallel_audit_history_equivalent'] = True
        finally:
            audit_history.ROOT, audit_history.LIMIT, audit_archive.ROOT, sys.argv = old_root_h, old_limit_h, old_root_a, old_argv
        with tarfile.open(root / 'certificates' / 'original_success_logs.tar.gz', 'r:gz') as tar:
            members = tar.getnames()
        assert 'original/thue_retries/000004/4_fullcrt16.txt' in members
        archive_report = json.loads((root / 'certificates' / 'archive_audit.json').read_text())
        assert archive_report['status'] == 'ARCHIVE_AUDIT_OK' and archive_report['certified_n'] == 4
        checks['sharded_archive_end_to_end'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        manifest_rows = []
        for d in range(1, 65):
            if not cube_free(d):
                continue
            m_max = 1
            while d * (m_max + 1) ** 3 <= 64:
                m_max += 1
            for first in range(1, m_max + 1, 8):
                manifest_rows.append((d, first, min(first + 7, m_max)))
        manifest = temporary / 'manifest.tsv'
        manifest.write_text(''.join(f'{d} {first} {last}\n' for d, first, last in manifest_rows))
        output = temporary / 'batched'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_group_search.py'),
                   '--manifest', str(manifest), '--start', '1', '--limit', '64',
                   '--workers', '4', '--batch-groups', '16', '--gp', gp, '--out', str(output)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        collection = json.loads((output / 'collection.json').read_text())
        assert collection['complete'] and collection['certified_n'] == 64
        assert read_rows(output / 'solutions.tsv') == {row for row in expected_small if row[0] <= 64}
        raw_files = list((output / 'thue_groups').glob('*.txt'))
        assert len(raw_files) == (len(manifest_rows) + 15) // 16
        audit_group_sources(output)
        (output / 'certified_n.txt').unlink()
        result = subprocess.run(command + ['--resume'], text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'RAW_LOGS_RECOLLECTED certified=64' in result.stdout
        assert json.loads((output / 'collection.json').read_text())['complete']
        checks['batched_scheduler_and_raw_resume'] = {'certified': 64, 'raw_files': len(raw_files)}

        output = temporary / 'descent_batched'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_group_search.py'),
                   '--manifest', str(manifest), '--start', '1', '--limit', '64',
                   '--workers', '4', '--batch-groups', '4', '--group-script', 'thue_group_descent.gp',
                   '--collect-workers', '2', '--shard-size', '10000', '--gp', gp, '--out', str(output)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        collection = json.loads((output / 'collection.json').read_text())
        assert collection['complete'] and collection['certified_n'] == 64
        assert read_rows(output / 'solutions.tsv') == {row for row in expected_small if row[0] <= 64}
        audit_group_sources(output)
        result = subprocess.run(command + ['--resume', '--resume-index-only'], text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'INDEX_ONLY_RECOVERY certified=64' in result.stdout
        assert json.loads((output / 'collection.json').read_text())['complete']
        checks['descent_batched_scheduler_and_index_resume'] = {'certified': 64}

        delayed = temporary / 'delayed_gp.py'
        delayed.write_text('#!/usr/bin/env python3\nimport os\nimport sys\nimport time\n\ntime.sleep(2)\ngp = os.environ["REAL_GP"]\nos.execv(gp, [gp] + sys.argv[1:])\n')
        delayed.chmod(0o755)
        delayed_output = temporary / 'timeout'
        command = [sys.executable, str(ROOT / 'scripts' / 'run_group_search.py'),
                   '--manifest', str(manifest), '--start', '3', '--limit', '3',
                   '--workers', '2', '--batch-groups', '16', '--gp', str(delayed),
                   '--group-timeout', '1', '--out', str(delayed_output)]
        env = os.environ.copy()
        env['REAL_GP'] = gp
        result = subprocess.run(command, env=env, text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        status = json.loads((delayed_output / 'status.json').read_text())
        assert status['group_ok'] == 0 and status['group_retry'] == 1 and status['retry_ok'] == 1
        assert json.loads((delayed_output / 'collection.json').read_text())['complete']
        audit_group_sources(delayed_output)
        checks['batch_timeout_requires_fallback'] = True
    try:
        sections('CHUNK_FINISHED 1 2\n')
    except ValueError:
        checks['group_rejects_range_only_marker'] = True
    else:
        raise AssertionError('range-only group marker was accepted')
    for script in ['thue_crt.gp', 'thue_crt_descent.gp', 'thue_crt_reduced.gp']:
        result = run_gp(gp, script, 1, 10000000, numsplit=16,
                        nlist='[' + ','.join(map(str, good_n)) + ']', timeout=args.timeout)
        solutions = parse_solutions(result.stdout)
        verify_solutions(solutions)
        assert result.returncode == 0 and solutions == strict
        assert 'ERROR' not in result.stdout and 'SEARCH_UNRESOLVED' not in result.stdout
        assert 'CHUNK_FINISHED 1 10000000' in result.stdout
        for n in good_n:
            assert f'SEARCH_OK {n} ' in result.stdout
        checks[f'{script}_all_noncube_good'] = {'n': len(good_n), 'solutions': len(solutions)}
    result = run_gp(gp, 'thue_group_descent.gp', 1, 10000000, numsplit=16,
                    nlist='[' + ','.join(map(str, good_n)) + ']', timeout=args.timeout)
    grouped, unterminated = sections(result.stdout)
    solutions = parse_solutions(result.stdout)
    verify_solutions(solutions)
    assert result.returncode == 0 and not unterminated and set(grouped) == set(good_n)
    assert all(single_success(grouped[n], n) for n in good_n)
    assert solutions == strict
    checks['thue_group_descent.gp_all_noncube_good'] = {'n': len(good_n), 'solutions': len(solutions)}
    cached = [3, 24, 81, 192, 3, 24]
    result = run_gp(gp, 'thue_crt.gp', 1, 200, numsplit=16,
                    nlist='[' + ','.join(map(str, cached)) + ']', timeout=args.timeout)
    assert result.returncode == 0
    assert parse_solutions(result.stdout) == {(3, 3, 6)}
    for n in set(cached):
        assert f'SEARCH_OK {n} ' in result.stdout
    assert 'ERROR' not in result.stdout and 'SEARCH_UNRESOLVED' not in result.stdout
    checks['cube_free_cache'] = cached
    for n in [74561, 92592, 92626]:
        result = run_gp(gp, 'thue_balanced.gp', n, n, numsplit=32, timeout=args.timeout)
        assert result.returncode == 0, (n, result.stderr[-1000:])
        assert single_success(result.stdout, n), (n, result.stdout[-1000:])
        verify_solutions(parse_solutions(result.stdout))
        checks[f'balanced_numeric_fallback_{n}'] = True
    for mode, expected in [('COUNTONLY', 'FILTER_OK 3 '), ('DLIST', 'PARTIAL_OK 3 ')]:
        env = gp_environment(3, 3, numsplit=16)
        if mode == 'COUNTONLY':
            env['COUNTONLY'] = '1'
        else:
            env['DLIST'] = '[3]'
        result = subprocess.run(gp_command(gp, 'thue_crt.gp'), env=env, cwd=ROOT,
                                text=True, capture_output=True, timeout=args.timeout)
        assert expected in result.stdout and 'SEARCH_OK 3 ' not in result.stdout
        assert not single_success(result.stdout, 3)
        checks[f'{mode.lower()}_is_not_certificate'] = True
    env = gp_environment(27, 27, numsplit=16)
    env['CUBELIMIT'] = '8'
    result = subprocess.run(gp_command(gp, 'thue_crt.gp'), env=env, cwd=ROOT,
                            text=True, capture_output=True, timeout=args.timeout)
    assert 'SEARCH_UNRESOLVED 27 cube_requires_independent_scan' in result.stdout
    assert not single_success(result.stdout, 27)
    checks['uncertified_cube_range_is_not_assumed'] = True
    env = gp_environment(0, 0, numsplit=16)
    result = subprocess.run(gp_command(gp, 'thue_crt.gp'), env=env, cwd=ROOT,
                            text=True, capture_output=True, timeout=args.timeout)
    assert 'N_ERROR 0 ' in result.stdout and 'SEARCH_OK 0 ' not in result.stdout
    assert not single_success(result.stdout, 0)
    checks['nonpositive_input_rejected'] = True
    valid = 'SOLUTION 3 3 6 D=3 p=3 q=2\nSEARCH_OK 3 base=1 strong=1 ne=1 after=1 time=1\nCHUNK_FINISHED 3 3\n'
    invalid_outputs = [
        valid.replace('SOLUTION 3 3 6', 'SOLUTION 3 -1/2 0'),
        valid.replace('SOLUTION 3 3 6', 'SOLUTION 3 1 2'),
        valid.replace('SOLUTION 3 3 6', 'SOLUTION 3 -3 0'),
        valid.replace('CHUNK_FINISHED', 'N_ERROR 3 e_USER []\nCHUNK_FINISHED'),
        valid + 'CHUNK_FINISHED 3 3\n',
        valid.replace('time=1\n', 'time=1\nSEARCH_OK 3 base=1 strong=1 ne=1 after=1 time=2\n'),
    ]
    assert single_success(valid, 3)
    assert all(not single_success(text, 3) for text in invalid_outputs)
    assert gp_stderr_is_clean('  ***   Warning: increasing stack size.\n')
    assert not gp_stderr_is_clean('  ***   syntax error, unexpected end of file.\n')
    with tarfile.open(ROOT / 'certificates' / 'live_source_quarantine.tar.gz') as archive:
        quarantined_log = archive.extractfile('1580699_fulldescent.log').read().decode()
    assert not gp_stderr_is_clean(quarantined_log)
    checks['malformed_or_duplicate_certificates_rejected'] = len(invalid_outputs)
    checks['gp_stderr_error_rejected'] = True
    import threading
    import verify_results
    from concurrent.futures import ThreadPoolExecutor
    cube_text = ''.join(f'n={n} k={k} y={y}\n'
                        for n, k, y in verify_results.cube_rows(ROOT / 'data/cube_solutions.txt') if n <= 1000)
    cube_barrier = threading.Barrier(4)

    def concurrent_cube_run(command, **kwargs):
        cube_barrier.wait(timeout=20)
        return subprocess.CompletedProcess(command, 0, stdout=cube_text)

    with patch.object(verify_results.subprocess, 'run', side_effect=concurrent_cube_run):
        with ThreadPoolExecutor(max_workers=4) as pool:
            cube_results = list(pool.map(
                lambda _: verify_results.validate_cube_proof(cube_limit=1000), range(8)))
    assert all(result == cube_results[0] for result in cube_results)
    assert not list((ROOT / 'certificates').glob('cube_rerun_10.txt.*'))
    checks['concurrent_cube_rerun_atomic_replacement'] = True
    import run_gpu_batch_worker as gpu_worker
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        command_seen = []

        def fake_gpu_run(command, **kwargs):
            command_seen.extend(command)
            kwargs['stdout'].write(valid)
            return subprocess.CompletedProcess(command, 0)

        argv = ['run_gpu_batch_worker.py', '--start', '3', '--end', '3', '--device', '0',
                '--batch-size', '1', '--out', temporary, '--no-global-evidence',
                '--gp-stack-size', '123456789']
        with patch.object(gpu_worker, 'validate_cube_proof', return_value=[]), \
                patch.object(gpu_worker, 'resolve_gp', return_value='/gp'), \
                patch.object(gpu_worker.subprocess, 'run', side_effect=fake_gpu_run), \
                patch.object(sys, 'argv', argv):
            gpu_worker.main()
        assert command_seen[:4] == ['/gp', '-s', '123456789', '-q']
        record = json.loads((Path(temporary) / 'gpu_batch_raw/reports_device0.jsonl').read_text())
        assert record['status'] == 'GPU_BATCH_COMPLETE' and record['gp_stack_size'] == 123456789
        assert record['gp_stack_max_size'] == 8000000000
        original = (ROOT / 'experiments' / record['source_solver']).read_bytes()
        derived = Path(command_seen[-1]).read_bytes()
        assert derived == original.replace(b'default(parisizemax,1000000000);',
                                          b'default(parisizemax,8000000000);', 1)
        assert hashlib.sha256(original).hexdigest() == record['source_script_sha256']
        assert hashlib.sha256(derived).hexdigest() == record['script_sha256']
        assert parse_solutions(
            (Path(temporary) / 'thue_retries/000000/3_fullgpubatch.txt').read_text()) == {(3, 3, 6)}
    checks['gpu_worker_explicit_stack_size'] = True
    candidate_gpu_solver = os.environ.get('REGRESSION_GPU_WORKER_SOLVER')
    if candidate_gpu_solver:
        with TemporaryDirectory(dir=ROOT / 'work') as temporary:
            command_seen = []

            def candidate_gpu_run(command, **kwargs):
                command_seen.extend(command)
                kwargs['stdout'].write(valid)
                return subprocess.CompletedProcess(command, 0)

            argv = ['run_gpu_batch_worker.py', '--start', '3', '--end', '3', '--device', '0',
                    '--batch-size', '1', '--out', temporary, '--no-global-evidence',
                    '--gp-stack-size', '123456789', '--solver', candidate_gpu_solver]
            with patch.object(gpu_worker, 'validate_cube_proof', return_value=[]), \
                    patch.object(gpu_worker, 'resolve_gp', return_value='/gp'), \
                    patch.object(gpu_worker.subprocess, 'run', side_effect=candidate_gpu_run), \
                    patch.object(sys, 'argv', argv):
                gpu_worker.main()
            record = json.loads((Path(temporary) / 'gpu_batch_raw/reports_device0.jsonl').read_text())
            assert record['status'] == 'GPU_BATCH_COMPLETE' and record['source_solver'] == candidate_gpu_solver
            original = (ROOT / 'experiments' / candidate_gpu_solver).read_bytes()
            derived = Path(command_seen[-1]).read_bytes()
            assert derived == original.replace(b'default(parisizemax,1000000000);',
                                              b'default(parisizemax,8000000000);', 1)
            assert hashlib.sha256(original).hexdigest() == record['source_script_sha256']
            assert hashlib.sha256(derived).hexdigest() == record['script_sha256']
            assert parse_solutions(
                (Path(temporary) / 'thue_retries/000000/3_fullgpubatch.txt').read_text()) == {(3, 3, 6)}
        checks['gpu_worker_candidate_solver'] = {
            'solver': candidate_gpu_solver, 'source_script_sha256': record['source_script_sha256']}
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        evidence = temporary / 'evidence.json'
        evidence.write_text(json.dumps({'start': 1, 'limit': 5, 'generation': 'first',
                                       'certified_intervals': [[3, 3]]}))
        calls = []

        def concurrent_gpu_run(command, **kwargs):
            n = int(kwargs['env']['NMIN'])
            calls.append(n)
            assert n == 4
            kwargs['stdout'].write('SOLUTION 4 11 20\nSEARCH_OK 4 base=1 strong=1 ne=1 after=1 time=1\n'
                                   'CHUNK_FINISHED 4 4\n')
            evidence.write_text(json.dumps({'start': 1, 'limit': 5, 'generation': 'second',
                                           'certified_intervals': [[3, 5]]}))
            return subprocess.CompletedProcess(command, 0)

        argv = ['run_gpu_batch_worker.py', '--start', '3', '--end', '5', '--device', '0',
                '--batch-size', '1', '--out', str(temporary), '--global-evidence', str(evidence)]
        with patch.object(gpu_worker, 'validate_cube_proof', return_value=[]), \
                patch.object(gpu_worker, 'resolve_gp', return_value='/gp'), \
                patch.object(gpu_worker.subprocess, 'run', side_effect=concurrent_gpu_run), \
                patch.object(sys, 'argv', argv):
            gpu_worker.main()
        assert calls == [4]
        status = json.loads((temporary / 'gpu_worker_0_status.json').read_text())
        assert status['counts'] == {'batches': 1, 'certified': 1, 'unresolved': 0,
                                   'skipped': 2, 'global_evidence_skipped': 2}
        assert status['global_evidence_generation'] == 'second'
        record = json.loads((temporary / 'gpu_batch_raw/reports_device0.jsonl').read_text())
        assert record['ns'] == [4] and record['global_evidence_generation'] == 'first'
    checks['gpu_global_evidence_refreshed_each_batch'] = True
    low = json.loads((ROOT / 'work/gpu_stack_cpu_9001523.json').read_text())
    assert low['unresolved_n'] == [9001523] and not low['complete_n']
    assert 'N_ERROR 9001523 e_STACK' in (ROOT / low['results'][0]['proof']).read_text()
    high = json.loads((ROOT / 'work/gpu_highstack_cpu_9001523.json').read_text())
    assert high['complete_n'] == [9001523] and high['unresolved_n'] == []
    result = high['results'][0]
    assert result['solver'] == 'experiments/thue_crt_selective_inverse_descent_cuberoot_8g.gp'
    assert result['solutions'] == [] and not result['reused_existing']
    proof = ROOT / result['certificate']
    _, solutions, actions = supplementary_evidence.retry_actions(proof, 9001523, 9001523)
    assert actions and all(valid for valid, _, _ in actions) and not solutions
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == result['certificate_sha256']
    assert (ROOT / result['solver']).read_bytes().startswith(b'default(parisizemax,8000000000);')
    checks['highstack_9001523_complete_badness'] = True
    from certify_ideal_gcd_composite import certify as certify_ideal_gcd_composite
    ideal = certify_ideal_gcd_composite(
        9128209, [8], ROOT / 'work/balanced_branch_queue_9128209.json',
        ROOT / 'certificates/ideal_gcd_split_9128209.json',
        ROOT / 'work/forward_cuberoot/thue_retries/000912/9128209_fullIdealGCD.txt')
    assert ideal['covered'] == 104 and ideal['thue_solved_branches'] == 103
    assert ideal['ideal_crt_gcd_branches'] == 1 and ideal['solutions'] == []
    assert len(ideal['branches']) == 13 and ideal['time'] == 3454668
    assert ideal['certificate_sha256'] == '5156fe0e738fe0e7f78abeec5477239781427d736724511f825b82252e7fb077'
    _, solutions, actions = supplementary_evidence.retry_actions(
        ROOT / ideal['certificate'], 9128209, 9128209)
    assert actions and all(valid for valid, _, _ in actions) and not solutions
    checks['ideal_gcd_9128209_complete_badness'] = True
    from certify_ideal_gcd_general_basis import validate_general_case
    general = validate_general_case(
        5479921, 8, ROOT / 'work/ideal_gcd_5479921_D8_replay.txt',
        ROOT / 'work/5479921_D8_ideal_reps_general_basis.txt')
    assert general['status'] == 'IDEAL_CRT_GCD_GENERAL_BASIS_NO_PRIMITIVE_SOLUTIONS_NOT_A_CLASSIFICATION'
    assert general['maximal_order_basis'] == '[1, x, 1/3*x^2 + 1/3*x + 1/3]'
    assert not general['power_integral_basis'] and general['surviving_representatives'] == [2]
    general_split = certify_ideal_gcd_composite(
        5479921, [8, 27, 216], ROOT / 'work/balanced_branch_queue_5479921.json',
        ROOT / 'certificates/ideal_gcd_split_5479921.json',
        ROOT / 'work/forward_cuberoot/thue_retries/000547/5479921_fullIdealGCD.txt',
        case_validator=validate_general_case)
    assert general_split['covered'] == 197 and general_split['thue_solved_branches'] == 194
    assert general_split['ideal_crt_gcd_branches'] == 3 and general_split['solutions'] == []
    assert len(general_split['branches']) == 25 and general_split['time'] == 1402574
    assert len(general_split['ideal_gcd_branch_certificates']) == 3
    assert general_split['certificate_sha256'] == '25174b99cc851453bdbf08d3b9ced72f08dbee070b9844f107f401ba4cec7100'
    _, solutions, actions = supplementary_evidence.retry_actions(
        ROOT / general_split['certificate'], 5479921, 5479921)
    assert actions and all(valid for valid, _, _ in actions) and not solutions
    checks['ideal_gcd_general_basis_5479921_complete_badness'] = True
    from certify_gp213_balanced_split import validate_certificate as validate_gp213_certificate
    gp213 = validate_gp213_certificate(5465087, 681472)
    assert gp213['branches'] == 7
    assert gp213['certificate_sha256'] == 'cc3c799760b4484f024aca52e156334eb8a3e90116fdcc62ac0af4c3b0a96c6f'
    gp213_record = json.loads((ROOT / 'certificates/balanced_gp213_split_5465087.json').read_text())
    assert gp213_record['alternative_gp_version'] == '2.13.3'
    assert {key: gp213_record[key] for key in ('base', 'strong', 'ne', 'after', 'time')} == {
        'base': 144, 'strong': 45, 'ne': 305, 'after': 5, 'time': 1036037}
    assert gp213_record['solutions'] == []
    _, solutions, actions = supplementary_evidence.retry_actions(
        ROOT / gp213_record['certificate'], 5465087, 5465087)
    assert actions and all(valid for valid, _, _ in actions) and not solutions
    checks['gp213_5465087_complete_badness'] = True
    report_5467391 = json.loads((ROOT / 'work/mordell_5467391_effort100.json').read_text())['results'][0]
    assert report_5467391['status'] == 'COMPLETE_MORDELL_FRONTIER_PROOF'
    assert report_5467391['newly_adopted'] and report_5467391['solutions'] == []
    assert report_5467391['primary_sha256'] == 'acb03448ab23707c965f36b6b64f70582329f8cf571834008f7c1d8480d68e31'
    manifest_5467391 = json.loads((ROOT / 'certificates/mordell_solver_5467391_selective.json').read_text())
    assert manifest_5467391['all_classes_excluded'] and manifest_5467391['verified_table_count'] == 1
    curve_5467391 = manifest_5467391['curves'][0]
    assert curve_5467391['K'] == 7682035334832 and curve_5467391['integral_points'] == []
    assert curve_5467391['rank_bounds'] == [1, 1] and curve_5467391['saturation_index'] == 1
    source_5467391 = ROOT / manifest_5467391['source_proof']
    _, solutions, actions = supplementary_evidence.retry_actions(
        ROOT / report_5467391['primary_certificate'], 5467391, 5467391)
    assert actions and all(valid for valid, _, _ in actions) and not solutions
    smoke_5467391 = json.loads((ROOT / 'work/mordell_solver_5467391_selective_smoke.json').read_text())
    assert smoke_5467391['complete_n'] == [3, 4, 20] and not smoke_5467391['unresolved_n']
    actual_5467391 = {tuple(row) for item in smoke_5467391['results'] for row in item['solutions']}
    assert actual_5467391 == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['mordell_5467391_complete_badness'] = True
    from mordell_fallback_common import analyze
    for n in (9003119, 9625601, 9877713):
        result = json.loads((ROOT / f'work/mordell_{n}_external_proof.json').read_text())
        assert result['status'] == 'COMPLETE_EXTERNAL_MORDELL_PROOF' and result['newly_adopted']
        assert result['solutions'] == []
        manifest = json.loads((ROOT / f'certificates/mordell_solver_{n}_selective.json').read_text())
        assert manifest['all_classes_excluded'] and manifest['verified_table_count'] > 0
        source = ROOT / result['source_snapshot']
        assert analyze(n, source)['all_classes_excluded']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == manifest['source_proof_sha256']
        for key in ('certificate', 'primary_certificate'):
            proof = ROOT / result[key]
            _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
            assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert hashlib.sha256((ROOT / result['certificate']).read_bytes()).hexdigest() == result['certificate_sha256']
        assert hashlib.sha256((ROOT / result['primary_certificate']).read_bytes()).hexdigest() == result['primary_sha256']
        assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
        smoke = json.loads((ROOT / f'work/mordell_solver_{n}_selective_smoke.json').read_text())
        assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
        actual = {tuple(row) for item in smoke['results'] for row in item['solutions']}
        assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
        checks[f'external_mordell_{n}_complete_badness'] = True
    command = gp_command(gp, 'thue_crt.gp')
    snapshot = Path(command[-1])
    source = ROOT / 'src' / 'thue_crt.gp'
    assert snapshot.parent.name == hashlib.sha256(source.read_bytes()).hexdigest()
    assert snapshot.read_bytes() == source.read_bytes()
    checks['immutable_gp_source_snapshot'] = True
    import gp_common
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'src').mkdir()
        fake_source = temporary / 'src' / 'thue_crt.gp'
        fake_source.write_text('checkn(n)=n;\n')
        original_root = gp_common.ROOT
        original_read_bytes = Path.read_bytes
        original_write_bytes = Path.write_bytes
        try:
            gp_common.ROOT = temporary
            stat = fake_source.stat()
            fake_snapshot = gp_common.gp_snapshot(fake_source.name, stat.st_mtime_ns, stat.st_size)
            assert fake_snapshot.read_bytes() == fake_source.read_bytes()
            assert fake_snapshot.parent.name == hashlib.sha256(fake_source.read_bytes()).hexdigest()

            def torn_read(path):
                data = original_read_bytes(path)
                if path == fake_source:
                    original_write_bytes(fake_source, data + b'\n')
                    return data[:len(data) // 2]
                return data

            Path.read_bytes = torn_read
            stat = fake_source.stat()
            try:
                gp_common.gp_snapshot(fake_source.name, stat.st_mtime_ns, stat.st_size)
            except RuntimeError:
                pass
            else:
                raise AssertionError('torn source read was accepted')
        finally:
            Path.read_bytes = original_read_bytes
            gp_common.ROOT = original_root
    checks['gp_source_race_rejected'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'ns.txt').write_text('3\n4\n')
        output = temporary / 'revalidated'
        result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'revalidate_ns.py'),
                                 '--n-file', str(temporary / 'ns.txt'), '--out', str(output),
                                 '--workers', '2', '--timeout', str(args.timeout), '--gp', gp],
                                text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        report = json.loads((output / 'results.json').read_text())
        assert len(report) == 2 and all(item['certified'] for item in report)
        assert all(gp_stderr_is_clean(Path(item['attempts'][-1]['stderr']).read_text()) for item in report)
        checks['explicit_n_revalidation'] = 2
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        fake = temporary / 'fake_gp'
        fake.write_text('#!/usr/bin/env python3\nimport os\nn=os.environ["NMIN"]\nprint(f"SEARCH_OK {n} base=0 strong=0 ne=0 after=0 time=0")\nprint(f"CHUNK_FINISHED {n} {n}")\nprint("  ***   syntax error, unexpected end of file", file=__import__("sys").stderr)\n')
        fake.chmod(0o755)
        output = temporary / 'out'
        result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'run_search.py'),
                                 '--start', '3', '--limit', '3', '--workers', '1', '--gp', str(fake),
                                 '--main-timeout', '1', '--hp-timeout', '1', '--repair-timeout', '1',
                                 '--out', str(output)], text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode != 0
        report = json.loads((output / 'collection.json').read_text())
        assert not report['complete'] and report['conflicts']
        checks['scheduler_and_collector_reject_gp_stderr'] = True
    import importlib
    frontier_scheduler = importlib.import_module(os.environ.get(
        'REGRESSION_FRONTIER_SCHEDULER', 'run_frontier_reproof_scheduler'))
    if os.environ.get('REGRESSION_FRONTIER_SOLVER'):
        frontier_scheduler.SOLVER = ROOT / os.environ['REGRESSION_FRONTIER_SOLVER']
    interval_evidence = {
        'start': 1, 'limit': 120, 'contiguous_prefix': 100,
        'certified_intervals': [[1, 100], [102, 105], [108, 108], [110, 111]],
        'unresolved_sample': [107],
    }
    assert frontier_scheduler.unresolved_candidates(interval_evidence, 4) == [101, 106, 107, 109]
    assert frontier_scheduler.unresolved_candidates(interval_evidence) == [101, 106, 107, 109] + list(range(112, 121))
    assert frontier_scheduler.unresolved_candidates(interval_evidence, 2) == [101, 106]
    checks['frontier_interval_candidate_reconstruction'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary, patch.object(frontier_scheduler, 'ROOT', Path(temporary)):
        temporary = Path(temporary)
        for n, source_tree in zip((101, 102, 103), frontier_scheduler.RAW_PROOF_TREES):
            directory = temporary / source_tree / f'{n // 10000:06d}'
            directory.mkdir(parents=True)
            proof = directory / f'{n}_fulldescent16.txt'
            proof.write_text(f'SEARCH_OK {n} base=1 strong=1 ne=0 after=0 inverted=0 time=1\nCHUNK_FINISHED {n} {n}\n')
            proof.with_suffix('.log').write_text('')
            assert frontier_scheduler.has_complete_raw_proof(n)
        assert not frontier_scheduler.has_complete_raw_proof(104)
    checks['frontier_raw_proof_prefilter'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary, patch.object(frontier_scheduler, 'ROOT', Path(temporary)):
        temporary = Path(temporary)
        (temporary / 'work').mkdir()
        evidence = {'start': 1, 'limit': 1001, 'contiguous_prefix': 0,
                    'certified_intervals': [], 'complete': False, 'conflicts': []}
        (temporary / 'work/global_evidence.json').write_text(json.dumps(evidence))
        argv = ['run_frontier_reproof_scheduler.py', '--workers', '1', '--dry-run',
                '--collect-interval', '5', '--collect-timeout', '60',
                '--report', str(temporary / 'work/report.json')]
        from contextlib import redirect_stdout
        from io import StringIO
        output = StringIO()
        with patch.object(frontier_scheduler, 'has_complete_raw_proof', side_effect=lambda n: n <= 1000), \
             patch.object(frontier_scheduler, 'SOLVER', Path(temporary) / 'solver.gp'), \
             patch.object(frontier_scheduler, 'external_jobs', return_value=[]), \
             patch.object(sys, 'argv', argv), redirect_stdout(output):
            frontier_scheduler.main()
        assert json.loads(output.getvalue())['selected_n'] == [1001]
        for previous_solver, expected_selected, expected_deferred in [
                ('solver.gp', [], [1001]), ('src/thue_crt_joint_descent_v53_cuberoot.gp', [1001], [])]:
            (temporary / 'work/report.json').write_text(json.dumps({
                'solver': previous_solver, 'unresolved_n': [1001]}))
            retry_output = StringIO()
            with patch.object(frontier_scheduler, 'has_complete_raw_proof', side_effect=lambda n: n <= 1000), \
                 patch.object(frontier_scheduler, 'SOLVER', Path(temporary) / 'solver.gp'), \
                 patch.object(frontier_scheduler, 'external_jobs', return_value=[]), \
                 patch.object(sys, 'argv', argv), redirect_stdout(retry_output):
                frontier_scheduler.main()
            retry = json.loads(retry_output.getvalue())
            assert retry['selected_n'] == expected_selected
            assert retry['deferred_n'] == expected_deferred
        (temporary / 'work/report.json').unlink()
    checks['frontier_scan_beyond_initial_1000'] = True
    checks['frontier_new_solver_retries_inherited_failures'] = True
    from threading import Event
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'work').mkdir()
        evidence_path = temporary / 'work/global_evidence.json'
        evidence_path.write_text(json.dumps({'complete': False, 'conflicts': [], 'unresolved_sample': [107]}))
        report_path = temporary / 'work/frontier_continuous_reproof.json'
        collection_started = Event()
        release_collection = Event()
        collection_calls = []
        proof_times = []
        collection_times = []

        def slow_collection(timeout):
            assert timeout == 3600
            collection_calls.append(time.monotonic())
            collection_started.set()
            assert release_collection.wait(10)
            evidence_path.write_text(json.dumps({'complete': True, 'conflicts': [], 'unresolved_sample': []}))
            collection_times.append(time.monotonic())

        def quick_reproof(n, out, timeout, archive_root, solver, precision, allow_inverted):
            assert (n, timeout, precision, allow_inverted) == (107, 3600, 0, True)
            target = archive_root / f'{n // 10000:06d}/{n}_fullCuberoot.txt'
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('scheduler test reservation\n')
            proof_times.append(time.monotonic())
            return {'n': n, 'status': 'COMPLETE_CUBEROOT_PROOF', 'certificate': str(target), 'solutions': []}

        def short_sleep(seconds):
            if collection_started.is_set():
                release_collection.set()
            Event().wait(0.001)

        with patch.object(frontier_scheduler, 'ROOT', temporary), \
                patch.object(frontier_scheduler, 'SOLVER', temporary / 'solver.gp'), \
                patch.object(frontier_scheduler, 'collect_evidence', side_effect=slow_collection), \
                patch.object(frontier_scheduler, 'reprove', side_effect=quick_reproof), \
                patch.object(frontier_scheduler, 'external_jobs', return_value=[]), \
                patch.object(frontier_scheduler.time, 'sleep', side_effect=short_sleep), \
                patch.object(sys, 'argv', ['run_frontier_reproof_scheduler.py', '--workers', '1',
                                           '--timeout', '3600', '--collect-timeout', '3600',
                                           '--collect-interval', '5', '--report', str(report_path)]):
            frontier_scheduler.main()
        assert len(collection_calls) == 1 and len(proof_times) == 1 and len(collection_times) == 1
        assert proof_times[0] < collection_times[0]
        report = json.loads(report_path.read_text())
        assert report['status'] == 'FINISHED_ALL_INPUT_N_CERTIFIED'
        assert report['complete_n'] == [107] and not report['unresolved_n']
        assert not report['collection_active'] and report['last_collection_error'] is None
    checks['frontier_scheduler_nonblocking_collection'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'work').mkdir()
        evidence_path = temporary / 'work/global_evidence.json'
        evidence_path.write_text(json.dumps({'complete': False, 'conflicts': [], 'unresolved_sample': [107]}))
        report_path = temporary / 'work/frontier_continuous_reproof.json'
        clock = [0.0]
        collection_calls = []
        collection_done = Event()
        scanned = []

        def flaky_collection(timeout):
            assert timeout == 3600
            collection_calls.append(clock[0])
            if len(collection_calls) == 1:
                evidence_path.write_text(json.dumps({'complete': False, 'conflicts': [],
                                                     'unresolved_sample': [108]}))
                collection_done.set()
                raise subprocess.TimeoutExpired('collect_supplementary_evidence', timeout)
            collection_done.clear()
            running = json.loads(report_path.read_text())
            assert 'timed out' in running['last_collection_error']
            evidence_path.write_text(json.dumps({'complete': True, 'conflicts': [],
                                                 'unresolved_sample': []}))
            collection_done.set()

        def complete_raw(n):
            scanned.append(n)
            return True

        def short_sleep(seconds):
            if collection_calls and not collection_done.is_set():
                assert collection_done.wait(1)
            clock[0] += seconds

        with patch.object(frontier_scheduler, 'ROOT', temporary), \
                patch.object(frontier_scheduler, 'SOLVER', temporary / 'solver.gp'), \
                patch.object(frontier_scheduler, 'collect_evidence', side_effect=flaky_collection), \
                patch.object(frontier_scheduler, 'has_complete_raw_proof', side_effect=complete_raw), \
                patch.object(frontier_scheduler, 'external_jobs', return_value=[]), \
                patch.object(frontier_scheduler.time, 'monotonic', side_effect=lambda: clock[0]), \
                patch.object(frontier_scheduler.time, 'sleep', side_effect=short_sleep), \
                patch.object(sys, 'argv', ['run_frontier_reproof_scheduler.py', '--workers', '1',
                                           '--timeout', '3600', '--collect-timeout', '3600',
                                           '--collect-interval', '5', '--report', str(report_path)]):
            frontier_scheduler.main()
        assert len(collection_calls) == 2
        assert collection_calls[1] - collection_calls[0] >= 5
        first_refreshed = scanned.index(108)
        assert set(scanned[:first_refreshed]) == {107}
        assert set(scanned[first_refreshed:]) == {108}
        report = json.loads(report_path.read_text())
        assert report['status'] == 'FINISHED_ALL_INPUT_N_CERTIFIED'
        assert not report['collection_active'] and report['last_collection_error'] is None
    checks['frontier_scheduler_refresh_after_collection_failure'] = True
    checks['frontier_scheduler_collection_interval_after_completion'] = True
    from audit_class1_field_pilot import audit as audit_class1_field_pilot, EXPECTED_DERIVED
    class1_pilot = audit_class1_field_pilot()
    assert class1_pilot['baseline_good_n'] == 166
    assert class1_pilot['baseline_noncube_n'] == 23
    assert class1_pilot['baseline_noncube_solution_rows'] == 26
    from audit_general_primitive import audit as audit_general_primitive, EXPECTED_GENERAL, PRODUCTION
    general_primitive = audit_general_primitive()
    assert general_primitive['baseline_noncube_good_n'] == 23
    assert general_primitive['baseline_noncube_solution_rows'] == 26
    from audit_certified_ind1_all5 import audit as audit_certified_ind1_all5, EXPECTED_IND1, PRODUCTION_IND1
    certified_ind1 = audit_certified_ind1_all5()
    assert certified_ind1['baseline_noncube_good_n'] == 23
    assert certified_ind1['baseline_noncube_solution_rows'] == 26
    from audit_certified_ind1_reg2000 import audit as audit_certified_ind1_reg2000, EXPECTED_REG2000, PRODUCTION_REG2000
    reg2000 = audit_certified_ind1_reg2000()
    assert reg2000['baseline_noncube_good_n'] == 23
    assert reg2000['baseline_noncube_solution_rows'] == 26
    from audit_certified_cached_large_reg import (audit as audit_certified_cached_large_reg,
                                                   EXPECTED_CACHED_LARGE_REG, PRODUCTION_CACHED_LARGE_REG)
    cached_large_reg = audit_certified_cached_large_reg()
    assert cached_large_reg['baseline_noncube_good_n'] == 23
    assert cached_large_reg['baseline_noncube_solution_rows'] == 26
    joint_manifest = json.loads((ROOT / os.environ.get('REGRESSION_JOINT_MANIFEST', 'certificates/joint_descent_v78_solver.json')).read_text())
    joint_solver = ROOT / joint_manifest['solver']
    assert hashlib.sha256(joint_solver.read_bytes()).hexdigest() == joint_manifest['solver_sha256']
    assert hashlib.sha256(frontier_scheduler.SOLVER.read_bytes()).hexdigest() == joint_manifest['solver_sha256']
    assert frontier_scheduler.SOLVER == joint_solver
    checks['class1_unconditional_field_pilot'] = {'good_n': 23, 'solution_rows': 26, 'total_good_n': 166}
    checks['frontier_scheduler_class1_solver_source'] = EXPECTED_DERIVED
    checks['general_primitive_sieve'] = {'good_n': 23, 'solution_rows': 26, 'complete_badness_proof': 5538833}
    checks['frontier_scheduler_general_primitive_solver_source'] = EXPECTED_GENERAL
    checks['certified_ind1_all5'] = {'good_n': 23, 'solution_rows': 26, 'fresh_proofs': 23, 'certification_timeout_seconds': 5}
    checks['frontier_scheduler_certified_ind1_all5_solver_source'] = EXPECTED_IND1
    checks['certified_ind1_reg2000'] = {'good_n': 23, 'solution_rows': 26, 'fresh_proofs': 23, 'regulator_limit': 2000}
    checks['certified_cached_large_reg'] = {'good_n': 23, 'solution_rows': 26, 'fresh_proofs': 23,
                                           'paired_fields': 12, 'paired_cached_wins': 10,
                                           'paired_aggregate_speed_ratio': cached_large_reg['paired_aggregate_speed_ratio']}
    checks['certified_cached_large_reg_baseline_solver_source'] = EXPECTED_CACHED_LARGE_REG
    checks['frontier_scheduler_joint_descent_solver_source'] = joint_manifest['solver_sha256']
    actual_solvers = ['thue_crt_descent_cuberoot.gp', 'thue_crt_descent_v2_cuberoot.gp', 'thue_crt_reduced_cuberoot.gp']
    if main_cuberoot_override:
        actual_solvers.append(override_path.name)
    for solver in actual_solvers:
        output = ROOT / 'work' / f'regression_actual_{solver}'
        result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'check_cube_descent.py'),
                                 '--solver', solver, '--even', '--max-delta', '100',
                                 '--out', str(output), '--timeout', str(args.timeout)],
                                text=True, capture_output=True, timeout=args.timeout)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'integer_classes=35 c_gt1=6 noninteger_c=1' in result.stdout
        checks[f'{solver}_actual_classes'] = {'cases': 43, 'integer_classes': 35,
                                               'c_gt1': 6, 'noninteger_c': 1}
    old_output = ROOT / 'work' / 'regression_actual_old_descent'
    result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'check_cube_descent.py'),
                             '--solver', 'thue_crt_descent_pre_coprime.gp', '--even', '--max-delta', '100',
                             '--out', str(old_output), '--timeout', str(args.timeout)],
                            text=True, capture_output=True, timeout=args.timeout)
    assert result.returncode != 0 and '[3, 3, 37, 27]' in (old_output / 'descent_actual_solutions.txt').read_text()
    checks['old_descent_rejected_by_actual_classes'] = True
    timing = 'status: COMPLETE\nstart_utc=2026-01-01T00:00:00Z\nend_utc=2026-01-01T01:01:01.250Z\ntotal_seconds=3661.25\n'
    assert validate_timing(timing) == 3661.25
    for invalid in [timing.replace('3661.25\n', '3662\n'), timing.replace('status: COMPLETE', 'status: RUNNING'),
                    timing.replace('end_utc=', 'end=')]:
        try:
            validate_timing(invalid)
        except AssertionError:
            pass
        else:
            raise AssertionError('invalid timing was accepted')
    try:
        validate_timing((ROOT / 'certificates' / 'timing.txt').read_text())
    except AssertionError:
        checks['incomplete_timing_rejected'] = True
    else:
        checks['complete_timing_validated'] = True
    checks['timing_arithmetic_validation'] = True
    checks['solver_switch_provenance'] = validate_solver_change()
    checks['coprime_descent_provenance'] = validate_coprime_change()
    checks['cfix_revalidation'] = validate_cfix_revalidation()
    checks['prefix_1200000_continuous_certificate'] = validate_prefix_1200000()
    checks['live_source_incident_repaired'] = validate_live_source_incident()
    checks['k363_integral_table_upgrade'] = validate_k363_change()
    checks['k1058065200_integral_table_upgrade'] = validate_k1058065200_change()
    checks['k8112_integral_table_upgrade'] = validate_k8112_change()
    checks['h1_filter_upgrade'] = validate_h1_change()
    checks['possiblem_lut_upgrade'] = validate_lut_change(require_smoke=False)
    checks['k529200_integral_table_upgrade'] = validate_k529200_change(require_smoke=False)
    checks['lut_mutable_incident_quarantine'] = validate_lut_mutable_incident()
    checks['balanced_split_positive_witness'] = validate_balanced_split_certificate(3)
    assert parse_solutions((ROOT / 'work/thue_retries/000000/3_fullbalancedsplit.txt').read_text()) == {(3, 3, 6)}
    checks['balanced_split_23_branch_badness_proof'] = validate_balanced_split_certificate(3539761)
    certificate_9000721 = json.loads((ROOT / 'certificates/balanced_split_9000721.json').read_text())
    assert certificate_9000721['solutions'] == []
    assert {key: certificate_9000721[key] for key in ('base', 'strong', 'ne', 'after', 'time')} == {
        'base': 72, 'strong': 47, 'ne': 457, 'after': 3, 'time': 2403360}
    checks['balanced_split_9000721_complete_badness'] = validate_balanced_split_certificate(9000721)
    with patch.object(balanced_branch_queue, 'complete_sources', lambda n: []), \
         patch.object(sys, 'argv', ['run_balanced_branch_queue.py', '--n', '3', '--workers', '2',
                                   '--timeout', '60', '--resume', '--out',
                                   'work/balanced_branch_queue_3_restore_smoke.json']):
        balanced_branch_queue.main()
    resumed = json.loads((ROOT / 'work/balanced_branch_queue_3_restore_smoke.json').read_text())
    assert resumed['resume'] and resumed['complete_branches'] == [3]
    assert all(row['resumed_existing'] for row in resumed['results'])
    assert resumed['results'][0]['solutions'] == [[3, 3, 6]]
    checks['balanced_branch_resume_preserves_evidence'] = validate_balanced_split_certificate(3)
    with patch.object(balanced_branch_queue, 'complete_sources', lambda n: []), \
         patch.object(sys, 'argv', ['run_balanced_branch_queue.py', '--n', '4', '--workers', '2',
                                   '--timeout', '60', '--leading-singles', '1', '--group-size', '8',
                                   '--resume', '--out', 'work/balanced_branch_queue_4_leading_single_smoke.json']):
        balanced_branch_queue.main()
    leading = json.loads((ROOT / 'work/balanced_branch_queue_4_leading_single_smoke.json').read_text())
    assert leading['leading_singles'] == 1 and leading['complete_branches'] == [12]
    assert leading['results'][0]['D'] == 12 and leading['results'][0]['resumed_existing']
    assert leading['results'][0]['solutions'] == [[4, 11, 20]]
    checks['balanced_leading_single_preserves_witness'] = validate_balanced_split_certificate(4)
    from certify_balanced_split import validate_branch, validate_group_branch
    gp_realprecision_command = balanced_branch_queue.gp_realprecision_command
    with TemporaryDirectory(dir=ROOT / 'work') as temporary, patch('certify_balanced_split.ROOT', Path(temporary)):
        temporary = Path(temporary)
        (temporary / 'work').mkdir()
        proof_text = ('PARTIAL_OK 3 D_values=[3] base=1 strong=1 ne=1 after=1 inverted=0 time=1\n'
                      'SOLUTION 3 3 6 D=3 p=9 q=3\nCHUNK_FINISHED 3 3\n')
        (temporary / 'work/balanced_3_D3.txt').write_text(proof_text)
        (temporary / 'work/balanced_3_D3.log').write_text('')
        (temporary / 'work/balanced_group_3_D3_last3.txt').write_text(proof_text)
        (temporary / 'work/balanced_group_3_D3_last3.log').write_text('')
        assert validate_branch(3, 3, None)['solutions'] == [(3, 3, 6)]
        assert validate_group_branch(3, [3], None)['solutions'] == [(3, 3, 6)]
        legacy_text = proof_text.replace(' inverted=0', '')
        (temporary / 'work/balanced_3_D3.txt').write_text(legacy_text)
        (temporary / 'work/balanced_group_3_D3_last3.txt').write_text(legacy_text)
        assert validate_branch(3, 3, None)['solutions'] == [(3, 3, 6)]
        assert validate_group_branch(3, [3], None)['solutions'] == [(3, 3, 6)]
    checks['optional_inverted_partial_branch_format'] = True
    checks['legacy_partial_branch_format_without_inverted'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        script = Path(temporary) / 'precision.gp'
        script.write_text('print(default(realprecision))\n')
        command = gp_realprecision_command(gp, script, 512)
        assert '-p' not in command
        result = subprocess.run(command, text=True, capture_output=True, timeout=30)
        assert result.returncode == 0 and result.stdout.strip().isdigit(), result.stderr
        assert int(result.stdout) >= 512
    checks['balanced_branch_realprecision_command'] = True
    checks['balanced_group_positive_witness'] = validate_balanced_split_certificate(4)
    checks['balanced_group_size8'] = validate_balanced_split_certificate(24)
    checks['balanced_split_172_branch_badness_proof'] = validate_balanced_split_certificate(3558001)
    checks['balanced_group_after0'] = audit_balanced_group(
        3574745, [28, 756, 1351, 1855, 3780, 10017, 36477, 46305],
        ROOT / 'work/balanced_3574745_group8_after0.txt', 34.838)
    checks['balanced_group_mixed'] = audit_balanced_group(
        3574745, [28, 756, 1351, 1855, 3780, 9261, 10017, 36477],
        ROOT / 'work/balanced_3574745_group8_valid.txt', 485.171)
    checks['curve_pair_3624641_complete_badness'] = validate_curve_pair_3624641()
    from review_project import validate_high_precision_3650401
    checks['high_precision_3650401'] = validate_high_precision_3650401()
    from review_project import validate_curve_pair_3677185
    checks['curve_pair_3677185_complete_badness'] = validate_curve_pair_3677185()
    from review_new_cube_fallbacks import validate_recent_curve_experiments, validate_quotient_filters
    checks['recent_cube_family_complete_dual_paths'] = validate_recent_curve_experiments()
    checks['quotient_and_cubic_local_filters'] = validate_quotient_filters(gp)
    from review_progress import run_review_operations
    operations = [('a', lambda: 1, True), ('b', lambda: 2, True), ('serial', lambda: 3, False)]
    assert run_review_operations(operations, 1) == run_review_operations(operations, 4)
    assert run_review_operations(operations, 1) == run_review_operations(operations, 2, 'process')
    checks['review_progress_operation_order'] = True
    from review_project import validate_review_progress_backends
    checks['review_progress_backends'] = validate_review_progress_backends()
    from review_project import validate_mordell_cuberoot_fix
    checks['mordell_cuberoot_fix'] = validate_mordell_cuberoot_fix()
    from review_queue_supplement import review_supplement
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        queue = ROOT / 'work/big_rank_queue_bi_16.json'
        out = temporary / 'historical_incomplete_supplement.json'
        base_path = temporary / 'historical_incomplete_review.json'
        base_path.write_text('base review placeholder')
        base = {'requested_count': 16, 'newly_certified': 9, 'complete_comparison': 1,
                'already_certified': 5, 'unresolved': 1, 'class_certificate_required': 0,
                'queue_finished': False,
                'reviewed': [{'n': 3624641, 'status': 'unresolved_not_a_certificate'}]}
        previous = {'status': 'QUEUE_SUPPLEMENT_INCOMPLETE_NOT_A_RANGE_CLASSIFICATION',
                    'queue_report': str(queue.relative_to(ROOT)),
                    'queue_report_sha256': hashlib.sha256(queue.read_bytes()).hexdigest(),
                    'base_review': str(base_path.relative_to(ROOT)),
                    'base_review_sha256': hashlib.sha256(base_path.read_bytes()).hexdigest(),
                    'requested_count': 16, 'raw_newly_certified': 9, 'raw_complete_comparison': 1,
                    'raw_already_certified': 5, 'raw_unresolved': 1,
                    'raw_class_certificate_required': 0, 'raw_queue_finished': False,
                    'supplements': [{'n': 3624641, 'raw_status': 'unresolved_not_a_certificate',
                                     'current_unresolved': True}],
                    'all_requested_have_complete_certificate': False,
                    'supplement_finished': False, 'unresolved_after_supplement': [3624641],
                    'whole_range_classification': False}
        out.write_text(json.dumps(previous, indent=2) + '\n')
        with patch('review_queue_supplement.review_queue', return_value=base), \
             patch('review_queue_supplement.complete_sources',
                   side_effect=AssertionError('current sources must not rewrite historical incomplete reports')):
            assert review_supplement(queue, out) == previous
    checks['historical_incomplete_supplement_immutable'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        source = temporary / 'source'
        retries = source / 'thue_retries'
        retries.mkdir(parents=True)
        proof = retries / '3_full.txt'
        proof.write_text('SOLUTION 3 3 6 D=3 p=3 q=2\nSEARCH_OK 3 base=1 strong=1 ne=0 after=0 time=1\nCHUNK_FINISHED 3 3\n')
        proof.with_suffix('.log').write_text('')
        initial, certified, solutions = supplementary_evidence.collect_sources([source], 3, 4, workers=2)
        initial['source_roots'] = [str(source.relative_to(ROOT))]
        output = temporary / 'evidence.json'
        supplementary_evidence.commit_checkpoint(output, initial, certified, solutions)
        baseline = json.loads(output.read_text())
        baseline_bytes = output.read_bytes()
        assert supplementary_evidence.digest(ROOT / baseline['evidence_index']) == baseline['evidence_index_sha256']
        proof = retries / '4_full.txt'
        proof.write_text('SOLUTION 4 11 20 D=12 p=3 q=2\nSEARCH_OK 4 base=1 strong=1 ne=0 after=0 time=1\nCHUNK_FINISHED 4 4\n')
        proof.with_suffix('.log').write_text('')
        timestamp = output.stat().st_mtime_ns + 1000000
        os.utime(proof, ns=(timestamp, timestamp))
        os.utime(proof.with_suffix('.log'), ns=(timestamp, timestamp))
        with patch.dict(os.environ, {'CHECKPOINT_APPEND': '0'}):
            updated, certified, solutions = supplementary_evidence.collect_incremental(output, [source], workers=2)
        atomic_text = supplementary_evidence.atomic_text

        def interrupted_commit(path, text):
            if Path(path) == output:
                raise TimeoutError('simulated interrupted checkpoint commit')
            return atomic_text(path, text)

        with patch.object(supplementary_evidence, 'atomic_text', side_effect=interrupted_commit):
            try:
                supplementary_evidence.commit_checkpoint(output, updated, certified, solutions, baseline)
            except TimeoutError:
                pass
            else:
                raise AssertionError('interrupted checkpoint commit was not exercised')
        assert output.read_bytes() == baseline_bytes
        assert supplementary_evidence.digest(ROOT / baseline['evidence_index']) == baseline['evidence_index_sha256']
        supplementary_evidence.commit_checkpoint(output, updated, certified, solutions, baseline)
        validated = supplementary_evidence.validate_checkpoint(output)
        assert validated['complete'] and validated['certified_n'] == 2 and validated['solution_rows'] == 2
        assert not (ROOT / baseline['evidence_index']).exists()
        aliased = json.loads(output.read_text())
        supplementary_evidence.commit_checkpoint(output, aliased, certified, solutions, aliased)
        validated = supplementary_evidence.validate_checkpoint(output)
        assert validated['complete'] and validated['certified_n'] == 2
        fallback_source = temporary / 'fallback_source'
        fallback_retries = fallback_source / 'thue_retries'
        fallback_retries.mkdir(parents=True)
        fallback_proof = fallback_retries / '3_full.txt'
        fallback_proof.write_text('CUBE_DESCENT_DEFER n=3 delta=2 tested=200001\nSEARCH_OK 3 base=1 strong=1 ne=0 after=0 time=1\nCHUNK_FINISHED 3 3\n')
        fallback_proof.with_suffix('.log').write_text('')
        _, fallback_certified, _ = supplementary_evidence.collect_sources([fallback_source], 3, 3, workers=1)
        assert set(fallback_certified) == {3}
        checks['supplemental_checkpoint_atomic_recovery'] = validated['certified_n']
        checks['collector_retains_complete_fallback_after_optional_deferral'] = True
        block_file = temporary / 'digest-block.bin'
        block_file.write_bytes(bytes(range(256)) * 32769)
        assert supplementary_evidence.digest(block_file) == hashlib.sha256(block_file.read_bytes()).hexdigest()
        checks['checkpoint_streaming_digest'] = block_file.stat().st_size
        root_a = temporary / 'checkpoint_a'
        root_b = temporary / 'checkpoint_b'
        for source_root in (root_a, root_b):
            (source_root / 'thue_retries' / '000000').mkdir(parents=True)

        def write_checkpoint_proof(source_root, n, k, y, label):
            proof = source_root / f'thue_retries/000000/{n}_{label}.txt'
            proof.write_text(f'SOLUTION {n} {k} {y} D=3 p=3 q=2\nSEARCH_OK {n} base=1 strong=1 ne=0 after=0 time=1\nCHUNK_FINISHED {n} {n}\n')
            proof.with_suffix('.log').write_text('')
            return proof

        write_checkpoint_proof(root_a, 3, 3, 6, 'full')
        initial, certified, solutions = supplementary_evidence.collect_sources([root_a], 3, 4, workers=1)
        initial['source_roots'] = [str(root_a.relative_to(ROOT))]
        checkpoint = temporary / 'duplicate_checkpoint.json'
        supplementary_evidence.commit_checkpoint(checkpoint, initial, certified, solutions)
        alternate = write_checkpoint_proof(root_b, 3, 3, 6, 'alternate')
        fourth = write_checkpoint_proof(root_b, 4, 11, 20, 'full')
        old_timestamp = checkpoint.stat().st_mtime_ns - 5000000000
        for proof in (alternate, fourth):
            os.utime(proof, ns=(old_timestamp, old_timestamp))
            os.utime(proof.with_suffix('.log'), ns=(old_timestamp, old_timestamp))
        previous = json.loads(checkpoint.read_text())
        with patch.dict(os.environ, {'CHECKPOINT_APPEND': '0'}), \
             patch.object(supplementary_evidence, 'retry_actions', wraps=supplementary_evidence.retry_actions) as inspected:
            updated, certified, solutions = supplementary_evidence.collect_incremental(checkpoint, [root_a, root_b], workers=2)
            calls = [Path(call.args[0]).name for call in inspected.call_args_list]
        assert '3_alternate.txt' not in calls and '4_full.txt' in calls
        assert updated['complete'] and updated['new_source_files'] == 1 and len(solutions) == 2
        supplementary_evidence.commit_checkpoint(checkpoint, updated, certified, solutions, previous)
        with patch.dict(os.environ, {'CHECKPOINT_APPEND': '0'}), \
             patch.object(supplementary_evidence, 'retry_actions', wraps=supplementary_evidence.retry_actions) as inspected:
            quiet, certified, solutions = supplementary_evidence.collect_incremental(checkpoint, [root_a, root_b], workers=2)
            assert inspected.call_count == 0
        assert quiet['new_source_files'] == quiet['modified_source_files'] == 0
        new_timestamp = checkpoint.stat().st_mtime_ns + 5000000000
        os.utime(alternate, ns=(new_timestamp, new_timestamp))
        with patch.dict(os.environ, {'CHECKPOINT_APPEND': '0'}), \
             patch.object(supplementary_evidence, 'retry_actions', wraps=supplementary_evidence.retry_actions) as inspected:
            changed, certified, solutions = supplementary_evidence.collect_incremental(checkpoint, [root_a, root_b], workers=2)
            calls = [Path(call.args[0]).name for call in inspected.call_args_list]
        assert '3_alternate.txt' in calls and changed['new_source_files'] == 1
        checks['unchanged_alternate_source_skipping'] = True
    from collect_candidate_checkpoint import merge_candidates
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        source_root = Path(temporary) / 'candidate_source'
        directory = source_root / 'thue_retries/000000'
        directory.mkdir(parents=True)

        def candidate_proof(n):
            result = run_gp(gp, 'thue_crt_reduced_cuberoot.gp', n, n, timeout=args.timeout)
            assert result.returncode == 0 and successful_output(result.stdout, n, n)
            path = directory / f'{n}_fullCuberoot.txt'
            path.write_text(result.stdout)
            path.with_suffix('.log').write_text(result.stderr)
            return path

        for n in range(1, 5):
            candidate_proof(n)
        report, certified, solutions = supplementary_evidence.collect_sources([source_root], 1, 9, workers=2)
        report['source_roots'] = [str(source_root.relative_to(ROOT))]
        checkpoint = Path(temporary) / 'global.json'
        supplementary_evidence.commit_checkpoint(checkpoint, report, certified, solutions, None)
        result = merge_candidates(checkpoint, [candidate_proof(n) for n in range(5, 9)], workers=2)
        assert result['committed'] and result['newly_certified_n'] == 4
        assert result['validation']['certified_n'] == result['validation']['contiguous_prefix'] == 8
        unchanged = merge_candidates(checkpoint, [directory / '1_fullCuberoot.txt'], workers=2)
        assert not unchanged['committed'] and unchanged['candidate_files'] == 0
        assert unchanged['skipped_unchanged_certified'] == 1
        invalid = directory / '9_fullCuberoot.txt'
        invalid.write_text('SEARCH_OK 9 base=0 strong=0 ne=0 after=0 time=1\n')
        invalid.with_suffix('.log').write_text('')
        result = merge_candidates(checkpoint, [invalid], workers=2)
        assert result['validation']['certified_n'] == result['validation']['contiguous_prefix'] == 8
        damaged = directory / '8_fullCuberoot.txt'
        damaged.write_text('')
        result = merge_candidates(checkpoint, [damaged], workers=2)
        assert result['validation']['certified_n'] == result['validation']['contiguous_prefix'] == 7
        assert supplementary_evidence.validate_checkpoint(checkpoint)['contiguous_prefix'] == 7
    checks['candidate_checkpoint_fast_path'] = {'accepted': 4, 'invalid_rejected': True, 'damaged_revoked': True}
    import collect_candidate_checkpoint as candidate_watch
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        proof = temporary / 'proof.txt'
        proof.write_text('SEARCH_OK 3 cube\nCHUNK_FINISHED 3 3\n')
        frontier = temporary / 'frontier.json'
        frontier.write_text(json.dumps({'results': [{'certificate': str(proof.relative_to(ROOT))}]}))
        argv = ['collect_candidate_checkpoint.py', '--from-frontier', str(frontier),
                '--out', str(temporary / 'out.json'), '--watch', '--poll', '300']
        with patch.object(candidate_watch, 'digest') as mocked_digest:
            try:
                candidate_watch.candidate_fingerprint(ROOT.parent / 'outside.txt')
            except ValueError:
                pass
            else:
                raise AssertionError('outside candidate was not rejected before reading')
            mocked_digest.assert_not_called()
        with patch.object(sys, 'argv', argv), \
                patch.object(candidate_watch, 'merge_candidates',
                             return_value={'status': 'TEST', 'rejected_candidates': []}) as merged, \
                patch.object(candidate_watch.time, 'sleep', side_effect=[None, StopIteration]):
            try:
                candidate_watch.main()
            except StopIteration:
                pass
            else:
                raise AssertionError('candidate watch did not stop')
        merged.assert_called_once()
        proof.write_text('SEARCH_OK 3 cube\nCHUNK_FINISHED 3 3\nchanged\n')
        with patch.object(sys, 'argv', argv), \
                patch.object(candidate_watch, 'merge_candidates',
                             return_value={'status': 'TEST', 'rejected_candidates': []}) as merged, \
                patch.object(candidate_watch.time, 'sleep', side_effect=StopIteration):
            try:
                candidate_watch.main()
            except StopIteration:
                pass
            else:
                raise AssertionError('candidate watch did not stop')
        merged.assert_called_once()
        with patch.object(sys, 'argv', argv), \
                patch.object(candidate_watch, 'merge_candidates',
                             return_value={'status': 'TEST', 'rejected_candidates': [{'source': str(proof.relative_to(ROOT))}]}) as merged, \
                patch.object(candidate_watch.time, 'sleep', side_effect=[None, StopIteration]):
            try:
                candidate_watch.main()
            except StopIteration:
                pass
            else:
                raise AssertionError('candidate watch did not stop')
        assert merged.call_count == 2
        with patch.object(sys, 'argv', argv), \
                patch.object(candidate_watch, 'merge_candidates',
                             return_value={'status': 'TEST', 'rejected_candidates': [{'source': 'unrelated_old_failure'}]}) as merged, \
                patch.object(candidate_watch.time, 'sleep', side_effect=[None, StopIteration]):
            try:
                candidate_watch.main()
            except StopIteration:
                pass
            else:
                raise AssertionError('candidate watch did not stop')
        merged.assert_called_once()
    checks['candidate_watch_fingerprint_dedup'] = True
    checks['candidate_watch_unrelated_failures_dedup'] = True
    import collect_raw_complete_checkpoint as raw_complete
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        directory = temporary / 'work/forward_cuberoot/thue_retries/000000'
        directory.mkdir(parents=True)

        def raw_proof(n):
            return (f'SEARCH_OK {n} base=1 strong=1 ne=0 after=0 inverted=0 time=1\n'
                    f'CHUNK_FINISHED {n} {n}\n')

        (directory / '101_fulldescent.txt').write_text(raw_proof(101))
        (directory / '102_fulldescent.txt').write_text(raw_proof(102) + 'THUE_ERROR D=8\n')
        (directory / '103_fulldescent.txt').write_text(raw_proof(103))
        (directory / '104_fulldescent.txt').write_text('SEARCH_OK 104 base=1 strong=1 ne=0 after=0 time=1\n')
        (directory / '105_fulldescent.txt').write_text('CUBE_DESCENT n=105 delta=1 unresolved=[[1, 1, 105, 1]]\n')
        (directory / '106_fulldescent16.txt').write_text(raw_proof(106))
        (directory / '107_fullcrthp.txt').write_text(raw_proof(107))
        (directory / '108_fulldescent16.txt').write_text('SEARCH_UNRESOLVED 108\n')
        (directory / 'not_a_number_fulldescent16.txt').write_text(raw_proof(109))
        evidence = {'limit': 110, 'contiguous_prefix': 100, 'conflicts': [],
                    'certified_intervals': [[1, 100], [103, 103]]}
        selected = raw_complete.complete_candidates(evidence, temporary, 10)
        assert [path.name for path in selected] == ['101_fulldescent.txt', '106_fulldescent16.txt', '107_fullcrthp.txt']
        (temporary / 'work/global_evidence.json').write_text(json.dumps(evidence))
        import io
        from contextlib import redirect_stdout
        with patch.object(raw_complete, 'ROOT', temporary), \
                patch.object(raw_complete, 'merge_candidates', side_effect=AssertionError('dry run must not merge')), \
                patch.object(sys, 'argv', ['collect_raw_complete_checkpoint.py', '--once', '--dry-run',
                                          '--out', str(temporary / 'work/global_evidence.json'),
                                          '--report', str(temporary / 'raw_complete_report.json')]):
            output = io.StringIO()
            with redirect_stdout(output):
                raw_complete.main()
            result = json.loads(output.getvalue())
            assert result['status'] == 'DRY_RUN_NOT_A_CLASSIFICATION'
            assert result['candidate_n'] == [101, 106, 107]
        assert not (temporary / 'raw_complete_report.json').exists()
    checks['raw_complete_candidate_discovery'] = True
    checks['raw_complete_dry_run_preserves_checkpoint'] = True
    checks['raw_complete_all_per_n_suffixes'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        gpu_directory = temporary / 'work/forward_cuberoot_gpu/thue_retries/000000'
        gpu_directory.mkdir(parents=True)
        proof = gpu_directory / '3_fullgpubatch.txt'
        proof.write_text(valid)
        proof.with_suffix('.log').write_text('')
        evidence = {'limit': 10, 'contiguous_prefix': 2, 'conflicts': [],
                    'certified_intervals': [[1, 2]]}
        assert raw_complete.complete_candidates(evidence, temporary, 8) == []
        selected = raw_complete.complete_candidates(
            evidence, temporary, 8, 'work/forward_cuberoot_gpu/thue_retries')
        assert selected == [proof]
        try:
            raw_complete.complete_candidates(evidence, temporary, 10, '../outside')
        except ValueError:
            pass
        else:
            raise AssertionError('an arbitrary source tree was accepted')
        (temporary / 'work/global_evidence.json').write_text(json.dumps(evidence))
        with patch.object(raw_complete, 'ROOT', temporary), \
                patch.object(raw_complete, 'merge_candidates', side_effect=AssertionError('dry run must not merge')), \
                patch.object(sys, 'argv', ['collect_raw_complete_checkpoint.py', '--once', '--dry-run',
                                          '--source-tree', 'work/forward_cuberoot_gpu/thue_retries',
                                          '--out', str(temporary / 'work/global_evidence.json'),
                                          '--report', str(temporary / 'gpu_report.json')]):
            output = io.StringIO()
            with redirect_stdout(output):
                raw_complete.main()
            result = json.loads(output.getvalue())
            assert result['status'] == 'DRY_RUN_NOT_A_CLASSIFICATION' and result['candidate_n'] == [3]
        assert not (temporary / 'gpu_report.json').exists()
    checks['raw_complete_gpu_source_tree'] = True
    import collect_optimistic_checkpoint as optimistic_checkpoint
    from collect_candidate_checkpoint import load_checkpoint
    for repair in (True, False):
        with TemporaryDirectory(dir=ROOT / 'work') as temporary:
            temporary = Path(temporary)
            source_root = temporary / 'optimistic_source'
            directory = source_root / 'thue_retries/000000'
            directory.mkdir(parents=True)

            def write_optimistic_proof(n):
                result = run_gp(gp, 'thue_crt_reduced_cuberoot.gp', n, n, timeout=args.timeout)
                assert result.returncode == 0 and successful_output(result.stdout, n, n)
                path = directory / f'{n}_fulldescent16.txt'
                path.write_text(result.stdout)
                path.with_suffix('.log').write_text(result.stderr)
                return path

            for n in range(1, 7):
                write_optimistic_proof(n)
            report, certified, solutions = supplementary_evidence.collect_sources([source_root], 1, 4, workers=2)
            report['source_roots'] = [str(source_root.relative_to(ROOT))]
            report.update({'limit': 6, 'unresolved_count': 2, 'unresolved_sample': [5, 6],
                           'complete': False, 'whole_range_classification': False})
            checkpoint = temporary / 'global.json'
            supplementary_evidence.commit_checkpoint(checkpoint, report, certified, solutions, None)
            if repair:
                (directory / '5_fulldescent16.txt').write_text(
                    'SEARCH_OK 5 base=1 strong=1 ne=0 after=0 inverted=0 time=1\n')

            def concurrent_writer():
                if repair:
                    write_optimistic_proof(5)
                result = merge_candidates(checkpoint, [directory / '5_fulldescent16.txt',
                                                       directory / '6_fulldescent16.txt'], workers=2)
                assert result['committed'] and result['newly_certified_n'] >= 1
                if not repair:
                    (directory / '5_fulldescent16.txt').write_text('')

            report, validation = optimistic_checkpoint.collect_optimistic(
                checkpoint, [source_root], workers=2, after_scan=concurrent_writer)
            assert validation['certified_n'] == (6 if repair else 5)
            assert validation['contiguous_prefix'] == (6 if repair else 4)
            current_report, current_certified, current_solutions = load_checkpoint(checkpoint)
            assert set(current_certified) == ({1, 2, 3, 4, 5, 6} if repair else {1, 2, 3, 4, 6})
            assert not list(temporary.glob('global.optimistic_*'))
            if repair:
                assert report['complete'] and not report['whole_range_classification']
                checks['optimistic_checkpoint_stale_failure_revalidated'] = True
            else:
                assert not report['complete'] and report['invalid_or_incomplete_candidates']
                checks['optimistic_checkpoint_stale_acceptance_rejected'] = True
    checks['optimistic_checkpoint_concurrent_rebase'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        source_root = temporary / 'optimistic_cli_source'
        directory = source_root / 'thue_retries/000000'
        directory.mkdir(parents=True)
        for n in range(1, 5):
            result = run_gp(gp, 'thue_crt_reduced_cuberoot.gp', n, n, timeout=args.timeout)
            assert result.returncode == 0 and successful_output(result.stdout, n, n)
            path = directory / f'{n}_fulldescent16.txt'
            path.write_text(result.stdout)
            path.with_suffix('.log').write_text(result.stderr)
        report, certified, solutions = supplementary_evidence.collect_sources([source_root], 1, 3, workers=2)
        report['source_roots'] = [str(source_root.relative_to(ROOT))]
        report.update({'limit': 5, 'unresolved_count': 2, 'unresolved_sample': [4, 5],
                       'complete': False, 'whole_range_classification': False})
        checkpoint = temporary / 'global.json'
        supplementary_evidence.commit_checkpoint(checkpoint, report, certified, solutions, None)
        for flag, expected in [(['--no-optimistic'], 4), ([], 5)]:
            if expected == 5:
                result = run_gp(gp, 'thue_crt_reduced_cuberoot.gp', 5, 5, timeout=args.timeout)
                assert result.returncode == 0 and successful_output(result.stdout, 5, 5)
                path = directory / '5_fulldescent16.txt'
                path.write_text(result.stdout)
                path.with_suffix('.log').write_text(result.stderr)
            command = [sys.executable, str(ROOT / 'experiments/collect_supplementary_evidence.py'),
                       '--source-root', str(source_root), '--start', '1', '--limit', '5',
                       '--out', str(checkpoint), '--incremental', '--workers', '2', *flag]
            result = subprocess.run(command, text=True, capture_output=True, timeout=args.timeout)
            assert result.returncode == 0, result.stdout + result.stderr
            current = json.loads(checkpoint.read_text())
            assert current['certified_n'] == current['contiguous_prefix'] == expected
            assert supplementary_evidence.validate_checkpoint(checkpoint)['contiguous_prefix'] == expected
        assert current['source_file_validation'].startswith('incremental sources are validated against an immutable snapshot')
        assert not list(temporary.glob('global.optimistic_*'))
    checks['optimistic_checkpoint_cli_entry'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        source_root = temporary / 'validation_snapshot_source'
        directory = source_root / 'thue_retries/000000'
        directory.mkdir(parents=True)
        for n in range(1, 7):
            result = run_gp(gp, 'thue_crt_reduced_cuberoot.gp', n, n, timeout=args.timeout)
            assert result.returncode == 0 and successful_output(result.stdout, n, n)
            path = directory / f'{n}_fulldescent16.txt'
            path.write_text(result.stdout)
            path.with_suffix('.log').write_text(result.stderr)
        report, certified, solutions = supplementary_evidence.collect_sources([source_root], 1, 4, workers=2)
        report['source_roots'] = [str(source_root.relative_to(ROOT))]
        report.update({'limit': 6, 'unresolved_count': 2, 'unresolved_sample': [5, 6],
                       'complete': False, 'whole_range_classification': False})
        checkpoint = temporary / 'global.json'
        supplementary_evidence.commit_checkpoint(checkpoint, report, certified, solutions, None)
        baseline_generation = report['generation']
        snapshot = supplementary_evidence.validation_snapshot(checkpoint)
        merged = merge_candidates(checkpoint, [directory / '5_fulldescent16.txt'], workers=2)
        assert merged['validation']['contiguous_prefix'] == 5
        validation = supplementary_evidence.validate_snapshot(snapshot, check_source_files=False)
        assert validation['generation'] == baseline_generation
        assert validation['certified_n'] == validation['contiguous_prefix'] == 4
        import fcntl
        original_validate_snapshot = supplementary_evidence.validate_snapshot

        def validate_without_lock(snapshot_path, **kwargs):
            with checkpoint.with_suffix('.lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return original_validate_snapshot(snapshot_path, **kwargs)

        with patch.object(supplementary_evidence, 'validate_snapshot', side_effect=validate_without_lock):
            merged = merge_candidates(checkpoint, [directory / '6_fulldescent16.txt'], workers=2)
        assert merged['validation']['contiguous_prefix'] == 6
        assert not list(temporary.glob('global.validation_*'))
    checks['validation_snapshot_survives_later_commit'] = True
    checks['candidate_validation_runs_outside_lock'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        live = Path(temporary) / 'global_evidence.json'
        live.write_text('{"sentinel": true}\n')
        try:
            supplementary_evidence.validate_snapshot(live)
        except ValueError as error:
            assert 'use validate_checkpoint for a live report' in str(error)
        else:
            raise AssertionError('live report was accepted as a disposable snapshot')
        assert live.is_file() and live.read_text() == '{"sentinel": true}\n'
    checks['live_main_report_snapshot_validation_rejected'] = True
    class_result = subprocess.run([sys.executable, str(ROOT / 'experiments/check_k4945968_class.py')],
                                  text=True, capture_output=True, timeout=args.timeout)
    assert class_result.returncode == 0, class_result.stdout + class_result.stderr
    assert class_result.stdout == (ROOT / 'certificates/K4945968_4900171_class_check.json').read_text()
    proof = ROOT / 'work/forward_cuberoot/thue_retries/000490/4900171_fullCuberoot.txt'
    text = proof.read_text()
    _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 4900171, 4900171)
    assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
    assert text.count('MORDELL_INTEGRAL_TABLE K=4945968 points=2') == 1
    assert 'CUBE_DESCENT n=4900171 delta=107 cases=12 unresolved=[]' in text
    assert 'D=1225043' not in text
    assert 'SEARCH_OK 4900171 base=311 strong=74 ne=61 after=0 inverted=0 time=55690' in text
    reproof = json.loads((ROOT / 'work/K4945968_4900171.json').read_text())
    assert reproof['complete_n'] == [4900171] and not reproof['unresolved_n']
    solver = ROOT / reproof['solver']
    assert reproof['solver_sha256'] == hashlib.sha256(solver.read_bytes()).hexdigest()
    checks['K4945968_4900171_complete_badness'] = True
    class_result = subprocess.run([sys.executable, str(ROOT / 'experiments/check_4920751_curves.py')],
                                  text=True, capture_output=True, timeout=args.timeout)
    assert class_result.returncode == 0, class_result.stdout + class_result.stderr
    classes = json.loads(class_result.stdout)
    assert classes['all_classes_excluded'] and len(classes['classes']) == 10
    assert class_result.stdout == (ROOT / 'certificates/curve_4920751_class_check.json').read_text()
    comparison = json.loads((ROOT / 'certificates/curve_4920751_comparison.json').read_text())
    assert comparison['status'] == 'THREE_COMPLETE_PROOFS_COMPARISON_NOT_A_RANGE_CLASSIFICATION'
    assert [row['curve_tables'] for row in comparison['proofs']] == [5, 9, 10]
    assert [row['after'] for row in comparison['proofs']] == [5, 1, 0]
    for row in comparison['proofs']:
        proof = ROOT / row['certificate']
        text = proof.read_text()
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 4920751, 4920751)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert row['status'] in text
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['certificate_sha256']
        assert hashlib.sha256((ROOT / row['solver']).read_bytes()).hexdigest() == row['solver_sha256']
        if row['curve_tables'] == 10:
            lines = [line for line in text.splitlines() if line.startswith('CUBE_DESCENT n=4920751 ')]
            assert lines and all(line.endswith('unresolved=[]') for line in lines)
            assert all(marker not in text for marker in ('D=2460375', 'D=19683000', 'D=157464'))
    five, nine, ten = comparison['proofs']
    assert comparison['speedups']['five_to_ten_driver'] == five['driver_seconds'] / ten['driver_seconds']
    assert comparison['speedups']['nine_to_ten_driver'] == nine['driver_seconds'] / ten['driver_seconds']
    smoke = json.loads((ROOT / 'work/curve_4920751_all10_smoke.json').read_text())
    assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
    actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['curve_4920751_ten_complete_curve_classes'] = len(classes['classes'])
    checks['curve_4920751_three_complete_proofs'] = True
    from mordell_fallback_common import analyze
    original = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000492/4920751_cuberoot.txt'
    analysis = analyze(4920751, original)
    assert analysis['curve_class_count'] == analysis['complete_curve_table_count'] == 10
    assert analysis['all_classes_excluded'] and not analysis['missing_curve_certificates']
    assert not analysis['unresolved_rank_evidence']
    assert analysis['proof_sha256'] == hashlib.sha256(original.read_bytes()).hexdigest()
    with patch('mordell_fallback_common.load_curve_certificate', return_value=None):
        incomplete = analyze(4920751, original)
    assert not incomplete['all_classes_excluded'] and len(incomplete['missing_curve_certificates']) == 10
    checks['generic_mordell_analysis_ten_classes'] = True
    checks['generic_mordell_missing_certificates_rejected'] = True
    original_496 = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000496/4961153_cuberoot.txt'
    analysis_496 = analyze(4961153, original_496)
    assert analysis_496['curve_class_count'] == analysis_496['complete_curve_table_count'] == 2
    assert analysis_496['all_classes_excluded'] and not analysis_496['missing_curve_certificates']
    comparison_496 = json.loads((ROOT / 'certificates/curve_4961153_comparison.json').read_text())
    assert comparison_496['baseline_is_complete_certificate']
    assert comparison_496['curve_classes'] == [12533808, 28201068]
    for key in ('baseline', 'two_curve_tables'):
        row = comparison_496[key]
        proof = ROOT / row['certificate']
        text = proof.read_text()
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 4961153, 4961153)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert row['status'] in text
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['certificate_sha256']
        assert hashlib.sha256((ROOT / row['solver']).read_bytes()).hexdigest() == row['solver_sha256']
    assert 'D=343 ' not in (ROOT / comparison_496['two_curve_tables']['certificate']).read_text()
    assert 'D=21952 ' not in (ROOT / comparison_496['two_curve_tables']['certificate']).read_text()
    assert comparison_496['speedups']['driver'] == comparison_496['baseline']['seconds'] / comparison_496['two_curve_tables']['seconds']
    assert comparison_496['speedups']['gp'] == comparison_496['baseline']['gp_time_ms'] / comparison_496['two_curve_tables']['gp_time_ms']
    smoke_496 = json.loads((ROOT / 'work/curve_4961153_smoke.json').read_text())
    assert smoke_496['complete_n'] == [3, 4, 20] and not smoke_496['unresolved_n']
    actual = {tuple(row) for result in smoke_496['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['curve_4961153_two_complete_curve_classes'] = len(comparison_496['curve_classes'])
    checks['curve_4961153_complete_speedup_comparison'] = True
    original_498 = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000498/4983551_cuberoot.txt'
    analysis_498 = analyze(4983551, original_498)
    assert analysis_498['curve_class_count'] == 4
    assert set(analysis_498['unresolved_rank_evidence']) == {33728991267, 303560921403, 4856974742448}
    assert not analysis_498['all_classes_excluded']
    assert {303560921403, 4856974742448} <= set(analysis_498['missing_curve_certificates'])
    checks['generic_mordell_incomplete_rank_rejected'] = True
    original_500 = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000500/5002255_cuberoot.txt'
    analysis_500 = analyze(5002255, original_500)
    assert analysis_500['curve_class_count'] == analysis_500['complete_curve_table_count'] == 1
    assert analysis_500['all_classes_excluded'] and not analysis_500['missing_curve_certificates']
    alias_500 = analysis_500['classes'][0]['curve_certificate']
    assert alias_500['certificate'] == 'certificates/mordell_K85258683_5002255_integral.json'
    assert hashlib.sha256((ROOT / 'certificates/mordell_K85258683_integral.json').read_bytes()).hexdigest() == '02f724b1715532547ccad227967312929349ff6cc00de5a3b57a6de70c516411'
    assert hashlib.sha256((ROOT / 'certificates/mordell_K85258683_integral_sage.txt').read_bytes()).hexdigest() == '7eeb9e33649cce194a870daec597c808d8cfbe9afd329b12d2eacfa0169035ce'
    comparison_500 = json.loads((ROOT / 'certificates/curve_5002255_comparison.json').read_text())
    assert alias_500['certificate'] == comparison_500['curve_certificate']
    assert alias_500['certificate_sha256'] == comparison_500['curve_certificate_sha256']
    assert comparison_500['analyzer_report_sha256'] == hashlib.sha256((ROOT / 'work/mordell_fallback_5002255_analysis.json').read_bytes()).hexdigest()
    checks['curve_5002255_alias_and_legacy_evidence'] = True
    comparison_500 = json.loads((ROOT / 'certificates/curve_5002255_comparison.json').read_text())
    assert comparison_500['baseline_is_complete_certificate']
    assert comparison_500['curve_K'] == 85258683
    curve_500 = ROOT / comparison_500['curve_certificate']
    assert hashlib.sha256(curve_500.read_bytes()).hexdigest() == comparison_500['curve_certificate_sha256']
    for key in ('baseline', 'empty_curve_table'):
        row = comparison_500[key]
        proof = ROOT / row['certificate']
        text = proof.read_text()
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 5002255, 5002255)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert row['status'] in text
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['certificate_sha256']
        assert hashlib.sha256((ROOT / row['solver']).read_bytes()).hexdigest() == row['solver_sha256']
    text_500 = (ROOT / comparison_500['empty_curve_table']['certificate']).read_text()
    assert text_500.count('MORDELL_INTEGRAL_TABLE K=85258683 points=0') == 1
    assert 'CUBE_DESCENT n=5002255 delta=2 cases=24 unresolved=[]' in text_500
    assert 'D=8 ' not in text_500
    assert comparison_500['speedups']['driver'] == comparison_500['baseline']['seconds'] / comparison_500['empty_curve_table']['seconds']
    assert comparison_500['speedups']['gp'] == comparison_500['baseline']['gp_time_ms'] / comparison_500['empty_curve_table']['gp_time_ms']
    smoke_500 = json.loads((ROOT / 'work/curve_5002255_smoke.json').read_text())
    assert smoke_500['complete_n'] == [3, 4, 20] and not smoke_500['unresolved_n']
    actual = {tuple(row) for result in smoke_500['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['curve_5002255_empty_integral_class'] = True
    checks['curve_5002255_complete_speedup_comparison'] = True
    original_502 = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000502/5026321_cuberoot.txt'
    analysis_502 = analyze(5026321, original_502)
    assert analysis_502['curve_class_count'] == 5 and analysis_502['complete_curve_table_count'] == 4
    assert analysis_502['all_classes_excluded'] and not analysis_502['missing_curve_certificates']
    assert not analysis_502['unresolved_rank_evidence']
    for row in analysis_502['classes']:
        assert row['curve_certificate']['certificate'].endswith('_5026321_integral.json')
        certificate = ROOT / row['curve_certificate']['certificate']
        assert hashlib.sha256(certificate.read_bytes()).hexdigest() == row['curve_certificate']['certificate_sha256']
    proof = ROOT / 'work/forward_cuberoot/thue_retries/000502/5026321_fullCuberoot.txt'
    text = proof.read_text()
    _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 5026321, 5026321)
    assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
    assert 'CUBE_DESCENT_DEFER ' not in text
    assert 'SEARCH_OK 5026321 base=2749 strong=1057 ne=31090 after=0 inverted=0 time=131109' in text
    report = json.loads((ROOT / 'work/curve_5026321_proof.json').read_text())
    assert report['complete_n'] == [5026321] and not report['unresolved_n']
    solver = ROOT / report['solver']
    assert report['solver_sha256'] == hashlib.sha256(solver.read_bytes()).hexdigest()
    adoption = json.loads((ROOT / 'work/curve_5026321_adoption.json').read_text())
    assert adoption['adopted'] and adoption['certificate_sha256'] == hashlib.sha256(proof.read_bytes()).hexdigest()
    smoke_502 = json.loads((ROOT / 'work/curve_5026321_smoke.json').read_text())
    assert smoke_502['complete_n'] == [3, 4, 20] and not smoke_502['unresolved_n']
    actual = {tuple(row) for result in smoke_502['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['curve_5026321_four_curve_classes'] = len(analysis_502['classes'])
    checks['curve_5026321_complete_badness'] = True
    original_504 = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000504/5044465_cuberoot.txt'
    analysis_504 = analyze(5044465, original_504)
    assert analysis_504['curve_class_count'] == analysis_504['complete_curve_table_count'] == 2
    assert analysis_504['all_classes_excluded'] and not analysis_504['missing_curve_certificates']
    assert not analysis_504['unresolved_rank_evidence']
    for row in analysis_504['classes']:
        assert row['curve_certificate']['certificate'].endswith('_5044465_integral.json')
        certificate = ROOT / row['curve_certificate']['certificate']
        assert hashlib.sha256(certificate.read_bytes()).hexdigest() == row['curve_certificate']['certificate_sha256']
    comparison_504 = json.loads((ROOT / 'certificates/curve_5044465_comparison.json').read_text())
    assert comparison_504['baseline_is_complete_certificate']
    for key in ('baseline', 'two_curve_tables'):
        row = comparison_504[key]
        proof = ROOT / row['certificate']
        text = proof.read_text()
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 5044465, 5044465)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert row['status'] in text
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['certificate_sha256']
        assert hashlib.sha256((ROOT / row['solver']).read_bytes()).hexdigest() == row['solver_sha256']
    text_504 = (ROOT / comparison_504['two_curve_tables']['certificate']).read_text()
    assert text_504.count('MORDELL_INTEGRAL_TABLE K=2061723 points=0') == 1
    assert text_504.count('MORDELL_INTEGRAL_TABLE K=296888112 points=2') == 1
    assert 'D=8 ' not in text_504 and 'D=27 ' not in text_504
    assert comparison_504['speedups']['driver'] == comparison_504['baseline']['seconds'] / comparison_504['two_curve_tables']['seconds']
    assert comparison_504['speedups']['gp'] == comparison_504['baseline']['gp_time_ms'] / comparison_504['two_curve_tables']['gp_time_ms']
    for curve in comparison_504['curves']:
        assert hashlib.sha256((ROOT / curve['certificate']).read_bytes()).hexdigest() == curve['sha256']
    smoke_504 = json.loads((ROOT / 'work/curve_5044465_smoke.json').read_text())
    assert smoke_504['complete_n'] == [3, 4, 20] and not smoke_504['unresolved_n']
    actual = {tuple(row) for result in smoke_504['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['curve_5044465_two_complete_curve_classes'] = len(comparison_504['curves'])
    checks['curve_5044465_complete_speedup_comparison'] = True
    original_505 = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000505/5054769_cuberoot.txt'
    analysis_505 = analyze(5054769, original_505)
    assert analysis_505['curve_class_count'] == analysis_505['complete_curve_table_count'] == 1
    assert analysis_505['all_classes_excluded'] and not analysis_505['missing_curve_certificates']
    comparison_505 = json.loads((ROOT / 'certificates/curve_5054769_comparison.json').read_text())
    assert comparison_505['baseline_is_complete_certificate']
    assert comparison_505['curve_K'] == 3032003043
    curve_505 = ROOT / comparison_505['curve_certificate']
    assert hashlib.sha256(curve_505.read_bytes()).hexdigest() == comparison_505['curve_certificate_sha256']
    for key in ('baseline', 'empty_curve_table'):
        row = comparison_505[key]
        proof = ROOT / row['certificate']
        text = proof.read_text()
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 5054769, 5054769)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert row['status'] in text
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['certificate_sha256']
        assert hashlib.sha256((ROOT / row['solver']).read_bytes()).hexdigest() == row['solver_sha256']
    text_505 = (ROOT / comparison_505['empty_curve_table']['certificate']).read_text()
    assert text_505.count('MORDELL_INTEGRAL_TABLE K=3032003043 points=0') == 1
    assert 'CUBE_DESCENT n=5054769 delta=2 cases=12 unresolved=[]' in text_505
    assert 'D=8 ' not in text_505
    assert comparison_505['speedups']['driver'] == comparison_505['baseline']['seconds'] / comparison_505['empty_curve_table']['seconds']
    assert comparison_505['speedups']['gp'] == comparison_505['baseline']['gp_time_ms'] / comparison_505['empty_curve_table']['gp_time_ms']
    smoke_505 = json.loads((ROOT / 'work/curve_5054769_smoke.json').read_text())
    assert smoke_505['complete_n'] == [3, 4, 20] and not smoke_505['unresolved_n']
    actual = {tuple(row) for result in smoke_505['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['curve_5054769_empty_integral_class'] = True
    checks['curve_5054769_complete_speedup_comparison'] = True
    from mordell_fallback_common import load_curve_certificate
    for n in (5084421, 5086001):
        original = ROOT / f'work/inverse_alarm_v4_frontier_reproof/{n // 10000:06d}/{n}_cuberoot.txt'
        analysis = analyze(n, original)
        manifest = json.loads((ROOT / f'certificates/mordell_solver_{n}_selective.json').read_text())
        assert manifest['status'] == 'VERIFIED_MORDELL_SOLVER_NOT_A_CLASSIFICATION'
        assert manifest['all_classes_excluded'] and not manifest['classes_without_certificates']
        assert analysis['all_classes_excluded']
        assert analysis['complete_curve_table_count'] == manifest['verified_table_count']
        solver = ROOT / manifest['solver']
        assert hashlib.sha256(solver.read_bytes()).hexdigest() == manifest['solver_sha256']
        comparison = json.loads((ROOT / f'certificates/curve_{n}_comparison.json').read_text())
        assert comparison['baseline_is_complete_certificate']
        assert comparison['speedups']['driver'] == comparison['baseline']['seconds'] / comparison['verified_curve_tables']['seconds']
        assert comparison['speedups']['gp'] == comparison['baseline']['gp_time_ms'] / comparison['verified_curve_tables']['gp_time_ms']
        for key in ('baseline', 'verified_curve_tables'):
            row = comparison[key]
            proof = ROOT / row['certificate']
            _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
            assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
            assert row['status'] in proof.read_text()
            assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['certificate_sha256']
            assert hashlib.sha256((ROOT / row['solver']).read_bytes()).hexdigest() == row['solver_sha256']
        smoke = json.loads((ROOT / f'work/mordell_solver_{n}_selective_smoke.json').read_text())
        assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
        actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
        assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
        checks[f'curve_{n}_complete_speedup_comparison'] = True
    checks['generic_verified_mordell_builder'] = 2
    frontier_batch = json.loads((ROOT / 'work/mordell_next_frontier_proofs.json').read_text())
    for n in (5088251, 5097169, 5098673, 5100113):
        original = ROOT / f'work/inverse_alarm_v4_frontier_reproof/{n // 10000:06d}/{n}_cuberoot.txt'
        analysis = analyze(n, original)
        manifest = json.loads((ROOT / f'certificates/mordell_solver_{n}_selective.json').read_text())
        assert manifest['all_classes_excluded'] and not manifest['classes_without_certificates']
        assert analysis['all_classes_excluded']
        assert analysis['complete_curve_table_count'] == manifest['verified_table_count']
        result = next(row for row in frontier_batch['results'] if row['n'] == n)
        assert result['status'] == 'COMPLETE_CUBEROOT_PROOF' and not result['solutions']
        proof = ROOT / result['certificate']
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == result['certificate_sha256']
        assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
        smoke = json.loads((ROOT / f'work/mordell_solver_{n}_selective_smoke.json').read_text())
        assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
        actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
        assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
        checks[f'curve_{n}_complete_badness'] = True
    checks['generic_verified_mordell_frontier_proofs'] = 4
    queue_batch = json.loads((ROOT / 'work/mordell_frontier_queue_batch1.json').read_text())
    for n in (5120303, 5123843):
        result = next(row for row in queue_batch['results'] if row['n'] == n)
        assert result['status'] == 'COMPLETE_MORDELL_FRONTIER_PROOF' and not result['solutions']
        for key in ('certificate', 'primary_certificate'):
            proof = ROOT / result[key]
            _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
            assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert hashlib.sha256((ROOT / result['certificate']).read_bytes()).hexdigest() == result['certificate_sha256']
        assert hashlib.sha256((ROOT / result['primary_certificate']).read_bytes()).hexdigest() == result['primary_sha256']
        source = ROOT / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fulldescent.txt'
        assert analyze(n, source)['all_classes_excluded']
        smoke = json.loads((ROOT / f'work/mordell_solver_{n}_selective_smoke.json').read_text())
        assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
        actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
        assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
        checks[f'curve_{n}_queue_complete_badness'] = True
    comparison = json.loads((ROOT / 'certificates/curve_5120303_comparison.json').read_text())
    assert comparison['speedups']['driver'] == comparison['baseline']['seconds'] / comparison['verified_curve_tables']['seconds']
    assert comparison['speedups']['gp'] == comparison['baseline']['gp_time_ms'] / comparison['verified_curve_tables']['gp_time_ms']
    checks['generic_verified_mordell_frontier_queue'] = 2
    from run_mordell_frontier import rank_data as independent_rank_data
    K = 1058922020460649008
    assert independent_rank_data(ROOT / 'work/mordell_5121691_rank.txt', K)[0] == 0
    curve = load_curve_certificate(K, 5121691)
    assert curve['rank_bounds'] == [0, 0] and curve['saturated_basis'] == []
    assert curve['torsion_order'] == curve['saturation_index'] == 1 and not curve['integral_points']
    source = ROOT / 'work/forward_cuberoot/thue_retries/000512/5121691_fulldescent.txt'
    assert analyze(5121691, source)['all_classes_excluded']
    result = json.loads((ROOT / 'work/mordell_solver_5121691_selective_proof.json').read_text())['results'][0]
    assert result['status'] == 'COMPLETE_CUBEROOT_PROOF' and not result['solutions']
    proof = ROOT / result['certificate']
    text = proof.read_text()
    assert f'MORDELL_INTEGRAL_TABLE K={K} points=0' in text
    _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, 5121691, 5121691)
    assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == result['certificate_sha256']
    assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
    smoke = json.loads((ROOT / 'work/mordell_solver_5121691_selective_smoke.json').read_text())
    assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
    actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    comparison = json.loads((ROOT / 'certificates/curve_5121691_comparison.json').read_text())
    assert comparison['speedups']['driver'] == comparison['baseline']['seconds'] / comparison['verified_curve_tables']['seconds']
    assert comparison['speedups']['gp'] == comparison['baseline']['gp_time_ms'] / comparison['verified_curve_tables']['gp_time_ms']
    checks['rank0_large_curve_complete_badness'] = True
    for path, K in [(ROOT / 'work/mordell_5119297_rank.txt', 78621605322627),
                    (ROOT / 'work/mordell_bigK_probe_5120959.txt', 708053969151387)]:
        try:
            independent_rank_data(path, K)
        except ValueError:
            pass
        else:
            raise AssertionError('incomplete rank or missing generators were accepted')
    checks['rank_bounds_or_generator_shortage_rejected'] = True
    import fcntl
    import io
    from contextlib import redirect_stdout
    import run_mordell_frontier as frontier_queue
    import run_mordell_frontier_continuous as frontier_continuous
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        with patch.object(frontier_queue, 'ROOT', temporary):
            directory = temporary / 'work/mordell_frontier_locks'
            directory.mkdir(parents=True)
            with (directory / '999999999.lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                result = frontier_queue.certify(999999999, 1)
                assert result['status'] == 'ACTIVE_IN_CURVE_SCHEDULER_NOT_DUPLICATED'
        evidence = {'complete': False, 'conflicts': [], 'certified_intervals': [],
                    'certified_n': 0, 'contiguous_prefix': 0}
        duplicated = {'active_n': [], 'results': [
            {'n': 5174499, 'status': 'UNRESOLVED_NOT_A_CERTIFICATE'},
            {'n': 5174499, 'status': 'UNRESOLVED_NOT_A_CERTIFICATE'},
        ]}

        def fake_frontier_read(path, *args, **kwargs):
            if path.name == 'global_evidence.json':
                return json.dumps(evidence)
            if path.name == 'frontier_continuous_reproof.json':
                return json.dumps(duplicated)
            raise AssertionError(path)

        with patch.object(frontier_continuous, 'ROOT', temporary), \
                patch.object(frontier_continuous, 'direct_class', return_value=True), \
                patch.object(frontier_continuous, 'source_key', return_value=[]), \
                patch.object(Path, 'read_text', fake_frontier_read), \
                patch.object(sys, 'argv', ['run_mordell_frontier_continuous.py', '--once', '--dry-run',
                                          '--workers', '2', '--report', str(temporary / 'report.json')]):
            output = io.StringIO()
            with redirect_stdout(output):
                frontier_continuous.main()
            assert json.loads(output.getvalue())['selected_n'] == [5174499]
    checks['mordell_frontier_per_n_lock_and_dedup'] = True
    from types import SimpleNamespace
    from run_cuberoot_reproof import reprove
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        calls = []

        def optional_then_strict(command, **kwargs):
            calls.append(kwargs['env']['NOINVERT'])
            if len(calls) == 1:
                kwargs['stdout'].write('CUBE_DESCENT_DEFER n=3 delta=-1 tested=1\nSEARCH_OK 3 cube\nCHUNK_FINISHED 3 3\n')
            else:
                kwargs['stdout'].write('SOLUTION 3 3 6\nSEARCH_OK 3 cube\nCHUNK_FINISHED 3 3\n')
            return SimpleNamespace(returncode=0)

        with patch('run_cuberoot_reproof.subprocess.run', side_effect=optional_then_strict):
            retried = reprove(3, temporary / 'retry_out', 30, temporary / 'retry_archive',
                              ROOT / 'experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g_class1_general_primitive.gp',
                              0, True)
        assert calls == ['0', '1']
        assert retried['status'] == 'COMPLETE_CUBEROOT_PROOF' and retried['allow_inverted'] is False
        assert retried['solutions'] == [[3, 3, 6]]
        attempt = retried['optional_inverted_attempt']
        assert attempt['status'] == 'UNRESOLVED_NOT_A_CERTIFICATE'
        assert attempt['retry_reasons'] == ['CUBE_DESCENT_DEFER ']
        preserved = ROOT / attempt['preserved_proof']
        assert 'CUBE_DESCENT_DEFER ' in preserved.read_text()
        assert (ROOT / retried['certificate']).read_bytes() == (ROOT / retried['proof']).read_bytes()
    checks['reprove_optional_inverted_retries_without_inversion'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        with patch.object(frontier_queue, 'ROOT', temporary):
            directory = temporary / 'work/mordell_frontier_locks'
            directory.mkdir(parents=True)
            lock = (directory / '999999999.lock').open('w')
            fcntl.flock(lock, fcntl.LOCK_EX)
            fd = lock.fileno()
            child = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(30)'], pass_fds=(fd,))
            lock.close()
            try:
                result = frontier_queue.certify(999999999, 1)
                assert result['status'] == 'ACTIVE_IN_CURVE_SCHEDULER_NOT_DUPLICATED'
                with patch('run_cuberoot_reproof.subprocess.run', return_value=SimpleNamespace(returncode=1)) as runner:
                    with patch.dict(os.environ, {'MORDELL_LOCK_FD': str(fd)}):
                        reprove(999999999, temporary / 'proof_out', 1, temporary / 'archive',
                                ROOT / 'experiments/thue_crt_selective_inverse_descent_cuberoot_8g.gp', 0, True)
                    assert runner.call_args.kwargs['pass_fds'] == (fd,)
            finally:
                child.kill()
                child.wait()
            with (directory / '999999999.lock').open('w') as other:
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    checks['mordell_lock_inherited_by_children'] = True
    import run_mordell_raw_continuous as raw_frontier
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        source_directory = temporary / 'work/forward_cuberoot/thue_retries/000000'
        source_directory.mkdir(parents=True)
        marker = 'CUBE_DESCENT n={} delta=1 cases=2 unresolved=[[1, 1, {}, 1]]\n'
        for n in (101, 103, 104, 105, 106, 107):
            (source_directory / f'{n}_fulldescent.txt').write_text(marker.format(n, n))
        (source_directory / '102_fulldescent.txt').write_text(
            'CUBE_DESCENT n=102 delta=1 cases=2 unresolved=[]\n')
        (source_directory / '108_fullCuberoot.txt').write_text(marker.format(108, 108))
        assert frontier_queue.direct_source(108, temporary)[0].name == '108_fullCuberoot.txt'
        inverse_directory = temporary / 'work/inverse_alarm_v4_frontier_reproof/000000'
        inverse_directory.mkdir(parents=True)
        (inverse_directory / '109_cuberoot.txt').write_text('SEARCH_UNRESOLVED 109\n')
        (source_directory / '109_fullCuberoot.txt').write_text(marker.format(109, 109))
        assert frontier_queue.direct_source(109, temporary)[0].name == '109_fullCuberoot.txt'
        (inverse_directory / '110_cuberoot.txt').write_text(marker.format(110, 110))
        (source_directory / '110_fullCuberoot.txt').write_text(marker.format(110, 111))
        (source_directory / '110_fulldescent.txt').write_text(marker.format(110, 112))
        assert frontier_queue.direct_source(110, temporary)[0].name == '110_cuberoot.txt'
        (source_directory / '111_fullCuberoot.txt').write_text(marker.format(111, 111))
        (source_directory / '111_fulldescent.txt').write_text(marker.format(111, 112))
        assert frontier_queue.direct_source(111, temporary)[0].name == '111_fullCuberoot.txt'
        evidence = {'limit': 111, 'contiguous_prefix': 100,
                    'certified_intervals': [[1, 100], [103, 103], [109, 111]]}
        with patch.object(raw_frontier, 'source_key', return_value=['stable']):
            selected = raw_frontier.raw_candidates(evidence, {104}, {107: ['stable']}, {106}, temporary)
            assert selected == [101, 105, 108]
            selected = raw_frontier.raw_candidates(evidence, {104}, {107: ['changed']}, {106}, temporary)
            assert selected == [101, 105, 107, 108]
            selected = raw_frontier.raw_candidates(evidence, {104}, {107: ['stable']}, {101, 106}, temporary)
            assert selected == [105, 108]
        frontier = {'active_n': [104]}
        (temporary / 'work/global_evidence.json').write_text(json.dumps(
            dict(evidence, complete=False, conflicts=[], certified_n=101)))
        (temporary / 'work/frontier_continuous_reproof.json').write_text(json.dumps(frontier))
        with patch.object(raw_frontier, 'ROOT', temporary), \
                patch.object(raw_frontier, 'source_key', return_value=['stable']), \
                patch.dict(os.environ, {'NOCUBEDESCENT': '1'}), \
                patch.object(sys, 'argv', ['run_mordell_raw_continuous.py', '--dry-run', '--once',
                                          '--workers', '2', '--report', str(temporary / 'raw_report.json')]):
            output = io.StringIO()
            with redirect_stdout(output):
                raw_frontier.main()
            assert json.loads(output.getvalue())['selected_n'] == [101, 105]
            for key, value in raw_frontier.SOLVER_ENVIRONMENT.items():
                assert os.environ[key] == value
    assert raw_frontier.SOLVER_ENVIRONMENT['NOCUBEDESCENT'] == '0'
    assert raw_frontier.SOLVER_ENVIRONMENT['NOINVERTEDCUBEDESCENT'] == '1'
    checks['raw_mordell_frontier_discovers_unscheduled_numbers'] = True
    checks['raw_mordell_frontier_explicit_solver_environment'] = True
    checks['raw_mordell_frontier_skips_locally_completed'] = True
    checks['mordell_fullCuberoot_fallback_and_source_priority'] = True
    import watch_certified_duplicates as duplicate_watch
    import shutil
    import signal
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        n = 7052750
        source = ROOT / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fullreduced.txt'
        proof = temporary / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fullreduced.txt'
        proof.parent.mkdir(parents=True)
        shutil.copy(source, proof)
        if source.with_suffix('.log').exists():
            shutil.copy(source.with_suffix('.log'), proof.with_suffix('.log'))
        processes = []
        pgids = set()

        def launch_duplicate():
            target = temporary / f'work/inverse_alarm_v4_frontier_reproof/{n // 10000:06d}/{n}_cuberoot.txt'
            target.parent.mkdir(parents=True, exist_ok=True)
            executable = temporary / 'gp-sta'
            if not executable.exists():
                shutil.copy(shutil.which('sleep'), executable)
                executable.chmod(0o755)
            output = target.open('w')
            error = target.with_suffix('.log').open('w')
            process = subprocess.Popen(['timeout', '60', str(executable), '60'], stdout=output,
                                       stderr=error, start_new_session=True)
            pgids.add(process.pid)
            processes.append((process, output, error))
            return process

        try:
            evidence = {'contiguous_prefix': n, 'certified_intervals': [[1, n]]}
            frontier = {'active_n': [n]}
            process = launch_duplicate()
            rows = duplicate_watch.audit_groups(os.getpid(), evidence, frontier, temporary)
            assert len(rows) == 1 and rows[0]['status'] == 'READY_TO_STOP_DUPLICATE'
            dry = duplicate_watch.retire(rows, False, temporary, 2)
            assert dry[0]['status'] == 'DRY_RUN_NOT_STOPPED' and process.poll() is None
            stopped = duplicate_watch.retire(rows, True, temporary, 5)
            assert stopped[0]['status'] == 'DUPLICATE_GROUP_STOPPED_AFTER_INDEPENDENT_PROOF'
            assert process.wait(timeout=5) is not None
            with patch.object(duplicate_watch, 'process_groups', return_value=[dict(rows[0], status='PROCESS_GROUP_MATCHED')]), \
                    patch.object(duplicate_watch, 'complete_proof', return_value={'proof_sha256': rows[0]['proof_sha256']}), \
                    patch.object(duplicate_watch.os, 'killpg', side_effect=ProcessLookupError) as kill:
                raced = duplicate_watch.retire(rows, True, temporary, 1)
                kill.assert_called_once_with(rows[0]['pgid'], signal.SIGTERM)
            assert raced[0]['status'] == 'PROCESS_GROUP_ALREADY_EXITED'
            assert raced[0]['all_group_processes_exited'] and raced[0]['remaining_pids'] == []
            process = launch_duplicate()
            disjoint = {'contiguous_prefix': n - 2,
                        'certified_intervals': [[1, n - 2], [n, n]]}
            rows = duplicate_watch.audit_groups(os.getpid(), disjoint, frontier, temporary)
            assert len(rows) == 1 and rows[0]['status'] == 'READY_TO_STOP_DUPLICATE'
            stopped = duplicate_watch.retire(rows, True, temporary, 5)
            assert stopped[0]['status'] == 'DUPLICATE_GROUP_STOPPED_AFTER_INDEPENDENT_PROOF'
            process.wait(timeout=5)
            process = launch_duplicate()
            earlier = {'contiguous_prefix': n - 1, 'certified_intervals': [[1, n - 1]]}
            rows = duplicate_watch.audit_groups(os.getpid(), earlier, frontier, temporary)
            assert len(rows) == 1 and rows[0]['status'] == 'NO_INDEPENDENT_COMPLETE_PROOF_NOT_STOPPED'
            assert process.poll() is None
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=5)
            process = launch_duplicate()
            proof.unlink()
            rows = duplicate_watch.audit_groups(os.getpid(), evidence, frontier, temporary)
            assert len(rows) == 1 and rows[0]['status'] == 'NO_INDEPENDENT_COMPLETE_PROOF_NOT_STOPPED'
            result = duplicate_watch.retire(rows, True, temporary, 1)
            assert result[0]['status'] == 'NO_INDEPENDENT_COMPLETE_PROOF_NOT_STOPPED' and process.poll() is None
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=5)
            target = temporary / f'work/inverse_alarm_v4_frontier_reproof/{n // 10000:06d}/{n}_cuberoot.txt'
            other = temporary / 'other.txt'
            snapshot = {
                100: {'ppid': 1, 'pgid': 100, 'comm': 'python3'},
                101: {'ppid': 100, 'pgid': 101, 'comm': 'timeout'},
                102: {'ppid': 101, 'pgid': 101, 'comm': 'gp-sta'},
                103: {'ppid': 101, 'pgid': 101, 'comm': 'gp-sta'},
            }
            realpath = os.path.realpath

            def fake_realpath(path, **kwargs):
                if path in ('/proc/101/fd/1', '/proc/102/fd/1'):
                    return str(target)
                if path == '/proc/103/fd/1':
                    return str(other)
                return realpath(path, **kwargs)

            with patch.object(duplicate_watch, 'process_snapshot', return_value=snapshot), \
                    patch.object(duplicate_watch.os.path, 'realpath', side_effect=fake_realpath):
                rows = duplicate_watch.audit_groups(100, evidence, frontier, temporary)
            assert len(rows) == 1 and rows[0]['status'] == 'PROCESS_GROUP_CHANGED_NOT_STOPPED'
            with patch.object(duplicate_watch.os, 'killpg') as kill:
                assert duplicate_watch.retire(rows, True, temporary, 1)[0]['status'] == 'PROCESS_GROUP_CHANGED_NOT_STOPPED'
                kill.assert_not_called()
        finally:
            for pgid in pgids:
                try:
                    os.killpg(pgid, signal.SIGTERM)
                except (ProcessLookupError, PermissionError):
                    pass
            for process, output, error in processes:
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                output.close()
                error.close()
    checks['certified_duplicate_watcher_safety'] = [
        'dry_run_no_signal', 'valid_proof_group_stopped', 'zombie_treated_as_exited',
        'uncertified_not_stopped', 'missing_proof_not_stopped', 'mismatched_group_no_signal_mocked',
        'already_exited_group_no_throw']
    import watch_search_certified_duplicates as search_duplicate_watch
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        n = 7052750
        source = ROOT / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fullreduced.txt'
        proof = temporary / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fullreduced.txt'
        proof.parent.mkdir(parents=True)

        def restore_search_proof():
            shutil.copy(source, proof)
            if source.with_suffix('.log').exists():
                shutil.copy(source.with_suffix('.log'), proof.with_suffix('.log'))

        search_processes = []

        def launch_search_gp():
            target = temporary / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fullcrthp.tmp'
            target.parent.mkdir(parents=True, exist_ok=True)
            executable = temporary / 'gp-sta'
            if not executable.exists():
                shutil.copy(shutil.which('sleep'), executable)
                executable.chmod(0o755)
            output = target.open('w')
            error = target.with_suffix('.log').open('w')
            process = subprocess.Popen([str(executable), '60'], stdout=output, stderr=error)
            search_processes.append((process, output, error))
            return process, target

        try:
            restore_search_proof()
            evidence = {'contiguous_prefix': n, 'certified_intervals': [[1, n]]}
            process, target = launch_search_gp()
            rows = search_duplicate_watch.search_candidates(os.getpid(), evidence, temporary)
            assert len(rows) == 1 and rows[0]['pid'] == process.pid and rows[0]['descendant_pids'] == []
            dry = search_duplicate_watch.retire(rows, evidence, False, temporary, 2)
            assert dry[0]['status'] == 'DRY_RUN_NOT_STOPPED' and process.poll() is None
            with patch.object(search_duplicate_watch.os, 'killpg', side_effect=AssertionError('killpg must not be called')):
                stopped = search_duplicate_watch.retire(rows, evidence, True, temporary, 5)
            assert stopped[0]['status'] == 'SEARCH_DUPLICATE_GP_STOPPED_AFTER_INDEPENDENT_PROOF'
            assert process.wait(timeout=5) is not None and stopped[0]['scheduler_not_signaled']
            process, target = launch_search_gp()
            disjoint = {'contiguous_prefix': n - 2,
                        'certified_intervals': [[1, n - 2], [n, n]]}
            rows = search_duplicate_watch.search_candidates(os.getpid(), disjoint, temporary)
            assert len(rows) == 1 and rows[0]['pid'] == process.pid
            stopped = search_duplicate_watch.retire(rows, disjoint, True, temporary, 5)
            assert stopped[0]['status'] == 'SEARCH_DUPLICATE_GP_STOPPED_AFTER_INDEPENDENT_PROOF'
            process.wait(timeout=5)
            process, target = launch_search_gp()
            earlier = {'contiguous_prefix': n - 1, 'certified_intervals': [[1, n - 1]]}
            assert search_duplicate_watch.search_candidates(os.getpid(), earlier, temporary) == []
            assert process.poll() is None
            process.kill()
            process.wait(timeout=5)
            process, target = launch_search_gp()
            proof.unlink()
            assert search_duplicate_watch.search_candidates(os.getpid(), evidence, temporary) == []
            assert process.poll() is None
            process.kill()
            process.wait(timeout=5)
            restore_search_proof()
            process, target = launch_search_gp()
            rows = search_duplicate_watch.search_candidates(os.getpid(), evidence, temporary)
            assert len(rows) == 1
            process.kill()
            process.wait(timeout=5)
            changed = search_duplicate_watch.retire(rows, evidence, True, temporary, 1)
            assert changed[0]['status'] == 'PROCESS_OR_PROOF_CHANGED_NOT_STOPPED'
            with patch.object(search_duplicate_watch, 'match_process', return_value=rows[0]), \
                    patch.object(search_duplicate_watch.os, 'kill', side_effect=ProcessLookupError):
                changed = search_duplicate_watch.retire(rows, evidence, True, temporary, 1)
            assert changed[0]['status'] == 'PROCESS_CHANGED_DURING_SIGNAL_NOT_A_CERTIFICATE'
            assert changed[0]['partial_signal_possible'] is True
            snapshot = {
                100: {'ppid': 1, 'pgid': 100, 'comm': 'python3'},
                101: {'ppid': 100, 'pgid': 100, 'comm': 'gp-sta'},
                102: {'ppid': 101, 'pgid': 100, 'comm': 'gp-sta'},
            }
            other = temporary / 'other.txt'
            realpath = os.path.realpath

            def fake_search_realpath(path, **kwargs):
                if path == '/proc/101/fd/1':
                    return str(target)
                if path == '/proc/102/fd/1':
                    return str(other)
                return realpath(path, **kwargs)

            with patch.object(search_duplicate_watch.os.path, 'realpath', side_effect=fake_search_realpath), \
                    patch.object(search_duplicate_watch, 'complete_proof') as proof_call:
                assert search_duplicate_watch.match_process(100, 101, n, str(target), evidence,
                                                              snapshot, {101, 102}, temporary) is None
                proof_call.assert_not_called()
        finally:
            for process, output, error in search_processes:
                if process.poll() is None:
                    process.kill()
                process.wait()
                output.close()
                error.close()
    checks['search_duplicate_watcher_safety'] = [
        'dry_run_no_signal', 'only_exact_gp_killed_in_shared_group', 'uncertified_not_stopped',
        'missing_proof_not_stopped', 'changed_process_not_stopped', 'mismatched_descendant_rejected',
        'process_exit_during_signal_is_not_a_certificate']
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        import freeze_main_search_handoff as freeze_handoff
        temporary = Path(temporary)
        output = temporary / 'work/forward_cuberoot'
        target = (output / 'thue_retries/000107/107_fulldescent16.tmp').resolve()
        snapshot = {
            1: {'ppid': 0, 'pgid': 1, 'comm': 'python3'},
            100: {'ppid': 1, 'pgid': 100, 'comm': 'gp-sta'},
            101: {'ppid': 100, 'pgid': 100, 'comm': 'gp-sta'},
        }

        realpath = os.path.realpath

        def fake_freeze_realpath(path, **kwargs):
            if path == '/proc/100/fd/1':
                return str(target)
            if path == '/proc/101/fd/1':
                return str(temporary / 'exited.txt')
            return realpath(path, **kwargs)

        with patch.object(freeze_handoff, 'process_snapshot', return_value=snapshot), \
                patch.object(freeze_handoff.os.path, 'realpath', side_effect=fake_freeze_realpath), \
                patch.object(freeze_handoff, 'process_alive', side_effect=lambda pid: pid == 100):
            rows = freeze_handoff.active_processes(1, output)
            assert len(rows) == 1 and rows[0]['descendant_pids'] == []
        with patch.object(freeze_handoff, 'process_snapshot', return_value=snapshot), \
                patch.object(freeze_handoff.os.path, 'realpath', side_effect=fake_freeze_realpath), \
                patch.object(freeze_handoff, 'process_alive', side_effect=lambda pid: pid == 101):
            rows = freeze_handoff.active_processes(1, output)
            assert len(rows) == 1 and rows[0]['descendant_pids'] == []
        with patch.object(freeze_handoff, 'process_snapshot', return_value=snapshot), \
                patch.object(freeze_handoff.os.path, 'realpath', side_effect=fake_freeze_realpath), \
                patch.object(freeze_handoff, 'process_alive', return_value=True):
            try:
                freeze_handoff.active_processes(1, output)
            except RuntimeError as error:
                assert 'descendant output mismatch' in str(error)
            else:
                raise AssertionError('live mismatched descendant accepted')
    checks['main_handoff_transient_descendant_exit'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        import checkpoint_append_candidate as append_checkpoint
        temporary = Path(temporary)
        (temporary / 'work').mkdir()

        def proof_row(n, source, status=None):
            retracted = status is not None
            return {'n': n, 'source': source, 'sha256': '0' * 64 if retracted else '1' * 64,
                    'log_sha256': None, 'log_present': False,
                    'status': status or f'SEARCH_OK {n} base=1 strong=1 ne=0 after=0 time=1'}

        def write_segment(name, rows):
            path = temporary / 'work' / name
            path.write_text(''.join(append_checkpoint.index_lines(rows)))
            return {'path': f'work/{name}', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'rows': len(rows)}

        base = write_segment('base.tsv', [proof_row(n, f'proof{n}') for n in (1, 2, 3)])
        first = write_segment('segment1.tsv', [proof_row(2, 'proof2', 'RETRACTED 2'), proof_row(2, 'proof2')])
        second = write_segment('segment2.tsv', [proof_row(1, 'proof1', 'RETRACTED 1'), proof_row(4, 'proof4')])
        third = write_segment('segment3.tsv', [proof_row(1, 'proof1')])
        report = {'start': 1, 'limit': 5, 'base_index': base, 'segments': [first, second, third]}

        def legacy_lookup(n):
            for metadata in list(reversed(report['segments'])) + [report['base_index']]:
                found = None
                for row in append_checkpoint.read_records(temporary / metadata['path'], 1, 5):
                    if row['n'] == n:
                        found = row
                if found is not None:
                    if found['status'] == f'RETRACTED {n}':
                        return None
                    found['log_present'] = found['log_present'] == 'True'
                    if found['log_sha256'] == 'None':
                        found['log_sha256'] = None
                    return found
            return None

        expected = {n: legacy_lookup(n) for n in (1, 2, 3, 4, 5)}
        calls = []
        original_read_records = append_checkpoint.read_records

        def counted_read_records(path, *args, **kwargs):
            calls.append(Path(path).name)
            return original_read_records(path, *args, **kwargs)

        with patch.object(append_checkpoint, 'ROOT', temporary), \
                patch.object(append_checkpoint, 'read_records', side_effect=counted_read_records):
            assert append_checkpoint.lookup_many(report, expected) == expected
            assert calls == ['segment3.tsv', 'segment2.tsv', 'segment1.tsv', 'base.tsv']
            assert all(append_checkpoint.lookup_n(report, n) == row for n, row in expected.items())
        assert expected[1]['source'] == 'proof1' and expected[2]['source'] == 'proof2'
        assert expected[3]['source'] == 'proof3' and expected[4]['source'] == 'proof4'
        assert expected[5] is None
    checks['checkpoint_lookup_many_matches_legacy_and_retractions'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        import sync_run_search_resume as resume_sync
        temporary = Path(temporary)
        output = temporary / 'work/forward_cuberoot'
        output.mkdir(parents=True)
        (output / 'collection.json').write_text(json.dumps({'start': 1, 'limit': 10, 'conflicts': []}))
        local = output / 'certified_n.txt'
        local.write_text('2\n4\n')
        evidence = temporary / 'work/global_evidence.json'
        evidence.write_text(json.dumps({'start': 1, 'limit': 10000000, 'generation': 'unit',
                                       'certified_intervals': [[1, 3], [6, 7], [9, 9]], 'conflicts': []}))
        local_bytes = local.read_bytes()
        evidence_bytes = evidence.read_bytes()
        certified_out = temporary / 'work/resume.txt'
        report_path = temporary / 'work/resume.json'
        argv = ['sync_run_search_resume.py', '--output', 'work/forward_cuberoot',
                '--certified-out', str(certified_out), '--report', str(report_path),
                '--evidence', str(evidence)]
        with patch.object(resume_sync, 'ROOT', temporary), \
                patch.object(resume_sync, 'validate_checkpoint', return_value={'status': 'unit'}), \
                patch.object(sys, 'argv', argv):
            resume_sync.main()
            try:
                resume_sync.main()
            except FileExistsError:
                pass
            else:
                raise AssertionError('resume outputs were overwritten')
        assert {int(n) for n in certified_out.read_text().split()} == {1, 2, 3, 4, 6, 7, 9}
        result = json.loads(report_path.read_text())
        assert result['local_certified_n'] == 2 and result['global_certified_n_in_range'] == 6
        assert result['union_certified_n'] == 7 and result['additional_already_certified_to_skip'] == 5
        assert result['remaining_uncertified_n'] == 3 and not result['production_scheduler_changed']
        assert not result['whole_range_classification']
        assert local.read_bytes() == local_bytes and evidence.read_bytes() == evidence_bytes
        evidence.write_text(json.dumps({'start': 1, 'limit': 10000000, 'generation': 'invalid',
                                       'certified_intervals': [[1, 3], [3, 4]], 'conflicts': []}))
        bad_out = temporary / 'work/bad_resume.txt'
        bad_report = temporary / 'work/bad_resume.json'
        bad_argv = ['sync_run_search_resume.py', '--output', 'work/forward_cuberoot',
                    '--certified-out', str(bad_out), '--report', str(bad_report),
                    '--evidence', str(evidence)]
        with patch.object(resume_sync, 'ROOT', temporary), \
                patch.object(resume_sync, 'validate_checkpoint', return_value={'status': 'unit'}), \
                patch.object(sys, 'argv', bad_argv):
            try:
                resume_sync.main()
            except ValueError as error:
                assert 'overlapping' in str(error)
            else:
                raise AssertionError('overlapping certified intervals were accepted')
        assert not bad_out.exists() and not bad_report.exists()
    checks['sync_resume_list_only_uses_certified_intervals'] = {
        'union_certified_n': 7, 'additional_already_certified_to_skip': 5,
        'remaining_uncertified_n': 3, 'overwrite_rejected': True, 'overlap_rejected': True}
    import audit_mid_noinvert_production as production_audit
    unchanged_verification = {'accepted_new_certifications': 0}
    unchanged_merge = {
        'status': 'APPEND_CANDIDATES_REVALIDATED_NO_CHECKPOINT_CHANGE',
        'candidate_files': 1, 'accepted_rows': 1, 'duplicate_candidates_validated': 1,
        'skipped_unchanged_certified': 1023, 'newly_certified_n': 0}
    production_audit.validate_unchanged_merge(unchanged_verification, unchanged_merge, 1024)
    for bad_merge in [
            dict(unchanged_merge, skipped_unchanged_certified=1024),
            dict(unchanged_merge, duplicate_candidates_validated=0),
            dict(unchanged_merge, newly_certified_n=1),
            dict(unchanged_merge, segment={})]:
        try:
            production_audit.validate_unchanged_merge(unchanged_verification, bad_merge, 1024)
        except AssertionError:
            pass
        else:
            raise AssertionError('invalid unchanged merge was accepted')
    try:
        production_audit.validate_unchanged_merge({'accepted_new_certifications': 1}, unchanged_merge, 1024)
    except AssertionError:
        pass
    else:
        raise AssertionError('new certification was accepted in an unchanged merge')
    checks['production_audit_revalidated_duplicates'] = {
        'count': 1024, 'valid_duplicates': 1, 'unchanged_skips': 1023,
        'invalid_variants_rejected': 5}
    small_cube_good = production_audit.validate_cube_branch(64, 'SEARCH_OK 64 cube')
    small_cube_bad = production_audit.validate_cube_branch(8, 'SEARCH_OK 8 cube')
    actual_cube_good = production_audit.validate_cube_branch(8365427, 'SEARCH_OK 8365427 cube')
    assert small_cube_good['solutions'] == [[64, 6, 180]]
    assert small_cube_bad['solutions'] == []
    assert actual_cube_good['m'] == 203
    assert actual_cube_good['solutions'] == [[8365427, 278833831, 57456541044]]
    for bad_n, bad_action in [(3, 'SEARCH_OK 3 cube'), (64, 'SEARCH_OK 64 base=1')]:
        try:
            production_audit.validate_cube_branch(bad_n, bad_action)
        except AssertionError:
            pass
        else:
            raise AssertionError('invalid cube branch was accepted')
    checks['production_audit_cube_branches'] = {
        'small_good_n': 64, 'small_bad_n': 8, 'actual_good_n': 8365427,
        'invalid_variants_rejected': 2, 'independent_complete_scans': 3}
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        directory = temporary / 'work/forward_cuberoot/thue_retries/000000'
        directory.mkdir(parents=True)
        (temporary / 'certificates').mkdir()
        n = 107
        (directory / f'{n}_fulldescent.txt').write_text(
            f'CUBE_DESCENT n={n} delta=1 cases=2 unresolved=[[1, 1, {n}, 1]]\n')
        evidence = {'limit': n, 'contiguous_prefix': n - 1,
                    'certified_intervals': [[1, n - 1]]}
        with patch.object(raw_frontier, 'ROOT', temporary), \
                patch.object(raw_frontier, 'base_source_key', return_value=[]):
            old_key = raw_frontier.source_key(n)
            deferred = {n: old_key}
            assert raw_frontier.raw_candidates(evidence, set(), deferred, set(), temporary, 1) == []
            certificate = temporary / 'certificates/mordell_K549552_integral.json'
            certificate.write_text('{}\n')
            new_key = raw_frontier.source_key(n)
            assert new_key != old_key
            assert raw_frontier.raw_candidates(evidence, set(), deferred, set(), temporary, 1) == [n]
            deferred[n] = new_key
            assert raw_frontier.raw_candidates(evidence, set(), deferred, set(), temporary, 1) == []
    checks['raw_mordell_frontier_retries_new_curve_certificate'] = True
    n = 9000503
    result = json.loads((ROOT / 'work/mordell_9000503_external_proof.json').read_text())
    assert result['status'] == 'COMPLETE_EXTERNAL_MORDELL_PROOF' and result['newly_adopted']
    assert not result['solutions']
    manifest = json.loads((ROOT / 'certificates/mordell_solver_9000503_selective.json').read_text())
    assert manifest['all_classes_excluded'] and manifest['verified_table_count'] == 1
    source = ROOT / result['source_snapshot']
    assert analyze(n, source)['all_classes_excluded']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == manifest['source_proof_sha256']
    for key in ('certificate', 'primary_certificate'):
        proof = ROOT / result[key]
        _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
        assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
    assert hashlib.sha256((ROOT / result['certificate']).read_bytes()).hexdigest() == result['certificate_sha256']
    assert hashlib.sha256((ROOT / result['primary_certificate']).read_bytes()).hexdigest() == result['primary_sha256']
    assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
    text = (ROOT / result['primary_certificate']).read_text()
    assert 'MORDELL_INTEGRAL_TABLE K=21482928 points=0' in text
    assert 'CUBE_DESCENT n=9000503 delta=3 cases=4 unresolved=[]' in text
    assert 'SEARCH_OK 9000503 base=126 strong=57 ne=1131 after=0 inverted=0 time=124965' in text
    smoke = json.loads((ROOT / 'work/mordell_solver_9000503_selective_smoke.json').read_text())
    assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
    actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    checks['external_mordell_9000503_complete_badness'] = True
    n = 5313215
    raw_source = ROOT / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fulldescent.txt'
    inverse_source = ROOT / f'work/inverse_alarm_v4_frontier_reproof/{n // 10000:06d}/{n}_cuberoot.txt'
    assert analyze(n, raw_source)['complete_curve_table_count'] == 1
    assert analyze(n, inverse_source)['complete_curve_table_count'] == 0
    with patch.object(raw_frontier, 'certify_frontier', side_effect=AssertionError('must reuse the valid primary proof')):
        primary_result = raw_frontier.certify(n, 1)
    assert primary_result['status'] == 'ALREADY_CERTIFIED' and primary_result['reused_existing']
    assert not primary_result['solutions']
    primary_proof = ROOT / primary_result['certificate']
    assert hashlib.sha256(primary_proof.read_bytes()).hexdigest() == primary_result['certificate_sha256']
    _, primary_solutions, primary_actions = supplementary_evidence.retry_actions(primary_proof, n, n)
    assert primary_actions and all(valid for valid, _, _ in primary_actions) and not primary_solutions
    checks['raw_mordell_frontier_primary_reuse_prevents_source_switch'] = True
    n = 5343473
    full_descent = ROOT / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fulldescent.txt'
    assert 'after=1 ' in full_descent.read_text()
    with patch.object(raw_frontier, 'certify_frontier', side_effect=AssertionError('must reuse a complete full-descent proof')):
        descent_result = raw_frontier.certify(n, 1)
    assert descent_result['status'] == 'ALREADY_CERTIFIED' and descent_result['reused_existing']
    assert descent_result['certificate'].endswith('_fulldescent.txt') and not descent_result['solutions']
    assert hashlib.sha256(full_descent.read_bytes()).hexdigest() == descent_result['certificate_sha256']
    _, descent_solutions, descent_actions = supplementary_evidence.retry_actions(full_descent, n, n)
    assert descent_actions and all(valid for valid, _, _ in descent_actions) and not descent_solutions
    checks['raw_mordell_frontier_complete_fulldescent_reuse'] = True
    frontier_530 = json.loads((ROOT / 'work/mordell_frontier_queue_530_shard.json').read_text())
    frontier_530_ns = [5300047, 5301287, 5301395, 5301761, 5301883, 5302313]
    assert frontier_530['complete_n'] == frontier_530_ns and not frontier_530['unresolved_n']
    for n in frontier_530_ns:
        result = next(row for row in frontier_530['results'] if row['n'] == n)
        assert result['status'] == 'COMPLETE_MORDELL_FRONTIER_PROOF' and not result['solutions']
        manifest = json.loads((ROOT / f'certificates/mordell_solver_{n}_selective.json').read_text())
        source = ROOT / manifest['source_proof']
        analysis = analyze(n, source)
        assert analysis['complete_curve_table_count'] == manifest['verified_table_count']
        assert analysis['missing_curve_certificates'] == manifest['classes_without_certificates']
        assert not any(row['survivors'] for row in analysis['classes'] if row['curve_certificate'])
        if n == 5300047:
            assert manifest['curve_class_count'] == 6 and manifest['verified_table_count'] == 5
            assert manifest['classes_without_certificates'] == [437271987]
            assert not manifest['all_classes_excluded']
        else:
            assert manifest['verified_table_count'] >= 1 and manifest['all_classes_excluded']
        for curve in manifest['curves']:
            loaded = load_curve_certificate(curve['K'], n)
            assert loaded['certificate_sha256'] == curve['certificate_sha256']
        for key in ('certificate', 'primary_certificate'):
            proof = ROOT / result[key]
            _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
            assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
        assert hashlib.sha256((ROOT / result['certificate']).read_bytes()).hexdigest() == result['certificate_sha256']
        assert hashlib.sha256((ROOT / result['primary_certificate']).read_bytes()).hexdigest() == result['primary_sha256']
        assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
        smoke = json.loads((ROOT / f'work/mordell_solver_{n}_selective_smoke.json').read_text())
        assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
        actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
        assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
        checks[f'curve_{n}_complete_badness'] = True
    checks['curve_530_shard_complete_badness'] = 6
    from mordell_fallback_common import extract_classes
    n = 5224129
    source = ROOT / f'work/forward_cuberoot/thue_retries/{n // 10000:06d}/{n}_fulldescent.txt'
    classes = extract_classes(n, source.read_text())
    ranks = frontier_queue.independent_ranks(n, classes, 1, allow_partial=True)
    assert ranks[8701729347] is None and ranks[81874571425923][0] == 0
    try:
        frontier_queue.independent_ranks(n, classes, 1)
    except ValueError:
        pass
    else:
        raise AssertionError('incomplete ranks were accepted without the partial fallback')
    analysis = analyze(n, source)
    assert analysis['complete_curve_table_count'] == 1
    assert analysis['missing_curve_certificates'] == [8701729347]
    assert not analysis['all_classes_excluded']
    manifest = json.loads((ROOT / 'certificates/mordell_solver_5224129_selective.json').read_text())
    assert manifest['verified_table_count'] == 1
    assert manifest['classes_without_certificates'] == [8701729347]
    assert not manifest['all_classes_excluded']
    report = json.loads((ROOT / 'work/mordell_partial_5224129_proof.json').read_text())
    assert report['status'] == 'PARTIAL_CURVE_TABLE_WHOLE_N_PROOF'
    result = report['result']
    assert result['status'] == 'COMPLETE_CUBEROOT_PROOF' and not result['solutions']
    proof = ROOT / result['certificate']
    text = proof.read_text()
    assert 'MORDELL_INTEGRAL_TABLE K=81874571425923 points=0' in text
    assert 'THUE_BEGIN 5224129 D=8' in text
    _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
    assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == result['certificate_sha256']
    assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
    smoke = json.loads((ROOT / 'work/mordell_solver_5224129_selective_smoke.json').read_text())
    assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
    actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    comparison = json.loads((ROOT / 'certificates/curve_5224129_partial_comparison.json').read_text())
    for key in ('baseline', 'partial_curve_table'):
        row = comparison[key]
        original = ROOT / row['certificate']
        _, original_solutions, actions = supplementary_evidence.retry_actions(original, n, n)
        assert actions and all(valid for valid, _, _ in actions) and not original_solutions
        assert hashlib.sha256(original.read_bytes()).hexdigest() == row['certificate_sha256']
    assert comparison['speedups']['gp'] == comparison['baseline']['gp_time_ms'] / comparison['partial_curve_table']['gp_time_ms']
    checks['partial_curve_table_full_n_proof'] = True
    checks['partial_curve_table_preserves_uncovered_branch'] = True
    n = 5241727
    manifest = json.loads((ROOT / 'certificates/mordell_solver_5241727_all_curves.json').read_text())
    assert manifest['curve_class_count'] == 5 and manifest['verified_table_count'] == 4
    assert not manifest['classes_without_certificates'] and manifest['all_classes_excluded']
    original = ROOT / 'work/inverse_alarm_v4_frontier_reproof/000524/5241727_cuberoot.txt'
    analysis = analyze(n, original)
    assert analysis['curve_class_count'] == 5 and analysis['complete_curve_table_count'] == 4
    assert analysis['all_classes_excluded'] and not analysis['missing_curve_certificates']
    for curve in manifest['curves']:
        loaded = load_curve_certificate(curve['K'], n)
        assert loaded['certificate_sha256'] == curve['certificate_sha256']
    smoke = json.loads((ROOT / 'work/curve_5241727_all_smoke.json').read_text())
    assert smoke['complete_n'] == [3, 4, 20] and not smoke['unresolved_n']
    actual = {tuple(row) for result in smoke['results'] for row in result['solutions']}
    assert actual == {row for row in expected_small if row[0] in (3, 4, 20)}
    report = json.loads((ROOT / 'work/curve_5241727_all_proof.json').read_text())
    assert report['complete_n'] == [n] and not report['unresolved_n']
    result = report['results'][0]
    assert result['status'] == 'COMPLETE_CUBEROOT_PROOF' and result['precision'] == 4096
    assert not result['solutions']
    proof = ROOT / result['certificate']
    text = proof.read_text()
    _, proof_solutions, actions = supplementary_evidence.retry_actions(proof, n, n)
    assert actions and all(valid for valid, _, _ in actions) and not proof_solutions
    assert hashlib.sha256(proof.read_bytes()).hexdigest() == result['certificate_sha256']
    assert hashlib.sha256((ROOT / result['solver']).read_bytes()).hexdigest() == result['solver_sha256']
    assert 'THUE_ERROR ' not in text and 'CUBE_DESCENT_DEFER ' not in text
    for delta in (7, 12, 21, 28, 84):
        assert f'CUBE_DESCENT n={n} delta={delta} ' in text
        for line in text.splitlines():
            if line.startswith(f'CUBE_DESCENT n={n} delta={delta} '):
                assert line.endswith('unresolved=[]')
    assert 'SEARCH_OK 5241727 base=546 strong=185 ne=47453 after=0 inverted=0 time=788119' in text
    checks['curve_5241727_all_curves_complete_badness'] = True
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'certificates').mkdir()
        source = ROOT / 'certificates/mordell_K693484848_5022207_integral.json'
        curve = json.loads(source.read_text())
        rank = ROOT / curve['pari_rank_evidence']
        curve['pari_rank_evidence'] = 'rank.txt'
        curve['pari_rank_evidence_sha256'] = hashlib.sha256(rank.read_bytes()).hexdigest()
        (temporary / 'rank.txt').write_bytes(rank.read_bytes())
        (temporary / 'rank.log').write_text('')
        name = 'mordell_K693484848_5022207_integral'
        certificate = temporary / 'certificates' / f'{name}.json'
        raw = temporary / 'certificates' / f'{name}_sage.txt'
        certificate.write_text(json.dumps(curve, indent=2) + '\n')
        raw.write_bytes(source.with_name(source.stem + '_sage.txt').read_bytes())
        with patch('mordell_fallback_common.ROOT', temporary):
            assert len(load_curve_certificate(693484848, 5022207)['integral_points']) == 12
            lines = raw.read_text().splitlines()
            sage_points = '[' + ', '.join(f'({x} : {y} : 1)' for x, y in curve['integral_points']) + ']'
            raw.write_text('\n'.join('INTEGRAL_POINTS ' + sage_points if line.startswith('INTEGRAL_POINTS ') else line for line in lines) + '\n')
            assert len(load_curve_certificate(693484848, 5022207)['integral_points']) == 12
            raw.write_text('\n'.join('INTEGRAL_POINTS []' if line.startswith('INTEGRAL_POINTS ') else line for line in lines) + '\n')
            try:
                load_curve_certificate(693484848, 5022207)
            except AssertionError:
                pass
            else:
                raise AssertionError('a mismatched integral-point table was accepted')
            del curve['pari_rank_evidence']
            certificate.write_text(json.dumps(curve, indent=2) + '\n')
            assert load_curve_certificate(693484848, 5022207) is None
    import watch_frontier_mordell_tables as table_watch
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        out = temporary / 'out'
        out.mkdir()
        source = temporary / 'work/inverse_alarm_v4_frontier_reproof/000000/1_cuberoot.txt'
        source.parent.mkdir(parents=True)
        source.write_text('DESCENT_MORDELL_DATA K=48 rank_data=[1, 1, 0, [[4, 4]]]\n'
                          'CUBE_DESCENT n=1 delta=2 cases=1 unresolved=[[1, 1, 4, 1]]\n'
                          'SEARCH_OK 1 base=1 strong=1 ne=0 after=0 inverted=0 time=1\n'
                          'CHUNK_FINISHED 1 1\n')
        source.with_suffix('.log').write_text('')
        proof_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        record = {'signature': {'proof_sha256': proof_hash}, 'status': 'UNRESOLVED_NOT_A_CERTIFICATE'}
        (out / 'batch_1.json').write_text(json.dumps({
            'status': 'FRONTIER_INTEGRAL_TABLE_HARVEST_NOT_A_RANGE_CLASSIFICATION',
            'deferred': {'1:48': record}}))
        with patch.object(table_watch, 'ROOT', temporary), patch('mordell_fallback_common.ROOT', temporary):
            restored = table_watch.load_deferred(out)
            assert restored['1:48']['entry']['rank_evidence']['rank_bounds'] == [1, 1]
            assert restored['1:48']['entry']['rank_evidence']['points'] == [['4', '4']]
            table_watch.atomic_json(out / 'deferred.json', restored)
            (out / 'batch_1.json').unlink()
            assert table_watch.load_deferred(out) == restored
            damaged = {'1:48': {'signature': {'proof_sha256': '0' * 64},
                                'status': 'UNRESOLVED_NOT_A_CERTIFICATE', 'entry': restored['1:48']['entry']}}
            table_watch.atomic_json(out / 'deferred.json', damaged)
            unavailable = table_watch.load_deferred(out)
            assert '1:48' in unavailable and 'entry' not in unavailable['1:48']
    checks['mordell_watch_persistent_deferred_restore'] = True
    import run_mordell_frontier as mordell_frontier
    recovery_n, recovery_K = 5939441, 704199123

    def saturation_fixture(temporary):
        (temporary / 'certificates').mkdir()
        (temporary / 'work').mkdir()
        rank = temporary / f'work/mordell_{recovery_n}_rank.txt'
        original_rank = ROOT / f'work/mordell_{recovery_n}_rank.txt'
        rank.write_bytes(original_rank.read_bytes())
        rank.with_suffix('.log').write_bytes(original_rank.with_suffix('.log').read_bytes())
        raw = temporary / f'certificates/mordell_K{recovery_K}_{recovery_n}_integral_sage.txt'
        original = ROOT / f'work/incomplete_outputs/mordell_K{recovery_K}_{recovery_n}_integral_sage_unresolved.txt'
        raw.write_bytes(original.read_bytes())
        data = mordell_frontier.rank_data(original_rank, recovery_K)
        return raw, original.read_bytes(), data

    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        raw, original_bytes, data = saturation_fixture(temporary)
        with patch.object(mordell_frontier, 'ROOT', temporary), patch('mordell_fallback_common.ROOT', temporary):
            certificate = mordell_frontier.complete_curve(recovery_n, recovery_K, data, 120)
            assert certificate['integral_points'] == [] and certificate['saturation_index'] == 1
            assert 'INTEGRAL_ENUMERATION_FINISHED' in raw.read_text()
            quarantine = temporary / f'work/incomplete_outputs/mordell_K{recovery_K}_{recovery_n}_initial_saturation_sage.txt'
            assert quarantine.read_bytes() == original_bytes
            other = temporary / 'certificates/mordell_K999_1_integral_sage.txt'
            other.write_text('UNRELATED_FAILURE\n')
            try:
                mordell_frontier.complete_curve(1, 999, data, 1)
            except ValueError as error:
                assert 'incomplete curve evidence is not overwritten' in str(error)
            else:
                raise AssertionError('an unrelated failure entered saturation recovery')
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        raw, original_bytes, data = saturation_fixture(temporary)
        data[3] = [[1, 1]]
        with patch.object(mordell_frontier, 'ROOT', temporary), patch('mordell_fallback_common.ROOT', temporary):
            try:
                mordell_frontier.complete_curve(recovery_n, recovery_K, data, 60)
            except ValueError as error:
                assert 'did not finish' in str(error)
            else:
                raise AssertionError('mismatched points were accepted')
            assert raw.read_bytes() == original_bytes
            try:
                mordell_frontier.complete_curve(recovery_n, recovery_K, data, 60)
            except ValueError as error:
                assert 'already attempted' in str(error)
            else:
                raise AssertionError('a failed recovery was silently retried')
            assert raw.read_bytes() == original_bytes
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        raw, original_bytes, data = saturation_fixture(temporary)
        shared_rank = temporary / f'work/mordell_{recovery_n}_rank.txt'
        dedicated_rank = temporary / f'work/mordell_{recovery_n}_K{recovery_K}_rank.txt'
        os.replace(shared_rank, dedicated_rank)
        os.replace(shared_rank.with_suffix('.log'), dedicated_rank.with_suffix('.log'))
        with patch.object(mordell_frontier, 'ROOT', temporary), patch('mordell_fallback_common.ROOT', temporary):
            certificate = mordell_frontier.complete_curve(recovery_n, recovery_K, data, 120,
                                                          rank_path=dedicated_rank)
            assert certificate['integral_points'] == [] and certificate['saturation_index'] == 1
            assert certificate['pari_rank_evidence'] == f'work/mordell_{recovery_n}_K{recovery_K}_rank.txt'
            assert certificate['pari_rank_evidence_sha256'] == hashlib.sha256(dedicated_rank.read_bytes()).hexdigest()
            assert not shared_rank.exists() and raw.read_bytes() != original_bytes
    checks['dedicated_rank_path_iterative_saturation_recovery'] = True
    import harvest_frontier_mordell_tables as table_harvest
    dedicated_n, dedicated_K = 6109251, 869171482800
    dedicated_proof = ROOT / f'work/inverse_alarm_v4_frontier_reproof/{dedicated_n // 10000:06d}/{dedicated_n}_cuberoot.txt'
    dedicated_case = next(case for case in extract_classes(dedicated_n, dedicated_proof.read_text())
                          if case['K'] == dedicated_K)
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        relative_proof = dedicated_proof.relative_to(ROOT)
        relative_rank = Path(f'work/mordell_{dedicated_n}_K{dedicated_K}_rank.txt')
        for relative in [relative_proof, relative_proof.with_suffix('.log'), relative_rank,
                         relative_rank.with_suffix('.log'),
                         Path(f'certificates/mordell_K{dedicated_K}_{dedicated_n}_integral.json'),
                         Path(f'certificates/mordell_K{dedicated_K}_{dedicated_n}_integral_sage.txt')]:
            target = temporary / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())
        entry = {'n': dedicated_n, 'K': dedicated_K, 'proof': str(relative_proof),
                 'proof_sha256': hashlib.sha256(dedicated_proof.read_bytes()).hexdigest(),
                 'rank_evidence': dedicated_case['rank_evidence']}
        with patch.object(table_harvest, 'ROOT', temporary), \
             patch.object(mordell_frontier, 'ROOT', temporary), \
             patch('mordell_fallback_common.ROOT', temporary), \
             patch.object(table_harvest, 'independent_ranks', return_value={dedicated_K: None}):
            rows = table_harvest.harvest([entry], 60)
        assert len(rows) == 1 and rows[0]['status'] == 'COMPLETE_INTEGRAL_TABLE_NOT_A_WHOLE_N_CERTIFICATE'
        assert rows[0]['all_covered_classes_excluded'] and not rows[0]['integral_points']
        assert not (temporary / f'work/mordell_{dedicated_n}_rank.txt').exists()
    checks['dedicated_certificate_harvest_without_shared_rank'] = True
    from recover_rank_point_curve import parse_rank_effort
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        effort_path = Path(temporary) / 'rank_effort.txt'
        effort_path.with_suffix('.log').write_text('  ***   Warning: new maximum stack size = 8000000000 (7629.395 Mbytes).\n')
        effort_path.write_text('RANK_DATA 7 [1, 1, 0, [[3/2, 5/2]]]\n')
        assert parse_rank_effort(effort_path, 7) == [1, 1, 0, [[[3, 2], [5, 2]]]]
        for bad in ('RANK_DATA 7 [1, 1, 0, []]\n', 'RANK_DATA 7 [0, 2, 0, []]\n'):
            effort_path.write_text(bad)
            try:
                parse_rank_effort(effort_path, 7)
            except ValueError:
                pass
            else:
                raise AssertionError('inexact rank or missing generators were accepted')
        effort_path.with_suffix('.log').write_text('unexpected error\n')
        try:
            parse_rank_effort(effort_path, 7)
        except AssertionError:
            pass
        else:
            raise AssertionError('an unrecognized rank log was accepted')
    for recovered_n, recovered_K in [(6082513, 8795692827), (6081359, 3455152376283)]:
        recovered = load_curve_certificate(recovered_K, recovered_n)
        assert recovered['rank_bounds'] == [1, 1] and recovered['saturation_index'] == 1
        assert recovered['torsion_order'] == 1 and recovered['integral_points'] == []
        rank_path = ROOT / recovered['pari_rank_evidence']
        assert recovered['pari_rank_evidence_sha256'] == hashlib.sha256(rank_path.read_bytes()).hexdigest()
        assert mordell_frontier.rank_data(rank_path, recovered_K)[3]
    recovered_analysis = analyze(6082513, ROOT / 'work/joint_descent_v46_6082513_noinvert_v43/000608/6082513_cuberoot.txt')
    assert recovered_analysis['unresolved_rank_evidence'] == [8795692827]
    assert recovered_analysis['missing_curve_certificates'] == []
    assert recovered_analysis['all_classes_excluded']
    assert not any(row['curve_certificate'] is None or row['survivors']
                   for row in recovered_analysis['classes'])
    import watch_rank_point_recovery as rank_watcher
    with patch.object(rank_watcher, 'load_curve_certificate', return_value=None):
        pending_rows = rank_watcher.pending(ROOT / 'work/frontier_continuous_reproof_pre_joint_descent_v43.json',
                                            ROOT / 'src/thue_crt_joint_descent_v47_cuberoot.gp', {})
        assert pending_rows and all('proof' in row and 'proof_sha256' in row for row in pending_rows)
        processed = {f"{row['n']}:{row['K']}": {} for row in pending_rows}
        assert rank_watcher.pending(ROOT / 'work/frontier_continuous_reproof_pre_joint_descent_v43.json',
                                    ROOT / 'src/thue_crt_joint_descent_v47_cuberoot.gp', processed) == []
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        (temporary / 'experiments').mkdir()
        (temporary / 'work').mkdir()
        (temporary / 'experiments/watch_rank_point_recovery.py').write_bytes(
            (ROOT / 'experiments/watch_rank_point_recovery.py').read_bytes())
        frontier = temporary / 'frontier.json'
        solver = temporary / 'solver.gp'
        frontier.write_text('{}\n')
        solver.write_text('')
        argv = ['watch_rank_point_recovery.py', '--frontier', str(frontier.relative_to(ROOT)),
                '--solver', str(solver.relative_to(ROOT)), '--out', str((temporary / 'out').relative_to(ROOT)), '--once']
        with patch.object(rank_watcher, 'ROOT', temporary), \
             patch.object(rank_watcher, 'pending', return_value=[]), patch.object(sys, 'argv', argv):
            rank_watcher.main()
        status = json.loads((temporary / 'out/status.json').read_text())
        assert status['complete_integral_tables'] == 0 and status['processed_curve_count'] == 0
    checks['rank_recovery_watch_pending_proof_paths_and_cli'] = True
    checks['complete_certificate_overrides_historical_missing_generator'] = True
    checks['rank_effort_generator_recovery_and_clean_seeded_evidence'] = True
    checks['iterative_saturation_recovery_success_and_failure'] = True
    checks['integral_table_certificate_mismatch_rejected'] = True
    checks['legacy_curve_without_rank_evidence_rejected'] = True
    manifest = json.loads((ROOT / os.environ.get('REGRESSION_JOINT_MANIFEST', 'certificates/joint_descent_v53_solver.json')).read_text())
    production_environment = manifest.get('required_production_environment', {}) if manifest.get('selective_inverted_descent_switch') else {}
    with patch.dict(os.environ, production_environment):
        result = run_gp(gp, Path(manifest['solver']).name, 1, 1000, numsplit=16, timeout=args.timeout)
    solutions = parse_solutions(result.stdout)
    verify_solutions(solutions)
    assert result.returncode == 0, result.stderr[-2000:]
    assert successful_output(result.stdout, 1, 1000)
    assert solutions == expected_small, solutions ^ expected_small
    checks[f'{Path(manifest["solver"]).name}_first1000'] = {'certified': 1000, 'solutions': len(solutions)}
    checks['joint_descent_selective_inverted_environment'] = production_environment
    solver = ROOT / manifest['solver']
    assert hashlib.sha256(solver.read_bytes()).hexdigest() == manifest['solver_sha256']
    assert hashlib.sha256((ROOT / manifest['base']).read_bytes()).hexdigest() == manifest['base_sha256']
    if 'preflight' in manifest:
        preflight_report = json.loads((ROOT / manifest['preflight']).read_text())
        assert hashlib.sha256((ROOT / manifest['preflight']).read_bytes()).hexdigest() == manifest['preflight_sha256']
        assert preflight_report['solver_sha256'] == manifest['solver_sha256']
        assert preflight_report['witnesses']['report'] == manifest['witness_regression']
        assert preflight_report['witnesses']['report_sha256'] == manifest['witness_regression_sha256']
        if manifest.get('selective_inverted_descent_switch'):
            assert preflight_report['environment']['NOINVERTEDCUBEDESCENT'] == '1'
    good_report = json.loads((ROOT / manifest['witness_regression']).read_text())
    assert good_report['solver_sha256'] == manifest['solver_sha256'] and not good_report['unresolved_n']
    actual = {tuple(row) for result in good_report['results'] for row in result['solutions']}
    assert actual == strict and good_report['complete_n'] == good_n
    checks['joint_descent_all_existing_witnesses'] = len(actual)
    from mordell_fallback_common import (class_parameters, analyze, load_curve_certificate,
                                        evaluate_class, extract_classes)
    curve = load_curve_certificate(199692, 5900417)
    assert curve['certificate'] == manifest.get('curve_certificate', manifest.get('base_curve_certificate'))
    assert curve['certificate_sha256'] == manifest.get('curve_certificate_sha256', manifest.get('base_curve_certificate_sha256'))
    assert curve['integral_points'] == [[301, -5203], [301, 5203]]
    if 'experimental_solver' in manifest:
        assert solver.read_bytes() == (ROOT / manifest['experimental_solver']).read_bytes()
    if 'bulk_curve_table_audit' in manifest:
        bulk_path = ROOT / manifest['bulk_curve_table_audit']
        bulk_hash = hashlib.sha256(bulk_path.read_bytes()).hexdigest()
        assert bulk_hash == manifest['bulk_curve_table_audit_sha256']
        bulk = json.loads(bulk_path.read_text())
        assert bulk['status'] == 'BULK_CURVE_TABLE_CANDIDATE_NOT_A_RANGE_CLASSIFICATION'
        assert bulk['base'] == manifest['base'] and bulk['base_sha256'] == manifest['base_sha256']
        assert bulk['solver'] == manifest['solver'] and bulk['solver_sha256'] == manifest['solver_sha256']
        assert bulk['all_nonlegacy_certificates_verified'] and not bulk['rejected_certificates']
        assert not bulk['conflicts'] and bulk['conflicting_curve_count'] == 0
        assert bulk['new_verified_table_count'] == manifest['curve_table_count']
        assert bulk['verified_table_count_including_inherited'] == manifest['total_curve_table_count_including_base']
        for key in ('bulk_builder', 'bulk_lookup_verifier'):
            expected_hash = manifest[key + '_sha256']
            if key == 'bulk_builder' and manifest['solver'] == 'src/thue_crt_joint_descent_v75_mod27_K62208_bulk.gp':
                validation_path = ROOT / 'certificates/joint_descent_v75_current_bulk_validation.json'
                validation = json.loads(validation_path.read_text())
                assert validation['status'] == 'V75_CURRENT_BUILDER_PRESERVES_ORIGINAL_TABLE'
                assert validation['parent_manifest_sha256'] == hashlib.sha256((ROOT / 'certificates/joint_descent_v75_solver.json').read_bytes()).hexdigest()
                assert validation['historical_builder_sha256'] == manifest['bulk_builder_sha256']
                assert validation['original_table_count'] == manifest['total_curve_table_count_including_base']
                assert validation['original_lookup_verification'] == manifest['bulk_lookup_verification']
                assert validation['original_lookup_verification_sha256'] == manifest['bulk_lookup_verification_sha256']
                assert validation['current_lookup_verifier_sha256'] == manifest['bulk_lookup_verifier_sha256']
                assert validation['production_changed'] is False
                builder_report_path = ROOT / validation['builder_report']
                assert hashlib.sha256(builder_report_path.read_bytes()).hexdigest() == validation['builder_report_sha256']
                builder_report = json.loads(builder_report_path.read_text())
                assert builder_report['base_sha256'] == manifest['solver_sha256'] and not builder_report['conflicts']
                candidate_lookup_path = ROOT / validation['candidate_lookup']
                assert hashlib.sha256(candidate_lookup_path.read_bytes()).hexdigest() == validation['candidate_lookup_sha256']
                candidate_lookup = json.loads(candidate_lookup_path.read_text())
                assert candidate_lookup['status'] == 'BULK_MORDELL_BINARY_LOOKUP_VERIFIED_NOT_A_RANGE_CLASSIFICATION'
                assert candidate_lookup['failure'] is None and candidate_lookup['table_count'] == validation['candidate_table_count']
                assert candidate_lookup['solver_sha256'] == builder_report['solver_sha256']
                from build_bulk_mordell_table_candidate import base_tables
                _, _, original_tables = base_tables((ROOT / manifest['solver']).read_text())
                _, _, candidate_tables = base_tables((ROOT / builder_report['solver']).read_text())
                assert all(candidate_tables[K] == points for K, points in original_tables.items())
                assert len(original_tables) == validation['original_table_count']
                assert len(candidate_tables) == validation['candidate_table_count']
                assert validation['additional_table_count'] == len(candidate_tables) - len(original_tables)
                expected_hash = validation['current_builder_sha256']
            assert hashlib.sha256((ROOT / manifest[key]).read_bytes()).hexdigest() == expected_hash
        lookup_path = ROOT / manifest['bulk_lookup_verification']
        assert hashlib.sha256(lookup_path.read_bytes()).hexdigest() == manifest['bulk_lookup_verification_sha256']
        lookup = json.loads(lookup_path.read_text())
        assert lookup['status'] == 'BULK_MORDELL_BINARY_LOOKUP_VERIFIED_NOT_A_RANGE_CLASSIFICATION'
        assert lookup['solver'] == manifest['solver'] and lookup['solver_sha256'] == manifest['solver_sha256']
        assert lookup['base'] == manifest['base'] and lookup['base_sha256'] == manifest['base_sha256']
        assert lookup['audit'] == manifest['bulk_curve_table_audit'] and lookup['audit_sha256'] == bulk_hash
        assert lookup['table_count'] == manifest['total_curve_table_count_including_base']
        assert lookup['all_verified_certificates_rechecked'] and lookup['inherited_tables_unchanged']
        assert lookup['failure'] is None and not lookup['production_changed']
        raw = ROOT / lookup['raw']
        errors = ROOT / lookup['stderr']
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == lookup['raw_sha256']
        assert hashlib.sha256(errors.read_bytes()).hexdigest() == lookup['stderr_sha256']
        marker = f"BULK_MORDELL_BINARY_LOOKUP_VERIFIED count={lookup['table_count']} unknown={lookup['unknown_lookup_count']} time="
        assert raw.read_text().count(marker) == 1, 'missing unique bulk lookup completion marker'
        assert gp_stderr_is_clean(errors.read_text()), 'unaccepted GP diagnostic in bulk lookup verification'
        checks['joint_descent_frontier_integral_tables'] = bulk['new_verified_table_count']
        checks['joint_descent_total_curve_tables_including_base'] = bulk['verified_table_count_including_inherited']
        checks['joint_descent_bulk_certificate_files_verified'] = bulk['certificate_files_verified']
        checks['joint_descent_bulk_binary_lookups_verified'] = lookup['table_count'] + lookup['unknown_lookup_count']
        checks['joint_descent_bulk_legacy_generic_not_newly_activated'] = bulk['legacy_generic_certificates_skipped_count']
    elif 'curve_table_audit' in manifest:
        curve_audit = json.loads((ROOT / manifest['curve_table_audit']).read_text())
        assert hashlib.sha256((ROOT / manifest['curve_table_audit']).read_bytes()).hexdigest() == manifest['curve_table_audit_sha256']
        assert curve_audit['curve_count'] == len(curve_audit['curves']) == manifest['curve_table_count']
        table_lines = []
        main_curve_keys = {(row['n'], row['K']) for row in curve_audit['curves']}
        application_rows = curve_audit['curves'] + curve_audit.get('additional_applications', [])
        for row in sorted(application_rows, key=lambda item: (item['K'], item['n'])):
            n, K = row['n'], row['K']
            proof = ROOT / row['source_proof']
            assert hashlib.sha256(proof.read_bytes()).hexdigest() == row['source_proof_sha256']
            _, source_solutions, source_actions = supplementary_evidence.retry_actions(proof, n, n)
            assert len(source_actions) == 1 and all(valid for valid, _, _ in source_actions)
            verify_solutions(source_solutions)
            certificate = load_curve_certificate(K, n)
            assert certificate['certificate_sha256'] == row['certificate_sha256']
            assert certificate['curve_raw_sha256'] == row['curve_raw_sha256']
            class_proof = ROOT / row.get('class_source', row['source_proof'])
            if 'class_source_sha256' in row:
                assert hashlib.sha256(class_proof.read_bytes()).hexdigest() == row['class_source_sha256']
            cases = extract_classes(n, class_proof.read_text())
            for expected in row['classes']:
                matches = [case for case in cases if case['delta'] == expected['delta'] and
                           case['class_g_a_b_c'] == expected['class_g_a_b_c']]
                assert len(matches) == 1
                point_checks, survivors = evaluate_class(n, matches[0], certificate['integral_points'])
                assert point_checks == expected['point_checks'] and survivors == expected['survivors'] == []
            if (n, K) in main_curve_keys:
                points = certificate['integral_points']
                value = '-1' if not points else '[' + ','.join(f'[{x},{y}]' for x, y in points) + ']'
                table_lines.append(f'  if(K=={K},return({value}));')
        checks['joint_descent_additional_curve_applications'] = len(curve_audit.get('additional_applications', []))
        needle = '  return([]);\n};\ncube_descent_mordell'
        base_source = (ROOT / manifest['base']).read_text()
        assert base_source.count(needle) == 1
        expected_source = base_source.replace(needle, '\n'.join(table_lines) + '\n' + needle, 1)
        if 'tables_only_solver' in manifest:
            assert (ROOT / manifest['tables_only_solver']).read_text() == expected_source
        if manifest.get('selective_inverted_descent_switch'):
            inverted_needle = '        if(inverted_descent(idata[3],idata[4]),'
            inverted_replacement = '        if(!eval(getenv("NOINVERTEDCUBEDESCENT")) && inverted_descent(idata[3],idata[4]),'
            if inverted_needle in expected_source:
                assert expected_source.count(inverted_needle) == 1
                expected_source = expected_source.replace(inverted_needle, inverted_replacement, 1)
            else:
                assert expected_source.count(inverted_replacement) == 1
        if 'source_chain_manifest' in manifest:
            chain_path = ROOT / manifest['source_chain_manifest']
            assert hashlib.sha256(chain_path.read_bytes()).hexdigest() == manifest['source_chain_manifest_sha256']
            chain = json.loads(chain_path.read_text())
            assert chain['solver_sha256'] == manifest['solver_sha256']
            assert (ROOT / chain['solver']).read_bytes() == solver.read_bytes()
            checks['joint_descent_custom_source_chain'] = manifest['source_chain_manifest']
        else:
            assert solver.read_text() == expected_source
        checks['joint_descent_frontier_integral_tables'] = curve_audit['curve_count']
        checks['joint_descent_total_curve_tables_including_base'] = manifest.get(
            'total_curve_table_count_including_base', 1 + curve_audit['curve_count'])
    historical_solver_hashes = set()
    for historical in manifest.get('historical_solvers', []):
        assert hashlib.sha256((ROOT / historical['solver']).read_bytes()).hexdigest() == historical['solver_sha256']
        historical_solver_hashes.add(historical['solver_sha256'])
    benchmark = json.loads((ROOT / manifest['paired_benchmark']).read_text())
    assert benchmark['speed_ratio'] == benchmark['baseline']['seconds'] / benchmark['verified_curve_table']['seconds']
    accepted_solver_hashes = ({manifest['base_sha256'], manifest['solver_sha256'],
                               benchmark.get('baseline_solver_sha256')} | historical_solver_hashes)
    for key in ('baseline', 'verified_curve_table'):
        measured = benchmark[key]
        assert measured['solver_sha256'] in accepted_solver_hashes
        assert hashlib.sha256((ROOT / measured['solver']).read_bytes()).hexdigest() == measured['solver_sha256']
        proof = ROOT / measured['path']
        assert hashlib.sha256(proof.read_bytes()).hexdigest() == measured['proof_sha256']
        assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == measured['log_sha256']
        _, measured_solutions, measured_actions = supplementary_evidence.retry_actions(proof, benchmark['n'], benchmark['n'])
        assert len(measured_actions) == 1 and all(valid for valid, _, _ in measured_actions)
        assert not measured_solutions and ' inverted=0 ' in measured['search_ok']
    analysis = analyze(benchmark['n'], ROOT / benchmark['baseline']['path'])
    assert analysis['curve_class_count'] == benchmark['curve_class_count']
    partial_curve_coverage = benchmark.get('partial_curve_coverage_not_whole_n_curve_proof', False)
    assert partial_curve_coverage == any(row['curve_certificate'] is None or row['survivors']
                                        for row in analysis['classes'])
    curve_table_activated = benchmark.get('curve_table_activated', True)
    if curve_table_activated:
        assert analysis['curve_class_count'] > 0
        if partial_curve_coverage:
            assert not analysis['all_classes_excluded'] and benchmark['all_covered_classes_excluded']
            assert benchmark['activated_class_count'] == len(benchmark['class_checks']) > 0
            assert analysis['missing_curve_certificates'] or any(row['survivors'] for row in analysis['classes'])
            for case in analysis['classes']:
                if case['K'] in benchmark['activated_curve_Ks']:
                    assert case['curve_certificate'] is not None and not case['survivors']
        else:
            assert analysis['all_classes_excluded']
        activated_K = benchmark['activated_curve_K']
        marker = f'MORDELL_INTEGRAL_TABLE K={activated_K} '
        verified_text = (ROOT / benchmark['verified_curve_table']['path']).read_text()
        baseline_text = (ROOT / benchmark['baseline']['path']).read_text()
        assert marker in verified_text and marker not in baseline_text
    else:
        assert analysis['curve_class_count'] == 0
        assert benchmark['historical_curve_class_count'] == len(benchmark['class_checks']) > 0
        assert benchmark['historical_classes_excluded'] and benchmark['no_curve_speedup_claim']
        for key in ('baseline', 'verified_curve_table'):
            assert 'MORDELL_INTEGRAL_TABLE K=' not in (ROOT / benchmark[key]['path']).read_text()
    base_analysis = analyze(5900417, ROOT / 'work/inverse_alarm_v4_frontier_reproof/000590/5900417_cuberoot.txt')
    assert base_analysis['curve_class_count'] == 2 and base_analysis['all_classes_excluded']
    checks['joint_descent_K199692_complete_curve_exclusion'] = 2
    checks['joint_descent_paired_complete_curve_exclusion'] = (
        benchmark['activated_class_count'] if partial_curve_coverage else analysis['curve_class_count']) if curve_table_activated else 0
    checks['joint_descent_paired_curve_table_activated'] = curve_table_activated
    checks['joint_descent_paired_current_path_curve_class_count'] = analysis['curve_class_count']
    checks['joint_descent_paired_partial_curve_coverage'] = partial_curve_coverage
    primary_gp_times = [int(benchmark[key]['search_ok'].rsplit('time=', 1)[1])
                        for key in ('baseline', 'verified_curve_table')]
    assert benchmark['gp_time_ratio'] == primary_gp_times[0] / primary_gp_times[1]
    if 'observed_speedup' in benchmark:
        assert benchmark['observed_speedup'] == (benchmark['speed_ratio'] > 1 and benchmark['gp_time_ratio'] > 1)
        assert benchmark['deployment_recommendation'] == (
            'REVIEW_FULL_REGRESSION' if benchmark['observed_speedup'] else 'HOLD_NO_MEASURED_SPEEDUP')
    auxiliary_benchmarks = []
    if 'secondary_paired_benchmark' in manifest:
        auxiliary_benchmarks.append((ROOT / manifest['secondary_paired_benchmark'],
                                     manifest['secondary_paired_benchmark_sha256']))
    for auxiliary in manifest.get('additional_paired_benchmarks', []):
        auxiliary_benchmarks.append((ROOT / auxiliary['path'], auxiliary['sha256']))
    for auxiliary_index, (secondary_path, secondary_sha256) in enumerate(auxiliary_benchmarks):
        assert hashlib.sha256(secondary_path.read_bytes()).hexdigest() == secondary_sha256
        secondary = json.loads(secondary_path.read_text())
        assert secondary['status'] == 'VERIFIED_NOINVERT_SINGLE_N_SPEED_COMPARISON_NOT_A_RANGE_CLASSIFICATION'
        assert secondary['speed_ratio'] == secondary['baseline']['seconds'] / secondary['verified_curve_table']['seconds']
        secondary_gp_times = []
        accepted_solver_hashes = ({manifest['base_sha256'], manifest['solver_sha256'],
                                   secondary.get('baseline_solver_sha256')} | historical_solver_hashes)
        for key in ('baseline', 'verified_curve_table'):
            measured = secondary[key]
            assert measured['solver_sha256'] in accepted_solver_hashes
            assert hashlib.sha256((ROOT / measured['solver']).read_bytes()).hexdigest() == measured['solver_sha256']
            assert not measured['reused_existing'] and not measured['allow_inverted']
            proof = ROOT / measured['path']
            assert hashlib.sha256(proof.read_bytes()).hexdigest() == measured['proof_sha256']
            assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == measured['log_sha256']
            assert hashlib.sha256((ROOT / measured['report']).read_bytes()).hexdigest() == measured['report_sha256']
            _, measured_solutions, measured_actions = supplementary_evidence.retry_actions(proof, secondary['n'], secondary['n'])
            assert len(measured_actions) == 1 and all(valid for valid, _, _ in measured_actions)
            assert not measured_solutions and not measured['solutions'] and ' inverted=0 ' in measured['search_ok']
            secondary_gp_times.append(int(measured['search_ok'].rsplit('time=', 1)[1]))
        assert secondary['gp_time_ratio'] == secondary_gp_times[0] / secondary_gp_times[1]
        if 'observed_speedup' in secondary:
            assert secondary['observed_speedup'] == (secondary['speed_ratio'] > 1 and secondary['gp_time_ratio'] > 1)
            assert secondary['deployment_recommendation'] == (
                'REVIEW_FULL_REGRESSION' if secondary['observed_speedup'] else 'HOLD_NO_MEASURED_SPEEDUP')
        secondary_analysis = analyze(secondary['n'], ROOT / secondary['baseline']['path'])
        assert secondary_analysis['curve_class_count'] == secondary['curve_class_count'] > 0
        secondary_partial = secondary.get('partial_curve_coverage_not_whole_n_curve_proof', False)
        assert secondary_partial == (not secondary_analysis['all_classes_excluded'])
        assert secondary_partial == any(row['curve_certificate'] is None or row['survivors']
                                       for row in secondary_analysis['classes'])
        assert secondary['all_covered_classes_excluded'] and secondary['curve_table_activated']
        assert secondary['activated_class_count'] == len(secondary['class_checks']) > 0
        assert hashlib.sha256((ROOT / secondary['curve_table_audit']).read_bytes()).hexdigest() == secondary['curve_table_audit_sha256']
        certificates = {row['K']: row for row in secondary['activated_curve_certificates']}
        activated_Ks = set(secondary['activated_curve_Ks'])
        assert set(certificates) == activated_Ks == {row['K'] for row in secondary['class_checks']}
        assert secondary['activated_curve_K'] in activated_Ks
        for K in activated_Ks:
            curve = load_curve_certificate(K, secondary['n'])
            expected = certificates[K]
            assert curve['certificate_sha256'] == expected['certificate_sha256']
            assert curve['curve_raw_sha256'] == expected['curve_raw_sha256']
            assert curve['integral_points'] == expected['integral_points']
            marker = f'MORDELL_INTEGRAL_TABLE K={K} '
            assert marker in (ROOT / secondary['verified_curve_table']['path']).read_text()
            assert marker not in (ROOT / secondary['baseline']['path']).read_text()
        primary_curve = load_curve_certificate(secondary['activated_curve_K'], secondary['n'])
        assert secondary['curve_certificate_sha256'] == primary_curve['certificate_sha256']
        assert secondary['curve_raw_sha256'] == primary_curve['curve_raw_sha256']
        for expected in secondary['class_checks']:
            matches = [case for case in secondary_analysis['classes'] if case['K'] == expected['K'] and
                       case['delta'] == expected['delta'] and case['class_g_a_b_c'] == expected['class_g_a_b_c']]
            assert len(matches) == 1
            point_checks, survivors = evaluate_class(secondary['n'], matches[0], certificates[expected['K']]['integral_points'])
            assert point_checks == expected['point_checks'] and survivors == expected['survivors'] == []
        auxiliary_label = 'secondary' if auxiliary_index == 0 else f'additional_{auxiliary_index}'
        checks[f'joint_descent_{auxiliary_label}_paired_complete_curve_exclusion'] = len(secondary['class_checks'])
        checks[f'joint_descent_{auxiliary_label}_paired_partial_curve_coverage'] = secondary_partial
        checks[f'joint_descent_{auxiliary_label}_observed_speedup'] = secondary.get(
            'observed_speedup', secondary['speed_ratio'] > 1 and secondary['gp_time_ratio'] > 1)
    for auxiliary in manifest.get('unactivated_paired_benchmarks', []):
        unactivated_path = ROOT / auxiliary['path']
        assert hashlib.sha256(unactivated_path.read_bytes()).hexdigest() == auxiliary['sha256']
        unactivated = json.loads(unactivated_path.read_text())
        assert unactivated['status'] == 'VERIFIED_NOINVERT_SINGLE_N_SPEED_COMPARISON_NOT_A_RANGE_CLASSIFICATION'
        assert not unactivated['curve_table_activated'] and unactivated['no_curve_speedup_claim']
        assert unactivated['curve_class_count'] == unactivated['activated_class_count'] == 0
        assert unactivated['activated_curve_Ks'] == unactivated['activated_curve_certificates'] == []
        assert unactivated['historical_curve_class_count'] == len(unactivated['class_checks']) > 0
        assert unactivated['historical_classes_excluded'] and unactivated['all_covered_classes_excluded']
        assert not unactivated['partial_curve_coverage_not_whole_n_curve_proof']
        assert unactivated['deployment_recommendation'] == 'HOLD_NO_CURVE_ACTIVATION'
        assert unactivated['speed_ratio'] == unactivated['baseline']['seconds'] / unactivated['verified_curve_table']['seconds']
        unactivated_gp_times = []
        accepted_solver_hashes = {manifest['base_sha256'], manifest['solver_sha256'], unactivated.get('baseline_solver_sha256')}
        for key in ('baseline', 'verified_curve_table'):
            measured = unactivated[key]
            assert measured['solver_sha256'] in accepted_solver_hashes
            assert hashlib.sha256((ROOT / measured['solver']).read_bytes()).hexdigest() == measured['solver_sha256']
            assert not measured['reused_existing'] and not measured['allow_inverted']
            proof = ROOT / measured['path']
            assert hashlib.sha256(proof.read_bytes()).hexdigest() == measured['proof_sha256']
            assert hashlib.sha256(proof.with_suffix('.log').read_bytes()).hexdigest() == measured['log_sha256']
            assert hashlib.sha256((ROOT / measured['report']).read_bytes()).hexdigest() == measured['report_sha256']
            _, measured_solutions, measured_actions = supplementary_evidence.retry_actions(proof, unactivated['n'], unactivated['n'])
            assert len(measured_actions) == 1 and all(valid for valid, _, _ in measured_actions)
            assert not measured_solutions and not measured['solutions'] and ' inverted=0 ' in measured['search_ok']
            assert 'MORDELL_INTEGRAL_TABLE K=' not in proof.read_text()
            unactivated_gp_times.append(int(measured['search_ok'].rsplit('time=', 1)[1]))
        assert unactivated['gp_time_ratio'] == unactivated_gp_times[0] / unactivated_gp_times[1]
        if 'observed_speedup' in unactivated:
            assert unactivated['observed_speedup'] == (unactivated['speed_ratio'] > 1 and unactivated['gp_time_ratio'] > 1)
        unactivated_analysis = analyze(unactivated['n'], ROOT / unactivated['baseline']['path'])
        assert unactivated_analysis['curve_class_count'] == 0
        assert unactivated['all_classes_excluded'] == unactivated_analysis['all_classes_excluded']
        audit_path = ROOT / unactivated['curve_table_audit']
        assert hashlib.sha256(audit_path.read_bytes()).hexdigest() == unactivated['curve_table_audit_sha256']
        audit = json.loads(audit_path.read_text())
        applications = [row for row in audit['curves'] + audit.get('additional_applications', [])
                        if row['n'] == unactivated['n']]
        assert applications
        certificates = {row['K']: row for row in unactivated['historical_curve_certificates']}
        assert set(certificates) == set(unactivated['historical_curve_Ks']) == {row['K'] for row in unactivated['class_checks']}
        for entry in applications:
            K = entry['K']
            source = ROOT / entry['source_proof']
            assert hashlib.sha256(source.read_bytes()).hexdigest() == entry['source_proof_sha256']
            _, source_solutions, source_actions = supplementary_evidence.retry_actions(source, unactivated['n'], unactivated['n'])
            assert len(source_actions) == 1 and all(valid for valid, _, _ in source_actions)
            verify_solutions(source_solutions)
            class_source = ROOT / entry.get('class_source', entry['source_proof'])
            if 'class_source_sha256' in entry:
                assert hashlib.sha256(class_source.read_bytes()).hexdigest() == entry['class_source_sha256']
            cases = extract_classes(unactivated['n'], class_source.read_text())
            curve = load_curve_certificate(K, unactivated['n'])
            expected_certificate = certificates[K]
            assert curve['certificate_sha256'] == expected_certificate['certificate_sha256']
            assert curve['curve_raw_sha256'] == expected_certificate['curve_raw_sha256']
            assert curve['integral_points'] == expected_certificate['integral_points']
            for expected in [row for row in unactivated['class_checks'] if row['K'] == K]:
                matches = [case for case in cases if case['delta'] == expected['delta'] and
                           case['class_g_a_b_c'] == expected['class_g_a_b_c']]
                assert len(matches) == 1
                point_checks, survivors = evaluate_class(unactivated['n'], matches[0], curve['integral_points'])
                assert point_checks == expected['point_checks'] and survivors == expected['survivors'] == []
        checks['joint_descent_unactivated_historical_classes'] = checks.get(
            'joint_descent_unactivated_historical_classes', 0) + len(unactivated['class_checks'])
    checks['joint_descent_unactivated_paired_benchmarks'] = len(manifest.get('unactivated_paired_benchmarks', []))
    if 'pair_tool' in manifest:
        assert hashlib.sha256((ROOT / manifest['pair_tool']).read_bytes()).hexdigest() == manifest['pair_tool_sha256']
    if 'unactivated_pair_tool' in manifest:
        assert hashlib.sha256((ROOT / manifest['unactivated_pair_tool']).read_bytes()).hexdigest() == manifest['unactivated_pair_tool_sha256']
    if 'recovery_script' in manifest:
        assert hashlib.sha256((ROOT / manifest['recovery_script']).read_bytes()).hexdigest() == manifest['recovery_script_sha256']
    if 'recovery_driver' in manifest:
        assert hashlib.sha256((ROOT / manifest['recovery_driver']).read_bytes()).hexdigest() == manifest['recovery_driver_sha256']
    if 'recovery_frontier' in manifest:
        assert hashlib.sha256((ROOT / manifest['recovery_frontier']).read_bytes()).hexdigest() == manifest['recovery_frontier_sha256']
    if 'watch_driver' in manifest:
        assert hashlib.sha256((ROOT / manifest['watch_driver']).read_bytes()).hexdigest() == manifest['watch_driver_sha256']

    def joint_counts(n, delta, g, a, b, c, modulus, m=1, original_n=None):
        A, off, C, B = class_parameters(delta, g, a, b)
        h_n = n if original_n is None else original_n
        h = h_n * (h_n * h_n - 1) // delta ** 3
        squares = {x * x % modulus for x in range(modulus)}
        curve_pairs = survivors = 0
        for r in range(modulus):
            U = (A * r ** 3 + off) % modulus
            for s in range(modulus):
                if (U * U + C - B * s ** 3) % modulus:
                    continue
                curve_pairs += 1
                p = (delta + g * a * r ** 3) % modulus
                q = c * r * s % modulus
                assert (p ** 3 - n * q ** 3 - delta ** 3) % modulus == 0
                survivors += m * q * h % modulus in squares
        return curve_pairs, survivors

    target = json.loads((ROOT / 'certificates/joint_descent_5857217_solver.json').read_text())['target_class']
    real_cases = [(target['n'], target['delta'], target['g'], target['a'], target['b'], target['c'], target['mod13_curve_pairs'])]
    class_certificate = json.loads((ROOT / 'certificates/joint_descent_5860545_classes.json').read_text())
    real_cases += [(class_certificate['n'], row['delta'], *row['class_g_a_b_c'], row['curve_pair_count'])
                   for row in class_certificate['classes']]
    for n, delta, g, a, b, c, expected_count in real_cases:
        curve_pairs, survivors = joint_counts(n, delta, g, a, b, c, 13)
        assert curve_pairs == expected_count and survivors == 0
    checks['joint_descent_local_mod13_real_classes'] = len(real_cases)
    extended = json.loads((ROOT / manifest['extended_class_certificate']).read_text())
    for row in extended['classes']:
        n, delta, (g, a, b, c), modulus = row['n'], row['delta'], row['class_g_a_b_c'], row['new_modulus']
        curve_pairs, survivors = joint_counts(n, delta, g, a, b, c, modulus)
        assert curve_pairs == row['curve_pair_count'] and survivors == 0
        for old_modulus in (13, 37):
            _, old_survivors = joint_counts(n, delta, g, a, b, c, old_modulus)
            assert old_survivors == row['existing_moduli_joint_survivor_counts'][str(old_modulus)]
    checks['joint_descent_extended_moduli_real_classes'] = len(extended['classes'])
    prime = json.loads((ROOT / manifest['prime_factor_class_certificate']).read_text())
    n, delta, (g, a, b, c), modulus = prime['n'], prime['delta'], prime['class_g_a_b_c'], prime['new_modulus']
    curve_pairs, survivors = joint_counts(n, delta, g, a, b, c, modulus)
    assert curve_pairs == prime['curve_pair_count'] == 0 and survivors == 0
    for old_modulus in (13, 19, 31, 37):
        _, old_survivors = joint_counts(n, delta, g, a, b, c, old_modulus)
        assert old_survivors == prime['existing_moduli_joint_survivor_counts'][str(old_modulus)]
    checks['joint_descent_prime_factor_real_classes'] = 1
    mod9 = json.loads((ROOT / manifest['class_certificate']).read_text())
    n, delta, (g, a, b, c), modulus = mod9['n'], mod9['delta'], mod9['class_g_a_b_c'], mod9['new_modulus']
    curve_pairs, survivors = joint_counts(n, delta, g, a, b, c, modulus)
    assert curve_pairs == mod9['curve_pair_count'] and survivors == 0
    for old_modulus in (13, 19, 31, 37):
        _, old_survivors = joint_counts(n, delta, g, a, b, c, old_modulus)
        assert old_survivors == mod9['existing_moduli_joint_survivor_counts'][str(old_modulus)]
    checks['joint_descent_mod9_real_classes'] = 1
    if 'mod81_class_certificate' in manifest:
        certificate_path = ROOT / manifest['mod81_class_certificate']
        assert hashlib.sha256(certificate_path.read_bytes()).hexdigest() == manifest['mod81_class_certificate_sha256']
        mod81 = json.loads(certificate_path.read_text())
        assert hashlib.sha256((ROOT / mod81['baseline_solver']).read_bytes()).hexdigest() == mod81['baseline_solver_sha256']
        for row in mod81['rows']:
            n, delta, (g, a, b, c), modulus = row['n'], row['delta'], row['class_g_a_b_c'], row['modulus']
            assert row['m'] == 1 and modulus == 81
            curve_pairs, survivors = joint_counts(n, delta, g, a, b, c, modulus)
            assert curve_pairs == row['curve_pair_count'] == 81 and survivors == row['joint_survivor_count'] == 0
            assert row['base_cube_descent_local'] == row['base_cube_descent_joint_local'] == 0
            command = f'print("MOD81_RESULT {n} ",cube_descent_joint_local({n},1,{g},{a},{b},{c},{delta}));\n'
            environment = os.environ.copy()
            environment.update(NMIN='1', NMAX='1', NOINVERTEDCUBEDESCENT='1')
            result = subprocess.run([gp, '-q', str(ROOT / manifest['solver'])], input=command,
                                    text=True, capture_output=True, env=environment, cwd=ROOT, timeout=args.timeout)
            assert result.returncode == 0 and 'THUE_ERROR' not in result.stderr, result.stderr[-2000:]
            assert 'DESCENT_JOINT_LOCAL_EXCLUDED modulus=81' in result.stdout
            assert f'MOD81_RESULT {n} 1' in result.stdout
        checks['joint_descent_mod81_real_classes'] = len(mod81['rows'])
    if 'mod81_reduced_class_certificate' in manifest:
        certificate_path = ROOT / manifest['mod81_reduced_class_certificate']
        assert hashlib.sha256(certificate_path.read_bytes()).hexdigest() == manifest['mod81_reduced_class_certificate_sha256']
        reduced = json.loads(certificate_path.read_text())
        n, d, m, delta = reduced['N'], reduced['d'], reduced['m'], reduced['delta']
        g, a, b, c = reduced['class_g_a_b_c']
        curve_pairs, survivors = joint_counts(d, delta, g, a, b, c, 81, m=m, original_n=n)
        assert curve_pairs == reduced['curve_pair_count'] == 81 and survivors == reduced['joint_survivor_count'] == 0
        assert reduced['base_cube_descent_local'] == reduced['base_cube_descent_joint_local'] == 0
        assert {m * c * r * s * reduced['h'] % 81 for r, s in reduced['curve_pairs']} == set(reduced['qh_residues']) == {54}
        command = f'print("MOD81_REDUCED_RESULT {n} ",cube_descent_joint_local({n},{m},{g},{a},{b},{c},{delta}));\n'
        environment = os.environ.copy()
        environment.update(NMIN='1', NMAX='1', NOINVERTEDCUBEDESCENT='1')
        result = subprocess.run([gp, '-q', str(ROOT / manifest['solver'])], input=command,
                                text=True, capture_output=True, env=environment, cwd=ROOT, timeout=args.timeout)
        assert result.returncode == 0 and 'THUE_ERROR' not in result.stderr, result.stderr[-2000:]
        assert 'DESCENT_JOINT_LOCAL_EXCLUDED modulus=81' in result.stdout
        assert f'MOD81_REDUCED_RESULT {n} 1' in result.stdout
        checks['joint_descent_mod81_reduced_real_classes'] = 1
    import run_frontier_reproof_scheduler as frontier_scheduler
    with TemporaryDirectory(dir=ROOT / 'work') as temporary:
        temporary = Path(temporary)
        directory = temporary / 'thue_retries/000000'
        directory.mkdir(parents=True)
        proof = directory / '3_fulltest.txt'
        log = proof.with_suffix('.log')
        proof.write_text('SEARCH_OK 3 cube\nCHUNK_FINISHED 3 3\n')
        log.write_text('')
        with patch.object(frontier_scheduler, 'RAW_PROOF_TREES', [str(directory.parent)]), \
                patch.object(frontier_scheduler, 'retry_actions', wraps=frontier_scheduler.retry_actions) as parser:
            frontier_scheduler.proof_cache.clear()
            assert frontier_scheduler.has_complete_raw_proof(3)
            assert frontier_scheduler.has_complete_raw_proof(3)
            assert parser.call_count == 1
            old = proof.stat().st_mtime_ns
            proof.write_text('THUE_BEGIN 3 D=1\n')
            os.utime(proof, ns=(old, old + 1000000000))
            assert not frontier_scheduler.has_complete_raw_proof(3)
            assert not frontier_scheduler.has_complete_raw_proof(3)
            assert parser.call_count == 2
            old = proof.stat().st_mtime_ns
            proof.write_text('SEARCH_OK 3 cube\nCHUNK_FINISHED 3 3\n')
            os.utime(proof, ns=(old, old + 2000000000))
            assert frontier_scheduler.has_complete_raw_proof(3)
            assert parser.call_count == 3
            old = log.stat().st_mtime_ns
            log.write_text('bad diagnostic\n')
            os.utime(log, ns=(old, old + 3000000000))
            assert not frontier_scheduler.has_complete_raw_proof(3)
            assert parser.call_count == 4
        frontier_scheduler.proof_cache.clear()
        for n in range(frontier_scheduler.PROOF_CACHE_LIMIT + 1):
            frontier_scheduler.has_complete_raw_proof(n)
        assert len(frontier_scheduler.proof_cache) == frontier_scheduler.PROOF_CACHE_LIMIT
        assert 0 not in frontier_scheduler.proof_cache
        frontier_scheduler.proof_cache.clear()
    checks['frontier_raw_proof_cache_mtime_log_and_limit'] = True
    import audit_final_source_hashes as final_source_audit
    original_chain_records = final_source_audit.chain_records
    repeated = [
        {'n': 1, 'source': 'A', 'status': 'SEARCH_OK 1 first'},
        {'n': 1, 'source': 'A', 'status': 'RETRACTED 1'},
        {'n': 1, 'source': 'B', 'status': 'SEARCH_OK 1 second'},
        {'n': 1, 'source': 'B', 'status': 'RETRACTED 1'},
        {'n': 1, 'source': 'A', 'status': 'SEARCH_OK 1 third'},
        {'n': 1, 'source': 'A', 'status': 'RETRACTED 1'},
        {'n': 1, 'source': 'A', 'status': 'SEARCH_OK 1 current'},
    ]
    try:
        final_source_audit.chain_records = lambda report: iter(repeated)
        adopted = list(final_source_audit.adopted_records({'certified_n': 1}))
        assert len(adopted) == 1 and adopted[0]['status'] == 'SEARCH_OK 1 current'
    finally:
        final_source_audit.chain_records = original_chain_records
    checks['adopted_records_apply_retractions_sequentially'] = True
    checks['device_redaction'] = validate_device_redaction()
    report = {
        'gp': gp, 'elapsed_seconds': round(time.time() - started, 3),
        'checks': checks, 'status': 'ALL_PARI_REGRESSIONS_PASSED',
    }
    destination = ROOT / 'certificates' / 'pari_regression.json'
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
