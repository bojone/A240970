# 数据、日志与证据格式

本文说明项目内机器可读文件的含义，便于编写独立审计器。数学证明见 [theory.zh-CN.md](theory.zh-CN.md)，证据验收见 [verification.zh-CN.md](verification.zh-CN.md)。

## 1. 结果表

### 1.1 `data/good_witnesses.tsv`

制表符分隔，表头为：

```text
n	k	y
```

每行表示一组正整数见证，必须满足

$$
\sum_{i=k}^{k+n-1}i^3=y^3.
$$

文件共有 87 行数据，每个 $`n`$ 只出现一次。它不枚举同一个 $`n`$ 的所有可能 $`k`$。

### 1.2 `data/noncube_solutions.tsv`

同样的三列格式，共有 24 行数据、21 个不同的 $`n`$。$`20,99,153`$ 各有两组不同的 $`(k,y)`$。

### 1.3 `data/cube_solutions.txt`

空格分隔的键值对：

```text
m=4 n=64 k=6 y=180
```

其中 $`n=m^3`$。C++ 复跑输出还包含 $`a,X`$ 两列，$`a=Z-X`$ 是立方数证明中的有限枚举变量，$`X=2k+n-1`$ 是化归坐标。

### 1.4 辅助搜索表

- `gpu_r100_bounded.tsv`：有界 GPU 搜索得到的见证，检查 $`k\le100n`$；
- `integral_million.tsv`：整点图上的见证，不要求它覆盖所有有理点。

这两类文件只能证明所列 $`n`$ 是好数，不能用来判坏。

## 2. GP 求解输出

典型输出由以下行组成：

```text
SOLUTION n k y D=... p=... q=...
SEARCH_OK n base=... strong=... ne=... after=... time=...
CHUNK_FINISHED n n
```

含义：

- `SOLUTION`：候选见证，必须再复算原方程；
- `SEARCH_OK`：当前编号的完整求解流程结束；
- `CHUNK_FINISHED`：对应单编号或分块范围结束；
- `base`：普通模筛存活分支数；
- `strong`：赋值筛存活分支数；
- `ne`：范数代表总数；
- `after`：单位指数筛后仍需处理的代表数；
- `time`：GP 内部毫秒计时。

以下状态不得当成完整认证：

```text
SEARCH_UNRESOLVED n
THUE_ERROR n=... D=...
N_ERROR n ...
FILTER_OK n ...
PARTIAL_OK n ...
```

`FILTER_OK` 对应计数或筛选诊断，`PARTIAL_OK` 对应只处理选定 $`D`$ 的情况。

## 3. 旧版 NE 输出

旧版日志包含：

```text
SPLIT n ...
NE n=... D=... before=... after=... ms=...
SEARCH_OK n
NE_FINISHED n
```

`NE_FINISHED` 是旧版完整结束标记。验收时还会检查没有 `MISMATCH`、异常或未解决状态，并把全部 $`D`$ 与独立 C++ 局部筛复算结果逐项比较。

如果旧文件没有 `NE_FINISHED`，则不能仅凭前面出现过的 `NE` 行认定完整。

## 4. `certified_n.txt.gz`

每行一个已认证编号，压缩前按整数递增排列。发布版应恰好包含 1 至 1000000。

它是证据索引的派生结果，不是证明来源。即使这个文件存在，仍需执行 `audit_archive.py` 检查真正的原始日志。

## 5. `search_index.tsv.gz`

表头为：

```text
n	kind	source	detail
```

字段含义：

- `n`：被认证的编号；
- `kind`：证据类别；
- `source`：档案内的来源路径；
- `detail`：对应的 `SEARCH_OK` 状态，或者恢复所需的 $`D`$ 集合。

`kind` 的取值：

| 类别 | 含义 |
|---|---|
| `strict_chunk` | 具有合法结束范围的旧完整分块 |
| `retry_full` | 后续完整单编号求解 |
| `equation_recovery` | 当前 $`n`$ 已处理完，且每个出错 $`D`$ 都有独立修复 |
| `legacy_ne` | 历史 NE 日志，若范数代表未认证则仅作诊断，不作为证明 |
| `recheck_full` | 历史证据不足后重新完成的单编号证明 |

`source` 以 `original/` 开头表示原始工作记录，以 `extra/` 开头表示新的补证记录。

`equation_recovery` 还需要原文件中存在当前 $`n`$ 的 `SEARCH_UNRESOLVED`，并且 `detail` 中的 $`D`$ 集合与原 `THUE_ERROR` 集合完全一致。整个分块后来是否被截断是另一个问题，不能混淆为当前 $`n`$ 是否处理完。

## 6. `source_hashes.tsv.gz`

表头为：

```text
path	sha256
```

`path` 是压缩档案内的文件名，`sha256` 是该文件原始字节的哈希。`audit_archive.py` 会逐文件重新计算，不允许缺失、重复或额外未登记成员。

这套哈希不同于项目根目录的 `SHA256SUMS`：

- `source_hashes.tsv.gz` 校验档案内部的原始日志；
- `SHA256SUMS` 校验发布目录中的源码、文档、数据和证据文件。

## 7. `legacy_ne_index.tsv.gz`

表头为：

```text
n	D
```

它固定旧版 `NE_FINISHED` 日志中实际处理的 $`D`$ 集合，仅用于诊断，不能代替无条件范数代表认证。所有未认证或覆盖不一致的旧 NE 来源被替换后，该表可以为空；空表表示这些来源不再承担证明作用，不表示百万覆盖缺失。

`verify_legacy.py` 将它与两个来源比较：

1. 原始日志中的 `NE n=... D=...` 行；
2. `legacy_filter_check` 输出的 `LOCAL n D` 行。

三者必须逐项一致。某个旧编号若没有存活分支，其空集合也应被正确处理，而不是被误认为缺失文件。

## 8. `collection.json`

新搜索结果收集报告包含：

```text
start
limit
certified_n
unresolved_n
solution_rows
good_n
conflicts
complete
```

`complete=true` 要求范围内所有编号都有合法证明，且没有成功语义冲突。`unresolved_n` 非空时不能输出完整范围结论。

`search_index.tsv` 则记录当前新输出目录中每个编号对应的文件名和原始 `SEARCH_OK` 行。

## 9. 补证文件

- `recheck_n.txt`：需要重新计算的编号；
- `recheck_audit.json`：补证数量、双路径完成情况、未解决项和新解检查；
- `completion_report.json`：工作目录中的逐项普通/单位均衡状态。

本项目的 4,060 个补证编号均同时通过两条路径，`new_solutions=[]`，所以最终好数集合没有改变。其中 36 个来自完成证据不足的历史文件，20 个来自局部覆盖不一致的旧 NE 日志，另外 4,004 个来自范数代表未认证、必须重新进行无条件求解的旧 NE 日志。

`rejected_legacy_n.txt` 列出全部 4,024 个被拒绝的旧 NE 来源，`legacy_mismatches.json.gz` 保存其中 20 个交错日志的具体分支差异，`rejected_legacy_audit.json` 记录替换状态。这些诊断文件用于解释补证原因，不用于替代新的证明。

## 10. 审计报告

| 文件 | 成功状态 | 检查内容 |
|---|---|---|
| `result_audit.json` | `RESULT_AUDIT_OK` | 见证算术、集合关系、独立立方数枚举 |
| `archive_audit.json` | `ARCHIVE_AUDIT_OK` | 档案哈希、成功语义、百万覆盖 |
| `legacy_audit.json` | `LEGACY_LOCAL_COVERAGE_OK` | 旧格式 $`D`$ 分支覆盖诊断 |
| `pari_regression.json` | `ALL_PARI_REGRESSIONS_PASSED` | 真实 GP 求解和状态安全 |
| `recheck_audit.json` | `COMPLETION_RECHECK_OK` | 4,060 项双路径补证 |
| `original_evidence_audit.json` | `ORIGINAL_EVIDENCE_INDEXED` | 原始日志规范化和归档统计 |
| `review_audit.json` | `FULL_PROJECT_REVIEW_OK` | 补证完整性、设备脱敏、时间和结果一致性总审查 |

报告文件本身是审计输出，不是免检证明。验收脚本必须能够重新生成并检查它们。

## 11. 编程读取示例

读取索引和某个编号的状态：

```python
import gzip

with gzip.open('certificates/search_index.tsv.gz', 'rt') as handle:
    header = handle.readline().rstrip('\n').split('\t')
    for line in handle:
        row = dict(zip(header, line.rstrip('\n').split('\t')))
        if row['n'] == '989806':
            print(row)
```

读取档案：

```python
import tarfile

with tarfile.open('certificates/original_success_logs.tar.gz', 'r:gz') as archive:
    for member in archive:
        if member.isfile():
            payload = archive.extractfile(member).read()
            # 再按 source_hashes.tsv.gz 计算 SHA-256 并检查日志语义
            print(member.name, len(payload))
```

直接遍历整个档案需要处理大量小文件，正常会有明显 I/O 时间。若只需检查发布完整性，优先运行 `make verify`，而不是手工挑选部分日志。
