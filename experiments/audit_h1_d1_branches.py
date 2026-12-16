#!/usr/bin/env python3
"""Direct-Thue audit of the h=1 and non-square D=1 branches with skip rules disabled.
Usage: python3 experiments/audit_h1_d1_branches.py H1 2 100000
       python3 experiments/audit_h1_d1_branches.py D1 2 100000
"""
from pathlib import Path
import os, subprocess, re, sys
from concurrent.futures import ThreadPoolExecutor
mode, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
gp = os.environ.get('GP_BIN', '../pari-2.19.0-gmp/Olinux-x86_64/gp-sta')
src = Path('experiments/thue_compact_filtered_direct_v11_hiprec.gp').read_text()
s2 = src.replace('if(D==1 && !issquare(n),next);', 'if(D==1 && !issquare(n) && getenv("AUDIT_NO_D1_SKIP")=="0",next);')
s2 = s2.replace('if(h==1,if(profile,print("H1_EXCLUDED n=",n," D=",D));next);', 'if(h==1 && getenv("AUDIT_NO_H1_SKIP")=="0",next);')
assert s2 != src
Path('work').mkdir(exist_ok=True)
Path('work/audit_h1_d1_solver.gp').write_text(s2)
def check_n(n):
    if mode == 'D1' and (round(n**0.5)**2 == n or round(n**(1/3))**3 == n): return (n, None)
    if mode == 'H1' and round(n**(1/3))**3 == n: return (n, None)
    A = n*(n*n-1)
    D = 1 if mode == 'D1' else A
    env = dict(os.environ, NMIN=str(n), NMAX=str(n), NLIST='['+str(n)+']',
               DLIST='['+str(D)+']', CUBELIMIT='12000000', NOINVERT='1', NOINVERTEDCUBEDESCENT='1',
               NUMSPLIT='16', SPLITLIM='10000', NESELECT='4',
               AUDIT_NO_D1_SKIP='1', AUDIT_NO_H1_SKIP='1', UNITCERTWORKERS='2', CLASSCERTWORKERS='2')
    try:
        p = subprocess.run([gp, '-q', '-s', '512000000', 'work/audit_h1_d1_solver.gp'],
                           env=env, text=True, capture_output=True, timeout=180)
    except subprocess.TimeoutExpired:
        return (n, 'TIMEOUT')
    sols = re.findall(r'^SOLUTION\s+(\d+)\s+(\d+)\s+(\d+)', p.stdout, re.M)
    unresolved = ('SEARCH_UNRESOLVED' in p.stdout) or ('N_ERROR' in p.stdout) or (p.returncode != 0)
    if sols or unresolved:
        return (n, ('SOLS', sols, 'UNRES', unresolved, p.stdout[-300:]))
    return (n, None)

hits = []; timeouts = []; done = 0
with ThreadPoolExecutor(max_workers=48) as ex:
    for n, res in ex.map(check_n, range(lo, hi+1)):
        done += 1
        if res == 'TIMEOUT': timeouts.append(n)
        elif res is not None: hits.append((n, res))
print(f'AUDIT_{mode}_DONE range={lo}..{hi} checked={done} timeouts={len(timeouts)} hits={len(hits)}')
if timeouts: print('TIMEOUTS sample:', timeouts[:20])
for h in hits[:20]: print('HIT:', h)
