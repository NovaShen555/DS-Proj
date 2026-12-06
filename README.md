# DS-Proj：实时推荐引擎架构演进

数据结构与算法课程项目，按课程挑战实验模板完成实验一“冷启动与基础召回”。后续阶段列在原调研报告中，当前没有对应实测结果。

## 交付文件

- [调研报告（Markdown）](docs/调研报告.md)
- [调研报告（PDF）](output/pdf/推荐引擎课程项目调研报告.pdf)
- [实验一报告（DOCX）](output/docx/数据结构挑战性实验报告-实验一冷启动与基础召回.docx)
- [实验一报告（PDF）](output/pdf/数据结构挑战性实验报告-实验一冷启动与基础召回.pdf)
- [实验一脚本](experiments/experiment1_cold_start.py)
- [实验结果（JSON）](experiments/results/stage1_cold_start_results.json)
- [逐查询测量记录（CSV）](experiments/results/stage1_cold_start_measurements.csv)
- [课程阶段验收清单](docs/阶段验收清单.md)
- [实验结果记录模板](experiments/results-template.csv)
- [数据登记说明](data/README.md)
- [课程原始 PDF](挑战实验1：亿级流量实时推荐引擎架构演进.pdf)

调研与实验记录日期为2026年12月6日。实验一使用100,000件、50维稀疏商品标签，比较Jaccard和余弦相似度，以及全排序和手写有界堆。6项正确性检查全部通过；70组Top-10重复对照全部一致。实验脚本、硬件信息和测量数据随仓库保存。

## 运行实验一

核心算法只用Python标准库、列表和元组，不用NumPy等数值库。默认运行课程规模，并在本地写出JSON和CSV结果：

```powershell
python experiments/experiment1_cold_start.py
```

可通过命令行参数调整实验规模和重复次数：

```powershell
python experiments/experiment1_cold_start.py --items 100000 --dimensions 50 --k 10 --queries 5 --repeats 7 --seed 20261001
```

按课程模板重新生成DOCX时，提供模板文件路径：

```powershell
python scripts/build_experiment_report.py --template "<模板路径>"
```

运行报告构建脚本前安装`requirements-report.txt`中的依赖。实验报告PDF通过Microsoft Word导出。

## 目录

| 路径 | 内容 |
| --- | --- |
| `docs/` | 调研报告与阶段验收清单 |
| `experiments/` | 实验代码、原始结果和记录模板 |
| `output/docx/` | 按课程模板填写的实验报告 |
| `output/pdf/` | 调研报告与实验报告PDF |
| `scripts/` | 报告构建脚本 |
| `data/` | 数据来源和登记说明 |
| `tmp/` | 本地中间文件，不提交Git |

原始数据、处理后数据、索引和模型文件均由`.gitignore`排除。下载数据前需遵守发布方许可。
