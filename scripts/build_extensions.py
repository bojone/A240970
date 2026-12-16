#!/usr/bin/env python3
"""One-command builder for all PARI/GP C extensions used by the production solvers.

Usage:
  python3 scripts/build_extensions.py [--pari-dir /path/to/pari-2.19.0-build]

Auto-detects PARI/GP headers from (in order):
  1. --pari-dir or $PARI_DIR (a PARI source/build tree with Olinux-*/pari.cfg)
  2. ../pari-2.19.0-gmp relative to the project root
  3. System-installed headers (/usr/include/pari, /usr/local/include/pari)

Each library is compiled to build/<name>/<sha256-of-source>/lib<name>.so, matching
the content-addressed layout used by the GP solvers. A manifest mapping every
library name to its built .so path is written to build/extensions_env.json.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOLVERS = [
    ROOT / 'experiments/thue_compact_filtered_direct_v11_hiprec.gp',
    ROOT / 'experiments/thue_v84_chunk_runner.gp',
    ROOT / 'experiments/audit_h1_d1_fullrange.gp',
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_pari_includes(explicit):
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    if os.environ.get('PARI_DIR'):
        candidates.append(Path(os.environ['PARI_DIR']))
    for anc in list(ROOT.parents)[:4]:
        candidates.append(anc / 'pari-2.19.0-gmp')
    if os.environ.get('GP_BIN'):
        candidates.append(Path(os.environ['GP_BIN']).resolve().parent.parent)
    for base in candidates:
        if (base / 'src/headers/pari.h').is_file():
            odirs = sorted(base.glob('Olinux-*'))
            odir = odirs[0] if odirs else base / 'Olinux-x86_64'
            return [str(base / 'src/headers'), str(odir), str(base / 'src')]
    for inc in ('/usr/include/pari', '/usr/local/include/pari'):
        if Path(inc, 'pari.h').is_file():
            return [inc]
    raise SystemExit(
        'PARI/GP headers (pari.h) not found. Pass --pari-dir /path/to/pari-2.19.0 '
        '(a configured PARI source tree) or install libpari-dev.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pari-dir', type=str, default=None)
    ap.add_argument('--cc', type=str, default=os.environ.get('CC', 'gcc'))
    ap.add_argument('--jobs', type=int, default=4)
    args = ap.parse_args()
    includes = find_pari_includes(args.pari_dir)
    inc_flags = [f'-I{d}' for d in includes]
    print('Using PARI include dirs:', includes, flush=True)

    referenced = {}
    for solver in SOLVERS:
        text = solver.read_text()
        for name, sha in re.findall(r'\./build/([^/]+)/([0-9a-f]{64})/lib[^/]+\.so', text):
            referenced.setdefault(name, sha)

    manifest = {}
    jobs = []
    for name, ref_sha in sorted(referenced.items()):
        src = ROOT / 'experiments' / f'{name}.c'
        if not src.is_file():
            raise SystemExit(f'missing C source: {src}')
        cur_sha = sha256(src)
        ref_so = ROOT / 'build' / name / ref_sha / f'lib{name}.so'
        cur_so = ROOT / 'build' / name / cur_sha / f'lib{name}.so'
        # Prefer reproducing the exact referenced .so when the source matches it.
        target = ref_so if cur_sha == ref_sha else (ref_so if ref_so.is_file() else cur_so)
        manifest[name] = str(target.relative_to(ROOT))
        if not target.is_file():
            jobs.append((src, target))

    print(f'{len(manifest)} extensions required; {len(jobs)} need compilation.', flush=True)
    for src, target in jobs:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix('.so.tmp')
        cmd = [args.cc, '-O3', '-Wall', '-Wno-unused-function', '-Wno-unused-variable',
               '-fPIC', '-shared', *inc_flags, str(src), '-o', str(tmp), '-lm']
        print('CC', target.relative_to(ROOT), flush=True)
        subprocess.run(cmd, check=True)
        os.replace(tmp, target)

    out = ROOT / 'build/extensions_env.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2) + '\n')
    print('BUILD_EXTENSIONS_OK manifest=build/extensions_env.json', flush=True)


if __name__ == '__main__':
    main()
