# 从零复现与证据再生成指南

本文区分四种操作：审计结果、重跑小规模、补算单个慢例、重新完成百万搜索。它们所需时间和资源完全不同。

## 1. 依赖

### 1.1 只审计已有结果

- Python 3；
- C++17 编译器（复跑立方数和旧格式局部筛时需要）；
- 不需要 GPU；
- 不需要第三方 Python 包；
- 不需要访问原始工作目录，发布版已带压缩证据。

### 1.2 重新运行 Thue 求解

需要 PARI/GP。生产记录使用 2.19.0 与 GMP 6.2.1，建议相同或兼容版本。

检查方式：

```bash
/path/to/gp --version
```

输出应包含 GP/PARI 版本和 GMP 内核。运行脚本时显式指定：

```bash
export GP=/path/to/gp
```

当前工作环境的二进制位于项目上级目录的 `pari-2.19.0-gmp/Olinux-x86_64/gp-sta`，脚本会尝试自动寻找；迁移到其他机器时应显式设置 `GP`。

如果自行编译 PARI，请按其官方文档配置 GMP 支持。`thueinit(...,1)` 的无条件认证模式是必要条件，不能为追求速度改成默认的 GRH 辅助模式。

### 1.3 可选辅助实验

- GPU 搜索需要 CUDA 工具链和兼容 GPU；
- 整点图扫描需要 GMP 和 OpenMP；
- 这些实验不是结果审计或最终证明的依赖。

## 2. 快速验收已有结果

在项目根目录执行：

```bash
make verify
```

这一步执行：

1. 87 组好数见证的原始立方和与闭式验证；
2. 24 组非立方解、65 个立方数好数的集合关系检查；
3. GPU 与整点图辅助数据的算术检查；
4. 百万认证编号覆盖检查；
5. 原始归档逐文件 SHA-256 和证明语义检查。

预期状态包括：

```text
RESULT_AUDIT_OK
ARCHIVE_AUDIT_OK
```

继续执行：

```bash
make audit
```

额外完成：

- 编译并运行 C++ 立方数判别式枚举；
- 用 Python 独立重跑同一有限证明；
- 用 C++ 重算旧版 `NE_FINISHED` 的局部筛存活集合；
- 将复算集合与原始日志逐项比较。

预期还包括：

```text
LEGACY_LOCAL_COVERAGE_OK
```

这些命令是在审计随附证据，不是在几秒内从零重算百万个 Thue 实例。

## 3. 真实 PARI 回归

```bash
make smoke GP=/path/to/gp
```

或者：

```bash
python3 scripts/regression.py --gp /path/to/gp
```

最近完整回归约 69.889 秒，具体取决于机器与负载。它检查：

- 两条路径的前 1000 项及 11 组解；
- 21 个非立方好数的全部 24 组解；
- 同核数域缓存；
- `COUNTONLY`、`DLIST` 的状态隔离；
- 超出立方数证明范围时的未解决状态。

预期：

```text
ALL_PARI_REGRESSIONS_PASSED
```

报告写入 `certificates/pari_regression.json`。

## 4. 单编号认证

以 $`n=3`$ 为快速检查：

```bash
python3 scripts/certify_one.py 3 --gp /path/to/gp --out work/single3
```

两条路径都应输出 `success=True`，最后出现：

```text
N_CERTIFIED 3
```

最后一个慢例：

```bash
python3 scripts/certify_one.py 989806 \
  --gp /path/to/gp --timeout 600 --out work/single989806
```

普通路径约 122 秒，单位均衡路径约 126 秒；实际时间随负载变化。输出文件为：

```text
work/single989806/989806_thue_crt.txt
work/single989806/989806_thue_crt.log
work/single989806/989806_thue_balanced.txt
work/single989806/989806_thue_balanced.log
```

每条文件都应包含完整 `SEARCH_OK 989806` 和 `CHUNK_FINISHED 989806 989806`。如果只有部分输出或超时，程序会报告 `UNRESOLVED`，不允许据此判坏。

`certify_one.py` 的驱动范围限制为 $`1\le n\le10^6`$，因为立方数的独立证明也只覆盖这个范围。

## 5. 小规模从零搜索

使用一个全新的输出目录：

```bash
python3 scripts/run_search.py --gp /path/to/gp \
  --start 1 --limit 1000 --workers 8 --out work/replay1000
```

该命令不会读取原始百万认证集合。启动时会先独立复算并验证 65 个立方数分支，输出 `CUBIC_CASES_VERIFIED 65`，然后才进入 Thue 搜索，避免只凭 `SEARCH_OK cube` 跳过立方数证明。完成后应看到：

```text
"certified_n": 1000
"solution_rows": 11
"good_n": 8
"unresolved_n": []
"complete": true
RANGE_CERTIFIED 1 1000
```

主要输出为：

```text
work/replay1000/thue_retries/   # 各编号的求解输出
work/replay1000/certified_n.txt
work/replay1000/solutions.tsv
work/replay1000/search_index.tsv
work/replay1000/unresolved_n.txt
work/replay1000/collection.json
work/replay1000/status.json
```

重新收集而不重新求解：

```bash
python3 scripts/collect_results.py \
  --out work/replay1000 --start 1 --limit 1000 --require-complete
```

如果未解决列表非空，应先继续复核，不能把它当成坏数列表。

## 6. 百万范围从零搜索

建议复制项目，并使用新的输出目录，避免覆盖随附证据：

```bash
python3 scripts/run_search.py --gp /path/to/gp \
  --start 1 --limit 1000000 \
  --workers 288 --out work/million-fresh --resume
```

`--resume` 只读取 `work/million-fresh/certified_n.txt`，该文件由本目录的收集器生成。新目录为空时就是真正的从零搜索；中断后再次执行才会跳过该目录中已认证的编号。

资源提示：

- 每个 GP 进程允许约 1 GB 栈空间， worker 数量应与内存相适应；
- 小机器可先使用 `--workers 4` 或 `--workers 8`；
- 原始实验产生约 1.1 GB 的重试输出，全新运行还应预留更多磁盘空间；
- 从首次任务记录到最终百万认证的总墙面时间约为 25 小时 51 分钟，其中最后一批动态并行判定约 3 小时 53 分钟。总历时包含理论研究和算法迭代，不是单次批处理，详见 [performance.zh-CN.md](performance.zh-CN.md) 和 [../certificates/timing.txt](../certificates/timing.txt)；
- 整个过程可能很长，不能把前 1000 项的耗时线性外推到一百万项；
- 默认后备包含普通精度长时间路径和 4096 位单位均衡，必要时可调整 `--repair-timeout`。

完成后重新收集：

```bash
python3 scripts/collect_results.py \
  --out work/million-fresh --start 1 --limit 1000000 --require-complete
```

必须确认 `certified_n=1000000`、`unresolved_n=[]`、`conflicts=[]`。若存在未解决项，可再次以 `--resume` 继续，或对指定编号使用 `certify_one.py`。

## 7. 使用 Make 的统一入口

```bash
make verify
make audit
make smoke GP=/path/to/gp
make single N=989806 GP=/path/to/gp

# 新输出目录；START/LIMIT/WORKERS/OUT/GP 均可覆盖
make search START=1 LIMIT=1000 WORKERS=8 OUT=work/replay1000 GP=/path/to/gp
make collect START=1 LIMIT=1000 OUT=work/replay1000
```

`make search` 会带上 `--resume`，但断点仍由 `OUT` 隔离。不要在 `certificates/` 下启动新搜索。

## 8. 范围外测试与更大范围

范围外样本可运行：

```bash
python3 scripts/run_search.py --gp /path/to/gp \
  --start 11859210 --limit 11859210 \
  --workers 1 --out work/outside11859210
```

已知见证为 $`(k,y)=(21709458,6398174475)`$。

求解器对立方数设有 `CUBELIMIT=1000000`。超过这个范围的立方数会报告 `cube_requires_independent_scan`，避免把百万范围内的独立证明错误外推。若扩大范围，必须先扩展并验证立方数枚举，再处理其他 $`n`$。

千万级完整判定不是本项目已经完成的任务。

## 9. 重建结果数据

如果仍有原始工作目录，可以运行：

```bash
python3 scripts/import_data.py --source-root /path/to/original-workspace
```

脚本会重新验证：

- `final_good.tsv` 的 87 组解；
- `strict_solutions.tsv` 的 24 组非立方解；
- `cube_solutions.txt` 的 65 个立方数好数；
- GPU 有界见证；
- 整点图见证；
- 百万认证编号集合。

然后写入本项目的 `data/` 和 `certificates/certified_n.txt.gz`。它不会直接复制未经检查的候选表。

仅使用发布版时无需执行此步骤。

## 10. 重建原始证据索引

原始工作目录需包含：

```text
thue_strict_chunks/
thue_retries/
certified_n.txt
```

执行：

```bash
python3 scripts/audit_history.py \
  --source-root /path/to/original-workspace \
  --extra-root work/completion/thue_retries
```

该脚本：

1. 逐分块检查完整状态；
2. 检查逐方程修复；
3. 识别旧版 `NE_FINISHED`；
4. 列出没有合法证据的编号；
5. 合并新的补证；
6. 写入 `search_index.tsv.gz`、`source_hashes.tsv.gz` 和压缩日志档案。

若缺少证据，它会输出 `missing_n.txt` 并以失败退出，而不是生成一个看似完整的索引。

对这些缺口可以使用：

```bash
python3 scripts/complete_missing.py \
  --list certificates/missing_n.txt \
  --gp /path/to/gp --workers 8 --out work/completion
```

本项目先重新认证了 36 个缺少完成证据的编号；随后又在旧 NE 日志的独立覆盖复算中发现 20 个交错或不一致的文件。进一步审查确认，另外 4,004 个旧 NE 编号使用了未认证 `bnf` 的范数代表，PARI 明确说明这种结果依赖 GRH。所有这些编号也都改用当前无条件求解器重证，因此补证总数为 4,060。`recheck_n.txt` 保存完整补证集合，`rejected_legacy_n.txt` 保存全部 4,024 个被拒绝的旧 NE 来源，其中包含前述 20 个交错文件。

对这类局部覆盖不一致的旧日志，可在补算后用新日志替换档案中的来源：

```bash
python3 scripts/complete_missing.py \
  --list certificates/rejected_legacy_n.txt \
  --gp /path/to/gp --workers 8 --out work/completion
python3 scripts/reject_legacy.py \
  --list certificates/rejected_legacy_n.txt
```

`reject_legacy.py` 保留原诊断，但移除不合格的来源，加入新证明并更新索引与哈希。如果从原始目录完全重建，`audit_history.py` 也会读取 `rejected_legacy_n.txt` 排除这些来源。若补算出现新解，脚本会先停止并要求复查结果表。

完成补证后再次运行 `audit_history.py`，随后执行：

```bash
python3 scripts/audit_archive.py
python3 scripts/verify_legacy.py --checker build/legacy_filter_check
```

如果压缩档案和 `search_index.tsv.gz` 已写完，但逐个小文件生成哈希时超时，可直接从封好的档案单遍重建哈希并同时验收：

```bash
python3 scripts/audit_archive.py --rebuild-hashes
```

该模式不重跑数学求解，也不重新扫描整个原始目录；只有档案已经关闭且认证索引完整时才应使用。之后仍须执行旧格式局部覆盖检查。

旧格式检查器需要先编译：

```bash
mkdir -p build
g++ -O3 -std=c++17 -fopenmp \
  src/legacy_filter_check.cpp -o build/legacy_filter_check
```

## 11. 校验发布文件

生成清单：

```bash
make checksums
```

检查：

```bash
sha256sum -c SHA256SUMS
```

`SHA256SUMS` 不包括 `build/`、`work/`、临时文件和清单自身。归档中的原始文件另有 `source_hashes.tsv.gz`，两层校验不要混淆：

- `SHA256SUMS`：发布目录内的文件完整性；
- `source_hashes.tsv.gz`：压缩档案内每个原始日志的完整性。

若要把结果审计、独立复算、真实 PARI 回归、文档检查和清单校验一次完成，可执行：

```bash
make release-check GP=/path/to/gp
```

该命令仍属于对随附证据和求解器的验收，不是从零重扫百万范围。

还可以单独执行 `make review`，检查是否残留未认证 NE 来源、4,060 个补证是否齐全、4,024 个拒绝来源是否已隔离，以及设备信息和时间记录是否一致。`make review` 是补充一致性检查，不替代 `make verify` 的原始归档语义审计。

## 12. 常见问题

### “进程退出码为 0，为什么仍未认证？”

退出码不能代替数学状态。必须检查对应编号的完整成功标记、结束标记和错误状态。

### “有 `SEARCH_OK`，为什么审计不接受？”

可能是缺少分块结束标记、只有部分 $`D`$、同一编号仍有异常，或者只是旧缓存。应查看来源类别和原始输出，不要手工修改认证集合。

### “为什么高精度反而更慢？”

某些数域的基本单位巨大，高精度会增加初始化、嵌入和还原成本。普通精度长路径和单位均衡可能更合适。

### “GPU 没找到，为什么还能是好数？”

GPU 只搜索有界 $`k`$。好数的解可能超出范围，坏数的证明则依赖有限 Thue 方程或立方数独立枚举。

### “审计通过是否等于重算了整个百万范围？”

不是。`make verify` 和 `make audit` 检查随附证据和独立数学实现；`make smoke` 重跑代表性真实求解；完整重算需要 `run_search.py` 的新输出目录和较长计算时间。
