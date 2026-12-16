# 05. 证据体系、文件格式与独立核验指南

本项目的目标是让他人能够**独立验证“确实完成了 1200 万个整数的完备判定”**，而不是仅仅相信一份好数列表。为此，项目公开了从高层算术见证到底层原始求解日志的全部证据，并提供零依赖核验工具。

---

## 5.1 五级证据结构

| 层级 | 证明对象 | 证据文件 | 核验方式 |
| :--- | :--- | :--- | :--- |
| L1 | 175 个好数确实为好数 | `data/*witnesses_1_to_12000000.tsv` | 大整数代入 $`nX(X^2+n^2-1)=8y^3`$（毫秒级） |
| L2 | 229 个立方数分支的完备性 | `data/cube_witnesses_1_to_12000000.tsv`、`src/cube_scan.cpp` | 重编译并独立枚举 $`1\le m\le228`$（秒级） |
| L3 | 每个非立方坏数的完备排除 | `work/**/<n>_*.txt` 与 `.log`（共 1200 万份采用证书） | 检查 `SEARCH_OK n` 语义、无错误标记、分支统计完整 |
| L4 | 1200 万份证书无遗漏、未篡改 | `work/global_evidence.json`、`work/extension_12m_evidence.json` 及 `work/segments/` | 重算 `checkpoint-v4` 哈希链并重放位图（约 11 秒） |
| L5 | 采用证书与磁盘原始文件逐字节一致 | `certificates/final/source_audit_1_to_10000000.json`、`certificates/final/final_acceptance_10000001_to_12000000.json`、`scripts/audit_certificates.py` | 抽样或全量重新读取原始 `.txt`/`.log` 并重算 SHA-256 |

---

## 5.2 证据文件格式规范

### 5.2.1 结果与见证表（`data/*.tsv`）
制表符分隔，首行为表头 `n	k	y`，每行一组正整数解 $`(n,k,y)`$，满足 $`S(n,k)=y^3`$。
- `good_witnesses_1_to_12000000.tsv`：每个好数取一组最小 $`k`$ 的代表见证；
- `all_witnesses_1_to_12000000.tsv`：合并立方枚举与 Thue 求解得到的全部 178 组不同见证。

### 5.2.2 单编号证明文件（`work/**/<n>_<tag>.txt`）
- **非立方数**：文件记录该编号在所有存活除数分支上的求解轨迹（如 `REDUCED n d=... m=...`、`CERTIFIED_TNF_IND1 ...`），若存在解则输出
  `SOLUTION <n> <k> <y> D=<D> p=<p> q=<q>`，
  且**当且仅当全部除数分支均已完成无条件判定**时，在末尾输出唯一成功标记：
  `SEARCH_OK <n> base=<通过模筛分支数> strong=<通过赋值筛分支数> ne=<范数代表总数> after=<CRT后候选数> inverted=<反演分支数> time=<毫秒>`。
- **立方数**：主筛识别 $`n=m^3`$ 且 $`n\le\mathrm{CUBELIMIT}`$ 时输出 `SEARCH_OK <n> cube`，其完备性由 L2 独立立方枚举保证。
- **反例标记**：`SEARCH_UNRESOLVED`、`THUE_ERROR`、`FILTER_OK`、`PARTIAL_OK`、`COUNTONLY` 均**不被**收集器接受为坏数证明。

### 5.2.3 证据索引与追加段（`checkpoint-v4`）
主检查点 JSON 包含 `start`、`limit`、`certified_n`、`contiguous_prefix`、`conflicts`、`base_index`、`segments`、`solutions_index` 与 `evidence_chain_sha256`。
基索引与每个追加段均为 TSV 文件，首行为：
```text
n	source	sha256	log_sha256	log_present	status
```
每条后续记录表示一次状态变更：
- 普通记录：将编号 $`n`$ 标记为已认证，并绑定其采用证明文件与日志的 SHA-256；
- `RETRACTED <n>`：撤回此前对 $`n`$ 的某条采用记录（仅在与原记录来源精确匹配时合法）。

**链根计算公式**（`scripts/verify_unified_results.py` 独立实现）：
```python
root = SHA256(b"checkpoint-v4-base\0" + unhex(base.sha256))
for seg in segments:
    root = SHA256(root + b"checkpoint-v4-segment\0" + unhex(seg.sha256) + uint64_be(seg.rows))
```
最终 `root` 必须等于主检查点的 `evidence_chain_sha256` 与 `evidence_index_sha256`。

---

## 5.3 核心文件 SHA-256 汇总

### 统一结果文件
| 文件 | SHA-256 |
| :--- | :--- |
| `data/good_n_1_to_12000000.txt` | `0e725974441ae0eeb6bbe11e04e23d5f80e09af2ac78b56834dd3870a8224cec` |
| `data/good_witnesses_1_to_12000000.tsv` | `3eb526c638755c3e3b74ebfbcd1814ea89045e24ce47bc07c977aa180a3c8f73` |
| `data/all_witnesses_1_to_12000000.tsv` | `75616ab4c4d7cda7b8e3a528044935d773b6c2e88b991833099cf4cdf297cdf7` |
| `data/noncube_good_n_1_to_12000000.txt` | `1566fe6afe46a2724ff556e03c4653103ced2244f44e89946af4da82659cdede` |
| `data/noncube_witnesses_1_to_12000000.tsv` | `131e7e35998b777cab591df9e33edcc0fe4f10324f90011cd18dca6ebec03931` |
| `data/cube_witnesses_1_to_12000000.tsv` | `5d3c39c56bacfe652f9d637502536044f71a190b4c37afb693e263a741b17404` |

### 证据链与验收报告
| 对象 | 值 / SHA-256 |
| :--- | :--- |
| 1—1000 万证据链根（12,878 段） | `3c798bf6d8991839c9e2afaf732b442fb26d385cde265114ee76b692b3acae7c` |
| 1000 万—1200 万证据链根（1,017 段） | `6d330383f23797683858f0b4d32a01592c1d21cced80b2b1a90b7dfe6d2730dd` |
| `work/global_evidence.json` | `92d8d4fe964bceac0af3409bb7fcf92cfae86dd65764179ff6ae37056d401bec` |
| `work/extension_12m_evidence.json` | `92336a6c1495f6b8c4873cf00b4a18269a43cd7f412de6c24929f19d031b4a8c` |
| 1—1000 万全量源复审 `source_audit_1_to_10000000.json` | `307bd742097451b8cdd96406b681fc735b18491513fb1d3a73f36eb02e40bf13` |
| 1—1000 万原始成功日志归档 `original_success_logs.tar.gz` | `15e014dd4de6de04578d019c87b487a8f295ca4bc93b9214e9eeab31193ee717` |
| 1—1000 万归档流式审计 `archive_audit.json` | `14c2ce1eac7054a676cf0cedd79fed28df61d5c14e22cbe609a370a5022de129` |
| 1000 万—1200 万全量验收 `final_acceptance_10000001_to_12000000.json` | `194a073924939d60c8b170ec4423674318c7fe3ce405dee03110b5c39cbbe9a3` |
| GPU v81 第 48 轮累计验收 `gpu_v81_acceptance_12m.json` | `a3bdee280b58e821ea628f0bf9327c8fabb8c9cee3e7febc57d816511d6e0d60` |
| 独立证据链重放核验 `independent_chain_verification_1_to_12000000.json` | `6cda35144907b59db009ad6d2789602cf491ee95c36e6673a71bdcd9e804c215` |
| 原始证书抽样复核 `raw_certificate_sample_audit.json` | `b5cc4b3714511204c0efed3eaa1cf551c3cefc5b0678676140edb3bf7595a0c5` |
| 关键编号现场重证 `showcase_fresh_reproof.json` | `06a4577e192acb0ee3f7d844f8b81067ead37741be6724e2298c073613ca82d2` |
| $`h=1`$ 与非平方 $`D=1`$ 分支审计（$`2\le n\le10^5`$） `branch_pruning_audit_h1_d1_100k.json` | `1ffd0e71558ba263a77ec2ee0b04fc69b89e4ec9759297d93490d4ba3c65f24d` |
| $`h=1`$ 与非平方 $`D=1`$ 分支全区间闭合证书（$`1\le n\le1.2\times10^7`$） `branch_pruning_full_audit_1_to_12000000.json` | `0b302590774c4b242a0bd5e3fa38b99b13868d4403cf67be23be03f977df7f42` |

---

## 5.4 怀疑者核验路线图

1. **1 秒钟——验证好数是否真的好**：
   读取 `data/all_witnesses_1_to_12000000.tsv`，用任意支持任意精度整数的语言检查 $`\sum_{i=k}^{k+n-1}i^3=y^3`$（或闭式恒等式）。
2. **10 秒钟——验证立方数分支没有遗漏**：
   运行 `make cube-check`，独立枚举 $`1\le m\le228`$，确认输出与 `data/cube_witnesses_1_to_12000000.tsv` 完全一致。
3. **15 秒钟——验证 1200 万个整数是否都有证据且未被篡改**：
   运行 `python3 scripts/verify_unified_results.py --workers 32`。该脚本不调用任何项目原收集器代码，独立重算约 3.8 GB 的基索引与全部 13,895 个追加段的 SHA-256，重放 12,083,590 条状态记录到位图，确认 $`1\dots12,000,000`$ 每一个位均为 1，且采纳的非立方解集恰好等于 `data/noncube_witnesses_1_to_12000000.tsv`。
4. **1 分钟——抽查任意编号对应的原始证明与日志是否真实存在**：
   运行 `python3 scripts/audit_certificates.py --n 11859210 11476977 --sample 100`，或直接指定你怀疑的任何 $`1\le n\le12,000,000`$。脚本会输出该编号在证据链中的来源路径，现场读取磁盘上的 `.txt` 与 `.log`，核对哈希与 `SEARCH_OK` 状态。
5. **5 秒钟——不相信旧日志？现场重新算一遍**：
   运行 `python3 scripts/reprove_showcase.py`，用项目内置求解器从零重新证明关键好数与困难坏数，观察求解器现场打印 `SOLUTION` 见证。
6. **数小时——最高强度全量复核**：
   运行 `python3 scripts/audit_certificates.py --full --workers 128`，对全部 1200 万份采用证明与日志逐文件重新读取、重新哈希并检查证明语义（1200 万扩展段实测约 15.9 分钟，全 1200 万约 1—1.5 小时）。
7. **数分钟——复核两条前置剪枝分支（$`h=1`$ 与非平方 $`D=1`$）的全区间独立补证**：
   在包含完整 `work/branch_audit_{D1,H1}/` 原始日志的归档中运行 `make branch-audit-check`（运行中可用 `make branch-audit-partial` 做只读进度核验）。脚本逐条交叉比对约 2,380 万个编号的认证清单与原始 GP 日志中的 `BRANCH_OK` 标记，确认零有效解、零未决、零遗漏后签发 `certificates/final/branch_pruning_full_audit_1_to_12000000.json`（轻量包不含数 GB 的原始 `work/` 日志，故该目标需在完整归档中执行）。

---

## 5.5 历史归档完整性注记

- **当前发布项目根目录 `SHA256SUMS`**：覆盖全部 24,300+ 个受管代码、文档、结果表与证书文件，`sha256sum -c SHA256SUMS` **100% 通过**；
- **两条主证据链（`work/global_evidence.json` 与 `work/extension_12m_evidence.json`）**：覆盖全部 1200 万个整数的采用证明与日志，`scripts/verify_unified_results.py` 重放 **100% 通过**；
- **百万试点原样归档（`archive/million_pilot/`）**：其内部全部数据、结果表与证书文件均保持历史原貌未作任何改动；仅 `docs/` 下的 Markdown 说明将公式编号宏、算子宏及行内比较符号替换为 GitHub 原生 MathML 兼容写法，不改变任何数学内容与哈希记录。其自带的旧版 `SHA256SUMS`（生成于 2026-11-13）共 68 项，复核结果为 **67 项一致、1 项存在时间戳漂移**：辅助文件 `certificates/legacy_audit.json`（用于审计**已被弃用的**早期局部筛法，结果为 `legacy_n=0, mismatches=[]`，并非任何好数或坏数的采用证明）在该校验表生成后曾被重新运行，当前实际 SHA-256 为 `3b03df979fb28fce199794f105dd1947403f97247807cf0ef7806a9f3d7e1dbc`（旧表记录为 `1e55f430…`）。百万范围内全部整数的正式采用证明均由根目录下的 `work/global_evidence.json` 证据链重新收录并完成全量源复审，不受该历史辅助文件影响。
