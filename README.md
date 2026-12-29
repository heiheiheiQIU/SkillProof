# 知证 SkillProof · Core v1

**交互实验室**　在仓库根目录运行 `python -m lab`，打开 [本机页面](http://127.0.0.1:8765/)。[六个案例与演示步骤](docs/交互实验室.md)

当前进度以本页及 Git 为准。[项目方案与初赛手册](./00_知证SkillProof_项目方案与初赛交付手册.md)记录开发前决策和后续范围。队长 A 负责核心算法、架构、实验与整合。下列分工优先于早期方案中的角色建议。

## 初赛队员交接

- [愉哲（B）· Android 客户端](docs/B-Android.md) — 在 `feat/android-demo` 分支负责 `android/`，先用订单快照跑通预测、编辑、反馈、重置，预计 4–7 小时。
- [浩霖（C）· Python 服务与 AI](docs/C-Service-AI.md) — 在 `feat/evaluation-service` 分支负责 `service/`，先交健康检查与判定接口，预计 3–4 小时。AI 另有余力再做。

新克隆后从最新 main 创建自己的分支，把对应文档开头的指令交给 AI。已有个人分支就继续使用。浩霖提供启动命令后，愉哲用 4000 分和 500 分各联调一次，分别应出现排名反转和仅数值变化。两人只推个人分支，交队长合并。实名信息仅供内部协作，匿名参赛包排除内部文档。两端按同一待实现 HTTP 契约协作，当前可直接运行 Python 核心。

## 队长整合

[初赛项目计划书（匿名初稿）](docs/初赛项目计划书.md) 包含演示、基线局限和建议排期。提交前按实际进度更新。

`python -m unittest -v test_contract` 默认离线比对两题快照。服务启动后，在仓库根目录另开 PowerShell 运行以下命令检查健康接口和六组 HTTP 响应。

```powershell
$env:SKILLPROOF_BASE_URL = "http://127.0.0.1:8000"
try { python -m unittest -v test_contract } finally { Remove-Item Env:SKILLPROOF_BASE_URL }
```

## 先运行

仓库根目录执行。开发环境 Python 3.11.2，主流程只用标准库，不需要网络、密钥或数据库。

```powershell
python demo.py
python -m unittest -v
Get-Content -Raw cases/orders.json | python demo.py --stdin --reveal
Get-Content -Raw cases/exams.json | python demo.py --stdin
```

示例文件为 UTF-8。管道含中文时请确保管道传递 UTF-8。每次 stdin 读一个 JSON 对象，返回一个 JSON 对象。先尝试改 orders 的 edit.row 最后一项，500 分出现差异但无反转，1000 分目标并列，4000 分得到按单 73.33 元、按人 110 元，B 均为 95 元。换成同渠道新用户应不再区分。exams 改成 ["A",40] 可触发曾通过者再失败的蜕变检查。

## 架构与范围

[skillproof.py](./skillproof.py) 为无状态、无 I/O 的规则引擎。validate → metrics 原表 → compare 追加表 → relation 检查有前提的变化 → 可选 suggest 和 replay。输入不可变，每次重试使用原表。候选与目标由任务明确指定，不能根据代码表现猜用户意图。仅计算两个有限 Pandas 场景的等价语义，不执行任意代码。demo.py 提供命令行和样例加载，两个任务共用同一入口。无 Android、HTTP 服务、在线大模型或用户实验。

- SP-01 使用整数分和精确分数。按单分母为订单数，按人分母为渠道内不同买家数。旧四例原表、倒序、金额翻倍、首笔改为 120 元均实际核对两套结果。复购时正确人均增量必须等于新增金额除以原人数。
- SP-02 成绩达到 60 算通过，按人看是否曾通过，按次看每次记录。给已通过者追加不及格记录，按人通过率必须不变。
- 搜索限定追加一行。订单按渠道选一名老买家（在当前两种算法中选谁不影响结果），按两种分母分别解出与另一渠道打平的金额，取整数分邻域及 1 分。优先返回严格相反排名，其次返回数值差异。考试枚举现有学生与 0、59、60、100。仅验证有限范围，未做任意多行缩减或全局最优证明。
- 修正重放指将候选切到已确认的目标规则，重新计算同一编辑。它用于展示规则切换，不能证明用户自行提交的修复正确。规则正确性另由手算和 Pandas 对照检查。

## 对接契约 v1

移动端可直接从 [orders](./cases/orders.json) 和 [exams](./cases/exams.json) 读取原表，用同名 .result.json 做离线联调。样例输出含揭晓字段，首次作答前勿显示。判定后展示分子、分母、差异与并列，保留首次预测、提示等级和修改记录在客户端。不用固定金额判断对错。

服务端建议以后用 POST /v1/evaluate 包装以下调用，当前仅有本地接口。模型只建议字段映射与口径，用户确认 target 后再算。不要传脚本、密钥或真实个人信息。服务层负责请求大小、会话与是否允许揭晓。

```python
from skillproof import evaluate
result = evaluate(payload, reveal=False)
```

| 输入 | 约定 |
|---|---|
| schemaVersion / taskId | 整数 1；SP-01 或 SP-02 |
| columns / before | 顺序严格按样例，原表 1 至 200 行。ID 为无首尾空白的 1–64 字符串，保留前导零 |
| edit | op 为 append，row 同列顺序。订单号唯一，渠道 A/B 均需存在，金额 1 至 100000000 整数分。考试分数为 0 至 100 整数，允许重复学生 |
| target / candidate | 订单 mean_per_buyer、mean_per_order；考试 pass_per_student、pass_per_attempt。允许互换或相同。额外字段不参与判定 |

| 输出 | 客户端解释 |
|---|---|
| status | distinguished 有差异；same_on_input 当前数据一致，非普遍等价。invalid 看 error；ambiguous 缺目标；unsupported 版本或口径不支持；insufficient 原表为空或缺组。后四种不要继续读结果字段 |
| beforeGroups / groups | 原表和编辑后计数，订单按 A/B，考试按 all。beforeDifferent 标记原表是否已有差异 |
| beforeTarget / beforeCandidate / targetValue / candidateValue | 约分后的 [分子,分母]，订单按渠道给出，金额单位分，展示元时再除 100；考试为比例，百分数乘 100。实际人数请读 groups |
| targetRank / candidateRank / rankingReversed | A_above_B、B_above_A、tie，考试排名为 null。只有两种口径严格相反才算反转，不表示真实决策必须改变 |
| reason / relation | 差异原因或 null；relation 为 {id,holds}，null 表示不适用，不是失败 |
| suggestedRow / replay | 仅 reveal=True 提供。建议相对原表追加，不叠加用户行。原表已有差异或未找到则 null。replay 为切换规则后的比较 |

## 检查与下一步

[test_core.py](./test_core.py) 覆盖成功、并列、无差异、非法输入、改口径、自动建议及重放。可选 Pandas 2.2.3 对照以种子 42 生成两类各 60 张合成表，检查聚合结果；缺少 pandas 时会显示跳过。对照不覆盖任意 Pandas 程序、用户行为或手机性能。修改契约时一起更新两份输入、输出快照、测试和说明。

队长下一步优先检查新业务口径能否复用，先不扩功能。移动端先接编辑、预测、提交、反馈、重置。服务端先包装纯函数，模型不可用时允许手选。首轮不引入账号、持久化或上传入口。

## 队长模块 · 测试遗漏分析（独立于 v1）

运行 `python coverage_audit.py`。或从 [coverage_audit.py](coverage_audit.py) 导入 `audit(data, prior=[])`。data 沿用 v1 请求，prior 为最多 32 张其他合法原表组成的列表，默认空。原表必计入已有测试，每张表均按目标口径独立比对。非法 prior 抛 ValueError。目标只支持按买家、按曾通过学生统计。固定比较三种候选错误，与请求中的单个 candidate 选择无关。

- SP-01 对照按单、每人仅首单、每人仅末单的均值。演示四份旧表均未区分这三者，复购 40 元一次揭示全部。A 组目标 110 元，候选分别为约 73.33、90、60 元。
- SP-02 对照按次、仅首次、仅末次。首末按输入顺序。给 C 追加 65 分后，“只看末次”仍与目标一致。系统建议独立从原表给 A 追加 0 分以揭示该遗漏。
- previous / new / remaining 分别是原先已发现、本次新发现和仍未发现的候选错误。expected 与 alternatives 采用 v1 分数编码。比较的是目标和各候选是否输出不同，未验证真实外部测试的断言或学生水平。
- suggestedTests 每行单独追加到原表，不能串联。候选池枚举已有买家与 1、500、4000、10000 分，或已有学生与 0、59、60、100 分。合并相同覆盖集合，再按集合数量递增穷举，取覆盖所有可达遗漏的最少测试数。每题只有三种错误，非空覆盖集合最多七种。outsidePool 表示池内无法区分，不能推断普遍等价。没有全局金额最优或任意代码验证保证。
- 仅供作答后复盘。暂未接入移动端或 HTTP，B/C 无需改动。回归命令 `python -m unittest -v`。

[基线实验 01：方法、结果、复现与限制](experiments/README.md)

[补测搜索优化与复现](experiments/pruning.md) · 运行 python -m experiments.pruning 对比穷举与优化结果。

[成绩题留出实验与方向补测](experiments/holdout.md) · python -m experiments.holdout

[Pandas 静态识别与命令行演示](docs/Pandas静态识别.md) · 从单表达式或多行赋值识别候选口径并调用反例引擎。

[局部修复与 Pandas 复验](docs/Pandas静态识别.md#局部修复与独立复验) · 命令行增加 --repair，默认关闭。

[组合反例与最短性证明](docs/组合反例.md) · python -m window_search --window 2

[直接下载离线演示](SkillProof-demo.html) · [复现命令、讲解顺序和统一入口](docs/离线演示.md)

[代码适用性评测 01](experiments/code_eval.md) · 24 条手工样本，含拒绝识别、反例检出与额外修复复验。

[等价语法扩展与第二轮回归](experiments/code_eval_v2.md) · 原 24 条开发样本识别 21 条。

[统计规则注册、三条演示命令与第三轮回归](docs/统计规则与第三轮回归.md) · 24 条开发样本全部识别。

[自适应成绩反例与一分对照](experiments/adaptive.md) · python -m experiments.adaptive_eval

[订单决策边界、最小性与对照实验](experiments/order_boundary.md) · python -m experiments.order_eval

[主动诊断测试选择与固定顺序对照](experiments/diagnosis.md) · python -m diagnosis

[邻近假设生成与三组对照](experiments/neighbors.md)

[三行预算主动诊断与跨表对照](experiments/budget.md) · python -m experiments.budget_eval

[统计约束反向求解与全分数对照](experiments/inverse.md) · python -m experiments.inverse_eval

[语义可辨识性、预算曲线与新增学生对照](experiments/limits.md) · python -m experiments.limits

[结构化探测、四行消融与诊断盲点](experiments/structural.md) · python -m experiments.structural_eval

[跨分布留出评测 01 与集外误归因风险](experiments/generalization_01.md) · python -m experiments.generalization --check

[主动反证与模型外测试 02](experiments/challenge_02.md) · python -m challenge 1/3 0

[极值不变的窗口反证与消融实验](experiments/mr_03.md) · python -m experiments.mr_eval
