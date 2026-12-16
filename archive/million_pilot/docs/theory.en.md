# Mathematical Derivation and Completeness Argument

This document explains why the computation classifies every $`1\le n\le10^6`$, rather than merely searching a finite set of starting values. The more extensive Chinese treatment is in [theory.zh-CN.md](theory.zh-CN.md).

## 1. Reduction of the original sum

For positive integers $`n,k,y`$, we want to solve

$$
S(n,k)=k^3+(k+1)^3+\cdots+(k+n-1)^3=y^3.
$$

Using the difference of two squared triangular numbers and setting

$$
X=2k+n-1,\qquad Y=2y,\qquad b=n(n^2-1),
$$

we obtain

$$
Y^3=nX^3+bX. \qquad \text{(1)}
$$

Conversely, an integer solution of (1) gives a solution of the original problem precisely when

$$
X>n,\qquad X\equiv n-1\pmod2,\qquad Y>0,\qquad 2\mid Y.
$$

Then $`k=(X-n+1)/2`$ and $`y=Y/2`$ are positive integers. The condition $`X\gt n`$ is the exact translation of $`k\gt 0`$.

## 2. Finitely many Thue equations

Let $`g=\gcd(X,Y)`$ and write $`X=qg`$, $`Y=pg`$, with $`\gcd(p,q)=1`$ and $`p,q,g\gt 0`$. Substitution into (1) gives

$$
g^2(p^3-nq^3)=bq.
$$

Set

$$
D=p^3-nq^3,\qquad h=g^2/q.
$$

First, $`\gcd(D,q)=1`$: a common prime divisor of $`D,q`$ would divide $`p`$, contradicting coprimality. Since $`q\mid Dg^2`$, it follows that $`q\mid g^2`$, so $`h`$ is an integer. For $`n\gt 1`$, positivity of $`b,q,g`$ also gives $`D\gt 0`$. Hence

$$
D\mid b,\qquad Dh=b,\qquad g^2=qh. \qquad \text{(2)}
$$

The construction is reversible. Given coprime positive $`p,q`$ satisfying $`p^3-nq^3=D`$ for some $`D\mid b`$, put $`h=b/D`$. If $`qh`$ is a square, choose $`g=\sqrt{qh}`$ and $`X=qg`$, $`Y=pg`$. Equation (1) follows. The inverse conditions on $`X,Y`$ recover positive $`k,y`$.

Therefore every original solution occurs in the following finite process:

1. enumerate all positive divisors $`D`$ of $`n(n^2-1)`$;
2. solve $`p^3-nq^3=D`$;
3. require positive coprime $`p,q`$ and square $`qh`$;
4. check the parity and $`X\gt n`$ conditions and reconstruct $`k,y`$.

A badness conclusion requires all these branches to finish without a legal reconstructed solution and without an unresolved numerical error.

## 3. The special case $`D=1`$

If $`D=1`$, then $`h=b`$, and $`p^3-nq^3=1`$ implies $`\gcd(q,n)=1`$. For every prime $`\ell\mid n`$,

$$
v_\ell(qh)=v_\ell(qn(n^2-1))=v_\ell(n).
$$

Thus $`qh`$ can be square only when every prime exponent of $`n`$ is even; that is, $`n`$ must be a square. Consequently $`D=1`$ may be skipped for non-square $`n`$, but not for square $`n`$.

## 4. Parity filters

If $`n`$ is even, $`X=qg`$ is odd, so $`q,g`$ are odd and $`h=g^2/q`$ is odd. Since $`n^2-1`$ is odd,

$$
v_2(D)=v_2(b)=v_2(n).
$$

If $`n`$ is odd and $`D`$ is even, coprimality forces $`p,q`$ to be odd. Put $`t=v_2(n^2-1)\ge3`$. From $`Dg^2=bq`$ and odd $`q`$,

$$
v_2(D)+2v_2(g)=t.
$$

Since $`X=qg`$ must be even, $`v_2(g)\ge1`$, giving

$$
v_2(D)\le t-2.
$$

These are necessary conditions derived from the original equation, not heuristic filters.

## 5. Cube-free reduction

Write $`n=dm^3`$ with $`d`$ cube-free. Then

$$
p^3-nq^3=p^3-d(mq)^3.
$$

We solve $`p^3-dz^3=D`$ in $`\mathbb Q(\sqrt[3]{d})`$ and retain only $`z=mq`$ divisible by $`m`$. This uses

$$
\mathbb Q(\sqrt[3]{n})=\mathbb Q(\sqrt[3]{d}),
$$

while the restoration condition $`m\mid z`$ prevents extra solutions of the smaller field from being accepted.

The cached number field depends only on $`d`$. All divisor, square-class, parity, and restoration data depending on $`n`$ are recomputed for each integer.

## 6. Exact local and unit-exponent filters

For any modulus $`M`$, a genuine solution must satisfy

$$
p^3-nq^3\equiv D\pmod M,\qquad qh\equiv\Box\pmod M,\qquad \gcd(D,q)=1.
$$

If no residue classes satisfy these conditions, the branch is impossible. The program applies such tests before initializing a number field.

Prime-valuation conditions are also necessary. If $`\ell\mid\gcd(n,D)`$, then $`\ell\nmid q`$. With $`a=v_\ell(n)`$ and $`d=v_\ell(D)`$, comparison of valuations gives

- $`d\lt a\Rightarrow3\mid d`$;
- $`d\gt a\Rightarrow3\mid a`$.

Furthermore $`g^2=qh`$ imposes parity and square-class restrictions. If $`\ell\nmid q`$, then $`v_\ell(h)=2v_\ell(g)`$ is even. If $`\ell\mid q`$, then $`p^3\equiv D\pmod\ell`$, so non-cubic-residue cases can be eliminated. Unit cases are checked modulo the appropriate prime or modulo 8 for the prime 2. Cases not covered by a stronger test are retained, never silently discarded.

For the unit filter, let $`\alpha^3=d`$. Then

$$
\mathrm{Norm}(p-q\alpha)=p^3-dq^3.
$$

At a completely split prime $`\ell`$, let $`r_1,r_2,r_3`$ be the roots modulo $`\ell`$. The three images of $`\gamma=p-q\alpha`$ are $`\gamma_i=p-qr_i`$, hence

$$
q=\frac{\gamma_1-\gamma_2}{r_2-r_1},\qquad p=\gamma_1+qr_1,
$$

with the third image satisfying $`\gamma_3=p-qr_3`$.

A fundamental unit acts by $`\gamma\mapsto\gamma\varepsilon^t`$. Only $`t`$ modulo the multiplicative orders of the images of $`\varepsilon`$ matters. If no such residue is compatible with the linear identities and the square condition, the entire unit orbit is impossible. Chinese remainder compatibility across several primes is again an exact finite test. Any orbit that cannot be ruled out is passed to the exact Thue solver.

`thueinit(x^3-d,1)` requests PARI's unconditional certification mode. The result is not based on GRH.

## 7. Safe unit balancing

Large fundamental units can make generic Thue reduction expensive. The balanced solver uses logarithmic embeddings to choose a representative $`\gamma\varepsilon^t`$ with smaller embeddings. It reconstructs a candidate algebraic integer $`w`$ and checks the exact identity

$$
\mathrm{Norm}(w)=D.
$$

A successful reconstruction lies in the same unit orbit. If reconstruction fails, the solver returns the original exact representative. Floating-point approximations therefore improve representatives only; they never prove nonexistence. Numerical errors lead to retry or an unresolved status, not to a badness claim.

## 8. Complete treatment of cubic $`n`$

Let $`n=m^3`$, $`2\le m\le100`$. Since $`m^3\mid Y^3`$, write $`Y=mZ`$. With $`C=m^6-1`$, equation (1) becomes

$$
Z^3=X^3+CX.
$$

Since $`X\gt m^3`$, we have $`Z\gt X`$. Put $`a=Z-X\gt 0`$. Then

$$
3aX^2+(3a^2-C)X+a^3=0. \qquad \text{(3)}
$$

Moreover,

$$
C=3aX+3a^2+\frac{a^3}{X}>3aX>3am^3,
$$

so

$$
1\le a\le\left\lfloor\frac{C}{3m^3}\right\rfloor. \qquad \text{(4)}
$$

Thus there are only finitely many possible $`a`$.

The discriminant of (3) must be a square:

$$
\Delta=C^2-6Ca^2-3a^4,
$$

and

$$
X=\frac{C-3a^2\pm\sqrt\Delta}{6a}.
$$

Both signs are tested for integrality, positivity, parity, and $`X\gt m^3`$. Since $`\Delta`$ is strictly decreasing for $`a\gt 0`$, the loop may stop as soon as $`\Delta\lt 0`$.

The C++ program uses 128-bit integers. In this range $`C^2\lt 10^{24}\lt 2^{80}`$, so these intermediates cannot overflow. Floating-point square roots are only initial approximations: integer increment and decrement loops correct them before any divisibility or square decision is made. Hence no mathematical conclusion depends on floating-point rounding.

This exhaustive procedure finds exactly 65 non-trivial cubic good integers. All other cubic $`n`$ in the range are excluded by the same finite computation, not by a bounded search in $`k`$.

## 9. Certification states and legacy logs

A complete non-cubic certification requires every divisor branch to be considered, every remaining equation to be solved unconditionally, and all returned witnesses to pass the original equation. The packaged statuses have distinct meanings:

- `SEARCH_OK n`: complete certification of this $`n`$;
- `SEARCH_UNRESOLVED n`: unfinished or failed work, so no badness conclusion;
- `FILTER_OK n`: counting/filtering diagnostics only;
- `PARTIAL_OK n`: selected divisor branches only;
- `N_ERROR` or `THUE_ERROR`: an exception that must be covered by a later successful proof.

Cubic cases are accepted only within the independently proved cubic range. Above that range, the solver emits `cube_requires_independent_scan`.

Older logs use `NE_FINISHED n`. Their coverage is checked separately by comparing their logged divisor branches with an independent C++ recomputation of the local filter. They are not accepted merely because the string `SEARCH_OK` occurs in a file.

## 10. Conclusion

The non-cubic integers are handled by finitely many unconditional cubic Thue equations. Cubic integers are handled by the independent finite discriminant enumeration. Every good integer has a directly verified witness, and every bad integer has a complete exclusion record with no unresolved branch. This yields exactly 87 good integers for $`1\le n\le10^6`$.

Bounded GPU searches, integral-chart scans, and elapsed-time measurements are useful supporting evidence, but they are not required for this completeness conclusion.
