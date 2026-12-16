#!/usr/bin/env python3
"""Compact bitmap + incremental-prefix evidence tracker for 10^8-scale certification runs.

Memory for N = 10^8 is ~12.5 MB (one bit per n), versus ~4 GB for a Python set(range(N)).
Merging an existing format-4 TSV index takes O(rows) time; incremental journal merges take
O(new_rows) time and advance the contiguous prefix only while the next bit is set.
"""
from pathlib import Path
import json
import time


class BitmapEvidenceTracker:
    def __init__(self, start, limit):
        if not 1 <= start <= limit:
            raise ValueError('require 1 <= start <= limit')
        self.start = start
        self.limit = limit
        self.span = limit - start + 1
        self.bits = bytearray((self.span + 7) // 8)
        self.certified_n = 0
        self.contiguous_prefix = 0
        self.seen_sources = {}

    def set_n(self, n, source=None, sha256=None):
        if not self.start <= n <= self.limit:
            raise ValueError(f'n out of range: {n}')
        idx = n - self.start
        byte, mask = idx >> 3, 1 << (idx & 7)
        if not (self.bits[byte] & mask):
            self.bits[byte] |= mask
            self.certified_n += 1
            if n == self.start + self.contiguous_prefix:
                self._advance_prefix()
        if source is not None:
            self.seen_sources[source] = sha256

    def _advance_prefix(self):
        pos = self.contiguous_prefix
        span = self.span
        bits = self.bits
        while pos < span:
            byte = bits[pos >> 3]
            if byte == 0xFF:
                step = 8 - (pos & 7)
                rem = span - pos
                if rem >= step:
                    pos += step
                    continue
                pos += rem
                break
            if byte & (1 << (pos & 7)):
                pos += 1
            else:
                break
        self.contiguous_prefix = pos

    def has_n(self, n):
        if not self.start <= n <= self.limit:
            return False
        idx = n - self.start
        return bool(self.bits[idx >> 3] & (1 << (idx & 7)))

    def iter_certified(self):
        span, bits, start = self.span, self.bits, self.start
        for b_idx, byte in enumerate(bits):
            if not byte:
                continue
            base = start + (b_idx << 3)
            for bit in range(8):
                if byte & (1 << bit):
                    off = (b_idx << 3) + bit
                    if off < span:
                        yield base + bit

    def intervals(self):
        out = []
        run_start = None
        prev = None
        for n in self.iter_certified():
            if run_start is None:
                run_start = prev = n
            elif n == prev + 1:
                prev = n
            else:
                out.append([run_start, prev])
                run_start = prev = n
        if run_start is not None:
            out.append([run_start, prev])
        return out

    def clear_n(self, n):
        idx = n - self.start
        byte, mask = idx >> 3, 1 << (idx & 7)
        if self.bits[byte] & mask:
            self.bits[byte] &= ~mask & 0xFF
            self.certified_n -= 1

    def merge_tsv_chronological(self, tsv_path):
        count = 0
        with Path(tsv_path).open() as handle:
            handle.readline()
            for line in handle:
                line = line.rstrip('\n')
                if not line:
                    continue
                fields = line.split('\t', 5)
                n = int(fields[0])
                status = fields[5] if len(fields) > 5 else ''
                if status.startswith('RETRACTED '):
                    self.clear_n(n)
                else:
                    self.set_n(n, fields[1], fields[2])
                count += 1
        return count


def verify_against_12m():
    root = Path(__file__).resolve().parents[1]
    ev = json.loads((root / 'work/extension_12m_evidence.json').read_text())
    t0 = time.perf_counter()
    tracker = BitmapEvidenceTracker(ev['start'], ev['limit'])
    rows = 0
    for metadata in [ev['base_index']] + list(ev.get('segments', [])):
        rows += tracker.merge_tsv_chronological(root / metadata['path'])
    tracker.contiguous_prefix = 0
    tracker._advance_prefix()
    t_merge = time.perf_counter() - t0
    t1 = time.perf_counter()
    iv = tracker.intervals()
    t_iv = time.perf_counter() - t1
    assert tracker.certified_n == ev['certified_n'], (tracker.certified_n, ev['certified_n'])
    assert tracker.contiguous_prefix == ev['contiguous_prefix'], (tracker.contiguous_prefix, ev['contiguous_prefix'])
    assert iv == [list(x) for x in ev['certified_intervals']]
    # Benchmark 10^8 allocation + prefix scan on 90M certified bits
    t2 = time.perf_counter()
    big = BitmapEvidenceTracker(1, 100000000)
    big.bits[:] = b'\xff' * len(big.bits)
    big.certified_n = 100000000
    big._advance_prefix()
    t_big = time.perf_counter() - t2
    assert big.contiguous_prefix == 100000000
    summary = {
        'status': 'BITMAP_TRACKER_VERIFIED_AGAINST_12M_INDEX',
        'rows_merged': rows,
        'certified_n': tracker.certified_n,
        'contiguous_prefix': tracker.contiguous_prefix,
        'interval_count': len(iv),
        'merge_seconds': round(t_merge, 3),
        'intervals_seconds': round(t_iv, 3),
        'bitmap_bytes_12m': len(tracker.bits),
        'bitmap_bytes_100m': len(big.bits),
        'full_100m_prefix_scan_seconds': round(t_big, 3),
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == '__main__':
    verify_against_12m()
