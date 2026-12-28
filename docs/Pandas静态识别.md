# Pandas 单表达式识别

在仓库根目录运行以下 PowerShell 示例。命令行使用内置原表、编辑和已确认目标，直接揭晓。

```powershell
'df.groupby("channel")["amountFen"].mean()' | python -m pandas_static orders
'df.groupby("channel")["amountFen"].sum() / df.groupby("channel")["buyerId"].nunique()' | python -m pandas_static orders
'(df["score"] >= 60).mean()' | python -m pandas_static exams
```

第一条按单计算，复购后 A 为 22000/3 分，目标为 11000 分，排名相反。第二条按渠道去重买家，结果一致。第三条按次通过率为 3/4，按人则为 1。suggestedRow 是另一条独立推荐，不能累加到编辑后的表。

## 调用约定

- recognize(source) 用标准库 ast 解析并严格匹配 pandas_static.PATTERNS 的 10 个表达式结构。允许外层 result 赋值、注释、引号和冗余括号变化。订单支持按单均值、总额除订单数、总额除买家数、先按渠道和买家求和再按渠道平均。成绩支持直接或按学生取最高分后用 >= 60 或 ge(60) 判定并求均值。
- analyze(source, data, reveal=False) 接收 v1 数据，忽略旧 candidate，用识别值调用 evaluate。成功识别后读取 recognition 和 evaluation，后者沿用 v1 状态及揭晓规则。目标仍需确认，缺失返回 evaluation.status 为 ambiguous。识别失败或跨任务直接返回顶层 invalid 或 unsupported，无 evaluation。未更改 HTTP 契约。
- 假设 df 是当前任务的普通 DataFrame，使用固定列名、整数分及无缺失数据。只推断表达式在该假设下的统计口径，不检查运行环境。最多 2048 字符，不执行提交代码。不支持多语句、别名、过滤、任意阈值或未知参数。相同语义的其他写法也可能被拒绝。模板命中率不能代表真实 AI 代码覆盖率。
- python -m unittest -v test_static test_static_pandas 检查拒绝路径、接口和编辑后样例。Pandas 对照仅运行仓库内手写的固定计算，缺包时跳过。
