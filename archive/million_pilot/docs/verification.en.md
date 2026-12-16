# Verification, Completeness, and Provenance

This document explains how the result is checked and how potentially misleading historical states are handled. The main mathematical proof is in [theory.en.md](theory.en.md); the more extensive Chinese audit is in [verification.zh-CN.md](verification.zh-CN.md).

## 1. What is verified

The project verifies all of the following:

1. Every listed $`(n,k,y)`$ satisfies $`S(n,k)=y^3`$ with positive integers.
2. There are 87 distinct good integers in the table, all in $`1\le n\le10^6`$.
3. Every other integer in that range has a complete exclusion argument.
4. Bounded searches, partial computations, timeouts, and cache labels are not silently promoted to proofs.
5. The certification set can be rebuilt from the raw logs and checked against per-file SHA-256 hashes.

The final coverage summary is:

```text
certified_n 1000000
continuous_prefix 1000000
unresolved_n []
bad_logs []
ALL_MILLION_CERTIFIED
```

The empty bad-log list means that no faulty chunk remains unrecovered. It does not erase the history of numerical errors that were subsequently repaired.

## 2. Arithmetic verification of good integers

Each witness is evaluated both as

$$
\sum_{i=k}^{k+n-1}i^3
$$

and as the difference of two squared triangular numbers. Both values must equal $`y^3`$.

The audit also checks positivity, range, uniqueness of the 87 integers, the 24 non-cubic solutions for 21 integers, the 65 non-trivial cubic cases, and the separate $`n=1`$ witness. The extra three solutions arise because $`20,99,153`$ each have two different starting values.

## 3. Complete exclusion of bad integers

For non-cubic $`n`$, every positive divisor $`D`$ of $`n(n^2-1)`$ must be considered. Modular and valuation filters are necessary conditions only. Every remaining equation is handled by an unconditional Thue computation or by a documented exact recovery. A numerical failure must be repaired; it cannot be ignored.

The inverse reconstruction checks positive coprime $`p,q`$, divisibility by $`m`$ after cube-free reduction, square $`qh`$, parity, and $`X\gt n`$. Thus a formal Thue solution that would give $`k\le0`$ is not reported as a good integer.

For $`n=m^3`$, an independent finite discriminant enumeration is used. C++ and Python implementations both obtain the same 65 solutions. Every other cubic integer in the range is excluded by this finite proof, not by an unsuccessful search in $`k`$.

## 4. Real PARI regression tests

The packaged regression suite executes both solvers and compares their mathematical output:

| Test | Required result |
|---|---|
| Ordinary solver on 1–1000 | 1000 complete outcomes and 11 non-cubic solutions |
| Unit-balanced solver on 1–1000 | Exactly the same solutions |
| All 21 non-cubic good integers | All 24 solutions recovered |
| Cache sequence `[3,24,81,192,3,24]` | No confusion between different cube multipliers |
| `COUNTONLY=1` | `FILTER_OK`, never a complete certificate |
| Selected divisor list | `PARTIAL_OK`, never a complete certificate |
| Cubic case beyond the proved range | `cube_requires_independent_scan` |

The recorded full regression took about 69.889 seconds and ended with `ALL_PARI_REGRESSIONS_PASSED`.

A fresh end-to-end run over 1–1000 also completed in a new output directory. It produced 1000 certifications, 11 solution rows, and 8 non-cubic good integers in about 8 seconds. A subsequent resume run skipped all 1000 completed integers.

## 5. Rebuilding evidence from raw logs

The evidence indexer does not trust `certified_n.txt` or `certified_once.txt` as a proof source. It derives the set from raw chunks, complete single-number runs, per-equation repairs, legacy `NE_FINISHED` runs, and explicit rechecks.

Each index row records the integer, source kind, source path, and relevant status or divisor data. Every selected source has a SHA-256 hash in `source_hashes.tsv.gz`.

### Complete chunks and per-equation recovery

A normal complete chunk must have a valid `CHUNK_FINISHED` range and no unresolved error for the current integer.

For recovery of individual equations, every original $`(n,D)`$ error must have an `EQUATION_OK n D`. The current integer must also carry `SEARCH_UNRESOLVED`, proving that its own divisor loop finished. The archive auditor compares the original error-divisor set with the recovered-divisor set exactly.

There are 135 integers whose enclosing chunk stopped later but whose own divisor loop did finish with `SEARCH_UNRESOLVED`. These are distinct from integers whose own computation was truncated. The former can be recovered through their repaired equations; the latter must be recomputed.

### Legacy `NE_FINISHED` logs

A legacy run must have `SEARCH_OK` and `NE_FINISHED`, with no mismatch or unresolved error. Its divisor list must contain distinct divisors of $`n(n^2-1)`$.

In addition, `src/legacy_filter_check.cpp` independently recomputes the local filter and `scripts/verify_legacy.py` compares the resulting divisor set with the raw log. A sample check for 14741 agrees on all 106 surviving branches. The complete legacy set is checked in the same way.

That independent check rejected 20 legacy sources with 187 missing branches. Several contain visible interleaved-write fragments such as `NNE`, demonstrating why `NE_FINISHED` alone is not enough. The rejected integers were recomputed with both solvers and their new logs replaced the old sources. The rejected list and branch-level diagnostics are preserved in `rejected_legacy_n.txt` and `legacy_mismatches.json.gz`; they are not used as proof.

A further review found a more fundamental issue in the legacy path: `bnfinit(...,1)` retains exact algebraic data but does not certify the class group. PARI explicitly states that `bnfisintnorm` depends on GRH when its `bnf` is not certified. The later `thueinit(...,1)` does not retroactively certify the separately computed norm representatives. Therefore the affected 4004 legacy integers were replaced by fresh results from the current unconditional solver; `NE_FINISHED` and exact algebraic forms alone are not accepted as unconditional proof.

### Recomputing missing evidence

The raw rebuild found 36 integers without adequate completion evidence. Some old files had been overwritten by later incomplete retries. Rather than accepting a cached certification label, both packaged solvers were run for each of these 36 integers.

All 36 completed with both paths and produced no new solution. Together with the 20 rejected legacy cases and the 4,004 cases whose norm representatives required unconditional certification, this gives 4,060 fresh two-path certifications. Their logs are archived as `recheck_full`. The complete list is in `certificates/recheck_n.txt`, and the summary is in `certificates/recheck_audit.json`.

## 6. Debugging incidents and safeguards

A debugging environment-variable mistake once caused an invalid empty-divisor-list result for 989806. That record was withdrawn. Both solvers subsequently certified 989806 with complete divisor coverage and found no new solution. The packaged code emits `FILTER_OK` and `PARTIAL_OK` for partial work, with negative regression tests ensuring these states cannot become certificates.

A packaging typo in the balanced representative fallback was found by the 1000-integer regression and corrected before rerunning the complete suite.

A proposed general rule for skipping $`D=n`$ was rejected because the legal $`n=3`$ solution lies in exactly that branch. Such a rule is absent from the production solver.

## 7. Numerical fallbacks and input guards

Three examples, 74561, 92592, and 92626, exposed a unit-balancing failure mode in which approximate reconstruction raised a type error before reaching the original-representative fallback. The packaged solver now catches such numerical exceptions and retries with the exact original representative. All three cases have fresh two-path certificates and are included in the regression suite.

Non-positive $`n`$ is explicitly rejected, so a direct GP call with an empty environment cannot incorrectly report zero as a good integer. Fresh searches and single-number drivers also run `validate_cube_proof` at startup, producing `CUBIC_CASES_VERIFIED 65` before allowing the independent cubic argument to be used.

## 8. Archive and auxiliary evidence

`audit_archive.py` verifies every archived member's SHA-256, checks the proof semantics for each source category, recomputes every printed solution, and requires exact coverage of the million integers.

The bounded GPU search contributes 89 witnesses for 86 good integers. The integral-chart scan contributes 88 witnesses for 85 good integers, missing 1849 and 49776. These scans are useful independent evidence for good integers, but their blind spots cannot be used to assert badness.

## 9. Reproduction commands

```bash
make verify       # Result arithmetic, index, archive hashes, and proof semantics
make audit        # Add independent cubic and legacy-coverage computations
make smoke        # Add real PARI regressions
make checksums    # Regenerate the release hash manifest
sha256sum -c SHA256SUMS
```

The first two commands audit the supplied evidence; they do not repeat the full million-instance Thue computation. A fresh complete search requires `scripts/run_search.py` with a new output directory.

## 10. Scope of the claim

The project is a rigorous computational classification using exact finite reductions and unconditional number-theoretic algorithms. It is not a formal verification of PARI's source code in a proof assistant.

Its conclusions rely on the mathematical reduction, correct unconditional number-field and Thue routines, coverage of every required divisor, explicit handling of failed states, and consistency of the archived evidence. Those conditions are checked through independent implementations, real solver regressions, raw-log reconstruction, and complete rechecks of inadequate historical evidence.
