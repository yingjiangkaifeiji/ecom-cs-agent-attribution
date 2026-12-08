# -*- coding: utf-8 -*-
"""07_charts.py 六张图（150dpi，统一中文与配色）
作者：韩晓妍（202471007）
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
OUT = os.path.join(MID, "charts", "初版")   # 初版图留档；报告用图由 13_charts_v2.py 生成
os.makedirs(OUT, exist_ok=True)

for f in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]:
    if os.path.exists(f):
        font_manager.fontManager.addfont(f)
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Noto Sans CJK JP", "AR PL UKai CN"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10
C = {"主": "#2F5D8C", "辅": "#D98B4A", "三": "#7A9A7E", "灰": "#8C8C8C", "红": "#B5504A"}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# 图1 差评归因结构
d = pd.read_csv(os.path.join(MID, "差评归因分布.csv"), encoding="utf-8-sig")
key = pd.read_csv(os.path.join(MID, "归因关键指标.csv"), encoding="utf-8-sig", index_col=0)["值"]
d = pd.concat([d, pd.DataFrame([{"归因": "信息不足", "差评数": int(float(key["信息不足"])), "占比%": float(key["信息不足"]) / (d.差评数.sum() + float(key["信息不足"])) * 100}])])
d = d.sort_values("差评数", ascending=True)
fig, ax = plt.subplots(figsize=(7.2, 4.0))
bars = ax.barh(d.归因, d.差评数, color=[C["灰"] if x == "信息不足" else C["主"] for x in d.归因])
for b, v, p in zip(bars, d.差评数, d["占比%"]):
    ax.text(b.get_width() + 6, b.get_y() + b.get_height() / 2, f"{v}（{p:.1f}%）", va="center", fontsize=9)
ax.set_xlabel("差评条数（1—2 星，2025-06 至 2026-11）")
ax.set_title("图1 差评真实归因结构：客服响应与规格描述合计过半", fontsize=11, pad=10)
ax.set_xlim(0, max(d.差评数) * 1.25)
save(fig, "图1_差评归因结构.png")

# 图2 月度差评率与反讽占比
m = pd.read_csv(os.path.join(MID, "月度_差评率与反讽占比.csv"), encoding="utf-8-sig")
fig, ax1 = plt.subplots(figsize=(7.6, 3.8))
ax1.plot(m.ym, m["差评率%"], marker="o", ms=3, color=C["主"], label="差评率")
ax1.set_ylabel("差评率（%）", color=C["主"])
ax1.tick_params(axis="y", labelcolor=C["主"])
ax1.set_ylim(30, 50)
ax2 = ax1.twinx()
ax2.plot(m.ym, m["反讽占差评%"], marker="s", ms=3, color=C["辅"], label="反讽占差评")
ax2.set_ylabel("反讽占差评（%）", color=C["辅"])
ax2.tick_params(axis="y", labelcolor=C["辅"])
ax1.axvline(m.ym.tolist().index("2026-04") - 0.5, ls="--", lw=1, color=C["红"])
ax1.text(m.ym.tolist().index("2026-04") - 0.4, 31, " v2 生效", color=C["红"], fontsize=8)
ax1.set_xticks(range(0, len(m), 3))
ax1.set_xticklabels(m.ym[::3], rotation=45, fontsize=8)
ax1.set_title("图2 月度差评率与反讽占比：政策放宽后差评率未下降", fontsize=11, pad=10)
save(fig, "图2_月度差评率与反讽占比.png")

# 图3 两种超时口径
t = pd.read_csv(os.path.join(MID, "问题类型_SLA与满意度.csv"), encoding="utf-8-sig").sort_values("首响超时率%")
x = np.arange(len(t))
fig, ax = plt.subplots(figsize=(7.6, 3.9))
ax.bar(x - 0.2, t["首响超时率%"], 0.4, label="首次响应超时率", color=C["主"])
ax.bar(x + 0.2, t["解决超时率%"], 0.4, label="解决时长超时率（原始字段口径）", color=C["辅"])
ax.set_xticks(x)
ax.set_xticklabels([f"{a}\nSLA {int(b)}h" for a, b in zip(t.issue_type, t.SLA阈值)], fontsize=8.5)
ax.set_ylabel("超时率（%）")
ax.legend(fontsize=8.5, frameon=False)
ax.set_title("图3 同一批工单两种口径：13.37% 与 71.48%", fontsize=11, pad=10)
ax.set_ylim(0, 110)
for i, v in enumerate(t["首响超时率%"]):
    ax.text(i - 0.2, v + 2, f"{v:.0f}", ha="center", fontsize=7.5)
save(fig, "图3_超时率两口径对比.png")

# 图4 渠道
c = pd.read_csv(os.path.join(MID, "渠道_工时与超时.csv"), encoding="utf-8-sig")
x = np.arange(len(c))
fig, ax = plt.subplots(figsize=(6.8, 3.6))
ax.bar(x - 0.25, c["首响超时率%"], 0.25, label="首响超时率", color=C["主"])
ax.bar(x, c["解决超时率%"], 0.25, label="解决超时率", color=C["辅"])
ax.bar(x + 0.25, c["升级率%"], 0.25, label="升级率", color=C["三"])
ax.set_xticks(x)
ax.set_xticklabels(c.channel)
ax.set_ylabel("%")
ax.legend(fontsize=8, frameon=False, ncol=3)
ax.set_title("图4 四个渠道的时效与升级率：差异在 5 个百分点以内", fontsize=11, pad=10)
save(fig, "图4_渠道时效与升级率.png")

# 图5 版本前后
v = pd.read_csv(os.path.join(MID, "政策版本前后对比.csv"), encoding="utf-8-sig").set_index("政策版本")
cols = ["售后类占比%", "首响超时率%", "升级率%"]
v2 = v.loc[["v1.0", "v2.0"], cols]
x = np.arange(len(cols))
fig, ax = plt.subplots(figsize=(6.6, 3.6))
ax.bar(x - 0.2, v2.loc["v1.0"], 0.4, label="v1.0（2025-06 至 2026-03）", color=C["灰"])
ax.bar(x + 0.2, v2.loc["v2.0"], 0.4, label="v2.0（2026-04 至 2026-11）", color=C["主"])
for i, (a, b) in enumerate(zip(v2.loc["v1.0"], v2.loc["v2.0"])):
    ax.text(i - 0.2, a + 0.4, f"{a:.1f}", ha="center", fontsize=8)
    ax.text(i + 0.2, b + 0.4, f"{b:.1f}", ha="center", fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels(cols)
ax.set_ylabel("%")
ax.legend(fontsize=8, frameon=False)
ax.set_title("图5 政策换版前后：售后类占比反而上升 1.5 个百分点", fontsize=11, pad=10)
save(fig, "图5_政策版本前后对比.png")

# 图6 评测准确率
e = pd.read_csv(os.path.join(MID, "评测准确率.csv"), encoding="utf-8-sig")
r = pd.read_csv(os.path.join(MID, "回归准确率.csv"), encoding="utf-8-sig")
labels = e.题型.tolist() + ["压力集8题", "盲测集6题（回归）"]
vals = e["准确率%"].tolist() + r["准确率%"].tolist()
colors = [C["主"]] * len(e) + [C["三"], C["红"]]
fig, ax = plt.subplots(figsize=(7.4, 3.5))
bars = ax.bar(labels, vals, color=colors)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}", ha="center", fontsize=8.5)
ax.set_ylim(0, 112)
ax.set_ylabel("准确率（%）")
ax.axhline(90, ls=":", lw=1, color=C["灰"])
ax.text(len(labels) - 1.2, 91.2, "90% 目标线", fontsize=8, color=C["灰"])
ax.set_title("图6 评测准确率：设计集与压力集满分，盲测回归 83.3%", fontsize=11, pad=10)
plt.xticks(rotation=18, fontsize=8.5)
save(fig, "图6_评测准确率.png")
