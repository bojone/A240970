# 09. Technical Note: Rank-One Precision Pathologies in PARI/GP 2.19 `thue` on Large-Regulator Pure Cubic Fields

**Audience:** PARI/GP developers and computational number theorists.
**Affected component:** `src/modules/thue.c` (PARI/GP 2.19.0), rank-one unit group ($`r = s + t - 1 = 1`$, i.e. cubic fields with one real embedding and one pair of complex embeddings).
**Our standalone patched module:** [`experiments/pari_thue_purecubic_safe.c`](../experiments/pari_thue_purecubic_safe.c) (GPLv2+, derived from PARI 2.19.0 `thue.c`).

---

## 1. Minimal reproducer

In stock PARI/GP 2.19.0 (GMP kernel):

```gp
d = 11476977;   /* h_K = 9, R = 2521173.500567... */
alarm(25, thue(thueinit(x^3 - d, 1), d));
```

- **Stock PARI/GP 2.19.0:** does not finish within 25 s (and eventually aborts with `precision too low in truncr (precision loss in truncation)` on our machine when run without the alarm, or after outer restarts at 512–2048 bits). The same behaviour occurs for $`D = 8d`$, and for `11970685` ($`R \approx 4.57\times10^6`$) and `11995719` ($`R \approx 4.38\times10^6`$).
- **With our log-space `compact_thueinit` + patched `thue.c`:** after unconditional class/unit certification (0.66 s), both branches solve in **< 5 ms** total, reducing Baker's bound from $`2.07\times10^{19}`$ to $`B_0 \le 1.33`$ in a single continued-fraction pass (only the trivial solution $`(p,y)=(0,-1)`$).

---

## 2. Root cause 1: `inverrdelta` assumes poleval cancellation (primary cause of the `truncr` abort)

In `init_get_B` (`thue.c`, rank-one branch `r == 1`):

```c
t = gel(fu,2);                       /* fu(omega), |fu(omega)| = exp(-R/2) */
delta = argsqr(t, BS->Pi);
if (Deps5) BS->inverrdelta = shiftr(gabs(t,prec), prec-1);
```

1. Upstream `inithue` evaluates the fundamental unit polynomial $`\varepsilon(X)`$ at `prec_roots = prec + gexpo(fu)`. Because $`\varepsilon(X)`$ has coefficients of size $`\sim e^R`$ while $`|\varepsilon(\omega)| = e^{-R/2}`$, direct evaluation loses $`\approx 3R/(2\ln 2)`$ bits of relative accuracy; hence upstream conservatively sets $`\mathrm{inverrdelta} = |\varepsilon(\omega)| 2^{\mathrm{prec}-1}`$.
2. `CF_1stPass` immediately checks
   `if (cmprr(mulrr(dbltor(0.1), sqrr(denbound)), BS->inverrdelta) > 0) return -1;`
   For $`R \approx 2.52\times10^6`$, $`\mathrm{inverrdelta} \approx 2^{-1818291}`$, so `get_B0` returns `NULL` on the first pass.
3. `LargeSols` then jumps to `START` and calls `inithue(P, bnf, 0, prec)` with doubled `prec`, discarding any caller-supplied high-accuracy `MatFU`. Even when a caller supplies a **cancellation-free log-space `tnf`** (where $`\log\varepsilon(\omega)`$ is summed from PARI's compact unit representation at `prec + 128` bits), `CF_1stPass` still rejects it because `inverrdelta` ignores the true accuracy of `delta`, and `START` destroys that `tnf`. During these restarts, `bestappr(BS->delta, denbound)` exhausts meaningful bits and `truncr` throws `e_PREC`.

### Patch 1 (for callers whose `MatFU` has log-space accuracy)
When $`\log\varepsilon(\omega)`$ is computed to `workprec = prec + 128` bits before exponentiation, the angle $`\delta = \arg(\varepsilon(\omega)^2)/(2\pi)`$ has absolute error $`\le 2^{-\mathrm{workprec}+5}`$. Using the same conservative bound as the $`r \gt 1`$ branch,

```c
if (Deps5) BS->inverrdelta = divrr(Deps5, mulur(2, addsr(1, gabs(delta, DEFAULTPREC))));
```

retains **> 100 bits of safety margin** over the actual inverse error while avoiding spurious precision doublings up to $`R/(2\ln 2)`$ bits.

### Patch 3 (do not silently downgrade caller-supplied `MatFU` at `START`)
If a restart is genuinely required, raising `e_PREC` to the caller (which rebuilds the log-space `tnf` at higher precision) prevents `inithue` from silently replacing accurate conjugates with catastrophically cancelled ones.

---

## 3. Root cause 2: exact rational $`\lambda = 1/6`$ in the Semirational case

When $`D = d\delta_0^3`$ in $`K = \mathbb{Q}(\theta)`$ ($`\theta^3 = d`$), the norm representative is $`\beta = \delta_0\theta`$. In `init_get_B`:

```c
t = gmul(gsub(gel(ro,1), gel(ro,2)), gel(BS->NE,3));
lambda = argsqr(t, BS->Pi);
```

Here $`t = \delta_0\theta^2(\omega^2 - 1)`$, and since $`\omega^2 - 1 = \sqrt{3}\,e^{-5\pi i/6}`$, we get $`\arg(t^2) = \pi/3`$, so **$`\lambda = 1/6`$ is exactly rational**.

In `CF_1stPass`, whenever the continued-fraction denominator $`q`$ returned by `bestappr(delta, denbound)` is a multiple of 6, $`q\lambda`$ is an exact integer. `errnum` computes $`\|q\lambda\|`$ via `roundr(q * lambda)`; if the floating-point product lands on an exact integer (or loses fractional bits), `roundr` throws `e_PREC` **before** `CF_1stPass` can return 0 and reach the Semirational (`GuessQi`) branch designed precisely for rational $`\lambda`$.

### Patch 2
Replacing `roundr` with `roundr_safe` in `errnum` and `GuessQi` yields $`\|q\lambda\| \le 1`$ ulp ($`\sim 2^{-300}`$), which is orders of magnitude smaller than $`qd\cdot B_0 + 0.1/\kappa \gtrsim 10^{-11}`$. Thus $`l_0 \lt 0`$ holds with hundreds of bits of margin, `CF_1stPass` safely returns 0, and `GuessQi` finds the exact integer relation $`6\lambda - 1 = 0`$.

---

## 4. Summary of code changes in `experiments/pari_thue_purecubic_safe.c`

```diff
 static GEN
 errnum(GEN x, GEN d)
 {
-  GEN dx = mulir(d, x), D = subri(dx, roundr(dx));
+  GEN dx = mulir(d, x), D = subri(dx, roundr_safe(dx));
   setabssign(D); return D;
 }

 /* GuessQi */
-  gcoeff(L,3,1) = roundr(shiftr(b, shift));
-  gcoeff(L,3,2) = roundr(shiftr(c, shift));
+  gcoeff(L,3,1) = roundr_safe(shiftr(b, shift));
+  gcoeff(L,3,2) = roundr_safe(shiftr(c, shift));

 /* init_get_B, r == 1, when tnf comes from a log-space compact unit representation */
-    if (Deps5) BS->inverrdelta = shiftr(gabs(t,prec), prec-1);
+    if (Deps5) BS->inverrdelta = divrr(Deps5, mulur(2, addsr(1, gabs(delta, DEFAULTPREC))));

 /* LargeSols START: delegate rebuild to the log-space driver instead of poleval inithue */
-    tnf = inithue(P, bnf, 0, prec);
+    pari_err_PREC("pari_purecubic_thue [log-space tnf rebuild requested]");
```

**Note for upstreaming:** Patch 1 is valid whenever `MatFU` carries full relative precision (e.g. computed from `bnf`'s compact unit representation in log space). If upstream keeps poleval-based `inithue` for general degrees, a degree-independent improvement would be to build `MatFU` from compact units in log space when `bnf` provides them, or to track the actual precision of `MatFU` inside `tnf`.

---

## 5. Validation

- **Equivalence with stock PARI:** across 28 pure cubic fields $`x^3 - d`$ ($`d = 2, 3, \dots, 1001`$) and 560 right-hand sides ($`D = dj^3`$, $`8dj^3`$, and generic $`dj + 1`$), the patched solver (rebuilding at higher precision on `e_PREC`) produced **identical solution sets to stock `thueinit(...,1) + thue` in 560/560 cases**, including 66 nonzero integer solutions.
- **Production hard cases solved:**
  - `11476977` ($`R \approx 2.52\times10^6`$): **0.936 s** end-to-end (including certification);
  - `11995719` ($`R \approx 4.38\times10^6`$): **2.072 s** end-to-end;
  - `11970685` ($`R \approx 4.57\times10^6`$): **275.1 s** end-to-end (dominated by `bnfisintnorm` generating 261,493 norm representatives, all eliminated by CRT).

---

## 6. Additional observation: binomial `SmallSols` on pure cubic fields with large $`D`$

When solving $`x^3 - dy^3 = D`$ with a small regulator and very large $`D`$ (for example $`d=3`$, $`D = 3000000\cdot(3000000^2-1) \approx 2.7\times10^{19}`$), Baker + continued fractions reduce the unit-exponent bound to $`B_0 \approx 25.8`$ in milliseconds, so `TrySol` finishes almost immediately. However, in the $`\mathrm{Ind}=1`$ branch `LargeSols` leaves $`x_3 \approx (4c_{14})^{1/3} \approx 1.25\times10^7`$ unchanged (`MiddleSols` is inactive because $`x_3 \lt 2c_1`$), and `SmallSols` then calls `nfrootsQ` (modular factorization + Hensel lifting + recombination) for **every** $`1 \le y \le 12{,}499{,}700`$, taking **138.4 s** for a single representative.

For a monic cubic binomial $`P(x)=x^3-d`$, testing whether $`P(x)-D`$ has an integer root for a given $`y`$ is exactly testing whether $`dy^3+D`$ (or $`-dy^3+D`$ for $`-y`$) is a perfect cube. `experiments/pari_thue_purecubic_fastsolve.c` specializes `SmallSols` for this case without any change to the underlying theory:

1. **64-bit cube-residue bitmask sieve:** modulo $`63, 61, 43, 37`$ (whose cube-image densities are $`9/63, 21/61, 15/43, 13/37`$), rejecting **~99.4%** of $`y`$ using table lookups and shifts, with residue updates done incrementally (zero integer divisions in the loop);
2. **Exact integer cube root (`Z_ispowerall`):** only the surviving ~0.6% of $`y`$ values trigger a multiprecision cube-root test;
3. **Optional stride $`m\mid y`$:** callers whose application forces $`m\mid y`$ (here $`y = mq`$ from $`n=dm^3`$) can enumerate only multiples of $`m`$.

On the equation above with the identical certified `tnf` and representative $`\mu = 3000000 - 100\theta`$:

| Variant | Stride | Wall time | Solutions |
| :--- | ---: | ---: | :--- |
| Stock `thue` (`thueinit(x^3-3,1)`) | 1 | > 20 s (timed out; `pari_thue_safeprec`: 138,382 ms) | — |
| `pari_thue_fastsolve` (bitmask sieve + `Z_ispowerall`) | 1 | **289 ms** (**478×** vs `pari_thue_safeprec`) | $`[3000000,100],\,[3003000,300100]`$ |
| `pari_thue_fastsolve` (with application stride $`m=100`$) | 100 | **3–4 ms** | identical |

All 436 regression cases (14 cube-free $`d`$, positive and negative $`D`$, and strides $`m\in\{1,2,3,5,7,100\}`$) matched the unmodified solver's filtered solution sets exactly.

---

## 7. Patch 4: native evaluation of compact (`famat`) norm representatives

`bnfisintnorm(bnf, D, 1)` returns generators of norm $`D`$ in factored form (`t_MAT`, a 2-column `[G, E]` matrix) whenever compact fundamental units are involved. In large-regulator pure cubic fields (e.g. $`d = n = 7234970`$, $`R \approx 1.42\times10^5`$, $`D = n(n^2-1) \approx 3.79\times10^{20}`$), the factorization matrix has 80+ compact-unit factors with exponents up to $`\pm 7321`$:

- Expanding it into a polynomial (`factorback`) produces coefficients with **up to 69,903 decimal digits** and takes **2,958 ms** by itself;
- `Conj_LH` then evaluates that polynomial at the roots $`\sigma_i(\theta)`$, suffering catastrophic cancellation until the precision has been doubled all the way to **180,224 bits**;
- Moreover, unit balancing cannot make the polynomial small: for two of the three norm ideals at $`n=7234970`$, $`\log|\sigma_1(\mu)| \equiv \pm 5.36\times10^4 \pmod{R}`$, so *every* generator of those ideals has coefficients with tens of thousands of digits.

Yet `LargeSols` never needs the polynomial coefficients of $`\mu`$. It only uses:
1. the three complex embeddings $`\sigma_i(\mu) = \prod_k \sigma_i(G_k)^{E_k}`$ (for `Lambda`, $`H_\mu`$, $`\lambda`$, and `TrySol`), and
2. the residues $`\mu \bmod \mathfrak{p} = \prod_k (G_k \bmod \mathfrak{p})^{E_k}`$ at one or two split primes (for `check_prinfo`).

Patch 4 (`get_emb_famat`, `Conj_LH_famat`, `nf_to_Fq_famat` in both `pari_thue_purecubic_safe.c` and `pari_thue_purecubic_fastsolve.c`) evaluates these two quantities directly from the factorization matrix. Each factor $`G_k`$ has tiny coefficients ($`\le 31`$ digits), so `poleval(G_k, ro_i)` succeeds immediately at the initial working precision; multiplying complex floating-point numbers preserves **relative** accuracy in both modulus and argument, so the angle $`\arg \sigma_3(\mu)`$ retains $`\text{prec} - O(\log \sum |E_k|)`$ bits of absolute accuracy — more than enough for the continued-fraction reduction. Candidate solutions are still verified by the unchanged exact integer test $`P(x,y) = D`$ in `CheckSol`, so the solver's output semantics are unchanged.

| Instance ($`D = n(n^2-1)`$) | $`\#ne`$ | Stock `thue` + polynomial expansion | Patch 4 (`pari_thue_fastsolve`, native famat) | Solutions match |
| :--- | ---: | ---: | ---: | :--- |
| $`n = 7234962`$ ($`R\approx1.89\times10^5`$) | 1 | 15,954 ms | **1 ms** | yes |
| $`n = 7234970`$ ($`R\approx1.42\times10^5`$) | 3 | 4,380 ms | **5 ms** | yes |
| $`n = 7234966`$ ($`R\approx4.37\times10^4`$) | 11 | 5,727 ms | **18 ms** | yes |
| $`n = 7234974`$ ($`d=267962, m=3`$) | 1 | 757 ms | **2 ms** | yes |

On the 64-integer production chunk $`n \in [7234959, 7235022]`$, the pre-patch driver timed out at 60 s after finishing only 27 integers (pushing the other 37 into a single-integer slow queue); with Patch 4 the entire chunk certifies **64/64 integers in 26.25 s with zero unresolved cases**.

To reproduce all regressions (436 base cases + 455 native-famat vs stock `thue` equivalence cases = **891 cases**, plus 8 no-`fork` certifier equivalence fields), run `make build-ext && make regress-thue` (or `gp -q -s 256000000 experiments/regress_fastsolve.gp`) to obtain `REGRESS_ALL_OK cases=891`.
