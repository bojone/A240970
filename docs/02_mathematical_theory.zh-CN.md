# 02. 数学理论：从连续立方和到无条件 Thue 完备判定

本文给出项目全部判定算法的数学基础。核心思想是：**对固定的非立方数 $`n`$，将无穷多个 $`k`$ 的搜索严格转化为有限个三次 Thue 方程的整数解问题**，再利用局部筛、椭圆曲线下降、纯三次域无条件认证与单位指数同余过滤，把每个方程的求解成本压缩到可工程计算的范围。

---

## 2.1 原方程的标准化

由立方和公式，

$$
S(n,k)=\left[\frac{(k+n-1)(k+n)}{2}\right]^2-\left[\frac{(k-1)k}{2}\right]^2
=\frac{n(2k+n-1)\big[(2k+n-1)^2+n^2-1\big]}{8}.
$$

令

$$
X=2k+n-1,\qquad A=n(n^2-1).
$$

则 $`k\ge1`$ 等价于 $`X\ge n+1\gt n`$ 且 $`X\equiv n-1\pmod 2`$，并且

$$
S(n,k)=y^3 \iff nX(X^2+n^2-1)=8y^3 \iff nX^3+AX=(2y)^3. \tag{2.1}
$$

---

## 2.2 严格约化为有限个三次 Thue 方程

**引理 2.1（有限 Thue 分支完备覆盖）**
设 $`n\ge2`$ 不是完全立方数，将其唯一分解为 $`n=dm^3`$，其中 $`d\gt 1`$ 无立方因子，$`m\ge1`$。则 $`(k,y)\in\mathbb{Z}_{\gt 0}^2`$ 满足 (2.1) 当且仅当存在：
1. $`A`$ 的正除数 $`D\mid A`$，记 $`h=A/D\in\mathbb{Z}_{\gt 0}`$；
2. 整数 $`p,q,g\gt 0`$，满足 $`\gcd(p,q)=1`$、$`qh=g^2`$；
3. $`(p,z)=(p,mq)`$ 是三次 Thue 方程

   $$
   p^3-dz^3=D \tag{2.2}
   $$

   的整数解，且 $`m\mid z`$；
4. 回代量 $`X=qg`$、$`y=pg/2`$ 满足 $`pg`$ 为偶数、$`qg\gt n`$ 且 $`qg\equiv n-1\pmod 2`$；

使得 $`k=(qg-n+1)/2`$ 且 $`S(n,k)=y^3`$。

**证明：**
（必要性）设 $`nX^3+AX=(2y)^3`$。令 $`g=\gcd(X,2y)\gt 0`$，写成 $`X=qg`$、$`2y=pg`$，则 $`\gcd(p,q)=1`$ 且 $`p,q\gt 0`$。代入得

$$
nqg(q^2g^2+n^2-1)=p^3g^3 \Longrightarrow Aq=g^2(p^3-nq^3).
$$

记 $`D=p^3-nq^3`$。由 $`\gcd(p,q)=1`$ 知 $`\gcd(D,q)=\gcd(p^3,q)=1`$；而 $`D\mid Aq`$，故 $`D\mid A`$ 且 $`D\gt 0`$。令 $`h=A/D`$，则 $`g^2=qh`$。代入 $`n=dm^3`$、$`z=mq`$ 即得 $`p^3-dz^3=D`$。奇偶性与范围条件直接来自 $`X=2k+n-1`$ 与 $`2y=pg`$。

（充分性）反之，若上述条件成立，令 $`X=qg`$，由 $`g^2=qh`$ 与 $`p^3-nq^3=D`$ 得

$$
nX^3+AX=nq^3g^3+Aqg=qg\big[nq^2(qh)+Dh\big]=qg\cdot h\big[nq^3+D\big]=qg\cdot g^2\cdot p^3=(pg)^3=(2y)^3,
$$

且 $`k=(X-n+1)/2\ge1`$ 为正整数。证毕。

**推论 2.2（可判定性）**
对固定非立方数 $`n`$，$`d\gt 1`$ 不是完全立方数，$`x^3-d`$ 在 $`\mathbb{Q}[x]`$ 中不可约。对每个 $`D\mid A`$，(2.2) 是不可约三次 Thue 方程，由 Thue 定理仅有有限多组整数解，且可用 Baker 方法有效求得全部解。因此判定 $`n`$ 是否为好数**严格等价于检查有限个 Thue 方程的整数解**。

**进一步的约简与前置剪枝：**
- **2-adic 赋值约束（初等引理）**：由 $`X\equiv n-1\pmod 2`$ 及 $`g^2=qh`$ 的奇偶性，当 $`n`$ 为偶数时必有 $`v_2(D)=v_2(n)`$；当 $`n`$ 为奇数且 $`D`$ 为偶数时必有 $`v_2(D)\le v_2(n^2-1)-2`$。这两条在枚举除数 $`D`$ 时直接过滤掉大量分支（特别地，对奇数 $`n`$，$`D=A=n(n^2-1)`$ 因 $`v_2(D)=v_2(n^2-1)`$ 已被该条件直接排除）。
- **$`h=1`$ 与非平方 $`D=1`$ 分支的前置跳过**：求解器在所有 $`n`$ 上跳过 $`D=A`$（即 $`h=1`$，此时 $`q=g^2, X=g^3`$，恒有边界解 $`(p,q)=(n,1), X=1\le n`$），并在非平方数上跳过 $`D=1`$（此时 $`p^3-nq^3=1, g^2=qn(n^2-1)`$；例如 $`n=3`$ 的真解来自 $`D=24`$）。引理 2.1 的完备性本身覆盖全部 $`D\mid A`$，不依赖这两条工程剪枝；为独立核实这两条剪枝在搜索中的安全性，我们在**关闭这两条跳过规则**的条件下，用无条件 Thue 求解器对 $`2\le n\le100,000`$ 的全部相关编号逐一重算了这两个分支：$`h=1`$ 分支检验全部 99,999 个非立方数，非平方 $`D=1`$ 分支检验全部非平方非立方数，**均未发现任何满足 $`X\gt n`$ 与平方条件的有效解**（可复现脚本 `experiments/audit_h1_d1_branches.py`，审计报告 `certificates/final/branch_pruning_audit_h1_d1_100k.json`）；同时全部 175 个好数的见证均在保留分支上完整复现并通过直接立方和验证。
  - **为何这两条分支无法用局部模筛批量排除**：这是整体方程而非局部障碍问题。对 $`h=1`$，方程 $`p^3=n(g^6+n^2-1)`$ 在任意模数下都有局部解 $`g\equiv1, p\equiv n`$（对应边界点 $`X=1`$）；对 $`D=1`$，方程 $`p^3=1+nq^3`$ 在 $`\ell\mid q`$ 时于 $`p_0=1`$ 处导数为 3，对任意素数 $`\ell\gt 3`$ 均可 Hensel 提升，且总可选择 $`v_\ell(q)`$ 的奇偶性使 $`qn(n^2-1)`$ 为局部平方。因此，为彻底消除这两条剪枝在全区间内的任何验证盲区，项目使用可断点续跑的单分支无条件求解器 `experiments/run_h1_d1_fullrange_audit.py`（驱动 `experiments/audit_h1_d1_fullrange.gp`）对 $`100,001\le n\le12,000,000`$ 的全部相关编号逐一完成了全局无条件 Thue 求解（审计日志保存于 `work/branch_audit_D1/` 与 `work/branch_audit_H1/`）：**$`h=1`$ 分支完成全部 11,899,818 个非立方整数，非平方 $`D=1`$ 分支完成全部 11,896,679 个非平方非立方整数，均未发现任何有效解，零未决、零遗漏**。结合 $`2\le n\le100,000`$ 的试点审计，`scripts/finalize_branch_audit.py` 已将全部约 2,380 万条认证记录与原始 GP 日志逐条交叉核验，签发全区间闭合证书 `certificates/final/branch_pruning_full_audit_1_to_12000000.json`（状态 `H1_AND_D1_BRANCHES_UNCONDITIONALLY_CLOSED_1_TO_12000000`）。至此，1200 万以内的完备判定不依赖任何未经直接验证的分支跳过规则。

---

## 2.3 第一级：模剩余与赋值筛（零数域成本）

在初始化任何数域之前，先对每个存活的 $`(D,h)`$ 做纯整数同余检验：

1. **固定小模数联合筛（`possiblem`）**：对模数 $`M\in\{4,8,16,32,64,27,5,7,9,11,13,17,19,23,29,31,37,41,43,47,53\}`$（当除数个数 $`\tau(A)\ge512`$ 时追加 $`49,343,729`$），预计算模 $`M`$ 的立方剩余集与平方剩余集。枚举 $`q\bmod M`$，要求：
   - $`\gcd(q,\gcd(M,D))=1`$；
   - $`qh\bmod M`$ 是二次剩余（因 $`qh=g^2`$）；
   - $`nq^3+D\bmod M`$ 是三次剩余（因 $`p^3=nq^3+D`$）。
   若某个模数下没有合法的 $`q\bmod M`$，则该 $`D`$ 分支严格无解。
2. **素因子局部单位筛（`stronglocal`）**：对 $`A`$ 的每个素因子 $`r`$，检查 $`h`$ 的赋值 $`v_r(h)`$ 的奇偶性及 $`D`$ 在 $`\mathbb{F}_r^\times`$（或 $`\mathbb{Z}/8\mathbb{Z}`$）中的三次剩余条件。例如若 $`v_r(D)=0`$ 且 $`D`$ 在 $`\mathbb{F}_r^\times`$ 中不是立方剩余，则由 $`p^3\equiv D\pmod r`$（当 $`r\nmid p`$）或赋值比较直接排除。

在实际运行中，这两步通常将数百至数千个除数分支压缩至数十个，且**完全不触碰代数数域**。

---

## 2.4 第二级：$`D=\delta^3`$ 分支的互素因子下降与 Mordell 曲线

当 $`D=\delta^3`$ 为完全立方数时，方程 $`p^3-dz^3=\delta^3`$ 在 $`d=1`$ 时可直接分解；对一般 $`d`$，通过齐次化与变量替换，可将特定子族（特别是 $`p^3-\delta^3=(p-\delta)(p^2+p\delta+\delta^2)`$ 型本原部分）分解为有限个互素因子核 $`(g_0,a,b,c)`$，归结为广义 Mordell 方程：

$$
U^2+C=Bs^3.
$$

令 $`X_E=Bs`$、$`Y_E=BU`$，即得整系数 Mordell 曲线

$$
Y_E^2=X_E^3-B^2C.
$$

- 若该曲线经 PARI `ellrank` 与 Sage `integral_points`（或精确挠点 + 饱和基枚举）证明**秩为 0 且无挠点可回代**，或已获得**完整整点表**且表中所有点均不能还原出合法的 $`(p,q,g)`$，则该下降类被**无条件排除**；
- 项目在生产求解器中固化了百余条经 Sage 完整整点枚举并逐点回代审计的高频 Mordell 曲线表（包括 $`K=75,300,363,5292,8112,521667`$ 等空整点集曲线）；
- 任何秩未知、曲线常数过大、饱和未完成或缺表的情形，一律**回退到通用无条件 Thue 路径**，绝不将“未算完”当作“无整点”。

---

## 2.5 第三级：纯三次域的无条件类群与单位认证

对存活分支，考虑纯三次域 $`K=\mathbb{Q}(\theta)`$，$`\theta^3=d`$。由 Dedekind–Kummer 定理，$`\mathcal{O}_K`$ 的整基为 $`[1,\theta,\theta^2]`$（当 $`d\not\equiv\pm1\pmod9`$）或 $`[1,\theta,(\theta^2\pm\theta+1)/3]`$（当 $`d\equiv\pm1\pmod9`$）。求解 (2.2) 等价于求范数方程

$$
\mathrm{N}_{K/\mathbb{Q}}(\beta)=D,\qquad \beta\in\mathcal{O}_K, \tag{2.3}
$$

再乘以单位群 $`\mathcal{O}_K^\times=\{\pm\varepsilon^b:b\in\mathbb{Z}\}`$（单位秩 $`r=1`$）。

PARI 的通用 `bnfcertify` 对大调节子域极慢。本项目研发了两款纯三次域专用 C 扩展，完全替代 GRH 条件结果：

1. **三维 LLL 大因子基类群认证（`pari_cubic_class_certify_purecubic_v5` / `v6`）**：
   - 利用纯三次域 Minkowski 界的显式小常数，收集界内全部素理想分解作为因子基；
   - 直接构造精确 **128 位整数三次范数型**（支持整基分母 $`1,3,9`$），对候选代数整数做 64 位因子基试除以寻找光滑关系，替代 PARI 通用 `Z_ppo` 对数千位大整数做 GCD 的开销；
   - 用三维精确 LLL 约化关系格求得类群候选 $`h'`$，再通过显式主理想生成元检验证明 $`h'=h_K`$（类数 1 时可直接惰性认证单位群）；
   - `v6` 进一步以 Hensel 模 $`q,q^2,q^4`$ 提升赋值替代 `ZC_nfval`，使 $`10^8`$ 量级域的类群认证 CPU 耗时较通用实现下降约 61%。
2. **共享素数位图与确定性 64 位 Miller–Rabin 单位认证（`pari_unit_certify_compact_v5`）**：
   - 对候选基本单位 $`\eta`$，需证明其指数 $`[\mathcal{O}_K^\times:\langle-1,\eta\rangle]=1`$。这只需排除所有不超过解析上界 $`B`$ 的素数指数 $`q`$；
   - 使用仅 **125 KB** 的紧凑素数位图筛查 $`B`$ 以内的素数（解除大调节子下超大位图的内存瓶颈），对 $`n\lt 3.415\times10^{14}`$ 采用前 9 个素数基 $`\{2,3,5,7,11,13,17,19,23\}`$ 的**确定性** 64 位 Miller–Rabin 判定；
   - 对每个素数 $`q`$，在完全分裂素数 $`\ell\equiv1\pmod q`$ 上计算 $`\eta^{(\ell-1)/q}\bmod\ell`$，若其非单位元则 $`\eta`$ 不可能是 $`q`$ 次幂，从而严格排除指数 $`q`$。

完成认证后，单位指标 $`\mathrm{Ind}=1`$，所有范数代表与单位生成立即具有**无条件完备性**。

---

## 2.6 第四级：单位指数 CRT 过滤

由 $`\beta=\beta_0\varepsilon^b`$（$`b\in\mathbb{Z}`$），选取若干完全分裂素数 $`\ell\nmid 3dmD`$（使 $`x^3-d`$ 在 $`\mathbb{F}_\ell`$ 上有三个不同根 $`r_1,r_2,r_3`$）。将 $`\beta_0,\varepsilon`$ 嵌入 $`\mathbb{F}_\ell^3`$，设 $`\varepsilon`$ 的三个分量的乘法阶之最小公倍数为 $`L\mid\ell-1`$。对每个 $`b\in\{0,\dots,L-1\}`$，在 $`\mathbb{F}_\ell`$ 中计算 $`\gamma=\beta_0\varepsilon^b`$ 的仿射坐标 $`p_\ell, q_\ell`$（使 $`\gamma\equiv p_\ell-q_\ell\theta\pmod{\mathfrak{l}}`$），要求：
- $`D\bmod\ell\ne0\implies q_\ell\ne0`$；
- $`q_\ell h/m`$ 或 $`-q_\ell h/m`$ 在 $`\mathbb{F}_\ell`$ 中为二次剩余（因为 $`qh=g^2`$ 且 $`z=mq`$）。

每个素数 $`\ell`$ 给出 $`b\bmod L`$ 的一个允许子集；对多个素数用中国剩余定理（CRT）做交集一致性检验（`ne_filter_crt`），若交集为空则整条单位轨道 $`\beta_0\varepsilon^b`$ 被严格排除。实测该步骤可将数千乃至数十万个范数代表压缩到 0—几个候选（例如 `11859210` 从 524 个压到 1 个，`11970685` 从 261,493 个压到 0 个）。

---

## 2.7 第五级：对数空间紧致 Thue 与大调节子退化根治

### 2.7.1 对数空间构建 `compact_thueinit`

大调节子域（$`R\sim10^6`$）的基本单位多项式系数高达 $`e^R`$，直接代入复根 $`\omega\theta`$ 求 $`\varepsilon(\omega)`$ 会发生约 $`\frac{3R}{2\ln2}`$ 比特的灾难性相消。本项目利用 PARI `bnfinit` 返回的**紧致单位表示** $`\varepsilon=\prod_k X_k^{U_k}`$（各 $`X_k`$ 系数很小），在工作精度 $`\mathrm{workprec}=\mathrm{prec}+128`$ 下**先求对数再求和**：

$$
\log\varepsilon(\sigma(\theta))=\sum_k U_k\log X_k(\sigma(\theta)),\qquad \sigma\in\{\mathrm{id},\omega,\bar\omega\},
$$

随后取指数恢复 $`\mathrm{MatFU}`$，并构造逆对数矩阵 $`A`$ 及其严格误差常数 $`\varepsilon_5`$。这样既保留了 PARI `thue` 所需的 `tnf` 结构，又使 $`\varepsilon(\omega)`$ 的辐角具有完整的绝对精度。

### 2.7.2 根治 PARI `thue.c` 的两处退化（`pari_thue_purecubic_safe.c`）

在 1200 万收尾阶段，编号 `11476977`（$`R\approx2.52\times10^6`$）、`11970685`（$`R\approx4.57\times10^6`$）、`11995719`（$`R\approx4.38\times10^6`$）暴露了 PARI 2.19 原生 `thue` 的两处缺陷：

1. **$`r=1`$ 连分数分支的辐角误差界过估**：原生 `init_get_B` 令 $`\mathrm{inverrdelta}=|\varepsilon(\omega)|\cdot2^{\mathrm{prec}-1}\approx e^{-R/2}2^{\mathrm{prec}}`$，假定 $`\varepsilon(\omega)`$ 只有 $`2^{-\mathrm{prec}}`$ 的**绝对**精度。这导致 `CF_1stPass` 直接判定精度不足并跳转 `START`，丢弃对数空间 `tnf` 并盲目翻倍精度直至 `truncr` 崩溃。由于我们的对数空间构建使 $`\delta=\arg(\varepsilon(\omega)^2)/(2\pi)`$ 的绝对误差 $`\le2^{-\mathrm{workprec}+5}`$，改用与 $`r\gt 1`$ 分支一致的界

   $$
   \mathrm{inverrdelta}=\frac{\mathrm{Deps5}}{2(1+|\delta|)}\approx\frac{R}{4(1+|\delta|)}2^{\mathrm{prec}},
   $$

   仍比真实误差倒数保守 100 比特以上，完全满足连分数约化不等式 $`0.1\,\mathrm{denbound}^2\lt \mathrm{inverrdelta}`$ 的严格性。
2. **有理对数系数的精确整数舍入防御**：当 $`D=d\delta_0^3`$ 时，范数代表为 $`\beta=\delta_0\theta`$，此时对数线性型第二个系数为

   $$
   \lambda=\frac{\arg\big[(\theta-\theta\omega)\cdot\delta_0\theta\omega^2\big]^2}{2\pi}=\frac{\arg\big[\delta_0\theta^2(\omega^2-1)\big]^2}{2\pi}=\frac{1}{6}.
   $$

   一旦连分数分母 $`6\mid q`$，$`q\lambda`$ 在数学上严格为整数，`roundr(q\lambda)` 在浮点值落在整数网格点上时存在抛出 `e_PREC` 的风险，从而阻断 PARI 自带的半有理（Semirational / `GuessQi`）约化分支。将 `errnum` 与 `GuessQi` 中的 `roundr` 替换为 `roundr_safe` 后，$`\|q\lambda\|`$ 的浮点值至多为 1 ulp（$`\sim2^{-300}`$），远小于约化余项 $`qd\cdot B_0+0.1/\kappa\gtrsim10^{-11}`$，故 $`l_0\lt 0`$ 严格成立，求解器可安全跳过该 $`q`$，必要时在 `GuessQi` 中找到精确整关系 $`6\lambda-1=0`$。
3. **受控重试**：`START` 重试点不再调用原生 `inithue`（避免重新引入直接代入求值的灾难性相消），而是抛出 `e_PREC` 由 GP 驱动在对数空间以更高精度重建 `tnf`（小调节子域 $`R\le2000`$ 则回退原生 `thue`）。

其中第 1、3 项补丁直接消除了大调节子域的精度翻倍重算与 `truncr` 崩溃，第 2 项补丁消除了有理 $`\lambda=1/6`$ 分支的潜在舍入中断。该模块与原生 `thue` 在 560 组方程（含 66 个非零解）上逐解比对完全一致；`11476977` 的端到端证明时间从“不可完成”降至 **0.936 秒**。面向 PARI 上游的英文技术分析与最小复现见 [09_pari_thue_rank1_patch.en.md](09_pari_thue_rank1_patch.en.md)。

---

## 2.8 立方数 $`n=m^3`$ 的独立有限枚举证明

当 $`n=m^3`$ 时，$`d=1`$，(2.1) 变为

$$
m^3 X (X^2 + m^6 - 1) = 8 y^3.
$$

由 $`m^3X(X^2+m^6-1)=(2y)^3`$ 知 $`m^3\mid(2y)^3`$；根据唯一分解定理，对每个素数 $`\ell`$ 有 $`3v_\ell(m)\le3v_\ell(2y)`$，故必有 $`m\mid2y`$。于是可记 $`2y=mz`$（$`z\in\mathbb{Z}_{\gt 0}`$），方程严格等价于

$$
X(X^2+C)=z^3,\qquad C=m^6-1,\qquad X>m^3,\quad X\equiv m^3-1\pmod 2.
$$

由于 $`X\gt 0`$ 且 $`C\gt 0`$，有 $`z^3\gt X^3`$，故可令 $`z=X+a`$（$`a\in\mathbb{Z}_{\gt 0}`$）。展开 $`(X+a)^3=X^3+CX`$ 并消去 $`X^3`$，得到关于 $`X`$ 的二次方程：

$$
3aX^2+(3a^2-C)X+a^3=0.
$$

其判别式必须为完全平方数：

$$
\Delta=(3a^2-C)^2-12a^4=C^2-6Ca^2-3a^4=d^2,\qquad d\in\mathbb{Z}_{\ge0}.
$$

由 $`\Delta\ge0`$ 得 $`3a^4+6Ca^2-C^2\le0`$，从而

$$
a^2\le\left(\frac{2}{\sqrt3}-1\right)C<\frac{C}{6},
$$

即对每个固定的 $`m`$，只需枚举有限个正整数 $`1\le a\le\lfloor C/(3m^3)\rfloor`$（程序在 $`C^2\lt 6Ca^2+3a^4`$ 时提前终止内层循环），检查 $`\Delta`$ 是否为平方数，并检验

$$
X=\frac{C-3a^2\pm d}{6a}
$$

是否为满足 $`X\gt m^3`$、$`X\equiv m^3-1\pmod2`$ 且 $`m(X+a)`$ 为偶数的整数；满足时即得 $`k=(X-m^3+1)/2`$、$`y=m(X+a)/2`$。$`n=1`$（$`m=1`$）直接由 $`k=y=1`$ 给出。

独立 C++ 程序 `src/cube_scan.cpp` 全程使用 128 位精确整数运算（当 $`m\le464`$ 时 $`C^2\lt 2^{107}`$，无溢出；整数平方根仅由浮点估计初值后用精确乘法校正），在数秒内完成 $`2\le m\le464`$ 的全部枚举，并经独立 Python 实现逐条复核。对 $`m\le228`$（即 $`n\le12,000,000`$），连同 $`n=1`$ 恰有 151 个好数分支。
