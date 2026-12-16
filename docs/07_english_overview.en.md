# 07. Technical Monograph: Unconditional Classification of $`S(n,k)=y^3`$ for $`1\le n\le 12,000,000`$

This document provides the full English technical exposition of the **A240970_12M** project. It covers the problem statement, complete results, mathematical reduction, algorithmic pipeline, authentic campaign timeline, cryptographic evidence chains, and step-by-step reproduction instructions.

---

## 1. Problem and main result

For positive integers $`n,k`$, let

$$
S(n,k)=\sum_{i=k}^{k+n-1}i^3=\left[\frac{(k+n-1)(k+n)}{2}\right]^2-\left[\frac{(k-1)k}{2}\right]^2
=\frac{nX(X^2+n^2-1)}{8},\qquad X=2k+n-1.
$$

We call $`n`$ **good** if $`S(n,k)=y^3`$ for some $`k,y\in\mathbb{Z}_{\gt 0}`$, and **bad** otherwise. This is OEIS sequence A240970.

**Main Theorem (unconditional computational proof).**
Among the first 12,000,000 positive integers:
- Exactly **175** are good: **151** perfect cubes (including $`n=1`$) and **24** non-cubes.
- The remaining **11,999,825** integers are bad.
- The 24 non-cubic good integers are:
  `3, 4, 20, 25, 49, 99, 153, 288, 1849, 6591, 10200, 13923, 14161, 19220, 21456, 25201, 33124, 49776, 63001, 176824, 351231, 1997568, 2249390, 11859210`.
- Three non-cubic good integers in this range were newly certified during these campaigns: $`1997568`$ and $`2249390`$ ($`10^6\lt n\le10^7`$), and the new primitive family **$`n=11859210=330\cdot33^3`$** ($`10^7\lt n\le1.2\times10^7`$), with

  $$
  S(11859210,21709458)=6398174475^3=261919743466713654131433421875.
  $$

- Multiple solutions occur at $`n=20`$ ($`k=3,15`$), $`n=99`$ ($`k=11,556`$), and $`n=153`$ ($`k=213,646`$), giving **27** non-cubic witness triples and **178** distinct witness triples overall.

Distribution by range:

| Range | Integers | Good | Cubic good | Non-cubic good |
| :--- | ---: | ---: | ---: | ---: |
| $`1 \le n \le 10^6`$ | 1,000,000 | 87 | 66 | 21 |
| $`10^6 \lt n \le 10^7`$ | 9,000,000 | 79 | 77 | 2 |
| $`10^7 \lt n \le 1.2\times10^7`$ | 2,000,000 | 9 | 8 | 1 |
| **Total** | **12,000,000** | **175** | **151** | **24** |

---

## 2. Mathematical reduction to finitely many Thue equations

Let $`n\ge2`$ be non-cubic and write $`n=dm^3`$ with $`d\gt 1`$ cube-free. Put $`A=n(n^2-1)`$ and $`X=2k+n-1\gt n`$. Then $`S(n,k)=y^3`$ is equivalent to $`nX^3+AX=(2y)^3`$ with $`X\equiv n-1\pmod2`$.

**Lemma (complete finite branching).**
Every positive solution $`(k,y)`$ corresponds uniquely to a divisor $`D\mid A`$ (write $`h=A/D`$) and integers $`p,q,g\gt 0`$ such that:
1. $`g=\gcd(X,2y)`$, $`X=qg`$, $`2y=pg`$, and $`\gcd(p,q)=1`$;
2. $`qh=g^2`$ (so $`qh`$ is a perfect square);
3. $`(p,mq)`$ solves the irreducible cubic Thue equation

   $$
   p^3-dz^3=D,\qquad z=mq;
   $$

4. $`pg`$ is even, $`qg\gt n`$, and $`qg\equiv n-1\pmod2`$, with $`k=(qg-n+1)/2`$ and $`y=pg/2`$.

*Proof.* Substituting $`X=qg`$ and $`2y=pg`$ into $`nX^3+AX=(2y)^3`$ gives $`Aq=g^2(p^3-nq^3)`$. Setting $`D=p^3-nq^3`$, coprimality $`\gcd(p,q)=1`$ implies $`\gcd(D,q)=1`$, hence $`D\mid A`$ and $`g^2=qh`$ with $`h=A/D`$. Conversely, $`nX^3+AX=qg[nq^2(qh)+Dh]=qgh(nq^3+D)=(pg)^3`$. $`\square`$

Additional exact filters prune branches before any number-field work:
- **2-adic valuations**: $`v_2(D)=v_2(n)`$ for even $`n`$, and $`v_2(D)\le v_2(n^2-1)-2`$ for odd $`n`$ and even $`D`$;
- **Modular residue sieve**: for $`M\in\{4,8,16,32,64,27,5,\dots,53\}`$ (plus $`49,343,729`$ when $`\tau(A)\ge512`$), require $`qh\bmod M`$ to be a quadratic residue and $`nq^3+D\bmod M`$ to be a cubic residue;
- **Prime-power valuation sieve**: check local solvability at each prime dividing $`A`$.

The production solver also skips two branches up front: $`h=1`$ (i.e. $`D=A`$, where $`q=g^2`$ and $`X=g^3`$, with the trivial boundary point $`(p,q)=(n,1)`$ at $`X=1\le n`$) and $`D=1`$ on non-square $`n`$. Neither branch has a local modular obstruction (both are locally solvable at every prime), so the classification does **not** assume their emptiness heuristically: with both skip rules disabled, an independent unconditional Thue audit (`experiments/audit_h1_d1_branches.py` for $`2\le n\le100,000`$ and `experiments/run_h1_d1_fullrange_audit.py` for $`100,001\le n\le12,000,000`$, cross-checked against raw GP logs by `scripts/finalize_branch_audit.py`) verifies directly that neither branch yields any solution with $`X\gt n`$ over $`1\le n\le12,000,000`$ (11,899,818 non-cubic integers for $`h=1`$ and 11,896,679 non-square non-cubic integers for $`D=1`$ in $`[100001,12000000]`$, all matched against raw GP `BRANCH_OK` logs with zero missing or unresolved cases; see `certificates/final/branch_pruning_full_audit_1_to_12000000.json`).

**Cubic right-hand side descent ($`D=\delta^3`$).**
Coprime factorization of $`p^3-\delta^3=(p-\delta)(p^2+p\delta+\delta^2)`$ splits these branches into finitely many factor kernels reducing to Mordell equations $`U^2+C=Bs^3`$, i.e. $`Y_E^2=X_E^3-B^2C`$. Over one hundred high-frequency curves were certified via PARI rank bounds and Sage saturation / complete integral-point enumeration; empty or fully tabulated integral-point sets eliminate entire classes. Any unresolved curve falls back to unconditional Thue.

**Cubic $`n=m^3`$ (independent finite enumeration).**
For $`n=m^3`$, writing $`y=mz/2`$ reduces the equation to $`X(X^2+m^6-1)=z^3`$. Setting $`z=X+a`$ ($`a\ge1`$) gives a quadratic equation $`3aX^2+(3a^2-C)X+a^3=0`$ with $`C=m^6-1`$, whose discriminant $`\Delta=C^2-6Ca^2-3a^4`$ must be a non-negative perfect square. Since $`\Delta\ge0`$ bounds $`a=O(m^3)`$, `src/cube_scan.cpp` exhaustively checks every $`m\le464`$ in seconds; $`m\le228`$ covers $`n\le12,000,000`$.

---

## 3. Unconditional number-field certification and Thue acceleration

### 3.1 Pure-cubic class and unit certification without GRH
For $`K=\mathbb{Q}(\sqrt[3]{d})`$, generic `bnfcertify` dominated runtime once regulators reached $`10^5—10^7`$. We replaced it with two custom PARI C extensions:
- **`pari_cubic_class_certify_purecubic_v5/v6`**: explicit Minkowski factor base, exact 128-bit integer ternary cubic norm forms (handling index denominators $`1,3,9`$), 64-bit smoothness trial division, and 3D exact LLL relation reduction; `v6` adds Hensel $`q,q^2,q^4`$ valuations.
- **`pari_unit_certify_compact_v5`**: proves $`[\mathcal{O}_K^\times:\langle-1,\eta\rangle]=1`$ by excluding every prime index $`q`$ up to the analytic bound using a compact 125 KB prime bitset, deterministic 9-base 64-bit Miller–Rabin ($`\lt 3.415\times10^{14}`$), and $`q`$-th power residue tests at split primes $`\ell\equiv1\pmod q`$.

### 3.2 Unit-exponent CRT filtering
For each norm representative $`\beta_0`$ of $`\mathrm{N}(\beta_0)=D`$, all associates are $`\beta_0\varepsilon^b`$ ($`b\in\mathbb{Z}`$). At completely split primes $`\ell\nmid 3dmD`$, the condition that $`q_\ell h/m`$ be a square in $`\mathbb{F}_\ell`$ restricts $`b\bmod L`$ ($`L\mid\ell-1`$). Intersecting these residue conditions via CRT eliminates 95–100% of unit orbits before calling Thue (e.g., 524 representatives $`\to`$ 1 for `11859210`; 261,493 $`\to`$ 0 for `11970685`).

### 3.3 Log-space compact `tnf` and the rank-one Thue patch
Fundamental units of large-regulator fields have coefficients of size $`e^R`$ while $`|\varepsilon(\omega)|=e^{-R/2}`$. Direct polynomial evaluation at $`\omega\sqrt[3]{d}`$ loses $`\sim 3R/(2\ln2)`$ bits. Our `compact_thueinit` instead sums $`\log X_k(\sigma(\theta))`$ from the compact unit representation at $`\mathrm{workprec}=\mathrm{prec}+128`$ bits before exponentiating.

Audit of PARI 2.19 `thue.c` on the final three holdouts (`11476977`, `11970685`, `11995719`, all with $`R\gt 2.5\times10^6`$) revealed two genuine pathologies fixed in `experiments/pari_thue_purecubic_safe.c`:
1. **Overestimated angle error for $`r=1`$**: upstream `init_get_B` uses $`\mathrm{inverrdelta}=|\varepsilon(\omega)|2^{\mathrm{prec}-1}`$, triggering spurious restarts (`goto START`) that discard the log-space `tnf` and double precision until `truncr` aborts. Using the log-space-justified bound $`\mathrm{inverrdelta}=\mathrm{Deps5}/(2(1+|\delta|))`$ retains $`\gt 100`$ bits of safety margin while succeeding immediately.
2. **Exact rational $`\lambda=1/6`$ on $`D=d\delta_0^3`$**: when $`\beta=\delta_0\theta`$, the second Baker coefficient is $`\lambda=\arg[(\theta-\theta\omega)\delta_0\theta\omega^2]^2/(2\pi)=1/6`$. Whenever $`6\mid q`$, `roundr(q\lambda)` throws `e_PREC` on an exact integer float before reaching PARI's Semirational (`GuessQi`) branch. Replacing `roundr` with `roundr_safe` in `errnum`/`GuessQi` lets `CF_1stPass` proceed safely and reduces $`B_0`$ from $`10^{19}`$ to $`1.33`$ in one step.
3. **Controlled log-space rebuild**: `START` raises `e_PREC` back to the GP driver, which rebuilds `compact_thueinit` at higher precision instead of calling poleval-based `inithue`.

Solution sets matched stock `thueinit(...,1)+thue` on **560/560** test equations (including 66 nonzero solutions). `11476977` ($`R\approx2.52\times10^6`$) dropped from infeasible to **0.936 s** end-to-end.

---

## 4. Authentic campaign timeline and system throughput

All times are UTC wall-clock durations recorded in project artifacts (including research, solver versions v1–v84, parallel search, repairs, and full audits):

| Stage | Range | UTC start – end | Wall time | Good $`n`$ (cum.) |
| :--- | :--- | :--- | ---: | ---: |
| Million pilot | $`1\dots10^6`$ | 2026-11-12 07:00 – 2026-11-13 08:51 | 93,055.693 s (25.85 h) | 87 |
| Ten million | $`1\dots10^7`$ | 2026-11-13 11:55 – 2026-12-10 14:09 | 2,340,857.042 s (27 d 2 h) | 166 |
| Extension to 12M | $`10^7+1\dots1.2\times10^7`$ | 2026-12-09 18:37 – 2026-12-14 21:53 | 443,783.587 s (123.27 h) | 175 |

The ten-million stage ended upon completion of the independent streaming archive audit (`certificates/timing.txt`).

- **Hardware**: 2 server CPUs (144 physical cores / 288 hardware threads) and 8 datacenter GPUs; PARI/GP 2.19.0 (GMP 6.2.1), Python 3.12, C++17. Specific models and total RAM/VRAM are omitted by disclosure policy.
- **Throughput evolution on 10M–12M**: early generic pipelines ran at ~4–7 integers/s (reaching 1.00M certified on Dec 13). Deploying `v80`/`v81` (`purecubic_v5`, `unit_v5`, log-space `tnf`, fork-escape fix) raised steady-state throughput to **26–28 integers/s** at the 224-CPU-worker + 8-GPU sweet spot, finishing the remaining ~1M integers on Dec 14.
- **Engineering incidents caught and repaired**: (i) an early descent variable mix-up ($`c^3`$ vs $`c`$) was caught by independent audit, and all 1,871 affected historical proofs were independently re-proved; (ii) forked certification children escaping via `longjmp` on `e_STACK` were contained with `pari_CATCH` + `_exit(1)`; (iii) `ps` stalls on `D`-state network-filesystem processes were avoided by reading only `/proc/<pid>/stat` and `fd/1` symlinks.

---

## 5. Evidence chains and independent verification

Every adopted proof is indexed in a `checkpoint-v4` append-only SHA-256 chain:
- **1..10,000,000**: base index (7,155,533 rows) + 12,878 segments (10,083,524 replayed records); chain root `3c798bf6d8991839c9e2afaf732b442fb26d385cde265114ee76b692b3acae7c`.
- **10,000,001..12,000,000**: base index (19,081 rows) + 1,017 segments (2,000,066 replayed records); chain root `6d330383f23797683858f0b4d32a01592c1d21cced80b2b1a90b7dfe6d2730dd`.

Each record is `n \t source \t sha256 \t log_sha256 \t log_present \t status`, chained as:
```python
root = SHA256(b"checkpoint-v4-base\0" + unhex(base.sha256))
for seg in segments:
    root = SHA256(root + b"checkpoint-v4-segment\0" + unhex(seg.sha256) + uint64_be(seg.rows))
```

Full-range source audits verified every adopted proof and log against disk:
- 1..10M: 10,000,000 sources re-read and re-hashed (`certificates/final/source_audit_1_to_10000000.json`), plus a streaming audit of 19,999,993 archived proof/log members (`certificates/archive_audit.json`).
- 10M..12M: 2,000,000 certificates and logs re-hashed and revalidated in 954.04 s (`certificates/final/final_acceptance_10000001_to_12000000.json`).

---

## 6. Reproduction quickstart

```bash
# Pure-Python verification of all 178 witnesses and both 12M-integer hash chains (~11 s):
python3 scripts/verify_unified_results.py --workers 32

# Independent C++ enumeration of all cubic n = m^3 (m <= 228):
make cube-check

# Re-hash raw proof/log files for 64 random integers across 1..12,000,000:
python3 scripts/audit_certificates.py --sample 64 --seed 20261215

# Fresh from-scratch re-proof of 10 key integers with bundled PARI/GP v11_hiprec (~3 s on 4 workers):
python3 scripts/reprove_showcase.py --workers 4 --out work/reprove_showcase
```

See `docs/06_reproduction_guide.zh-CN.md` for detailed build instructions for PARI/GP and the C extensions, single-integer certificate generation, and full-range cluster configuration.

---

## 7. Additional acceleration techniques and difficult-case remedies

Beyond the core pipeline, the following techniques were essential to finishing the search (cataloged in full in `docs/08_acceleration_and_hard_cases.zh-CN.md`):

- **128-decimal-digit stage-1 precision**: running the fast first stage at default 19 digits caused `truncr` errors in `thue`, pushing integers into a fallback that re-ran the *same* class/unit certifications at 512 digits. Switching stage 1 to `-D realprecision=128` eliminated this double certification, letting ~99% of integers finish in stage 1 (20–37 s on previously deferred samples).
- **Chunked GP processes & write-once archiving**: parsing precomputed tables and loading shared libraries cost 0.30–4.15 s per GP process; processing 8 integers per process amortized this overhead. Atomic hard-link write-once archiving (with hash-suffixed filenames for distinct valid duplicate proofs) eliminated concurrent overwrite races.
- **Rational-representative primitivity lemma**: if $`r\in\mathbb{Z}_{\gt 0}`$ and $`r\beta=p-z\theta\in\mathbb{Z}[\theta]`$ with $`\beta\in\mathcal{O}_K`$, then $`r\mid p`$ and $`r\mid z`$; combined with $`\gcd(p,q)=1`$ and $`z=mq`$, any rational norm representative $`r\gt 1`$ with $`r\nmid m`$ is impossible. Expanding PARI's `t_MAT` representatives before filtering removed hidden rational representatives (e.g. $`146`$ on $`D=146^3`$ for `11670511`, $`2,8`$ on $`D=8,512`$ for `10062849`), closing these >3600 s / >10800 s timeouts in **221.3 s** and **118.9 s**.
- **Lazy unit certification ($`\mathrm{Ind}=1`$) on class-number-1 fields**: for $`h=1`$ and $`R\gt 2000`$, skipping unit certification left $`\mathrm{Ind}=\lfloor5R\rfloor\ne1`$, forcing PARI down the `get_Bx_LLL`+`SmallSols` path whose bound explodes for large $`D`$. Certifying the unit group lazily right before the first surviving `thue` call restored the fast `get_B0`+`TrySol` path, closing `10837044` ($`D\approx4.7\times10^{19}`$, stuck >45 min) in **15.75 s**.
- **Hensel prime-square classification & algebraic root criterion**: for $`\delta=2,4`$ descent congruences modulo $`p^2`$, explicit Hensel lifting cut prime-classification runs from 1075–3462 s to **0.09–0.10 s**; reducing the non-unit-$`s`$ root condition to $`t^2+t+1/3\equiv0\pmod p`$ (discriminant $`-1/3`$) cut a bounded prime-witness presieve from 212.3 s to **1.33 s** (verified against exhaustive enumeration on 156,992 prime-$`\delta`$ pairs).
- **Inverted Thue and 512-bit unit balancing fallbacks**: `11648825` ($`D=d,27d`$ degenerating in `LargeSols`) was rescued by inverting to $`v_1^3-Cv_2^3=-E`$ with tiny $`E=1,27`$ (228.7 s); `11563182` ($`D\approx5.7\times10^{19}`$, where inversion does not apply since $`s\nmid n`$) was closed by 512-bit unit balancing in **5.58 s**.
- **Difficult Mordell curves & integrity safeguards**: when Heegner-point search timed out on $`K=8795692827`$ and $`3455152376283`$, `ellrank effort=10` found rank-1 generators in 0.27–1.07 s and Sage saturation proved the integral-point sets empty in ~2 s. Conversely, an invalid shortcut on `7276608` that once emitted `SEARCH_OK` in 839 ms was caught by regression tests, explicitly annulled via `RETRACTED 7276608` in the evidence chain, and later re-proved rigorously in 3.48 s.
- **Avoiding silent fallback to stock `bnfcertify` in single-threaded workers**: to prevent nested-fork oversubscription during the full-range $`h=1`$ / $`D=1`$ branch audit, outer workers ran with inner certification threads set to 1; however, a `unit_cert_workers>1` guard silently routed large-regulator fields to PARI's stock `bnfcertify` (19.94 s out of 20.23 s on $`n=2000002`$, versus 0.60 s single-threaded with the bundled pure-cubic C certifiers). Removing that guard (while keeping stock `bnfcertify` as an error fallback) preserved identical sieve statistics on a 32-integer control batch, cut wall time from 101.40 s to **16.34 s** (6.2×), and lifted instantaneous $`D=1`$ audit throughput from ~420 to **~2,700 integers/s** after an atomic hot-swap (`os.replace`).
- **Pure-cubic fast `SmallSols` and `bnf` reuse**: for $`n=3000000=3\times100^3`$ ($`D\approx2.7\times10^{19}`$, $`R\approx2.52`$), Baker + continued fractions reduced the unit-exponent bound to $`B_0\approx25.8`$, yet PARI's generic `SmallSols` still called `nfrootsQ` (Hensel lifting + recombination) for every $`y\le1.25\times10^7`$, taking **138.4 s**. The bundled `pari_thue_fastsolve` extension replaces this for monic binomials $`x^3-dy^3=D`$ with a division-free incremental cube-residue bitmask sieve modulo $`63,61,43,37`$ (rejecting ~99.4% of $`y`$), exact integer cube-root checks (`Z_ispowerall`) on survivors, and stride-$`m`$ enumeration using the necessary condition $`m\mid y`$. Combined with reusing the already-computed `bnf` in `compact_thueinit_strict`, this cut $`n=3000000`$'s Thue call to **4 ms**, reduced a typical 32-integer $`h=1`$ audit chunk from 14.72 s to **6.54 s** (2.25×), and matched the reference solution sets across 436 regression cases.
- **Fork-free single-threaded certification**: during a transient host GPFS/`fork` congestion episode (bare `fork()+_exit()` latency spiking to 0.4–4.6 s), wall-clock certification times reached 3–8 s for ~200 ms of CPU because `class_v6` and `unit_v5` unconditionally forked 3 child processes even with `workers=1`. Adding an in-process `pari_CATCH` fast path for `workers==1` (with `volatile` counters and caller-frame outputs for `setjmp/longjmp` safety, falling back to the original path on any error) cut single-field certification to **148–511 ms** (19–45× faster during congestion) and matched the `workers=2` path across all test fields (`experiments/regress_fastsolve.gp`).
- **Native compact (`famat`) norm-representative evaluation in `thue`**: stage-by-stage profiling of the $`h=1`$ branch audit showed that ~86% of 64-integer chunks were hitting their timeout because expanding `bnfisintnorm(bnf,D,1)`'s factorization matrices produced polynomials with up to **69,903-digit coefficients** (2,958 ms on $`n=7234970`$, $`R\approx1.42\times10^5`$) and forced `Conj_LH` to double precision up to **180,224 bits**. Since `LargeSols` only needs the three complex embeddings and residues modulo split primes of each representative, Patch 4 in `pari_thue_purecubic_safe.c` / `pari_thue_purecubic_fastsolve.c` evaluates both directly from the compact factors at full relative precision, eliminating polynomial expansion from the main path. Representative Thue stages dropped from 4.4–15.9 s to **1–18 ms**, chunk timeouts essentially vanished, combined two-pool audit throughput rose from ~190 to **~470–520 integers/s**, and **891 regression cases** (including 455 native-famat vs stock `thue` comparisons) matched exactly (`docs/09` §7).
