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

## 揭晓后的源码定位

只有 analyze(..., reveal=True) 成功算出结果且候选与目标口径不同时，才在顶层附加 evidence。原 evaluate 和 HTTP v1 不变。定位依赖已确认的目标，仅标记决定统计单位的表达式，不断言它是唯一修复位置。

以上例为准，把第 4 行改为 denominator = amount.count()。预期 start 为 [4,14]，end 为 [4,28]，expression 为 amount.count()。该调用按订单数计数。结合 evaluation.groups.A 可展示 22000 分、3 单、2 人，候选为 22000/3 分，目标为 11000 分。

- start 和 end 为 [行,列]，行从 1 开始，列从 0 开始，左闭右开。列按 Unicode 码点计数，制表符算一个字符。Android 使用 UTF-16 索引时，先用 offsetByCodePoints 转换。坐标对应原始提交文本，修改代码后需重新分析。
- steps 按源码顺序列出结果依赖的赋值及最终表达式，字段为 line、name、state。末句是裸表达式时 name 为空。别名保留，无关赋值不展示。
- candidateUnit、targetUnit 和 explanation 描述计算单位。beforeDifferent 与 editDifferent 分别表示原表与本次追加后的数值差异。仅后者为真且前者为假时可称为本次新发现的反例。排名反转单独读取 evaluation.rankingReversed。两次结果均相同也可能存在口径差异。
- 本地分析输出含源码片段，避免写入公开日志。运行 python -m unittest -v test_evidence 复核定位、别名和揭晓条件。

## 局部修复与独立复验

```powershell
'df.groupby("channel")["amountFen"].mean()' | python -m pandas_static orders --repair
'(df["score"] >= 60).mean()' | python -m pandas_static exams --repair
```

Python 调用 analyze(source, data, reveal=True, repair=True)。仅在存在 evidence 时生成 repair。默认不启用，不修改源文件、HTTP 接口或目标规则。建议为 evidence.start 到 evidence.end 的单次替换，replacement 只包含新表达式。直接求均值时替换整个聚合，显式相除时仅替换分母。成绩题把按次均值替换为每人最高分是否及格的均值。可能留下不再引用的中间变量。

- proposed 表示替换后整段代码重新通过静态分析且口径与目标一致。仅当 verification.status 为 passed 时展示“本组样例复验通过”。failed 表示出现数值不符。unverified 表示 Pandas 不可用或存在不兼容操作。后两者均不要自动应用。
- unsupported_target 表示目标不是按买家人均或按学生曾通过率。manual_review 表示局部替换含注释或无法重新识别。
- 复验器只将已验证的 AST 节点映射到预定义 Pandas 操作，不调用 eval、exec 或任意属性。每张表重新建 DataFrame，对照核心精确分数转成的数值。检查原表、用户编辑、不同于编辑的推荐行（如有）及两张固定回归表。订单覆盖跨渠道同名买家、同渠道多买家复购，考试覆盖 59 到 60 及通过后多次失败。
- 复验独立于 replay 的目标规则切换，但共用静态语法和目标计算。仅验证有限输入的统计值，不保证原始 Python 运行环境、变量副作用、输出元数据或所有输入正确。运行 python -m unittest -v test_repair 复核。

[扩展语法与约束](../experiments/code_eval_v2.md) 包括属性选列、分组键换序、布尔 sort、订单号去重、整数成绩阈值与分组 any。
