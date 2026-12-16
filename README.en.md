# A240970_12M: Complete Classification of Sums of Consecutive Cubes Equal to a Cube up to 12,000,000

**[中文](README.md) | English**

> This entire project was completed autonomously by Kimi K3.1 Pro [thinkg: max] + Kimi-Code.

For positive integers $`n,k`$, define the sum of $`n`$ consecutive positive cubes starting at $`k`$:

$$
S(n,k)=k^3+(k+1)^3+\cdots+(k+n-1)^3=\frac{n(2k+n-1)\big[(2k+n-1)^2+n^2-1\big]}{8}.
$$

An integer $`n`$ is called **good** if $`S(n,k)=y^3`$ for some $`k,y\in\mathbb{Z}_{\gt 0}`$, and **bad** otherwise (for example, $`n=2`$ is bad, whereas $`n=3`$ is good since $`3^3+4^3+5^3=216=6^3`$). This is OEIS sequence [A240970](https://oeis.org/A240970).

> **Main Theorem (unconditional computational proof; no GRH or unproven hypotheses)**
> Among $`1\le n\le 12,000,000`$, there are exactly **175 good integers**; the remaining **11,999,825** positive integers are bad.
> - **151 cubic good integers**: $`n=1`$, together with 150 good integers $`n=m^3`$ ($`2\le m\le 228`$, corresponding to $`4\le m\le 227`$ with $`3\nmid m`$);
> - **24 non-cubic good integers**: listed below;
> - **Every integer up to 12,000,000** carries an unconditional proof indexed in an independently replayable SHA-256 append-only evidence chain.

### Highlights

- **New range record**: complete unconditional classification of A240970 up to **12,000,000**;
- **New discovery**: a new primitive non-cubic good integer **$`n=11859210=330\cdot33^3`$** (5.27× larger than the previous largest known non-cubic good integer $`2249390`$):

  $$
  S(11859210,\,21709458)=\sum_{i=21709458}^{33568667}i^3=6398174475^3=261919743466713654131433421875;
  $$

- **Reusable algorithms**: custom unconditional class/unit certification for large-regulator pure cubic fields ($`R\sim10^6—10^7`$; `purecubic_v6`, `unit_v5`); a diagnosis and patch for two genuine precision-degeneration pathologies in PARI/GP's rank-one `thue` reduction, plus native compact (`famat`) norm-representative evaluation and a cube-residue-bitmask `SmallSols` for pure cubic binomials (`experiments/pari_thue_purecubic_safe.c`, `experiments/pari_thue_purecubic_fastsolve.c`; see `docs/09`);
- **Fully auditable, with no unverified pruning**: a zero-dependency Python script replays all 12M evidence-chain records in **~11 s**, and a one-command build re-proves key good and hard bad integers from scratch in **~3 s**. Even the two fast-pruned branches ($`h=1`$ and non-square $`D=1`$) were independently re-solved by unconditional Thue over **all $`1\le n\le12,000,000`$** with pruning disabled (~23.8M integers, zero solutions, zero unresolved; certificate `certificates/final/branch_pruning_full_audit_1_to_12000000.json`).

---

## 1. All 24 non-cubic good integers up to 12,000,000

Here $`S(n,k)=y^3`$ ($`n=20,99,153`$ each admit two solutions; see `data/noncube_witnesses_1_to_12000000.tsv` for all 27 non-cubic witnesses). Bold rows were newly certified in the 10M / 12M campaigns:

| $`n`$ | $`n=dm^3`$ | $`k`$ | $`y`$ | $`n`$ | $`n=dm^3`$ | $`k`$ | $`y`$ |
| ---: | :--- | ---: | ---: | ---: | :--- | ---: | ---: |
| 3 | $`3\cdot1^3`$ | 3 | 6 | 14161 | $`14161\cdot1^3`$ | 1624 | 249424 |
| 4 | $`4\cdot1^3`$ | 11 | 20 | 19220 | $`19220\cdot1^3`$ | 267903 | 7436590 |
| 20 | $`20\cdot1^3`$ | 3, 15 | 40, 70 | 21456 | $`2682\cdot2^3`$ | 266785 | 7715220 |
| 25 | $`25\cdot1^3`$ | 6 | 60 | 25201 | $`25201\cdot1^3`$ | 46690 | 1764070 |
| 49 | $`49\cdot1^3`$ | 291 | 1155 | 33124 | $`33124\cdot1^3`$ | 18551 | 1205750 |
| 99 | $`99\cdot1^3`$ | 11, 556 | 330, 2805 | 49776 | $`6222\cdot2^3`$ | 4880 | 1306620 |
| 153 | $`153\cdot1^3`$ | 213, 646 | 1581, 3876 | 63001 | $`63001\cdot1^3`$ | 11170 | 1962820 |
| 288 | $`36\cdot2^3`$ | 273 | 2856 | 176824 | $`22103\cdot2^3`$ | 407526 | 28127850 |
| 1849 | $`1849\cdot1^3`$ | 34228 | 431548 | 351231 | $`351231\cdot1^3`$ | 418489 | 43104264 |
| 6591 | $`3\cdot13^3`$ | 305 | 82680 | **1997568** | $`1156\cdot12^3`$ | 1108621 | 283954536 |
| 10200 | $`1275\cdot2^3`$ | 106455 | 2420970 | **2249390** | $`1690\cdot11^3`$ | 2984768 | 551564585 |
| 13923 | $`13923\cdot1^3`$ | 3010 | 273819 | **11859210** | $`330\cdot33^3`$ | **21709458** | **6398174475** |

---

## 2. Quick verification and reproduction

### 2.1 Zero-dependency verification (no GPU or PARI needed)

```bash
# Verify all 175 good integers / 178 witnesses, replay all 12M+ evidence records,
# and independently recompute both SHA-256 chain roots (~11 s)
make verify

# Re-hash raw proof/log files on disk for showcase and random integers
make sample-audit

# Check documentation and static repository checksums
make docs-check
sha256sum -c SHA256SUMS --quiet
```

### 2.2 One-command build and fresh re-proof (requires PARI/GP 2.19.0, GMP kernel)

```bash
# Auto-detect PARI headers and build all C extensions (or pass PARI_DIR=/path/to/pari-2.19.0)
make build-ext

# Re-prove 3, 4, 20, 1849, 351231, 1997568, 2249390, 11476977, 11859210, 11995719 from scratch (~3 s)
make reprove-showcase
```

---

## 3. Why the results are trustworthy: five layers of evidence

1. **Explicit arithmetic witnesses**: all 175 good integers have triples $`(n,k,y)`$ checked directly against $`nX(X^2+n^2-1)=8y^3`$ ($`X=2k+n-1`$) and the difference of squared triangular numbers.
2. **Independent cubic enumeration**: for $`n=m^3`$, $`2y=mz`$ and $`z=X+a`$ give $`3aX^2+(3a^2-C)X+a^3=0`$ ($`C=m^6-1`$), whose discriminant $`\Delta=C^2-6Ca^2-3a^4`$ is checked over a finite range of $`a`$ in 128-bit C++ and Python, agreeing completely.
3. **Unconditional Thue completeness**: every non-cubic $`n`$ reduces rigorously to finitely many Thue equations $`p^3-dz^3=D`$ ($`D\mid n(n^2-1)`$). Modular/valuation sieves, certified Mordell-curve descents, unconditional pure-cubic class/unit certification, and unit-exponent CRT filters feed a complete Thue solver. Only runs ending in `SEARCH_OK n ...` count; timeouts and errors never count as badness proofs.
4. **Cryptographic append-only chains (`checkpoint-v4`)**:
   - $`1\le n\le 10^7`$: 7,155,533 base rows + **12,878 segments** (10,083,524 records), root `3c798bf6d8991839c9e2afaf732b442fb26d385cde265114ee76b692b3acae7c`;
   - $`10^7\lt n\le 1.2\times10^7`$: 19,081 base rows + **1,017 segments** (2,000,066 records), root `6d330383f23797683858f0b4d32a01592c1d21cced80b2b1a90b7dfe6d2730dd`.
5. **Full-range source audits and raw archives**: all 10M adopted sources re-hashed (`certificates/final/source_audit_1_to_10000000.json`) plus a streaming audit of **19,999,993 archived members** (`certificates/archive_audit.json`); all **2,000,000 extension certificates and logs** re-hashed in **954.04 s** (`certificates/final/final_acceptance_10000001_to_12000000.json`); 48 rounds of GPU batch acceptance (19,187 proofs).

---

## 4. Algorithms and pipeline

![Unconditional classification pipeline](docs/assets/pipeline_architecture.svg)

With $`X=2k+n-1`$, $`n=dm^3`$ ($`d`$ cube-free), $`g=\gcd(X,2y)`$, $`X=qg`$, $`2y=pg`$, one has $`D=p^3-nq^3\mid n(n^2-1)`$ and $`qh=g^2`$, reducing the search to finitely many cubic Thue equations $`p^3-d(mq)^3=D`$. Modular sieves, Mordell-curve descent tables, custom 3D-LLL class certification (`purecubic_v6`) and deterministic-MR unit certification (`unit_v5`), and discrete-log CRT filters at split primes eliminate 95–100% of candidates before a log-space, rank-one-safe Thue solver finishes the job:

![Multi-stage sieve funnel on real certificates](docs/assets/sieve_funnel.svg)

---

## 5. Result files (`data/`)

| File | Contents | Rows |
| :--- | :--- | ---: |
| `data/good_n_1_to_12000000.txt` | All good integers in 1..12,000,000 | 175 |
| `data/good_witnesses_1_to_12000000.tsv` | One primary witness $`(n,k,y)`$ per good integer | 175 |
| `data/all_witnesses_1_to_12000000.tsv` | All distinct known witnesses | 178 |
| `data/noncube_good_n_1_to_12000000.txt` | All non-cubic good integers | 24 |
| `data/noncube_witnesses_1_to_12000000.tsv` | All known non-cubic witnesses | 27 |
| `data/cube_witnesses_1_to_12000000.tsv` | All cubic witnesses (including $`n=1`$) | 151 |

See [data/README.md](data/README.md) for file descriptions and historical 1..10M tables.

---

## 6. Authentic campaign timeline

All durations are **UTC wall-clock times** recorded in project timing artifacts (covering research, solver evolution, parallel search, repairs, and full audits—not a single uninterrupted run of the final solver):

| Stage | Range | UTC start – end | Wall time | Good $`n`$ (cum.) |
| :--- | :--- | :--- | ---: | ---: |
| 1. Million pilot | $`1\dots10^6`$ | 2026-11-12 07:00 – 2026-11-13 08:51 | **93,055.69 s** (25.85 h) | 87 |
| 2. Ten million | $`1\dots10^7`$ | 2026-11-13 11:55 – 2026-12-10 14:09 | **2,340,857.04 s** (27 d 2 h) | 166 |
| 3. Extension to 12M | $`10^7+1\dots1.2\times10^7`$ | 2026-12-09 18:37 – 2026-12-14 21:53 | **443,783.59 s** (123.27 h) | 175 |

![Real checkpoint progression from 10M to 12M](docs/assets/progress_timeline.svg)

- **Hardware**: 2 server processors (144 physical cores / 288 hardware threads total, x86-64 Linux) and 8 datacenter GPUs; PARI/GP 2.19.0 (GMP 6.2.1), Python 3.12, C++17. Specific CPU/GPU models and total device RAM/VRAM are omitted by disclosure policy.
- **Throughput**: deploying `v80`/`v81` lifted steady-state throughput from ~4 to **26–28 integers/s** (224 CPU workers + 8 GPUs). All acceleration techniques and difficult-case remedies are cataloged in `docs/08_acceleration_and_hard_cases.zh-CN.md`.

---

## 7. Documentation and layout

- `docs/01`–`06`: detailed Chinese monographs on the problem/results, mathematical theory, system architecture, search chronology/timing, evidence verification, and reproduction;
- [docs/07_english_overview.en.md](docs/07_english_overview.en.md): full English technical monograph;
- [docs/08_acceleration_and_hard_cases.zh-CN.md](docs/08_acceleration_and_hard_cases.zh-CN.md): complete catalog of acceleration techniques and hard-case remedies;
- [docs/09_pari_thue_rank1_patch.en.md](docs/09_pari_thue_rank1_patch.en.md): upstream-facing technical note on the rank-one large-regulator Thue precision pathologies in PARI/GP 2.19 (minimal reproducer + patch);
- `make figures` regenerates all SVG plots from real checkpoint data; `make package-lite` builds a ~44 MB GitHub-ready tree in `dist/A240970_12M_lite/` (every file < 100 MB);
- `docs/archive/`: verbatim chronological development logs (~5.5 MB);
- `src/`, `experiments/`, `scripts/`: C++ cube enumerator, PARI/GP solvers and C certification extensions, and verification/build/figure scripts;
- `certificates/` (especially `certificates/final/`): stage acceptance reports and evidence checkpoints;
- `work/`: raw per-integer proofs, logs, and append-only evidence segments;
- `archive/million_pilot/`: verbatim archive of the original million-range pilot.

## 8. License

Original code and documentation (developed and organized by Kimi) are released under the [MIT License](LICENSE). `experiments/pari_thue_purecubic_safe.c` and `experiments/pari_thue_purecubic_fastsolve.c` are derived from PARI/GP 2.19.0 `src/modules/thue.c` and are distributed under the GNU GPL v2 or later, as noted in their headers.
