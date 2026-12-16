# 结果数据文件说明（`data/`）

## 1. 最终发布结果（覆盖 $`1\le n\le12,000,000`$，共 175 个好数）

以下 6 个文件是本项目的**最终权威结果表**，由 `scripts/build_unified_results.py` 生成并经 `scripts/verify_unified_results.py` 逐条算术与证据链交叉验证：

| 文件 | 范围 | 内容 | 记录数 |
| :--- | :--- | :--- | ---: |
| `good_n_1_to_12000000.txt` | $`1\dots12,000,000`$ | 全部好数（每行一个，升序） | 175 |
| `good_witnesses_1_to_12000000.tsv` | $`1\dots12,000,000`$ | 每个好数的一组首选见证 $`(n,k,y)`$ | 175 |
| `all_witnesses_1_to_12000000.tsv` | $`1\dots12,000,000`$ | 全部不同已知见证（含 $`n=20,99,153`$ 的多解） | 178 |
| `noncube_good_n_1_to_12000000.txt` | $`1\dots12,000,000`$ | 全部非立方好数 | 24 |
| `noncube_witnesses_1_to_12000000.tsv` | $`1\dots12,000,000`$ | 非立方好数的全部已知见证 | 27 |
| `cube_witnesses_1_to_12000000.tsv` | $`1\dots12,000,000`$ | 立方好数（含 $`n=1`$）的见证 | 151 |

## 2. 历史分阶段输入与审计依赖文件（保留备查，非重复结论）

以下文件是一千万阶段（$`1\le n\le10^7`$）的固化输入或辅助审计数据，保留它们是因为历史回归与全量验收脚本（如 `experiments/accept_extension_12m_final.py`、`scripts/regression.py`、`scripts/verify_results.py`）直接读取这些路径：

- `good_n.txt`、`good_witnesses.tsv`、`noncube_solutions.tsv`：一千万阶段的 166 个好数、首选见证与 26 组非立方见证（是上述 1200 万清单的严格子集）；
- `cube_solutions_100m.txt`：独立判别式枚举器在 $`2\le m\le464`$（覆盖 $`10^8`$）上的原始输出，是生成 `cube_witnesses_1_to_12000000.tsv` 的上游来源；
- `cube_solutions.txt`：一千万阶段 $`2\le m\le215`$ 的立方枚举输出；
- `gpu_r100_bounded.tsv`、`integral_million.tsv`：早期百万阶段的有界候选搜索与整点扫描辅助记录，仅用于历史对照，不作为坏数完备性证明。
