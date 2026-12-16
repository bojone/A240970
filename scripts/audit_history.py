#!/usr/bin/env python3
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
import collections
import gzip
import hashlib
import json
import re
import tarfile

from gp_common import ROOT, gp_log_is_clean, gp_stderr_is_clean, parse_solutions, single_success, successful_output, verify_solutions
from certify_group import sections
from collect_results import retry_files

LIMIT = 10000000


def representative_witnesses(solutions):
    representatives = {}
    for row in sorted(solutions):
        representatives.setdefault(row[0], row)
    return set(representatives.values())


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def source_with_hash(script, expected_hash):
    path = Path(script)
    if path.is_absolute() or '..' in path.parts:
        raise AssertionError(f'invalid solver path: {script}')
    if len(path.parts) == 1:
        base = ROOT / 'src' / path
    elif len(path.parts) == 2 and path.parts[0] in {'src', 'scripts'}:
        base = ROOT / path
    else:
        raise AssertionError(f'invalid solver path: {script}')
    candidates = [base, base.with_name(base.stem + '_pre_lut' + base.suffix),
                  base.with_name(base.stem + '_pre_h1' + base.suffix)]
    candidates += [ROOT / 'experiments' / f'{base.stem}{suffix}{base.suffix}'
                   for suffix in ('_pre_lut', '_pre_h1')]
    for candidate in candidates:
        if candidate.is_file() and digest(candidate) == expected_hash:
            return candidate
    raise AssertionError(f'no source with recorded hash: {script}')


def audit_group_sources(source):
    source = source.resolve()
    paths = set()
    reports = [(path, json.loads(path.read_text()))
               for path in sorted((source / 'thue_groups').glob('*.json'))]
    jsonl = source / 'thue_groups' / 'reports.jsonl'
    if jsonl.exists():
        reports.extend((jsonl, json.loads(line)) for line in jsonl.read_text().splitlines() if line.strip())
        paths.add(jsonl)
    for report_path, report in reports:
        raw = source / report['raw_output']
        assert raw.is_file() and digest(raw) == report['raw_sha256'], raw
        script = source_with_hash(report['script'], report['script_sha256'])
        grouped, unterminated = sections(raw.read_text())
        assert report['unterminated_output'] == bool(unterminated), report_path
        ns = set(report['ns'])
        certified = set(report['certified_n'])
        unresolved = set(report['unresolved_n'])
        assert len(ns) == len(report['ns']) and certified <= ns and unresolved <= ns
        assert not certified & unresolved
        for n in certified:
            assert single_success(grouped[n], n), n
            target = source / 'thue_retries' / f'{n}_fullgroup.txt'
            if target.exists():
                assert grouped[n] == target.read_text(), n
        if report['status'] == 'GROUP_CERTIFIED':
            assert not unresolved and not report['timed_out']
            assert report['process_returncode'] == 0 and not unterminated
        else:
            assert report['status'] == 'GROUP_INCOMPLETE'
        paths.add(report_path)
        paths.add(raw)
        log = raw.with_suffix('.log')
        assert not certified or gp_log_is_clean(log), log
        if log.exists():
            paths.add(log)
    return paths


def main():
    parser = argparse.ArgumentParser(description='Normalize ten-million-range evidence without trusting certified_n caches')
    parser.add_argument('--source-root', type=Path, default=ROOT / 'work')
    parser.add_argument('--out', type=Path, default=ROOT / 'certificates')
    parser.add_argument('--extra-root', type=Path, default=ROOT / 'work' / 'completion' / 'thue_retries')
    parser.add_argument('--legacy-reject', type=Path, default=ROOT / 'certificates' / 'rejected_legacy_n.txt')
    parser.add_argument('--workers', type=int, default=1, help='Parallel raw-log readers; merge order and proof semantics are unchanged')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('workers must be positive')
    source = args.source_root.resolve()
    out = args.out.resolve()
    extra_root = args.extra_root.resolve()
    rejected_legacy = {int(x) for x in args.legacy_reject.read_text().split()} if args.legacy_reject.exists() else set()
    out.mkdir(parents=True, exist_ok=True)

    def source_label(path):
        try:
            return str(Path('extra') / path.relative_to(extra_root))
        except ValueError:
            return str(Path('original') / path.relative_to(source))
    ok = {}
    errors = {}
    unresolved = {}
    solutions = set()
    bad_logs = []
    archive_paths = audit_group_sources(source)
    strict_dir = source / 'thue_strict_chunks'
    for path in sorted(strict_dir.glob('*.txt')):
        start = int(path.stem)
        end = min(start + 99, LIMIT)
        archive_paths.add(path)
        log = path.with_suffix('.log')
        bad_log = not gp_log_is_clean(log) or (log.exists() and re.search(
            r'syntax error|bug in thue|overflow|not a function|incorrect type|unexpected|domain error|precision too low',
            log.read_text(), re.I))
        if log.exists():
            archive_paths.add(log)
        if bad_log:
            bad_logs.append(str(log.relative_to(source)))
        text = path.read_text()
        finished = f'CHUNK_FINISHED {start} {end}' in text
        candidates = {}
        for line in text.splitlines():
            if line.startswith('SEARCH_OK '):
                n = int(line.split()[1])
                candidates[n] = line
            elif line.startswith('THUE_ERROR '):
                match = re.match(r'THUE_ERROR n=(\d+) D=(\d+)', line)
                if match:
                    n, d = map(int, match.groups())
                    errors.setdefault(n, set()).add(d)
            elif line.startswith('SEARCH_UNRESOLVED '):
                n = int(line.split()[1])
                unresolved[n] = path
            elif line.startswith('N_ERROR '):
                n = int(line.split()[1])
                unresolved[n] = path
                errors.setdefault(n, set()).add(-1)
            elif line.startswith('SOLUTION '):
                fields = line.split()
                solutions.add(tuple(map(int, fields[1:4])))
        if not bad_log and not errors and not unresolved:
            if successful_output(text, start, end):
                for n, line in candidates.items():
                    ok[n] = ('strict_chunk', path, line)
    equation_ok = collections.defaultdict(list)
    retry_success = {}
    legacy_success = {}
    conflicts = []

    def retry_actions(path):
        text = path.read_text()
        clean_log = gp_log_is_clean(path.with_suffix('.log'))
        equations = []
        for line in text.splitlines():
            if line.startswith('EQUATION_OK '):
                _, n, d = line.split()[:3]
                equations.append((int(n), int(d)))
        file_solutions = parse_solutions(text)
        if path.name.endswith('_fullne.txt'):
            n = int(path.name.split('_')[0])
            marker = f'NE_FINISHED {n}'
            clean = (
                f'SEARCH_OK {n}' in text and marker in text
                and 'MISMATCH' not in text and 'ERROR' not in text
                and 'SEARCH_UNRESOLVED ' not in text
            )
            legacy = None
            if clean:
                ds = [int(match.group(1)) for match in re.finditer(rf'^NE n={n} D=(\d+) ', text, re.M)]
                if len(ds) == len(set(ds)) and all(n * (n * n - 1) % d == 0 for d in ds):
                    legacy = (n, path, f'SEARCH_OK {n}', ds)
            return path, equations, file_solutions, legacy, [], []
        candidates = []
        file_conflicts = []
        for line in text.splitlines():
            if not line.startswith('SEARCH_OK '):
                continue
            n = int(line.split()[1])
            if not 1 <= n <= LIMIT:
                continue
            if not clean_log or not single_success(text, n):
                file_conflicts.append({'n': n, 'source': str(path.relative_to(source))})
                continue
            candidates.append((n, line))
        return path, equations, file_solutions, None, candidates, file_conflicts

    paths = retry_files(source / 'thue_retries')
    if args.workers == 1:
        results = map(retry_actions, paths)
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            results = pool.map(retry_actions, paths)
    for path, equations, file_solutions, legacy, candidates, file_conflicts in results:
        for pair in equations:
            equation_ok[pair].append(path)
        solutions |= file_solutions
        if legacy is not None:
            n, source_path, line, ds = legacy
            legacy_success[n] = (source_path, line, ds)
        conflicts.extend(file_conflicts)
        for n, line in candidates:
            if n not in retry_success or path.name.endswith('fullcrtverified.txt'):
                retry_success[n] = (path, line)
    for path in sorted((source / 'thue_groups').glob('*.txt')):
        clean_log = gp_log_is_clean(path.with_suffix('.log'))
        grouped, _ = sections(path.read_text())
        for n, section in grouped.items():
            if not 1 <= n <= LIMIT:
                continue
            solutions |= parse_solutions(section)
            if not clean_log or not single_success(section, n):
                continue
            status = next((line for line in section.splitlines() if line.startswith('SEARCH_OK ')), '')
            if status:
                ok[n] = ('retry_group', path, status)
    for n, ds in errors.items():
        recoverable = (
            n in unresolved
            and f'SEARCH_UNRESOLVED {n}' in unresolved[n].read_text()
            and -1 not in ds
            and all((n, d) in equation_ok for d in ds)
        )
        if n in retry_success or recoverable:
            if n in retry_success:
                path, line = retry_success[n]
                ok[n] = ('retry_full', path, line)
            else:
                ok[n] = ('equation_recovery', unresolved[n], 'D=' + ','.join(map(str, sorted(ds))))
    for n, (path, line) in retry_success.items():
        if n not in ok:
            ok[n] = ('retry_full', path, line)
    for n, (path, line, ds) in legacy_success.items():
        if n not in ok:
            rejected_legacy.add(n)
    missing = sorted(set(range(1, LIMIT + 1)) - set(ok))
    extra_success = {}
    extra_paths = set()
    if extra_root.is_dir():
        for path in retry_files(extra_root):
            extra_paths.add(path)
            text = path.read_text()
            solutions |= parse_solutions(text)
            for line in text.splitlines():
                if not line.startswith('SEARCH_OK '):
                    continue
                n = int(line.split()[1])
                if n not in missing:
                    continue
                clean = (
                    f'SEARCH_UNRESOLVED {n}' not in text
                    and f'THUE_ERROR n={n} ' not in text
                    and f'N_ERROR {n} ' not in text
                    and f'CHUNK_FINISHED {n} {n}' in text
                    and 'PARTIAL_OK ' not in text and 'FILTER_OK ' not in text
                )
                if not clean:
                    conflicts.append({'n': n, 'source': source_label(path)})
                    continue
                if n not in extra_success or path.name.endswith('recheck_full.txt'):
                    extra_success[n] = (path, line)
                extra_paths.add(path)
    for n, (path, line) in extra_success.items():
        ok[n] = ('recheck_full', path, line)
    missing = sorted(set(range(1, LIMIT + 1)) - set(ok))
    if missing:
        (out / 'missing_n.txt').write_text(''.join(f'{n}\n' for n in missing))
        raise RuntimeError(f'original evidence is incomplete: {len(missing)} missing, first={missing[:30]}')
    if (out / 'missing_n.txt').exists():
        (out / 'missing_n.txt').unlink()
    verify_solutions(solutions)
    cube_witnesses = set()
    for line in (ROOT / 'data' / 'cube_solutions.txt').read_text().splitlines():
        fields = dict(item.split('=') for item in line.split())
        cube_witnesses.add(tuple(int(fields[key]) for key in ('n', 'k', 'y')))
    all_good = solutions | cube_witnesses | {(1, 1, 1)}
    verify_solutions(all_good)
    witnesses = representative_witnesses(all_good)
    baseline_path = ROOT.parent / 'A240970' / 'data' / 'good_witnesses.tsv'
    if baseline_path.exists():
        baseline = {tuple(map(int, line.split('\t')[:3])) for line in baseline_path.read_text().splitlines()[1:]}
        if not baseline <= all_good:
            raise RuntimeError(f'known million-range witnesses are missing: {sorted(baseline-all_good)}')
    with (ROOT / 'data' / 'noncube_solutions.tsv').open('w') as handle:
        handle.write('n\tk\ty\n')
        for n, k, y in sorted(solutions):
            handle.write(f'{n}\t{k}\t{y}\n')
    with (ROOT / 'data' / 'good_witnesses.tsv').open('w') as handle:
        handle.write('n\tk\ty\n')
        for n, k, y in sorted(witnesses):
            handle.write(f'{n}\t{k}\t{y}\n')
    (ROOT / 'data' / 'good_n.txt').write_text(''.join(f'{n}\n' for n, _, _ in sorted(witnesses)))
    original_certified = {int(x) for x in (source / 'certified_n.txt').read_text().split()}
    if original_certified != set(ok) - set(extra_success):
        raise RuntimeError('original certified_n differs from raw evidence after excluding separately archived completion logs')
    (out / 'recheck_n.txt').write_text(''.join(f'{n}\n' for n in sorted(extra_success)))
    referenced = set(archive_paths) | extra_paths
    for kind, path, detail in ok.values():
        referenced.add(path)
    for paths in equation_ok.values():
        referenced.update(paths)
    for path in list(referenced):
        log = path.with_suffix('.log')
        if log.exists():
            referenced.add(log)
    archive = out / 'original_success_logs.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        for path in sorted(referenced):
            tar.add(path, arcname=source_label(path))
    with (out / 'search_index.tsv').open('w') as handle:
        handle.write('n\tkind\tsource\tdetail\n')
        for n in sorted(ok):
            kind, path, detail = ok[n]
            handle.write(f'{n}\t{kind}\t{source_label(path)}\t{detail}\n')
    (out / 'search_index.tsv.gz').write_bytes(gzip.compress((out / 'search_index.tsv').read_bytes()))
    (out / 'search_index.tsv').unlink()
    with gzip.open(out / 'legacy_ne_index.tsv.gz', 'wt') as handle:
        handle.write('n\tD\n')
        for n in sorted(ok):
            if ok[n][0] == 'legacy_ne':
                for d in legacy_success[n][2]:
                    handle.write(f'{n}\t{d}\n')
    with gzip.open(out / 'certified_n.txt.gz', 'wt') as handle:
        for n in sorted(ok):
            handle.write(f'{n}\n')
    with (out / 'source_hashes.tsv').open('w') as handle:
        handle.write('path\tsha256\n')
        for path in sorted(referenced):
            handle.write(f'{source_label(path)}\t{digest(path)}\n')
    (out / 'source_hashes.tsv.gz').write_bytes(gzip.compress((out / 'source_hashes.tsv').read_bytes()))
    (out / 'source_hashes.tsv').unlink()
    kinds = collections.Counter(kind for kind, _, _ in ok.values())
    report = {
        'status': 'ORIGINAL_EVIDENCE_INDEXED', 'certified_n': len(ok),
        'coverage': [1, LIMIT], 'source_kinds': dict(kinds),
        'strict_bad_logs': bad_logs,
        'strict_unresolved_after_recovery': sorted(set(unresolved) - set(ok)),
        'contradictory_retry_successes': conflicts,
        'noncube_solution_rows': len(solutions),
        'archive': archive.name, 'archive_members': len(referenced),
        'archive_uncompressed_bytes': sum(path.stat().st_size for path in referenced),
        'archive_compressed_bytes': archive.stat().st_size,
        'archive_sha256': digest(archive),
        'note': 'No certified_n cache is used as a source of proof; all rows refer to raw logs in the archive.',
    }
    if bad_logs or conflicts:
        raise RuntimeError(json.dumps(report, ensure_ascii=False))
    (out / 'original_evidence_audit.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    (out / 'collector_summary.txt').write_text(
        f'certified_n {LIMIT}\ncontinuous_prefix {LIMIT}\nunresolved_n []\nbad_logs []\n'
        f'source_kinds {dict(kinds)}\nnoncube_solution_rows {len(solutions)}\nALL_TEN_MILLION_CERTIFIED\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
