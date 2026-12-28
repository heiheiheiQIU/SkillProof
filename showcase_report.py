"""Standalone HTML, restricted to the three bundled demonstrations."""
from html import escape

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f1f5f4;color:#183435;font:16px/1.7 system-ui,sans-serif}
main{max-width:900px;margin:auto;padding:36px 16px}small,b,a{color:#096c60}small{letter-spacing:2px}
h1,h2{line-height:1.3}nav{display:flex;gap:20px;flex-wrap:wrap}a{text-underline-offset:5px}
article{background:white;border:1px solid #d6e4df;border-radius:18px;margin:24px 0;padding:clamp(16px,4vw,36px)}
pre{padding:16px;background:#153436;color:#e6f4f1;border-radius:10px;white-space:pre-wrap;overflow-wrap:anywhere}
mark{background:#ffe39c;color:#35250b}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:10px 4px;border-bottom:1px solid #dce6e3}td:first-child,th:first-child{text-align:left}
tbody tr:last-child{background:#fff6dd}summary{cursor:pointer;color:#086457;font-weight:bold;padding:10px 0}
details{margin-top:12px;border-top:1px solid #dce6e3}footer{color:#4e6665}
"""
TITLES = {"orders": "复购会改变渠道排名吗？", "exams": "补考通过后，谁该计入分母？",
          "window": "连续几次失败会抹掉及格记录？"}


def value(pair, money=False):
    if isinstance(pair, dict):
        return " / ".join(f"{key} {value(v, True)}" for key, v in pair.items())
    n, d = pair
    return f"{n/d/100:.2f}" if money else f"{n}/{d}"


def panel(index, name, source, data, result):
    title = TITLES[name]
    code = escape(source)
    rows = []
    if name == "window":
        w = result["window"]
        info = "目标为曾经及格的学生占比。按时间顺序追加成绩，前一步的修改保留。"
        for i, item in enumerate(w["prefixes"]):
            label = "原表" if not i else f"第 {i} 次追加 " + " · ".join(map(str, w["edits"][i-1]))
            rows.append((label, item["candidate"], item["target"]))
        note = f"最少追加 {w['minimumRows']} 行。只有最近 {w['window']} 次全不及格，原先的及格记录才会滑出窗口。"
        scope = "替换完整表达式"
    else:
        ev = result["evaluation"]
        evidence = result["evidence"]
        expr = escape(evidence["expression"])
        code = code.replace(expr, "<mark>" + expr + "</mark>", 1)
        info = ("比较渠道内买家人均消费（元）。A 渠道的老买家 001 再消费 40 元。"
                if name == "orders" else "目标为曾经及格的学生占比。C 补考得到 65 分。")
        rows = [("原表", ev["beforeCandidate"], ev["beforeTarget"]),
                ("追加后", ev["candidateValue"], ev["targetValue"])]
        note = evidence["explanation"]
        if ev["rankingReversed"]:
            note += "A 渠道共 220 元，3 单、2 人。按单选 B，按人选 A。"
        if "lastAttempt" in result["audit"]["remaining"]:
            note += "只看末次成绩也能通过此例。回到原表，单独给 A 追加 0 分即可补测。"
        scope = f"替换第 {evidence['start'][0]} 行高亮表达式"
    boundary = ""
    edge = result.get("decisionBoundary", {})
    if edge.get("status") == "found":
        names = {"A_above_B": "A 领先", "B_above_A": "B 领先", "tie": "并列"}
        _, channel, buyer, _ = edge["lower"]["row"]
        lines = []
        for side in ("lower", "tie", "upper"):
            point = edge[side]
            if point:
                x = point["row"][-1]
                v = point["outcome"]
                lines.append(f"<tr><td>{x/100:.2f} 元</td><td>{names[v['candidateRank']]}</td>"
                             f"<td>{names[v['targetRank']]}</td></tr>")
        boundary = (f"<details open><summary>决策边界 · 最小间隔 {edge['gapFen']} 分</summary>"
                    f"<p>回到原表，改由 {channel} 渠道买家 {escape(buyer)} 复购。每行独立计算，按未舍入值排名。</p>"
                    "<table><thead><tr><th>复购金额</th><th>候选</th><th>目标</th></tr></thead>"
                    f"<tbody>{''.join(lines)}</tbody></table></details>")
    body = "".join(f"<tr><td>{escape(label)}</td><td>{value(a)}</td><td>{value(b)}</td></tr>"
                   for label, a, b in rows)
    repair = result["repair"]
    verification = repair["verification"]
    checks = verification.get("checks", {})
    verdict = {"passed": "样例复验通过", "failed": "复验发现差异",
               "unverified": "未完成独立复验"}[verification["status"]]
    records = "　".join(" / ".join(map(str, row)) for row in data["before"])
    return f"""<article id="{name}"><small>案例 0{index}</small><h2>{title}</h2>
<p>{info}</p><details><summary>查看原表（订单金额以分计）</summary>{escape(records)}</details>
<pre>{code}</pre><details open><summary>查看判定与解释</summary>
<table><thead><tr><th>输入</th><th>候选</th><th>目标</th></tr></thead><tbody>{body}</tbody></table>
<p>{note}</p></details>{boundary}<details><summary>{scope} · {verdict}</summary>
<pre>{escape(repair["replacement"])}</pre>通过 {sum(checks.values())} / {len(checks)} 项
<p>{escape(" · ".join(checks) or verification.get("reason", ""))}</p></details></article>"""


def report(items):
    cards = "".join(panel(i, *item) for i, item in enumerate(items, 1))
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>知证 · 反例实验室</title>
<style>{STYLE}</style><main><small>知证 / SKILLPROOF</small><h1>哪一行数据能改变结论？</h1>
<p>三组离线演示 · 先读代码，再对照候选结果和题目目标。展开修复建议查看复验记录。</p>
<nav><a href="#orders">01 渠道复购</a><a href="#exams">02 补考统计</a><a href="#window">03 时间窗口</a></nav>
{cards}<footer>固定合成样例 · 生成时计算，页面内不执行 Python。有限复验不保证所有输入正确。</footer>
</main></html>"""
