#!/usr/bin/env python3
"""Validate Markdown links, math delimiters ($`...`$ inline and $$...$$ display),
and hardware-disclosure redaction across the published documentation.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_HARDWARE = [
    'Xeon', 'EPYC', 'Ryzen', 'B200', 'A100', 'H100', 'H200', 'RTX', 'GeForce', 'Tesla',
    'NVIDIA', 'Intel', 'AMD', '6960P', '3.0 TiB', '580.126', 'sm_100', 'MiB', 'GiB', 'TiB',
]

errors = []
current_docs = sorted(list(ROOT.glob('*.md')) + list((ROOT / 'docs').glob('*.md')) + list((ROOT / 'data').glob('*.md')))
archive_docs = sorted(
    list((ROOT / 'docs/archive').glob('*.md'))
    + list((ROOT / 'experiments').glob('*.md'))
    + list((ROOT / 'certificates').glob('*.md'))
)
doc_paths = current_docs + archive_docs

for path in doc_paths:
    rel = path.relative_to(ROOT)
    strict_math = path in current_docs
    text = path.read_text()
    if not text.strip():
        errors.append(f'{rel}: empty document')
    fenced = False
    display_delimiters = 0
    for number, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith('```'):
            fenced = not fenced
            continue
        if fenced:
            continue
        if strict_math:
            if line.count('$$') % 2 and line.strip() != '$$':
                errors.append(f'{rel}:{number}: unpaired display delimiter')
            if line.strip().startswith('$$') and line.strip().endswith('$$') and line.strip() != '$$':
                errors.append(f'{rel}:{number}: single-line $$...$$ renders as inline math on GitHub; use a multi-line $$ block')
            if line.strip() == '$$' and line != '$$':
                errors.append(f'{rel}:{number}: display $$ blocks nested inside lists/quotes are not rendered by GitHub; keep $$ flush-left at top level')
            display_delimiters += line.count('$$')
            if line.count('$`') != line.count('`$'):
                errors.append(f'{rel}:{number}: unbalanced inline math delimiters')
            math_line = re.sub(r'(?<!\$)`[^`]+`', '', line)
            for bad_macro in ('\\tag{', '\\operatorname', '\\label{', '\\eqref{'):
                if bad_macro in math_line:
                    errors.append(f'{rel}:{number}: {bad_macro} breaks GitHub MathML rendering; use \\qquad\\text{{(...)}} or \\mathrm{{...}}')
            for span in re.findall(r'\$`([^`\n]*)`\$', line):
                if '<' in span or '>' in span or '&' in span:
                    errors.append(f'{rel}:{number}: literal <, >, or HTML entity inside inline math gets double-escaped by GitHub; use \\lt or \\gt')
            if line.strip() == '}':
                errors.append(f'{rel}:{number}: stray closing brace')
    if strict_math and display_delimiters % 2:
        errors.append(f'{rel}: unpaired display math block')
    if fenced:
        errors.append(f'{rel}: unclosed code fence')
    for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', text):
        if target.startswith(('http://', 'https://', 'mailto:', '#')):
            continue
        local = target.split('#', 1)[0]
        if local and not (path.parent / local).exists():
            errors.append(f'{rel}: missing link target {target}')

redaction_paths = (
    current_docs
    + [ROOT / 'scripts' / name for name in (
        'build_unified_results.py', 'verify_unified_results.py',
        'audit_certificates.py', 'reprove_showcase.py', 'check_cube_solutions.py')]
)
for path in sorted(redaction_paths):
    text = path.read_text()
    for word in FORBIDDEN_HARDWARE:
        if word in text:
            errors.append(f'{path.relative_to(ROOT)}: forbidden hardware token {word!r}')

if errors:
    raise SystemExit('\n'.join(errors))
print(f'DOCUMENTATION_LINKS_MATH_AND_REDACTION_OK docs={len(doc_paths)}')
