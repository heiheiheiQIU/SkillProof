# 从参考程序生成邻近语义假设

[ ViseGPT ](https://arxiv.org/abs/2508.01279) 已从提示抽取约束并生成测试。[PrismaDV](https://arxiv.org/abs/2608.09376) 结合数据与代码推断隐含假设。[AutoPandas](https://github.com/rbavishi/autopandas) 与 [SQUARES](https://squares-sql.github.io/) 已探索程序生成与查询反推。[SQL 测试套件](https://github.com/taoyds/test-suite-sql-eval) 涉及相邻查询和测试数据库。[主动学习](https://las.inf.ethz.ch/files/golovin10dtree.pdf) 已研究带成本的假设区分。不能据此主张首创。这里检验局部变体能否指导选点，未复现第三方系统。

## 使用
在 PowerShell 运行以下命令。第二条模拟第一次观察到 1/3。
```powershell
python -m hypotheses "df.groupby('studentId')['score'].max().ge(60).mean()" 2/3
python -m hypotheses "df.groupby('studentId')['score'].max().ge(60).mean()" 2/3 1/3
python -m experiments.neighbor_eval
```

由教师给出参考式，未知程序只提供精确输出。仅接受示例 AST 骨架，初始阈值 1–99。保留原式、替换五种聚合、阈值加减一，得到八种假设。每轮重置原表 A80 B70 C40，给同一人追加一至两行。首轮 A 追加 0，若得到 1/3 剩最小值、均值、中位数及末次。沿用[诊断策略](diagnosis.md)。未接入产品界面或修复。

## 结果
每阈值六种参考聚合各八条路径，以 Pandas 独立返回观察值。固定池为 0、59、60、100。阈值池加入各候选阈值和前一分。等量池保留固定值，每次补离已有点最远的整数，平局取小，直至与阈值池等大。等量对照为首轮后增加。

|阈值|固定|等量分散|阈值池|
|---|---:|---:|---:|
|60|43 / 167|45 / 161|43 / 166|
|70|40 / 124|40 / 124|46 / 130|
|90|22 / 146|22 / 146|32 / 160|
|合计|105 / 437|107 / 431|121 / 456|

每格为唯一识别路径数 / 总追加行数。三种策略均保留真值。阈值池多识别但多消耗行数，60 分组分散取值更好。各路径共用一张表，隐藏语义有重复，无法代表真实代码。后续应跨表并限制相同总行预算。
