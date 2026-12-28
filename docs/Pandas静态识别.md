# Pandas 表达式与多行数据流识别

在仓库根目录运行以下 PowerShell 示例。命令行使用内置原表、编辑和已确认目标，直接揭晓。

```powershell
'df.groupby("channel")["amountFen"].mean()' | python -m pandas_static orders
'df.groupby("channel")["amountFen"].sum() / df.groupby("channel")["buyerId"].nunique()' | python -m pandas_static orders
'(df["score"] >= 60).mean()' | python -m pandas_static exams
```

第一条按单计算，复购后 A 为 22000/3 分，目标为 11000 分，排名相反。第二条按渠道去重买家，结果一致。第三条按次通过率为 3/4，按人则为 1。suggestedRow 是另一条独立推荐，不能累加到编辑后的表。

## 调用约定

- recognize(source) 用标准库 ast 解析，由 pandas_flow 按操作推导统计单位。pandas_static.PATTERNS 保留最初 10 个回归示例。允许外层 result 赋值、注释、引号和冗余括号变化。订单支持按单均值、总额除订单数、总额除买家数、先按渠道和买家求和再按渠道平均。成绩支持直接或按学生取最高分后用 >= 60 或 ge(60) 判定并求均值。
- analyze(source, data, reveal=False) 接收 v1 数据，忽略旧 candidate，用识别值调用 evaluate。成功识别后读取 recognition 和 evaluation，后者沿用 v1 状态及揭晓规则。目标仍需确认，缺失返回 evaluation.status 为 ambiguous。识别失败或跨任务直接返回顶层 invalid 或 unsupported，无 evaluation。未更改 HTTP 契约。
- 假设 df 是当前任务的普通 DataFrame，使用固定列名、整数分及无缺失数据。只推断表达式在该假设下的统计口径，不检查运行环境。最多 2048 字符，不执行提交代码。支持受限的顺序赋值。不支持过滤、任意阈值或未知参数。相同语义的其他写法也可能被拒绝。示例通过率不能代表真实 AI 代码覆盖率。
- python -m unittest -v test_static test_static_pandas 检查拒绝路径、接口和编辑后样例。Pandas 对照仅运行仓库内手写的固定计算，缺包时跳过。

## 多行示例

在仓库根目录执行 PowerShell。将 denominator 右侧改成 amount.count() 再运行，即可看到同一个分子配不同分母造成排名反转。

```powershell
@"
g = df.groupby("channel")
amount = g["amountFen"]
numerator = amount.sum()
denominator = g["buyerId"].nunique()
result = numerator / denominator
"@ | python -m pandas_static orders
```

每次解析从 df 开始，按语句顺序记录统计含义。上例依次得到渠道分组、订单金额、渠道总额、渠道买家数，最后推导按买家人均。也支持先按 channel 与 buyerId 求和，再按 level="channel" 或 level=0 求均值。成绩题可先按 studentId 取最高分，再比较 60 并求均值。

最多 16 条语句，所有中间变量只允许定义一次。末句为裸表达式或 result 赋值。未定义名称、重写 df、未知操作、控制流及错误分组层级均拒绝。只解释固定统计操作，不支持任意 Python 数据流。运行 python -m unittest -v test_flow 检查多行推导与 Pandas 对照。
