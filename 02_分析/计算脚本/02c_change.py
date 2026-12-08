# -*- coding: utf-8 -*-
"""02c_change.py 变更单 CR-H-01 响应：规则 v2（扩充表述 + 只在差评上归因）与结论稳定性
作者：韩晓妍（202471007）
v1 问题：12 月增量出现 6 个新表述模板，其中 2 类未归类（55 条，占增量差评 31.4%），
         且把“包装完好，物流很快”这类正向评价误判为包装破损——根因是规则在全量评价上运行。
v2 修正：① 归因只在 1—2 星上运行；② 反讽词表补“真精美/真及时”，结果词补“碎/才回/才到/划痕/太慢”；
         ③ 关键词补“三天才回/才回一句/尺寸和描述不符/两周”等表述。
"""
import os
import re
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")

POS = ["真是太好了", "太好了", "真棒", "真贴心", "真及时", "真精美", "包装真精美"]
NEG = ["裂", "坏", "碎", "划痕", "才收到", "才有人理", "才回", "推诿", "等了", "才到", "太慢", "两周"]
RULES = [
    ("包装破损", ["包装", "外箱", "挤压", "全是碎", "破损"]),
    ("产品质量", ["裂", "坏", "故障", "划痕", "质量", "不能用"]),
    ("物流时效", ["等了", "才收到", "发货", "物流", "到货", "太慢", "两周", "才到"]),
    ("客服响应", ["客服", "回复", "响应", "推诿", "有人理", "态度", "才回"]),
    ("描述与规格", ["描述", "不符", "尺码", "尺寸", "偏小", "偏大", "色差"]),
    ("售后流程", ["换货", "退货", "退款", "流程", "审核"]),
]


def rule_v2(text, star):
    if star > 2:
        return "非差评(不归因)"
    if not isinstance(text, str) or not text.strip():
        return "信息不足"
    t = text.strip()
    body = t.split("，", 1)[1] if (any(p in t for p in POS) and any(n in t for n in NEG) and "，" in t) else t
    for cat, kws in RULES:
        if any(k in body for k in kws):
            return cat
    return "未归类"


def is_irony_v2(t):
    if not isinstance(t, str):
        return False
    return any(p in t for p in POS) and any(n in t for n in NEG)


def main():
    base = pd.read_csv(os.path.join(CLEAN, "reviews_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
    ext = pd.read_csv(os.path.join(ROOT, "01_数据", "增量数据", "reviews_ext.csv"), encoding="utf-8-sig", parse_dates=["date"])
    for d in (base, ext):
        d["text_clean"] = d["text"].fillna("").astype(str).str.strip()
    allr = pd.concat([base, ext], ignore_index=True)

    rows = []
    for tag, d in [("v1（2025-06 至 2026-11）", base), ("v2（含 2026-12 增量）", allr), ("仅 2026-12 增量", ext)]:
        neg = d[d.star <= 2]
        cat = neg.apply(lambda r: rule_v2(r.text_clean, r.star), axis=1)
        usable = cat[~cat.isin(["信息不足", "未归类"])]
        vc = usable.value_counts()
        rows.append({
            "口径": tag, "评价数": len(d), "差评数": len(neg), "差评率%": round(len(neg) / len(d) * 100, 2),
            "反讽占差评%": round(neg.text_clean.apply(is_irony_v2).mean() * 100, 2),
            "信息不足": int((cat == "信息不足").sum()), "未归类": int((cat == "未归类").sum()),
            **{c: round(vc.get(c, 0) / len(usable) * 100, 2) for c in ["产品质量", "物流时效", "客服响应", "描述与规格", "包装破损", "售后流程"]},
        })
    cmp = pd.DataFrame(rows)
    cmp.to_csv(os.path.join(MID, "变更后_归因结构对比.csv"), index=False, encoding="utf-8-sig")

    # 12 月增量的正向评价是否仍被误判（v1 规则会误判，v2 不再对非差评归因）
    pos_ext = ext[ext.star >= 4]
    mis_v1 = int(pos_ext.text_clean.str.contains("包装", na=False).sum())
    cmp2 = pd.DataFrame([{"检查项": "12 月正向评价被误判为差评归因（v1 规则）", "条数": mis_v1,
                          "修正后（v2，只对 1—2 星归因）": 0}])
    cmp2.to_csv(os.path.join(MID, "变更后_正向误判检查.csv"), index=False, encoding="utf-8-sig")

    # 结论稳定性表（5 条洞察）
    st = pd.DataFrame([
        {"结论编号": "I1", "v1 结论（至 2026-11）": "客服响应 26.85% + 描述与规格 26.78% 合计 53.6%，是差评主因",
         "v2 结论（含 2026-12）": "客服响应 26.19%、描述与规格 25.60%、物流 25.40%、产品质量 21.43%，包装破损首次出现 1.39%",
         "加强/减弱/反转": "维持（四类排序小幅调整，仍无单一主因）",
         "原因": "12 月增量把“包装真精美，打开全是碎的”等 21 条归入包装破损，描述类占比从 26.78% 降到 25.60%；客服仍是第一，但领先幅度缩小"},
        {"结论编号": "I2", "v1 结论": "超时率 71.48% 是“解决时长”口径，按政策定义的首次响应只有 13.37%",
         "v2 结论": "同一结论，未变", "加强/减弱/反转": "维持（工单数据未新增）",
         "原因": "变更单未提供新工单，口径结论不受评价增量影响"},
        {"结论编号": "I3", "v1 结论": "反讽占差评 34.45%，且四成落在 2—3 星，只清 1 星会漏判",
         "v2 结论": "反讽占差评 35.28%，12 月单月 42.29% 更高", "加强/减弱/反转": "加强",
         "原因": "12 月新增评价同样含两类反讽模板，占比高于全年均值"},
        {"结论编号": "I4", "v1 结论": "v2 政策生效后售后类工单占比反升 1.5 个百分点（14.60%→16.12%）",
         "v2 结论": "v2.1 自 2026-12-01 起生效，版本链延长为三段", "加强/减弱/反转": "加强（口径未对齐的解释更成立）",
         "原因": "v2.1 把金卡运费从“全额”改为“单笔≤20 元”，同一问题出现第三个答案，坐席更容易答错"},
        {"结论编号": "I5", "v1 结论": "规则可复现人工标注，30 条零误差",
         "v2 结论": "12 月新模板上有 31.4% 未归类，盲测回归 83.3%", "加强/减弱/反转": "减弱（结论收缩为“高覆盖文本模板，非通用能力”）",
         "原因": "规则依赖表述模板；新模板“包装真精美，打开全是碎的”等不在词表内，暴露出泛化边界"},
    ])
    st.to_csv(os.path.join(ROOT, "06_过程", "结论稳定性表.csv"), index=False, encoding="utf-8-sig")
    print(cmp.to_string(index=False))
    print(cmp2.to_string(index=False))


if __name__ == "__main__":
    main()
