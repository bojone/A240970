# 06. 环境搭建与完整复现手册

本手册面向希望在本机复核结果或重新运行搜索的研究者。复核既有证据**不需要 GPU，也不需要 PARI**；从零重新求解非立方数需要 PARI/GP 2.19.0（GMP 内核）与 C 编译器。

---

## 6.1 环境要求

- **操作系统**：64 位 Linux（本项目在 x86-64 Linux 上完成全部计算）；
- **结果与证据链核验**：Python $`\ge3.10`$（仅使用标准库，无需安装任何第三方包）；
- **立方数枚举复核**：支持 C++17 与 OpenMP 的 `g++`；
- **Thue 重新求解**：
  - PARI/GP **2.19.0**（GMP 内核，提供 `gp-sta` 及头文件 `pari.h`）；
  - `gcc`（用于编译 `build/` 下的 PARI C 动态扩展）；
  - （可选）SageMath：仅在需要从头重新计算 Mordell 曲线完整整点表时使用；生产证明所用曲线表已固化并完成审计。

### 从源码编译 PARI/GP 2.19.0（GMP 内核）

```bash
# 假设安装到与项目同级的 ../pari-2.19.0-gmp（也可自定义 PARI_PREFIX）
tar xzf pari-2.19.0.tar.gz
cd pari-2.19.0
./Configure --with-gmp --prefix="$PWD/../pari-2.19.0-gmp-install"
make -j16 gp-sta
# 编译产物位于 Olinux-x86_64/gp-sta，头文件位于 src/headers 与 Olinux-x86_64
```

---

## 6.2 快速核验（无需 PARI）

在项目根目录 `A240970_12M/` 下执行：

```bash
# 一键执行：见证算术核验 + 两条证据链全量重放与哈希重算 + 立方数独立重枚举 + 文档检查
make verify
```

也可分项执行：

```bash
# 1. 统一结果表与 1200 万证据链核验（实测约 11 秒）
python3 scripts/verify_unified_results.py --workers 32

# 2. 独立重新枚举立方数分支 n = m^3 (1 <= m <= 228) 并与已发表见证逐字节比对
make cube-check

# 3. 抽样读取磁盘原始证明与日志，重算 SHA-256 并检查证明语义
python3 scripts/audit_certificates.py --sample 64 --seed 20261215

# 4. 审计指定编号（例如新发现的好数与顽固坏数）
python3 scripts/audit_certificates.py --n 11859210 11476977 11970685 11995719
```

---

## 6.3 编译 PARI C 扩展与现场重证

完整归档的 `build/` 下已保留按源码 SHA-256 组织的已编译 `.so` 库；轻量发布包则不包含任何二进制。在任意全新目录中，可用一条命令自动探测 PARI 头文件并编译全部 12 个 C 扩展，随后立即从零重证关键编号（4 路并行，空载实测总墙钟约 3 秒）：

```bash
# 自动探测 ../pari-2.19.0-gmp 或系统 PARI；也可显式指定 PARI_DIR=/path/to/pari-2.19.0
make build-ext
make reprove-showcase
# 可选：运行 891 组 Thue / famat 回归与 8 个域的无 fork 认证器对照（需设置 GP_BIN 或在默认路径下存在 gp）
make regress-thue
```

等价的 Python 调用方式为 `python3 scripts/build_extensions.py --pari-dir "$PARI_DIR"` 与 `python3 scripts/reprove_showcase.py --workers 4 --out work/reprove_showcase`。编译器按每个 `.c` 源码的 SHA-256 将产物写入 `build/<name>/<sha256>/lib<name>.so`，并生成 `build/extensions_env.json` 供求解器自动加载。若需手动单独编译某一个扩展，命令模板为：

```bash
gcc -O3 -fPIC -shared \
  -I"$PARI_DIR/src/headers" -I"$PARI_DIR/Olinux-x86_64" -I"$PARI_DIR/src" \
  experiments/pari_thue_purecubic_safe.c -o libpari_thue_purecubic_safe.so -lm
```

预期输出末尾为 `SHOWCASE_FRESH_REPROOF_PASSED`，并列出找回的全部好数见证（如 `(11859210, 21709458, 6398174475)`）。

---

## 6.4 任意单编号或区间的从零证明

### 单编号独立重证（完整证书格式）
使用项目标准重证驱动 `experiments/run_cuberoot_reproof.py`，生成与正式归档同构的 `.txt` 证书与 `.log` 日志：

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=experiments:scripts NOINVERT=1 NOINVERTEDCUBEDESCENT=1
python3 -u experiments/run_cuberoot_reproof.py 11859210 11476977 \
  --workers 2 --timeout 1800 --precision 512 \
  --solver experiments/thue_compact_filtered_direct_v11_hiprec.gp \
  --out work/my_reproof --archive-root work/my_reproof_archive \
  --report work/my_reproof_report.json
```

### 连续区间批量扫描
直接使用最终主筛求解器 `thue_v84_chunk_runner.gp`（集成 `purecubic_v6`、`unit_v5` 与安全 Thue）：

```bash
export GP=../pari-2.19.0-gmp/Olinux-x86_64/gp-sta
NMIN=12000001 NMAX=12000100 NLIST=0 \
  NESELECT=4 NUMSPLIT=16 SPLITLIM=10000 CUBELIMIT=12000000 \
  NOINVERT=1 NOINVERTEDCUBEDESCENT=1 UNITCERTWORKERS=4 CLASSCERTWORKERS=4 \
  "$GP" -q -s 512000000 experiments/thue_v84_chunk_runner.gp
```

---

## 6.5 全区间复现配置与资源估算

若要在同等硬件（288 逻辑核 CPU + 8 GPU）上从零复现整个 $`1\le n\le12,000,000`$ 判定，推荐采用经过实测标定的两级流水线：

1. **立方数预处理**：运行 `./build/cube_scan 228` 并保存立方好数分支；
2. **CPU 主力调度**：启动 `experiments/run_fast_segment_v82.py`（或 `v80`），按每段 100 万—150 万编号划分为若干段，合计保持 **224 个 CPU worker**（每块 8 个编号，主筛超时 25 秒，后备超时 240 秒）；
   - 内存控制：每个 GP 进程栈上限设为 `-s 512000000`；单位认证使用 125 KB 紧凑位图；整体实际常驻内存消耗远低于设备容量；
3. **GPU 辅助**：启动 8 路 `experiments/run_gpu_batch_worker_v2.py` 从区间尾部反向扫描，并开启实时归档去重；
4. **尾部清扫**：对 `deferred_n` 使用 `experiments/thue_compact_filtered_direct_v11_hiprec.gp` 做独立重证与逐份验收；
5. **证据汇总与全量验收**：用 `checkpoint_append_candidate.py` 构建哈希证据链，最后运行全量重哈希审计（参考 `experiments/accept_extension_12m_final.py --final --workers 128`）。

按最终稳态吞吐 26—28 个编号/秒估算，纯求解约需 **5—6 天**，全量证书重哈希验收约需 **1—1.5 小时**。

---

## 6.6 静态校验和与历史编年档案

- 运行 `make checksums && sha256sum -c SHA256SUMS --quiet` 可校验全部受管代码、文档与证书文件（`work/` 原始证明与 `build/` 二进制由各自的证据链哈希保护）；
- 若需查阅每一次求解器升级的逐例对照实验、精确到毫秒的曲线枚举日志及历史检查点，请阅读 `docs/archive/` 下的编年技术文档（`chronicle_theory_10m_12m.zh-CN.md` 共 1050 节、`chronicle_performance_10m_12m.zh-CN.md` 共 1114 节、`chronicle_reproduction_10m_12m.zh-CN.md` 共 9.335 节）以及 `archive/million_pilot/docs/`。

---

## 6.7 发布到 GitHub 时的大文件说明

本目录完整保留了全部原始运行证据，总体积较大，直接 `git push` 到 GitHub 会受到单文件 100 MB 与仓库体积限制。按用途可分为三层发布：

1. **核心 Git 仓库（可直接纳入普通 Git，已提供一键打包命令）**：
   - 直接运行 `make package-lite`，即可在 `dist/A240970_12M_lite/` 生成 **44.5 MB、321 个文件、最大单文件 12.6 MB** 的 GitHub 就绪目录（已实测在无二进制的干净环境下通过 `make verify`、`make build-ext`、`make reprove-showcase` 与 `make docs-check`）；
   - 该目录包含 `README.md`、`README.en.md`、`docs/01`—`docs/09` 及 `docs/assets/` 全部矢量图、`docs/archive/` 编年档案、`data/` 全部结果表、`scripts/` 全部核验与构建脚本、`src/cube_scan.cpp`、最终版求解器与全部 C 扩展源码，以及 `certificates/final/` 全部核心验收报告与计时文件；
   - 同时在 `FULL_ARCHIVE_MANIFEST.json` 中记录了完整证据包的锚点哈希，便于与重型归档交叉校验。
2. **需 Git LFS 或 Release 附件分发的大文件**：
   - 受管目录中共有 21 个超过 100 MB 的历史文件（合计约 11.6 GB），主要是：
     - `certificates/original_success_logs.tar.gz`（约 1.1 GB，千万阶段原始成功日志归档）；
     - `certificates/source_hashes.tsv.gz`、`certificates/search_index.tsv.gz`（压缩的千万证据索引）；
     - `experiments/thue_crt_joint_descent_pm1_extended_v33`—`v50.gp`（内嵌大模数障碍表的历史求解器快照，单个 109—475 MB，仅用于复核对应历史证明的源码哈希，最终版求解器不依赖它们）。
   - 若使用 Git LFS，可在 `.gitattributes` 中配置：`*.gz filter=lfs diff=lfs merge=lfs -text` 与 `experiments/thue_crt_joint_descent_pm1_extended_v*.gp filter=lfs diff=lfs merge=lfs -text`。
3. **完整原始证据包（建议以压缩归档或对象存储发布）**：
   - `work/`（1200 万份逐编号证明、日志及 `checkpoint-v4` 基索引与追加段）与 `build/`（按源码 SHA-256 命名的已编译 `.so`）在 `.gitignore` 中默认排除；
   - 核验者可仅下载核心 Git 仓库复核全部 175 个好数见证与最终验收报告；下载完整 `work/` 证据包后即可运行 `make verify` 在十余秒内重放并验证全部 1200 万条证据链记录。

仓库同时内置了 GitHub Actions 工作流 `.github/workflows/verify.yml`：推送到 GitHub 后会自动运行全部 178 组见证的算术验证、独立 C++ 立方数枚举、文档/脱敏检查与 `SHA256SUMS` 校验（仅依赖 Python 标准库与 g++，数秒内完成）。在 Actions 首次通过后，可在 `README` 顶部按实际仓库地址添加 `![verify](https://github.com/<owner>/<repo>/actions/workflows/verify.yml/badge.svg)` 状态徽章。
