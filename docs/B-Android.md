# 愉哲（B）｜Android 初赛交接

**把本文件路径发给自己的 AI，复制下方指令即可。** 建议先用 3–5 小时完成离线主例，另留 1–2 小时联调。个人可用时间更短时只做第一档。

> 你协助愉哲（B）负责 SkillProof Android。阅读 docs/B-Android.md、README.md 和 cases/orders 两份 JSON，检查 Git 与现有 Android 工具链。只在 android/ 下工作，工作分支 feat/android-demo。先跑通 SP-01 离线示例的预测、编辑、揭晓和重置，再接本文 HTTP 接口。优先复用现有 SDK 和依赖，缺工具先说明具体阻塞，不大规模安装或改系统配置。不要实现第二套计算引擎。完成后给出改动、实际构建结果、运行步骤、截图或未测项和提交号。只提交自己的文件，交付时推送个人分支并交队长合并，不直接推 main。

## 先了解项目和交接基线

**知证 SkillProof** 面向刚用 AI 做完课程数据分析、准备验收的学生。AI 写了代码和测试，四组样例都通过，学生能否自己加一条合法记录，发现测试遗漏的统计口径？核心学习动作是预测、编辑、观察差异、修正和换情境复核。测试行为是学习证据，不能据此断言长期掌握或监测外部 AI 使用。

[总方案](../00_知证SkillProof_项目方案与初赛交付手册.md)保留调研和计划。[README](../README.md)、[核心代码](../skillproof.py)和本交接以提交 2f89b16 为开发基线，优先于总方案中的旧分工和未开发状态。队长 A 负责算法、架构、契约变更及最终整合，愉哲（B）负责 Android，浩霖（C）负责服务和 AI。现有 Python 核心已经可跑，手机端、HTTP、在线模型尚未实现。下列 HTTP 约定是 B/C 共同的待实现目标。

**初赛优先级**：队长负责匿名计划书。Beta 与视频可选，争取打通 SP-01，SP-02 有空再做。校内时间以队长核对为准，原通知官网截止为 2027-01-15 18:00。期末和另一场比赛优先，到个人时间上限就交已有成果和未完成说明。不要自行报名、发布、接入付费服务或上传个人数据。

在仓库根目录先看 git status -sb，保留本地改动。干净的新克隆可直接从 main 切个人分支。已有分支则继续原分支，不重复创建。可选运行 python demo.py 和 python -m unittest -v，Python 3.11 主线无外部依赖，缺 Pandas 时对照项跳过。不要为此重建环境。接口问题向 A 提供最小输入、实际与预期，勿各自修改核心或共享样例。

## 两端共同契约 v1

- 开发服务默认端口 8000。GET /health 返回 HTTP 200 和 `{"ok":true,"schemaVersion":1}`。POST /v1/evaluate 首次判定，POST /v1/evaluate?reveal=true 显式请求揭晓。两次都传同一个完整请求体，UTF-8 application/json，响应直接使用核心结果，无 data 包裹。省略 reveal 等于 false。此为本地自查流程，无登录或服务端防偷看保证。
- [订单请求](../cases/orders.json)和[揭晓响应](../cases/orders.result.json)可直接对照。以下是等价的完整请求。before 是原始表，每轮只替换 edit.row，不能累计追加。

```json
{"schemaVersion":1,"taskId":"SP-01","columns":["orderId","channel","buyerId","amountFen"],"before":[["o1","A","001",10000],["o2","A","002",8000],["o3","B","003",10000],["o4","B","004",9000]],"target":"mean_per_buyer","candidate":"mean_per_order","edit":{"op":"append","row":["o5","A","001",4000]}}
```

- 原表 1–200 行，字段顺序严格匹配。ID 是 1–64 字符、首尾无空白的字符串，保留前导零。订单号唯一，原表 A/B 两组齐全，买家可重复，金额 1–100000000 整数分。每个渠道单独计买家。target 为用户确认的统计需求，candidate 为待检规则，不能随意互换。
- HTTP 200 表示已交给核心，先读 status。distinguished 为结果不同，same_on_input 为本次相同，均有指标。invalid 看 error，ambiguous 要求澄清目标，insufficient 缺数据，unsupported 超出能力。后四种不能强读 groups。传输错误 400/413/415/500 统一返回 `{"status":"invalid","error":"简短原因"}`，先看 HTTP 状态，不算用户答错。
- beforeTarget、beforeCandidate 为原表结果，targetValue、candidateValue 为编辑后结果。订单按 A/B 取约分分数 [分子,分母]，显示元时先相除再除 100。实际分母读 groups.A.buyers 或 orders，总金额读 sumFen，原值读 beforeGroups。不要把约分后的分母当人数。beforeDifferent 表示原表已有差异。
- targetRank / candidateRank 可能为 A_above_B、B_above_A、tie。rankingReversed 指同一份编辑后数据的两种口径严格相反。reason 是不同原因或 null。relation 为 {id,holds}，null 是条件不适用。复购时按人均值应增加新增金额除以原买家数。holds=false 表示候选未满足这条关系。
- 默认响应已经包含计算结果，须在预测提交后才展示。仅揭晓响应另有 suggestedRow（可能为 null，建议相对原表追加）和 replay（切换候选为目标规则的比较结果，无顶层任务元数据）。重放不能证明用户自行编写的代码正确。
- 可选 [补考请求](../cases/exams.json) / [响应](../cases/exams.result.json)。SP-02 列 studentId、score，分数 0–100 整数。pass_per_student 为曾通过的人数比例，pass_per_attempt 为按次比例。分数数组直接表示比例，展示乘 100%，读取 groups.all，排名为 null。C 补考 65 后按人 100%、按次 75%。

### 共用验收数据

从原始订单表开始，每次仅给 A 新增订单 o5。原表 A 90 元、B 95 元。所有数字都是合成案例。

| 用户、整数分 | 预期 |
|---|---|
| 001，4000 | A 按单 73.33 元、按人 110 元，B 均 95 元，严格反转，原候选关系不成立 |
| 001，500 | A 按单约 61.67 元、按人 92.50 元，存在差异但 B 都领先 |
| 001，1000 | 按人两组并列，不算反转 |
| 005，4000 | 同渠道新用户，结果相同，不能称普遍等价 |
| 重复 o1 或金额为负 | invalid，无排名和分组可展示 |

## B 的第一轮工作

### 第一档 · C 尚未开工也能推进

1. 建议用熟悉的 Android 技术，默认 Kotlin + Compose。一个 Activity、一个页面状态、一个可替换的数据来源即可。建议文件 MainActivity、TaskScreen、TaskState、EvaluationSource，按项目习惯安排。不要为分层引入大型框架。android/.gitignore 排除 local.properties、构建产物、签名与本机配置。
2. 将仓库 cases 中订单请求与快照作为只读 assets 引入，或仅在 android 内保存副本并注明基线。实现 SampleSource 与 HttpSource 共用的 evaluate(payload, reveal) 异步接口。页面标明“离线示例 / 联机计算”。离线仅对匹配样例的请求回放快照，默认隐藏两个揭晓字段。自定义金额若无匹配快照，提示需接服务，绝不回放 40 元结果。可用队长 CLI 预生成额外快照。
3. 原表四行 + “比较各渠道每位购买者的累计消费均值”。用户先选可信、存疑或证据不足。代码可折叠显示候选按单均值。不要在预测前展示正确规则或排名反转提示。订单请求里的 edit 是联调例子，界面初始留空或提供显式“填入示例”。
4. 用户选择 A/B、已有或新买家、金额。自动选择未用订单号。输入元，限制两位小数，用十进制定点转换，禁止浮点截断。要求用户先预测哪个渠道按人更高，允许并列或不确定。点击后保存首次预测，加载时禁重复提交。编辑或重置要清除旧结果，丢弃迟到的响应。
5. 反馈卡按“原表 → 新增记录 → 两个分母 → 两种排名”排列。用文字加颜色区别，金额两位小数。原表相同且新增后不同可提示“找到一个能区分统计方式的例子”。结果相同可提示“这次没区分开，试试同一买家再次下单”。不把差异和反转合并成一个状态。
6. 点“查看建议 / 切换按人统计”再揭晓。建议行只作可选的新尝试。重放标为规则演示。重置恢复原表、清空预测和提示，无须登录和持久化。

### 第二档 · 和 C 联调

- C 给出启动命令后先请求健康检查。Android Studio 常用模拟器可尝试 http://10.0.2.2:8000；USB 真机优先用 `adb reverse tcp:8000 tcp:8000` 后访问 http://127.0.0.1:8000。基础地址可配置。声明 INTERNET，开发用明文网络仅限 debug，勿为发布版全局放开。不要把设备 localhost 默认当电脑。
- 网络请求离开 UI 线程，设置约 5 秒超时。断开时保留用户输入、提示重试或显式返回示例，不切换成假成功。先联调 4000 分，再换 500 分和新买家；缺字段与 null 按契约处理。
- 若 C 未就绪，在根目录用 PowerShell 生成本地示例：`Get-Content -Raw cases/orders.json | python demo.py --stdin --reveal`。仅使用合成数据。不要修改根目录 cases。

### 交付给队长

- android/ 工程、可复现的 Gradle Wrapper 与 android/README.md。列出实际 SDK、JDK、运行入口、如何切换数据来源及已知限制。能构建时在 android 目录执行 `.\gradlew.bat assembleDebug` 并记录结果，APK 单独交接，不提交构建缓存。
- 至少提供初始、编辑、结果三种画面的截图或录屏路径，说明设备与哪些操作真实联机。录屏建议 45–60 秒，含一次不同金额。隐藏个人通知、账号、学校信息。
- 时间不足先砍动画、首页、个人中心、历史记录、模型解释、补考卡。若无法构建，只交分镜和具体阻塞，不称 Android Demo 已完成。
- 向 C 反馈最小复现：设备、请求路径、请求 JSON、HTTP 状态、响应及预期。向 A 报分支、提交号、已跑项、未跑项、剩余工时。
