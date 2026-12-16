#!/usr/bin/env python3
from pathlib import Path
import argparse
import json


def main():
    parser = argparse.ArgumentParser(description='Expand and independently verify a cube-free-core group manifest')
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--limit', type=int, required=True)
    parser.add_argument('--group-size', type=int, default=8)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if not 1 <= args.limit <= 100000000 or not 1 <= args.group_size <= 64:
        parser.error('require 1 <= limit <= 100000000 and 1 <= group_size <= 64')
    seen = bytearray(args.limit + 1)
    cube_free = bytearray(b'\x01') * (args.limit + 1)
    for p in range(2, args.limit + 1):
        step = p ** 3
        if step > args.limit:
            break
        for multiple in range(step, args.limit + 1, step):
            cube_free[multiple] = 0
    groups = 0
    shared_groups = 0
    shared_n = 0
    covered = 0
    with args.manifest.open() as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip() or line.startswith('#'):
                continue
            fields = line.split()
            if len(fields) != 3:
                raise ValueError(f'{args.manifest}:{number}: expected d m_start m_end')
            d, first, last = map(int, fields)
            if not 1 <= d <= args.limit or not cube_free[d]:
                raise ValueError(f'{args.manifest}:{number}: invalid cube-free d={d}')
            if not 1 <= first <= last or last - first >= args.group_size:
                raise ValueError(f'{args.manifest}:{number}: invalid group range')
            groups += 1
            if first != last:
                shared_groups += 1
                shared_n += last - first + 1
            for m in range(first, last + 1):
                n = d * m ** 3
                if not 1 <= n <= args.limit or seen[n]:
                    raise ValueError(f'{args.manifest}:{number}: invalid or duplicate n={n}')
                seen[n] = 1
                covered += 1
    if covered != args.limit or not all(seen[1:]):
        raise ValueError(f'incomplete coverage: {covered} of {args.limit}')
    report = {
        'status': 'GROUP_MANIFEST_VERIFIED',
        'limit': args.limit,
        'group_size': args.group_size,
        'groups': groups,
        'shared_groups': shared_groups,
        'shared_n': shared_n,
        'covered_n': covered,
    }
    text = json.dumps(report, indent=2) + '\n'
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
