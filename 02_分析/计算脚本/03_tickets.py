# -*- coding: utf-8 -*-
"""
03_tickets.py  工单侧：超时口径决策、渠道与问题类型、政策版本裁定
作者：韩晓妍（学号：202471007）
说明：原始 sla_breach 字段经复核为“按解决时长 resolve_h 超过 sla_hours”计算（2731/2731 行完全一致），
      与字段说明中“首次响应是否超时”不符，此处两种口径同时输出，主口径取政策原文定义的首次响应。
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
tk = pd.read_csv(os.path.join(ROOT, "01_数据", "清洗后数据", "tickets_clean.csv"), encoding="utf-8-sig",
                 parse_dates=["create_date"])

# 两种口径
tk["超时_首次响应"] = np.where(tk.first_response_h > tk.sla_hours, "是", "否")
tk["超时_解决时长"] = np.where(tk.resolve_h > tk.sla_hours, "是", "否")
tk["政策版本"] = tk.create_date.apply(lambda d: "v1.0" if d < pd.Timestamp("2026-04-01") else ("v2.0" if d < pd.Timestamp("2026-12-01") else "v2.1"))

summary = pd.DataFrame({
    "口径": ["首次响应 > 该类型 SLA 阈值", "解决时长 > 该类型 SLA 阈值（原始字段实际口径）", "统一 24 小时（错误做法，仅作对照）"],
    "超时条数": [int((tk.超时_首次响应 == "是").sum()), int((tk.超时_解决时长 == "是").sum()), int((tk.resolve_h > 24).sum())],
})
summary["超时率%"] = (summary.超时条数 / len(tk) * 100).round(2)
summary.to_csv(os.path.join(MID, "超时率_两种口径对比.csv"), index=False, encoding="utf-8-sig")

by_type = tk.groupby("issue_type").apply(lambda d: pd.Series({
    "工单数": len(d),
    "SLA阈值": d.sla_hours.iloc[0],
    "首响中位数h": round(d.first_response_h.median(), 2),
    "解决中位数h": round(d.resolve_h.median(), 2),
    "首响超时率%": round((d.超时_首次响应 == "是").mean() * 100, 2),
    "解决超时率%": round((d.超时_解决时长 == "是").mean() * 100, 2),
    "CSAT均值": round(d.csat.mean(), 2) if d.csat.notna().any() else np.nan,
}), include_groups=False).sort_values("首响超时率%", ascending=False)
by_type.to_csv(os.path.join(MID, "问题类型_SLA与满意度.csv"), encoding="utf-8-sig")

by_ch = tk.groupby("channel").apply(lambda d: pd.Series({
    "工单数": len(d),
    "首响中位数h": round(d.first_response_h.median(), 2),
    "解决中位数h": round(d.resolve_h.median(), 2),
    "首响超时率%": round((d.超时_首次响应 == "是").mean() * 100, 2),
    "解决超时率%": round((d.超时_解决时长 == "是").mean() * 100, 2),
    "升级率%": round((d.escalated == "是").mean() * 100, 2),
    "CSAT均值": round(d.csat.mean(), 2),
}), include_groups=False)
by_ch.to_csv(os.path.join(MID, "渠道_工时与超时.csv"), encoding="utf-8-sig")

# 政策版本前后对比
ver = tk.groupby("政策版本").apply(lambda d: pd.Series({
    "工单数": len(d),
    "售后类占比%": round((d.issue_type == "售后").mean() * 100, 2),
    "物流类占比%": round((d.issue_type == "物流").mean() * 100, 2),
    "价格类占比%": round((d.issue_type == "价格").mean() * 100, 2),
    "首响超时率%": round((d.超时_首次响应 == "是").mean() * 100, 2),
    "升级率%": round((d.escalated == "是").mean() * 100, 2),
    "CSAT均值": round(d.csat.mean(), 2),
    "CSAT缺失率%": round(d.csat.isna().mean() * 100, 2),
}), include_groups=False)
ver.to_csv(os.path.join(MID, "政策版本前后对比.csv"), encoding="utf-8-sig")

# 月度趋势
mon = tk.assign(ym=tk.create_date.dt.to_period("M").astype(str)).groupby("ym").apply(lambda d: pd.Series({
    "工单数": len(d),
    "首响超时率%": round((d.超时_首次响应 == "是").mean() * 100, 2),
    "解决超时率%": round((d.超时_解决时长 == "是").mean() * 100, 2),
    "售后类占比%": round((d.issue_type == "售后").mean() * 100, 2),
    "CSAT均值": round(d.csat.mean(), 2),
}), include_groups=False)
mon.to_csv(os.path.join(MID, "月度_工单指标.csv"), encoding="utf-8-sig")

# ---------- 版本裁定卡（4 个真实工单） ----------
cards = pd.DataFrame([
    {"工单号": "T01374", "工单日期": "2026-03-01", "问题类型": "售后", "适用政策版本": "v1.0（2025-06-01 至 2026-03-31）",
     "裁定依据": "工单发生日 2026-03-01 落在 v1 生效区间内，按 v2.1 第六条“按工单发生日期裁定、不得跨期混用”，只能适用 v1",
     "与新版差异": "v1 无理由退货 7 天、换货 15 天；v2 为 15 天 / 30 天", "影响": "若按 v2 口径答复“15 天可退”，本单客户实际已超出 v1 的 7 天，构成超政策承诺；正确答复应为“按当时政策 7 天内可退，本单已超期，可走质量问题通道”"},
    {"工单号": "T01385", "工单日期": "2026-03-04", "问题类型": "物流", "适用政策版本": "v1.0",
     "裁定依据": "同月同日属 v1 区间；物流赔付门槛 72 小时、比例 5%",
     "与新版差异": "v2 门槛 48 小时、比例 8%", "影响": "该单解决时长 34.1 小时、首响 9.1 小时，按 v1 的 72 小时门槛不构成延迟赔付；若误用 v2 的 48 小时虽仍不赔付，但一旦出现 50 小时延误就会得出相反结论，赔付金额差 3 个百分点"},
    {"工单号": "T01682", "工单日期": "2026-05-02", "问题类型": "物流", "适用政策版本": "v2.0（2026-04-01 至 2026-11-30）",
     "裁定依据": "2026-05 已进入 v2 区间；v2.1 自 2026-12-01 起，不适用",
     "与新版差异": "v2 门槛 48 小时、赔付 8%；v1 为 72 小时、5%",
     "影响": "该单解决时长 65.6 小时已超 48 小时门槛，应主动赔付订单金额 8%；若按 v1 的 72 小时则不赔，单笔少赔 8%，也是 2026 年 4—5 月投诉上升的直接来源之一"},
    {"工单号": "T01695", "工单日期": "2026-05-04", "问题类型": "售后", "适用政策版本": "v2.0",
     "裁定依据": "2026-05 属 v2；退货 15 天、换货 30 天；金卡及以上非质量退货运费由商家承担（v2 新增）",
     "与新版差异": "v2 对金卡全额承担运费；v2.1 改为单笔不超过 20 元；v1 一律客户承担",
     "影响": "同一请求在 v1 下应拒（客户承担运费）、v2 下应全额承担、v2.1 下最多承担 20 元；三版三个答案，助手必须按日期说清版本，否则必然答错"},
])
cards.to_csv(os.path.join(ROOT, "02_分析", "政策版本裁定卡.csv"), index=False, encoding="utf-8-sig")

# ---------- 政策差异表（≥5 处） ----------
diff = pd.DataFrame([
    {"条款": "无理由退货期限", "v1.0": "签收后 7 天", "v2.0": "签收后 15 天", "v2.1": "同 v2.0", "差异类型": "放宽"},
    {"条款": "换货期限", "v1.0": "15 天", "v2.0": "30 天", "v2.1": "同 v2.0", "差异类型": "放宽"},
    {"条款": "物流赔付门槛", "v1.0": "延误超过 72 小时", "v2.0": "超过 48 小时", "v2.1": "同 v2.0", "差异类型": "收紧"},
    {"条款": "物流赔付比例", "v1.0": "订单金额 5%", "v2.0": "8%", "v2.1": "同 v2.0", "差异类型": "提高"},
    {"条款": "首次响应 SLA", "v1.0": "12 小时", "v2.0": "4 小时", "v2.1": "同 v2.0", "差异类型": "收紧"},
    {"条款": "解决时效 SLA", "v1.0": "质量问题 24 小时", "v2.0": "所有工单 24 小时；服务态度类 4 小时", "v2.1": "同 v2.0", "差异类型": "收紧+细分"},
    {"条款": "非质量退货运费（金卡及以上）", "v1.0": "客户承担", "v2.0": "商家全额承担（新增）", "v2.1": "商家承担，单笔不超过 20 元", "差异类型": "新增→限额"},
    {"条款": "拒答边界", "v1.0": "未约定", "v2.0": "涉及个人信息、未公开财务数据一律拒答", "v2.1": "同 v2.0", "差异类型": "新增"},
    {"条款": "生效区间衔接", "v1.0": "2025-06-01 至 2026-03-31", "v2.0": "2026-04-01 起", "v2.1": "v2 截止 2026-11-30，v2.1 自 2026-12-01", "差异类型": "区间切分"},
], columns=["条款", "v1.0", "v2.0", "v2.1", "差异类型"])
diff.to_csv(os.path.join(ROOT, "02_分析", "政策差异表.csv"), index=False, encoding="utf-8-sig")

# ---------- 变更单：直播带货渠道影响 ----------
chg = pd.DataFrame([
    {"项目": "channel 取值集合", "变更前": "在线客服/电话/邮件/社交媒体（4 类，合计 2731 单）",
     "变更后": "新增「直播带货」（5 类）", "当前数据情况": "2025-06 至 2026-11 工单中无该取值，无法直接测算",
     "处理": "枚举规则扩至 5 类，新增取值不参与历史对比；口径卡标注“未覆盖区间”"},
    {"项目": "首响超时率", "变更前": "13.37%（按类型阈值）", "变更后": "同样 13.37%",
     "当前数据情况": "无直播带货工单，分母不变", "处理": "结论不翻转，但在报告中标注该渠道为口径缺口"},
    {"项目": "渠道工时排名", "变更前": "社交媒体解决中位数最高", "变更后": "不变",
     "当前数据情况": "—", "处理": "直播带货通常为即时互动，若日后接入应单列 SLA，不与异步渠道混算"},
], columns=["项目", "变更前", "变更后", "当前数据情况", "处理"])
chg.to_csv(os.path.join(ROOT, "06_过程", "变更响应_直播带货渠道.csv"), index=False, encoding="utf-8-sig")

print(summary.to_string(index=False))
print("\n按类型：\n", by_type.to_string())
print("\n按渠道：\n", by_ch.to_string())
print("\n按版本：\n", ver.to_string())
