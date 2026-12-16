#!/usr/bin/env python3
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]
# work/ and build/ contain raw proof archives and compiled binaries protected by their
# own checkpoint-v4 SHA-256 chains; archive/million_pilot/ keeps its own original SHA256SUMS.
EXCLUDED_DIRS = {'.git', 'build', 'work', '__pycache__', 'archive', 'dist'}


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def included(path):
    relative = path.relative_to(ROOT)
    if not path.is_file() or relative.name == 'SHA256SUMS':
        return False
    if any(part in EXCLUDED_DIRS for part in relative.parts):
        return False
    if relative.suffix in {'.pyc', '.tmp', '.log', '.swp', '.swo'}:
        return False
    return True


def main():
    paths = []
    pending = [ROOT]
    while pending:
        directory = pending.pop()
        for path in directory.iterdir():
            if path.is_dir():
                if path.name not in EXCLUDED_DIRS:
                    pending.append(path)
            elif included(path):
                paths.append(path)
    lines = [f'{digest(path)}  {path.relative_to(ROOT)}\n' for path in sorted(paths)]
    (ROOT / 'SHA256SUMS').write_text(''.join(lines))
    print(f'SHA256SUMS_WRITTEN files={len(lines)}')


if __name__ == '__main__':
    main()
