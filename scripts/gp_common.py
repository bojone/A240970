from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def resolve_gp(explicit=None):
    candidates = [explicit, os.environ.get('GP'), shutil.which('gp')]
    candidates += [ROOT / 'tools' / 'gp-sta', ROOT.parent / 'pari-2.19.0-gmp' / 'Olinux-x86_64' / 'gp-sta']
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if path.is_file() and os.access(path, os.X_OK):
            return str(path.resolve())
        found = shutil.which(str(candidate))
        if found:
            return found
    raise RuntimeError('PARI/GP was not found; set GP=/path/to/gp (version 2.19 with GMP is recommended)')


def gp_environment(start, end, *, numsplit=16, profile='0', countonly='0', dlist='0', nlist=None, cube_limit=10000000):
    env = os.environ.copy()
    env.update({
        'NMIN': str(start), 'NMAX': str(end), 'NESELECT': '1',
        'COUNTONLY': countonly, 'NUMSPLIT': str(numsplit), 'PROFILE': profile,
        'DLIST': dlist, 'NLIST': nlist or '0', 'CUBELIMIT': str(cube_limit),
    })
    return env


def gp_snapshot(script, mtime_ns, size):
    source = ROOT / 'src' / script
    if source.parent != ROOT / 'src' or source.suffix != '.gp':
        raise ValueError('GP scripts must be direct .gp children of src')
    initial = source.stat()
    data = source.read_bytes()
    current = source.stat()
    initial_signature = (initial.st_dev, initial.st_ino, initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns)
    current_signature = (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns)
    if initial_signature != current_signature or (current.st_mtime_ns, current.st_size) != (mtime_ns, size):
        raise RuntimeError(f'GP source changed while being copied: {script}')
    digest = hashlib.sha256(data).hexdigest()
    snapshot = ROOT / 'build' / 'gp_snapshots' / digest / source.name
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    if not snapshot.exists():
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=snapshot.parent, prefix=snapshot.name + '.', delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(data)
            os.replace(temporary, snapshot)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    if hashlib.sha256(snapshot.read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'GP snapshot hash mismatch: {snapshot}')
    return snapshot


def gp_command(gp, script, precision=None):
    source = ROOT / 'src' / script
    stat = source.stat()
    snapshot = gp_snapshot(script, stat.st_mtime_ns, stat.st_size)
    command = [str(gp), '-q']
    if precision:
        command += ['-D', f'realprecision={precision}']
    command.append(str(snapshot))
    return command


def gp_stderr_is_clean(text):
    return all(not line.strip() or (line.startswith('  ***') and ' Warning:' in line)
               for line in text.splitlines())


def gp_log_is_clean(path):
    return not path.is_file() or path.stat().st_size == 0 or gp_stderr_is_clean(path.read_text())


def successful_output(text, start, end):
    if any(marker in text for marker in ('SEARCH_UNRESOLVED ', 'THUE_ERROR ', 'N_ERROR ', 'PARTIAL_OK ', 'FILTER_OK ')):
        return False
    lines = text.splitlines()
    if lines.count(f'CHUNK_FINISHED {start} {end}') != 1:
        return False
    if any(line.startswith('CHUNK_FINISHED ') and line != f'CHUNK_FINISHED {start} {end}' for line in lines):
        return False
    try:
        solutions = parse_solutions(text)
    except (ValueError, IndexError):
        return False
    if any(n <= 0 or k <= 0 or y <= 0 or closed_sum(n, k) != y ** 3 for n, k, y in solutions):
        return False
    return all(sum(line.startswith(f'SEARCH_OK {n} ') for line in lines) == 1
               for n in range(start, end + 1))


def single_success(text, n):
    return successful_output(text, n, n)


def parse_solutions(text):
    solutions = set()
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith('SOLUTION '):
            fields = line.split()
            if len(fields) < 4:
                raise ValueError(f'malformed SOLUTION at line {number}: {line}')
            try:
                solutions.add(tuple(map(int, fields[1:4])))
            except ValueError as error:
                raise ValueError(f'noninteger SOLUTION at line {number}: {line}') from error
    return solutions


def original_sum(n, k):
    return sum(i ** 3 for i in range(k, k + n))


def closed_sum(n, k):
    a, b = k - 1, k + n - 1
    return (b * (b + 1) // 2) ** 2 - (a * (a + 1) // 2) ** 2


def verify_solutions(solutions, direct=True):
    rows = sorted(solutions)
    for n, k, y in rows:
        assert n > 0 and k > 0 and y > 0, (n, k, y)
    if not direct:
        for n, k, y in rows:
            assert closed_sum(n, k) == y ** 3, (n, k, y)
        return
    checker = ROOT / 'build' / 'verify_witnesses'
    if rows and sum(n for n, _, _ in rows) > 1000000 and checker.is_file() and os.access(checker, os.X_OK):
        work = ROOT / 'work'
        work.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tsv', dir=work, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write('n\tk\ty\n')
            for n, k, y in rows:
                handle.write(f'{n}\t{k}\t{y}\n')
        try:
            result = subprocess.run([str(checker), str(temporary)], text=True, capture_output=True, timeout=120, check=False)
        except (OSError, subprocess.TimeoutExpired):
            result = None
        finally:
            temporary.unlink(missing_ok=True)
        if result is not None and result.returncode == 0:
            for n, k, y in rows:
                assert closed_sum(n, k) == y ** 3, (n, k, y)
            return
    for n, k, y in rows:
        assert original_sum(n, k) == y ** 3, (n, k, y)
        assert closed_sum(n, k) == y ** 3, (n, k, y)


def run_gp(gp, script, start, end, *, precision=None, numsplit=16, nlist=None, timeout=300):
    return subprocess.run(
        gp_command(gp, script, precision),
        env=gp_environment(start, end, numsplit=numsplit, nlist=nlist),
        cwd=ROOT, text=True, capture_output=True, timeout=timeout,
    )
