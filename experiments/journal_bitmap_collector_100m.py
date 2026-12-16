#!/usr/bin/env python3
"""Journal-driven incremental bitmap evidence collector for 10^8-scale runs.

Each worker appends one JSON line per archived certificate to its own journal file:
  {"n": n, "source": "...", "sha256": "...", "log_sha256": "...", "status": "SEARCH_OK ..."}
The collector checkpoints (journal_name -> byte_offset) in state.json and, on each pass,
reads only bytes appended since the last pass, verifies certificate hashes on newly seen n,
updates a 12.5 MB bitmap (for N=10^8), and writes an append-only format-compatible TSV segment.
No directory scans are ever performed.
"""
from pathlib import Path
import hashlib
import json
import os
import time

from bitmap_evidence_tracker import BitmapEvidenceTracker


class JournalBitmapCollector:
    def __init__(self, root, start, limit, journal_dir, state_path):
        self.root = Path(root).resolve()
        self.start = start
        self.limit = limit
        self.journal_dir = Path(journal_dir).resolve()
        self.state_path = Path(state_path).resolve()
        self.tracker = BitmapEvidenceTracker(start, limit)
        self.offsets = {}
        self.known_n = {}
        self.segments = []
        if self.state_path.is_file():
            state = json.loads(self.state_path.read_text())
            assert state['start'] == start and state['limit'] == limit
            self.offsets = state.get('offsets', {})
            self.segments = state.get('segments', [])
            for seg in self.segments:
                self.tracker.merge_tsv_chronological(self.root / seg['path'])
            self.tracker.contiguous_prefix = 0
            self.tracker._advance_prefix()

    @staticmethod
    def sha256_file(path):
        h = hashlib.sha256()
        with Path(path).open('rb') as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b''):
                h.update(chunk)
        return h.hexdigest()

    def poll(self, verify_new_sources=True):
        t0 = time.perf_counter()
        new_rows = []
        journals_read = 0
        lines_read = 0
        if self.journal_dir.is_dir():
            for jpath in sorted(self.journal_dir.glob('*.jsonl')):
                name = jpath.name
                offset = self.offsets.get(name, 0)
                size = jpath.stat().st_size
                if size <= offset:
                    continue
                journals_read += 1
                with jpath.open('rb') as handle:
                    handle.seek(offset)
                    data = handle.read()
                    complete_end = data.rfind(b'\n')
                    if complete_end < 0:
                        continue
                    complete = data[:complete_end + 1]
                    self.offsets[name] = offset + complete_end + 1
                for raw in complete.splitlines():
                    if not raw.strip():
                        continue
                    row = json.loads(raw.decode('utf-8'))
                    n = int(row['n'])
                    lines_read += 1
                    if n in self.known_n or self.tracker.has_n(n):
                        continue
                    source = row['source']
                    cert = self.root / source
                    log = cert.with_suffix('.log')
                    if verify_new_sources:
                        if self.sha256_file(cert) != row['sha256']:
                            raise ValueError(f'certificate hash mismatch for n={n}')
                        log_sha = self.sha256_file(log) if log.is_file() else None
                        if log_sha != row.get('log_sha256'):
                            raise ValueError(f'log hash mismatch for n={n}')
                    else:
                        log_sha = row.get('log_sha256')
                    self.known_n[n] = source
                    self.tracker.set_n(n, source, row['sha256'])
                    new_rows.append((n, source, row['sha256'], log_sha,
                                     'True' if log_sha else 'False', row['status']))
        segment_meta = None
        if new_rows:
            new_rows.sort(key=lambda r: r[0])
            seg_dir = self.state_path.parent / 'segments_100m'
            seg_dir.mkdir(parents=True, exist_ok=True)
            seg_idx = len(self.segments) + 1
            tmp = seg_dir / f'seg_{seg_idx:06d}.tmp'
            final = seg_dir / f'seg_{seg_idx:06d}.tsv'
            with tmp.open('w') as out:
                out.write('n\tsource\tsha256\tlog_sha256\tlog_present\tstatus\n')
                for r in new_rows:
                    out.write('\t'.join(map(str, r)) + '\n')
            os.replace(tmp, final)
            segment_meta = {'path': str(final.relative_to(self.root)),
                            'sha256': self.sha256_file(final), 'rows': len(new_rows)}
            self.segments.append(segment_meta)
        state = {
            'status': 'JOURNAL_BITMAP_CHECKPOINT',
            'start': self.start, 'limit': self.limit,
            'certified_n': self.tracker.certified_n,
            'contiguous_prefix': self.tracker.contiguous_prefix,
            'unresolved_count': (self.limit - self.start + 1) - self.tracker.certified_n,
            'complete': self.tracker.certified_n == (self.limit - self.start + 1),
            'offsets': self.offsets,
            'segments': self.segments,
            'last_poll_seconds': round(time.perf_counter() - t0, 4),
        }
        tmp_state = self.state_path.with_suffix('.tmp')
        tmp_state.write_text(json.dumps(state) + '\n')
        os.replace(tmp_state, self.state_path)
        return {'certified_n': state['certified_n'], 'contiguous_prefix': state['contiguous_prefix'],
                'new_rows': len(new_rows), 'lines_read': lines_read, 'journals_read': journals_read,
                'seconds': state['last_poll_seconds']}


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    import shutil
    pilot = root / 'work/reserve_100m_pilot'
    if pilot.exists():
        shutil.rmtree(pilot)
    jdir = pilot / 'journals'
    jdir.mkdir(parents=True)
    ev = json.loads((root / 'work/extension_12m_evidence.json').read_text())
    collector = JournalBitmapCollector(root, ev['start'], ev['limit'], jdir, pilot / 'state.json')
    written = 0
    t0 = time.perf_counter()
    with (jdir / 'worker_000.jsonl').open('w') as jout:
        for metadata in [ev['base_index']] + list(ev.get('segments', [])):
            with (root / metadata['path']).open() as handle:
                handle.readline()
                for line in handle:
                    fields = line.rstrip('\n').split('\t', 5)
                    if fields[5].startswith('RETRACTED '):
                        continue
                    jout.write(json.dumps({'n': int(fields[0]), 'source': fields[1],
                                           'sha256': fields[2],
                                           'log_sha256': None if fields[3] == 'None' else fields[3],
                                           'status': fields[5]}) + '\n')
                    written += 1
    t_write = time.perf_counter() - t0
    res = collector.poll(verify_new_sources=False)
    assert res['certified_n'] == ev['certified_n'], (res['certified_n'], ev['certified_n'])
    # Prefix may differ only if the most recent segment was appended after the JSON summary was computed;
    # check against exact TSV replay.
    ref = BitmapEvidenceTracker(ev['start'], ev['limit'])
    for metadata in [ev['base_index']] + list(ev.get('segments', [])):
        ref.merge_tsv_chronological(root / metadata['path'])
    ref.contiguous_prefix = 0
    ref._advance_prefix()
    assert collector.tracker.bits == ref.bits
    assert res['contiguous_prefix'] == ref.contiguous_prefix
    # Second poll with zero new bytes must be a near-instant no-op.
    res2 = collector.poll(verify_new_sources=False)
    assert res2['new_rows'] == 0 and res2['lines_read'] == 0
    summary = {'status': 'JOURNAL_BITMAP_COLLECTOR_VERIFIED',
               'journal_lines': written, 'write_seconds': round(t_write, 3),
               'first_poll': res, 'noop_poll': res2,
               'bitmap_matches_official_tsv_replay': True,
               'official_json_certified_n': ev['certified_n']}
    print(json.dumps(summary, indent=2))
    (root / 'work/journal_collector_verification.json').write_text(json.dumps(summary, indent=2) + '\n')
