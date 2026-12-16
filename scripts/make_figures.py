#!/usr/bin/env python3
"""Generate publication-quality SVG figures from real campaign data (stdlib only).

Outputs (written to docs/assets/):
  - progress_timeline.svg     : certified coverage of 10,000,001..12,000,000 over time
  - sieve_funnel.svg          : real branch / representative counts across sieve stages
  - pipeline_architecture.svg : schematic of the unconditional classification pipeline
"""
from datetime import datetime, timezone
from pathlib import Path
import html
import json
import math
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/assets'
OUT.mkdir(parents=True, exist_ok=True)

FONT = "font-family='DejaVu Sans, Helvetica, Arial, sans-serif'"
SUP = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')


def esc(s):
    return html.escape(str(s), quote=True)


def save_svg(name, width, height, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}">\n'
           f'<rect width="{width}" height="{height}" fill="#ffffff" rx="8"/>\n'
           + body + '\n</svg>\n')
    ET.fromstring(svg)
    (OUT / name).write_text(svg)
    print('WROTE', (OUT / name).relative_to(ROOT))


def make_progress_timeline():
    rows = [json.loads(line) for line in (ROOT / 'work/extension_12m_progress.jsonl').read_text().splitlines() if line.strip()]
    t0 = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc).timestamp()
    pts = []
    for r in rows:
        ts = datetime.fromisoformat(r['timestamp_utc'].replace('Z', '+00:00')).timestamp()
        pts.append(((ts - t0) / 3600.0, r['certified_n']))
    pts.append(((datetime(2026, 12, 14, 21, 37, 10, tzinfo=timezone.utc).timestamp() - t0) / 3600.0, 2000000))

    W, H = 940, 450
    L, R, T, B = 78, 36, 64, 64
    pw, ph = W - L - R, H - T - B
    xmax = math.ceil(pts[-1][0] / 12) * 12
    ymax = 2_000_000
    X = lambda h: L + pw * h / xmax
    Y = lambda v: T + ph * (1 - v / ymax)

    b = [f'<text x="{W/2}" y="30" text-anchor="middle" font-size="18" font-weight="bold" fill="#1f2937" {FONT}>Unconditional Certification of 10,000,001–12,000,000 (Real Checkpoints)</text>']
    b.append(f'<text x="{L}" y="52" font-size="11.5" fill="#4b5563" {FONT}>Certified integers n (millions) — UTC time</text>')
    for v in range(0, ymax + 1, 400_000):
        y = Y(v)
        b.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#e5e7eb" stroke-width="1"/>')
        b.append(f'<text x="{L-10}" y="{y+4:.1f}" text-anchor="end" font-size="12" fill="#4b5563" {FONT}>{v/1e6:.1f}M</text>')
    for h in range(0, int(xmax) + 1, 12):
        x = X(h)
        dt = datetime.fromtimestamp(t0 + h * 3600, tz=timezone.utc)
        lbl = dt.strftime('Dec %d') if h % 24 == 0 else dt.strftime('%H:%M')
        b.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#f3f4f6" stroke-width="1"/>')
        b.append(f'<text x="{x:.1f}" y="{H-B+20}" text-anchor="middle" font-size="11" fill="#4b5563" {FONT}>{lbl}</text>')

    path_d = ' '.join(f'{"M" if i == 0 else "L"}{X(h):.1f},{Y(v):.1f}' for i, (h, v) in enumerate(pts))
    area_d = f'M{X(pts[0][0]):.1f},{Y(0):.1f} ' + ' '.join(f'L{X(h):.1f},{Y(v):.1f}' for h, v in pts) + f' L{X(pts[-1][0]):.1f},{Y(0):.1f} Z'
    b.append(f'<path d="{area_d}" fill="#3b82f6" fill-opacity="0.14"/>')
    b.append(f'<path d="{path_d}" fill="none" stroke="#2563eb" stroke-width="2.6" stroke-linejoin="round"/>')
    b.append(f'<line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#374151" stroke-width="1.4"/>')
    b.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#374151" stroke-width="1.4"/>')

    hour_lookup = lambda s: (datetime.strptime('2026 ' + s, '%Y %b %d %H:%M').replace(tzinfo=timezone.utc).timestamp() - t0) / 3600.0
    callouts = [
        # (point_time, point_value_or_None, box_x, box_y, lines)
        ('Dec 11 12:57', None, 150, 338, ['500k certified', '(~4 integers/s)']),
        ('Dec 13 09:26', None, 330, 120, ['1.00M certified', '(generic PARI certification)']),
        ('Dec 14 16:01', 1_506_941, 470, 82, ['v80 + v81 deployed:', 'purecubic_v5 + unit_v5 + log-space Thue', '(steady-state ~26–28 integers/s)']),
        ('Dec 14 19:05', 1_804_344, 545, 252, ['New non-cubic good integer found:', 'n = 11859210  (524 → 1 representative)']),
        ('Dec 14 21:37', 2_000_000, 575, 162, ['2,000,000 / 2,000,000 closed', '(final 2M re-hash audit: 954 s)']),
    ]
    for ts_str, vv, bx, by, lines in callouts:
        hx = hour_lookup(ts_str)
        vx = vv if vv is not None else min(pts, key=lambda p: abs(p[0] - hx))[1]
        cx, cy = X(hx), Y(vx)
        bw = max(len(s) for s in lines) * 6.5 + 18
        bh = len(lines) * 15 + 12
        ex = min(max(bx + bw / 2, bx + 12), bx + bw - 12)
        ey = by + bh if by + bh < cy else by
        b.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#6b7280" stroke-width="1.1" stroke-dasharray="3,2"/>')
        b.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.2" fill="#dc2626"/>')
        b.append(f'<rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>')
        for j, s in enumerate(lines):
            b.append(f'<text x="{bx+9}" y="{by+18+j*15}" font-size="11" fill="#1f2937" {FONT}>{esc(s)}</text>')
    save_svg('progress_timeline.svg', W, H, '\n'.join(b))


def make_sieve_funnel():
    cases = [
        ('n = 2,249,390 (good)', 2383, 271, 1327, 3),
        ('n = 11,859,210 (new good)', 350, 51, 524, 1),
        ('n = 10,062,849 (bad)', 87, 20, 149, 0),
        ('n = 11,670,511 (bad)', 349, 196, 4056, 0),
        ('n = 11,970,685 (bad)', 9063, 1200, 261493, 0),
    ]
    stages = [('base: modular sieve', '#93c5fd'), ('strong: valuation sieve', '#3b82f6'),
              ('ne: norm representatives', '#f59e0b'), ('after: unit-exponent CRT', '#10b981')]
    W, H = 940, 465
    L, R, T, B = 225, 95, 92, 54
    pw, ph = W - L - R, H - T - B
    max_log = 6.0
    b = [f'<text x="{W/2}" y="28" text-anchor="middle" font-size="18" font-weight="bold" fill="#1f2937" {FONT}>Multi-Stage Sieve Funnel on Representative Integers (log₁₀ scale)</text>']
    for j, (label, color) in enumerate(stages):
        lx = L + (j % 2) * 300
        ly = 48 + (j // 2) * 20
        b.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" fill="{color}" rx="2"/>')
        b.append(f'<text x="{lx+18}" y="{ly}" font-size="12" fill="#374151" {FONT}>{esc(label)}</text>')
    for tick in range(0, 7):
        x = L + pw * tick / max_log
        b.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#e5e7eb" stroke-width="1"/>')
        b.append(f'<text x="{x:.1f}" y="{H-B+20}" text-anchor="middle" font-size="12" fill="#4b5563" {FONT}>10{str(tick).translate(SUP)}</text>')
    row_h = ph / len(cases)
    bar_h = 10.5
    gap = 5.0
    for i, (name, *vals) in enumerate(cases):
        y0 = T + i * row_h + 4
        b.append(f'<text x="{L-12}" y="{y0 + 2*bar_h + 2*gap + 3:.1f}" text-anchor="end" font-size="12" font-weight="bold" fill="#1f2937" {FONT}>{esc(name)}</text>')
        for j, (val, (_, color)) in enumerate(zip(vals, stages)):
            by = y0 + j * (bar_h + gap)
            if val == 0:
                w = 3.0
            else:
                w = max(3.0, pw * math.log10(val) / max_log)
            b.append(f'<rect x="{L}" y="{by:.1f}" width="{w:.1f}" height="{bar_h}" fill="{color}" rx="2"/>')
            b.append(f'<text x="{L + w + 6:.1f}" y="{by + bar_h - 1:.1f}" font-size="11" fill="#1f2937" {FONT}>{val:,}</text>')
    save_svg('sieve_funnel.svg', W, H, '\n'.join(b))


def box(x, y, w, h, title, sub, fill, stroke):
    lines = sub.split('\n') if sub else []
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>']
    ty = y + (h / 2 + 5 if not lines else 21)
    s.append(f'<text x="{x + w/2}" y="{ty}" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#111827" {FONT}>{esc(title)}</text>')
    for j, ln in enumerate(lines):
        s.append(f'<text x="{x + w/2}" y="{ty + 17 + j*15}" text-anchor="middle" font-size="10.8" fill="#374151" {FONT}>{esc(ln)}</text>')
    return '\n'.join(s)


def arrow(x1, y1, x2, y2, label='', lx=None, ly=None):
    s = [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#4b5563" stroke-width="1.7" marker-end="url(#arr)"/>']
    if label:
        s.append(f'<text x="{lx if lx is not None else (x1+x2)/2}" y="{ly if ly is not None else (y1+y2)/2 - 5}" text-anchor="middle" font-size="10.5" fill="#374151" {FONT}>{esc(label)}</text>')
    return '\n'.join(s)


def poly_arrow(points, label='', lx=0, ly=0):
    d = ' '.join(f'{"M" if i == 0 else "L"}{x},{y}' for i, (x, y) in enumerate(points))
    s = [f'<path d="{d}" fill="none" stroke="#059669" stroke-width="1.8" marker-end="url(#arrG)"/>']
    if label:
        s.append(f'<text x="{lx}" y="{ly}" text-anchor="middle" font-size="10.5" fill="#047857" {FONT}>{esc(label)}</text>')
    return '\n'.join(s)


def make_pipeline():
    W, H = 980, 470
    b = [
        '<defs>'
        '<marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#4b5563"/></marker>'
        '<marker id="arrG" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#059669"/></marker>'
        '</defs>'
    ]
    b.append(f'<text x="{W/2}" y="28" text-anchor="middle" font-size="18" font-weight="bold" fill="#1f2937" {FONT}>Unconditional Classification Pipeline (A240970_12M)</text>')
    b.append(box(25, 56, 165, 58, 'Input integer n', '1 ≤ n ≤ 12,000,000', '#f1f5f9', '#64748b'))
    b.append(arrow(190, 85, 228, 85))
    b.append(box(230, 56, 190, 58, 'Cube-free reduction', 'n = d · m³,  A = n(n²−1)', '#eff6ff', '#3b82f6'))
    # Left column: cubic branch
    b.append(arrow(325, 114, 325, 152, 'd = 1', 346, 136))
    b.append(box(200, 154, 250, 64, 'Cubic branch: n = m³', '2y = mz,  z = X + a\n3aX² + (3a²−C)X + a³ = 0', '#ecfdf5', '#10b981'))
    b.append(arrow(325, 218, 325, 256))
    b.append(box(200, 258, 250, 66, 'Exact 128-bit discriminant scan', 'Independent C++ & Python\n151 cubic good n (incl. n = 1)', '#ecfdf5', '#10b981'))
    # Right column: non-cubic branch
    b.append(arrow(420, 85, 478, 85, 'd > 1', 449, 77))
    b.append(box(480, 52, 225, 66, 'Finite Thue branching', 'p³ − d z³ = D,  z = m q\nD | A,  q h = g²,  h = A/D', '#eff6ff', '#3b82f6'))
    b.append(arrow(592, 118, 592, 150))
    b.append(box(480, 152, 225, 64, 'Local & valuation sieves', 'Square/cube residues mod M\n2-adic & prime-power filters', '#eff6ff', '#3b82f6'))
    b.append(arrow(592, 216, 592, 246))
    b.append(box(480, 248, 225, 64, 'Cubic-RHS Mordell descent', 'D = δ³  ⇒  Y² = X³ − B²C\nCertified integral-point tables', '#f5f3ff', '#8b5cf6'))
    b.append(arrow(592, 312, 592, 344))
    b.append(box(480, 346, 225, 68, 'Unconditional field setup', 'purecubic_v6 class group (3D LLL)\nunit_v5 (deterministic MR)', '#f5f3ff', '#8b5cf6'))
    # Far-right column
    b.append(arrow(705, 380, 748, 380))
    b.append(box(750, 346, 205, 68, 'Unit-exponent CRT', 'Discrete-log filters at split l\n95–100% orbits eliminated', '#fffbeb', '#f59e0b'))
    b.append(arrow(852, 346, 852, 314))
    b.append(box(750, 244, 205, 68, 'Log-space safe Thue', 'compact_thueinit + patched r=1\nCF / Semirational reduction', '#fff7ed', '#ea580c'))
    # Clean orthogonal green routes to the bottom verification bar (no box crossings)
    b.append(poly_arrow([(852, 414), (852, 452), (165, 452), (165, 408), (198, 408)], 'all candidate solutions verified', 510, 446))
    b.append(poly_arrow([(325, 324), (325, 382)]))
    b.append(box(200, 384, 250, 48, 'Witness & hash-chain audit', 'nX(X²+n²−1) = 8y³  +  checkpoint-v4', '#ecfdf5', '#059669'))
    save_svg('pipeline_architecture.svg', W, H, '\n'.join(b))


if __name__ == '__main__':
    make_progress_timeline()
    make_sieve_funnel()
    make_pipeline()
