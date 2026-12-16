#!/usr/bin/env python3
import hashlib
import json
import subprocess
import time

from gp_common import ROOT, verify_solutions
from verify_results import cube_rows, validate_cube_proof


def main():
    started = time.time()
    build = ROOT / 'build'
    build.mkdir(exist_ok=True)
    executable = build / 'cube_scan'
    subprocess.run(['g++', '-O2', '-std=c++17', '-fopenmp', str(ROOT / 'src' / 'cube_scan.cpp'), '-o', str(executable)], check=True)
    raw = subprocess.run([str(executable), '464'], text=True, capture_output=True, check=True).stdout
    destination = ROOT / 'data' / 'cube_solutions_100m.txt'
    destination.write_text(raw)
    rows = validate_cube_proof(fresh_python=True, cube_limit=100000000)
    assert rows == cube_rows(destination)
    verify_solutions(rows)
    report = {
        'status': 'CUBE_PROOF_464_OK',
        'cube_limit': 100000000,
        'max_m': 464,
        'data_sha256': hashlib.sha256(destination.read_bytes()).hexdigest(),
        'cube_n': len(rows),
        'previous_cube_n': 142,
        'new_cube_n': len(rows) - 142,
        'independent_implementations': ['C++', 'Python'],
        'elapsed_seconds': round(time.time() - started, 3),
    }
    (ROOT / 'certificates' / 'cube_100m_audit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
