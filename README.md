# DS-Proj：实时推荐引擎架构演进

数据结构与算法课程项目，从稀疏向量相似度、剪枝、多路召回，逐步扩展到分布式 Top-K 和 ANN 检索。

## 调研交付

- [调研报告（Markdown，建议在线阅读）](docs/调研报告.md)
- [调研报告（PDF）](output/pdf/推荐引擎课程项目调研报告.pdf)
- [阶段验收清单](docs/阶段验收清单.md)
- [实验结果记录模板](experiments/results-template.csv)
- [数据集登记模板](data/README.md)
- [原始课程课件](挑战实验1：亿级流量实时推荐引擎架构演进.pdf)

报告日期：2026-10-10。内容覆盖术语、基础知识、历史、应用、五阶段技术、学习路线、数据来源、评价体系与课件表述核查。**当前是调研和实验设计阶段，尚未实现推荐算法，也未取得课件中的性能成绩。**

## 建议实践顺序

1. 手写稀疏表示、余弦/Jaccard、全扫描与 Top-K。
2. 比较上界剪枝、位运算及组合优化，先验证正确性。
3. 使用真实行为数据实现 ItemCF、归一化与多路融合。
4. 用 Master + 4 Worker 验证分片及全局 Top-K。
5. 比较精确搜索、IVF-PQ、HNSW，有条件再扩展 GPU。

## 目录约定

| 路径 | 用途 |
| --- | --- |
| `docs/` | 可维护的调研正文、阶段验收清单 |
| `output/pdf/` | 可阅读和分享的正式报告 |
| `scripts/` | 报告排版脚本；不属于课程检索算法 |
| `experiments/` | 实验记录模板，未来保存配置和摘要结果 |
| `data/` | 数据登记说明；原始/处理后数据被 Git 忽略 |
| `tmp/` | 本地提取文本、检索缓存、渲染图片；不提交 |

## 版本管理

主分支为 `main`。每次完成一个可验证的小改动后，先检查差异，再提交和推送。不要把大型原始数据、模型、索引、账号密钥或临时文件加入版本库。

```powershell
git status
git diff
git add docs experiments scripts README.md
git commit -m "docs: update research and experiment plan"
git push
```

重要实验记录代码提交号、数据校验值、参数与硬件；阶段通过后再添加相应里程碑标签。仅有报告不表示实验已通过。

## 重新生成 PDF

报告构建依赖见 `requirements-report.txt`，与课程阶段一“只用基础数据结构”的算法限制无关。安装后执行：

```powershell
python -m pip install -r requirements-report.txt
python scripts/build_report.py
```

脚本从 Markdown 生成 PDF，保留 LaTeX 公式源并将公式渲染为数学排版。Windows 默认使用系统宋体和黑体；其他系统可通过 `--font` 和 `--bold-font` 指定支持中文的 TrueType 字体。生成后应检查每页版式。

## 资料归属

原始课件与引用文献属于各自作者或发布方；公开仓库不改变其权利或数据集许可。本仓库未为第三方课件和数据擅自附加开源许可证。数据下载入口、许可与引用见报告及 `data/README.md`。
