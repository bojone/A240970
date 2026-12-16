#!/usr/bin/env python3
"""Build a GitHub-ready lightweight release tree (every file < 100 MB) in dist/A240970_12M_lite.

Includes all current documentation, SVG figures, unified result tables, verification
and build scripts, final GP solvers, C extension sources, and core acceptance reports.
Large historical snapshots and raw proof archives remain in the full evidence bundle;
their SHA-256 checksums are exported to dist/A240970_12M_lite/FULL_ARCHIVE_MANIFEST.json.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist/A240970_12M_lite'
MAX_FILE_BYTES = 95 * 1000 * 1000

CORE_EXPERIMENTS = [
    'thue_compact_filtered_direct_v11_hiprec.gp',
    'thue_v80_chunk_runner.gp',
    'thue_v82_chunk_runner.gp',
    'thue_v84_chunk_runner.gp',
    'thue_gpu_batch_v81.gp',
    'thue_gpu_batch_v83.gp',
    'thue_crt_joint_descent_v78_unitind1.gp',
    'run_cuberoot_reproof.py',
    'run_fast_segment_v80.py',
    'run_fast_segment_v82.py',
    'run_gpu_batch_worker_v2.py',
    'cpu_rebalance_on_finish.py',
    'gpu_rebalance_on_finish.py',
    'accept_extension_12m_final.py',
    'accept_early_direct.py',
    'accept_gpu_v81_production.py',
    'run_early_direct.py',
    'close_early_direct_index.py',
    'watch_early_direct_prefix.py',
    'collect_supplementary_evidence.py',
    'collect_optimistic_checkpoint.py',
    'checkpoint_append_candidate.py',
    'collect_results.py',
    'gp_common.py',
    'certify_targeted_n.py',
    'run_delta4_new_prime_square_batch.py',
    'audit_h1_d1_branches.py',
    'audit_h1_d1_fullrange.gp',
    'regress_fastsolve.gp',
    'run_h1_d1_fullrange_audit.py',
    'sweep_branch_audit_deferred.py',
    'bitmap_evidence_tracker.py',
    'journal_bitmap_collector_100m.py',
]


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for block in iter(lambda: fh.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def copy_file(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    dst.chmod(0o644)


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    copied = []
    skipped_large = []

    def add(path, arcname=None):
        rel = arcname or str(path.relative_to(ROOT))
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            skipped_large.append({'path': rel, 'bytes': size, 'sha256': sha256(path),
                                  'distribution': 'Git LFS / Release archive'})
            return
        copy_file(path, DIST / rel)
        copied.append(rel)

    for name in ['README.md', 'README.en.md', 'LICENSE', 'CITATION.cff', 'Makefile', 'requirements.txt', '.gitignore',
                 '.github/workflows/verify.yml',
                 'certificates/timing.txt', 'certificates/timing_1_to_12000000.txt',
                 'certificates/environment.txt', 'certificates/archive_audit.json']:
        add(ROOT / name)
    for sub in ['docs', 'data', 'scripts', 'src', 'certificates/final',
                'archive/million_pilot/docs', 'archive/million_pilot/data',
                'archive/million_pilot/certificates/timing.txt']:
        p0 = ROOT / sub
        targets = [p0] if p0.is_file() else sorted(p0.rglob('*'))
        for p in targets:
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.tmp'):
                add(p)
    for name in CORE_EXPERIMENTS:
        p = ROOT / 'experiments' / name
        if p.is_file():
            add(p)
    for p in sorted((ROOT / 'experiments').glob('*.c')):
        add(p)

    copied_set = set(copied)
    missing_refs = set()
    for md in [DIST / 'README.md', DIST / 'README.en.md'] + sorted((DIST / 'docs').glob('*.md')):
        if not md.is_file():
            continue
        for ref in re.findall(r'`((?:scripts|experiments|src)/[^`\s]+)`', md.read_text()):
            ref = ref.rstrip('.,;:')
            if (ROOT / ref).is_file() and ref not in copied_set:
                missing_refs.add(ref)
    if missing_refs:
        raise SystemExit(f'lite package is missing doc-referenced code files: {sorted(missing_refs)}')

    # Record checksums of the lightweight tree itself.
    sums = ''.join(f'{sha256(DIST / rel)}  {rel}\n' for rel in sorted(copied))
    (DIST / 'SHA256SUMS').write_text(sums)

    # Record pointers to heavy evidence artifacts in the full archive.
    heavy_refs = []
    for rel in ['work/global_evidence.json', 'work/extension_12m_evidence.json',
                'certificates/original_success_logs.tar.gz', 'certificates/archive_audit.json']:
        p = ROOT / rel
        if p.is_file():
            heavy_refs.append({'path': rel, 'bytes': p.stat().st_size, 'sha256': sha256(p)})
    manifest = {
        'status': 'A240970_12M_LITE_GITHUB_PACKAGE',
        'lite_file_count': len(copied),
        'lite_total_bytes': sum((DIST / r).stat().st_size for r in copied),
        'max_lite_file_bytes': max((DIST / r).stat().st_size for r in copied),
        'large_historical_files_in_full_repo': skipped_large,
        'full_evidence_bundle_anchors': heavy_refs,
        'note': 'The lite tree contains all result tables, docs, figures, solvers, C sources, and acceptance reports. '
                'To replay all 12,000,000 raw certificate records (make verify), place the full work/ evidence bundle '
                'alongside this directory; its checkpoints and chain roots are verified against the anchors above.',
    }
    (DIST / 'FULL_ARCHIVE_MANIFEST.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({
        'status': 'LITE_PACKAGE_BUILT',
        'output': str(DIST.relative_to(ROOT)),
        'files': len(copied),
        'total_MB': round(manifest['lite_total_bytes'] / 1e6, 2),
        'max_file_MB': round(manifest['max_lite_file_bytes'] / 1e6, 2),
        'large_files_externalized': len(skipped_large),
    }, indent=2))


if __name__ == '__main__':
    main()
