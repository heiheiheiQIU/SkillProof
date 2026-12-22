# 浩霖（C）｜本地服务与 AI 初赛交接

**把本文件路径发给自己的 AI，复制下方指令即可。** 建议先用 2–3 小时提供可联调接口，另留 1 小时对照测试。只有主流程稳定才考虑 AI 扩展，最多再用 1–2 小时。

> 你协助浩霖（C）负责 SkillProof 的 Python 本地服务。阅读 docs/C-Service-AI.md、README.md、skillproof.py 和 cases/，检查 Git 与 Python。仅在 service/ 下工作，工作分支 feat/evaluation-service。从根目录以模块方式启动，按本文包装已有 evaluate 函数，先交 /health 与 /v1/evaluate，写 HTTP 集成测试和给 B 的命令。不要复制算法、修改共享契约、要求 API Key 或引入数据库。未明确授权不要连接外部模型。交接运行命令、端口、实际测试输出、未完成项与提交号。只提交自己的文件，交付时推送个人分支并交队长合并，不直接推 main。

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

## C 的第一轮工作

### 第一档 · 让 B 当天能调

1. 建议 service/__init__.py、service/app.py、service/test_api.py、service/README.md。使用 Python 3.11 标准库的本地开发服务器即可；若已有熟悉框架可选轻量替代，将依赖和版本限制在 service 目录。约定从根目录 `python -m service.app` 启动，默认监听 127.0.0.1:8000，可通过参数换端口。不对公网开放。
2. GET 健康检查不依赖模型或网络。POST 读取 UTF-8 JSON 对象，校验请求类型、长度和 query。建议最多 64 KiB，拒绝未知长度、负长度和超限请求。只接受 reveal 缺省、false 或 true，不要用 bool("false")。错误 JSON 或参数 400，过大 413，非 JSON 415，未知路径 404，不支持方法 405，内部故障 500 不回传堆栈。返回 application/json 和正确字节长度。
3. 正常路径仅需 `from skillproof import evaluate`，再调用 `evaluate(payload, reveal=reveal)`，原样序列化。不能把 body 内的 reveal、prediction 或 hintLevel 当成授权。不要截断分数、翻译枚举、自动修改 target 或在服务端累加 before。揭晓只由客户端在作答后显式请求，当前无身份校验，不用于监考。
4. 无需登录、云主机、历史会话、文件上传、数据库、Docker 或跨域配置。保留基本路径、状态、耗时即可，不记录请求体、令牌和个人数据。不要使用 eval、exec 或运行用户脚本。默认本地回环，优先 USB 端口转发。仅在明确同意且可信网络内另行协商局域网联调。

### 可直接给 B 的联调命令（实现服务后）

根目录第一个终端执行 `python -m service.app`，第二个终端执行：

```powershell
$base = 'http://127.0.0.1:8000'
Invoke-RestMethod "$base/health"
$body = Get-Content -Raw -Encoding utf8 cases/orders.json
Invoke-RestMethod "$base/v1/evaluate" -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod "$base/v1/evaluate?reveal=true" -Method Post -ContentType 'application/json' -Body $body
```

接入前可用 `Get-Content -Raw cases/orders.json | python demo.py --stdin` 获取首轮响应。B 的模拟器通常访问 10.0.2.2:8000，USB 真机可用 adb reverse。把服务地址、启动命令、版本和两次响应示例发给 B，标记实际联通设备。

### 接口验收

- 用临时回环端口启动与关闭测试服务，避免依赖已启动进程。两份 orders/exams 请求加 reveal=true，与仓库快照按 JSON 对象深度比较，默认和 false 等于去掉 suggestedRow、replay 的快照。防止答案泄露和额外套壳。
- 逐项覆盖上表、新用户、重复订单、缺目标、空表、错误版本、非法 JSON、超限和错误类型。特别检查请求 A → 请求 B → 再请求 A，输出不串数据。运行根目录 `python -m unittest -v`，记录核心与服务测试各自通过、跳过或失败项。
- 提交 service/ 代码与 README，列明依赖、启动、停止、换端口、测试、错误映射、示例、已知限制。交接给 A 时写分支、提交号、B 是否联通、剩余工时。未实际运行不能说已通过。

### 第二档 · AI 可选，绝不阻塞首轮

先和 A 确认模型授权、费用和数据范围。初赛默认手选口径，提示可用本地模板并标明来源。无需新增在线 API。若时间允许，内部设计 propose(taskText, columns)，仅输入合成需求与列名，输出如：

```json
{"taskId":"SP-01","suggestedTarget":null,"question":"要比较平均每单金额，还是每位买家累计消费的均值？","source":"template"}
```

学生说“平均消费”时先澄清，明确按买家时可建议 mean_per_buyer，按单时可建议 mean_per_order。模型结果必须经过字段白名单和用户确认才能成为 target。提示从“每行代表什么”到“复购后人数变了吗”，最后才请求核心建议。模型不计算数字、不判对错、不输出可执行代码。超时或无密钥退回手选，密钥不入仓库和 App。任何新接口先与 A/B 同步，不影响现有 v1。
