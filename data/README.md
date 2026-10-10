# 数据登记与下载约定

建议组合：合成稀疏数据用于正确性与规模测试，MovieLens 1M用于推荐效果，ANN-Benchmarks向量数据用于ANN测试。详见[报告第10章](../docs/调研报告.md)。

| 名称 | 官方入口 | 本地建议位置 |
| --- | --- | --- |
| MovieLens 1M | https://grouplens.org/datasets/movielens/1m/ | `data/raw/ml-1m/` |
| MovieLens 25M | https://grouplens.org/datasets/movielens/25m/ | `data/raw/ml-25m/` |
| Amazon Reviews 2023 | https://amazon-reviews-2023.github.io/ | `data/raw/amazon-2023/` |
| KuaiRand | https://kuairand.com/ | `data/raw/kuairand/` |
| ANN-Benchmarks | https://ann-benchmarks.com/ | `data/raw/ann/` |

尚未下载任何完整实验数据集。原始数据和派生数据路径被Git忽略，不要通过强制添加绕过。尤其MovieLens 1M要求未经许可不得再分发数据，并有非商业使用等限制；其他数据需各自核查许可。

每次下载或生成数据后，建立独立的元数据文件并记录：

- 名称、发布版本、来源URL、许可URL、下载日期、文件SHA-256。
- 原始条数、有效用户数/物品数、非零数分布、清洗后规模。
- 特征生成方式、词表来源、生成器版本、随机种子。
- 训练/验证/测试时间边界与条数、查询与候选集定义。
- 异常值、重复记录、缺失元数据、冷用户、新品的处理规则。

MovieLens“1M/25M”是评分数量，不能用其名称充当百万或2500万物品的证据。复制真实数据增大条目数时应标为合成扩容，且避免副本泄漏进查询和训练评价。
