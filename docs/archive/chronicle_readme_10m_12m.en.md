# A240970: Complete Classification Through Ten Million

**[中文](../../README.md) | English**

This directory extends the million-range [A240970](../../archive/million_pilot/) project. The goal is to determine, for every $`1\le n\le10^7`$, whether there are positive integers $`k,y`$ such that

$$
S(n,k)=k^3+(k+1)^3+\cdots+(k+n-1)^3=y^3.
$$

A finite search in $`k`$ is not a proof of nonexistence. Every good integer must have a directly verified witness, while every bad integer must be excluded by finitely many unconditional Thue equations, certified finite descents, or the independent cubic discriminant enumeration.

## Final result (extended and completed through 12,000,000)

- **Every integer $`1\le n\le12,000,000`$ is now unconditionally classified**: there are **166 good integers** up to $`10^7`$ and **9 additional good integers** in $`10,000,001\le n\le12,000,000`$, giving **175 good integers in total** (151 cubic and 24 non-cubic); the remaining **11,999,825** positive integers are bad.
- **New non-cubic good integer found beyond 10M**: $`n=11859210`$, with $`S(11859210,21709458)=6398174475^3`$ ($`n=330\cdot33^3`$, a new primitive non-cubic family; see Chinese section 1047).
- **Final data and acceptance artifacts**:
  - `data/good_n_through_12m.txt`: all 175 good integers up to 12,000,000;
  - `data/good_witnesses_through_12m.tsv`: all 175 primary witnesses $`(n,k,y)`$;
  - `certificates/final/final_acceptance_10000001_to_12000000.json`: full re-hash and independent revalidation of all 2,000,000 extension certificates and logs (`whole_range_classification = true`);
  - `data/good_n.txt`, `data/good_witnesses.tsv`, `data/noncube_solutions.tsv`: the 166 good integers, primary witnesses, and all non-cubic witnesses up to 10,000,000.
- The sections below preserve the chronological checkpoints and solver evolution from 10M to 12M. For the root-cause fix of large-regulator Thue precision degeneration (`v11_hiprec` / `pari_thue_purecubic_safe.c`) and the final 12M acceptance, see Chinese section 1050 (`docs/theory.zh-CN.md`), section 1114 (`docs/performance.zh-CN.md`), and section 9.335 (`docs/reproduction.zh-CN.md`).

## Proof boundaries

- Non-cubic $`n`$: reduction to finitely many cubic Thue equations with $`D\mid n(n^2-1)`$, using PARI's unconditional `thueinit(...,1)` mode.
- Cubic $`n=m^3`$: because $`216^3=10,077,696>10^7`$, the independent proof covers exactly $`2\le m\le215`$. C++ and Python implementations agree on 142 cubic good integers.
- No `legacy_ne` record is used as a proof source, and no uncertified norm representative is accepted as an unconditional completeness argument.
- The new search starts with an empty output directory. A timeout, partial divisor list, count-only run, or cached label is not a badness proof.

The 87 witnesses from the million range are preserved. New solutions found during the ten-million search will be added after verification; the total is not assumed in advance.

## Main components

- `src/thue_crt.gp`: the current unconditional solver with local filters, cube-free reduction, unit-exponent CRT, and precomputed cubic residues. The ordinary `NUMSPLIT=16` route is unchanged. Retries with `NUMSPLIT>=32` first allow one second for an exact Thue call, then use 256 split conditions with primes bounded by 10000. `src/thue_crt_initial.gp` and `src/thue_crt_pre_wide.gp` preserve the initial and pre-wide versions; `src/thue_crt_adaptive_wide.gp` is the reference copy.
- `src/thue_balanced.gp`: the local unit-balancing and exact-fallback solver, now including the $`h=1`$ exclusion. `src/thue_balanced_pre_h1.gp` is its verbatim pre-upgrade copy. The original million-range file was unchanged and matched this local copy before the switch.
- `src/thue_crt_descent.gp`: the primary cubic-RHS descent solver for odd $`n`$ and $`D=\delta^3`$, using finite coprime factor kernels, local filters, rank-zero Mordell-curve torsion reconstruction, and complete integral-point tables for 18 fixed curves. Enumeration limits, missing curve tables, and every other unproved case return to the unconditional Thue path. The $`\delta\le100`$ regression range is not a mathematical cutoff in the production solver.
- `src/thue_crt_descent_pre_integral.gp`, `src/thue_crt_descent_integral_v1.gp`, and `src/thue_crt_descent_integral_v2.gp`: verbatim historical solvers before the integral-table upgrade and at the four-curve and six-curve stages. `src/thue_crt_descent_integral.gp` and `experiments/thue_crt_descent_K529200.gp` are the current 16-curve reference copies; `experiments/thue_crt_descent_K8112.gp` preserves the 15-curve version, `experiments/thue_crt_descent_K1058065200.gp` preserves the 14-curve version, `experiments/thue_crt_descent_k363.gp` preserves the 13-curve version, and `src/thue_crt_descent_integral_batch3.gp` and `src/thue_crt_descent_negative.gp` preserve the 12-curve versions.
- `src/thue_crt_inverted_descent.gp`: a research fallback combining inverted Thue equations, guarded descent for general negative cubic right-hand sides, and ordinary fallback; it is not the default primary route.
- `scripts/audit_mordell_integral.py`: static source-table checks and Sage recomputation of rank, saturation, and complete integral-point sets; see `certificates/mordell_integral_tables.json`.
- `src/thue_crt_descent_v2.gp`: independent reserve for even and odd $`n`$ and larger $`\delta`$, with parity filtering and enumeration limits. It passes 42 real-solution checks and all known solutions, but does not replace the production solver.
- `scripts/check_cube_descent.py` and `scripts/audit_cube_descent_generic.py`: independent real-solution cross-checks and per-case descent audits; `certificates/descent_896001.json` indexes the complete single-integer certificate.
- `certificates/solver_change.json`: source hashes, the pre-switch certified set and scheduler log, and the equivalence and performance checks for the two ordinary-solver versions.
- `src/cube_scan.cpp`: independent discriminant enumeration for $`2\le m\le215`$ by default, with a parallel implementation and a tested reserve range of $`m\le464`$.
- `scripts/run_search.py`: resumable multi-stage parallel search.
- `scripts/certify_group.py`, `src/thue_group.gp`, and `src/thue_group_balanced.gp`: same-cube-free-core group certification, number-field reuse, and per-integer proof logs for larger-range scheduling.
- `src/group_manifest.cpp` and `scripts/verify_group_manifest.py`: generate and independently verify group manifests. `scripts/run_group_search.py`: resumable grouped-search pilot with streaming manifests, byte-array certification state, and per-integer fallback stages.
- `scripts/collect_results.py`: collection restricted to complete per-integer success semantics.
- `scripts/audit_history.py` and `scripts/audit_archive.py`: source normalization, per-file SHA-256, and proof-semantic checks.
- `scripts/verify_results.py`: direct arithmetic, set relations, and independent cubic proof verification.
- `scripts/review_project.py`: coverage, rechecks, timing, and device-information review.

## Certified cubic-RHS descent

For odd $`n`$ and $`D=\delta^3`$, the optional solver factors $`p^3-\delta^3=(p-\delta)(p^2+\delta p+\delta^2)`$. Coprimality reduces the possibilities to finitely many factor kernels $`(g,a,b,c)`$ and an equation $`U^2+C=Bs^3`$. Since $`q=crs`$ and $`\gcd(D,q)=1`$, the solver also rejects every case with $`\gcd(c,\delta)\ne1`$ before the expensive stages. Necessary congruence conditions are checked next. For every remaining case, $`X=Bs,Y=BU`$ gives the Mordell curve $`Y^2=X^3-B^2C`$. A case is eliminated only when PARI proves rank zero and no torsion point reconstructs a positive cube and the original equation. Unknown ranks, oversized curve constants, unusual torsion structure, and errors all return to the unconditional Thue path.

The independent audit `certificates/cube_descent_896001_generic.json` checks 184 factor cases. The complete certificate for $`n=896001`$ then covers all other divisors as well: it finished in 62.047 GP seconds, found no solution, and therefore certifies this integer as bad. Earlier ordinary fallback stages had not completed after about 4290 seconds; this is a difficult-instance result, not a claimed global speedup. See `certificates/descent_896001.json` and the detailed Chinese theory document for the derivation and hashes.

## Current status

This is an active ten-million computation campaign. A final answer will be claimed only after all $`10^7`$ integers are certified, no unresolved branches remain, every witness passes direct summation, and the archived evidence passes independent audit.

The initial data contain 142 cubic good integers, plus $`n=1`$ and the 21 non-cubic good integers from the million range: 164 known good integers in total, all directly verified.

A continuous coverage record through 1.2 million integers has been computed. Independent review found that the historical GP descent code retained $`c^3`$ in the variable used as $`c`, and that integers with cubic factors can lead to rational $`c`; the corrected solver takes the actual cube root and restricts integer-$`c`$ descent to cube-free $`n`. All 1871 historical descent-derived entries have now been recertified: 1802 have both ordinary and balanced proofs, and 60 more have corrected-descent supplements. The trusted continuous prefix is restored through 1,226,925. See `certificates/cfix_revalidation.json` and `certificates/cfix_revalidation_sources.tsv`. The main search has resumed with 288 workers, with reduced descent enabled only for integers having a cubic factor; twelve difficult instances show a geometric-mean speedup of about 1.474. See `certificates/reduced_scheduler_change.json`. The final ten-million audit remains in progress.

At the six-curve upgrade checkpoint, the raw evidence contains 1,469,886 complete certificates, with a continuous certified prefix through **1,358,470**; the first unresolved integer is 1358471. The total includes completed later integers and does not mean that the entire first 1.46 million are finished. At that historical stage there were still 164 known good integers and no new solutions or conflicts; later witnesses and the current count appear below.

At the 16-curve stage, the production descent fallback used complete integral-point tables for 16 fixed Mordell curves; later upgrades are described below. The full certificate for 1333583 took about 37.312 seconds; for 1392897, adding a repeated curve reduced the time from about 94.176 to 17.455 seconds and eliminated its last Thue candidate. The complete integral sets for K=75, K=363, K=521667, and K=1058065200 are empty and are distinguished from missing tables. The third batch has 11 complete samples and three timed-out samples, with separate divisor-specific proofs for the relevant branches rather than full-integer claims. The upgrades preserve old sources, certified sets, and hashes in `certificates/integral_scheduler_change.json`, `certificates/integral_extended_change.json`, `certificates/integral_batch3_change.json`, `certificates/k363_change.json`, and `certificates/K1058065200_change.json`. For 1541297, K=363 gave a 6.715-fold instance-level speedup. For 1604751, K=1058065200 eliminated two remaining classes, reduced final candidates from three to zero, and shortened complete GP time from about 712.845 to 30.156 seconds, about 23.639-fold. An on-demand large-curve proof for 1604497 reduced the time from about 1051.503 to 27.929 seconds, about 37.649-fold; it is not a production fixed-table entry. These are difficult-instance comparisons, not a global guarantee. `make mordell-check` independently recomputes rank, saturation, and integral points. The full ten-million result and total running time are still pending.

For 1625779, the correct substitution is $`B=4`$ and $`K=8112`, not $`8112n^2`$. The complete integral set consists only of $`(52,\pm364)`$. Back-substitution gives $`r=26/n`$, which is not an integer, so the corresponding class is rigorously excluded. Several earlier routes timed out after 900–1800 seconds without a certificate; the correct table completed the full-integer proof in about 118.767 seconds with no positive solution. See `certificates/K8112_change.json` and `certificates/K8112_scheduler_audit.json`. The rejected substitution is preserved separately in `certificates/K8112_rejected_curve_manifest.json` and is not used as evidence.

The 16th fixed curve is $`Y^2=X^3-529200`, with exact rank one, trivial torsion, and saturation index one. Sage certifies the four integral points $`(84,\pm252)`$ and $`(1596,\pm63756)`$. For the remaining class of 1942751, $`B=12`$ and $`A=34969518`$. The first two points give a nonpositive offset; the other two give $`s=133,U=\pm5313`$, and the only positive offset, 5208, is not divisible by $`A`$. No point reconstructs the class, so it is rigorously eliminated. The full integer finished in about 204.193 seconds with `after=0` and no solution. All 16 curve tables passed independent Sage recomputation; see `certificates/K529200_1942751.txt`, `certificates/K529200_class_check.json`, and `certificates/K529200_change.json`.

The 17th fixed curve is $`Y^2=X^3-300`, with exact rank one, trivial torsion, saturation index one, and a certified empty integral set. The remaining class of 2165249 has $`B=1`$ and $`C=300`, so every possible reconstruction would produce an integral point of this curve. The empty set therefore excludes the class rigorously. The full integer completed in about 85.107 seconds with `MORDELL_INTEGRAL_TABLE K=300 points=0`, `after=0`, and no solution; see `certificates/inverted_2165249_K300.json` and `certificates/K300_class_check.json`. Independently, 2139311 was certified by unconditional inverted Thue in about 212.305 seconds with `after=0`; see `certificates/inverted_2139311.json`. Static checks, full Sage recomputation, and the complete PARI regression pass for all 17 curves. The long-running search still uses its immutable 16-curve snapshot; the new table is used for targeted proofs and subsequent invocations, without restarting the main campaign for this local upgrade. The version chain and regression are recorded in `certificates/K300_change.json`.

Two additional experimental curves are $`Y^2=X^3-397488`$ and $`Y^2=X^3-3577392`. The first has rank one and integral points $`(364,\pm6916)`$; the second has rank two and 16 integral points. They cover the remaining $`\delta=91`$ classes of 2179423. None of their integral points satisfies the required scaling, positivity, and offset-divisibility conditions, so both classes are rigorously excluded. The descent route completed the full integer in about 207.246 seconds with `after=0` and no solution; see `certificates/descent_2179423_K397488_K3577392.json` and `certificates/K397488_K3577392_class_check.json`. These are experimental certificates and do not change the production 17-curve table or its immutable snapshots.

The necessary condition $`h=A/D=1`$ forces $`q=g=X=1`, hence $`k=(2-n)/2`$ cannot be a positive integer. It is now applied across nine ordinary, descent, reduced, inverted, balanced, and grouped solver paths. In 1716934, $`D=A`$ is explicitly excluded by `H1_EXCLUDED`; the final candidate count is zero. The descent route completed in about 22.858 seconds and the production scheduler in about 23.191 seconds. An ordinary-path timeout is only a fallback signal, never a badness proof. See `certificates/h1_filter_change.json` and `certificates/h1_scheduler_audit.json`.

All nine solver paths now cache exact square- and cubic-residue indicator tables by modulus and reuse them across $`D,n`$, without changing coprimality conditions or exact fallbacks. The 164,424 GP filter comparisons, the first 1000 integers, and all 24 known non-cubic solutions agree. The complete regression passed; its core elapsed time decreased from 376.928 to 321.757 seconds, about 14.6% under the current shared load. The clean single-integer proof for 1716934 took about 21.930 seconds. Its end-to-end scheduler run took about 204.1 seconds because an ordinary 180-second timeout preceded the successful descent; the timeout is not evidence of badness. The raw checkpoint at the switch was 1,784,592; 184 stale entries were subsequently repaired. The nine `_pre_lut` historical sources, raw logs, hashes, and scheduler records are in `certificates/lut_filter_change.json` and `certificates/lut_scheduler_audit.json`. These are sample measurements, not a global speedup guarantee.

At the adaptive-CRT checkpoint, there are 1,518,384 complete certificates with a continuous prefix through **1,510,864**; the first unresolved integer is 1510865. The latest continuous milestone is **1,522,584**, with 1,550,220 complete certificates and first unresolved integer 1522585; the raw set and hash are saved in `certificates/prefix_1522584_n.txt`. Both 1358471 and 1426769 have complete proofs using extended CRT. The known solution for n=4 is recovered in about 0.064 seconds. The first 1000 integers on both the ordinary and retry routes, as well as all 21 non-cubic good integers and their 24 solutions, pass. The actual scheduler certifies 1358471 in about 45.381 seconds with `retry_ok=1` and `retry_failed=0`; see `certificates/crtwide_scheduler_change.json`.

The repaired unified snapshot contains **1,882,815** complete certificates, with the continuous prefix restored through **1,864,896**, `conflicts=[]`, and no new solutions. All 184 stale historical entries and the 110 integers from this incident have been certified again and included in the main evidence set; quarantined outputs were not restored as proofs. See `certificates/lut_mutable_repaired_summary.json`, `certificates/prefix_1864896_n.txt`, and `certificates/lut_mutable_audit.json`. Negative-cubic-RHS descent now covers every cubic $`E=\varepsilon^3`$, not only $`E=1`$, with explicit positivity, parity-scope, integer-back-substitution, and ordinary-Thue-fallback rules. See `certificates/negative_scheduler_change.json`.

An in-place production-source replacement once allowed GP processes to read a truncated program. All 432 raw files associated with the 216 affected integers have been quarantined and hash-checked. Every one of the 31 integers whose output had been accepted was recomputed; the four illegitimate-witness cases also passed independent old/new-version proofs. No noninteger, nonpositive, or symbolic witness was accepted. New invocations use immutable content-hash source snapshots, and scheduler, group, collector, and archive checks reject duplicate completion markers, invalid witnesses, and solver-error logs. See `certificates/live_source_incident.json` and `certificates/live_source_quarantine.tar.gz`. This repair is not a claim of ten-million completion; the final elapsed time will be recorded only after the actual finish.

The lookup upgrade exposed another legacy-runtime issue: the long-running scheduler predated the snapshot wrapper and still read `src` directly. It produced duplicate completion markers and syntax errors for 110 integers. All 254 associated files are quarantined with hashes, and the old scheduler has been stopped. Snapshot copying now checks metadata before and after reads, with a torn-read rejection regression. Those 110 integers have all been recertified, including complete v2 proofs for the last two even integers. Another 184 previously quarantined malformed entries remained in the old certification cache and have also been recertified. Incremental collection forces a full scan whenever an old source disappears. All 294 integers are present in the main evidence set, `conflicts=[]`, and the incident is marked `LUT_MUTABLE_REPAIRED` with the prefix restored through 1,864,896. See `certificates/lut_mutable_incident.json`, `certificates/lut_mutable_audit.json`, `certificates/parallel_collection_review.json`, and `scripts/audit_lut_mutable.py`.

The conflict-free checkpoint for the descent-primary switch contains **2,013,871** complete certificates, with a continuous prefix through **1,942,750**. The incremental checkpoint advanced to **2,083,772** complete certificates and a continuous prefix through **1,944,878**, with first unresolved integer 1944879; see `certificates/prefix_1944878_audit.json`. An independent inverted-Thue path has since certified 1944879 in about 253.331 seconds, with `after=0`, `inverted=2`, and no solution; see `certificates/inverted_1944879.json`. An 8192-bit inverted path also certified 1966207 in about 199.918 seconds, with its final candidate solved and no original solution; see `certificates/inverted_1966207_8192.json`. The same complete inverted approach certified 2000081 in about 180.087 seconds with `after=0`; see `certificates/inverted_2000081.json`. It also certified 2000209 in about 406.538 seconds, with its final candidate solved and no original solution; see `certificates/inverted_2000209.json`. The subsequent prefix will be confirmed by the next incremental collection. It also records a new good integer, $`n=1997568$, with $`k=1108621$ and $`S(n,k)=283954536^3$. The raw certificate is `work/thue_retries/000199/1997568_fullcrt16.txt`; independent C++ summation and the Python closed-form check passed. There are now 22 non-cubic good integers with 25 solution rows, hence **165 known good integers** when the 142 independently certified cubic cases and $`n=1`$ are included. The final list will still be regenerated from the completed evidence.

The CPU search now uses `--main-script thue_crt_descent.gp`, and eight GPU workers apply the same descent-first route to the upper tail. For the 24 slowest previously completed integers in the current range, total CPU time fell from 993.122 to 762.870 seconds, a **1.302-fold** measured improvement, with identical `base/strong` counts and solutions. For the single branch $`n=1990001,D=8`$, the ordinary route took about 76.233 seconds, including 58.566 seconds in Thue; certified cubic descent excluded all 12 cases with none unresolved in about 0.032 seconds. The whole-integer scheduler run took about 20.3 seconds, and the full PARI regression passed in about 372.577 seconds. These are selected difficult-sample measurements, not a global speed guarantee.

Experimental same-kernel grouping now has a descent-preserving variant, `src/thue_group_descent.gp`, with independent completion markers for every integer. An eight-member comparison took 19.981 seconds in independent processes and 18.570 seconds as a group, about 1.076-fold; a heavier 16-member comparison took 104.195 versus 105.021 seconds and showed no benefit. All compared outputs and known witnesses agree, and the 64-integer scheduler, index-only resume, and full PARI regression pass. Performance is not stable enough to switch the production scheduler. See `certificates/group_descent_pilot.json`; grouped `time` fields are cumulative process CPU milliseconds, not per-integer timings.

The native GPU interface computes only necessary modular conditions, with every decision rechecked by GP; it is not a standalone good/bad proof. The first 1000 integers, the difficult integer, and two integers near nine million agree with the original solver, and CUDA memcheck reports zero errors. All 46 complete per-integer sections recovered from the old GPU batches passed hash verification. New batches contain eight integers and bind every certificate to immutable source and library hashes. See `certificates/descent_main_gpu_change.json` and the final section of `docs/reproduction.zh-CN.md`. An additional unit-exponent GPU CRT prototype was also tested. Every rejected candidate requires a CPU-recomputed prime witness, while survivors retain the original GP and unconditional Thue path. The first 1000 integers, all known witnesses, a large branch, and invalid-device fallback passed, and the standalone 100006-record CUDA memcheck reported zero errors. It is nevertheless slower: 35.937 versus 69.021 seconds on the first 1000 and 734.890 versus 822.776 seconds on the heavy integer. It is not deployed; see `certificates/gpu_crt_pilot.json`. Full ten-million classification is not yet complete.

The earlier frozen checkpoint at prefix 2370190 is indexed in `certificates/prefix_2370190_audit.json` and `certificates/prefix_2370190_n.txt`: **2,391,870** complete certificates, a continuous certified prefix through **2,370,190**, first unresolved integer 2370191 at that snapshot, `conflicts=[]`, and 23 non-cubic good integers with 26 solution rows. The witness $`S(2249390,2984768)=551564585^3`$ passed direct and closed-form verification; including the 142 certified cubic cases and $`n=1`$, there are **166 known good integers**, pending the final exhaustive list. **K=5292 is the 18th production curve**, with full validation recorded in `certificates/K5292_change.json`. The standard route certified 2370191 and 2374257 in about 377.383 and 469.570 seconds. The experimental curve $`K=121203`$ has a certified empty integral set and excluded both remaining classes for 2378031 in about 32.725 seconds, with `after=0`; all 23 known non-cubic good integers passed the regression, as indexed in `certificates/K121203_experiment.json`. A separate large-coefficient curve failed to produce a saturated basis and complete integral points within 900 seconds and is not used for classification; see `certificates/K524846869083_incomplete.json`. The erroneous scaling experiment has been repaired with independent standard proofs, as recorded in `certificates/scaled_K27_rejected_manifest.json`. Later proofs do not rewrite the snapshot counts, and full ten-million classification is not yet complete.

### Current checkpoint and new experimental curves

The latest frozen checkpoint is `certificates/prefix_3690960_audit.json`, with `prefix_3690960_n.txt`: **3,739,346** complete certificates and continuous coverage through **3,690,960**, with first unresolved integer 3690961 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `090aa51a4d9b266da3a2df4481924cc251a8d3fd0651010516fdcbf399fb6b2a`, and the collection SHA-256 is `066040fb03ff82af66b1d34eea690d80948485c465d8b8f7a34599304fc67eef`. Hybrid collection took **235.679 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers.

The final bm status is 13 newly archived proofs, two pre-existing proofs, and one 900-second timeout; only 3690961 remains undecided. Its $`D=8`$ branch took about 641 seconds to solve exactly, while the large $`D=2197`$ branch is the main bottleneck. The two independent points for $`K=994602082101861168`$ now have saturation index one and a certified empty integral set; the other two curves still lack usable exclusions. The scan of all 107 required balanced branches is complete, and eight branch groups have finished exactly, with the rest still running. Missing generators, inconclusive rank bounds, insufficient precision, and stack overflow are not exclusion proofs.

The preceding frozen checkpoint is `certificates/prefix_3685998_audit.json`, with `prefix_3685998_n.txt`: **3,734,830** complete certificates and continuous coverage through **3,685,998**, with first unresolved integer 3685999 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `e0e8d4f5a498ab5715546c709b3bb33d0a07dbc9c164d22ef54eb5e34247386f`, and the collection SHA-256 is `39826a48a1b63b11d51034a4004a33e375cdd16b31f4fc183b010defa0a290d6`. Hybrid collection took **341.592 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers.

The integer 3677185 is now **certified bad** in **46.271 GP seconds**, with `base=903,strong=295,ne=8124,after=0` and no solutions. Two rank-one curves, $`K=89832677808`$ and $`K=808494100272`$, have saturation index one and certified empty integral sets. They exclude the three difficult classes at $`\delta=8,3,24`$, with one and two empty-table invocations respectively. A higher-effort PARI search found the second generator in about **0.807 seconds**, followed by Sage verification of the empty set. The original 14 new bl certificates, one pre-existing proof, and this final case now cover all 16 integers. Both 900-second incomplete attempts are preserved and are not speedup baselines. See `descent_3677185_family.json`, `big_rank_queue_bl_supplement.json`, and `validate_curve_pair_3677185()`.

The preceding frozen checkpoint is `certificates/prefix_3677184_audit.json`, with `prefix_3677184_n.txt`: **3,716,136** complete certificates and continuous coverage through **3,677,184**, with first unresolved integer 3677185 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `c29b78b326b9d4c08e4f5c3f64799f464ca2f92b1f8ffd737274b93c3372594a`, and the collection SHA-256 is `20eb9adbb389e76d3774e4433a65d45e7fe0fdee79b023af5743214c6ee18536`. Hybrid collection took **129.851 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers.

The four-process detailed review of 3656560 has passed; see `progress_3656560_review.json`. The release-level `make review` still requires the final ten-million index, and no partial substitute is allowed. The original bl queue has 14 newly archived proofs, one pre-existing proof, and one 900-second timeout. For 3677185, the $`\delta=8`$ class is now rigorously excluded by the exact rank-one saturated basis and certified empty integral set for $`K=89832677808`$. The distinct $`\delta=3`$ class still requires the unconditional fallback. The whole-integer proof and regression are running separately; a class-level exclusion alone does not certify the integer.

The preceding frozen checkpoint is `certificates/prefix_3672046_audit.json`, with `prefix_3672046_n.txt`: **3,714,976** complete certificates and continuous coverage through **3,672,046**, with first unresolved integer 3672047 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `89133673fd054df6cdc95a32c317bdadfa4fed3cab78ee4f2ee70b9835610de0`, and the collection SHA-256 is `25998809c5bf56aa8e6bc05cc5db398357b93172812bd07da586b0f7a1f783aa`. Hybrid collection took **154.700 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers. Eight of the 16 bl integers now have new complete proofs, while the rest continue. The integer 3672047 was subsequently completed as well and belongs to the next collection; this frozen snapshot is unchanged.

The preceding frozen checkpoint is `certificates/prefix_3664720_audit.json`, with `prefix_3664720_n.txt`: **3,710,563** complete certificates and continuous coverage through **3,664,720**, with first unresolved integer 3664721 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `840c9ff2038979bcf6d59936adb20d269f527bea36b0965159991ad232031add`, and the collection SHA-256 is `252b473178e6826ae09dd5f2a18c68b97ceae7d54eb1d289807d4c365ef5b61d`. Hybrid collection took **221.736 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers. The integer 3657921 is now certified bad in **202.988 GP seconds**, with `base=255,strong=255,ne=2067,after=0`, and is included in this snapshot. The following 16 genuine gaps are being solved by the bl queue with duplicate-proof checks; candidate selection is not a classification.

The preceding frozen checkpoint is `certificates/prefix_3657920_audit.json`, with `prefix_3657920_n.txt`: **3,707,072** complete certificates and continuous coverage through **3,657,920**, with first unresolved integer 3657921 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `0ac4ca44e15363f2de0c594f9763e5ee83935e276128e927ec9166ebc516de38`, and the collection SHA-256 is `31f176a86a1bef9797d5be5f8b0c156bbd150d184cc7267c20c95d0e628c0f14`. Hybrid collection took **170.174 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers. The integer 3656561 is now certified bad in **356.598 GP seconds**, with `base=347,strong=147,ne=6141,after=0`, and is included in this snapshot.

The preceding frozen checkpoint is `certificates/prefix_3656560_audit.json`, with `prefix_3656560_n.txt`: **3,701,833** complete certificates and continuous coverage through **3,656,560**, with first unresolved integer 3656561 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `e82bb4a768647cf80fae563e4b6f770fdc2b6c691108251fa3a49913f499651e`, and the collection SHA-256 is `c0b81e9df2fe8df7590baf4aa4c47c7f7ac4f4ba63e47ab548a743e0f4c0a643`. Hybrid collection took **217.311 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers. The integer 3656193 is now certified bad in **182.557 GP seconds**, with `base=93,strong=41,ne=1079,after=0`, and is included in this snapshot.

The first four-process review stopped at an immutable-history conflict in `bi_supplement.json`: a later complete proof must not rewrite the original unresolved supplement. Historical reports and versioned supplements are now validated separately; the real `bi` audit passed, and the four-process review has restarted. The failure log is preserved and is not a mathematical classification failure.

The preceding frozen checkpoint is `certificates/prefix_3656192_audit.json`, with `prefix_3656192_n.txt`: **3,697,131** complete certificates and continuous coverage through **3,656,192**, with first unresolved integer 3656193 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `4e380789181aba9d75c047c6e5cf9a2e5f06cad27e3a5501777e0985cd3b32ac`, and the collection SHA-256 is `c6e622a01bdcfc864ffe0a6a58bc0439db1450d05cb78e14679981992806442b`. Hybrid collection took **169.759 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers. The integer 3655121 is now certified bad in **290.674 GP seconds**, with `base=337,strong=337,ne=9207,after=0`, and is included in this snapshot.

The process-based audit comparison took **306.268 seconds** serially and **155.111 seconds** with two processes, repeating every check with identical results and preserved ordering: a **1.974507** ratio. The thread comparison gave only **1.009645** and is not adopted. The latest prefix is now being reviewed with `--workers 4 --backend process`; it is not marked passed until completion. This speedup concerns independent queue reviews, not the mathematical solver or its global throughput. Production tables and long-running CPU/GPU snapshots are unchanged.

The preceding frozen checkpoint is `certificates/prefix_3655120_audit.json`, with `prefix_3655120_n.txt`: **3,689,588** complete certificates and continuous coverage through **3,655,120**, with first unresolved integer 3655121 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `5f27c44ec907628b2fbedac9fbc9e4403bd2ed69fe18b2eb5b46533480cf9ba1`, and the collection SHA-256 is `3cce2038cf732ae3318c38451dc9b7cb6ccf3ed75e10a8a0ab137adf08db080b`. Hybrid collection took **188.507 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers; the full range is not complete.

For 3650401, two Thue branches had failed with `e_PREC` at default and 4096-bit precision. The ordinary unconditional solver at **8192-bit precision** now certifies it bad in **645.571 GP seconds**, with `base=479,strong=65,ne=11121,after=3`, no solutions, and all three candidates solved exactly. Two independent Sage attempts did not complete generators, saturated bases, or integral enumeration within 1200 seconds and were not used; see `incomplete_curves_3650401.json` and `validate_high_precision_3650401()`. The other original bk gap, 3651647, was completed by the primary search, so all 16 bk integers now have complete proofs; see `big_rank_queue_bk_supplement.json`. The integer 3653889 was also certified bad by the generic fallback in **208.583 GP seconds** with `after=0` and is included in the new snapshot. The thread-based audit comparison produced identical output but only a **1.009645** wall-time ratio, not a meaningful acceleration; the process-based comparison is recorded separately.

The preceding frozen checkpoint is `certificates/prefix_3633152_audit.json`, with `prefix_3633152_n.txt`: **3,669,496** complete certificates and continuous coverage through **3,633,152**, with first unresolved integer 3633153 at that snapshot and `conflicts=[]`. The prefix SHA-256 is `479d5576ab2c7365c860636f6609a4812fff51a2a2d7a5d9abfb39f62cecd173`, and the collection SHA-256 is `f2df0fcd974e20de82b88375876fc7e77279005736b73d36dbd4f3339b683284`. Hybrid collection took **190.025 seconds**. There remain 23 non-cubic good integers and 26 solution rows, hence temporarily 166 known good integers including the cubic cases and $`n=1`$; the full range is not complete. The earlier 3631918 snapshot is unchanged.

The integer 3624641 now has two complete badness proofs. The old primary proof has `ne=27896,after=3` and took **1048.350 GP seconds**. The new two-curve path has `ne=27882,after=0` and took **86.594 GP seconds**, a single-instance ratio of **12.106497**, without increasing certified coverage. The certified empty integral set for $`K=20766483`$ excludes two classes, while the two integral points for $`K=332263728`$ fail back-substitution and exclude a third. Four further classes are excluded by exact rank-zero and torsion checks. A nonzero `after` count does not itself mean unresolved: all three old candidates were solved exactly, with clean logs and matching completion markers. The mistaken new-certification metadata was quarantined and corrected in `curve_pair_3624641_correction.json`; no raw proof was altered. Targeted audits, all known-witness regressions, and the full `make smoke` passed, with internal regression timing **489.034 seconds**; see `work/full_regression_curve_pair_3624641_final.log`. Production remains at 18 fixed curves. The integer 3631919 was subsequently certified bad by the generic complete fallback in **186.711 GP seconds**, without new integral tables; see `descent_3631919_targeted_solver.json`. This proof is included in the newer 3633152 snapshot; the earlier 3631918 snapshot remains unchanged.

The preceding frozen checkpoint is `certificates/prefix_3624640_audit.json`, with `prefix_3624640_n.txt`: **3,642,342** complete certificates and a continuous certified prefix through **3,624,640**. Its first unresolved integer was 3624641, `conflicts=[]`, with 23 non-cubic good integers and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `1ba7ae896a33561d413a0c910af493098d14ae855abeaca2c574e2bdd7af638c`, the collection SHA-256 is `24407346657eda82167f186b584d077e9186230db49ed6db7d1d92a8709f28be`, and the checkpoint is `work/checkpoint_after_bh_complete_3624640.json`. This hybrid collection took about **122.475 seconds**. Times from different live snapshots are not speedup ratios.

The integer 3539761 is now certified bad by an **exhaustive balanced-branch composition**. A coverage scan identified 23 branches requiring exact solution. Every raw `PARTIAL_OK`, log, and solution set was checked, and the totals `strong=23`, `ne=494`, `after=3` matched the full-scan counts. No solution survived. The three final candidate branches $`D=8,343,2744`$ took about **977.519, 994.894, and 997.292 GP seconds**, respectively. An earlier 1800-second whole-integer attempt did not complete and is not a speedup baseline. See `certificates/balanced_split_3539761.json`, `work/balanced_candidate_scan_3539761.json`, and the 23 original branch outputs. The positive case $`n=3`$ recovers the witness \((3,3,6)\); both that case and the 23-branch proof are included in `scripts/regression.py`. This is a targeted fallback and does not alter the long-running CPU/GPU snapshots. `progress_3539760_review.json` records the completed detailed review through prefix 3539760, including the curve, queue, and balanced-split evidence; it does not replace the final release audit. The integer 3559233 was subsequently completed independently by the primary search, without rewriting the frozen prefix. For 3577727, the existing certified empty integral set with $`K=1452`$ excluded the remaining $`\delta=44`$ class. Its new whole-integer proof took about **68.324 GP seconds**, and both the class source and complete output passed audit; see `K1452_3577727_experiment.json`. The ba queue retains an explicit 900-second timeout at 3574745, with an exhaustive balanced-branch fallback in progress. Branch queues now support `--resume`: complete original outputs are rechecked and skipped, interrupted outputs are preserved, and only exhaustive branch completion permits a whole-integer certificate. The integer 3558001 is now certified bad by **172 exhaustive branches**, with `base=343`, `strong=172`, `ne=1233`, `after=3`, and no solutions. The resumable queue restored 56 valid earlier outputs, preserved two interrupted outputs, and completed every remaining branch; see `certificates/balanced_split_3558001.json`. Sharing number-field initialization within one GP process gave a GP-time ratio of **7.911894** for eight `after=0` branches, versus **1.443592** for a mixed group containing a difficult candidate. These are different measured cases, not a global speedup claim. The group proofs and per-branch comparisons are in `balanced_3574745_group8_after0.json` and `balanced_3574745_group8_mixed.json`. The previous frozen prefix was **3,539,760**, with **3,561,447** complete certificates.

The preceding frozen prefix was **3,536,128**, with **3,555,260** complete certificates and a 150.671-second collection; `progress_3525296_review.json` records the completed detailed review of the earlier 3525296 prefix. The 25th targeted queue closed all 16 genuine gaps: nine new certificates, two complete comparisons, and five pre-existing certificates. The difficult integer 3538289 was completed by a full-integer solver rather than by its unfinished rank-one curve computation. The 26th queue retains one explicit 900-second timeout at 3539761; it is not a badness proof and a longer complete fallback is running.

For 3537151, an independently certified rank-zero curve with $`K=37534311590403`$ reduced complete GP time from about **397.837** to **55.944 seconds**, a single-instance ratio of **7.111343**. The primary search completed first, so this does not increase certified coverage; see `big_rank_3537151_hit.json`. For 3541487, the existing certified empty integral set with $`K=5787963`$ excluded the remaining descent class and completed a new whole-integer proof in about **68.118 GP seconds**. There was no pre-existing complete baseline, so no speedup is claimed. The original queue timeout and class-pending states remain immutable, while versioned supplement reports record later complete sources. The production table remains at 18 curves, and long-running CPU/GPU snapshots are unchanged. Full ten-million classification is not yet complete.

For 2396481, the experimental curve $`K=1005723`$ has certified integral points $`(579,\pm13896)`$, excluding both remaining classes. Its complete experimental proof took about 38.367 seconds, versus 273.069 seconds for the independent standard proof: a single-instance GP-time ratio of about 7.117, not a global speedup. The certified two-point table for $`K=243`$ was reused for 2461103 and 2544209, completed in about 81.488 and 40.833 seconds respectively, with all known good integers preserved. Its third use is documented in `docs/theory.zh-CN.md` Section 7.19 and `docs/reproduction.zh-CN.md` Section 8.38. Pointwise reconstruction, regressions, and reproduction commands are documented in `docs/theory.zh-CN.md` Sections 7.15–7.16 and `docs/reproduction.zh-CN.md` Sections 8.32–8.33. A separate empty-integral-set experiment with $`K=59862267`$ reduced the complete GP time for 2526833 from about 379.829 to 50.548 seconds, a single-instance ratio of about 7.514; see `docs/theory.zh-CN.md` Section 7.17, `docs/performance.zh-CN.md` Section 34, and `docs/reproduction.zh-CN.md` Section 8.36. A second new empty-integral-set curve, $`K=5483457027`$, certified the previously unresolved integer 2550929 in about 27.049 seconds; no nonexistent baseline speedup is claimed. See `docs/theory.zh-CN.md` Section 7.18, `docs/performance.zh-CN.md` Section 35, and `docs/reproduction.zh-CN.md` Section 8.37. A third new empty-integral-set curve, $`K=3984495408`$, certified 2548043 in about 18.697 seconds. The rank-two empty-integral-set curve $`K=293907`$ certified 2551889 in about 39.064 seconds. Both were previously unresolved, and no nonexistent baseline speedup is claimed; see `docs/theory.zh-CN.md` Sections 7.20–7.21 and `docs/reproduction.zh-CN.md` Sections 8.39–8.40. The empty-integral-set curve $`K=41381388`$ certified the previously unresolved 2573183 in about 39.158 seconds. For 2568047, $`K=109191267`$ reduced complete GP time from about 236.646 to 60.553 seconds, a single-instance ratio of about 3.908. For 2573297, $`K=8993016003`$ excluded one class and exact Thue completed the other in about 209.623 seconds; `after=1` is resolved, not unresolved. See `docs/theory.zh-CN.md` Sections 7.22–7.24 and `docs/reproduction.zh-CN.md` Sections 8.41–8.43. Eleven individually certified experimental integral-point tables are now combined in one fallback solver, passing the first 1000 integers and all 26 known solution rows; see `certificates/experimental_union_regression.json` and `docs/reproduction.zh-CN.md` Section 8.45. The production table remains at **18 curves**, while long-running CPU/GPU jobs retain their immutable startup snapshots. The independent inverted proofs for 2595377 and 2599871 also completed in about 188.689 and 213.244 seconds respectively. Full ten-million classification is not yet complete.

For 2675009, two distinct descent classes require different curves: K=17328 for delta=19 and K=1083 for delta=38. Their complete integral sets contain only (28,+/-68) and (19,+/-76), respectively, with exact ranks one and two and saturation index one. No point reconstructs a legal solution. The two-table proof finished in about 139.312 GP seconds with `after=0`; a single-table 900-second timeout is not a baseline or classification certificate. The two tables are also included in a separate 13-experimental-curve fallback, which passed the first 1000 integers and all 26 known non-cubic solution rows. See `certificates/K17328_K1083_experiment.json` and `certificates/experimental_union2_regression.json`. The production table remains at 18 curves, and long-running CPU/GPU snapshots are unchanged.

A further family of 30 complete integral-point tables handles the minimal even-delta descent class with delta=2t and K=3t^2. Of these tables, 23 have empty integral sets and seven have finite nonempty sets. Every positive offset is at most delta, while a valid candidate has n>delta, so no positive offset can be divisible by n. The tables passed the first 1000 integers and all 26 known non-cubic solution rows; the builder reproduces the certified solver and record byte for byte. For 2694639, however, both remaining classes have large coefficients and still require exact Thue completion. The 407.658-second proof is not claimed as a curve-family speedup. Six early raw curve outputs overwritten during candidate scanning were restored byte-for-byte from independent working copies, and the scanner now refuses to overwrite existing evidence. See `certificates/even_delta_family.json`, `certificates/descent_2694639_even_delta_family.json`, and `certificates/even_delta_overwrite_repair.json`. The production table remains at 18 curves.

Two complete dual-path comparisons demonstrate the benefit of the integral tables without increasing certified coverage. For 2703233, K=2028 eliminates the only remaining class and reduces GP time from 596.713 to 63.512 seconds, about 9.3952796-fold. For 2730833, K=11907 and the already certified K=243 table exclude the two classes, reducing GP time from 236.215 to 48.782 seconds, about 4.8422574-fold. Both routes agree on `base` and `strong`, and neither has a solution. `certify_family_dual.py` binds the pointwise class checks to both complete proofs, while `validate_family_dual()` independently verifies the parameters, integral sets, counters, logs, and timing ratios. See `certificates/K2028_2703233_experiment.json` and `certificates/K11907_2730833_experiment.json`.

The even-delta family now has an independently audited extension of 16 tables covering t=82 through 120. Fifteen have certified empty integral sets; K=33075 has rank one and two integral points. K=34992 is complete but does not satisfy the generic offset bound, while K=31827 has rank bounds 0–2 and is not used. The extension passed all 26 known non-cubic solution rows and `validate_even_delta_extended()`. It contains 59 experimental tables and 77 total entries, while the production table remains at 18 curves. A scan of 500000 recent unresolved integers found no matching remaining class, so these tables are currently a certified reserve rather than a demonstrated speedup. See `certificates/even_delta_extended_family.json` and `certificates/even_delta_extended_regression.json`.

The latest frozen checkpoint is `certificates/prefix_3357072_audit.json`, with `prefix_3357072_n.txt`: **3,374,796** complete certificates and a continuous certified prefix through **3,357,072**. Its first unresolved integer was 3357073, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `913805a3bf07a45d90f92f6b98d9c3a139cc13c0fd767d4582fa89c1d2ea9c9b`, and the collection SHA-256 is `80a4a6efb6b1fa2592f8ab7beb552a6da99e6e6519f76cb5cdb2b101393539c6`, corresponding to `work/checkpoint_after_big_rank_af_parallel_mtime.json`. The class evidence for $`K=4064688`$ at 3357073 is complete and is not counted twice. The 5120 additional integers in the directory-based collection were all completed after the original collection, so nothing is missing from the original. A stable-prefix comparison is still running, and no collector speedup is claimed yet. The production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3349120_audit.json`, with `prefix_3349120_n.txt`: **3,367,795** complete certificates and a continuous certified prefix through **3,349,120**. Its first unresolved integer was 3349121, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `9698b9fdb650dab0ab153fd8c5982eda379c0f4a9304249bca8346089ebbdaef`, and the collection SHA-256 is `e04eee010db0bc3b26a3f909505f9a63669743b01be82089080b4aa7abd2dacb`, corresponding to `work/checkpoint_after_big_rank_ae_parallel_mtime.json`. Checkpoint files are now atomically replaced, with `collection.json` committed last to prevent partially written snapshots. The actual three-curve path for 3286001 has a single-instance GP-time ratio of **24.541435**, without duplicate certification. Directory-based filtering is still being compared against the original collector and is not yet claimed as a deployed speedup. The production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 25 of `docs/theory.zh-CN.md` and Section 8.128 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3314368_audit.json`, with `prefix_3314368_n.txt`: **3,330,610** complete certificates and a continuous certified prefix through **3,314,368**. Its first unresolved integer was 3314369, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `1ff13ec70123d7db67031d5cf5e9a0ef56afdc693a259672ef6da44a1b8154af`, and the collection SHA-256 is `f2ba5720c25c0ac93b7e21c0af5c2b8ae1f2d0dcbce0e1434193063afb944d00`, corresponding to `work/checkpoint_after_big_rank_ab_parallel_mtime.json`. Versions 19 and 20 contain **113 experimental curves, 131 entries, and 97 distinct certificate constants**. The actual three-curve path for 3286001 took about **61.385 seconds**, versus **1506.476 seconds** for the primary path, a single-instance ratio of **24.541435** without duplicate certification. PARI's exact rank two, Sage's saturation index one, and the complete empty integral set have been independently checked. Only the three curves used by the complete run count toward the speedup. The production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 24 of `docs/theory.zh-CN.md` and Section 8.127 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3276320_audit.json`, with `prefix_3276320_n.txt`: **3,293,766** complete certificates and a continuous certified prefix through **3,276,320**. Its first unresolved integer was 3276321, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `b8f6aec14669e41154849c2cf19b9a2ec49d3b7008bc790ad3bd11dc86f4f007`, and the collection SHA-256 is `1fe8e0ce0d9583fd864a6ace88d901f2daba3707c608a42c9d26ff22f44d3bf5`, corresponding to `work/checkpoint_after_big_rank_y_parallel_mtime.json`. The second 16-integer bounded-rank queue has 12 new certificates, two complete comparisons, two already certified integers, and no unresolved entries. For $`K=3n^2`$, 3267151 gives another independent rank-zero empty set; the generic path completed in about **72.943 seconds** with `after=0`. The old path did not finish within 900 seconds, so no speedup ratio is recorded. The full project regression passed in about **459.954 seconds**. The production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 23 of `docs/theory.zh-CN.md` and Section 8.126 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3267150_audit.json`, with `prefix_3267150_n.txt`: **3,284,311** complete certificates and a continuous certified prefix through **3,267,150**. Its first unresolved integer was 3267151, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `a32a2ab752accd72cce158b27f17c33a1651b01e2d53f798bf848b806e75d71c`, and the collection SHA-256 is `1fa3a2e02583451e3c466230a6f04986d40cd60cb0cc3fdc870b3cee55951918`, corresponding to `work/checkpoint_after_big_rank_x_parallel_mtime.json`. After the initial **1.805946** single-instance ratio, the generic bounded-rank route also completed 3263989 in about **49.797 versus 318.850 seconds**, a ratio of **6.402996**. The independent rank-zero empty set for $`K=225515916898817328`$, its class diagnostic, and both complete paths have passed validation. The first 16-integer experimental queue has 12 new certificates, one complete comparison, three already certified integers, and no unresolved entries. The production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 22 of `docs/theory.zh-CN.md` and Section 8.125 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3257520_audit.json`, with `prefix_3257520_n.txt`: **3,274,890** complete certificates and a continuous certified prefix through **3,257,520**. Its first unresolved integer was 3257521, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `ffacb1391480390a6039b6fe30d23a46a7ad501708a5eca528dfb137c628e13e`, and the collection SHA-256 is `7c14c8e8e5eb9b0a2ec1f86567980463966be815d53de6a885505ec471f8359a`, corresponding to `work/checkpoint_after_next_w_parallel_mtime.json`. The eighteenth targeted solver contains **109 experimental curves, 127 entries, and 93 distinct certificate constants**; its two-curve path reduces the GP time for 3232657 from about **682.236 seconds** to **385.456 seconds**, a single-instance ratio of about **1.769945**. The generic bounded-rank route finishes in about **377.772 seconds**, a ratio of about **1.805946**, without adding per-integer fixed curves. Only exact rank-zero and torsion back-substitution can exclude a class; timeouts and errors retain the complete fallback. All known-solution regressions pass; the production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 21 of `docs/theory.zh-CN.md` and Sections 8.123–8.124 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3227518_audit.json`, with `prefix_3227518_n.txt`: **3,243,469** complete certificates and a continuous certified prefix through **3,227,518**. Its first unresolved integer was 3227519, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `b20ee61f8b51a6c155e8a4b9ab9c7a409ec219cee3b611102e0396a3cfa678e4`, and the collection SHA-256 is `3c6d30daded455af5aa199593f4953527e5206fa8d02a59383c657a4612ce913`, corresponding to `work/checkpoint_after_next_t_parallel_mtime.json`. The seventeenth targeted solver contains **107 experimental curves, 125 entries, and 91 distinct certificate constants**. The large rank-zero curve $`K=1237119955707`$ rigorously excludes its target class, but the complete paths for 3210815 took about **622.546 versus 621.716 seconds**, a ratio of only **1.001335**, so there is no meaningful speedup. A direct $`D=8`$ Thue comparison did not finish within 600 seconds and was not used for classification. All known-solution regressions pass; the production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 20 of `docs/theory.zh-CN.md` and Sections 8.120–8.122 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3199882_audit.json`, with `prefix_3199882_n.txt`: **3,218,411** complete certificates and a continuous certified prefix through **3,199,882**. Its first unresolved integer was 3199883, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `7c0832472957cee0d12808f5961e83b674ffda75347d13df98dfcc3155fc5fec`, and the collection SHA-256 is `7e5a4473cdedb0a01d5589ee2439fe7897164bb7b6cf1c5d3c96c3ced1d98409`, corresponding to `work/checkpoint_after_next_q_parallel_mtime.json`. The sixteenth targeted solver contains **106 experimental curves, 124 entries, and 90 distinct certificate constants**. Its new empty curve $`K=206719803`$ reduces the complete GP time for 3184817 from about **957.689 seconds** to **111.689 seconds**, a single-instance ratio of about **8.5746**. The primary search completed first, so this is not a duplicate certification. The existing curves for 3185999, together with exact fallbacks, gave a new complete proof in about **579.114 seconds**. All known-solution regressions pass; the production table remains at 18 curves and the long-running CPU/GPU snapshots are unchanged. See Section 19 of `docs/theory.zh-CN.md` and Sections 8.118–8.119 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3178046_audit.json`, with `prefix_3178046_n.txt`: **3,194,626** complete certificates and a continuous certified prefix through **3,178,046**. Its first unresolved integer was 3178047, with `conflicts=[]`, 23 non-cubic good integers, and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `11c266319173cc5e7cd051042c1c3c5b39cdad9a5fa61b475f09dba5cdba5b60`, and the collection SHA-256 is `51fee8b97a23edb59f3a47026f4219c1fafc520a977560a093208b59820a0acb`, corresponding to `work/checkpoint_after_3163088_parallel_mtime.json`. For 3172751, the already certified empty integral set for $`K=3675`$ excludes the only remaining class; the whole-integer proof took about **96.852 seconds** and is newly certified. A 900-second targeted attempt for 3163089 timed out, but the independent primary proof completed in about **940.237 seconds**; the timeout was not used as evidence. The last queue archived ten new proofs and skipped five already certified integers. See Section 18 of `docs/theory.zh-CN.md` and Sections 8.116–8.117 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

An earlier frozen checkpoint is `certificates/prefix_3142720_audit.json`, with `prefix_3142720_n.txt`: **3,176,652** complete certificates and a continuous certified prefix through **3,142,720**. Its first unresolved integer was 3142721, `conflicts=[]`, with 23 non-cubic good integers and 26 solution rows. Including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**; the final list must still be regenerated from the complete raw evidence. The prefix SHA-256 is `4caf215bce789865764f0011a2b68f1c0784a8ffa9020ae87143aeea310afc05`, and the collection SHA-256 is `e73b73d3d0878fba09fb1048227e54ec62a0d8175dbc29e8b72474f79f281aa7`. The complete proof for 3125249, using four empty Mordell curves, is now included in the continuous prefix. An initial collection predated the class-level archive, so a subsequent collection was required; the old snapshot was not rewritten. The fifteenth solver has 105 experimental curves, 123 table entries, and 89 distinct certificate constants, with incorrect candidate constants explicitly excluded. See Sections 8.113–8.114 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

The tenth targeted solver adds two fully certified curves, giving 97 experimental curves, 115 table entries, and 81 distinct certificate constants. The rank-two curve $`K=20719152`$ has only the integral points $`(292,\pm2044)`$, both giving nonpositive offsets; the rank-one curve $`K=1294947`$ has no integral points. They exclude the remaining $`\delta=9,18`$ classes of 3032639. The complete targeted run took about **45.533 seconds**, versus **1441.132 seconds** for the independent primary proof: a single-instance GP-time ratio of about **31.65**, with identical counters and no solutions. This is not a new certification or a global speedup claim. The incorrect constant 5179788 does not match the even-delta class and is explicitly excluded from this target. The first 1000 integers and all 26 known non-cubic solution rows pass. The production table remains at 18 curves and long-running snapshots are unchanged. See Section 11 of `docs/theory.zh-CN.md` and Section 8.101 of `docs/reproduction.zh-CN.md`.

The twelfth targeted solver has 99 experimental curves, 117 table entries, and 83 distinct certificate constants. Both remaining $`\delta=7`$ classes of 3067791 reduce to $`K=20342448`$. Its exact rank is two, its saturation index is one, and all ten certified integral points fail back-substitution. Both classes are therefore excluded and the whole integer is newly certified in about **83.685 seconds**. The queue's `previous_outputs` record directly supplies the immutable historical class source for archiving. For 3079361, the empty curve $`K=4516587`$ excludes one experimental class while production tables and the exact fallback handle the others; mixed-class binding requires a complete whole-integer proof, and the independently completed primary search is not counted twice. All known good-integer regressions pass and the production table remains at 18 curves. See Section 13 of `docs/theory.zh-CN.md` and Section 8.105 of `docs/reproduction.zh-CN.md`.

The thirteenth targeted solver has 101 experimental curves, 119 table entries, and 85 distinct certificate constants. For 3117203, $`K=470448`$ has only two integral points, whose x-coordinates fail the required divisibility condition. For 3122255, $`K=1169817154203`$ has exact rank zero, trivial torsion, and no integral points. Complete dual paths fall from about 721.022 and 390.373 seconds to **54.316 and 49.196 seconds**, respectively, with single-instance GP-time ratios of about **13.27 and 7.94**. Both have `after=0` instead of 1, identical empty solution sets, and no duplicate certification. The first 1000 integers and all 26 known non-cubic solution rows pass; the production table remains at 18 curves. See Section 16 of `docs/theory.zh-CN.md` and Section 8.111 of `docs/reproduction.zh-CN.md`.

The fifteenth targeted solver has 105 experimental curves, 123 table entries, and 89 distinct certificate constants. The curves $`K=16091568`$, 1787952, and 2793675 each have exact rank one, saturation index one, and a certified empty integral set. Together with the earlier empty curve $`K=111747`$, they exclude all four remaining classes of 3125249. The whole integer is newly certified in about **266.736 seconds**, with the final candidate solved exactly and no solution. Incorrect candidate constants are retained only as diagnostics and are not used. The queue's `previous_outputs` supplies the immutable class source for recovery. All known good-integer regressions pass and the production table remains at 18 curves. See Section 17 of `docs/theory.zh-CN.md` and Section 8.113 of `docs/reproduction.zh-CN.md`.

The third version-nine queue archived seven complete proofs, skipped eight existing proofs, and left one 900-second timeout. Every archive passed `validate_targeted_solver_complete()` and used no newly added integral table; none is mislabeled as a new-curve speedup. The timeout is not a badness certificate. See `work/targeted_queue_v9_next_c_16.json` and Section 8.93 of `docs/reproduction.zh-CN.md`. Full ten-million classification remains in progress.

The class-source diagnostic is now generalized in `experiments/diagnose_descent_classes.py`. It preserves the original factor enumeration and local filters while disabling only Mordell exclusions, then binds the surviving classes to their certified integral-point tables. Timeouts, deferred enumeration, and abnormal logs remain incomplete and cannot be bound. The 2999999 regression reproduces both the original GP class output and diagnostic source byte for byte; `validate_descent_class_diagnostic_tool()` checks the full source-and-binding chain. The diagnostic alone is not a whole-integer certificate. See `certificates/descent_class_diagnostic_tool.json` and Section 8.95 of `docs/reproduction.zh-CN.md`.

## Verification and reproduction

```bash
make verify
make audit
make smoke GP=/path/to/gp
SAGE_PYTHON=/path/to/sage-python make mordell-check
make single N=989806 GP=/path/to/gp
make review

python3 scripts/run_search.py --gp /path/to/gp \
  --start 1 --limit 10000000 --workers 288 --out work --resume

# Optional time-limited descent before the ordinary fallback chain
python3 scripts/run_search.py --gp /path/to/gp \
  --start 1 --limit 10000000 --workers 288 \
  --descent --descent-timeout 180 --out work --resume

make index-evidence OUT=work
make verify
make release-check GP=/path/to/gp
```

`--resume` uses only evidence in the current output directory. When raw results exist, it first rebuilds `certified_n.txt` from complete success records, then skips those certified integers. A fresh directory starts from zero; interrupted runs can recover from raw logs, while partial output is never certified. For progress checkpoints, `make collect-incremental` reads only new or changed evidence since the previous checkpoint; final auditing still rereads all raw evidence and never substitutes the incremental cache.

## Documentation

- [Reproduction guide](chronicle_reproduction_10m_12m.zh-CN.md)
- [Mathematical reduction and range extension](chronicle_theory_10m_12m.zh-CN.md)
- [Verification and evidence formats](evidence_schema_10m.zh-CN.md)
- [Chinese overview](../../README.md)

## Hardware and resources

The main search uses up to 288 single-threaded GP processes, supplemented by eight GPU workers on the upper tail. Each GP process has a stack limit of approximately 1 GB, and worker counts should match available memory. The current native GPU interface evaluates exactly the same necessary `possiblem` filters, with per-decision GP auditing; every surviving branch still requires the full unconditional Thue path, certified descent, or the independent cubic proof. GPUs are not required for static proof auditing. The historical standalone prototype was not deployed, as recorded in `certificates/README.md`; the current deployment and checks are indexed in `certificates/descent_main_gpu_change.json`. Specific hardware models and device memory capacities are not listed.

See [environment.txt](../../certificates/environment.txt) and [timing.txt](../../certificates/timing.txt).


Eleven high-frequency targeted curves now have complete integral-point certificates: three empty sets and eight finite nonempty sets. The fallback contains 70 experimental tables and 88 table entries, while the production table remains at 18 curves. Complete dual-path comparisons reduced GP time for 2821015 from 192.556 to 24.833 seconds and for 2823715 from 200.540 to 21.726 seconds, ratios of about 7.754 and 9.230. A third comparison for 2819249 gave a ratio of about 1.808. None increases the certified count. `certify_targeted_n.py` rechecks all 54 distinct curve certificates used by this audit and every back-substitution; `validate_targeted_n()` is registered in the project review. For 2830337, K=286443 excludes only one class. K=31827 still has rank bounds 0–2 and the targeted exact fallback timed out, so the targeted run produced only a partial class certificate, not a badness proof. The main search subsequently completed this integer independently in about 274.767 seconds, including exact solution of the final two candidates.

The frozen checkpoint `certificates/prefix_2793070_audit.json` contains 2,840,609 complete certificates and a continuous prefix through 2,793,070, with no conflicts. The known witnesses remain 23 non-cubic good integers and 26 solution rows; the final good-integer list still requires the complete run. Four subsequent boundary integers, 2793071, 2795393, 2799551, and 2799887, have complete fallback proofs in about 199.409, 200.316, 205.517, and 196.655 seconds. They did not invoke the eleven new tables and are not reported as curve speedups. `archive_targeted_complete.py` and `validate_targeted_solver_complete()` enforce this distinction. The overall classification remains incomplete.


The next frozen checkpoint is `certificates/prefix_2805040_audit.json`: 2,849,878 complete certificates and a continuous prefix through 2,805,040, with no conflicts. Its collection took about 471 seconds under the then-current workload. A bounded four-worker queue archived seven complete proofs and skipped nine integers already certified by the main search. Concurrent completions are explicitly marked as not newly certified.

For 2843727, two remaining classes both use the certified empty integral set for K=286443. The targeted proof took 44.431 seconds, while an independent main-search proof took 1007.022 seconds, a single-instance GP-time ratio of about 22.6649. Both routes agree on `base`, `strong`, and the empty solution set. `compare_targeted_baseline.py` binds the two proofs without counting the integer twice. The certifier now handles multiple matching classes sharing one curve and records pre-existing complete proofs even when no baseline was supplied initially.


The latest frozen prefix is `certificates/prefix_2850862_audit.json`: 2,872,131 complete certificates and continuous coverage through 2,850,862, with no conflicts. A second targeted family adds nine certified Mordell curves: four empty integral sets and five finite nonempty sets. It contains 79 experimental curves and 97 table entries, and passed the first 1000 integers and all 26 known non-cubic solution rows. K118803 remains excluded because Sage gives rank bounds 0–2 rather than a complete saturated basis. The production table and long-running snapshots remain unchanged.

The new K4583088 empty integral set excludes the only remaining class for 2882249. Its complete proof finished in about 32.664 seconds with `after=0` and no solutions. Pointwise back-substitution and the full-n certificate are indexed in `certificates/K4583088_2882249_experiment.json`. This is an actual use of the second fallback, not merely a frequency statistic; any incomplete curve or partial class remains outside the badness proof.


The frozen checkpoint has advanced to `certificates/prefix_2872144_audit.json`, with 2,885,749 complete certificates and a continuous prefix through 2,872,144, without conflicts. The K4583088 proof for 2882249 is newly certified rather than a duplicate comparison. No independent baseline is claimed, so its speedup field is null. The 63-certificate audit now covers both targeted families, while incomplete K118803 and the 900-second unresolved output for 2864623 remain outside all badness conclusions.


A third targeted family adds K49923, bringing the fallback to 80 experimental curves and 98 entries. Its complete rank-two integral set is (43,+/-172) and (5719,+/-432494). It is not a universal minimal-class exclusion: the positive offset 432107 produces a formal reconstructed exception at n=432107, recorded explicitly in `certificates/K49923_generic_exception.json`. This formal candidate is not an original-sum witness or a proof that the corresponding branch is reachable.

For 2888783, inherited K798768 and new K49923 exclude the two remaining classes. The independent main-search proof took 302.851 seconds, versus 21.417 seconds with the third fallback, a verified single-instance GP-time ratio of 14.1406826. Both routes agree on counters and the empty solution set, so this is not a new certification. The generalized regression preserves all known witnesses and the older second-version record byte for byte. The current frozen checkpoint is `certificates/prefix_2882110_audit.json`: 2,903,585 complete certificates and a continuous prefix through 2,882,110, with no conflicts.


Two further dual-class comparisons quantify the variation in benefit. For 2898111, two K286443 empty classes reduce complete GP time from 137.992 to 34.328 seconds, a ratio of 4.0198089. For 2901039, two K1202067 empty classes reduce it from 43.275 to 36.168 seconds, only 1.1964997. Both preserve counters and the empty solution set and do not increase certified coverage. Empty integral sets can remove hard branches, but remaining number-field, CRT, and Thue work still determines the total time.


The frozen checkpoint `certificates/prefix_2892862_audit.json` contains 2,914,976 complete certificates and a continuous prefix through 2,892,862, with no conflicts. The third-version attempt for 2892863 reached the 900-second limit and was not certified; an independent high-precision ordinary path is being tested instead. No timeout is treated as evidence of badness.


The fourth targeted family adds eight complete curves, including a rank-three curve with ten integral points. It has 88 experimental curves and 106 entries and preserves all known witnesses. K747003 and K8803107 remain unused because their rank bounds are inconclusive. Inherited K2028 newly certifies 2921087 in about 45.371 seconds; this is not credited to the eight new curves. The latest refresh of `certificates/prefix_2892862_audit.json` contains 2,920,852 complete certificates, but the continuous prefix is still blocked at 2892863. Two ordinary 900-second attempts and an inverse-path attempt did not certify that integer, and `inverted_data(2892863,8)` is empty because the inverse transformation does not shrink the right-hand side.


The difficult integer 2892863 is now certified in about 89.656 seconds with `after=0` and no solutions. K118803 combines exact PARI rank-two bounds with Sage saturation and integral enumeration, while K93141552 has a Sage-certified rank-one empty integral set. `entry_class_checks()` binds both the initial D=8 class and the later D=343 class, including their source hashes; earlier timeouts are not treated as baselines.

The same PARI-plus-Sage method also certifies empty integral sets for K747003 and K8803107, preserving the original inconclusive Sage outputs. The seventh fallback contains 92 experimental curves and 110 entries, with 76 distinct certified curve constants. The frozen checkpoint `certificates/prefix_2923408_audit.json` contains 2,948,105 complete certificates and a continuous prefix through 2,923,408, without conflicts. The overall ten-million classification remains incomplete.


The seventh fallback newly certifies 2946543 in 47.326 seconds using two K1415907 empty classes, and 2946833 in 404.324 seconds using K798768. For 2945683, all 16 integral points of rank-two K3577392 are checked by back-substitution, but the main search had already certified that integer, so it is not counted again. The current frozen prefix is `certificates/prefix_2925102_audit.json`: 2,953,992 complete certificates through 2,925,102, with no conflicts. For 2925103, PARI gives rank one without a generator for the D=8 curve and rank zero for the D=343 curve. Independent Sage certification is still required; no badness conclusion is drawn from the timeout.


The 2925103 dual-path comparison gives a verified 28.1106933-fold single-instance GP-time ratio: 1764.199 seconds with the original complete path versus 62.759 seconds with the ninth fallback. The D=8 class uses the rank-one empty curve K231018144136443; D=343 uses the rank-zero empty curve K181118225002971312, with torsion trivial. The correct constant is K=147(12n)^2=21168n^2, not 1764n^2. The unrelated earlier constant was never used for this integer, and the incorrect targeted task was stopped. Both routes agree on counters and the empty solution set, so this is not a new certification.

Version metadata was corrected to 95 curves and 113 entries, with 79 distinct curve certificates. Sequential class logs are deduplicated by (delta,g,a,b,c) while preserving all source hashes; incorrect count and duplicate-selector files remain only as diagnostics. The current frozen checkpoint is `certificates/prefix_2950736_audit.json`: 2,975,396 complete certificates and a continuous prefix through 2,950,736, with no conflicts.


The frozen checkpoint `certificates/prefix_2975278_audit.json` contains 2,992,691 complete certificates and a continuous prefix through 2,975,278, with no conflicts. Two large curves have PARI rank-zero and trivial-torsion empty-set certificates, corresponding to D=8 for 2966767 and the first delta=26 class for 2965951. The other delta=26 class has rank one, but the 600-second effort search and 300-second Heegner attempt produced no generator, so it cannot be used for exclusion. D=216 remains at rank bounds 0–2 after a 600-second search and is also unused. The main search completed 2965951 independently in about 1054.837 seconds with all seven final candidates solved, so the earlier timeout is not treated as a badness proof.


The frozen checkpoint `certificates/prefix_2979838_audit.json` contains 2,998,314 complete certificates and a continuous prefix through 2,979,838, with no conflicts. The ninth fallback's second queue archived nine complete proofs and skipped seven integers already certified by the main search. The rank-one effort search and Heegner attempt timed out without a generator, while D=216 remains at rank bounds 0–2. Both incomplete curve attempts are explicitly excluded from classification and covered by `validate_incomplete_curve_attempts()`; the independent complete proof for 2965951 remains valid.


### Current collector audit and certified prefix

The current frozen checkpoint is `certificates/prefix_3525296_audit.json`, together with `prefix_3525296_n.txt`: **3,551,195** complete certificates, continuous coverage through **3,525,296**, first unresolved integer 3525297 at that snapshot, and `conflicts=[]`. Its prefix SHA-256 is `3a1ff9db31db64e912e4f7cb621f76b8c8bc988f9d0970d0a96fd23d7e9aad61`, and its collection SHA-256 is `9de7df1b7256f42abd2008286aa71ec950587c602083e768ff8ab53cc08ea819`. There are 23 non-cubic good integers with 26 solution rows; including the 142 independently certified cubic cases and $`n=1`$, there are temporarily **166 known good integers**. The final list still requires complete coverage of all ten million integers.

The hybrid collector passed the stable-prefix comparison, all **3868** alternative-source audits, and the complete PARI regression with its explicit hybrid check. The latest formal collection took **129.040** seconds; no speedup ratio is claimed against a different input snapshot. Both original timeout cases were subsequently certified by the main search, and `big_rank_queue_au_supplement.json` confirms complete proofs for all sixteen integers while preserving the original failures. Its current certificate is `certificates/hybrid_directory_filter_v2.json`, with the original path-only metadata discrepancy preserved and repaired in `hybrid_directory_filter_metadata_repair.json`. The mathematical evidence is unchanged. A sixth new dual path, for 3425281, gives a single-instance GP-time ratio of **1.754247** (1260.830 to 718.730 seconds), without increasing the certified count.

Two independently certified large rank-zero curves give complete GP-time ratios of **3.027870** for 3375119 (1073.589 to 354.569 seconds) and **1.840754** for 3376001 (883.917 to 480.193 seconds). The main search had already certified both integers, so neither is counted twice. These are single-instance comparisons, not a global speed guarantee; see `certificates/big_rank_3375119_hit.json` and `big_rank_3376001_hit.json`. The production table and immutable CPU/GPU snapshots remain unchanged.

The two collection algorithms have now been compared on the completed prefix through 3335248. `certified_n.txt`, `solutions.tsv`, `unresolved_n.txt`, and `search_index.tsv` are byte-for-byte identical. The only JSON difference is `incremental_from_mtime_ns`, which records the preceding checkpoint time rather than a mathematical result. Wall time decreased from **758.706** to **117.897** seconds under concurrent production load, a ratio of **6.435329**. `experiments/review_directory_mtime.py` rechecks this equivalence and the continuous prefix. The optional directory filter is now used for incremental checkpoints, while the final audit still rereads every raw certificate. See `certificates/directory_mtime_filter.json`.

The tenth 16-integer bounded-rank queue produced **7 new certificates, 3 complete comparisons, and 6 already-certified results**, with no unresolved cases. Every full-integer proof and source hash is reviewed in `certificates/big_rank_queue_ag_review.json`; this queue is not a range classification. Production fixed tables and the immutable long-running CPU/GPU snapshots remain unchanged.


A third large rank-zero curve, $`K=3n^2=34408621386723`$ for 3386671, reduces complete GP time from **224.096** to **41.755** seconds, a verified single-instance ratio of **5.366926116632738**. The old and new paths use identical settings except for the large-curve rank screen. Both are complete and have no original solution; this does not increase the certified count. For 3388687, however, the analogous curve has rank bounds 0–2 in both PARI and Sage, so no curve exclusion is claimed. The main search subsequently certified that integer independently.

A separate hybrid collector reads every new source, applies per-file modification-time selection in dense changed directories, and conservatively rereads sparse changed directories. It does not alter the original collector, any proof predicate, or final full auditing. The complete PARI regression passed; a same-checkpoint comparison against the original file filter is the remaining deployment check. Timings from different input snapshots are not divided to manufacture a speedup ratio.


Two further complete dual paths give contrasting outcomes. For 3399631, the certified empty rank-zero curve $`K=34672472808483`$ reduces complete GP time from **732.718** to **76.509** seconds, a single-instance ratio of **9.576886379380204**. For 3403055, $`K=1389693999963`$ rigorously excludes its target class, but the other remaining class still needs exact Thue work; the times are **189.292** versus **187.923** seconds, only **1.007284898602087**. Both were already certified by the main search and are not counted again. `experiments/build_rank0_from_diagnostic.py` now derives class constants directly from the diagnosed raw classes, while `certify_big_rank_hit.py` checks the actual case, rank-zero evidence, exclusion marker, residual classes, and complete whole-integer fallback.

Different collection runs may select different complete proof sources for the same integer. The hybrid audit therefore compares certified sets, solutions, unresolved sets, and conflicts, and independently rechecks every differing representative rather than requiring arbitrary filenames to match. All **3868** alternative source pairs pass completion, log, and per-integer solution checks in `certificates/hybrid_index_alternatives.tsv`. The hybrid-specific full regression is being rerun with an explicit final check marker before deployment.


The already-certified empty curve $`K=111747`$ has been reused for 3436751. Its targeted full-integer proof took **42.950** seconds, versus **706.853** seconds for the independent main-search proof, a single-instance ratio of **16.45757857974389**. The main search had already certified the integer, so this is not counted twice. The class diagnosis, pointwise exclusion, full proof, and baseline are linked in `certificates/K111747_3436751_experiment.json` and `family_3436751_class_check.json`. The production fixed table remains at 18 curves.

`experiments/review_progress.py` checks the new evidence, six large-rank dual paths, the hybrid collector, and the frozen 3432000 prefix. It explicitly does **not** claim a full release review: the final compressed archive index is generated only after the complete search, and the final full audit remains mandatory. The 3432001 timeout is not evidence of badness; independent curve computation and a longer complete fallback remain in progress.


The former boundary integer 3432001 now has a complete certificate, `work/thue_retries/000343/3432001_fullinverted1800.txt`, with `base=601`, `strong=190`, `ne=13352`, `after=1`, and no solution. Its GP time is **1298.516** seconds. The earlier 900-second output was incomplete, and the 300-second independent curve attempt produced no rank, saturated basis, or complete integral-point set; neither was used for classification or as a speedup baseline. The final certificate has `inverted=0`, so `certificates/inverted_3432001.json` explicitly records a complete solver fallback rather than a successful inverse transformation. This is a new certification and allows the next continuous-prefix checkpoint to advance.

The seventeenth queue has **9 new certificates, 2 complete comparisons, and 5 already-certified results**, with no unresolved or class-certificate-required entries. Its eleven archived outputs are not eleven new certifications. See `certificates/big_rank_queue_an_review.json`.


Two more existing curve tables have completed rigorous proofs. For 3452543, the $`K=972`$ two-point table excludes the actual $`\delta=36`$ class. The complete targeted proof took **59.745** seconds versus **1714.852** seconds for the independent main-search proof, a single-instance ratio of **28.702853795296676**. The main search had already certified this integer, so it is not counted twice. For 3465023, the empty $`K=286443`$ curve excludes the actual $`\delta=2`$ class and gives a new complete certificate in **58.602** seconds. No nonexistent baseline ratio is claimed.

`experiments/review_queue_supplement.py` preserves the original two class-certificate-required results and one timeout, then rechecks every requested integer and binds the later complete evidence. `certificates/big_rank_queue_ao_supplement.json` records that all sixteen now have complete certificates without rewriting the original failures or claiming completion of the whole range.


For 3473983, two independent rank-zero curves have been certified for the $`\delta=2`$ and $`\delta=6`$ classes. Their constants are $`K=36205673652867`$ and $`K=325851062875803`$, respectively. The combined path took **20.750** seconds, versus **352.417** seconds for the complete main-search baseline, a single-instance ratio of **16.983951807228916**. The main search had already certified the integer, so neither curve increases the certified count, and their benefits are not added as if they were independent speedups. `build_rank0_from_diagnostic.py --prefix` keeps the second curve's scan separate from the first. See `big_rank_3473983_K36205673652867_hit.json`, `big_rank_3473983_K325851062875803_hit.json`, and the versioned `big_rank_queue_ap_review_v2.json`.

The nineteenth queue has **9 new certificates, 5 complete comparisons, and 2 already-certified results**, with no unresolved or class-certificate-required entries. The frozen prefix remains 3472768 until the next formal collection; subsequent queue output does not rewrite that snapshot.


The frozen prefix has advanced to **3488702**, with **3512110** complete certificates and no conflicts. The latest hybrid collection took **386.864** seconds. The scheduler's `status.json` contains counters, not a per-integer proof bitmap, so it cannot safely bypass proof checks. `experiments/select_gap_candidates.py` instead parallelizes the existing `complete_sources()` calls in ordered batches, and `run_targeted_queue.py` checks every selected integer again before starting a solver. This changes only scheduling I/O, not proof semantics. Serial/parallel ordering tests are included in the full regression; candidate lists are not classifications.


The first real ordered parallel selection batch chose 16 unresolved candidates in **6.978** seconds, recorded in `work/gap_selection_as.json`. This includes the existing per-integer proof and log checks, but not the subsequent solving time. The queue rechecks every candidate before starting a solver, and integers completed meanwhile by the main search are not counted twice. The measurement is specific to this workload; no unsupported speedup ratio is inferred from a different selection process.


For 3498055, the existing six-point table for $`K=13872`$ excludes the actual $`\delta=17`$ class. A different remaining class still requires exact Thue work, so this is not a claim that the entire branch is empty. The complete proof took **219.268** GP seconds, with `after=1` resolved and no solution. No prior complete baseline existed, hence `newly_certified=true` and no speedup ratio is claimed. The class diagnosis, pointwise reconstruction, full-integer proof, and source hashes are linked in `K13872_3498055_experiment.json`, `descent_3498055_family.json`, and `family_3498055_class_check.json`.

The original 900-second attempt for 3488703 was not a certificate, but the main search subsequently completed `3488703_fullcrtlong32.txt`. `review_queue_supplement.py` preserves that distinction and now derives the base-review filename from each supplement's own queue name instead of reusing an older queue's review.


Two recent comparisons illustrate why a valid empty curve is not necessarily a speedup. For 3495553, an independently certified rank-zero curve for $`K=146626689309708`$ changes complete GP time from **377.121** to **373.612** seconds, only **1.009392**-fold. For 3502927, the $`K=286443`$ empty curve is also rigorous, but the targeted path took **526.104** seconds versus **464.838** seconds for the main proof, a ratio of **0.883548**. Both main proofs already existed, so neither is counted as a new certification, and neither is advertised as an acceleration.

`experiments/profile_progress_review.py` wraps the unchanged evidence checks with per-stage timing. Current stage measurements include about 7.050 seconds for hybrid evidence and 50.218 seconds for six large-rank dual paths, but 148.628 and 142.125 seconds for two queue reviews. The earlier 900-second timeout is therefore not attributed to the hybrid collector; the full stage profile is still being completed without skipping checks.


The independent proof for 3498249 now has a genuine inverse-descent comparison. The main path took **1498.523** seconds with `ne=374` and `inverted=0`; the complete inverse-descent path took **1482.044** seconds with `ne=371` and `inverted=2`, including two `INVERTED_DESCENT_OK` branches. Both have `base=53`, `strong=17`, no solution, and the final candidate solved. The single-instance ratio is only **1.011119**, not a claimed significant speedup. The main search had already certified the integer, so it is not counted twice. See `certificates/inverted_3498249.json` and `validate_inverted_3498249()`.

For supplement reviews involving newly certified curves, `review_queue_supplement.py --base-review` explicitly selects the versioned base review. This prevents accidentally reusing or overwriting the original review when independent curve evidence is added later. Original timeouts remain separate from the later complete proofs.


The serial, four-thread, and four-process queue reviews produced byte-identical JSON and SHA-256 hashes. Their results preserve order and all original proof checks. However, the times are **159.851** seconds serial, **155.078** seconds with four threads, and **150.815** seconds with four processes, ratios of only **1.030777** and **1.059913**. The process backend therefore has `adopt_for_progress=false`; the default remains one worker with the thread backend. The experiments are retained in `certificates/review_queue_parallel.json` and `review_queue_process_parallel.json`, and do not modify the mathematical proof path or claim a meaningful acceleration.


### Latest certified prefix and cubic-descent fallbacks

Earlier frozen checkpoints and the subsequent collection of 4,100,185 integers are currently **historical states awaiting revalidation**, not a trusted current prefix. The finite cube-divisor method and its reported speedups have been withdrawn because the implementation confused $`r`$ with $`r^3`$. The primitive example $`(7,17,73,38)`$ demonstrates an invalid exclusion. The correct reconstruction is $`R=r_0^3`$, $`p=\delta+gaR`$, and $`q=cr_0s`$. Four corrected solvers pass 43 cases and 35 integral finite classes. All 639,710 affected collected sources with 822,893 branches and 5,664 alternate review records must pass corrected branch recomputation or obtain an independent complete proof. CPU and GPU searches remain paused until affected old sources are quarantined and the collection is rebuilt. The final ten-million classification and good-integer list are not yet complete. See the cube-root fix notice below and section 121 of `docs/theory.zh-CN.md`.

Seven complete dual-path certificates now demonstrate the targeted Mordell-curve fallback for difficult cubic right-hand sides. For 3750447, 3751247, 3756271, 3768199, 3786303, 3583633, and 3649999, the measured GP-time ratios are **6.438472**, **8.598694**, **6.161271**, **8.808767**, **8.581078**, **9.227903**, and **8.055041**, respectively. The fourth case concerns $`D=343`; the others concern $`D=8`. Each curve has exact rank bounds, a complete saturated basis, and a complete integral-point set. Every whole-integer proof still covers all remaining branches and has `newly_certified=false`, so these additional paths do not increase the certified count. The last two were completed end to end by `experiments/auto_cube_curve_target.py`, with hash-bound scripts and reports. See sections 64–67 of `docs/theory.zh-CN.md`.

The curve-first cases 3813631 and 3813263 required no complete generic baseline. Their complete whole-integer proofs took **63.863** and **265.243 GP seconds**, with `after=0` and `after=1`, respectively, and `newly_certified=false`. No speedup ratio is registered for these unbaselined paths. They validate exact rank two, nonempty complete integral tables, and pointwise back-substitution; see section 69 of `docs/theory.zh-CN.md`. The queue-level new certificates 3833393 and 3844353 took **72.553** and **65.212 GP seconds**, respectively, both with `after=0` and `newly_certified=true`. A separate eight-integer control batch closed entirely through the generic fallback with no curve hit. The original cfr report preserves 3845633 as unresolved, while the main search has since certified it independently. See `work/curve_first_cfr_queue.json` and the combined audit.

A separate high-order local filter for equal positive prime valuations passed 19,112 exhaustive comparisons in each of two variants, with all known witnesses unchanged, but its measured whole-integer time ratios were approximately one. It is not advertised as a speedup. The initial version that omitted the positive-exponent guard was quarantined and was never used for certification. `experiments/regress_cube_family.py` provides the common family regression, while `experiments/review_new_cube_fallbacks.py` performs the combined audit. The automatic fallback accepts only conservative conditions including a complete empty integral set; missing generators and timeouts are not badness proofs. None of these experiments replaces the immutable CPU/GPU production snapshots.


### Cube-root reconstruction fix and evidence revalidation

The finite cube-divisor method described in earlier snapshots has been withdrawn. It used $`q=cRs`$ with $`R=r^3`$, whereas the actual finite-class relation is $`q=crs`$. A primitive counterexample is $`(d,\delta,p,q)=(7,17,73,38)`$, with $`(g,a,b,c,r,s)=(1,7,1,1,2,19)`$. The corrected Mordell reconstruction sets $`R=r_0^3`$, $`p=\delta+gaR`$, and $`q=cr_0s`$. The previous code incorrectly used $`R`$ itself in $`q`$. Four corrected solvers pass 43 cases and 35 integral finite classes, including this example.

The earlier example $`(17,8,144,56)`$ is not primitive because $`\gcd(144,56)=8`$; it is not evidence of a production misclassification. Production impact is being decided only by complete source and branch revalidation, not by the mere presence of defective code.

The audit covers 4,100,185 collected sources and 4,265,538 retry paths. It identified 639,710 collected sources with 822,893 closed descent branches, plus 5,664 alternate-source review records. Every such branch must be recomputed with the corrected solver; failed branches require a new complete proof or a safe independent alternative. Earlier prefix files remain historical snapshots until quarantine and a full collection rebuild finish. CPU and GPU searches are paused during this work. No final ten-million classification or total runtime is claimed here. See section 121 of `docs/theory.zh-CN.md` and section 8.228 of `docs/reproduction.zh-CN.md` for the primary Chinese documentation and exact commands.


### 4000751 closed; 4000065 remains

The two precision-failing branches of 4000751 have been eliminated using complete Mordell integral-point sets. Its complete badness proof took about **127.024 GP seconds**, with the final candidate solved exactly and no solutions. See `work/thue_retries/000400/4000751_fullCuberoot.txt`, `work/cuberoot_4000751_curves_audit.json`, section 122 of `docs/theory.zh-CN.md`, and section 8.229 of `docs/reproduction.zh-CN.md`. The other 64 integers in the finalization plan are also closed, leaving only 4000065 before quarantine, full collection rebuild, and resumption can proceed. This is not a claim that the ten-million search is nearly complete.


### 4000065 closed and the revalidated prefix

The integer **4000065 is bad**. Its last branch has a proof based on all 56 ideals of norm $`941192=98^3`$, 56 exact algebraic-integer representatives, CRT modulo 204 split primes, and primitivity. Only the rational representative 98 survives. Since the maximal order has basis $`[1,x,x^2]`$, every unit multiple of 98 has both coordinates divisible by 98 and cannot produce the required coprime pair. No high-precision Thue enumeration is needed. See section 123 of `docs/theory.zh-CN.md`, section 8.231 of `docs/reproduction.zh-CN.md`, and `certificates/ideal_gcd_split_4000065.json`.

All 639,710 affected integers now have safe proofs. The 5,897 unselected affected files were quarantined with their hashes preserved. The rebuilt main index contains 4,110,023 certified integers, 23 non-cube good integers, 26 witness rows, and no conflicts; the **trusted continuous prefix is 4,080,046**. This is not full ten-million coverage. CPU search continues from 4,080,047 while GPU workers process disjoint ranges above 9,000,000. The combined evidence report must still be audited before a new global claim is made.

For `9375000..9375007`, the updated GPU solver with 32 CRT groups completed all eight integers in about **479.006 seconds**. The older path completed four and left four unresolved after about **1440.287 seconds**. These batches have different completeness, so their wall-time ratio is not a general solver speedup. The new rational-nonunit representative filter did not trigger in the 100-integer comparison and has no measured speedup there; see sections 186–188 of `docs/performance.zh-CN.md` for the evidence and limitations.


### A second ideal/CRT example: 9750063

The integer **9750063 is also bad**. Its `$`D=8`$` branch has two norm-eight ideals, both principal, with two exact representatives. CRT modulo 216 split primes leaves only the rational representative 2. Since the maximal-order basis is $`[1,x,x^2]`$, every resulting coordinate pair has common factor 2 and cannot be primitive. The remaining 15 required branches also completed with no solutions. The full certificate is `certificates/ideal_gcd_split_9750063.json`; the case-bound replay is `work/ideal_gcd_9750063_D8_replay.txt`. This is an exact branch proof, not a high-precision Thue enumeration or a claim that every cubic branch is this easy.


### Current combined-evidence snapshot

The checked `work/global_evidence.json` snapshot currently reports **4,179,145 certified integers**, a **4,130,406 continuous prefix**, 23 non-cube good integers, and 26 witness rows. The first uncertified integer in that snapshot is 4,130,407, so this is not full ten-million coverage. Six old sources without companion `.log` files were explicitly recorded and revalidated; one already had another valid proof, giving five net additional integers. Newly completed certificates, including 9750063, still require the next collection rather than being manually added to this snapshot.


### 4152721 and the first incremental index

The integer **4152721 is bad**. Two ideal/CRT primitivity branches plus 110 complete remaining branches cover all 112 required cases, with no solutions. Only rational representatives 2 and 11 survive for `$`D=8`$` and `$`D=1331`$`, respectively; `$`D=10648`$` also has an independent ideal/CRT proof leaving only 22. See `certificates/ideal_gcd_split_4152721.json` and section 8.234 of `docs/reproduction.zh-CN.md`.

The first incremental evidence merge contains **4,215,285 certified integers** and a **4,162,032 continuous prefix**, with 4,162,033 as its first unresolved integer. That integer has since been proved complete by an 8 GB stack fallback, and another incremental collection is underway. Full project regression and `make smoke` have passed. The final good-integer list still requires complete range coverage and a full evidence audit.


### Faster evidence checkpoints and a negative modular-filter result

With the reviewed legacy `work` directory frozen and all new search directories still checked file by file, the incremental evidence merge took about **96.929 seconds**, down from about 1431.773 seconds with parallel metadata reads. It now reports **4,224,711 certified integers** and a **4,190,446 continuous prefix**. This is an I/O improvement, not a solver speedup or a relaxation of proof requirements.

A separate test of the original equation modulo 2 through 256 eliminated **zero** non-cubic integers among the first 10,000 integers. The global modular prefilter therefore gives no certification or performance benefit and is not used in production. For odd `$`n`$`, choosing `$`X=2k+n-1=8m`$` gives an explicit congruence solution `$`S(n,k)\equiv0\pmod m`$`, explaining a fundamental limitation of this approach; see section 126 of `docs/theory.zh-CN.md`.


### Independent eight-million search and frozen-index snapshot

Eight additional CPU workers are searching `8000000..8999999`, disjoint from the main range and the GPU ranges. Their raw proofs are stored in `work/forward_cuberoot_mid` and appended to the unified evidence index after independent checks; see section 8.236 of `docs/reproduction.zh-CN.md`.

The checked snapshot contains **4,224,711 certified integers**, a **4,190,446 continuous prefix**, 23 non-cube good integers, and 26 witnesses. Freezing the reviewed, no-longer-written legacy directory reduced an incremental merge to about **96.929 seconds**. This only avoids redundant index I/O; all new proofs still receive full checks. The original-equation modular filter eliminated no non-cubic integer modulo 2 through 256 and is not used as an acceleration path.


### Eight-million proof count and the latest prefix

Direct inspection of `work/forward_cuberoot_mid/thue_retries` confirms **79 fully certified integers** in the eight-million range. The initial `status.json` has not reached its update point and should not be misread as zero progress.

The combined snapshot now contains **4,232,949 certified integers** and a **4,202,352 continuous prefix**, with 4,202,353 as its first unresolved integer. There remain 23 non-cube good integers and 26 witnesses. Adding this source directory took about **115.259 seconds** for the incremental merge. Every new raw proof still receives full log, completion-marker, and witness validation; freezing applies only to the unchanged historical directory.


### 4202353 and the current snapshot

The integer **4202353 is bad**, proved by the complete inverted-descent path with `base=647,strong=429,ne=43854,after=0,inverted=2,time=206501` and no solutions. Its output is `work/forward_cuberoot/thue_retries/000420/4202353_fullInvertedCuberoot.txt`, with `certificates/inverted_4202353.json` as the audit. All required branches remain covered, so earlier empty outputs and timeout limits are not valid acceleration baselines.

The current snapshot contains **4,242,328 certified integers** and a **4,203,392 continuous prefix**, with 4,203,393 as its first unresolved integer. There remain 23 non-cube good integers and 26 witnesses. At least 94 integers in the eight-million range already have complete proofs. For 9000335, ideal/CRT, branch-queue, and inverted-descent fallbacks are being tested; its difficult `$`D=8`$` branch is not prematurely classified.


### 9000335 and the latest prefix

The integer **9000335 is bad**, proved by 61 complete Thue branches plus one ideal/CRT primitivity branch. Both norm-eight ideals are principal, and CRT modulo 220 split primes leaves only representative 2. Therefore both coordinates must be even and cannot be coprime. See `certificates/ideal_gcd_split_9000335.json` and section 8.238 of `docs/reproduction.zh-CN.md`.

The current snapshot contains **4,248,293 certified integers** and a **4,212,108 continuous prefix**, with 4,212,109 as its first unresolved integer. There remain 23 non-cube good integers and 26 witnesses. That next integer has two `INVERTED_DESCENT_OK` branches and is being tested with the full inverted-descent solver. The eight-million worker now has 176 complete certificates.


### 4212109 and the next difficult branch

The integer **4212109 is bad**, proved by the full inverted-descent solver, and 4218001 has also completed through the ordinary long path. The latest snapshot contains **4,251,775 certified integers** and a **4,218,898 continuous prefix**, with 4,218,899 as its first unresolved integer. There remain 23 non-cube good integers and 26 witnesses. The eight-million worker now has 264 complete certificates.

For 4218899, the difficult branch is `$`D=343=7^3`$`, with a stack overflow and a curve-computation error. A complete ideal/CRT primitivity proof and an independent branch queue are running. Error logs alone are not a badness certificate; every required branch must still be closed.


### 4218899 completed with the high-stack solver

The integer **4218899 is bad**. Its complete high-stack proof has `base=39,strong=22,ne=163,after=0,inverted=0,time=332426` and no solutions. The output is `work/forward_cuberoot/thue_retries/000421/4218899_fullCuberoot.txt`, with `certificates/cuberoot_4218899.json` as the audit. The other 21 required branches also completed with no solutions.

The `inverted=0` field matters: allowing the inverted fallback did not mean this case was completed by an inverted branch. It was a complete high-stack proof, with an independent branch queue as additional verification. The ideal/CRT experiment remains optional and is not required for this classification.


### Canonical ideal representatives, bounded inversion, and 4286127

The experimental solver `experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g.gp` combines two conservative changes. With `IDEALREPS=1` and $`D\le\mathrm{IDEALREPSMAX}`$, it expands factored norm representatives, enumerates all target-norm ideals with `ideallist(nf,-D,4)`, checks principality, generator norms, and equality of HNF ideals, and only then replaces a representative by a generator of the same principal ideal. Rational non-unit representatives may be removed by the coprimality argument only when the integral basis is exactly $`[1,x,x^2]`$. A special integral basis retains the complete Thue solve; no naive coordinate-divisibility claim is made.

With `INVERTEDTHUELIMIT>0`, one `alarm` covers both the inverted-field initialization and the inverted Thue call. A returned `t_ERROR` is checked explicitly: the tentative inverse result is discarded and the complete ordinary fallback runs. The cache stores a field and its initialized result as one committed pair, so an interrupted initialization cannot leave a half-written entry. Neither a timeout nor an error is accepted as a badness proof.

For `4286127`, the old attempt remained unresolved after 1800.099 seconds. The new path canonicalized `$`D=8`$`, removed rational representative 2, and used the ordinary complete fallback after two approximately five-second inverse attempts. It finished with `base=235,strong=117,ne=1116,after=0,inverted=2,time=156749`, no solutions, and therefore proved the integer bad. See `certificates/inverse_alarm_v4_4286127.json` and `work/forward_cuberoot/thue_retries/000428/4286127_fullCuberoot.txt`. For `4267567`, the no-inversion proof took about 87.058 GP seconds and the new bounded path about 105.053 seconds; no ideal-canonicalization marker occurred, so this gain is not attributed to the ideal method. The special-basis `$`D=27`$` experiment for `9000503` remains incomplete and cannot be simplified by claiming a coordinate factor of 3.

The exact reproduction command is:

```bash
INVERTEDTHUELIMIT=5 IDEALREPS=1 IDEALREPSMAX=1000 PRIMITIVETRACE=1 \
python3 -u experiments/run_cuberoot_reproof.py 4267567 4286127 \
  --workers 2 --timeout 1800 \
  --solver experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g.gp \
  --allow-inverted \
  --out work/inverse_alarm_v4_reproof \
  --archive-root work/inverse_alarm_v4_archive/thue_retries \
  --report work/inverse_alarm_v4_4267567_4286127.json
```

The driver reuses an already complete output instead of recomputing it; timings must be read from the original GP proof. The new and old solvers agree on all complete outputs and all 10 witnesses for $`2\le n\le200`$, recorded in `work/inverse_alarm_v4_regression_2_200.txt`. The independent `$`D=8`$` branch experiment is indexed by `certificates/ideal_reps_v1_4220273_D8.json` and is not a whole-integer certificate. The checked snapshot contains **4,327,706 certified integers**, a **4,297,104 continuous prefix**, 23 non-cube good integers, and 26 witnesses, with no conflicts. Full ten-million coverage is not complete.


### 4297105 and 4348376: complete ordinary fallbacks

An inverted attempt for `4297105` printed `SEARCH_OK` but contained two `CUBE_DESCENT_DEFER` records, so the driver correctly refused to archive it. A subsequent long run with `NOINVERT=1` retained every ordinary branch and finished with `base=1372,strong=537,ne=16128,after=5,inverted=0,time=2454688`. It had no solutions and no deferred descent, proving the integer bad. See `work/forward_cuberoot/thue_retries/000429/4297105_fullCuberoot.txt` and `certificates/noinvert_long_4297105.json`. The rejected attempt remains explicitly marked `UNRESOLVED_NOT_A_CERTIFICATE` in `work/long_inverse_alarm_v4_4297105.json`.

For `4348376`, ordinary and inverted descent limits were exceeded and one branch raised `e_PREC`. The new experimental solver `experiments/thue_crt_inverted_descent_no_cube_descent_cuberoot_8g.gp` provides `NOCUBEDESCENT`: when enabled it skips only the optional descent optimization and still performs the complete ordinary Thue solve; when disabled it preserves the previous behavior. With 4096-bit precision, `NOINVERT=1`, and `NOCUBEDESCENT=1`, the proof finished with `base=511,strong=187,ne=6580,after=8,inverted=0,time=289674`, no solutions, and no errors. Thus `4348376` is bad. See `work/forward_cuberoot/thue_retries/000434/4348376_fullCuberoot.txt` and `certificates/no_cube_descent_4348376.json`. The complete regression for $`2\le n\le200`$ agrees with all 10 witnesses from the old solver, recorded in `work/no_cube_descent_regression_2_200.txt`.

Reproduce them with:

```bash
IDEALREPS=1 IDEALREPSMAX=1000 PRIMITIVETRACE=1 \
python3 -u experiments/run_cuberoot_reproof.py 4297105 \
  --workers 1 --timeout 7200 \
  --solver experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g.gp \
  --out work/long_noinvert_cuberoot_reproof \
  --archive-root work/forward_cuberoot/thue_retries \
  --report work/long_noinvert_v4_4297105.json

NOCUBEDESCENT=1 IDEALREPS=1 IDEALREPSMAX=1000 PRIMITIVETRACE=1 \
python3 -u experiments/run_cuberoot_reproof.py 4348376 \
  --workers 1 --timeout 1800 \
  --solver experiments/thue_crt_inverted_descent_no_cube_descent_cuberoot_8g.gp \
  --precision 4096 --out work/no_cube_descent_reproof \
  --archive-root work/forward_cuberoot/thue_retries \
  --report work/no_cube_descent_4348376.json
```

The checked snapshot contains **4,376,562 certified integers**, a **4,352,068 continuous prefix**, 23 non-cube good integers, and 26 witnesses, with no conflicts. All 10 integers in the twenty-third batch are also complete. Full ten-million coverage remains unfinished.


### New complete fallbacks and continuous reproof scheduling

The fourth-version outputs for `4422655` and `4429160` each contained one `CUBE_DESCENT_DEFER`, so neither was archived as a certificate. Independent 4096-bit runs with `NOCUBEDESCENT=1` and no inversion completed in about 1172 and 1785 seconds respectively, with empty solution sets. See `work/no_cube_descent_4422655.json` and `work/no_cube_descent_4429160.json`.

For `4451327`, the 1800-second limit produced `UNRESOLVED_NOT_A_CERTIFICATE`, not a badness conclusion. A separate high-precision, no-descent, no-inversion run completed in about 772 seconds with `base=403,strong=201,ne=2012,after=5,inverted=0,time=770201`, no solutions, and no deferred markers. Its report is `work/no_cube_descent_4451327.json`.

`experiments/run_frontier_reproof_scheduler.py` now keeps at most 24 individually verified proofs active and automatically replaces each completed job. A lock prevents duplicate schedulers. The scheduler reuses the existing `reprove` acceptance function and merges the four established evidence roots in their fixed order. It does not relax branch coverage, log validation, solution recomputation, or deferred-marker rejection. Its report is `work/frontier_continuous_reproof.json`; unresolved entries require a separate complete fallback and are never counted as bad integers.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/run_frontier_reproof_scheduler.py \
  --workers 24 --timeout 3600 --dry-run

PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/run_frontier_reproof_scheduler.py \
  --workers 24 --timeout 3600 \
  > work/frontier_continuous_reproof_driver.log 2>&1
```

The continuously updated range snapshot remains `work/global_evidence.json`. The scheduler report is not a whole-range certificate. Exact fallback commands and acceptance rules are documented in section 8.240 of `docs/reproduction.zh-CN.md`.

### Complete proofs for 4630499 and 4636673; limits of the split fallback

The first fourth-version attempt on `4630499` reached its 3600-second limit and was not a badness proof. A complete 4096-bit run with `NOCUBEDESCENT=1` and `NOINVERT=1` finished in about 3508.758 seconds with `base=635,strong=203,ne=16205,after=7,inverted=0,time=3450766` and no solutions. The earlier output for `4636673` contained a deferred-descent marker. Its independent complete reproof finished in about 1639.840 seconds with `base=679,strong=302,ne=36637,after=5,inverted=0,time=1612303`, also with no solutions. Both archived proofs and their logs passed byte-level hash review; see `work/no_cube_descent_4630499_4636673.json` and `work/forward_cuberoot/thue_retries/000463/`.

A separate balanced-solver experiment divided the work for `4630499` among 16 workers. Its exhaustive coverage scan independently found the same `203` exact branches and identical `base/strong/ne/after` totals. Twenty-five completed groups, covering 195 branches, passed individual validation with empty solution sets. However, the remaining group containing `$D=27,125,343,1107,1763,3375,8127,9261`$ reached its 1800-second limit. Consequently no split whole-integer certificate was produced, no speedup is claimed, and the incomplete queue is retained as such. The classification uses only the complete no-descent proof above. The subsequent continuous-prefix snapshot reached **4,649,022**; full ten-million coverage remains unfinished. Reproduction details are in section 8.241 of `docs/reproduction.zh-CN.md`.

### Leading single branches complete the 276-branch proof for 4649023

`experiments/run_balanced_branch_queue.py` now accepts `--leading-singles`: the specified number of leading branches run independently, while later branches retain grouped number-field reuse. Its default is zero, preserving the old behavior. For `4649023`, 16 workers processed the first eight branches separately and grouped the remaining branches eight at a time. The complete pipeline took about 1235.54 seconds. Its 42 proof files cover **276** distinct `$D$` branches and combine to `base=313,strong=276,ne=17848,after=7,time=11927849`, with no solutions. All seven final candidates were solved exactly; this count must not be confused with the inverted path's `after=0` accounting. See `certificates/balanced_split_4649023.json` and `work/balanced_split_4649023_archive.json`. After archival, the continuous prefix reached **4,673,806**.

The new regression preserves the true witness `$S(4,11)=20^3$` in leading-single mode. A separate experiment disabled only the optional descent while retaining inverted Thue. It preserved all known solutions for `n=3,4,20`, but its `$D=8$` branch for `4649023` did not finish within the 1200-second limit. No speedup is claimed for that experiment, and its unresolved output is not a certificate. See section 8.242 of `docs/reproduction.zh-CN.md` for the commands and acceptance boundaries.

### Selective inverted descent and a new proof for 4680577

The experimental solver `experiments/thue_crt_selective_inverse_descent_cuberoot_8g.gp` adds `NOINVERTEDCUBEDESCENT`. It disables only the optional descent inside the inverted branch, preserving the main descent, inverted Thue, and complete ordinary fallback. All known witnesses for `n=3,4,20` passed. On `4649023`, this selective path produced an independent complete proof in about **458.404 seconds**, with `base=313,strong=276,ne=17519,after=0,inverted=0,time=454660`, no solutions, and no deferred markers; see `work/selective_inverse_descent_4649023.json`. This is a second proof for an already certified integer, not an additional certified integer or a production scheduler replacement.

The earlier output for `4680577` contained an inverted-descent deferral. A single-worker complete no-descent, no-inversion reproof finished in about **1527.931 seconds** with `base=1429,strong=666,ne=20785,after=3,inverted=0,time=1518832` and no solutions; see `work/no_cube_descent_4680577.json`. Its archival advanced the continuous prefix to **4,691,236**, after which the regular queue continued further.

Two ordinary `$D=27$` comparisons used `IDEALREPS=1` and `IDEALREPS=0`. Disabling ideal canonicalization shortened preprocessing, but neither run completed within 1200 seconds. Neither output is a certificate, and no speedup is claimed from disabling this option; the completed balanced branch remains the valid comparison. See section 8.243 of `docs/reproduction.zh-CN.md`.

### Automatic screening of inverted-descent deferrals

The earlier complete output for `4700751` finished in about 75 seconds but was rejected because of an inverted-descent deferral. A selective reproof completed in about **215.038 seconds** with `base=675,strong=120,ne=503,after=0,inverted=0,time=203371`, no solutions, and archival into the main evidence root; see `work/selective_inverse_descent_4700751.json`.

`experiments/run_selective_descent_scheduler.py` now automates this narrow fallback with at most two workers. Candidates must have a complete original output, a clean log, unique completion markers, verified witnesses, and no deferral named by the original integer itself. Main-descent deferrals, plain timeouts, errors, and active jobs are not automatically accepted or retried. Every new proof still goes through the same strict `reprove` acceptance and the original unified collector. The scheduler report is not a range certificate, and an empty candidate list adds no proofs. See section 8.244 of `docs/reproduction.zh-CN.md` for the commands and filtering boundaries.

The first live automatic takeover has also completed. The scheduler selected `4745519` and produced a complete proof in about **171.307 seconds**, with `base=135,strong=62,ne=263,after=3,inverted=0,time=170108`, no solutions, and no deferred markers. `reprove` returned `COMPLETE_CUBEROOT_PROOF`, the collector's single-file check returned `True`, and the proof entered the main evidence root. See `work/selective_descent_scheduler.log` and `work/selective_descent_scheduler.json`. This end-to-end success does not relax acceptance for subsequent integers or make the scheduler report a range certificate.

### The precision obstruction in 4745521 and a complete 146-branch proof

The `$D=474552$` branch of `4745521` raised `e_PREC` in both ordinary and balanced 8192-digit runs. Both reports remained `UNRESOLVED_NOT_A_CERTIFICATE`, not badness proofs. A targeted balanced-Thue run with 32768 significant digits completed this branch in about 917 seconds with `PARTIAL_OK base=1,strong=1,ne=80,after=1,time=903012` and no solutions. The other 145 branches all completed using 16 grouped workers at 8192 digits. The 20 resulting proof files cover all 146 required branches and combine to `base=345,strong=146,ne=3210,after=7,time=2109006`, with an empty solution set. The split certifier and independent hash review passed; see `certificates/balanced_split_4745521.json` and `work/balanced_split_4745521_archive.json`. The collector's single-file check returned `True`. The targeted high-precision branch alone was never treated as a whole-integer proof. See section 8.245 of `docs/reproduction.zh-CN.md` for the exact commands and acceptance boundaries.

### Generational checkpoints and full multiprocess evidence review

A 300-second collector timeout once exposed a commit race: a new index had replaced the old file while its report still held the previous hash. The hash assertion correctly rejected that inconsistent state, but the frontier queue stopped receiving new unresolved samples. The raw proofs and the main CPU/GPU searches were not lost. The supplementary collector now writes uniquely named index and witness generations, computes both SHA-256 digests, and only then atomically replaces the report. A checkpoint lock serializes writers. A failed or timed-out new generation is never referenced by the committed report. `validate_checkpoint()` rereads the committed index, checks sorted unique integers, intervals and prefix counts, source existence, both hashes, and the original cube-sum witnesses. Full source review uses worker processes rather than relying on Python threads for text parsing; incremental directory scanning remains threaded. The scheduler's configurable `--collect-timeout` now defaults to 1800 seconds, without skipping any source validation.

The review also established the precise meaning of `CUBE_DESCENT_DEFER`: it is only an incomplete **optional descent filter**, not a failure of the subsequent unconditional Thue fallback. In the real first-1000 regression, the output for `n=728` contains such a marker in a transformed branch, but both final candidates (`after=2`) were solved exactly. The generic collector therefore continues to validate the complete fallback output, while still rejecting unresolved searches, errors, invalid witnesses, and missing or duplicate completion markers. The independent `reprove()` driver remains conservative and produces a separate proof without deferral markers. An initial overbroad rejection experiment was rejected by the real regression and was never used for classification. See section 8.246 of `docs/reproduction.zh-CN.md` for the exact rebuild, validation, atomic adoption, and scheduler-restart commands. The old scheduler report is preserved as `work/frontier_continuous_reproof_pre_atomic_fix.json`; the adoption record does not constitute a ten-million range certificate. The corrected full `make smoke` passed with approximately **1011.652 seconds** of internal regression time, and the documentation check passed; this is not the elapsed time of the full search.

The validated checkpoint was atomically adopted in about **55.085 seconds**. At adoption it contained **4,884,108 certified integers**, a continuous prefix of **4,824,590**, 23 non-cube good integers, 26 witnesses, and no conflicts. Binary 8,388,608-byte buffered line parsing and prefix recomputation over all 4,884,108 index rows took about **3.606 seconds**. Repeated adoption checks omit only redundant source-file metadata lookups after the complete raw-source review and the first existence check; index hashes, every row, intervals, counts, and witnesses are still verified. Standalone checkpoint validation retains source-existence checks by default, and every newly accepted incremental source is read and hashed. The 24-worker frontier scheduler has resumed; later coverage must be read from newly committed reports rather than added by hand.

Incremental collection no longer rereads unchanged alternative files for integers that already have a certificate. This skip applies only when both the filename and shard directory unambiguously identify that integer. New integers, changed files or logs, and ambiguous filenames still undergo complete validation. In one real shard, all 1,218 repeatedly inspected alternatives were safely skipped; a subsequent production increment inspected 1,874 sources instead of the earlier six-figure range. These are different snapshots, not a fixed speedup claim. Regression coverage checks all three boundaries: unchanged alternatives are skipped, new integers are never omitted, and changed alternatives are reread. Proof coverage, witness recomputation, and conflict checks are unchanged. The final full `make smoke`, including these tests, passed with approximately **1063.298 seconds** of internal regression time; device-redaction and documentation checks also passed. After the continuous prefix reached **4,900,170**, the `$D=1225043=107^3$` branch of `4900171` raised `e_PREC`, and the 4096-digit balanced fallback produced no complete output. Neither was treated as badness. The remaining descent class corresponds to `$Y^2=X^3-4945968$`. PARI certified exact rank 1; Sage verified saturation index 1 and enumerated the complete integral set, consisting only of `$ (228,\pm2628)$`, in about 0.577 seconds. Both points give a nonpositive offset during back-substitution, so the only difficult class is rigorously excluded. The independent whole-integer proof finished in about **55.813 seconds** with `base=311,strong=74,ne=61,after=0` and no solutions, proving that `4900171` is bad. The continuous prefix subsequently reached **4,913,790**. See section 8.247 of `docs/reproduction.zh-CN.md` for certificates and reproduction commands; this targeted result is not a global speedup claim.

The original path for `4920751` ended with two `e_PREC` errors after about 1780 seconds and was not a badness proof. Five complete Mordell-curve tables eliminated those difficult classes and produced a whole-integer proof in about **998.783 seconds**, with `base=1482,strong=552,ne=12108,after=5` and no solutions; all five remaining candidates were solved exactly. Nine tables reduced this to one candidate, leaving `$ \delta=54$` to Thue. Adding `$K=421480827$`, a rank-2 curve with saturation index 1 and a proven empty integral set, eliminated that class as well. The ten-table proof has `ne=12076,after=0`, no solutions, and finished in about **54.626 seconds**. Under the same strict acceptance, its driver-time and GP-time ratios to the five-table proof are approximately **18.284×** and **18.276×**, respectively. All three complete proofs are preserved; the primary certificate is unchanged and the comparisons are not double-counted. See `certificates/curve_4920751_comparison.json` and section 8.248 of `docs/reproduction.zh-CN.md`.

The new read-only component `experiments/mordell_fallback_common.py` generalizes this workflow. It extracts descent classes and rank data from an unresolved output, independently recomputes the curve parameters according to the parity of `$ \delta$`, validates complete curve certificates and their hashes, and checks every integral point through back-substitution. It recovered all ten classes and exclusions for `4920751`, including `$ \delta=54$`. A missing certificate can never be reported as an excluded class. The component does not classify an integer by itself and does not modify the production solver. See `work/mordell_fallback_4920751_analysis.json` and section 8.249 of `docs/reproduction.zh-CN.md`.

For `4961153`, the analyzer identified the `$ \delta=7,28$` classes. `$K=12533808$` has a proven empty integral set, while `$K=28201068$` has only `$ (1533,\pm59787)$`; both classes are excluded by back-substitution. The two-table whole-integer proof finished in about **120.828 seconds** with `ne=4019,after=0` and no solutions, compared with **2524.723 seconds** and `after=1` for the original complete proof. The driver-time and GP-time ratios are approximately **20.895×** and **21.236×**, respectively. The `$D=343$` and `$D=21952$` branches no longer invoke Thue. The original certificate is unchanged and the additional proof is not double-counted. See `certificates/curve_4961153_comparison.json` and section 8.250 of `docs/reproduction.zh-CN.md`. A separate regression guard rejects insufficient rank evidence: exact rank 2 with only one independent generator, uncertain rank bounds, or a missing generator cannot produce a curve-exclusion certificate. Generator-search timeouts are not proofs either; see section 8.251.

For `5002255`, `$K=85258683$` has exact rank 1, trivial torsion, saturation index 1, and a proven empty integral set, eliminating its only difficult class. The empty-table proof finished in about **68.644 seconds** with `ne=5190,after=0` and no solutions, versus **736.646 seconds** and `after=1` for the original complete proof. The driver-time and GP-time ratios are approximately **10.731×** and **10.698×**, and the `$D=8$` branch no longer invokes Thue. The original certificate is unchanged and the additional proof is not double-counted. See `certificates/curve_5002255_comparison.json` and section 8.252 of `docs/reproduction.zh-CN.md`. Per-integer certificate aliases prevent collisions with historical use of `$K=85258683$`; the historical JSON and Sage files were restored byte-for-byte and independently revalidated, as documented in section 8.253.

For `5026321`, four complete Mordell curves cover five descent classes, with exact ranks and independent generators; every class is excluded by back-substitution. The selective path preserves the main descent and complete fallbacks but disables optional inverted descent. It completed in about **131.789 seconds** with `ne=31090,after=0`, no solutions, and no deferred-descent markers. The earlier output containing such markers is not used as a speedup baseline. The proof was atomically archived and accepted, advancing the continuous prefix to **5,032,382**. See section 8.254 of `docs/reproduction.zh-CN.md`.

For `5044465`, both difficult classes have exact rank 2 and complete independent generators. `$K=2061723$` has a proven empty integral set; `$K=296888112$` has only two integral points, whose coordinates fail the required divisibility. Both classes are excluded. The two-table proof finished in about **67.064 seconds** with `ne=6915,after=0` and no solutions, compared with **1004.682 seconds** and `after=2` for the original complete proof. The driver-time and GP-time ratios are approximately **14.981×** and **14.893×**. The original certificate is unchanged and the additional proof is not double-counted. See `certificates/curve_5044465_comparison.json` and section 8.255 of `docs/reproduction.zh-CN.md`.

For `5054769`, `$K=3032003043$` has exact rank 1, trivial torsion, saturation index 1, and a proven empty integral set, eliminating its only difficult class. The empty-table proof finished in about **35.070 seconds** with `ne=1536,after=0` and no solutions, versus **464.276 seconds** and `after=1` for the original complete proof; the original `$D=8$` branch alone took about 418 seconds. The driver-time and GP-time ratios are approximately **13.243×** and **13.262×**, and `$D=8$` no longer invokes Thue. The original certificate is unchanged and the additional proof is not double-counted. See `certificates/curve_5054769_comparison.json` and section 8.256 of `docs/reproduction.zh-CN.md`.

### Continuous Mordell proofs directly from new raw frontier outputs

Six further complete proofs establish that `5300047`, `5301287`, `5301395`, `5301761`, `5301883`, and `5302313` are bad. Five use complete Mordell tables for every unresolved descent class. For `5300047`, five verified tables cover five of six classes; `$K=437271987$` has only rank bounds `$[0,2]$`, so that class retains the unconditional Thue fallback. A partial curve table is therefore not mistaken for a whole-integer proof. All six final outputs passed strict whole-number revalidation and have empty solution sets. Their exact curve data, timings, hashes, and reproduction records are in section 8.281 of `docs/reproduction.zh-CN.md`.

The older continuous Mordell scheduler considered only the separate difficult-reproof history, missing newly written raw `_fulldescent.txt` files. The independent `experiments/run_mordell_raw_continuous.py` scans up to 10,000 integers after the certified prefix, extracts actual unresolved classes, and runs two distinct integers concurrently. It excludes active, certified, pending, locally completed, and unchanged deferred numbers. Before constructing another curve solver, it revalidates both an existing primary `_fullCuberoot.txt` and a complete original `_fulldescent.txt` with the same `retry_actions()` used for atomic adoption. This prevents a newly appearing inverse source with different unresolved classes from causing a duplicate local failure while the global checkpoint is catching up. In the audited snapshot, 15 of 131 completed curve jobs already had valid original full-descent proofs; the other 116 were genuinely incomplete. This is a duplicate-work measurement, not a global speedup ratio. Missing exact ranks or curve certificates remain unresolved and never imply badness. Every derived solver must preserve all four known witnesses, and every final proof still undergoes strict `reprove()` acceptance and independent checkpoint validation.

The curve-input layer now also handles unresolved classes recorded only in a primary `_fullCuberoot.txt`. The shared `direct_source_paths()` and `direct_source()` helpers in `experiments/run_mordell_frontier.py` select the first source containing classes for the requested integer, in this order: inverse `_cuberoot.txt`, primary `_fullCuberoot.txt`, and original `_fulldescent.txt`. Both continuous curve schedulers use this selection, and their deferred-source signatures include all three paths and modification times. Existing source priority is unchanged. A class-bearing source is still checked first for an already complete whole-number proof; selecting a source is not an exclusion certificate. Exact ranks, saturated generators, complete integral-point enumeration, back-substitution, and the unconditional final fallback remain mandatory.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/run_mordell_raw_continuous.py \
  --once --dry-run --workers 2 --window 10000 \
  --report work/mordell_raw_continuous_dry_run.json

PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/run_mordell_raw_continuous.py \
  --workers 2 --timeout 1200 --poll 30 --window 10000 --resume \
  --report work/mordell_raw_continuous.json \
  >> work/mordell_raw_continuous_driver.log 2>&1
```

The scheduler report is not a range certificate. The regression additions check discovery outside the old history, all exclusion boundaries, explicit solver settings, primary and complete full-descent proof reuse, and the six new proofs. The final full `make smoke` passed with approximately **1038.562 seconds** of internal regression time; see `work/raw_mordell_fulldescent_reuse_full_regression.log` and sections 8.282 and 8.284 of the Chinese reproduction guide. Limited Heegner and higher-effort rank searches did not recover generators for the tested rank-one curves, so they produced no new curve certificates and were not used for classification; exact logs and boundaries are recorded in section 8.283. The three-Selmer method requires Magma, which is unavailable locally, and supplied no rank conclusion. Ten-million coverage remains unfinished until the unified checkpoint itself reports complete coverage with no conflicts.

### Fast checkpointing of complete original per-number proofs

The new independent `experiments/collect_raw_complete_checkpoint.py` scans the shard directories up to 10,000 integers after the certified prefix. It considers every `.txt` file whose numeric filename prefix identifies an integer in that window, including `_fulldescent16`, `_fulldescent`, and the other complete fallback suffixes. It uses `retry_actions()` for candidate discovery and then the established `merge_candidates()` path for another complete source inspection, witness recomputation, hash validation, checkpoint locking, atomic generational commit, and post-commit validation. It does not infer badness from `after>0`, incomplete optional descent, a timeout, or a missing completion marker.

The first pilot read 286 candidates: 157 had already been admitted by the concurrent regular collector and were skipped, while **129** were newly certified with no rejected candidate. The new script's first end-to-end pass then admitted **149** additional integers, again with no rejection and a consistent checkpoint. A subsequent `_fulldescent16` backlog batch read 3765 candidates, skipped 2365 already admitted by concurrent collection, and newly certified **1400** with no rejected candidate; see `work/raw_complete16_checkpoint_pilot.log`. These are measured queue-backlog reductions, not a global speedup ratio or a final list of good integers.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/collect_raw_complete_checkpoint.py \
  --once --dry-run --window 10000

PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/collect_raw_complete_checkpoint.py \
  --workers 16 --poll 30 --window 10000 \
  --report work/raw_complete_checkpoint.json \
  > work/raw_complete_checkpoint_driver.log 2>&1
```

The raw-complete report is only a per-pass merge record, not a range certificate. Regression checks cover valid candidate discovery, rejection of erroneous or unfinished files, certified exclusions, all per-number proof suffixes, nonnumeric filenames, and the no-commit dry run. The final full `make smoke` passed with approximately **1055.838 seconds** of internal regression time, with all three new checks and `ALL_PARI_REGRESSIONS_PASSED` present in `work/raw_complete_all_suffixes_full_regression.log`. A GPU-shard pilot found only eight candidates, all already certified by regular collection, and the first middle-range shard had none; no corresponding GPU or middle-range speedup is claimed. See section 8.285 of `docs/reproduction.zh-CN.md` for the complete commands, measurements, and acceptance boundaries.

### Rank-point recovery attempts and the independent proof for 5382911

Simon two-descent did not improve the tested `$[0,2]$` rank bound. For `5382911`, PARI and Simon retained only the known point on the rank-two curve `$K=3116898867$`, while a higher-effort PARI search timed out. On the exact-rank-one curve `$K=28052089803$`, neither the higher-effort rank search nor a 120-second Heegner attempt returned a generator. These attempts supplied no saturation basis or complete integral-point table and were not used to exclude a class.

Independently, a complete whole-number proof finished for `5382911` with `base=1367,strong=344,ne=1548,after=0,inverted=0,time=106509` and an empty solution set, proving it bad. The accepted certificate is `work/forward_cuberoot/thue_retries/000538/5382911_fullCuberoot.txt`, SHA-256 `41c17583f2bf6fe25d69aa431a37f17e2a4e76554346f2a37da38f1de5480e4d`. This success belongs to the complete whole-number path, not to the unsuccessful point-recovery experiments. See section 8.286 of the Chinese reproduction guide.

### Checkpoint timing and the limit of parallel hashing

A timed real merge scanned 1831 candidates in about **1.451 seconds**, spent **13.012 seconds** loading the index, **17.693 seconds** committing it, and **32.384 seconds** validating it; checkpoint-lock ownership lasted **72.964 seconds**. It newly certified 1822 integers with no rejection. A subsequent experiment overlapped SHA-256 computation with line-by-line and witness validation, without removing any checks. Validation took **32.054 seconds** and loading took **12.526 seconds**, essentially unchanged from the serial measurements. Most additional wall time was lock queuing, also observed directly in process wait states. Thus parallel hashing is not claimed as a meaningful speedup, and no long-running proof scheduler was restarted for it. The full semantic regression passed in approximately **1036.874 seconds** of internal time, with `ALL_PARI_REGRESSIONS_PASSED` in `work/parallel_checkpoint_validation_full_regression.log`; see section 8.287 of the Chinese guide for the measurements and lock-boundary analysis.

### Optimistic checkpoint merging over an immutable snapshot

The independent `experiments/collect_optimistic_checkpoint.py` creates hard-link snapshots of the committed index and witness table under a short lock, then runs the existing incremental source validation outside that lock. Before committing, it rereads the latest generation, preserves concurrent writers' certifications, rechecks changed proof hashes, and revalidates changed or failed sources. An empty file or a source without a complete proof action produces a failure and revokes that source; stale acceptance cannot restore it. Final commit and validation still use the established atomic checkpoint functions.

Real-PARI regressions cover concurrent insertion, repair after scanning, and damage after a concurrent certification. The complete project regression passed with `ALL_PARI_REGRESSIONS_PASSED` in approximately **1032.455 seconds** of internal time. A full-scale side-output pilot started with 5,473,765 certified integers and ended with 5,476,232, advanced the prefix from 5,414,950 to 5,417,806, reported no conflicts, passed checkpoint validation, and removed all temporary files. Its **773.449-second** function time is not a speedup measurement: it was followed by a production-global trial and further validation. See `work/optimistic_checkpoint_full_regression.log`, `work/optimistic_checkpoint_pilot.log`, and section 8.288 of the Chinese guide.

A production-global optimistic merge then completed consistently, moving from 5,480,821 certified integers to 5,483,585 and from prefix 5,420,086 to 5,424,202 with no conflicts. Its **1399.509-second** function time includes initial lock waiting, scanning, changed-source revalidation, and final commit, so it is not a standalone speedup ratio. After the optional entry passed the complete project regression, new incremental collector processes were switched to optimistic merging by default; the long-running scheduler needs no restart. `--no-optimistic` restores the legacy whole-lock path, while non-incremental full collection is unchanged. The CLI regression covers the optimistic default, the explicit legacy fallback, and snapshot cleanup. The final default-mode regression also passed in approximately **1031.926 seconds** of internal time, with `ALL_PARI_REGRESSIONS_PASSED` in `work/optimistic_checkpoint_default_full_regression.log`. In a 1548-second observation window after adoption, the fast collector completed 15 passes and newly certified 5920 integers; the largest adjacent pass interval was **120.516 seconds**, with no recurrence of the earlier multi-hundred-second stalls. Candidate volume varies, so this demonstrates improved lock behavior rather than a fixed global speedup. Adoption time and source hashes are in `work/optimistic_checkpoint_default_enabled.log`. See section 8.289 of the Chinese guide for validation and reproduction commands.

### Validation outside the checkpoint lock

`validation_snapshot()` and `validate_snapshot()` create a hard-link snapshot of the just-committed generation and release the checkpoint lock before running the full index and witness validation. Subsequent writers can commit new generations without deleting the generation being validated. This differs from the optimistic scan snapshot, which freezes the baseline for source scanning and rebase. Validation failures still propagate, and the same hashes, structure, intervals, counts, and cube-sum witnesses are checked.

Candidate merges, optimistic merges, and the regular full/incremental entry points use this mechanism. One regression commits a later generation and confirms that the older validation snapshot still succeeds with its original count and generation. Another acquires the checkpoint lock nonblockingly at the validation entry, proving that validation runs outside the lock. The full project regression passed with `ALL_PARI_REGRESSIONS_PASSED` in approximately **991.220 seconds** of internal time. In the real timing probe, checkpoint-lock ownership was **23.135 seconds**, while full validation took **29.789 seconds** outside the lock and certified one additional integer. Candidate volume and load differ from the earlier **72.964-second** lock-internal measurement, so this is not a fixed speedup ratio. Both continuous candidate collectors have been restarted with this implementation. See `work/validation_snapshot_targeted_regression.log`, `work/validation_snapshot_full_regression.log`, `work/validation_snapshot_timing_probe.log`, and section 8.290 of the Chinese guide.

### Retrying deferred integers when curve certificates become available

The raw Mordell scheduler now includes per-integer and generic `mordell_K<K>_..._integral.json` paths in each deferred source signature. A certificate completed for another integer can therefore trigger re-evaluation instead of leaving the old deferred entry unchanged. Non-deferred candidates no longer compute these signatures repeatedly. A changed signature only permits another attempt; full certificate validation, back-substitution, and a complete whole-number proof are still required.

For `5447681`, the rank-one curve `$K=22654512$` has only `$ (2977,\pm162361)$` as integral points, and neither point satisfies the required back-substitution divisibility. Thus its sole descent class is excluded. The first 1200-second whole-number attempt nevertheless stopped at `$D=110592$` without a success marker and remains unresolved, not bad. A 3600-second retry with the same verified solver is recorded separately. The scheduler regression confirms that a newly appearing certificate triggers a retry and that an unchanged signature does not cause repeated work. The complete project regression passed with `ALL_PARI_REGRESSIONS_PASSED` in approximately **1078.822 seconds** of internal time. See section 8.291 of the Chinese guide and `work/raw_mordell_certificate_retry_full_regression.log`.

The independently generated coverage scan requires **369 exact branches**. A 512-digit balanced run of `$D=110592$` completed with `PARTIAL_OK`, `base=1,strong=1,ne=28,after=1,time=467804`, no original solutions, and a unique completion marker. The full balanced queue reused it with 16 leading single branches and groups of eight, finishing in approximately **968.626 seconds**. All 369 branches then passed synthesis by `certify_balanced_split.py`, producing `base=1249,strong=369,ne=18635,after=5,time=4252712` and an empty solution set. Thus `5447681` is **bad**.

The accepted certificate is `certificates/balanced_split_5447681.json`, with `newly_certified=true`, and the whole-number proof is `work/thue_retries/000544/5447681_fullbalancedsplit.txt`, SHA-256 `295197f0c517927f434439ade60098bb3e6388d72ca2ba5f8c0e52c5621ae546`. The 3600-second independent retry remained unresolved at the same branch and was not used as a proof or timing baseline. The checkpoint merge is `work/balanced_split_5447681_collection.log`. The complete regression for this new certificate passed with `ALL_PARI_REGRESSIONS_PASSED` in approximately **992.991 seconds** of internal time, recorded in `work/balanced_split_5447681_full_regression.log`. The certificate-aware retry scheduler has also resumed. The project's own `validate_balanced_split_certificates()` additionally returned `BALANCED_SPLIT_AUDIT_OK` for all 61 branch/group proofs; see `work/balanced_split_5447681_targeted_review.log`. The broader `make review` stops earlier on a missing historical `certificates/search_index.tsv.gz`, unrelated to this certificate, and no substitute file was fabricated.

For `5447543`, the ordinary whole-number proof completed in approximately **237.821 GP seconds** with `base=28,strong=22,ne=152,after=0` and no solutions, proving it bad; no full balanced queue was needed. The independent scan also has `base=28,strong=22`, but reports `ne=162,after=1` rather than `ne=152,after=0`. Branch coverage was compared using `base` and `strong`; the different `ne` and `after` values are retained as path-specific counts and are not evidence of a missing branch or of identical filtering. See section 8.292 of the Chinese guide.

For `5447679`, an early stall at `$D=4096$` motivated a coverage scan, but the ordinary path subsequently completed in **1424.336 GP seconds**, with `base=211,strong=64,ne=1954,after=1,inverted=1` and no solutions. Thus it is bad and no balanced queue was launched. The independent scan has the same `base` and `strong`, but `ne=1970,after=2`. This is a negative control against switching algorithms solely because of an early stall; path-specific `ne` and `after` values are not evidence of missing branches. See section 8.293 of the Chinese guide.

### Parallel source-existence auditing

The first full snapshot audit used serial `Path.is_file()` calls and took **1787.631 seconds**, finishing with 5,551,269 certified integers, prefix 5,449,006, and 26 witnesses. `validate_checkpoint()` now accepts a worker count and checks source existence in batches of 4096 through a thread pool; `validate_snapshot()` forwards the same option. Missing sources still raise `FileNotFoundError`, while index structure, intervals, counts, hashes, and cube-sum witnesses are unchanged.

The parallel audit completed in **600.953 seconds** of function time and **608.063 seconds** of tool wall time, with 5,561,794 certified integers and prefix 5,450,350. The serial-time/parallel-time ratio is approximately **2.975**, but the generations and system load differ, so this is a measured pair, not a fixed speedup claim. The complete project regression passed with `ALL_PARI_REGRESSIONS_PASSED` in approximately **966.260 seconds** of internal time. See `work/global_evidence_parallel_snapshot_audit.log`, `work/parallel_snapshot_audit_full_regression.log`, and section 8.294 of the Chinese guide.

For `5451473`, the ordinary proof completed in approximately **455.590 GP seconds**, with `base=221,strong=108,ne=8940,after=0,inverted=0` and no solutions, proving it bad. Its SHA-256 is `c59fa8b7229ab7d928ec1a5e7694416d429904d9a4de2a7fe09ddd0f5d8bbdf4`. The preliminary scan was stopped once the ordinary proof completed, and its two remaining child processes were terminated. It has `CHUNK_FINISHED` but no `FILTER_OK` or complete branch list, so it is not a coverage proof; the files were moved to `work/incomplete_outputs/` and never used for classification. See section 8.295 of the Chinese guide.

### External-source snapshot and the proof for 9000503

The ordinary CPU attempt on `9000503` timed out at `$D=27$` after 1200 seconds and was not a badness proof. Its sole unresolved class is `$K=21482928$`, whose complete curve certificate has exact rank 1, trivial torsion, saturation index 1, and an empty integral set. `experiments/certify_external_mordell.py` fixes an immutable source snapshot, builds the selective solver, checks all four known witnesses, and performs strict whole-number `reprove()` plus atomic adoption. The earlier fixed entry's `FileNotFoundError` was a source-layout error, not a mathematical verdict.

The final proof has `base=126,strong=57,ne=1131,after=0,inverted=0,time=124965`, `MORDELL_INTEGRAL_TABLE K=21482928 points=0`, and an empty solution set, proving `9000503` bad. The proof SHA-256 is `a059043d9ad27796702cd149a5969cfeda4ccf25c15833eaf3280626324e8ebc`. No speedup is computed from the incomplete ordinary timeout. The accepted merge is `work/mordell_9000503_external_collection.log`. The regression check `external_mordell_9000503_complete_badness` and `ALL_PARI_REGRESSIONS_PASSED` both appear in `work/external_mordell_9000503_full_regression.log`, with approximately **976.255 seconds** of internal time. The other pilot integer, `9000721`, remains unresolved by its ordinary timeout. See section 8.296 of the Chinese guide.

For `9000721`, the ordinary `$D=8$` attempt timed out. A 512-digit balanced branch completed in **698.087 GP seconds**, with `PARTIAL_OK`, `base=1,strong=1,ne=2,after=1`, and no solutions. The single `$D=27$` branch and the eight-branch group containing `$D=216$` also completed without solutions, in **695.212** and **699.434 GP seconds**, respectively. The resumed queue covered all **47 exact branches**, with no unresolved branch. Eight single/group proof files passed hash, completion-marker, exhaustive-coverage, and count-composition checks, producing `base=72,strong=47,ne=457,after=3,time=2403360` and an empty solution set. Thus `9000721` is **bad**. The summed GP time is not the four-worker wall time.

An earlier invocation mixed a custom queue `--out` path with the synthesizer's default queue path. Its final no-overwrite assertion rejected the stale custom report; this was a reporting-path failure, not a mathematical verdict. The default `work/balanced_branch_queue_9000721.json` was then generated by validating and restoring the completed proofs, without recomputing the difficult branches. The certificate is `certificates/balanced_split_9000721.json`; the accepted whole-number proof is `work/thue_retries/000900/9000721_fullbalancedsplit.txt`, SHA-256 `b687ce9c22004ca9d2ff5a35ea2f448727b2dd82c76cb78ac682068842690ef6`. The merge `work/balanced_split_9000721_collection.log` recorded one newly certified integer and checkpoint self-validation with 5,602,393 certified integers, prefix 5,458,622, 26 witnesses, and `complete=false`. A separate rank attempt used an incorrect `$K$`, was isolated under `work/incomplete_outputs/`, and played no role in this proof. See section 8.297 of the Chinese guide for exact commands and audit boundaries.


The complete regression for `9000721` passed with `balanced_split_9000721_complete_badness` and `ALL_PARI_REGRESSIONS_PASSED` explicitly present, in approximately **1010.733 seconds** of internal time and **1014.039 seconds** of tool wall time. Both actual cube-descent checks and the documentation/device-redaction checks passed. The project-wide balanced-certificate validator also rechecked all ten such certificates, including the eight proof files for `9000721`; see `work/balanced_split_9000721_full_regression.log` and `work/balanced_split_9000721_targeted_review.log`. A first targeted invocation omitted the project's Python module directory, and a first full regression was stopped by the default 600-second background limit; neither was a failed mathematical assertion. The corrected and sufficiently timed runs are the results reported above.

For a possible future shortcut, an independent `ellrank` computation on the correct `$K=243038935559523=3\cdot9000721^2$` returned `$[0,2,0,[]]$` in approximately **0.232 seconds**. This still gives only rank bounds `$[0,2]$` and no generators, so it cannot construct a complete integral-point table. A separate Simon invocation did not start because of a Sage import-environment error and supplies no rank result. Neither experiment was used for the verdict; the badness of `9000721` rests solely on the completed exhaustive Thue branches. See section 8.297 of the Chinese guide.

### GPU unresolved-record triage and three complete curve proofs

GPU `unresolved_n` records were separated into whole-batch timeouts and non-timeout terminations, then filtered against the current certified intervals. After `9003119` was certified, the remaining 128 non-timeout records comprised **125 with `e_STACK`** and **three with extractable cube-descent classes**. The raw-path/hash manifest is `work/gpu_non_timeout_triage.json`; it is a triage report, not a classification. A stack error, timeout, or absent extracted class never proves badness.

Three complete external-source proofs are now accepted:

- `9003119`: `$K=34737799347$` has exact rank 1, trivial torsion, saturation index 1, and an empty complete integral-point set. The whole-number proof has `base=453,strong=312,ne=1101,after=0,inverted=0,time=238227`, no solutions, and SHA-256 `3486c7457d73194cf81cc3b1c988b0b170e47bf7cfcdfb49c3eab7d09ee3585a`. Driver time was approximately **241.865 seconds**.
- `9625601`: `$K=1016172$` likewise has exact rank 1, saturation index 1, and no integral points. The proof has `base=631,strong=144,ne=1045,after=0,inverted=0,time=309084`, no solutions, and SHA-256 `30f97d350dc597464c0bc2e507edf9d2c77ab78f5aec65c1ce87977074206fd3`. Driver time was approximately **314.908 seconds**.
- `9877713`: two pending records share the exact-rank-3 curve `$K=149488443$`. Its complete six-point integral set is `$ (543,\pm3258),(7059,\pm592956),(53859,\pm12499344)$`; every point is excluded by back-substitution. The proof has `base=935,strong=168,ne=7489,after=0,inverted=0,time=418241`, no solutions, and SHA-256 `cdd4157f0bfebd3b3338330aa615ebc4f3047aeae76655391bc5ba62cc9f1e4c`. Driver time was approximately **424.934 seconds**.

Thus all three integers are **bad**. Their complete proofs are under the corresponding shard directories of `work/forward_cuberoot/thue_retries/`; the curve certificates, solver manifests, immutable source snapshots, and merge logs are named by `$K$` and `$n$` as documented in section 8.298 of the Chinese guide. Each independent checkpoint merge accepted one new integer, with no change to the good-integer or witness counts.

The fourth candidate, `9128209`, has exact rank 1 for `$K=2249753387787387$` but no generator in the PARI result `$[1,1,0,[]]$`. It remains unresolved: a saturation basis and complete integral-point enumeration are still required. The Sage experiments also clarified that the unavailable `sage.all` aggregate import does not disable the direct module imports used by the production integral-certificate scripts; those direct imports and the actual Sage enumerations succeeded. No production Sage path was changed for the failed aggregate-import experiment.

### Maximum-stack diagnosis and the high-stack proof for 9001523

The GPU `e_STACK` records were not merely an undersized initial allocation. Both GPU and ordinary CPU logs show `thueinit` growing through 16, 32, 64, 128, 256, and 512 million bytes before reaching the script's `default(parisizemax,1000000000)` limit. An initial stack of 8,000,000,000 bytes with a maximum of 1,000,000,000 was rejected by GP before any mathematical work. Matching both at 1,000,000,000 fixed that startup conflict but did not complete `9001523` within 180 seconds. An ordinary CPU attempt then returned `N_ERROR 9001523 e_STACK` after approximately **440.512 seconds**, with the same maximum-stack boundary in its log. None of these attempts is a badness proof.

The existing independent `experiments/thue_crt_selective_inverse_descent_cuberoot_8g.gp` permits an 8,000,000,000-byte maximum. Its complete proof for `9001523` finished in approximately **601.789 seconds**, with `thueinit` subsequently growing to 2,048,000,000 bytes. The output is `base=72,strong=72,ne=358,after=0,inverted=0,time=593698`, with a unique completion marker and no solutions. Thus `9001523` is **bad**. The proof is `work/gpu_highstack_cpu_archive/thue_retries/000900/9001523_fullCuberoot.txt`, SHA-256 `d1887c94749863d3d20f051f8bf453d6d3567b040b070f138e8967a472f78a00`. This establishes sufficiency for one configuration, not a minimal memory requirement or a speedup ratio against an incomplete attempt.

The first checkpoint merge rejected this file only because its directory was not a declared evidence root. The established `adopt()` path rechecked the whole-number proof and linked it atomically into `work/forward_cuberoot/thue_retries/000900/9001523_fullCuberoot.txt`; the declared-root candidate was then merged. No source checks were bypassed.

`scripts/run_gpu_batch_worker.py` now separates `--gp-stack-size` from `--gp-stack-max-size`. It snapshots the original solver, replaces only a strictly matched first-line stack-limit declaration, and stores the derived file under its new content hash. Batch reports retain the original solver name and hash, the executed derived hash, and both stack parameters. Invalid initial/maximum combinations are rejected before launch. A real small GPU run preserved `$ (3,3,6)$` and returned `GPU_BATCH_COMPLETE` in approximately **5.5 seconds**. A full high-stack GPU trial is running separately for `9001793`; no fleet-wide performance claim is made before that trial and the complete project regression finish. See section 8.299 of the Chinese guide for logs and reproduction boundaries.

The full high-stack GPU trial for `9001793` has now completed successfully. It returned `GPU_BATCH_COMPLETE` in approximately **824.987 seconds**, with return code 0, no timeout, terminated output, and clean logs. The proof is `base=170,strong=110,ne=1925,after=0,inverted=0,time=810841`, with a unique completion marker and no solutions, proving `9001793` **bad**. Its SHA-256 is `a04826c185d63eaa5f93e2bba0ca3a8cff4a67b7671d1d82580f46908185cff3`. The batch report identifies both the original solver hash `7c0f00c03bd59594fe7d88136b8df6ebfdd5154aae13d47149a3dd6d5379944b` and the derived high-stack hash `290595683899dd80fd1b0eda80878abd7d553b0130f79877cb9023e814923627`.

The regular checkpoint collector admitted this proof before the targeted merge. The targeted command therefore returned `CANDIDATES_REVALIDATED_NO_CHECKPOINT_CHANGE`, skipped one unchanged certified source, and rejected nothing; it is not counted as another new certification. See `work/gpu_highstack_9001793_collection.log`.

The complete project regression passed in approximately **970.153 seconds** of internal time and **973.522 seconds** of tool wall time. The log explicitly contains the GPU stack forwarding/hash checks, the high-stack `9001523` badness check, all three external-curve badness checks, both actual cube-descent checks, and `ALL_PARI_REGRESSIONS_PASSED`. An earlier failure caused by the new test's local import order was corrected before this complete successful run. Documentation and device-redaction checks also passed.

The eight long-running GPU workers have been restarted with the explicit high-stack configuration and a 1200-second per-number limit. Their process IDs are recorded in `work/forward_cuberoot_gpu_highstack_worker_pids.txt`; no old worker processes remained after the switch. The longer limit allows branches like `9001793` to finish rather than merely converting a stack error into a short timeout. It does not guarantee completion for every difficult integer, and incomplete output still cannot imply badness. Existing complete certificates are revalidated and skipped rather than recomputed. See section 8.299 of the Chinese guide for full details.

### Existing ideal-GCD proof and cross-path GPU deduplication

The 1200-second high-stack GPU attempt on `9750063` remained incomplete. However, this integer already had a complete alternative proof, so no new curve computation was needed. `certificates/ideal_gcd_split_9750063.json` combines **15 Thue branches with one ideal-class GCD branch**, covering all 16 exact branches. Its empty solution set proves `9750063` **bad**; this is not a new unresolved case or a newly discovered good integer.

For the `$D=8$`, `$\delta=2$` branch, the independent ideal computation has two norm ideals, two principal ideals, and two norm representatives. CRT filtering over 216 split primes leaves only representative 2, and the maximal-order basis is `$[1,x,x^2]$`. The GCD conditions exclude every primitive solution. This route does not need generators of the two difficult Mordell curves, but it does not replace the other 15 Thue branches. A fresh execution of `python3 experiments/certify_ideal_gcd_9750063.py` revalidated all branch coverage, replay data, hashes, and the empty solution set; see `work/ideal_gcd_9750063_revalidate.log`. The accepted whole-number proof is `work/forward_cuberoot/thue_retries/000975/9750063_fullIdealGCD.txt`, SHA-256 `faabc9218c2be154b792e66e84e576f2e1d9664ca3f575d25d95e7f6a4b33def`.

The duplicate attempt occurred because the GPU worker inspected only its own certificates. It now rereads the unified evidence before every batch, validates the certified intervals, skips numbers already certified by any path, and records `global_evidence_generation` and `global_evidence_skipped`. An explicit evidence snapshot can be supplied, while `--no-global-evidence` is reserved for intentional independent reproof experiments. The real `9750063` scheduling test performed zero solver batches and skipped one globally certified integer; see `work/gpu_global_skip_9750063.log`.

The new `gpu_global_evidence_refreshed_each_batch` regression also simulates another path certifying a later integer while the GPU is solving the current one. The next batch must use the new generation and skip that later integer. Only the genuinely uncertified integer may invoke the solver. This is a scheduling optimization, not a relaxation of proof acceptance. Two direct-module Simon experiments failed in `bnfinit` with insufficient `small_norm` precision and supplied no rank or generator evidence; `9128209` therefore remains unresolved after its unsuccessful Heegner attempt. See section 8.300 of the Chinese guide for details.

### Atomic cube-proof rerun files and the ideal branch for 9128209

The unified-evidence deduplication regression passed in approximately **975.887 seconds** of internal time. During production restart, one worker failed the startup check `computed == expected`. The cause was a shared `certificates/cube_rerun_215.txt`: concurrent workers could read it while another worker was still writing. This was not a mathematical verdict.

`scripts/verify_results.py` now writes each rerun to a unique `NamedTemporaryFile` and atomically replaces the canonical output with `os.replace()` before parsing it. The independent C++ computation, row-by-row comparison, and cube-sum verification are unchanged. Eight concurrent test calls, synchronized in two groups of four, returned identical results and left no temporary files. The new `concurrent_cube_rerun_atomic_replacement` check and the global-generation check both appear in the subsequent complete passing regression `work/gpu_global_skip_atomic_cube_full_regression.log`, with approximately **962.942 seconds** of internal time and **966.439 seconds** of tool wall time. Only the failed worker was restarted; the other seven were not interrupted. One measured production snapshot recorded **11,970 skips** of integers already certified by other paths. This is avoided duplicate work, not a count of new certifications or a fixed speedup ratio.

For `9128209`, the `$D=8$` ideal-class GCD branch has now completed despite the missing Mordell generator. It has two norm ideals, two principal ideals, and two norm representatives. CRT filtering over 197 split primes leaves only `$2$`, and the maximal-order basis is `$[1,x,x^2]$`, so there is no primitive solution in this branch. Generation, replay, and independent validation took approximately **676.682 seconds**. The branch certificate is `certificates/ideal_gcd_9128209_D8.json`, with cache SHA-256 `e6a7a031062e5566ef99b33bd5fa31b3944db3220e2d28619247415e795e0672` and replay SHA-256 `831f82b8f50c22cfd61407bff2b7d1798bcb5ea5cea4edf2efbb805fd9c39f69`.

This certificate explicitly covers only `$D=8$`, not the whole integer. A complete balanced coverage scan, all remaining Thue branches, and final ideal-GCD composition are still required before classifying `9128209`. See section 8.301 of the Chinese guide for the reproduction path and acceptance boundaries.

The complete coverage scan for `9128209` requires **104 exact branches**, with `base=331,strong=104,ne=4019,after=1,time=275464` and approximately **280.757 seconds** of driver wall time. The ideal-GCD certificate handles `$D=8$`; the remaining **103 branches** are being solved in groups of eight by four workers with `--exclude 8 --resume`. Final synthesis must verify that exact exclusion, exhaustive nonoverlapping coverage, and all branch counts. Neither the scan nor the ideal branch alone classifies the whole integer.

### Complete 104-branch proof for 9128209

All 103 remaining Thue branches for `9128209` completed in 13 grouped proof files, with no unresolved branch and no solutions. The queue took approximately **1066.973 seconds** of wall time. `certify_ideal_gcd_composite.py` independently combined those branches with the ideal-class GCD proof for `$D=8$`, verifying all 104 exact branches without overlap or omission. The result is `base=331,strong=104,covered=104,thue_solved=103,ideal_crt_gcd=1,after=0,time=3454668` and an empty solution set. Thus **`9128209` is bad**.

The accepted proof is `work/forward_cuberoot/thue_retries/000912/9128209_fullIdealGCD.txt`, SHA-256 `5156fe0e738fe0e7f78abeec5477239781427d736724511f825b82252e7fb077`; the synthesis certificate is `certificates/ideal_gcd_split_9128209.json`. The reported time is the sum of grouped GP times, not four-worker wall time. The earlier missing curve generator, Heegner overflow, and Simon precision errors are not assumptions of this proof. The checkpoint merge `work/ideal_gcd_9128209_collection.log` accepted one new integer and validated a generation with 5,678,757 certified integers, prefix 5,465,086, 26 witnesses, and `complete=false`.

The measured approximately 260-second common field initialization motivated a separate serialization experiment. Text `write/read` produced the same solution to one small equation but failed object-equality checks, and the installed GP has no `readbin` function. Some `writebin/read` restoration attempts could not be passed to the native `thue` interface. These inconsistent results are not a validated cache and were never used in a proof. No production solver was changed for serialization. The new `ideal_gcd_9128209_complete_badness` regression rechecks the full composition, exact counts, empty solution set, and proof hash; see section 8.302 of the Chinese guide and `work/ideal_gcd_9128209_full_regression.log`.

The final full regression for `9128209` passed with `ideal_gcd_9128209_complete_badness`, the atomic cube-rerun and global-generation checks, both actual cube-descent checks, and `ALL_PARI_REGRESSIONS_PASSED` explicitly present. It took approximately **975.123 seconds** of internal time and **977.969 seconds** of tool wall time. The integer is present in the unified certified intervals with no conflicts. See `work/ideal_gcd_9128209_full_regression.log`.

### A 45-branch cross-version proof for 5465087

`5465087` was the first unresolved integer after the continuous prefix. Its inverse reproof took approximately **749.682 seconds**, retained seven descent classes, and hit `e_PREC` at `$D=681472$`. Higher-effort rank searches found the required large-coordinate generators for `$K=1856893923$` and `$K=3594946634928$`. Sage independently certified trivial torsion, saturation index 1, and an empty complete integral-point set for both curves. Their rank evidence was frozen in separate per-curve files before adding further evidence. Other curves remained unresolved.

A new high-precision driver used those two empty tables, all four known witnesses, and a 512-digit unconditional fallback. It nevertheless failed at the same branch after approximately **283.864 seconds**; an existing 4096-digit attempt also reported `e_PREC`. Thus neither the tables nor increased precision classified the integer. An ideal-class GCD experiment was correctly rejected because the maximal-order basis is `$[1,x,(x^2-x+1)/3]$`, not `$[1,x,x^2]$`; no guard was relaxed.

The balanced scan requires **45 exact branches**, with `base=144,strong=45,ne=305,after=5,time=33686`. After isolating `$D=681472$`, the other **44 branches** were completed in six grouped files with `strong=44,ne=295,after=4,time=732593`. A queue failure was only a stale-report no-overwrite assertion. The historical reports were preserved, and the completed proofs were restored without another solve.

PARI 2.19's third `bnfisintnorm` argument permits factored-form representatives, whereas PARI 2.13 accepts only two arguments. Both versions document a complete system of solutions modulo positive-norm units; the flag changes representation, not the solution set. `experiments/run_gp213_balanced_branch.py` creates a separate compatibility script whose only change is `bnfisintnorm(bnf,D,1)` to `bnfisintnorm(bnf,D)`. The source and derived hashes are `08a0b2e5cec7de8be51bf7bbc237db7a7caf53697d15f5387aaca1d39fef0f91` and `d8e3588b371908a1c6bffbf4427045a95a8523bb8964a6f6fa1a19015af97d70`, respectively, and the executed version is explicitly **2.13.3**.

That version completed `$D=681472$` in approximately **301.647 seconds** of wall time, with `base=1,strong=1,ne=10,after=1,time=303444`, a unique completion marker, and no solutions. The raw proof is `work/balanced_5465087_D681472_gp213_compat.txt`, SHA-256 `318f0fcc5b5937da6b6e89e3c55826bf71165e792deaabc1d8821b3eceb5653d`. The earlier direct old-version invocation failed only because the third argument was unsupported and was not used for classification.

`experiments/certify_gp213_balanced_split.py` verified the alternate script, version, all 44 ordinary branches, and exhaustive 45-branch coverage. Its result is `base=144,strong=45,ne=305,after=5,time=1036037`, with an empty solution set, proving **`5465087` bad**. There are 45 branches in seven proof files, not seven branches. The accepted proof is `work/forward_cuberoot/thue_retries/000546/5465087_fullGP213Balanced.txt`, SHA-256 `cc3c799760b4484f024aca52e156334eb8a3e90116fdcc62ac0af4c3b0a96c6f`; the certificate is `certificates/balanced_gp213_split_5465087.json`.

The fast collector admitted the proof before the targeted merge, which therefore skipped one unchanged certified source without double-counting it. The resulting checkpoint had 5,730,169 certified integers, prefix **5,466,830**, 23 non-cube good integers, 26 witnesses, and no conflicts. An interrupted `8021523` output had `SEARCH_OK` but no completion marker and was quarantined before the middle-range scheduler resumed. Main, middle-range, high-stack GPU, difficult-proof, curve, and collection workers were all resumed with cross-path deduplication. The new `gp213_5465087_complete_badness` regression rechecks the full composition and exact hashes; see section 8.303 of the Chinese guide and `work/gp213_5465087_full_regression.log`.

As a positive control, the compatibility script also returned exactly `$ (3,3,6),(4,11,20),(20,3,40),(20,15,70)$` for `$n=3,4,20$`, each independently verified against the original cube sum. See `work/gp213_compat_positive_smoke.txt`. Thus the ordinary-representation path preserves all four known good witnesses as well as the difficult empty branch; these witnesses are not added to the solution set of `5465087`.

The complete project regression for the cross-version `5465087` certificate passed with `gp213_5465087_complete_badness` and `ALL_PARI_REGRESSIONS_PASSED` explicitly present, in approximately **464.986 seconds** of internal time and **465.938 seconds** of tool wall time. Both actual cube-descent checks and the documentation/device-redaction checks passed. This wall time is not claimed as an algorithmic speedup over earlier runs under different load and cache conditions. The continuous prefix has continued advancing beyond the snapshot quoted above. See `work/gp213_5465087_full_regression.log`.

### A complete single-curve proof for 5467391

`5467391` had one remaining descent class, with `$\delta=3$`, `$[g,a,b,c]=[1,41,133351,1]$`, and `$K=7682035334832$`. Its initial exact-rank result was `$[1,1,2,[]]$`: rank bounds 1 but no generator, so it could not produce a complete integral-point table. Running `ellrank(E,100)` returned `$ (3609384313396/157527601, 4122188751668740948/1977128920151)$` in approximately **0.101 seconds**.

Sage independently verified exact rank 1, trivial torsion, saturation index 1, and an empty complete integral-point set. Enumeration took approximately **0.247 seconds**; see `certificates/mordell_K7682035334832_5467391_integral_sage.txt` and its JSON certificate. The selective solver manifest has one class, one verified table, and `all_classes_excluded=true`, with all four known good witnesses preserved.

The complete whole-number proof finished in approximately **59.067 seconds**, with `base=341,strong=192,ne=3291,after=0,inverted=0,time=58960` and no solutions. Thus **`5467391` is bad**. The accepted proof is `work/forward_cuberoot/thue_retries/000546/5467391_fullCuberoot.txt`, SHA-256 `acb03448ab23707c965f36b6b64f70582329f8cf571834008f7c1d8480d68e31`, with `MORDELL_INTEGRAL_TABLE K=7682035334832 points=0` and `newly_adopted=true`.

The checkpoint merge is `work/mordell_5467391_collection.log`. The new `mordell_5467391_complete_badness` regression checks the final proof hash, exact rank, saturation, empty integral set, empty solution set, and all four known witnesses. This case does not imply that higher-effort rank search will resolve every missing generator or that another curve's timeout proves nonexistence. See section 8.304 of the Chinese guide and `work/mordell_5467391_full_regression.log`.

The fast collector admitted `5467391` before the targeted merge. The targeted command therefore returned `CANDIDATES_REVALIDATED_NO_CHECKPOINT_CHANGE`, skipped one unchanged certified source, rejected nothing, and did not double-count it. The corresponding checkpoint had 5,734,651 certified integers, prefix **5,467,518**, 23 non-cube good integers, 26 witnesses, and no conflicts. This is the adoption-time snapshot, not a claim that progress stopped at that prefix.

### Independent whole-number proof for 5467519

The original `5467519` output excluded the direct and inverted descent classes but had no whole-number success marker or completion marker, so it was not a badness proof. A complete reproof was run in an independent output directory with inverted descent and the unconditional fallback, without requiring new curve generators.

It finished in approximately **111.325 seconds**, with `base=352,strong=283,ne=14858,after=0,inverted=2,time=110587` and no solutions. Thus **`5467519` is bad**. The independently archived proof is `work/targeted_frontier_archive/thue_retries/000546/5467519_fullCuberoot.txt`, SHA-256 `a7435b2def24042eff80e030e18a3bcbcebd49220407d723196b8218a2bba40a`, with `reused_existing=false`.

The established `adopt()` path rechecked the proof and atomically incorporated it into `work/forward_cuberoot/thue_retries/000546/5467519_fullCuberoot.txt`. See `work/targeted_5467519_adoption.log` and `work/targeted_5467519_collection.log`. If the scheduler completes the same integer through another path, solution sets are compared and duplicate certifications are not counted. Unlike `5467391`, this proof required no new Mordell curve table: the ordinary complete solver and inverted descent sufficed.

`adopt()` returned `newly_adopted=true` for `5467519`, and the checkpoint merge accepted one new certification with no rejected candidates. The validated generation had 5,734,652 certified integers, prefix **5,468,092**, 26 witnesses, and `complete=false`, with no conflicts. This advanced the continuous prefix from 5,467,518 to 5,468,092 without double-counting other proof paths.

The full project regression for `5467391` passed with `mordell_5467391_complete_badness` and `ALL_PARI_REGRESSIONS_PASSED` explicitly present, in approximately **466.784 seconds** of internal time and **467.709 seconds** of tool wall time. Both actual cube-descent checks and the documentation/device-redaction checks passed. This timing depends on load and cache conditions and is not a fixed regression-time estimate. See `work/mordell_5467391_full_regression.log`.

### Fast admission of complete GPU proofs and the proof for 5468093

A GPU admission pilot selected only `_fullgpubatch.txt` files whose `SEARCH_OK` and all `retry_actions()` checks passed, then revalidated them through `merge_candidates()` rather than trusting GPU report counters. **All 11 candidates were accepted with no rejection and 11 new certifications**. The validated checkpoint had 5,734,670 certified integers, prefix 5,468,158, 26 witnesses, and `complete=false`; see `work/gpu_complete_checkpoint_pilot.log`.

`experiments/collect_raw_complete_checkpoint.py` now accepts `--source-tree` for the main CPU, GPU, or middle-range proof trees. The default remains the main CPU tree, and arbitrary paths are rejected. Source-tree scan locks are distinct, but all writers still use the same checkpoint lock, generational index, atomic commit, and post-commit validation. `--window 10000000` scans the whole uncertified suffix for the GPU collector, not merely the next 10,000 integers after the prefix. Every candidate is filtered by `retry_actions()` and then independently re-read, hashed, and checked by the established merge path.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -u experiments/collect_raw_complete_checkpoint.py \
  --source-tree work/forward_cuberoot_gpu/thue_retries \
  --window 10000000 --workers 16 --poll 30 \
  --report work/gpu_complete_checkpoint.json \
  >> work/gpu_complete_checkpoint_driver.log 2>&1
```

The `raw_complete_gpu_source_tree` regression verifies GPU file discovery, no accidental inclusion by the default tree, no merge during dry-run, rejection of `../outside`, and no checkpoint write. The middle-range option is not being run merely for symmetry; it is available if that path develops a backlog. See `work/gpu_complete_checkpoint_driver.log` and `work/gpu_source_tree_full_regression.log`.

Independently, the scheduler completed `5468093` with `base=75,strong=75,ne=1334,after=0,inverted=2,time=108957`, no solutions, and a unique completion marker, proving it **bad**. Driver time was approximately **109.295 seconds**, and the proof SHA-256 is `5cdae5df59ab6be9e3c3235d8275ffb42ea2227a7facbdd8bfdeb4a86b67f773`. The prefix reached **5,468,158** at that snapshot. The next integer, `5468159`, remains an active task and is not inferred bad from that status.

The first end-to-end run of the new `--source-tree` option accepted `9627311` with `accepted_rows=1`, `newly_certified_n=1`, and no rejected candidates. The full-suffix GPU collector is now running continuously alongside the unchanged main-CPU collector. Their scan locks differ, but evidence submission, deduplication, and post-commit validation remain shared. A pass with no new complete candidate does not alter the certification count. See `work/gpu_complete_checkpoint_driver.log` and `work/gpu_complete_checkpoint.json`.

The continuous collector subsequently accepted the eight integers `9754952` through `9754959`, then `9130063`, with no rejected candidates in those batches. Together with the initial 11 and `9627311`, this brings the measured GPU fast-admission total to **21 certified integers**. Two later passes returned `NO_COMPLETE_CANDIDATES` with `committed=false`, so empty passes did not create certifications. These are independently validated proofs, not GPU batch counters or skipped duplicates.

### Proof for 5468159 and production validation of GPU collection

The scheduler completed `5468159` with `base=427,strong=299,ne=1856,after=0,inverted=0,time=171954`, a unique completion marker, and no solutions, proving it **bad**. Driver time was approximately **172.306 seconds**. The accepted proof is `work/forward_cuberoot/thue_retries/000546/5468159_fullCuberoot.txt`, SHA-256 `23b4a959ffe6f6d0379d5e8b62095884a0f7fcc58200093a56da18788bd2d470`, with `reused_existing=false`. The ordinary complete solver and inverted descent sufficed; no new curve certificate was needed. The scheduler has moved on to `5468721`.

The continuous GPU collector also accepted `9255392` through `9255399`, bringing this measured fast-admission total to **29 certifications**, with no rejected candidates in those batches. Later empty passes again returned `NO_COMPLETE_CANDIDATES` with `committed=false`. Per-pass reports are not range certificates; final coverage still depends on the unified intervals, continuous prefix, witnesses, conflicts, and completion flag.

Two further accepted batches, `9630096`–`9630103` and `9754960`–`9754967`, added eight certifications each with no rejected candidates. The measured GPU fast-admission total is therefore **45 certifications**. This count includes only newly accepted unified-evidence rows, never unchanged certified sources or empty passes.

The complete project regression for the GPU source-tree collector passed with `raw_complete_gpu_source_tree` and `ALL_PARI_REGRESSIONS_PASSED` explicitly present, in approximately **884.083 seconds** of internal time and **885.676 seconds** of tool wall time. Both actual cube-descent checks and the documentation/device-redaction checks passed. The run included substantial file I/O, so this timing should not be compared directly with regressions under different load. See `work/gpu_source_tree_full_regression.log`.

### Complete proof for 5469071 and cleanup of comparison tasks

`5469071` initially had only a completed direct-descent exclusion, not a whole-number certificate. The independent inverted-descent reproof was slow, so a forward-only path and the GP 2.13 compatibility path were also tried as comparisons. None of the intermediate outputs was treated as a verdict.

The original inverted path ultimately completed in approximately **470.651 seconds**, with `base=445,strong=445,ne=5621,after=0,inverted=0,time=468866` and no solutions. Thus **`5469071` is bad**. The proof is `work/targeted_frontier_archive/thue_retries/000546/5469071_fullCuberoot.txt`, SHA-256 `91ebddbb27a9681635124366e3708eff507cc12a2a7a5c9fd10c9208b79fc7b2`, with `reused_existing=false`.

The other comparison tasks were stopped after the valid proof appeared, and their old GP child processes were checked and cleaned up. `adopt()` returned `newly_adopted=true`; the primary proof is `work/forward_cuberoot/thue_retries/000546/5469071_fullCuberoot.txt`. The merge accepted one new certification with no rejection. Its checkpoint had 5,734,751 certified integers, prefix **5,469,296**, 26 witnesses, and `complete=false`, with no conflicts. Later collections continue to advance beyond that snapshot.

The adopted proof includes inverted descent and the complete fallback; omitting the optional inverted part was only a comparison strategy, not a weakening of acceptance. The independent GPU source-tree regression also passed in approximately **884.083 seconds** of internal time and **885.676 seconds** of tool wall time, with `raw_complete_gpu_source_tree` and `ALL_PARI_REGRESSIONS_PASSED` present. See section 8.308 of the Chinese guide for exact paths and cleanup boundaries.

### Complete proof for 5469297 and version-comparison boundaries

The initial `5469297` output contained only a completed direct-descent exclusion, not a whole-number certificate. The full 2.19 reproof included inverted descent and the unconditional fallback, while a GP 2.13 forward compatibility run served as a comparison. Neither path treated field initialization as a verdict.

The 2.19 path completed first with `base=55,strong=55,ne=751,after=0,inverted=0,time=325488` and no solutions, proving **`5469297` bad**. Driver time was approximately **327.737 seconds**, with `reused_existing=false`. The archived proof is `work/targeted_frontier_archive/thue_retries/000546/5469297_fullCuberoot.txt`, SHA-256 `8fc914eaf358b8aed21e611246e6557e6db0651828d58fd7877db23357c1ee93`.

The GP 2.13 comparison and its old child process were stopped without using its partial output. `adopt()` returned `newly_adopted=true`; the primary proof is `work/forward_cuberoot/thue_retries/000546/5469297_fullCuberoot.txt`. The checkpoint merge accepted one new integer with no rejection, reaching 5,734,776 certified integers and prefix **5,469,952**, with 26 witnesses, `complete=false`, and no conflicts. Different start times and unfinished comparison runs provide no version speedup ratio. See section 8.309 of the Chinese guide for the adoption and cleanup logs.

### Complete from-scratch proof for 5469953

The original `5469953` full-descent file was empty and could not be interpreted as an excluded class. A from-scratch reproof with inverted descent and the unconditional fallback completed first, alongside a GP 2.13 comparison. It returned `base=467,strong=387,ne=4291,after=0,inverted=0,time=316816`, a unique completion marker, and no solutions, proving **`5469953` bad**.

Driver time was approximately **326.915 seconds**, with `reused_existing=false`. The proof is `work/targeted_frontier_archive/thue_retries/000546/5469953_fullCuberoot.txt`, SHA-256 `9f08638b41474622d589cb071ae8874a3f3be74d9728d241b05b449bbbbb0780`. The GP 2.13 comparison and its old child process were stopped without using its incomplete output.

`adopt()` returned `newly_adopted=true`; the primary proof is `work/forward_cuberoot/thue_retries/000546/5469953_fullCuberoot.txt`. The merge accepted one new certification with no rejection. Its validated checkpoint had 5,734,817 certified integers, prefix **5,469,982**, 26 witnesses, and `complete=false`, with no conflicts. Different comparison start times do not provide a version speedup ratio. See section 8.310 of the Chinese guide for the exact adoption logs.

### Scheduler proof for 5469983 and independent verification

The scheduler's final `5469983` output is `base=171,strong=113,ne=18900,after=0,inverted=2,time=256505`, with a unique completion marker and no solutions, proving it **bad**. The primary proof is `work/forward_cuberoot/thue_retries/000546/5469983_fullCuberoot.txt`, SHA-256 `7859227f2075dcdaf06409f42ca1ffe05bee23f5d14c799c69657a6448765cd0`. An independent `retry_actions()` check confirmed all actions valid and the solution set empty.

The integer was already present in the unified evidence, so no manual duplicate merge was needed. The corresponding checkpoint had 5,734,842 certified integers, prefix **5,470,528**, 23 non-cube good integers, 26 witnesses, and `complete=false`, with no conflicts. A scheduler's `active_n` may briefly retain a completed integer before its report is refreshed; that transient field does not override an atomically accepted proof, nor does it replace independent validation.

The continuous GPU collector also accepted `9630120`–`9630127`, `9505320`–`9505327`, and `9130152`–`9130159`, eight certifications per batch with no rejection. This brought the measured fast-admission total to **61 certifications**. Empty passes do not commit, and main-CPU and GPU sources do not double-count one another.

### Independent complete proof for 5470529

The initial `5470529` output contained only a completed direct-descent exclusion, not a whole-number certificate. An independent reproof with inverted descent and the unconditional fallback returned `base=454,strong=261,ne=13060,after=0,inverted=0,time=378576`, a unique completion marker, and no solutions, proving **`5470529` bad**.

Driver time was approximately **386.667 seconds**, with `reused_existing=false`. The archived proof is `work/targeted_frontier_archive/thue_retries/000547/5470529_fullCuberoot.txt`, SHA-256 `63d80d45103b2637f466f47b24e9748df79e2094cc25dcb646ba031a9a1d9768`.

`adopt()` returned `newly_adopted=true`; the primary proof is `work/forward_cuberoot/thue_retries/000547/5470529_fullCuberoot.txt`. The checkpoint merge accepted one new certification with no rejection. Its validated generation had 5,734,883 certified integers, prefix **5,471,312**, 26 witnesses, and `complete=false`, with no conflicts. No unfinished alternative path was used to weaken the proof requirement. See section 8.312 of the Chinese guide for the adoption and merge logs.

### Independent complete proof for 5471313

The initial `5471313` output contained only a completed direct-descent exclusion, not a whole-number certificate. An independent reproof with inverted descent and the unconditional fallback returned `base=229,strong=153,ne=2586,after=0,inverted=2,time=237916`, a unique completion marker, and no solutions, proving **`5471313` bad**.

Driver time was approximately **238.919 seconds**, with `reused_existing=false`. The archived proof is `work/targeted_frontier_archive/thue_retries/000547/5471313_fullCuberoot.txt`, SHA-256 `6002541c299f867e7c34e64a51a2ba1a67726f7bc70cdd997d08ac1dbd29e989`.

`adopt()` returned `newly_adopted=true`; the primary proof is `work/forward_cuberoot/thue_retries/000547/5471313_fullCuberoot.txt`. The checkpoint merge accepted one new certification with no rejection. Its validated generation had 5,734,900 certified integers, prefix **5,472,220**, 26 witnesses, and `complete=false`, with no conflicts. See section 8.313 of the Chinese guide for the adoption and merge logs.

### From-scratch complete proof for 5472221

The original `5472221` full-descent file was empty and could not be interpreted as an excluded class. A from-scratch reproof with inverted descent and the unconditional fallback returned `base=155,strong=91,ne=1955,after=0,inverted=0,time=296090`, a unique completion marker, and no solutions, proving **`5472221` bad**.

Driver time was approximately **297.812 seconds**, with `reused_existing=false`. The archived proof is `work/targeted_frontier_archive/thue_retries/000547/5472221_fullCuberoot.txt`, SHA-256 `7d5d60b3b914a11cc9c64dcdc429b3ecf715776d4be7f5774cd037cd05d64a72`.

`adopt()` returned `newly_adopted=true`; the primary proof is `work/forward_cuberoot/thue_retries/000547/5472221_fullCuberoot.txt`. The checkpoint merge accepted one new certification with no rejection. Its validated generation had 5,734,941 certified integers, prefix **5,472,500**, 26 witnesses, and `complete=false`, with no conflicts. See section 8.314 of the Chinese guide for the adoption and merge logs.


### High-stack complete proof for 5472501 and the limit of extra local sieving

The two earlier independent outputs for `5472501`, `work/gp213_full_5472501.txt` and `work/targeted_frontier_reproof/000547/5472501_cuberoot.txt`, both ended with `N_ERROR 5472501 e_STACK`. Their scripts imposed a 1,000,000,000-byte maximum stack, so neither output classified the integer. A new run used `experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g.gp`, SHA-256 `4282c9b98a5cc8c50ddd5488dc9d810096374ab5943fcffcbcf384e095734acf`, with inverted descent and the unconditional complete fallback. It wrote to a new directory without overwriting the failed records.

The complete reproof took approximately **683.073 seconds**, with `reused_existing=false`. The `thueinit` stack grew beyond the old limit to 2,048,000,000 bytes; the 8,000,000,000-byte setting is a maximum allowance, not measured consumption. The final output was `base=91,strong=53,ne=546,after=0,inverted=1,time=679251`, with a unique `SEARCH_OK`, a unique matching `CHUNK_FINISHED`, and no solutions. Thus **`5472501` is bad**. The raw, independently archived, and adopted proofs are byte-identical, with SHA-256 `3d628fefeadd1586b01d7f83cf9cc47b1fa9db3309d9071e12409b577b886054`; the log SHA-256 is `6633eca8aef6ccfe522504acf7555544758ce43e15cd91609c29cc2df7c156b2`.

An independent check revalidated all markers, the clean log, forbidden-error absence, empty solution set, archive bytes, and report hashes. The remaining GP 2.13 comparison and its confirmed old child processes were then stopped; its incomplete output was not used. `adopt()` returned `newly_adopted=true`, installing `work/forward_cuberoot/thue_retries/000547/5472501_fullCuberoot.txt`. The merge accepted one new certification and rejected none. That checkpoint had **5,735,106 certified integers**, continuous prefix **5,472,640**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. See `work/targeted_5472501_adoption.log`, `work/targeted_5472501_collection.log`, and section 8.315 of the Chinese guide.

Two diagnostic-only local-sieve runs were also preserved. The original filters left 53 strong branches. Adding primes `$59,61,67,71,73,79,83,89,97$` left exactly the same 53 branches and excluded nothing new. Their `FILTER_OK` outputs are not certificates and played no role in classification. This negative result does not weaken the complete high-stack proof; it only shows that simply adding those ordinary small primes is not a shortcut for this integer.


### Complete proof for 5472641 and direct versus inverted descent

The old `5472641` attempts failed at `$D=64$` with `e_STACK`, and one continued only to an `e_TYPE` alarm error. They were not empty-solution proofs. A from-scratch run with the 8 GB maximum-stack complete solver finished in approximately **532.056 seconds**, with `reused_existing=false`. It returned `base=379,strong=303,ne=3829,after=0,inverted=0,time=523669`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5472641` is bad**.

The raw proof is `work/targeted_frontier_reproof_8g/000547/5472641_cuberoot.txt`. Its independently archived and adopted copies are byte-identical, with SHA-256 `9519d7f0e364671120b636c7a4adef05544de9ea99878257cbfd36ebe4ebff7b`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5472641_INDEPENDENT_BADNESS_PROOF_OK` in `work/targeted_5472641_8g_verification.log`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. That checkpoint had **5,735,139 certified integers**, prefix **5,472,976**, 26 witnesses, and `complete=false`; the subsequent global read confirmed 23 non-cube good integers and no conflicts.

The `$D=64=4^3$` branch was excluded by **direct cube descent**, with `CUBE_DESCENT n=5472641 delta=4 cases=6 unresolved=[]`. It is not an inverted branch and does not contradict `inverted=0`. The other 302 branches still required the main number-field path, so the run is not described as a pure descent shortcut.

A separate coverage-only diagnostic tested whether processing all inverted branches first could avoid main field initialization entirely. For `5472501`, it found one inverted-available branch and 52 main-field branches, matching the formal proof's `inverted=1`. For `5472641`, it found zero inverted-available branches and 302 main-field branches, with the additional direct-descent branch already excluded. The diagnostic, `work/thue_inverted_coverage_diagnostic.gp`, performs no Thue solve and emits only non-certificate `FILTER_OK` output. Reordering inverted work therefore cannot remove the main initialization cost for these two integers, and no production solver was changed. See section 8.316 of the Chinese guide for exact files and verification boundaries.


### Complete proof for 5472977 and joint prefix advancement

The from-scratch complete proof for `5472977`, using the 8 GB maximum-stack solver with direct and inverted descent plus the unconditional fallback, finished in approximately **392.948 seconds**, with `reused_existing=false`. It returned `base=66,strong=57,ne=409,after=0,inverted=0,time=391799`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5472977` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `38861eea2bd76be11e1d1c360c08530b97450e4422a303ce6361ed6d89806472`; the log SHA-256 is `bcb76852b74437a028a0214ffcea592c71633c7cd0dd3b020e4d9861cfa198b6`. Independent acceptance produced `5472977_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, installing `work/forward_cuberoot/thue_retries/000547/5472977_fullCuberoot.txt`, and the merge accepted one new certification with no rejection.

The resulting checkpoint had **5,735,190 certified integers**, continuous prefix **5,473,616**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix moved from 5,472,976 to 5,473,616 because this new proof joined existing certified intervals produced by several paths; the whole interval is not attributed to this single new proof.

A coverage-only pre-scan found 57 strong branches. Direct cube descent excluded the `$D=8$` branch with six cases and no unresolved class, while all remaining **56 branches required the main number field** and none had an inverted alternative. This agrees with `inverted=0` and shows that reordering inverted work cannot avoid this integer's main initialization. The diagnostic was not used as a certificate. See section 8.317 of the Chinese guide for exact paths and hashes.


### Complete proof for 5473617 with two inverted branches

The from-scratch complete proof for `5473617` finished in approximately **225.666 seconds**, with `reused_existing=false`. It returned `base=22,strong=22,ne=53,after=0,inverted=2,time=224914`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5473617` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `ed99aa372eb626648eceb437ab1d961627132a2e9a72d43a65c8fe56624b9468`; the log SHA-256 is `7962c5c8fd121b593595be002bdecf86a2156ff446232d09488dff4ee9f7cc17`. Independent acceptance produced `5473617_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,735,231 certified integers**, continuous prefix **5,473,678**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The coverage diagnostic identified the exact branch composition: **one direct cube-descent branch, two inverted-available branches, and 19 main-field branches**. Direct descent completed eight cases with no unresolved class; both inverted branches were fully excluded in the formal output, matching `inverted=2`. The remaining 19 branches were still solved through the complete main-field path. The diagnostic itself was not a certificate.

This example shows the benefit and the limit of inverted descent: it handles part of the branch set, but `inverted=2` alone cannot classify the whole integer. Exhaustive coverage and the empty final solution set remain essential. See section 8.318 of the Chinese guide for paths, hashes, and adoption logs.


### Complete proof for 5473679 and two-frontier parallel reproofs

The from-scratch complete proof for `5473679` finished in approximately **305.364 seconds**, with `reused_existing=false`. It returned `base=153,strong=153,ne=1021,after=0,inverted=0,time=300617`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5473679` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `29e6b975b301e961a66c35e5d9af7ad758946436da88c41f69e8a6479d1684af`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5473679_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,735,276 certified integers**, continuous prefix **5,474,128**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The coverage scan found 153 strong branches. Direct cube descent excluded the `$D=8$` branch with six cases and no unresolved class; all remaining **152 branches required the main number field**, with no inverted alternative. This matches `inverted=0`, and the diagnostic was not used as a certificate.

Independent `run_cuberoot_reproof.py` tasks now overlap the first unresolved integer and the next genuine gap. Their outputs, reports, and validation logs are isolated by integer. This scheduling change reduces idle waiting only: every integer still requires its own complete proof and unified acceptance, and no fixed speedup ratio is inferred. See section 8.319 of the Chinese guide for exact paths and hashes.


### Complete parallel reproof for 5474129

The independent parallel reproof for `5474129` finished in approximately **238.333 seconds**, with `reused_existing=false`. It returned `base=255,strong=174,ne=569,after=0,inverted=0,time=237005`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5474129` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `3c70d1dc2fa2dd17c591bf90c3083be9ce833a4a1500a8d49218c354e01eaf8c`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5474129_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,735,309 certified integers**, continuous prefix **5,474,318**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The coverage scan found 174 strong branches. Direct cube descent excluded the `$D=8$` branch with six cases and no unresolved class; all remaining **173 branches required the main number field**, with no inverted alternative. This matches `inverted=0`, and the diagnostic was not a certificate.

This task overlapped with the proof for `5473679`, but each produced its own complete output, report, and independent validation. Parallelism removed no required branch. The 238.333-second figure is this task's measured wall time, not a speedup ratio assembled from unrelated or incomplete runs. See section 8.320 of the Chinese guide for exact paths and hashes.


### Complete proof for 5474319 with two inverted branches

The independent complete proof for `5474319` finished in approximately **343.862 seconds**, with `reused_existing=false`. It returned `base=127,strong=79,ne=1087,after=0,inverted=2,time=341151`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5474319` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `75c4167e4ca8324e74f2fe793bbb936df107da0290c02587ed91c8c95365ea4e`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5474319_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,735,326 certified integers**, continuous prefix **5,474,476**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The branch composition was **one direct cube-descent branch, two inverted branches, and 76 main-field branches**. Direct descent completed eight cases with no unresolved class, and the two inverted branches were fully excluded, matching `inverted=2`. The remaining 76 branches still required the complete main-field path. The coverage diagnostic only explains this structure and was not used as a certificate. See section 8.321 of the Chinese guide for exact paths and hashes.


### Complete proof for 5474477 with a 2 GB field initialization

The independent complete proof for `5474477` finished in approximately **477.506 seconds**, with `reused_existing=false`. It returned `base=76,strong=50,ne=605,after=0,inverted=0,time=473182`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5474477` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `16bb78ef1cdbd5d54d57460262980451d51a2a9c8c035a5f284b1ddbbcae8f64`; the log SHA-256 is `6964a1f794d10102468adec9b84a2199a6bf82d2b998a8000a248a878ecab06a`. The `thueinit` stack grew to 2,048,000,000 bytes, confirming that this example needed to pass the old 1 GB limit. The 8 GB setting remains only a maximum allowance.

Independent acceptance produced `5474477_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,735,359 certified integers**, continuous prefix **5,474,480**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

All **50 strong branches required the main number field**. None had a direct cube-descent or inverted alternative, matching `inverted=0`. Thus the existing descent routes cannot bypass this integer's 2 GB initialization. The coverage diagnostic was not a certificate. See section 8.322 of the Chinese guide for exact paths and hashes.


### Complete proof for 5474481 with two inverted branches

The independent complete proof for `5474481` finished in approximately **375.466 seconds**, with `reused_existing=false`. It returned `base=77,strong=45,ne=144,after=0,inverted=2,time=374311`, a unique success marker, a unique matching completion marker, and no solutions. Thus **`5474481` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `ba417d23e8c783121d0d356abd145942a8b61d4fb25f6473516f3bde739315ba`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5474481_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,736,282 certified integers**, continuous prefix **5,474,686**, 26 witnesses, and `complete=false`; the subsequent global read confirmed 23 non-cube good integers and no conflicts.

The branch composition was **one direct cube-descent branch, two inverted branches, and 42 main-field branches**. Direct descent completed eight cases with no unresolved class, and the two inverted branches were fully excluded, matching `inverted=2`. The remaining 42 branches still required the complete main-field path. Other paths independently increased the certified count during the same period. The coverage diagnostic was not a certificate. See section 8.323 of the Chinese guide for exact paths and hashes.


### Complete proof for 5474687 with direct descent at D=64

The independent complete proof for `5474687` finished in approximately **368.020 seconds**, with `reused_existing=false`. It returned `base=90,strong=73,ne=454,after=0,inverted=0,time=366468`, with unique success and completion markers and no solutions. Thus **`5474687` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `95b01bba07953ac52303a1072e45d4eb7bf3bb6493079b9f0f45ec26f07ffc47`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5474687_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,736,323 certified integers**, continuous prefix **5,474,998**, 26 witnesses, and `complete=false`, with 23 non-cube good integers and no conflicts subsequently confirmed.

The 73 strong branches comprised one `$D=64=4^3$` direct cube-descent branch and 72 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.324 of the Chinese guide.

### Complete proof for 5474999 with direct descent at D=125

The parallel complete proof for `5474999` finished in approximately **243.658 seconds**, with `reused_existing=false`. It returned `base=111,strong=73,ne=699,after=0,inverted=0,time=242813`, with unique success and completion markers and no solutions. Thus **`5474999` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `93a58633a65c70046d3bc9c0eaec1de75bf5d020786b3ba0b16ed43eade6af0a`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5474999_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,736,324 certified integers**, continuous prefix **5,475,088**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

Here the 73 strong branches comprised one `$D=125=5^3$` direct cube-descent branch and 72 main-field branches, again with no inverted alternative. Direct descent completed six cases with no unresolved class. These two overlapping tasks were validated and merged separately, adding exactly one certification each without double counting. They also demonstrate that direct cube descent is not restricted to `$D=8$`; the actual `delta` and complete branch coverage must be recorded. See section 8.325 of the Chinese guide.


### Complete proof for 5475089

The independent complete proof for `5475089` finished in approximately **264.509 seconds**, with `reused_existing=false`. It returned `base=46,strong=46,ne=115,after=0,inverted=0,time=263088`, with unique success and completion markers and no solutions. Thus **`5475089` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `adbdc5ad784967299cac3e71abbf1f7aab71fcf82a99f19016c0dbe1b1320450`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5475089_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,736,373 certified integers**, continuous prefix **5,475,790**, 26 witnesses, and `complete=false`, with 23 non-cube good integers and no conflicts subsequently confirmed.

The 46 strong branches comprised one `$D=8$` direct cube-descent branch and 45 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.326 of the Chinese guide.

### Complete proof for 5475791 and a rank-zero curve inside direct descent

The parallel complete proof for `5475791` finished in approximately **272.022 seconds**, with `reused_existing=false`. It returned `base=110,strong=82,ne=1234,after=0,inverted=0,time=268718`, with unique success and completion markers and no solutions. Thus **`5475791` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `cedfad2efe02425a9932a47b615dca934bd1d11cd5df4c9dd01530257a351eb4`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5475791_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,736,382 certified integers**, continuous prefix **5,476,140**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. Other paths subsequently increased the global count to 5,738,633; those additions are not attributed to this single proof.

The 82 strong branches comprised one `$D=8$` direct cube-descent branch and 81 main-field branches. Direct descent completed six cases with no unresolved class. One case used the Mordell curve `$K=3$`, with `rank_data=[0,0,0,[]]`: exact rank zero and trivial torsion, hence no integral point. The remaining 81 main-field branches were still necessary, and `inverted=0`. The diagnostic was not a certificate.

Both tasks started together and finished independently. They were separately validated, adopted, and merged, adding exactly one certification each. Parallelism reduces the wall time spent waiting for both results but changes no mathematical coverage requirement. See section 8.327 of the Chinese guide.


### Complete proof for 5476141 with direct descent at D=27

The independent complete proof for `5476141` finished in approximately **232.224 seconds**, with `reused_existing=false`. It returned `base=455,strong=310,ne=23670,after=0,inverted=2,time=231529`, with unique success and completion markers and no solutions. Thus **`5476141` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `6bbaa9c0ebbe25bbdca35672c8e8ca0260f0103bbffe87ac4ab4974cebe68ff1`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5476141_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,738,650 certified integers**, continuous prefix **5,476,432**, 26 witnesses, and `complete=false`, with 23 non-cube good integers and no conflicts subsequently confirmed.

The 310 strong branches comprised one `$D=27=3^3$` direct cube-descent branch, two inverted branches, and 307 main-field branches. Direct descent completed four cases with no unresolved class, and both inverted branches were fully excluded, matching `inverted=2`. The diagnostic was not a certificate. See section 8.328 of the Chinese guide.

### Complete proof for 5476433 and parallel atomic admission

The parallel complete proof for `5476433` finished in approximately **235.131 seconds**, with `reused_existing=false`. It returned `base=257,strong=171,ne=2357,after=0,inverted=0,time=234193`, with unique success and completion markers and no solutions. Thus **`5476433` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `d274812b9d73ea560011c2b8f7af8da953381c8847deafcf7d22b0566deb74c2`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5476433_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,738,659 certified integers**, continuous prefix **5,476,798**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 171 strong branches comprised one `$D=8$` direct cube-descent branch and 170 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`.

Both proofs in this pair underwent independent validation and `adopt()` concurrently. The shared checkpoint lock then serialized the atomic merges. Each log records `accepted_rows=1`, `newly_certified_n=1`, and no rejected candidates, confirming that concurrent completion does not double-count or overwrite evidence. See section 8.329 of the Chinese guide.


### Complete proof for 5476799 and the rank-zero curve in direct descent

The independent complete proof for `5476799` finished in approximately **392.953 seconds**, with `reused_existing=false`. It returned `base=224,strong=145,ne=3841,after=0,inverted=0,time=388306`, with unique success and completion markers and no solutions. Thus **`5476799` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `7742a0e823d56db816884a394a2c840780e7e29866e8019ff5e8ef1e07f5bc39`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5476799_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,738,700 certified integers**, continuous prefix **5,477,080**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 145 strong branches comprised one `$D=8$` direct cube-descent branch and 144 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class. One case used the Mordell curve `$K=3$`, with exact rank zero and trivial torsion (`rank_data=[0,0,0,[]]`). The remaining 144 main-field branches were still necessary, and `inverted=0`. The diagnostic was not a certificate. See section 8.330 of the Chinese guide for exact paths and hashes.


### Complete proof for 5477081 with 251 main-field branches

The independent complete proof for `5477081` finished in approximately **522.637 seconds**, with `reused_existing=false`. It returned `base=907,strong=251,ne=31518,after=0,inverted=0,time=512949`, with unique success and completion markers and no solutions. Thus **`5477081` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `65b948fcf81efa7765f45f24a87aecfa7ff38c3ee903189c1600af22ac7c56d7`; the log SHA-256 is `38a6ace2d83a17947094f7d72b9943f399136f11e79fde9b86a5d9553765ec15`. The `thueinit` stack grew to 2,048,000,000 bytes, so this example required more than the old 1 GB limit. The 8 GB setting is only a maximum allowance.

Independent acceptance produced `5477081_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,741,724 certified integers**, continuous prefix **5,477,232**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. Other paths also increased the certified total during this period and are not credited to this single proof.

All **251 strong branches required the main number field**, with no direct cube-descent or inverted alternative. The existing descent routes therefore cannot bypass this integer's 2 GB initialization. The coverage diagnostic was not a certificate. See section 8.331 of the Chinese guide for exact paths and hashes.


### Complete proof for 5478383 beyond the current continuous prefix

The independent complete proof for `5478383` finished in approximately **440.246 seconds**, with `reused_existing=false`. It returned `base=351,strong=84,ne=9306,after=0,inverted=0,time=435745`, with unique success and completion markers and no solutions. Thus **`5478383` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `3ed7ae6aa18062e9ec534cd21bf89ee29de1d9fbbcda4ad8bb0000c1e6b17edc`; the log SHA-256 is `1906fcd7f439eaf7b5aa0ad64e49c601b782cfaff819f6e71bba2e455214d572`. Independent acceptance produced `5478383_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection.

The checkpoint had **5,741,781 certified integers**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`, and explicitly contains `5478383`. Its continuous prefix nevertheless remained **5,477,232**, because the earlier integer `5477233` was still unresolved. A certified integer beyond the first gap is not the same as a continuous prefix advance.

The 84 strong branches comprised one `$D=8$` direct cube-descent branch and 83 main-field branches. Direct descent completed six cases with no unresolved class, including the `$K=3$` Mordell curve with exact rank zero and trivial torsion. The remaining 83 main-field branches were still necessary, and `inverted=0`. The diagnostic was not a certificate. See section 8.332 of the Chinese guide for exact paths and hashes.


### Ideal-class D=8 branch certificate for 5477233 and start of full branch coverage

For `5477233`, a direct-descent class involving `$K=810002196079803$` had rank-one data but no generator, so it remained unresolved. The general solver then entered the `$D=8$` Thue fallback without completing. Neither the descent residue nor the long-running partial output was a whole-integer proof.

An independent ideal-class/CRT generation completed in approximately **198.501 seconds**. It found two norm ideals, both principal, and CRT over 206 split primes left only the rational representative 2. The maximal-order basis is `$[1,x,x^2]$`. Independent cache replay and branch certification took approximately **176.665 seconds** and confirmed `CACHE_REPRESENTATIVES 2`, `PRINCIPAL_IDEAL_SETS_EQUAL 2 2`, `CRT_SURVIVORS 206 [2]`, `NO_PRIMITIVE_SOLUTION`, and `AFTER`.

The branch certificate is `certificates/ideal_gcd_5477233_D8.json`. Its cache SHA-256 is `e2dd74cbed6da77c16d24aca592a138106c6ec30c3add6984151a0339edc3ea6`, replay SHA-256 is `73983a4f1c6e0c861d3249d7d207b09c468bc1d4f063c377a397e14fb01c7c1f`, and replay-log SHA-256 is `816dccdb39be63d671297f699cce331925114769e36611af1ffa4afeb947213a`. It explicitly has `whole_integer_certificate=false`: **only the `$D=8$` branch is proved to have no primitive solution**.

A validated exhaustive scan found 56 exact branches, with `base=103,strong=56,ne=188,after=1,time=169801`. The remaining **55 branches** are now being solved with four workers in groups of eight, excluding only `$D=8$`. After that queue started, the redundant general task, which had spent approximately 939.996 seconds without completing `$D=8$`, was stopped and its old GP child processes were cleaned up. Its partial output is not used.

The integer `5477233` remains unresolved until all 55 branches finish and `certify_ideal_gcd_composite.py --n 5477233 --D 8` verifies exact nonoverlapping coverage. No whole-integer speedup ratio is claimed by comparing a completed branch with an incomplete general run. See section 8.333 of the Chinese guide for exact paths and boundaries.


### Complete 56-branch proof for 5477233

The 55 remaining branches for `5477233` completed in seven groups with four workers, taking approximately **326.165 seconds** of queue wall time. Every branch had a clean log and an empty solution set, with `unresolved=[]`. The composite certifier rechecked the exact exclusion, exhaustive coverage, all branch outputs, cache, scripts, and hashes, then produced:

`SEARCH_OK 5477233 base=103 strong=56 covered=56 thue_solved=55 ideal_crt_gcd=1 after=0 time=1129143`

Thus **`5477233` is bad**. The reported time is the sum of branch GP times, not four-worker wall time. The accepted proof is `work/forward_cuberoot/thue_retries/000547/5477233_fullIdealGCD.txt`, SHA-256 `a25c8c7d8b345a1d8bbac60bcbadb972337ea02f0a707445022dcabbb724d0a4`. The synthesis certificate is `certificates/ideal_gcd_split_5477233.json`, SHA-256 `8e46379adefbf5d2132fd936d3363ae0be47a67f525c181bbd394ec7b382712a`.

Independent acceptance produced `5477233_INDEPENDENT_BADNESS_PROOF_OK`, revalidating all 56 branches, the 55-plus-one composition, output and certificate hashes, the empty solution set, and every `retry_actions()` action. The continuous collector admitted the proof before the targeted merge. The targeted command therefore returned `CANDIDATES_REVALIDATED_NO_CHECKPOINT_CHANGE`, skipped one unchanged certified source, accepted zero rows, and did not commit a duplicate.

The unified checkpoint had **5,744,613 certified integers**, continuous prefix **5,478,718**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix joined intervals already certified by other paths, including `5478383`; those integers are not all credited to this composite proof.

Measured stage times were approximately 198.501 seconds for ideal generation, 176.665 for replay and branch certification, 170.689 for the coverage scan, and 326.165 for the 55-branch queue. They overlapped and cannot be summed into a single wall time or compared as a whole-integer speedup against the incomplete 939.996-second general run. The conclusion depends only on complete branch coverage, never on that stopped run's partial output. See section 8.334 of the Chinese guide.


### Complete proof for 5479751 beyond the current prefix

The parallel complete proof for `5479751` finished in approximately **263.676 seconds**, with `reused_existing=false`. It returned `base=231,strong=120,ne=1194,after=0,inverted=0,time=262380`, with unique success and completion markers and no solutions. Thus **`5479751` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `88dd5c19af10572688c2054de1283ae1a9c207879fe6b3468fd1c9b4e85c64b4`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5479751_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,744,670 certified integers**, continuous prefix **5,478,718**, 26 witnesses, and `complete=false`, with 23 non-cube good integers and no conflicts subsequently confirmed.

The prefix did not advance because the earlier integer `5478719` was still running. `5479751` is certified in the unified intervals, but its proof cannot replace the first unresolved integer.

The 120 strong branches comprised one `$D=8$` direct cube-descent branch and 119 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.335 of the Chinese guide for exact paths and hashes.


### Complete proof for 5478719 with a 2 GB field initialization

The independent complete proof for `5478719` finished in approximately **667.252 seconds**, with `reused_existing=false`. It returned `base=152,strong=95,ne=2163,after=0,inverted=0,time=662744`, with unique success and completion markers and no solutions. Thus **`5478719` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `9a969785d3d619b6761d1af61f9062736027c853e2cb70c66669be81e4640a55`; the log SHA-256 is `6633eca8aef6ccfe522504acf7555544758ce43e15cd91609c29cc2df7c156b2`. The `thueinit` stack grew to 2,048,000,000 bytes; the 8 GB setting is only a maximum allowance. Independent acceptance produced `5478719_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,747,219 certified integers**, continuous prefix **5,479,822**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix joined the earlier certified `5479751`.

The 95 strong branches comprised one `$D=8$` direct cube-descent branch and 94 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.336 of the Chinese guide.

### Complete proof for 5479823

The parallel complete proof for `5479823` finished in approximately **388.341 seconds**, with `reused_existing=false`. It returned `base=83,strong=83,ne=551,after=0,inverted=0,time=385324`, with unique success and completion markers and no solutions. Thus **`5479823` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `bdf09fd1aaf482f5e7f5823bd3f6b62b940aeeece6e4229e9cbe376348ac45d7`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5479823_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,747,236 certified integers**, continuous prefix **5,479,920**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 83 strong branches comprised one `$D=8$` direct cube-descent branch and 82 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.337 of the Chinese guide.


### Complete proof for 5480591 beyond the current prefix

The parallel complete proof for `5480591` finished in approximately **290.670 seconds**, with `reused_existing=false`. It returned `base=80,strong=47,ne=393,after=0,inverted=0,time=289444`, with unique success and completion markers and no solutions. Thus **`5480591` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `f8df6004281d5ee90d5fea18507add21ef98f7aadf412a8e10aacc1d4556a983`; the log SHA-256 is `1906fcd7f439eaf7b5aa0ad64e49c601b782cfaff819f6e71bba2e455214d572`. Independent acceptance produced `5480591_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,747,277 certified integers**, continuous prefix **5,479,920**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The prefix did not advance because the earlier integer `5479921` was still in its complete `$D=8$` Thue fallback. `5480591` is certified in the unified intervals, but its proof cannot replace the first unresolved integer.

The 47 strong branches comprised one `$D=8$` direct cube-descent branch and 46 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.338 of the Chinese guide for exact paths and hashes.


### Complete proof for 5481407 beyond the current prefix

The parallel complete proof for `5481407` finished in approximately **265.354 seconds**, with `reused_existing=false`. It returned `base=73,strong=73,ne=642,after=0,inverted=0,time=262739`, with unique success and completion markers and no solutions. Thus **`5481407` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `20b7fda1de7047a5e1fe9ed5508ec31a779870557cb58c3668fd46e2e5e99f86`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5481407_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,749,910 certified integers**, continuous prefix **5,479,920**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The prefix did not advance because the earlier integer `5479921` was still in its complete fallback. The 73 strong branches comprised one `$D=8$` direct cube-descent branch and 72 main-field branches. Direct descent completed six cases with no unresolved class, including the `$K=3$` curve with exact rank zero and trivial torsion. The remaining 72 main-field branches were still necessary, and `inverted=0`. The diagnostic was not a certificate. See section 8.339 of the Chinese guide.


### Ideal/CRT proof beyond a power integral basis for 5479921

The maximal-order basis for `5479921` is `$[1,x,(x^2+x+1)/3]$`, not `$[1,x,x^2]$`. An isolated experimental script changed only the basis marker, leaving ideal enumeration, principality, norm checks, CRT, and primitivity checks byte-identical. Generation and independent replay both found two norm ideals, both principal, with CRT over 206 split primes leaving only the rational representative 2.

The primitivity argument does not require a power basis. If `$\alpha^3=n$`, then `$\beta=p+q\alpha$` is always an algebraic integer, so `$(\beta)$` belongs to the target principal-ideal set. Exhaustive target ideals and norm-$D$ generators are checked. CRT with powers of the fundamental unit handles all unit associates. If only `$\delta=2$` survives, then `$\beta/2$` is an algebraic integer, forcing both `$p/2$` and `$q/2$` to be integers and contradicting `$\gcd(p,q)=1$`. Missing ideals, inconsistent principal coverage, nonrational survivors, or norm errors must all reject the proof; simply deleting a guard is not enough.

The new `experiments/certify_ideal_gcd_general_basis.py` binds generation and replay scripts to their exact restricted sources and checks both raw outputs, cache, actual basis, ideal and representative counts, clean logs, and survivors. Its SHA-256 is `d0ae4ded5ed332cfde19b94161ca72196f31273e0a4015b7a1013efe94419adc`. The composite certifier merely accepts an optional `case_validator`; its default remains the old validator, and `work/ideal_gcd_5477233_default_validator_recheck.log` confirms the old path is unchanged.

An initial validator-only failure was caused by treating `CACHE_REPRESENTATIVES 2` as a marker without parameters. It was corrected to exact-or-space-prefixed matching and the existing replay passed without another GP run. The branch record explicitly has `power_integral_basis=false` and `whole_integer_certificate=false`. Cache SHA-256 is `946e6540e6e3034dca8bd1f780790b8dcf5db3586a7d1c8eb2389b57d2f673d1`; replay SHA-256 is `1910944e3235db93c9adf51667c3d9ff2e6b784c49f69413304fe34085549530`.

A validated scan found **197 exact branches**, with `base=671,ne=5801,after=3,time=69532`, so **196 branches remain after `$D=8$`**, not a number inferred from partial output. The queue is running with four workers; the first six groups, 48 branches, were complete with empty solution sets at the recorded snapshot. The redundant general task was stopped after the queue started, and its incomplete 1090.577-second output is not used. `5479921` remains unresolved until every remaining branch and the general-basis composite check finish. See section 8.340 of the Chinese guide.


### Complete proof for 5481473 with two direct-descent branches

The parallel complete proof for `5481473` finished in approximately **247.195 seconds**, with `reused_existing=false`. It returned `base=113,strong=83,ne=466,after=0,inverted=0,time=245755`, with unique success and completion markers and no solutions. Thus **`5481473` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `b8b3757fd5266c4778f2aadbd3123902c6f8ca63c7b58709972aa1f990801eb9`; the log SHA-256 is `7962c5c8fd121b593595be002bdecf86a2156ff446232d09488dff4ee9f7cc17`. Independent acceptance produced `5481473_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,749,935 certified integers**, continuous prefix **5,479,920**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 83 strong branches comprised **two direct cube-descent branches** and 81 main-field branches. Direct descent completed six cases each with `delta=2` and `delta=8`, corresponding to `$D=8=2^3$` and `$D=512=8^3$`, with no unresolved class. The remaining 81 main-field branches were still necessary, and `inverted=0`. The diagnostic was not a certificate. See section 8.341 of the Chinese guide for exact paths and hashes.


### Complete proof for 5482049 with 611 strong branches

The parallel complete proof for `5482049` finished in approximately **217.259 seconds**, with `reused_existing=false`. It returned `base=1367,strong=611,ne=5005,after=0,inverted=0,time=216524`, with unique success and completion markers and no solutions. Thus **`5482049` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `7289d7e5e1625d77c8521a57cd0b2fa152d135bc2045a6137156b9ec5c3d67c5`; the log SHA-256 is `7962c5c8fd121b593595be002bdecf86a2156ff446232d09488dff4ee9f7cc17`. Independent acceptance produced `5482049_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,752,738 certified integers**, continuous prefix **5,479,920**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The prefix did not advance because the earlier integer `5479921` was still unresolved. The 611 strong branches comprised one `$D=8$` direct cube-descent branch and **610 main-field branches**, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.342 of the Chinese guide for exact paths and hashes.


### Complete 197-branch proof for 5479921 with three ideal branches

The validated scan for `5479921` found 197 exact branches. The final proof combines **194 ordinary Thue branches with three non-power-basis ideal/CRT branches, `$D=8,27,216$`**, and has no solutions. Thus **`5479921` is bad**:

`SEARCH_OK 5479921 base=671 strong=197 covered=197 thue_solved=194 ideal_crt_gcd=3 after=0 time=1402574`

The time is a sum of branch GP times, not wall time. The accepted proof is `work/forward_cuberoot/thue_retries/000547/5479921_fullIdealGCD.txt`, SHA-256 `25174b99cc851453bdbf08d3b9ced72f08dbee070b9844f107f401ba4cec7100`; the synthesis certificate is `certificates/ideal_gcd_split_5479921.json`, SHA-256 `989b4c8565119cf69e2665212d571272155986043dcba49d8428ef0261bd8860`.

All three ideal branches use the maximal-order basis `$[1,x,(x^2+x+1)/3]$` and independent generation and replay. `$D=8$` has two principal target ideals and survivor 2, `$D=27$` has four and survivor 3, and `$D=216$` has eight and survivor 6. Each uses 206 split primes. The generation times were approximately 106.136, 122.321, and 240.244 seconds respectively.

The basis-independent contradiction is that every `$p+q\alpha$` defines a target principal ideal. If all its unit associates are reduced by CRT to `$\delta$`, then both `$p$` and `$q$` are divisible by `$\delta$`, contradicting primitivity. Ideal coverage, norms, unit associates, and survivors must all be checked; an ideal list or nonempty CRT output alone is insufficient.

The 194 ordinary branches comprise 188 proofs reused from 24 earlier groups and six newly solved branches in one group. The new group took approximately **56.315 seconds**, with `base=strong=6,ne=159,after=0,time=55715` and no solutions. Independent acceptance produced `5479921_INDEPENDENT_BADNESS_PROOF_OK`. The continuous collector admitted the proof first, so the targeted merge skipped one unchanged source and committed no duplicate. After `5482689` was merged, the continuous prefix reached **5,483,408**, with 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The existing composite certifier only gained an optional `case_validator`; its default behavior is unchanged and was rechecked. The new validator pins restricted generation and replay sources and maps the default and canonical cache names explicitly. Its current SHA-256 is `5b4844bb970670e8b403ec39960c346581b0de7fa67dd4344e89d1324b2defed`. A dedicated `ideal_gcd_general_basis_5479921_complete_badness` regression has been added; full `make smoke` results must be read from `work/ideal_gcd_general_basis_full_regression.log`, not assumed in advance. See section 8.343 of the Chinese guide.

### Complete proof for 5482689

The parallel complete proof for `5482689` finished in approximately **344.849 seconds**, with `reused_existing=false`. It returned `base=22,strong=22,ne=161,after=0,inverted=0,time=343242`, with unique success and completion markers and no solutions. Thus **`5482689` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `e04fd8a32bb4d6c92f782c9ecc38a81a0e416156c3e1a59dd0dd45c302068731`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5482689_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,752,788 certified integers**, continuous prefix **5,483,408**, 26 witnesses, and `complete=false`, with 23 non-cube good integers and no conflicts subsequently confirmed.

The 22 strong branches comprised one `$D=8$` direct cube-descent branch and 21 main-field branches, with no inverted alternative. Direct descent completed eight cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.344 of the Chinese guide.


### Complete proof for 5483409 and prefix advancement

The independent complete proof for `5483409` finished in approximately **238.506 seconds**, with `reused_existing=false`. It returned `base=53,strong=53,ne=1761,after=0,inverted=0,time=237782`, with unique success and completion markers and no solutions. Thus **`5483409` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `5a4dede480efa04185a85a245ea7c74782de7540c1ef2e0e6768012f4b68510f`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5483409_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,755,499 certified integers**, continuous prefix **5,483,758**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 53 strong branches comprised one `$D=8$` direct cube-descent branch and 52 main-field branches, with no inverted alternative. Direct descent completed eight cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.345 of the Chinese guide for exact paths and hashes.


### Complete proof for 5483759 with 341 strong branches

The independent complete proof for `5483759` finished in approximately **496.810 seconds**, with `reused_existing=false`. It returned `base=341,strong=341,ne=8867,after=0,inverted=0,time=486940`, with unique success and completion markers and no solutions. Thus **`5483759` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `83daebb8a8a82f12be4d6348e1fd9fdd1c9dfabe5222cb30f6e2957534b4c025`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5483759_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,755,524 certified integers**, continuous prefix **5,483,998**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 341 strong branches comprised one `$D=8$` direct cube-descent branch and 340 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.346 of the Chinese guide.

### Complete proof for 5483999 with direct descent at D=125

The parallel complete proof for `5483999` finished in approximately **252.792 seconds**, with `reused_existing=false`. It returned `base=255,strong=129,ne=1682,after=0,inverted=0,time=250343`, with unique success and completion markers and no solutions. Thus **`5483999` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `c6e9686f0dad478f5d01a0f07fc098c3df65825d5f0512b18d76ff672f910985`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5483999_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,755,541 certified integers**, continuous prefix **5,485,312**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 129 strong branches comprised one `$D=125=5^3$` direct cube-descent branch and 128 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.347 of the Chinese guide.


### Full general-basis regression passes and proof for 5485457

The full project regression for the new general-basis route has completed successfully. `work/ideal_gcd_general_basis_full_regression.log` explicitly contains `ideal_gcd_general_basis_5479921_complete_badness: true` and `ALL_PARI_REGRESSIONS_PASSED`. Internal time was approximately **976.905 seconds**, and tool wall time was approximately **978.799 seconds**. The log SHA-256 is `373dd350e41e6f2b6d60a619385abfaee56e67bd1dba76bff7fd020c97b17d52`. Both actual cube-descent checks returned `DESCENT_ACTUAL_SOLUTIONS_OK 31` and `DESCENT_ACTUAL_SOLUTIONS_OK 43`, and the device-redaction scan passed. The default composite certifier, the older 9128209 proof, the new general-basis validator, and the final 197-branch composition were all rechecked.

The parallel complete proof for `5485457` finished in approximately **226.184 seconds**, with `reused_existing=false`. It returned `base=36,strong=36,ne=100,after=0,inverted=0,time=224629`, with unique success and completion markers and no solutions. Thus **`5485457` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `38bc2db73583d5e8c00743f057d82d5775df9cd79a12f98bde8b1399c0a97faa`; the log SHA-256 is `7962c5c8fd121b593595be002bdecf86a2156ff446232d09488dff4ee9f7cc17`. Independent acceptance produced `5485457_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,758,275 certified integers**, continuous prefix **5,485,312**, 26 witnesses, and `complete=false`, with 23 non-cube good integers and no conflicts subsequently confirmed.

The 36 strong branches comprised one `$D=8$` direct cube-descent branch and 35 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.348 of the Chinese guide for exact paths and hashes.


### Complete proof for 5485313 and prefix advancement

The independent complete proof for `5485313` finished in approximately **360.055 seconds**, with `reused_existing=false`. It returned `base=107,strong=69,ne=784,after=0,inverted=0,time=358199`, with unique success and completion markers and no solutions. Thus **`5485313` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `efc6c1379aad80c4603de72d4a91045ccb781d7ea83022fadda48adc2c522c37`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5485313_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,758,308 certified integers**, continuous prefix **5,486,108**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 69 strong branches comprised one `$D=8$` direct cube-descent branch and 68 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.349 of the Chinese guide for exact paths and hashes.


### Complete proof for 5486207 with direct descent at D=64

The parallel complete proof for `5486207` finished in approximately **225.575 seconds**, with `reused_existing=false`. It returned `base=383,strong=210,ne=3223,after=0,inverted=0,time=224873`, with unique success and completion markers and no solutions. Thus **`5486207` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `31f43c66c48e936918a6756a3fa32fce6d14455c5a4622edb6094ac53c94175e`; the log SHA-256 is `7962c5c8fd121b593595be002bdecf86a2156ff446232d09488dff4ee9f7cc17`. Independent acceptance produced `5486207_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,758,341 certified integers**, continuous prefix **5,486,108**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`.

The 210 strong branches comprised one `$D=64=4^3$` direct cube-descent branch and 209 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.350 of the Chinese guide.

### Complete proof for 5486109 with a 2 GB initialization and one inverted branch

The independent complete proof for `5486109` finished in approximately **471.081 seconds**, with `reused_existing=false`. It returned `base=73,strong=73,ne=1570,after=0,inverted=1,time=467528`, with unique success and completion markers and no solutions. Thus **`5486109` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `03d40413f50e94a7a56c03d4a62dedb355c69f32a0a045fa1447c4f00e09de57`; the log SHA-256 is `38a6ace2d83a17947094f7d72b9943f399136f11e79fde9b86a5d9553765ec15`. The `thueinit` stack grew to 2,048,000,000 bytes; the 8 GB setting is only a maximum allowance.

Independent acceptance produced `5486109_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,758,350 certified integers**, continuous prefix **5,489,500**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix joined earlier proofs including `5486207`.

The 73 strong branches comprised one inverted-available branch and 72 main-field branches, with no direct cube-descent alternative. The final `inverted=1` matches the diagnostic, but the other 72 branches still required the complete main-field path. The diagnostic was not a certificate. See section 8.351 of the Chinese guide.

### Complete proof for 5489501 with direct descent at D=125

The parallel complete proof for `5489501` finished in approximately **229.739 seconds**, with `reused_existing=false`. It returned `base=55,strong=41,ne=53,after=0,inverted=0,time=228921`, with unique success and completion markers and no solutions. Thus **`5489501` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `4a9b61362ffb2665fb6954143461956e0ce19dee7ab21a89c4b9a0385d40073c`; the log SHA-256 is `7962c5c8fd121b593595be002bdecf86a2156ff446232d09488dff4ee9f7cc17`. Independent acceptance produced `5489501_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,761,211 certified integers**, continuous prefix **5,489,638**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,489,500** to **5,489,638**.

The 41 strong branches comprised one `$D=125=5^3$` direct cube-descent branch and 40 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.352 of the Chinese guide for exact paths and hashes.

### Complete proof for 5489639 with two inverted branches

The independent complete proof for `5489639` finished in approximately **334.720 seconds**, with `reused_existing=false`. It returned `base=611,strong=295,ne=44192,after=0,inverted=2,time=333367`, with unique success and completion markers and no solutions. Thus **`5489639` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `b087dbf1595728b52f092701a0d7aef9b170bd88916c3109feba7092f435540c`; the log SHA-256 is `813b87765b7249f51a1e06a207062d9f037eccfc8b7943c6742fc2f28e0dd1da`. Independent acceptance produced `5489639_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,761,220 certified integers**, continuous prefix **5,489,920**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,489,638** to **5,489,920**.

The 295 strong branches comprised one `$D=27=3^3$` direct cube-descent branch, two inverted-available branches, and 292 main-field branches. Direct descent completed two cases with no unresolved class. The final `inverted=2` matches the diagnostic, but the other 292 branches still required the complete main-field path. The diagnostic was not a certificate. See section 8.353 of the Chinese guide for exact paths and hashes.

### Complete proof for 5489921 with 212 strong branches

The parallel complete proof for `5489921` finished in approximately **268.696 seconds**, with `reused_existing=false`. It returned `base=255,strong=212,ne=935,after=0,inverted=0,time=267460`, with unique success and completion markers and no solutions. Thus **`5489921` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `45b2e8900a461c814d3b5a018b83c8f59937fd6e366e3d99183930b79a1b4277`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5489921_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,761,269 certified integers**, continuous prefix **5,491,000**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,489,920** to **5,491,000**.

The 212 strong branches comprised one `$D=8$` direct cube-descent branch and 211 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.354 of the Chinese guide for exact paths and hashes.

### Complete proof for 5491001 with direct descent at D=125

The parallel complete proof for `5491001` finished in approximately **265.486 seconds**, with `reused_existing=false`. It returned `base=231,strong=82,ne=2253,after=0,inverted=0,time=264809`, with unique success and completion markers and no solutions. Thus **`5491001` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `0700767c4e6b5f2754b7fc90bc7f813fef94e746221ffec56f21e2e804c208ad`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5491001_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,761,270 certified integers**, continuous prefix **5,491,216**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,491,000** to **5,491,216**.

The 82 strong branches comprised one `$D=125=5^3$` direct cube-descent branch and 81 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.355 of the Chinese guide for exact paths and hashes.

### Complete proof for 5491217 with 11 strong branches

The parallel complete proof for `5491217` finished in approximately **215.898 seconds**, with `reused_existing=false`. It returned `base=15,strong=11,ne=61,after=0,inverted=0,time=214621`, with unique success and completion markers and no solutions. Thus **`5491217` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `06f05a2df86289326a35059f283f0c412502c7e221dc6950cea1b5cbcc75dcd1`; the log SHA-256 is `3d30e053bd611119c15acdf214b7ecaaa6f4bdbf736f5af05168542d160927f7`. Independent acceptance produced `5491217_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,763,867 certified integers**, continuous prefix **5,491,792**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,491,216** to **5,491,792**.

The 11 strong branches comprised one `$D=8$` direct cube-descent branch and 10 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.356 of the Chinese guide for exact paths and hashes.

### Complete proof for 5491793 and initialization timing

The parallel complete proof for `5491793` finished in approximately **217.539 seconds**, with `reused_existing=false`. It returned `base=69,strong=55,ne=419,after=0,inverted=0,time=216923`, with unique success and completion markers and no solutions. Thus **`5491793` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `0d570614ea8d30352fef169ef2cb1d9ca2554feb8abe64ca5ac36afcd904a52f`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5491793_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,763,868 certified integers**, continuous prefix **5,492,030**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,491,792** to **5,492,030**.

The 55 strong branches comprised one `$D=8$` direct cube-descent branch and 54 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.357 of the Chinese guide for exact paths and hashes.

The first `STAGE number_field 5491793 216475` marker occurred at 216.475 seconds, compared with approximately 217.539 seconds for the whole task. This measured initialization point motivates work on field reuse, same-kernel scheduling, and initialization itself; it does not justify claiming a speedup from additional modular filters. All 55 branches were still required for this proof.

### Complete proof for 5492033 with two inverted branches

The parallel complete proof for `5492033` finished in approximately **197.614 seconds**, with `reused_existing=false`. It returned `base=155,strong=103,ne=5562,after=0,inverted=2,time=196759`, with unique success and completion markers and no solutions. Thus **`5492033` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `6c156680aff088c612cc0351ddb3a75b0336780743c7531fbaf007f58b259aa0`; the log SHA-256 is `422e7328e28cf359ef21795d0aa1f02a32022d3b522d6d3e2c520b556c1cb640`. Independent acceptance produced `5492033_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,763,909 certified integers**, continuous prefix **5,492,030**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`. The prefix was held by the earlier unresolved integer `5492031`.

The 103 strong branches comprised one `$D=8$` direct cube-descent branch, two inverted-available branches, and 100 main-field branches. Direct descent completed six cases with no unresolved class. The final `inverted=2` matches the diagnostic, but the other 100 branches still required the complete main-field path. The diagnostic was not a certificate. See section 8.358 of the Chinese guide for exact paths and hashes.

### Complete proof for 5492031 with 105 strong branches

The parallel complete proof for `5492031` finished in approximately **506.318 seconds**, with `reused_existing=false`. It returned `base=157,strong=105,ne=1173,after=0,inverted=0,time=501003`, with unique success and completion markers and no solutions. Thus **`5492031` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `5950b6a3bd47c3431d546f5c90952b50e72ee4f256a6a734b5a3b700d943476d`; the log SHA-256 is `f98762b61351e73cad7cbd0fd27486991db0e4c0a74d90190095652e349c5d38`. Independent acceptance produced `5492031_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,763,926 certified integers**, continuous prefix **5,492,116**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`. The prefix joined the earlier proof for `5492033`.

The 105 strong branches comprised one `$D=8$` direct cube-descent branch and 104 main-field branches, with no inverted alternative. Direct descent completed eight cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.359 of the Chinese guide for exact paths and hashes.

### Complete proof for 5492117 with direct descent at D=343

The parallel complete proof for `5492117` finished in approximately **248.631 seconds**, with `reused_existing=false`. It returned `base=78,strong=50,ne=544,after=0,inverted=0,time=246810`, with unique success and completion markers and no solutions. Thus **`5492117` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `71c2bbbeffdc55ec2478ee8afef72bec8be0d4bd9e0a688c5f5235592d735729`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5492117_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,763,935 certified integers**, continuous prefix **5,492,394**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,492,116** to **5,492,394**.

The 50 strong branches comprised one `$D=343=7^3$` direct cube-descent branch and 49 main-field branches, with no inverted alternative. Direct descent completed six cases with no unresolved class, matching `inverted=0`. The diagnostic was not a certificate. See section 8.360 of the Chinese guide for exact paths and hashes.

### Complete proof for 5492395 with 407 strong branches

The parallel complete proof for `5492395` finished in approximately **367.712 seconds**, with `reused_existing=false`. It returned `base=917,strong=407,ne=82254,after=0,inverted=2,time=365412`, with unique success and completion markers and no solutions. Thus **`5492395` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `9c767b146dfd2b646469897df4c4c52836884d1f6df27c3f4860e64b8c84519d`; the log SHA-256 is `1906fcd7f439eaf7b5aa0ad64e49c601b782cfaff819f6e71bba2e455214d572`. Independent acceptance produced `5492395_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,766,710 certified integers**, continuous prefix **5,492,732**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`.

The 407 strong branches comprised one `$D=27=3^3$` direct cube-descent branch, two inverted-available branches, and 404 main-field branches. Direct descent completed four cases with no unresolved class. The final `inverted=2` matches the diagnostic, but the other 404 branches still required the complete main-field path. The diagnostic was not a certificate. See section 8.361 of the Chinese guide for exact paths and hashes.

### Complete proof for 5492733 with direct descent at D=4913

The parallel complete proof for `5492733` finished in approximately **334.556 seconds**, with `reused_existing=false`. It returned `base=113,strong=38,ne=746,after=0,inverted=2,time=330962`, with unique success and completion markers and no solutions. Thus **`5492733` is bad**.

The raw, archived, and adopted proofs are byte-identical, with SHA-256 `05e3b577eda1d4f1681a0291c62b7c961aae2f5adb0d6b942a89890a4e6f906a`; the log SHA-256 is `196f524d4c79b67a7313b6ccbe65954f9bf277ab87ba1df857d8f3694206ee51`. Independent acceptance produced `5492733_INDEPENDENT_BADNESS_PROOF_OK`. `adopt()` returned `newly_adopted=true`, and the merge accepted one new certification with no rejection. The checkpoint had **5,766,711 certified integers**, continuous prefix **5,492,800**, `good_n=23`, 26 witnesses, no conflicts, and `complete=false`. The prefix advanced from **5,492,732** to **5,492,800**.

The 38 strong branches comprised one `$D=4913=17^3$` direct cube-descent branch, two inverted-available branches, and 35 main-field branches. Direct descent completed eight cases with no unresolved class. The final `inverted=2` matches the diagnostic, but the other 35 branches still required the complete main-field path. The diagnostic was not a certificate. See section 8.362 of the Chinese guide for exact paths and hashes.

### Nonblocking collection and interval-based candidate reconstruction

The frontier scheduler now runs one collection at a time in the background instead of blocking proof dispatch during each global scan. Evidence locks, immutable snapshots, and atomic commits are unchanged. Collection failures remain errors in the report, never certificates.

A second bottleneck was that `unresolved_sample` could contain only the first gap. For example, it was `[5492395]` at prefix 5,492,394, leaving no candidate after that integer was assigned externally. `unresolved_candidates()` now reconstructs up to 100 gaps directly from `certified_intervals`, while preserving deferred-item exclusion, external-job deduplication, and local complete-proof checks. It does not turn gaps into evidence or relax any proof condition.

The completed nonblocking regression `work/frontier_async_collection_full_regression.log` contains `frontier_scheduler_nonblocking_collection: true` and `ALL_PARI_REGRESSIONS_PASSED`, took approximately **962.774 seconds internally**, and has SHA-256 `821941f0d9108c3bede12d9933543b7bc770071966e7a9258dc180aad84252c7`. The interval and nonblocking targeted tests also passed. The interval candidate scheduler has SHA-256 `deefee5ce4b4bf693d179db4b596054c4fc7cb7bb38edc6f38833707c54ca85b`; its full regression was still running when this section was written and must not be assumed to pass.

The redundant full scan interval is 1,800 seconds; the independent 30-second incremental collectors continue unchanged. An old scheduler was stopped only with no active proof or collector. A later redundant run of the already-certified `5492395` was stopped only after the original proof hash was rechecked. The two earlier reports were preserved under `work/frontier_continuous_reproof_pre_async.json` and `work/frontier_continuous_reproof_pre_interval_candidates.json`.

The first interval-based dispatch launched 22 new proofs, with two external targeted jobs filling all 24 compute slots and `collection_active=true`. The new integers are listed in section 8.363 of the Chinese guide. This confirms dispatch, not completion of those proofs.

### Class-number-one unconditional initialization pilot

`experiments/build_class1_field_pilot.py` derives exactly one main-field initialization change from the established 8 GB solver. Its SHA-256 is `e2a15f6032785a0de0cc99c594ec653f1a89988d631effdb1a09c9a34bc42180`; the derived solver has SHA-256 `7eb572dbd62b87b91636eb5d7c7abc422142a57a66d1c3c01a7c5863bd5b0937`. Inverted-field initialization is unchanged.

PARI 2.19 documents that the faster `thueinit(...,0)` generally assumes GRH, while flag 1 certifies unconditionally. Its `thue` conditions also state that, for a single irreducible rational factor and right-hand side other than `$a=\pm1$`, the result remains GRH-dependent when tentative `$h>1$` and `$R/0.2>1.5$`. The pilot therefore retains a fast field only when `$h=1$` or `$R\le0.3$`, and otherwise reruns `thueinit(x^3-d,1)`. It does not delete the guard or generalize class number one to every possible norm computation.

Both measured fields had class number one. Initialization for `5491217` took 113,845 ms, and for `5492033` took 115,879 ms. An earlier empty standard-input probe was not used; these records came from the same GP file-loading mechanism as the real solver, with return code zero and clean accepted logs.

The complete pair comparison `work/class1_field_pilot_pair.json` has SHA-256 `6acb56f17495bdc68f8168663b81ba94ea23a9693dc97ca720553104fe6d66f8`:

- `5491217` completed in approximately **113.403 seconds**, versus 215.898 seconds for the original complete task, a measured single-instance ratio of **1.903806**. Branch statistics and the empty solution set match. The derived proof has SHA-256 `47f03406c595df888dba81eda8f4420cb64d9eaf3ae0b7d44590952bf388214b`.
- `5492033` completed in approximately **126.035 seconds**, versus 197.614 seconds, a ratio of **1.567925**. Branch statistics and the empty solution set match. The derived proof has SHA-256 `fbd3c7bb452e726e12fcc01d0acac7a991b7f7bc81b88cca8c6e1b58370c2b87`.

`work/class1_field_pilot_pair_verification.log` independently rechecked sources, logs, markers, solutions, archives, and original branch statistics. Each proof used exactly one `$h=1$` fast-field marker and no strict fallback. These are two concurrent examples under background load, not a promised global speedup.

A separate full `bnfcertify` for `5491217` returned 1 after 105,117 ms. Its probe has SHA-256 `8084e8a73174fa22e9d7c5cd86da6c520f36da9359b5d3ba3d47afdbb0163a93`; see `work/class1_bnfcertify_5491217_verification.log`. The combined task took about 220.894 seconds, so the additional certification itself is not the speedup. The experiment concerns PARI's documented class-number-one unconditional special case.

The first 1,000 inputs produced all 11 expected witnesses, with 166 fast fields and 807 actual strict fallbacks. At the time of this initial experiment, the full known-good regression was still running and the derived solver had not replaced the running production solver. The completed follow-up audit appears below.

### Proofs for 5493377 and 5492801

The complete proof for `5493377` finished in approximately **269.975 seconds**, returning `base=140,strong=111,ne=1421,after=0,inverted=0,time=264695` with no solutions. Thus **`5493377` is bad**. Its 111 strong branches comprise one `$D=64=4^3$` direct cube-descent branch with six completed cases and 110 main-field branches. The proof has SHA-256 `b3417dbdd95158b536da0286bbcd25d11a0e8040c695bbe4dec53d46b4220645`; independent acceptance produced `5493377_INDEPENDENT_BADNESS_PROOF_OK`. The merged checkpoint had **5,766,768 certified integers**, prefix **5,492,800**, `good_n=23`, 26 witnesses, and no conflicts. See section 8.365 of the Chinese guide for exact paths and hashes.

The complete proof for `5492801` finished in approximately **430.726 seconds**, returning `base=682,strong=401,ne=23843,after=0,inverted=0,time=421087` with no solutions. Thus **`5492801` is bad**. Its 401 strong branches comprise three direct cube-descent branches, with `$D=8,343,2744$` and six completed cases each, plus 398 main-field branches. The proof has SHA-256 `c0f370dadd361a41de797008bd3e54ecea525bfd243fa7fc1501e98016a1bc36`; independent acceptance produced `5492801_INDEPENDENT_BADNESS_PROOF_OK`. The merged checkpoint had **5,766,769 certified integers**, prefix **5,494,608**, `good_n=23`, 26 witnesses, and no conflicts. See section 8.365 of the Chinese guide.

### Restored 23-good-integer and 26-witness regression baseline

The first class-number-one known-good run returned 24 witnesses, not 26. Direct comparison showed that `data/noncube_solutions.tsv` still contained only the older 21 non-cube good integers and 24 witnesses. It omitted the valid globally certified witnesses `$`(1997568,1108621,283954536)`$` and `$`(2249390,2984768,551564585)`$`. The earlier command therefore had not covered all 23 non-cube good integers, despite that phrase being used for it.

Both missing witnesses were independently found again by the derived solver. `work/class1_new_good_pair.json` completed in approximately **4.410 seconds**, with `1997568` taking 3.320 seconds and `2249390` taking 4.400 seconds. Their proof SHA-256 values are `0ac245dd23d03d53b504305f9120b65d2187f3da543aea6356835a6db7e42b8e` and `960c662c472d587be6e9934a205111eb86404bce62b64930e24d8725f28a211c`. `work/class1_new_good_pair_verification.log` rechecks the complete markers, logs, exact solutions, archive bytes, and original cube sums.

`scripts/build_initial_data.py` now includes these two explicit supplemental witnesses, validates their arithmetic, and regenerates one representative per good integer. Its output is `INITIAL_DATA_VERIFIED cube_n=142 good_n=166 noncube_solutions=26`. The independent verifier requires exactly 23 non-cube good integers and 26 witnesses, returning `INITIAL_DATA_AUDIT_OK` with 166 total good integers. This corrects test coverage; it does not create new mathematical witnesses or alter the global solution set.

`experiments/audit_class1_field_pilot.py` checks the original 21-good/24-witness output, the two newly restored witnesses, exact source replacements, complete proof pairs, clean logs, fast-field conditions, strict fallbacks, and regenerated representative data. It returns `CLASS1_FIELD_PILOT_AUDIT_OK good_n=23 noncube_solution_rows=26 total_good_n=166` and writes `certificates/class1_field_pilot.json`. The production-named solver is byte-identical to the audited derived source with SHA-256 `7eb572dbd62b87b91636eb5d7c7abc422142a57a66d1c3c01a7c5863bd5b0937`.

The first 1,000 cases took about 93.133 seconds and the original 21-good regression took about 927.527 seconds, with 6 fast fields and 14 strict fallbacks in the latter. Together with the two restored witnesses, the audit now covers all 23 non-cube good integers and 26 witnesses. The scheduler source points to this audited solver for the next restart, but the running queue has not been restarted solely for this change. A fresh full regression is required after the earlier run, which began before the baseline correction; see section 8.366 of the Chinese guide.

### Candidate regression results and final validation boundary

The interval-candidate regression `work/frontier_interval_candidates_full_regression.log` completed with `frontier_interval_candidate_reconstruction: true`, `frontier_scheduler_nonblocking_collection: true`, and `ALL_PARI_REGRESSIONS_PASSED`. It took approximately **1,136.685 seconds internally**, about **1,138.800 seconds** in tool wall time, and has SHA-256 `0f296cb30c1b7757588fc7a24a4c8c9432b5d800281ac497ed29152c350c4985`. That run began before the baseline correction and records 24 retained non-cube witnesses; it is not the final 26-witness validation.

The first 11 raw proofs from the interval scheduler were independently rechecked in `work/frontier_interval_first_batch_verification.log`, including markers, clean logs, empty solution sets, archive bytes, and hashes. It ends with `FRONTIER_INTERVAL_FIRST_BATCH_PROOFS_OK`. New work continues to refill all 24 proof slots while collection runs in the background.

The final regression is `work/class1_interval_full_regression.log`. It must explicitly show all 26 non-cube witnesses, `class1_unconditional_field_pilot`, `frontier_scheduler_class1_solver_source`, both interval and nonblocking checks, and `ALL_PARI_REGRESSIONS_PASSED`. At its start, the scheduler SHA-256 was `899345fae401995520af46240e9783f0af7360cbae70a05b08aa311b7bb59c19`, and the regression script SHA-256 was `ce00ba863d91ef18f6d217aedb00e27a6b7996edc00a70403a491b526e2cf5af`. Production adoption is not claimed before this run finishes. Full ten-million coverage still requires the unified evidence and final witness audit.

### Final 26-witness regression and the historical LUT scope correction

The first final regression failed in `validate_lut_change()`, not in the class-number-one solver. The historical LUT artifacts contained exactly the older 24 witnesses through `351231`, while the assertion compared them directly with the updated 26-witness baseline. The validator now checks exactly those 24 historical `$n\le10^6$` witnesses, while the two newer witnesses are proved and audited independently. The targeted check returned `LUT_HISTORICAL24_AND_CURRENT26_SCOPES_OK`. The failed log was retained and was not relabeled as a pass.

The completed `work/class1_interval_full_regression_v2.log` explicitly contains 26 retained non-cube witnesses, `class1_unconditional_field_pilot` with 23 good integers and 26 witnesses, `frontier_scheduler_class1_solver_source` equal to `7eb572dbd62b87b91636eb5d7c7abc422142a57a66d1c3c01a7c5863bd5b0937`, both interval/nonblocking checks, and `ALL_PARI_REGRESSIONS_PASSED`. Internal time was approximately **1,181.971 seconds**, tool wall time approximately **1,183.883 seconds**, and the log SHA-256 is `6508f49b5fbe3bc49004c3e15622557afabf84f97a46f59743769345f734ce29`. Both actual cube-descent checks and the device-redaction scan passed.

The candidate window was then increased from 100 to 1,000, so one difficult first gap cannot gradually starve the 24-worker queue. A live check reconstructed 1,000 distinct uncertified candidates and an eight-worker expanded batch verified continued computation. This is a dispatch-only change; the audited solver hash is unchanged. The current scheduler SHA-256 is `81bb7f64c0de29e5a381e8d14be76ed9321261ec4a2e4aacf12c9d46c8f60af6`. The larger window was checked separately and is not claimed to have been part of the earlier full run.

### Complete proof for 5512697 and its D=343 ideal/CRT branch

The original complete proof for `5512697` finished in approximately **1,982.060 seconds**, returning `base=1092,strong=351,ne=55502,after=1,inverted=2,time=1901844`, with unique success and completion markers and no solutions. Thus **`5512697` is bad**. The raw and adopted proofs are byte-identical, with SHA-256 `9097b6e87dab538877c9a79e205e6e57c14587f4fb32d148603b682e00d40116`; the log SHA-256 is `32c48d4267646257abe0af91b57b2d17e45c946d276803ccbd228fa1a90ecc13`. Independent acceptance produced `5512697_FRONTIER_INDEPENDENT_BADNESS_PROOF_OK`. The prefix advanced to **5,538,076**, with 5,771,149 certified integers, 23 non-cube good integers, 26 witnesses, and no conflicts at that snapshot.

The independent `$D=343=7^3$` branch used the general non-power-basis ideal/CRT route. Generation took approximately **923.168 seconds**, replay after cache formation approximately **114.907 seconds**, and their combined tool wall time approximately **1,038.524 seconds**. All 10 target ideals were principal, there were 10 representatives, and 206 split primes left only `$7$`. The actual basis was `$[1,x,(x^2-x+1)/3]$`, not a power integral basis.

`validate_general_case()` independently checked scripts, generation, replay, cache, norms, principal coverage, logs, survivors, and primitivity. The branch certificate is `certificates/ideal_gcd_5512697_D343.json`, SHA-256 `e460d619760194918e288501df9dfa0e7d972e54209eb795d9958994aaa63ce1`. It explicitly has `whole_integer_certificate=false`; the whole-integer verdict comes from the complete proof above.

A redundant 350-branch synthesis queue was stopped after 16 completed groups because the full proof and ideal branch had both succeeded. Those partial branch files remain available, but were not presented as a completed synthesis or counted again.

### Direct certification and rejection of the factored-form pilot

For `5512697`, conditional initialization took about **35.453 seconds**, and full `bnfcertify` returned 1 after about **24.744 seconds**, totaling about **60.197 seconds**. This compares with approximately 63.345 seconds for the original field initialization and 92.038 seconds for the try-then-restart variant. A separate pilot therefore attempts direct full certification and falls back only on timeout, error, or a non-one result. The first 1,000 inputs retained all 11 witnesses, with 166 fast fields, 807 directly certified fields, and no fallback. That segment took about **177.696 seconds**, so it does not establish a general small-field speedup. The all-26-witness regression was still running when this was written.

A factored-form experiment avoided passing `t_MAT` directly to `idealhnf` by constructing and multiplying principal ideals factor by factor. A nontrivial independent example produced element and ideal norms of 32, matching the expanded form. On the real first `$D=343$` generator, however, `idealpow` exhausted the 8 GB stack. Generation reached only `PRINCIPAL_IDEAL_SETS_EQUAL 10 0`, the cache was empty, and replay rejected principal-ideal coverage. The short runtime and `NO_PRIMITIVE_SOLUTION` text therefore cannot be used as a proof.

The rejected files are `work/ideal_gcd_general_basis_5512697_D343_famat.txt` and `work/ideal_gcd_5512697_D343_famat_replay.txt`, with `work/famat_ideal_pilot_rejected.json` recording the rejection. No certificate was issued or used for classification. Process exit codes never substitute for complete markers, clean logs, principal coverage, and cache checks.

### Independent acceptance of 5555249 and the expanded candidates

The initial `5555249` output had success and completion markers but also `CUBE_DESCENT_DEFER n=30860791452001 delta=-30 tested=2000001`, so it was rejected. A new proof disabled only the optional inverted route and used complete main-field coverage. It completed in approximately **36.194 seconds**, with `base=179,strong=133,ne=1399,after=0,inverted=0,time=35153` and no solutions. Thus **`5555249` is bad**. The proof SHA-256 is `0a6ad9990df96ca98968d86f4cd479dde163d834b73bb4d26442e8856769710d`. `work/targeted_5555249_8g_verification.log` explicitly checks `allow_inverted=false`, all markers, logs, and archive bytes.

`5555791` completed in approximately **120.146 seconds**, with `base=899,strong=527,ne=28362,after=0,inverted=4,time=117081` and no solutions. Its proof SHA-256 is `8374118b70b51657d94dbd7bd4322a2a2f95eb140a2630fec1f321cd60a5df62`. `5556209` completed in approximately **408.922 seconds**, with `base=285,strong=176,ne=4052,after=0,inverted=0,time=398536` and no solutions. Its proof SHA-256 is `ea1d12b85c2fc9eb4c03649404502e983ecedd6c47525b6d02bbf5506353cb1e`. Both are bad, and both passed independent acceptance, adoption, and atomic merge.

The expanded batch included `5512697` and seven further candidates. The original scheduler had already certified `5512697`, so its duplicate computation was stopped and only the original proof was retained. The other seven proofs were independently checked and adopted:

| `$n$` | Wall seconds | Proof SHA-256 |
|---|---:|---|
| 5554751 | 338.105 | `1a15cd39e52e304f03b3fb4237f36492274191b0147551cc4af8f2f6e8047f2a` |
| 5556251 | 403.224 | `3a9576002737cca0d2d35cb76390c0781e6c26079dc8b3e709d96ba1501a2b08` |
| 5556431 | 244.203 | `0da576597806db27e2419ea257530eb495db6f9ec49a7e3c8b2f8b20694c7143` |
| 5557889 | 374.386 | `50124dbfa63bd5c2f834bb9d8278f07c72a74de6f9023fe83ec5ce4415b6e6d6` |
| 5558081 | 289.517 | `ab8b4513e0b34892362b5cdce9ce7ffff94fc1d073d1c07f39635475f71d14cc` |
| 5558271 | 106.994 | `a3b4c5b766e630b8f5a137b743aeb3f4d794e588d9d6e021a0c7fa4ae7999e3e` |
| 5558447 | 187.606 | `6df054476e8be94f9d5b55d44d03b27a14f71ed1bc9e8254dc131efeb04afe39` |

All seven are bad, with no new good integer. `work/expanded_batch_acceptance.json` and the per-integer `work/targeted_<n>_expanded_verification.log` files record the checks. `5554751` was already certified elsewhere and has `newly_adopted=false`; the other six returned `newly_adopted=true`.

`work/expanded_batch_collection.log` records seven input candidates, one unchanged source skipped, **six** newly accepted certifications, no rejection, a checkpoint with **5,776,068 certified integers**, prefix **5,538,832**, 26 witnesses, no conflicts, and `complete=false`. Thus seven proofs passed acceptance, but only six were new to the unified evidence.

### Class-number-one production handoff and the first 13 proofs

The production scheduler now uses `experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g_class1.gp`, SHA-256 `7eb572dbd62b87b91636eb5d7c7abc422142a57a66d1c3c01a7c5863bd5b0937`, after the 26-witness full regression. The candidate window is 1,000, and the scheduler SHA-256 is `81bb7f64c0de29e5a381e8d14be76ed9321261ec4a2e4aacf12c9d46c8f60af6`.

The old report is preserved in `work/frontier_continuous_reproof_pre_class1_1000.json`, and the restart rationale is in `work/class1_1000_restart_request.json`. `work/class1_1000_quarantine.json` records 22 incomplete outputs isolated under `work/incomplete_outputs/class1_1000/`; none was treated as a proof. Two already-complete outputs, `5572433` and `5573063`, were validated and adopted with SHA-256 `36e1145a977ffdcfb66829706fe423888b24ca30f52d531cadf64afd441073f0` and `9b0a0c9368c0f38ce67499ee50692c11a32e4d029cd0056ebe64561b9a3fbe4a`.

The restarted scheduler filled all 24 compute slots with `collection_active=true` and no collection error. `work/class1_first_production_verification.log` independently rechecks markers, empty solution sets, clean logs, archives, solver hashes, and proof hashes for its first 13 proofs. All are bad; 12 used a `$h=1$` fast field and one used the strict fallback:

| `$n$` | Seconds | Field route | Proof SHA-256 |
|---|---:|---|---|
| 5574719 | 120.881 | `$h=1$` | `3c14568eb4652a9cafd4f9fb6764b90492d75ce0c9dcff59aab53148ff218afd` |
| 5575001 | 123.432 | `$h=1$` | `66c02db6426fa93a075677dcac14bfe0e4ce41174d113af4305336b2f6ee61f9` |
| 5577359 | 128.694 | `$h=1$` | `0db26d8a9b27ee18a63c3e1f49442171c4d63a1333d16e9e01ed0ddaeb40a80c` |
| 5573697 | 138.765 | `$h=1$` | `33ae84fc77f83ac0f923905cccf8be5328e128bb2dccbfdf923d6caa731b6bd7` |
| 5576657 | 157.292 | `$h=1$` | `4ef010c49d24ddae1bc241bf694c52d1d06749ce333b61bc438bc88bfe890930` |
| 5574399 | 162.119 | `$h=1$` | `8bad0df06760ef1413f3523c9cd4fb973ab1da5c695d957d5a2c740666da46bb` |
| 5578241 | 163.956 | `$h=1$` | `4ba294bd357ee21ba6b52c53a7e580e0232bb5e6a51aed24a9bf8333757fea14` |
| 5577521 | 166.455 | `$h=1$` | `e243414abaf69148a5cc434ca75d150caaeaa50a2d4ccc15ebcc559e8a85e7e7` |
| 5577423 | 168.650 | `$h=1$` | `cfa2120b3f1feea25a9adb53f8c9376a5cdfa5140cb4d57c4322906aa1fa4d2d` |
| 5569583 | 179.931 | `$h=1$` | `2085af44b53fd08b9dcd403144c3717b751140e420dd13643dff9fa2e7bb99f8` |
| 5578553 | 214.374 | `$h=1$` | `33fcc545bdb35fddacffac246306a05fbb55e5f545bfea2f62073a28db4744a2` |
| 5581169 | 65.843 | strict fallback | `86548a984fd68e9f05fa1ed5b2e8c1ea3a66be5827d48d4c7882c0d962ef56a6` |
| 5575601 | 230.577 | `$h=1$` | `45aae367088f0061eaf40898a70003833060d85efdcba1a8f8113e8f4bd935d7` |

All 13 were freshly computed with `reused_existing=false`, with no new good integer. The earlier gap `5538833` was still in its strict complete computation, so the continuous prefix remained **5,538,832** at that snapshot; the later proofs do not advance the prefix by themselves. The scheduler continued refilling all 24 slots.

The older direct-certification regression timed out at 1,800 seconds after reaching 21456, and its incomplete output was not used for classification. Its main-field alternative and the ordinary-descent pilot remain separate experiments from the class-number-one production solver now in use.

### Main-report recovery and snapshot-interface protection

During a checkpoint review, the live `work/global_evidence.json` was incorrectly passed directly to `validate_snapshot()`. That function validates and cleans its input snapshot, so the main JSON was deleted. This was an interface-call mistake, not a loss of the mathematical proofs or a solver error. The raw proofs, evidence index, and solution index remained available.

Recovery read all **5,776,177** rows from the retained `work/global_evidence.9075c9c7ce4446d6ab30b2da4de56029.tsv` and its solutions file, rather than reconstructing a report from old counters. The retained evidence-index SHA-256 is `c932a49f9d0b0f6a1b935c2d35c3ab86eb7560b0bac6a21e4c0afc56883c8fd7`, and the solution-index SHA-256 is `bdf312efedb15d8fd75dafadc4a1e945eca3673a770819f7b4d86e838ebba8f9`. The retained recovery source was not deleted.

`commit_checkpoint()` rebuilt the main report. `validation_snapshot()` then created a temporary snapshot, and `validate_snapshot()` independently checked the index structure, intervals, prefix, counts, solutions, and hashes. `work/global_evidence_recovery_9075.log` records `GLOBAL_EVIDENCE_MAIN_REPORT_RESTORED`, **5,776,177 certified integers**, prefix **5,538,832**, 23 non-cube good integers, 26 witnesses, no conflicts, and `complete=false`. Its SHA-256 is `28eae1fdd62270082ee5c3032e909aed8c9b9e76f288c78d56ec0d9031af0a9a`.

All 13 initial class-number-one production integers were present in the restored certified intervals. The six raw, GPU, candidate, curve, and continuous-merge collectors were restarted, while the class-number-one scheduler continued running.

The API distinction is now enforced:

- `validate_checkpoint()` validates a live checkpoint without snapshot cleanup.
- `validation_snapshot()` creates a `.validation_` temporary snapshot and hard links.
- `validate_snapshot()` accepts only `.validation_` or `.optimistic_` temporary paths. It rejects a live main report before any cleanup and directs the caller to `validate_checkpoint()`.

The regression `live_main_report_snapshot_validation_rejected` creates a sentinel main report, requires the direct call to fail, and verifies that the file remains unchanged. Existing tests for snapshot survival after a later commit and validation outside the lock remain in place, so legitimate snapshot cleanup is not disabled.

The full regression is being written to `work/snapshot_guard_full_regression.log` and must explicitly show all 26 witnesses, the class-number-one source binding, interval candidates, nonblocking collection, snapshot protection, and `ALL_PARI_REGRESSIONS_PASSED`. The incident is retained as evidence that proof management interfaces also require strict validation, even when the underlying mathematical proofs are intact.

### D=8 and D=27 ideal/CRT branches for 5538833 and performance comparisons

Both non-power-basis ideal/CRT branches for `5538833` completed generation, cache formation, independent replay, and `validate_general_case()`. The actual maximal-order basis is `$[1,x,(x^2-x+1)/3]$`, not a power integral basis. Each result is branch-local and does not replace the whole-integer proof.

For `$D=8$`, generation took about **183.831 seconds**, replay about **65.041 seconds**, and total tool wall time about **249.349 seconds**. Two target ideals were principal, and 201 split primes left only `$2$`. The certificate is `certificates/ideal_gcd_5538833_D8.json`, SHA-256 `d3be97a9e4243f3830d88fd23be07bbb2a534b6ba81f4af8a4a212c403addd2c`; the replay SHA-256 is `a74c774954407d753b1dd23c570fa685f2fee5d0e370e9a138855228d1b6fac8`.

For `$D=27$`, generation and startup took about **149.311 seconds**, replay about **64.413 seconds**, and total tool wall time about **213.724 seconds**. Four target ideals were principal, and 201 split primes left only `$3$`. The certificate is `certificates/ideal_gcd_5538833_D27.json`, SHA-256 `3411a50fec70de48b40ecbd6d16a2c764500b411c416d09aec71be05ba6aedcd`; the replay SHA-256 is `1ae7014e8eae9a3510412477320a1790971301cd34f20d305740353baf4a9e80`.

Both scripts were derived exactly from the common source. Validation checked the complete principal-ideal set, norms, representative counts, cache, clean logs, actual basis, and surviving representatives. Both certificates have `whole_integer_certificate=false`; `NO_PRIMITIVE_SOLUTION` is not a whole-integer verdict. The original full production proof remains necessary.

The same-integer performance comparisons are now explicit. `work/class1_fast_comparison_5574719.json` records **120.881 seconds** for the `$h=1$` fast field versus **234.720 seconds** for the original strict path, a ratio of **1.941738**. Both outputs have `base=117,strong=117,ne=403,after=0,inverted=0` and no solutions. The original proof SHA-256 is `13da63a5eac25504ba3e69c63c14794ee0ece72d53f0879fa9c9d2e6134c6251`.

`work/class1_fallback_comparison_5581169.json` records **65.843 seconds** for try-then-restart versus **46.554 seconds** for the original strict path, a ratio of **1.414335**, meaning the fallback was slower. Both have `base=291,strong=235,ne=2265,after=0,inverted=0` and no solutions. The original proof SHA-256 is `706bc8211285e3ea4fdcc47c6995f441922501fe1fc3ce8e9ef96692a90b55bd`. Fast-field gains and fallback costs must therefore be reported together.

The ordinary-descent pilot also completed its first 1,000 inputs, preserving all 11 witnesses, with 168 fast fields and 808 strict fallbacks in about **1,866.204 seconds**. Initialization savings do not imply uniform whole-number acceleration. Replacing the restart with direct `bnfcertify` still requires complete known-good and project-wide validation before any production change.

### Non-power-basis rational-representative sieve and the complete proof for 5538833

The full snapshot-guard regression has now passed in **1,320.753 internal seconds**, with SHA-256 `e8081c38bbc15008f8498677b5434cc45e7233fe1bc2967143bc91386d581c63`; it preserves all 26 solution rows, the class-number-one source binding, nonblocking collection, and live-report deletion protection. The Chinese reproduction guide, Section 8.375, records the complete checks.

Review also corrected an unnecessarily strong restriction in the old theory. For the equation `$p^3-dq^3=D$`, the coordinates `$p,q$` belong to the polynomial subring `$Z[θ]$`. If a complete norm representative is the rational integer `$r>1$`, every unit associate satisfying `$ru=p+qθ$` has `$p=ra,q=rb$` for integers `$a,b$`, so it cannot yield a coprime solution. This argument does **not** require the maximal order to have a power integral basis. Non-rational representatives still require the complete Thue fallback. The old limitation is corrected in Sections 123 and 133 of the primary Chinese theory document.

The experimental solver `work/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g_class1_general_primitive.gp`, SHA-256 `e0499192c01b8634659716acb19e4c34952ea8105ceedea8b6bb1461e0856fc1`, differs from the class-number-one production solver only by removing that over-conservative early return. Its first-1,000 regression preserved all 11 witnesses in **93.407571 seconds**. The subsequent complete regression also retained all 23 non-cube good integers and all 26 solution rows in **1,035.206273 seconds**, ending with `GENERAL_PRIMITIVE_FIRST1000_AND_ALL26_REGRESSION_OK`. A separate per-integer driver, `experiments/check_general_primitive_good.py`, reuses the strict `reprove()` acceptance checks so one slow case does not exhaust a whole-batch timeout.

For `5538833`, the full proof completed in **718.273848 seconds**, with no solutions. The `$D=8,27,216$` branches respectively retained only the rational representatives `$2,3,6$`; none required Thue. All other necessary branches were completed normally. The output is `SEARCH_OK 5538833 base=343 strong=99 ne=6653 after=0 inverted=0 time=706537`. This is not presented as a controlled whole-number speedup over the original production run.

Independent acceptance checked all completion and error markers, the empty solution set, clean log, exact source/proof hashes, and archive bytes. The proof SHA-256 is `4686f6ff32960dfb4759537489ab3b4eb16e09af48c104587ee6d04f132fb030`. Atomic adoption returned `newly_adopted=true`, and that collection reported **5,781,454 certified integers**, a continuous prefix through **5,620,048**, 26 solution rows, no conflicts, and `complete=false`. See `work/general_primitive_5538833_verification.log` and Section 8.375 of the Chinese reproduction guide for the exact command and validation details.

The original class-number-one production path also completed `5538833`, with no solutions, in **2,801.366850 seconds**, versus **718.273848 seconds** for the new configuration: a whole-configuration driver-time ratio of **3.900137609**. The original run used two optional inverted branches and had `ne=6638,after=3,inverted=2`; the new run had `ne=6653,after=0,inverted=0`. Both had `base=343,strong=99`. This is not a single-variable benchmark. The original proof SHA-256 is `9b4486a6f63f5a567e46c1c8594190f840a385019725ca3dd56645b58c88bb10`; the comparison is in `work/general_primitive_5538833_comparison.json`.

The same solver bytes are now staged at `experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g_class1_general_primitive.gp`, with `experiments/audit_general_primitive.py` and a production-source hash assertion in `scripts/regression.py`. A running scheduler keeps its previously imported solver until the standard full `make smoke` passes and incomplete outputs are quarantined or salvaged. The scheduler lock correctly prevents a second production instance. A separate direct-`bnfcertify` all-witness batch timed out at 3,600 seconds on the exact Thue branch for 49776; it was not used for classification or production. See Section 8.376 of the Chinese reproduction guide.

### Certified unit-index reuse with a five-second fallback

The rational-representative candidate passed the full project regression in about **1,295.283 seconds**, with `ALL_PARI_REGRESSIONS_PASSED` and log SHA-256 `23b97ea2a0aa1ff67100ed49514bb287eab0a57a02de87a0567b2448679aea4c`. Subsequent certification and retry changes require their own full regression.

PARI's conditional `inithue` uses `$Ind=floor(5R)$`, whereas its strict path uses `$Ind=1$`. Direct certification alone can therefore remain slow: for 14161, the subsequent Thue stages took about 150 seconds with `$Ind=216$`. After a full `bnfcertify` has certified both the class group and fundamental units, the new candidate sets only `tnf[7][7]` to 1, matching the strict algorithm's unit-index parameter while retaining the certified high-precision field data. This is not merely suppressing a warning. If certification fails or exceeds five seconds, the documented class-number-one/small-regulator route or the full strict polynomial initialization is retained. The rejected attempt to pass an entire `tnf` back to `thueinit` is documented with its error log and is not used.

For `6591`, the field has class number one and regulator about 2.52468, so the old conditional path used `$Ind=12$`. Full certification took about 1 millisecond. The new and old proofs have identical counts `base=71,strong=29,ne=86,after=2,inverted=2` and the same witness `$ (6591,305,82680)$`. GP time decreased from **893,064 milliseconds to 227 milliseconds**, a ratio of **3,934.202643**, with a new driver time of about **0.498499 seconds**. This is a controlled special-field result, not an estimate of whole-range speedup.

The final candidate is `experiments/thue_crt_inverted_descent_inverse_alarm_v4_cuberoot_8g_class1_general_primitive_certified_ind1_all5.gp`, SHA-256 `705aac0adf586e1018e83b450e625208f1995fc0cbbfdcc726ee3858f8f37d66`. The first 1,000 inputs retained all 11 witnesses, with 973 certified fields and no strict fallback, in **91.680912 seconds**. All 23 non-cube good integers and all 26 solution rows were freshly recomputed and independently accepted in **8.032648 seconds** of parallel wall time. See `certificates/certified_ind1_all5.json` and `work/certified_ind1_all5_good_parallel_v3.json`.

For `351231`, an optional inverted branch emits `CUBE_DESCENT_DEFER`; `reprove()` now preserves that attempt and automatically reruns with `NOINVERT=1` instead of permanently deferring the integer. An initial hard-link snapshot could be overwritten by the retry, so independent byte snapshots are now required and checked. Final proofs and witnesses remained valid throughout this history-management fix. The final full project regression and further representative comparisons are still running, so the production handoff is **not yet claimed**. See Sections 134 and 8.377 of the primary Chinese documentation for the complete argument and reproduction details.

The two difficult-number comparisons have completed with empty solution sets. For `5538833`, the five-second candidate took **728.370386 seconds**, versus **718.273848 seconds** for the rational-representative version: a driver-time ratio of **1.014057**. For `5674703`, it took **458.201968 seconds**, versus **408.447 seconds**, a ratio of **1.121815**; this is nevertheless better than the 120-second certification variant at **545.868 seconds**. Thus the unit-index fix is field-dependent, not a uniform speedup. The complete comparison is in `work/certified_ind1_all5_frontier_comparison.json`.

### Production handoff completed and first proofs accepted

The final full `make smoke` passed with internal time **1,135.828 seconds** and wall time about **1,138.448 seconds**. Log SHA-256 is `d9c32ce40d4cf90683c9ff04cbe6167e465e31dca9e057a68d6f58e469429cbb`; it includes `ALL_PARI_REGRESSIONS_PASSED`, the final solver hash, and the optional-inversion retry test.

The handoff preserved the old report, identified and stopped only the exact old-solver orphan process groups, independently accepted 13 complete outputs, and quarantined seven incomplete outputs. All 13 salvaged proofs were already certified through other routes, so none was double-counted. The new 24-worker scheduler is bound to `705aac0adf586e1018e83b450e625208f1995fc0cbbfdcc726ee3858f8f37d66`; the candidate watcher, selective descent, and curve fallback were restored after the old report was atomically replaced. See `work/ind1_all5_production_handoff.json` and `work/ind1_all5_quarantine.json`.

The first four fresh production proofs, for 5728389, 5728061, 5727251, and 5726639, all passed independent marker, log, solution, source-hash, and archive checks. They were already merged by the continuous watcher when manually rechecked, so no additional count was claimed. `IND1_ALL5_FIRST_PRODUCTION_PROOFS_OK 4` is recorded in `work/ind1_all5_first_production_verification.log`. This confirms an actual production handoff, not merely a source-file change. The ten-million classification is still incomplete.

Longer certification was also tested. For 5573231, certification succeeded after 65.140 seconds but the whole run took **465.918 seconds**, slower than **370.539 seconds** with the five-second cap. For 5572001, certification did not finish within 120 seconds and the run took **434.782 seconds**, versus **333.516 seconds** with the cap. Production therefore retains the five-second limit. See Section 8.378 of the Chinese reproduction guide for hashes and the complete handoff procedure.

The first 24 fresh production proofs all passed independent acceptance, with no solutions and no duplicate certification. `IND1_ALL5_FIRST24_PRODUCTION_PROOFS_OK` is in `work/ind1_all5_first24_verification.log`. Their field statistics show 20 class-number-one fast fields, four strict fallbacks, two non-unit rational representatives, and **zero actual `CERTIFIED_TNF_IND1` hits**. Thus current large-integer gains mainly come from the ideal/primitivity sieve, while the five-second certification attempt is pure overhead for these large regulators.

A gated pilot now skips certification when the regulator exceeds 2,000, preserving the five-second attempt and `$Ind=1$` assignment only for smaller regulators. The threshold covers all 973 successful certifications in the first-1,000 regression, whose largest measured regulator is about 1521.585. The derived solver SHA-256 is `4139b3670e4002c815dcc7195535ad871943567012fcca21708aa1f5906cf35d`. It has **not** replaced the running production solver.

The gated first-1,000 regression retained all 11 witnesses, with 166 fast fields, 973 certified fields, no strict fallback, and no large-regulator skips, in **73.542712 seconds**. Because no gate was triggered in this batch, its timing difference from the ungated run is not attributed to the gate. All 23 non-cube good integers and all 26 solution rows were also freshly recomputed and accepted in **7.286241 seconds** of parallel wall time.

Four same-integer comparisons were all bad and all faster than the ungated production version:

| `$n$` | Ungated seconds | Gated seconds | Ratio |
|---|---:|---:|---:|
| 5726639 | 144.173150 | 141.791049 | 0.983477 |
| 5727251 | 141.142469 | 132.121953 | 0.936089 |
| 5728061 | 140.002693 | 127.656398 | 0.911814 |
| 5728389 | 139.461466 | 130.574535 | 0.936277 |

Each new proof contains `CERTIFICATION_SKIPPED_LARGE_REG`, no `CERTIFIED_TNF_IND1`, identical branch counts, and an empty solution set. See `work/certified_ind1_reg2000_first4_comparison.json` and `certificates/certified_ind1_reg2000.json`. The old production report is frozen as `work/ind1_all5_first24_report.json` to prevent later scheduler changes from corrupting the comparison baseline.

The final full regression is running in `work/certified_ind1_reg2000_full_regression.log`. The active production scheduler remains on the ungated version until this regression passes and the second quarantine-and-salvage handoff is completed.

The first 161 fresh production proofs all had empty solution sets. They included 30 non-unit rational representatives, 55 class-number-one fast fields, and 106 strict fallbacks, but still **zero `CERTIFIED_TNF_IND1` hits**. Every fast field in this sample had regulator above 2,000. Median driver time was about 123.638 seconds and the maximum about 418.451 seconds. See `work/ind1_all5_production_field_stats.json`. The gate therefore addresses an observed production cost, while the ideal/primitivity sieve—not the unit-index change—is the repeatedly demonstrated gain in this large-integer range.

### Checkpoint I/O cost and five-minute polling

An empty `merge_candidates()` call took **63.470939 seconds** while reading an evidence index of about **1,530,389,173 bytes**. With multiple collectors polling every 30 seconds, checkpoint I/O can consume resources needed by the solvers. The difficult-candidate watcher, raw-complete collector, and GPU-suffix collector were therefore restarted with `--poll 300`.

This changes only the polling interval. Candidate revalidation, witness arithmetic, conflict checks, locks, and atomic commits are unchanged. The unified report may lag by up to about five minutes, while per-number primary-proof deduplication remains in place. See `work/checkpoint_poll300_transition.json` and Section 8.380 of the Chinese reproduction guide. Larger future searches may require incremental or generation-compacted indices; polling alone is not a permanent solution to index growth.

### Regulator gate deployed after full regression

The gated solver's full `make smoke` passed with internal time **1,262.154 seconds** and wall time about **1,265.123 seconds**. The log SHA-256 is `8164f3e830d4e6d7a4cba80b9601647ffa3606bb5295b50e881bb0d86678d6d6`, and includes `ALL_PARI_REGRESSIONS_PASSED` and the final solver hash.

The second handoff preserved the previous report, stopped only the exact old-solver process groups, accepted nine complete outputs, and quarantined 15 incomplete outputs. All nine salvaged proofs were already certified elsewhere, so no count was duplicated. Keeping the old report in place until the new scheduler atomically updated it avoided watcher interruptions. See `work/ind1_reg2000_production_handoff.json` and `work/ind1_reg2000_quarantine.json`.

The new 24-worker scheduler uses `4139b3670e4002c815dcc7195535ad871943567012fcca21708aa1f5906cf35d`. Its first five fresh proofs, for 5737421, 5736559, 5737285, 5737169, and 5737397, all had empty solution sets and one `CERTIFICATION_SKIPPED_LARGE_REG` each. Independent acceptance and atomic collection added five new certifications without duplication. `IND1_REG2000_FIRST5_PRODUCTION_PROOFS_OK` is in `work/ind1_reg2000_first5_verification.log`, SHA-256 `95bda9aa8892912ea0f68f6b1ba6d0cded1121f894b8cc3dff9442db7623ffce`. This is an actual production deployment, while full ten-million classification remains incomplete.

The first 944 gated production results were all freshly computed with empty solution sets. They include 919 large-regulator certification skips, 20 actual `CERTIFIED_TNF_IND1` hits, 119 class-number-one fast fields, 803 strict fallbacks, 83 non-unit rational representatives, and 7 automatic no-inversion retries. Median driver time was about **63.467902 seconds**, with a maximum of about **633.959396 seconds**. See `work/ind1_reg2000_production_field_stats.json`, SHA-256 `369a7b043aa7da0c22cdc40ce79431c3e3d6ea96ab945cd06ed38be07548c96e`. This demonstrates real `$Ind=1$` hits as well as repeated gate skips, but the different integer composition does not justify a global speedup ratio from the median.

### Fingerprint-based elimination of duplicate candidate reads

The candidate watcher now computes `(resolved_path, sha256)` for every proof. It submits a candidate to the full checkpoint merge only when that fingerprint has not been seen, so unchanged proofs no longer cause repeated reads of the entire evidence index. A content change forces revalidation. The in-memory set is rebuilt after a restart, so an interrupted watcher cannot silently omit all earlier candidates.

Failure handling is source-specific. An unrelated retained failure does not disable deduplication, while a failure associated with the current candidate leaves that source eligible for retry. This corrects an earlier whole-batch condition that historical failures could have disabled permanently. Candidate paths are also confined to the project root before any hash is read. Tests cover unchanged files, changed files, current-failure retries, unrelated historical failures, and rejection of an outside path before any read, with `candidate_watch_fingerprint_dedup` and `candidate_watch_unrelated_failures_dedup`.

The final full regression passed with internal time **1,276.138 seconds** and wall time about **1,279.764 seconds**. Its SHA-256 is `00e07dd3cfa075e4cccb9075fa37ab85dae8efebea6014e7559f1c5b984f084b`, and it includes `ALL_PARI_REGRESSIONS_PASSED`. The watcher has been restarted with the fingerprint implementation and the same 300-second polling interval. Its first real merge added two certifications without duplication; see `work/candidate_watch_fingerprint_restart.json`. A later batch submitted 176 new or changed candidates: one became a new certification, while 175 were already certified through other channels, confirming correct deduplication across collectors. Full proof validation, conflict checks, and atomic commits are unchanged. This eliminates duplicate work but is not a replacement for incremental or compacted index storage.

A real small-checkpoint test using `collect_sources()`, `commit_checkpoint()`, and `merge_candidates()` also passed: the new integer was merged exactly once, a synthetic old failure remained in `invalid_or_incomplete_candidates`, and the final certified count and prefix were both four. `rejected_candidates` contains current-batch failures, whereas historical failures remain in the checkpoint field. See `work/candidate_watch_real_old_failure_dedup.log`, SHA-256 `bd52c256e705f9c782da05acd36a418db5b593619efb895447e39709a5847422`.


### Cached full certification for large-regulator fields

A new candidate avoids recomputing `thueinit(P,1)` after `thueinit(P,0)` for large-regulator fields that cannot use the class-number-one fast path. It retains the original `tnf`, runs the full default `bnfcertify` on its `bnf`, and sets only `tnf[7][7]` to 1 after complete certification succeeds. A failure or exception still invokes the original strict `thueinit(P,1)` fallback. The five-second gate for `$R<=2000$` and the class-number-one fast path are preserved. This is not the rejected `thueinit(tnf,1)` interface, and class-group-only certification is never substituted for certification of the fundamental units.

Twelve paired difficult-number tests disabled optional inversion and freshly recomputed both proofs. The cached version won 10 of 12 comparisons. Total driver time decreased from **2,232.841123 seconds to 1,876.289774 seconds**, an aggregate ratio of **1.190030** and a median per-integer ratio of **1.195857**. All 24 proofs had identical branch counts and empty solution sets, unique completion markers, and clean logs. See `work/cached_large_reg_pair_comparison.json`. These are selected difficult-field measurements, not a guaranteed speedup over the entire range.

The first-1,000 regression preserved all 11 small-range witnesses, and fresh per-integer runs recovered all 23 non-cube good integers and all 26 solution rows. The exact derivation and those proofs are checked by `experiments/audit_certified_cached_large_reg.py`; the candidate certificate is `certificates/certified_cached_large_reg.json`. The full project regression passed in **1,372.272 internal seconds**, with wall time about **1,375.056 seconds** and log SHA-256 `32b554b45868b2cef919825adedc1a027d4919e66d798683f368cd4c93396fc9`. The cached solver is now deployed. Its first ten production proofs passed acceptance and added ten certifications; the new scheduler's first five fresh proofs also passed, including two actual large-regulator full certifications followed by `$Ind=1$`. The other three preserved the class-number-one fast path. See `work/cached_large_reg_production_handoff.json` and Sections 8.383–8.387 of the Chinese reproduction guide. Full ten-million classification remains incomplete.

Two additional strict routes were also tested. A class-group-only proof can succeed only when every relevant norm ideal is certified nonprincipal; three independent bad-integer proofs were accepted, but their times were close to the original path. A still weaker requirement is that no integral ideal of the required norm exists at all, which needs neither class-group nor unit certification. The first 256 difficult integers produced no such all-zero-ideal candidate. Neither route is advertised as a general acceleration or counted as additional range coverage.


### Inversion timing measurements are not a deployment result

Four paired tests compared the same gated solver with optional inversion enabled and disabled. All eight fresh runs completed with empty solution sets and identical `base`, `strong`, and `after` counts. The `ne` counts can differ legitimately because an inverted branch can bypass the corresponding main norm enumeration. Total times were **596.829945 seconds with inversion versus 413.377583 seconds without it**, with the direct path winning three of four cases. These integers were deliberately selected for long timestamp intervals, so the sample is biased and the ratio is not a whole-range estimate. Any future direct-first strategy must retain a complete inverted retry after timeout, error, or unresolved output. The production inversion policy is unchanged; the comparison is in `work/inversion_cost_comparison.json`.

The interval analysis has also been corrected: an interval between two `STAGE number_field` messages includes both optional inversion and subsequent full-field initialization. The previously observed 125-second interval must not be attributed to inversion alone; the corresponding inversion alarm was about 4.727 seconds. Full-field initialization remains the established dominant cost addressed by the cached-certification candidate.


### Complete resolution of 5757905

The exact coverage scan for `5757905` requires **89 branches**, so eliminating one difficult `$D$` is not enough. Two descent curves, `$K=35805747588147$` and `$K=69319927330652592$`, have exact rank one, saturation index one, and certified empty integral-point sets. The latter was independently recomputed and added to the cached solver, which passed the known-witness regression. A 256-split-condition test and a single-branch run with `-D realprecision=4096` also eliminated the `$D=8$` branch before primitivity filtering.

The `$D=10648$` curve has exact rank one but no generator returned by PARI; Heegner failed with a stack error and a 600-second Sage generator search did not finish. Its `-D realprecision=4096` count remained `after=1`, so it could not be skipped. The 80-of-89 and later 88-of-89 branch audits were only intermediate results, not whole-integer certificates.

A subsequent full-integer computation actually completed the final Thue call and exited normally after approximately **1848.660 seconds wall time**, with **1737.936 seconds of GP time** reported as `time=1737936` milliseconds. Its final line is `SEARCH_OK 5757905 base=147 strong=89 ne=537 after=1 inverted=0 time=1737936`, accompanied by exactly one `CHUNK_FINISHED`. The solution set is empty, so **`5757905` is now certified bad**. Here `after=1` counts the candidate submitted to Thue; it is not an unresolved branch. The archived proof is `work/thue_retries/000575/5757905_fullCuberoot.txt`, SHA-256 `788e3c84d521b2e29a38082bed4cfd706953426383db737f106519c64b1e5160`, and its acceptance record is `work/crt256_K693_p512_5757905_acceptance.json`.

The ordinary production path later completed independently in approximately **3307.429 seconds wall time** and **3165.159 seconds of GP time**. The complete-path wall and GP-time ratios are approximately **1.789095** and **1.821217**, respectively. The production `$D=1331$` Thue call alone took **1579.857 seconds**, which the certified empty curve eliminated. The cached path was **112.975 seconds slower** on `$D=10648$`, and neither proof performed an inversion step. Thus the total difference is attributed primarily to the curve cache, not to inversion, CRT, or precision. The record is `work/cached_5757905_K693_production_comparison.json`, SHA-256 `24787a22be3d71d75fff1ca5be5935c5cfdc7d53a3bc8c4cb36b204ff0ef00dc`; it is a single-number comparison, not a general speedup claim.


### PARI precision-option audit

The successful full-integer command used `-p 512`. A direct PARI probe showed that this sets `primelimit=512` and leaves `realprecision=38`; it does **not** request 512-digit precision. The proof remains valid, but its metadata now records the actual default precision. The separate `$D=8$` and `$D=10648$` experiments explicitly used `-D realprecision=4096`, so their high-precision labels are unaffected.

The audit also found that `run_balanced_branch_queue.py` and `run_gp213_balanced_branch.py` had connected `--precision` to `-p`. The helper `gp_realprecision_command()` is now defined in the former module and imported by the latter, so both pass `-D realprecision=...`. PARI rounds the requested precision to its internal word size: a request for 512 digits produced an observed value of 520 in the probe, so the regression checks that the observed precision is at least the requested value. The historically bound `scripts/gp_common.py` was restored to SHA-256 `83cdc0d0252686f61c34d6eda8277c637703b45227ae52c2bfe30a4334970353` and independently passed `validate_incident(require_revalidated=True)`. Historical certificates still require their original full-coverage and exact-solution checks; neither an incorrect precision label nor this driver fix changes those standards.


### Optional `inverted` metadata in branch proofs

The branch validators accept `inverted=<integer>` as an optional field in `PARTIAL_OK`, while retaining all coverage, completion-marker, log, witness, and hash checks. Both the legacy form without this field and the new form are tested for single and grouped branches with the known witness `$ (3,3,6)$`. Real `$D=8$`, `$D=1331$`, six-branch, and legacy-group proofs have also been revalidated with empty solution sets. Earlier failures in the new test harness and the historical-source hash audit were corrected rather than reported as passes. The final `make smoke` exited with status 0 after approximately **1264.158 seconds wall time** (21 minutes 3.758 seconds). `work/optional_inverted_branch_format_full_regression_v4.log` contains `ALL_PARI_REGRESSIONS_PASSED` and all three new checks: `optional_inverted_partial_branch_format=true`, `legacy_partial_branch_format_without_inverted=true`, and `balanced_branch_realprecision_command=true`. The final two `DESCENT_ACTUAL_SOLUTIONS_OK` counts are 31 and 43. The log SHA-256 is `b744f175d9c86779a9a8b8d54bc04be8771861ede43cbdebf3f55004f6a828c9`. This parser compatibility fix does not relax proof requirements and is separate from the now-complete `5757905` certificate.


### Curve/production overlap benchmark

A broader overlap sample avoids extrapolating worker allocation from the single large `5757905` gain. At the recorded snapshot, 12 numbers had fresh complete proofs from both paths. The curve path won 7 comparisons and the ordinary path won 5, but their total times were approximately **1252.812 seconds ordinary** versus **1816.348 seconds curve**; the median ordinary/curve ratio was approximately **1.012033**. All 24 proofs in these pairs were revalidated for unique success, clean logs, empty solution sets, and hashes. This small, differently scheduled sample does not justify reallocating workers.

The same scheduler report listed 842 complete curve proofs, including 826 adopted before the ordinary main evidence. Those aggregate counts are explicitly scheduler-reported rather than a claim that all 842 were independently rechecked in this benchmark. The curve scheduler's main value is therefore its earlier coverage of new numbers, not guaranteed superiority on duplicate work. See `work/mordell_raw_overlap_benchmark.json`, SHA-256 `8ba8ddf9f45996c6bbee08697aa19c4f32f85d2585ef5378cb5cf2bfd09df3a7`.


### Raw-proof prefilter and redundant-worker cleanup

A scheduling race can leave the production reproof scheduler working on a number that the original search has already completed but the checkpoint has not yet merged. The revised scheduler adds `has_complete_raw_proof(n)` across the main CPU, GPU, and middle-range original evidence trees. It reuses `retry_actions()` and `verify_solutions()` and lazily fills only the available worker capacity. A three-tree dry run with complete proofs for 101, 102, and 103 selected only 104. The revised scheduler SHA-256 is `094ed9924731373c3e28fc5fa6563e93662603ada11f27ab84d10e7df26d5d53`; the regression SHA-256 is `67f31774a9da96407bbe555b5a05eb401f76c5a9bcbc6966af2bf3bd2a34903e`.

The full `make smoke` passed in approximately **1211.612 seconds wall time**, with `frontier_raw_proof_prefilter=true` and `ALL_PARI_REGRESSIONS_PASSED` in `work/frontier_raw_prefilter_full_regression.log`, SHA-256 `0d662f6e5a973c9a886c22eece17d49ff68d5266ef1418abad25315dc5f3b36c`. During the controlled handoff, the old Python scheduler was paused and its report was preserved. All 24 active numbers were independently certified; the 3 still-running redundant GPs were stopped, 20 complete outputs were preserved, and 4 incomplete outputs were quarantined. The old task's exit is an expected consequence of this deliberate handoff.

The prefilter scheduler is now deployed with 24 workers. Its first batch starts at the then-contiguous gap `5788193`, and none of the 24 selected numbers had a complete raw proof when rechecked. See `work/frontier_raw_prefilter_handoff.json`, status `PREFILTER_SCHEDULER_PRODUCTION_DEPLOYED`, SHA-256 `fcb5a1cba18627068b05ff6f1ac728b95dc5883becfa530cc691d31e1e76ce1c`, and `work/frontier_prefilter_production_driver.log`.

At the first production merge, 12 completed results were available: 8 new numbers were certified, 4 were already certified by other paths, and no candidate was rejected. The contiguous prefix reached `5788508`. The independent locked-checkpoint record is `work/frontier_prefilter_first_merge.json`, status `PREFILTER_FIRST_PRODUCTION_MERGE_ACCEPTED`, SHA-256 `c60e8685d03f83b8f4969fe00abf7042072e2c9e2e6f4a04a5231eb7f3a6bd85`. Thus the deployed scheduler has passed both the project regression and real production evidence acceptance.

Three long redundant jobs were stopped only after their existing certificates had been independently validated and the GP command lines, parent timeouts, and open files had been checked. Their scheduler results are unresolved non-certificates and partial outputs are quarantined. The existing-proof versus duplicate times were approximately 12.991 versus 1765.962 seconds for `5775894`, 124.508 versus 1325.346 seconds for `5782399`, and 2.880 versus 738.352 seconds for `5783000`: about **3829.660 seconds** of avoided redundant worker time in total, not a claimed whole-run wall-clock ratio. Cancellation records are `work/redundant_5775894_cancellation.json`, `work/redundant_5782399_cancellation.json`, and `work/redundant_5783000_cancellation.json`. Raw-proof merging still goes through the independent atomic checkpoint validator; the prefilter does not replace evidence collection.


### Early curve certification on an active gap

For `5794643`, the curve `$K=1343623294037808$` had exact rank two with two PARI generators. Independent rank verification, Sage saturation, and integral enumeration took approximately **2.131 seconds** in total. Saturation index was 1 and the certified integral-point set was empty; integral enumeration itself took about **0.204 seconds**. All corresponding back-substitution classes were excluded.

The ordinary production proof completed naturally in approximately **615.974 seconds**, so no specialized solver was rebuilt or timed and no whole-number speedup is claimed. Its `$D=343$` number-field, ideal, and primitivity processing interval was approximately **451.926 seconds**. Earlier use of the certified empty table could potentially avoid that work, but this remains branch-cost evidence rather than a measured total ratio. See `work/mordell_5794643_curve_analysis.json`, SHA-256 `70f7cf8f599511e8be19126d3059c25b4892e05ab7e991b0164285cadc494d81`. This supports certifying suitable curves early while the main proof continues, without weakening the full-integer proof requirement.


### Candidate scan expanded from 1,000 to 10,000

The raw-proof prefilter could find all 1,000 candidates already complete while evidence collection was still running, leaving genuinely unfinished later numbers temporarily unscheduled. The production scheduler now reconstructs up to 10,000 candidates while retaining lazy capacity-limited filtering. A new regression proves that when the first 1,000 entries are complete, the scheduler selects entry 1001. The scheduler SHA-256 is `73e00dc8a99fe79e4799f5d48522291690a3d1fa86548555d0fe855b386ebad6`; the regression SHA-256 is `9da7d7e8c96a623e8ba47933133488a7385226d8a4c2dbce63b069b3fec4fc53`.

The full `make smoke` passed in approximately **1163.874 seconds**, with `frontier_scan_beyond_initial_1000=true` and `ALL_PARI_REGRESSIONS_PASSED` in `work/frontier_scan10000_full_regression.log`, SHA-256 `09d8c93aecbfb8153e1b26452bc2f212cfa7ff52e65a6c102bb4ac82a474a8bb`. During handoff, the old scheduler had no internal active GP. The external `5799761` task was preserved, and the new scheduler launched 23 internal workers without duplicating it. See `work/frontier_scan10000_handoff.json`, status `SCAN10000_SCHEDULER_PRODUCTION_DEPLOYED`, SHA-256 `3011ba701573dcca58a981f5c54ebc3abe1f4608c6a9f91cabc30f4ac700976d`.

The first production merge accepted 647 candidates and certified 644 new numbers with no rejection; see `work/frontier_scan10000_first_merge.json`, SHA-256 `e692b6e52ab098e82680ab59eb5fcb54efd8f1bf06e3bf2d5fc3fbd20d4ee3f0`. The external `5799761` proof then completed in approximately **497.471 seconds** with an empty solution set and proof SHA-256 `0928aa05eeb714bbf94ada50c4b232b373b181b79d86d15d6a00a57a4eb9ca02`. The contiguous prefix reached **5802088**, confirming both the new scheduler and external-job handoff in real production.


### Measured curve-path speedup on 5839037

For `5839037`, the `$D=29791$` branch corresponds to `$K=46128$`, with exact rank one and generator `$ (124,1364)$`. Independent verification gave saturation index 1 and the complete integral-point set `$ \{(124,-1364),(124,1364)\}$`. Both points fail the back-substitution conditions, so the corresponding descent class is rigorously excluded.

The ordinary path remained unresolved after approximately **789.679 seconds** with `THUE_ERROR D=29791 e_STACK`, which is not a badness proof. The certified-curve solver passed all known-witness regressions and completed the full-integer proof in approximately **139.765 seconds**, with `base=17,strong=10,ne=1074,after=0,inverted=0` and no solutions. The measured ordinary/curve wall-time ratio is approximately **5.650**. Including independent rank verification, certificate generation, solver construction, and witness tests, the driver took about **217.097 seconds**, still below the unresolved ordinary attempt.

This is a completed single-number comparison, not a conjectural speedup or a universal ratio. The unresolved ordinary output was not used as evidence; the curve proof was adopted. See `work/mordell_5839037_speed_comparison.json`, SHA-256 `b3e6f6f3ab89c787c3bce107575cfa31501ece50879df0cacd267638be4306b7`, and the primary Chinese reproduction section 8.397 for commands, solver and certificate hashes.


### Complete resolution of 5848415 using two certified curves

The integer `5848415` is now **certified bad**. Two independently verified Mordell curves were used without weakening the complete-integer proof requirement. For `$K=11098500295806768$`, PARI gave exact rank one and a rational generator, while Sage confirmed saturation index one and an empty complete integral-point set. For `$K=8833968$`, exact rank one and the generator `$ (273,3393)$` were independently checked; Sage again gave saturation index one and the complete integral-point set `$ \{(273,-3393),(273,3393)\}$` in about **0.384 seconds**. Both points fail the required coordinate-divisibility conditions on back-substitution. The same two-point table rigorously eliminates the classes for both `$ \delta=143$` and `$ \delta=429$`.

The remaining curve `$K=591044394451248$` has exact rank one, but neither the default nor effort-100 PARI search returned a generator. A 1200-second Sage search and a 300-second Heegner attempt also produced no usable generator. Extended prime-power filters and joint filters including the square condition on `$qh$` did not exclude the class. None of these unsuccessful experiments was treated as an empty integral-point set or used for classification.

The two certified tables were embedded in the current production solver baseline, including its general-integral-basis primitivity filter and cached field certification, rather than in the older selective baseline. This distinction matters: the older baseline unnecessarily invoked Thue on `$D=27$`, while the production baseline removes the nonprimitive rational representative 3. The derived solver SHA-256 is `3a6a8931d539061939fa1d9bdb87bbc05a2b909f2095b1ec64f2f19558e570df`. All four known witnesses for `$n=3,4,20$` were preserved before the full-integer run.

The accepted proof finished with `SEARCH_OK 5848415 base=682 strong=207 ne=28662 after=0 inverted=0 time=177598` and exactly one matching `CHUNK_FINISHED`. It has no solutions. Driver time was approximately **181.207 seconds**, GP time **177.598 seconds**, and the broader background task including evidence handling took about **252.970 seconds**. The primary certificate is `work/forward_cuberoot/thue_retries/000584/5848415_fullCuberoot.txt`, SHA-256 `863cc5726066ee18098baa0293e4aaba6eb77259ba834e3805fadd15842fba9a`. Independent `retry_actions()` and solution verification passed, atomic adoption and merging added one certification without rejection, and the contiguous prefix at that merge reached **5854658**. The redundant ordinary worker was then stopped and its incomplete output quarantined.

An earlier optional-inversion run printed `SEARCH_OK` after **1917.593 GP seconds**, but it also contained `CUBE_DESCENT_DEFER` and was therefore not accepted for classification. Its three target Thue segments for `$D=2197,2924207,78953589$` took approximately **611.892, 572.120, and 599.079 seconds**, respectively; all three are skipped by the new proof. The observed old/new GP-work ratio is about **10.797379**. This is explicitly **not** a ratio of two accepted certificates and must not be extrapolated to the whole range. A previous one-curve attempt timed out after 1200 seconds and is likewise not a formal timing baseline. The comparison record is `work/mordell_5848415_speed_comparison.json`, SHA-256 `4856e6b5d41cbcd03c3c3814402bdf786b669cf3c7b4bf533b46dc537c7fc88e`. Full reproduction commands and certificate hashes are in Chinese section 8.398; the ten-million classification remains incomplete.


### Joint descent filtering and a paired NOINVERT measurement

A new optional filter combines the cubic-descent congruence with the original square condition on `$qh$`. For a direct positive cube branch, write the original integer as `$N=dm^3$` and the reduced second coordinate as `$z=mq=crs$`, with `$h=N(N^2-1)/\delta^3$`. Then `$qh$` is a square exactly when `$mcrs\,h$` is a square, because the latter is `$m^2qh$`. If no residue pair satisfies both the descent equation and this square condition modulo 13 or 37, the finite descent class is rigorously excluded without a rank or integral-point computation.

For `5860545`, each of the two unresolved `$D=8$` classes has nine residue pairs modulo 13, but none survives the joint square condition. Their complete pair-by-pair checks are in `certificates/joint_descent_5860545_classes.json`. The first implementation incorrectly evaluated the new formula in the optional inverted descent and was rejected when the first-1,000 run reached `999`. Version 2 enables the filter only for direct branches that supply the original `$N`; inverted calls retain their original fallback. The corrected solver is `src/thue_crt_joint_descent_v2_cuberoot.gp`, SHA-256 `3bc212fe8b78c2e43fe2e94d1a1a39491a6e3082f3eb13c661641bc7e9eaa8b6`.

The first-1,000 run now passes with all 11 small witnesses. All 23 non-cube good integers were also freshly recomputed with optional inversion enabled, preserving all 26 solution rows. Standard regression independently reconstructs the three real residue classes and checks the original cubic relation and square condition for every pair. The actual-solution checker also passes on the joint solver in both modes: `DESCENT_ACTUAL_SOLUTIONS_OK 31 integer_classes=29 c_gt1=6 noninteger_c=0` by default, and `DESCENT_ACTUAL_SOLUTIONS_OK 43 integer_classes=35 c_gt1=6 noninteger_c=1` with `--even --max-delta 100`.

A separate paired benchmark avoids the earlier race in which the ordinary path completed before a specialized run began. Both solvers were freshly run with `NOINVERT=1` and wrote only to independent benchmark directories. The original production baseline took approximately **90.736 seconds** of driver time and **87.975 GP seconds**, with `ne=111`; the joint-filter version took approximately **76.748 seconds** and **71.901 GP seconds**, with `ne=109`. Both have `base=85,strong=59,after=0,inverted=0` and empty solution sets. The driver-time ratio is approximately **1.182265**, and the GP-time ratio is **1.223557**. Two modulo-13 exclusions are present in the new proof. See `work/joint_descent_v2_5860545_comparison.json`, SHA-256 `20e5e09edb87ee06c9875e541e47b3ebfe82256d3a63bba6d30aa86aefe571f4`.

This is a real same-switch improvement on one integer, not a whole-range estimate or a production deployment claim. Full project regression and a controlled scheduler handoff remain necessary. The algebraic derivation, the rejected inverted-boundary attempt, and exact reproduction commands are documented in Chinese theory section 138 and reproduction section 8.399.


### Selected-hit joint-filter benchmark batch

The paired experiment was expanded to four integers with at least one class eliminated by the joint filter. All eight proofs were freshly computed with `NOINVERT=1`, independently validated, and had empty solution sets. Driver-time ratios are approximately **1.182265** for `5860545`, **2.104456** for `5863089`, **1.003142** for `5861711`, and **1.007661** for `5863729`. The largest gain comes from eliminating two `$D=8$` classes in `5863089`; the other two comparisons are nearly flat, and `5861711` is slightly slower by GP time, with ratio **0.983191**.

Aggregate driver and GP-time ratios for these four cases are approximately **1.375025** and **1.371399**. These are deliberately selected hit cases, not a random sample, so the aggregate ratios are not estimates of whole-range performance. They demonstrate that meaningful gains can recur while remaining highly branch-dependent. The four newly checked classes contain 9, 9, 9, and 27 residue pairs, respectively, with zero joint survivors; see `certificates/joint_descent_pair_batch_classes.json`, SHA-256 `ef5d508394643c08aafe1a570d766a4e604835ee46adc975e935bc1fb6729355`. The full comparison is `work/joint_descent_v2_pair_batch_comparison.json`, SHA-256 `630ba3d9b119873a9cd028d098106f591ae5d43036b563c203947dcb33aa339a`. The subsequent production deployment is described below.


### Joint-filter production deployment and first proof acceptance

The final full project regression passed with `ALL_PARI_REGRESSIONS_PASSED`, including the first-1,000 run, all 26 witnesses, real residue-class reconstruction, and the scheduler source assertion. Internal time was approximately **1170.412 seconds**, wall time about **1172.652 seconds**, and the log SHA-256 is `549f7a9db9ee9254ced8405cc373bf0d024206ba145009c8323599c6f542d41c`. The independent 31-class and 43-class actual-solution checks also passed. An earlier regression failure caused by the previous production-hash assertion is preserved separately and is not presented as a pass.

For the controlled handoff, the old Python scheduler was frozen and its report preserved. Twenty complete outputs were salvaged and accepted, adding ten certifications with ten deduplicated candidates and no rejection. Only three genuinely unfinished integers were stopped and quarantined. Zombie `timeout` entries left by the frozen parent were distinguished from live GP processes rather than force-killed. After the old scheduler exited and its lock was confirmed free, the new 24-worker task `bash-rn6128ni` started with `src/thue_crt_joint_descent_v2_cuberoot.gp`, SHA-256 `3bc212fe8b78c2e43fe2e94d1a1a39491a6e3082f3eb13c661641bc7e9eaa8b6`.

The first 13 fresh production results were individually checked for new computation, solver and proof hashes, unique success and completion markers, clean logs, and empty solution sets. Atomic merging added **four new certifications**, deduplicated **nine candidates**, and rejected none. The checkpoint then contained **5,942,567 certified integers** with contiguous prefix **5,868,896**. See `work/joint_descent_first_production_verification.json`, SHA-256 `43161bc333d4093507a01f8736be7c12d6112bc66291eea0de5addc1844b394c`.

The deployed handoff record is `work/joint_descent_production_handoff.json`, status `JOINT_DESCENT_PRODUCTION_DEPLOYED`, SHA-256 `5698f5cc55833d7dd1464d64e90405671b4d1314dab6af1867ad2c56968b3d95`. This is actual production acceptance, not merely a source change. It does not remove the selected-sample bias of the benchmarks or imply that the ten-million classification is complete.


### Additional production-hit pairs

Among the first 117 fresh production proofs, `5869637` and `5870789` produced three joint-filter exclusions. Independent residue-by-residue checks cover 18 pairs modulo 37 and two sets of 9 pairs modulo 13, with zero joint survivors; see `certificates/joint_descent_production_pair_classes.json`, SHA-256 `7bf42082673cd8c76745fad1f303f62f225d3eda2a60bbe7f2c903811784a3d4`.

Both cases were then recomputed with `NOINVERT=1` on each solver. For `5869637`, the original/joint driver times were approximately **65.706 / 48.375 seconds**, a ratio of **1.358276**, and GP times were **63.452 / 45.347 seconds**, a ratio of **1.399255**. For `5870789`, driver times were **173.899 / 98.056 seconds**, a ratio of **1.773470**, and GP times were **169.839 / 85.571 seconds**, a ratio of **1.984773**. Both cases retain identical `base` and `strong` counts and empty solution sets, while the joint version enumerates 4 and 10 fewer norm candidates, respectively.

See `work/joint_descent_production_pair_comparison.json`, SHA-256 `6225817c6b9099c575f6ed2818afb92790b4af690d275302735e85e4698375f2`. These are additional production-hit cases, not a random performance sample or a whole-range completion estimate.

`5872271` supplies an important negative control. Its modulo-13 joint exclusion is valid, but the original solver already excluded the same class using the existing two-point table for `$K=665523$`. Both versions consequently report `ne=353`. The original driver time was approximately **66.823 seconds**, versus **69.313 seconds** for the joint version: a ratio of **0.964065**, making the joint version about 3.6% slower. Thus a joint-exclusion marker is not itself a speedup; meaningful gains require the filter to replace expensive rank, norm, or Thue work rather than an already cheap exclusion. See `work/joint_descent_production_5872271_comparison.json`, SHA-256 `f5442334009c32e862479d30730c759ac764f7f23dee1bd7b90a5129610f72b7`.


### Extended moduli in the v3 joint-filter candidate

A broader residue scan found seven classes that survive the existing modulo-13 and modulo-37 joint filters but have no joint survivor modulo 19 or 31. These are new exclusions rather than duplicate hits. Independent checks cover nine residue pairs per class modulo 19 and 54 per class modulo 31, while confirming 3, 18, or 27 survivors under each old modulus. See `certificates/joint_descent_extended_moduli_classes.json`, SHA-256 `5e21dd539ec25b65f8566d3ba3752db79a39c42f9a3090a24d0c48a4b7fb9081`.

The v3 solver adds only 19 and 31 to the direct-branch modulus set: `src/thue_crt_joint_descent_v3_cuberoot.gp`, SHA-256 `1d928ad1be7d6f1ed261a2154897aa0ca7bfdeded19dd49a389f752726da9cfe`. It passes the first-1,000 test, all 26 witnesses with optional inversion, and both 31-class and 43-class actual-solution checks. The extended classes are also included in the standard regression's independent residue reconstruction.

Two fresh `NOINVERT=1` comparisons show concrete gains. For `5873359`, v2/v3 driver times were approximately **114.297 / 87.313 seconds**, a ratio of **1.309048**, and GP times were **112.858 / 83.484 seconds**, a ratio of **1.351852**. For `5874369`, the ratios were **1.035765** by driver time and **1.048302** by GP time. Both cases enumerate two fewer norm candidates with unchanged `base`, `strong`, and empty solution sets. See `work/joint_descent_v3_pair_comparison.json`, SHA-256 `c052e78886f3815aa4e5859f33268729c0d498f01d36ae0ac899369e99c0295b`.

Production remains on v2 while the full project regression runs. Deployment of v3 still requires that regression, a controlled handoff, and acceptance of fresh v3 production proofs. The completed deployment is described below.


### v3 production deployment and first proof acceptance

The v3 full project regression passed with `ALL_PARI_REGRESSIONS_PASSED`, including independent reconstruction of all seven extended classes. Internal time was approximately **1297.790 seconds**, wall time about **1301.204 seconds**, and the log SHA-256 is `13b87d00b87e82b9394b6dc9c600babb3fbb1fe8a484807ee428b3919b39cb32`. The first-1,000 run, all 26 witnesses, and the scheduler source assertion also passed.

During the controlled handoff, the old v2 scheduler was frozen and its report preserved. Nine complete outputs were salvaged and accepted as nine new certifications without rejection. Eight genuinely unfinished integers were stopped and quarantined. After the old scheduler exited and its lock was confirmed free, the new 24-worker task `bash-wxh2jcwb` started with `src/thue_crt_joint_descent_v3_cuberoot.gp`, SHA-256 `1d928ad1be7d6f1ed261a2154897aa0ca7bfdeded19dd49a389f752726da9cfe`.

The first 47 fresh v3 production results were individually checked for new computation, solver and proof hashes, unique success and completion markers, clean logs, and empty solution sets. Atomic merging added **35 new certifications**, deduplicated **13 candidates**, and rejected none. The checkpoint then contained **5,952,949 certified integers** with contiguous prefix **5,879,248**. See `work/joint_descent_v3_first_production_verification.json`, SHA-256 `b67f70cb96293fd5e1af3e023dbebfe13d9508e4c72b28ba52163e661db05730`.

The deployed handoff record is `work/joint_descent_v3_production_handoff.json`, status `JOINT_DESCENT_V3_PRODUCTION_DEPLOYED`, SHA-256 `12b132743086037683fe1c10ebd386ca637dcd3f55f53a04ca0aa8861a6008d7`. Thus v3 has formally replaced v2 in production. The paired speed measurements remain selected hit cases rather than a whole-range estimate, and the ten-million classification remains incomplete.


### Prime-factor local obstruction and the v4 measurement

For a descent equation `$U^2+C=Bs^3$` with `$U=Ar^3+\mathrm{off}$`, any prime `$l\mid B$` forces `$(Ar^3+\mathrm{off})^2+C\equiv0\pmod l$`. Checking only the residue `$r$` can therefore eliminate a class without enumerating all `$l^2$` pairs. This is stronger than merely testing whether `$-C$` is a quadratic residue, because the cubic map need not pass through its square roots.

For `5879249`, the `$D=27000$` class has `$B=727$` and the correct constant `$C=675$`. An exhaustive check finds zero curve pairs modulo 727, while the old moduli 13, 19, 31, and 37 retain 3, 3, 33, and 18 joint survivors, respectively. See `certificates/joint_descent_5879249_mod727_class.json`, SHA-256 `e68014be1c0a542037e0d4d08a34ed77f8151bf151c70aad0ebdadd9cf86ca8f`. An earlier erroneous experiment using `$C=2700$` produced false hits and was discarded entirely; only the corrected `$C=675$` computation is used.

The v4 solver implements this necessary condition for prime factors up to 10,000. It passes the first-1,000 test, all 26 witnesses, and both 31-class and 43-class actual-solution checks. In the real proof, all four `$D=27000$` descent classes are eliminated and the Thue call disappears.

A fresh `NOINVERT=1` comparison gives v3 driver/GP times of approximately **646.739 / 630.017 seconds**, versus **177.285 / 171.499 seconds** for v4. The ratios are **3.648022** by driver time and **3.673590** by GP time. `ne` falls from 3935 to 3919 and `after` from 1 to 0, with empty solution sets on both sides. See `work/joint_descent_v4_5879249_comparison.json`, SHA-256 `9fb8fc6fdbdc7557d012f7473baa5d93b05334dec6d0fb01bdc3c13caa00b9c9`. This is a measured single-number result; v3 remains in production until the full regression and controlled handoff complete.

Three additional independent classes confirm that the method is not limited to one special constant. They occur in `5884705` with prime 2113, `5883823` with prime 4999, and `5885021` with prime 9181. Each has zero descent-curve pairs modulo the corresponding prime and is rigorously excluded. See `certificates/joint_descent_prime_factor_batch_classes.json`, SHA-256 `053b38710f5f7b8686168c4b6e3ae0652fc81409babe8dad38508444bdcf5b78`. These are class-level exclusions, not whole-integer certificates or proof of a universal speedup.


### v4 production deployment and first proof acceptance

The v4 full project regression passed with `ALL_PARI_REGRESSIONS_PASSED`, including `joint_descent_prime_factor_real_classes=1`. Internal time was approximately **1254.791 seconds**, wall time about **1258.126 seconds**, and the log SHA-256 is `874421aa494d2cb80a9d8ae42b6482d55c81d6f1db5d840e2e47d849b01f5d84`. The first-1,000 test, all 26 witnesses, extended-modulus checks, and scheduler source assertion also passed.

During the controlled handoff, the old v3 scheduler was frozen and its report preserved. Eleven complete outputs were salvaged and accepted as eleven new certifications without rejection. Nine genuinely unfinished integers were stopped and quarantined. After the old scheduler exited and its lock was confirmed free, the new 24-worker task `bash-p5l4d4ub` started with `src/thue_crt_joint_descent_v4_cuberoot.gp`, SHA-256 `16381c67c2874aa0bf1f45a193840f00adeb9e4bc3600a9682c2f4f94e5fc9e9`.

The first 14 fresh v4 production results were individually checked for new computation, solver and proof hashes, unique success and completion markers, clean logs, and empty solution sets. Atomic merging added **14 new certifications** with no deduplication or rejection. The checkpoint then contained **5,962,482 certified integers** with contiguous prefix **5,888,890**. See `work/joint_descent_v4_first_production_verification.json`, SHA-256 `4a256daebcea90c337697f570b450c79b764beb7eeee30feaa8ab15ea44d69e0`.

The deployed handoff record is `work/joint_descent_v4_production_handoff.json`, status `JOINT_DESCENT_V4_PRODUCTION_DEPLOYED`, SHA-256 `d0b1129b1b436e27ba021ca899cf98cbb97bb7dcf18f3307e7b3049b56b22541`. Thus v4 has formally replaced v3 in production. The single-number 3.65x result is not a whole-range speed estimate, and the ten-million classification remains incomplete.


### Flat comparisons for direct prime-factor hits

Two additional direct-branch cases were checked independently: prime 2767 in `5890943` and two classes involving prime 673 in `5890769`. All three classes have zero descent-curve pairs modulo the corresponding prime; see `certificates/joint_descent_direct_prime_factor_classes.json`, SHA-256 `a1aad901d7cc57758b041f0251f2295342fdde3cc7c82e8e81149d422c162d07`.

Fresh `NOINVERT=1` comparisons are nearly flat. For `5890943`, the v3/v4 driver ratio is **0.988837**, making v4 about 1.1% slower. For `5890769`, the ratio is **1.010083**, making v4 about 1.0% faster. Their `ne` counts are unchanged: 458 and 51,576, respectively. See `work/joint_descent_direct_prime_pair_comparison.json`, SHA-256 `f7a75b85b87cc655cd53f041c9ff362248574adc101fa5312632a6c8feb5f6a4`.

These results reinforce that an exclusion marker is not itself a speedup. Large gains occur only when the filter replaces genuinely expensive subsequent work, as in the `$D=27000$` case; otherwise the timing difference is essentially normal run-to-run variation.


### Modulo-9 joint filtering and the measured v5 speedup

For `5892739`, the `$D=343$` descent class has nine residue pairs modulo 9, but none satisfies the square condition on `$qh$`. The old moduli 13, 19, 31, and 37 retain 3, 3, 18, and 27 joint survivors, respectively, so modulo 9 supplies genuinely new coverage. See `certificates/joint_descent_5892739_mod9_class.json`, SHA-256 `ed3798dbd7c3bae628a4af0e20bff8ee1847f49fe1731a0df264a672820ce095`.

The v5 solver adds only modulo 9 to the direct joint filter: `src/thue_crt_joint_descent_v5_cuberoot.gp`, SHA-256 `25e0ee25a1453e0e5e8fc8c4eb9c83e9ca2ca743e07f116dc8d10f98ee52db74`. It passes the first-1,000 test, all 26 witnesses with optional inversion, and both 31-class and 43-class actual-solution checks. In the full proof, all six `$D=343$` classes are eliminated and the corresponding Thue call disappears.

The v4 production path took approximately **756.212 seconds**, versus **165.789 seconds** for v5: a driver-time ratio of **4.561284**. GP times were **746.975 / 164.529 seconds**, a ratio of **4.540081**. `ne` falls from 759 to 749, with empty solution sets on both paths. See `work/joint_descent_v5_5892739_comparison.json`, SHA-256 `5824620ba02b10ec03b1ae837356e536d65932b649fbc98484217e2dae98f31d`. This is a measured single-number comparison, not a universal ratio; v4 remains in production until the full regression and controlled handoff complete.

Modulo 9 also excludes one class in each of `5896321` and `5896591`, with nine curve pairs and zero joint survivors in each case. The old moduli still retain survivors, so these are additional independent examples rather than a one-off trick. See `certificates/joint_descent_mod9_batch_classes.json`, SHA-256 `c47b897d3448c8393f1054901b1315eb7748dc84b40d056dc268a83ef68ed3a4`. These class-level exclusions are not used to infer a speedup.


### v5 production deployment and first proof acceptance

The v5 full project regression passed with `ALL_PARI_REGRESSIONS_PASSED`, including `joint_descent_mod9_real_classes=1`. Internal time was approximately **1302.987 seconds**, wall time about **1305.656 seconds**, and the log SHA-256 is `f51d99e2afedd8ff44170e08bffb2667a9b775500ada64b671580cd29b5fc46e`. The first-1,000 test, all 26 witnesses, extended-modulus checks, prime-factor checks, and scheduler source assertion also passed.

During the controlled handoff, the old v4 scheduler was frozen and its report preserved. Sixteen complete outputs were salvaged, adding nine certifications with seven deduplicated candidates and no rejection. Five genuinely unfinished integers were stopped and quarantined. After the old scheduler exited and its lock was confirmed free, the new 24-worker task `bash-rq8w96c2` started with `src/thue_crt_joint_descent_v5_cuberoot.gp`, SHA-256 `25e0ee25a1453e0e5e8fc8c4eb9c83e9ca2ca743e07f116dc8d10f98ee52db74`.

The first 19 fresh v5 production results were individually checked for new computation, solver and proof hashes, unique success and completion markers, clean logs, and empty solution sets. Atomic merging added **one new certification**, deduplicated **18 candidates**, and rejected none. The checkpoint then contained **5,974,052 certified integers** with contiguous prefix **5,899,450**. See `work/joint_descent_v5_first_production_verification.json`, SHA-256 `87a81a9fa8630c860a7e524251fd854f1f44daca635e553cbad4f7aef13882dd`.

The deployed handoff record is `work/joint_descent_v5_production_handoff.json`, status `JOINT_DESCENT_V5_PRODUCTION_DEPLOYED`, SHA-256 `69b293af22900db77e8ec27dfbfd8e0a3828424e2e050cce5bb5b9e773bd0a67`. Thus v5 has formally replaced v4 in production. The single-number 4.56x result is not a whole-range speed estimate, and the ten-million classification remains incomplete.


### A complete shared Mordell table for 5900417 and the v6 candidate

Two unresolved descent classes for `5900417`, with `$delta=4$` and `$delta=12$`, both reduce to `$Y^2=X^3-199692$`. PARI independently gives exact rank one, trivial torsion, and the generator `$ (301,5203)$`. Sage verifies saturation index one and finishes the complete integral-point enumeration in about **0.762 seconds**, yielding exactly `$ (301,\pm5203)$`. See `certificates/mordell_K199692_5900417_integral.json`, SHA-256 `1672c25f4230bfd17bd169a587f59100272360091b574f862498110105f3d1e6`, and its Sage raw output with one `INTEGRAL_ENUMERATION_FINISHED` marker.

The two points do not survive back-substitution in either class. For the first, `$B=129$` divides neither coordinate. For the second, `$B=43$`, so the points give `$s=7,U=\pm121$`; the negative sign gives a negative offset, while the positive sign gives `$U-\mathrm{off}=103$`, not divisible by `$A=137219$`. Thus both classes are rigorously empty, rather than being declared empty merely from a rank bound. The independent analysis is `work/mordell_5900417_analysis.json`.

The v6 candidate differs from v5 only by adding this certified two-point table: `src/thue_crt_joint_descent_v6_cuberoot.gp`, SHA-256 `8693fed10e1869133c6f6eb90de1d1cfc7d8cd9f504ff36e77f0ce48583472ea`. The first-1,000 test, all 26 known witnesses, and the actual-descent-solution checks are required before deployment; full regression, scheduler handoff, and fresh-production acceptance are documented separately. No deployment is inferred merely from the new source file.

Both complete paths allow optional inversion but end with `inverted=0` and no solutions. The v5 driver time is approximately **555.443816 seconds**, versus **42.074464 seconds** with the table: a measured ratio of **13.201447** on this one integer. `$D=1728$` no longer enters Thue, `ne` decreases from 604 to 584, and `after` from 1 to 0. See `work/mordell_5900417_speed_comparison.json`, SHA-256 `7b39e021ee3627b91dd0cf767119b99f9b8fb459c2c2d5a8c00f8498a81c7e69`. This is not a whole-range throughput estimate. An additional scan of small prime and prime-power moduli found no replacement local obstruction; the negative result is preserved in `work/mordell_5900417_local_modulus_scan.json`. The ten-million classification remains incomplete.


### v6 production deployment and first proof acceptance

The v6 full project regression passed with `ALL_PARI_REGRESSIONS_PASSED`, including the first-1,000 test, all 26 witnesses, both real descent-class exclusions using the complete `$K=199692$` table, and the scheduler source assertion. Internal time was approximately **1326.403 seconds**, wall time about **1328.846 seconds**, and the log SHA-256 is `8f503680f69f54930d8d14350497b22d6c0e9d515d787d27d17b9a3653a97377`. The independent 31-class and 43-class actual-solution checks also passed.

During the controlled handoff, four complete in-flight outputs were adopted and fourteen genuinely unfinished integers were quarantined. The first checkpoint validation encountered a generation change: an old solutions index had been atomically replaced and removed after the previous index was read. This was not treated as a successful validation or as a mathematical failure. Recovery reinspected every changed proof and quarantined output and used the checkpoint write lock to validate the current index, counts, intervals, and witnesses. The record is `work/joint_descent_v6_salvage.json`, SHA-256 `fae0c5ec4beebe979e3b8ec39e7f4233c46f58d2fe802aa11500fbaec06fa48c`; the current handoff tool performs its final checkpoint validation under that lock.

After the old scheduler exited and its lock was confirmed free, the new 24-worker task `bash-a2vev8pk` started with `src/thue_crt_joint_descent_v6_cuberoot.gp`, SHA-256 `8693fed10e1869133c6f6eb90de1d1cfc7d8cd9f504ff36e77f0ce48583472ea`. The first 15 fresh production results were individually checked for new computation, solver and proof hashes, unique success and completion markers, clean logs, and empty solution sets. Atomic merging added **one new certification**, deduplicated **14 candidates**, and rejected none. The checkpoint then contained **5,988,632 certified integers** with contiguous prefix **5,910,520**. See `work/joint_descent_v6_first_production_verification.json`, SHA-256 `fc7e6cbedf1326c85a82c2af7204ffc6d9aa9e217f4739ad114dd348c119bfdd`.

The deployed handoff record is `work/joint_descent_v6_production_handoff.json`, SHA-256 `6b08cd2f274ec88a6a26b47b03756638012f7ab485a10b4f915911020f943283`, and the production manifest explicitly sets `production_changed=true`. Thus v6 has formally replaced v5. The single-number 13.20x measurement is not a whole-range speed estimate, and the ten-million classification remains incomplete.


### Batch recovery of 18 complete Mordell tables and the v7 candidate

A new recovery pass inspected completed frontier proofs rather than reclassifying active or already certified integers. It selected only curves with equal rank bounds and enough independent generators, recomputed the rank independently, verified saturation in Sage, finished integral-point enumeration, and checked every back-substitution. All **18** selected curves completed in about **23.663 seconds**: 15 have empty integral-point sets, three have two-point sets, and two have rank two. All covered descent classes are excluded; 25 classes with incomplete rank or generator evidence were not treated as certified. The independent audit is `work/mordell_frontier_table_harvest_audit.json`, SHA-256 `2b7f1f8dd7c64bd5034adf5a1def7df521020fb8c6f38253761b2e8071dccde3`.

The v7 candidate adds exactly these 18 tables after v6: `src/thue_crt_joint_descent_v7_cuberoot.gp`, SHA-256 `e93969830bf19dfac8226203b937c2f3eb4dd1074214d30b49e3dbbbf5f31323`. Empty tables and finite nonempty tables have distinct return conventions; a missing table still invokes the original complete fallback. The first-1,000 test, all 26 witnesses, and both 31-class and 43-class actual-solution checks pass.

For `5902345`, both solvers were freshly run with `NOINVERT=1 NOINVERTEDCUBEDESCENT=1`. The v6 driver time was approximately **417.970913 seconds**, versus **51.902020 seconds** for v7, a ratio of **8.053076**; the GP-time ratio is **8.178348**. Both have `base=321,strong=191,after=0,inverted=0` and no solutions, while `ne` decreases from 2004 to 1994. See `work/joint_descent_v7_5902345_noinvert_comparison.json`, SHA-256 `11216dd5e3d72983b5a0295641cffcaf0a44f84bf58483ed2f6752a4dc41097d`.

A separate run with optional inversion took about 96.415 seconds but had `inverted=1` and is not mixed into this comparison. The `5903983` experiment did not finish within 1200 seconds and is preserved as unresolved, not used as a badness proof or a speed measurement. These remain selected single-number results, not a whole-range estimate. v7 still requires full regression, a controlled handoff, and fresh production-proof acceptance before replacing v6.


### v7 production deployment and selective-inversion experiment

The v7 full project regression passed with internal time approximately **1307.391 seconds**, including independent back-substitution for all 18 new tables, exact solver-derivation checks, the first-1,000 test, and all 26 witnesses. During the controlled handoff, two complete in-flight proofs were adopted and seventeen unfinished integers were quarantined. Final checkpoint validation ran under the checkpoint write lock, avoiding the earlier cross-generation read failure. The new 24-worker task `bash-5f546lea` then started with the v7 solver.

The first **19 fresh v7 proofs** all passed independent validation and produced **19 new certifications**, with no deduplication or rejection. The acceptance snapshot contained **5,997,885 certified integers** and contiguous prefix **5,919,970**, with the same 23 non-cube good integers and 26 witnesses. See `work/joint_descent_v7_first_production_verification.json`, SHA-256 `a0ccf01224f5489500aa4f7dfb27161f2d0c48a2adf4320f814c103989685d6a`. The production manifest sets `production_changed=true`, so v7 has formally replaced v6. Chinese reproduction section 8.412 contains the full handoff and hashes.

A separate experiment restores `NOINVERTEDCUBEDESCENT`, skipping only the optional inverted cubic-descent sieve while preserving both inverted and direct Thue fallbacks. For `5903983`, the combined table-and-switch proof took approximately **123.279 seconds**, versus **246.793 seconds** on the old v5 path; both completed with `inverted=0` and no solutions. The ratio is **2.001903**, but it is not an isolated switch measurement because the 18 tables also apply. A previous 1200-second unfinished attempt was not used as a certificate. The enabled switch passes the first-1,000 test, all 26 witnesses, and both actual-solution checks, but it is not yet part of production. See Chinese theory section 144 and reproduction section 8.413.


### v8 production deployment and the v9/v10 candidates

The second batch of four independently audited Mordell tables brings v8 to 23 tables including the baseline. Its full regression passed in approximately **1253.104 seconds**. The controlled handoff adopted three complete outputs, quarantined nineteen unfinished integers, and validated the checkpoint under its write lock. The new 24-worker task `bash-c3566w04` then started. The first **21 fresh v8 proofs** all passed validation and produced **21 new certifications**, with no deduplication or rejection. The acceptance snapshot contained **6,004,452 certified integers** and contiguous prefix **5,928,106**, with the same 23 non-cube good integers and 26 witnesses. The manifest sets `production_changed=true`, so v8 is now the production version. Its paired `5915201` improvement is a modest **1.243269x**, not a whole-range estimate.

The third batch of two tables and the selective-inversion switch forms the v9 candidate, with 25 tables. Its preflight explicitly records `NOINVERTEDCUBEDESCENT=1`, and the paired `5919697` ratio is **1.540334**. A new wrapper fixes every source and environment hash before starting full regression; starting that regression is not a pass or deployment claim.

The fourth batch of six tables forms v10, with 31 tables and a completed preflight. For `5923329`, two descent classes share one empty curve, and the fresh `NOINVERT=1` comparison gives **1.697382x**. Both v9 and v10 still require their own full regression, controlled handoff, and fresh-production acceptance. See Chinese theory section 145, reproduction sections 8.414–8.416, and performance sections 231–232.


### Continuous curve harvesting and the v9 regression correction

A continuous watcher now recovers exact-rank Mordell curves only when the source proof, rank evidence, or curve artifact changes. Failed or incomplete work is preserved as deferred rather than blindly recomputed, and completed tables are never adopted into production without the usual regression and proof acceptance. Its first live pass completed three empty curves, one of rank two, all independently audited. Together with the fifth batch of three empty curves, this gives six complete tables and brings the v11 candidate to 37 tables. See `work/mordell_frontier_table_harvest_batch6_combined_audit.json`, SHA-256 `ea4fe4508d451def0ac405f442ef8f11c9ecbda5d45e81ff29d2dd4b97c22613`.

The first v9 full regression failed with `KeyError: 'environment'` because the test read that field from the witness subreport instead of the top-level preflight report. The failed log is preserved. The regression now validates the top-level report, environment, and hashes, and has been rerun from the beginning under separate retry filenames. Starting the retry is not a pass or deployment claim, and v8 production was unaffected. Details are in Chinese theory section 146 and reproduction section 8.417.


### v9 deployment, faster handoffs, and a strong v12 comparison

The v9 full regression passed in approximately **1310.737 seconds**. The initial preflight-field error and the later wrapper's relative-path error are preserved as distinct engineering issues, with the successful raw log and recovery record kept separately. The new 24-worker task `bash-t81c5h8b` runs with `NOINVERTEDCUBEDESCENT=1`. All **17 fresh production proofs** passed, adding **five certifications** and deduplicating **12**, with no rejection. The acceptance snapshot contained **6,013,047 certified integers** and contiguous prefix **5,936,068**. No proof invoked inverted cubic descent with negative `$delta$`, while the direct Thue fallback remained present. v9 is now the production version.

The optimized handoff skips only repeated stat calls for unchanged inherited sources; every new or changed proof is still re-read and verified. Its wall time fell from approximately **743.351 seconds** to **84.753 seconds**, about **8.77x** less handoff overhead, not a whole-range solver speedup. Index, count, interval, witness, conflict, and write-lock checks remain in force.

The v12 candidate has 44 tables. For `5930387`, its empty curve reduces driver time from approximately **864.900 seconds** to **87.498 seconds** under identical `NOINVERT=1` settings: **9.884792x** by driver time and **9.753819x** by GP time. Neither path invokes Thue for `$D=27$`; the dominant avoided work is approximately **773.654 seconds** of ideal-representative and related processing, not a Thue call. See Chinese theory section 147 and reproduction sections 8.419–8.420. v12 still requires full regression and production acceptance.


### v10 deployment and generator-completion proofs

The v10 full regression passed in approximately **1193.419 seconds**, and its controlled handoff completed in **125.444 seconds** with 24 unfinished integers quarantined. The new 24-worker task `bash-tflwmv50` then started. All **nine fresh production proofs** passed and added **nine certifications**, with no deduplication or rejection. The acceptance snapshot contained **6,017,133 certified integers** and contiguous prefix **5,940,166**, with the same 23 non-cube good integers and 26 witnesses. The manifest sets `production_changed=true`, so v10 is now the production version.

For `$K=500701683$`, `ellrank` with effort 100 supplied the missing second independent rank-two generator. Sage verified saturation index one and finished an empty integral-point set. For `$K=704199123$`, the initial saturation index three was rejected as a certificate. Exact PARI arithmetic verified `$Q=3G$`, restoring a primitive generator; the new saturation index is one, and complete integral enumeration is empty. Invalid or unfinished original outputs are preserved rather than having their logs edited. The watcher now clears deferred entries automatically once a valid certificate exists.

`$K=72101042352$` still lacks a generator and cannot be treated as an empty curve; its complete fallback remains necessary. See Chinese theory section 148, reproduction section 8.421, and performance sections 236–237.


### v11 deployment and the v13 generator-repair candidate

The v11 full regression passed in approximately **1379.475 seconds**. Its handoff adopted one complete in-flight proof and quarantined 22 unfinished integers in about **111.350 seconds**. The new 24-worker task `bash-8qqa3aqu` then started. The first **22 fresh proofs** all passed, adding **nine certifications** and deduplicating **13**, with no rejection. The acceptance snapshot contained **6,022,226 certified integers** and contiguous prefix **5,944,936**, with the same 23 non-cube good integers and 26 witnesses. The manifest sets `production_changed=true`, so v11 is now the production version.

The v13 candidate combines the effort-completed rank-two empty curve, the empty curve repaired from a tripled generator, and a newly observed empty curve, for 47 tables total. Its preflight passes with the selective environment enabled. For `5943631`, both solvers were freshly run with `NOINVERT=1`: v12 took approximately **92.744 seconds**, versus **71.449 seconds** for v13, giving **1.298039x** by driver time and **1.294854x** by GP time. `ne` decreases from 2745 to 2743. See `work/joint_descent_v13_5943631_noinvert_comparison.json`, SHA-256 `984d19ae7ad99f8e7b3cdaa9a75c72ae3ab88bb99b2b6aabab346e8d8864de99`.

v13 has not yet completed full regression or a production handoff. The missing-generator curve `$K=72101042352$` still requires its original complete fallback. Details are in Chinese reproduction sections 8.422–8.423 and performance sections 238–239.


### A direct tripled-generator repair benchmark

For `5939441`, both v12 and v13 were freshly run with `NOINVERT=1`. Driver times were approximately **53.434 seconds** and **42.803 seconds**, respectively, giving **1.248380x** by driver time and **1.228611x** by GP time. Both have `inverted=0` and no solutions, while `ne` decreases from 563 to 561. The exact relation `$Q=3G$` restores a primitive generator, whose saturation index is one and whose complete integral-point set is empty. See `work/joint_descent_v13_5939441_noinvert_comparison.json`, SHA-256 `4cc6f3949e9590e7f8bf90afa9960317f7b80532652664e40707949c609d20c6`. Other new tables are also present, so this is not a one-parameter isolated experiment; v13 still requires its own regression and acceptance.


### v12 deployment and the verified cost of the 9.88x case

The v12 full regression passed in approximately **1294.088 seconds**. Its handoff completed in **101.736 seconds**, adopting five complete in-flight proofs and quarantining 17 unfinished integers. The new 24-worker task `bash-kldlkuc6` then started. All **seven fresh production proofs** passed and added **seven certifications**, with no deduplication or rejection. The acceptance snapshot contained **6,026,245 certified integers** and contiguous prefix **5,949,158**, with the same 23 non-cube good integers and 26 witnesses. The manifest sets `production_changed=true`, so v12 is now the production version.

For `5930387`, the fresh `NOINVERT=1` comparison gives **9.884792x** by driver time and **9.753819x** by GP time. Neither path invokes Thue for `$D=27$`; the main avoided work is approximately **773.654 seconds** of ideal-representative and related processing, eliminated earlier by the empty curve table. Thus this is not a skipped `$D=27$` Thue call. The comparison is `work/joint_descent_v12_5930387_noinvert_comparison.json`, and the stage analysis is `work/joint_descent_v12_5930387_D27_stage.json`.

This remains a selected difficult-branch measurement, not a whole-range estimate. v13 still requires its own full regression, controlled handoff, and fresh-production acceptance. See Chinese reproduction section 8.425 and performance section 241.



### v13 production deployment and the activation boundary for v14 curve tables

The v13 full project regression passed in approximately **1320.987 seconds** internally and **1323.391 seconds** of wall time. Its controlled handoff took approximately **108.374 seconds**, adopted four complete in-flight proofs, quarantined nineteen unfinished integers, and added seventeen certifications. After the old scheduler had exited and its lock was verified free, the new 24-worker task `bash-iocixfqp` started. All **29 fresh production proofs** passed hash, original-cubic-sum, and atomic-merge validation, producing **23 new certifications** and **six deduplicated proofs**, with no rejection. The acceptance snapshot contained **6,032,499 certified integers** and contiguous prefix **5,954,702**, with the same 23 non-cube good integers and 26 witnesses. The manifest sets `production_changed=true`; v13 is now the production version.

v14 adds two rank-one curves with saturation index one and complete empty integral-point sets, bringing the cumulative total to 49 tables. The audit also exposed an important distinction: their historical descent classes are valid and excluded by back-substitution, but on the current v13/v14 full paths for their source integers, earlier local filters already eliminate those classes. The new tables are therefore not activated in either paired run, and `ne` is unchanged. Wall-time differences cannot be attributed to the new tables. The regression now rejects a vacuous zero-class benchmark being presented as a curve-exclusion measurement and explicitly records zero activation. v14 still requires full regression and production acceptance. See Chinese theory section 149, reproduction sections 8.426–8.427, and performance sections 242–243. The complete ten-million classification remains unfinished.



### v14 regression and handoff, and v15 with genuinely activated tables

The v14 full regression passed in approximately **1335.545 seconds**, explicitly recording `joint_descent_paired_curve_table_activated=false` and zero current curve classes. Its handoff took approximately **108.628 seconds**; all 23 in-flight integers were unfinished and quarantined, while 31 new certifications were merged. The handoff snapshot contained **6,039,972 certified integers** and contiguous prefix **5,962,980**. The new 24-worker task `bash-ue9c2a1h` has started, but v14 is not marked deployed until its fresh-production acceptance completes.

Eighteen further curves passed six independent batch audits and a combined recheck. Fifteen have complete empty integral-point sets and three have nonempty finite sets; the batch includes rank-two and rank-three curves, and every covered class is excluded by back-substitution. They bring v15 to 67 tables. The first-1,000, all-witness, and actual-descent preflights pass. For `5956499`, fresh v14/v15 runs with inversion disabled took approximately **246.997 seconds versus 108.040 seconds**, giving **2.286156x** by driver time and **2.284028x** by GP time. For `5959439`, both a rank-one and a rank-two empty curve activate, reducing driver time from approximately **119.279 seconds to 45.331 seconds**, giving **2.631263x** and **2.584364x**, with `ne` decreasing from 2577 to 2565. Both proofs are complete with no solutions, and the specified table markers occur only in v15. These remain selected-number measurements. The v15 full regression is running; it has not been handed off or deployed.

For the joint local sieve, the identity `$q^3h=(qh)q^2$` proves that `$qh$` and `$q^3h$` have the same quadratic-residue status modulo a prime. This permits a precomputed square-residue lookup instead of repeated `issquare(Mod(...))`; the composite modulus 9 retains the original test. After correcting the test driver, **24,768 parameter cases** agreed exactly with a clean log. An experimental solver has been derived, but it still requires complete preflights and performance measurements and is not in production. See Chinese theory section 150, reproduction sections 8.428–8.430, and performance sections 244–245.



### v14 accepted through 90 fresh production proofs

All **90 fresh v14 production proofs** passed hash, complete-success-marker, original-cubic-sum, and atomic-merge validation. They added **five new certifications** and deduplicated **85 proofs** already supplied by the parallel raw CPU/GPU searches, with no rejection. Deduplication is not a failure or missing evidence. The acceptance snapshot contained **6,043,074 certified integers** and contiguous prefix **5,964,528**, with the same 23 non-cube good integers and 26 witnesses. See `work/joint_descent_v14_first_production_verification.json`, SHA-256 `daf0bcac6e362f82c22ebdf3022cba20e542771fb9c352a91531b45e634a97c9`.

The handoff record is `work/joint_descent_v14_production_handoff.json`, SHA-256 `4cb707f54fe2f1763d19be0014a1a6ad78b14ff36a144d3ea5eec8a2e2a95fca`. The production manifest is `certificates/joint_descent_v14_solver.json`, SHA-256 `cde7b78cb97388eafd61910a7cdffdea44870a1988d5c7825ed18ff74f84c924`, with `production_changed=true`. Thus v14 formally replaces v13, while its two new tables still have correctness rather than source-number speedup evidence. The v15 full regression and joint-filter experiment continue separately and are not in production. See Chinese reproduction section 8.431. The complete ten-million classification remains unfinished.



### Correctness of the lookup experiment, but a negative performance result

The joint-filter experiment passed 24,768 old/new decision comparisons, the first-1,000 test, all 26 witnesses, and both actual-descent suites, but its performance result does not support deployment. For `5400207`, fresh v15/experimental full proofs took approximately **51.270 seconds versus 54.711 seconds**, with identical branch counts. Three paired local-function timing rounds took approximately **5,249 ms versus 7,550 ms**, an old/new ratio of **0.695232**. The built-in `issquare(Mod(...))` outperforms constructing lookup tables for these calls. The experiment is therefore retained as algebraic and testing evidence only and is not included in v16 or production. See `work/joint_fast_filter_5400207_noinvert_comparison.json` and `work/joint_fast_filter_microbenchmark_retry1.json`.

Seventeen additional curves passed ten independent audit batches: thirteen empty integral-point sets and four nonempty finite sets, including two rank-two curves. They bring v16 to 84 tables, and its preflight passes. The slower lookup experiment is not included. Two full v15/v16 pairs are running; regression, handoff, and fresh-production acceptance are still required.



### v15 production deployment and the contiguous-prefix boundary

The v15 full regression passed in approximately **1356.449 seconds**, covering all 18 new tables, 67 cumulative tables, and an explicit `curve_table_activated=true` paired check. Its controlled handoff took approximately **104.226 seconds**, adopted three complete in-flight proofs, quarantined seventeen unfinished integers, and added fourteen certifications. The new 24-worker task `bash-3uks7uyw` then started.

All **22 fresh production proofs** passed, adding **15 certifications** and deduplicating **seven**, with no rejection. The acceptance snapshot contained **6,047,350 certified integers** and contiguous prefix **5,964,528**, with the same 23 non-cube good integers and 26 witnesses. The manifest `certificates/joint_descent_v15_solver.json` sets `production_changed=true`, SHA-256 `d3cc82b2af0e529fbd0a7856c315cb3a7d944dc6db735c1dd91163cea483a8b4`; v15 formally replaces v14.

The contiguous prefix remained 5,964,528 through handoff and acceptance because the next integer still lacks a complete proof. Increasing the total certified count is not a substitute for contiguous coverage, and unfinished integers are not declared bad. See Chinese reproduction section 8.433. Work on v16 and further curve audits continues; the complete ten-million classification is unfinished.



### Two activated v16 pairs and point-by-point exclusion of finite tables

The seventeen new v16 tables passed ten independent audit batches: thirteen empty integral-point sets and four nonempty finite sets, bringing the cumulative total to 84. For `5963567`, the empty curve `$K=90519147$` reduces fresh driver time with inversion disabled from approximately **402.300 seconds to 154.373 seconds**, giving **2.606014x** by driver time and **2.602183x** by GP time; `ne` decreases from 5033 to 5031.

Both finite tables for `5964769` activate. The rank-one curve `$K=7277278512$` has the two points `$ (7036,\pm583988)$`, excluded respectively by a nonpositive offset and a nonintegral `$r$`. The rank-two curve `$K=65495506608$` has the four points `$ (12313,\pm1342117),(33852,\pm6223140)$`, all excluded because their coordinates are not divisible by the required `$B$`. Driver time falls from approximately **213.541 seconds to 49.185 seconds**, giving **4.341635x** by driver time and **4.388967x** by GP time; `ne` decreases from 12132 to 12122.

Both pairs are fresh complete proofs with no inversion and no solutions, and the specified table markers occur only in v16. Finite tables are not empty tables: exclusion relies on complete enumeration followed by point-by-point back-substitution. The v16 full regression is running, with handoff and deployment still pending. These ratios are not whole-range estimates. See Chinese theory section 152, reproduction section 8.434, and performance section 249.



### v17 candidate: six complete curves for one integer

Three further watch batches contain twelve independently audited curves: eight empty integral-point sets and four nonempty finite sets, including two rank-two curves. They bring v17 to 96 tables, and its preflight passes. Six difficult descent classes for `5967053` now have complete curve certificates. In particular, `$K=3828612528$` has exact rank three and ten integral points: six fail the coordinate-divisibility condition, two have a nonpositive offset, and two give a nonintegral `$r$`. All are excluded, with no survivors.

These six curves cover different `$\delta$` values and parameter classes; one table's conclusion cannot be transferred to another class without proof. Fresh v16/v17 comparisons for `5967053` and `5971629` are running with inversion disabled. No v17 speed ratio has been accepted yet, and full regression, handoff, and production acceptance remain pending. See Chinese theory section 153 and reproduction section 8.435.



### v17 pairs at 14.83x and 3.75x; v16 regression passes

For `5967053`, six difficult descent classes have independent complete curve certificates. Fresh v16/v17 runs with inversion disabled took approximately **506.969 seconds versus 34.178 seconds**, giving **14.833189x** by driver time and **15.887178x** by GP time. `ne` decreases from 2110 to 2056 and `after` from 2 to 0. All six new table markers occur only in v17. This is joint elimination of necessary branches by independent curves, including the rank-three ten-point table, not a skipped proof or a finite table mistaken for an empty one.

For `5971629`, the rank-two empty curve `$K=83873150052883632$` covers two classes. Driver time falls from approximately **243.685 seconds to 64.978 seconds**, giving **3.750289x** by driver time and **3.800916x** by GP time, with `ne` decreasing from 503 to 493. Both pairs are fresh complete proofs with no inversion and no solutions; logs, hashes, certificates, and back-substitution all pass. These strong results are specific to multi-branch difficult integers, not fixed whole-range estimates.

The v16 full regression passed in approximately **1435.689 seconds**, covering 17 new tables and 84 cumulative tables, and its controlled handoff is underway. The v17 candidate has 96 tables and still requires its own regression, handoff, and production acceptance. Five further audited curves form the v18 candidate with 101 tables; its preflight passes and paired runs are active. See Chinese reproduction section 8.436 and performance section 250.



### v16 production and the branch-dependent v18 results

The v16 full regression passed in approximately **1435.689 seconds**. Its handoff took approximately **105.826 seconds**, adopted four complete proofs, quarantined sixteen unfinished integers, and added 24 certifications. All **eight fresh production proofs** passed, adding **five certifications** and deduplicating **three**, with no rejection. The acceptance snapshot contained **6,055,898 certified integers** and contiguous prefix **5,975,746**. The manifest `certificates/joint_descent_v16_solver.json` sets `production_changed=true`, SHA-256 `26aa30863e7dfc57fe3aa193e86947b17927c8be553b66b3ecdab809969b10f0`; v16 formally replaces v15.

v18 has 101 tables. The rank-two empty curve `$K=3201267$` activates for `5973839`, reducing fresh v17/v18 driver time from approximately **84.448 seconds to 51.706 seconds**, giving **1.633231x** by driver time and **1.642375x** by GP time, with `ne` decreasing from 402 to 400. In contrast, the same two-point table covers and activates for both classes of `5973501`, but driver time is approximately **70.595 seconds versus 75.882 seconds**, a ratio of **0.930314**, and the GP ratio is **0.993630**. There is no speedup evidence for that case. Three new empty curves for `5971967` eliminate some branches, but other curve classes remain unresolved, so the integer is not certified by curves alone.

One curve can cover several descent classes: curve count and covered-class count are not interchangeable. Actual activation of a finite table does not guarantee a faster whole-number proof. v18 still requires full regression, handoff, and production acceptance. Five further empty curves form the v19 candidate with 106 tables; its preflight passes and paired runs are active. See Chinese theory section 155, reproduction sections 8.437–8.438, and performance sections 251–252.



### v17 regression passes; two modest v17-to-v19 improvements

The v17 full regression passed in approximately **1286.897 seconds**, covering 12 new tables, 96 cumulative tables, and all six paired curve classes. Its controlled handoff is underway.

v19 has 106 tables. For `5975499`, the rank-one empty curve `$K=42847905958801200$` covers and activates for two descent classes. Fresh v18/v19 driver times are approximately **89.712 seconds versus 77.617 seconds**, giving **1.155826x** by driver time and **1.170170x** by GP time, with `ne` decreasing from 1796 to 1794. For `5975857`, the rank-two empty curve `$K=10589357232$` activates, reducing driver time from approximately **41.525 seconds to 30.760 seconds**, giving **1.349962x** by driver time and **1.344749x** by GP time, with `ne` decreasing from 2917 to 2913.

Both pairs are fresh complete proofs with no inversion and no solutions, and their logs, hashes, certificates, and back-substitution pass. These gains are smaller than the multi-curve v17 case, illustrating that coverage and cost structures vary by integer; table counts and version numbers do not determine speed ratios. v18 is next for full regression and handoff, while v19 remains a candidate. See Chinese reproduction section 8.439 and performance section 253.



### v17 production and the conservative missing-generator boundary

The v17 full regression passed in approximately **1286.897 seconds**. Its handoff took approximately **110.578 seconds**, adopted one complete proof, quarantined 22 unfinished integers, and added nineteen certifications. All **three fresh production proofs** passed, adding **two certifications** and deduplicating **one**, with no rejection. The acceptance snapshot contained **6,060,868 certified integers** and contiguous prefix **5,981,890**. The manifest `certificates/joint_descent_v17_solver.json` sets `production_changed=true`, SHA-256 `5ae8b5df87922a9a178c95d12c49406ec1d6d29be62c0236bb70682c2de29640`; v17 formally replaces v16.

The independent point search for `$K=72101042352$` used effort 1000 and hit the one-hour timeout with exit code 124. Both output and error log are empty, so it supplied no new generator or rank evidence. This is only an unfinished computation, **not an empty curve**. The record `work/mordell_5903983_effort1000_gap.json` explicitly states `generator_found=false`, `integral_point_certificate=false`, and `complete_fallback_required=true`; the complete fallback remains necessary.

Seven further audited curves form the v20 candidate with 113 tables. Its preflight passes and paired runs are active. See Chinese theory section 156 and reproduction section 8.440. The complete ten-million classification remains unfinished.



### v18 regression and consolidated v22: less repeated regression, not less validation

The v18 full regression passed in approximately **1258.594 seconds**. Its controlled handoff took approximately **109.906 seconds**, adopted one complete proof, quarantined 23 unfinished integers, and added two certifications. The final handoff snapshot contained **6,065,028 certified integers** and contiguous prefix **5,986,036**. The new 24-worker task `bash-srd302sv` has started, but deployment awaits fresh-production acceptance.

To avoid three separate intermediate regressions for v19, v20, and v21, consolidated v22 adds their 16 complete curves directly to v18, for 117 integral-point tables. The merge consumes nine original audits, not second-hand nested summaries. Structural verification shows that v22 and intermediate v21 have the same **241 `$K$`-conditional mappings, including other caches, and identical non-table code**, with different table order. The counts 241 and 117 are different conventions and are not conflated. The v22 preflight passes and its own full regression is running; v19/v20/v21 are not production versions.

For `5975747`, the two-point curve `$K=849072$` activates. A recent fresh v19 baseline and a fresh v22 run took approximately **547.879 seconds versus 50.324 seconds**, giving **10.887024x** by driver time and **10.826357x** by GP time, with `ne` decreasing from 2223 to 2213. For `5981743`, the two-point curve `$K=42322608$` activates, reducing driver time from approximately **61.645 seconds to 26.273 seconds**, giving **2.346342x** by driver time and **2.327650x** by GP time, with `ne` decreasing from 310 to 306. Baselines were independently computed fresh proofs; v22 was also freshly computed, and all hashes and timing sources are preserved.

These strong ratios remain specific to difficult branches, not whole-range throughput. Consolidation reduces repeated version-management work, not mathematical validation. See Chinese theory section 157, reproduction section 8.441, and performance section 255.



### v18 accepted through 43 fresh production proofs

All **43 fresh v18 production proofs** passed hash, complete-success-marker, original-cubic-sum, and atomic-merge validation. They added **two certifications** and deduplicated **41 proofs** already supplied by the parallel raw CPU/GPU searches, with no rejection. Deduplication is not a proof failure. The acceptance snapshot contained **6,066,982 certified integers** and contiguous prefix **5,986,036**, with the same 23 non-cube good integers and 26 witnesses. See `work/joint_descent_v18_first_production_verification.json`, SHA-256 `6cedce699243e095491f964f1fd3507d9d1433d303e3e9a0f41a7a21c73c6e6f`.

The handoff record is `work/joint_descent_v18_production_handoff.json`, SHA-256 `beb11de0aaa3ed862138cb4ae10777245f5ca8bf4ec4df862fd6a29412ad575d`. The production manifest is `certificates/joint_descent_v18_solver.json`, SHA-256 `fc80fbeb5445cbb3ec96b16d1b11cecfc8002dc17c398f6746ed9652758c4f8a`, with `production_changed=true`. Thus v18 formally replaces v17. Consolidated v22 is still undergoing regression and is not yet a production version. See Chinese reproduction section 8.442.



### Consolidated v22 production and a saturation-repaired curve

The consolidated v22 full regression passed in approximately **1331.043 seconds**. Its handoff took approximately **108.365 seconds**, adopted three complete proofs, quarantined twenty unfinished integers, and added sixteen certifications. All **23 fresh production proofs** passed and added **23 new certifications**, with no deduplication or rejection. The acceptance snapshot contained **6,071,894 certified integers** and contiguous prefix **5,991,256**. The manifest `certificates/joint_descent_v22_solver.json` sets `production_changed=true`, SHA-256 `4fed455a8d5c8a3b657268645c476189ba7e7730c25698fb27593f4a90977c06`; v22 formally replaces v18, while v19/v20/v21 were not deployed.

For v23, the empty curve covering two classes of `5988977` gives v22/v23 driver times of approximately **211.854 seconds versus 49.611 seconds**, or **4.270312x** by driver time and **4.559083x** by GP time. The two-point curve for `5988923` gives **108.725 seconds versus 45.447 seconds**, or **2.392368x** and **2.396173x**. The v23 full regression is running.

For `$K=34303357872$`, the exact relation `$Q=5G-2P$` repairs saturation index five to one. Complete enumeration gives eight integral points, all excluded by back-substitution. The repair audit is `work/mordell_K34303357872_saturation_repair_audit.json`, SHA-256 `9199d28f27241906b0e0d95f46e7b727090af65928f498806d977c75423b768d`. This is not an empty curve: its points are `$ (8113,\pm706895),(15276,\pm1878948),(39396,\pm7817292),(106932,\pm34966764)$$. v24 includes this table and passes preflight; its full paired run is still active. See Chinese theory section 158, reproduction section 8.443, and performance section 257.



### The saturation-repaired v24 table gives a 1.41x measured case

For `5989465`, fresh v23/v24 runs with inversion disabled and no solutions took approximately **336.840 seconds versus 238.397 seconds**, giving **1.412938x** by driver time and **1.408996x** by GP time. `ne` decreases from 58143 to 58133. The eight-point table for `$K=34303357872$` appears only in v24, while the older `$K=849072$` table remains active. Other unresolved classes still use the complete fallback, so the integer is not certified by curves alone.

The comparison is `work/joint_descent_v24_5989465_noinvert_comparison.json`, SHA-256 `2a786cf2bf0e6bbb15f04ce65defb4b9138de5d4f979ce247cfe3d71299aee28`. Thus the `$Q=5G-2P$` saturation repair has both complete mathematical evidence and a measured benefit for this integer, without implying a whole-range ratio. v24 still requires full regression, handoff, and fresh-production acceptance. Seven further curves form the v25 candidate with 131 tables; preflights and paired runs are active. See Chinese reproduction section 8.444 and performance section 258.



### v25: an empty-curve 4.86x case and a six-point-table 1.24x case

For `5993567`, the empty curve `$K=105792998832$` activates, reducing fresh v24/v25 driver time from approximately **310.386 seconds to 63.818 seconds**, giving **4.863630x** by driver time and **4.716143x** by GP time; `ne` decreases from 935 to 931. For `5991523`, the rank-two six-point curve `$K=2404028592$` activates, reducing driver time from approximately **85.424 seconds to 68.854 seconds**, giving **1.240659x** by driver time and **1.272975x** by GP time; `ne` decreases from 493 to 489.

Both pairs are fresh complete proofs with no inversion and no solutions. Table markers occur only in v25, and rank, saturation, complete integral-point sets, and point-by-point back-substitution all pass. The six-point table is not empty; exclusion follows complete enumeration and back-substitution. Comparisons are `work/joint_descent_v25_5993567_noinvert_comparison.json`, SHA-256 `085f3972bf270ad70b01ce827372719406d85d7c216da8c66d5d6d21ffabbd04`, and `work/joint_descent_v25_5991523_noinvert_comparison.json`, SHA-256 `1b34f100ccf41a18e3afa6d2cc1f288da2b6d7138153f81d9e0b7cbd30892704`.

Five further empty curves form the v26 candidate with 136 tables, with preflights and pairs active. v23 is in production and v24 is undergoing full regression; these states remain distinct. See Chinese reproduction section 8.445 and performance section 259.



### v23 production and the unresolved ellheegner attempt

The v23 full regression passed in approximately **1339.803 seconds**. Its handoff took approximately **102.701 seconds**, adopted four complete proofs, quarantined eighteen unfinished integers, and added eighteen certifications. All **90 fresh production proofs** passed, adding **25 certifications** and deduplicating **65**, with no rejection. The acceptance snapshot contained **6,077,178 certified integers** and contiguous prefix **5,998,126**. The manifest `certificates/joint_descent_v23_solver.json` sets `production_changed=true`, SHA-256 `93ab7547d254e5257172325d2a808d687d7b3bf57c4ad02ace56d6df7d61a3b7`; v23 formally replaces consolidated v22.

The `ellheegner` attempt for `$K=72101042352$` hit the 600-second timeout with exit code 124 and returned no generator. Standard output is empty, while the error log contains only stack-adjustment warnings. The record `work/mordell_5903983_ellheegner_gap.json`, SHA-256 `4c1a13e41bb4dc1cb63c565a71a70cfecbdab1712bf860f7fe10dd28d0e0e027`, explicitly states `generator_found=false`, `new_rank_evidence=false`, `integral_point_certificate=false`, and `complete_fallback_required=true`. An unfinished computation is not an empty curve, so the complete fallback remains.

v24 is undergoing full regression, and the v26 pairs have finished and entered independent review; neither is deployed early. See Chinese reproduction section 8.446 and performance section 260.



### v24 regression and two empty-curve v26 pairs

The v24 full regression passed in approximately **1167.446 seconds**, including the saturation-repaired eight-point curve and its paired checks. Its controlled handoff is underway.

All five new v26 curves have complete empty integral-point sets, bringing the cumulative total to 136 tables. For `5995793`, the empty curve `$K=16992654363$` activates, reducing fresh v25/v26 driver time from approximately **144.162 seconds to 93.158 seconds**, giving **1.547505x** by driver time and **1.538503x** by GP time; `ne` decreases from 901 to 899. For `5995823`, the empty curve `$K=2760272667$` activates, reducing driver time from approximately **141.577 seconds to 123.626 seconds**, giving **1.145206x** by driver time and **1.149168x** by GP time; `ne` decreases from 269 to 267.

Both pairs are fresh complete proofs with no inversion and no solutions. The specified table markers occur only in v26, and all proof logs, hashes, curve certificates, and back-substitution checks pass. See `work/joint_descent_v26_5995793_noinvert_comparison.json`, SHA-256 `5224d609b9e0eceadab5e025c391e2978557629dd828137e8325dacd66b60498`, and `work/joint_descent_v26_5995823_noinvert_comparison.json`, SHA-256 `9078a86cf8fecec5ff14e5cd80163496da94dc69f56a52f5832a0442601d194f`. These are per-integer measurements, not whole-range estimates. See Chinese reproduction section 8.447 and performance section 261.



### v24 production and the v27 candidate

The v24 full regression passed in approximately **1167.446 seconds**. Its handoff took approximately **115.797 seconds**, adopted two complete proofs, quarantined 22 unfinished integers, and added twenty certifications. All **eight fresh production proofs** passed and added **eight new certifications**, with no deduplication or rejection. The acceptance snapshot contained **6,080,430 certified integers** and contiguous prefix **6,000,440**. The manifest `certificates/joint_descent_v24_solver.json` sets `production_changed=true`, SHA-256 `02b417625077e819548b7351514e7fe805980fca59b82d19adc0b52486d9009d`; v24 formally replaces v23.

v25 is undergoing full regression. Six further curves form the v27 candidate with 142 tables; its preflight passes and paired runs are active, but it is not deployed. See Chinese reproduction section 8.448 and performance section 262. The complete ten-million classification remains unfinished.



### v25 regression and the partially covered v29 comparison

The v25 full regression passed in approximately **1226.291 seconds**. Its handoff took approximately **124.875 seconds**; all 23 in-flight integers were unfinished and quarantined, while four new certifications were merged with no rejection. The final snapshot contained **6,084,624 certified integers** and contiguous prefix **6,004,876**. The new 24-worker task `bash-61wo72j0` has started, but v25 is not marked deployed until fresh-production acceptance completes.

Consolidated v29 adds 12 new curves directly to v25, for 143 integral-point tables. Its solver is byte-identical to intermediate v28, but its manifest directly binds v25 and all new tables, avoiding three intermediate regressions. Two intermediate v27 comparisons of approximately **2.149108x** and **1.356723x** are retained as candidate evidence only.

For `6000751`, a recent fresh v27 baseline and fresh v29 run took approximately **42.012 seconds versus 30.509 seconds**, giving **1.377003x** by driver time and **1.352440x** by GP time, with `ne` decreasing from 1392 to 1388. The rank-two empty curve `$K=15555893427648432$` activates only in v29 and excludes one new curve class. However, `$K=299243871723$` and `$K=108027037692003$` remain unresolved, so `all_classes_excluded=false`; the integer still depends on the complete fallback and is not certified by curves alone. The comparison is `work/joint_descent_v29_6000751_noinvert_comparison.json`, SHA-256 `0edb9ebcabd9aafa11748a3eea64b410840c48dbe80978eb90e611cc8b505816`.

The consolidated v29 full regression is running. Partial-coverage checks do not weaken the whole-integer proof requirement. See Chinese theory section 159, reproduction section 8.449, and performance section 263.



### v25 production and the v30 candidate

The v25 full regression passed in approximately **1226.291 seconds**. Its handoff took approximately **124.875 seconds**, quarantined all 23 unfinished in-flight integers, and added four certifications. All **47 fresh production proofs** passed, adding **19 certifications** and deduplicating **28**, with no rejection. The acceptance snapshot contained **6,086,673 certified integers** and contiguous prefix **6,006,910**. The manifest `certificates/joint_descent_v25_solver.json` sets `production_changed=true`, SHA-256 `5158217c4b342cee0e4be3dd31f76a9b7b767ba933a315f0710efec070690d1c`; v25 formally replaces v24.

Consolidated v29 is undergoing full regression. v30 remains a candidate with 149 tables; its preflight passes and paired runs are active. Intermediate v26/v27/v28 are not individually deployed. The next production version must complete consolidated regression, controlled handoff, and fresh-production acceptance in order. See Chinese reproduction section 8.450 and performance section 264. The complete ten-million classification remains unfinished.



### v30: a two-class 1.73x case and a modest empty-curve gain

For `6003249`, the empty curve `$K=125509834800$` covers and activates for two classes, reducing fresh v29/v30 driver time from approximately **128.192 seconds to 73.954 seconds**, giving **1.733403x** by driver time and **1.727818x** by GP time; `ne` decreases from 255 to 253. For `6002999`, the rank-two empty curve `$K=5386800$` activates, reducing driver time from approximately **44.610 seconds to 40.802 seconds**, giving **1.093339x** by driver time and **1.091032x** by GP time; `ne` decreases from 259 to 257.

Both pairs are fresh complete proofs with no inversion and no solutions. Specified table markers occur only in v30, and all proof logs, hashes, curve certificates, and back-substitution checks pass. See `work/joint_descent_v30_6003249_noinvert_comparison.json`, SHA-256 `870363d207a75d187ae3bd7a0ed8c524270b90ab1cae2564ae9f36059f48d2ad`, and `work/joint_descent_v30_6002999_noinvert_comparison.json`, SHA-256 `bce54ebe980a77e09bbafda7a4aebbfc15b5903d85accfd18e85b3a6165d580a`. Gains vary by integer and cannot be extrapolated from version or table counts. Consolidated v29 remains in regression, while v30 has not been handed off or deployed. See Chinese reproduction section 8.451 and performance section 265.



### Consolidated v29 production and two empty-curve v31 pairs

The consolidated v29 full regression passed in approximately **1279.390 seconds**, with partial coverage explicitly preserving unresolved `$K$` values rather than claiming a curve-only whole-integer proof. Its handoff took approximately **132.872 seconds**, quarantined all 24 unfinished integers, and added nine certifications. All **six fresh production proofs** passed and added **six new certifications**, with no deduplication or rejection. The acceptance snapshot contained **6,090,833 certified integers** and contiguous prefix **6,009,976**. The manifest `certificates/joint_descent_v29_solver.json` sets `production_changed=true`, SHA-256 `76bda57c7b272ac5e985a605b6e2000ee1b5456046741922f9d87d39292f0c72`; consolidated v29 formally replaces v25, while v26/v27/v28 were not individually deployed.

For `6008879`, fresh v30/v31 driver times are approximately **132.974 seconds versus 104.546 seconds**, giving **1.271914x** by driver time and **1.273373x** by GP time, with `ne` decreasing from 653 to 651. For `6009391`, driver time falls from approximately **67.977 seconds to 25.625 seconds**, giving **2.652782x** by driver time and **2.713791x** by GP time, with `ne` decreasing from 694 to 690. Both pairs are fresh complete proofs with no inversion and no solutions; table markers occur only in v31, and all curve certificates and back-substitution checks pass. See `work/joint_descent_v31_6008879_noinvert_comparison.json`, SHA-256 `eccabd5c491534f7627765daeafe8b719cba241b22187ce28f542234097dc264`, and `work/joint_descent_v31_6009391_noinvert_comparison.json`, SHA-256 `327ecb23d35571b6bd520693cd0a35ab510dfc86e1e28daf063526f8a5a2fd31`.

v30 is undergoing full regression, while v31 still requires its own regression and production acceptance. These ratios are not whole-range estimates. See Chinese reproduction section 8.452 and performance section 266.



### v30 production and the v31 full regression

The v30 full-project regression passed with exit code zero in approximately **1229.129 internal seconds** and **1231.682 wall seconds**. The controlled handoff took approximately **110.436 seconds**, salvaged six completed outputs that already had complete primary proofs, quarantined 16 unfinished integers, and added **27 new certifications**, with no rejection or conflict. The contiguous prefix reached **6,014,008**. After the old v29 scheduler exited and released its lock, the new 24-worker task `bash-29m7l008` started with Python PID 2031590. The handoff record has SHA-256 `cc34d89192fc9507a825c7d7669e3303b9e42351ce7036259fde0b54f040a907`.

All **12 fresh production proofs** passed independent acceptance, adding **eight new certifications** and deduplicating four against concurrently collected evidence. The acceptance snapshot contained **6,095,828 certified integers** and contiguous prefix **6,014,008**, with the 23 non-cube good integers and 26 witnesses unchanged. The verification has SHA-256 `7a082d93712f6e0e9184b0850ffc90e32a338299f666d18cb7649a1a6ea0b331`; the production manifest `certificates/joint_descent_v30_solver.json` has SHA-256 `2b93fa9577e1fa8360a965a97894f5b91b88a7791a5f973f3401538052a992d1`. v30 is now deployed; v31 remains in full regression and has not taken over production.

A nonempty finite curve, `$K=674028$`, now has exact rank one, saturation index one, and a complete integral-point table, `$(237,\pm3555)$`. For the corresponding class at `$6010241$`, the two points are excluded by `$N<0$` and nonintegral `$r$`, respectively. Candidate v32 adds this table directly to v31, giving 152 integral-point tables. It still requires preflight, paired measurements, full regression, controlled handoff, and fresh-production acceptance. See Chinese theory section 160, reproduction section 8.453, and performance section 267.



### v31 production, a negative v32 pair, and mixed v33 measurements

The v31 full regression passed in approximately **1347.412 seconds**. Its **109.419-second** handoff recovered one complete in-flight output, quarantined 20 unfinished integers, and added 16 certifications. All **17 fresh production proofs** passed, adding **12 new certifications** and deduplicating five, with zero rejection. The acceptance snapshot contained **6,099,988 certified integers** and contiguous prefix **6,018,276**. The verification has SHA-256 `a3c11a2a046ef6b10625ed6f6769f4879b86c92b2018ee58c9a3bd41f1602bdb`; the production manifest has SHA-256 `a52d0193736f06aa4afd8ef4829d06db68c88ec2d6020665ddaa5e189a1c0be9`. v31 is deployed.

The two-point v32 table `$K=674028$` correctly reduces `ne` at `6010241` from 199 to 198, but fresh v31/v32 driver times are approximately **60.838 versus 61.663 seconds**. The driver ratio is **0.986628** and the GP ratio **0.977959**, so this run shows no speedup. The curve, preflight, and paired evidence are retained. v33 derives directly from v31 and does not include this table; this is a performance decision, not a rejection of the curve proof.

v33 adds two empty curves, for 153 integral-point tables. At `6017727`, `$K=5622851547$` covers two classes, reducing driver time from approximately **96.795 to 87.148 seconds**, with driver ratio **1.110689**, GP ratio **1.106644**, and `ne` decreasing from 315 to 313. At `6017807`, `$K=6080671323$` covers one class, with driver times **69.619 versus 71.373 seconds**, driver ratio **0.975435**, GP ratio **0.974490**, and `ne` decreasing from 39 to 38. Both exclusions are valid, but the latter measurement is not a speedup and must not be hidden by the former.

The reusable `experiments/compare_frontier_table_pair.py` binds fresh paired runs, proof validation, curve back-substitution, hashes, and timing ratios. Review also found that the full regression previously expanded only the primary pair. The v33 regression now checks the secondary pair's proofs, hashes, back-substitution, and both timing ratios as well. v33 is in full regression and has not replaced v31 production. A separate evidence snapshot contains **6,101,957 certified integers** and contiguous prefix **6,021,680**, without conflicts. See Chinese theory section 161, reproduction section 8.454, and performance section 268.



### Iterative saturation yields a v34 gain and recovers six historical curves

The v33 full regression passed in approximately **1306.988 seconds**, including the new secondary-pair checks. Its **107.483-second** handoff recovered three completed outputs, quarantined 18 unfinished integers, and added three certifications. All **64 fresh production proofs** passed, adding **13 new certifications** and deduplicating 51, with zero rejection. The acceptance snapshot contained **6,108,366 certified integers** and contiguous prefix **6,027,728**. The production manifest has SHA-256 `82a17a7188e59a5944d6605ffcc1d21ef66da125d370fac7e934da7368234b39`; v33 is deployed.

Bounded iterative saturation no longer stops at the first `UNRESOLVED_SATURATION`: the enlarged basis returned by Sage is saturated again, and only index one followed by complete integral enumeration is accepted. For `6023767, K=768097155446277552`, the first index is three and the second is one, followed by a complete empty integral-point set. Fresh v33/v34 times are approximately **147.179 versus 81.539 seconds**, giving driver ratio **1.805011** and GP ratio **1.849143**, with `ne` decreasing from 51 to 47. v34 preflight has passed and its full regression is running.

The same method completed all seven historical saturation-failure outputs at round two. They represent **six distinct curves**, not seven: two empty curves and four two-point curves, covering ten integer-class applications. Whole-integer fallback proofs and class sources were verified separately, all original failures were preserved, and no integral point survives back-substitution. The audit has SHA-256 `d883a4c56f8312bebbfeffbc54e818b807e17dc1379c652cc3c4c26324f797a7`. Candidate v36 contains 164 tables and passes preflight; old integers are not counted again.

The three v35 pairs are mixed: driver ratio **1.543294** at `6025499`, **1.010223** at `6025251`, and **0.997546** with GP ratio **1.002670** at `6025521`, where curve coverage remains partial. Negative and positive measurements are both retained. The scheduler also tests retaining same-version deferrals while allowing one retry with a different solver, preventing permanent inherited skips. The latest evidence snapshot contains **6,113,215 certified integers** and contiguous prefix **6,031,940**; the ten-million classification is unfinished. See Chinese theory section 162, reproduction section 8.455, and performance section 269.



### The v34 test fix and the v36 zero-activation boundary

The first v34 full regression stopped with exit code two after approximately **406.599 seconds**. The cause was an inconsistent temporary `ROOT`/`SOLVER` patch scope in the new retry test, not a refuted curve or whole-integer proof. The failure log is retained with SHA-256 `828c14407d83d85c1d38e58064f20c5848ae5c6976534a1d1092096534d116a3`. After fixing the scope, focused same-version deferral and different-version retry checks pass. The new regression task `bash-hxaxr6ph` uses separate evidence files and has source SHA-256 `d46440832182ac9ae4256cb1ddf1b528e5a83598a3940472b6c30d7f1e5cc0b9`; it is not yet a pass.

Four activated v36 pairs have driver ratios **2.039959** at `5342977`, **1.571096** at `5348699`, **1.570220** at `5357393`, and **1.095966** at `5442999`. The third remains partial curve coverage and still requires the complete fallback. At `5371151` and `5718491`, earlier filters eliminate the classes in both v35 and v36: neither output contains any `MORDELL_INTEGRAL_TABLE` call. Thus `curve_table_activated=false` and `no_curve_speedup_claim=true`; timing differences cannot be assigned to the new tables.

The new `experiments/audit_unactivated_curve_pair.py` verifies these zero-activation cases. Their comparison SHA-256 values are `e360fb66ddddff91fbcc96e1aba95cb5656f1c83ab1ef918b9b3181b30aefa47` and `06aed024939bd8fed3b2c7e7a93eeaed37c9fe39723f5aace2d08bca0675e06c`. The v36 manifest has SHA-256 `fee8344b6323593074ecbeba2e45667ce164ca43d36fa124cb936d0f894346f9` and remains a candidate; multiple auxiliary pairs, zero activation, and additional applications still require extended automated regression. The latest evidence snapshot contains **6,116,406 certified integers** and contiguous prefix **6,034,600**. See Chinese theory section 163, reproduction section 8.456, and performance section 270.



### v34 production and the deduplicated v37 two-point table

After the test-scope fix, the v34 full regression passed in approximately **1251.513 internal seconds** and **1254.041 wall seconds**; the initial failure log is preserved. Its **105.340-second** handoff recovered five completed outputs, quarantined nine unfinished integers, and added 19 certifications. All **78 fresh production proofs** passed, adding **nine new certifications** and deduplicating 69, with zero rejection. The acceptance snapshot contained **6,121,426 certified integers** and contiguous prefix **6,036,990**. The verification has SHA-256 `e1bd819de74f26abafb78baa7d9afc6cb2ee5706ebb0b2d8e87cbe011b4dcb5d`; the production manifest has SHA-256 `3f535460426764ae041c4492329835896c87870de98053d7932f7b8e96670d6f`. v34 is deployed with the cross-version retry policy.

Two more saturation-failure outputs reached index one and complete enumeration at round two. `$K=704199123$` already had an independent primitive-generator certificate and was already an empty table in the older solver, so it is only rechecked, not overwritten or counted as new. `$K=3402847532187$` is a new two-point curve, `$(1065027,\pm1099107864)$`; the points are excluded by `$N<0$` and nonintegral `$r$`. v37 adds only this curve, for **165 tables**, not 166. The full audit has SHA-256 `684519d6ce14aefdaaadd0bc97c6be8d8539af04f898341aee9b79df0187565d`; the filtered new-table audit has SHA-256 `51aa4b988d9e15d823b3ccd02116ec7d349727cca8648be8eec262bbbb3ab364`.

At `6035153`, v36/v37 driver times are approximately **117.753125 versus 113.316708 seconds**, giving driver ratio **1.039151** and GP ratio **1.054691**, with `ne` decreasing from 185 to 183. The comparison has SHA-256 `07abdddabd1d2b22b919a2c3d6dfb05e4aa5274e8c5d4b5d4f65f785569b2f15`; the candidate manifest has SHA-256 `1db06707d5a3489227614bdc2e2a8caa5679ad4fe39a61cff35e52dd80afb808`. The v35 full regression is testing multiple auxiliary pairs. Zero-activation and additional-application checks are also in the regression code but must pass for each respective version. The latest snapshot contains **6,124,442 certified integers** and contiguous prefix **6,036,990**. See Chinese theory section 164, reproduction section 8.457, and performance section 271.



### v35 production and recovery integration awaiting acceptance

The v35 full regression passed in approximately **1336.465 seconds**, including each auxiliary pair. Its **107.980-second** handoff recovered ten completed outputs, quarantined 13 unfinished integers, and added two certifications. The first freeze met brief uninterruptible I/O sleep; salvage started only after the scheduler actually stopped, and the failed first attempt moved no proofs. All **58 fresh production proofs** passed, adding **37 new certifications** and deduplicating 21, with zero rejection. The acceptance snapshot contained **6,129,610 certified integers** and contiguous prefix **6,047,961**. Verification SHA-256 is `f2c9a8c6faf1bb18506c1c98e5ec71eeb383b05c175d9458e68c9290e79a8dcd`; the production manifest has SHA-256 `25103423f27d4eaa0a1af54d8af51c9dc8a1c486d9ebc4be4c9f624221e8a6b4`. v35 is deployed.

Automatic recovery is connected to `complete_curve`, but the v36 full regression is unfinished and existing curve workers have not been restarted. Recovery occurs only after explicit `UNRESOLVED_SATURATION`: original bytes are preserved before an atomic replacement, failures leave the original unchanged, repeated calls do not rerun, and unrelated errors do not enter recovery. The recovery driver has SHA-256 `3d185ceff0faa81367f78291f103cd6a1715af94ab972788c920789e5c77add4`; the frontier driver has SHA-256 `2e6a485e9ab1629bab48a1b1b9444afa34d26783b5d71a1e216084546a736a58`.

Real Sage tests in temporary directories cover success, invalid inputs, original-byte preservation, repeated calls, and unrelated errors. The pilot record has SHA-256 `c1e4d14249f8ae1768c86efa185e369a057ed25931db453cdc972f1fa00f9380`. Regression task `bash-4vsh6283` is checking these cases, zero activation, auxiliary pairs, and additional curve applications, with source SHA-256 `0bd9274778c68a8118fdbe388b914a58ba5055f49127e334eb36dbc906e22a29`. The latest snapshot contains **6,130,817 certified integers** and contiguous prefix **6,048,670**; the objective remains unfinished. See Chinese theory section 165, reproduction section 8.458, and performance section 272.



### v36 production, persistent recovery, and a roughly 5x v39 case

The v36 full regression passed in approximately **1334.104 seconds**. Its **113.526-second** handoff recovered three completed outputs, quarantined 16 unfinished integers, and added 18 certifications. All **34 fresh production proofs** passed, adding **27 new certifications** and deduplicating seven, with zero rejection. The acceptance snapshot contained **6,135,130 certified integers** and contiguous prefix **6,053,262**. Verification SHA-256 is `163cc629ef1a838d014d52499e393dc09f676d34cc699ea04a451aa160dd1589`; the production manifest has SHA-256 `8dde81417395ecad055f38fa983b91fea22a11c86f1bae11c02a5d8aeafea39b`. v36 is deployed.

A watcher restart exposed loss of in-memory deferred entries: a zero count did not prove recovery. Deferred curves, source proofs, signatures, and rank evidence are now persistent and restored from historical batches and `deferred.json`. Invalid sources receive no executable entry, and each restored curve is attempted at most once per process. The watcher then recovered `$K=304540819632$` automatically, reaching saturation index one at round two and excluding two classes after checking all six integral points. The production recovery record has SHA-256 `22abc42d1e8d936fb20e41509a6a4b86bd38849911db2a0e06e550b16a44517d`. Persistence and invalid-source tests belong to v37, not retroactively to v36.

At `6049835`, v38/v39 driver times are approximately **275.105748 versus 55.354055 seconds**, giving driver ratio **4.969929** and GP ratio **5.129367**, with `ne` decreasing from 11802 to 11762 and `after` from 1 to 0. The comparison has SHA-256 `49633f7af2f27c862395bccf96d755990e9948406684168f8344858eeccf7efd`; the candidate manifest has SHA-256 `da73878ec84441a380e48ccd722a99fe2feaf92ce5e6b4249b7beec223abc03f`. This is a strong result on one difficult integer, not a range-wide ratio.

At `6055499`, the driver ratio is **1.121369** but the GP ratio is **0.983881**, so no speedup is claimed despite valid exclusion. The v38 comparison at `6050047` has driver ratio **1.186968** and GP ratio **1.154408**, SHA-256 `f754f22b282011b09f620bb9952cd25d584a4570998c50684813c0699f256045`. v37 remains in regression; v38 and v39 have not taken over production. The latest snapshot contains **6,140,447 certified integers** and contiguous prefix **6,054,154**. See Chinese theory section 166, reproduction section 8.459, and performance section 273.



### v37 test-type correction and an independent rerun

The first v37 regression failed after approximately **1112.392 seconds** because the test expected integer `4` whereas rank-point coordinates are stored as strings such as `'4'`. Thus `points == [[4, 4]]` failed; it did not refute persistence or a curve certificate. The failure log remains `REGRESSION_FAILED_NOT_A_CERTIFICATE`, SHA-256 `1df12107f24c7c5e55bc0609ff82fbd9c5a9b27dfbd2ed57101ddfd0b6aea101`. After changing the expectation to `[['4', '4']]`, focused tests pass for historical restoration, persistent-file-only restoration, and invalid-source rejection.

The new task `bash-281hcjxg` uses separate regression files. Its source record has SHA-256 `73744a046e9323cf2d88b1393a32228bf3994d5e847cbd33833cdf7d7cb430ed`; the regression script has SHA-256 `a1359412e1c720d9b02f8141a5ad2d5e4694319e143435adbe00e1ee13ce2586`. v36 remains the production version; neither the failed nor the running v37 is deployed. The new empty curve `$K=9433012619952$` has passed independent audit, and v40 is in preflight and paired testing. The latest evidence snapshot contains **6,142,418 certified integers** and contiguous prefix **6,059,632**. See Chinese reproduction section 8.460 and performance section 274.



### A roughly 2.17x single-integer v40 case

For `6058529, K=9433012619952`, exact rank one, saturation index one, and a complete empty integral-point table are verified. Fresh v39/v40 no-inversion proofs took approximately **187.022437 versus 86.097141 seconds**, giving driver ratio **2.172226** and GP ratio **2.222024**, with `ne` decreasing from 11236 to 11232. The comparison has SHA-256 `027905d12e9e8ba47345dec68ed85e850281b41afd8f1b49439f1fddd36bee1b`; the audit has SHA-256 `6b5bbff6b1e2089abe415215c6f785c472e156c7472f8577d7ef20075e1c4d6b`. v40 contains 169 tables, and its candidate manifest has SHA-256 `6ffa0571f6420301ac18d996e51c0ecda07d30b2abde33d91e6ae0eaf1762382`.

Like the strong v39 case, this is a selected-integer measurement, not an estimate for ten million or one hundred million. The v37 rerun is unfinished, and v38, v39, and v40 still require ordered regression and handoff. The latest snapshot contains **6,143,618 certified integers** and contiguous prefix **6,060,808**. See Chinese reproduction section 8.461 and performance section 275.



### The v41 empty curve is valid but not faster

For `6060419, K=49007722032`, the complete empty curve correctly excludes the target class and reduces `ne` from 61862 to 61858. However, v40/v41 driver times are approximately **181.351553 versus 193.848943 seconds**, ratio **0.935530**, and GP times are **176093 versus 185240 milliseconds**, ratio **0.950621**. This is not evidence of a speedup. The comparison has SHA-256 `f951711c6db3304cbcc4e02307b217f354d44afb8100f24e18fb43cbcd7c00ac`; the candidate manifest has SHA-256 `75d64bc5b115430f3194d49933d7684a11fa6f72c839e60bc3d9b51ab6f63005` and remains undeployed with `HOLD_NO_MEASURED_SPEEDUP`.

The negative result is retained rather than averaged away or hidden behind v40's positive measurement. The v37 rerun is still unfinished. The latest evidence snapshot contains **6,145,581 certified integers** and contiguous prefix **6,062,078**. See Chinese reproduction section 8.462 and performance section 276.



### v37 production and first-proof acceptance

The v37 rerun passed the full regression in approximately **1389.485 seconds**, including persistent deferrals, recovery success/failure, zero activation, and additional applications. Its **117.614-second** handoff recovered two completed outputs, quarantined 19 unfinished integers, and added eight certifications. All **15 fresh production proofs** passed, adding **three new certifications** and deduplicating 12, with zero rejection. The acceptance snapshot contained **6,147,533 certified integers** and contiguous prefix **6,062,078**. Verification SHA-256 is `eb245d8e059d611990ffaebe6d7a9d01985358a737cf3e0815bbb0048ea99d41`, handoff SHA-256 is `480527d3f1dd30ea01ba0bdce4e1787a30c8b842a87f8038396ba60d6c85f7f7`, and the production manifest has SHA-256 `00846c10ac9b460d9dfcf36b84c086a9eacd46069b5796e216e5995d7d84b6b8`. v37 is deployed.

The initial failed regression log is preserved: the test had mistakenly used integer coordinates instead of strings. The valid rerun and production evidence are separate. The v38 regression task `bash-odapw3hr` is running with source SHA-256 `03bd3b3da9b9967165e04f4aa7489f8fe728e02ba5a7c6e73283eee9b6885879`; its candidate manifest has SHA-256 `77f9d8c1ca8064eea38fa7bc89b2c5a5c3d5fbc20a8f26f956d5d6ccae2a655c`.

The latest snapshot contains **6,148,469 certified integers**, while the contiguous prefix remains **6,062,078**. The first unresolved integer is not complete, so total growth must not be misreported as a completed prefix. See Chinese reproduction section 8.463 and performance section 277.



### v38 production and the missing-generator boundary

The v38 full regression passed in approximately **1194.917 seconds**. Its **117.014-second** handoff quarantined 24 unfinished integers and added 12 certifications. All **10 fresh production proofs** passed, adding **nine new certifications** and deduplicating one, with zero rejection. The acceptance snapshot contained **6,151,488 certified integers** and contiguous prefix **6,063,552**. Verification SHA-256 is `ac54191c0f95c27e40540b284c6ee187ddcb5f45e94960364b8e49d95f69fb4f`, handoff SHA-256 is `42d21b50e03d7311de88ae55d17360ca289708fd77d97d20e4f77068759e4b62`, and the production manifest has SHA-256 `c956063e48bf419a6cb1fce964a818cfc629fbb4fa3eb677e2e386cc7c941390`. v38 is deployed.

For `6062079, K=7055769946030272`, rank bounds are one but no generator is known. `ellheegner` returned `e_STACK`, the Sage generator attempt timed out after 300 seconds, and PARI `effort=100` also timed out after 300 seconds. Prime-modulus probes through 200 found no local obstruction. None of these outcomes proves an empty curve, so the complete fallback remains necessary. The gap record has SHA-256 `a649f4c3391a830f8171f89a32aebc762ec158977f2cdeeeb207b2ef401b4f12`.

The v39 regression task `bash-7ent8rwx` is running with source SHA-256 `ed4f11d05ca66af15f83c5193527fc4d4bd889763b344ff5eb978eabe9ce0076`. The latest snapshot contains **6,152,473 certified integers** and contiguous prefix **6,063,552**. See Chinese theory section 167, reproduction section 8.464, and performance section 278.



### Missing generators and no local obstruction do not prevent a complete fallback

The two `$K=7055769946030272$` classes at `6062079` still have no usable generator, and probes found no local obstruction through prime moduli 1000 or prime-power moduli 1024. The complete fallback nevertheless succeeded: `6062079_fullCuberoot.txt` passes `retry_actions()` and contains unique `SEARCH_OK` and `CHUNK_FINISHED`, with GP time **1104340 milliseconds** and no solutions. Its SHA-256 is `700fab3971e4b1d27a30b7fa5179e95edfaabd770c7821e4bc9dacaab7930011`; the log has SHA-256 `32c48d4267646257abe0af91b57b2d17e45c946d276803ccbd228fa1a90ecc13`.

Missing generators do not make an integer undecidable, and failed shortcuts do not invalidate the complete proof. The combined record has SHA-256 `4874c1fa9105c3c9e2e7b115b85e202bb5e783f836febd5975d46fed5d0eb34e`. The contiguous prefix has moved beyond this integer to **6,063,552**, with **6,154,523 certified integers** overall. The v39 regression is still running. See Chinese theory section 168, reproduction section 8.465, and performance section 279.



### v39 production and first-batch deduplication

The v39 full regression passed in approximately **1336.500 seconds**. Its **108.531-second** handoff recovered two completed outputs, quarantined 21 unfinished integers, and added five certifications. All **18 fresh production proofs** passed, but only **one new certification** was added; 17 were deduplicated, with zero rejection. The acceptance snapshot contained **6,156,391 certified integers** and contiguous prefix **6,072,148**. Verification SHA-256 is `d6819c804767f8d08e2119c5e4201c0711a9eef7243259afa296a6b3cf4e941a`, handoff SHA-256 is `23a8bf7c198a8b6c11e1fc6e0afb890a9c0372728f347b43e32d5844cd36590e`, and the production manifest has SHA-256 `06317849ffabfe402ceb2a73fadfca473b62752d91b6e5187468661515900d27`. v39 is deployed.

Most of these integers were already certified by independent parallel searches, so completed proof files cannot simply be added to the global total. The v40 regression task `bash-h48geu0v` is running with source SHA-256 `2f7b31387ea57c8dfebcd8affd09e9ec59bccbae598d15764e9137e14ddc063a`; its candidate manifest has SHA-256 `6ffa0571f6420301ac18d996e51c0ecda07d30b2abde33d91e6ae0eaf1762382`. The latest snapshot matches acceptance, with contiguous prefix **6,072,148**; the ten-million objective is unfinished. See Chinese reproduction section 8.466 and performance section 280.



### v40 production and two strong empty-curve v42 pairs

The v40 full regression passed in approximately **1304.459 seconds**. Its **108.598-second** handoff recovered two completed outputs, quarantined 19 unfinished integers, and added 12 certifications. All **20 fresh production proofs** passed, adding **14 new certifications** and deduplicating six, with zero rejection. The acceptance snapshot contained **6,160,486 certified integers** and contiguous prefix **6,075,928**. Verification SHA-256 is `16e8248573b04767d1506821159c394c0b6f33e47405b25c91617afaac9a2b72`, handoff SHA-256 is `1739b131ca2e8d39e0ddcc535af0aad43437d9f0f3d3c523cb4546b84d7493ab`, and the production manifest has SHA-256 `776fb42984a03defbbb6f3a87e1fc7650c63d851330cd9db5867e23564c4a79e`. v40 is deployed.

v42 adds two empty curves directly to v40 and does not include v41 in the production path. At `6074683`, driver time falls from approximately **310.895526 to 72.528835 seconds**, giving driver ratio **4.286509** and GP ratio **4.266543**, with `ne` decreasing from 102 to 100 and `after` from 1 to 0. At `6074303`, driver time falls from **226.059351 to 127.851602 seconds**, ratio **1.768139**, with GP ratio **1.820586**, and `ne` decreasing from 2309 to 2307. Comparison SHA-256 values are `7adbc769d528242d27056648706b3727bd4cea12e80d71cbbb54f9eee49f8afa` and `bb494ad843a9b316f782c8b81628f768a291f56ac2d39d41c6d24a0396a0cff8`. These are selected-integer results, not a range-wide ratio.

The v42 full regression passed with exit code zero in approximately **1371.450 seconds internally** and **1374.122 seconds wall time**. The **96.728216-second** frozen handoff quarantined 24 unfinished integers and recovered no completed output. All **14 fresh production proofs** passed individual verification, adding **14 new certifications**, with no deduplication, rejection, or conflict. The acceptance snapshot contains **6,165,485 certified integers** and contiguous prefix **6,080,368**. Verification SHA-256 is `d887e4af43d2d4ebfb998d8b8b212f85728ba2abb29846d4ad23d5464d791f1b`, handoff SHA-256 is `72d25da10bea718382b326c49200d7e187b6561971a717d1a4288875cf824b07`, and production manifest SHA-256 is `648bf96aa87dfe0c6b1db5fe24d1546f85ea39f93bcba3dde513985d5fe9b5ca`. v42 is deployed; unfinished output is not a badness proof.

The v43 candidate added two certified empty curves to v42, at `6077807,K=355384368$` and `6078001,K=997436596212027$`, giving 173 cumulative tables. Driver ratios were **1.506919** and **1.166106**, and GP ratios were **1.466288** and **1.096018**; both corresponding classes were actually excluded.

The v43 full regression passed with exit code zero in approximately **1233.292 seconds internally** and **1235.866 seconds wall time**. Its **127.084441-second** frozen handoff recovered two completed outputs, quarantined 20 unfinished integers, and added two certifications. All **five fresh production proofs** passed, adding **one new certification** and deduplicating four, with zero rejection or conflict. The acceptance snapshot contains **6,170,435 certified integers** and contiguous prefix **6,085,198**. Verification SHA-256 is `fb294af038ec97b3010d621a7c14e40f348bbc082c063b489582126c74ef0f44`, handoff SHA-256 is `99d0986881d3aa863373e50482749389389c91292218320f8cc9600ae11762f4`, and production manifest SHA-256 is `39f7dda49dc614e190538f4574ad158623a44660367f5b4311d0f9cd54d09f93`. v43 is deployed.

A new generator-recovery route produced complete empty tables at `6082513,K=8795692827$` and `6081359,K=3455152376283$`. Ordinary and twisted Heegner attempts found no point, but `ellrank effort=10` returned non-torsion points in approximately **1.071120** and **0.269633 seconds**. Seeded exact-rank checks, saturation index one, complete integral enumeration, and class-by-class back-substitution all passed. Total recovery took approximately **2.053795** and **1.899349 seconds**. Certificate SHA-256 values are `a2a8eddc62e890ca76ee2d5a9d73df99895900d7f49810a09efe4155dab8f599` and `eb2af06a62f5f3283ced21698b023300f55c6f3eecd65e96f5a0d451e5b5628b`; incomplete historical rank evidence is preserved.

For v44, the `6086193` pair has driver ratio **1.618614** and GP ratio **1.643786**. At `6087089`, the corresponding ratios are **0.987993** and **0.995601**, so this unaccelerated table is not in the current production path. The v46 candidate adds the two recovered curves, one further empty curve, and the accelerated `6086193` table directly to v43, giving 177 tables. It remains subject to preflight, paired measurements, and full regression; it is not deployed. The reusable driver is `experiments/recover_rank_point_curve.py`. See Chinese theory section 169, reproduction section 8.469, and performance section 283.

All four v46 paired measurements have now completed. At `6088391`, the driver and GP ratios are **4.873216** and **4.873785**; at `6081359`, **1.427144** and **1.384828**; at `6082513`, **1.162435** and **1.135481**; at `6086193`, **1.618614** and **1.643786**. Every curve activates and completely excludes its corresponding classes, with fresh complete proofs on both sides. The v46 preflight passed. The first full regression failed with return code 2 because an auxiliary pair used the intermediate v44 solver without an explicit historical-source whitelist entry; the failed log SHA-256 is `4bb16e68a540bcbd9c1266de5f8976962cc70cf6099a3407ac6ebbc6819b594b`. After the historical-source whitelist fix, the v46 full regression rerun passed with exit code zero in approximately **1346.498 seconds internally** and **1349.012 seconds wall time**. Source-record SHA-256 is `27f708f1805fae21277412e123ba662638c71dcd19c0ebac8047524d44eff069`, and successful-log SHA-256 is `499b9d65188be692a6eb01350030dbd1e8a626901bd2b8ff51cefb2c3e4c120b`. The **125.820668-second** handoff recovered four completed outputs, quarantined 14 unfinished integers, and added nine certifications. All **15 fresh production proofs** passed, adding **14 new certifications**, deduplicating one, with zero rejection or conflict. The acceptance snapshot contains **6,188,351 certified integers** and contiguous prefix **6,101,728**. Verification SHA-256 is `3b2dc366cffff7ceb503483ab5b8d381e3276ba583f53488fc2f7a7cf04b58fa`, handoff SHA-256 is `7ae0f18cfa095143026a88fb94928878f63fe0fa968e0f4e6fcb09cf368259b1`, and production-manifest SHA-256 is `12e5f5b4a95d67f2f0fcaa76d5720b9eca899b0c3e8f399f4201fac9d8480f36`. v46 is deployed; selected-integer ratios are not range-wide throughput.

The v48 full regression task `bash-6oys8vf7` is running with source-record SHA-256 `44a9bb236ea246962e57b954dc8d19989eb90adff3a746f905caf0799b4c3580` and candidate-manifest SHA-256 `7effbbe07eafdea254fafa931b9d8d33fc940ee1dbb794ceb4a4a282bc6e292c`. v50 retains only the two accelerated empty curves at `6095569` and `6097279`, with driver ratios **1.137845** and **1.970087**, and GP ratios **1.161786** and **1.947776**. Its preflight passed in approximately **43.510816 seconds**, with report SHA-256 `8e49857c179651a21b0e3b31aafbfd088dfc8cfc1814062e7f1dfd4cb6698a4d` and candidate-manifest SHA-256 `00ae2c56e5eb5971bdd745e9a37b5cb6b3740896fa89b8254b17becdb6bb2c43`. Full regression waits for the v48 handoff. The rank-recovery watcher has nine persistent audited curves at this snapshot. See Chinese reproduction section 8.472 and performance section 286.

Later automatic recovery batches produced a two-point table at `6083409,K=111023595183843$` and empty tables at `6090551,K=19054647515952$`, `6090769,K=3570083704368$`, and `6091457,K=3466636354107$`. Saturation, integral enumeration, and class-by-class back-substitution passed; unsuccessful attempts remain unresolved. The v47 candidate added these four tables to v46, giving 181 cumulative tables. Its preflight passed, but `6091457` has GP ratio below one and is excluded from the subsequent acceleration path. The four retained v48 pairs have driver ratios **2.337270**, **2.019054**, **1.155721**, and **1.044117**, and GP ratios **2.337576**, **1.988847**, **1.139617**, and **1.045297**. The v48 preflight passed in approximately **47.141437 seconds**. Its candidate manifest SHA-256 is `7effbbe07eafdea254fafa931b9d8d33fc940ee1dbb794ceb4a4a282bc6e292c`; full regression waits for the controlled v46 handoff.

The automatic rank-recovery watcher now preserves source-proof paths, resumes audits after restart, and handles relative command-line paths. Six curves have completed its persistent back-substitution audit; the watcher SHA-256 is `1b9582a4d16ec03293c096f56838dd3e8da78fa6962d83aa492efeb663f77444`, and the first five-curve audit SHA-256 is `83f17f1a01b3baca6aee3810a29b61c4140ec0c588e5362155a9e914baff5440`. The four new empty curves in v49 passed preflight, but deployment still depends on paired measurements and regression. See Chinese reproduction section 8.471 and performance section 285.

### v48 production and per-K rank-evidence isolation

The v48 full regression passed in approximately **1245.308 seconds**. Its **105.749296-second** handoff recovered three completed outputs, quarantined 12 unfinished integers, and added 20 certifications. All **19 fresh production proofs** passed, adding **nine new certifications** and deduplicating ten, with zero rejection or conflict. The acceptance snapshot contains **6,195,697 certified integers** and contiguous prefix **6,108,688**. Verification SHA-256 is `d8352d2e80c18b35a2aaa3bdc5e431aec4d5e964c44e470ace493cd03ec75f90`, handoff SHA-256 is `58a7de5307de4a3c02770ecd32e582f6030b169d958d2de53911667ed37880e7`, and production-manifest SHA-256 is `64183c7059dfcd79aa99661532e21bf6a873918cd59c4a38bb3dd32c46f0a097`. v48 is deployed.

The recovery review found that different constants `$K$` at one `$n$` could share a rank-evidence file, so adding a new curve could invalidate an older certificate's bound hash. At `6101945`, this caused a closed validation failure, not a badness conclusion. The shared file was restored, the new certificate moved to dedicated per-`$K$` evidence, and original certificate and Sage bytes were preserved. Migrated-certificate SHA-256 is `de65c5685c7d807e39bf4cab7cde872182a5a6e6b5733a68fb74ce2402fe2a3e`; its Sage output hash is unchanged. Both certificates at that integer and the full rank-evidence library passed revalidation. Dedicated-path and iterative-saturation tests now cover this case, and a new recovery at `6109251` left the shared file hash unchanged. See Chinese theory section 170.

The v50 full regression task `bash-b7r238cn` is running with source-record SHA-256 `f13e86223cbaf3d26d10d5a4abb06cdbe740533035389d6cb0eac94c3178766e` and updated candidate-manifest SHA-256 `e8059ceb62cdf4e2a186dc75d29d475b14345743d2b7491efd929e9002d42f8c`. At `6103729`, the v51 pair has driver ratio **1.417851** and GP ratio **1.413659**. At `6101945`, the ratios are **1.030670** and **1.026725**, but other classes remain uncovered, so the complete fallback is still required. v51 is not deployed. See Chinese reproduction section 8.473 and performance section 287.

The v50 full regression passed in approximately **1352.481 seconds**. Its **132.081055-second** handoff recovered five completed outputs, quarantined 15 unfinished integers, and added nine certifications. All **four fresh production proofs** passed, adding **one new certification** and deduplicating three, with zero rejection or conflict. The acceptance snapshot contains **6,201,620 certified integers** and contiguous prefix **6,115,198**. Verification SHA-256 is `cc9c5faa5027f92278ccb8214d56adacf1ca4d6a14a50f6a9343071758290f37`, handoff SHA-256 is `9a1ae706595ef8b3cdff6827f82ea937393c4f5d283bfd8189ff9b81c071e8ba`, and production-manifest SHA-256 is `ac9ddec97d7c3f052dde1c22d25a27f1701a981a81be2ccbfd168614d662b061`. v50 is deployed.

The back-substitution harvester now fully validates an existing dedicated certificate before allowing the old shared rank file to be bypassed. Both target classes at `6109251` were excluded through this path. Its v52 pair has driver ratio **1.109498** and GP ratio **1.125439**, with comparison SHA-256 `edd21aeb5ed32a0326d499fe918b866d81556a7a7417d90340c444b282ec6434`. The v52 preflight passed in approximately **46.015626 seconds**, and its candidate-manifest SHA-256 is `d864b9768de3dc7a31a2c871b770e371beec9be31be3a34936cd796541b46e66`; it is not deployed.

The v51 full regression task `bash-eac0fhen` is running with source-record SHA-256 `98f7585efe4ae0e994d6ecbd85131cf1400ac1eb83bca50bba7d9f1be2276af5` and candidate-manifest SHA-256 `552c9f3eec8d747ef399bfc79859fa32a8f963c11485d41e07fc180d30aba48c`. See Chinese reproduction section 8.474 and performance section 288.

### v51/v52 production and expanded GPU tables

All **32 fresh v51 proofs** passed, adding **seven new certifications** and deduplicating 25. Verification SHA-256 is `18575a6bd9e49e08f1af0cca8a7e4f4a2cb336275bbc40fe278fca0dc6e5aa31`, handoff SHA-256 is `3600e28303d77492b20b28e735335a3bb3b6568038ca75eb9c457ebc43f92f88`, and production-manifest SHA-256 is `fb2c94b6f8b6ffe543dc4a3499016f7e6a4e037451d2d14267ffb9c37e830a41`. The v52 full regression passed in approximately **1274.845 seconds**. All **18 fresh proofs** passed, adding **one new certification** and deduplicating 17, with zero rejection or conflict. The acceptance snapshot contains **6,212,374 certified integers** and contiguous prefix **6,124,998**. Verification SHA-256 is `f84de9de19240204f8084fad157b1839cc2951fd526e694c5e0f7a10c9bddb85`, handoff SHA-256 is `33e67c881b657b598b3ba4235d625b14445703847378b6f9eac3a9f2f30d134a`, and production-manifest SHA-256 is `e6e2a7854bf5b0e0458f65d8a3b017cf46bb06d93771fa605ee1329129f7567c`. Both versions are deployed.

The GPU table now covers 310 distinct curve constants, up from 124, with the old table a strict subset. Back-substitution code and the batch library are unchanged. All first 1000 integers were certified across 125 batches with zero unresolved results and all 11 small witnesses matched. All 23 noncube good integers and 26 witnesses also passed individually. Their validation SHA-256 values are `3f780406ad18c98d3c1aa69549fc75b3859d7d11adbc0d241ccbf27cca92e822` and `5d150078eb59d25920811591b10b2f40d73ffe62173a13d446c6df9afc60307b`.

All six same-device pairs show speedups, with driver ratios from approximately **1.009** to **10.847** and GP ratios from **1.008** to **11.155**. These are selected cases, not a fixed range-wide ratio. Unified-audit SHA-256 is `c509294f21c740cd2c91ff902d829413ca535233c754181163669cccc8d9e516`. The initial missing function declaration and a report-field mismatch were isolated and corrected without being used for certification. The 64-consecutive-integer comparison is now complete: wall time is 6457.6 versus 6637.0 seconds, ratio **0.972970**, making the candidate about 2.70% slower; the GP-time ratio is only **1.004635**. All 64 proofs on both sides are complete with no unresolved integers. Comparison SHA-256 is `e1418845c75ff2eb050d4afc02c08d9613dcc488109cb060956cc52af1b57e21`. There is no clear overall speedup, so the old GPU workers remain running without a stop, recovery, or production switch. See Chinese theory section 171, reproduction section 8.475, and performance section 289.

### v53 production and the actual main-CPU table candidate

All four new v53 empty-curve pairs completely exclude their target classes; their selected-instance ratios are not range-wide estimates. The first full regression failed because the pair tool changed during validation. After freezing the tested tool as `experiments/compare_frontier_table_pair_v53.py`, an independent rerun passed in **1324.527 internal seconds** and **1327.839 wall-clock seconds**. Its log SHA-256 is `f0415dc4a9991e749b39993f1b7e9af7384a8dd3a3e206baeb8521666cbacaf8`, and its result SHA-256 is `18bbeb0a80373ed8a63c093840a2fe66d61d1ea3fd0cf6fc7b0bf58c3d452454`.

v53 is now deployed with 24 production workers. All **22 first fresh proofs** passed, adding **16 certifications**, deduplicating six, and producing no rejection or conflict. That acceptance snapshot has **6,227,657 certified integers** and contiguous prefix **6,139,854**. Verification SHA-256 is `bf0e299eb0592010bb974a72a91cb6ccdd3339ad05d07e525ea21aa2a2732667`; production-manifest SHA-256 is `5e06dbe06aae5c4dd5bdd751faf173a7f917311b391e8435c2cbe36b5fa3e315`. The controlled handoff recovered four complete outputs and isolated 17 unfinished integers, none of which was classified as bad.

The actual old main-production solver is `src/thue_crt_descent_cuberoot.gp`, SHA-256 `61a33939f7e691a6a9a798b8378b5c8c86c78ea5b912f8c7464a5aa168d353e2`; it already uses `$r_0^3=r$` and `$q=cr_0s$` correctly. The separate legacy script `thue_crt_descent.gp` required a cube-root correction. Its **1.772422** and **11.588294** ratios belong to an alternate-baseline experiment, not to current production. The actual candidate, `src/thue_crt_descent_cuberoot_joint_tables_v53.gp`, only expands the table from 18 to 314 distinct constants and leaves the back-substitution function unchanged. Its SHA-256 is `bf78a67b096b1eb5912b62e5cc50d4165bdfcfdba082d7e9babec4750fd66d99`.

The actual candidate preflight passed in approximately **40.199 seconds**, with report SHA-256 `3100a21a39867378b7b86e84ca832576b5f1ec946134f3d8b888c1f738210d12`. Against the actual production baseline, `6109251` took **221.360458 versus 147.626868 seconds**, with driver ratio **1.499459** and GP ratio **1.738888**; `6088391` took **734.565275 versus 65.794999 seconds**, with ratios **11.164455** and **12.389702**. Report SHA-256 values are respectively `d10cf10639f04ac522caa6b54336f58c02370e260b88990e91e2d8788ab79331` and `fcdb19e80eb4f4541a66a11996ae68e041e705477c001a83a447ec89f6900af4`. Both are single-integer measurements.

The sharded driver certified all first 1000 integers in approximately **23.1 seconds**, without unresolved results or conflicts. A separate audit checked every raw file, clean log, completion marker, all 11 ordinary solutions, and the distinct cube-number branch. Its SHA-256 is `2f363230256c16a4fe05222b225e23e7673719ce4cd88b20984c34e5958f9014`. Ordinary `SOLUTION` rows exclude witnesses supplied by the independent cube-number branch. The 1000-consecutive-integer comparison against the same production baseline is still running; neither the main-CPU table candidate nor the GPU candidate has entered production. See Chinese reproduction section 8.477, performance section 291, and theory section 172.


### Compact-unit initialization for class-number-one large-regulator fields

Production profiling identified the first number-field initialization as the dominant cost, with a median wall-time share of about 97.3% in the analyzed fresh-proof window. The experimental candidate evaluates compact factorizations of fundamental units to obtain logarithmic conjugates without expanding enormous algebraic coefficients. Modular-prime evaluation uses the same factorization. It is restricted to class-number-one fields with regulator above 2000; other initialization, strict fallbacks, and proof requirements are unchanged.

The fourth candidate produced complete proofs with identical branch statistics and solution sets for two difficult integers: `6152537` took **280.508 versus 3.499 seconds**, and `6153657` took **252.991 versus 5.662 seconds**. These are selected-instance ratios of **80.160129** and **44.685827**, not range-wide projections. Verification SHA-256 is `2aaea0b4200824df9ddd02f2dc445c4a699233f5be439c62dc6cd863c608da5d`. Errors in the second and third candidates were rejected and are not evidence. The first-1000 and complete known-witness regressions are running; this candidate is not deployed. See Chinese theory section 173 and performance section 293.


### Error-term audit and v5 reproofs

The early compact candidates used `$A|u|-1$` in `$eps_5$`; the correct PARI formula is `$A\log|u|-1$`. Independent numerical-structure auditing exposed the defect. The v4 full regression was stopped, and its results are not accepted for deployment.

After the v5 fix, all structural and solution-set comparisons passed for 12 fields and 600 right-hand sides. All 33 fresh proofs also passed, preserving 26 witnesses and the branch statistics of 10 baseline comparisons, with no unresolved integers. Their verification SHA-256 values are `5f2d1b9e18f0ca9b74fb951ffd6e7b3107051da3376733517c9ba33f9c7ebf70` and `f24a6d6dfafeb30d88ad8b6ceba6053979c4e0dbb4287c74652867fcb4cdd7af`. The aggregate ratio over these 10 selected difficult cases is **66.133205**, not a range-wide projection. The first 1000 integers also passed. The v55 full regression is running; no compact candidate has entered production.


### v55 production deployment

The v55 full regression passed in **1306.541 internal seconds** and **1309.067 wall-clock seconds**. Log SHA-256 is `26973c6ff48102f3345fb1f4753bb6e43bef1f106592942b7f2c3e4ef3f4ccfe`; result SHA-256 is `778d3fa758923fb5c61515c6fadbab0dc4a29cad8a4f5e8e9cd8daea38f871db`. Controlled freezing recovered three complete outputs and isolated 18 unfinished integers. After the old scheduler lock was confirmed free, 24 v55 workers were launched.

All **12 first fresh production proofs** passed, adding **12 certifications** with zero deduplication, rejection, or conflict. The acceptance snapshot has **6,265,444 certified integers** and contiguous prefix **6,174,250**. Verification SHA-256 is `fea6549e58ec4687b3ab1be397abeadd8ce8daa9004cf232dc1ab94977652b07`, handoff SHA-256 is `df5ae6b1e156b0d13745b0a0ca5426afea902f4c3e4b56d4c34aecf40026792d`, and production-manifest SHA-256 is `4154442da73d397cb1d3804560c9fcc9f9d5efafa3329384bf808671785ddef3`. v55 is now deployed; the ten-million classification is still running.


### Follow-up v55 acceptance and the main-CPU compact candidate

A further **190 fresh v55 proofs** passed, adding **28 certifications** and deduplicating 162, with no rejection or conflict. The snapshot has **6,267,554 certified integers** and contiguous prefix **6,178,604**. Verification SHA-256 is `49295c09e0e674b7e7913426b7150e4d2fe45f7d2c017904df3f269e347733c2`, and the current production-manifest SHA-256 is `ff5d3f8d4baeab31a2e0f220575861a17acf6040c4e2a8a9aeafcaefed362312`.

The main-CPU candidate `src/thue_crt_descent_cuberoot_joint_tables_v53_compact_class1_v5.gp` retains all 314 curve constants and strict fallbacks, using compact initialization only for class-number-one large-regulator fields. All first 1000 integers passed with the same 11 small witnesses. Fresh reproofs also passed for all 23 noncube good integers, 26 witnesses, and two difficult bad integers, with zero unresolved results. Report SHA-256 values are `bfc5824bfcc99c6cedefb0810eb5ec8dc56afa72648e06b4a8cf6a0d1e0216aa` and `3dbb01e214b9d6b34715af2d686cbbc4df59b0322f3a251ffe62c3e7bb7c3966`. Same-baseline pairs and consecutive-range validation are still running; this main-CPU candidate is not deployed.


### Main-CPU compact pairs completed

Both complete pairs preserve branch statistics and the empty solution set. For `6152537`, the 8GB baseline took **482.760 seconds** and the compact candidate **3.055 seconds**, a ratio of **158.013480**. For `6153657`, the times are **462.880 versus 0.689 seconds**, a ratio of **671.692482**. Only the stack limit differs in the baseline; the original 1GB stack failure remains unresolved evidence, not a badness proof. Comparison SHA-256 is `d499c11d96dd05f78df00ca96aaea2227259b8024a182b281e010c5603a4185f`. These are selected single-integer results, not range-wide projections. Consecutive-range task `bash-dxyy0g1y` is waiting for baseline completion; the main-CPU candidate is not deployed.


### Candidate extension beyond class number one

The compact-unit path can now reconstruct the native prime information required when `$Ind=1$`. For `d=2`, the complete `prinfo` object matches PARI exactly. For class-number-three `d=7`, after full certification, both `prinfo` and all solutions for 50 right-hand sides match the original implementation. Report SHA-256 values are `543841e2edd34058d3036d97263037993c9e8ce702865feae79994b85b001318` and `2dd031dfcd914aae3875b82cacfb2746b9b938f90974ec9998d9a2a5af6711b3`.

v6 enables this extension only for non-class-number-one large-regulator fields, preserving full certification and strict fallbacks. Real pairs `6179207` and `6185633`, the first 1000 integers, and all 26 witnesses are under validation; it is not deployed. The original main-CPU baseline has also been completed by the same old solver, and both the v53-table and compact-v5 candidates are now running their consecutive comparisons.


### v6.1 eliminates duplicate initialization and passes its first non-class-one pair

v6.1 uses a cheap `bnfinit` precheck instead of running the original full `thueinit` before the compact path. For `6179207`, the current v53 baseline took **366.489 seconds** and the candidate **210.051 seconds**, ratio **1.744759**, with identical branch statistics and solution sets. The candidate completed full certification without strict fallback; verification SHA-256 is `02e1d20c75b8086194d1881a7d94be57cc95373fd374053bff1b7d29f3ebda33`. Full certification accounts for about 99% of the candidate time, so the compact-initialization probe alone is not a whole-proof speed measure.

The first 1000 integers and all 26 witnesses passed. The second pair and the v57 full regression are still running; v6.1 is not deployed. A further 1659 fresh v55 proofs also passed, advancing the contiguous prefix to 6197770.


### Both non-class-one pairs completed

Both non-class-one complete pairs preserve branch statistics and solution sets: `6179207` has ratio **1.744759**, and `6185633` has ratio **1.715700**, corresponding to **366.489 versus 210.051 seconds** and **342.139 versus 199.417 seconds**. Report SHA-256 is `adfdb168fc77c47b9bd60610821c42e3f013254656aa0516f62adfa33f9d3215`. These are selected single-integer measurements, and full certification remains the dominant cost; they are not range-wide projections. The v57 full regression is running, and v6.1 is not deployed.


### v6.1/v57 production handoff

The v57 full-project regression passed in **1384.303 internal seconds** and **1387.508 wall-clock seconds**. Its log, source record, and result SHA-256 values are `8071dddbde045db5be2503c9cc3329781712dc5e03bf9afce3f91cf7e475fa45`, `b60437cf128274f3b1f6fd6cf5bb3634d7bad3f70d6463ae52438c88d50f0822`, and `03875037280074ffb6f1e200811ca00b0b9c7a6bc5e2464ddfe84bc44ba6a859`, respectively. Both non-class-number-one complete pairs preserved the original branch counts and solution sets; their selected-instance ratios are not range-wide throughput estimates.

Controlled freezing recovered four complete outputs, three newly adopted, and quarantined 18 unfinished integers rather than classifying them as bad. The salvage SHA-256 is `cc100760991e655f1614a459c5669bec46a5c8fb0fa947e0ecd23b9fd3f0b607`. After the outer old task stopped, its frozen Python child still held the lock. Its command was checked before termination, and the lock was tested free before 24 v6.1 workers were launched as task `bash-t73unr15`.

All **14 first fresh production proofs** passed independent verification with `reused_existing=false` and no rejection or conflict. A concurrent collector had already merged them, so acceptance recorded zero newly certified integers and 14 deduplicated candidates; this does not mean that no proofs were produced. The acceptance snapshot has **6,294,743 certified integers** and contiguous prefix **6,203,342**. Verification, handoff, and production-manifest SHA-256 values are `e80844051f3c62726462a553facca6b6cebe4c46cbb38da527c911895593d973`, `71b436952c05eb60ed13dd7e44c00bd3a0137706898d5262bfafc5f24e3c3df0`, and `b4ec7ad42643238a953f86b102318c72e45f967df3da7102657857e43920588d`. v6.1 is deployed, but complete ten-million coverage, the final good-number list, and total runtime remain pending. See Chinese theory section 179, reproduction section 8.487, and performance section 301.


### Interruption recovery, consecutive main-CPU comparison, and the v58 regression

After an interruption, the frontier had actually advanced to about 6.89 million, but its scheduler had stopped with one orphaned GP process. Under the frontier lock, 21 of 22 in-flight complete proofs were adopted, 18 newly; only `6892721` remained incomplete and was quarantined. The salvage SHA-256 is `070159bef71e89d9e6424174394e1d66c2fa7714c0cc1f99cce53b3439a789fc`. The main and middle CPU directories had 516 and 16 temporary files preserved. GPU recovery handled 39 batches and 124 complete integers; 97 same-integer text duplicates were deduplicated only after both proofs and solution sets matched. The recovery-handoff SHA-256 is `1334775ab887af5fec752216fa3b6dba56aa9958857299734e6f9dee1acb7767`.

All **97 first fresh proofs after the v6.1 restart** passed, adding 13 certifications and deduplicating 84, with no rejection or conflict. The acceptance snapshot has 7,027,069 certified integers and contiguous prefix 6,892,720; verification SHA-256 is `60c8685a4bae9628f2397d89b069f3ca0d945eabde569135967d5e4097639669`. The older table-only main-CPU candidate completed only 997 of 1000 consecutive integers, leaving `6109809`, `6109871`, and `6109991` unresolved, so it has no comparison certificate.

The compact-v5 main-CPU candidate completed all 1000 consecutive integers. Baseline solver phases totaled **21,385.5 seconds**, versus **9,407.9 seconds** for the candidate, ratio **2.273143**; the successful-GP-time ratio is **1.200604**. Comparison SHA-256 is `6ef11db03e5e5fe3cfb7b8f5ee3a6392f4ddfc9c838a5b05bd4759fd5b15750d`. The v58 full regression additionally covered the candidate's first 1000 integers, all 23 noncube good integers, 26 witnesses, and 43 actual descent classes. It passed in **562.184 internal seconds** and **563.155 wall-clock seconds**, with result SHA-256 `63e2b5579dac1318bdd44912b5cc3050906cf0d809015bbb2ed3eaa5d2f006e3`. These are not fixed range-wide ratios; deployment remains subject to fresh-production acceptance.


### The v6.2/v59 process-parallel unit-certification candidate

For `6179207`, full `bnfcertify` took about **135.148 seconds**: roughly 25.8 seconds for the class-group phase, 28.2 seconds for unit rebuilding and `cycgen`, and **81.241 seconds** for unit/relation prime checks. The experimental `experiments/pari_unit_certify_parallel.c` library splits only the last `check_prime` loop into disjoint prime intervals. Class-group certification, the unit-index bound, extra class-number prime checks, and strict fallback remain unchanged.

All 24 serial or four-process calls across 12 fields passed, with counts matching `$\\pi(B)$`. On the large instance, original certification took **132.389 seconds**, versus **76.676 seconds** for the four-process staged path, ratio **1.726603**, with all 56,524 primes checked. Two actual non-class-number-one complete proofs preserved branch statistics and empty solution sets, with ratios **2.647822** and **2.847451**. Preflight also covered the first 1000 integers, all 23 noncube good integers, 26 witnesses, and actual descent classes.

Single-instance unit certification improved from **108.851 seconds** with one process to **33.849**, **31.337**, and **29.964 seconds** with 16, 32, and 64 processes. However, 288 outer CPU workers are already active, so 64 inner processes per integer is not automatically a sound production configuration. The v59 full regression is running with the four-process configuration used in the complete pairs, task `bash-393cbl4e`. Production classification has not changed, and selected-instance ratios are not range-wide completion-time estimates.


### v58 compact main-CPU solver deployed

After the full regression and 1000-consecutive-integer comparison, the old main and middle CPU schedulers were stopped in a controlled handoff, with 512 and 16 temporary files quarantined. The new scheduler SHA-256 is `762cacd45fa1541e5bf0f1e527c323703d79b5ecba953c53c34153d45b675e3a`. The main and middle searches run 256 and 8 workers with the same immutable candidate.

All **16 first fresh main-CPU proofs** passed with no rejection or conflict. A concurrent collector had already merged them, so acceptance recorded zero new certifications and 16 deduplicated candidates; this does not mean that no proofs were produced. The earlier **four fresh middle-CPU proofs** also passed and added four certifications. The main acceptance snapshot has 7,076,778 certified integers and contiguous prefix 6,940,078. Its first 100 new certifications took about 37.3 seconds under current load, which is only an initial-segment observation, not a range-wide ratio.

Main and middle verification SHA-256 values are `f73e6f9ca25b1ef2729c02093a70e920e41a13a9279d10b9a064bf3485468cb5` and `965ed9abe09ca10479aba3827a5c374a92cc3fbd178a309a40991d6b0e58f5ff`. Handoff SHA-256 is `ed7619cafadb0716a761d3c87f7a8c284fc3ed6e17f2029eabf0a8f14d7b4df9`, source-chain SHA-256 is `e8f47310572abadca7fa5d74dd46584d2093cee256bdc8caad1477bdbaca1b23`, and the production-manifest SHA-256 is `c76dafb61d8ba38540cbb618f3368c111e884d7471eeac6f1af30fd3b92de761`. v58 is deployed; the separate v59 regression and the complete ten-million classification remain pending.


### Parallel cubic class-group certification experiment

A separate experimental library, `experiments/pari_cubic_class_certify_parallel.c`, splits cubic-field class-group prime checks into disjoint intervals. It preserves the original `SPLIT`, factor base, automorphism orbits, Zimmert bound, and different-ideal checks. It does not belong to the running v59 regression and has not entered production.

All original, serial, and four-process certifications passed across five small cubic fields, with counts matching `$\\pi(B)$`; verification SHA-256 is `f65f0468698e679fd53f60c29f6801cb0cc51b68bb8bebb93f811eb26b0ff0ad`. At `6179207`, original class-group certification took **51.896 seconds**, versus **13.625 seconds** with four processes, a same-run ratio of **3.808881**, with all 547,588 primes checked. Report SHA-256 is `20cba563e08aee50682df3207019d7ae9e50e993ff07230b187ee1f0ec29edd6`. This is a load-dependent single-instance result, not a range-wide claim.


### v59 process-parallel unit certification deployed

The first v59 regression failed because it inherited the v6.1 witness path and a duplicate `preflight` key. After correction, the rerun passed in **1378.124 internal seconds** and **1380.888 wall-clock seconds**. Log, source, and result SHA-256 values are `c7f5c2c3339d2966049ce23dcf090afc99ce28f1f645c53dcfc390a291cb68dd`, `dcb372f19337bb04f78338450ec1d09cbf8f306253f16e9e54de9ca2f2cda9bf`, and `206f130002d2a4710b0a34a8dc12f0cf5d5b465193e25fc5f208e120a765b156`.

Controlled freezing recovered three complete proofs and quarantined 14 unfinished integers rather than classifying them as bad. After the old child exited and the lock was verified free, v6.2 was launched with 24 workers and four certification processes per integer. Both **first fresh production proofs** passed source, log, witness, prime-coverage, and atomic-merge checks. A concurrent collector had already merged them, so acceptance recorded zero new certifications and two deduplicated candidates. The snapshot has 7,082,065 certified integers and contiguous prefix 6,943,762, with no conflicts.

Verification SHA-256 is `4b3fe42d293723f68529b59d25a99afa828fadba11b679f2f9b682093957e6c9`, handoff SHA-256 is `90ee211a5075d31c2c5beb795597d032f72fadad9d0a0cf7441a6c6c9a18ebd5`, source-chain SHA-256 is `4a0bdca7175ffd157302fa36a06151d66d6c8c923190a3c01ad81f21760df690`, and production-manifest SHA-256 is `bc72d02c48b9adf8742bb8ec37d4b7edf3f1ab6cd440ec276fbc47a4033c16eb`. v59 is deployed, while the v58 main CPU and GPU searches continue.

The v6.3 combined class-and-unit proofs are complete, but the two times relative to v6.2 are only **0.752532** and **0.767082**, meaning it was slower in those comparisons. It will not replace v6.2 without a same-load performance evaluation.


### v60 candidate and same-load comparisons

Fresh v6.2 baselines under current load took **137.314** and **127.146 seconds**, versus **105.417** and **91.298 seconds** for v6.3, ratios **1.302573** and **1.392645**. Earlier comparisons pointed in the opposite direction, so these results justify a full regression, not a deployment claim. Comparison SHA-256 is `c260aacf10a4d30e4c2b565e78344ce7d8fd31ac202de482fbded1da52245dc5`.

The v60 full regression is running as task `bash-6tuqtpi5`. Candidate-manifest SHA-256 is `129909fa626f650c2c408f5e22c6339443473562aed015ac2f90af13604f54a9`, and source-chain SHA-256 is `408755c52faa8ce8425bd782c348163b55bab770aac8f743d1047650f687b105`. v59 remains in production; all 53 follow-up proofs passed with verification SHA-256 `ee002fd2c984e72786a8a1b776abd496c3667d835c9cdf682186e252f9754e0d`.

The v6.3 acceptance tool verified both class-group and unit prime coverage. Removing the class marker is rejected before merging and does not alter global evidence. Any v60 handoff depends on the full regression and subsequent fresh production proofs.


### v60 parallel class-group and unit certification deployed

The v60 full-project regression passed in **1317.760 internal seconds** and **1320.305 wall-clock seconds**. These are fixed-regression timings, not a ten-million rerun. Log, source, and result SHA-256 values are `58e01a0a01b15ba6a84f16aac34a1d801a7802b00a8e2937486b0f5b1168d110`, `279c113236428c1df17235b7df72638db6109af423bf73c90620fe88981cddc7`, and `d9a57c9859d1523bc9c35e106b7d126f2a943db5cd944965505724d11eb15b2d`. The first freeze encountered a process-exit race between `lsof` and `ps`, not a mathematical failure. The corrected retry recovered **14 complete proofs** and quarantined **nine unfinished integers**, none classified as bad.

Both **first fresh production proofs** have `reused_existing=false`, unique success and finish markers, clean logs, matching source hashes, and independently checked class-group and unit prime counts. They added **two certifications**, with zero deduplication, rejection, or conflict. That acceptance snapshot contains **7,088,665 certified integers**, a contiguous prefix through **6,950,014**, and 23 noncube good integers with 26 witnesses; it is not a complete-range result. Verification SHA-256 is `b9069f25be9a47f37a13ffc66bebfd98c488d328ed1cb7c57ad477945ec81669`, handoff SHA-256 is `c356b715cdd2329e67883f81ac447564e809643ab7cb6fac4eb3a837d2ebaf5a`, source-chain SHA-256 is `02837cfc6371b965904f37b0e277b64208aa1b61b78af239aad4636b6a28c38b`, and production-manifest SHA-256 is `7c051b9605bfbc59185accf1488785ab2fd5eaa55716abcc08c70b211810d8ac`.

The v60 frontier runs 24 workers with four class-group and four unit-certification processes per applicable integer. Parallelization splits the original disjoint prime checks without weakening their bounds or replacing unconditional certification with GRH. v59 is retained as historical evidence, while the independent v58 main-CPU, middle-range, and GPU tasks continue. Full ten-million coverage, the final good-integer list, and total production runtime remain pending. See Chinese theory section 186, reproduction section 8.496, and performance section 309.


### Expanded acceptance of 207 v60 production proofs

All **207 fresh v60 proofs** in the expanded acceptance passed with `reused_existing=false`. Of these, **204** actually invoked both parallel certification paths, and every class-group and unit prime count matched; the other three did not enter that branch. No strict fallback was used. Source hashes, logs, completion markers, solution sets, and atomic merging all passed with zero rejection or conflict.

The acceptance added **14 certifications** and deduplicated **193 candidates** already merged by the concurrent collector. Its snapshot has **7,091,191 certified integers**, a contiguous prefix through **6,953,903**, and 23 noncube good integers with 26 witnesses. Verification SHA-256 is `0e438b351e419de176fc2c62cc679d37d99527c46d32a01976c94af773a5d42f`; the manifest after recording this follow-up has SHA-256 `3e593d4d9c64bbb44d3e1070b8231fb7596452f216a57711d5046f62121cb2d9`. See Chinese reproduction section 8.497. The ten-million classification remains incomplete.


### Class-count fusion candidate

An isolated candidate returns the prime count from the original class-group certification traversal, removing a second traversal of the same interval used only for counting. Every `SPLIT`, factor-base, Zimmert-bound, and strict-fallback step remains unchanged. All 25 calls across five small cubic fields and worker counts 1, 2, 3, 4, and 7 passed with matching prime counts.

Three alternating comparisons on each of two large instances took **93.145 seconds with the baseline and 90.574 seconds with the candidate**, a combined class-stage ratio of **1.028386**. The individual ratios are **1.052402 and 1.003922**, with both directions observed among individual runs. These are not whole-integer or range-wide speedups. Comparison SHA-256 is `5c9fd17fb2f731a6cfd89a9d9f9dd647c4a5315345f45e144e79aa1a76719253`. The v6.4 candidate differs only in its default class-library path and has solver SHA-256 `f5aafcd4344fe0c83640ecfc423d2e71f3962dba5073ead80f7102fa1c95f565`; see `certificates/class_countfused_candidate.json`. Both fresh whole-integer pairs preserved their branch statistics and empty solution sets, but total wall time was **197.263 seconds for the baseline versus 202.272 seconds for the candidate**, ratio **0.975232**. There is no measured whole-integer wall-time benefit, so the candidate remains an equivalence experiment without a full regression or production switch. The decision manifest SHA-256 is `a68f3605b113112534d84d84c43f99b08f4a3fc6e554d5f9856048806e374642`. See Chinese theory section 187, reproduction section 8.498, and performance section 310.


### Second expanded acceptance of 411 v60 proofs

The second cumulative acceptance checked **411 fresh production proofs**. Of these, **407** used both parallel certification paths and passed every prime-count check; four did not enter that branch. No strict fallback, rejection, or conflict occurred. Logs, completion markers, solution sets, and atomic merging all passed.

The acceptance added **four certifications** and deduplicated **407 candidates** already merged by the concurrent collector. The snapshot contains **7,093,892 certified integers**, a contiguous prefix through **6,956,470**, and 23 noncube good integers with 26 witnesses. Verification SHA-256 is `857dd41dc18723cb800c3127fdbfb567201f7f564e22363d755f01279568b890`; the updated v60 manifest SHA-256 is `41414db7aae563628cd879208b9086c66ba1788ed65c38919e168d57ad52e624`. See Chinese reproduction section 8.499. Full ten-million classification remains in progress.


### Class-group load profiling and ordinal stride experiment

Per-worker profiling found real interval imbalance: slowest/fastest worker ratios were **1.102 and 1.286**, with maximum differences of 1274 and 3349 ms. An isolated candidate then assigned prime ordinals modulo the worker count. Each prime and all its required ideals stayed within one worker, preserving every original check and the total prime count.

All 25 small-field calls and every large-instance prime count passed. However, the two class-stage totals were **77.802 seconds for the baseline and 77.812 seconds for the stride candidate**, ratio **0.999871**. One field improved while the other regressed, producing no net benefit. Because the candidate also fuses counting into certification, the result is not an isolated measurement of load balancing alone.

No whole-integer comparison, full regression, or production switch is pursued for this version. The report SHA-256 is `c1b869446c050f35d8e50382aca167524292838bb445517747bbab6ec22ab06b`, and the hold-decision manifest SHA-256 is `19d584ea3f39725a3cd732495408ea751b5f05f00dc88e4b738c18c655da8689`. See Chinese theory section 188, reproduction section 8.500, and performance section 311.


### Sixteen-block class-group scheduling candidate v6.5

After ordinal striding showed no net benefit, a new candidate divides the prime bound into **four times as many contiguous blocks as workers**, assigning block indices modulo the worker count. Each worker enumerates only its assigned contiguous blocks rather than the full prime sequence. The blocks cover every integer exactly once, preserving every original certification check and prime count.

Independent partition auditing passed **35 bound-and-worker cases**, and all **25 small-field calls** passed. Two large class-stage comparisons totaled **82.626 seconds for the baseline and 78.705 seconds for the candidate**, ratio **1.049819**. Individual field ratios were **1.141238 and 0.963176**, so the directions still differ and this is not a whole-integer speedup. Comparison SHA-256 is `54dc41b74e8109f8727e3c2818786c7a057425f3c8b154da9c6b3fdb3c162348`.

The v6.5 solver differs only in its default class-library path and has SHA-256 `8e413292ff0263b0d643f3e95698bc21876cce7fc1ab91bcabe91520435346d3`. Both fresh whole-integer pairs preserved their branch statistics, empty solution sets, and prime counts, but total wall time was **191.799 seconds for the baseline versus 194.118 seconds for the candidate**, ratio **0.988054**. There is no measured whole-integer benefit, so no full regression or production switch is pursued. The hold-decision manifest SHA-256 is `7938ff2d8b78f067960dac448f857e3e62e23c9487019bac4dd8bbde6f56b2b0`. See Chinese theory section 189, reproduction section 8.501, and performance section 312.


### Third cumulative acceptance of 513 v60 proofs

All **513 fresh production proofs** in the third cumulative acceptance passed. Of these, **508** used both parallel certification paths and passed every prime-count check; five did not enter that branch. No strict fallback, rejection, or conflict occurred. Logs, completion markers, solution sets, and atomic merging all passed.

The concurrent collector had already merged all 513 proofs, so this acceptance added zero certifications and deduplicated 513 candidates; this does not mean no new proofs were produced. The snapshot contains **7,097,926 certified integers**, a contiguous prefix through **6,957,952**, and 23 noncube good integers with 26 witnesses. Verification SHA-256 is `8b4d9f86b33000b209a402108c2ad5eb89069235999347cdaf83b80dc02f6556`, and the updated manifest SHA-256 is `0575c0ae288cab75bda07754140d0b83c9e8c1a16a943dc6391e969e13ddf6b5`. See Chinese reproduction section 8.502. The ten-million search continues.


### Two certified curve tables shorten the proof at 6957953

Two rigorous curve paths apply to the formerly difficult integer `6957953`. The curve with `$K=14546412`$ already had exact rank one, saturation index one, and a complete integral-point certificate from another integer, with only the points `$`(1101,\pm36333)`$`. For `$K=1616268`$, independent rank, saturation, and integral enumeration produced exactly two points, `$`(1105648789,\pm36764256872849)`$`. Every required back-substitution into the target classes fails, leaving no survivors.

All three complete proofs have the same empty solution set. The original production path took **1448.702 seconds**, the first-table-only path **435.433 seconds**, and the two-table v62 path **23.964 seconds**. The original/v62 wall-time ratio is **60.452**, and the GP `time` ratio is **130.553**. These are single-integer measurements, not range-wide throughput estimates. v62 contains 192 curve tables and passes the first 1000 integers, all 26 witnesses, actual descent checks, and independent dual-prime-count acceptance, with one candidate deduplicated.

The path-comparison SHA-256 is `f774516da852b4566233f6f2af9e47e25f9fe178265547714f57233b80e157e3`, and target-verification SHA-256 is `4d0457022e479283a74f0e80630367d139785a23159022de0e6ad64b8bed3ed1`. The stable snapshot was subsequently confirmed to be byte-identical to the original final proof; a timeline correction with SHA-256 `12c908a268840d39ab73cfde4189b100a23fa93027c8b10e27d6994dc62f57b6` records this without altering the original audits. The full v62 regression is running, while production remains on v60. See Chinese theory section 190, reproduction section 8.503, and performance section 313.


### Multi-instance curve reuse and its limits

Read-only scanning found the same curve constants in complete older proofs for `5031937`, `5830529`, `6289279`, and `6946943`. Every corresponding class is again excluded by the complete integral tables. The scan timed out, so it is not claimed to be an exhaustive occurrence census. Scan SHA-256 is `27fcf816bad76fb87feaa240a144a92f896179330f43a219bb0292c57c9ee2e1`.

The second complete instance, `5031937`, also has an empty solution set and passed independent dual-prime-count acceptance, with zero new certifications, one deduplication, and no conflict. The original GP `time` was 376465 ms, versus **101027 ms** with v62, a same-metric ratio of **3.726380**. The v62 wall time was **117.137 seconds**; no wall-time ratio is fabricated without a same-driver historical measurement. Another branch with `$K=81212337072`$ still requires Thue work, explaining why this instance gains much less than the first instance's 60-fold ratio.

Second-comparison SHA-256 is `547a92043ebbe52160a2a5245c3c9d06f69601e535882e0b66aca090e4842c71`, and acceptance SHA-256 is `e10457f4dec62653497ffe9969cb84f8b6dced2de904747f7ff4cad0a0ace481`. The generic `$K=1616268`$ reuse certificate has SHA-256 `e7f962a51d32b9afad8a00e4303c848e9597a570323655d7c91a560dc0f3f75c`. The v62 full regression continues, with production still on v60. See Chinese theory section 191, reproduction section 8.504, and performance section 314.


### Fourth cumulative acceptance of 756 v60 proofs

The fourth cumulative acceptance checked **756 fresh production proofs**. Of these, **749** used both parallel certification paths and passed every prime-count check; seven did not enter that branch. No strict fallback, rejection, or conflict occurred. Logs, completion markers, solution sets, and atomic merging all passed.

The concurrent collector had already merged all 756 proofs, so acceptance added zero certifications and deduplicated 756 candidates; this does not mean no new proofs were produced. The snapshot contains **7,104,657 certified integers**, a contiguous prefix through **6,964,272**, and 23 noncube good integers with 26 witnesses. Verification SHA-256 is `36366c557fd16e018b0b1774b702b18092156b535837719a7d62e5e147406398`, and the updated manifest SHA-256 is `e876415487d45af4b90cd5a33bb417d7e00ecdc58456acf17f7e0b159ab87d1d`. See Chinese reproduction section 8.505. The v62 regression continues, with no production switch yet.


### A third certified empty curve strengthens the v63 candidate

Independent rank recomputation, Sage saturation, and complete integral enumeration certify that `$K=81212337072`$ has exact rank one, trivial torsion, saturation index one, and **no integral points**. This rigorously excludes another descent branch at `5031937`. Certificate SHA-256 is `08d272b55c168e5dd45edb75fa7f806750a3e3ae22fce347ca79f61f74f58446`, and audit SHA-256 is `72eefdc16efb993be624909b46bbce75139803695e7583658e3db24d4b544c9d`.

v63 contains 193 curve tables. For `5031937`, the original, v62, and v63 GP `time` values are **376465, 101027, and 7427 ms**, respectively, giving an original/v63 ratio of **50.688703**. The v62/v63 wall-time ratio is **7.391107**, with v63 completing in **15.848 seconds** and `after=0`. All three solution sets are empty. Independent acceptance deduplicated one candidate with zero rejection or conflict, and the complete preflight passed.

Path-comparison SHA-256 is `af992418dd8975c71e917b69ba3122e908e4276465863d167af774158df4b6ad`, v63 acceptance SHA-256 is `cc57407a63357652101a2df5e2b348e6a18c91bf39a12e1e353d00c2b394eb7b`, and preflight SHA-256 is `cc5602f29bc6cacc0c258a7a8f984d75ca00d42cc6ce19cae6c420d54edcebc9`. The v62 regression is still running. To avoid concurrent writes to the shared regression summary, the v63 full regression will start after it finishes. Production remains on v60. See Chinese theory section 192, reproduction section 8.506, and performance section 315.


### v62 regression metadata omission and serial rerun

The first v62 full regression failed after approximately **1203.066 seconds** at a historical benchmark's source-hash whitelist assertion. The inherited comparisons use v52/v53, but `historical_solvers` listed only v53. The v60 `base` had supplied v52 implicitly; after the base changed to v61, v52 had to be listed explicitly. This was not a curve-certificate, number-field-certification, or solution-set failure.

v52 has been added, and every inherited benchmark hash now passes the whitelist audit for both v62 and v63. The failed log, source, and result are preserved. The repair report SHA-256 is `bef382ab881cfb9dd9033d15394163bf51832571c7cf4c4fc4ee8fdc0c5834c2`. The v62 rerun manifest SHA-256 is `1bd335b1ce1b90f23122a35a95334057081186dee0971a0556b2c13c2dc0b853`, and the v63 precheck manifest SHA-256 is `dd846667ba38292ca0fa5e885f46134dc5494781863805281cc8a95ce5f1473f`.

The v62 regression is rerunning as task `bash-kpo8ripl`, using the separate `work/joint_descent_v62_full_regression_rerun.log`. The v63 regression will run serially afterward. Production remains on v60. See Chinese theory section 193 and reproduction section 8.507.


### Fifth acceptance of 921 proofs and the 6964273 fallback review

All **921 fresh production proofs** in the fifth cumulative acceptance passed. Of these, **913** used both parallel certification paths, while eight did not enter that branch. There were no strict fallbacks, rejections, or conflicts. The concurrent collector had already merged all proofs, so acceptance added zero certifications and deduplicated 921 candidates. The snapshot has **7,108,444 certified integers** and a contiguous prefix through **6,970,640**. Verification SHA-256 is `72e559ab46b5c056968e7966c25de612a8f75ef6f50833ba9dccb5fb187a5056`, and manifest SHA-256 is `1f83980a29c3cc2bfe0808d9a4042b4f47ca74b02478dbf4a723f5f7aa7b54e1`.

At `6964273`, the original path reported `e_PREC` at `D=74088` and was not a badness proof. The 8192-precision retry failed earlier with `N_ERROR e_TYPE` during curve-rank computation after an approximately two-second alarm interrupt, never reaching that branch. A separate `balanced4096` proof is complete with an empty solution set; all seven final candidates were solved exactly and `retry_actions` is valid. The integer is therefore certified, while the precision attempt itself did not succeed and does not establish whether the original precision branch is impossible. Comparison SHA-256 is `440760d363754a266714bf60cb0162bc666a7754cf5f99baaa75ff459bf91f3c`. See Chinese theory section 194, reproduction section 8.508, and performance section 317.


### Sixth cumulative acceptance of 1094 v60 proofs

The sixth cumulative acceptance checked **1094 fresh production proofs**. Of these, **1085** used both parallel certification paths and passed every prime-count check; nine did not enter that branch. No strict fallback, rejection, or conflict occurred. Logs, completion markers, solution sets, and atomic merging all passed.

The acceptance added **17 certifications** and deduplicated **1077 candidates** already merged by the concurrent collector. The snapshot contains **7,109,789 certified integers**, a contiguous prefix through **6,972,036**, and 23 noncube good integers with 26 witnesses. Verification SHA-256 is `a451c937ce2068e5cc5438c38b780133f9777c39989864cdd21eb58cb0a818f4`, and the updated manifest SHA-256 is `638ab66f2062fb507c4208c6d3361f4dcc8a78be6c95764a17b0ff2956deffd0`. See Chinese reproduction section 8.509. The v62 rerun continues, with no production switch yet.


### v62 full regression passed; v63 regression started

After adding the missing v52 historical hash, the v62 full-project regression returned zero, taking **1562.796 internal seconds** and **1565.049 wall-clock seconds**. Log SHA-256 is `d656a6d76be9e10daca17ba70d343fa225d82f07b915eba5bab06f0a7165993c`, source SHA-256 is `228c88e57f0855f3eecc96b2e95650979e5edaccd580baabeb9c07b429d041e1`, and result SHA-256 is `8bf3d4b24ce38d1d1d1bc1697dd1f0acd01091db3ec8c4c84e772e2009691ae5`. It validates all 192 curve tables, 26 witnesses, and the required environment. The initial failure was only the historical whitelist omission.

v62 is retained as a validated baseline and is **not separately deployed**. The stronger v63 regression has started serially as task `bash-4vmrzhoq`, with startup-manifest SHA-256 `df830c8c4fe24e294dc3065cc322cf13d50947064986af0ba729ff66f4a49adc`. The post-regression v62 manifest SHA-256 is `40c50a77548bc66c191237c5d7d5cf7bf9d466e1e052e10b147d5e0db3590676`.

The current snapshot contains **7,111,084 certified integers**, a contiguous prefix through **6,973,318**, and 23 noncube good integers with 26 witnesses, with no conflicts. Production remains on v60 pending the v63 regression and fresh-production acceptance. See Chinese theory section 195, reproduction section 8.510, and performance section 318.


### Seventh cumulative acceptance of 1276 v60 proofs

The seventh cumulative acceptance checked **1276 fresh production proofs**. Of these, **1264** used both parallel certification paths and passed every prime-count check; twelve did not enter that branch. No strict fallback, rejection, or conflict occurred. Logs, completion markers, solution sets, and atomic merging all passed.

The concurrent collector had already merged all proofs, so acceptance added zero certifications and deduplicated 1276 candidates; this does not mean no new proofs were produced. The snapshot contains **7,113,688 certified integers**, a contiguous prefix through **6,975,680**, and 23 noncube good integers with 26 witnesses. Verification SHA-256 is `2bcae261b5f2ec365d325f8fcb010d510ce4dd80da6249c6efa90bad2e362e6c`, and the updated manifest SHA-256 is `e84858a8d2af3e1e050586fdf4dfd9ce89747ec2acb5c27300dd36c00ec0a494`. See Chinese reproduction section 8.511. The v63 full regression continues, with no production switch yet.


### v63 passed full regression and entered production

The v63 full-project regression returned zero with **1423.614 internal seconds** and **1425.974 wall-clock seconds**, ending in `ALL_PARI_REGRESSIONS_PASSED`. Log, source, and result SHA-256 values are `6d13f94930d48ae5237ce15a2278c7eaeef02b243b4f7dddb603dda744f88030`, `e8c93fbf72326939f99e9f93fe682d4ad2d688eff6c1a3761cb8c1cbb648da4b`, and `fc485271e29fb44100aec77536e381bb6228a68dfe6517c24943d00611a2cd12`. v62 remains a validated baseline and was not separately deployed.

The handoff froze the v60 scheduler before examining in-flight work. No additional complete in-flight proof remained to adopt. Fifteen incomplete integers had 30 output files quarantined, and 35 checked worker processes were stopped. These integers were not declared bad; they were queued for fresh computation. Salvage SHA-256 is `e4fe4e515fd44c69aa05f8d3965c45e5cfa6989288e3b0543dbe1eb50a8b936b`. Release of the old frontier lock was tested directly, and independent CPU/GPU paths continued running.

All **17 first fresh v63 production proofs** had `reused_existing=false`. All 17 unit-certification and all 17 class-certification parallel audits passed. Acceptance added 17 certifications, deduplicated none, and found no rejection or conflict. Its snapshot contains **7,117,360 certified integers**, a contiguous prefix through **6,978,748**, and the same 23 noncube good integers with 26 witnesses. Acceptance SHA-256 is `5e837668a63fab297420b484d12fda15a25373f6b1175972173b18b214011060`, and handoff SHA-256 is `17235fb57059a4a4cad3330c707fd6148024ac96e7bac24c86f95d52286018c6`. The production v63 manifest SHA-256 is `63b63d6543919b05e1b66526b1498026857ac3abef88ac4aa68a38d77aa6baf2`. Whole-range completion remains false, so no final good-integer list is claimed. See Chinese theory section 196, reproduction section 8.512, and performance section 319.


### v64 bulk curve tables with binary lookup

Direct parsing of the v63 lookup function finds **317 distinct curve parameters**. The earlier count of 193 is the incremental audit-trail metric, not the total number of keys embedded in the function. v64 preserves all 317 entries and activates **2,986 additional parameters**, for **3,303 in total**. It rechecked **4,248 modern certificate files**, with no validation failure or conflicting integral-point table. Another 118 legacy generic certificates lack the complete rank/raw-evidence linkage required for new activation; they remain historical evidence, are not newly activated, and do not suppress newer same-curve certificates.

Keys are sorted exact integers and queried by iterative binary search in GP. A return value of `$-1`$ denotes a certified empty integral-point set, whereas `$[]`$ still denotes an unknown table and enters the original fallback. These states are never interchanged. Actual GP calls checked all 3,303 known keys and three unknown keys. The GP-internal aggregate lookup time was 62 ms; the verifier's GP-subprocess interval was about 0.184 seconds. Neither includes the preceding certificate-by-certificate Python review nor represents a full-integer proof time. Lookup-verification SHA-256 is `ea9f22843aa64b752224b30563fbbdcdd9139ac531a8b18466f70622e9233faf`, and bulk-audit SHA-256 is `a9a9253e112c01d277d1b85a03cd31cbb054d6422a836f247b1211eccb5d46ff`.

The v64 preflight passed the first 1000 integers, all 26 noncube witnesses across 23 good integers, and both actual-descent modes. Preflight SHA-256 is `ada4934ac1f858982eef8be5b92fb87dac33af89efb0a98d27cd518d86c38918`; candidate-solver SHA-256 is `b0304149746845e8f39dcbe5c07a7a1bbf5ebe75a41158915ab98b749e7d057f`. All four fresh paired full-number comparisons completed with identical solution sets. Aggregate v63/v64 wall time was **169.782/90.665 seconds**, a ratio of **1.872625**; GP time was **89.380/25.334 seconds**, a ratio of **3.528065**. At `6977265`, however, the wall ratio was only **0.933924**, so the candidate was not uniformly faster. These integers were specifically selected because a new table excludes a branch; no range-wide ratio is inferred. Comparison SHA-256 is `e84aaae5adc9b6a8362e78c0c218171933d774b86045b9b8815ac3e145b66f5a`. The supplementary content audit passed all 4,248 certificates, including final-history links for 51 changed saturation bases. The full regression is still running, and v64 is not deployed. See Chinese theory sections 197–198, reproduction sections 8.513–8.515, and performance sections 320–321.


### First cumulative acceptance of 475 v63 proofs

The first follow-up acceptance checked **475 fresh v63 production proofs**, all with `reused_existing=false`. Of these, **474** passed both parallel unit and class certification audits, while one did not enter that branch. Logs, completion markers, original solution sets, source hashes, and atomic merging all passed. Acceptance added **10 certifications** and deduplicated **465 candidates**, with no rejection or conflict.

The snapshot contains **7,122,172 certified integers**, a contiguous prefix through **6,984,118**, and the same 23 noncube good integers with 26 witnesses. Verification SHA-256 is `6d516be724f1f9f27ef4f3d19b2fb8f1a8572edb4d1b712247f9508cf93d37ff`. The approximately 224-second acceptance interval includes cumulative rechecking and is not the total solve time for these 475 integers. See Chinese reproduction section 8.516. The v64 full regression continues, and the ten-million classification is not complete.


### v64 regression log-rule correction and independent rerun

The first v64 full-project regression exited with code 2 as `REGRESSION_FAILED_NOT_A_CERTIFICATE`, and no production handoff occurred. It failed at the bulk-lookup marker audit even though the required marker occurred exactly once and every file hash matched. The only standard-error diagnostic was a PARI stack-limit warning, which the project's established `gp_stderr_is_clean` rule explicitly accepts; the new regression had incorrectly required completely empty standard error.

The regression now uses that same cleaning rule and separates marker-count and log-cleanliness assertions. Corrected-script SHA-256 is `38adf4e88fc3ac0defec878dfd81d7631ad9ff1e2b1834e790304a1f630aaf1e`, and rerun-manifest SHA-256 is `036523da573483d3aebe8bbf82124306650113a389b973d5376612f63265ef57`. The failed log, source, and result are preserved unchanged, and neither the solver nor certificates changed. Independent rerun task `bash-p891m36n` is running, with no result yet. Production remains on v63. See Chinese theory section 199, reproduction section 8.517, and performance section 323.


### Lossless evidence-index compression benchmark

The current evidence index, including full source paths and hashes, is **1,905,486,951 bytes**. Each candidate merge reads the entire index, rewrites and synchronizes it, hashes it again, and validates a complete snapshot. This I/O grows with the number of certified integers.

Deterministic standard-library gzip level 1 with `mtime=0` reduced the index to **527,713,002 bytes**, 27.69% of its original size, a ratio of **3.610839**. Compression took about **30.589 seconds**; the complete task, including decompression, hash verification, and cleanup, took about **41.018 seconds**. The decompressed SHA-256 exactly matched the original index, and the large temporary file was removed. Benchmark SHA-256 is `31f68d29a2a5ad8dd179ff1cd64e24618c7d8bae3bf6bf645005da5894cb1278`.

Production collectors have not changed, and no proportional wall-time improvement is claimed. Required follow-up includes content-based gzip detection for hard-linked snapshots, format-2 backward compatibility, full regression, and end-to-end comparisons. Larger ranges also need incremental indexing rather than rewriting the entire index on every merge. See Chinese reproduction section 8.518 and performance section 324.


### Miniature gzip-checkpoint compatibility test passed

An isolated miniature checkpoint passed format-2 reading, compressed format-3 writing, two consecutive candidate merges, and checks against real miniature source files. Restored records matched the originals exactly. Each merge added one integer; the final snapshot contained four integers and three valid small witnesses, with all integrity and interval checks passing.

Compressing identical content under different filenames produced the same SHA-256, confirming deterministic gzip with `mtime=0` and no embedded filename. A corrupt gzip input was rejected rather than silently treated as text. Report SHA-256 is `24c50e565eb086f98a7e239bb73f9b975a1382d929470645ca9067209d1bae22`; test-script SHA-256 is `6293dabfcf533c08226f3a3c8dc2c0095515eead22f800a4fb59fa9ee7242f3a`.

The two earlier test-tool invocation failures and their directories are preserved. Production collectors have not changed. This small compatibility result is not an end-to-end speedup claim for the real large index; the plain-versus-gzip commit and snapshot comparison will run after the v64 regression finishes. See Chinese reproduction section 8.519 and theory section 201.


### v64 second regression failed only at the documentation device audit

The second v64 full regression exited with code 2 at the final device-information audit, after approximately **1323.203 seconds**. A newly added reproduction paragraph used a prohibited binary-capacity unit abbreviation. The run had passed the original log-rule assertion; this was not a curve-certificate, solver, solution-set, or number-field error. No production handoff occurred.

The wording now says “fixed-size blocks.” Both `make docs-check` and the standalone full device audit pass, with **6,649 files checked** in that immediate audit. The second failed log, source, and result SHA-256 values are `73d7f26d072702eb822922111228b27d12f55ccc516d99cd0c063e1c61b763c4`, `d0d1c831428441cdb227eeb6dd3ce1b10b366a2f75a45b93bfc9cf7980bde18c`, and `7718b1475b0e15e1808aa7ff732b59c86bfc4f82aeec0da971c99665ab1855cc`, all preserved unchanged.

The third-regression manifest SHA-256 is `37aa031b96929863759ff6409640b7b21e3adc29412c0aaae31c3dffbf966756`; the regression script is unchanged. The independent third run will start after the real-index comparison, with documentation frozen during that run. Production remains on v63. See Chinese theory section 203, reproduction section 8.520, and performance section 327.


### Real-index comparison: valid compression but slower end to end

Using a real snapshot with **7,128,339 certified records**, plain-text and gzip full commits were each followed by complete snapshot validation. Every record, contiguous-prefix count, interval, and solution passed, with identical uncompressed content hashes. Large trial outputs were deleted afterward.

The plain index was **1,906,559,334 bytes**, versus **527,996,349 bytes** with gzip, a ratio of **3.610933**. Plain commit and snapshot validation took **11.162 and 48.226 seconds**, totaling **59.388 seconds**. gzip took **42.405 and 54.060 seconds**, totaling **96.465 seconds**. The plain/gzip aggregate-time ratio was **0.615645**, meaning gzip required about 1.62 times as long.

The decision is `HOLD_NO_MEASURED_END_TO_END_SPEEDUP`: **gzip full-index rewriting will not enter production**. Smaller files do not imply faster end-to-end processing, and format correctness alone does not justify deployment. Real-comparison SHA-256 is `582cf5a70bf3dd7992eb46dbb5add6873828f86e076b439b036dff8a04c66b93`. Future collector work should investigate avoiding full-history rewrites through append-oriented structures rather than merely adjusting compression. See Chinese theory section 204, reproduction section 8.521, and performance section 328.


### Real append-only comparison: 1.94x at equal validation scope

Using the same real format-2 snapshot and the same valid proof for `6996567`, full rewriting and append-only merging produced identical certified counts, intervals, and solutions. The input contained **7,134,631 certified integers**; both paths reached **7,134,632**, retained the contiguous prefix **6,993,768**, and preserved all 26 noncube witnesses.

The original full merge took **88.549935 seconds**, including complete reading, rewriting, and validation. The append-only incremental commit took **0.152409 seconds**. Append-only commit plus equally complete audit took **45.670631 seconds**, a **1.938881x speed ratio at equal validation scope**. One-time migration validation took **39.560966 seconds** and is reported separately, not hidden inside or excluded silently from the discussion. The duplicate candidate required **0.110814 seconds** and caused no commit.

Comparing only the original full merge with the incremental append gives about **581x**, but that is not an equal-validation ratio and is not an overall performance claim. The real checkpoint was used read-only, large trial outputs were removed, and production collectors did not change. Report SHA-256 is `b43a3dd4e3597ec3d63166e7d45df8095c4dd4b72ac12b1191056885fc21fd07`. This supports a later production-integration evaluation; the append format is not deployed. See Chinese theory section 205, reproduction section 8.522, and performance section 329.


### v64 passed the third full regression and entered production

The third v64 full-project regression returned zero with **1412.803 internal seconds** and **1415.940 wall-clock seconds**, ending in `ALL_PARI_REGRESSIONS_PASSED`. It verified 3,303 curve parameters, 4,248 certificates, 3,306 known/unknown table lookups, all 26 noncube witnesses, and device redaction. Log, source, and result SHA-256 values are `53770f4114775c0488a4f0895b9c759eb8d1cd607c25506bd7b82806a25d7a7b`, `e7df4a3af01d4382158ab5e8bf97c4c2442ee6ebe3c70ff7cac28977025ec158`, and `4080234a2371bb23b008229135d386dbe0c01889df1c30d06b43edef68023e46`. The two earlier failures, one log-rule issue and one documentation-unit issue, remain preserved and are not hidden by this success.

The controlled handoff adopted **2 complete in-flight proofs** and quarantined **17 incomplete integers** with 34 output files; 48 related processes were stopped. Those integers were not declared bad. The old scheduler and frontier lock were both confirmed stopped. v64 runs with 24 workers and four unit and four class certification subprocesses, using scheduler SHA-256 `9bfbff5e43be017a05f9baf3ba55cf5ee273b2e9b27f42a69c2e54fe3a8f2509`.

All **15 first fresh production proofs** had `reused_existing=false`; all 15 unit and 15 class parallel audits passed. Acceptance added 15 certifications, deduplicated none, and found no rejection or conflict. Its snapshot contains **7,135,947 certified integers**, a contiguous prefix through **6,993,768**, and the same 23 noncube good integers with 26 witnesses. Acceptance SHA-256 is `16b3461f83a770ccc8d5de36047c9a41c47c278e4a585e945cae5391f67e9181`; handoff SHA-256 is `ecff3042e24031475970f78659969b72f2058ecf396f9f505d7b09fc6ee34724`.

The production v64 manifest SHA-256 is `0b02b6fc24de6f9eea4285d1555eaf5a0acfacbd40df0cf4bcd4d4828050398e`, and v63 is marked superseded. Whole-range completion remains false, so no final good-integer list is claimed. See Chinese theory section 206, reproduction section 8.523, and performance section 330.


### Streaming append-only evidence deployed: 3.528x steady comparison and 37 fresh proofs

The earlier 1.94x measurement was only the first append-only prototype. The final implementation hashes and parses every record in one sequential pass and avoids per-row `Path` construction, while retaining full checks of every historical segment, retraction, interval, solution, and chain root. A real full-chain audit decreased from **53.487125 to 21.609420 seconds**, with identical validation results. Two real proof merges decreased from **147.839673 to 42.462842 seconds**, a **3.527806x steady-state ratio**. Including one-time migration still gives **1.814743x** for those two merges; an unchanged duplicate was skipped in **0.127124 seconds**. The certified intervals and solution sets are identical, and every commit still performs full validation. Report SHA-256 is `4fe35b30a5b5f2cff71b758ad52f676f601c0ae9cb7a1aca4919904216cef1c4`. These are evidence-management measurements, not per-integer solver or whole-range speed projections.

The final full project regression returned zero, taking **1185.841 seconds internally and 1187.628325 seconds wall time**. All global writers were stopped before migration. Three in-flight integers were incomplete and their outputs were quarantined, not promoted to proofs. The old format-2 report was backed up and its full index retained as the read-only base segment. Migration preserved all **7,155,533 certified integers**, the contiguous prefix **7,012,542**, every interval, and all solutions. Migration report SHA-256 is `692277aa255d99266feb6d75e7a424520ce6f2f96ac0383975bfe1f7d95ca197`.

All four writer entry points restarted with `CHECKPOINT_APPEND=1`. The first **37 fresh v64 production proofs** then passed individual source, log, termination, arithmetic, unit-certification, and class-certification checks. They added **37 new certifications**, with zero deduplication, rejection, or conflicts. The acceptance snapshot contains **7,157,250 certified integers** and contiguous prefix **7,013,223**. Acceptance SHA-256 is `39352643e8f0119c44d8ce457091152089ab30a7f9698d6d7bee1e4a0b31ec84`; the production manifest is `certificates/checkpoint_append_integration.json`. See Chinese theory sections 207–209, performance sections 331–332, and reproduction section 8.524. The append format is now deployed, but the ten-million classification remains incomplete.


### Append-evidence race fix: missing files and valid same-source replacements

A production periodic collection encountered `FileNotFoundError` when a backup proof disappeared after snapshot selection. The fix preserves three invariants: a missing current source is retracted while a missing alternate preserves the existing certificate; a valid same-source content change appends a retraction plus the new record instead of a duplicate; and a lookup within a retraction/replacement segment takes the last matching row. Revalidating an unchanged source creates no new segment.

The v19 integration suite, 1,440 lower-level interval checks, and real snapshot replays all passed. The final full project regression returned zero, taking **1103.050 seconds internally and 1104.539512 seconds wall time**; log SHA-256 is `07af775f2144ba237822c98e9be17d9b1834cec11f9dd9c7314d99861d8d7170`. Twelve naturally completed in-flight proofs were adopted with no unfinished integer. After restart, all **20 fresh proofs** passed acceptance, adding **19 new certifications** with one deduplication and zero rejection or conflicts. The acceptance snapshot contains **7,168,078 certified integers** and contiguous prefix **7,024,372**. Acceptance SHA-256 is `2da1c100290578ef9e1f25893be4810e8c3ab91174727c87faf5f664b3cc20bc`. See Chinese theory section 210, the final evidence-schema section, and `certificates/checkpoint_append_integration.json`. These changes preserve evidence integrity; the ten-million classification remains incomplete.


The first periodic collection after the race fix also completed successfully, returning `CHECKPOINT_APPEND_CHAIN_CONSISTENT_NOT_A_NEW_MATHEMATICAL_PROOF` with **7,171,313 certified integers**, contiguous prefix **7,030,398**, 879 new source files, and no conflicts. The scheduler finally reported `collection_active=false` and `last_collection_error=null`. The preserved success log is `work/checkpoint_append_race_fix_collection_success.log`, SHA-256 `e1a16498e59d926dfc14a71fdd203c13abbc30237f4740a3d2dd149b0b773753`. Full regression, real replay, recovery, fresh acceptance, and periodic collection have therefore all passed; the remaining integers continue through production.


### New rank-zero K=3 and empty-integral K=572907 curve certificates

For `7032367`, the remaining minimal class reduces to `Y^2=X^3-3`. PARI proves exact rank zero and trivial torsion, so there are no finite integral points and the class is strictly excluded. For `7032527`, another class reduces to `Y^2=X^3-572907`. PARI proves exact rank one and supplies a rational seed; Sage verifies trivial torsion, saturation index one, and a complete empty integral-point set. The corresponding class is therefore excluded as well. Class certificates are `certificates/K3_7032367_class_check.json` and `certificates/K572907_7032527_class_check.json`.

The K=572907 experiment completed the whole integer in approximately **23.618 seconds** with `after=0`; the production path also completed it, so the formal merge only deduplicated the independent proof. K=3 showed no speed improvement, and the two cases must not be combined into a single speedup claim. Manual bulk-table insertion errors were all rejected by ordering checks; the final experiment uses an explicit table entry instead. The standard certificate loader was also repaired and the curve watcher resumed. Production solver code is unchanged. See Chinese theory section 211, performance section 333, and reproduction section 8.526. The ten-million classification remains incomplete.


### Nonempty K=8010142514352 table: iterative saturation and back-substitution

One remaining class for `7043651` reduces to `Y^2=X^3-8010142514352`. The initial saturation index is 3, but a second saturation round reaches index 1 and completes the full integral-point enumeration, yielding only `(37137, ±6573249)`. Both points lie on the curve, yet `X/B=1/4`, so neither yields an integer `s`; the class is therefore strictly excluded. The separate `K=890015834928` class still requires the full path and is not skipped.

The experimental whole-integer proof finishes with `after=2` and no original solution, taking **814.274 GP seconds** and **851.828 wall seconds**. The independent production proof also has `after=2`, taking **974.146 GP seconds**. The loads are not fully synchronized, so no fixed speedup is claimed. Its merge accepts one row and deduplicates it without a new certification. See `certificates/K8010142514352_7043651_class_check.json`, Chinese theory section 212, performance section 334, and reproduction section 8.527. Production solver code is unchanged, and the ten-million classification continues.


### Unified curve sources: full regression, controlled handoff, and proof reuse

The curve-input layer now shares `direct_source_paths()` and `direct_source()` across both continuous schedulers. They select the first class-bearing source in this order: inverse `_cuberoot.txt`, primary `_fullCuberoot.txt`, and original `_fulldescent.txt`. Deferred signatures include all three paths. Source priority, exact-rank requirements, saturation, complete integral-point enumeration, back-substitution, and the unconditional fallback are unchanged; the v64 solver still has SHA-256 `b0304149746845e8f39dcbe5c07a7a1bbf5ebe75a41158915ab98b749e7d057f`.

An initial direct regression invocation omitted the production-version environment and correctly rejected a v53-versus-v64 mismatch. The failed log is preserved; no assertion was weakened. The standard `run_frontier_full_regression.py --version v64` entry then completed `make smoke` with return code zero, taking **1281.438 internal seconds** and **1283.379035 wall seconds**. The new `mordell_fullCuberoot_fallback_and_source_priority` check passed, 24 manifest references were synchronized, and device redaction checked 6909 files. Log, source-report, and result SHA-256 values are `8095b6edae7bfce3a3a8e8ac7cda3807010cf3cfb755f2c7cd8b510084464b15`, `6364238e2b4d3153bbf74fed730ebcede317750155feab058f8f00ffc0efccff`, and `e02267e5595d431b89e71164a74f3d66b988e728cf276d5da03c849542f54ad6`.

Both old curve schedulers had no active integers or child processes at handoff, and their locks were verified released before the new two-worker schedulers started. The first six production actions reused existing complete proofs for `7059527`, `7060047`, `7060069`, `7060145`, `7060401`, and `7060661`. Every proof passed independent action and solution validation; the merge accepted six rows with no rejection or conflict. These are avoided duplicate computations, **not six new curve proofs**. The acceptance snapshot contains **7,200,652 certified integers**, a contiguous prefix through **7,059,952**, and the same 23 noncube good integers with 26 witnesses.

An initial read-only scan of 10,000 unresolved integers found no instance with classes exclusively in the primary file. Thus this is an input-coverage improvement, with no actual missed-proof repair or solver speedup claimed. See `certificates/mordell_fullcuberoot_source_v65.json`, SHA-256 `fc629cc9553697dc06af2aa308fdbe80853746ef0033f05a82c1008e041f3434`, Chinese reproduction section 8.528, and performance section 335. The ten-million classification remains incomplete.


### Certified duplicate watcher: safety regression and first real cleanup

The new `experiments/watch_certified_duplicates.py` addresses solver overlap after another path has already certified an integer. It is read-only by default. `--apply` is required before any SIGTERM, and a candidate must be active in the frontier scheduler and already lie inside the certified prefix. An independent complete proof must pass `retry_actions()` and solution verification again. Every process in the group must descend from the selected scheduler and have stdout bound to the same integer's inverse output. Group membership and proof hashes are checked again immediately before signaling. Any change aborts that group; there is no automatic SIGKILL, zombies count as exited, and termination itself is never a badness proof.

Isolated-process and mocked-group tests cover dry-run safety, valid termination, zombie exit, uncertified and missing-proof rejection, and mismatched groups emitting no signal. The full v64 regression passed in **1426.314 internal seconds** and **1428.195441 wall seconds**, with device redaction checking 6937 files. Two production dry runs stopped nothing. The first `--once --apply` then stopped the duplicate groups for `7063794` and `7066000` only after their independent proofs passed again; both groups exited fully, with no certification added or retracted. Continuous monitoring runs as task `bash-wnjmg8m9`. See `certificates/certified_duplicate_watch_v1.json`, SHA-256 `43a43609adbdfbfcdd1042014f3e24747b1e9246e43e0ca6059e1a3bcfcc069d`, Chinese reproduction section 8.529, and performance section 336. No fixed whole-range speedup is claimed.


### K=237523212 has no integral points, but v64 finished the integer first

Two unresolved classes for `7066495`, with `$`\delta=4`$` and `$`\delta=12`$`, share the curve `$`Y^2=X^3-237523212`$`. Independent PARI evidence gives exact rank one and a rational seed. Sage verifies trivial torsion, saturation index one, and a complete empty integral-point set in approximately **4.618 seconds** including the driver. Both classes are therefore strictly excluded, with one complete curve table reused for two distinct class applications.

The original v64 path subsequently completed the whole integer in approximately **790.685 seconds**, proving `7066495` bad with an empty solution set. The separate selective fallback was still unfinished after approximately **260.330 seconds** and was stopped once the original proof had been independently validated. The empty curve table is valid class-level evidence, but it did not produce the accepted whole-integer proof and does not establish a speedup. See `certificates/K237523212_7066495_class_check.json`, SHA-256 `b255ae64774b9bbf6642dae65928999f951a5a80276e9347138938310b2a903c`, Chinese theory section 213, and reproduction section 8.530. The ten-million classification remains incomplete.


### Three complete curve tables remove four candidates and yield an independent proof

For `7072001`, three difficult descent classes reduce to `$`K=67402800,468075,4212675`$`. All three curves have exact rank one, trivial torsion, saturation index one, and complete integral-point evidence. The first has only `(31521, ±5596281)`, but `31521/948=133/4` is not an integer coordinate. The second has only `(79, ±158)`, whose back-substitutions give negative `$N=-17,-13`$`. The third has no integral points. Thus the `$`\delta=5,10,30`$` classes are all strictly excluded.

With all three tables installed in one derived solver, those three `CUBE_DESCENT` records end with `unresolved=[]`, skipping their expensive Thue branches. Every remaining ordinary branch still completes. The independent whole-number output is `base=2735,strong=795,ne=23180,after=0,inverted=0,time=172734`, with no solutions. The original v64 proof has `ne=23184,time=474771`, also with no solutions; both independently pass full action validation. This is a genuine cross-check, not a class-only argument.

The three-table reproof takes **175.433 seconds**, approximately **175.959 seconds** by the driver, and **176.424 seconds** of task wall time. Original v64 takes **519.744 seconds** by the driver. The single-case ratios are approximately **2.9538x by driver time** and **2.7486x by GP time**. These are not whole-range speedups. The table analyses total about 7.614 seconds and exclude separate rank computations and unsuccessful exploratory attempts, so research-time and final-rerun costs must remain distinct.

The independent certificate is `work/mordell_7072001_three_curves_archive/thue_retries/000707/7072001_fullCuberoot.txt`, SHA-256 `e4c5bf85f31a2743252052cc397fabb6cdf28776455af41fcac30cbbbacaefb9`; the original proof has SHA-256 `d6b6678db6b30345ca9dd8b37d151c2d2d2740d422b10c2ef9a3e85ae1e56a73`. Adoption returns `newly_adopted=false`, so no certification is double-counted. See `certificates/three_curves_7072001_certificate.json`, SHA-256 `e676811dfa31428c3c70b5aa08211a7689a90bc3e575f53ee7f28a53ebcf385c`, Chinese theory section 214, reproduction section 8.531, and performance section 337. Production solver code is unchanged and the ten-million search continues.


### Rank-two empty curve directly closes the frontier at 7079521

The remaining class for `7079521` reduces to `$`Y^2=X^3-1060932065133287088`$`. Independent PARI evidence gives exact rank two and two rational generators. Sage verifies trivial torsion, saturation index one, and a complete empty integral-point set in approximately **3.141 seconds**. This is a complete Mordell–Weil and integral-enumeration proof, not a rank estimate or a failed bounded point search.

The derived solver reports `unresolved=[]` for `$`\delta=7`$`. All remaining ordinary branches complete, yielding `base=115,strong=50,ne=2253,after=0,inverted=0,time=154641` and no solutions. Reproof takes **158.460 seconds**, with **158.975 seconds** of driver time, and `newly_adopted=true`. The curve path therefore produced the accepted whole-integer badness proof itself, rather than deduplicating an earlier v64 result. The checkpoint prefix jumps directly from **7,079,520 to 7,083,788**.

The original v64 process group was stopped by the duplicate watcher after the independent proof was accepted, and all members exited. Since the original path did not finish, no completion-time ratio is claimed. See `certificates/K1060932065133287088_7079521_certificate.json`, SHA-256 `05a5586ee24a6584a930ba8fc2f8ce2ba0b986ba561a5195cc81ae3447720732`, Chinese theory section 215, reproduction section 8.532, and performance section 338.


### Main-search duplicate GP watcher deployed at production scale

The root cause of repeated fallbacks is that `run_search.py` computes its certified set only at startup; each later `run_one()` does not recheck proofs completed by other paths. The independent `experiments/watch_search_certified_duplicates.py` avoids restarting the 256-worker production scheduler. It accepts only integers inside certified intervals with an independently revalidated complete proof and an exactly matching GP process tree. It signals only the selected GP and its descendants by PID, never `killpg`, so the shared main scheduler is not signaled. Process or proof changes abort the operation, and termination itself is not a badness proof.

The full v64 regression passed in **1493.138 internal seconds** and **1494.924 wall seconds**, including shared-group safety, missing-proof and uncertified rejection, mismatched descendants, and signal-race handling. Device redaction checked 6985 files. A production dry run identified 69 candidates without stopping any. The first real main-search pass stopped **71** duplicate GP processes, all of which exited; the first continuous pass stopped another **67**. The mid scheduler had no candidates. Earlier manual cleanups under the same proof requirements removed 155 processes. These are dynamic snapshots, not a fixed speedup ratio. Continuous tasks are `bash-q26i09p7` and `bash-kv0c9g41`. See `certificates/search_duplicate_watch_v1.json`, SHA-256 `161460705573706851d0f77e34a65cf9efa0537b1141cf1e66c685a4d32ce7c0`, Chinese reproduction section 8.533, and performance section 339. The ten-million classification remains incomplete.


### Cross-prefix duplicate cleanup and 30-second proof collection deployed

The former watchers only retired duplicates at or below the contiguous certified prefix, leaving already-certified integers beyond the first gap running unnecessarily. The updated watchers cover every integer in the certified intervals while preserving independent proof validation, solution checks, exact process-tree and output matching, and a second validation immediately before signaling. Unproved jobs are never stopped, and termination itself is not a badness proof. The standard v64 regression passed in **1363.152 internal seconds** and **1365.038 wall seconds**. The first apply stopped five main-search GP processes and one frontier group; the first continuous main-search pass stopped three more. The mid scheduler had none, and two frontier jobs without independent proofs were explicitly left running. See `certificates/disjoint_duplicate_watch_v2.json`, SHA-256 `11cba1d5feda0f13e18e4631e0837faed230b6212548c46b51cc8458314ab966`.

The primary raw-proof collector now polls every 30 seconds instead of 300. Its first preserved pass read 270 candidates, added **256 certifications**, deduplicated 14, and rejected none. A separate sweep of integers 8,000,000–8,099,999 in the mid tree accepted all 51 complete proofs. These changes improve evidence recovery and scheduling; they do not remove any required mathematical branch. See Chinese reproduction section 8.534 and performance section 340.


### v65 candidate: 317 new complete curve tables and a measured single-case gain

Newly completed exact-rank, saturation, and integral-enumeration certificates have been compiled into an isolated v65 candidate with **3,620 curve tables**, **317 more than v64**. Of the new tables, 279 are empty and 38 are nonempty. All 4,599 nonlegacy certificates passed validation, with zero rejection and no curve conflict; 118 legacy certificates lacking the full source linkage were not newly activated. Every old table is unchanged, non-table source is byte-identical, and an unknown curve still enters the original strict fallback.

Actual GP calls passed for all 3,620 known keys and three unknown keys. The first-1000 range, all 26 known noncube witnesses, and actual descent-class preflight also passed. The candidate solver SHA-256 is `74d333f341be18b823f25e43260004c2b7cd8f742d2d44b73194138f325c9d3d`; its manifest is `certificates/joint_descent_v65_solver.json`.

In a fresh sequential no-inversion comparison for `7108991`, v64 took **467.750 GP seconds**, while v65 took **29.416 GP seconds**. The single-case GP ratio is approximately **15.901210x**, with a **13.030801x** driver ratio. Both produced complete empty-solution proofs and added no duplicate certification. This is one integer with an already certified rank-two empty curve, not a whole-range throughput estimate or a research-cost ratio. Comparison SHA-256 is `8949e0dc0d136a52443685ea58780aacbae738d6e9292aefbf94ac3d71bc2f5a`.

**v65 is now deployed for the 24-worker frontier search.** After the full regression passed, the second standard handoff revalidated four complete in-flight proofs and quarantined eight unfinished integers; the old scheduler exited and its lock was released. All **16 fresh production proofs** passed independent acceptance and parallel field certification, adding **6 certifications** with **10 deduplications**, zero rejections, and no conflicts. The production manifest SHA-256 is `46d4006976c1848f7724810a33fd8707368e4af0715ab9979e7982609c746344`; acceptance SHA-256 is `3dcf070c95d4edd09b3c685eb6eaa32f1c878a00626311ca0b196af3df788210`. v64 is marked superseded.

At acceptance there were **7,274,445 certified integers**, a contiguous prefix through **7,122,288**, the same 23 noncube good integers and 26 witnesses, no conflicts, and `complete=false`. See Chinese theory section 216, reproduction sections 8.536–8.537, and performance section 340.

v65 subsequently completed 7122289 in **116.765 GP seconds**, approximately **178.375 seconds by the driver**, with no solutions. The proof SHA-256 is `6d02d7623aff9bc44564d7900cb384ef89c1b401d2104b2fcb3538ac0385fc5c`. This integer did not use a new curve table; completion came through the strict fallback, so it is not presented as a curve-table speedup. The joint contiguous prefix reached **7,132,288**, with **7,276,606 certified integers** at inspection, the same 26 witnesses, and no conflicts. See Chinese reproduction section 8.538; the ten-million classification remains incomplete.

The primary raw-proof collector now scans a 100,000-integer window every 30 seconds. Its first pass accepted all **729 candidates**, adding **703 certifications** with 26 duplicate revalidations and zero rejection. This makes completed proofs beyond the prefix available to duplicate cleanup sooner; it does not remove required mathematical branches or imply a fixed throughput ratio. The preserved first-pass report SHA-256 is `548065b2fb50e6a5e9cc07ca697cf2c312261a5c7b9b22dd6b0c5483bced567e`. See Chinese reproduction section 8.539 and performance section 341.

A continuous 60-second collector now also covers the mid-range tree. Its first five passes added **11, 5, 5, 6, and 10 certifications**, totaling **37** with zero rejection. The primary, GPU, and mid-range evidence collectors therefore operate in parallel. The preserved report is `work/mid_continuous_first_five_passes.json`, SHA-256 `bb47e63bcf4081c3cefb1fa8299d41116b27e2cf5711660cdeba77aeeb05bf33`; see Chinese reproduction section 8.540 and performance section 342.


### v66 deployed with eight class-certification workers, plus a direct-seed curve result

v66 now operates the 24-worker frontier search. The v65 solver and all 3,620 curve tables are unchanged: only class certification uses eight child workers instead of four, while unit certification remains at four. In the controlled class-certification benchmark, the serial, 4-worker, 8-worker, and 16-worker runs took **74.338, 25.144, 14.551, and 8.798 seconds**, respectively, each checking 629,708 primes and returning success. For the whole integer `7174527`, GP time decreased from **123.249 to 111.327 seconds**, and certification time decreased from **43.224 to 32.838 seconds**, with an independently validated complete proof. Local worker scaling is not a whole-range throughput estimate.

The standard preflight rechecked the first 1,000 integers, all 26 witnesses from the 23 noncube good integers, and actual descent classes. The full project regression passed with return code zero, taking **1,298.853 seconds internally and 1,301.855 seconds wall time**; its log SHA-256 is `7158498b6b0e7ea28c1d59b7503a20eec53828e414ae58d489a48806134172dc`. The controlled handoff revalidated two complete in-flight proofs and quarantined 14 unfinished integers without declaring them bad; its SHA-256 is `29d5590ba581cbceda7cb91554cb566b2941103f66c46b3fbe3f2121bba9d97a`. All **41 fresh production proofs** passed acceptance, adding one certification with 40 deduplications, zero rejections, and zero conflicts. Acceptance SHA-256 is `93f339fd41158465d799b024f67e86d810298fb97d838e49a6279f92e70dc178`. The production manifest SHA-256 is `9d4aa9b83b5884c583232e17a5d16d79ab394f5c7c624997fa422725fd48212d`; v65 is marked superseded. At production registration there were **7,346,064 certified integers**, a contiguous prefix through **7,198,630**, the same 23 noncube good integers and 26 witnesses, no conflicts, and `complete=false`.

A separate direct-seed example establishes exact rank one, trivial torsion, saturation index one, and a complete empty integral-point set for `$`K=155201476860387`$, thereby excluding both remaining classes for `7192623`. The derived solver completed the whole integer in **18.970 GP seconds**, compared with **127.009 GP seconds** under v65, a single-case ratio of approximately **6.695x**. Driver times were **45.034 and 165.429 seconds**, approximately **3.673x**. The integer was already certified elsewhere, so this is an independent cross-check rather than a new certification. The new table is experimental and is not part of the v66 production table. See Chinese theory section 217, performance section 343, and reproduction section 8.541. The ten-million classification remains incomplete, and no final good-integer list is claimed yet.


### A second direct-seed curve confirms the complete recovery chain

For `7202001`, both `$`\delta=5`$` classes share `$`K=62242582084801200`$. Initially PARI established exact rank one without a generator. Bounded point recovery, independent rank verification, saturation, and complete integral-point enumeration produced a complete empty integral-point set in approximately **4.768 seconds**, strictly excluding both classes. The curve certificate SHA-256 is `b9624cb6cb8a111c4e4351be49ebaf7e307fa8e5716b3f8cfb1ac3493aba73dc`.

The derived solver completed the whole integer in **11.363 GP seconds** and **29.048 seconds by the driver**, compared with **149.416 GP seconds** and **179.102 seconds** on the original path. The single-case GP ratio is approximately **13.148x**, with a **6.166x** driver ratio. The integer had already been certified elsewhere, so this is an independent cross-check with `newly_adopted=false`, not a duplicate certification. Derived solver and report SHA-256 values are `464e595fd0072744db5841e120f2899ac0010dc61fb038b1c49c23d5eac9608d` and `64f581e2e61de59f390d1d0fb86790dbf751c2ecda51b1272f047bf3347aa1c6`. This second independent example confirms the recovery chain, but the new table remains experimental and the ratio is not a whole-range throughput claim. See Chinese theory section 218, performance section 344, and reproduction section 8.542.


### A third direct-seed recovery closes two classes with complete nonempty tables

For `7205057`, the two remaining classes use `$`K=1123035312`$` and `$`K=10107317808`$`. The first curve has four certified integral points. Bounded recovery on the second established an independent exact-rank-one seed, trivial torsion, saturation index one, and the complete integral set `$`(19348, ±2689372)`$`. Every point on both curves fails the required coordinate divisibility, positivity, or cube condition on back-substitution. Thus both classes are strictly excluded using complete nonempty tables, not an assumed empty curve. The new curve certificate SHA-256 is `a4b31e6164ca8092c4cd682b843b4d675a76305306bb2721115c55dcb1d6e37f`.

The two-table derived solver completed the whole integer in **35.761 GP seconds** and **41.755 seconds by the driver**, compared with **263.030 GP seconds** for the original independent proof, a single-case GP ratio of approximately **7.355219x**. Both paths produced complete empty-solution proofs. The integer had already been certified, so this was an independent cross-check with one deduplication and no additional certification. Derived solver and whole-number report SHA-256 values are `e1d8f4b67aac16d57e55d01dfd5022847c109dd4d8db707b52da99df355b0dd5` and `d017346cef6fbbfe6da1076d444158b8ccf5398c454db5608caa9b700ff99f44`. This is not a whole-range throughput estimate, and the v66 production solver remains unchanged. See Chinese theory section 219, performance section 345, and reproduction section 8.543; the ten-million classification continues.


### A fourth direct-seed curve closes two classes at 7208319

Both remaining `$`\delta=4`$` classes for `7208319` share `$`K=623518353669132`$`. Bounded point recovery, independent rank verification, saturation, and complete enumeration took approximately **1.998 seconds** and established that this exact-rank-one curve has no integral points, strictly excluding both classes. The curve certificate SHA-256 is `66e1267bde286bf0862e8460d0bc2ef91f18e64648a4087bd1cfd1421149c802`. Since the original computation was still active, only the class source was frozen; a derived solver then reproved the whole integer from scratch rather than treating class-level evidence as a whole-number certificate.

The derived proof took **29.814 GP seconds** and **53.553 seconds by the driver**, compared with **452.434 GP seconds** on the original path, a single-case GP ratio of approximately **15.175220x**. Both paths produced complete empty-solution proofs. The original path entered the evidence first, so `newly_adopted=false`, with no additional certification and one deduplication. Derived solver and whole-number report SHA-256 values are `96bbe7b75a8a763d493e7ecb60ef25b1303af990e93347d761af178815f0c3ec` and `052f82912a8fec48bfe4d0e336a6a5ae2d3e1bb08252aa7d1dd923b9d0ff5454`. This is not a whole-range throughput claim, and v66 production remains unchanged. See Chinese theory section 220, performance section 346, and reproduction section 8.544.


### Main-search and GPU candidates reuse the same certified curve tables

The isolated main-search candidate expands the inherited 314 tables to **3,816**, with 4,802 certificate files verified and no rejection or curve conflict. Every lookup, the first 1,000 integers, all 26 witnesses, and the actual descent-class checks passed. The candidate SHA-256 is `d0542eca6ccfa307ace4947a8426b8c329bfc49368e2c968d3206a2f1b4833ff`; its preflight report SHA-256 is `ea76add28d2ac2416e4de9b964b06608b087f2e461a974248223c39e978790a0`. At `7208319`, the candidate activated the target empty table and completed an empty-solution proof in **189.821 GP seconds**. The original main-search baseline did not finish within 1,200 seconds, so no exact speed ratio or mathematical conclusion is drawn from that timeout. The bounded comparison SHA-256 is `f682fa1a2fcf42d23fd1e5fe8114bb9a32430bcecb9c0ce10a60bf3ed5988f2c`.

The isolated GPU fallback candidate expands 124 inherited tables to **3,823**, with 4,809 verified certificate files, no rejection or conflict, and all lookups and 26 witnesses verified. Its SHA-256 is `bfed2b25fe7c30347308501cfc32f28a7e361962510135b30a938fb8c9a7ba80`; the witness report SHA-256 is `6384c2fa5309f2e363267e685dbc02f460c608d55e2011dd3a5ff8d6439c56b0`. Different table counts reflect different freeze times, not the same version. Direct GP witness tests do not yet certify the production GPU worker path.

A second main-search example, `7210559`, activated its new table and finished in **194.218 GP seconds**, while the baseline timed out at 900 seconds; again, no exact ratio is claimed. The GPU candidate also completed `7208319` with both GPU survivor filtering and CPU auditing enabled, taking **200.815 GP seconds** and **294.007 seconds by the driver**, with the target empty table activated and no solutions. Its report SHA-256 is `8647f57c8b1effc0f5aab10481032284439b870484ce2e7d7630123a10d4ac42`. This validates the GPU library path but is not a production worker handoff. The main-search and GPU candidates have not been switched directly into production; the independent frontier v67 handoff is described next. See Chinese theory section 221, performance section 347, and reproduction sections 8.545–8.546.


### v67 enters production with 3,812 complete curve tables

v67 freezes **3,812 complete curve tables**, 192 more than v66. All 4,798 nonlegacy certificate files passed with no rejection or conflict, and every lookup, the first 1,000 integers, all 26 witnesses, and actual descent-class checks passed. The solver SHA-256 is `c36d5ad4e8d8ebb02de9f2e409655a6b450b377b1958ace61405023b525dc204`. The first full regression stopped because `curve_table_count` was incorrectly set to 3620; the correct value is the number added relative to the v63 base, `$3812-317=3495`$. After correction, the full project regression returned zero in **1,507.274 internal seconds and 1,510.187 wall seconds**. Its log SHA-256 is `936b93d30827e261f34b11fc1d6a344bf01229ff38e9400568af2888e8ddb349`. The initial failure and metadata correction are preserved rather than hidden or mislabeled as mathematical failures.

The controlled handoff took **104.114 seconds**, salvaged the complete proof for `7223357` with one new certification, quarantined 14 unfinished integers without declaring them bad, and rejected no candidate. Its SHA-256 is `dc47d597231c481f946285f79cfcaa04599782dfdc131ffb14cfa527d3492a1a`. Only the scheduler's default `SOLVER` path was changed to the v67 file; production now uses 24 workers, four unit-certification workers, and eight class-certification workers under task `bash-a28n3dfm`.

All **20 fresh v67 production proofs** passed independent acceptance, adding **7 certifications** with 13 deduplications, zero rejections, and no conflicts. Acceptance SHA-256 is `2a40cf4045cc3cfcec392f415d4484ce1c114f64204c196753b6e3303ec366c0`. At production registration there were **7,372,525 certified integers**, a contiguous prefix through **7,223,168**, the same 23 noncube good integers and 26 witnesses, and `complete=false`. The production manifest SHA-256 is `05cac2aa548b7683c0ab14dd3d727b0c13bf8adebaf3afcd16189a692ccb9d0d`; v66 is marked superseded. See Chinese theory section 222, performance section 348, and reproduction section 8.547.


### v68 joint regression and main-search handoff: restart pending acceptance

v68 retains the v67 frontier and upgrades the main search to the 3,816-table candidate. The joint full project regression passed in **1,379.925 internal seconds and 1,381.896 wall seconds**, with log SHA-256 `4653a3b913689d9a31cf430f094fae5e19a382ce5a42b1d47a72258d72833641`. The new main-search handoff tool passed two read-only dry runs and two isolated fake-GP tests, matching process trees and output descriptors rather than signaling an entire process group.

The main handoff salvaged 36 complete integers and added **20 certifications**, quarantining 508 temporary outputs for 218 unfinished integers. The mid handoff quarantined 16 outputs for eight unfinished integers, with zero rejections in both. Their SHA-256 values are `62e069378437c0dadaba77494142855d0d46893051ca476a667eab8b52ad8405` and `41f5e191c0798d1d62fddfd847805ce094a76d678edf70b3a86514bcaef43d2f`. Only after both old schedulers exited was `PRODUCTION_SCRIPT_FIX` changed; the scheduler SHA-256 is `3c92a434ed223381857750c85c66b10bfa4166ca3a82e417ffb9761c66ba6c0f`.

The main search resumed with 256 workers and the mid search with eight. The mid driver has explicitly loaded the candidate solver, while the main search is still recovering historical logs and has not entered the new solver phase. Thus the current status is **restarting and awaiting fresh-production acceptance**, with `production_accepted=false`; deployment validation is not declared complete. See Chinese theory section 223, performance section 349, and reproduction section 8.548.

The first fresh mid proof has passed the complete `--count 1` acceptance path with zero rejections and one deduplication. Its verification SHA-256 is `b5b817812fdbc0893b7824e012e26e1b77fb6bedc4ebc34f88f49eb93669160f`, but overall main-search acceptance remains incomplete.


### Real GPU worker integration passed; v69 regression continues

The 3,823-table GPU candidate is now present at the worker's actual `experiments` source path, with SHA-256 `bfed2b25fe7c30347308501cfc32f28a7e361962510135b30a938fb8c9a7ba80`. An isolated real worker returned `GPU_BATCH_COMPLETE`, with `certified_n=[7208319]`, `unresolved_n=[]`, and both GPU survivor filtering and CPU auditing enabled. The target empty table was activated, both classes were excluded, and the whole-number solution set was empty. GP time was **111.628 seconds**, with **112.702 seconds** recorded by the worker. The integration report SHA-256 is `6029aa9ca23cd151d0b604ccc63706792a4e4e288d813d914086da8a078b2e76`; no speed ratio is computed against the earlier direct-GP timing.

v69 includes the v67 frontier, v68 main search, and GPU candidate in the full project regression, with an added candidate-worker snapshot check. The candidate manifest SHA-256 is `a470797bc8395289ab6c12c792f8eb97fd1598af9a8a07596d6f44fa0993868b`, and all 69 references were verified. The v69 regression and handoff are described next.


### v69 regression passed; GPU candidates run pending first-batch acceptance

The v69 full project regression passed in **606.754 internal seconds and 607.750 wall seconds**, with log SHA-256 `e1f31629efee41a53bdc4a9c4c2cdeab4c345bc5ceb701496945fc4c7d61bb38`. The controlled GPU handoff took **15.780 seconds**: all eight old workers and eight active GP processes exited, and 16 unfinished temporary outputs were quarantined. No complete raw proof required salvage, and no candidate was rejected. The handoff SHA-256 is `6317444ced3b0a80086be6f1a1eea8969da2b4d4e0ed58aedc29c19cdec63b08`.

Eight new workers then resumed with the original configuration, explicitly using the 3,823-table candidate under task `bash-yrjguxja`; all eight PIDs passed argument verification. The production manifest SHA-256 is `0cf7681c63e7c25122afa71b2d615449de009853dac5bc4512244214b2a8b457`. The first batches are still running, so `production_accepted=false`; startup and regression success do not replace per-device fresh-proof acceptance. See Chinese theory section 225, performance section 351, and reproduction section 8.550.


### New certification at 9503999 and quarantine of an incomplete recovery output

For `9503999`, both curves have exact rank one, trivial torsion, saturation index one, and complete empty integral-point sets, strictly excluding both descent classes. The derived whole-number proof has `ne=13075,after=0,time=23002` and no solutions, creating **one new certification**, not a deduplication. The proof SHA-256 is `d6e9cc3f2bb8057c675039ad8e5586e02233b9f0223cfb40f59d1ecc76c330aa`; the whole-number report SHA-256 is `ecc4bac9350bfb55eb0bf3e6673b707f68cd2ace25ccc891c8c6dc4d36be2897`. The duplicate GPU process was stopped only after independent proof validation, and first-batch acceptance can verify such independent evidence.

The main-search recovery reported a single raw-evidence conflict because `7193921_fulldescent.txt` lacks the required `CHUNK_FINISHED`. The alternate full proof is valid, so only the incomplete output and its log were quarantined; no valid evidence was deleted. The quarantine report SHA-256 is `c1d5b5abc11acf6a7254004c6c6a09fab792eafc644285dad02ff7c37614eb12`, and the main search has resumed recovery. Recovery conflicts and new mathematical certifications are distinct evidence levels. See Chinese theory sections 226–227, performance section 352, and reproduction section 8.551.



### Two independent certifications and parallel main-search recovery

Independent v67 whole-number proofs with empty solution sets have certified `9626511` and `9380047`, taking **18.986 and 879.587 GP seconds**, respectively, and adding one certification each. Their proof SHA-256 values are `f40767a0b91bfafb42c4a019351882ef5285202c0d4458a7863c5155483ca5f5` and `595774416531e7df55707881f2c063d45fe21b139096c60d1cb79471c1ea4440`. The 1,200-second attempt for `9001407` remains in a heavy `$D=8$` Thue branch; it is unresolved, not bad, and a separate longer strict computation is running. The GPU first-batch observer now waits only for missing proofs referenced by each device's first report, without treating later partial batches as complete.

Main-search recovery no longer enumerates and sorts every raw path merely to test whether any log exists. Recovery and final collection now use at most 16 readers while preserving path order, conflicts, solution checks, and all solver mathematics. Real-GP smoke tests for fresh execution, full resume, and incremental resume all passed; the report SHA-256 is `41ae143ad9db18cac45f0c3e17273850ea19e103ac3c61dad109ff1f977a0d5d`. The revised scheduler SHA-256 is `b620d709e0be24a598d871e500ee8a74eb3c3eb06af504307d2e0ce22c518cf5`. The main search has restarted recovery with 256 workers and the v68 candidate, but fresh-production acceptance remains incomplete. See Chinese theory sections 228–229, performance sections 353–354, and reproduction sections 8.552–8.553.



### Two existing empty tables close 7227199 and extend the contiguous prefix

For `7227199`, the curves with `$K=699867$` and `$K=460497941358768$` already had complete empty integral-point certificates but were absent from the v67 table. An independent derived solver adds exactly these two empty tables, with no removed source lines; curves still lacking generators retain the strict fallback. Both tables were activated in the real run, which then completed the whole integer with no solutions in **8.421 GP seconds**, or about **22.050 seconds** including smoke tests, verification, and merging. It added one certification and extended the contiguous prefix from **7,227,198 to 7,231,463**.

The proof SHA-256 is `25c3967e53f25fbdd796b16c5fd4351c4ad9af89e17b16ba7a4036f5ca0c62d8`; the report SHA-256 is `6597ff17bb44f258c70736a98a4315f2103725258f06d82db3b61ee2100a66a6`. The tables alone were not treated as a whole-number proof, and the global production solver has not been changed by this targeted experiment. See Chinese theory section 230, performance section 355, and reproduction section 8.554.



### v68 main-production acceptance passed; contiguous prefix exceeds 7.24 million

The optimized main search completed historical recovery and is running v68 with 256 workers. All 16 fresh first-batch proofs passed with zero rejections or conflicts; they were deduplicated rather than counted as 16 new certifications. The acceptance SHA-256 is `5984cc4ddb7cb355157a114c88a01bdef656125946358b2bfb6e1e5b2f18a615`. Together with the earlier fresh mid-search proof, v68 now records `production_accepted=true`; v69 remains `false` pending GPU first-batch acceptance.

The main search's complete `fullreduced` proof also closed `7231464` with an empty solution set. Its SHA-256 is `d6d8a4a6c5e1d51044fb6c0d14ffc36107f25306cb9cf74454dd059eff3777d0`. A duplicate direct computation was stopped only after this independent proof was verified, with the contiguous prefix then at **7,242,501**. An optional mid-search batch reacceptance was rejected because the running process and current scheduler have different source hashes; no hash was falsified, and the earlier valid mid acceptance is unaffected. See Chinese theory section 231, performance section 356, and reproduction section 8.555.



### Full project regression passed for parallel recovery

A fresh full `make smoke` run using the v69 manifest passed the v67 frontier, v68 main solver, v69 GPU-worker snapshot, and all existing mathematical and evidence checks. It took **1,018.822 internal seconds and 1,021.467 wall seconds**. The log SHA-256 is `623d41bb8d1274549adfef948dff0acb1d666ecd7619c1d37564b903680a24c4`; the result SHA-256 is `df032f72bf69b50eb4b192d8ebc233bec1ae446a622c434036bcc3e09a47e196`. Concurrent production load differed from the earlier regression, so no timing ratio is claimed. See Chinese theory section 232, performance section 357, and reproduction section 8.556.



### v70 candidate recovers 142 complete curve tables

A systematic coverage audit found 158 curves absent from v67. Sixteen are legacy generic certificates not directly activated, so the actual increase is **142 tables**, giving v70 **3,954 tables** in total. All 4,940 nonlegacy certificate files passed with zero rejections or conflicts; every old v67 key and value is preserved, and non-table source code is unchanged. The candidate SHA-256 is `84e02c962e43d192e9a0d58c8f2970f0e1cf4501f1de8f6d499db34810c0909c`.

Real-GP lookups for all known and unknown keys, the first 1,000 integers, all 26 witnesses, and actual descent-class preflight checks passed in about **57.579 seconds** for preflight. The initial candidate manifest SHA-256 is `e0f1a956a26ced454ec28b80b8e781e2d0190912b95d314c5dca7375367bedf4`. The unified v70 also completed `7227199` directly with both empty tables activated and no solutions, taking **15.738 GP seconds** without replacing the existing proof or counting a new certification. Its report SHA-256 is `7773168bc54062b865d91a37cf6d744db4eb0b229ea6a7e41d3d2165e80dfe67`. Joint full regression for the v70 frontier, v68 main solver, and v69 GPU worker is running; production has not been switched. See Chinese theory section 234, performance section 359, and reproduction section 8.558.



### 9001407 certified; all eight v69 first-batch reports accepted

The extended strict computation for `9001407` completed with an empty solution set in **2,055.618 GP seconds**, adding one certification. Its proof SHA-256 is `588a2d613ff2ae7af1e600035c20d2eaaee2d7167d627a633fed1a8001498c0a`; earlier timeouts and negative local-sieve probes were never treated as badness proofs.

The eight first GPU reports comprise four complete and four partial batches. Acceptance verified 36 per-integer proofs, including four independent proofs, with zero rejections or conflicts, zero new certifications, and 36 deduplications. The acceptance SHA-256 is `9c8c9d634ba42ee5f35ba829c7cc477faa913f15b383c9c969346493df2bcb6b`. v69 now records main, mid, and GPU production acceptance with overall `production_accepted=true`. Eight workers have resumed under task `bash-xkdaeami`, preserving coverage of historical unresolved integers. See Chinese theory section 235, performance section 360, and reproduction section 8.559.



### v70 joint regression passed; controlled handoff is still validating

The v70 joint full regression passed in **1,567.561 internal seconds and 1,570.934 wall seconds**, with log SHA-256 `88d6681ab013e74d33e7c889e3cae450d40079d1dba09ed89e6d6cd96227be28`. A read-only dry run verified the old and new solvers and active integers. The actual frozen handoff is still salvaging and validating evidence; the production entry point and production-acceptance status have not been changed. The eight-device GPU restart verification SHA-256 is `ba047be71aa17b6aedd106f131f1ac91da6b179824e6db851ac058cb2715fab5`. See Chinese theory section 236, performance section 361, and reproduction section 8.560.



### v70 handoff completed and 24-worker production started

The v70 salvage adopted six active integers and quarantined 34 outputs for 17 unfinished integers. It added 18 certifications, revalidated 14,198 duplicates, and rejected no candidate, taking about **762.458 seconds**. The salvage SHA-256 is `6c31e2b346cdb045101ba2e7650016ffb3a151648ceb7dedc60e196a1dab1836`. The old scheduler exited in a controlled way and its locks were verified free; no other lock holder was killed and no lock file was deleted.

Task `bash-o0uwv0qa`, PID 203240, is running the 3,954-table v70 solver, with duplicate watcher `bash-ll7potm8`. The frozen first batch contains 41 fresh complete results, all accepted with 10 new certifications, 31 deduplications, and zero rejections. The acceptance SHA-256 is `ce489ee22740bf7705acba16b504031a2f90254eb624e34853772f11cfd82650`, and v70 now records `production_changed=true` and `production_accepted=true`. See Chinese theory section 237, performance section 362, and reproduction section 8.561.



### v71 main and GPU candidates reach 3,954-table frontier plus 3,986-table backends

The v71 candidate retains the accepted v70 frontier while expanding both the main-search and GPU candidates to **3,986 tables**, adding 170 and 163 tables relative to current production. All 4,972 nonlegacy certificate files passed with zero rejections or conflicts. Old tables and non-table source code are unchanged, and lookup, main preflight, and all 26 GPU witnesses passed.

A real isolated GPU worker activated the target empty table at `7208319` and completed the whole integer with no solutions in **199.079 GP seconds**, or **205.513 seconds** by the worker. The integration SHA-256 is `f2eda5fdfdf1852b0f2d4421e4c731992443d786765ce8093b07a22093572ca8`. Joint full regression is running; production has not been switched. See Chinese theory section 238, performance section 363, and reproduction section 8.562.



### A modulus-27 obstruction closes 7248277 in 11.620 GP seconds

For `7248277`, the `$`\delta=7$` class has 27 curve residue pairs modulo 27 but no quadratic-residue survivors for `$`qh`$`, giving a rigorous local exclusion. A derived solver adds only modulus 27, after which the whole-number run reports `unresolved=[]` and an empty solution set in **11.620 GP seconds**. The independent proof SHA-256 is `46c73f0e2a5185756c585a1b47d4c46bca71ea535cd6087495193ab83c1b0f4f`; another proof was certified first, so the merge is a deduplication, not a new certification.

The class certificate SHA-256 is `839627998e588c1da2eb3cc13605b584c1b800f7b3dbed05a83bb998a6da685e`, and the whole-number report SHA-256 is `fd2426d321e11e6bed6f70c28008423b8475c253e6d557ce39d658f4b9c3fa5f`. Powers of two require a separate 2-adic derivation and are not included in this claim. A byte-identical `src` copy is undergoing full preflight. See Chinese theory section 240, performance section 364, and reproduction section 8.564.



### v71 regression passed; v72 modulus-27 combination starts validation

The modulus-27 solver passed full preflight in about **53.257 seconds**, including the first 1,000 integers, all 26 witnesses, and actual descent checks. The v71 joint regression passed in **1,405.701 internal seconds and 1,408.231 wall seconds**, with log SHA-256 `3af92b37e800b8e8883f5b55aca305ad2cd4fe436a4662496cd0f98d0adb820d`.

To avoid consecutive production handoffs, v71 was not deployed. v72 adds modulus 27 only to the frontier, which has the appropriate joint-local filter interface; the main and GPU solvers retain their verified 3,986 tables and strict fallbacks. Joint full regression is running. The initial v72 manifest SHA-256 is `1831d626adb0661ebd3f48e7a8d252f0484fb6fb904853f28bd3a2146a900046`, and current production is unchanged. See Chinese theory section 241, performance section 365, and reproduction section 8.565.



### Modulus-27 exclusion generalizes to 63 residue classes

For fixed `$`\delta=7$` and `$`m=1$`, the modulus-27 filter depends only on `$`n\bmod9261$`, where `$`9261=27\times343$`. Among 81 residue classes for which `$`h`$` is integral, **63 have zero survivors**. The class containing `7248277`, namely 6175, is included. Real-GP crosschecks of multiple zero and nonzero residue classes all agree; the sample report SHA-256 is `3d9f27ad0613cec55a876a2b814353573a654fd130e46732d158aec955bb5832`. A complete GP verification of all 81 eligible classes also agrees exactly, with report SHA-256 `8d7f6c33065ac3c48ee9897e46ae874a17321dfcf66ff81a245f58b16c991829`.

The period must account for divisibility and the quotient by 343, not just `$`n\bmod27$`. The second parameter `$`m`$` is the cubic factor, not the original integer. This is a descent-class exclusion rule, not a whole-integer classification. See Chinese theory section 242 and reproduction section 8.566.



### The 63 modulus-27 zero classes reduce to five patterns

The 24 nontrivial zero classes split into four constant patterns, `$`qh=18,12,21,3`$`, with six residue classes each; the remaining 39 classes have no curve residue pairs. None of those four values is a quadratic residue modulo 27, so there are rigorously no survivors. For `7248277`, every `$`qh`$` is 18, showing why modulus 9 misses this 3-adic information while modulus 27 captures it.

The pattern report SHA-256 is `2784e372a8e0d0f160091688f1363b51d8f5ad7f125f72578c128f923e41c16a`; the decomposition SHA-256 is `dfc6edbb113209a0371f5ba7f378c189f627a14a76a239b7e325cd39fa467712`. These remain descent-class filters, not whole-integer classifications. See Chinese theory section 243 and reproduction section 8.567.



### Existing complete proofs close more prefix gaps without recomputation

The integers `7257167`, `7258567`, and `7258621` already had complete empty-solution proofs. They were rechecked individually and merged through the same evidence rules, producing deduplications rather than new certifications. The report SHA-256 values are `ab27123b55b61d47f0a53c5a54927ee17927c010ec1165ce7f1e56a3f1f109ce` and `c36ef5de538a0a5e64a53dba48082ff0d7566ef55f1d18f805af56a058fd17f0`. At the latest report there are **7,409,252 certified integers**, a contiguous prefix through **7,259,812**, and no conflicts. See Chinese theory section 244, performance section 367, and reproduction section 8.568.



### v72 audit mismatch fixed; 3,954-table candidate restored and rerun

The first v72 regression failed because its bulk audit still referenced v70, not because of a mathematical counterexample. A subsequent rebuild introduced 4,003 tables and was rejected by the byte comparison. The preflighted 3,954-table solver was restored and its audit corrected. The final audit SHA-256 is `7bdde2cb7f4dfab158bab694d36663c9579a0ecdba71a76d2fd753917b94bc59`, and the full lookup report SHA-256 is `2a613c08f16f77ce3d2824c006e25e5e59d97c86de0359cb4863830bddb24e13`.

The corrected manifest SHA-256 is `93ecd2e1de4f0ab3245ef7e36809e504d817757bfa8eb961ce090709a86d5622`. Joint regression has restarted with separate `retry1` evidence paths; the initial failure and rejected rebuild remain preserved, and no handoff has occurred. See Chinese theory section 245, performance section 368, and reproduction section 8.569.



### v72 regression retry: certificate-specific pair counts replace a hardcoded 9

The second v72 regression failed because the test harness required nine curve pairs even though modulus 27 has 27. Independent enumeration and real GP both confirm 27 pairs with zero survivors. The assertion now reads the count from each certificate, so both the old modulus-9 and new modulus-27 cases pass. The regression script SHA-256 is `716a811905b2c8244cf65f69ba5ec716ab2f9c1fb75adb3c50b8a5ca2a1f6889`, and the verification report SHA-256 is `d441fd3ab5cb75b3a2dd2124dab7a61573fd8ee87aa4beb9beb2c6a212a92422`.

The current manifest SHA-256 is `06b6ea396da1f3228fc88314a8cecb66cee17f7523852f4435a1c3a5f35cb492`. A second full regression retry is running, with no production handoff yet. See Chinese theory section 248, performance section 370, and reproduction section 8.571.




### v72 regression and the first 23 fresh frontier proofs pass

The second v72 full regression passed with exit code 0, taking **1378.116 seconds internally** and **1380.420 seconds wall-clock**. The log SHA-256 is `49407cdeadbe53a4bac95c7240fa717f588dfbd194f0315ea298105ba02aec50`. The previously unresolved integer `7263391` now has a complete empty-solution proof from full Thue enumeration, with proof SHA-256 `228996e0fabd4e2d1d5873125ab8a2075f5993a18f42ad03f2c2aa40a4ed05aa`. Neither a failed local sieve nor a timeout was used to call it bad.

Controlled handoffs have completed and the frontier, main, middle-range, and GPU workers have resumed on the new candidates. All first **23 fresh complete frontier proofs** passed individual verification: 16 new certifications and 7 deduplicated proofs, with no rejection or conflict. At that acceptance snapshot, **7,423,232 integers were certified**, the contiguous prefix was **7,271,552**, and the verification SHA-256 was `18d3633769f83740d8f1248d200dbc41b90660277b5297cd7c5dab3c5b05b4c5`. The other three components still await their own fresh-proof acceptance. The ten-million classification is not complete. See Chinese theory section 251, performance section 371, and reproduction section 8.574.




### Indexed recovery removes the main-search startup bottleneck

A full restart had to inspect **3,837,032 old logs**. After confirming a conflict-free checkpoint with no missing indexed sources, the scheduler was frozen with no active GP and restarted through the existing `--resume-index-only` path. It immediately resumed 256 workers and produced 299 local complete results in about **101.3 seconds**. Final full log collection remains required; the index is not a new proof.

The first **16 fresh complete proofs** passed acceptance with zero new certifications, 16 deduplicated candidates, and no rejection. The verification SHA-256 is `3db3b985417f1a8198cfdf1685acbda5ec52980417c4d41aa98ddce33ec57629`. Frontier and main-search production are now accepted; the middle range and GPU still require their own fresh-batch checks. See Chinese theory section 252, performance section 372, and reproduction section 8.575.




### GPU accepts 57 proofs; the larger-stack candidate enters full regression

An independent v72 proof certified `9504431` with an empty solution set in about **1275.201 seconds**. The eight GPU partitions then passed acceptance of **57 per-integer proofs**: seven complete batches, one partial batch, and one independent proof. One certification was new and 56 were deduplicated, with no rejection. The verification SHA-256 is `d73200b3130c46a7767d6c4f42d50a811f85663d6b134f9381b317efd7b52972`; GPU production has resumed.

The larger-stack candidate certified `8002751` with an empty solution set in about **394.347 seconds**. Only the GP stack limit changes; all 3,986 table entries and the remaining mathematical code are unchanged. Known witnesses and every table lookup passed. The v73 full project regression is running, and neither the main nor middle-range production solver has been switched. See Chinese theory section 253, performance section 373, and reproduction section 8.576.




### SPLITLIM is a major bottleneck in the middle-range retries

Controlled tests show that `8013633` finishes in about one second with the original 1GB solver and `SPLITLIM=10000`. With the default value 1000, both 16-way and 32-way splitting exceeded 120 seconds. The smaller CRT modulus set leaves a difficult Thue candidate, while 10000 filters all 166 norm elements in this example.

The real main scheduler, with `SPLITLIM=10000`, certified the integer in **0.8 seconds** and printed `RANGE_CERTIFIED`. Thus the earlier larger-stack single-case gain cannot be attributed solely to the stack. v73 remains the stack-variable baseline; v74 adds the explicit CRT environment and awaits full regression. Production has not switched. See Chinese theory section 254, performance section 374, and reproduction section 8.577.




### v73 baseline passes; v74 keeps only the SPLITLIM correction

The v73 larger-stack candidate passed full regression in **1471.267 seconds internally** and **1473.729 seconds wall-clock**. However, the original 1GB solver also certified `8002751` in about **376.128 seconds**, so this case does not require a larger stack and v73 is not being deployed on that basis.

v74 keeps the current 3,986-table solver unchanged and only sets `SPLITLIM=10000` explicitly. Its full project regression is running. Read-only handoff checks for main and middle-range production passed, but production has not switched; the GPU remains on the accepted v72 version. See Chinese theory section 255, performance section 375, and reproduction section 8.578.




### Empty-solution proofs completed for 8005423 and 8013633

For `8005423`, bounded curve recovery established exact rank one but not enough generators, so it could not exclude the descent class. Continuing with complete Thue enumeration produced an empty-solution proof in about **1652.465 seconds**, with proof SHA-256 `04319946a0c2c820095cae58504781ef643de8f0d55f933109b12d1ecea9125f`. The same batch also completed `8013633`; the report SHA-256 is `4b93d415edc366ade8f6e4ea2cb096f6eefa884fc03e1b3a35dbd007b2b3a4e5`.

No new non-cube good integer was found, and these cases do not imply that every hard integer is fast. The minimal v74 `SPLITLIM=10000` candidate remains in full regression, with no production switch yet. See Chinese theory section 256, performance section 376, and reproduction section 8.579.




### The K62208 curve table excludes a class, not yet the whole integer

The rank-one generator `[52,280]` for `K=62208` has been saturated, and the complete integral-point set is only `$`(52,-280),(52,280)`$`. The target descent class requires `$`24\mid X`$`, but 52 is not divisible by 24, so the class is rigorously excluded. The derived solver reports all 36 `$`\delta=12$` classes with `unresolved=[]`; the certificate SHA-256 is `0c7bab2347d2f8e3adc666216c9c61de805733310bc379c846dc389458950d9c`.

This is a class-level proof only. A large Thue enumeration for `7276608` is still running, so the integer is not yet certified. The minimal v74 `SPLITLIM` candidate is also still in full regression, and production has not switched. See Chinese theory section 257, performance section 377, and reproduction section 8.580.




### v74 SPLITLIM correction is deployed and accepted in production

The v74 full regression passed in **1723.411 seconds internally** and **1726.916 seconds wall-clock**. The main solver and shared proof code are unchanged; production now explicitly sets `SPLITLIM=10000`.

The main handoff salvaged **100 complete in-flight proofs**. Sixteen fresh main-search results and one fresh middle-range result then passed individual acceptance, with no rejection or conflict. Their verification SHA-256 values are `ae35ad6ef24edceec40d996665b50386a9d159742424150eed69ad057207440b` and `3a352c37f42e44c120916ff55b78ecc675275ededf08871ba593503258ef2f24`. Frontier and GPU production continue on the accepted sources.

The accepted v74 manifest SHA-256 is `72a6fff4f271b97d9ce60e1b31e98b8e6d3aa8283b96e89ec4422a560ce0b93d`. A 16-integer experiment also showed that not every difficult case is instantaneous, so single-case gains cannot be extrapolated to the whole range. The complete proof for `7276608` is still running. See Chinese theory section 258, performance section 378, and reproduction section 8.581.




### First proof attempt timed out; the 4132-table candidate passes lookup checks

The first derived-solver attempt for `7276608` reached 3600 seconds without a complete proof or numerical error. This is not a badness certificate; an extended strict computation has started. The intermediate Thue solution was also checked against the original gcd and square conditions and does not provide a new good-integer witness.

The standard bulk build produced **4132 verified curve tables**, including `K=62208`, with 5118 certificates and no rejection or conflict. After restoring modulus 27, all 4132 known keys and three unknown keys passed real-GP lookup checks. The report SHA-256 is `c4a663ff3fe6ce553b1140d843070665beb10f5f1f6ac7908ad9143d7dccd4f4`. This is only a table-level candidate: no full regression or production handoff has occurred, and v74 production is unchanged. See Chinese theory section 259, performance section 379, and reproduction section 8.583.




### v75 enters full regression with 178 additional curve tables

The **4132 complete curve tables**, including `K=62208`, have passed real-GP lookup checks. The v75 full project regression is now running as task `bash-d2qpi5ya`. Main, middle-range, and GPU production remain on the accepted v74 configuration; no production handoff has occurred.

The first 3600-second attempt for `7276608` ended only in a timeout, and an extended strict computation is running. Table lookup checks, descent-class exclusions, and whole-integer proofs are distinct levels of evidence; none implies completion of the ten-million classification. See Chinese theory section 260, performance section 380, and reproduction section 8.584.




### 7277400 receives a complete empty-solution proof

Independent v75 computation completed an empty-solution proof for `7277400` in about **3.085 seconds of GP time**. An optional `$`\delta=38`$` descent class triggered the driver's conservative unresolved status, but subsequent full Thue enumeration covered the original equation. The standard `retry_actions()` parser confirmed one valid whole-integer action, and adoption plus atomic merging added **one new certification** with no rejection or conflict.

The proof SHA-256 is `a9efb52829b8e3ed5634fc7948c9f2102f29296d54e19175ff9ddd6dd0d846e1`; the merge report SHA-256 is `915c1c8144b3d7e27837e2b876ed059d297fa1f65e3c120ade8942019226a691`. No newly added curve key was used, so this gain is not evidence for the new tables. The contiguous prefix remains blocked by `7276608`. See Chinese theory section 261, performance section 381, and reproduction section 8.585.




### v75 preflight metadata fixed; full regression retry starts

The first v75 regression failed because its preflight report still referenced the v72 solver hash, not because of a mathematical counterexample. No production handoff occurred. The failure log SHA-256 is `652e0e12815f78d810f14db06453bbad2f335b0964cdce448a2ea57598833e93`.

A fresh preflight of the actual 4132-table solver passed the first 1000 integers, all 26 witness rows, and actual descent-solution checks in about **49.406 seconds**. The preflight report SHA-256 is `f2898c22fefc7aa4593ed4089813f9b3c68d7da1a318c55597216a19d8606760`, and the witness report SHA-256 is `420a9b2b95d675eb1d732899cc20cc28e92741ee71cb6060ac3fe39ce750ed2f`. Full regression has restarted as `bash-3swebxzs`; production is unchanged. See Chinese theory section 262, performance section 382, and reproduction section 8.586.




### v75 is deployed: 99 frontier proofs and a dedicated mid-range proof

The v75 full regression passed in **1278.583 seconds internally** and **1280.556 seconds wall-clock**. All first **99 fresh frontier proofs** passed acceptance: **29 new certifications**, 70 deduplicated candidates, and no rejection. The verification SHA-256 is `6bc6933d8600095d50f3604d1f35cb63d2d5d261b421b26f3d1874d26ef9b6d6`.

`MAIN_SOLVER_OVERRIDE` is applied only when explicitly set, so the main search keeps its v74 configuration. A real override run certified `8013633` in **0.8 seconds**. The middle range then resumed 16 workers with 4132 tables and parallel certification; `8029631` received an empty-solution proof and one new certification, with verification SHA-256 `1837d691d3961206924ad5dc47a4d7a2bc4104e89a881103ff63d7cdaa3a4420`.

The accepted v75 manifest SHA-256 is `888b1305acd5ddd97f29fc321480a1b60c6694946284df8e3611e5f400152eaa`. All production components are accepted, but the extended computation for `7276608` is still running and the ten-million task is not complete. See Chinese theory section 263, performance section 383, and reproduction section 8.587.




### A second batch of 16 middle-range proofs passes acceptance

All **16 fresh complete proofs** in the second middle-range batch have valid whole-integer completion actions and empty solution sets, with no rejection or conflict. The automatic collector had already incorporated these integers, so the formal merge recorded zero new certifications and 16 deduplicated candidates rather than counting them twice. The acceptance snapshot had **7,436,673 certified integers**, a contiguous prefix of **7,276,607**, and the same **23 non-cube good integers with 26 witness rows**. It is not a final range certificate.

For these 16 completed cases, internal GP solution times ranged from **26.487 to 65.604 seconds**, with median **38.1945 seconds**. This demonstrates continuing output from 16 middle-range workers, not a global throughput or a measured speedup over v74. The verification SHA-256 is `4957980ed734403ec389b33668e880732122940b57040501f6cc5b7b63d5df59`; the updated v75 manifest SHA-256 is `dd5227434c4ff12dfb5a6381ee7c88228b7ae57793700b446fd388fc907f2e0b`. The extended proof for `7276608` remains unresolved, and the ten-million classification continues. See Chinese theory section 264, performance section 384, and reproduction section 8.588.




### The linear-coprimality shortcut is rejected and 7276608 retracted

A proposed shortcut overlooked division by `$`m`$` in the original coordinate recovery. The known good witness `$`288,273,2856`$` has `$`p=48,z=14,m=2`$`: the factor 2 disappears in `$`z/m`$`, leaving `$`\gcd(48,7)=1`$`. This directly refutes the proposed rule. The v76 preflight failed on known witnesses, and the candidate was never deployed.

The invalid source has been quarantined and the append-only evidence chain now records `RETRACTED 7276608`. The contiguous prefix is restored to **7,276,607**; this integer is unresolved, neither proved good nor bad. The retraction report SHA-256 is `722bf17c79e0405964f5d3ac3506bb604f0884a25972af07acac959ff32b152a`, and the revoked certificate SHA-256 is `448115155bc0bf4b7d430e302359c2e4b03799b60a390793956823cc14da683a`. The **23 non-cube good integers and 26 witness rows** are unchanged; historical proofs that never used this shortcut are unaffected.

A corrected sufficient condition is `$`g\nmid m`$`, ensuring that a prime factor survives division by `$`m`$`. If `$`g\mid m`$`, full Thue enumeration is mandatory. For `7276608`, `$`g=4`$` divides `$`m=12`$`, so the shortcut does not apply. Any revised candidate must pass all known witnesses and the full regression independently. See Chinese theory section 265, performance section 385, and reproduction section 8.589.




### The m-safe revision passes preflight but cannot settle 7276608

The revised candidate explicitly requires `$`g\nmid m`$`. A separate computation for `288` preserved its valid witness `$`k=273,y=2856`$`. The full preflight passed the first 1000 integers, all 26 witness rows for 23 non-cube good integers, and the actual descent checks in **64.441 seconds**. Its SHA-256 is `b88e8b170bb44e71d8003f37f7dd669b054edc918f9d28c34f10e9c70fb2188d`. Seven safe exclusions occurred below 1000 and three in the full good-integer regression, while every legitimate witness was preserved.

All 4132 known table keys and three unknown keys passed lookup checks. The candidate manifest SHA-256 is `d54794ad2616ff7cdc4ebe4c56b2e981f860ccfb24af33945bcabd8bf0bf942d`. Full regression is still running and production has not switched. For `7276608`, `$`g=4`$` divides `$`m=12`$`, so the rule cannot settle that integer; finite 2-adic probes through modulus 2048 also leave necessary residue classes. See Chinese theory section 266, performance section 386, and reproduction section 8.590.




### v76 passes full regression and resumes 24 frontier workers

The m-safe candidate passed the full project regression with exit code 0 in **1901.905 seconds internally** and **1904.604 seconds wall-clock**. The controlled frontier handoff incorporated **7 complete in-flight proofs** and quarantined **17 unfinished integers**; unfinished outputs were not used as badness certificates. The handoff SHA-256 is `418e8fd8b0d088d3a9e9f6218954be9ee8b661534166c6d36b928a1db0d13cc5`.

The frozen old scheduler exited after `SIGTERM` and `SIGCONT`, releasing the startup locks. Production is now running 24 v76 workers as task `bash-l3mpvl76`, PID 1788503, with solver SHA-256 `9ca04523703e947098d1d0c39e33c9ebb3ce7f1d0b3b584f889799575cefdcbb`. Main, middle-range, and GPU configurations are unchanged. Fresh production proofs are still being accepted, local timing results are mixed, and no uniform speedup is claimed. `7276608` remains unresolved and the ten-million task is not complete. See Chinese theory section 267, performance section 388, and reproduction section 8.592.




### v76 completes production acceptance with 285 fresh proofs

All **285 fresh complete proofs** in the first v76 production batch passed action, witness, log, and parallel-certification checks. The atomic merge added **25 new certifications** and deduplicated **260 candidates**, with no rejection or conflict. The verification SHA-256 is `f0ea1e7088d679059447c833eeb9e1f20779dbca605b75dce46946bbe1478081`; the accepted manifest SHA-256 is `01778781389591def128367c691ac81e1e962b9cc584709eea5d1caaed5b102d`.

The acceptance snapshot contains **7,442,981 certified integers**, with the same **23 non-cube good integers and 26 witness rows**. The v76 frontier continues with 24 workers; main, middle-range, and GPU configurations are unchanged. Local GP timings do not support a uniform speedup claim. `7276608` is still unresolved, the contiguous prefix is **7,276,607**, and the ten-million task continues. See Chinese theory section 268, performance section 389, and reproduction section 8.593.




### Multi-representative candidate shows no incremental benefit

The multi-representative candidate passed preflight but had the same exclusion counts as v76. In a 24-integer production sample, 15 outputs had valid complete actions and 9 timed out without certificates, with no witness mismatch and **zero additional exclusions relative to v76**. No full regression or production handoff will be started; v76 remains in production. The evaluation SHA-256 is `6e370bc73cba2536ce505edd8fff4afe1e7267e18597365bc6147161d20c98c2`. See Chinese theory section 269, performance section 390, and reproduction section 8.594.




### The modulus-3 probe is refuted; 7280064 remains unresolved

Every residue is cubic modulo 3, so `$`D\equiv2\pmod3`$` does not exclude an original solution. Although the modulus-3 candidate passed known-witness preflight, the actual computation for `7280064` remained unresolved after 300 seconds. It was not adopted and no production handoff occurred. The negative-result SHA-256 is `315606a68978aaaa75a185f698ba401617bde77c81a919e348bb21ca7c195e0b`. See Chinese theory section 270, performance section 391, and reproduction section 8.595.




### The third batch of 16 middle-range proofs passes

All 16 fresh middle-range proofs passed with no rejection or conflict. Automatic collection had already incorporated these integers, so formal acceptance recorded zero new certifications and 16 deduplicated candidates. The verification SHA-256 is `1a531111dd5267910b51f37e7503e8a00aa187d67c569144e305b17a16f7ebb3`. GP times range from 0.196 to 125.280 seconds with median 1.660 seconds; neither the deduplicated count nor the median is a global throughput estimate. The snapshot has 7,445,445 certified integers, contiguous prefix 7,276,607, and the same 23 non-cube good integers with 26 witness rows. See Chinese theory section 271, performance section 392, and reproduction section 8.596.




### 2666 more proofs accepted; deferred cases classified

All **2666 fresh complete proofs** in the second v76 batch passed with no rejection or conflict. Automatic collection had already incorporated them, so the merge recorded zero new certifications and 2666 deduplicated candidates. The verification SHA-256 is `e9ecaa28a0fd3890431093891b22e5f1e55053f5dfb7d8619fafc7f7413cc364`.

Nine deferred cases consist of eight pure timeouts and one `$`e_PREC`$` error for `7285249`; none is a badness certificate. The audit SHA-256 is `007c4da83357408c9d147487ed507375a0ffa77b795da118e77661c6abfb270f`. An independent 512-digit precision recovery is running for `7285249`, while other cases are not blindly repeated. The contiguous prefix remains 7,276,607, with 23 non-cube good integers and 26 witness rows. See Chinese theory section 272, performance section 393, and reproduction section 8.597.




### 7285249 is certified bad after 512-digit recovery

The 512-digit recovery produced a complete empty-solution proof for `7285249` in **152.819 seconds of GP time** and about **163.037 seconds of driver time**. The atomic merge added **one new certification** with no rejection or conflict. The proof SHA-256 is `5a509d5d61f8e57e4ff9cf9aad8565dcff7c38142aa4480cfe45da9d7011e35b`; the merge report SHA-256 is `3de513d25f16e27edf65c5da2f22f345df0a36f7cfbac8feb695e1e438ad4e2a`. The snapshot has 7,447,121 certified integers and the same 23 non-cube good integers with 26 witness rows; the contiguous prefix remains blocked by `7276608`. See Chinese theory section 273, performance section 394, and reproduction section 8.598.




### Reduced solver clears all eight pure timeouts; prefix 7293185

All eight pure-timeout integers satisfy the cubic-factor condition. Using the project's already accepted reduced solver, `7276608`, `7280064`, and `7281468` received complete empty-solution proofs in about **3.576, 25.132, and 4.736 seconds** respectively. The other five completed in **2.085–6.556 seconds**. The three merges added 2, 1, and 5 certifications, advancing the contiguous prefix through **7,281,467 and 7,286,749 to 7,293,185**.

These results do not use the retracted coprimality shortcut. They use the existing `thue_crt_reduced_cuberoot.gp`, SHA-256 `0b65232da2199fe5b174d8fcc0d32f9975aa967f50529a2a6ea912644c224506`. Together with the precision recovery for `7285249`, all nine initially deferred integers are now resolved, while the same **23 non-cube good integers and 26 witness rows** remain. See Chinese theory section 274, performance section 395, and reproduction section 8.599.




### Two more deferred cases resolved; prefix 7295499

The reduced solver completed empty-solution proofs for `7293186` in about **17.878 seconds** and `7293672` in about **2.561 seconds**, adding one certification each. The contiguous prefix advanced through **7,293,671 to 7,295,499**, with no rejection or conflict and the same 23 non-cube good integers and 26 witness rows.

Ten deferred integers have now been resolved by the reduced path. The latest audit has no uncertified deferred integers, but this is only a snapshot; future difficult cases still require complete proofs. See Chinese theory section 275, performance section 396, and reproduction section 8.600.




### Reduced is a fallback, not a universal first choice

In a 24-integer comparison, 22 valid proofs had identical solution sets. The reduced path was faster in **7 cases and slower in 15**, with median time ratio **0.785**; two further cases timed out. Only two cases had original v76 time above 10 seconds, insufficient to choose an early-switch threshold. The v76 main path remains unchanged, with reduced used as a deferred fallback. The comparison SHA-256 is `81ed7a1154d9a5c4ee78564a67dfed43c5f4f58254671a1b57cf6e1d1833e3ad`. See Chinese theory section 276, performance section 397, and reproduction section 8.601.




### Fourth middle-range batch adds 10 certifications

All **16 fresh middle-range proofs** passed acceptance. The atomic merge added **10 new certifications** and deduplicated **6 candidates**, with no rejection or conflict. The verification SHA-256 is `23fe4d2a44b004c4d90c34494fbb1fede642c12f7b903d5fd5c98cbdb72d0c77`. GP times range from 0.604 to 124.730 seconds with median 6.662 seconds. The snapshot contains 7,450,960 certified integers, contiguous prefix 7,295,499, and 23 non-cube good integers with 26 witness rows. New-versus-duplicate counts depend on collection timing and cannot be extrapolated as a fixed ratio. See Chinese theory section 277, performance section 398, and reproduction section 8.602.




### Three more deferred cases resolved; prefix 7296541

The reduced fallback completed empty-solution proofs for `7295500` and `7295616` in about **3.351 and 6.477 seconds**, adding two certifications. It then completed `7296048` in about **4.013 seconds**, adding one more. The contiguous prefix advanced through **7,296,047 to 7,296,541**.

Thirteen deferred integers have now been resolved by the reduced fallback, and the latest audit again has no uncertified deferred integers. The 23 non-cube good integers and 26 witness rows are unchanged. This supports fallback use only, not universal reduced-first scheduling. See Chinese theory section 278, performance section 399, and reproduction section 8.603.




### 7296542 certified by reduced fallback; prefix 7297073

The reduced fallback produced a complete empty-solution proof for `7296542` in **27.403 seconds of GP time** and about **30.762 seconds of driver time**, adding one certification with no rejection or conflict. The proof SHA-256 is `02530a923725d52bb9594a8561dafd1f936cc009c6937ccb8c5895a3df5e420a`; the merge report SHA-256 is `46edc913d80197e59db530297838f96278cd40107117964097fe74580b0c25a5`.

The contiguous prefix is now **7,297,073**. Fourteen deferred integers have been resolved by the reduced fallback, and the latest audit again has no uncertified deferred integers. The 23 non-cube good integers and 26 witness rows are unchanged. See Chinese theory section 279, performance section 400, and reproduction section 8.604.




### Fifteen deferred recoveries; prefix passes 7.3 million

The reduced fallback produced a complete empty-solution proof for `7297074` in **41.818 seconds of GP time** and about **51.480 seconds of driver time**, adding one certification with no rejection or conflict. The proof SHA-256 is `c47a35da116d50b6fe3a74da7c255323676c316f6175370bd4b44af99f091254`; the merge report SHA-256 is `e45b25c620b8319eb95961eb6cab076f4bc6fb1784e82651250f796e4560008d`.

The contiguous prefix is now **7,300,249**. Fifteen deferred integers have been resolved by the reduced fallback, with no currently uncertified deferred integer and the same 23 non-cube good integers and 26 witness rows. The reduced path directly uses `$`\mathrm{thueinit}(x^3-d,1)`$`, unlike the v76 compact initialization, but remains a fallback rather than a universal first choice. See Chinese theory section 280, performance section 401, and reproduction section 8.605.




### Fifth middle-range batch and first throughput checkpoint

All **16 fresh middle-range proofs** passed, adding **8 certifications** and deduplicating **8 candidates**, with no rejection or conflict. The verification SHA-256 is `2f14759fe9b1b0ea8b32e5b2af444f94b0776b76be683fa5e998bad47c4e4d45`. GP times range from 0.262 to 111.047 seconds with median about 3.126 seconds.

The first steady window lasted **3321.546 seconds**: **3630 new global certifications** and **2977 additional frontier results**. No deferred integer was uncertified at the checkpoint; the contiguous prefix was 7,300,249 and the same 23 non-cube good integers with 26 witness rows remained. The checkpoint SHA-256 is `5c4523ff9e3af4d9913bb2e794f42b35838acb65a9c8aba2089f7ab3764b3991`. These rates include every parallel path and recovery and cannot be extrapolated into a completion estimate. See Chinese theory section 281, performance section 402, and reproduction section 8.606.




### Sixth middle-range batch; third large acceptance running

All **16 fresh middle-range proofs** passed, adding **3 certifications** and deduplicating **13 candidates**, with no rejection or conflict. The verification SHA-256 is `b23de2e0785cbd8aa81b59b30b96dddaea3d736c1750262029dcee59945db250`. GP times range from 0.212 to 162.562 seconds with median about 5.192 seconds.

The third v76 acceptance of roughly ten thousand proofs is still running and must not yet be called successful. No deferred integer is currently uncertified; the contiguous prefix is 7,300,249 and the same 23 non-cube good integers with 26 witness rows remain. See Chinese theory section 282, performance section 403, and reproduction section 8.607.




### Driver times show a long tail

For the 9983 complete results in the third-batch report, median driver time is about **16.511 seconds**, P99 is about **78.712 seconds**, **214 cases exceed 60 seconds**, and **3 exceed 300 seconds**. The slowest is `7299503` at about **560.816 seconds**. These are driver times, not pure GP timings or proof acceptance.

The timing summary SHA-256 is `8e7b8902824a89b23f629fba55a33da253fd1f597c34b90d2326d0d8e618b19a`; the formal third acceptance is still running. See Chinese theory section 283, performance section 404, and reproduction section 8.608.




### Seventh middle-range batch adds three certifications

All **16 fresh middle-range proofs** passed, adding **3 certifications** and deduplicating **13 candidates**, with no rejection or conflict. The verification SHA-256 is `8c0108e022c3a97b5326fd46ac6aa2667639c54098ec6b072830514d676ca988`. GP times range from 0.458 to 146.680 seconds with median about 8.996 seconds. The snapshot contains 7,454,790 certified integers, contiguous prefix 7,300,249, and 23 non-cube good integers with 26 witness rows. The third large acceptance is still running. See Chinese theory section 284, performance section 405, and reproduction section 8.609.




### Third batch accepted; eighth middle-range batch all new

All **9983 fresh v76 proofs** in the third batch passed with no rejection or conflict. Automatic collection had already incorporated them, so the merge recorded zero new certifications and 9983 deduplicated candidates. The verification SHA-256 is `a29924754cc1428ecd8b9bc6842b6456b55406851c3f4bf6195b1536477f8c8e`, and the task took about 1238.372 seconds.

All **16 middle-range proofs** in the eighth batch passed, and **all 16 were new certifications**, with verification SHA-256 `54acb0349d34e8f9ff4a4853c8bc640a4c9196e91971af9096f032eb90838800`. GP times range from 0.244 to 58.747 seconds with median about 3.581 seconds. These count differences reflect collection timing, not different proof standards. The contiguous prefix is 7,300,249, with 23 non-cube good integers and 26 witness rows. See Chinese theory section 285, performance section 406, and reproduction section 8.610.




### 7300250 certified by reduced fallback; prefix 7301846

The reduced fallback produced a complete empty-solution proof for `7300250` in **4.355 seconds of GP time** and about **4.423 seconds of driver time**, adding one certification with no rejection or conflict. The proof SHA-256 is `022144b289c96a25858ebc5f39096c37b3b23c8c733791abf5b3549d5dca2c8a`; the merge report SHA-256 is `c2cb625207158dc6d31ca91ff6d2573e51f657f0da6a096ede9247b6ca87046d`.

The contiguous prefix is now **7,301,846**. Sixteen deferred integers have been resolved by the reduced fallback, and the latest audit has no uncertified deferred integers. The 23 non-cube good integers and 26 witness rows are unchanged. See Chinese theory section 286, performance section 407, and reproduction section 8.611.




### Ninth middle-range batch adds three certifications

All **16 fresh middle-range proofs** passed, adding **3 certifications** and deduplicating **13 candidates**, with no rejection or conflict. The verification SHA-256 is `b7a4f51a4be6f33e2bbcb3630a57a0be7f7ca0c9a51b5c3694d89d7c6859829b`. GP times range from 0.269 to 162.101 seconds with median about 2.729 seconds. The snapshot contains 7,455,148 certified integers, contiguous prefix 7,301,846, and 23 non-cube good integers with 26 witness rows. See Chinese theory section 287, performance section 408, and reproduction section 8.612.




### Tenth middle-range batch; natural lock wait

All **16 fresh middle-range proofs** passed, adding **3 certifications** and deduplicating **13 candidates**, with no rejection or conflict. The verification SHA-256 is `b06f4e2c9873637e5423156b93a2c68e4470e02082e2b56959ebfcc40294a7cd`. GP times range from 0.158 to 117.358 seconds with median about 5.236 seconds.

Most of the roughly 463-second wall time was spent waiting for the frontier collector to release `global_evidence.lock`. No process was killed and no lock file was deleted, so this is not the proof-solving time. The snapshot has 7,455,186 certified integers, contiguous prefix 7,301,846, and 23 non-cube good integers with 26 witness rows. See Chinese theory section 288, performance section 409, and reproduction section 8.613.




### Eleventh middle-range batch and second throughput checkpoint

All **16 fresh middle-range proofs** passed, adding **1 certification** and deduplicating **15 candidates**, with no rejection or conflict. The verification SHA-256 is `aa75e506a5442a07d134ad4547660beb4b56839596bbddcda32926a8edda93de`. GP times range from 0.261 to 68.878 seconds with median about 13.266 seconds.

The second window lasted **7409.009 seconds**, adding **4556 global certifications** and **2978 frontier results**. The frontier had no active integers, but a real incremental collector was running and external activity was zero, indicating collection wait rather than scheduler death. The checkpoint SHA-256 is `1593daf7f49ec3c918cc52f6817b37ea0886badf72e7bcf374fca7a310959840`. No deferred integer is currently uncertified; the prefix is 7,301,846. See Chinese theory section 289, performance section 410, and reproduction section 8.614.




### Twelfth middle-range batch adds six certifications

All **16 fresh middle-range proofs** passed, adding **6 certifications** and deduplicating **10 candidates**, with no rejection or conflict. The verification SHA-256 is `261a97a024d22b949ca85bb45406f3e7d7602ed1a1cc687f61346ed59e71dc5d`. GP times range from 0.309 to 167.790 seconds with median about 11.660 seconds.

The snapshot contains 7,455,568 certified integers, contiguous prefix 7,301,846, and 23 non-cube good integers with 26 witness rows. Incremental collection must retain necessary revalidation of unresolved old proofs; any cache needs both mtime and parser-version awareness. See Chinese theory section 290, performance section 411, and reproduction section 8.615.




### Frontier proof cache passes invalidation tests; regression running

The candidate caches only unchanged-file parsing results within one process. Signatures include proof and companion-log paths and `st_mtime_ns`, with at most 20,000 entries. Tests confirm one parse for unchanged files, recomputation after proof or log changes, and bounded eviction. Proofs, the solver, and global evidence semantics are unchanged.

The candidate SHA-256 is `22ecf055878a31875986f4d80fe080f896c1f72791a28755fe92b645313716e4`; the regression script SHA-256 is `ae34975e5ab07f36d5e30eb41366ae5be410f53245f139878c859b064516f71e`, and the manifest SHA-256 is `01288a0558778c3980069d38c16f68c66e0cff286b8703d40a824cb61da9c080`. Full regression is running, production has not switched, and the thirteenth middle-range batch is also being accepted. See Chinese theory section 291, performance section 412, and reproduction section 8.616.




### Thirteenth middle-range batch adds six certifications

All **16 fresh middle-range proofs** passed, adding **6 certifications** and deduplicating **10 candidates**, with no rejection or conflict. The verification SHA-256 is `cc67e7c231b81f6feac4ed8cda1a04fe417f2d4edee7ca47d0e443f8b4825a14`. GP times range from 0.418 to 89.605 seconds with median about 7.776 seconds. The snapshot contains 7,455,729 certified integers, contiguous prefix 7,301,846, and 23 non-cube good integers with 26 witness rows. The cache full regression is still running and production has not switched. See Chinese theory section 292, performance section 413, and reproduction section 8.617.




### Fourteenth middle-range batch adds three certifications

All **16 fresh middle-range proofs** passed, adding **3 certifications** and deduplicating **13 candidates**, with no rejection or conflict. The verification SHA-256 is `ccad1c2252dd76a57a2fb36beec8d10a169d72ce518a139d3c57fdf27efd0ed6`. GP times range from 0.500 to 174.716 seconds with median about 8.787 seconds. The snapshot contains 7,455,879 certified integers, contiguous prefix 7,301,846, and 23 non-cube good integers with 26 witness rows. The cache full regression is still running and production has not switched. See Chinese theory section 293, performance section 414, and reproduction section 8.618.




### Cache accepted in production with 75 fresh proofs

All **75 fresh production proofs** passed, adding **50 certifications** and deduplicating **25 candidates**, with no rejection or conflict. The contiguous prefix advanced to **7,301,879**. The verification SHA-256 is `62b6fdcc3590034414e24cf21d644330133aad353f2a99bac87fc2883d2248b3`, and the accepted manifest SHA-256 is `6246cd6769d403d129a847274eb65bd3750816bf4a269af715e1f354c744abe0`.

The real 100-case microbenchmark took about 0.425 seconds for initial parsing and 0.286 seconds for cached repeated calls, with identical results. The cache avoids repeated text parsing but does not claim order-of-magnitude speedup. The fifteenth middle-range batch added five certifications with verification SHA-256 `34d43aaa4024cd7219e1208eb77abdd1d742907bcccdfc692434452c660c4f90`. Main, middle-range, and GPU configurations are unchanged. See Chinese theory section 294, performance section 416, and reproduction section 8.619.




### Sixteenth middle-range batch and cache-window baseline

All **16 fresh middle-range proofs** passed, adding **6 certifications** and deduplicating **10 candidates**, with no rejection or conflict. The verification SHA-256 is `b35cea3cd5f70ef9b7ae58d08c9b84e89bf1db53e1d4f3b5aa2974561a5aa314`. GP times range from 0.332 to 91.410 seconds with median about 4.232 seconds.

The post-cache steady-window baseline `work/scheduler_cache_steady_window_start.json` has SHA-256 `d6e8f78baeafcb465dca02bafb9746b178d002e30d35380a4390215188a1b0fa`, recording 7,457,000 certified integers, 783 frontier results, and prefix 7,301,879. Future cache performance is measured from this point, not mixed with pre-cache history. See Chinese theory section 295, performance section 417, and reproduction section 8.620.




### Seventeenth middle-range batch and first cache checkpoint

All **16 fresh middle-range proofs** passed, adding **2 certifications** and deduplicating **14 candidates**, with no rejection or conflict. The verification SHA-256 is `6c31692e24cd6e600094384d385b61b1b318e5b2e3390364ad6281eac22af257`. GP times range from 0.190 to 126.700 seconds with median about 3.516 seconds.

The first post-cache checkpoint lasted **719.958 seconds**, adding **788 global certifications** and **653 frontier results**, about 1.095 and 0.907 per second respectively. The checkpoint SHA-256 is `a3442a12d31bebfec0b4538ebae695993c622f77267a347c312cf9e9f973e994`. These rates include every production path and lock wait and cannot be extrapolated into a completion estimate. No deferred integer is currently uncertified; the prefix is 7,301,879. See Chinese theory section 296, performance section 418, and reproduction section 8.621.




### Eighteenth middle-range batch adds ten certifications

All **16 fresh middle-range proofs** passed, adding **10 certifications** and deduplicating **6 candidates**, with no rejection or conflict. The verification SHA-256 is `f9209d4034ea287fd99fbd6b31d638b9828a30b014eb093cb30a508cf1e5f566`. GP times range from 0.297 to 111.176 seconds with median about 6.191 seconds. The snapshot contains 7,458,215 certified integers, contiguous prefix 7,301,879, and 23 non-cube good integers with 26 witness rows. See Chinese theory section 297, performance section 419, and reproduction section 8.622.


### Nineteenth middle-range batch and corrected handoff metadata

All **16 fresh middle-range proofs** passed, adding **1 certification** and deduplicating **15 candidates**, with no rejection or conflict. The actual verification SHA-256 is `ad9d9123b22b06afb90a8bc62d3229acceb95c1b49dc8b6384d8ddf94658bea0`. GP times range from 0.338 to 90.193 seconds with median about 8.428 seconds. The snapshot contains 7,459,035 certified integers, contiguous prefix 7,301,879, and 23 non-cube good integers with 26 witness rows.

A handoff summary had incorrectly reused the ninth batch's hash and counts. The original reports, file hashes, and disjoint integer sets establish that these are separate batches. Registration was corrected without repeating acceptance or merging evidence twice. The twentieth batch is running; no deferred integer is currently uncertified. See Chinese theory section 298, performance section 420, and reproduction section 8.623.


### Twentieth middle-range batch advances the prefix to 7,303,121

All **16 fresh middle-range proofs** passed, adding **8 certifications** and deduplicating **8 candidates**, with no rejection or conflict. The verification SHA-256 is `f0592b359e953f11175c73ab993bb488adeb01cd1d2b010a408f48fe18b9d680`. GP times range from 0.440 to 90.974 seconds with median about 16.252 seconds. The snapshot contains 7,459,713 certified integers, contiguous prefix 7,303,121, and 23 non-cube good integers with 26 witness rows.

The second post-cache checkpoint lasted 2,819.797 seconds, adding 2,933 global certifications and 2,586 frontier results. Its SHA-256 is `b5d5fc947207b3822dd8e4e3fff6472693fe059991583c108075d2741ec916c2`. These are mixed-production rates including lock waits, not a whole-range completion estimate. No deferred integer is currently uncertified; the twenty-first batch is running. See Chinese theory section 299, performance section 421, and reproduction section 8.624.


### Twenty-first and twenty-second batches; prefix 7,303,877

The twenty-first batch of 16 proofs added 2 certifications and deduplicated 14, with verification SHA-256 `ef4b6d1846c8bcf48bc861452f77bcd9b03d0b00618396aa8abb21188ea9ad1c`. The twenty-second added 6 certifications and deduplicated 10, with SHA-256 `bb1f660a71a3cb4419a32577e6a5885d7beb1bf1746aaea1d725fe9ca91ef838`. Both have no rejection or conflict. Their snapshots contain 7,460,377 and 7,461,129 certified integers; the contiguous prefix is 7,303,877, with 23 non-cube good integers and 26 witness rows.

Documentation checks and all 18,023 listed checksums passed for the twentieth-batch record. Later manual acceptance uses 64 proofs per batch to reduce lock and registration overhead without reducing per-proof validation. See Chinese theory section 300, performance section 422, and reproduction section 8.625.


### Twenty-third batch validates all 64 proofs

All **64 fresh middle-range proofs** passed, adding **2 certifications** and deduplicating **62 candidates**, with no rejection or conflict. The verification SHA-256 is `41e617ecc4b61d5f92d749972c3aaa41954005a4811aa3d55898dd4adb503fcd`. GP times range from 0.275 to 126.714 seconds with median about 4.050 seconds. The snapshot contains 7,461,671 certified integers, contiguous prefix 7,303,877, and 23 non-cube good integers with 26 witness rows.

The larger batch changes only acceptance and registration granularity; every proof and companion log is still checked. Deduplicated proofs are not new throughput. The twenty-fourth batch is running. See Chinese theory section 301, performance section 423, and reproduction section 8.626.


### Batches 24–31: 512 proofs accepted, prefix 7,308,737

All **512 middle-range proofs** in batches 24–31 passed, adding **27 certifications** and deduplicating **485 candidates**, with no rejection or conflict in any batch. The thirty-first snapshot contains **7,465,116 certified integers**, contiguous prefix **7,308,737**, and 23 non-cube good integers with 26 witness rows.

Each batch has its own 64-proof verification report, with every proof and companion log checked. The combined documentation is only an index and does not change certification counts. The updated v76 manifest SHA-256 is `f0eb0d7fd18042be4a619c2e598ebf11833b461b29250f14341d50bbb3a52cde`. See Chinese theory section 302, performance section 424, and reproduction section 8.627.


### Modulo-81 local exclusions and batches 32–40

The modulo-81 joint local rule yields **81 curve pairs and zero joint survivors** for the direct class $`n=18523,\delta=7`$ and the reduced class $`N=12691,d=37,m=7,\delta=7`$; the old local functions do not exclude either class. The direct certificate SHA-256 is `7d3cb4a2d933786572aeb5ce8ad9f7856c6bd15df9bb5d0688069ba13de5f323`, and the reduced certificate SHA-256 is `d17a8c54a25f36383877731fe35cc24fd01b48d92c0508a8cfafff037f9a1137`. All 26 non-cube witnesses are preserved. The rebuilt curve-table audit passes all 4132 table keys and unknown keys, and full project regression retry2 has passed in 1315.570 seconds internally. Controlled handoff is complete: 2 complete active proofs were adopted, 22 incomplete integers were quarantined without classification, and 15 new certifications were merged with no rejection. **All 53 fresh production proofs passed, and v78 is formally accepted.** The automatic collector merged first, so this batch adds 0 and deduplicates 53. The snapshot contains 7,485,869 certified integers, contiguous prefix 7,314,286, and 23 non-cube good integers with 26 witness rows. Current timings do not support a global speedup claim; the full ten-million classification continues.

Batches 32–40 contain **576 accepted proofs**, adding **32 certifications** and deduplicating **544 candidates**, with no rejection or conflict. The fortieth snapshot has contiguous prefix **7,311,848** and 23 non-cube good integers with 26 witness rows. See Chinese theory sections 303–304, performance sections 425–426, and reproduction sections 8.628–8.629.


### Batches 41–47: 448 accepted proofs

Batches 41–47 contain **448 accepted proofs**, adding **57 certifications** and deduplicating **391 candidates**, with no rejection or conflict. The forty-seventh snapshot contains 7,478,098 certified integers, contiguous prefix 7,312,064, and 23 non-cube good integers with 26 witness rows. The updated v76 manifest SHA-256 is `cb2bb9195145fa28e2d132b96e181629c40a06426d29b909024d3d8838b77efa`.

A zero-new-certification batch means the automatic collector merged first, not invalid proofs. An empty active frontier list must be distinguished from collection waits. No deferred integer is currently uncertified; batch 48 is running. See Chinese theory section 305, performance section 427, and reproduction section 8.631.


### Batches 48–53: 384 accepted proofs, prefix 7,320,402

Batches 48–53 contain **384 accepted proofs**, adding **105 certifications** and deduplicating **279 candidates**, with no rejection or conflict. The fifty-third snapshot contains 7,490,780 certified integers, contiguous prefix 7,320,402, and 23 non-cube good integers with 26 witness rows.

v78 is formally accepted and running. v76 remains as historical evidence. Long wall times in batches 49–50 mainly came from evidence-lock waits, not mathematical failure or a fixed throughput regression. Batch 54 is running. See Chinese theory section 309, performance section 431, and reproduction section 8.635.


### Modulo 81 gives substantial speedups on two production hits

For `7326719`, GP time falls from **218.438 to 77.170 seconds**, about **2.831x**, with 45 fewer `ne` candidates and `after` falling from 1 to 0. For `7332337`, GP time falls from **136.775 to 27.114 seconds**, about **5.044x**, with 17 fewer candidates and `after` falling from 1 to 0. Both pairs have identical `base/strong`, empty solution sets, and no inverted descent.

The comparison report `work/mod81_production_hits_comparison.json` has SHA-256 `3f75569be4d434745b5272ba1acc2b1bd7a9c0eabe81e6bfc9c8cd169b17847d`. These are measured gains on modulo-81 hits, not a uniform speedup for the whole range. See Chinese theory section 310, performance section 432, and reproduction section 8.636.

Higher-modulus probes give no new exclusion: `7320403` retains 189, 243, and 729 joint survivors modulo 81, 243, and 729 respectively. v79 was not started. The negative report SHA-256 is `3c3e482bf33f7cca91b73af972ebda26bfd6d8dc77852adc791250084558ffd2`. See Chinese theory section 311 and reproduction section 8.637.


### Batches 54–65: 768 accepted proofs, prefix 7,338,640

Batches 54–65 contain **768 accepted proofs**, adding **91 certifications** and deduplicating **677 candidates**, with no rejection or conflict. The sixty-fifth snapshot contains 7,503,302 certified integers, contiguous prefix 7,338,640, and 23 non-cube good integers with 26 witness rows.

Later manual acceptance uses 256 proofs per batch to reduce registration and lock overhead, while every proof and companion log is still checked individually. See Chinese theory section 312, performance section 434, and reproduction section 8.638.

All 256 proofs in batch 66 passed, adding 1 certification and deduplicating 255. The verification SHA-256 is `5035e388bd9e396048197c746d588ace3db9726673349d47c02844c6b8b441da`. The high deduplication count comes from automatic collection, not sampled acceptance. Batch 67 is running; see performance section 435 and reproduction section 8.639.

All **256 proofs in batch 67** also passed, adding 5 certifications and deduplicating 251, with verification SHA-256 `b8136b57761811c8178b5b3278d1d6465bc24aa1285b199eb028a8c5d31c0f75`. Every complete action, original-equation solution check, proof hash, and companion-log hash was independently verified. The first batch-68 acceptance process reached its tool time limit without producing a report and was rerun only after checking that the old acceptor had exited. A timeout is not a bad-integer certificate. The ten-million range remains incomplete; see Chinese performance section 436 and reproduction section 8.640.

### Batches 68–72 accepted; targeted proofs advance the prefix to 7,340,240

All **1,280 proofs in batches 68–72** passed, adding 15 certifications and deduplicating 1,265, with no rejection or conflict. Targeted v78 reproof of four cube-factor-free gaps immediately after the contiguous prefix produced four complete empty-solution proofs in about 87.843 seconds. Original-equation checks, adoption, append-only merging, and checkpoint validation all passed. The automatic collector merged first, so formal acceptance reports zero new certifications and four deduplicated candidates; this does not invalidate the proofs.

The contiguous prefix has advanced from 7,338,640 to **7,340,240**. There remain 23 non-cube good integers and 26 witness rows, and the ten-million classification is incomplete. Another 64 actual gaps are running with 24 v78 workers and are not prejudged. See Chinese theory section 314, performance section 437, and reproduction section 8.641.

### All 64 gaps certified; scheduler refresh accepted

The first 64-gap run produced 61 complete proofs and left three timeouts unresolved. After restoring the production scheduler's inverted-Thue time limit and related environment defaults, all three produced complete empty-solution proofs in about 75.429 seconds. All 64 integers are now individually verified, with snapshot prefix **7,352,016**. An inverted-subprocess timeout is never treated as a bad-integer certificate; the subsequent direct proof is mandatory.

The frontier scheduler refresh passed the full project regression in 1,401.455 seconds internally and completed controlled handoff. It rereads atomic evidence after collection success or timeout, keeps conflicts fatal, and measures the next collection interval from the previous completion. The v78 solver and certification requirements are unchanged. All **102 first production proofs** passed with verification SHA-256 `fc3743237eb9791a96093ed25e53aadbda2efcb781adb20dd4bb528f30d8d41f`, snapshot prefix **7,368,244**, and 23 non-cube good integers with 26 witness rows. The ten-million classification continues; see Chinese theory sections 315–316, performance sections 438–439, and reproduction sections 8.642–8.643.

Middle-range batches 73–75 contain **768 accepted proofs**, adding 16 certifications and deduplicating 752 with no rejection or conflict. The seventy-fifth snapshot has contiguous prefix **7,373,126**. See Chinese theory section 317, performance section 440, and reproduction section 8.644.

The first real collection-timeout recovery is now verified: 22 integers remained active, 546 were complete, no deferred integer lacked certification, and the snapshot prefix was 7,376,892. Batches 76–77 add another 512 accepted proofs, with 9 new certifications, 503 deduplicated, and snapshot prefix 7,376,626. See Chinese theory section 318, performance section 441, and reproduction section 8.645.

Batches 78–79 contain 512 accepted proofs, adding 8 certifications and deduplicating 504. Batch 78 adds zero because automatic collection merged first; its no-checkpoint-change, no-new-segment branch was verified correctly. Batch 79 has snapshot prefix 7,378,446. See Chinese theory section 319, performance section 442, and reproduction section 8.646.

The 600.063-second mixed-production window added 2,418 certifications, advanced the contiguous prefix by 2,866, and completed 70 frontier integers. The second collection started after the completion-based interval, with snapshot prefix 7,382,200. Batch 80 accepted 256 proofs, adding 4 and deduplicating 252, with snapshot prefix 7,380,798. See Chinese theory section 320, performance section 443, and reproduction section 8.647.

Batches 81–82 contain 512 accepted proofs, adding 17 certifications and deduplicating 495 with no rejection or conflict. The eighty-second snapshot has prefix 7,382,932 and 23 non-cube good integers with 26 witness rows. See Chinese theory section 321, performance section 444, and reproduction section 8.648.

Batches 83–84 contain 512 accepted proofs, adding 14 and deduplicating 498. The first gap 7385201 and four targeted integers are also complete. Where independent paths produced different primary files, both source and current primary proofs were revalidated instead of requiring identical hashes. After the second real collection timeout, 19 integers remained active, 979 were complete, no deferred integer lacked certification, and the prefix was 7,386,160. See Chinese theory section 322, performance section 445, and reproduction section 8.649.

Batches 85–86 contain 512 accepted proofs, adding 2 certifications and deduplicating 510 with no rejection or conflict. The eighty-sixth snapshot has prefix 7,391,650 and 23 non-cube good integers with 26 witness rows. See Chinese theory section 323, performance section 446, and reproduction section 8.650.

Batches 87–88 contain 512 accepted proofs, adding zero new certifications and deduplicating all 512. Both were merged first by automatic collection with no checkpoint change and no new segment; every proof was still checked individually. Batch 88 has snapshot prefix 7,395,514. See Chinese theory section 324, performance section 447, and reproduction section 8.651.

The third collection has started: 11 integers are active, 1,337 are complete, no deferred integer lacks certification, and the snapshot prefix is 7,397,760. Batches 89–90 contain 512 accepted proofs, adding 10 certifications and deduplicating 502, with 7,560,401 certified integers in the batch-90 snapshot. See Chinese theory section 325, performance section 448, and reproduction section 8.652.

Batch 91 contains 256 accepted proofs, adding zero new certifications and deduplicating all 256. Automatic collection merged first with no checkpoint change and no new segment; every proof was checked individually. The snapshot contains 7,562,284 certified integers and prefix 7,397,822. See Chinese theory section 326, performance section 449, and reproduction section 8.653.

Batches 91–92 contain 512 accepted proofs, adding 4 certifications and deduplicating 508 with no rejection or conflict. The batch-92 snapshot contains 7,563,216 certified integers and prefix 7,397,822. See Chinese theory section 327, performance section 450, and reproduction section 8.654.

After the third real collection timeout, 17 integers remained active, 1,452 were complete, no deferred integer lacked certification, and the prefix was 7,403,022. Batches 93–94 contain 512 accepted proofs, adding 54 certifications and deduplicating 458, with 7,566,673 certified integers in the batch-94 snapshot. See Chinese theory section 328, performance section 451, and reproduction section 8.655.

For the first gap 7403889, bounded rank-one curve recovery found no generator and produced no integral-point table; it was not used as a bad-integer certificate. The complete direct Thue path instead returned an empty solution set in **1,534.254 GP seconds**. Both source and primary proofs passed independent validation, and the verification snapshot has contiguous prefix **7,411,838**, with 23 non-cube good integers and 26 witness rows. See Chinese theory section 329, performance section 452, and reproduction section 8.656.

Batches 95–102 contain **2,048 accepted proofs**, adding **35 certifications** and deduplicating **2,013 candidates**, with no rejection or conflict. The batch-102 snapshot contains 7,575,665 certified integers and prefix 7,411,838. Batches 99 and 102 were collected automatically before manual acceptance; no new segment does not mean that validation was skipped. The ten-million classification remains incomplete; see Chinese theory section 330, performance section 453, and reproduction section 8.657.


The zero active-integer snapshot during the fourth collection was a collection wait, not scheduler termination. After another collection timeout, 14 integers were active and 1,805 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,581,823 certified integers and contiguous prefix 7,414,414. See Chinese theory section 331, performance section 454, and reproduction section 8.658.

Batches 103–106 contain **1,024 individually revalidated proofs**, adding **49 certifications** and deduplicating **975 candidates**, with no rejection or conflict. The batch-106 snapshot contains 7,582,076 certified integers and prefix 7,414,414, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 332, performance section 455, and reproduction section 8.659.


Batches 107–110 contain **1,024 individually revalidated proofs**, adding **31 certifications** and deduplicating **993 candidates**, with no rejection or conflict. The batch-110 snapshot contains 7,587,181 certified integers and contiguous prefix 7,422,784, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 333, performance section 456, and reproduction section 8.660.


For 7422785, bounded rank-one recovery again found no generator and produced no integral-point table. It was not used as a bad-integer certificate. The complete direct Thue path returned an empty solution set in **937.598 GP seconds**, and both source and primary proofs passed independent revalidation. The verification snapshot has contiguous prefix **7,426,426**. See Chinese theory section 334, performance section 457, and reproduction section 8.661.

Batches 111–112 contain **512 accepted proofs**, adding **9 certifications** and deduplicating **503 candidates**, with no rejection or conflict. The batch-112 snapshot contains 7,590,550 certified integers and prefix 7,426,048, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 335, performance section 458, and reproduction section 8.662.


After the fifth real collection timeout, 13 integers were active and 2,227 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,596,712 certified integers and contiguous prefix 7,430,064. Empty active lists during collection and evidence-lock waits were not treated as mathematical evidence. See Chinese theory section 336, performance section 459, and reproduction section 8.663.

Batches 113–115 contain **768 individually revalidated proofs**, adding **8 certifications** and deduplicating **760 candidates**, with no rejection or conflict. The batch-115 snapshot contains 7,594,117 certified integers and prefix 7,427,936, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 337, performance section 460, and reproduction section 8.664.


For 7434449, both bounded rank-one curve recovery attempts found no generator and produced no integral-point table. The complete direct Thue path instead returned an empty solution set in **469.641 GP seconds**. Source and primary proofs passed independent validation; the snapshot prefix is **7,437,566**. See Chinese theory section 338, performance section 461, and reproduction section 8.665.

Batches 116–119 contain **1,024 individually revalidated proofs**, adding **12 certifications** and deduplicating **1,012 candidates**, with no rejection or conflict. The batch-119 snapshot contains 7,599,905 certified integers and prefix 7,434,448, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 339, performance section 462, and reproduction section 8.666.


Batches 120–123 contain **1,024 individually revalidated proofs**, adding **18 certifications** and deduplicating **1,006 candidates**, with no rejection or conflict. The batch-123 snapshot contains 7,605,855 certified integers and contiguous prefix 7,438,282, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 340, performance section 463, and reproduction section 8.667.


For 7438283, effort-100 recovery reached the 600-second limit without complete rank output or an integral-point table; it was not used as a bad-integer certificate. The complete direct Thue path subsequently returned an empty solution set in **2,054.724 GP seconds**. Source and primary proofs passed independent validation, with snapshot prefix **7,448,546**. The sixth collection-timeout recovery has 11 active integers, 2,631 completed integers, and no uncertified deferred integer. See Chinese theory sections 341–342, performance sections 464–465, and reproduction sections 8.668–8.669.

Batches 124–126 contain **768 individually revalidated proofs**, adding **24 certifications** and deduplicating **744 candidates**, with no rejection or conflict. The batch-126 snapshot contains 7,610,386 certified integers and prefix 7,438,282, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 343, performance section 466, and reproduction section 8.670.


Batches 127–130 contain **1,024 individually revalidated proofs**, adding **14 certifications** and deduplicating **1,010 candidates**, with no rejection or conflict. The batch-130 snapshot contains 7,615,772 certified integers and contiguous prefix 7,450,742, with 23 non-cube good integers and 26 witness rows. Batch 128 adds zero because automatic collection merged first; every proof was still checked individually. The ten-million classification remains incomplete; see Chinese theory section 344, performance section 467, and reproduction section 8.671.


Batches 131–134 contain **1,024 individually revalidated proofs**, adding **11 certifications** and deduplicating **1,013 candidates**, with no rejection or conflict. The batch-134 snapshot contains 7,620,121 certified integers and contiguous prefix 7,454,536, with 23 non-cube good integers and 26 witness rows. Batch 133 adds zero because automatic collection merged first; all 256 proofs were still checked individually. The ten-million classification remains incomplete; see Chinese theory section 345, performance section 468, and reproduction section 8.672.


After the seventh collection timeout, 15 integers were active and 3,018 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,626,773 certified integers and contiguous prefix 7,460,908. See Chinese theory section 346, performance section 469, and reproduction section 8.673.

Batches 135–138 contain **1,024 individually revalidated proofs**, adding **11 certifications** and deduplicating **1,013 candidates**, with no rejection or conflict. The batch-138 snapshot contains 7,625,673 certified integers and prefix 7,456,260, with 23 non-cube good integers and 26 witness rows. Batch 135 adds zero because automatic collection merged first; every proof was still checked. The ten-million classification remains incomplete; see Chinese theory section 347, performance section 470, and reproduction section 8.674.


Batches 139–142 contain **1,024 individually revalidated proofs**, adding **31 certifications** and deduplicating **993 candidates**, with no rejection or conflict. The batch-142 snapshot contains 7,630,605 certified integers and contiguous prefix 7,462,992, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 348, performance section 471, and reproduction section 8.675.


Batches 143–146 contain **1,024 individually revalidated proofs**, adding **16 certifications** and deduplicating **1,008 candidates**, with no rejection or conflict. The batch-146 snapshot contains 7,635,652 certified integers and contiguous prefix 7,464,448, with 23 non-cube good integers and 26 witness rows. Batch 145 adds zero because automatic collection merged first; every proof was still checked. The ten-million classification remains incomplete; see Chinese theory section 349, performance section 472, and reproduction section 8.676.


After the eighth collection timeout, 17 integers were active and 3,373 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,640,614 certified integers and contiguous prefix 7,472,736. See Chinese theory section 350, performance section 473, and reproduction section 8.677.

Batches 147–150 contain **1,024 individually revalidated proofs**, adding **15 certifications** and deduplicating **1,009 candidates**, with no rejection or conflict. The batch-150 snapshot contains 7,639,845 certified integers and prefix 7,469,310, with 23 non-cube good integers and 26 witness rows. Batches 149 and 150 add zero because automatic collection merged first; every proof was still checked. The ten-million classification remains incomplete; see Chinese theory section 351, performance section 474, and reproduction section 8.678.


Batches 151–154 contain **1,024 individually revalidated proofs**, adding **21 certifications** and deduplicating **1,003 candidates**, with no rejection or conflict. The batch-154 snapshot contains 7,644,836 certified integers and contiguous prefix 7,478,392, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 352, performance section 475, and reproduction section 8.679.


Batches 155–158 contain **1,024 individually revalidated proofs**, adding **34 certifications** and deduplicating **990 candidates**, with no rejection or conflict. The batch-158 snapshot contains 7,649,487 certified integers and contiguous prefix 7,482,375, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 353, performance section 476, and reproduction section 8.680.


After the ninth collection timeout, 19 integers were active and 3,743 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,655,682 certified integers and contiguous prefix 7,485,630. See Chinese theory section 354, performance section 477, and reproduction section 8.681.

Batches 159–162 contain **1,024 individually revalidated proofs**, adding **33 certifications** and deduplicating **991 candidates**, with no rejection or conflict. The batch-162 snapshot contains 7,655,685 certified integers and prefix 7,485,630, with 23 non-cube good integers and 26 witness rows. Batch 161 adds zero because automatic collection merged first; every proof was still checked. The ten-million classification remains incomplete; see Chinese theory section 355, performance section 478, and reproduction section 8.682.


Batches 163–166 contain **1,024 individually revalidated proofs**, adding **14 certifications** and deduplicating **1,010 candidates**, with no rejection or conflict. The batch-166 snapshot contains 7,660,675 certified integers and contiguous prefix 7,493,262, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 356, performance section 479, and reproduction section 8.683.


After the tenth collection timeout, 19 integers were active and 4,014 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,669,296 certified integers and contiguous prefix 7,497,600. See Chinese theory section 357, performance section 480, and reproduction section 8.684.

Batches 167–171 contain **1,280 individually revalidated proofs**, adding **20 certifications** and deduplicating **1,260 candidates**, with no rejection or conflict. The batch-171 snapshot contains 7,666,734 certified integers and prefix 7,496,048, with 23 non-cube good integers and 26 witness rows. Its longer wall time includes evidence-lock waiting, not a bad-integer conclusion. The ten-million classification remains incomplete; see Chinese theory section 358, performance section 481, and reproduction section 8.685.


Batches 172–175 contain **1,024 individually revalidated proofs**, adding **27 certifications** and deduplicating **997 candidates**, with no rejection or conflict. The batch-175 snapshot contains 7,673,199 certified integers and contiguous prefix 7,504,512, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 359, performance section 482, and reproduction section 8.686.


Batches 176–180 contain **1,280 individually revalidated proofs**, adding **20 certifications** and deduplicating **1,260 candidates**, with no rejection or conflict. The batch-180 snapshot contains 7,678,514 certified integers and contiguous prefix 7,508,928, with 23 non-cube good integers and 26 witness rows. Batch 176 adds zero because automatic collection merged first; every proof was still checked. The ten-million classification remains incomplete; see Chinese theory section 360, performance section 483, and reproduction section 8.687.


After the eleventh collection timeout, 24 integers were active and 4,361 were complete, with no uncertified deferred integer. The recovery snapshot contains 7,683,460 certified integers and contiguous prefix 7,511,040. See Chinese theory section 361, performance section 484, and reproduction section 8.688.

Batches 181–184 contain **1,024 individually revalidated proofs**, adding **6 certifications** and deduplicating **1,018 candidates**, with no rejection or conflict. The batch-184 snapshot contains 7,683,501 certified integers and prefix 7,511,040, with 23 non-cube good integers and 26 witness rows. Batches 181 and 182 add zero because automatic collection merged first; every proof was still checked. The first batch-184 start failed only because the batch-183 report did not yet exist; the verified restart was not treated as mathematical evidence. The ten-million classification remains incomplete; see Chinese theory section 362, performance section 485, and reproduction section 8.689.


Batches 185–188 contain **1,024 individually revalidated proofs**, adding **10 certifications** and deduplicating **1,014 candidates**, with no rejection or conflict. The batch-188 snapshot contains 7,687,397 certified integers and contiguous prefix 7,518,798, with 23 non-cube good integers and 26 witness rows. Batch 187 adds zero because automatic collection merged first; every proof was still checked. The ten-million classification remains incomplete; see Chinese theory section 363, performance section 486, and reproduction section 8.690.


Batches 189–192 contain **1,024 individually revalidated proofs**, adding **8 certifications** and deduplicating **1,016 candidates**, with no rejection or conflict. The batch-192 snapshot contains 7,691,543 certified integers and contiguous prefix 7,522,526, with 23 non-cube good integers and 26 witness rows. The ten-million classification remains incomplete; see Chinese theory section 364, performance section 487, and reproduction section 8.691.


## Scalar-primitive filtering and current progress

The integers 8984249, 9104369, 9149869, and 9219041 have all been rigorously classified as bad, independently audited, and appended to the evidence chain. The key observation is that if a remaining norm representative is an integer $`r>1`$, every binary element $`p-q\alpha=r\beta`$ in that scalar ideal has both coordinates divisible by $`r`$, contradicting the required coprimality of $`p`$ and $`q`$. Expanding factored matrices before recognizing scalar representatives avoids unnecessary Thue calls for 55, 165, 26, 7, 21, 29, and 87. This is an instance-specific exclusion, not a claim that every cubic right-hand side is unsolvable.

The candidate preserved all 23 known non-cube good integers and all 26 witness rows in an independent regression. The production solver was not replaced in place. Batches 412–433 contain 90,112 independently audited proofs; the index `work/main_v75_recovery1_batches_412_433_index.json` records 9,335,338 certified integers and contiguous prefix 9,234,862 at its snapshot. The full ten-million classification is not complete. See Chinese theory sections 871–873, performance sections 996–997, and reproduction sections 9.203–9.204 for the proofs, exact timings, hashes, and commands.

The same argument also certified 9238081 and 9265535 as bad, using scalar representatives 2, 3, 4, and 12. Both were independently completed by the original path as well, so their new proofs were deduplicated without increasing the certification count. In particular, 9265535 has `accepted_rows=1`, `duplicate_candidates_validated=1`, `newly_certified_n=0`, and `committed=false`: a valid independent proof need not create a new certification. The batch-446–449 index records 9,358,534 certified integers and contiguous prefix 9,275,242, with the same 23 non-cube good integers and 26 witnesses. See Chinese theory sections 874–877, performance sections 998–999, and reproduction sections 9.205–9.206.

The scalar-primitive method has now also certified 9288917, 9298367, and 9303499 as bad. For 9303499, the old search left a precision error at $`D=45^3`$; the audited full-branch search instead identified scalar representatives 5 and 45. Both force a nontrivial common divisor of $`p`$ and $`q`$, so neither orbit can satisfy the coprimality condition. The complete result has an empty solution set and adds one certification. Its merge snapshot records 9,401,496 certified integers and contiguous prefix 9,317,182; the prefix increase also includes other concurrent searches, not just this one integer.

Batches 466–469 contain 16,384 complete, independently audited proofs and 631 new certifications. The index `work/main_v75_recovery1_batches_466_469_index.json` preserves every acceptance and audit hash, PID, wall time, GP timing, manifest link, path intersection, and snapshot. The 23 non-cube good integers and 26 witnesses are unchanged. The full ten-million classification remains incomplete. Exact proofs, timings, hashes, and reproduction commands are in Chinese theory sections 885–886, performance section 1005, and reproduction sections 9.212–9.213.

Batches 470–477 add another 32,768 complete, independently audited proofs and 1,494 new certifications. Every batch contains 4,096 distinct integers. The joint index `work/main_v75_recovery1_batches_470_477_index.json` has SHA-256 `9c29d1d73a0fb0973a5eca53449faeee3a7ea4d3a8f43f9d34c6e368905b9135`; its snapshot records 9,411,060 certified integers and contiguous prefix 9,326,688. That snapshot also includes concurrent searches and must not be conflated with the eight batches' net additions. See Chinese theory section 887, performance section 1006, and reproduction section 9.214. The ten-million classification remains incomplete.

Batches 478–483 contain 24,576 complete, independently audited proofs and 1,695 new certifications. Their index `work/main_v75_recovery1_batches_478_483_index.json` has SHA-256 `9a54aa43359387ddcb917db96424c15c35ebcee973a9c1c0a4d0973c44847885` and a snapshot of 9,417,467 certified integers with contiguous prefix 9,334,950. Batch 479 adds only three certifications and deduplicates 4,093 candidates, but every proof was still checked; deduplication is not an incomplete classification. See Chinese theory section 888, performance section 1007, and reproduction section 9.215. The full range is not yet complete.

The complete search for 9336029 triggered no scalar exclusion, yet the original solver exhausted every cubic right-hand side and returned an empty solution set, so the integer is bad. The new `experiments/audit_primitive_candidate_full.py` permits this no-scalar case without relaxing the full-branch, number-field certification, log, or solution checks. The same auditor reproduces the scalar-5/45 proof for 9303499 and preserves all 23 known non-cube good integers and 26 witnesses. The independent 9336029 proof was deduplicated with zero net additions; its merge snapshot records 9,426,224 certified integers and contiguous prefix 9,340,056.

Batches 484–489 contain another 24,576 audited proofs and 2,128 new certifications. Their per-batch evidence is indexed in `work/main_v75_recovery1_batches_484_487_index.json` and `work/main_v75_recovery1_batches_488_489_index.json`. The full ten-million classification remains incomplete. See Chinese theory sections 889–890, performance section 1008, and reproduction sections 9.216–9.217.

The integer 9349519 is certified bad. A scalar representative 2 excludes its $`D=8`$ orbit by coprimality, and the remaining full search has an empty solution set. The generic auditor checked the complete branches, number-field certification, scalar exclusion, and all known witnesses. The original path also completed this integer, so the new proof was merged as an independent duplicate with zero net additions. Its merge snapshot records 9,437,325 certified integers and contiguous prefix 9,351,118.

Batches 490–495 contain 24,576 complete, independently audited proofs and 1,531 new certifications. The three index SHA-256 values are `b5892b3a54c4801bb5aa42ef29b828e80bd1a1855196ccc2a92afdc223a8b4ff`, `d942242190e67248bacdf08df55ee51f913a636ec7adae990dbfb5dfdfd9eaca`, and `8f06b5ab219479e5986f164ce7d5cc2191ee2ed91dc00bd00f2ef4373ed83e56`. See Chinese theory sections 891–892, performance section 1009, and reproduction sections 9.218–9.219. The full range is not yet complete.

For 9359767, no scalar exclusion was triggered, but the complete search checked 114,556 norm representatives and returned an empty solution set, so the integer is bad. The generic auditor verified the exhaustive search independently. The original path also completed, so the new proof was merged as an independent duplicate with zero net additions. Its merge snapshot records 9,447,035 certified integers and contiguous prefix 9,362,734.

Batches 496–499 contain 16,384 complete, independently audited proofs and 1,428 new certifications, with no rejection or conflict. The index `work/main_v75_recovery1_batches_496_499_index.json` records per-batch hashes, PIDs, wall times, GP timings, and manifest links; its live snapshot has 9,449,086 certified integers and contiguous prefix 9,364,064. See Chinese theory sections 893–894, performance section 1010, and reproduction sections 9.220–9.221. The full range remains incomplete.

Batches 500–503 contain another 16,384 complete, independently audited proofs and exactly 1,000 net new certifications. Every batch contains 4,096 distinct integers. The index `work/main_v75_recovery1_batches_500_503_index.json` has SHA-256 `fe7ba30f94f8c102df4dbb4c1f12df3b3c5cee26a03db20a4d004bef8b691bed`; its live snapshot records 9,454,049 certified integers and contiguous prefix 9,371,625. The 23 non-cube good integers and 26 witnesses are unchanged. See Chinese theory section 895, performance section 1011, and reproduction section 9.222. The ten-million classification remains incomplete.

Batches 504–505 contain 8,192 independently audited proofs, with zero net additions and 4,096 deduplicated candidates in each batch. This reflects collection by other paths, not skipped validation. A direct queue measurement found that only about 1.38% of the main scheduler's pending integers were already globally certified, so the main scheduler was not restarted. In contrast, all one million integers from 8,000,000 through 8,999,999 were already certified, allowing the dedicated 16-worker mid-range scheduler to retire safely. Its GP processes have exited and no output was deleted; the classification comes from complete evidence, not termination. The retirement snapshot records 9,464,725 certified integers and contiguous prefix 9,398,030. See Chinese theory section 896, performance section 1012, and reproduction section 9.223.

The boundary integer 10000000 is now certified bad for the first time. It reduces to $`10\cdot100^3`$ and has a class-one number field; independent `bnfcertify` calls return 1 for both field initializations used by the proof and the Thue solver. The exhaustive search has an empty solution set, and the dedicated auditor checks the full branches, fast-field conditions, and all known witnesses. Its merge snapshot records 9,479,344 certified integers and contiguous prefix 9,411,078. Certifying the endpoint does not complete the full range.

Batches 506–513 contain 32,768 complete, independently audited proofs and 1,380 new certifications, with no rejection or conflict. Their per-batch evidence is indexed in `work/main_v75_recovery1_batches_506_509_index.json` and `work/main_v75_recovery1_batches_510_513_index.json`. See Chinese theory sections 897–898, performance section 1013, and reproduction sections 9.224–9.225.

The new GPU candidate has passed an independent audit. Its 21 moduli and `possiblem` implementation are identical to the old GPU filter, every GPU decision is checked by the original GP code, the difficult batch has identical solutions and branch counts to the original solver, and all 23 non-cube good integers and 26 witnesses are preserved. Earlier skipped trials, marker errors, stack inconsistencies, and multi-integer validator mistakes remain documented as failures rather than evidence. Only an isolated production pilot is authorized; the old GPU path remains in place and no universal speedup is claimed.

Batches 514–533 contain 81,920 independently audited proofs and 4,884 new certifications. The summary `work/main_v75_recovery1_batches_514_533_summary.json` has SHA-256 `e7f704ce9ddbf1d89898a4e9edb0d057e2f3676b390fa03796ac8528cee8c359`, with 9,523,024 certified integers and contiguous prefix 9,420,838 at its snapshot. There are no conflicts, but the ten-million classification is incomplete. See Chinese theory sections 899–900, performance section 1014, and reproduction sections 9.226–9.227.

The GPU candidate has passed production validation and started persistent work. A restricted `certificate-tag` option preserves the default filename while allowing the new path to write `fullgpubatchv75` directly into the standard GPU evidence tree without overwriting old proofs. The first tagged batch, 9516608–9516615, passed validation. Continuous collection merged it first, so the manual merge adds zero certifications; this is not missing evidence. The old GPU path continues, and no universal speedup is claimed.

Batches 514–541 contain 114,688 independently audited proofs and 7,245 new certifications. The summary `work/main_v75_recovery1_batches_514_541_summary.json` has SHA-256 `4176f5790890cff790ac52561df364dfb7664cf0bb0657a70f1b2a61f32797a8`, with 9,537,155 certified integers and contiguous prefix 9,420,838 at its snapshot. There are no conflicts, but the full range remains incomplete. See Chinese theory sections 901–902, performance section 1015, and reproduction sections 9.228–9.229.

The persistent GPU worker completed 56 proofs in its first seven batches, all independently validated. The global source audit confirms that every one of these 56 accepted proofs comes from `fullgpubatchv75`, so the new path is genuinely contributing evidence. A zero net addition in the later manual merge only means that continuous collection had already accepted these files; it does not imply failure or no contribution. The audit is `work/gpu_v75_first56_source_audit.json`, SHA-256 `0bde84eba22206857f2e68711aa0052dc23ffd81192a70641aa3b96ed2c9168d`.

Batches 514–545 contain 131,072 independently audited proofs and 8,928 new certifications. The summary `work/main_v75_recovery1_batches_514_545_summary.json` has SHA-256 `60d6fe96523b429fd2ba8e47a3fc59ffd6b4d404e8996ca979500fc105b7f076`, with 9,543,731 certified integers and contiguous prefix 9,420,838 at its snapshot. The full range remains incomplete. See Chinese theory sections 903–904, performance section 1016, and reproduction sections 9.230–9.231.

The integer 9420839 is certified bad for the first time. A scalar representative 21 forces a nontrivial common divisor of $`p`$ and $`q`$, excluding the $`D=21^3`$ orbit by coprimality, and the remaining exhaustive search has an empty solution set. The generic auditor checked the complete branches, number-field certification, scalar exclusion, and all known witnesses. Its merge snapshot records 9,557,523 certified integers and contiguous prefix 9,489,094; the prefix increase also includes concurrent searches, not only this proof.

Batches 514–553 contain 163,840 independently audited proofs and 10,810 new certifications. The summary `work/main_v75_recovery1_batches_514_553_summary.json` has SHA-256 `03377ccdf1a6e368a7afe0608cb50ddb401b90a505f6864a68e8b739ca6a5c58`, with 9,558,704 certified integers and contiguous prefix 9,489,094 at its snapshot. There are no conflicts, but the full range remains incomplete. See Chinese theory sections 905–906, performance section 1017, and reproduction sections 9.232–9.233.

Batches 514–557 contain 180,224 independently audited proofs and 11,195 new certifications. The summary `work/main_v75_recovery1_batches_514_557_summary.json` has SHA-256 `dce346f32d8f5b0d8d3ee1b894815782e52ff60e6ca44418d36b1ae44903e0cf`; its per-batch files, hashes, and snapshots are preserved.

Batches 514–561 contain 196,608 independently audited proof paths but 196,606 per-batch distinct integers, with 11,241 new certifications. Batches 559 and 561 each include two valid proof paths for 9516075, which must not be counted as two distinct integers. The summary `work/main_v75_recovery1_batches_514_561_summary.json` has SHA-256 `2cf1e2aa8793f428072e5cf3ccfc01be905cbbc27ac36b8b6013df3d8643e7db`, with 9,568,322 certified integers and contiguous prefix 9,517,800 at its snapshot.

The integer 9490499 is certified bad. Scalar 15 excludes the $`D=15^3`$ orbit by coprimality, and the exhaustive cubic-right-hand-side search has an empty solution set. The generic auditor checked number-field certification, all branches, and every known witness. This valid independent duplicate adds no new certification; its merge snapshot records 9,570,909 certified integers and contiguous prefix 9,519,010.

Batches 514–565 contain 212,992 independently audited proofs, 212,987 per-batch distinct integers, and 12,767 new certifications. Batches 562–564 also each contain two valid proof paths for 9516075. The summary `work/main_v75_recovery1_batches_514_565_summary.json` has SHA-256 `fa6282c3a27f5796c6202543c2f69e4e65b58b2776f4140b3a2a1356190fa21c`, with 9,574,093 certified integers and contiguous prefix 9,520,894 at its snapshot. The full ten-million range remains incomplete. See Chinese theory sections 907–908, performance section 1018, and reproduction sections 9.234–9.235.

Batches 514–569 contain 229,376 independently audited proofs, 229,369 per-batch distinct integers, and 14,719 new certifications. Batches 568 and 569 each contain two valid paths for 9530061. The three occurrences of the cubic case $`9528128=212^3`$ were independently checked by a complete scan. Batch 566's wrapper stopped only after successful proof validation and independent auditing because it compared an unrounded floating-point wall time with a three-decimal field. The original logs were preserved, and later batches used the same rounded value on both sides. The summary `work/main_v75_recovery1_batches_514_569_summary.json` has SHA-256 `211659298839ede9ab9d218a293bd96b3dff534e9671b3cf0140fa455f3afd31`, with 9,584,745 certified integers and contiguous prefix 9,533,104 at its snapshot. The full range remains incomplete. See Chinese theory section 909, performance section 1019, and reproduction section 9.236.

Batches 514–573 contain 245,760 independently audited proofs, 245,753 per-batch distinct integers, and 15,607 new certifications. Batches 570 and 572 each add zero net certifications, but all 4,096 distinct integers in each batch were individually validated; zero net additions are not skipped proofs. The summary `work/main_v75_recovery1_batches_514_573_summary.json` has SHA-256 `b4d9414dde1c5fac56376e83dadbbadf75d658a60d2db1fbdede4450fa53119e`, with 9,592,501 certified integers and contiguous prefix 9,540,772 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 910, performance section 1020, and reproduction section 9.237.

Batches 514–577 contain 262,144 independently audited proofs, 262,137 per-batch distinct integers, and 16,210 new certifications. Batch 574 adds zero net certifications, but every one of its 4,096 proofs was individually checked. The summary `work/main_v75_recovery1_batches_514_577_summary.json` has SHA-256 `6ed9d11f5c206c3180b941ff21f90250eaac1f8165339cf91b3ec6c5d45ee5b6`, with 9,597,869 certified integers and contiguous prefix 9,545,240 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 911, performance section 1021, and reproduction section 9.238.

Batches 514–581 contain 278,528 independently audited proofs, 278,521 per-batch distinct integers, and 16,988 new certifications. The summary `work/main_v75_recovery1_batches_514_581_summary.json` has SHA-256 `3e19bb34d29b4c1abb6e1c816f740c7c0ae25cecb09f0855ee7e31afb0019419`, with 9,603,908 certified integers and contiguous prefix 9,548,838 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 912, performance section 1022, and reproduction section 9.239.

Batches 514–585 contain 294,912 independently audited proofs, 294,905 per-batch distinct integers, and 17,305 new certifications. The summary `work/main_v75_recovery1_batches_514_585_summary.json` has SHA-256 `aed17e6ae35c98ae6b93f90a9e90742b58cc1432998b79a23aadd86d2562da82`, with 9,612,498 certified integers and contiguous prefix 9,558,862 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 913, performance section 1023, and reproduction section 9.240.

A fresh measurement of the actual main queue finds 392,612 pending entries, of which only 6,320 are already certified by other paths, a potential overlap of about 1.61%. This does not justify interrupting and restarting the productive scheduler, so it continues without a stop signal. The audit `work/main_v75_pending_overlap_audit_after585.json` has SHA-256 `641a97a2d86e599a0df8210bc85c1aebf2e0f63b0f982863b4447d4fe36650fd`; it is a performance decision, not a mathematical certificate. See Chinese theory section 914, performance section 1024, and reproduction section 9.241.

Batches 514–593 contain 327,680 independently audited proofs, 327,673 per-batch distinct integers, and 18,520 new certifications. The summary `work/main_v75_recovery1_batches_514_593_summary.json` has SHA-256 `3eec8502f947a25d5ea70a01e127c55e9238e0ec5817943c61015b5c833fec29`, with 9,622,099 certified integers and contiguous prefix 9,570,250 at its snapshot. The new `experiments/index_main_v75_batches.py` validates proofs, logs, audits, duplicate integers, and manifest links while generating indices; it does not alter the mathematical classifier. The full ten-million range remains incomplete. See Chinese theory section 915, performance section 1025, and reproduction section 9.242.

Batches 514–597 contain 344,064 independently audited proofs, 344,057 per-batch distinct integers, and 19,345 new certifications. The summary `work/main_v75_recovery1_batches_514_597_summary.json` has SHA-256 `5cb248456d5be3d54beec1b66b5391f2ffc06b63a3f84aa51381aaed017747d3`, with 9,627,018 certified integers and contiguous prefix 9,572,942 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 916, performance section 1026, and reproduction section 9.243.

Batches 514–601 contain 360,448 independently audited proofs, 360,441 per-batch distinct integers, and 20,041 new certifications. Batch 600 adds only one net certification, but all 4,096 proofs were independently checked. The summary `work/main_v75_recovery1_batches_514_601_summary.json` has SHA-256 `a04aa25b3ec10ecd220c7f2e452b3940da183eaf871afac1935adc006877b5c9`, with 9,631,210 certified integers and contiguous prefix 9,577,600 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 917, performance section 1027, and reproduction section 9.244.

Batches 514–605 contain 376,832 independently audited proofs, 376,825 per-batch distinct integers, and 21,288 new certifications. The summary `work/main_v75_recovery1_batches_514_605_summary.json` has SHA-256 `9b4b0590f0d9fb652f3aa1fce9500b99261fb958c2677407a077571a9e06a8ed`, with 9,638,700 certified integers and contiguous prefix 9,585,408 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 918, performance section 1028, and reproduction section 9.245.

The persistent GPU follow-up audit validates 305 complete proofs, 249 more than the first 56, with every action, clean log, and witness recomputed. Of these, 199 are currently adopted as `fullgpubatchv75` in the global evidence; the other 106 were already covered by other complete paths, and none is uncollected. The GPU timeout for 9566465 remains unresolved work, not a badness proof. The report `work/gpu_v75_persistent_followup_verification.json` has SHA-256 `7a6486a7329eeaf2826691a81e5cec34f9c95c3d50973bf1d5883402d9e6ce52`. See Chinese theory section 919, performance section 1029, and reproduction section 9.246.

Batches 514–609 contain 393,216 independently audited proofs, 393,209 per-batch distinct integers, and 22,105 new certifications. The summary `work/main_v75_recovery1_batches_514_609_summary.json` has SHA-256 `44b3415a375c4965037f49f6b9dff8e47c7353e63c88887b1e4da12d8a3115e0`, with 9,643,878 certified integers and contiguous prefix 9,587,968 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 920, performance section 1030, and reproduction section 9.247.

Batches 514–613 contain 409,600 independently audited proofs, 409,593 per-batch distinct integers, and 22,924 new certifications. The summary `work/main_v75_recovery1_batches_514_613_summary.json` has SHA-256 `d56cdc69f63b44422915f55464210027d48cfe8d2018ca09ec7fba87bb5a8fdd`, with 9,647,771 certified integers and contiguous prefix 9,595,902 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 921, performance section 1031, and reproduction section 9.248.

Batches 514–617 contain 425,984 independently audited proofs, 425,977 per-batch distinct integers, and 23,357 new certifications. Batch 617 adds zero net certifications, but all 4,096 proofs were independently checked. The summary `work/main_v75_recovery1_batches_514_617_summary.json` has SHA-256 `86eb23781518ee42f9484ee779551b29c83daa27a91544e8a8bb73df88c00cb1`, with 9,652,532 certified integers and contiguous prefix 9,599,770 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 922, performance section 1032, and reproduction section 9.249.

Batches 514–621 contain 442,368 independently audited proofs, 442,361 per-batch distinct integers, and 23,946 new certifications. The summary `work/main_v75_recovery1_batches_514_621_summary.json` has SHA-256 `335fec69ed705bc29da6bc7cdaff44b60fd5fcedc6d1d771f3f4a0b0f1e210a4`, with 9,656,630 certified integers and contiguous prefix 9,602,628 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 923, performance section 1033, and reproduction section 9.250.

Batches 514–625 contain 458,752 independently audited proofs, 458,745 per-batch distinct integers, and 24,479 new certifications. Batch 625 adds zero net certifications, but all 4,096 proofs were independently checked. The summary `work/main_v75_recovery1_batches_514_625_summary.json` has SHA-256 `42ef6cdeedbc10aea1b8ced0b06344e6c0f0481648b4533aef6959827a6afd50`, with 9,660,097 certified integers and contiguous prefix 9,609,136 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 924, performance section 1034, and reproduction section 9.251.

Batches 514–629 contain 475,136 independently audited proofs, 475,129 per-batch distinct integers, and 25,593 new certifications. The summary `work/main_v75_recovery1_batches_514_629_summary.json` has SHA-256 `83561d4fea2e9f04c50ea55fb96c05ac8a6f681300dcf21c1a66a386c2985084`, with 9,664,683 certified integers and contiguous prefix 9,612,202 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 925, performance section 1035, and reproduction section 9.252.

Batches 514–633 contain 491,520 independently audited proofs, 491,513 per-batch distinct integers, and 26,614 new certifications. The summary `work/main_v75_recovery1_batches_514_633_summary.json` has SHA-256 `195de3e21bb50f3ba7ff2eb78a757c2591b74b94280acb9e395385432720bfa7`, with 9,668,620 certified integers and contiguous prefix 9,615,064 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 926, performance section 1036, and reproduction section 9.253.

Batches 514–637 contain 507,904 independently audited proofs, 507,897 per-batch distinct integers, and 27,382 new certifications. The summary `work/main_v75_recovery1_batches_514_637_summary.json` has SHA-256 `b24be2224a699ba010079274d5efd81ce25f28a1cc9b601a023e3ca9f6959978`, with 9,672,508 certified integers and contiguous prefix 9,619,090 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 927, performance section 1037, and reproduction section 9.254.

Batches 514–641 contain 524,288 independently audited proofs, 524,281 per-batch distinct integers, and 27,674 new certifications. Batch 641 adds zero net certifications, but all 4,096 proofs were independently checked. The summary `work/main_v75_recovery1_batches_514_641_summary.json` has SHA-256 `0656befe5745802d560fc4465dfc8308f821ea7b4889003f0e2309025ec998c2`, with 9,673,839 certified integers and contiguous prefix 9,641,296 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 928, performance section 1038, and reproduction section 9.255.

Batches 514–649 contain 557,056 independently audited proofs, 557,046 per-batch distinct integers, and 30,407 new certifications. Batches 642–644 each contain two complete badness proofs for 9640376, without counting that integer twice. The summary `work/main_v75_recovery1_batches_514_649_summary.json` has SHA-256 `bfd671633867eb02e9d6b13cb38ddbe510db261202ae2f83917de4f57bf2f62a`, with 9,682,733 certified integers and contiguous prefix 9,648,000 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 929, performance section 1039, and reproduction section 9.256.

A new queue measurement finds 326,867 pending entries, of which only 4,296 are already certified by other paths, a potential overlap of about 1.31%. The productive scheduler continues without a restart. The report `work/main_v75_pending_overlap_audit_after641.json` has SHA-256 `fbc48bde5ba064c3809e45771d6081653aa5747532e1dd53be8bc6cf51890193`; it is a performance decision, not a mathematical certificate. See Chinese theory section 930, performance section 1040, and reproduction section 9.257.

Batches 514–653 contain 573,440 independently audited proofs, 573,430 per-batch distinct integers, and 31,606 new certifications. The summary `work/main_v75_recovery1_batches_514_653_summary.json` has SHA-256 `a76d4e45f6daa9c6549446029b8e706e8c735223de58e3256c226b73e9efff55`, with 9,689,329 certified integers and contiguous prefix 9,653,546 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 931, performance section 1041, and reproduction section 9.258.

Batches 514–657 contain 589,824 independently audited proofs, 589,814 per-batch distinct integers, and 32,725 new certifications. The summary `work/main_v75_recovery1_batches_514_657_summary.json` has SHA-256 `501ce908876f9f377ec0aee576171076e77fe868d40f83e1a8cb18fb0f5fc37d`, with 9,693,728 certified integers and contiguous prefix 9,656,064 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 932, performance section 1042, and reproduction section 9.259.

Batches 514–661 contain 606,208 independently audited proofs, 606,198 per-batch distinct integers, and 33,724 new certifications. The independent complete scan for $`9663597=213^3`$ has an empty solution set, so this cubic integer is bad, not a new good integer. There remain 23 non-cube good integers and 26 witness rows. The summary `work/main_v75_recovery1_batches_514_661_summary.json` has SHA-256 `38b7dec1cf58730e47c0fe20f10514776f4b4cd39779c47ff895222a8bca36d5`, with 9,697,417 certified integers and contiguous prefix 9,662,310 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 933, performance section 1043, and reproduction section 9.260.

Batches 514–665 contain 622,592 independently audited proofs, 622,582 per-batch distinct integers, and 34,117 new certifications. Batches 662–665 each independently confirm that $`9663597=213^3`$ has an empty solution set, so it is bad. The summary `work/main_v75_recovery1_batches_514_665_summary.json` has SHA-256 `e157a2e20b2498b12f3c4ea0b9f6bfa1dc5e637e59faef3c7e134ae8138232ba`, with 9,702,129 certified integers and contiguous prefix 9,666,428 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 934, performance section 1044, and reproduction section 9.261.

Batches 514–669 contain 638,976 independently audited proofs, 638,966 per-batch distinct integers, and 34,983 new certifications. The summary `work/main_v75_recovery1_batches_514_669_summary.json` has SHA-256 `c713fc7944e3ce239ddeaea5a9249d9911526c104b61282ab9e22a44ff9422c9`, with 9,705,874 certified integers and contiguous prefix 9,668,722 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 935, performance section 1045, and reproduction section 9.262.

Batches 514–673 contain 655,360 independently audited proofs, 655,350 per-batch distinct integers, and 35,738 new certifications. Batch 673 adds zero net certifications, but all 4,096 proofs were independently checked. The summary `work/main_v75_recovery1_batches_514_673_summary.json` has SHA-256 `141ad7241fa90f5f5f5777224db8ff6a4dfdcf77fd31047c2f6e723cd701730e`, with 9,710,115 certified integers and contiguous prefix 9,673,984 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 936, performance section 1046, and reproduction section 9.263.

Batches 514–677 contain 671,744 independently audited proofs, 671,734 per-batch distinct integers, and 36,388 new certifications. The summary `work/main_v75_recovery1_batches_514_677_summary.json` has SHA-256 `4f11467ed99a76fba6251850b46aecb07ce1c07c0e0ea7dd8c23f48220dce790`, with 9,713,461 certified integers and contiguous prefix 9,678,088 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 937, performance section 1047, and reproduction section 9.264.

Batches 514–681 contain 688,128 independently audited proofs, 688,116 per-batch distinct integers, and 37,145 new certifications. Batches 680 and 681 each contain two complete badness proofs for 9682369, without counting that integer twice. The summary `work/main_v75_recovery1_batches_514_681_summary.json` has SHA-256 `7bad6128290efbc2876924a6075feefda3f5d63dbcb6d5eddd3a3528af28dd45`, with 9,718,043 certified integers and contiguous prefix 9,681,336 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 938, performance section 1048, and reproduction section 9.265.

Batches 514–685 contain 704,512 independently audited proofs, 704,499 per-batch distinct integers, and 38,382 new certifications. Batch 682 again validates both badness proofs for 9682369 and has 4,095 distinct integers. The summary `work/main_v75_recovery1_batches_514_685_summary.json` has SHA-256 `5c81b5ec56f4e415439516c3ca3afdb6d62457fa18c062c195d64bb10a767b59`, with 9,722,637 certified integers and contiguous prefix 9,686,400 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 939, performance section 1049, and reproduction section 9.266.

Batches 514–689 contain 720,896 independently audited proofs, 720,883 per-batch distinct integers, and 39,351 new certifications. The summary `work/main_v75_recovery1_batches_514_689_summary.json` has SHA-256 `c3731e793d7edd84c2ee1c53800881c73baef65535c2bc7564483b0d9529030f`, with 9,726,583 certified integers and contiguous prefix 9,690,730 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 940, performance section 1050, and reproduction section 9.267.

Batches 514–693 contain 737,280 independently audited proofs, 737,267 per-batch distinct integers, and 40,672 new certifications. The summary `work/main_v75_recovery1_batches_514_693_summary.json` has SHA-256 `749460a532a929c16288b14836930d186e3381eb5f8daa68f6c829d9f2fae2bb`, with 9,731,530 certified integers and contiguous prefix 9,694,748 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 941, performance section 1051, and reproduction section 9.268.

Batches 514–697 contain 753,664 independently audited proofs, 753,651 per-batch distinct integers, and 41,858 new certifications. The summary `work/main_v75_recovery1_batches_514_697_summary.json` has SHA-256 `df58aebc2e2427c70680fbd299c8146dac60703dcee19e582c6186ac370eed9d`, with 9,736,021 certified integers and contiguous prefix 9,698,540 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 942, performance section 1052, and reproduction section 9.269.

Batches 514–701 contain 770,048 independently audited proofs, 770,035 per-batch distinct integers, and 43,047 new certifications. The summary `work/main_v75_recovery1_batches_514_701_summary.json` has SHA-256 `8be2c8ebbeb9b781bd930dfc6799f132c46fdf2ca3d207745ea8713bd1bb5a38`, with 9,740,088 certified integers and contiguous prefix 9,704,000 at its snapshot. The full ten-million range remains incomplete. The new `experiments/run_main_v75_batch_group.py` parameterizes acceptance, independent auditing, and indexing without modifying original proofs. See Chinese theory section 943, performance section 1053, and reproduction section 9.270.

Batches 514–705 contain 786,432 independently audited proofs, 786,419 per-batch distinct integers, and 43,608 new certifications. The summary `work/main_v75_recovery1_batches_514_705_summary.json` has SHA-256 `5c70fe9c51987105a0b6c5203366d6a5fa0ee4f4b8fa7dcb700d809694a41d1e`, with 9,744,388 certified integers and contiguous prefix 9,708,312 at its snapshot. The full ten-million range remains incomplete. The parameterized continuation tool passed these four batches in actual production. See Chinese theory section 944, performance section 1054, and reproduction section 9.271.

Batches 514–709 contain 802,816 independently audited proofs, 802,803 per-batch distinct integers, and 44,748 new certifications. The summary `work/main_v75_recovery1_batches_514_709_summary.json` has SHA-256 `4453787eab2ccab70bb8598ddc63b1fc58f385843c4fce07bd04767136d469ff`, with 9,750,025 certified integers and contiguous prefix 9,710,976 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 945, performance section 1055, and reproduction section 9.272.

Batches 514–717 contain 835,584 independently audited proofs, 835,571 per-batch distinct integers, and 46,238 new certifications. The summary `work/main_v75_recovery1_batches_514_717_summary.json` has SHA-256 `70e2682fb33aed32e54e9e29463ca0b1f482c5f1161dad8aeb4ed4147fc50fc6`, with 9,755,333 certified integers and contiguous prefix 9,719,428 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 946, performance section 1056, and reproduction section 9.273.

Batches 514–725 contain 868,352 independently audited proofs, 868,339 per-batch distinct integers, and 48,031 new certifications. The summary `work/main_v75_recovery1_batches_514_725_summary.json` has SHA-256 `9ff8d8c2d8acfd8ab20284412200b755b179c6aa7dafda2262077b1347700256`, with 9,761,157 certified integers and contiguous prefix 9,723,070 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 947, performance section 1057, and reproduction section 9.274.

Batches 514–733 contain 901,120 independently audited proofs, 901,107 per-batch distinct integers, and 49,640 new certifications. The summary `work/main_v75_recovery1_batches_514_733_summary.json` has SHA-256 `9087d3c74db9ef9aed98b79e1eb2d46f09cc73190ba3562de999130c4b4280c2`, with 9,767,102 certified integers and contiguous prefix 9,729,610 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 948, performance section 1058, and reproduction section 9.275.

The new `experiments/audit_final_source_hashes.py` fixes a checkpoint snapshot, reparses every selected adopted proof, and verifies its proof hash, log hash, and complete status; source-file existence alone is not treated as a hash audit. Real one-record and 4,096-record pilots passed. The latter report has SHA-256 `76f80ec5088762f647ddea3cd268855ace1ac7f6d0c0a2cb600b3f34317614e7` and is explicitly not a whole-range certificate. Final mode rejects incomplete coverage and a changing checkpoint, and does not export final lists before closure. See Chinese theory section 949, performance section 1059, reproduction section 9.276, and the last section of the evidence schema.

Batches 514–741 contain 933,888 independently audited proofs, 933,875 per-batch distinct integers, and 50,449 new certifications. The summary `work/main_v75_recovery1_batches_514_741_summary.json` has SHA-256 `96c6d209c9bda59e10ae4c7cc4d2092e8ccb96a483ab24469566d1669ac4f88a`, with 9,772,193 certified integers and contiguous prefix 9,735,442 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 950, performance section 1060, and reproduction section 9.277. Documentation checks and the SHA-256 verification of 23,471 tracked project files passed after this update; changing raw evidence under `work` is instead handled by batch acceptance and the append-chain audit, not by static checksums.

Batches 514–749 contain 966,656 independently audited proofs, 966,643 per-batch distinct integers, and 51,816 new certifications. The summary `work/main_v75_recovery1_batches_514_749_summary.json` has SHA-256 `8457c747d5a11d582122a053ce8c58e0df384c6926c7f29f761cbc330a2c1916`, with 9,778,497 certified integers and contiguous prefix 9,743,396 at its snapshot. The full ten-million range remains incomplete. Batch 742 adds zero net certifications but all 4,096 proofs were independently checked. See Chinese theory section 951, performance section 1061, and reproduction section 9.278.

Batches 514–757 contain 999,424 independently audited proofs, 999,411 per-batch distinct integers, and 52,808 new certifications. The summary `work/main_v75_recovery1_batches_514_757_summary.json` has SHA-256 `bcb29a3a6f7966edad38e70dba71a01e55b341efd7564761b10bc62356e05a05`, with 9,782,066 certified integers and contiguous prefix 9,747,328 at its snapshot. The full ten-million range remains incomplete. Batches 755–757 each add zero net certifications, but all 4,096 proofs in each batch were independently checked. See Chinese theory section 952, performance section 1062, and reproduction section 9.279.

The final source auditor now supports selecting the tail of a fixed checkpoint. Real tail-one, tail-4096, and prefix-one audits all passed proof, log-hash, and status checks. The tail-4096 report `work/global_evidence_source_audit_tail_4096_v2.json` has SHA-256 `dae48a233ec31ef533808efe7175ac6a2d3db0a7835bf89d233aafc502b08255` and remains a partial audit. Of 212,948 pending main-queue entries, 2,030 are already certified elsewhere, a potential overlap of about 0.953284%, so the current scheduler continues. See Chinese theory section 953, performance section 1063, reproduction section 9.280, and the evidence schema.

Batches 514–765 contain 1,032,192 independently audited proofs, 1,032,179 per-batch distinct integers, and 55,108 new certifications. The summary `work/main_v75_recovery1_batches_514_765_summary.json` has SHA-256 `648370dc77c73b95a15cbf6d0bdfe8c5e692ba3d0ba025f67bf9adf99eee6beb`, with 9,789,912 certified integers and contiguous prefix 9,770,736 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 954, performance section 1064, and reproduction section 9.281. Following the prefix/tail pilots and export-field review, documentation checks and SHA-256 verification of 23,523 tracked project files passed.

Batches 514–773 contain 1,064,960 independently audited proofs, 1,064,947 per-batch distinct integers, and 57,418 new certifications. The summary `work/main_v75_recovery1_batches_514_773_summary.json` has SHA-256 `53cfac4eccec55463807ed3924c5a5e102fe447e4e8ae08b6361b9100ad55bef`, with 9,799,631 certified integers and contiguous prefix 9,776,590 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 955, performance section 1065, and reproduction section 9.282.

Batches 514–781 contain 1,097,728 independently audited proofs, 1,097,715 per-batch distinct integers, and 58,626 new certifications. The summary `work/main_v75_recovery1_batches_514_781_summary.json` has SHA-256 `7cca8bd0aa2076049b360bf31c30445efcaa3b033fba34c0c36ef73c829e6db1`, with 9,805,189 certified integers and contiguous prefix 9,785,902 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 956, performance section 1066, and reproduction section 9.283. Documentation checks pass; `make review` still needs to be rerun after generating the historical archive `certificates/search_index.tsv.gz`, so release review is not claimed complete.

Batches 514–789 contain 1,130,496 independently audited proofs, 1,130,483 per-batch distinct integers, and 60,687 new certifications. The summary `work/main_v75_recovery1_batches_514_789_summary.json` has SHA-256 `e917909fd69576c87c986da36132cc6de9bae404be83cce4839b573554c5e31a`, with 9,811,009 certified integers and contiguous prefix 9,789,862 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 957, performance section 1067, and reproduction section 9.284.

Batches 514–797 contain 1,163,264 independently audited proofs, 1,163,251 per-batch distinct integers, and 63,154 new certifications. The summary `work/main_v75_recovery1_batches_514_797_summary.json` has SHA-256 `55f54d4b9bde7ae05ec2452b4e066412e0c28a7e28973839422f38f9d2213148`, with 9,818,079 certified integers and contiguous prefix 9,799,032 at its snapshot. The full ten-million range remains incomplete. Batches 795–797 each independently validate the witness for $`9800344=214^3`$, an already known cubic good integer, not a new non-cubic good integer. `make cube-check` passes. See Chinese theory section 958, performance section 1068, and reproduction section 9.285.

Batches 514–805 contain 1,196,032 independently audited proofs, 1,196,019 per-batch distinct integers, and 64,955 new certifications. The summary `work/main_v75_recovery1_batches_514_805_summary.json` has SHA-256 `8caba1838100ca8e2213034a149d5c1f4e6799bf889ebe6a7ae226a715e2c01f`, with 9,823,997 certified integers and contiguous prefix 9,802,252 at its snapshot. The full ten-million range remains incomplete. Batches 798 and 800 independently revalidate the same cubic good witness, with no new non-cubic good integer. See Chinese theory section 959, performance section 1069, and reproduction section 9.286.

Batches 514–813 contain 1,228,800 independently audited proofs, 1,228,787 per-batch distinct integers, and 66,489 new certifications. The summary `work/main_v75_recovery1_batches_514_813_summary.json` has SHA-256 `0adb5fc00d065958010f4f409183957fa5abd91b4c0a74857ded518cb210d0e6`, with 9,828,703 certified integers and contiguous prefix 9,807,750 at its snapshot. The full ten-million range remains incomplete. Three hundred is the proof-batch count, not the number of distinct integers. See Chinese theory section 960, performance section 1070, and reproduction section 9.287.

Batches 514–821 contain 1,261,568 independently audited proofs, 1,261,555 per-batch distinct integers, and 68,440 new certifications. The summary `work/main_v75_recovery1_batches_514_821_summary.json` has SHA-256 `f95a4f1bcb3927a113556af05d5cbfe174b40d24de6e919e116a63267cfcf250`, with 9,834,939 certified integers and contiguous prefix 9,814,222 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 961, performance section 1071, and reproduction section 9.288.

Batches 514–829 contain 1,294,336 independently audited proofs, 1,294,323 per-batch distinct integers, and 69,330 new certifications. The summary `work/main_v75_recovery1_batches_514_829_summary.json` has SHA-256 `3365faec6b42b4ef5d2323300fb43ed025bbd5bb8f15b331ebca6c2ccdb7a082`, with 9,839,780 certified integers and contiguous prefix 9,817,672 at its snapshot. The full ten-million range remains incomplete. Batches 826 and 827 add zero net certifications but all proofs are independently checked. See Chinese theory section 962, performance section 1072, and reproduction section 9.289.

Batches 514–837 contain 1,327,104 independently audited proofs, 1,327,091 per-batch distinct integers, and 72,270 new certifications. The summary `work/main_v75_recovery1_batches_514_837_summary.json` has SHA-256 `1ffb775549ec4b66de74429f1a3fe0a4d74f67fecd801ef3a5f92245e1542314`, with 9,845,598 certified integers and contiguous prefix 9,826,000 at its snapshot. The full ten-million range remains incomplete. See Chinese theory section 963, performance section 1073, and reproduction section 9.290.


Batches 514–845 contain 1,359,872 independently audited proof paths, 1,359,859 per-batch distinct integers, and 73,344 new certifications. The summary `work/main_v75_recovery1_batches_514_845_summary.json` has SHA-256 `abf8e9a70482e2c2487a80ecb705ec5486e2be94af5be6d15be47859c5a5e5cb`, with 9,851,001 certified integers and contiguous prefix 9,828,498 at its snapshot. Batches 838–845 contain 32,768 complete proofs and 1,074 new certifications; batch 841 adds zero net certifications because other paths were collected first, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 964, performance section 1074, and reproduction section 9.291.


Batches 514–853 contain 1,392,640 independently audited proof paths, 1,392,627 per-batch distinct integers, and 75,007 new certifications. The summary `work/main_v75_recovery1_batches_514_853_summary.json` has SHA-256 `5d44520bfbb9715773ea29347659cf8ec33983caff3739e4156e63af07e8a86b`, with 9,856,605 certified integers and contiguous prefix 9,837,912 at its snapshot. Batches 846–853 contain 32,768 complete proofs and 1,663 new certifications. Batch 853 adds only five net certifications because other paths were collected first, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 965, performance section 1075, and reproduction section 9.292.


Batches 514–861 contain 1,425,408 independently audited proof paths, 1,425,395 per-batch distinct integers, and 75,714 new certifications. The summary `work/main_v75_recovery1_batches_514_861_summary.json` has SHA-256 `a30858c6318926f3584182b136df8850eb590b20dffb777a99dc92588496833d`, with 9,862,987 certified integers and contiguous prefix 9,842,133 at its snapshot. Batches 854–861 contain 32,768 complete proofs and 707 new certifications; batches 854 and 860 add zero net certifications, but all 4,096 proofs in each were independently checked. A fresh queue measurement finds 2,118 of 138,627 pending entries already certified elsewhere, about 1.527841%, so the productive scheduler continues without a restart. The full ten-million range remains incomplete. See Chinese theory section 966, performance section 1076, and reproduction section 9.293.


Batches 514–869 contain 1,458,176 independently audited proof paths, 1,458,163 per-batch distinct integers, and 77,204 new certifications. The summary `work/main_v75_recovery1_batches_514_869_summary.json` has SHA-256 `50d1c0bbe797e959fae9259540d9347cf94f2f2d52e878f66e9ba35def824db8`, with 9,869,125 certified integers and contiguous prefix 9,850,286 at its snapshot. Batches 862–869 contain 32,768 complete proofs and 1,490 new certifications. Batch 865 adds zero net certifications, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 967, performance section 1077, and reproduction section 9.294.


Batches 514–877 contain 1,490,944 independently audited proof paths, 1,490,931 per-batch distinct integers, and 79,122 new certifications. The summary `work/main_v75_recovery1_batches_514_877_summary.json` has SHA-256 `8cf8c18a2acc790f83decbefd8eb65d592c81c2be1bc311623a808c0bc458ace`, with 9,874,220 certified integers and contiguous prefix 9,854,208 at its snapshot. Batches 870–877 contain 32,768 complete proofs and 1,918 new certifications. A separate fixed-snapshot audit reparsed 4,096 tail adopted records and verified their statuses, clean logs, and proof/log hashes; its report `work/global_evidence_source_audit_tail_4096_v3.json` has SHA-256 `eef709b6c34ccfc7358a9542ac3751866377886c0b10c7a4f99e0eadc9949520`. This is only a partial audit, not a whole-range certificate. The full ten-million range remains incomplete. See Chinese theory section 968, performance section 1078, and reproduction section 9.295.


Batches 514–885 contain 1,523,712 independently audited proof paths, 1,523,699 per-batch distinct integers, and 80,631 new certifications. The summary `work/main_v75_recovery1_batches_514_885_summary.json` has SHA-256 `5f564c236e4980c38219f5e6192a7507e8e7e6ddba5de3601ad9e877f6d8db5e`, with 9,878,799 certified integers and contiguous prefix 9,856,418 at its snapshot. Batches 878–885 contain 32,768 complete proofs and 1,509 new certifications. Batch 881 adds only one net certification, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 969, performance section 1079, and reproduction section 9.296.


Batches 514–893 contain 1,556,480 independently audited proof paths, 1,556,467 per-batch distinct integers, and 82,521 new certifications. Batches 886–893 contribute 32,768 proofs and 1,890 new certifications; their summary SHA-256 is `6fddb62ca5b53e45b11eae3db3ae6f1a4a8ee0562c406ca1ef72706fee90192c`. A subsequent ordinal typo was stopped after batch 894 had already been accepted and independently audited, before batch 895 began. All 4,096 proofs were preserved, with 165 new certifications and no rewritten raw evidence. The summary `work/main_v75_recovery1_batches_514_894_summary.json` has SHA-256 `ce39db570911813d044c547f1d3a6a3bbc6f4b47270d46c749d77b8c53db8546`, with 9,888,694 certified integers and contiguous prefix 9,868,196. The continuation tool now rejects duplicate ordinals before acceptance, and batches 895–901 have resumed. The full ten-million range remains incomplete. See Chinese theory section 970, performance section 1080, and reproduction section 9.297.


Batches 514–901 contain 1,589,248 independently audited proof paths, 1,589,235 per-batch distinct integers, and 83,484 new certifications. The summary `work/main_v75_recovery1_batches_514_901_summary.json` has SHA-256 `b94281702ec80b7ea401c8cc61aeaa86d6ac4265de9e8aa907b7d702cc0d327b`, with 9,890,808 certified integers and contiguous prefix 9,871,540 at its snapshot. Batches 895–901 contain 28,672 complete proofs and 798 new certifications. Batches 896, 900, and 901 each add zero net certifications, but all 4,096 proofs in each were independently checked. SHA-256 verification passed for 23,731 tracked project files. The full ten-million range remains incomplete. See Chinese theory section 971, performance section 1081, and reproduction section 9.298.


Batches 514–909 contain 1,622,016 independently audited proof paths, 1,622,003 per-batch distinct integers, and 85,670 new certifications. The summary `work/main_v75_recovery1_batches_514_909_summary.json` has SHA-256 `f98e21a9f9095ce9edfc2d4098cf3b5eeda60877241cbe238d514ed214ddcba0`, with 9,896,666 certified integers and contiguous prefix 9,893,730 at its snapshot. Batches 902–909 contain 32,768 complete proofs and 2,186 new certifications. A fresh queue measurement finds only 1 of 104,566 pending entries already certified elsewhere, a potential overlap of about 0.000956334%, so the scheduler continues without a restart. The full ten-million range remains incomplete. See Chinese theory section 972, performance section 1082, and reproduction section 9.299.


Batches 514–917 contain 1,654,784 independently audited proof paths, 1,654,771 per-batch distinct integers, and 87,304 new certifications. The summary `work/main_v75_recovery1_batches_514_917_summary.json` has SHA-256 `09f6ea66ff4e16ff873f070633e0cdb8140a94865f56a382a19b263e5adc04b6`, with 9,902,408 certified integers and contiguous prefix 9,897,454 at its snapshot. Batches 910–917 contain 32,768 complete proofs and 1,634 new certifications. A separate fixed-snapshot audit reparsed 4,096 tail adopted records and verified their statuses, clean logs, and proof/log hashes; its report `work/global_evidence_source_audit_tail_4096_v4.json` has SHA-256 `39c331d04c5c0ccb8af79a00ed7d63924d1e9fdf24ae57c2f5a5808e6211c46b`. The checkpoint remained unchanged, but this is only a partial audit. The full ten-million range remains incomplete. See Chinese theory section 973, performance section 1083, and reproduction section 9.300.


Batches 514–925 contain 1,687,552 independently audited proof paths, 1,687,539 per-batch distinct integers, and 89,523 new certifications. The summary `work/main_v75_recovery1_batches_514_925_summary.json` has SHA-256 `d335a877dc3421b76977bd9eee84101095217b8ddb1fd36e2554d0cfa0e1599f`, with 9,909,148 certified integers and contiguous prefix 9,904,206 at its snapshot. Batches 918–925 contain 32,768 complete proofs and 2,219 new certifications. Batch 923 adds only 34 net certifications, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 974, performance section 1084, and reproduction section 9.301.


Batches 514–933 contain 1,720,320 independently audited proof paths, 1,720,307 per-batch distinct integers, and 91,407 new certifications. The summary `work/main_v75_recovery1_batches_514_933_summary.json` has SHA-256 `3302a9ffafd6ad61528c87daf0a0532e8ba09576713ea9d979d2d20fd8aa5f08`, with 9,915,060 certified integers and contiguous prefix 9,908,542 at its snapshot. Batches 926–933 contain 32,768 complete proofs and 1,884 new certifications. Batch 932 adds only 19 net certifications, but all 4,096 proofs were independently checked. `make cube-check` passes. A later review corrects the earlier search note: the search mistakenly anchored `n=` at the start of a line, whereas cube-table lines begin with `m=`. The witness for $`215^3=9938375`$ was already present; the counts of 142 cubic good integers and 166 good integers overall are unchanged. The full ten-million range remains incomplete. See Chinese theory section 975, performance section 1085, and reproduction section 9.302.


Batches 514–941 contain 1,753,088 independently audited proof paths, 1,753,075 per-batch distinct integers, and 93,550 new certifications. The summary `work/main_v75_recovery1_batches_514_941_summary.json` has SHA-256 `92e9718797b55a9b117be8ae4c7a6f797ed22bc667c1a3c8eee0827ddb1a39ef`, with 9,922,522 certified integers and contiguous prefix 9,918,270 at its snapshot. Batches 934–941 contain 32,768 complete proofs and 2,143 new certifications. Batch 939 adds zero net certifications, but all 4,096 proofs were independently checked. A separate fixed-snapshot audit reparsed 4,096 tail adopted records and verified their statuses, clean logs, and proof/log hashes; its report `work/global_evidence_source_audit_tail_4096_v6.json` has SHA-256 `715f36bab04e8216050689df948fa56b01f187c733242c180b05270609943abf`. This is only a partial audit, not a whole-range certificate. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 976, performance section 1086, and reproduction section 9.303.


Batches 514–949 contain 1,785,856 independently audited proof paths, 1,785,843 per-batch distinct integers, and 94,908 new certifications. The summary `work/main_v75_recovery1_batches_514_949_summary.json` has SHA-256 `77ac5ef74a791f84086301f2808c3cd7146f97cda0dc23811364e6c4b375a0e7`, with 9,931,587 certified integers and contiguous prefix 9,928,812 at its snapshot. Batches 942–949 contain 32,768 complete proofs and 1,358 new certifications. Batch 949 adds zero net certifications, but all 4,096 proofs were independently checked. Documentation checks and SHA-256 verification of 23,831 tracked project files passed in a stable interval between acceptance groups; this does not replace the dynamic evidence audits. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 977, performance section 1087, and reproduction section 9.304.


Batches 514–957 contain 1,818,624 independently audited proof paths, 1,818,611 per-batch distinct integers, and 96,315 new certifications. The summary `work/main_v75_recovery1_batches_514_957_summary.json` has SHA-256 `57bbf4a5abbd9bab180bf3afdbda2a3a51bb3d3a59317c40e0255fb4006144f6`, with 9,938,734 certified integers and contiguous prefix 9,933,840 at its snapshot. Batches 950–957 contain 32,768 complete proofs and 1,407 new certifications. Batch 957 independently reconfirms the existing witness for $`9938375=215^3`$, not a new good integer; the earlier search error has been corrected, and the total remains 166 good integers. A fixed-snapshot audit of 4,096 tail adopted records passed, with report `work/global_evidence_source_audit_tail_4096_v7.json` SHA-256 `8e5a2d910d9f903c3f52a252e3ef57d1b95c84991324272ed1bc3f3858070a1b`; it remains a partial audit. The full ten-million range remains incomplete. See Chinese theory section 978, performance section 1088, and reproduction section 9.305.


Batches 514–965 contain 1,851,392 independently audited proof paths, 1,851,379 per-batch distinct integers, and 98,233 new certifications. The summary `work/main_v75_recovery1_batches_514_965_summary.json` has SHA-256 `b5ac8582ac533438530c9858f353649713acdffa7fcb18626e02e505c4c6bce1`, with 9,944,277 certified integers and contiguous prefix 9,941,440 at its snapshot. Batches 958–965 contain 32,768 complete proofs and 1,918 new certifications. Batch 963 adds zero net certifications, but all 4,096 proofs were independently checked. Batches 958 and 959 reconfirm the same existing cubic witness, without increasing the number of good integers. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 979, performance section 1089, and reproduction section 9.306.


Source audit v8 checked 4,096 tail adopted records. Its report `work/global_evidence_source_audit_tail_4096_v8.json` has SHA-256 `2b7f04f14e4469cae1c3c5dd61ff49de77f2028d3a82218da2a3f3f34629f7cb`, with 9,952,519 certified integers and contiguous prefix 9,947,448 in the fixed snapshot. Every selected proof and log hash passed; this remains a partial audit. A separate read-only test also confirms that normalized `lookup_n()` fields differ in type from the raw chain fields expected by `audit_record()`. Using the actual raw format, the adopted record for 9938375 matches completely, with no change to production code or evidence. Documentation checks and SHA-256 verification of 23,863 tracked project files passed. See Chinese theory section 980, performance section 1090, reproduction section 9.307, and the final evidence-schema sections.


Batches 514–973 contain 1,884,160 independently audited proof paths, 1,884,147 per-batch distinct integers, and 100,148 new certifications. The summary `work/main_v75_recovery1_batches_514_973_summary.json` has SHA-256 `e084511dc8960c01b3597ec190a698e1113ca873c90d545dc289156978ed6ec6`, with 9,956,994 certified integers and contiguous prefix 9,954,096 at its snapshot. Batches 966–973 contain 32,768 complete proofs and 1,915 new certifications. Batch 972 adds only one net certification, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 981, performance section 1091, and reproduction section 9.308.


Source audit v9 checked 4,096 tail adopted records. Its report `work/global_evidence_source_audit_tail_4096_v9.json` has SHA-256 `469dc552cde25c05bcacf7d00bdfeec6e02434c25ef2791d602378e60766b354`, with 9,962,864 certified integers and contiguous prefix 9,957,880 in the fixed snapshot. Every selected proof and log hash passed, and the checkpoint remained unchanged throughout; this remains a partial audit. The historical-archive and release-review entry points have been checked, but they will only run after full-range closure. See Chinese theory section 982, performance section 1092, reproduction section 9.309, and the final evidence-schema section.


Batches 514–981 contain 1,916,928 independently audited proof paths, 1,916,915 per-batch distinct integers, and 101,629 new certifications. The summary `work/main_v75_recovery1_batches_514_981_summary.json` has SHA-256 `7f727159ef90fac01528466caf662a2c3c0aee48433d1459906a87b37758577a`, with 9,968,001 certified integers and contiguous prefix 9,964,672 at its snapshot. Batches 974–981 contain 32,768 complete proofs and 1,481 new certifications. Batch 976 adds only two net certifications, but all 4,096 proofs were independently checked. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 983, performance section 1093, and reproduction section 9.310.


Source audit v10 checked 4,096 tail adopted records. Its report `work/global_evidence_source_audit_tail_4096_v10.json` has SHA-256 `028bd1e4ab0ad3b43f97c32aa48b3f7b2e8012c90a38868ee55868acd3c7cb43`, with 9,968,001 certified integers and contiguous prefix 9,964,672 in the fixed snapshot. Every selected proof and log hash passed; this remains a partial audit. Documentation checks and SHA-256 verification of 23,919 tracked project files passed in the stable interval after batches 974–981. See Chinese theory section 984, performance section 1094, reproduction section 9.311, and the final evidence-schema section.


Batches 514–989 contain 1,949,696 independently audited proof paths, 1,949,683 per-batch distinct integers, and 102,920 new certifications. The summary `work/main_v75_recovery1_batches_514_989_summary.json` has SHA-256 `95aba531c6921c9f58ef83ee4dd161d9936bfa843300c9fc79161df3e0c1a6da`, with 9,975,164 certified integers and contiguous prefix 9,970,462 at its snapshot. Batches 982–989 contain 32,768 complete proofs and 1,291 new certifications. A short plateau in the contiguous prefix is neither a stall nor a badness proof; targeted reproof continues. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 985, performance section 1095, and reproduction section 9.312.


Source audit v11 checked 4,096 tail adopted records. Its report `work/global_evidence_source_audit_tail_4096_v11.json` has SHA-256 `46883dcd60229486fa3ab8cd42584e6e699790d7d1461ab19282e93b5f540f4b`, with 9,975,164 certified integers and contiguous prefix 9,970,462 in the fixed snapshot. Every selected proof and log hash passed; this remains a partial audit. Documentation checks and SHA-256 verification of 23,927 tracked project files passed in the stable interval after batches 982–989. See Chinese theory section 986, performance section 1096, reproduction section 9.313, and the final evidence-schema section.


Batches 514–997 contain 1,982,464 independently audited proof paths, 1,982,451 per-batch distinct integers, and 104,874 new certifications. The summary `work/main_v75_recovery1_batches_514_997_summary.json` has SHA-256 `cc325ea553117200651ac9a7887c928f633bed55f40a383d5cf99c59c5eb1354`, with 9,981,314 certified integers and contiguous prefix 9,979,070 at its snapshot. Batches 990–997 contain 32,768 complete proofs and 1,954 new certifications. Batch 990 adds only ten net certifications, but all 4,096 proofs were independently checked. Documentation checks and SHA-256 verification of 23,941 tracked project files passed in the stable interval after this group. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 987, performance section 1097, and reproduction section 9.314.


Source audit v12 checked 4,096 tail adopted records. Its report `work/global_evidence_source_audit_tail_4096_v12.json` has SHA-256 `51c0a0c67f0fdd9ca96550a5ca784c4bfd08cf76a0e75a520cf0b6322ca70cb3`, with 9,982,779 certified integers and contiguous prefix 9,979,646 in the fixed snapshot. Every selected proof and log hash passed; this remains a partial audit. See Chinese theory section 988, performance section 1098, reproduction section 9.315, and the final evidence-schema section.


Batches 514–1005 contain 2,015,232 independently audited proof paths, 2,015,219 per-batch distinct integers, and 106,944 new certifications. The summary `work/main_v75_recovery1_batches_514_1005_summary.json` has SHA-256 `ed439192186ca4370052e71570e84396afa57a1aac52ca8423a8a0b95545cffe`, with 9,989,110 certified integers and contiguous prefix 9,983,550 at its snapshot. Batches 998–1005 contain 32,768 complete proofs and 2,070 new certifications, including the independently audited thousandth batch. Batch 1001 adds zero net certifications, but all 4,096 proofs were independently checked. Documentation checks and SHA-256 verification of 23,959 tracked project files passed in the stable interval after this group. There are no conflicts, and the full ten-million range remains incomplete. See Chinese theory section 989, performance section 1099, and reproduction section 9.316.


Work has now started on the twelve-million range. An independent Python scan verifies 150 cubic good integers through twelve million, including eight in the extension interval. The current lower bound is 174 known good integers through twelve million. A pilot for the first 1,000 extension integers is running in the separate output directory `work/forward_cuberoot_12m`; the ten-million checkpoint is not being prematurely expanded, and a successful start is not a completed classification. See Chinese theory section 990, performance section 1100, and reproduction section 9.317.


Batches 514–1013 contain 2,048,000 independently audited proof paths, 2,047,987 per-batch distinct integers, and 109,649 new certifications. The summary `work/main_v75_recovery1_batches_514_1013_summary.json` has SHA-256 `88a6e400de9c13be98ecf740ca6f268177eacdf8e2181b72caed38f70797668b`, with 9,998,985 certified integers and contiguous prefix 9,995,342 at its snapshot. Batches 1006–1013 contain 32,768 complete proofs and 2,705 new certifications, reaching 500 batches. Documentation checks and SHA-256 verification of 23,972 tracked project files passed in the stable interval after this group. There are no conflicts, and the full ten-million range remains incomplete at that snapshot. See Chinese theory section 991, performance section 1101, and reproduction section 9.318.


## Final source audit, source repair, and the twelve-million extension

The ten-million evidence index covers every integer from 1 through 10000000, but the first release-level source audit found that some same-named proof files had subsequently been overwritten without a corresponding index update. The completion flag of that index is therefore not being presented as a completed release audit. The legacy selector listed **41,762** mismatches, including 209 duplicate historical copies caused by repeated retraction and re-adoption. With sequential retraction semantics, there are **41,553** current mismatches: **31,654** still have a complete current proof, while **9,899** require recovery of an alternate complete proof or an independent re-proof. Each mismatch is retained. Valid current proofs are revalidated and appended as replacements; invalid current files are never treated as negative proofs. New proofs are produced in separate per-integer directories, verified, and only then linked through an explicit retraction-and-replacement step.

The tools are `experiments/diagnose_global_source_mismatches.py`, `experiments/reprove_missing_global_sources.py`, `experiments/repair_global_source_consistency.py`, `scripts/archive_global_evidence.py`, and `scripts/audit_global_archive.py`. The archive verifier reads one member at a time and checks proof semantics, log cleanliness, hashes, coverage, and witnesses. A 64-record real-data archive passed this verification, and a deliberately altered hash was rejected. These tool tests do not replace the complete source audit; final lists and timing are emitted only after that audit succeeds.

The extension to twelve million uses three disjoint output directories covering 10000001–12000000. The first 1000 integers have been collected with `complete=true`, no conflicts, and no unresolved entries, with no new solution. `work/extension_12m_evidence.json` is separate from the frozen ten-million checkpoint. Its `complete` flag concerns only the two-million extension interval, while `whole_range_classification` remains false. Independent finite-cube verification found 150 good cube branches through twelve million, eight of them new. Together with the 166 good integers through ten million, this gives a current lower bound of 174 good integers through twelve million, not a final classification of that larger interval.


## Completed ten-million source review and active twelve-million scheduling

The release-level source review for the ten-million range is complete. `work/global_evidence_complete_source_audit_v3.json` records reparsing of all **10,000,000** adopted source files, clean-log checks, exact status comparisons, and proof/log SHA-256 verification. The checkpoint remained unchanged throughout. The resulting list contains **166 good integers**, 166 preferred witnesses, and 169 witness rows in total; 23 good integers are non-cubes, with 26 non-cube witness rows. The lists are `data/good_n.txt`, `data/good_witnesses.tsv`, and `data/noncube_solutions.tsv`. All 41,553 source mismatches were addressed: 31,654 valid current proofs were revalidated and 9,899 were recovered or independently reproved. See `certificates/global_source_consistency_repair.json`. Historical archiving and final `make review` are still in progress, so this is not yet a claim that release review has passed or that final total runtime has been measured.

The twelve-million computation remains a separate task. More than 140,000 distinct extension integers have entered the deduplicated evidence index; this does **not** imply a contiguous prefix of that length. Current progress and unresolved entries are recorded in `work/extension_12m_evidence.json` and `work/extension_12m_progress.json`. The first 1,000 extension integers are closed. Eight additional cubic good branches give a verified lower bound of 174 good integers through twelve million, not a final list.

The extension now uses 128 CPU workers for 10001001–11000000, 64 CPU workers for 11000001–11500000, and eight GPU workers for disjoint subranges of 11500001–12000000, in addition to the completed first 1,000 integers. The latter CPU range runs `scripts/run_search_balanced.py` with 16 slots reserved for new integers and 48 retry-first slots. Reserved slots join retries once the new queue is exhausted. Controlled blocking tests and real $`n=3,4`$ witness tests passed. An initial production interval produced 345 new complete proofs in about 1080.6 seconds; this is workload-dependent progress, not a promised speedup. `--main-workers 0` retains the original scheduling behavior.

The audited GPU pilot scheduled 128 integers and produced 127 complete proofs, with one unresolved integer. That case and eleven subsequent unresolved cases were all completed by independent full CPU fallbacks. The first 12-integer retry batch took about 184.178 seconds and ended with no unresolved entry. `experiments/retry_extension_gpu_unresolved.py` now watches for future unresolved cases, and `work/extension_12m_gpu_retry` is a fourth evidence source. The v79 cube-preimage filter passed exhaustive equivalence checks but had a total GP-time ratio of about 0.9954 over 61 complete main-path pairs. It showed no overall speedup and was not deployed. Detailed commands and evidence boundaries are documented in Chinese theory sections 993–994, performance section 1103, and reproduction section 9.324.


Additional verification: with the default `--main-workers 0`, the balanced scheduler and original scheduler produced identical main-path semantics and solution sets for all 64 integers through 64; see `work/balanced_default_comparison.json`. A bounded-prefetch archive candidate produced byte-identical tar archives and JSON metadata and identical decompressed logical payloads for all compared outputs on a 512-record real-data sample, and passed independent partial-archive audits. The serial run took about 1.639 times as long as the eight-thread run in this sample, but this is not a promised speedup and the running serial archive was not replaced. See Chinese performance section 1104 and reproduction section 9.325.


The two targeted empty-curve certificates in v80 each eliminate one final Thue candidate, and the full project regression passed. However, the total GP-time ratio over 64 ordinary extension integers was about 0.9846, so v80 showed no overall speedup and did not replace the production solver. A minimal v81 table adds only those two curves, for 4,134 keys in total; all inherited entries and unknown-key fallbacks passed real GP lookup checks. Its 64-integer comparison finished with a total GP-time ratio of about 0.9899, so it showed no overall speedup and was retained only for targeted fallback rather than production deployment. See Chinese theory section 995, performance section 1105, and reproduction section 9.326.

The controlled transition to GPU batch size 32 is complete. All eight GPU workers resumed their original ranges with the same v75 mathematical filters. The first 168 new per-integer proofs were reparsed and passed log and SHA-256 checks, with no new non-cubic solution. The report `work/gpu_batch32_v2_first_acceptance.json` has SHA-256 `f9343fe1db685ae99d0606583b338ac7ef721a192ca2456906a09e45e50ff25a`. Integers left unresolved by partial batches still require complete CPU proofs and are not certified bad.

The retry monitor no longer permanently skips an integer after one failed attempt. It preserves failed outputs, reconsiders unresolved integers, and avoids explicitly registered external processes by PID. After ordinary and long attempts for 11563182 produced no complete proof, a 512-bit unit-balanced path completed the entire integer: `base=35,strong=27,ne=788,after=1`, with no solution. It is therefore bad, taking 5.582 GP seconds and about 12.214 seconds wall time. The certificate SHA-256 is `787906bbdfc81ea3bf96238a604232dcda31d9b7fae267c0652daebebad906b9`. Incomplete attempts do not provide a complete baseline speedup. See `work/retry_watch_v4_change.json` and Chinese reproduction section 9.332.

Archive writing, metadata generation, and independent archive verification have all passed for the ten-million range: 10,000,000 adopted records and 19,999,993 proof/log members. `certificates/archive_audit.json` reports `ARCHIVE_AUDIT_OK` and has SHA-256 `14c2ce1eac7054a676cf0cedd79fed28df61d5c14e22cbe609a370a5022de129`. The measured total wall time is **2,340,857.042 seconds**, or 27 days, 2 hours, 14 minutes, and 17.042 seconds. It includes research, solver revisions, computation, repairs, and audits, rather than a clean rerun of the final implementation. The release pipeline then exposed an inconsistent historical v2 audit chain. The corrected v2 has now passed 43 real-solution cases, 35 integer classes, 40 D=8 cases, both limit fallbacks, and four complete even-integer proofs. The targeted check passes; the complete `make review` is awaiting its final result. The historical report is preserved as `certificates/descent_v2_pre_cfix_audit.json`, and the new evidence is `certificates/descent_v2_current_revalidation.json`.

The subsequent batch-32 acceptance tool `experiments/accept_gpu_batch32_production.py` checked 49 production batches and 1,412 complete proofs, including 1,244 after the initial 168. Every selected per-integer proof agrees with its raw batch section, log, and hash; no new non-cubic good integer was found. The report `work/gpu_batch32_v2_second_acceptance.json` has SHA-256 `619dc93f92a8b19dae82d54d92d19f22e1865a43828486a0d517ac566043bc02`. More than 300,000 distinct extension integers now have proofs, but this is neither a contiguous prefix nor a completed twelve-million classification. The verified lower bound remains 174 good integers.

Additional release repairs preserve the byte-identical proof for 1146993 while fixing its path, bind a fresh complete 1018408 grouped proof to its historical report in `certificates/reduced_group_current_revalidation.json`, and rerun ordinary/grouped sharded scheduling and resume in `certificates/sharded_layout_current_revalidation.json`. These targeted checks pass; full-project review is still running.

A complete inverted-Thue fallback certified 11750921 in 59.929 GP seconds and about 71.647 seconds wall time, with `after=0,inverted=2` and no solution. A separate 512-bit unit-balanced proof certified 11750724 bad in 15.166 GP seconds and about 16.393 seconds wall time, with `base=343,strong=231,ne=4358,after=1` and no solution; its certificate SHA-256 is `d48a6f892bef40f0eb01da2ebc13d0f9a50a19fb8e8e8dc6d6420dcbc7918600`. The new monitor has been enabled at an idle boundary: ordinary proof first, inverted fallback after a genuine failure, then 512-bit balanced fallback with a default 900-second limit. All attempts are preserved, and a timeout is never a badness proof. See Chinese reproduction section 9.332.

The final v75 standard regression passed in 1673.543 internal seconds and about 1676.076 seconds wall time; `certificates/final_regression_validation.json` has SHA-256 `53d20e712e4aae40740c4aa96a72364e90f2416fac0e7aaa0372aeddeae55c07`. A real rebuild preserves all 4,132 original v75 table entries, and all 7,081 candidate entries plus unknown-key fallbacks passed GP lookup. Production v75 was not changed. Full `make review` and release checksum validation are still being completed.


## Hensel-lift congruence sieves and the continuing twelve-million extension

A new experimental classifier proves prime-square obstructions by reducing to base residues and constructing Hensel lifts. For an even $`\delta`$ and a prime $`p>3`$ not dividing $`\delta`$, it analyzes $`F(r,s,n)=(9r^3+3\delta/2)^2+3\delta^2/4-3ns^3`$ together with the square condition on $`3rsn(n^2-1)/\delta^3`$. Smooth base solutions cover every lift of $`n`$ by an explicit linear lift of $`s`$. Base-obstruction classes, the degenerate classes $`n\equiv0,\pm1\pmod p`$, and a possible non-unit $`s`$ route are handled separately. Uncovered classes cause an explicit failure rather than a badness assertion.

All 25 comparisons with the previous exhaustive enumerator match exactly, including three large prime squares; the three prior runs took about 1076, 2926, and 3462 seconds, while the new classifier took about 0.09–0.10 seconds for each corresponding residue classification. This is a congruence-classification timing, not a whole-integer or whole-range speedup. An independent script constructed and checked 22,768 lifted solutions against the original congruence and square conditions. All 301 primes from 5 through 1999 are classified, with no uncovered base class. The 34 families with new obstructions contain 61,020 new residue classes and match the earlier independent audits. See `work/smooth_prime_scan_regression_v4.json`, `work/smooth_hensel_independent_lifts_v1.json`, and `work/delta4_prime_survey_coverage_acceptance_v1.json`.

A separate fast survey covers the special classes $`n\equiv\pm1+kp\pmod{p^2}`$ through 9999. It agrees with every complete classification through 1999 and identifies 102 additional usable families above 1999. Those results prove only the special classes, not complete prime classifications. Local prefiltering produced 107 eligible integers for $`\delta=2`$ and 10 for $`\delta=4`$; these are candidates for full proofs, not a count of newly certified bad integers. The independently built experimental solver is `experiments/thue_crt_joint_descent_pm1_extended_v27.gp`, with per-prime audits under `work/pm1_extended_p*_audit_v1.json`. Production solvers are unchanged, and full twelve-million classification remains incomplete.

The original 589 candidates associated with the first two $`\delta=2`$ families are now all closed. In particular, the timeout case 11592913 was subsequently proved in full by a 512-bit unit-balanced fallback in about 302 seconds, with no solution; its certificate and index were independently checked. Detailed mathematical derivations and proof boundaries are documented in Chinese sections 997–998 of `docs/theory.zh-CN.md`.


The subsequent full run closed all 117 extended-special-class candidates in about 856.807 seconds, with no unresolved integer and no solution. Every proof, log, archive copy, targeted exclusion marker, per-prime audit, and index entry passed `experiments/accept_pm1_extended_batch.py`; all 117 integers are now indexed. These 117 non-cubic integers are proved bad, while no new non-cubic good integer was found. This is another completed candidate batch, not completion of the two-million extension. The verified lower bound through twelve million remains 174 good integers pending the complete classification. See `work/extension_12m_pm1_extended_batch_v1_acceptance.json` and Chinese theory section 999.


The 512-bit unit-balanced proof for 10002127 completed in about 1663.404 seconds with no solution. Its proof, log, archive, and index all match, and the contiguous certified prefix of the extension advanced from 2126 to 2350. The next gap requires its own proof and is not inferred from this result.

The special-class survey now covers all 2260 primes below 20000 and exactly reproduces the previous 1227-prime results. It identifies 116 further usable families above 9999, for 252 such families in total. Local prefiltering leaves 52 candidates: 47 for $`\delta=2`$ and five for $`\delta=4`$. The experimental v28 solver appends their 38 and five respective prime families to v27. These remain special-class proofs rather than complete prime classifications, and the 52 integers still require full proof and acceptance. See `work/pm1_fast_survey_to19999_v1.json`, `work/pm1_extended_solver_build_v28.json`, and Chinese theory section 1000.


All 52 v28 candidates have now completed full proofs in about 386.453 seconds, with no unresolved integer and no solution. The parameterized acceptance tool checked every proof, log, archive, targeted exclusion, per-prime special-class audit, witness regression, and index entry; all 52 are indexed. These non-cubic integers are proved bad, and no new non-cubic good integer was found. See `work/extension_12m_pm1_extended_batch_v2_acceptance.json`. The full two-million extension remains unfinished.


The special-class survey now covers 3243 primes below 30000 and exactly reproduces all previous 2260-prime results. It identifies 107 further families above 19999. Local prefiltering leaves 29 candidates: 21 for $`\delta=2`$ and eight for $`\delta=4`$. One was already certified before selection; v28's successor v29 produced 28 new complete proofs in about 859.183 seconds, with no solution. One certificate initially waited for the periodic evidence merge, but it is now indexed as well. All 29 requested integers have been reparsed from their adopted sources and are closed, with no new good integer. See `work/extension_12m_pm1_extended_batch_v3_acceptance.json` and `work/extension_12m_pm1_extended_batch_v3_index_closure.json`.

For 10002351, the first direct Thue attempt hit the configured PARI stack limit, which is a resource failure rather than a badness proof. A retry with a larger stack is running; the integer remains unresolved and the contiguous prefix remains 2350 until a complete proof is accepted.


The incremental 30000–39999 survey stores only the 958 new prime records and links the previous verified report by SHA-256 instead of duplicating historical residue lists. It identifies 108 new special-class families in about 25 seconds. Local prefiltering leaves 33 candidates, all of which completed full v30 proofs in about 507.043 seconds with no solution; all 33 passed acceptance and are indexed. See `work/extension_12m_pm1_extended_batch_v4_acceptance.json`.

For 10002351, the direct Thue run returned `[[2,0]]`, showing that the strategy can finish. The custom postprocessing loop then produced GP syntax errors, so that log is not accepted as a certificate. A complete direct solver now calls `thue(tnf,D)` without supplied norm representatives while preserving all original filtering and reconstruction checks. Real-witness regression passed, and a full proof for 10002351 is running; the prefix remains 2350 until that proof is accepted.


The full direct proof for 10002351 completed in about 2329.516 seconds with no solution and passed all acceptance checks. The contiguous certified prefix advanced from 2350 to 4750. Work on 10004751 is independent and remains in progress. All eight v31 candidates also completed and are indexed, with no new good integer.

The first 50000–59999 incremental scan stopped at 55807 because the final non-unit lift check used a signed 64-bit square that can overflow above this threshold. The safeguard aborted the scan rather than producing a false classification; earlier accepted batches are below the threshold and are unaffected. `experiments/pm1_prime_family_fast_scan_v2.cpp` uses a 128-bit multiplication for this check. All 301 small-prime results and ten larger historical samples match, and the independent 55807 boundary case passes. See `work/pm1_fast_scan_v2_regression_v1.json`.


The 128-bit scanner covered 924 primes from 50000 through 59999 and matched all 552 completed outputs from the older version. All 17 v32 candidates completed full proofs and are indexed. The next 878-prime segment identified 92 families; all 22 v33 candidates completed in about 196.657 seconds. Their certificates initially waited for the periodic merge, but all 22 are now indexed and verified in `work/extension_12m_pm1_extended_batch_v7_index_closure.json`.

The builder now leaves an empty delta branch unchanged and reuses an existing audit only when its parsed content is identical to the independently recomputed audit. This is a compatibility fix, not a change to the mathematical filters. The 70000–79999 segment produced one eligible candidate, 10922287, whose full v34 proof is running. The direct proof for 10012463 is also still running; the contiguous prefix remains 12462 until another complete result is accepted.


The 80000–89999 incremental survey identifies 97 families. Both v35 candidates completed full proofs in about 128.922 seconds and are now indexed. The 90000–99999 segment identifies 109 families and has one eligible integer, 11968321, whose full v36 proof completed in about 72.225 seconds with no solution and is now indexed. See the batch-v9 and batch-v10 index-closure reports. The latest evidence snapshot has 982918 distinct certified integers, while the contiguous prefix remains 12462.

For 10012463, the direct run completed the D=8 and D=27 branches but reached its time limit during D=216. A longer complete run is in progress with the same mathematical strategy. The timeout is not treated as a badness proof.


All four v38, two v39, and four v40 candidates have completed full proofs and are indexed, with no new good integer. The 140000–149999 and 150000–159999 segments identify 85 and 96 special-class families, respectively, but have no eligible candidates for either delta, so no v41 whole-integer task is launched.

A guard audit also distinguishes the previous modulus from the current modulus. Programmatic evaluation gives $`106129^2=11263364641`$. Two historical build-report fallback fields contained a different value, but those versions added no delta-4 family and never used that field in their mathematical guards. The actual solvers and accepted proofs are unaffected. Subsequent versions read the previous modulus directly from the last guard in the solver. See `work/pm1_extended_guard_moduli_audit_v1.json`. The extended direct proof for 10012463 is still running, and the prefix remains 12462.


Both v41 candidates and the single v42 candidate completed full proofs and are indexed, with no new good integer. The 180000–189999 and 190000–199999 segments identify 98 and 93 families but have no eligible candidates, so no v43 whole-integer task is needed.

The extended direct proof for 10012463 completed in about 8083.633 seconds, advancing the contiguous prefix to 18992. The proof for 10018983 then completed in about 2729.061 seconds, advancing it to 19982. Both passed proof, log, archive, witness-regression, and index checks. The next integer, 10019983, is being proved independently; its result is not inferred from the earlier successes.


## Bounded special-class scanning and compact arithmetic guards

Batches v43–v46 closed 6, 21, 15, and 14 candidates, respectively, in about 121.822, 256.250, 188.027, and 335.274 seconds. All requested integers, including those that initially waited for the periodic index merge, have been checked against their adopted proof sources and SHA-256 hashes. The 250000–259999 survey contains 793 primes, 84 new families, and 42,847,056 special residue classes. Its 381 unresolved matches were reduced to one delta-4 candidate, 10856959, whose full v47 proof took about 143.090 seconds and found no solution. It is bad and indexed. The next 805-prime segment identified 88 families and 46,609,704 classes, but its 333 unresolved matches had no locally eligible candidate; this does not classify those integers. See the batch-v17 through batch-v21 acceptance and index-closure reports and Chinese sections 1009–1010.

The direct full proofs for 10019983, 10025609, and 10027905 completed in about 2817.828, 3438.527, and 1430.706 seconds, respectively, advancing the contiguous extension prefix through 29440 integers. For 10029441, the outer task handle timed out but the original GP process continued; it was monitored rather than duplicated. Its complete proof finished after an observed process lifetime of about 8053.894 seconds, with no solution, and passed proof, log, archive, and index checks. The contiguous prefix then reached 34112. This timing is explicitly not a normal Python-driver wall time. `experiments/run_early_direct.py` and `experiments/accept_early_direct.py` now provide a reproducible driver and independent acceptance path, with a mathematical timeout rather than a short outer monitor timeout.

The new bounded scanner uses a stronger simplification of the already proved special-class argument. For $`p\equiv1\pmod3`$, suppose delta squared is a cubic non-residue modulo $`p`$ and the required non-unit base root does not exist. If $`n=\varepsilon+kp`$ with $`\varepsilon=\pm1`$ and $`1\le k<p`$, then delta squared divided by $`n`$ is congruent to $`\varepsilon`$ times delta squared modulo $`p`$. Both signs are cubes, so this remains a cubic non-residue modulo $`p`$ and hence modulo $`p^2`$. Consequently all $`2(p-1)`$ classes can be represented by the exact arithmetic predicate $`(n\bmod p=1\land n\bmod p^2\ne1)\lor(n\bmod p=p-1\land(n+1)\bmod p^2\ne0)`$ (an earlier version of this paragraph wrote $`p-1`$ instead of $`p^2-1`$ for the negative excluded boundary; see the boundary audit and correction below). No large residue list or modular inverse is needed. The scanner still checks every base residue $`r=1,\ldots,p-1`$ for every emitted class.

For 10000001–12000000 and all 78,195 primes from 2000 through 999999, `experiments/pm1_bounded_candidate_scan_v1.cpp` produced 17,398 prime–delta special classes, 296,888 signed candidate rows, 148,444 integer–prime matches, and 143,952 distinct integers in about 32.582 internal seconds with eight threads. Independent comparisons against 89,456,760 residue classes in the preceding two full reports matched exactly, including all 168 and 176 prime–delta classes and all 1,674 and 1,630 candidate rows. These scans took about 0.331 and 0.372 seconds in the bounded implementation. The programs and report layouts differ, so these figures are not presented as a whole-range speedup. See `work/pm1_bounded_full_anchor_coverage_v1.json`.

The existing local prefilter reduced 64,559 then-unresolved integers to 35 delta-2 candidates and no delta-4 candidate. `experiments/build_pm1_bounded_solver.py` independently rechecks every base root for the selected primes and emits one arithmetic guard per prime instead of expanding residue lists. The experimental v48 whole-integer proofs must pass the same targeted guard checks, real-witness regressions, complete proof parsing, archive checks, and index verification as earlier batches. Neither the candidate count nor a local exclusion is a badness certificate. The production solver is unchanged, and the two-million extension remains incomplete.

The first v48 guard test failed because PARI's `vectorv` expects a vector length as its first argument, not the prime vector itself. It produced no whole-integer proof and no badness assertion. The v49 source changes only that GP call to iterate over vector indices; `work/pm1_bounded_v48_to_v49_source_fix.diff` records the one-line correction. The selected prime root checks were recomputed, and all mathematical audit fields except measured seconds agreed with the preserved originals. All 35 v49 candidates then completed full proofs in about 351.730 seconds, with no solution. The last four certificates initially waited for periodic collection, but all 35 are now indexed and verified in `work/extension_12m_pm1_extended_batch_v23_index_closure.json`. These non-cubic integers are bad; no new non-cubic good integer was found.

The direct proof for 10034113 took about 1553.397 seconds and the one for 10041233 took about 4008.906 seconds, both with no solution. Both passed independent acceptance and subsequent index verification. The contiguous extension prefix reached 42702 integers, while the much larger count of scattered completed proofs remains a separate measure. `experiments/close_early_direct_index.py` provides the index-closure step without modifying the running evidence collector.

Version 2 of the bounded scanner replaces the modular-power cube in the root loop by an exact 128-bit $`r^3`$ followed by reduction. For the current prime bound this preserves every mathematical test. Across the full scan, every output line except `SECONDS` is identical to version 1. The measured internal times were about 32.582 and 24.294 seconds, a ratio of about 1.341 for this bounded scan only. See `work/pm1_bounded_candidate_scan_v2_regression.json` and Chinese section 1011.


## Zero-residue valuation classes

A separate family with $`n=kp`$ and $`p\nmid k`$ gives a complementary obstruction. Let $`p>3`$ be prime to the even delta. In the joint descent congruences, unit $`r,s`$ make the square quantity have $`p`$-adic valuation exactly one, so it cannot be a square modulo $`p^2`$. If $`p`$ divides $`r`$ but not $`s`$, then $`F`$ is congruent to the nonzero constant three times delta squared modulo $`p`$. The same obstruction applies when both are non-units. The remaining case, with $`p`$ dividing $`s`$ but not $`r`$, requires the universal non-unit base root already analyzed in the Hensel classification. Consequently, exhaustive absence of that root modulo $`p`$ eliminates all $`p-1`$ nonzero classes $`kp\bmod p^2`$. The class $`n\equiv0\pmod{p^2}`$ is deliberately excluded from this assertion. No cubic-non-residue assumption is needed for this family.

`experiments/pm0_bounded_candidate_scan_v1.cpp` checks every required base root and enumerates only multiples in the target interval. As an independent boundary test, all 279,841 pairs $`r,s`$ modulo $`23^2`$ were checked for 10051345, with no solution. That sample was already rejected by the old prefilter and is not counted as a new benefit. The complete p23 candidate list also matches an independent arithmetic construction exactly. A test-literal mistake in the first validation script was corrected without changing the scanner or the mathematics; the final regression is `work/pm0_bounded_candidate_scan_v1_regression.json`.

For 10000001–12000000 and all 78,496 primes from 5 through 999999, the zero-class scan produced 113,400 prime–delta classes, 3,529,562 candidate rows, 1,764,781 integer–prime matches, and 959,587 distinct integers in about 106.497 internal seconds with eight threads. On a later evidence snapshot, 405,940 were still unresolved. The unchanged local prefilter then left **224 delta-2 and 21 delta-4 candidates**, with every matched prime greater than 2000. These are locally eligible candidates, not yet a count of bad integers. See `work/pm0_bounded_12m_to999999_v1_prefilter.json`.

`experiments/build_pm0_bounded_solver.py` independently rechecks every selected prime and delta. Its guard stores only the prime set and tests the prime factors of each candidate together with the exact nonzero residue modulo the prime square. The acceptance tool distinguishes PM0 valuation certificates from PM1 cubic-non-residue certificates while preserving the same full-proof, real-witness, archive, and index requirements. `experiments/run_pm0_bounded_scan.py` provides a reproducible scan driver and has passed an end-to-end single-integer, single-prime regression. Full v50 integer results are accepted separately; no local candidate count is treated as a completed classification. Reproduction commands and the four unit/non-unit cases are detailed in Chinese section 1012.


## Completed PM0 batch and full guard compaction

The original 245 eligible PM0 candidates are now all proved bad. One integer, 10751791, was certified by the main computation before batch selection. Of the 244 whole-integer reproofs, 243 completed in about 1744.401 seconds. The remaining 11251057 timed out after 900 seconds and stayed unresolved until a separate 512-bit retry completed in about 628.573 seconds with no solution. The original and retry reports are both preserved; their times are not presented as one uninterrupted wall-clock measurement. All 244 selected integers and the earlier certified integer are indexed, with no new non-cubic good integer. See `work/extension_12m_pm0_batch_v24_scope245_index_closure.json` and `work/extension_12m_pm1_extended_batch_v24_resolved_acceptance.json`.

For 10753969, the main computation and v50 produced distinct complete proofs with different hashes. Acceptance now reparses the adopted alternate source and verifies its log and solutions rather than treating different valid sources as a conflict. Integer-level index coverage and adoption of the newly generated certificate are recorded separately. The timeout, partial acceptance, alternate-source verification, and final acceptance files are all retained.

`experiments/compact_pm1_solver.py` then checked every expanded PM1 set in v50 against the exact plus-or-minus-one progression. It removed 322 set definitions containing 42,001,740 distinct residue entries and replaced every corresponding `setsearch` call by the arithmetic predicate. No expanded PM1 sets remain. Correction: the predicate initially used in v51 had a boundary typo at $`p-1`$ versus $`p^2-1`$ modulo $`p^2`$, so it was not identical to the original sets on those two residues; see the boundary audit and exact v52 fix below. This step is not a new root-classification proof. The source size fell from **475,069,000 bytes to 152,744 bytes**; the original solver and audits are unchanged. See `work/pm1_compact_all_build_v51.json`.

The local comparison allowed the original Mordell table lookups but rejected `ellrank`, `bnfinit`, and Thue calls. All 631 directed target results and markers agree between v50 and compact v51, all 389 integer–prime PM1 predicate checks agree, and the complete standard output is identical after replacing millisecond timings. The same driver took about 26.071 seconds with v50 and 1.851 seconds with v51, a ratio of about 14.081 for this local driver including source loading only. This is not a whole-integer or whole-range speedup. Independent real-witness and whole-integer sample proofs have now passed. The sample consists of the eight fastest v50 proofs plus the former timeout 11251057, all recomputed in fresh directories with 512-bit precision. All nine completed with identical `base`, `strong`, `ne`, and `after` counts and identical solution sets. The real witnesses for 3, 4, and 20 also match v50. An acceptance-script path-type error occurred after all computations had completed; `experiments/accept_pm1_compact_sample.py` validates the existing outputs without rerunning them. See `work/pm1_compact_all_full_sample_acceptance_v51.json`. The compact proof of 11251057 took about 316.057 seconds versus about 628.573 seconds for the previous v50 retry, but background load was not controlled and this single case is not presented as a formal speedup. The production solver is unchanged, and neither the size reduction nor these regressions is completion of the twelve-million extension.


## Single-witness storage and bounded streaming prefilter

A zero-class match requires only one valid prime witness per integer and delta; retaining every matching prime is redundant. `experiments/pm0_witness_compact_v1.cpp` keeps the smallest prime witness for each integer–delta pair. `experiments/run_pm0_witness_compaction.py` independently rereads the original scan and verifies every pair and every selected prime. The 3,529,562 original rows become 1,919,174 witness rows, while all 959,587 distinct integers and their candidate coverage are preserved. The two witness-index arrays use 16,000,000 bytes for this interval; this is not an estimate of total process or device memory. See `work/pm0_witness_5_to999999_v1_scan.json`.

`experiments/scan_pm0_witness_prefilter.py` uses two streaming passes rather than a Python dictionary containing every candidate. The first validates ordering, arithmetic, counts, and the evidence range. The second processes shards of 10,000 integers through the original local filter, with at most twice the worker count pending. Source hashes are checked around the passes, and certified intervals are skipped with binary search. `--include-certified` is reserved for forced regression and never for presenting old certifications as new results.

With every candidate forcibly included, both drivers produced 752 delta-2 and 74 delta-4 eligible integers with identical witnesses. This full set of 826 is not directly comparable to the earlier 245 because that report excluded integers already certified at its evidence snapshot. Restricting the forced results to the 405,940 originally unresolved integers reproduces exactly 224 delta-2 and 21 delta-4 candidates. The other 528 delta-2 and 53 delta-4 integers were already outside that unresolved subset. See `work/pm0_witness_forced_v1_equivalence.json` and `work/pm0_witness_forced_v2_equivalence.json`.

The initial GP driver rebuilt the witness set for every integer and took about 331.175 seconds. Constructing the sets once per shard preserved every result and reduced the internal time to about 37.957 seconds, a measured ratio of about 8.725 for this streaming prefilter only. The source change is `work/pm0_witness_streaming_set_hoist.diff`. In normal index-skipping mode, a newer snapshot had 379,526 unresolved candidates but no locally eligible integer, as recorded in `work/pm0_witness_current_v2_prefilter.json`. This does not classify those remaining integers. Single-witness storage and streaming change memory use and scheduling, not the mathematical proof requirements; full twelve-million classification remains unfinished.


## Algebraic non-unit root criterion and direct witness scanner v3

Both the PM0 valuation classes and the PM1 special classes need to decide whether the universal non-unit path exists. For a prime $`p>3`$ not dividing the even delta, when $`p`$ divides $`s`$ and not $`r`$, the descent congruence reduces to $`(9r^3+3\delta/2)^2+3\delta^2/4\equiv0\pmod p`$. Dividing by delta squared and setting $`t=3r^3/\delta`$ gives
$$
(3t+3/2)^2+3/4=9(t^2+t+1/3)\equiv0\pmod p.
$$
The discriminant is $`-1/3`$. If $`p\equiv2\pmod3`$, this is a quadratic non-residue, so no such root exists for any eligible even delta. If $`p\equiv1\pmod3`$, let $`\zeta=a^{(p-1)/3}\ne1`$; then $`(2\zeta+1)^2=-3`$, so the two roots are $`t_\pm=(-1\pm(2\zeta+1)/3)/2`$. Since $`r^3=\delta t_\pm/3`$, the universal root exists exactly when at least one of $`\delta t_+/3`$ and $`\delta t_-/3`$ is a cubic residue modulo $`p`$. Exhaustive enumeration over $`r=1,\ldots,p-1`$ is therefore replaced by two cubic-residue tests.

`experiments/pm0_root_criterion_regression.cpp` compared this criterion against exhaustive root enumeration for all 78,496 primes from 5 through 999999 and both deltas, 156,992 decisions in total. Every decision matched: 56,700 no-root primes for delta 2 and 56,700 for delta 4. See `work/pm0_root_criterion_all_primes_v1.json`. Direct witness scanner v1 avoids writing the all-matches file, v2 stores only two class flags per prime instead of candidate text, and v3 uses the algebraic root criterion. All produce byte-identical witness output with SHA-256 `231f4389c35a8e64fc5946dc04a3686f71398d77bf7d2f44e7427752a5b2214d`. The full bounded witness scan took about 212.324 seconds with exhaustive roots (v2) and **1.328 seconds** with the algebraic criterion (v3). This ratio applies only to the bounded witness scan, not to whole-integer proofs or the full range. See `work/pm0_root_criterion_direct_v3_acceptance.json`. Normal index-mode prefiltering on v3 witnesses examined 369,111 unresolved candidates in about 17.295 seconds and found no newly eligible integer.

After a session interruption lost the tool task handles, a read-only process and checkpoint review confirmed that the CPU, GPU, collector, retry, and prefix processes were still alive and the 924-segment evidence chain was consistent, with 1,231,072 certified integers and contiguous prefix 59,726 at that snapshot. No production job was duplicated. A single-instance continuation monitor, `experiments/watch_early_direct_prefix.py`, now uses a non-blocking file lock, adopts the existing driver for 10059727, and performs independent acceptance and index closure before starting the next true gap. A duplicate-start test returned `EARLY_PREFIX_WATCH_ALREADY_RUNNING`. Early-prefix acceptance and index closure also accept independently verified alternate main-computation sources when the main job finishes the same integer first. Reproduction commands and full proof boundaries are given in Chinese section 1015.


## Single-test root criterion, prime bound twelve million, and PM1 boundary correction

The quadratic equation $`t^2+t+1/3=0`$ simplifies further. By Vieta's formula, $`s_+s_-=(t_+/3)(t_-/3)=1/27=(1/3)^3`$ is always a cube, so $`s_+`$ is a cubic residue if and only if $`s_-`$ is; only one sign needs to be tested. Moreover, for $`p\equiv1\pmod3`$, when 2 is a cube the universal root exists iff $`s_+=(\zeta-1)/9`$ is a cube, and when 2 is a non-cube it exists iff $`s_+`$ is a non-cube. Consequently **delta 2 and delta 4 have the exact same usable prime sets for both PM0 and PM1**. `experiments/special_root_criterion.h` implements this single-test criterion.

Classifying all **788,058 primes** up to 12,000,001 took about **0.950 seconds**, with zero mismatches against the two-sign criterion below one million and exhaustive root enumeration on large-prime samples. There are 569,186 usable PM0 primes and 87,623 usable PM1 primes in this range. An initial harness negated the no-root flag in its PM1 comparison and let every thread scan all primes; a second run compiled in parallel before the edit landed. Both raw outputs are preserved (`work/special_root_criterion_to12m_v1.txt` and `_v2.txt`); the criterion header was unchanged and the corrected report is `work/special_root_criterion_to12m_v3.json`.

`experiments/special_witness_scan_v1.cpp` scanned the ten-to-twelve-million interval for both PM0 and PM1 in about **0.863 seconds**. Witnesses below one million match the validated v3 PM0 and v2 PM1 files exactly. Extending the prime bound to twelve million newly covered 199,126 integers; the streaming local prefilter found **464 locally eligible candidates** (417 delta-2 and 47 delta-4, including 462 PM0 and 2 PM1) in about 9.702 seconds among the 76,371 then-unresolved candidates. See `work/special_ge1m_12m_v2_prefilter.json`.

**PM1 boundary predicate audit and fix.** The per-candidate arithmetic assertion in the new prefilter caught a boundary typo in the earlier compact PM1 predicate. The excluded $`k\equiv0\pmod p`$ classes are $`n\equiv1\pmod{p^2}`$ and $`n\equiv-1\equiv p^2-1\pmod{p^2}`$, whereas $`p-1=-1+p`$ is the valid $`k=1`$ class (for example $`n=10000656,\ p=10000657`$). Earlier v48–v51 predicates excluded $`1`$ and $`p-1`$ instead. The exact predicate is
$$
(n\bmod p=1\land n\bmod p^2\ne1)\lor(n\bmod p=p-1\land(n+1)\bmod p^2\ne0).
$$
The dedicated audit (`work/pm1_boundary_predicate_audit_v1.json`) confirms that all 35 PM1 primes used in v49 lie between 360,649 and 848,791, so $`p^2>12000000`$ and $`p<n`$; neither boundary residue occurs for those integers, leaving the v49 proofs and v50's inherited PM1 guards unaffected. PM0 predicates were exact. No v51 sample proof hit $`p^2-1`$ for a small prime; two v50 integers (`10778737` and `11829247`) satisfy $`n\equiv19^2-1\pmod{361}`$, and their logs show the PM0 guard fired first before any PM1 branch. The earlier v50-versus-v51 output comparison used the same old predicate on both sides and did not test those boundary residues. All builders and acceptance checks now use the exact predicate, and v52 has passed its independent audits:
- Every one of the 111,022,673 residues across the 41 small moduli matches the original sets; the remaining 281 large moduli were checked with sparse sets after an initial dense $`p^2`$ allocation caused page thrashing (peak memory fell to about 16 MB). The old predicate differed on exactly two boundary residues per prime.
- All 464 newly used large primes were exhaustively verified to have no base root for either delta in about 23.773 seconds (`work/special_v52_exhaustive_audit.txt`).
- Nine strict GP boundary cases using `pm1_exact_special_class` extracted from v52 passed (`work/pm1_v52_gp_boundary_check.json`); an initial inline snippet mistakenly called GP's nonexistent `assert` and was rerun with `if(...,error(...))`, as noted in the acceptance record.
- Independent 512-bit v52 reproofs of `10778737` and `11829247` completed in about 102.746 and 96.961 seconds with identical status counts and solutions as v50 and no PM1 $`p=19`$ branch hit; real witnesses 3, 4, and 20 passed (`work/pm1_v52_boundary_reproof_acceptance.json`).

Batch 25 for the 464 candidates is running; whole-integer conclusions will be recorded only after full proof, acceptance, and index closure.

The completed GP proof for 10059727, whose outer Python driver exited during the interruption before writing its report, was validated from the original proof and log files, archived, and indexed. The contiguous prefix advanced to 62,848, and the single-instance prefix monitor continues from 10062849.


## Reserve benchmark toward one hundred million

To test scaling toward $`10^8`$, `special_witness_scan_v2.cpp` adds an output-prime threshold. On 10,000,001–12,000,000 with threshold 0, its 1,306,899 witness lines are identical to v1. A full scan over **90,000,000 integers** (10,000,001–100,000,000) and **5,761,453 primes** up to 100,000,001, using only **four threads** alongside production jobs, classified all primes in about **15.389 seconds** and finished the entire scan in about **31.798 seconds**. The two witness arrays use 720,000,000 bytes and peak child RSS was about 846,216 KB. Special witnesses cover **51,618,033** integers (about 57.35%), of which **5,592,342** have their smallest witness prime above twelve million. Combined with the bounded-memory streaming prefilter, special-candidate generation and local prefiltering are no longer a bottleneck at the hundred-million scale; full curve and Thue proofs of the locally eligible remainder remain the main cost. This benchmark is a throughput and coverage reserve only and classifies no integer beyond the current certified evidence. See `work/special_witness_10m_to100m_p100m_v2_scan.json` and Chinese section 1017.

The twenty-first GPU batch-32 production acceptance (`work/gpu_batch32_v2_twentyfirst_acceptance.json`) also passed, checking 1,662 batch reports and 52,512 complete proofs (45,036 since the twentieth round). All raw sections, log SHA-256 hashes, and reparsed per-integer sources were clean, with no new non-cubic solution; 508 GPU-unresolved integers remain queued for CPU fallback. The 927-segment append checkpoint was consistent at 1,239,517 certified integers.

Reviewing the retry monitor also exposed repeated wasted work on 11942799, which had timed out across 18 batches on both the standard path (3600 s) and the norm-representative balanced fallback (900 s). A single run with the direct `thue(tnf,D)` solver (`experiments/thue_balanced_direct_v1.gp`, 512-bit precision) completed its full proof in about **2388.589 seconds** with no solution (`work/extension_12m_direct_retry_11942799_acceptance.json`). Once archived, it was automatically removed from the retry monitor's pending set, eliminating further repeated retries on this integer.



## Rational norm representatives, the large-regulator CF precision trap, and batch 25 closure

All **464 locally eligible candidates** from batch 25 (417 delta-2 and 47 delta-4) are now fully proved at the whole-integer level, independently accepted, and closed in the evidence index; **none has a cubic solution**. Of these, 463 were reproved with v52 and its timeout-resolution solver (median about 95.4 seconds) and one had already been certified before selection. The last unresolved integer, 11670511, timed out at 900 and 3600 seconds on the norm-representative path and stalled again on direct `thue(tnf,D)`, until the filtered-representative fix below solved it. See `work/extension_12m_pm1_extended_batch_v25_resolved_acceptance.json` and `work/extension_12m_special_v52_batch_v25_scope464_index_closure.json` (`SPECIAL_V52_SCOPE464_INDEX_CLOSURE_OK 464 SOLUTIONS 0`).

**Why the hardest integers stalled.** Inspection of PARI's `thue.c` and the live runs exposed two compounding causes:
1. **Overly conservative CF error bound at large regulator.** For pure cubic fields $`\mathbb{Q}(\sqrt[3]{d})`$ with $`d\approx10^7`$, the regulator $`R`$ can reach millions ($`R\approx5.89\times10^6`$ for 10062849 and $`8.47\times10^6`$ for 11670511), so $`|\varepsilon_2|\approx e^{-R/2}`$. `CF_1stPass` uses $`|\varepsilon_2|\cdot2^{\mathrm{prec}-1}`$ as the inverse error bound on $`\arg(\varepsilon_2^2)/(2\pi)`$, demanding millions of bits before attempting continued-fraction reduction. In fact Baker's bound is only about $`1.5\times10^{17}`$, so roughly **131 bits** suffice to reduce the unit-exponent bound to $`B_0\approx1.33`$ in a single pass. Each failed precision check makes `LargeSols` double precision and rebuild `inithue` from the expanded fundamental unit (millions of digits).
2. **Factored rational representatives bypassed the primitive filter.** For 11670511 and $`D=3112136=146^3`$, 20 norm representatives were reduced by the split-prime CRT filter to the single rational integer $`146`$, returned in factored matrix form `[2, 1; 73, 1]` (`t_MAT`). Because `primitive_reps` ran before `expandnorm` and only inspected `t_INT`/constant `t_POL`, it kept $`146`$ and passed it into the CF precision trap. Likewise, for 10062849 with $`D=8,512`$, the CRT survivors were the rational integers $`2`$ and $`8`$.

**Exact criterion for dropping rational representatives.** Write $`n=dm^3`$ with $`d`$ cube-free; we solve $`p^3-dz^3=D`$ with $`z=mq`$ and $`\gcd(p,q)=1`$. A short valuation/trace argument proves that if $`\beta\in\mathcal{O}_K`$ and $`r\beta=p-z\theta\in\mathbb{Z}[\theta]`$ ($`r\in\mathbb{Z}_{>0}`$), then $`r\mid p`$ and $`r\mid z`$, even when $`\mathcal{O}_K\ne\mathbb{Z}[\theta]`$. Consequently, a rational representative $`\mu=r`$ with $`|r|>1`$ can yield $`\gcd(p,q)=1`$ only if $`r\mid m`$. Whenever $`r\nmid m`$ (in particular for all $`|r|>1`$ when $`n`$ is cube-free), $`\mu=r`$ can be discarded unconditionally. Moreover, PARI's `thue(tnf,D,ne)` runs Baker/CF only on the supplied representatives `ne`, while `MiddleSols` and `SmallSols` still exhaust all $`|z|\le x_3`$ using a bound $`x_3`$ independent of `ne`. The full proof is in Chinese section 1018.

**Implementation and validation.** `experiments/thue_compact_filtered_direct_v1.gp` (builder `experiments/build_compact_filtered_direct_v1.py`, manifest `work/compact_filtered_direct_v1_manifest.json`) expands the CRT survivors first, drops rational $`r\nmid m`$, and calls `thue(tnf,D,nf)`:
- Real witnesses 3, 4, and 20 reproduce all known solutions (`work/compact_filtered_direct_v1_smoke_report.json`).
- A branch-by-branch regression (`experiments/audit_compact_filtered_thue_v1.gp`) compared valid primitive solutions against full `thue(tnf,D)` on **96 integers, 736 divisors $`D`$, and 1,476 norm representatives** across varied integral bases and $`m>1`$ cases: **all solution sets matched**, while only 40 representatives survived filtering (about 97.3% eliminated).
- Unconditional whole-integer proofs completed in **221.304 s** for 11670511 (4,056 norm representatives, all filtered out), **118.905 s** for the prefix gap 10062849 (149 representatives, all filtered out; `work/extension_12m_early_10062849_direct_v2_acceptance.json`), and **31.768 s** for GPU-pending 11820231. An 8-integer pilot drawn from the 1,513 integers that had exhausted all six mainline retry stages (about 6,000 s of timeouts each) succeeded **8/8 in 54.395–202.155 s** (`work/compact_filtered_v1_hard_pilot_report.json`).

The prefix continuation monitor now runs `--version 2` with this solver, and a single-instance stubborn-integer sweeper (`experiments/sweep_stubborn_compact_filtered_v1.py`) continuously reproves, archives, and independently verifies mainline last-stage timeouts. The production mainline solver is unchanged, and no unfinished interval is claimed as classified. The twenty-second GPU batch-32 acceptance (`work/gpu_batch32_v2_twentysecond_acceptance.json`) also passed, checking 1,710 batch reports and 54,018 complete proofs (8,982 new) with zero new non-cubic solutions.



## Fast unconditional class-group and unit certification at large regulator (v3)

After the filtered-representative fix reduced whole-integer Thue work to a few seconds, profiling showed that **over 95% of stubborn-integer runtime** had moved to unconditional number-field certification (for 10062849, 115.8 of 119.7 seconds). Two new experimental PARI C libraries keep the exact same mathematical certification requirements while removing the dominant constant-factor bottlenecks:

- **Class group (`experiments/pari_cubic_class_certify_bigfb_fastlll.c`).** PARI's `bnfcertify0` proves that every prime ideal $`P`$ up to Zimmert's bound $`B=\lceil e^{-1.37420604}\sqrt{|D_K|}\rceil`$ lies in the subgroup $`H\le\mathrm{Cl}(K)`$ generated by `bnf`'s tiny factor base (about 104 ideals, $`p\le509`$), forcing randomized smooth-relation search on every prime. The new library first builds an extended factor base $`V_{\mathrm{ext}}`$ of all prime ideals of norm $`\le L=20000`$ (about 2,300 ideals) and proves $`[Q]\in H`$ for each $`Q\in V_{\mathrm{ext}}`$ once via `isprincipal(bnf,Q)`. Random-walk iterations drop from 8,249 to **0** on a 64,336-prime slice. It also replaces PARI's general-purpose real-matrix `ZM_lll` inside the short-vector search with a pure-C double-precision 3D LLL on cached Cholesky matrices (with automatic fallback to `SPLIT`); every candidate relation is still verified by PARI's exact ideal-valuation check `factorgen`/`divide_p`. Across 24 cubic fields ($`h\in\{1,2,3,4,6,12\}`$), results and prime counts $`\pi(B)`$ match `bnfcertify0(bnf,1)` exactly. On the full Zimmert bound for 10069743 (863,837 primes up to 13,240,067), 4-worker wall time fell from **112.740 s to 7.680 s (14.7x)** (`work/audit_class_certify_bigfb_fastlll.txt`).
- **Unit group (`experiments/pari_unit_certify_compact_parallel.c`).** Instead of expanding the multi-million-digit fundamental unit via `bnf_build_units` and reducing that polynomial modulo ~135,000 primes $`q`$, the library passes `bnf_compactfu` / `bnf_build_cycgen` factored matrices directly to PARI's native `famat_to_Fp_coprime`. All numerator and denominator primes of the factored generators are added to `bad`, so every evaluation at $`q\nmid\mathrm{bad}`$ lies in $`\mathbb{F}_q^\times`$. For the >99.99% of primes $`p\nmid 2h`$ where `beta` has a single column, the $`1\times1`$ rank test only checks $`\varepsilon^{(q-1)/p}\not\equiv1\pmod Q`$, avoiding $`O(\sqrt p)`$ discrete logarithms. When $`R>30`$, $`T_2(\varepsilon)>2^{30}`$ so PARI's `lowerboundforregulator` always falls back to `regulatorbound(bnf)`, which is called directly with identical bounds. Unit certification for 10062849 fell from **95.069 s to 6.682 s (14.2x)**, and for 11670511 to **8.563 s**, with bounds and prime counts identical to the original (`work/audit_unit_certify_compact_parallel.txt`).

Combining both libraries with the filtered-representative Thue path gives `experiments/thue_compact_filtered_direct_v3.gp` (manifest `work/compact_filtered_direct_v3_manifest.json`). Real witnesses 3, 4, and 20 pass; whole-integer unconditional proofs now take **9.084 s** for 10062849 (7.903 s certification, 0.675 s filtering) and **42.586 s** for 11670511 (4,056 norm representatives). On the 8-integer mainline-timeout pilot running 8-way concurrently, each integer finished in **9.702–22.123 s** (22.147 s total wall time, versus 211.851 s with v1 and ~6,000 s timeouts on the mainline), with no solutions (`work/compact_filtered_v3_hard_pilot_report.json`). The prefix continuation monitor (`--version 3`) and the stubborn-integer sweeper now use v3; the production mainline solver is unchanged. Full details and reproduction commands are in Chinese section 1019.



## v3 benchmark on mid-ladder mainline retries

Beyond the completely stuck tail, the mainline retry funnel shows 12,091 integers reaching `fullcrtbalanced`, 10,198 reaching `fullcrthp` (1,200 s limit), and 5,311 reaching `fullcrtlong32` (1,800 s limit). A 12-integer sample (`work/v3_midretry_sample.txt`) drawn from integers that had already burned at least 1,770 s before reaching `fullcrtlong32` was reproved with v3 (512-bit precision, 8-way concurrent): **all 12 completed in 9.355–48.505 s each (48.511 s total wall time), zero unresolved, zero solutions** (`work/compact_filtered_v3_midretry_report.json`). Thus v3's representative filtering and fast unconditional certification compress the cost of the mainline's most expensive ~0.8% retry integers by about two orders of magnitude, making it a direct candidate for the hundred-million-scale mainline solver. The twenty-third GPU batch-32 acceptance (`work/gpu_batch32_v2_twentythird_acceptance.json`) also passed, checking 1,726 batch reports and 54,527 complete proofs with zero new non-cubic solutions.



## Removing the sequential batch bottleneck on 11,500,001–12,000,000

Load-balancing analysis of `work/extension_12m_progress.json` showed that while the two CPU segments (10M–11M and 11M–11.5M) were ~78–83% done at ~3 integers/s, the GPU batch-32 segment (11.5M–12M) had processed only ~61,552 of 500,000 integers in four days (~**0.17 integers/s**, nearly a month remaining). Each GPU batch has a timeout of `180 * 32 = 5760 s`: the GPU sieve itself takes milliseconds, but 1–4 survivors per batch fall through to the legacy single-core GP solver, so one large-regulator integer stalls an entire batch for hundreds or thousands of seconds while all 8 GPUs sit idle at 0% utilization.

Because `run_gpu_batch_worker.py` calls `refresh_global_skip()` before every batch and skips integers already present in `work/extension_12m_evidence.json`, we added a conflict-free cooperative CPU pipeline (`experiments/run_fast_segment_12m_d.py`):
- **Stage 1** runs `experiments/thue_crt_joint_descent_v76_fastcert.gp` (identical to locked v75 except for the verified representative-filtering order fix and the fast class/unit certifiers) with `NESELECT=1, NUMSPLIT=32, SPLITLIM=10000` and a 25 s cap.
- **Stage 2** immediately escalates any timeout or precision loss to `thue_compact_filtered_direct_v3.gp` (512-bit precision, 240 s cap) instead of the legacy multi-thousand-second retry ladder; rare still-unresolved integers are deferred to the stubborn sweeper without blocking the queue.
- Validated certificates are atomically archived into `work/extension_12m_gpu_retry/thue_retries`, so the existing collector adopts them and the GPU workers skip them automatically; active GPU batches are also avoided when scheduling.

Two 300-integer pilot windows (`11510001–11510600`) produced 583 non-cube certificates, all independently verified via `inspect_source` with zero solutions and zero deferred integers. Running 48 workers alongside existing production achieved ~**2.1 integers/s** (>12x the GPU segment's prior rate). A 64-worker cooperative run over the full 11,500,001–12,000,000 segment is now active, cutting the estimated twelve-million completion horizon from nearly a month to roughly 1–2 days. See Chinese section 1021.



## Unified two-stage v76+v3 pipeline across the full twelve-million range

The 64-worker cooperative segment on 11,500,001–12,000,000 reached **5.143 integers/s** (~91.5% solved directly in stage 1 by v76, ~30x the prior GPU-segment rate), and the contiguous certified prefix advanced to 306,384. Meanwhile, the legacy 128-worker `cpu_b` and 64-worker `cpu_c` schedulers together contributed only ~2.9 integers/s because ~0.8% of integers still burned thousands of seconds in the legacy retry ladder.

Using the audited `experiments/repartition_12m_cpu.py` tool, both legacy schedulers were frozen, checked for any just-completed temporary proofs, cleaned of incomplete temporary files, and stopped with conflict-free checkpoint validation (`work/extension_12m_b_to_fast_v1_repartition.json` and `work/extension_12m_c_to_fast_v1_repartition.json`); no production script or locked solver file was modified. The CPU fleet is now unified under two cooperative v76+v3 drivers (`--tag 12m_ab` with 128 workers on 10,000,001–11,500,000, and `--tag 12m_d` with 96 workers on 11,500,001–12,000,000 avoiding active GPU batches), backed by the v3 stubborn sweeper collecting all `deferred_n` from `fast_segment_*_status.json`. At the transition, 1,287,383 integers were certified with ~712,617 remaining; the estimated time to full twelve-million closure is now roughly 10–12 hours. See Chinese section 1022.



## Stage-1 128-digit precision: eliminating duplicate certifications

Early in the unified run, stage 1 (v76 at PARI's default 19-digit precision) frequently hit `e_PREC` inside `thue` or the 25 s cap, after which stage 2 (v3 at 512 digits) repeated the exact same class-group and unit certification from scratch. As shown in section 1018, CF reduction for these fields only needs ~131 bits (~40 decimal digits), and our C certifiers rely on `double`/word arithmetic independent of GP's `realprecision`. On a 12-integer sample that had just fallen through to v3, running v76 directly with `-D realprecision=128` solved **12/12 in 20.018–36.762 s each** (36.770 s total wall time at 12-way concurrency) with zero precision errors. Stage 1 of `run_fast_segment_12m_d.py` now runs at `-D realprecision=128` with a 75 s cap, allowing ~99% of integers to finish in a single pass without paying certification twice.



## Chunked GP workers and write-once archiving

Profiling stage 1 showed two engineering bottlenecks on top of the mathematical work:
1. **Per-integer GP startup.** Spawning a fresh GP process for every integer costs **0.3035–4.1514 s** even with an empty `NLIST` (parsing 115 KB of bulk tables and `dlopen`-ing five shared libraries), whereas post-certification sieve/norm work per integer is only 0.111–3.673 s. `experiments/thue_v76_chunk_runner.gp` wraps each integer in `BEGIN_N n` / `CHUNK_FINISHED n n` / `END_N n` markers (single-line GP loop, since top-level multi-line `for` mis-parses in GP). `run_fast_segment_12m_d.py` now runs chunks of 8 integers per GP process (25 s per-integer budget), harvests every completed per-integer section after standard `single_success` and clean-log checks, and sends only unfinished chunk-tail integers to v3 individually. On a 32-integer test window (`11621001–11621032`), 26 were harvested directly from chunks and 6 finished in v3, with 0 deferred and all 32 certificates independently verified.
2. **Write-once archive without races.** Concurrent pipelines occasionally overwrote the same `<n>_fullCuberoot.txt` with different valid proofs for the same integer, invalidating the previously indexed SHA-256. Both `run_cuberoot_reproof.py` and the segment driver now publish certificates via atomic `os.link` (write-once, `.log` before `.txt`), writing to a `<n>_fullCuberoot_<hash16>.txt` sibling if an identical-named file with different bytes already exists. Indexed files are therefore immutable, while each report's `proof` and `certificate` remain byte-identical. Both main pipelines (128 and 96 workers) have been restarted in chunked mode. See Chinese section 1024.



## Pure-cubic prime splitting for class certification (v77 / v4)

After chunking, profiling showed that ~54% of the remaining class-certification time was spent in PARI's generic `idealprimedec_limit_norm` and `pr_hnf`. For a pure cubic field $`K=\mathbb{Q}(\theta)`$ with $`\theta^3=d`$ cube-free, the index $`[\mathcal{O}_K:\mathbb{Z}[\theta]]`$ divides 6, so $`\mathbb{Z}[\theta]`$ is $`p`$-maximal for every prime $`p>3`$. Hence for $`p>3`$ with $`p\nmid d`$:
- For $`p\equiv2\pmod3`$, the unique degree-1 prime above $`p`$ corresponds to $`r=d^{(2p-1)/3}\bmod p`$ (one modular exponentiation); the degree-2 factor has norm $`p^2`$ above the Zimmert bound, and $`(p)=P_1P_2`$ is principal.
- For $`p\equiv1\pmod3`$, $`d^{(p-1)/3}\not\equiv1`$ immediately skips inert primes (two-thirds of them); otherwise `Flx_roots` gives the three roots, and only two degree-1 primes need testing since $`(p)=P_1P_2P_3`$.
- The HNF of $`P=\ker(\mathcal{O}_K\to\mathbb{F}_p, x\mapsto r)`$ in the integral basis $`[1,\omega_2,\omega_3]`$ is simply $`[p, -w_2, -w_3; 0,1,0; 0,0,1]`$ where $`w_i=\omega_i(r)\bmod p`$. Phase 1 also skips $`p\le L`$ entirely (already verified in Phase 0).

`experiments/pari_cubic_class_certify_purecubic_v2.c` passed on 26 pure cubic fields (including $`d=4,9,12`$ and index-3 integral bases) with prime counts identical to `bnfcertify0` and zero fallbacks (`work/audit_class_certify_purecubic_v2.txt`). Back-to-back same-load comparisons on 10069743 measured **10.293 s vs 16.079 s** and **7.868 s vs 12.011 s** (1.53–1.56x faster than `bigfb_fastlll`, >20x faster than the original PARI certification; `work/compare_cert_v1_v2.txt`). Both pipelines, the prefix monitor, and the stubborn sweeper now run v77 (`thue_v77_chunk_runner.gp`) with v4 fallback (`thue_compact_filtered_direct_v4.gp`). See Chinese section 1025.



## Worker rebalancing and twenty-fourth GPU acceptance

The twenty-fourth GPU batch-32 acceptance (`work/gpu_batch32_v2_twentyfourth_acceptance.json`) passed, checking 1,765 batch reports and 55,745 complete proofs with zero new non-cubic solutions. With v77/v4 chunk harvesting at 99.7–99.8% and zero deferred integers, per-worker throughput is equal across both segments; since ~420,153 uncertified integers remain in 11,500,001–12,000,000 versus ~259,659 in 10,000,001–11,500,000, the 224 workers were rebalanced from (128, 96) to **(88, 136)** so both segments finish together (~8 hours sooner on the critical path).



## Unit-certification bitset experiment and balanced twelve-million ETA

`experiments/pari_unit_certify_purecubic_v2.c` tests a prime bitset with stride $`1+2kp`$ jumps, binary-search `bad`-prime filtering, and an inert-prime skip before `idealprimedec_limit_f`. An initial version that linearly scanned a precomputed prime array for each $`p`$ was slower (23.059 s vs 6.480 s on 10062849) despite passing all 26 fields; after switching to stride jumps plus the bitset and keeping PARI's native `modpr` evaluation, same-load timings were **6.095 s vs 7.581 s** on 10062849 (1.24x) and **9.469 s vs 9.230 s** on 11670511 (parity), all 26 fields matching (`work/test_unit_purev2.txt`). Because unit certification is now only ~30% of per-integer time, the 224-worker v77/v4 pipelines continue uninterrupted and this library is kept as a reserve component for the hundred-million scale. At 1,329,031 / 2,000,000 certified integers (66.45%), combined throughput is **~9.95 integers/s**, with balanced segment ETAs of ~17.7 h and ~19.3 h and zero conflicts.



## Child-CPU comparison at the hundred-million scale

Using `getrusage(RUSAGE_CHILDREN)` to measure total CPU across all forked certification workers:
- **10069743** ($`10^7`$ scale, 863,837 primes): `purecubic_v3` (`__int128` norm form + shared odd SPF sieve) used 3,865 CPU-ms vs 4,235 CPU-ms for production `purecubic_v2` (9.6% less CPU).
- **99999989** ($`10^8`$ scale, 2,651,562 primes up to Zimmert bound 43,827,882): V3 used 15,180 CPU-ms vs 14,726 CPU-ms for V2 (`work/compare_rusage_v2_v3.txt`). Building the 512 MB shared SPF sieve costs ~1.5 CPU-s per field, canceling the per-prime lookup savings.

Thus production `purecubic_v2` already achieves ~**15 CPU-seconds per full unconditional cubic class-group certification at $`10^8`$** (~16 s wall on 4 workers), and no SPF change is warranted. A diagnostic on prefix gap 10837044 showed its slow $`D=47137738832260686820`$ branch has 16,281-bit representatives and a single Thue solution $`(3612348,1)`$ rejected by $`3\nmid z`$; the prefix monitor is completing its whole-integer closure. Global progress stands at **1,339,409 / 2,000,000 certified (66.97%)** at **~10.38 integers/s** (~17–18 h remaining).



## Lazy unit certification for class-number-one large-$`D`$ branches (v78 / v5)

Investigating prefix gap 10837044 ($`d=401372, m=3, h=1, R\approx114694`$) exposed a distinct slowdown unrelated to large regulators: on the `UNCONDITIONAL_FAST_FIELD` path ($`h=1, R>2000`$), `tnf` keeps the default unit-index bound $`\mathrm{Ind}=\lfloor5R\rfloor=573469`$. For the large divisor $`D=47137738832260686820`$, $`\mathrm{Ind}\ne1`$ forces PARI's `LargeSols` onto `get_Bx_LLL` plus an inflated `SmallSols` enumeration, stalling the integer for over 45 minutes, whereas $`\mathrm{Ind}=1`$ enables the fast CF + `TrySol` path.

Because the unit-index bound depends only on the regulator lower bound (not the class group), v78/v5 now certify the unit group **lazily**—only when a divisor of an $`h=1, R>2000`$ field actually reaches `thue(tnf,D,nf)`—setting $`\mathrm{Ind}=1`$ and filling `compact_prime_info`, at zero extra cost for integers that never call `thue`. A GP copy-on-write subtlety (`cached_tnf[7][7]=1` detaches `cached_tnf[7]` from the previously aliased local `tnf`, caught by printing `tnf_Ind=573469 cached_Ind=1`) was fixed by refreshing `tnf=cached_tnf`. Integer 10837044 now finishes its unconditional proof in **15.746 s** (`work/compact_filtered_v5b_10837044_report.json`, >150x faster), and witnesses 3, 4, 20 pass. Both main pipelines, the prefix monitor, and the stubborn sweeper are now running v78/v5.



## Prefix gap 10837044 closed and twenty-fifth GPU acceptance

The v5 prefix monitor completed and independently accepted the full unconditional proof of 10837044 in **24.958 s** (`work/extension_12m_early_10837044_direct_v5_acceptance.json`, no solutions), with the write-once archive publishing `<n>_fullCuberoot_2c919557198ac262.txt` alongside the existing certificate as designed. The twenty-fifth GPU batch-32 acceptance (`work/gpu_batch32_v2_twentyfifth_acceptance.json`) also passed, checking 1,794 batch reports and 56,390 complete proofs with zero new non-cubic solutions. Global certified coverage stands at ~**1.350 million / 2.000 million (67.48%)** with no conflicts.



## Final acceptance dry-run and `CUBE_DESCENT_DEFER` semantics

`experiments/accept_extension_12m_final.py` is ready for final closure and passed a `--dry-run` (`work/extension_12m_prefinal_dryrun.json`): it verified the 958-segment append-chain hashes and re-hashed/re-validated 500 sampled certificates in 17.69 s, and independently re-verified via `validate_cube_proof(12000000)` that the cube-class good integers in 10,000,001–12,000,000 are exactly `10218313, 10360232, 10648000, 10793861, 11089567, 11239424, 11543176, 11697083`. In `--final` mode it requires all 2,000,000 integers certified with zero conflicts, re-hashes and re-validates every certificate and log, checks all cube-class witnesses against the extension solutions index, lists any non-cubic good integers, and writes the merged 1–12,000,000 good-integer list.

On 10852864 ($`n=8^3\cdot21197`$), `reprove()` had rejected a complete 1.1 s proof solely because the optional cubic-descent heuristic printed `CUBE_DESCENT_DEFER` before returning 0 and falling through to exact `bnfisintnorm` + `thue` (`ne=480, after=0`). `reprove()` now inspects the executed solver's source to confirm that `CUBE_DESCENT_DEFER` returns 0 into the exact Thue path (never skipping a branch) before accepting such proofs; 10852864's existing proof passed this revalidation and was archived write-once. Global coverage is **1,358,681 / 2,000,000 (67.93%)** with zero new non-cubic good integers and zero conflicts.



## Shared odd-prime bitset for unit certification (v79 / v6)

`getrusage(RUSAGE_CHILDREN)` showed that unit certification—despite testing only ~45,166 primes at $`10^7`$—consumed **9,425 CPU-ms**, 2.2x the CPU of class certification over 863,837 primes. Per-stage timing attributed **92%** of that CPU to `u_forprime_arith_init` / `u_forprime_next`: PARI's `forprime.c` (line 661) explicitly skips sieving whenever the progression modulus $`q\ne1`$ (`/* FIXME: should sieve as well if q != 1 */`), falling back to full `uisprime` BPSW tests on every candidate $`1+2kp`$.

`experiments/pari_unit_certify_compact_v3.c` builds a single shared odd-composite bitset up to $`Q_{\max}=48B+200000`$ via `mmap(MAP_SHARED|MAP_ANONYMOUS)` **before** `fork()` (~1.6 MB shared at $`10^7`$, built once for all workers). Each prime $`p\nmid 2h`$ then steps directly over $`1+2kp`$ with a ~2 ns bit lookup, binary-searches the small `bad`-prime list, skips inert $`q\equiv1\pmod3`$ via $`d^{(q-1)/3}`$, and only calls `idealprimedec_limit_f` + `nf_to_Fp_coprime` on splitting primes (with fallback beyond $`Q_{\max}`$). On 26 cubic fields, bounds and prime counts match the original exactly; on 10062849, total CPU fell from **9,425 ms to 873 ms (10.8x less CPU)** and 4-worker wall time from **10,336 ms to 2,857 ms (3.6x)** (`work/audit_unit_certify_compact_v3.txt`).

Both the regular and the lazy $`h=1`$ unit certifications in v79 (`thue_v79_chunk_runner.gp`) and v6 (`thue_compact_filtered_direct_v6.gp`) now use `compact_v3` with the full fallback chain preserved; smoke witnesses 3, 4, 20 and whole-integer reproofs of 10062849 and 10837044 passed, and all four pipelines have transitioned to v79/v6. See Chinese section 1032.



## Twenty-sixth GPU acceptance and zero-extra-memory class certification experiment

The twenty-sixth GPU batch-32 acceptance (`work/gpu_batch32_v2_twentysixth_acceptance.json`) passed, checking 1,832 batch reports and 56,925 complete proofs with zero new non-cubic solutions. Global coverage reached **1,372,662 / 2,000,000 (68.63%)** with contiguous prefix 866,969 and no conflicts. With unit certification reduced to 0.87 CPU-s, `experiments/pari_cubic_class_certify_purecubic_v4.c` tests three zero-extra-memory class-certification optimizations (exact `__int128` norm form, skipping `idealval(I,P)` when $`q\ne p`$, and scalar cube roots $`d^{(2p+1)/9}`$ / $`d^{(p+2)/9}`$ for $`p\equiv4,7\pmod9`$), All 26 cubic fields passed with zero fallbacks. `RUSAGE_CHILDREN` total CPU (`work/test_purecubic_v4_cpu.txt`): on 10069743, V4 used **3,474 ms vs 3,811 ms** for V2 (8.8% less CPU); on 99999989 ($`10^8`$), V4 used **14,142 ms vs 14,321 ms** (1.2% less CPU, with fallbacks reduced from 138 to 13). Because restarting the 224-worker fleet costs more ramp-up time than this marginal gain saves, production continues uninterrupted on v79/v6, and V4 is kept as a reserve component for the hundred-million scale.



## Integer-norm class certification (v5), fork-escape guard, and reverse-scan GPU fleet (v80 / v7 / v81)

Profiling under full production load showed that per-integer congruence sieving and Thue calls take a median of only 188.5 ms, while unconditional class-group certification of the nearly one-new-field-per-integer cubic fields $`\mathbb{Q}(\sqrt[3]{d})`$ dominates CPU usage. Three upgrades were developed, verified, and rolled out across all CPU and GPU pipelines:

1. **Exact integer norm form + 64-bit trial division (`experiments/pari_cubic_class_certify_purecubic_v5.c`).** PARI's `factorgen -> can_factor` was computing a high-precision matrix norm followed by `Z_ppo(N, F->prodZ)`—a GCD against the ~8,686-digit product of all factor-base primes—up to 27 times per prime ideal across ~1–2.6 million primes per field. Since Minkowski's theorem gives small quotients $`Q=|N(m)|/p`$, v5 evaluates an exact `__int128` homogeneous cubic norm form on the integral basis (allowing denominator 1, 3, or 9 for $`d\equiv\pm1\pmod9`$, verified at two independent points $`(3,-5,7)`$ and $`(-2,3,2)`$; this also caught and fixed a sign slip in v4's interpolation), checks $`L`$-smoothness of $`Q`$ via 64-bit trial division, and only allocates PARI objects to run PARI's exact `ZC_nfval` ideal valuations on smooth relations. Total CPU (`work/test_purecubic_v5_fix.txt`): on 10069743 ($`10^7`$), **1,993 ms vs 4,259 ms** for v2 (**53.2% less CPU**); on 99999989 ($`10^8`$), **7,701 ms vs 14,309 ms** (**46.2% less CPU**, 9.58 s wall vs 15.38 s), with fallbacks reduced from 138 to 6.
2. **Fork-escape guard (`pari_unit_certify_compact_v4.c` and `purecubic_v5.c`).** Duplicate `BEGIN_N` blocks and negative `gettime()` values on stubborn integers revealed that forked certification children hitting `e_STACK` on GP's default 8 MB initial stack were `longjmp`-ing into the outer GP `iferr`, escaping back into the interpreter loop and re-running scheduled integers concurrently (21% of recent chunks hit slow `thueinit` fallbacks this way; strict `single_success` validation always rejected the interleaved outputs, so proof soundness was never affected). Both libraries now call `fflush(NULL)` before `fork()` and wrap every child body in `pari_CATCH(CATCH_ALL) { _exit(1); }`, with 512 MB initial GP stacks. Six historical stubborn integers (`10866970, 10837044, 11553544, 11554678, 10870867, 10876843`) all completed unconditional proofs in **61.05 s total** with zero escapes and clean stderr (`work/audit_v80_clean_summary.json`).
3. **GPU v81 reverse-scan workers (`experiments/run_gpu_batch_worker_v2.py`).** The old GPU batch workers had a 96-minute subprocess timeout (`180*32` s) and scanned forward over the same prefix as the CPU fleet, leaving all 8 GPUs idle most of the time. The new v81 GPU workers share the v80 solver stack (with the GPU `possiblem` sieve audited decision-by-decision against CPU), enforce process-group timeouts (`os.killpg`), and scan **backwards** from 12,000,000 to meet the forward CPU sweep without duplication.

The twenty-seventh GPU batch-32 acceptance (`work/gpu_batch32_v2_twentyseventh_acceptance.json`) verified 1,867 batch reports and 57,508 complete proofs with zero non-cubic solutions. A graceful drain recovered 1,768 additional completed proofs from in-flight chunks before switching both CPU segments (88 + 136 workers), the stubborn sweeper, the prefix monitor, and all 8 GPUs to v80 / v7 / v81. See Chinese section 1034.



## Hundred-million-scale reserve: Hensel modular valuation and direct cubic roots (`purecubic_v6`)

Per-stage profiling of `purecubic_v5` showed PARI's `ZC_nfval` accounting for 37% of prime-scan CPU and `Flx_roots` for 16%. `experiments/pari_cubic_class_certify_purecubic_v6.c` (SHA-256 `3f1df9e66ab7ebd8cb16db85818ffd2c02608f0e4ac2460dece7b6f597c6f614`) addresses both:
- For unramified $`q>200`$ with $`q\nmid 3d`$, every prime ideal above $`q`$ in the extended factor base has degree 1, so $`v_P(m)`$ equals the $`q`$-adic valuation of $`m(\hat r)`$ at the Hensel-lifted root $`\hat r`$ modulo $`q, q^2, q^4`$ (precomputed once per field in 64-bit integers), keeping the exact check $`\sum_{P\mid q} v_P(m) f_P = v_q(Q)`$ and falling back to `ZC_nfval` for small, ramified, or high-multiplicity cases.
- Cube roots of $`d\bmod p`$ for $`p\equiv1\pmod3`$ are extracted directly (a single modular power when $`p\equiv4,7\pmod9`$, Adleman–Manders–Miller when $`p\equiv1\pmod9`$) instead of generic polynomial root finding.

All 26 small fields pass with zero fallbacks (`work/test_purecubic_v6b_cpu.txt`). Total CPU drops from 1,965 ms (v5) to **1,385 ms** on 10069743 ($`10^7`$, 67.5% below v2's 4,259 ms), and from 7,787 ms (v5) to **5,584 ms** on 99999989 ($`10^8`$, **61.0% below v2's 14,309 ms, a 2.56x speedup over v2**). The ongoing 12M run continues uninterrupted on v80/v7/v81; `purecubic_v6` is frozen under `build/pari_cubic_class_certify_purecubic_v6/` ready for the hundred-million campaign. See Chinese section 1035.



## Hundred-million solver chain (v82 / v8) and first GPU v81 acceptance

Auditing unit certification for $`d\to10^8`$ showed that the shared odd-prime bitset in `unit_certify_compact_v4` was capped at $`Q_{\max}\le2\times10^9`$, which would force large-regulator fields into huge sieve allocations or slow BPSW fallbacks. `experiments/pari_unit_certify_compact_v5.c` keeps a small 125 KB bitset up to $`2\times10^6`$, then uses small-prime trial division plus **deterministic 64-bit Miller–Rabin over the first 9 prime bases** (unconditionally exact for all $`n<341{,}550{,}071{,}728{,}321`$), falling back to PARI only beyond that bound. It matched PARI `isprime` on all 200,001 odd integers in $`[10^6+1,1.4\times10^6+1]`$ (zero mismatches), matched v4's prime counts on 21 small fields and on 10062849 / 99999989 under both MR-only and hybrid modes, and ran at the same speed as v4 (918 ms vs 857 ms on 10062849; 104 ms vs 107 ms on 99999989) while removing the large-regulator ceiling.

The hundred-million reserve solvers `experiments/thue_v82_chunk_runner.gp` and `experiments/thue_compact_filtered_direct_v8.gp` combine `purecubic_v6` and `unit_certify_compact_v5` (`work/reserve_100m_v82_v8_manifest.json`); both pass GP syntax checks and whole-integer smoke proofs at `CUBELIMIT=100000000` (`3, 10866970, 11550013, 12000000`, zero fallbacks, clean stderr; `work/smoke_100m_v82.json`).

The first GPU v81 acceptance (`experiments/accept_gpu_v81_production.py`, `work/gpu_v81_first_acceptance.json`) independently re-hashed and verified all 58 batch reports and 928 complete proofs (zero unresolved, zero non-cubic good integers), and four GPU-certified integers cross-checked against CPU-only v80 matched every `base / strong / ne / after` count exactly. Global certified coverage stands at **1,446,825 / 2,000,000 (72.34%)** with contiguous prefix 898,816 and no conflicts. See Chinese section 1036.



## Bitmap evidence tracker for the hundred-million campaign and second GPU v81 acceptance

Full-directory scans plus `set(range(N))` difference operations in the current evidence collector take ~10 minutes per round at 12M and would require ~4 GB of Python integer sets at $`10^8`$. `experiments/bitmap_evidence_tracker.py` tracks certification in a compact `bytearray` (**12.5 MB for $`10^8`$**), applies format-4 base and append-segment TSV records chronologically (`SEARCH_OK` sets a bit, `RETRACTED n` clears it), and advances the contiguous prefix with byte-wise skips. Verified against the live 12M chain (`work/bitmap_tracker_verification.json`): merging all 1,471,082 records took **1.917 s** and rebuilding all 931 certified intervals took **0.144 s**, matching `certified_n`, `contiguous_prefix`, and every interval exactly; a full $`10^8`$-bit prefix scan takes **0.728 s**. For the $`10^8`$ run, workers will append directly to sharded journals so the collector reads only new journal bytes without re-scanning directories.

The second GPU v81 acceptance (`work/gpu_v81_second_acceptance.json`) verified 102 batch reports and 1,631 complete proofs with zero unresolved integers and zero non-cubic good integers. A controlled parallel-scaling test showed a clear shared-cache/memory-bandwidth knee: adding 24 extra CPU workers (224 -> 248) reduced total CPU throughput from ~25.3 to 23.4 integers/s; gracefully draining and removing them (recovering 106 in-flight proofs) raised the 90-second steady-state CPU rate to **27.02 integers/s** (10.22 + 16.80, **+15.6%**), or **~28.3 integers/s** including the 8 GPUs. Global certified coverage reached **1,481,667 / 2,000,000 (74.08%)** with contiguous prefix 911,884 and zero conflicts. See Chinese section 1037.

The companion journal collector `experiments/journal_bitmap_collector_100m.py` checkpoints byte offsets in per-worker JSONL journals so each poll reads only newly appended bytes—no directory scans. On a full replay of 1,494,095 live records (`work/journal_collector_verification.json`), the first poll took 15.82 s and matched the official bitmap and prefix (916,450) bit-for-bit; an incremental no-op poll took **0.0002 s**. Differential testing also caught and fixed an unaligned byte-skip edge case (`8 - (pos & 7)`), verified across 20 randomized out-of-order arrival trials.


## Head-to-head v80 vs v79 audit, zero stubborn backlog, and GPU auto-rebalancing

On six fresh production integers (`10924001—10924003`, `11660001—11660003`) under identical full load (`work/audit_v80_vs_v79_fresh.json`), **v80 finished in 58.24 s vs 123.07 s for v79 (2.11x faster end-to-end)**, with every `base / strong / ne / after` count and conclusion matching exactly. The stubborn sweeper has now cleared **all 1,941 historical stubborn integers** (`pending_uncertified = 0`), and the v80 main segments had zero deferred integers across their first 69,689 completions.

The third and fourth GPU v81 acceptances verified **193 batch reports and 3,038 complete proofs** with zero non-cubic good integers. As shards `11500001—11625000` closed, GPUs 0 and 1 moved to reverse-scanning the `12m_ab` tail; `experiments/gpu_rebalance_on_finish.py` now automatically assigns each freed GPU the next 25,000-integer reverse block of `12m_ab`. Global coverage stands at **1,506,941 / 2,000,000 (75.35%)** with contiguous prefix 921,542 and zero conflicts. See Chinese section 1038.


## Precision loss on $`D=d\delta^3`$ and surgical `e_PREC` self-healing (v83 / v9_inv)

Stubborn integer `11648825` exposed a genuine edge case: on $`D=d`$ and $`D=27d`$, PARI's `thue` raised `e_PREC` (`truncr`) even at 512-bit precision. When $`D=d\delta^3`$, the norm representative is $`\beta=\theta\delta`$ itself, so $`|\beta^{(2)}/\beta^{(3)}|=1`$ degenerates the logarithmic linear form in `LargeSols`. The inverted equation $`v_1^3-Cv_2^3=-E`$ reduces these two branches to tiny right-hand sides $`E=1`$ and $`E=27`$, solved unconditionally via `thueinit(x^3-C,1)` with every mapped solution checked against $`p^3-nq^3=D`$ (closing `11648825` as a bad integer in 149.0 s with `--allow-inverted`).

To keep the main sieve's `NOINVERT=1` zero-overhead path intact, `experiments/thue_v83_chunk_runner.gp` and `experiments/thue_compact_filtered_direct_v9_inv.gp` now trigger a **surgical rescue only when `thue` raises `e_PREC`**: first try the inverted Thue equation if $`E<D`$, otherwise rebuild `tnf` at 2048-bit precision and retry. With global `NOINVERT=1`, `v9_inv` automatically rescued both branches of `11648825` and completed its full proof in 228.7 s. The stubborn sweeper (`experiments/sweep_stubborn_v9_inv.py`) has been upgraded to this self-healing solver for both the 12M tail and the hundred-million campaign. Global coverage stands at **1,532,055 / 2,000,000 (76.60%)** with contiguous prefix 930,963 and zero conflicts. See Chinese section 1039.


## End-to-end hundred-million stack pilot and sixth GPU v81 acceptance

The complete hundred-million production stack is now assembled and verified end-to-end (`work/reserve_100m_e2e_pilot_summary.json`): `experiments/run_fast_segment_v82.py` (chunked `purecubic_v6` + `unit_certify_compact_v5` main sieve, `v9_inv` self-healing fallback, per-worker JSONL journal emission), `experiments/thue_gpu_batch_v83.gp` for GPU workers, and the byte-offset `JournalBitmapCollector` + 12.5 MB `BitmapEvidenceTracker`. On a 64-integer pilot (`10940001—10940064`, `CUBELIMIT=100000000`), the v82 main sieve proved all 64 integers with zero deferrals, and the journal collector verified all 64 certificate/log SHA-256 pairs and rebuilt the bitmap in **9.5 ms**. The sixth GPU v81 acceptance verified 280 batch reports and 4,428 complete proofs with zero non-cubic good integers, and the prefix watcher has been upgraded to `v9_inv` as well. See Chinese section 1040.


## Fallback `CUBELIMIT` fix, live-archive GPU deduplication, and auto-rebalancing validation

Integer `10941048` ($`222^3`$) is covered by the finite cube-class proof, but `reprove()` had hardcoded `CUBELIMIT=10000000`, causing cube integers entering the fallback path to be reported as `cube_requires_independent_scan`. `reprove()` now defaults to `CUBELIMIT=12000000` (configurable up to $`10^8`$), and `10941048` passed fallback verification in 0.51 s. GPU workers now also check the live CPU archive directory before scheduling a batch, eliminating redundant work in the 10–15 minute index-lag band where CPU and GPU sweeps meet. When CPU overtook GPU 2's shard, `gpu_rebalance_on_finish.py` automatically reassigned GPU 2 to `[11425001, 11450000]` in `12m_ab`. The seventh and eighth GPU v81 acceptances verified **337 batch reports and 5,331 complete proofs** with zero non-cubic good integers. Global coverage stands at **1,570,673 / 2,000,000 (78.53%)** with contiguous prefix 941,047 and zero conflicts. See Chinese section 1041.


## Large-regulator field 10951039 closed, non-blocking process detection, and 80% milestone

Integer `10951039` ($`h=1, R\approx9.64\times10^6`$) exceeded the 240 s fallback budget under `unit_v4` (which sieved up to $`2\times10^9`$), confirming the practical need for `unit_certify_compact_v5`: `v9_inv` proved it unconditionally in **271.4 s**. We also found `active_candidates()` hanging in `ps -eo args=` on `__access_remote_vm` whenever a GP process was in `D` state on the network filesystem; replacing `ps` with kernel-only `/proc/<pid>/stat` plus `fd/1` readlink reduced active-chunk detection from minutes to **0.0124 s**. The tenth GPU v81 acceptance verified 375 batch reports and 5,939 complete proofs. Global certified coverage has passed **80%: 1,608,919 / 2,000,000 (80.45%)**, with contiguous prefix 960,658 and zero conflicts. See Chinese section 1042.


## Final-acceptance hardening and CPU tail auto-rebalancer

Pre-auditing `accept_extension_12m_final.py --final` caught two assertions that would have failed at closure: (1) 67,726 historical incomplete *alternative* files in the scan roots make `invalid_or_incomplete_candidates` non-empty (verified to have zero overlap with selected certificates and zero `SOLUTION` lines), and (2) cube integers emit `SEARCH_OK n cube` rather than `SOLUTION` lines, since cube witnesses come from the independent finite cube scan. `--final` now verifies zero overlap plus arithmetic validity of any witnesses in alternative files, checks cube-class certificate markers for $`216^3..228^3`$, and merges `validate_cube_proof(12000000)` witnesses with Thue witnesses. Benchmarking 2,000 certificates on 64 threads under full load took 4.57 s (~35–45 min projected for all 2,000,000). `cpu_rebalance_on_finish.py` will automatically move `12m_d`'s 136 workers onto the remaining `12m_ab` gaps if `12m_d` finishes first. Global coverage stands at **1,634,744 / 2,000,000 (81.74%)** with contiguous prefix 970,447 and zero conflicts. See Chinese section 1043.


## Bidirectional CPU rebalancing and GPU reassignment progress (>83% certified)

`cpu_rebalance_on_finish.py` is now bidirectional: whichever CPU segment finishes first automatically shifts its workers onto the upper half of the other segment's remaining gaps. GPU 3 has also been automatically reassigned to `[11400001, 11425000]` in `12m_ab`, so GPUs 0–3 now reverse-scan the `12m_ab` tail while GPUs 4–7 sweep the top of `12m_d`. The fourteenth through sixteenth GPU v81 acceptances verified **517 batch reports and 8,209 complete proofs** with zero non-cubic good integers, and the stubborn sweeper remains at zero pending. Global coverage stands at **1,660,469 / 2,000,000 (83.02%)** with contiguous prefix 980,263 and zero conflicts. See Chinese section 1044.


## 85.6% certified; contiguous gap-free proof now extends past 11.39 million

Global certified coverage has reached **1,712,339 / 2,000,000 (85.62%)** with 287,661 integers remaining and zero conflicts. Closing the last scattered prefix gaps linked up the previously certified blocks ahead of the frontier, jumping the **contiguous gap-free prefix by 396,489 integers to 1,392,343 (`11392343`)**—so every integer from 1 through 11,392,343 now has an unbroken chain of unconditional proofs (and `11392344` was proved in 17.9 s). The seventeenth through twenty-first GPU v81 acceptances verified **606 batch reports and 9,628 complete proofs** with zero non-cubic good integers. See Chinese section 1045.


## Gap-targeted GPU scheduling and approaching 90% (1.791M certified)

`gpu_rebalance_on_finish.py` now reads the live uncertified intervals and assigns every free GPU directly to the highest genuine gap block (skipping ranges already handled by other GPUs). Prefix boundary integers `11405395` and `11414521` and stubborn integer `11797631` were all proved unconditionally by `v9_inv`, with the stubborn sweeper staying at zero pending. The twenty-second through twenty-eighth GPU v81 acceptances verified **768 batch reports and 12,218 complete proofs** with zero non-cubic good integers. Global certified coverage stands at **1,791,377 / 2,000,000 (89.57%)**, with contiguous prefix 1,422,101 (`11422101`), 208,623 integers remaining, and zero conflicts. See Chinese section 1046.


## Major discovery: new non-cubic good integer 11859210 (>90% certified)

While sweeping `12m_d`, the v80 chunk solver found a genuine solution at **$`n=11859210`$** (certificate `11859210_fullCuberoot.txt`, SHA-256 `aaca54a748ea917b6b01f6cfd145c9e071c5851e9f02a6b1429a01656f08d34c`):
$$S(11859210,\,21709458)=\sum_{i=21709458}^{33568667}i^3=6398174475^3=261919743466713654131433421875.$$
All three independent arithmetic checks (direct summation, difference of squared triangular numbers, and $`nX(X^2+n^2-1)=8y^3`$ with $`X=55278125`$) pass. Here $`n=330\cdot33^3`$ ($`d=330, m=33`$), with primitive norm relation $`6138^3-330\cdot875^3=10175201322`$ on the $`D=365666209908714`$ branch. It is **5.27x larger than the previous largest non-cubic good integer (`2249390`)** and belongs to a new primitive family. Notably, CRT representative filtering reduced 524 norm representatives to exactly 1 (`after=1`), which `thue` resolved in 547 ms. This brings the known good-integer count up to 12,000,000 to **175** (166 up to 10M + 8 cubic good integers + `11859210`). Global certified coverage stands at **1,818,859 / 2,000,000 (90.94%)**, with contiguous prefix `11433486` and zero conflicts. See Chinese section 1047.


## 93.56% certified (1.871M); entering the final ~129k-integer stretch

The thirty-first through thirty-sixth GPU v81 acceptances verified **933 batch reports and 14,857 complete proofs**. GPU 5 has been reassigned to a genuine top gap in `12m_ab` as CPU `12m_d` overtook its shard. Global certified coverage stands at **1,871,254 / 2,000,000 (93.56%)** with contiguous prefix `11454531`, 128,746 integers remaining, and zero conflicts. See Chinese section 1048.


## Approaching 95% (1.898M certified); final ~100k-integer sprint

The thirty-seventh through fortieth GPU v81 acceptances verified **986 batch reports and 15,704 complete proofs**. Global certified coverage stands at **1,898,037 / 2,000,000 (94.90%)** with contiguous prefix `11464974` and 101,963 integers remaining (fewer than 110k across the live segment queues), zero conflicts, and zero pending stubborn integers. See Chinese section 1049.



## Complete classification through 12,000,000: final acceptance passed (175 good integers)

All **2,000,000** integers in `10000001—12000000` are now unconditionally certified (`complete=true`, `contiguous_prefix=2000000`, `conflicts=[]` in `work/extension_12m_evidence.json`). Closing the final tail required fixing a genuine precision-degeneration pathology in PARI's rank-one Thue reduction: for $`r=1`$ and `Ind=1`, `init_get_B` bounds the inverse error of $`\delta=\arg(\varepsilon(\omega)^2)/(2\pi)`$ by $`|\varepsilon(\omega)|2^{\mathrm{prec}-1}`$, assuming catastrophic cancellation from direct polynomial evaluation—forcing silent precision doubling on large-regulator fields and crashing above $`R\gtrsim2.5\times10^6`$—while $`D=d\delta_0^3`$ gives $`\lambda=1/6`$ exactly, causing `roundr(q\lambda)` to throw `e_PREC` whenever $`6\mid q`$. The standalone module `experiments/pari_thue_purecubic_safe.c` uses the log-space-consistent bound $`\mathrm{Deps5}/(2(1+|\delta|))`$, replaces `roundr` with `roundr_safe`, and delegates any restart to a log-space rebuild (`v11_hiprec`). Across 560 Thue equations (including 66 nonzero solutions) its solution sets matched stock `thueinit(...,1)+thue` 560/560. The final three stubborn integers—`11476977` ($`R\approx2.52\times10^6`$), `11970685` ($`R\approx4.57\times10^6`$), and `11995719` ($`R\approx4.38\times10^6`$)—were all proved bad in **0.936 s, 275.105 s, and 2.072 s**, respectively.

Running `experiments/accept_extension_12m_final.py --final --workers 128` re-hashed and revalidated all 2,000,000 selected certificates and logs and audited 67,726 non-selected alternative files in **954.04 s**, producing `certificates/final/final_acceptance_10000001_to_12000000.json` (`whole_range_classification=true`). Merging both ranges yields **175 good integers up to 12,000,000** (151 cubic and 24 non-cubic, the largest non-cubic being `11859210`), archived in `data/good_n_through_12m.txt` and `data/good_witnesses_through_12m.tsv`. See Chinese section 1050.
