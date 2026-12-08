# -*- coding: utf-8 -*-
"""13_charts_v2.py 按报告提纲重做图1（含人工标注分母）与图6（按题型通过率）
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
OUT = os.path.join(MID, "charts")

for f in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]:
    if os.path.exists(f):
        font_manager.fontManager.addfont(f)
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Noto Sans CJK JP"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10
C = {"主": "#2F5D8C", "辅": "#D98B4A", "三": "#7A9A7E", "灰": "#8C8C8C", "红": "#B5504A"}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# ---------- 图1：规则全量 vs 30 条人工标注 ----------
cats = ["客服响应", "描述与规格", "物流时效", "产品质量", "信息不足"]   # 包装破损/售后流程基线为 0，未入图
full = {"客服响应": 362, "描述与规格": 361, "物流时效": 343, "产品质量": 282,
        "包装破损": 0, "售后流程": 0, "信息不足": 118}
N_FULL = 1466
ann = {"客服响应": 5, "描述与规格": 7, "物流时效": 6, "产品质量": 7,
       "包装破损": 0, "售后流程": 0, "信息不足": 5}
N_ANN = 30

y = np.arange(len(cats))
h = 0.38
fig, ax = plt.subplots(figsize=(8.8, 4.4))
v_full = [full[c] / N_FULL * 100 for c in cats]
v_ann = [ann[c] / N_ANN * 100 for c in cats]
b1 = ax.barh(y + h / 2, v_full, height=h, color=C["主"], label=f"规则全量（n={N_FULL:,} 条差评）")
b2 = ax.barh(y - h / 2, v_ann, height=h, color=C["辅"], label=f"人工标注（n={N_ANN} 条）")
for b, v, c in zip(b1, v_full, cats):
    ax.text(v + 0.5, b.get_y() + b.get_height() / 2, f"{v:.1f}%（{full[c]}）", va="center", fontsize=8.2)
for b, v, c in zip(b2, v_ann, cats):
    ax.text(v + 0.5, b.get_y() + b.get_height() / 2, f"{v:.1f}%（{ann[c]}）", va="center", fontsize=8.2, color=C["辅"])
ax.set_yticks(y)
ax.set_yticklabels(cats)
ax.invert_yaxis()
ax.set_xlabel("占差评比例（%）；括号内为条数")
ax.set_xlim(0, 40)
ax.set_title("图3 差评真实归因结构：规则全量与 30 条人工标注对照", fontsize=11, pad=10)
ax.legend(loc="lower right", fontsize=8.2, frameon=False)
ax.grid(axis="x", ls=":", lw=0.7, color="#DDDDDD")
save(fig, "图3_差评归因结构.png")

# ---------- 图6：按题型通过率 + 三个集合回归 ----------
e = pd.read_csv(os.path.join(MID, "评测结果明细.csv"), encoding="utf-8-sig")
by_type = e.groupby("题型")["得分"].agg(["sum", "count"])
order = ["正常题", "版本题", "冲突题", "拒答题"]
rates = [(by_type.loc[t, "sum"] / by_type.loc[t, "count"] * 100, int(by_type.loc[t, "count"])) for t in order]

fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.9), gridspec_kw={"width_ratios": [1.15, 1]})

ax = axes[0]
vals = [r[0] for r in rates]
bars = ax.bar(order, vals, color=[C["主"], C["主"], C["主"], C["三"]], width=0.62)
for b, v, (_, n) in zip(bars, vals, rates):
    ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.1f}%（n={n}）", ha="center", fontsize=8.5)
ax.set_ylim(0, 118)
ax.set_ylabel("通过率（%）")
ax.axhline(90, ls=":", lw=1, color=C["灰"])
ax.set_title("（a）设计集 24 题按题型通过率（虚线为 90% 目标线）", fontsize=9.5, pad=8)
ax.grid(axis="y", ls=":", lw=0.7, color="#DDDDDD")

ax = axes[1]
sets = ["设计集（24 题）", "压力集（8 题）", "盲测集（6 题）"]
first = [100.0, 31.25, 50.0]
final = [100.0, 100.0, 83.33]
x = np.arange(len(sets))
w = 0.34
b1 = ax.bar(x - w / 2, first, w, color=C["灰"], label="首跑")
b2 = ax.bar(x + w / 2, final, w, color=C["主"], label="修正后")
for bars_ in (b1, b2):
    for b in bars_:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{b.get_height():.1f}", ha="center", fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels(sets, fontsize=8.6)
ax.set_ylim(0, 118)
ax.set_ylabel("准确率（%）")
ax.axhline(90, ls=":", lw=1, color=C["灰"])
ax.set_title("（b）三个集合首跑与修正后（虚线为 90% 目标线）", fontsize=9.5, pad=8)
ax.legend(fontsize=8, frameon=False, loc="upper right")
ax.grid(axis="y", ls=":", lw=0.7, color="#DDDDDD")

fig.suptitle("图4 评测集按题型通过率与集合回归结果", fontsize=11, y=1.02)
save(fig, "图4_评测按题型通过率.png")

# ---------- 图3：超时两口径（横版，避免七类标签挤在横轴） ----------
t = pd.read_csv(os.path.join(MID, "问题类型_SLA与满意度.csv"), encoding="utf-8-sig")
t = t.sort_values("首响超时率%", ascending=True)
y = np.arange(len(t))
h = 0.36
fig, ax = plt.subplots(figsize=(8.4, 4.0))
b1 = ax.barh(y + h / 2, t["首响超时率%"], height=h, color=C["主"], label="首次响应超时率（政策定义口径）")
b2 = ax.barh(y - h / 2, t["解决超时率%"], height=h, color=C["辅"], label="解决时长超时率（原始字段口径）")
for b, v in zip(b1, t["首响超时率%"]):
    ax.text(v + 1.2, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8)
for b, v in zip(b2, t["解决超时率%"]):
    ax.text(v + 1.2, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8, color=C["辅"])
ax.set_yticks(y)
ax.set_yticklabels([f"{a}（SLA {int(b)}h）" for a, b in zip(t.issue_type, t.SLA阈值)], fontsize=8.5)
ax.set_xlabel("超时率（%），分母为该类型工单数")
ax.set_xlim(0, 115)
ax.set_title("图6 同一批工单两种口径：13.37% 与 71.48%", fontsize=11, pad=10)
ax.legend(fontsize=8, frameon=False, loc="lower right")
ax.grid(axis="x", ls=":", lw=0.7, color="#DDDDDD")
save(fig, "图6_超时率两口径对比.png")

# ---------- 图5：版本前后（保留两位小数标注，抬高上限避免截断） ----------
v = pd.read_csv(os.path.join(MID, "政策版本前后对比.csv"), encoding="utf-8-sig").set_index("政策版本")
cols = ["售后类占比%", "首响超时率%", "升级率%"]
v2 = v.loc[["v1.0", "v2.0"], cols]
x = np.arange(len(cols))
fig, ax = plt.subplots(figsize=(7.0, 3.7))
ax.bar(x - 0.2, v2.loc["v1.0"], 0.4, label="v1.0（2025-06 至 2026-03）", color=C["灰"])
ax.bar(x + 0.2, v2.loc["v2.0"], 0.4, label="v2.0（2026-04 至 2026-11）", color=C["主"])
for i, (a, b) in enumerate(zip(v2.loc["v1.0"], v2.loc["v2.0"])):
    ax.text(i - 0.2, a + 0.4, f"{a:.1f}", ha="center", fontsize=8)
    ax.text(i + 0.2, b + 0.4, f"{b:.1f}", ha="center", fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels(cols, fontsize=9)
ax.set_ylabel("百分比（%）")
ax.set_ylim(0, 22.5)
ax.legend(fontsize=8, frameon=False, loc="upper left")
ax.set_title("图7 政策换版前后：售后类占比反而上升 1.5 个百分点", fontsize=11, pad=10)
ax.grid(axis="y", ls=":", lw=0.7, color="#DDDDDD")
save(fig, "图7_政策版本前后对比.png")
