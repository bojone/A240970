# 03. 算法工程与异构并行系统

本项目判定了 1200 万个整数。单个编号的耗时分布呈极重的长尾：约 90% 以上的编号在模筛与少量范数方程后即排除（毫秒至秒级），但少数编号对应类数大、调节子高达数百万的纯三次域，在朴素实现下需要数小时甚至更久。因此，工程系统的核心目标是：**让简单编号极速流过，让困难编号自动升级求解火力，同时保证每一份证据都可独立复核。**

---

## 3.1 求解器代际演进

| 代际 | 代表文件 | 关键技术特征 |
| :--- | :--- | :--- |
| 百万基线（v1） | `src/thue_crt.gp`、`src/thue_balanced.gp` | 小模数筛 + 单位指数 CRT + PARI `thueinit(...,1)`；单位均衡后备 |
| 千万早中期（v2—v75） | `src/thue_crt_descent.gp`、`experiments/thue_crt_joint_descent_pm1_extended_v*.gp` | 引入立方右端互素下降、百余条经 Sage 认证的 Mordell 空/有限整点表、模 $`p\pm1`$ 扩展障碍表 |
| 千万后期至 1200 万主力（v76—v80） | `experiments/thue_v80_chunk_runner.gp` | 纯三次域专用类群认证 `purecubic_v5`（128 位整数范数型 + 64 位试除）+ 共享位图单位认证 `unit_v5` + 对数空间 `compact_thueinit` + 类数 1 大 $`D`$ 分支惰性单位认证 |
| 收尾与一亿储备（v11_hiprec / v82 / v84） | `experiments/thue_compact_filtered_direct_v11_hiprec.gp`、`experiments/thue_v84_chunk_runner.gp` | 集成安全 Thue 模块 `pari_thue_purecubic_safe.c`，根治大调节子与 $`D=d\delta^3`$ 有理系数精度退化；`purecubic_v6` Hensel 赋值加速 |
| 前置分支全区间补证（audit_v3） | `experiments/audit_h1_d1_fullrange.gp`、`experiments/pari_thue_purecubic_fastsolve.c` | 关闭 $`h=1`$ 与非平方 $`D=1`$ 跳过规则做单分支独立闭合；单线程默认走自研无 `fork` C 认证链（E9、E12）+ 纯三次立方剩余掩码快速 `SmallSols` 与步长 $`m`$ 跳跃枚举（E10）+ `bnf` 复用 + 原生紧致分解（famat）范数代表元求值（E13） |

所有历史版本均原样保留，每次切换均记录切换前后的认证集合、源码 SHA-256 与回归报告（见 `certificates/` 下的 `*_change.json`）。

---

## 3.2 分块两级快速流水线（`run_fast_segment_v80.py`）

1200 万扩展段的主力生产采用**两级超时 + 独立补证**的分块调度架构：

1. **第一级：25 秒分块主筛**
   - 每个 CPU worker 领取 $`8`$ 个连续编号为一个分块，以 `NUMSPLIT=6, SPLITLIM=1000`（轻量 CRT）运行 `thue_v80_chunk_runner.gp`，主预算 25 秒；
   - 绝大多数分块在此预算内全部输出 `SEARCH_OK n ...`，直接以原子写入方式（先写 `.tmp` 再 `rename`）归档至 `work/extension_12m_gpu_retry/thue_retries/<六位分桶>/<n>_fullCuberoot.txt`。
2. **第二级：240 秒增强后备**
   - 主筛超时的分块被拆解为单编号或隔离为未决项，进入增强后备通道（`v7`/`v9_inv`，更高精度或更宽 CRT），预算 240 秒；
   - 仍未完成或抛出 `e_PREC` 的极少数顽固编号进入 `deferred_n` 列表。
3. **第三级：顽固清扫器与前缀接续器（`sweep_stubborn_v9_inv.py` → `v11_hiprec`、`watch_early_direct_prefix.py`）**
   - 顽固清扫器周期性扫描全部段的 `deferred_n` 与历史未完成报告，过滤已归档编号后，用完整火力的 `v11_hiprec`（`NUMSPLIT=32, SPLITLIM=10000` + 安全 Thue + 对数空间升精度重试）独立重证并逐份验收；
   - 前缀接续器始终盯住当前连续无缺口前缀的下一个整数 $`n_{\text{prefix}}+1`$，确保连续前缀不断推进，不被个别慢例长期卡死。

---

## 3.3 CPU/GPU 异构协同与动态负载均衡

### 3.3.1 角色分工
- **CPU（288 硬件线程）**：承担全部无条件完备性证明（局部筛、Mordell 下降、类群/单位认证、CRT 与 Thue 求解）以及全部证据的独立验收。单进程 PARI 为单线程，通过多进程任务级并行扩展。
- **GPU（8 张）**：不承担最终完备性证明，而是运行 `experiments/thue_gpu_batch_v81.gp` / `run_gpu_batch_worker_v2.py` 进行批次预筛与辅助证明：
  - GPU 适合并行执行大量小模数剩余过滤与有界候选检测；
  - GPU 批次产出（`fullgpubatchv81`）全部由 CPU 审计脚本分 48 轮独立复核（累计 1,215 批、19,187 份完整证明），通过后才纳入证据链。

### 3.3.2 间隙精准转派与实时去重
- 初期 GPU 按固定分片反向扫描，CPU 按正向扫描；当两者前锋接近时，由于全局证据索引存在约 10—15 分钟的汇总延迟，会出现短暂重复劳动。为此在 GPU worker 中增加了对 CPU 实时归档目录的逐号 `is_file()` 检查，消除会合带重复证明。
- 守护进程 `experiments/gpu_rebalance_on_finish.py` 每 120 秒检测空闲 GPU，直接读取全局证据索引中的**真实未认证间隙**，按从高到低顺序把空闲 GPU 投放到最高未闭合间隙块；
- 守护进程 `experiments/cpu_rebalance_on_finish.py` 双向监控 CPU 段：任何一段率先清空队列后，自动将其释放的 worker 转投到另一段剩余缺口的后半段对向收尾。

### 3.3.3 并行度甜点位标定
实测表明，在共享缓存与内存带宽约束下，并行度并非越高越好：
- **224 路 CPU worker + 8 张 GPU** 时稳态吞吐达到约 **26—28 个编号/秒**；
- 超配至 248 路 CPU worker 反而因缓存竞争降至约 23.4 个编号/秒。因此生产后期稳定在 224 路 CPU worker（`12m_ab` 88 路 + `12m_d` 136 路）。

---

## 3.4 工程稳定性关键问题与修复

1. **fork 子进程栈逃逸封堵**
   - **现象**：并行类群/单位认证 C 扩展使用 `fork()` 创建 4 个子进程分摊素数检查。在默认 8 MB 栈下，个别子进程触发 PARI `e_STACK`，经 `longjmp` 逃逸回 GP 主循环（而非干净退出），曾导致约 21% 的分块异常回退重算。
   - **修复**：在 C 扩展入口设置 `fflush(NULL)`，并用 `pari_CATCH(CATCH_ALL) { _exit(1); }` 捕获子进程内一切 PARI 异常直接退出（由父进程回退处理），同时将 GP 启动栈上限设为 `-s 512000000`。修复后逃逸率降为 **0**。
2. **网络文件系统下 `ps` 的内核阻塞规避**
   - **现象**：调度器通过 `ps -eo args=` 检测在途分块时，需要读取 `/proc/<pid>/cmdline`（内核 `__access_remote_vm`）。当系统中有 GP 进程因网络文件系统缺页处于不可中断睡眠（`D` 状态）时，`ps` 会阻塞数分钟。
   - **修复**：改为只读取内核态 `/proc/<pid>/stat`（获取进程名与状态）和 `os.readlink('/proc/<pid>/fd/1')`（获取输出文件路径），不触碰目标进程内存，检测全部在途分块仅需 **12 ms**。
3. **历史缺陷的审计发现与全量重证**
   - **早期下降变量混淆**：独立复审发现早期下降代码在还原时误将 $`c^3`$ 当作 $`c`$，且对含立方因子的 $`n`$ 可能产生有理 $`c`$。修复后，受影响的 **1,871 份历史下降来源全部独立重证通过**（1,802 份同时具备普通与平衡双证明，60 份经修正补证完成），隔离了原错误文件（见 `certificates/cfix_revalidation.json`）。
   - **PM1 边界差异**：穷举审计发现旧谓词在两个素数（82 与 562）上各有 1 个边界差异，经核对精确谓词后修正并完成边界样本重证。

---

## 3.5 证据链系统与一亿规模储备

### 3.5.1 `checkpoint-v4` 追加哈希链
- 每份被收录的证书生成一行 TSV 记录：`n \t source \t sha256 \t log_sha256 \t log_present \t status`；
- 收集器（`experiments/checkpoint_append_candidate.py`）在排他文件锁内校验新候选的证明语义与哈希，以追加段（segment）形式写入 `work/segments/<generation>.tsv`，再原子更新主检查点 JSON；
- 链根按 `root_0 = SHA256("checkpoint-v4-base\0" || base_sha256)`、`root_i = SHA256(root_{i-1} || "checkpoint-v4-segment\0" || seg_sha256 || uint64_be(rows))` 迭代计算，保证任何历史段的内容或顺序被篡改都会立即被发现；
- 支持 `RETRACTED n` 记录：若某份历史来源被判定需要替换，必须显式追加撤回记录并给出原路径精确匹配，绝不静默覆盖历史。

### 3.5.2 面向一亿规模的储备组件
为后续推进至 $`10^8`$，项目已研发并端到端验证了以下组件（64 编号试点 64/64 通过）：
- `experiments/run_fast_segment_v82.py` + `thue_v84_chunk_runner.gp`：集成 `purecubic_v6`、`unit_v5` 与安全 Thue 的主筛链；
- `experiments/journal_bitmap_collector_100m.py` + `bitmap_evidence_tracker.py`：按 worker JSONL 日志字节偏移增量读取（免目录扫描，149 万条记录全量重放仅 15.82 秒，增量轮询 0.2 毫秒），并用 **12.5 MB 位图**支持 $`10^8`$ 全覆盖追踪。

> **延伸阅读**：全部数学/工程加速技术（含 128 位精度消除双重认证、分块复用 GP 进程、只写一次归档、Hensel 素数平方分类、有理代表元本原性引理、惰性单位认证、单位均衡与反演后备等）及按瓶颈分类的困难案例解决详表，见 [08_acceleration_and_hard_cases.zh-CN.md](08_acceleration_and_hard_cases.zh-CN.md)。
