# 千万范围证据与验收格式

## 1. 结果文件

- `data/good_witnesses.tsv`：$`(n,k,y)`$ 三列，每个好数恰好一组代表见证；同一 $`n`$ 的多组解不重复计数；
- `data/good_n.txt`：好数编号列表，与代表见证表中的 $`n`$ 一一对应；
- `data/noncube_solutions.tsv`：非立方数的全部已找到解，不限于每个 $`n`$ 的一个代表；
- `data/cube_solutions.txt`：142 个立方数好数及其参数；
- `data/cube_solutions_100m.txt`：一亿范围储备的 308 个立方数好数分支，独立于当前一千万数据；
- `certificates/cube_100m_audit.json`：$`m\le464`$ 的 C++ 与 Python 独立穷举及原始见证复核结果；
- `certificates/certified_n.txt.gz`：恰好覆盖 $`1,\ldots,10^7`$ 的认证编号；
- `certificates/search_index.tsv.gz`：每个编号的证明类别、来源和状态；
- `certificates/source_hashes.tsv.gz`：原始证据文件的 SHA-256；
- `certificates/solver_change.json`：普通求解器切换边界、两版本哈希和一致性验证；
- `certificates/cube_descent_896001.json`：$`D=8,125,512`$ 的独立归一化下降审计，不冒充整编号证明；
- `certificates/cube_descent_896001_generic.json`：通用立方右端下降的 184 情形、局部条件、曲线秩及扭点还原审计；
- `certificates/descent_896001.json`：$`n=896001`$ 完整补证的源码、原始输出、状态、耗时和哈希索引；
- `certificates/descent_scheduler_change.json`：启用下降后备的恢复边界、认证集合、连续前缀、两个求解器及旧调度日志哈希；
- `certificates/descent_scheduler_initial_n.txt`：恢复时的完整认证编号集合，须与恢复报告的数量和哈希一致；
- `certificates/descent_hard_pilot.json`：四个困难编号的新旧完整日志、GP 时间、墙钟时间和原始哈希；
- `certificates/descent_v2_audit.json`：更大 $`\delta`$ 储备的 42 组奇数及偶数真实解、千项和全部已知解验证；
- `certificates/cube_descent_896001_v2.json`：包含偶数 $`g`$ 的 $`D=8`$ 全部 40 类独立审计；
- `certificates/descent_v2_parity_audit.json`：奇数 $`n`$ 排除偶数 $`g`$ 前后的完整性能对照及 42 组真实解验证；
- `certificates/descent_v2_even_pilot.json`：4 个偶数实例均完成但 v2 均慢于平衡路径的对照，以及 `adopt_even_fallback=false`；
- `certificates/descent_time_distribution.json`：生产下降后备的成功耗时分布、奇偶分类和保留 180 秒上限的依据；
- `certificates/descent_v2_large_delta_pilot.json`：大 $\delta$ 的混合性能结果、原始终端和只作为可选最后后备的说明；
- `certificates/descent_v2_last_1132057.json`：大 $\delta$ 最后后备完成整编号证明的原始输出、调度计数、收集结果和源码哈希；
- `certificates/incremental_collect_benchmark.json`：全量与检查点增量收集的耗时、解集一致性、冲突撤销和跨检查点新文件处理；
- `certificates/sharded_layout_audit.json`：分片目录下真实求解、收集、续跑、分组后备、归档语义和源码哈希审查；
- `certificates/descent_v2_limits.json`：候选对数和有效情形数超限时只回退、不认证的检查；
- `certificates/group_descent_999553.json`：强制分组超时后由下降后备完成单编号证明的状态、收集结果和哈希；
- `certificates/pilot_1m_compare.json`：百万附近 10000 项分组与原调度的逐项一致性、`after` 差异和任务监视器墙钟时间；
- `certificates/initial_solver_n.txt`：切换前的完整认证集合，用于区分初始版本负责的编号；
- `certificates/initial_scheduler.txt`：初始调度日志；
- `certificates/group_large_d989806.json`：大 $`d`$ 分组认证报告；
- `certificates/group_large_d989806.txt`：原始分组输出；
- `certificates/group_large_d989806_989806.txt`、`certificates/group_large_d989806_7918448.txt`：与分组原文逐字一致的逐编号证明；这些分组示例不表示整个区间已经完成；
- `work/group_manifest.tsv`：按 $`d`$ 和连续 $`m`$ 区间表示的分组清单；`work/group_manifest_verify.json`：独立展开后恰好覆盖每个编号一次的验证；`work/group_manifest_stats.json`：组数、共享组数和覆盖统计。`work/group_manifest_100m.tsv` 及对应统计、验证文件是一亿范围同类储备。清单本身不是坏数证明，仍需逐编号求解与归档；
- `certificates/recheck_n.txt`：由独立补证原始日志确定的补证编号集合；
- `certificates/original_success_logs.tar.gz`：原始证明日志及新补证日志；
- `certificates/legacy_ne_index.tsv.gz`：旧 NE 局部筛诊断集合；没有旧来源被采用时为空表。

`certified_n.txt.gz` 和 `search_index.tsv.gz` 都是派生结果，不能替代原始证明。`audit_archive.py` 会按来源类别复核原始成功语义和全部解。运行中的 `--incremental` 收集额外记录 `incremental_from_mtime_ns`，只用于跳过检查点前的未修改日志；若出现冲突会撤销相应认证，最终审计仍须全量重读。

## 2. 状态标记

- `SEARCH_OK n`：当前 $`n`$ 的全部必要分支已完成；
- `SEARCH_UNRESOLVED n`：存在失败或未处理分支，不能判坏；
- `FILTER_OK n`：筛选或计数诊断，不是完整证明；
- `PARTIAL_OK n`：只处理选定 $`D`$，不是完整证明；
- `THUE_ERROR`、`N_ERROR`：必须由后续完整证明或逐方程修复覆盖；
- `CHUNK_FINISHED`：当前单编号或分块范围结束；
- `NE_FINISHED`：旧版完成标记，但本身不足以证明范数代表完备性。

新搜索只接受具有对应 `CHUNK_FINISHED` 的完整 `SEARCH_OK`。旧 `legacy_ne` 不作为证明来源。当前严格入口还要求：每个待认证编号的 `SEARCH_OK` 恰好一行、对应范围的 `CHUNK_FINISHED` 恰好一行，不能有其他范围结束标记，也不能有未解决或异常标记。重复的完成行不能视为成功。

每条 `SOLUTION` 必须包含三个十进制整数 $`(n,k,y)`$，且满足 $`n,k,y>0`$；非整数、符号表达式、非正值或立方和不相等的行不能由调度器接受。收集器最终仍直接复算原始立方和。若存在与原始输出同名的 `.log`，还会检查标准错误：只允许 PARI 的资源上限警告，语法错误、未定义函数、类型错误或其他错误文本均使该证明无效，不能只凭标准输出里的完成标记收录。

由当前 `gp_command` 启动的 GP 进程读取 `build/gp_snapshots/<源码SHA-256>/<文件名>` 下的不可变内容快照，而不是直接流式读取可能正在编辑的 `src/*.gp`。快照先写临时文件再原子改名，并重新校验哈希。生产源码的候选修改、历史版本保存和认证集合切换仍需分别记录，不能用快照机制替代数学等价性验证。

## 3. 来源类别

- `strict_chunk`：具有合法结束范围的旧完整分块；
- `retry_full`：后续完整单编号求解；
- `retry_group`：同一 $`d`$ 分组原文中的独立编号段；收集器和归档器直接从该段认证，不要求额外的逐编号副本；
- `equation_recovery`：当前 $`n`$ 的所有出错 $`D`$ 都有独立 `EQUATION_OK`；
- `recheck_full`：历史证据不足、覆盖不一致或范数代表未认证后的新完整证明。

`original/` 表示原始工作日志，`extra/` 表示新补证日志。所有来源均有 SHA-256，归档审计逐文件复核。分组调度的原始报告合并保存在 `thue_groups/reports.jsonl`，避免每组一个额外报告文件；独立单组工具仍可生成单独 `group_report.json`。`run_search.py --shard-size N` 可额外使用一级分片目录存放日志，默认仍平铺；`retry_files` 对两种布局返回同一证据集合，归档保留相对路径。

`equation_recovery` 还要求当前 $`n`$ 具有 `SEARCH_UNRESOLVED`，证明其自身 $`D`$ 循环已经结束，且原始错误 $`D`$ 集合与修复集合完全一致。

## 4. 审计报告

- `result_audit.json`：见证算术和结果集合验收；
- `archive_audit.json`：原始档案哈希、成功语义和千万覆盖；
- `legacy_audit.json`：旧格式局部覆盖诊断；
- `pari_regression.json`：真实 GP 回归；
- `million_prefix_audit.json`：首个百万连续完整覆盖报告，包括恢复未决子集、缺失数和 $`989806`$ 的证明来源哈希；
- `prefix_1100000_audit.json`：前 110 万连续覆盖报告，逐一记录该后缀 8 份补充证明的来源、状态和哈希；
- `prefix_1150000_audit.json`：前 115 万连续覆盖报告及 $`1146993`$ 的独立 v2 完整证明、耗时和原始哈希；
- `prefix_1200000_audit.json`：前 120 万连续覆盖报告，记录 $`1195751`$ 的互素下降和普通长路径双证明、耗时、原始哈希及后续覆盖快照；
- `prefix_1358470_audit.json`：前 1,358,470 个连续认证的集合、数量和哈希；认证总数包含并发完成的后续编号，当时的首个未决项为 1358471，不把总数误读为连续覆盖；
- `prefix_1522584_audit.json`、`prefix_1522584_n.txt`：前 1,522,584 个连续认证的集合及 SHA-256，共 1,550,220 个完整认证，首个未决项为 1522585；仍只是连续里程碑，不是一千万全量结论；
- `prefix_1604496_audit.json`、`prefix_1604496_n.txt`：修复在线源码替换事件后的连续前缀 1,604,496、1,619,074 个完整认证和 SHA-256；首个未决项为 1604497，仍不是全量结论；
- `prefix_1625778_audit.json`、`prefix_1625778_n.txt`：第 14 条曲线部署前的连续前缀 1,625,778、1,673,645 个完整认证和 SHA-256；首个未决项为 1625779，仍不是全量结论；
- `prefix_1693793_audit.json`、`prefix_1693793_n.txt`：正确部署 $`K=8112`$ 并完成此前未决的 `1625779` 后的连续前缀 1,693,793、1,717,289 个完整认证和 SHA-256；首个未决项为 1693794，仍不是全量结论；
- `prefix_1750334_audit.json`、`prefix_1750334_n.txt`：$`h=1`$ 过滤及正式调度补证 `1716934` 后的连续前缀 1,750,334、1,768,542 个完整认证和 SHA-256；首个未决项为 1750335，仍不是全量结论；
- `h1_filter_change.json`、`h1_source_manifest.json`、`h1_scheduler_audit.json`：$`h=A/D=1`$ 的排除证明、九条路径源码和历史快照、目标证明及正式调度验收；普通超时只作后备，不能作为坏数证明；
- `prefix_1784592_n.txt`、`lut_filter_change.json`、`lut_source_manifest.json`：剩余表升级时的原始检查点和九路径源码链。后续全量复审发现其中含 184 个已隔离异常文件留下的陈旧认证，因此该快照只作历史来源，不直接作为当前覆盖证明；这 184 项已全部重证，修复后的连续前缀为 1,864,896；
- `parallel_collection_review.json`、`historical_quarantine_n.txt`：184 个旧缓存条目的逐项异常核验和并行全量对照。并行实现没有漏证，失效的是旧基线；该并行检查点不用于替换主收集结果；
- `lut_smoke_log.txt`、`lut_scheduler_audit.json`：查表版九路径完整回归、全部已知解、困难编号和真实调度验收；最终状态为 `PRODUCTION_SMOKE_PASSED`，普通超时原件仍不作坏数证明；
- `local_filter_experiments.json`、`experiment_*.txt`：`possibleunit` 查表、删除或提前模 9、缓存 $`q^3`$ 和循环外提取的独立实验，只用于评估必要筛和耗时；这些变体保持对照一致，但没有稳定端到端收益，均未进入当前生产版；
- `lut_mutable_incident.json`、`lut_mutable_quarantine.tar.gz`、`lut_mutable_audit.json`：旧调度器直接读取可变源码导致的 110 个冲突编号、254 份隔离原件和后续重证审计。本次 110 项及旧缓存 184 项均已取得新证明，`scripts/audit_lut_mutable.py --require-revalidated` 已确认全部 294 项在主证据集合中，`conflicts=[]`，恢复前缀为 1,864,896；`historical_quarantine.tar.gz` 保存另外 368 份旧异常原件，`historical_revalidation.tar.gz` 保存其新证明；
- `coprime_scheduler_change.json`：互素下降生产切换、增量恢复集合、分片布局、历史源码版本及完整回归索引；
- `cfix_quarantine.json`、`cfix_quarantine_n.txt`：旧下降实现的 $`c^3`$ 还原问题及含立方因子 $`n`$ 的有理 $`c`$ 问题所涉及的 1871 个隔离编号；隔离不是坏数结论；
- `cfix_revalidation.json`、`cfix_revalidation_sources.tsv`：全部隔离编号的普通/平衡重证及必要修正补证状态、逐编号路径和 SHA-256；缺项或未解决时不得标为 `CFIX_REVALIDATION_OK`；
- `reduced_solver_audit.json`：约化求解器的 12 组高耗时对照、真实解、全部好数、分派、百万级直接调度、分组接管和完整回归证据；
- `reduced_scheduler_change.json`：只对含立方因子编号启用约化路径的恢复集合、连续前缀、当前任务和源码哈希；
- `integral_scheduler_change.json`：四曲线整点表在线升级的认证集合、连续前缀、旧版和新版源码哈希、前 1000 项、全部已知解及关键编号验证；
- `integral_extended_change.json`：增加 $`K=4563,64827`$ 后的六曲线升级记录，包括 $`1392897`$ 从约 94.176 秒降至 17.455 秒、最终候选由 1 降为 0 的原始证明；
- `mordell_integral_tables.json`：18 条固定曲线的秩、挠阶、输入点、饱和指数、饱和基、完整整点集、原始 Sage 日志和 SHA-256；`mordell_integral_extended_audit.txt` 保存六曲线阶段的检查，`mordell_integral_batch3_audit.txt` 保存 12 曲线阶段的检查，`mordell_k363_audit.txt` 保存 13 曲线阶段的检查，`mordell_K1058065200_audit.txt` 保存 14 曲线阶段的检查，`mordell_K8112_audit.txt` 保存 15 曲线阶段的检查，`mordell_k529200_full_audit.txt` 保存前 16 条的检查，`mordell_K300_static_audit.txt` 和 `mordell_K300_full_audit.txt` 保存全部 17 条的检查；`mordell_k529200_integral.json`、`K529200_1942751.txt` 和 `K529200_1942751_report.json` 记录第 16 条曲线及整编号证明，`K300_class_check.json`、`mordell_K300_integral_sage.txt`、`mordell_K300_integral.json` 和 `inverted_2165249_K300.json` 记录第 17 条曲线的空整点集及整编号证明；`K300_change.json` 保存第 17 条曲线的前后源码、运行快照、版本链、完整回归及报告哈希；`K529200_change.json` 保存前后源码、GPU 版本、逐点证据和完整回归哈希；
- `K8112_change.json`、`K8112_1625779.txt`、`K8112_scheduler_audit.json`：第 15 条曲线的两个整点及正确回代，完成此前未决的 `1625779`，约 118.767 秒，最终候选为 0；
- `K8112_class_check.txt`：直接验证 $`B=4`$、$`K=8112`$ 和 `EXCLUDE_CLASS=1`；`K8112_rejected_curve_manifest.json`、`K8112_rejected_curve.tar.gz` 仅保存被隔离的错误代入，不作为证明；
- `K1058065200_change.json`、`K1058065200_1604751.txt`、`K1058065200_previous_1604751.txt`：第 14 条曲线的空整点集、两个共享类的排除和完整证明；GP 时间由约 712.845 秒降为 30.156 秒，最终候选由 3 降为 0；
- `K1058065200_scheduler_audit.json`、`K1058065200_scheduler_1604751.txt`：正式调度器的下降接管和完整收集；
- `bigK1604497_experiment.json`：按需大系数曲线 $`K=69509086821243`$ 的秩界、饱和基、空整点集和完整编号对照；约 1051.503 秒降为 27.929 秒，不进入生产固定表；
- `k363_change.json`、`k363_1541297.txt`、`k363_previous_1541297.txt`：新增 $`K=363`$ 的源码和认证集合边界、空整点表及前后两份完整证明；范数代表数由 88 降为 84、最终候选由 1 降为 0，GP 时间由约 304.513 秒降为 45.344 秒；
- `k363_scheduler_audit.json`、`k363_scheduler_1541297.txt`、`k363_scheduler_status.json`：正式调度器的下降接管、完整收集、唯一结束标记和原始证明；
- `integral_batch3_change.json`：第三批曲线、11 个完整样本、3 个超时样本及相应定向分支证明；`K=75,521667` 的已知空整点集与缺表必须区分，不能把超时或 `PARTIAL_OK` 当成整编号证明；
- `crtwide_scheduler_change.json`：自适应扩展 CRT 的切换边界、普通和重试两条前 1000 项回归、全部已知解、两个长期难点和真实调度接管证据；普通 `NUMSPLIT=16` 路径不变，重试先做 1 秒精确尝试，再进入 256 条件、素数上限 10000 的扩展 CRT；
- `CRT_WIDE_ENABLED`：表示重试进入扩展筛选，不能单独作为完成证明；`alarm` 超时或精度异常只触发后备，必须继续完成候选排除或精确求解。`crtwide_scheduler_1358471.txt`、`crtwide_scheduler_status.json`、`crtwide_scheduler_log.txt` 分别保存原始证明、重试计数和端到端收集结果；
- `MORDELL_INTEGRAL_TABLE`：表示某固定曲线使用了完整整点表，仍需逐点整除和原方程回代；它不是整编号完成标记；
- `INVERTED_THUE`、`INVERTED_DESCENT_OK`：反向 Thue 或一般负立方右端下降的分支记录；`INVERTED_FALLBACK` 表示该反向分支未获结论并回退普通路径。它们都不能替代整编号的 `SEARCH_OK`；
- `negative_scheduler_change.json`：当前负立方右端下降版本的切换边界、源码与参考副本哈希、前 1000 项、全部已知解、困难编号和完整回归日志；
- `live_source_incident.json`：在线源码替换事件的隔离范围、31 项重证和恢复前缀；`live_source_quarantine.tar.gz` 与 `live_source_quarantined_stderr_manifest.json` 保存 216 个编号的 432 个原始文件及哈希；
- `live_source_revalidation/`、`live_source_results.json`、`live_source_tainted_promoted.json`、`live_source_illegitimate_witness_revalidation.json`：四个非法见证编号的双版本重证、其余 27 个误收录编号的完整重证及采用路径；任何超时都只作未决记录；
- `integrity_smoke_log.txt`、`integrity_smoke_final_log.txt`：严格入口与分组错误日志检查的回归；最终事件自校验回归日志另行归档；
- `original_evidence_audit.json`：原始日志规范化统计；
- `review_audit.json`：全项目一致性、补证、时间和设备脱敏审查；
- `initial_cube_audit.json`：142 个立方数分支的 C++ 与 Python 交叉验证；
- `recheck_audit.json`：需要补证编号的完成情况；
- `release_check.txt`：完整发布验收和 SHA-256 输出；
- `timing.txt`：正式全量搜索的起止时间及分阶段墙钟时间。

## 5. 完成条件

只有同时满足以下条件才可写 `ALL_TEN_MILLION_CERTIFIED`：

1. `certified_n=10000000` 且连续前缀完整；
2. `unresolved_n=[]`、`bad_logs=[]`，没有未解决的冲突；
3. 每个编号都有合法成功来源，没有部分运行或错误状态；
4. 87 组百万见证、142 个立方数分支和所有新解均通过原始立方和复算；
5. 归档成员和哈希索引一致，来源类别无 `legacy_ne`；
6. 设备信息不包含具体型号或设备内存、显存容量。

在全部条件满足前，搜索进度和候选数量都不能作为最终完备结论。

## 6. 下降主路径与原生 GPU 批次证据

- `certificates/descent_main_gpu_change.json`：当前 CPU 下降主脚本、8 个 GPU 工作进程、旧普通求解器、检查点、批量性能、回归、GPU 恢复及新好数的总索引；记录源文件和 SHA-256，不表示千万范围已完成；
- `work/descent_first_pilot/report.json`：24 个重样本逐项原始/下降时间、成功状态、`base/strong` 一致性及解集合比较；993.122 与 762.870 是所选样本 CPU 秒合计，不是全区间墙钟时间；
- `work/thue_expand_1990001_d8.txt`、`work/descent_1990001_d8.txt`：同一重分支的普通 Thue 与有限下降对照。前者展开小于 1 毫秒、Thue 约 58.566 秒，后者完整排除 12 类、约 0.032 秒；`PARTIAL_OK` 仅用于定向分支，不是整编号证明；
- `work/descent_main_smoke_driver.log`、`work/index_only_smoke.log`：下降主调度的整编号成功和冲突免费检查点直接恢复语义；
- `work/gpu_batch_first1000/report.json`：长寿命原版、CPU 批量、GPU 批量的完整输出、解及时间对照，GPU 单项模筛较慢的否定性性能结论也保留；
- `work/descent_gpu_new_first1000.txt`、`work/descent_gpu_new_1990001.txt`：下降＋GPU 与原下降版的一致性检查；逐编号段落均须通过 `single_success`；
- `work/gpu_descent_smoke/gpu_batch_raw/reports_device1.jsonl`、`work/descent_original_9000002_9000003.txt`：九百万两项的批次报告、逐编号哈希和原下降版独立复算；
- `work/gpu_batch_sanitizer.txt`：原生批量接口在逐候选审计下的 CUDA memcheck，要求 `ERROR SUMMARY: 0 errors`；
- `scripts/run_gpu_batch_worker.py`：不可变 GP/CUDA 快照、逐编号原子发布、每份证书 SHA-256 及失败留待后备的运行器；`scripts/recover_gpu_batch.py` 只恢复已停止批次中具有完整结束标记的段落。GPU 批次和同核分组输出中的 `time=gettime()` 是进程累计 CPU 毫秒，不能直接解释成单编号耗时；单编号独立进程的时间可直接比较，组内或批内耗时必须使用运行器的墙钟记录及独立对照，不能按最后一行的累计值推断瓶颈；
- `work/gpu_batch_recovery.json`：旧批次恢复的 46 项逐编号来源和哈希，异常文件为 0；未终止尾部和异常日志不进入证明；
- `work/thue_retries/000199/1997568_fullcrt16.txt`、`certificates/witnesses_25_check.txt`：新好数 $`1997568`$ 的原始见证和全部 25 组非立方解独立复算；此时已知好数暂为 165，但最终清单仍须在全量完成后重新生成。

- `work/descent_main_live_stats.json`、`work/descent_parity_stats.json`：3361 个生产重复编号的同项对照及奇偶性分组，总 CPU 时间比约 1.0843369；这是动态快照，不替代最终全量统计；
- `certificates/even_descent_cap_experiment.json`：24/48 类偶数下降上限的原始输出摘要、哈希和 `EVEN_DESCENT_CAP_NOT_ADOPTED` 结论。24 类会截断有效 36 类，48 类无稳定收益，生产未采用。

- `scripts/audit_history.py` 的 `--workers`：只并行读取和解析原始日志，合并顺序与证明语义不变；`parallel_audit_history_equivalent` 回归比较单线程和多线程的认证集合、解、冲突、索引表及档案成员。完整重建仍须通过 `audit_archive.py`，不得用并行检查点代替原始证明。

- `certificates/modulus_elimination_pilot.json`：1944879 的 879 个基础候选、792 个已验证/待合并排除及 87 个幸存分支，另含 1966207 的 13/47 和 1990001 的 321/363 部分排除。状态为 `MODULUS_ELIMINATION_PARTIAL_NOT_A_CERTIFICATE`，均不是整编号证明，未改变生产判定；独立 Python 基数和预筛检查见 `work/python_base_1944879.txt`、`work/prefilter_1944879_verified.txt`。

- `certificates/k401241290919324012_experiment.json`：1966207 的秩一曲线仅有秩与挠群结论，默认 Sage 精度失败、512 位 300 秒超时、1 GB/2 GB Heegner 均为 `e_STACK`。没有饱和基或完整整点集，不能排除该类，未改变生产证明。

- `certificates/prefix_1944878_audit.json`、`prefix_1944878_n.txt`：较早增量检查点的连续前缀 1,944,878、完整认证 2,083,772 和 SHA-256；首个未决编号为 1944879，仍不是全量结论。
- `certificates/prefix_2104590_audit.json`、`prefix_2104590_n.txt`：较早检查点的连续前缀 2,104,590、完整认证 2,121,098 和 SHA-256；当时首个未决编号为 2104591，`conflicts=[]`，仍不是全量结论。
- `certificates/prefix_2139310_audit.json`、`prefix_2139310_n.txt`：较早检查点的连续前缀 2,139,310、完整认证 2,171,651 和 SHA-256；当时首个未决编号为 2139311，`conflicts=[]`，仍不是全量结论。
- `certificates/prefix_2179422_audit.json`、`prefix_2179422_n.txt`：较早检查点的连续前缀 2,179,422、完整认证 2,206,072 和 SHA-256；当时首个未决编号为 2179423，`conflicts=[]`，仍不是全量结论。
- `certificates/prefix_2193728_audit.json`、`prefix_2193728_n.txt`：较早检查点的连续前缀 2,193,728、完整认证 2,233,564 和 SHA-256；当时首个未决编号为 2193729，`conflicts=[]`，不是全量结论。该编号此后已补证。
- `certificates/prefix_2215486_audit.json`、`prefix_2215486_n.txt`：较早检查点的连续前缀 2,215,486、完整认证 2,249,662 和 SHA-256；当时首个未决编号为 2215487，此后已补证。
- `certificates/prefix_2221952_audit.json`、`prefix_2221952_n.txt`：较早检查点的连续前缀 2,221,952、完整认证 2,267,929；当时首个未决编号为 2221953，此后已补证。
- `certificates/prefix_2239102_audit.json`、`prefix_2239102_n.txt`：较早检查点的连续前缀 2,239,102、完整认证 2,298,033；当时首个未决编号为 2239103，此后已补证。
- `certificates/prefix_2279632_audit.json`、`prefix_2279632_n.txt`：较早检查点的连续前缀 2,279,632、完整认证 2,311,684；当时首个未决编号为 2279633，此后已由双路径补证。
- `certificates/prefix_2284672_audit.json`、`prefix_2284672_n.txt`：较早检查点的连续前缀 2,284,672、完整认证 2,327,841；当时首个未决编号为 2284673，此后已补证。
- `certificates/prefix_2297806_audit.json`、`prefix_2297806_n.txt`：较早检查点的连续前缀 2,297,806、完整认证 2,341,016；当时首个未决编号为 2297807，此后已由 $`K=243`$ 补证。
- `certificates/prefix_2335870_audit.json`、`prefix_2335870_n.txt`：较早检查点的连续前缀 2,335,870、完整认证 2,366,864；当时首个未决编号为 2335871，此后已补证。
- `certificates/prefix_2370190_audit.json`、`prefix_2370190_n.txt`：历史固化检查点的连续前缀 **2,370,190**、完整认证 **2,391,870** 和 SHA-256；对应 `work/checkpoint_after_2345809.json`，当时首个未决编号为 2370191，`conflicts=[]`，有 23 个非立方好数和 26 组解，不是全量结论。审计同时记录第 18 条源码与长期任务实际使用的旧快照哈希。
- `certificates/K121203_experiment.json`、`certificates/descent_2378031_K121203.json`：$`K=121203`$ 的秩 1、平凡挠群、饱和指数 1 和完整空整点集，排除了 `2378031` 的两个剩余类。整编号 `base=87,strong=62,ne=145,after=0`，GP 时间约 32.725 秒。`K121203_regression.json` 保留全部 23 个好数，`validate_k121203_experiment()` 已注册到最终审查，生产表保持 18 条。
- `certificates/K524846869083_incomplete.json`：大系数曲线只确认秩 1、挠群平凡，900 秒上限内没有饱和基或完整整点集，明确 `used_for_classification=false`；`2370191` 的分类使用约 377.383 秒的独立标准证明，见 `certificates/inverted_2370191.json`。`2372369` 和 `2374257` 也分别由标准路径以约 234.448 和 469.570 秒完成。
- `certificates/scaled_K27_rejected_manifest.json`、`scaled_K27_rejected.tar.gz`：错误缩放事件的隔离档案。实验误把 $`y^2=n x^3-27`$ 写成 $`y^2=x^3-27`，被 $`(49,291,1155)`$ 的缺失发现；19 项相关文件已隔离并核验哈希，不作为证明。`2343793` 和 `2345809` 已分别由标准第 18 条路径以约 262.932 和 321.185 秒重新证明，`repair_status=REPAIRED_WITH_INDEPENDENT_STANDARD_PROOFS`。`validate_scaled_K27_rejection()` 同时检查隔离、档案和两个有效证明。
- `certificates/K243_standard_comparison.json`、`K243_standard_timeout.txt`：2297807 的标准反向对照在 1800 秒超时，明确不作为证明；完整分类只采用 $`K=243`$ 的整编号证据。`validate_k243_experiment()` 同时复核完整实验、回归和超时边界。
- `certificates/inverted_2308879.json`、`work/thue_retries/000230/2308879_fullinverted.txt`：2308879 的完整反向 Thue 证明，`base=2047,strong=599,ne=269711,after=0,inverted=4`，没有解，GP 时间约 483.913 秒。
- `certificates/K243_experiment.json`、`certificates/descent_2297807_K243.json`：实验曲线 $`K=243`$ 的整编号证明。完整整点 $`(7,\pm10)`$ 的偏移都小于 27，严格排除 $`\delta=18`$ 的剩余类；整编号 `base=strong=119,ne=3156,after=0`，GP 时间约 55.531 秒。`K243_regression.json` 保留全部 23 个好数，`validate_k243_experiment()` 复核完整证据链；生产表保持 18 条。
- `certificates/K124848_experiment.json`、`certificates/descent_2279633_K124848.json`：上述缺口的双路径完整证明。实验曲线的完整整点为 $`(84,\pm684)`$，唯一正偏移 6 不被 $`A=41033394`$ 整除，故严格排除该类。实验路径约 68.927 秒，`after=0`；第 18 条反向路径约 997.191 秒，`after=1`，最后候选精确求解后没有原问题解。两者 `base=169,strong=122`，单例 GP 时间比约 14.47 倍，不能外推为全局加速比。`K124848_regression.json` 保留全部 23 个好数，`validate_k124848_experiment()` 已注册到最终审查；生产表保持 18 条。
- `certificates/inverted_2284673.json`：2284673 的后续完整反向证明，`base=286,strong=115,ne=15639,after=0,inverted=0`，没有解，GP 时间约 207.700 秒。
- `certificates/descent_2221953_K5292.json`、`certificates/K5292_experiment.json`：早期实验阶段的完整证明。$`K=5292`$ 的秩 1、挠群平凡、饱和指数 1，完整整点为 $`(21,\pm63)`$，两个 $`\delta=28`$ 类均因偏移非正而排除；整编号 `after=0`，GP 时间约 119.767 秒。`K5292_timeout_comparison.json` 和 `K5292_inverted_timeout.json` 记录未完成的反向对照，均不参与分类。
- `certificates/K5292_change.json`：第 18 条生产曲线的正式版本链。第 18 条还完成 `2239103`，GP 时间约 117.418 秒，`after=0`；18 条曲线的全量 Sage 检查、419 秒完整 PARI 回归及主路径全部 23 个好数检查通过。`K5292_gpu_2239103.json` 保存真实 GPU 批量证明，`GPU_BATCH_COMPLETE`，GP 时间约 123.446 秒、批次墙钟约 129.555 秒。`validate_k5292_change()` 和 `validate_k5292_experiment()` 分别复核生产链与历史实验链，长期运行快照未被替换。
- `certificates/inverted_2224559.json`、`work/thue_retries/000222/2224559_fullinverted.txt`：2224559 的完整反向 Thue 证明，`base=685,strong=195,ne=10173,after=0,inverted=0`，没有解，GP 时间约 207.671 秒。`2226737` 和 `2229499` 已由主搜索的长时普通路径完成，不能把较早收集时的未决列表当成当前状态。
- `certificates/witness_2249390.json`：新好数见证 $`S(2249390,2984768)=551564585^3`$。直接求和、闭式公式、原始成功标记及日志均通过；连同立方数分支和 $`n=1`$，当前已知好数暂为 166，最终仍以完整原始证据重新生成为准。
- `certificates/inverted_2215487.json`、`work/thue_retries/000221/2215487_fullinverted.txt`：2215487 的完整反向 Thue 证明，`base=457,strong=207,ne=10388,after=0,inverted=0`，没有解，GP 时间约 202.362 秒；这是上述快照之后的证明，不修改旧计数。
- `certificates/inverted_2256031.json`、`certificates/inverted_2256033.json`：两个检查点后补证的索引。正式证据位于 `work/thue_retries/000225/2256031_fullinverted.txt` 和 `work/thue_retries/000225/2256033_fullinverted.txt`，分别约 33.413 和 44.193 秒，均为 `after=0,inverted=1`，没有解。`2256034` 另由 `work/thue_retries/000225/2256034_fulldescent16.txt` 完整证明，约 20.407 秒，`after=0`。这些后续证明均不修改上述旧检查点的计数。

- `certificates/inverted_1944879.json`、`work/thue_retries/000194/1944879_fullinverted.txt`：1944879 的完整反向 Thue 证明，`after=0`、`inverted=2`、没有解，GP 时间约 253.331 秒。普通后备失败和模数消元的 87 个幸存分支不再影响该编号已闭合的结论。

- `certificates/inverted_1966207_8192.json`、`work/thue_retries/000196/1966207_fullinverted8192.txt`：1966207 的 8192 位完整反向 Thue 证明，`after=1` 的候选精确求解后没有原问题解，GP 时间约 199.918 秒。默认精度、4096 位和秩一曲线生成元未决不构成该编号的反例。

- `certificates/inverted_2000081.json`、`work/thue_retries/000200/2000081_fullinverted.txt`：2000081 的完整反向 Thue 证明，`after=0`、没有解，GP 时间约 180.087 秒。

- `certificates/inverted_2000209.json`、`work/thue_retries/000200/2000209_fullinverted.txt`：2000209 的完整反向 Thue 证明，`after=1` 的候选精确求解后没有原问题解，GP 时间约 406.538 秒。
- `certificates/inverted_2005441.json`、`work/thue_retries/000200/2005441_fullinverted.txt`：2005441 的完整反向 Thue 证明，`base=strong=29`、`after=1`，最终候选精确求解后没有原问题解，GP 时间约 188.216 秒。
- `experiments/jacobian_rank_pilot.py`、`certificates/jacobian_rank_pilot.json`：原三次曲线到 $`v^2=u^3-n^4(n^2-1)^3`$ 的双有理变换及 $`2\le n\le20`$ 秩界试验。只有 $`n=2`$ 的秩严格为 0 并由全部扭点回代排除；样本中其余编号秩均为正。公共有理点、分母整除限制、原始输出及复现哈希均已记录；正秩或秩界不定不判坏，普通整点表也不能单独处理有理分母，因此未改变生产路径。
- `certificates/prime_local_filter_pilot.json`：$`r\mid n,r\nmid D`$ 时提前要求 $`D`$ 为模 $`r`$ 立方剩余的隔离试验。前 1000 项、25 组已知非立方见证均保留；五个目标编号的 `strong` 候选减少量分别为 7、16、14、12、18，但范数及最终计数未变。收益较局部，未打断生产搜索。
- `certificates/primepower_redundant_experiment.json`：$`r^d\mid D,r\nmid n`$ 时要求 $`n`$ 为模 $`r^d`$ 立方剩余的冗余性证明和原始对照。由 $`D\mid n(n^2-1)`$ 可知该条件自动成立，前 1000 项及全部已知解除耗时外逐行相同，未部署。
- `src/thue_group_descent.gp`、`certificates/group_descent_pilot.json`：当前下降版的同核复用实验。8 个编号的对照约快 1.076 倍，16 个较重编号的对照没有收益；逐项输出、解集合、前 64 项调度、索引恢复和完整 PARI 回归均通过，但未据此切换生产。组内 `time` 为累计 CPU 毫秒，性能使用独立墙钟对照。
- `experiments/integral_curve_certificate_pre_precision.py`、`certificates/tool_version_repair.json`：较早大曲线证书所用工具的逐字历史副本。后续当前工具增加 `--precision` 后，旧证书改为指向该精确快照，历史 SHA-256 不变，新版工具也保留；没有修改任何秩、饱和基或整点集合。
- `certificates/inverted_2111807.json`、`work/thue_retries/000211/2111807_fullinverted.txt`：2111807 的完整无条件反向 Thue 证明，`base=50,strong=33,ne=50,after=1,inverted=0`，最后一个候选精确求解后没有原问题解，GP 时间约 198.190 秒；日志与源码哈希均已入库。
- `certificates/prestrong_sieve_pilot.json`：额外模筛的完整否定性性能对照。前 1000 项的 `strong` 候选由 13148 降为 11535，但 `ne` 和最终候选不变，总 GP 时间由 36.899 增至 53.819 秒；重编号原下降版约 275.126 秒，额外筛约 275.773 秒。全部已知解虽保留，仍不部署。
- `certificates/bnf_init_pilot.json`：单独 `bnfinit+bnfcertify` 与完整 `thueinit(...,1)` 的实测。较大样本分别约 1.682 和 1.379 秒，没有采用单独 bnf 路线；另记录 GPU 批次累计时间与单编号计时的区别及独立范数分支分析。
- `certificates/zkcache_pilot.json`：数域基元素模值缓存的完整对照。前 1000 项基本持平；同编号新基线约 734.890 秒，缓存约 719.338 秒，仅约 1.022 倍，且较早同编号运行约 510.237 秒，说明波动显著。输出除时间外一致，未部署。
- `experiments/gpu_crt_filter.cu`、`experiments/thue_crt_gpu_crt_prealloc.gp`、`certificates/gpu_crt_pilot.json`：GPU 单位指数 CRT 原型。每个排除都有 CPU 重算失败素数见证，保留候选仍走原 GP 筛选与无条件 Thue；前 1000 项、25 组已知见证和大分支全审计通过，无效设备回退保留真实解，独立内核 100006 条记录 memcheck 为零错误。前 1000 项约 35.937 对 69.021 秒，重编号约 734.890 对 822.776 秒，算术正确但整体更慢，未部署。
- `certificates/squarelut_pilot.json`：CRT 内层有限域平方剩余查表试验。前 1000 项由约 35.937 增至 37.631 秒，全部已知见证虽保留，但未采用；重任务 300 秒工具超时只保留为未完成性能记录，不作坏数证明或最终计时。
- `certificates/inverted_2139311.json`、`work/thue_retries/000213/2139311_fullinverted.txt`：2139311 的完整无条件反向 Thue 证明，`base=332,strong=217,ne=15036,after=0,inverted=0`，没有解，GP 时间约 212.305 秒。
- `certificates/inverted_2165249_K300.json`、`work/thue_retries/000216/2165249_fullinverted.txt`：2165249 的完整反向下降证明。`MORDELL_INTEGRAL_TABLE K=300 points=0` 排除 $`\delta=20`$ 的全部 6 类，最终 `after=0`，没有解，GP 时间约 85.107 秒；秩 1、挠群平凡、饱和指数 1 和完整空整点集另由 Sage 全量重算。
- `certificates/K397488_K3577392_class_check.json`、`certificates/descent_2179423_K397488_K3577392.json`、`certificates/K397488_K3577392_experiment.json`：2179423 的两条实验曲线及整编号证明。$`K=397488`$ 的两个整点和 $`K=3577392`$ 的 16 个整点均不能还原 $`\delta=91`$ 的有限类，最终 `after=0`，没有解，GP 时间约 207.246 秒。两条曲线为实验证据，不改变当前 17 条生产固定表或其不可变快照。
- `certificates/inverted_2238005.json`、`work/thue_retries/000223/2238005_fullinverted.txt`：2238005 的完整无条件反向 Thue 证明，`base=strong=90`、`after=0`，没有解，GP 时间约 20.492 秒。
- `certificates/inverted_2239201.json`、`work/thue_retries/000223/2239201_fullinverted.txt`：2239201 的完整无条件反向 Thue 证明，`base=212,strong=94,ne=4395,after=0,inverted=1`，没有解，GP 时间约 41.857 秒。
- `certificates/inverted_2240503.json`、`work/thue_retries/000224/2240503_fullinverted.txt`：2240503 的完整反向 Thue 证明，`base=strong=233`、`after=0`，GP 时间约 46.459 秒。
- `certificates/inverted_2242193.json`、`work/thue_retries/000224/2242193_fullinverted.txt`：2242193 的完整反向 Thue 证明，`base=173,strong=79,after=0`，GP 时间约 22.247 秒。
- `certificates/inverted_2243547.json`、`inverted_2243549.json`：相邻编号 2243547、2243549 的完整反向证明，分别约 14.353 和 24.566 秒，`after=0`，均没有解。
- `certificates/inverted_2193729.json`、`work/thue_retries/000219/2193729_fullinverted.txt`：2193729 的完整无条件反向 Thue 证明，`base=343,strong=154,ne=9028,after=0,inverted=2`，没有解，GP 时间约 183.832 秒。


## 7. 新增实验曲线与 250 万连续前缀

- `mordell_integral_tables.json` 当前包含 18 条生产固定曲线；`mordell_K5292_full_audit.txt` 保存全部 18 条的 Sage 检查，`K5292_change.json` 保存第 18 条的版本链。实验曲线不自动加入生产表，长期运行的 CPU/GPU 快照仍使用启动时的 16 条版本。
- `certificates/K1005723_experiment.json`、`descent_2396481_K1005723.json`、`mordell_K1005723_integral.json` 和 `K1005723_class_check.json`：共享曲线 $`K=1005723`$ 的秩 1、平凡挠群、饱和指数 1、完整整点 $`(579,\pm13896)`$ 和两个剩余类的逐点排除。整编号约 38.367 秒，`ne=639,after=0`；`inverted_2396481.json` 另保存约 273.069 秒的完整标准证明，`ne=641,after=1`，最后候选已精确求解。单例 GP 时间比约 7.117，不是全局加速比。`validate_k1005723_experiment()` 已注册到最终审查，生产表保持 18 条。
- `certificates/K243_2461103_experiment.json`、`descent_2461103_K243.json`、`K243_2461103_class_check.json`：已认证 $`K=243`$ 整点表在 `2461103` 的第二次复用。两个整点的偏移仍为 $`-37,-17`$，整编号约 81.488 秒，`base=strong=148,ne=8636,after=0`，没有解。`validate_k243_2461103_experiment()` 复核精确源码补丁、曲线和回代、完整整编号及全部 26 组解；生产表保持 18 条。
- `certificates/inverted_2500591.json`：`2500591` 的独立标准第 18 条完整证明，约 278.472 秒，`base=337,strong=153,ne=541,after=1`，没有原问题解。`2501745` 和 `2502911` 分别由主证据目录中的 `2501745_fullcrthp.txt` 和 `2502911_fullcrtlong32.txt` 完整证明，约 510.619 和 457.555 秒。重复补算的部分输出未进入证明目录。
- `certificates/prefix_2502910_audit.json`、`prefix_2502910_n.txt`：前一固化检查点，完整认证 **2,526,570**，连续前缀 **2,502,910**，当时首个未决项为 2502911，`conflicts=[]`，23 个非立方好数、26 组解，不是全量结论。前缀文件逐行恰为 $`1,\ldots,2502910`$，SHA-256 为 `3b1134a92c391506f8986509e3d5797ec75a94730ba4b4e0862ff555aafbbf74`。对应冻结检查点为 `work/checkpoint_after_2491553.json`，审计同时记录当前源码和长期运行旧快照哈希。
- `certificates/prefix_2412590_audit.json`、`prefix_2491552_audit.json`：另两个保留的历史检查点；当时计数不回写。当前已知好数暂为 166，最终仍须从完整原始证据重新生成，不能仅依赖早期静态表。

- `certificates/K751047365403_incomplete.json`：`2501745` 的两个下降类共用 $`K=751047365403`$，Sage 只确认了秩 1 和挠群平凡；600 秒工具上限内没有饱和基或完整整点集。PARI 的 effort 1、5 搜索均返回 `[1,1,0,[]]`，表示未找到生成元，不表示整点集为空。该实验 `used_for_classification=false`，编号分类使用约 510.619 秒的 `2501745_fullcrthp.txt` 完整证明。原始 Sage 输出、PARI 输出和分类证据分别记录哈希。

- `certificates/prefix_2519088_audit.json`、`prefix_2519088_n.txt`：前一固化检查点，完整认证 **2,539,098**，连续前缀 **2,519,088**，当时首个未决项为 2519089，`conflicts=[]`，23 个非立方好数、26 组解，不是全量结论。前缀文件逐行恰为 $`1,\ldots,2519088`$，SHA-256 为 `59b89d075f19babe0c40faf3d5223c0dcd9315b74bbb4a1e8994682e78b7745a`；对应 `work/checkpoint_after_2502911.json`。2519089、2519935、2524049 和 2526833 此后分别由完整长时或高精度路径证明，不回写此快照计数。
- `certificates/prefix_2529392_audit.json`、`prefix_2529392_n.txt`：前一固化检查点，完整认证 **2,555,174**，连续前缀 **2,529,392**，当时首个未决项为 2529393，`conflicts=[]`。前缀文件逐行恰为 $`1,\ldots,2529392`$，SHA-256 为 `5a599e05d0419b38cceaa7bc9c767ab2e8c3f00c323ec786846f60ca0e7735c2`；对应 `work/checkpoint_after_2519089.json`。边界编号此后由完整长时路径以约 1168.903 秒证明，快照计数不回写。
- `certificates/prefix_2578478_audit.json`、`prefix_2578478_n.txt`：前一固化检查点，完整认证 **2,611,717**，连续前缀 **2,578,478**，当时首个未决项为 2578479，`conflicts=[]`。前缀文件逐行恰为 $`1,\ldots,2578478`$，SHA-256 为 `5557c78496a86bf90f18c031dc67585ee10a214a199f4429c2e4bfb8ec6628fe`，对应 `work/checkpoint_after_2569713.json`。
- `certificates/prefix_2619832_audit.json`、`prefix_2619832_n.txt`：前一固化检查点，完整认证 **2,638,641**，连续前缀 **2,619,832**，当时首个未决项为 2619833，`conflicts=[]`。前缀文件逐行恰为 $`1,\ldots,2619832`$，SHA-256 为 `d4d58cf0d5b3b5452a485e5c4e60d239187201cbe47404dc46e8522390fd0281`，对应 `work/checkpoint_after_2599871.json`。
- `certificates/prefix_2622576_audit.json`、`prefix_2622576_n.txt`：前一固化检查点，完整认证 **2,661,140**，连续前缀 **2,622,576**，当时首个未决项为 2622577，`conflicts=[]`。前缀文件逐行恰为 $`1,\ldots,2622576`$，SHA-256 为 `24d70b13be65ab5a893dbdbdd7c69ca06a6707379f2aca0cd6c58a08ae01aef7`，对应 `work/checkpoint_after_2622353.json`。边界编号此后以约 1368.668 秒完成，索引为 `certificates/inverted_2622577.json`，不回写快照。
- `certificates/prefix_2634240_audit.json`、`prefix_2634240_n.txt`：前一固化检查点，完整认证 **2,673,653**，连续前缀 **2,634,240**，当时首个未决项为 2634241，`conflicts=[]`。前缀文件逐行恰为 $`1,\ldots,2634240`$，SHA-256 为 `d42f76f95bbfac751234d4d263408507a3177697a52c898b18bb6ad0bcb7e2a5`，对应 `work/checkpoint_after_2622577.json`。边界编号此后以约 734.683 秒完成，索引为 `certificates/inverted_2634241.json`，不回写快照。
- `certificates/prefix_2658250_audit.json`、`prefix_2658250_n.txt`：当前固化检查点，完整认证 **2,685,711**，连续前缀 **2,658,250**，当时首个未决项为 2658251，`conflicts=[]`。前缀文件逐行恰为 $`1,\ldots,2658250`$，SHA-256 为 `362d94f314e2184300308b49c2ffbd972a1c222ced4e768b150e82ab9b89725a`，对应 `work/checkpoint_after_2634241.json`。边界编号此后以约 186.949 秒完成，索引为 `certificates/inverted_2658251.json`，不回写快照。
- `certificates/inverted_2638271.json`：2638271 的独立反向完整证明，约 237.880 秒，`base=98,strong=68,ne=2988,after=0`，没有解；正式副本为 `work/thue_retries/000263/2638271_fullinverted.txt`。
- `certificates/inverted_2604993.json`、`inverted_2619833.json`：两项快照后补证。2604993 约 188.520 秒，`base=106,strong=45,ne=1251,after=0,inverted=2`；2619833 约 242.919 秒，`base=76,strong=42,ne=2056,after=0`，均无原问题解，后续结果不回写快照计数。
- `certificates/inverted_2578479.json`：上述边界编号的独立第 18 条反向完整证明，约 198.484 秒，`base=strong=141,ne=1504,after=0,inverted=2`，没有解。此前普通高精度及长时路径的错误输出均未用于分类，后续证明不回写快照计数。
- `certificates/K5483457027_experiment.json`、`descent_2550929_K5483457027.json`：第二条新认证的空整点曲线。$`K=5483457027`$ 具有秩 1、平凡挠群、饱和指数 1 和完整空整点集，严格排除 `2550929` 的剩余类。整编号约 27.049 秒，`base=345,strong=101,ne=348,after=0`，没有解；该编号此前未决，不使用不存在的基线加速比。`K5483457027_regression.json` 保留全部已知解，`validate_k5483457027_experiment()` 已注册，生产表保持 18 条。
- `certificates/inverted_2530991.json`：`2530991` 的普通高精度及长时路径分别以栈错误、类型错误结束，均不作证明；独立第 18 条反向路径以约 295.694 秒完成，`base=685,strong=451,ne=15067,after=0`，没有解。

- `certificates/K59862267_experiment.json`、`descent_2526833_K59862267.json`、`mordell_K59862267_integral.json`、`K59862267_class_check.json`：$`K=59862267`$ 的秩 1、平凡挠群、饱和指数 1 和完整空整点集，严格排除 `2526833` 的剩余类。实验完整路径约 50.548 秒，`ne=865,after=0`；原高精度完整路径约 379.829 秒，`ne=867,after=1`，单例 GP 时间比约 7.514。`K59862267_regression.json` 保留前 1000 项和全部 23 个非立方好数、26 组解；`validate_k59862267_experiment()` 已注册，生产固定表仍为 18 条。

- `certificates/K243_2544209_experiment.json`、`descent_2544209_K243.json`、`K243_2544209_class_check.json`：$`K=243`$ 第三次复用。多段下降日志中正确选取 $`\delta=18`$ 的剩余类 $`(1,2544209,1,1)`$，两个整点的偏移仍为 $`-37,-17`。整编号约 40.833 秒，`base=strong=76,ne=1889,after=0`，没有解；这是新完成编号，不虚构基线加速比。`validate_k243_2544209_experiment()` 已注册，复核原完整回归和新证明链，生产表保持 18 条。

- `certificates/K3984495408_experiment.json`、`descent_2548043_K3984495408.json`：PARI effort 5 提供有理种子点，Sage 确认秩 1、平凡挠群、饱和指数 1 和完整空整点集，严格排除 `2548043` 的 $`\delta=3`$ 剩余类。整编号约 18.697 秒，`base=36,strong=15,ne=240,after=0`，没有解；此前未决，现已新认证。`K3984495408_regression.json` 保留全部已知解，`validate_k3984495408_experiment()` 已注册，生产表保持 18 条。
- `certificates/K293907_experiment.json`、`descent_2551889_K293907.json`：$`K=293907`$ 的精确秩为 2，两个生成元的饱和指数为 1，完整整点集为空，严格排除 `2551889` 的剩余类。整编号约 39.064 秒，`base=2048,strong=400,ne=5298,after=0`，没有解；此前未决，现已新认证。`K293907_regression.json` 保留全部已知解，`validate_k293907_experiment()` 已注册，生产表保持 18 条。
- `certificates/inverted_2545089.json`：2545089 的标准反向完整证明，约 218.346 秒，`base=457,strong=208,ne=22941,after=0,inverted=2`，没有解。`mordell_K2028_integral.json` 和 `mordell_K3072_integral.json` 只记录额外完整曲线计算；对应编号的原下降日志已完整，未把这些曲线计作新证明或性能收益。

- `certificates/K41381388_experiment.json`、`descent_2573183_K41381388.json`：完整空整点集排除 `2573183` 的 $`\delta=4`$ 剩余类，整编号约 39.158 秒，`base=215,strong=117,ne=309,after=0`，没有解；此前未决，现已新认证。`validate_k41381388_experiment()` 已注册，生产表保持 18 条。
- `certificates/K109191267_experiment.json`、`descent_2568047_K109191267.json`：空整点曲线带来的双完整路径对照。实验约 60.553 秒，`ne=510,after=0`；原平衡路径约 236.646 秒，`ne=512,after=1`，单例 GP 时间比约 3.908。目标与回归合计任务约 123.560 秒，不能当作目标单独墙钟。`validate_k109191267_experiment()` 已注册，不重复计作新认证。
- `certificates/K8993016003_experiment.json`、`descent_2573297_K8993016003.json`：第一条秩二曲线有完整空整点集，排除一个类；第二条 $`K=80937144027`$ 未找到生成元，明确不用于排除。整编号约 209.623 秒，`base=425,strong=192,ne=1715,after=1`，最后候选已由精确 Thue 求解，没有解。此前未决，现已新认证。`validate_k8993016003_experiment()` 已注册，生产表保持 18 条。
- `certificates/inverted_2569713.json`：2569713 的完整反向证明，约 200.638 秒，`base=167,strong=66,ne=4317,after=0,inverted=2`，没有解。
- `certificates/K41381388_previous_unresolved.txt`、`K109191267_previous_unresolved.txt`、`K8993016003_previous_unresolved.txt`：原始未决来源的固化副本及 SHA-256，避免后续主搜索覆盖来源。`validate_empty_curve_experiment()` 重算参数，并区分完全空表排除和精确 Thue 完成的混合路径。

- `certificates/experimental_union_regression.json`：11 条实验整点表的合并回归，包含 3 条两点表和 8 条空表。每条原始曲线证书、秩、整点数量及 SHA-256 均逐项绑定；精确补丁、前 1000 项和全部 23 个非立方好数、26 组解通过。合并求解器共有 29 条表项，但生产固定表仍为 18 条，运行快照不变。`validate_experimental_union()` 已注册，回归本身不是整编号证明或全局加速承诺。
- `certificates/inverted_2595377.json`：2595377 的独立反向完整证明，约 188.689 秒，`base=103,strong=87,ne=1109,after=0`，没有解。此前普通路径的栈错误未用于分类。

- `certificates/inverted_2599871.json`：2599871 的独立反向完整证明，约 213.244 秒，`base=452,strong=301,ne=13106,after=0`，没有解。正式证据为 `work/thue_retries/000259/2599871_fullinverted.txt`，已核对唯一成功、唯一结束标记和干净日志。

- `certificates/inverted_2622353.json`：2622353 的独立反向完整证明，约 175.861 秒，`base=347,strong=250,ne=1998,after=0`，没有解。普通高精度和长时路径在 $`D=8`$ 的错误未用于分类；正式副本为 `work/thue_retries/000262/2622353_fullinverted.txt`。

- `certificates/K185703573265083_incomplete.json`：`2622577` 的剩余类有 $`B=7867731,C=3,K=185703573265083`$。PARI 只确认秩 1，默认与 effort 5 均无生成元，256 位 Heegner 尝试以 `e_STACK` 结束；没有饱和基或完整整点集。空候选列表不表示空整点集，`used_for_classification=false`，该编号只能由完整 Thue 或其他完整路径判定。

- `certificates/inverted_2622577.json`：`2622577` 的完整默认反向证明，GP 时间约 1368.668 秒，`base=30,strong=16,ne=151,after=2`，两个最终候选已精确求解且没有原问题解，因此该编号为坏数。`K185703573265083_incomplete.json` 仍只表示曲线实验未完成，未用于分类。512 位重复计算在默认证明验收后停止，部分输出不作为证明。

- `certificates/inverted_2630207.json`：2630207 的独立反向完整证明，约 199.933 秒，`base=229,strong=153,ne=6687,after=0`，没有解。此前 $`D=8`$ 的错误未用于分类，正式证据为 `work/thue_retries/000263/2630207_fullinverted.txt`。

- `certificates/inverted_2633217.json`：2633217 的独立反向完整证明，约 200.352 秒，`base=102,strong=51,ne=2907,after=0,inverted=2`，没有解；正式副本为 `work/thue_retries/000263/2633217_fullinverted.txt`。

- `certificates/inverted_2634241.json`：2634241 的独立反向完整证明，约 734.683 秒，`base=347,strong=90,ne=1663,after=1`，最后候选已精确求解且没有原问题解，因此为坏数。正式副本为 `work/thue_retries/000263/2634241_fullinverted.txt`。

- `certificates/inverted_2655439.json`：2655439 的独立反向完整证明，约 408.689 秒，`base=127,strong=49,ne=103,after=1`，最后候选已精确求解且没有原问题解，因此为坏数。正式副本为 `work/thue_retries/000265/2655439_fullinverted.txt`。
- `certificates/K84700930707468_incomplete.json`：`2656767` 共享曲线虽有整点 $`(885589,833339249)`$，但 PARI 与 Sage 的秩界均为 1 到 3，没有完整饱和基或整点集，明确不用于分类。一个已知整点不构成空整点集证明。

- `certificates/inverted_2656767.json`：2656767 的独立反向完整证明，约 528.632 秒，`base=36,strong=16,ne=214,after=1`，最后候选已精确求解且没有原问题解，因此为坏数。`K84700930707468_incomplete.json` 的秩不定曲线未用于分类；正式证明为 `work/thue_retries/000265/2656767_fullinverted.txt`。

- `certificates/inverted_2658251.json`：2658251 的独立反向完整证明，约 186.949 秒，`base=913,strong=264,ne=12628,after=0`，没有解。正式副本为 `work/thue_retries/000265/2658251_fullinverted.txt`。

- `certificates/longcrt_2646353.json`：主搜索 `fullcrtlong32` 对 `2646353` 的完整证明，GP 时间约 1643.172 秒，`base=strong=43,ne=242,after=1`，最后候选已精确求解且没有原问题解，因此为坏数。默认反向路径在 1800 秒超时，512 位反向及单位均衡路径在已有证明后停止；这些部分输出均不参与分类。

- `certificates/descent_2663039_inverted.json`、`certificates/descent_2683201_inverted.json`：两个后续独立完整证明。前者约 282.709 秒，`after=0`；后者约 461.673 秒，`after=1`，最后候选已精确求解。两者均没有原问题解，索引绑定源码、成功标记、日志和 SHA-256。
- `certificates/K17328_K1083_experiment.json`：`2675009` 的双曲线联合证明总索引。$`K=17328`$ 对应 $`\delta=19`$，秩 1；$`K=1083`$ 对应 $`\delta=38`$，秩 2。两条曲线的挠群均平凡，饱和指数均为 1，完整整点集分别为 $`(28,\pm68)`$ 和 $`(19,\pm76)`$。`classes` 数组分别绑定类参数、曲线证书和逐点回代哈希，不能交换奇偶公式或把前一类结果套给后一类。
- `certificates/K17328_K1083_regression.json`：绑定精确双曲线路径的前 1000 项与全部 23 个非立方好数、26 组解的完整回归。
- `certificates/descent_2675009_K17328_K1083.json`：最终整编号索引，约 139.312 秒，`base=567,strong=227,ne=21244,after=0`，没有解。`class_certificates`、`curve_certificates` 和 `regression` 均绑定哈希；正式原始输出为 `work/thue_retries/000267/2675009_fullK17328K1083.txt`。`single_curve_attempt` 记录 900 秒未完成的对照，只用于说明为何需要第二条曲线，不用于分类或加速比。`validate_k17328_k1083_experiment()` 复核整条证据链，生产固定表保持 18 条。
- `certificates/experimental_union2_regression.json`：13 条实验整点表的合并回归，新增 `K17328` 与 `K1083`，完整曲线证书、秩和整点数量均绑定哈希。前 1000 项与全部 26 组解保留，`validate_experimental_union2()` 复核旧合并版和新增精确补丁。生产固定表仍为 18 条；回归不替代任何整编号证明。
- `certificates/prefix_2694638_audit.json`、`certificates/prefix_2694638_n.txt`：固化连续前缀 **2,694,638**、完整认证 **2,716,790**，当时首个未决编号 2694639，`conflicts=[]`。前缀文件 SHA-256 为 `7e3000fb47b710bb0e296275c072c0fcac891a773cfa34793a7c69550d48df40`，对应 `work/checkpoint_after_2675009.json`。`scripts/freeze_prefix.py` 统一复核认证集合、见证、源码哈希并原子写入。
- `certificates/even_delta_family.json`、`even_delta_family_regression.json`：30 条通用偶数 $`\delta`$ 最小类整点表的完整曲线证据和回归，23 条空集、7 条非空有限集。每条记录包含 $`t,\delta,K`$、秩、完整整点集、正偏移界、证书和原始输出哈希；实验表总数为 43，生产固定表仍为 18 条。`validate_even_delta_family()` 复核通用排除条件和完整证据链。
- `certificates/descent_2694639_even_delta_family.json`：2694639 的整编号证明，约 407.658 秒，`base=127,strong=34,ne=257,after=1`，没有解。两个剩余类属于大系数曲线，`family_used_for_class_exclusion=false`；最后候选由精确 Thue 完成，不能把通用表回归当作本编号的曲线排除证明。
- `certificates/even_delta_overwrite_repair.json`：6 份早期原始输出被重算后的修复记录。原始字节从独立工作副本恢复，旧哈希未修改；扫描器已加入生产/实验曲线排除与禁止覆盖保护。`scripts/regression.py` 还记录并行增量与串行增量的等价性检查。
- `certificates/prefix_2712766_audit.json`、`certificates/prefix_2712766_n.txt`：固化连续前缀 **2,712,766**、完整认证 **2,747,081**，当时首个未决编号 2712767，`conflicts=[]`。前缀 SHA-256 为 `86681fcf76e4cd9abf586dbabd1e5c01edc2835fdb19b59b6a2d22f6db76b39f`，对应 `work/checkpoint_after_2694639_parallel.json`，该次收集约 781 秒。
- `work/even_delta_targets_50000.json`：从稳定旧快照中选择曲线族目标的诊断记录，只用于调度，不是分类证明。`experiments/select_even_delta_targets.py` 对全部剩余类执行参数和逐点回代检查，后续仍要求整编号成功。
- `certificates/K2028_2703233_experiment.json`、`certificates/K11907_2730833_experiment.json`：两组双路径对照的总索引。`class_certificate` 绑定逐点排除，`target_certificate` 绑定新完整证明，`baseline` 绑定独立旧完整证明及计数。`newly_certified=false`，生产固定表不变。
- `certificates/family_2703233_class_check.json`：$`\delta=4`$ 的剩余类由 $`K=2028`$ 的两个整点排除，两个偏移均为负。
- `certificates/family_2730833_class_check.json`：$`\delta=18`$ 的两类分别由 $`K=11907`$ 的坐标整除条件和 $`K=243`$ 的负偏移排除。
- `certificates/descent_2703233_family.json`、`certificates/descent_2730833_family.json`：最终整编号索引。`2703233` 为 596.713 对 63.512 秒，约 9.3952796 倍；`2730833` 为 236.215 对 48.782 秒，约 4.8422574 倍。两路径解集合均为空，`after` 分别由 1、3 降为 0。`validate_family_dual()` 重算类参数、曲线点、计数、日志和时间比，不重复增加认证数。
- `certificates/inverted_2712767_family.json`：2712767 的新完整证明，约 184.886 秒，`base=235,strong=156,ne=3472,after=0`，没有解。正式副本为 `work/thue_retries/000271/2712767_fullFamily.txt`，`newly_certified=true`，不回写前一快照计数。
- `scripts/collect_results.py` 的并行 `retry_files()` 与单次 `all_retries` 清单：保持原排序文件集合，避免增量路径重复枚举，缺失来源回退也传递 worker 数。`parallel_retry_file_enumeration`、并行/串行增量语义及真实缺失来源回退均纳入完整回归，不减少证明检查。
- `certificates/inverted_2715329_family.json`：2715329 的新完整证明，约 187.077 秒，`base=307,strong=195,ne=4611,after=0`，没有解。正式副本为 `work/thue_retries/000271/2715329_fullFamily.txt`，`newly_certified=true`，不回写前一快照。后续目录扫描改用 `os.scandir` 生成同序文件名，缺失来源回退复用 `all_retries`，完整回归继续验证与原始实现的语义一致性。
- `certificates/inverted_2720999_family.json`：2720999 的新完整证明，约 208.415 秒，`after=0`，没有解；正式副本为 `work/thue_retries/000272/2720999_fullFamily.txt`。`os.scandir` 实测约 19.669 秒枚举 2,824,126 个文件，路径复用避免缺失来源回退再次枚举；这些优化仍需完整收集与原始证据审计。
- `certificates/prefix_2734606_audit.json`、`work/checkpoint_recovered_2734606.json`：旧任务汇总写出后恢复的快照，完整认证 **2,769,392**、连续前缀 **2,734,606**，`conflicts=[]`。前缀 SHA-256 为 `e02a850d3d28ee1d7b3fc5da8aec05fef92c329ec266106c3c12587142bb5f19`。独立检查认证集合、见证、未决首项和索引完整性，不为恢复步骤记录虚构耗时。
- `certificates/inverted_2734607_family.json`：2734607 的新完整证明，约 244.645 秒，`base=108,strong=91,ne=290,after=0`，没有解。正式副本为 `work/thue_retries/000273/2734607_fullFamily.txt`。
- `scripts/collect_results.py` 的 `modified_retry_paths()`：有界批次并行读取时间戳，保持原顺序和“新文件必读、修改过的旧来源重读”语义。回归同时覆盖这两类文件，避免只筛新名称而漏掉修改过的证明来源。
- `certificates/inverted_2737937_family.json`：2737937 的新完整证明，约 214.205 秒，`base=343,strong=230,ne=14751,after=0`，没有解。正式副本为 `work/thue_retries/000273/2737937_fullFamily.txt`，不回写恢复快照计数。
- `parallel_mtime_filter`：串行与并行时间戳过滤的等价性检查，覆盖新文件、修改旧来源和路径顺序。最新完整 PARI 回归约 417.011 秒通过；真实收集确认使用 64 个工作线程，证明验收条件不变。
- `certificates/inverted_2739281_family.json`：2739281 的新完整证明，约 189.574 秒，`base=698,strong=472,ne=7703,after=0`，没有解。正式副本为 `work/thue_retries/000273/2739281_fullFamily.txt`，不回写恢复快照计数。
- `certificates/prefix_2737936_audit.json`、`certificates/prefix_2737936_n.txt`：固化连续前缀 **2,737,936**、完整认证 **2,779,788**，当时首个未决编号 2737937，`conflicts=[]`。前缀 SHA-256 为 `b59c046c28748ec3881b021da8c9cebf73da4ba8058763391d43838d5d102400`，对应 `work/checkpoint_after_2734606_parallel_mtime.json`，该次收集约 1333 秒。
- `certificates/inverted_2748719_family.json`：2748719 的新完整证明，约 204.536 秒，`base=185,strong=122,ne=985,after=0`，没有解。正式副本为 `work/thue_retries/000274/2748719_fullFamily.txt`，不回写上述快照计数。
- `certificates/prefix_2755760_audit.json`、`certificates/prefix_2755760_n.txt`：固化连续前缀 **2,755,760**、完整认证 **2,799,348**，当时首个未决编号 2755761，`conflicts=[]`。前缀 SHA-256 为 `2c5241b57cf47c749281d11435604bd69f791cdd0d263ce03b066c438f3fd798`，对应 `work/checkpoint_after_2751278_parallel_mtime.json`，该次收集约 453 秒。
- `certificates/even_delta_extended_family.json`、`even_delta_extended_regression.json`：16 条扩展通用曲线表及其完整回归，15 条空整点集、1 条非空有限集。`curves` 逐项记录 $`t,\delta,K`$、秩、整点集、偏移界、证书和原始哈希。实验表合计 59 条，生产表保持 18 条；`validate_even_delta_extended()` 已注册。
- `work/even_delta_extended_integral_scan.json`：扩展扫描报告，17 条完成、1 条未完成，`reused_certificates=17` 区分复用与新计算。`K=31827` 的秩界为 0–2，没有完整整点集证明，未用于排除；`K=34992` 不满足通用界限，未纳入通用表。
- `work/even_delta_extended_targets_500000.json`：50 万个最新缺口的目标诊断，完全匹配和部分匹配均为 0，故当前没有实测加速。此记录只用于调度，不是分类结论。
- `certificates/inverted_2751279_family.json`：2751279 的新完整证明，约 74.131 秒，`base=81,strong=59,ne=240,after=0`，没有解。正式副本为 `work/thue_retries/000275/2751279_fullFamily.txt`，不回写历史快照。
- `certificates/inverted_2755761_extended_family.json`：2755761 的新完整证明，约 198.221 秒，`base=59,strong=18,ne=666,after=0`，没有解。正式副本为 `work/thue_retries/000275/2755761_fullExtendedFamily.txt`。`new_16_tables_used_for_class_exclusion=false`，该编号由完整后备完成，不将合并求解器等同于新曲线加速。
- `certificates/inverted_2766287_extended_family.json`：2766287 的新完整证明，约 190.946 秒，`base=29,strong=15,ne=207,after=0`，没有解。正式副本为 `work/thue_retries/000276/2766287_fullExtendedFamily.txt`，不回写前一检查点计数。
- `certificates/prefix_2766286_audit.json`、`certificates/prefix_2766286_n.txt`：固化连续前缀 **2,766,286**、完整认证 **2,810,638**，当时首个未决编号 2766287，`conflicts=[]`。前缀 SHA-256 为 `c064a569850c4dda0a249d7219f20eb50d7eeabf24e59c74a4cd2de0a098ffdd`，对应 `work/checkpoint_after_2755760_parallel_mtime.json`，该次收集约 455 秒。
- `certificates/inverted_2767871_extended_family.json`：2767871 的新完整证明，约 206.132 秒，`base=455,strong=343,ne=4634,after=0`，没有解。正式副本为 `work/thue_retries/000276/2767871_fullExtendedFamily.txt`，不回写前一检查点计数。
- `certificates/prefix_2770768_audit.json`、`certificates/prefix_2770768_n.txt`：固化连续前缀 **2,770,768**、完整认证 **2,816,823**，当时首个未决编号 2770769，`conflicts=[]`。前缀 SHA-256 为 `b0eb66c44b20f58d7fd2fa7011a79040d3a75a4dcf7b4993bafdd09575de5ba0`，对应 `work/checkpoint_after_2766286_parallel_mtime.json`，该次收集约 557 秒。
- `certificates/inverted_2770769_extended_family.json`：2770769 的新完整证明，约 273.681 秒，`base=683,strong=300,ne=12380,after=0`，没有解。正式副本为 `work/thue_retries/000277/2770769_fullExtendedFamily.txt`，不回写上述快照。
- `certificates/inverted_2786321_extended_family.json`：2786321 的新完整证明，约 213.888 秒，`base=683,strong=460,ne=15358,after=0`，没有解。正式副本为 `work/thue_retries/000278/2786321_fullExtendedFamily.txt`，不回写前一快照。
- `work/descent_constant_histogram.json`：50 万个旧缺口中 5049 个曲线常数的分布诊断，不是分类证明。缺失高频项包括 $`K=798768,665523,415152,286443`$。`work/targeted_K_rank_scan.txt` 只证明 PARI 给出正秩生成元，不替代饱和基和完整整点集。
- `work/K31827_precision256_sage.txt`：256 位精度下秩界仍为 0–2，未得到完整 Mordell–Weil 基，未用于排除。

- `certificates/targeted_family.json`、`targeted_family_regression.json`：11 条按缺口频率选择的完整曲线表，3 条空集、8 条非空有限集；与旧表合计 70 条实验表、88 条表项。秩、饱和基、完整整点集、原始 Sage 输出、求解器和回归均绑定 SHA-256，前 1000 项及全部 26 组已知非立方解保留。`K3577392` 既有原始输出缺独立 `.log` 是唯一允许的例外，新计算必须有空日志。
- `experiments/certify_targeted_n.py`：首批读取 43 条旧曲线与 11 条新曲线，共 54 条不同 $`K`$；加入第二版 9 条后为 63 条，加入第三版 `K49923` 后当前为 64 条。`family_<n>_class_check.json` 逐类记录 `EXCLUDE_CLASS`，逐点记录整除、正性、立方还原及原方程检查；缺表和幸存者不被排除。`--baseline` 可省略，只有没有其他完整证明时才是 `newly_certified=true`、`gp_time_ratio=null`；有基线或已有完整证明时不重复增加认证数。回归文件按曲线表的文件名绑定，例如 `targeted_family_v2.json` 对应 `targeted_family_v2_regression.json`。
- `certificates/K665523_2819249_experiment.json`、`K798768_2821015_experiment.json`、`K1939248_2823715_experiment.json`：三组真实双路径索引，分别绑定原证明、新完整证明、曲线证书和逐点回代。时间比约 1.8077741、7.7540370、9.2304152，均 `newly_certified=false`。
- `certificates/K286443_2830337_experiment.json`：仅一个剩余类由空整点集排除，`whole_integer_certificate=false`。$`K=31827`$ 秩界 0–2，精确后备超时仍保留，因此没有 `descent_2830337_family.json`，定向曲线结果本身不进入完成集合；随后主搜索以约 274.767 秒完成 `work/thue_retries/000283/2830337_fullcrtbalanced.txt`，`after=2` 的最后候选已精确求解，整编号据此独立认证。
- `certificates/descent_2791937_targeted_solver.json` 及后续 `descent_<n>_targeted_solver.json`：完整备用求解器的逐编号证明，绑定唯一成功标记、日志、源码、曲线表和哈希。`new_integral_table_used=false` 表示没有调用新增 11 条表，不能把整编号完成归因于新曲线；`archive_targeted_complete.py` 遇到新表调用会拒绝走此通用归档路径。
- `scripts/review_project.py` 的 `validate_targeted_n()` 与 `validate_targeted_solver_complete()`：独立重算曲线参数、逐点回代、完整或部分状态、双路径计数和时间比。前者明确区分整编号证书与类级排除，后者不允许把未使用新表的证明误标为曲线加速。
- `certificates/prefix_2793070_audit.json`、`prefix_2793070_n.txt`：完整认证 **2,840,609**，连续前缀 **2,793,070**，首个未决项 2793071，`conflicts=[]`，23 个非立方好数、26 组解。前缀 SHA-256 为 `6e0d59218ff09502ca23045ed008e1f8d835c3e5cf2143b8d8ffc0262442f55f`，对应 `work/checkpoint_after_2787022_parallel_mtime.json`；该次收集任务墙钟约 483 秒。

- `experiments/run_targeted_queue.py`、`work/targeted_queue_boundary_2805040.json`：有界缺口队列，启动前复验并跳过已有证明，保留不完整输出，分别报告 `already_certified`、`complete_archived`、`unresolved_not_a_certificate` 和 `class_certificate_required`。队列结束标记不是范围分类证明；新增曲线命中必须由 `certify_targeted_n.py` 补全逐点回代才可归档。
- `certificates/descent_2805041_targeted_solver.json`、`descent_2809409_targeted_solver.json`：两个新完整备用证明，分别约 191.875、210.610 秒，`after=0`，均没有解且未使用新增 11 条曲线。
- `certificates/prefix_2805040_audit.json`、`prefix_2805040_n.txt`：完整认证 **2,849,878**、连续前缀 **2,805,040**，冲突为零。前缀 SHA-256 为 `eecd14ac20a9a51f05f12c6f2e0ce710a008bc5a67b6dcc1802ade684d345371`，对应 `work/checkpoint_after_2793070_parallel_mtime.json`，该轮收集任务墙钟约 471 秒。当时首缺口 `2805041` 此后已有完整证明，不回写快照。

- `work/targeted_family_targets_after_2805040.json`：最新 5000 个旧缺口中有 1 个完全匹配和 1 个部分匹配，只用于调度。`2843727` 的两个剩余类均对应 $`K=286443`$ 空集；证书按 $`(K,\delta,g,a,b,c)`$ 匹配，不能假设同一编号至多一个匹配类。
- `certificates/family_2843727_class_check.json`、`descent_2843727_family.json`、`K286443_2843727_experiment.json`：两个类均排除后的完整定向证明，约 44.431 秒，`base=64,strong=38,ne=24,after=0`。`preexisting_complete_certificates` 绑定主搜索既有完整证明，故 `newly_certified=false`，原始 `baseline` 仍为 null。
- `certificates/K286443_2843727_comparison.json`、`experiments/compare_targeted_baseline.py`：后加的独立双路径计时对照。主搜索约 1007.022 秒，定向约 44.431 秒，时间比约 22.6648511；两路径计数及空解集合一致，不重复增加认证数。`baseline_used_for_speedup=false` 表明基线仅用于对照，`validate_comparison()` 已挂接 `validate_targeted_n()`。
- `work/targeted_queue_boundary_2805040.json`：首批队列归档 7 份完整证明、跳过 9 份已有证明、无超时。`2832815`、`2834561` 在计算期间也由主搜索完成，因此归档记录 `newly_certified=false`；并发完成不能被误计为两个新增认证。

- `certificates/prefix_2843050_audit.json`、`prefix_2843050_n.txt`：完整认证 **2,863,114**、连续前缀 **2,843,050**，当时首个未决编号 2843051，冲突为零。前缀 SHA-256 为 `a06dd2b53863830f76a794fbb965ac735b2fbaf1cf8031c4f42164725c9a8526`，对应 `work/checkpoint_after_2805040_parallel_mtime.json`，该轮收集约 545 秒；首缺口随后已由主搜索完成。
- `experiments/archive_targeted_complete.py` 与 `certify_targeted_n.py` 的重复运行语义：目标归档副本不算先前独立证明，旧完整来源按路径排序，避免重复执行时把 `newly_certified` 从真改为假或改变报告顺序。若存在其他独立旧证明，仍保留来源和哈希并标为非新增。

- `certificates/targeted_family_v2.json`、`targeted_family_v2_regression.json`：第二批 9 条完整曲线，4 条空集、5 条非空有限集。第二备用文件共 79 条实验曲线、97 条表项；前 1000 项与全部 26 组已知非立方解均保留，`validate_targeted_family_v2()` 已注册。生产表与长期快照不变。
- `work/targeted_K_rank_scan_after_2843050.txt`、`work/targeted_integral_scan_after_2843050.json`：PARI 第 4 个字段为生成元列表，10 条均有精确秩与足够生成元；Sage 完成 9 条，`K118803` 秩界 0–2，未完成且不入表。语法和字段解析失败的早期输出另行保留，不作证据。
- `certificates/family_2882249_class_check.json`、`descent_2882249_family.json`、`K4583088_2882249_experiment.json`：$`K=4583088`$ 空集排除唯一剩余类后的新完整证明，约 32.664 秒，`base=457,strong=233,ne=6603,after=0`，没有解，`newly_certified=true`。回归按 `targeted_family_v2` 文件名绑定，`validate_targeted_n()` 已覆盖。
- `scripts/review_project.py` 的通用备用证明注册：自动枚举 `certificates/descent_*_targeted_solver.json`，逐份复核成功标记、日志、解、旧证明、曲线表和 SHA-256，避免新增批次漏注册。
- `certificates/prefix_2872144_audit.json`、`prefix_2872144_n.txt`：完整认证 **2,885,749**、连续前缀 **2,872,144**，当时首缺口 2872145，冲突为零。前缀 SHA-256 为 `316a2b5132f29796df13021a98393cdd763104d1a09ff991b68846e8b68cfefa`，对应 `work/checkpoint_after_2850862_parallel_mtime.json`，该次收集约 611 秒。首缺口随后已完成，不回写快照。

- `certificates/targeted_family_v3.json`、`targeted_family_v3_regression.json`：新增 $`K=49923`$ 的第三备用表，共 80 条实验曲线、98 条表项。完整整点为 $`(43,\pm172),(5719,\pm432494)`$，秩 2、饱和指数 1；标准回归保留全部 26 组非立方解。`validate_targeted_family_v3()` 已注册，生产表仍为 18 条。
- `certificates/K49923_generic_exception.json`：最小类正偏移 432107，形式回代例外 $`n=432107`$ 满足 $`(258+n)^3-n\cdot5719^3=258^3`。因此 `generic_minimal_class_excluded=false`，不能宣称 $`\delta=258`$ 的通用排除，形式候选不等于原问题见证或实际可达分支证明。
- `work/targeted_family_v3_target_2888783_all_tables.json`：固定单编号类日志的选择证据，两个剩余类分别使用继承的 `K798768` 和新增 `K49923`。`select_even_delta_targets.py` 沿父证书合并曲线，不只检查本版新增项。
- `certificates/family_2888783_class_check.json`、`K49923_2888783_experiment.json`、`descent_2888783_family.json`：双类完整排除的双路径索引，约 302.851 对 21.417 秒，时间比约 14.1406826；`ne=2389,after=3` 降为 `ne=2375,after=0`，计数与解集合一致，不重复认证。
- `experiments/regress_targeted_family_v2.py` 的版本泛化：按 `base_certificate` 累计数量，旧第二版回归字节不变；`run_targeted_queue.py` 的 `--family` 继承全部实验曲线，任何实验表命中都转入逐点证书流程；`archive_targeted_complete.py` 按所选版本区分新增与旧曲线，保持旧记录语义。
- `certificates/prefix_2882110_audit.json`、`prefix_2882110_n.txt`：完整认证 **2,903,585**、连续前缀 **2,882,110**，当时首缺口 2882111，冲突为零。前缀 SHA-256 为 `160849e8809a25d2802bef5818585c97ed2bc67367f630ad5440d11bd61ef871`，对应 `work/checkpoint_after_2877248_parallel_mtime.json`，该轮收集约 471 秒。

- `certificates/family_2898111_class_check.json`、`K286443_2898111_experiment.json`、`descent_2898111_family.json`：$`K=286443`$ 空集排除两个剩余类，约 137.992 对 34.328 秒，时间比约 4.0198089。两条路径计数及空解集合一致，不重复认证。
- `certificates/family_2901039_class_check.json`、`K1202067_2901039_experiment.json`、`descent_2901039_family.json`：$`K=1202067`$ 空集排除两个剩余类，约 43.275 对 36.168 秒，时间比约 1.1964997。较小加速同样保留，不能把空集等同于数量级提速。

- `certificates/prefix_2892862_audit.json`、`prefix_2892862_n.txt`：完整认证 **2,914,976**、连续前缀 **2,892,862**，当时首缺口 2892863，冲突为零。前缀 SHA-256 为 `c8f2dc36d386eef5dac84b08073b47b55051f3e772577f7cf3d86a1dbb1d1dc8`，对应 `work/checkpoint_after_2882110_parallel_mtime.json`，该轮收集约 574 秒。`2892863` 的 900 秒第三版超时不作证明，后续独立高精度路径另行验收。

- `certificates/targeted_family_v4.json`、`targeted_family_v4_regression.json`：第四批 8 条完整曲线，5 条空集、3 条非空有限集，含秩 3 的 $`K=4922883`$。共 88 条实验曲线、106 条表项，标准回归通过，`validate_targeted_family_v4()` 已注册；合并证书库为 72 条。`K747003`、`K8803107` 秩界分别为 0–2、1–3，未纳入。
- `certificates/family_2921087_class_check.json`、`K2028_2921087_experiment.json`、`descent_2921087_family.json`：继承的 $`K=2028`$ 排除唯一剩余类，新完整证明约 45.371 秒，`after=0`，没有解，`newly_certified=true`，不归因于本批新增 8 条曲线。
- `certificates/K665523_2918159_experiment.json`：唯一剩余类由 $`K=665523`$ 排除，约 228.518 秒，但主搜索已有完整证明，`preexisting_complete_certificates` 绑定旧证据，故 `newly_certified=false`、`gp_time_ratio=null`。
- `work/probe_inverted_2892863.txt`：`inverted_data(2892863,8)=[]`，反向变换不缩小右端，不是可用捷径。早期索引空向量的错误输出已单独保存，不用于分类。当前首缺口的普通及反向超时均不作坏数证明。
- `certificates/prefix_2892862_audit.json` 最新同前缀刷新：总完整认证 **2,920,852**，连续前缀仍为 **2,892,862**，首缺口未变，冲突为零。前缀 SHA-256 不变，最新收集约 565 秒；初始 2,914,976 的版本只代表较早收集。

- `certificates/mordell_K118803_pari_integral.json` 及 `_sage.txt/.log`：PARI 秩上下界均为 2，Sage 饱和指数 1，完整整点 $`(199,\pm2786)`$。`rank_source`、PARI 原始行和 SHA-256 明确记录，原 Sage 秩界 0–2 的输出不覆盖，不伪称 Sage 独立证明秩 2。
- `certificates/mordell_K93141552_integral.json` 及 `_sage.txt/.log`：Sage 独立证明秩 1、饱和指数 1 和完整空整点集。第五版共有 89 曲线、107 表项，第六版加入此空曲线后为 90 曲线、108 表项。
- `work/targeted_family_v6_target_2892863.json`、`certificates/family_2892863_class_check.json`：`additional_sources` 同时绑定初始 `fulldescent16` 与第五版后续 `D=343` 类日志，包含 K118803 和 K93141552 两类。`build_joint_target.py` 可复现联合选择器，`entry_class_checks()` 逐份核对哈希，不允许遗漏第二阶段。
- `certificates/K93141552_2892863_experiment.json`、`descent_2892863_family.json`：两个困难分支均排除后的新完整证明，约 89.656 秒，`base=919,strong=256,ne=13213,after=0`，没有解，`newly_certified=true`；多次超时不作加速基线。
- `certificates/targeted_family_v7.json`、`targeted_family_v7_regression.json`：$`K=747003`$ 秩 2 空集和 $`K=8803107`$ 秩 1 空集，均为 PARI 秩界与 Sage 饱和的互补证明。原秩不定输出单独保留，第七版共 92 曲线、110 表项，证书库为 76 条，`validate_targeted_family_v7()` 已注册。
- `certificates/prefix_2923408_audit.json`、`prefix_2923408_n.txt`：完整认证 **2,948,105**、连续前缀 **2,923,408**，当时首缺口 2923409，冲突为零。前缀 SHA-256 为 `396057ddcb537c5315f4c7256bfe4b794542f6b2c78477ca344af4ad915a4ad2`，对应 `work/checkpoint_after_2892863_parallel_mtime.json`，该次收集约 599 秒；其后 `2923409`、`2924111` 已另行完成。

- `certificates/K1415907_2946543_experiment.json`、`descent_2946543_family.json`：$`K=1415907`$ 空集排除两个剩余类，约 47.326 秒，`newly_certified=true`，没有解。
- `certificates/K798768_2946833_experiment.json`、`descent_2946833_family.json`：$`K=798768`$ 两个整点排除唯一剩余类，约 404.324 秒，`newly_certified=true`，没有解。
- `certificates/family_2945683_class_check.json`、`K3577392_2945683_experiment.json`：秩二 $`K=3577392`$ 的 16 个整点全部回代，约 402.035 秒完成；主搜索已有完整证明，`newly_certified=false`。原始 Sage 日志缺失仅这条既有证书允许例外，其他新计算必须有空日志。
- `certificates/prefix_2925102_audit.json`、`prefix_2925102_n.txt`：完整认证 **2,953,992**、连续前缀 **2,925,102**，当时首缺口 2925103，冲突为零。前缀 SHA-256 为 `1230a6435d2000b7e116dd95f0787ac60b11af57c5660ac9966f801b49e9cab7`，对应 `work/checkpoint_after_2923408_parallel_mtime.json`，该轮收集约 506 秒。
- `work/targeted_2925103_curves_rank.txt`：首缺口两条大曲线分别得到 PARI 秩 1（无生成元）和秩 0；独立 Sage 饱和与整点认证未完成前，仍不把首缺口判为已完成。

- `certificates/targeted_family_v8.json`、`targeted_family_v8_regression.json`：两条大系数空曲线及 94 曲线、112 表项，回归通过。`mordell_K15093185416914276_pari_rank0.json` 是独立曲线证书，但其 $`D=343`$ 常数匹配不成立，不用于 `2925103`，该中间版本未形成整编号证明。
- `certificates/mordell_K231018144136443_pari_integral.json`：高力度 PARI 秩 1 生成元加 Sage 饱和，完整空整点集；`mordell_K181118225002971312_pari_rank0.json`：PARI 秩 0、挠群平凡，完整空集。Sage 超时与栈溢出旧日志保留，不替代新证据。
- `certificates/targeted_family_v9.json`、`targeted_family_v9_regression.json`：新增正确的 $`K=181118225002971312`$，合计 95 曲线、113 表项、79 条不同证书常数。`target_class` 显式绑定 $`B=35101236,C=147,K=21168n^2`。`targeted_family_v9_count_error.json` 等错误计数只保留作诊断。
- `work/targeted_family_v9_target_2925103.json`、`certificates/family_2925103_class_check.json`：联合初始与后续类日志，按 $`(\delta,g,a,b,c)`$ 去重并绑定全部来源 SHA-256；重复选择器另存为 `_duplicate.json`，不计入有效证明。
- `certificates/K231018144136443_2925103_experiment.json`、`descent_2925103_family.json`：两条大空曲线分别排除 $`D=8`$ 和 $`D=343`。原完整路径约 1764.199 秒，新路径约 62.759 秒，单例时间比约 28.1106933；`base=335,strong=132` 与空解集合一致，不重复认证。
- `certificates/prefix_2950736_audit.json`、`prefix_2950736_n.txt`：完整认证 **2,975,396**、连续前缀 **2,950,736**，当时首缺口 2950737，冲突为零。前缀 SHA-256 为 `8f6a2888f0c7e295026a09ec07e9eefb00023242dd88746d2cc7c1e4e8b4dab7`，对应 `work/checkpoint_after_2945856_parallel_mtime.json`，该次收集约 590 秒。

- `certificates/mordell_K26405119296867_pari_rank0.json`、`mordell_K4460010724541307_pari_rank0.json`：PARI 秩 0 且挠群平凡的空整点集证明，分别对应 `2966767` 的 $`D=8`$ 和 `2965951` 的 $`\delta=26`$ 第一类。`rank_source`、秩扫描、原始输出与脚本哈希均绑定，不把后续未完成的联合证明提前写成完成。
- `work/targeted_K40140096520871763_effort100.txt`、`work/targeted_K40140096520871763_heegner.txt`：$`\delta=26`$ 第二类秩 1 曲线的生成元搜索，尚未形成整点集证明，不得用于排除。
- `work/targeted_2965951_D216_rank.txt`：$`K=237515364028827`$ 的秩界为 0–2，不能用于分类；`work/targeted_2965951_D216_effort100.txt` 是后续搜索记录，不是证明。
- `work/thue_retries/000296/2965951_fullcrthp.txt`：`2965951` 由主搜索以约 1054.837 秒完成，`after=7`，最后候选均精确求解，不将先前 900 秒超时当成坏数证据。
- `certificates/prefix_2968462_audit.json`、`prefix_2968462_n.txt`：完整认证 **2,987,297**、连续前缀 **2,968,462**，当时首缺口 2968463，冲突为零。前缀 SHA-256 为 `0e81b6cb34ed17a33ddf099b3d14851c29a8cbd01f11dedcf1d9b53ce972b8b6`，对应 `work/checkpoint_after_2950736_parallel_mtime.json`，该轮收集约 555 秒。

- `certificates/K40140096520871763_incomplete.json`：秩 1 曲线的高力度搜索在 600 秒超时，Heegner 方法在 300 秒也未找到生成元；没有饱和基或整点集，`used_for_classification=false`。
- `certificates/K237515364028827_incomplete.json`：$`D=216`$ 的秩界仍为 0–2，高力度搜索 600 秒超时，没有精确秩或整点集，`used_for_classification=false`。`validate_incomplete_curve_attempts()` 同时检查这些未完成记录、原始输出和主搜索对 `2965951` 的独立完整证明。
- `certificates/mordell_K26405119296867_pari_rank0.json`、`mordell_K4460010724541307_pari_rank0.json`：PARI 秩零且挠群平凡的空集证明有效，但不单独替代整编号证明。
- `certificates/prefix_2975278_audit.json`、`prefix_2975278_n.txt`：完整认证 **2,992,691**、连续前缀 **2,975,278**，当时首缺口 2975279，冲突为零。前缀 SHA-256 为 `2f892e962d61cb770c4d0849c8f10820a8887e0093aed2c074bdda64f9bda131`，对应 `work/checkpoint_after_2968462_parallel_mtime.json`，该轮收集约 563 秒。

- `work/targeted_queue_v9_next_b_16.json`：第九版第二批共 9 份完整归档、7 份已有证明跳过、无超时。全部归档通过独立验证，部分主搜索并发完成的编号不重复计入新增。
- `certificates/K40140096520871763_incomplete.json`、`K237515364028827_incomplete.json`：两条曲线的搜索均达到时间上限，不能用于排除；`validate_incomplete_curve_attempts()` 已注册并同时验收 `2965951` 的主搜索完整证明。
- `certificates/prefix_2979838_audit.json`、`prefix_2979838_n.txt`：完整认证 **2,998,314**、连续前缀 **2,979,838**，当时首缺口 2979839，冲突为零。前缀 SHA-256 为 `c25b33519bdf70124e4bafec81f4fdeed4336c56d606e18f6bf7f50bc3aa0cb8`，对应 `work/checkpoint_after_2975278_parallel_mtime.json`，该轮收集约 526 秒。

- `work/targeted_queue_v9_next_c_16.json`：第九版第三批 7 份完整归档、8 份已有证明、1 份超时。七份 `complete_archived` 均经 `validate_targeted_solver_complete()` 复核，没有使用新增曲线，不误记为曲线加速。2979983 的备用超时未用于分类，之后的主搜索完整成功记录才是证明。
- `certificates/descent_2979839_targeted_solver.json`、`descent_2979969_targeted_solver.json`、`descent_2980849_targeted_solver.json`、`descent_2983371_targeted_solver.json`、`descent_2987753_targeted_solver.json`、`descent_2988673_targeted_solver.json`、`descent_2989391_targeted_solver.json`：备用路径完整成功标记、原始终止标记、干净日志、解集合、字段和哈希均已核验。
- `certificates/prefix_2979982_audit.json`、`prefix_2979982_n.txt`：完整认证 **3,003,783**、连续前缀 **2,979,982**，当时首缺口 2979983，冲突为零。前缀 SHA-256 为 `4099c6c5f5773f620ed0ee654e37e8ddd6fb7efe263e1fe0405eb30226e6dba8`，收集 SHA-256 为 `12fc70094ac93f1d30a35452b827a5dd388f302349f9a4446ca9ad3ec32f8ea9`，对应 `work/checkpoint_after_2979838_parallel_mtime.json`，该轮收集约 516 秒。随后完成的 2979983 不回写旧快照。

- `work/targeted_queue_v9_next_d_16.json`：第四批 4 份普通归档、2 份曲线命中、2 份超时、8 份已有证明。普通归档全部复核通过；2979983、2993983 的备用超时不用于分类。2994751 与 2999999 均已补齐类级证书。
- `certificates/K118803_2994751_experiment.json`、`family_2994751_class_check.json`：$`K=118803`$ 的两个整点均不能合法回代，严格排除 $`\delta=2`$ 的类；主搜索已有独立证明，不重复认证。
- `certificates/K1875_2999999_experiment.json`、`descent_2999999_family.json`、`family_2999999_class_check.json`：$`\delta=50`$ 的唯一幸存类对应 $`K=1875`$ 完整空整点集，约 58.990 秒完成，`newly_certified=true`。
- `certificates/K1875_2999999_class_source.json`：诊断保留原求解器的因子枚举与局部筛，只禁用曲线排除来恢复类参数。`validate_class_source_diagnostic()` 重算原定义前缀加禁用函数的脚本字节，核对源码、输出、日志和类证书哈希；诊断自身不是整编号证明。
- `certificates/prefix_2993982_audit.json`、`prefix_2993982_n.txt`：完整认证 **3,018,069**、连续前缀 **2,993,982**，当时首缺口 2993983，冲突为零。前缀 SHA-256 为 `bbea6df2a69becefb32a59f57a7bdefc738a6b8164f27242561310144605b140`，收集 SHA-256 为 `d83e9200340bc6b83282f56b31d663e6840ab327feea36679544a41e70e69cd9`，对应 `work/checkpoint_after_2979982_parallel_mtime.json`。

- `experiments/diagnose_descent_classes.py`：通用下降类诊断，只禁用曲线排除，保留原局部筛；超时、枚举上限及异常日志均输出未完成状态，不得绑定证明。`--bind-only` 将实际类证书与诊断元数据绑定，原始输出拒绝覆盖。
- `certificates/descent_class_diagnostic_tool.json`：通用工具对 2999999 的完整回归，GP 类输出和生成脚本均与原人工诊断逐字一致；`validate_descent_class_diagnostic_tool()` 已注册。测试绑定存放在 `work/descent_class_tool_2999999_class_source.json`，不覆盖生产证据，也不单独构成整编号证明。
- `work/targeted_2993983_D8_rank_error.txt`：补充曲线秩调用抛出 `e_STACK`，不是秩或整点集结论，未用于分类。`work/thue_retries/000299/2993983_fullcrtlong32.txt` 才是该编号约 1060.549 秒的独立完整证明。

- `work/targeted_queue_v9_next_e_16.json`：第五批 12 份完整归档、3 份已有证明和 1 份超时，12 份均通过 `validate_targeted_solver_complete()`；3012689 的超时不用于分类。
- `work/targeted_3012689_D8_rank.txt`：$`K=94217595267`$ 的秩界为 2，仅返回一个独立点，生成元不完整，不能用于排除。`work/descent_class_3012689_delta2.json` 的局部筛诊断也不单独构成证明。
- `certificates/prefix_3012688_audit.json`、`prefix_3012688_n.txt`：完整认证 **3,034,470**、连续前缀 **3,012,688**，当时首缺口 3012689，冲突为零。前缀 SHA-256 为 `95ba1d4402847e78c71860d8705407c3bf4b6ba6abf4e972a5b4695fe285d98d`，收集 SHA-256 为 `d78626f4bbeb2abede2356624c70c5dad6013bb463ac6487b557ccb8de02bf96`，对应 `work/checkpoint_after_2993982_parallel_mtime.json`，该轮收集约 548 秒。

- `certificates/K2700_3024001_experiment.json`、`family_3024001_class_check.json`、`K2700_3024001_class_source.json`：通用诊断工具的首个真实新案例。$`K=2700`$ 的完整整点为 $`(21,\pm81)`$，均给出非正偏移；3024001 以约 47.937 秒完成，`newly_certified=true`，来源绑定和完整证明均通过复核。
- `certificates/descent_class_diagnostic_tool.json`：同时绑定原回归与 3024001 的真实案例。不同类可使用不同曲线常数，但每个类都必须有完整排除证据；`validate_descent_class_diagnostic_tool()` 检查两者。
- `certificates/K94217595267_incomplete.json`：3012689 的 PARI 秩界为 2，只有一个独立点；Sage/MWRank 在 600 秒超时，未形成饱和基和整点集。`validate_incomplete_curve_attempts()` 检查超时、已知点方程、原始日志及未进入排除表的状态。该记录时编号尚未决，随后已由主搜索独立认证为坏数，不回写曲线记录。
- `work/targeted_queue_v9_next_f_16.json`：第六批 6 份普通归档、1 份曲线命中、5 份已有证明、4 份超时。六份普通归档和 3024001 的 $`K=2700`$ 证明均通过复核；四个超时编号随后均由主搜索独立完成。
- `certificates/prefix_3023886_audit.json`、`prefix_3023886_n.txt`：完整认证 **3,052,521**、连续前缀 **3,023,886**，当时首缺口 3023887，冲突为零。前缀 SHA-256 为 `86c916556df33946bd0ac551ef320024f0700763d301ffc5066d116e06282cf8`，收集 SHA-256 为 `61ef9250aec0d9ee8b4efb4d89b16021c3c0d23c7e20e34cd196caa66ea1c5c1`，对应 `work/checkpoint_after_3012688_parallel_mtime.json`，该轮收集约 982 秒。首缺口随后由主搜索完成。
- `work/targeted_3023887_two_rank.txt`：两条补充曲线分别缺生成元和缺第二个生成元，均不构成整点集证明，未用于分类；`work/thue_retries/000302/3023887_fullcrtlong32.txt` 是约 1365.129 秒的独立完整证明。

- `certificates/mordell_K20719152_pari_integral.json`：精确秩 2、挠群平凡、饱和指数 1，完整整点为 $`(292,\pm2044)`$；`mordell_K1294947_pari_integral.json`：精确秩 1、挠群平凡、饱和指数 1，完整整点集为空。
- `certificates/targeted_family_v10.json`、`targeted_family_v10_regression.json`：新增上述两条曲线，合计 97 曲线、115 表项、81 条不同证书常数；前 1000 项与全部 26 组已知解通过。错误常数 5179788 与偶数分支不匹配，未用于目标，生产固定表保持 18 条。
- `certificates/K20719152_3032639_experiment.json`、`descent_3032639_family.json`、`family_3032639_class_check.json`：$`\delta=9`$ 两点均非正偏移，$`\delta=18`$ 空集排除，双路径约 1441.132 对 45.533 秒，单例比约 31.6502756，计数和空解集合一致，不重复认证。`validate_targeted_family_v10()` 与 `validate_targeted_n()` 已注册。
- `work/targeted_queue_v9_next_g_16.json`：第七批 8 份普通归档、5 份已有证明、2 份超时及 1 份 `e_PREC` 未决输出，八份归档全部复核通过；精度异常和超时不用于分类。

- `certificates/prefix_3041748_audit.json`、`prefix_3041748_n.txt`：完整认证 **3,067,456**、连续前缀 **3,041,748**，当时首缺口 3041749，冲突为零。前缀 SHA-256 为 `78f1d0b37c44bf51867819ba7f1de7c94c626f6dc46213fc7cc6f98e30a24fed`，收集 SHA-256 为 `a4d411a9a3420ba17687f2e0d531a4a1bca3cdd474222de5e336f86a52285e90`，对应 `work/checkpoint_after_3023886_parallel_mtime.json`，该轮收集约 612 秒。
- `work/targeted_queue_v10_next_h_16.json`：第十版后续 10 份普通归档、4 份已有证明、2 份未决输出，十份完整归档全部复核通过。3049999 超时及 3041749 的 `e_PREC` 未用于分类。
- `work/targeted_family_v10_hp_3041749_v2.txt`、`work/targeted_family_v10_hp8192_3041749.txt`：1024 位和 8192 位调用均在同一分支出现 `e_PREC`，未用于分类；有效替代证明见下条。

- `certificates/mordell_K634800_pari_integral.json`：精确秩 1、挠群平凡、饱和指数 1、完整空整点集，严格排除 3041749 的 $`\delta=115`$ 类。
- `certificates/targeted_family_v11.json`、`targeted_family_v11_regression.json`：合计 98 曲线、116 表项、82 条不同常数，回归通过，生产固定表保持 18 条。
- `certificates/K634800_3041749_experiment.json`、`descent_3041749_family.json`、`family_3041749_class_check.json`：约 25.113 秒新认证，`after=0`，没有解，`newly_certified=true`。
- `certificates/targeted_family_v11_precision_source_repair.json`、`work/targeted_family_v11_target_3041749_recovered.json`：按哈希恢复被队列移入历史目录的旧类来源，区分失败记录与成功证明；`run_targeted_queue.py` 后续以 `previous_outputs` 保存原路径和哈希。`validate_targeted_family_v11()` 和 `validate_targeted_n(634800,3041749)` 已注册。

- `certificates/prefix_3062206_audit.json`、`prefix_3062206_n.txt`：完整认证 **3,090,686**、连续前缀 **3,062,206**，当时首缺口 3062207，冲突为零。前缀 SHA-256 为 `2912885c806995c7b68cdfac87edc21ba2c3968f6cb0cd8f00a83b9ef816f0e8`，收集 SHA-256 为 `72681c63dd90b8c8afc61b765f5a3749604f38ce8914930cfe7e8b1889019015`，对应 `work/checkpoint_after_3041748_v11_parallel_mtime.json`，该轮收集约 496 秒，已包含 3041749 的新证明。

- `certificates/mordell_K20342448_pari_integral.json`：精确秩 2、挠群平凡、饱和指数 1，完整 10 个整点；所有点均不能合法回代 3067791 的两个 $`\delta=7`$ 类。
- `certificates/targeted_family_v12.json`、`targeted_family_v12_regression.json`：合计 99 曲线、117 表项、83 条不同常数，回归通过，生产固定表保持 18 条。
- `certificates/K20342448_3067791_experiment.json`、`descent_3067791_family.json`、`family_3067791_class_check.json`：同一曲线联合排除两类，约 83.685 秒新认证，`newly_certified=true`；`previous_outputs` 直接提供不可变旧来源。
- `certificates/K4516587_3079361_class_source.json`、`family_3079361_class_check.json`：部分实验类覆盖与完整后备的混合案例，绑定器额外核验整编号成功证明；主搜索已认证，`newly_certified=false`。
- `certificates/descent_class_diagnostic_tool.json`：新增混合来源回归，`validate_descent_class_diagnostic_tool()` 检查全表和混合案例，诊断自身仍不是整编号证明。
- `work/targeted_queue_v11_next_i_16.json`：9 份普通归档、1 份曲线认证、5 份已有证明、1 份超时，完整结果均通过复核；3067791 后续由第十二版完成。

- `certificates/3088259_incomplete_timeout_source.json`：`fulldescent` 旧输出有 `SEARCH_OK` 但缺 `CHUNK_FINISHED`，不是证明。独立重算以约 190.557 秒获得完整终止标记，计数一致、没有解。`work/incomplete_outputs/` 保留旧字节，`work/thue_retries/000308/3088259_fulldescent600.txt` 是替代证明；先重证后隔离，`validate_incomplete_timeout_source()` 已注册。
- `certificates/incremental_conflict_quarantine_fix.json`：增量索引原先会保留已隔离且不在认证索引中的旧冲突。修复后仅清除不存在的冲突来源，真实失败仍复核，已认证来源消失仍全量重读；`quarantined_conflict_source_removed` 回归与 `validate_incremental_quarantine_fix()` 覆盖该边界。
- `certificates/K1939248_3102569_experiment.json`、`descent_3102569_family.json`、`family_3102569_class_check.json`、`K1939248_3102569_class_source.json`：$`\delta=3$ 的正确类由完整空曲线排除，约 33.267 秒完成，主搜索也已认证，`newly_certified=false`。混合来源同时核验完整后备。`family_3102569_class_check_wrong_delta201.json` 保留为误诊反例，不用于分类；`check_proof_classes()` 已拒绝错误分支。

- `certificates/prefix_3106922_audit.json`、`prefix_3106922_n.txt`：完整认证 **3,124,109**、连续前缀 **3,106,922**，当时首缺口 3106923，`conflicts=[]`。前缀 SHA-256 为 `a029858156b903a7282e22a22e185cc8a21a8c5d2a729b737b1db256ff40b8c5`，收集 SHA-256 为 `5515eb2751c9764ade9efe5dedbe913f6390aedd96a0ead6e8857065205b4db2`，对应 `work/checkpoint_after_3062206_repair3088259_v2.json`，该轮收集约 657 秒。固化前已完成独立重证、隔离及增量冲突清理，完整回归通过。

- `certificates/K972_3112831_experiment.json`、`descent_3112831_family.json`、`family_3112831_class_check.json`、`K972_3112831_class_source.json`：$`\delta=36`$ 唯一类对应 $`K=972`$，完整整点 $`(13,\pm35)`$ 的偏移均为负，约 181.109 秒新认证，`newly_certified=true`，`after=0`，没有解。`validate_targeted_n(972,3112831)` 已注册。
- `work/targeted_queue_v12_next_k_16.json`：10 份普通归档、4 份已有证明、2 份曲线命中，无超时；普通归档全部复核通过，两个曲线命中均已补齐类级证明。

- `certificates/prefix_3114046_audit.json`、`prefix_3114046_n.txt`：完整认证 **3,134,378**、连续前缀 **3,114,046**，当时首缺口 3114047，`conflicts=[]`。前缀 SHA-256 为 `4e038540e5c3b9aa7be73838623d8a64a1c1156864125c12fdeea84330950732`，收集 SHA-256 为 `1c54b59c2bfd6a22d597976a0a32b9c2a3c20f72ed88bc994b77bb42b40d5af7`，对应 `work/checkpoint_after_3106922_parallel_mtime.json`，该轮收集约 499 秒，已包含 3112831 的 $`K=972`$ 证明。

- `certificates/mordell_K470448_pari_integral.json`：精确秩 1、挠群平凡、饱和指数 1，完整整点只有 $`(97,\pm665)`$，横坐标不满足所需整除条件。`mordell_K1169817154203_pari_rank0.json`：精确秩 0、挠群平凡、完整空集。
- `certificates/targeted_family_v13.json`、`targeted_family_v13_regression.json`：合计 101 曲线、119 表项、85 条不同常数，全部已知解回归通过，生产固定表保持 18 条。
- `certificates/K470448_3117203_experiment.json`、`K1169817154203_3122255_experiment.json`：两组双路径约 721.022 对 54.316 秒、390.373 对 49.196 秒，单例比约 13.2746、7.9351；`after` 均由 1 降为 0，计数与空解集合一致，不重复认证。

- `certificates/prefix_3125248_audit.json`、`prefix_3125248_n.txt`：完整认证 **3,148,058**、连续前缀 **3,125,248**，当时首缺口 3125249，`conflicts=[]`。前缀 SHA-256 为 `6c9c4d41cf0026a7733e4588083504e35f33e4474f6b736f130e0c80b67d0f86`，收集 SHA-256 为 `6238c75b029d74bb085f23a951ade7eced8e6c741c3620bd6edad52748972558`，对应 `work/checkpoint_after_3114046_parallel_mtime.json`，该轮收集约 1497 秒。

- `certificates/mordell_K16091568_pari_integral.json`、`mordell_K1787952_pari_integral.json`、`mordell_K2793675_pari_integral.json`：三条正确曲线均为精确秩 1、挠群平凡、饱和指数 1 和完整空整点集，分别对应 $`\delta=3,8,10`$ 的类。
- `certificates/targeted_family_v15.json`、`targeted_family_v15_regression.json`：合计 105 曲线、123 表项、89 条不同常数，全部已知解回归通过。错误候选 `1006209,7156608,11180700,1789152,2795175` 在 `unrelated_curve_experiments_not_used_for_n` 中明确隔离，未进入求解器。
- `certificates/K16091568_3125249_experiment.json`、`descent_3125249_family.json`、`family_3125249_class_check.json`：四条空曲线联合封闭 3125249，约 266.736 秒，`after=1` 的最后候选精确求解，没有解，`newly_certified=true`。`previous_outputs` 绑定不可变历史来源。

- `certificates/prefix_3142720_audit.json`、`prefix_3142720_n.txt`：完整认证 **3,176,652**、连续前缀 **3,142,720**，当时首缺口 3142721，`conflicts=[]`。前缀 SHA-256 为 `4caf215bce789865764f0011a2b68f1c0784a8ffa9020ae87143aeea310afc05`，收集 SHA-256 为 `e73b73d3d0878fba09fb1048227e54ec62a0d8175dbc29e8b72474f79f281aa7`，对应 `work/checkpoint_after_3125248_v15_final_parallel_mtime.json`，最后一次补收约 564 秒，已包含 3125249 的完整类证明。

- `work/targeted_queue_v15_next_n_16.json`：15 份完整归档、1 份已有证明，无超时和未决曲线命中。所有 `complete_archived` 均通过独立复核；3159209 不重复认证，未调用新曲线的项目不记作曲线加速。

- `certificates/family_3172751_class_check.json`、`K3675_3172751_class_source.json`、`descent_3172751_family.json`：$`\delta=70`$ 的唯一剩余类由既有 $`K=3675`$ 完整空整点集排除，诊断只禁用 Mordell 排除，来源字节和 SHA-256 均已绑定。整编号证明约 96.852 秒，`after=0`，`newly_certified=true`，没有解。
- `work/targeted_queue_v15_next_o_16.json`：9 份直接完整归档、5 份已有证明、3172751 经类级补证后完成，共 10 份新认证。3163089 的备用尝试在 900 秒超时，不是证明；`3163089_fullcrtlong32.txt` 随后以约 940.237 秒独立完整认证，`after=1` 的最后候选已精确求解，没有解。
- `certificates/prefix_3178046_audit.json`、`prefix_3178046_n.txt`：完整认证 **3,194,626**、连续前缀 **3,178,046**，当时首缺口 3178047，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `11c266319173cc5e7cd051042c1c3c5b39cdad9a5fa61b475f09dba5cdba5b60`，收集 SHA-256 为 `51fee8b97a23edb59f3a47026f4219c1fafc520a977560a093208b59820a0acb`，对应 `work/checkpoint_after_3163088_parallel_mtime.json`。后续编号和队列结果不回写这一快照。

- `certificates/family_3185999_class_check.json`、`descent_3185999_family.json`：联合绑定 $`\delta=3,6`$ 的诊断，分别使用既有 $`K=798768,49923`$ 完整整点集排除一类。其他幸存分支由精确 Thue 完成；整编号约 579.114 秒，`after=4` 全部求解，没有解，`newly_certified=true`。
- `certificates/mordell_K206719803_pari_integral.json`：精确秩 1、挠群平凡、饱和指数 1、完整空整点集；PARI 独立点和 Sage 原始输出均有哈希绑定。
- `certificates/targeted_family_v16.json`、`targeted_family_v16_regression.json`：合计 106 条实验曲线、124 条表项、90 条不同常数，全部已知解回归通过，生产固定表保持 18 条。
- `certificates/K206719803_3184817_experiment.json`、`descent_3184817_family.json`：主路径约 957.689 秒，新路径约 111.689 秒，单例时间比约 8.57460448；`base,strong` 和空解集合一致，`after` 从 1 降为 0，`newly_certified=false`。未完成的 900 秒尝试不作为基线。
- `work/targeted_queue_v15_next_p_16.json`：11 份直接完整归档，3185999 经联合类证书后完成，共 8 份新认证；3184817 的备用超时由主搜索独立完成。`work/targeted_queue_v15_next_q_16.json`：11 份完整归档、5 份已有证明、无超时，其中 8 份为新认证；逐份专项审计通过。
- `certificates/prefix_3184816_audit.json`、`prefix_3184816_n.txt`：完整认证 **3,208,219**、连续前缀 **3,184,816**，当时首缺口 3184817，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `df440e5bf2ea77e4febd540a047d6ef73c05c7193b4d39f28fd31b336a06884e`，收集 SHA-256 为 `2a6f0e00f674daba159585f40e66c5be55c261260585437493b0d66490e3af09`，对应 `work/checkpoint_after_3178046_parallel_mtime.json`。首缺口随后已由主搜索独立完成，但不回写旧快照。

- `certificates/prefix_3199882_audit.json`、`prefix_3199882_n.txt`：完整认证 **3,218,411**、连续前缀 **3,199,882**，当时首缺口 3199883，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `7c0832472957cee0d12808f5961e83b674ffda75347d13df98dfcc3155fc5fec`，收集 SHA-256 为 `7e5a4473cdedb0a01d5589ee2439fe7897164bb7b6cf1c5d3c96c3ced1d98409`，对应 `work/checkpoint_after_next_q_parallel_mtime.json`。已包含 3184817 的独立完整证明及 3185999 的联合类证明，后续队列不回写该快照。

- `certificates/mordell_K1237119955707_pari_rank0.json`：精确秩 0、挠群平凡和完整空整点集，秩证据、独立 PARI 脚本及原始输出均绑定哈希。$`K=11134079601363`$ 的另一条秩 1 曲线没有生成元，未用于排除。
- `certificates/targeted_family_v17.json`、`targeted_family_v17_regression.json`：合计 107 条实验曲线、125 条表项、91 条不同常数，全部已知解回归通过，生产固定表保持 18 条。
- `certificates/K1237119955707_3210815_experiment.json`、`descent_3210815_family.json`：完整路径约 622.546 对 621.716 秒，单例比约 1.001335，`ne=563,after=1` 和空解集合均不变，`newly_certified=false`。这是有效的类排除，但没有有意义的实测加速。
- `certificates/prefix_3212748_audit.json`、`prefix_3212748_n.txt`：完整认证 **3,228,972**、连续前缀 **3,212,748**，当时首缺口 3212749，`conflicts=[]`。前缀 SHA-256 为 `24157c0a07c6856d97efd32eff08b4a23802c5c7067fc765dc0440d038c48f2c`，收集 SHA-256 为 `d8d82dfc59ecba7a2b592e948d3c606b3f8930f51ae3a39fc3ac1672ccecc490`。
- `certificates/prefix_3220614_audit.json`、`prefix_3220614_n.txt`：完整认证 **3,236,801**、连续前缀 **3,220,614**，当时首缺口 3220615，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `3480ac050e6c0630c6d534069b8910d40c61ac3d53007e4b94cbe8435b0028ed`，收集 SHA-256 为 `b2a9b3314509379a22bcf04567d5fa6a648466bd2ed018fc1c0b6bfbdb4d339c`，对应 `work/checkpoint_after_next_s_parallel_mtime.json`。首缺口随后已由完整备用路径认证，但不回写旧快照。

- `work/direct_thue_3210815_D8_600.txt`、`work/direct_thue_3210815_D8_600.log`：只有 `thueinit` 完成记录，直接 `thue` 在 600 秒上限内未完成，没有解集或分支完成标记，不用于分类或加速比。早期语法错误输出同样只作诊断。
- `certificates/prefix_3227518_audit.json`、`prefix_3227518_n.txt`：完整认证 **3,243,469**、连续前缀 **3,227,518**，当时首缺口 3227519，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `b20ee61f8b51a6c155e8a4b9ab9c7a409ec219cee3b611102e0396a3cfa678e4`，收集 SHA-256 为 `3c6d30daded455af5aa199593f4953527e5206fa8d02a59383c657a4612ce913`，对应 `work/checkpoint_after_next_t_parallel_mtime.json`。首缺口随后已由完整备用路径认证，但不回写旧快照。

- `certificates/mordell_K4514430792808368_pari_rank0.json`、`mordell_K282151924550523_pari_rank0.json`：均为精确秩 0、挠群平凡、完整空整点集，分别排除 3232657 的 $`\delta=3,6`$ 目标类；$`\delta=2`$ 秩界 0–2，未用于排除。
- `certificates/targeted_family_v18.json`、`targeted_family_v18_regression.json`：合计 109 条实验曲线、127 条表项、93 条不同常数，全部已知解回归通过。
- `certificates/K4514430792808368_3232657_experiment.json`：固定双曲线路径约 385.456 秒，主路径约 682.236 秒，单例比约 1.769945，`newly_certified=false`。
- `certificates/big_rank_source.json`、`big_rank_regression.json`：固定通用秩筛的精确源码差异、默认关闭行为、2 秒试验参数和全部已知解回归。成功才允许秩 0 与扭点回代排除，超时和异常保留完整后备。
- `certificates/big_rank_3232657.json`、`big_rank_family.json`：通用秩筛约 377.772 秒，单例比约 1.805946，主路径与解集合一致，`newly_certified=false`。实验队列记录 `big_rank_seconds=2`，生产固定表保持 18 条。
- `certificates/prefix_3236828_audit.json`、`prefix_3246670_audit.json`、`prefix_3257520_audit.json`：完整认证分别为 **3,254,410、3,265,373、3,274,890**，连续前缀分别为 **3,236,828、3,246,670、3,257,520**，均无冲突。最新前缀 SHA-256 为 `ffacb1391480390a6039b6fe30d23a46a7ad501708a5eca528dfb137c628e13e`，收集 SHA-256 为 `7c14c8e8e5eb9b0a2ec1f86567980463966be815d53de6a885505ec471f8359a`，对应 `work/checkpoint_after_next_w_parallel_mtime.json`。首缺口 3257521 随后已完成，不回写旧快照。

- `certificates/mordell_K225515916898817328_pari_rank0.json`：第二个大曲线独立秩 0、挠群平凡及完整空整点集，对应 3263989 的 $`\delta=7`$ 唯一剩余类，无需加入固定表。
- `certificates/big_rank_3263989_hit.json`：通用秩筛约 49.797 秒，旧完整路径约 318.850 秒，单例比约 6.402996；`base,strong` 和空解集合一致，`after` 从 1 降为 0，`newly_certified=false`。诊断、类参数、独立曲线和双路径均绑定。
- `certificates/big_rank_queue_x_review.json`：第一批 16 项有 12 份新认证、1 份完整对照、3 份已有证明、0 个未决项，逐项检查源码、日志、解集合、参数和哈希；不是全区间分类。
- `certificates/prefix_3267150_audit.json`、`prefix_3267150_n.txt`：完整认证 **3,284,311**、连续前缀 **3,267,150**，当时首缺口 3267151，`conflicts=[]`。前缀 SHA-256 为 `a32a2ab752accd72cce158b27f17c33a1651b01e2d53f798bf848b806e75d71c`，收集 SHA-256 为 `1fa3a2e02583451e3c466230a6f04986d40cd60cb0cc3fdc870b3cee55951918`，对应 `work/checkpoint_after_big_rank_x_parallel_mtime.json`。首缺口随后已完成，不回写旧快照。

- `certificates/big_rank_queue_y_review.json`：第二批 16 项有 12 份新认证、2 份完整对照、2 份已有证明、0 个未决项；源码、日志、解集合和计数逐项复核通过，不是全区间分类。
- `certificates/mordell_K32022826970403_pari_rank0.json`：$`K=3n^2`$ 在 3267151 上精确秩 0、挠群平凡、完整空整点集。通用路径约 72.943 秒，`after=0`，没有解；旧路径在 900 秒上限内未完成，故不记录加速比。
- `work/full_regression_after_big_rank.log`：项目完整回归约 459.954 秒通过，状态 `ALL_PARI_REGRESSIONS_PASSED`。
- `certificates/prefix_3276320_audit.json`、`prefix_3276320_n.txt`：完整认证 **3,293,766**、连续前缀 **3,276,320**，当时首缺口 3276321，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `b8f6aec14669e41154849c2cf19b9a2ec49d3b7008bc790ad3bd11dc86f4f007`，收集 SHA-256 为 `1fe8e0ce0d9583fd864a6ace88d901f2daba3707c608a42c9d26ff22f44d3bf5`，对应 `work/checkpoint_after_big_rank_y_parallel_mtime.json`。首缺口随后已由主搜索独立完成，不回写旧快照。

- `certificates/mordell_K3544707_pari_integral.json`：PARI 精确秩 2、Sage 秩界 0–2、两个独立点饱和指数 1、完整空整点集。`mordell_K12760945200_pari_integral.json`、`mordell_K88617675_pari_integral.json`：秩 1、饱和指数 1、完整空集。
- `certificates/targeted_family_v19.json`：111 条实验曲线、129 条表项、95 条不同常数。`targeted_family_v20.json`：113 条实验曲线、131 条表项、97 条不同常数。两版全部已知解回归通过，生产固定表保持 18 条。
- `certificates/K88617675_3286001_experiment.json`、`descent_3286001_family_v20.json`：只绑定实际执行的 $`\delta=2,5,10`$ 三条空曲线，主路径约 1506.476 秒，新路径约 61.385 秒，单例比约 24.541435，`after=0`，`newly_certified=false`。$`\delta=15,30`$ 的额外曲线不计入该编号的加速来源。
- `work/targeted_3286001_rank_evidence.txt`：从历史不可变输出按 SHA-256 恢复的秩证据，日志只作秩来源，不作为整编号证明。`work/integral_default_smoke.txt` 验证默认入口未改变。
- `certificates/prefix_3314368_audit.json`、`prefix_3314368_n.txt`：完整认证 **3,330,610**、连续前缀 **3,314,368**，当时首缺口 3314369，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `1ff13ec70123d7db67031d5cf5e9a0ef56afdc693a259672ef6da44a1b8154af`，收集 SHA-256 为 `f2ba5720c25c0ac93b7e21c0af5c2b8ae1f2d0dcbce0e1434193063afb944d00`，对应 `work/checkpoint_after_big_rank_ab_parallel_mtime.json`。最终清单仍待全量完成。

- `scripts/collect_results.py`：检查点文件采用临时文件原子替换，依次写 `certified_n.txt`、`solutions.tsv`、`unresolved_n.txt`、`search_index.tsv`，最后提交 `collection.json`。这样不会读到半写入的 JSON，也不会在索引尚未更新时误用新快照。`work/full_regression_after_directory_filter_v4.log` 记录完整回归通过，约 489.260 秒。
- `certificates/prefix_3349120_audit.json`、`prefix_3349120_n.txt`：完整认证 **3,367,795**、连续前缀 **3,349,120**，当时首缺口 3349121，`conflicts=[]`，非立方好数及解行数为 23 和 26。前缀 SHA-256 为 `9698b9fdb650dab0ab153fd8c5982eda379c0f4a9304249bca8346089ebbdaef`，收集 SHA-256 为 `e04eee010db0bc3b26a3f909505f9a63669743b01be82089080b4aa7abd2dacb`，对应 `work/checkpoint_after_big_rank_ae_parallel_mtime.json`。目录级筛选仍需与旧收集结果逐项一致后才允许用于正式检查点。

- `certificates/K4064688_3357073_experiment.json`、`family_3357073_class_check.json`：$`\delta=3`$ 的类与空曲线绑定完成，主搜索已独立完成，故 `newly_certified=false`。
- `certificates/big_rank_queue_af_review.json`：第九批原始报告和逐项证据复核，类证书命中不直接当整编号证明。
- `certificates/prefix_3357072_audit.json`、`prefix_3357072_n.txt`：完整认证 **3,374,796**、连续前缀 **3,357,072**，当时首缺口 3357073，`conflicts=[]`。前缀 SHA-256 为 `913805a3bf07a45d90f92f6b98d9c3a139cc13c0fd767d4582fa89c1d2ea9c9b`，收集 SHA-256 为 `80a4a6efb6b1fa2592f8ab7beb552a6da99e6e6519f76cb5cdb2b101393539c6`，对应 `work/checkpoint_after_big_rank_af_parallel_mtime.json`。两次对照的 5120 项差异均为后续新证明，原收集没有缺失。
- `certificates/directory_mtime_filter.json`、`experiments/review_directory_mtime.py`：稳定前缀 3335248 的两种增量收集对照。四个数据文件逐字节相等，仅 `incremental_from_mtime_ns` 不同；时间从 758.706 秒降至 117.897 秒，时间比 6.435329。已用于增量检查点，但最终审计仍全量重读。
- `certificates/big_rank_queue_ag_review.json`：第十批 16 项有 7 份新认证、3 份完整对照、6 份已有证明，0 个未决项。完整证明、来源哈希和参数均逐项复核，不代表全区间分类。`validate_big_rank_queue_ag()` 与 `validate_directory_mtime()` 已注册。


## 7. 新前缀与三条大秩零曲线补充索引

- `certificates/prefix_3381292_audit.json`、`prefix_3381292_n.txt`：完整认证 **3,400,196**，连续前缀 **3,381,292**，当时首缺口 3381293，冲突为零。前缀 SHA-256 为 `475c9105dd1837cd0727719d5cdedd3f976e40950b7223eb4e0c7f9049d22f2e`，收集 SHA-256 为 `23055bdc72801c73da5b4d828bb59429f6d486bff3b90a40885db3b3d4d86769`。
- `certificates/big_rank_3375119_hit.json`、`big_rank_3376001_hit.json`：分别绑定 $`K=13839173180427,1793189990700`$ 的精确秩零空曲线、实际下降类、独立完整基线与整编号输出，时间比为 **3.0278704568081247、1.8407536136511777**，不重复认证。
- `certificates/big_rank_3386671_hit.json`：$`K=3n^2=34408621386723`$ 的独立秩零空曲线和关闭大曲线秩筛的同设置对照；224.096 秒对 41.755 秒，时间比 **5.366926116632738**，不重复认证。
- `certificates/big_rank_queue_ah_review_v2.json`、`big_rank_queue_ai_review_v2.json`：在初版之后补充独立曲线证据的版本化审查，不覆盖原文件。第十一批为 4 新认证、5 对照、7 已有证明；第十二批为 8 新认证、2 对照、5 已有证明及 1 个超时未决项。3388687 后来由主搜索独立完成，不改变超时记录的非证明性质。
- `work/directory_mtime_live_profile.json`：纯目录筛选遍历 3492760 份证据，在 227 个变化目录中读取 1398664 份，墙钟约 1233.264 秒，说明密集目录的重读放大。
- `experiments/hybrid_directory_collection.py`、`experiments/review_hybrid_collection.py`：稀疏目录与密集逐文件混合筛选及同检查点验收代码。只有后者确认数据一致、完整回归通过后才允许用于正式检查点；不改变原始收集器和最终全量审计。


- `certificates/big_rank_3399631_hit.json`、`big_rank_3403055_hit.json`：新生成器从实际诊断类计算常数并独立确认秩零空曲线。单例时间比为 **9.576886379380204** 和 **1.007284898602087**；后者没有显著整体加速，仍保留真实对照。`big_rank_queue_aj_review_v2.json` 绑定新增独立证据，初版保留。
- `certificates/big_rank_queue_ak_review.json`：第十四批 16 项有 **11 份新认证、5 份已有证明、0 个未决项**，无新的大秩零命中，逐项完整证据已复核。
- `certificates/hybrid_index_alternatives.tsv`：3868 对不同代表证明的编号、来源、证明哈希和现有日志哈希。每个来源均重新检查完整单编号语义，逐编号解集合一致；无日志的旧来源哈希明确为空。
- `experiments/review_hybrid_collection.py`：比较认证、解、未决集合及冲突，审计替代来源，并要求 `work/full_regression_after_hybrid_filter_v2.log` 的末报告确实含 `hybrid_dense_file_and_sparse_directory_selection=true`。此前没有该专项标记的通过日志不作为混合专项验收。
- `experiments/build_rank0_from_diagnostic.py`：按诊断类自动生成秩扫描并建立独立秩零证书，不覆盖旧输出；不匹配、非零秩或不确定秩界均拒绝。


- `certificates/prefix_3432000_audit.json`、`prefix_3432000_n.txt`：最新正式冻结快照，**3,453,497** 个完整认证，连续前缀 **3,432,000**，当时首缺口 3432001，`conflicts=[]`。前缀 SHA-256 为 `b98b2479b66143b6c15296243b8fcef55f3b49a13dddf1f3a6b8fbe95894c462`，收集 SHA-256 为 `140e9e07704ca9bdd0acf5f1ed03e1bccc06d7fb1a12dc5f91e5244dd1100345`。`validate_frozen_prefix(3432000)` 逐行验证并绑定检查点。
- `certificates/hybrid_directory_filter_v2.json`：当前混合筛选验收证书。`hybrid_directory_filter.json` 仅保留初版的回归路径字段错误，实际回归哈希属于新版；`hybrid_directory_filter_metadata_repair.json` 显式连接两份记录和真实日志，不改变数学证据。`validate_hybrid_collection()` 检查这条修复链。
- `work/hybrid_collection_stats.json`：最近一次正式混合收集约 **135.228** 秒，认证数 3453497，首缺口 3432001，冲突为零；不同输入快照之间不计算加速比。
- `certificates/big_rank_3425281_hit.json`：$`K=3n^2=35197649786883`$ 的独立秩零曲线和完整双路径，1260.830 秒对 718.730 秒，单例时间比 **1.754247074701209**，不重复认证。`big_rank_queue_al_review_v2.json` 保存补齐独立证据后的第十五批复核，初版保留。


- `certificates/K111747_3436751_experiment.json`、`descent_3436751_family.json`：既有空曲线在 3436751 上的复用，主路径 706.853 秒、定向路径 42.950 秒，单例时间比 **16.45757857974389**，不重复认证。
- `certificates/family_3436751_class_check.json`、`K111747_3436751_class_source.json`：实际 $`\delta=2`$ 类、完整空集回代和原始诊断哈希。类级证据不单独作为整编号证明，必须与完整输出结合。
- `experiments/review_progress.py`、`certificates/progress_3432000_review.json`：运行中专项复核，包括六条大秩零双路径、混合筛选、3432000 前缀及上述复用路径。状态明确为 `PROGRESS_REVIEW_OK_NOT_A_RANGE_CLASSIFICATION`，不代替最终归档后的 `make review` 和 `make release-check`。


- `certificates/inverted_3432001.json`：3432001 的完整求解器后备证明，GP 时间约 1298.516 秒，`after=1` 已求解，`inverted=0` 未使用反向变换，`newly_certified=true`。900 秒超时和 300 秒未完成曲线计算均未用于分类或加速比。`validate_inverted_3432001()` 已注册。
- `certificates/big_rank_queue_an_review.json`：第十七批有 **9 份新认证、2 份完整对照、5 份已有证明**，没有未决项或待补类证书；11 个归档不重复解释为 11 个新增认证。
- `certificates/prefix_3452542_audit.json`、`prefix_3452542_n.txt`：**3,476,931** 个完整认证、连续前缀 **3,452,542**，当时首缺口 3452543，冲突为零。前缀 SHA-256 为 `7912b60209828c7cca5c1f6c310d7de8b8f00947579ac5de8d35935e58d30efc`，收集 SHA-256 为 `ff872a263ba8aa71af3c0456f3a0b310cc4910d961d38a22052fe28180312248`。
- `certificates/progress_3452542_review.json`、`experiments/review_progress.py`：以 `--prefix 3452542` 复核上述新增证据和此前六条双路径、混合筛选、既有曲线复用；不替代最终发布审查。


- `certificates/K972_3452543_experiment.json`、`descent_3452543_family.json`：$`\delta=36`$ 的既有 $`K=972`$ 曲线复用，主路径 1714.852 秒、定向路径 59.745 秒，单例时间比 **28.702853795296676**，不重复认证。
- `certificates/K286443_3465023_experiment.json`、`descent_3465023_family.json`：$`\delta=2`$ 目标类由空曲线排除，约 58.602 秒新认证，无基线加速比。两个 `family_*_class_check.json` 和 `K*_class_source.json` 均绑定原始诊断与逐点回代。
- `experiments/review_queue_supplement.py`、`certificates/big_rank_queue_ao_supplement.json`：保留原始 2 个类待补项和 1 个超时项，并验证全部 16 个编号当前均有完整证明。补充验收不改变原始状态，不代替全区间审计。


- `certificates/prefix_3472768_audit.json`、`prefix_3472768_n.txt`：完整认证 **3,493,193**、连续前缀 **3,472,768**，当时首缺口 3472769，冲突为零。前缀 SHA-256 为 `9856ffeeaf3f411bd1c750816c2d25580fced809971ba38082f6244c35d33901`，收集 SHA-256 为 `6410c0c19824041925f02f62f24752e2c187f2b0914f17beb32e5dd5b0b6af20`。
- `work/hybrid_collection_stats.json`：此次混合收集约 **396.498** 秒，选择 115253 份证据，首缺口 3472769，冲突为零；不同输入快照之间不计算加速比。
- `certificates/progress_3472768_review.json`：补充队列、两条既有曲线、六条双路径、混合筛选及新前缀的专项复核，明确不代替最终发布审查。


- `certificates/big_rank_3473983_K36205673652867_hit.json`、`big_rank_3473983_K325851062875803_hit.json`：同一编号的 $`\delta=2,6`$ 两条独立秩零空曲线，分别绑定诊断类、原始秩证据和完整后备。共同基线 352.417 秒，双曲线路径 20.750 秒，单例时间比 **16.983951807228916**，不重复认证。
- `experiments/build_rank0_from_diagnostic.py --prefix`：同一编号多条曲线的独立秩扫描文件前缀，防止覆盖原始来源；默认行为保持不变。
- `certificates/big_rank_queue_ap_review_v2.json`：第十九批 9 新认证、5 完整对照、2 已有证明、0 未决，附加两条独立秩零证据，初版保留。`validate_big_rank_queue_ap()` 和 `validate_big_rank_3473983_pair()` 已注册。


- `certificates/prefix_3488702_audit.json`、`prefix_3488702_n.txt`：完整认证 **3,512,110**、连续前缀 **3,488,702**，当时首缺口 3488703，冲突为零。前缀 SHA-256 为 `e1cd5b367c6ad785b194382cbf0f3e71c466e6871e8dbda87c0622edba882308`，收集 SHA-256 为 `1f4ab648b08fd90895d1f6c964a0c9cfd23ea5f2194900d0436d7393b56b5631`。
- `work/hybrid_collection_stats.json`：此次混合收集约 **386.864** 秒，选择 119253 份证据，首缺口 3488703，冲突为零。
- `experiments/select_gap_candidates.py`、`work/gap_selection_as.json`：只用于候选选择的并行 `complete_sources()`，保持原顺序且求解前再次复核；报告不是分类证明。`parallel_gap_candidate_selection` 已加入完整回归。
- `certificates/progress_3488702_review.json`：新前缀及此前双曲线、补充证明、混合筛选的专项复核，不替代最终发布审查。


- `certificates/K13872_3498055_experiment.json`、`descent_3498055_family.json`：$`\delta=17`$ 目标类由完整六点表排除，另一个剩余类由精确 Thue 求解。约 **219.268** 秒新认证，无基线加速比，`newly_certified=true`。
- `certificates/family_3498055_class_check.json`、`K13872_3498055_class_source.json`：实际诊断类、全部整点回代和原始来源哈希。部分类排除不冒充整分支或整区间证明。
- `experiments/review_queue_supplement.py`：按输出 `_supplement.json` 名称匹配对应 `_review.json`，同时保留原始失败状态和后续完整来源。候选并行选择报告只用于调度，不是证明。


- `certificates/gap_candidate_selection.json`：并行候选选择的源码、报告、耗时和回归哈希。首批 16 项选择约 **6.978** 秒，单/多线程顺序一致，`proof_recheck_at_solver_start=true`，不是分类结果，也不改变生产求解器。`work/full_regression_after_gap_selection.log` 的末状态为 `ALL_PARI_REGRESSIONS_PASSED`，包含 `parallel_gap_candidate_selection=true`。


- `certificates/big_rank_3495553_hit.json`：$`\delta=4`$ 的独立秩零空曲线和完整基线，377.121 秒对 373.612 秒，单例时间比 **1.0093920966135992**，不重复认证。初版队列审查保留，后续使用 `big_rank_queue_ar_review_v2.json` 补充独立曲线证据。
- `certificates/K286443_3502927_experiment.json`：目标类严格排除但新路径更慢，464.838 秒对 526.104 秒，时间比 **0.8835477396104192**，不重复认证，不宣传加速。
- `experiments/profile_progress_review.py`、`work/profile_progress_3488702.log`：原专项审查的分阶段耗时，不改变证明语义。`big_rank_queue_as_supplement.json` 记录当前批次原始状态与后续完整来源；`review_queue_supplement.py` 以 `current_unresolved` 和 `supplement_finished=false` 明确未闭合项。


- `certificates/prefix_3507894_audit.json`、`prefix_3507894_n.txt`：完整认证 **3,530,926**、连续前缀 **3,507,894**，当时首缺口 3507895，冲突为零。前缀 SHA-256 为 `67c25bccc83df1464fa01ede1f1fb054d8198b95a4d51e27aa317d366297fb75`，收集 SHA-256 为 `953ab682137eb1605b6900c577d74fc2a00d42e3080a8f9d0d2309a0298eae20`。
- `work/hybrid_collection_stats.json`：此次混合收集约 **207.217** 秒，选择 120490 份证据，首缺口 3507895，冲突为零。
- `certificates/big_rank_queue_ao_supplement_v2.json`、`big_rank_queue_as_supplement_v2.json`：新版补充报告增加未决字段，不覆盖旧版。`big_rank_queue_ar_supplement.json` 的全部 16 项当前均有完整来源，`big_rank_queue_ar_review_v2.json` 附加独立秩零证据。
- `certificates/progress_3507894_review.json`、`work/profile_progress_3507894.log`：新前缀及新增证明的专项复核和分阶段耗时；未完成前不得称为通过，不代替最终发布审查。


- `certificates/inverted_3498249.json`：3498249 的完整双路径。主路径约 1498.523 秒，`ne=374,inverted=0`；反向下降路径约 1482.044 秒，`ne=371,inverted=2`，有两个 `INVERTED_DESCENT_OK`。单例时间比 **1.0111191030765618**，不重复认证，不夸大收益。`validate_inverted_3498249()` 已注册。
- `experiments/review_queue_supplement.py --base-review`：显式绑定版本化基础审查，避免在新增独立曲线证据后误写旧版 `_review.json`。未决项以 `current_unresolved` 标记，`supplement_finished` 只在全部具有完整证明时为真。


- `certificates/review_queue_parallel.json`、`review_queue_process_parallel.json`：串行、4 线程和 4 进程审查的逐字节一致性、源码哈希、队列哈希及实测耗时。输出哈希与 `big_rank_queue_aq_review.json` 完全一致，默认仍 `workers=1`、`backend=thread`。
- `work/review_aq_serial.json`、`work/review_aq_parallel4.json`、`work/review_aq_process4.json`：三种执行方式的实际输出，与原审查逐字相同。时间比为 **1.0307770394865132** 和 **1.0599130398791516**，`adopt_for_progress=false`，不部署为加速路径。
- `validate_parallel_queue_review()`：复核并行输出、原始审查、队列与源码哈希以及 1.5 倍采用门槛，明确区分“正确并行”和“有效加速”。


- `certificates/prefix_3521518_audit.json`、`prefix_3521518_n.txt`：完整认证 **3,547,242**、连续前缀 **3,521,518**，当时首缺口 3521519，冲突为零。前缀 SHA-256 为 `5c8ff107ee44bdff4d012415f21fe64b098a7c8f707eb954e13ad18dd5895eaf`，收集 SHA-256 为 `6a866d1dd0be6ce3c64d63944c48cdbe152c9373d3e0eda3923ae8b0e3f621bc`。
- `work/hybrid_collection_stats.json`：此次混合收集约 **170.945** 秒，选择 119188 份证据，首缺口 3521519，冲突为零。
- `certificates/big_rank_queue_au_supplement.json`：全部 16 项当前均有完整证明，原始两个超时项仍保留。`validate_big_rank_queue_au()` 复核后续来源，不能把原始超时当作坏数证明。
- `certificates/progress_3521518_review.json`：新前缀及此前双曲线、反向下降、混合筛选、补充证明和并行边界的专项审查，不代替最终发布审查。


- `certificates/prefix_3525296_audit.json`、`prefix_3525296_n.txt`：完整认证 **3,551,195**、连续前缀 **3,525,296**，当时首缺口 3525297，冲突为零。前缀 SHA-256 为 `3a1ff9db31db64e912e4f7cb621f76b8c8bc988f9d0970d0a96fd23d7e9aad61`，收集 SHA-256 为 `9de7df1b7256f42abd2008286aa71ec950587c602083e768ff8ab53cc08ea819`。
- `work/hybrid_collection_stats.json`：此次混合收集约 **129.040** 秒，选择 107096 份证据，首缺口 3525297，冲突为零。
- `certificates/big_rank_queue_au_supplement.json`：全部 16 项均已有完整证明，两个原始超时项不被改写。`validate_big_rank_queue_au()` 逐项复核。
- `certificates/progress_3525296_review.json`：新前缀及此前曲线、反向下降、混合筛选和补充证明的专项审查，已实际完成，不代替最终发布审查。


- `certificates/prefix_3536128_audit.json`、`prefix_3536128_n.txt`：完整认证 **3,555,260**、连续前缀 **3,536,128**，当时首缺口 3536129，冲突为零。前缀 SHA-256 为 `6bd04c3d7c7cc8aef8b426938cdd599f209d6d48f7789b4ae0a81cd84d1ecc5f`，收集 SHA-256 为 `49bc52b3ec6f4fe011c2a027b9854707c731b05da1602439a4db34b56c9b0022`，混合收集约 **150.671** 秒。
- `certificates/big_rank_3537151_hit.json`、`mordell_K37534311590403_pari_rank0.json`：独立秩零空曲线严格排除目标类，397.837 秒对 55.944 秒，单例时间比 **7.111343486343486**，主搜索先完成，不重复认证。
- `certificates/K5787963_3541487_experiment.json`、`descent_3541487_family.json`、`family_3541487_class_check.json`、`K5787963_3541487_class_source.json`：实际 $`\delta=2`$ 类、完整空整点集回代、原始诊断哈希和整编号新证明，约 **68.118** GP 秒；无已有完整基线，不报告加速比。
- `certificates/big_rank_queue_av_review.json`、`big_rank_queue_av_review_v2.json`、`big_rank_queue_av_supplement.json`：第 25 批全部 16 项都有完整证明。初版保留，v2 附加 3537151 的独立秩零证据，统一入口显式指定 v2，避免不可变文件被改写。
- `certificates/big_rank_queue_aw_review.json`、`big_rank_queue_aw_supplement.json`：第 26 批原始 1 个超时项及 1 个类待补项。3541487 已补齐；3539761 的 `current_unresolved=true`、`supplement_finished=false` 是真实状态，不是坏数证明。后续完整来源须另存版本化补充报告，原失败记录不覆盖。
- `certificates/prefix_3539760_audit.json`、`prefix_3539760_n.txt`：完整认证 **3,561,447**、连续前缀 **3,539,760**，当时首缺口 3539761，冲突为零。前缀 SHA-256 为 `8204a6c814ae59f4f8a252f3686f26c74dd61144d991cd9384e480975d53033d`，收集 SHA-256 为 `fe7ccadfafc541da81cf24d1cc16efc8a03c5cb89eb8ec1eae25feed0d5cc423`，此次混合收集约 **168.270** 秒。


- `experiments/scan_balanced_branches.py`、`work/balanced_candidate_scan_N.json`：以完整除数枚举和原必要条件扫描所有精确求解分支。状态 `BALANCED_BRANCH_COVERAGE_NOT_A_CLASSIFICATION` 明确不是分类证明；保存源码、逐字重建脚本、原始输出、日志和 SHA-256。`FILTER_OK` 仅表示计数扫描完成。
- `experiments/run_balanced_branch_queue.py`、`work/balanced_branch_queue_N.json`：逐 $`D`$ 运行完整平衡 Thue 求解。每个 `complete_branch` 必须对应原始 `PARTIAL_OK N D_values=[D] base=1 strong=1`，并复核日志、唯一结束标记和解集合；`whole_integer_certificate=false`，不能单独判坏。
- `experiments/certify_balanced_split.py`、`certificates/balanced_split_N.json`：仅在分支集合与扫描一致、原件哈希正确、计数总和吻合、全部见证通过原始立方和后，才生成整编号证书。`work/thue_retries/*/*_fullbalancedsplit.txt` 的 `BALANCED_SPLIT_CERTIFICATE` 行指向相应 JSON；`validate_certificate()` 重读全部原件，不能只检查合成 `SEARCH_OK`。
- `certificates/balanced_split_3539761.json`：3539761 的 23 分支完整坏数证明，`base=60,strong=23,ne=494,after=3`，所有分支无解。三个最后候选 $`D=8,343,2744`$ 的 GP 时间约 **977.519、994.894、997.292** 秒。先前 1800 秒整编号超时不是基线或分类证明。
- `certificates/balanced_split_3.json`：正例 $`D=3`$ 分支的见证 `(3,3,6)`，直接验证 $`S(3,3)=216`。早期元组/列表序列化不一致曾导致拒绝发证，修正后原件不变；不能把该正例重复计为新增好数。`validate_balanced_split_certificates()` 统一复核所有此类证据。
- `certificates/big_rank_queue_ax_supplement.json`：第 27 批全部 16 项目前均有完整证明，3548049 的原始 900 秒超时保留，后续主搜索证明单独登记。
- `certificates/big_rank_queue_aw_supplement_v2.json`：第 26 批补充报告的新版本，3539761 由完整分支合成闭合；初版 `big_rank_queue_aw_supplement.json` 的未决状态不覆盖。固定使用 v2 的审查入口避免旧进程改写旧版。
- `certificates/prefix_3558000_audit.json`、`prefix_3558000_n.txt`：完整认证 **3,586,094**、连续前缀 **3,558,000**，当时首缺口 3558001，冲突为零。前缀 SHA-256 为 `f6c18caa311fcc0f8a553dfdc9a7398fbd214e2cb2ef5e52b1a082e6239e1368`，收集 SHA-256 为 `914718a8d2a871f18a7071834460e85d1454874c37826aae4af7f6875415a75d`，此次混合收集约 **296.382** 秒。非立方好数及解仍为 23 和 26。
- `scripts/regression.py`、`work/full_regression_balanced_split.log`：常规回归同时检查 `n=3` 的正例见证和 3539761 的 23 分支证明；本次完整 `make smoke` 实际通过，末状态为 `ALL_PARI_REGRESSIONS_PASSED`。


- `experiments/run_balanced_branch_queue.py --resume`：对已有完整分支重新验证后跳过，中断输出移入 `work/balanced_incomplete/` 并保留哈希；队列报告不可变写入。`balanced_branch_resume_preserves_evidence` 在常规回归中检查真实正例，原证书哈希不变。
- `certificates/K1452_3577727_experiment.json`、`family_3577727_class_check.json`、`K1452_3577727_class_source.json`、`descent_3577727_family.json`：$`\delta=44`$ 类由 $`K=1452`$ 空表排除，整编号约 **68.324** GP 秒，`newly_certified=true`，没有完整基线加速比。
- `certificates/big_rank_queue_ba_review.json`、`big_rank_queue_ba_supplement.json`：ba 的 3577727 类级补证通过，3574745 的 `current_unresolved=true` 保留，不能用其他项目的完成推断该编号为坏数。


- `certificates/progress_3539760_review.json`：3539760 的完整专项审查已实际通过，包含大秩零双路径、各队列、K5787963、正例及 23 分支合成证书。状态为 `PROGRESS_REVIEW_OK_NOT_A_RANGE_CLASSIFICATION`，不代替最终发布审查。


- `certificates/balanced_split_3558001.json`：172 个必要分支的完整坏数证明，`base=343,strong=172,ne=1233,after=3`，没有解。56 份原件复核后恢复，两个中断分支保留并重证，所有原件都由合成器重新读取。
- `work/balanced_branch_queue_N.json` 的 `group_size`、`D_values`：多个分支可在同一 GP 进程内完成，但每组仍只有 `PARTIAL_OK`。`validate_group_branch()` 检查列表、组大小、日志、解和计数；所有组无重叠覆盖扫描后才允许合成。
- `certificates/balanced_3574745_group8_after0.json`：8 个 `after=0` 分支，`ne=154`，GP 时间比 **7.9118942731277535**，墙钟比 **7.8093908968220065**。`balanced_3574745_group8_mixed.json` 含困难候选，两个比值分别为 **1.4435920437423304** 和 **1.5509446285193542**。二者都不是整编号证书。
- `work/rejected_balanced_3574745_group8.txt/.log`、`balanced_3574745_group8_rejection.json`：误含其他编号 $`D`$ 的组输出，被覆盖检查拒绝并保留，不用于分类。
- `certificates/big_rank_queue_ay_supplement_v3.json`：ay 的两个原始超时项现已全部具有完整证明，3558001 来自 172 分支合成，3559233 来自主搜索。v1、v2 的未决状态不回写。
- `certificates/big_rank_queue_bb_supplement_v2.json`、`big_rank_queue_bc_supplement.json`、`big_rank_queue_bd_supplement.json`：bb 的两个超时项、bc 的一个超时项均已有主搜索完整证明；bd 的 16 项原始证明全部完成。原始超时与后续证明分开保存。


- `certificates/prefix_3599230_audit.json`、`prefix_3599230_n.txt`：完整认证 **3,617,855**、连续前缀 **3,599,230**，当时首缺口 3599231，冲突为零。前缀 SHA-256 为 `d8d3558e29fa58e40114913689f3c508e38b2e171871768c0ba5d59116a5c3da`，收集 SHA-256 为 `70c0dcf3106745f6530f107b3c49a1626fcb1acd8bd601f08dc1aaaddd783b41`，对应 `work/checkpoint_after_balanced_split_3558001_3599230.json`。此次混合收集约 **445.850** 秒，非立方好数及解仍为 23 和 26。


- `certificates/prefix_3607630_audit.json`、`prefix_3607630_n.txt`：完整认证 **3,626,480**、连续前缀 **3,607,630**，当时首缺口 3607631，冲突为零。前缀 SHA-256 为 `5cc7f258140f43caf01f9742c38e706b05c38bc5109fa5ecd7cfd1f819b06128`，收集 SHA-256 为 `e257e64fa896b973636be327c36d26d01b42cd73515580197baefd5f9e97ac07`，对应 `work/checkpoint_after_3601681_3607630.json`。此次混合收集约 **136.825** 秒，非立方好数及解仍为 23 和 26。


- `certificates/prefix_3615082_audit.json`、`prefix_3615082_n.txt`：完整认证 **3,630,562**、连续前缀 **3,615,082**，当时首缺口 3615083，冲突为零。前缀 SHA-256 为 `cd931b0e2691e15cd4885471a22209688e58324d5165419fdf51acfb3559ae68`，收集 SHA-256 为 `492ddf490edce4743ca607cb233ac06000ce5805cd06a51341ac3ea59b427451`，对应 `work/checkpoint_after_bf_3615082.json`。此次混合收集约 **221.647** 秒，非立方好数及解仍为 23 和 26。


- `certificates/prefix_3615220_audit.json`、`prefix_3615220_n.txt`：完整认证 **3,634,283**、连续前缀 **3,615,220**，当时首缺口 3615221，冲突为零。前缀 SHA-256 为 `baf6d76081fdf31cd818f262085bd2e383da8b8d26883a3827f475668b0e5b42`，收集 SHA-256 为 `be51eeecb5b2073e590c55e4aac48bdf7996c71b480763156a644a5416826006`，对应 `work/checkpoint_after_bg_3615220.json`。此次混合收集约 **153.048** 秒，非立方好数及解仍为 23 和 26。


- `certificates/prefix_3621440_audit.json`、`prefix_3621440_n.txt`：完整认证 **3,638,844**、连续前缀 **3,621,440**，当时首缺口 3621441，冲突为零。前缀 SHA-256 为 `8c2f697cd72100cbb78758c23e4e0cc08b523bfac3ad89ac308f7b08b7b49d06`，收集 SHA-256 为 `940260dd74ef36f2b231a8c6ddd1a950900a239bdbe3e6c0488fa94f2071bac3`，对应 `work/checkpoint_after_bh_3621440.json`。此次混合收集约 **219.833** 秒，非立方好数及解仍为 23 和 26。


- `certificates/prefix_3624640_audit.json`、`prefix_3624640_n.txt`：完整认证 **3,642,342**、连续前缀 **3,624,640**，当时首缺口 3624641，冲突为零。前缀 SHA-256 为 `1ba7ae896a33561d413a0c910af493098d14ae855abeaca2c574e2bdd7af638c`，收集 SHA-256 为 `24407346657eda82167f186b584d077e9186230db49ed6db7d1d92a8709f28be`，对应 `work/checkpoint_after_bh_complete_3624640.json`。此次混合收集约 **122.475** 秒，非立方好数及解仍为 23 和 26。


- `certificates/mordell_K20766483_integral.json`、`mordell_K332263728_integral.json`：3624641 新使用的两条完整 Mordell 整点表。前者为精确秩 1、饱和指数 1 的空整点集；后者只有两个整点 $`(3508,\pm206972)`$，均不能合法回代。原始 Sage 输出和 SHA-256 由 `curve_pair_3624641.json` 绑定。
- `certificates/curve_pair_3624641_regression.json`、`../experiments/regress_curve_pair_3624641.py`：前 1000 个编号的 11 组解及 23 个非立方好数的 26 组解回归，包含原始输出和日志哈希，不改变生产固定表。
- `certificates/family_3624641_class_check.json`、`descent_3624641_family.json`、`K20766483_3624641_experiment.json`：三个困难类的逐点排除、整编号新路径和旧主搜索基线。旧路径 1048.350 秒、`after=3`，新路径 86.594 秒、`after=0`，单例 GP 时间比 **12.10649698593436**，`newly_certified=false`。
- `certificates/curve_pair_3624641_class_provenance.json`、`../experiments/bind_curve_pair_3624641.py`：绑定三个 $\delta$ 的完整诊断。除三个整点表排除外，还核验 $`K=2307387,3,432,27`$ 四类的精确秩零和挠点回代，原始部分文件不冒充整编号证明。
- `certificates/curve_pair_3624641_correction.json`、`../work/audit_corrections/`：记录 `after` 语义审查及元数据更正。非零 `after` 不等于未决，完整性仍须匹配结束标记、干净日志和无精确求解错误。错误的 `newly_certified=true` 元数据被隔离并保留哈希，原始证明不变。
- `scripts/review_project.py` 的 `validate_curve_pair_3624641()`、`../experiments/review_progress.py`：统一复核两条曲线、类来源、双路径、全部已知解回归及校正记录；`certify_targeted_n.py --extra-curve` 和 `build_joint_target.py --extra-curve` 会先把路径转为经过哈希验证的曲线记录，不把路径对象误当作记录字典。
- `certificates/prefix_3631918_audit.json`、`prefix_3631918_n.txt`：完整认证 **3,662,397**、连续前缀 **3,631,918**，当时首缺口 3631919，冲突为零。前缀 SHA-256 为 `6c51d53f88d0e9c1c64f35a256cf101f192d60511f76fe8301c5dad33975d4bf`，收集 SHA-256 为 `e81d95c7da9e26a5113d6b3a970e60b3c68367ed840e8f19fb49154f9938578c`，对应 `../work/checkpoint_after_curve_pair_3624641_3631918.json`。此次混合收集约 **214.121** 秒，非立方好数及解仍为 23 和 26。


- `certificates/descent_3631919_targeted_solver.json`、`../work/thue_retries/000363/3631919_fullTargetedSolver.txt`：3631919 的通用完整坏数证明，`base=83,strong=60,ne=393,after=0`，GP 时间 **186.711** 秒，没有解，没有使用新增整点表，`newly_certified=true`。覆盖扫描 `balanced_candidate_scan_3631919.json` 仅为独立筛选记录，不替代此证明。
- `certificates/prefix_3633152_audit.json`、`prefix_3633152_n.txt`：完整认证 **3,669,496**、连续前缀 **3,633,152**，当时首缺口 3633153，冲突为零。前缀 SHA-256 为 `479d5576ab2c7365c860636f6609a4812fff51a2a2d7a5d9abfb39f62cecd173`，收集 SHA-256 为 `f2df0fcd974e20de82b88375876fc7e77279005736b73d36dbd4f3339b683284`，对应 `../work/checkpoint_after_3631919_3633152.json`。此次混合收集约 **190.025** 秒，3631918 快照不回写。
- `../work/big_rank_queue_bj_16.json`、`gap_selection_bk.json`：较早 bj 的 16 项已经全部具有完整来源；新选择报告使用 bk 名称，已有文件不可覆盖，不能把冲突中止解释为数学求解失败。


- `certificates/big_rank_queue_bi_supplement_v2.json`：bi 的版本化补充验收。原始 `big_rank_queue_bi_supplement.json` 仍保留 3624641 的未决状态，v2 单独绑定 `3624641_fullFamily20766483.txt` 的后续完整证明，`supplement_finished=true`、`unresolved_after_supplement=[]`。
- `certificates/big_rank_queue_bj_review.json`、`big_rank_queue_bj_supplement.json`：较早 bj 的全部 16 项均有完整来源，原始统计为 8 个新认证、4 个完整对照、4 个已有证明，零未决、零待补类证书。
- `scripts/review_project.py` 的 `validate_big_rank_queue_bi_v2()`、`validate_big_rank_queue_bj()` 及 `experiments/review_progress.py`：复核上述版本化报告；新前缀仍不替代最终千万全量审计。


- `certificates/ordinary_8192_family_3650401.json`、`descent_3650401_targeted_solver.json`：普通 `src/thue_crt.gp` 在 8192 位精度下的完整坏数证明，`base=479,strong=65,ne=11121,after=3`，GP 时间 **645.571** 秒，没有解，三个候选均已精确求解。`validate_high_precision_3650401()` 已注册。
- `certificates/incomplete_curves_3650401.json`：$`K=611816841648`$ 和 $`K=5756584663066032`$ 的 1200 秒未完成记录。没有完整生成元、饱和基或整点集，均不参与分类，且明确指向独立的高精度完整证明。
- `certificates/big_rank_queue_bk_review.json`、`big_rank_queue_bk_supplement.json`：bk 全部 16 项目前都有完整证明。原始 2 个未决项分别由 8192 位普通 Thue 和主搜索补齐，原始状态不改写。
- `certificates/review_progress_parallel_bj_bk.json`：串行与双线程的完整复核结果一致，时间分别为 **302.672** 和 **299.781** 秒，比值仅 **1.009645**，不作为加速部署依据。进程对照另存于独立文件。
- `certificates/prefix_3655120_audit.json`、`prefix_3655120_n.txt`：完整认证 **3,689,588**、连续前缀 **3,655,120**，当时首缺口 3655121，冲突为零。前缀 SHA-256 为 `5f27c44ec907628b2fbedac9fbc9e4403bd2ed69fe18b2eb5b46533480cf9ba1`，收集 SHA-256 为 `3cce2038cf732ae3318c38451dc9b7cb6ccf3ed75e10a8a0ab137adf08db080b`，对应 `../work/checkpoint_after_3653889_3655120.json`，混合收集约 **188.507** 秒。
- `certificates/descent_3653889_targeted_solver.json`：3653889 的通用完整坏数证明，`base=175,strong=100,ne=2649,after=0`，GP 时间 **208.583** 秒，没有解，未使用新增整点表。


- `certificates/review_progress_process_bj_bk.json`、`../experiments/process_operations.py`：双进程与串行均完整重复全部检查，结果和顺序一致，墙钟约 **155.111** 对 **306.268** 秒，比值 **1.974507**。`validate_review_progress_backends()` 同时检查线程低收益记录和进程收益，不把局部比值外推到全区间。
- `experiments/review_progress.py`、`profile_progress_review.py`：提供显式 `--workers`、`--backend`、`--out`。进程模式只并行独立验证，父进程保持结果顺序，异常不生成通过报告；共享基础审查的 `bi` 先串行执行，默认仍为单线程。
- `certificates/prefix_3656192_audit.json`、`prefix_3656192_n.txt`：完整认证 **3,697,131**、连续前缀 **3,656,192**，当时首缺口 3656193，冲突为零。前缀 SHA-256 为 `4e380789181aba9d75c047c6e5cf9a2e5f06cad27e3a5501777e0985cd3b32ac`，收集 SHA-256 为 `c6e622a01bdcfc864ffe0a6a58bc0439db1450d05cb78e14679981992806442b`，对应 `../work/checkpoint_after_3655121_3656192.json`，混合收集约 **169.759** 秒。
- `certificates/descent_3655121_targeted_solver.json`：3655121 的通用完整坏数证明，`base=337,strong=337,ne=9207,after=0`，GP 时间 **290.674** 秒，没有解，未使用新增整点表。


- `experiments/review_queue_supplement.py` 的 `historical_incomplete()`：对原始未完成补充报告核验队列、基础审查、哈希、原始计数和原始未决类，然后原样返回，禁止用当前证明覆盖历史。新版 v2 仍检查当前完整来源；真实 `bi` 已验证通过。
- `scripts/regression.py` 的 `historical_incomplete_supplement_immutable`：模拟当前证明已经存在的情况，确认旧未决报告不被重算；`full_regression_historical_supplement.log` 保存完整回归。
- `certificates/big_rank_queue_bi_supplement.json` 与 `big_rank_queue_bi_supplement_v2.json`：分别保存原始未决历史和后续完整证明，不互相覆盖。`work/profile_progress_3656192_process4.log` 记录首次不可变冲突，`profile_progress_3656560_process4.log` 记录修复后的完整审查。
- `certificates/prefix_3656560_audit.json`、`prefix_3656560_n.txt`：完整认证 **3,701,833**、连续前缀 **3,656,560**，当时首缺口 3656561，冲突为零。前缀 SHA-256 为 `e82bb4a768647cf80fae563e4b6f770fdc2b6c691108251fa3a49913f499651e`，收集 SHA-256 为 `c0b81e9df2fe8df7590baf4aa4c47c7f7ac4f4ba63e47ab548a743e0f4c0a643`，对应 `../work/checkpoint_after_3656193_3656560.json`，混合收集约 **217.311** 秒。
- `certificates/descent_3656193_targeted_solver.json`：3656193 的通用完整坏数证明，`base=93,strong=41,ne=1079,after=0`，GP 时间 **182.557** 秒，没有解。


- `certificates/descent_3656561_targeted_solver.json`：3656561 的通用完整坏数证明，`base=347,strong=147,ne=6141,after=0`，GP 时间 **356.598** 秒，没有解，未使用新增整点表。
- `certificates/prefix_3657920_audit.json`、`prefix_3657920_n.txt`：完整认证 **3,707,072**、连续前缀 **3,657,920**，当时首缺口 3657921，冲突为零。前缀 SHA-256 为 `0ac4ca44e15363f2de0c594f9763e5ee83935e276128e927ec9166ebc516de38`，收集 SHA-256 为 `31f176a86a1bef9797d5be5f8b0c156bbd150d184cc7267c20c95d0e628c0f14`，对应 `../work/checkpoint_after_3656561_3657920.json`，混合收集约 **170.174** 秒。
- `work/full_regression_historical_supplement.log`：完整 `make smoke` 已通过，内部计时 **484.153** 秒，`historical_incomplete_supplement_immutable=true`，覆盖历史未决报告不可变语义、全部求解器和正反例。


- `certificates/prefix_3664720_audit.json`、`prefix_3664720_n.txt`：完整认证 **3,710,563**、连续前缀 **3,664,720**，当时首缺口 3664721，冲突为零。前缀 SHA-256 为 `840c9ff2038979bcf6d59936adb20d269f527bea36b0965159991ad232031add`，收集 SHA-256 为 `252b473178e6826ae09dd5f2a18c68b97ceae7d54eb1d289807d4c365ef5b61d`，对应 `../work/checkpoint_after_3657921_3664720.json`，混合收集约 **221.736** 秒。
- `certificates/descent_3657921_targeted_solver.json`：3657921 的通用完整坏数证明，`base=255,strong=255,ne=2067,after=0`，GP 时间 **202.988** 秒，没有解，未使用新增整点表。
- `work/gap_selection_bl.json`、`big_rank_queue_bl_16.json`：后续 16 个真实缺口的调度记录。选择约 **2.031** 秒，求解前再次检查已有证明；选择或运行状态不是分类证明，只有逐项完整输出才可入库。


- `certificates/prefix_3672046_audit.json`、`prefix_3672046_n.txt`：完整认证 **3,714,976**、连续前缀 **3,672,046**，当时首缺口 3672047，冲突为零。前缀 SHA-256 为 `89133673fd054df6cdc95a32c317bdadfa4fed3cab78ee4f2ee70b9835610de0`，收集 SHA-256 为 `25998809c5bf56aa8e6bc05cc5db398357b93172812bd07da586b0f7a1f783aa`，对应 `../work/checkpoint_after_bl_first8_3672046.json`，混合收集约 **154.700** 秒。
- `work/big_rank_queue_bl_16_driver.log`：bl 已有 8 个编号以 `complete_archived` 归档，均为新认证；其余继续求解。后续 3672047 的完整证明也属于下一次收集，不回写本快照。


- `certificates/progress_3656560_review.json`：四进程 3656560 专项审查已通过，状态为 `PROGRESS_REVIEW_OK_NOT_A_RANGE_CLASSIFICATION`，墙钟约 **2128.144** 秒，SHA-256 为 `92a49b230e1bd06e59c45e499f96c1c05177ab9a265e80d70f7fb67aba035074`。`work/review_after_process_3656560.log` 记录发布级 `make review` 缺少最终索引，不能生成虚假部分索引替代。
- `certificates/prefix_3677184_audit.json`、`prefix_3677184_n.txt`：完整认证 **3,716,136**、连续前缀 **3,677,184**，当时首缺口 3677185，冲突为零。前缀 SHA-256 为 `c29b78b326b9d4c08e4f5c3f64799f464ca2f92b1f8ffd737274b93c3372594a`，收集 SHA-256 为 `20eb9adbb389e76d3774e4433a65d45e7fe0fdee79b023af5743214c6ee18536`，对应 `../work/checkpoint_after_bl_12new_3677184.json`，混合收集约 **129.851** 秒。
- `certificates/mordell_K89832677808_integral.json`、`K89832677808_family.json`：精确秩 1、平凡挠群、饱和指数 1、完整空整点集，严格排除 3677185 的 $`\delta=8`$ 类。`targeted_family_3677185_rank_evidence.txt` 是不可变秩和类来源快照。另一个 $`\delta=3`$ 类不由该表覆盖，整编号证明仍必须另行完成。
- `work/big_rank_queue_bl_16.json`：bl 原始 14 个新归档、1 个已有证明、1 个 900 秒超时，不能把超时项写成坏数；后续独立曲线和整编号证明须单独归档。


- `certificates/mordell_K89832677808_integral.json`、`mordell_K808494100272_integral.json`：两条精确秩一曲线，平凡挠群、饱和指数 1、完整空整点集。前者排除 $\delta=8$ 类，后者同时排除 $\delta=3,24$ 类。第二条曲线的生成元来自 `work/K808494100272_effort.txt` 的高强度 PARI 输出，Sage 饱和与整点枚举独立完成。
- `certificates/K89832677808_K808494100272_family.json`、`K89832677808_K808494100272_regression.json`：双曲线实验求解器、源码和回归。前 1000 个编号的 11 组解与全部 26 组非立方解一致，生产固定表保持 18 条，实验曲线合计 108 条、126 条表项。
- `certificates/descent_3677185_family.json`、`K89832677808_3677185_experiment.json`、`family_3677185_class_check.json`：3677185 的完整坏数证明，`base=903,strong=295,ne=8124,after=0`，GP 时间 **46.271** 秒，没有解，`newly_certified=true`，没有完整基线加速比。
- `work/targeted_family_3677185_rank_evidence.txt`、`targeted_K89832677808_3677185_rank_evidence.txt`：原通用超时及第一次单曲线超时各自的不可变秩和类来源快照，避免后续写入改变证据哈希。
- `certificates/big_rank_queue_bl_supplement.json`：原始 bl 的 14 个新归档、1 个已有证明和最后 3677185 的完整证明，全部 16 项当前均有完整来源，原始超时不改写。
- `scripts/review_project.py` 的 `validate_curve_pair_3677185()`：同时核验双曲线、三个类、空整点集、原始输出、回归和 bl 补充报告，并明确检查两条空表输出次数为 1 和 2。


- `certificates/prefix_3685998_audit.json`、`prefix_3685998_n.txt`：完整认证 **3,734,830**、连续前缀 **3,685,998**，当时首缺口 3685999，冲突为零。前缀 SHA-256 为 `e0e8d4f5a498ab5715546c709b3bb33d0a07dbc9c164d22ef54eb5e34247386f`，收集 SHA-256 为 `39826a48a1b63b11d51034a4004a33e375cdd16b31f4fc183b010defa0a290d6`，对应 `../work/checkpoint_after_curve_pair_3677185_3685998.json`，混合收集约 **341.592** 秒。
- `certificates/big_rank_queue_bl_supplement.json`：bl 全部 16 项现有完整证明，原始 14 个新归档、1 个已有证明和 1 个超时状态保留，后续 `fullFamily89832677808.txt` 作为 3677185 的合法证明。
- `work/big_rank_queue_bm_16_driver.log`：bm 已有 3686159、3686801、3689519 三个新归档；首缺口 3685999 和其他项继续求解，不能用部分完成推断批次或全区间完成。


- `work/full_regression_curve_pair_3677185.log`：包含双曲线 3677185 的完整 `make smoke` 已通过，内部回归计时 **684.314** 秒，墙钟约 **686.943** 秒。`curve_pair_3677185_complete_badness` 返回 `CURVE_PAIR_3677185_COMPLETE_BADNESS_AUDIT_OK`，同时保留全部旧求解器、正反例、历史未决报告和高精度检查。


- `certificates/prefix_3690960_audit.json`、`prefix_3690960_n.txt`：完整认证 **3,739,346**、连续前缀 **3,690,960**，当时首缺口 3690961，冲突为零。前缀 SHA-256 为 `090aa51a4d9b266da3a2df4481924cc251a8d3fd0651010516fdcbf399fb6b2a`，收集 SHA-256 为 `066040fb03ff82af66b1d34eea690d80948485c465d8b8f7a34599304fc67eef`，对应 `../work/checkpoint_after_bm_first12_3690960.json`，混合收集约 **235.679** 秒。
- `work/big_rank_queue_bm_16.json`：bm 的 13 个新归档、2 个已有证明和 1 个 900 秒超时，不能把队列结束解释为 16 项全部判坏。
- `work/targeted_family_3690961_rank_evidence.txt`：3690961 的不可变类来源与秩证据。`rank_curve_effort.gp` 对三条曲线执行高强度精确秩计算；高精度饱和、整点枚举和 Heegner 尝试仍需分别完成，不能用部分结果替代整编号证明。


- `certificates/mordell_K994602082101861168_integral.json`：PARI 精确秩 2 和两个独立点，8192 位 Sage 饱和指数 1，完整空整点集，严格排除 3690961 的 $\delta=13$ 类 $`(3,3,3690961,3)`$。`work/incomplete_outputs/K994602082101861168_precision38.log` 保存首次精度失败，不参与证明。
- `work/rank_K40869579310563_effort100.txt`：强度 100 后仍为秩界 0–2，不能排除类。`rank_K110511342455762352_effort100.log` 仅为 600 秒超时，`K110511342455762352_heegner.log` 为栈溢出，均没有生成元或空集证明。
- `work/balanced_candidate_scan_3690961.json`：完整 107 分支覆盖扫描，`base=236,strong=107,ne=1670,after=3`，不是分类证明。`run_balanced_branch_queue.py --group-size 8` 的当前 8 个完整组保留原始 `PARTIAL_OK`，全部组未完成前不合成整编号证明。


- `certificates/progress_3685998_review.json`：四进程 3685998 专项审查通过，状态为 `PROGRESS_REVIEW_OK_NOT_A_RANGE_CLASSIFICATION`，墙钟约 **2334.802** 秒，SHA-256 为 `8ec0d0ca3a86b20c1d739b7ee94b885efcf2fbccb7124312c0bd35927cdf3d0f`。其中 `validate_curve_pair_3677185()` 通过，不能将该前缀通过误写为 3690961 已判坏。
- `work/rank_K110511342455762352_effort1000.txt/.log`：强度 1000 搜索在 600 秒上限结束，没有生成元或空集证明，未用于分类。$`D=2197`$ 的独立精确 Thue 求解仍需完成。


- `certificates/balanced_split_3690961.json`：107 个必要分支、14 个分支组的完整坏数证明，SHA-256 为 `4991f6f47e696872e12b7048ff8817f81bab6520f6e45caa33355a7e3d915f76`。`validate_certificate(3690961)` 返回 `BALANCED_SPLIT_AUDIT_OK`、`newly_certified=true`。
- `work/thue_retries/000369/3690961_fullbalancedsplit.txt`：整编号 `SEARCH_OK 3690961 base=236 strong=107 ne=1670 after=3 time=3328623`，匹配 `CHUNK_FINISHED`，没有解。`time` 是各组 GP 时间之和，不是墙钟。
- `work/balanced_group_3690961_D8_last2730.txt`：首组 8 个分支完整输出，`ne=66,after=2`，两个候选已精确求解。`work/balanced_branch_queue_3690961.json` 明确 `complete_branches=107`、`unresolved=[]`，但仍由 `certify_balanced_split.py` 负责整编号合成。
- `work/rank_K110511342455762352_effort1000.txt/.log`、`K110511342455762352_heegner.log`：缺生成元和栈溢出只保留为失败历史，不参与最终坏数证明。秩二空整点集 `mordell_K994602082101861168_integral.json` 是独立完成的附加证据。


## 立方根缺陷复核与目录放行记录

以下状态用于区分缺陷扫描、分支证明、整编号证明和整个证据目录的放行，不能互相替代。

- `MORDELL_CUBEROOT_FIX_REGRESSION_OK`：修复版通过合法 $`r=2`$ 回代案例及既有真实解回归，只证明修复逻辑通过检查，不表示历史前缀已复核。
- `CUBEROOT_DEFECT_SOURCE_SCAN_NOT_A_CLASSIFICATION`：当前索引中需要复核的来源和分支清单，含 `index_rows`、`source_files_requiring_branch_review`、`closed_descent_branches` 和 `branches_missing_m`。扫描本身不判定好数或坏数。
- `CUBEROOT_ALTERNATIVE_SOURCE_SCAN_NOT_A_CLASSIFICATION`：全部备选完整来源的扫描，避免旧文件以后重新被收集。`n_with_safe_alternate` 表示存在不含相关排除的独立完整来源，不等于所有备选都已复核。
- `CUBEROOT_BATCH_NOT_A_RANGE_CLASSIFICATION`：一批分支的逐编号结果。每个被保留的旧分支必须重新输出参数一致的 `CUBE_DESCENT ... unresolved=[]`。`BRANCHES_REVALIDATED` 只覆盖记录中的分支，不是整编号单独证明；整编号由其原始完整日志与这些分支复核共同支持。
- `WHOLE_INTEGER_REPROOF_REQUIRED`：分支未闭合、参数不一致、日志异常或缺少参数，必须取得新的整编号完整证明或独立安全替代来源。该状态不表示原编号一定是好数或坏数。
- `COMPLETE_CUBEROOT_PROOF`：修复版整编号 `SEARCH_OK`、唯一匹配的 `CHUNK_FINISHED`、干净日志及合法解集均通过后的证明。证书必须绑定求解器和文件 SHA-256。
- `COMPLETE_INDEPENDENT_BALANCED_PROOF` 与 `COMPLETE_INDEPENDENT_ORDINARY_PROOF`：不经过相关下降回代的独立整编号证明。它们也必须满足完整成功语义，不接受 `THUE_ERROR`、`N_ERROR` 或 `SEARCH_UNRESOLVED`。
- `CUBEROOT_FINALIZATION_PLAN_NOT_A_CLASSIFICATION`：实际隔离前的来源选择和未决清单。`unresolved_n` 非空时禁止 `--apply`。
- `CUBEROOT_QUARANTINE_NOT_A_CLASSIFICATION`：未选中的受影响旧件的原始路径、隔离路径、SHA-256 和原因。隔离不是删除历史，也不是数学分类。
- `CUBEROOT_REVALIDATION_COMPLETE`：所有当前和备选完整来源已处理、未决项为零、受影响旧件已隔离并全量重建收集后的目录放行。`collection_sha256` 必须匹配当前 `work/collection.json`；后续新证据改变收集后须重新放行，不能沿用过期哈希。

主分支最终共有 `639513` 份来源直接通过，备选复核有 `5515` 份通过。放行计划最初剩余 65 个整编号，而不是扫描或分支数量。原 63 个优先重证中 61 个已完成，`4000065`、`4000751` 的默认精度失败不用于判坏。收集器、主调度、分组调度和 GPU 恢复均检查放行状态；过期放行同样拒绝。


## 理想/CRT 互素性证书与统一合并格式

`IDEAL_GCD_SPLIT_CERTIFIED` 表示整编号的必要分支已经全部闭合，其中一部分由完整 Thue 求解，最后一部分由理想覆盖、CRT 和互素性排除。以 `4000065` 为例，`thue_solved_branches=36`、`ideal_crt_gcd_branches=1`、总数 `covered=37`；`solutions=[]`，因此该整数为坏数。`whole_integer_certificate=true` 只针对这个整数，`whole_range_classification=false`，不能外推为任何连续区间完成。

分支证书 `certificates/ideal_gcd_4000065_D941192.json` 绑定全部 56 个目标范数理想、56 个代表、204 个分裂素数、唯一幸存代表 98 以及整基 `[1,x,x^2]`。`representatives` 和 `representatives_sha256` 指向完整代数代表缓存；`script`、`raw`、`log_sha256` 和 `source_manifest` 绑定独立重放。它不声称列出全部 Thue 整数解，而是证明不可能有满足原始互素及平方条件的解。任何 `DIRECT_THUE s`、栈溢出或 `e_PREC` 输出都不能替代该分支证书。

整编号正式输出为 `work/thue_retries/000400/4000065_fullDirectSplit.txt`，其中 `ideal_crt_gcd=1` 表示一个分支采用上述互素性证明；文件名中的 `DirectSplit` 不代表最后一个分支也运行了直接 Thue。整编号证书为 `certificates/ideal_gcd_split_4000065.json`，本次证书哈希为 `9cd490b23296fb724ef1bde12a1914bc15e33409beb6d1c2c767a80af3ca00f9`。

目录放行后，`work/cuberoot_clearance.json` 的 `collection_sha256` 必须匹配当前收集。`work/revalidated_prefix.json` 另行记录连续前缀及首个未认证编号，避免把含零散后续项的 `certified_n` 误读为连续覆盖。当前可信连续前缀为 4080046，主目录认证数为 4110023，仍有 23 个好数和 26 组见证，`whole_range_classification=false`。

统一分段报告 `work/global_evidence.json` 使用以下语义：

- `certified_n` 是所有指定证据目录中具有至少一条有效完整证明的不同整数数量，包含零散后续项。
- `certified_intervals` 列出完整证明覆盖的区间；`contiguous_prefix` 从报告 `start` 起逐编号检查，不把分块长度简单相加。
- `unresolved_count` 是报告范围内仍无有效证明的精确数量；部分报告给出 `unresolved_sample`，只有全覆盖时才给出 `unresolved_n=[]`、`complete=true` 和可能的 `whole_range_classification=true`。
- `invalid_or_incomplete_candidates` 保存超时、异常日志或其他失败候选。同一整数另有一条有效证明时，失败候选不会覆盖有效证明；它们仍保留供后续补证，不会静默丢弃。
- 多个有效证明的合法见证取并集，且每组 `$`S(n,k)=y^3`$` 都重新用原立方和校验。`conflicts` 只用于真正的冲突，不把失败重试本身当成数学冲突。
- `global_evidence.tsv` 为每个采用的整数保存来源、原始输出 SHA-256、日志 SHA-256 和状态；`global_evidence.solutions.tsv` 保存并集见证。

历史回归中的 `historical_proof(path,n)` 只负责定位保留在隔离区的旧统计文件，并强制调用 `current_safe_proof(n)` 检查当前安全索引。它不允许旧缺陷文件重新进入收集，也不要求改写历史耗时。当前安全来源仍须通过逐编号完整标记、干净日志和见证复算。


## 倒置下降与可选运行参数

`FULL_INVERTED_DESCENT_CERTIFIED` 表示整编号由允许倒置下降的完整求解器闭合。以 `4202353` 为例，最终字段为 `base=647,strong=429,ne=43854,after=0,inverted=2,time=206501`，原始输出为 `work/forward_cuberoot/thue_retries/000420/4202353_fullInvertedCuberoot.txt`，审计为 `certificates/inverted_4202353.json`。`inverted=2` 是两个成功倒置分支，不是解的数量，也不是跳过其他分支的许可。

`run_cuberoot_reproof.py` 和 `repair_forward_timeouts.py` 的 `--allow-inverted` 会设置 `NOINVERT=0`，允许该路径；未指定时仍使用 `NOINVERT=1`。每条补证记录保存 `allow_inverted`、求解器路径、求解器 SHA-256、精度、原始输出和日志哈希。该选项只改变允许的数学路径，不改变完整性要求。

`IDEAL_GCD_SPLIT_CERTIFIED` 可包含多个理想/CRT分支。以 `9000335` 为例，`thue_solved_branches=61`、`ideal_crt_gcd_branches=1`、`covered=62`，`solutions=[]`，故为坏数。`ideal_gcd_branch_certificates` 是各理想分支证书及哈希的列表，必须与队列的 `excluded_running_branches` 完全一致。`whole_integer_certificate=true` 只针对该整数，`whole_range_classification=false`。

原始成功日志是进度依据，初始化 `status.json` 中的 `main_ok=0` 不能替代原始证明计数。八百万段当前状态已刷新到 176 个完整认证编号；统一索引仍按完整来源和逐编号结果计算，而不是使用调度计数作为证明。


## 不可变快照与乐观检查点合并

`experiments/collect_optimistic_checkpoint.py` 在短锁内为当前索引和见证表建立唯一硬链接快照，随后在原检查点锁之外调用原有 `collect_incremental()`。快照文件时间保持基线时间，保证旧来源的变化仍会进入后续筛选。硬链接只引用同一代内容，不改变原索引，临时快照在扫描后清理。

重新取得锁后，合并器读取最新代并保留其他写入器的有效认证。变化证明须匹配原文及日志 SHA-256；不一致、被移除或失败的来源重新由 `inspect_source()` 验收。空文件或没有完整证明动作的来源明确产生 `invalid_or_incomplete_candidates` 记录，并撤销同源认证。不同来源的有效证明不被无谓覆盖，旧失败记录也不能排除扫描后已经修复的有效证明。

相应报告的 `source_file_validation` 为 `incremental sources are validated against an immutable snapshot; changed candidates are rehashed and revalidated before atomic rebase`。最终仍通过 `commit_checkpoint()` 原子替换报告及分代索引，并由 `validate_checkpoint()` 检查计数、前缀、区间、见证和哈希。该并发方式不引入新的数学证明类型，也不把调度器状态当成范围证书。

`experiments/collect_supplementary_evidence.py` 的后续增量进程默认采用此路径；`--no-optimistic` 恢复整段持锁旧路径。启用时间和源码哈希见 `work/optimistic_checkpoint_default_enabled.log`，竞态测试和生产并发记录见 `docs/reproduction.zh-CN.md` 第8.288–8.289节。


## 提交后的锁外复验快照

`validation_snapshot()` 在当前代原子提交后，为报告、索引及见证表建立另一组唯一硬链接。`validate_snapshot()` 在释放检查点锁后，对该固定代执行完整 `validate_checkpoint()`，随后清理临时路径。后续写入器可以提交新代，旧代原索引被删除也不影响正在进行的复验；返回值仍记录被验证的代际、计数、前缀和完成状态。

锁外复验不省略来源结构、区间、计数、哈希或立方和见证检查，也不把复验时的最新全局报告混入旧代结论。验证失败仍按原错误处理抛出。候选合并、乐观合并和常规全量/增量入口均使用该机制。`validation_snapshot_survives_later_commit` 检查后续提交后的旧代可验证性，`candidate_validation_runs_outside_lock` 以非阻塞锁检查证明复验时锁已经释放，详见 `docs/reproduction.zh-CN.md` 第8.290节。


## 源文件存在性的并行检查

`validate_checkpoint(report_path, check_source_files=True, workers=64)` 将来源按4096条一批交给线程池检查，任一缺失路径仍以 `FileNotFoundError` 拒绝。`validate_snapshot()` 转发相同的 worker 数。批次并行只改变元数据查询方式，不放宽索引结构、区间、前缀、计数、哈希、原始立方和见证或完成状态要求。

串行全量审计耗时约 **1787.631** 秒，64 worker 的并行审计函数耗时约 **600.953** 秒，本次时间比约 **2.975**；代际和系统负载不同，不作为固定加速比。详见 `work/global_evidence_full_snapshot_audit.log`、`work/global_evidence_parallel_snapshot_audit.log` 和 `docs/reproduction.zh-CN.md` 第8.294节。

## 候选观察中的指纹去重不是新证据类型

`collect_candidate_checkpoint.py --watch` 使用 `(resolved_path, sha256)` 作为运行时指纹，避免未变化的完成证明在每次轮询中重复进入整份索引合并。该指纹只用于减少重复工作，不是证书、证明哈希的替代物，也不进入 `global_evidence` 的证明语义。任何首次出现或内容变化的候选仍须经过 `inspect_source()`、原始立方和见证复核、日志检查、冲突检查和原子提交。

`seen` 仅是当前观察进程的内存集合，进程重启后首轮会重新复验全部候选。合并后重新计算指纹，文件在合并期间变化时下一轮仍会处理。`rejected_candidates` 返回列表只含当前批次的失败，历史失败另存于检查点的 `invalid_or_incomplete_candidates`；去重按当前来源区分，当前候选失败不把该来源加入已处理集合，历史无关失败不会阻止其他来源去重。候选路径先通过项目根目录约束，外部路径在任何哈希读取之前拒绝。无论是否命中去重，统一索引中的 `source`、`sha256`、`log_sha256` 和 `status` 都仍按原格式保存。

300秒轮询只增加有界汇总延迟，不改变上述验收语义。最终范围完成仍必须来自最新完整检查点，而不是观察进程存在、调度报告完成计数或指纹集合大小。实现和回归边界见 `docs/reproduction.zh-CN.md` 第8.382节。


## 格式4：只读基段、不可变追加段与撤销记录

当前生产检查点 `work/global_evidence.json` 使用 `checkpoint_format=4`。迁移时的格式2完整索引被保留为 `base_index`，其路径、SHA-256和行数不再随普通合并改变。每次新提交将新增或撤销记录写入 `segments/` 下的不可变小段；检查点记录段路径、逐段SHA-256、行数、当前代际和提交顺序敏感的 `evidence_chain_sha256`。链根由基段哈希以及按顺序排列的段哈希、行数共同确定，交换段顺序会得到不同链根。

写入顺序仍保证崩溃安全：先完整写入并同步新段，检查其记录，再原子替换检查点。提交前崩溃留下的未被引用段只是孤儿，不计入认证。编号失效时不删除旧证据，而是追加 `RETRACTED n`；该记录的来源必须与当前认证来源一致。恢复有效证明时再追加新记录。最终认证集合按基段和各段提交顺序重建，不能只读取基段或最后一个小段。

统一验证器在每次提交后遍历基段及全部被引用段，在同一顺序读取中完成SHA-256、UTF-8解码、字段结构、编号顺序、重复、撤销来源和行数检查，再核对认证数、区间、连续前缀、未决数、全部立方和见证、完成状态及链根。`complete=true` 仍只允许在指定范围没有未决编号且无冲突时出现；只有范围为1至10000000且完整时，`whole_range_classification` 才可为真。链根匹配不能替代历史内容审计。

格式4快照固定当前报告、基段、解索引和不可变段列表；后续新段不会改变旧快照的含义。普通合并不重写历史段，但快速跳过已认证编号前仍须确认其历史记录确实存在，不能仅凭文件名跳过。当前或备用来源的证明文件、日志发生变化时必须重新验证。旧格式2全量写入器会拒绝格式4，生产写入器统一使用 `CHECKPOINT_APPEND=1`，避免新旧格式混写。

正式迁移与37份新鲜生产验收见 `work/checkpoint_append_production_migration.json`、`work/checkpoint_append_streaming_first_production_verification.json` 和 `certificates/checkpoint_append_integration.json`。格式只组织证据，不产生数学证明；当前 `complete=false`，未决编号不能因追加链一致而被判为坏数。


## 同来源有效替换、文件消失与段内查找规则

格式4中的“重复”仅指当前来源、证明SHA-256、日志SHA-256、日志存在性和完成状态都未变化的记录。若同一来源的有效内容发生变化，写入器必须追加旧行撤销和新行，而不能只增加去重计数。这样历史证据仍保留旧哈希，当前认证则指向新的有效内容；认证总数不因此增加。

每个段按撤销在前、替代记录在后的顺序保存。查询某编号时，段顺序从新到旧，段内则必须取最后一条匹配记录；不能在遇到该段第一条撤销时就误判编号已经失效。完整验证同样按顺序应用撤销和新行，并要求撤销来源与被撤销的当前来源一致。

候选文件在快照选择后消失不再导致未处理异常。读取失败会关联到文件名所表示的编号：若消失路径就是当前认证来源，则追加撤销并移除相应解；若只是其他备用路径，则仅记录失败候选，保留当前认证。重新出现有效文件后，可以再次追加认证或替代记录。未变化文件即使被强制重验，也只能产生一行接受和一行去重，不得生成替换段。

这些规则由 `work/checkpoint_append_integration_report_v19.json`、`work/checkpoint_append_race_fix_real_replays.json` 和最终全项目回归共同验证。真实备用文件消失时，当前来源与链根保持不变；快照后删除当前来源则正确撤销。相关生产恢复和新鲜验收记录集中在 `certificates/checkpoint_append_integration.json`。


## 最终发布源文件审计与部分试跑的区别

`validate_checkpoint(...,check_source_files=True)` 的源文件参数检查采用路径是否存在；基段和追加段的SHA-256则证明索引及追加链内容未变。这些检查本身不重新读取每个采用证明并复算证明、日志SHA-256，因此不能将其简称为“全部原始文件哈希已复核”。各生产批次仍由各自验收器核对证明及日志，最终发布则需要覆盖整条采用链的独立审计。

`experiments/audit_final_source_hashes.py` 为此提供严格入口。它先保存启动时检查点字节并建立临时固定快照，用 `validate_checkpoint()` 验证基段、追加段、撤销顺序、区间、计数、链根及见证；随后按相同顺序重建当前采用记录，逐条调用 `inspect_source()` 重新解析源证明、检查干净日志，并精确比对编号、来源、证明SHA-256、日志SHA-256、日志存在性和完整成功状态。当前已撤销的来源不作为当前采用证明通过，随后重新加入的合法记录按追加顺序处理。选中来源出现的见证必须属于全局见证集合，全部见证重新用原立方和复核。

部分试跑必须给出 `--allow-incomplete`，并使用 `--max-records` 或 `--tail-records` 之一；两个数量选项不能同时指定，且禁止 `--emit-good-list`。状态只能是 `GLOBAL_EVIDENCE_PARTIAL_SOURCE_AUDIT_NOT_A_WHOLE_RANGE_CERTIFICATE`。`selection=prefix` 表示从采用序列起点选取，`selection=tail` 表示从固定快照末尾选取，`selection_offset` 是跳过当前采用记录的数量；末尾试跑的偏移为 `certified_n-tail_records`。字段 `all_selected_proof_and_log_hashes_verified`、`all_selected_sources_reparsed_with_clean_logs` 和 `all_selected_statuses_match_exactly` 只覆盖 `source_records_rechecked` 指定的实际条数，不代表未检查的采用记录。`checkpoint_unchanged_at_chain_validation` 或 `checkpoint_unchanged_at_completion` 为 `false` 时，报告只描述所保存的旧快照，不描述实时检查点的全部后续变化。批大小按配置值和剩余请求量的最小值截断，不能因末尾剩余量小于批大小而多取记录；正式最终模式不允许这些数量选项。

最终模式不允许记录数上限，要求覆盖1至10000000且无冲突，`complete=true`、`whole_range_classification=true`，并在结束时要求实时检查点仍与起始字节一致。`--emit-good-list` 仅在全部源文件复核通过后，合并立方解、非立方解及 $`(1,1,1)`$，再次复算原立方和，按编号保留最小见证并导出 `data/good_n.txt`、`data/good_witnesses.tsv`、`data/noncube_solutions.tsv`。任何前置断言失败都不能被视为完成或坏数证明。

真实1条及4096条试跑报告分别为 `work/global_evidence_source_audit_pilot_1.json`、`work/global_evidence_source_audit_pilot_4096_v3.json`，其SHA-256为 `eb0000f3e945023253632c4e8e55226406b074b413a54282cfc7637f4d94ad77`、`76f80ec5088762f647ddea3cd268855ace1ac7f6d0c0a2cb600b3f34317614e7`。后者固定快照的认证数为9765914，但只实际复核4096条，这两个数字不能混用。其完成后实时检查点已变化，故该报告绝不能作为最终全区间证书。

导出报告中的 `witness_rows` 是 `data/good_witnesses.tsv` 按编号代表见证的实际行数，`all_witness_rows` 是立方解、非立方解及 $`(1,1,1)`$ 合并后的全部解数；后者不要求全部写入代表见证表。当前两者分别为166和169。字段口径修正版的单条回归报告为 `work/global_evidence_source_audit_pilot_1_export_fields.json`，SHA-256为 `b75236f3c02e4ff02ce75d6a75ca01134056cb2e805f41e1d30abbca2044e7a6`，对应脚本SHA-256 `c4f52d15953efd75dacaec7a08a3c65f6a3de4583bc034258d143bc78c720fe1`；它仍是部分审计，不代表最终导出已经执行。


后续末尾试跑 `work/global_evidence_source_audit_tail_4096_v3.json` 的SHA-256为 `eef709b6c34ccfc7358a9542ac3751866377886c0b10c7a4f99e0eadc9949520`。其固定快照认证9873443、连续前缀9853240、代际 `f5b345c9356d4d389651d2207c16651c`，追加段12336个，`selection_offset=9869347`、`source_records_rechecked=4096`。三个 `all_selected_*` 字段均为真，表示恰好这4096条采用记录通过重新解析、干净日志、状态和证明/日志哈希复核。实时代际在链验证与结束时均继续前进，两个 `checkpoint_unchanged_*` 字段均为 `false`；因此它仍严格属于部分审计，不改变最终模式对完整覆盖及检查点不变的要求。


后续末尾试跑 `work/global_evidence_source_audit_tail_4096_v4.json` 的SHA-256为 `39c331d04c5c0ccb8af79a00ed7d63924d1e9fdf24ae57c2f5a5808e6211c46b`。固定快照认证9901303、连续前缀9895730、代际 `896964231d0a47c69278a470821cc4a4`，追加段12471个，`selection_offset=9897207`、`source_records_rechecked=4096`。三个 `all_selected_*` 字段均为真，表示恰好这4096条采用记录通过重新解析、干净日志、状态和证明/日志哈希复核。两个 `checkpoint_unchanged_*` 字段均为真，但 `complete=false`、`whole_range_classification=false`，所以它仍是部分审计，不能替代最终模式要求的完整覆盖及源文件全量复核。


## 原始链记录与归一化查询记录的接口区别

`iter_records()` 及最终源审计器的 `chain_records()` 产出原始TSV字段，`log_present` 为字符串 `True` 或 `False`，缺失日志哈希为字符串 `None`。`lookup_many()` 和 `lookup_n()` 则在返回查询结果时将 `log_present` 转成布尔值，并把缺失日志哈希转成Python的 `None`。`audit_record()` 接收原始格式，再自行完成上述归一化；不能把查询接口已经归一化的 `log_present=True` 直接与字符串 `True` 比较，否则会产生仅由测试输入类型造成的假不一致。

对 $`9938375`$ 的专项只读测试以原始字符串格式恢复查询记录的字段类型，调用实际 `audit_record()` 后，编号、来源、证明SHA-256、日志SHA-256、日志存在性和 `SEARCH_OK 9938375 cube` 状态均精确匹配。来源为 `work/forward_cuberoot/thue_retries/000993/9938375_fulldescent16.txt`，证明SHA-256为 `699f180934608b4d071d94014543214a3152316c88933548fb01ed28de029bc8`，日志SHA-256为 `909f85ad26d0257eb9b71b0d400f1ddc2c478293b71e0c26d9d24c83f3cfeb05`。该立方分支文件没有内嵌见证，所以返回空见证集；合法性的独立数学检查由完整立方扫描和 `validate_cube_branch()` 提供，不允许把状态字符串本身当作数学证明。

这一测试没有修改审计器、原始证明、日志或见证表，也没有放宽字段比较。详细输入与结果见 `docs/reproduction.zh-CN.md` 第9.307节。


## 源审计v8的固定快照

`work/global_evidence_source_audit_tail_4096_v8.json` 的SHA-256为 `2b7f04f14e4469cae1c3c5dd61ff49de77f2028d3a82218da2a3f3f34629f7cb`。固定快照认证9952519、连续前缀9947448、代际 `58efe84c9ead48fda9e49289abecf9a0`，追加段12679个，链根 `9507049da91c16050f7ba2a9c8306d2c8fead07564d0802613bebf90905bd5de`，`selection_offset=9948423`，实际复核4096条。三个 `all_selected_*` 字段均为真，无新增非立方见证。两个 `checkpoint_unchanged_*` 字段均为假，表示并行生产在审计期间继续追加；该报告仍是部分审计，不能作为最终全区间证书。


## 源审计v9的固定快照

`work/global_evidence_source_audit_tail_4096_v9.json` 的SHA-256为 `469dc552cde25c05bcacf7d00bdfeec6e02434c25ef2791d602378e60766b354`。固定快照认证9962864、连续前缀9957880、代际 `dfa512b7346846aba51b59ce178919d4`，追加段12724个，链根 `d4b9f6d8f35bb1e36b1aa91172d26afafdadb2027d48d65f4d52750b9753fce6`，`selection_offset=9958768`，实际复核4096条。三个 `all_selected_*` 字段均为真，无新增非立方见证。两个 `checkpoint_unchanged_*` 字段均为真，但选中记录仍不足一千万条，故该报告仍是部分审计，不能作为最终全区间证书。


## 源审计v10的固定快照

`work/global_evidence_source_audit_tail_4096_v10.json` 的SHA-256为 `028bd1e4ab0ad3b43f97c32aa48b3f7b2e8012c90a38868ee55868acd3c7cb43`。固定快照认证9968001、连续前缀9964672、代际 `181387bc662c4ad19591341e2722ce1b`，追加段12740个，链根 `abd63098fdbeeb28615838ceb5f0ae44b95c93375b8a371b7b05a7f1d3d400f9`，`selection_offset=9963905`，实际复核4096条。三个 `all_selected_*` 字段均为真，无新增非立方见证。两个 `checkpoint_unchanged_*` 字段均为假，表示并行生产在审计期间继续追加；该报告仍是部分审计，不能作为最终全区间证书。


## 源审计v11的固定快照

`work/global_evidence_source_audit_tail_4096_v11.json` 的SHA-256为 `46883dcd60229486fa3ab8cd42584e6e699790d7d1461ab19282e93b5f540f4b`。固定快照认证9975164、连续前缀9970462、代际 `801265a9c17846f8881d5518d7ccaca1`，追加段12772个，链根 `2216bcf4d73369eb30ec340ee4aea87d373d270c2f971701d041bbb0accd1acd`，`selection_offset=9971068`，实际复核4096条。三个 `all_selected_*` 字段均为真，无新增非立方见证。`checkpoint_unchanged_at_chain_validation=true`，而 `checkpoint_unchanged_at_completion=false`，表示检查点在链验证后才被并行生产追加；该报告仍是部分审计，不能作为最终全区间证书。


## 源审计v12的固定快照

`work/global_evidence_source_audit_tail_4096_v12.json` 的SHA-256为 `51c0a0c67f0fdd9ca96550a5ca784c4bfd08cf76a0e75a520cf0b6322ca70cb3`。固定快照认证9982779、连续前缀9979646、代际 `2562193feca64139b20c39a132640074`，追加段12808个，链根 `1f74f737d9daa23a2fbf702e74fafdd2eea7b45b156f906aee7ad213fed28b0f`，`selection_offset=9978683`，实际复核4096条。三个 `all_selected_*` 字段均为真，无新增非立方见证。两个 `checkpoint_unchanged_*` 字段均为假，表示并行生产在审计期间继续追加；该报告仍是部分审计，不能作为最终全区间证书。


## 全量源审计发现的来源覆盖问题与修复规则

第一次正式全量源复审没有直接产出好数清单，而是在编号 `5492801` 处发现：证据链中的证明SHA-256及GP计时与当前同名文件不同。当前文件本身仍可通过完整成功语义检查，但这并不足以恢复原哈希，因此必须显式修复索引，不能仅修改状态字段。

随后使用 `experiments/diagnose_global_source_mismatches.py` 扫描全部采用记录。该工具保留每条失配的原始链记录、当前接受记录、失败原因和见证，输出本身明确 `whole_range_classification=false`。可从已完成的严格日志检查点续跑；检查点必须包含连续批次数量、日志SHA-256和严格审计器SHA-256，不能使用临时读取的未落盘进度。

失配分为两类处理：

1. 当前来源仍有完整证明：重新读取证明与日志并复核哈希，追加旧索引的撤销和当前证明的新记录。为绕过“已认证且mtime未变”的跳过规则，只允许刷新该来源的mtime，不改写证明字节；刷新前后的mtime均记录。
2. 当前来源已被不完整尝试覆盖：`experiments/reprove_missing_global_sources.py` 在 `work/global_source_repair_runs/<n>` 中独立重证。成功后，证明与日志复制到 `work/global_source_repairs/thue_retries` 并再次检查完整语义。先撤回旧来源，再把新来源加入证据链。任何未完成项都不会被登记为坏数证明。

`experiments/repair_global_source_consistency.py` 串联上述操作。新证明的根目录显式加入 `source_roots`，旧来源撤回和新来源补入是两个独立追加步骤，所以中途快照可以暂时不完整，但不会伪装为完整。最终认证总数及连续前缀恢复后，仍必须重新执行全量源审计，才能导出最终清单。

真实样例 `7245641` 的旧采用记录有完整成功状态，但当前同名文件只剩一行初始化输出，故不使用该当前文件。独立重证得到 `work/global_source_repairs/thue_retries/000724/7245641_repaired.txt`，其 `base=225,strong=156,ne=258,after=0,inverted=0`，GP时间3740毫秒，证明SHA-256为 `a8fb0a50406d8f45d37a3824902223d6e6af083e93bc7ac2307eeabeefae2cd6`，日志SHA-256为 `909f85ad26d0257eb9b71b0d400f1ddc2c478293b71e0c26d9d24c83f3cfeb05`。这证明新路径能产生合法单编号证书，不代表批量修复或全区间审计已经完成。


## 全局采用链的流式归档格式

`scripts/archive_global_evidence.py` 从格式4的采用链生成 `global_evidence_v4_streaming_v1` 归档。正式模式必须绑定 `GLOBAL_EVIDENCE_COMPLETE_SOURCE_AUDIT`，核对检查点、代际、全部源记录数及链哈希。每条采用记录重新由 `inspect_source()` 接受后才写入，tar成员包含采用证明及实际存在的对应日志；`search_index.tsv.gz` 的类型为 `global_full`，来源统一以 `original/` 加项目相对路径表示。`source_hashes.tsv.gz` 中每个成员恰好出现一次。

`scripts/audit_global_archive.py` 按tar、证明索引和哈希索引的共同顺序流式读取，不保存全部证明文本。它逐份核对成员名、字节数、SHA-256、完整成功语义、日志清洁性、编号覆盖、见证及已认证编号表。完整模式要求一千万编号全部覆盖、26组非立方见证与数据表一致，并再次绑定完整源审计。重复运行若报告完全一致则幂等通过，报告不同则拒绝。

小样本模式必须同时给出 `--allow-incomplete` 和 `--max-records`，状态明确为部分归档，不产生全区间结论。`work/global_archive_smoke_v2` 实际包含64条真实采用证明和128份证明/日志成员，其流式复核通过。初次试跑发现证明哈希被索引重复写入，审计按预期拒绝；修正后得到上述v2结果。另在临时目录中篡改一条哈希，验证器也正确拒绝。这些测试只验证归档工具，不替代全量证明审计。

`scripts/audit_archive.py` 根据 `archive_format` 自动分流到上述流式审计，旧归档入口保持原行为。`scripts/review_project.py` 对全局格式额外检查完整源审计、链代际和流式归档报告，不把旧格式的双路径补证要求错误套用到新格式。


## 多次撤回重加入时的顺序语义修正

旧选择器先全局收集最终被撤回的 $`(n,source)`$ 键，再过滤链记录。若来源A经历“接受A、撤回A、接受B、撤回B、再次接受A”，它会保留A的多个历史接受副本，而当前集合实际上只有最后一个A。真实链因此出现10,000,209条旧选择记录，而正确的当前记录是一千万条，多出的209条不是新增认证编号。

`experiments/audit_final_source_hashes.py`、`experiments/diagnose_global_source_mismatches.py` 和 `scripts/archive_global_evidence.py` 现已统一改为顺序应用：遇到撤销时，当前编号必须存在且来源相符，随后删除该编号；遇到接受时，该编号必须不存在，随后加入唯一记录。最终当前记录数必须等于检查点的 `certified_n`。这一规则与 `load_append_checkpoint()` 的实际状态转换一致，不再把来源是否曾经撤回当作全局过滤条件。

修正前的审计器原样保存在 `experiments/audit_final_source_hashes_pre_adoption_order.py`，SHA-256为 `f018f2afb3184b9ea820e46b77356e8ada8a7031e3025233ded7b6552845d793`。`experiments/compare_adoption_order.py` 对真实链逐条比较新旧序列，报告 `work/global_source_adoption_order_review.json`：前5,492,736条完全一致，首个差异位于索引7,437,716，旧序列多出的记录总数为209。因此可以复用严格日志中前5,492,736条的实际源文件验收结果，但从该点起必须使用顺序选择器重新扫描。首个差异前的相同记录才允许复用，不能用“总数只差209”代替逐条前缀比较。

合成回归覆盖同一来源多次撤回后重加入的情形，旧逻辑返回三个接受副本，新逻辑只返回最后一个当前记录；该回归已加入 `scripts/regression.py`。修正版还通过了真实64条归档和单条源审计试跑。部分旧报告按其生成时的算法解释，不把旧算法中的记录数直接当作唯一编号覆盖数；正式发布报告必须由顺序语义版本生成。
