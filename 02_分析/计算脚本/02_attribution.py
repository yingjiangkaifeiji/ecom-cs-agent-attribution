# -*- coding: utf-8 -*-
"""
02_attribution.py  差评归因规则引擎 + 人工基准对账 + 交叉分析
作者：韩晓妍（学号：202471007）

六类归因：产品质量 / 物流时效 / 客服响应 / 描述与规格 / 包装破损 / 售后流程；空文本单列“信息不足”
规则优先级（多标签命中时取一级）：包装破损 > 产品质量 > 物流时效 > 客服响应 > 描述与规格 > 售后流程
反讽：字面正向词 + 同一句内负向结果分句 → 判为反面，取负向分句做归因
"""
import os
import re
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")
GOLD = os.path.join(ROOT, "06_过程", "人工标注", "差评人工标注_30条.csv")
os.makedirs(MID, exist_ok=True)

POS_WORDS = ["真是太好了", "太好了", "真棒", "真贴心", "真及时", "真精美", "很棒", "很好", "不错"]
NEG_MARK = ["裂", "坏", "碎", "划痕", "才收到", "才有人理", "才回", "推诿", "等了"]

# 归因关键词表（顺序即优先级，先命中先得）
RULES = [
    ("包装破损", ["包装", "外箱", "挤压"]),
    ("产品质量", ["裂", "坏", "故障", "划痕", "质量", "不能用"]),
    ("物流时效", ["等了", "才收到", "发货", "物流", "到货", "太慢"]),
    ("客服响应", ["客服", "回复", "响应", "推诿", "有人理", "态度"]),
    ("描述与规格", ["描述", "不符", "尺码", "尺寸", "偏小", "偏大", "色差"]),
    ("售后流程", ["换货", "退货", "退款", "流程", "审核"]),
]


def is_irony(text):
    if not text:
        return False
    return any(p in text for p in POS_WORDS) and any(n in text for n in NEG_MARK)


def classify(text, star, angry_ok=True):
    """返回 (一级归因, 命中的二级归因, 命中词)"""
    if not isinstance(text, str) or not text.strip():
        return "信息不足", "", ""
    t = text.strip()
    irony = is_irony(t)
    body = t
    if irony and "，" in t:
        body = t.split("，", 1)[1]          # 反讽取负向分句
    hits = []
    for cat, kws in RULES:
        for kw in kws:
            if kw in body:
                hits.append((cat, kw))
    if not hits:
        return "未归类", "", ""
    primary = hits[0][0]
    secondary = sorted({c for c, _ in hits if c != primary})
    return primary, "|".join(secondary), "、".join(k for _, k in hits)


def add_flags(df):
    df["text_clean"] = df["text"].fillna("").astype(str).str.strip()
    df["字面情感"] = np.where(df.text_clean.str.len() > 0, "有文本", "无文本")
    df["是否反讽"] = df.text_clean.apply(lambda t: "是" if is_irony(t) else "否")
    res = df.apply(lambda r: classify(r.text_clean, r.star), axis=1)
    df["真实归因"] = [x[0] for x in res]
    df["次要归因"] = [x[1] for x in res]
    df["命中词"] = [x[2] for x in res]
    # 字面情感：反讽文本字面为正面
    df["字面情感"] = np.where(df.是否反讽 == "是", "正面（字面）",
                              np.where(df.text_clean.str.len() > 0, "负面", "无文本"))
    return df


def main():
    rv = pd.read_csv(os.path.join(CLEAN, "reviews_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
    rv = add_flags(rv)
    rv.to_csv(os.path.join(MID, "reviews_attributed.csv"), index=False, encoding="utf-8-sig")

    neg = rv[rv.star <= 2].copy()
    stats = {}
    stats["评价总数"] = len(rv)
    stats["差评数_1到2星"] = len(neg)
    stats["差评率"] = round(len(neg) / len(rv) * 100, 2)

    # ---------- 归因分布（分母：可归因差评，剔除信息不足与未归类） ----------
    usable = neg[~neg.真实归因.isin(["信息不足", "未归类"])]
    dist = usable.真实归因.value_counts()
    dist_pct = (dist / len(usable) * 100).round(2)
    pd.DataFrame({"归因": dist.index, "差评数": dist.values, "占比%": dist_pct.values}).to_csv(
        os.path.join(MID, "差评归因分布.csv"), index=False, encoding="utf-8-sig")

    stats["可归因差评"] = len(usable)
    stats["信息不足"] = int((neg.真实归因 == "信息不足").sum())
    stats["未归类"] = int((neg.真实归因 == "未归类").sum())
    stats["反讽差评数"] = int((neg.是否反讽 == "是").sum())
    stats["反讽占差评%"] = round((neg.是否反讽 == "是").mean() * 100, 2)
    stats["反讽若按字面误判为正面"] = int((neg.是否反讽 == "是").sum())

    # ---------- 人工基准对账 ----------
    gold = pd.read_csv(GOLD, encoding="utf-8-sig", dtype={"评价ID": str})
    g = gold.merge(rv[["review_id", "真实归因", "次要归因", "是否反讽", "命中词"]],
                   left_on="评价ID", right_on="review_id", how="left")
    g["一级一致"] = np.where(g.真实归因_x == g.真实归因_y, "一致", "不一致")
    g["反讽一致"] = np.where(g.是否反讽_x == g.是否反讽_y, "一致", "不一致")

    def why(row):
        if row.一级一致 == "不一致":
            return f"人工判 {row.真实归因_x}，规则判 {row.真实归因_y}（命中词：{row.命中词}）"
        if row.真实归因_x == "信息不足":
            return "规则与人工同为信息不足；业务动作需回访，规则无法替代"
        if row.次要归因_x and not row.次要归因_y:
            return f"一级一致；人工标注次要归因 {row.次要归因_x}，规则单标签未输出"
        return "一级与次要均一致"

    g["差异说明"] = g.apply(why, axis=1)
    g["人工归因"] = g.真实归因_x
    g["规则归因"] = g.真实归因_y
    out_cols = ["评价ID", "星级", "原始文本", "字面情感", "是否反讽_x", "人工归因", "规则归因", "次要归因_x",
                "证据", "一级一致", "反讽一致", "差异说明"]
    g.rename(columns={"是否反讽_x": "是否反讽"}).to_csv(
        os.path.join(ROOT, "06_过程", "对账表", "对账表_人工vs规则30条.csv"), index=False, encoding="utf-8-sig")

    n = len(g)
    err1 = int((g.一级一致 == "不一致").sum())
    err2 = int((g.反讽一致 == "不一致").sum())
    stats["对账样本"] = n
    stats["一级归因误差条数"] = err1
    stats["一级归因误差率%"] = round(err1 / n * 100, 2)
    stats["反讽判定误差条数"] = err2
    stats["反讽判定误差率%"] = round(err2 / n * 100, 2)
    stats["次要归因未输出条数"] = int(((g.次要归因_x.notna()) & (g.次要归因_y.isna()) & (g.一级一致 == "一致")).sum())

    # 全量反讽误用检查：若把反讽按字面情感判定，会错判多少条
    irony_all = rv[rv.是否反讽 == "是"]
    stats["反讽总数"] = len(irony_all)
    stats["反讽中1星占比%"] = round((irony_all.star == 1).mean() * 100, 2)
    stats["反讽中2星占比%"] = round((irony_all.star == 2).mean() * 100, 2)
    stats["反讽中3星占比%"] = round((irony_all.star == 3).mean() * 100, 2)

    # ---------- 交叉分析 ----------
    cross1 = pd.crosstab(usable.真实归因, usable.star)
    cross1.to_csv(os.path.join(MID, "交叉_归因x星级.csv"), encoding="utf-8-sig")

    usable_img = usable.copy()
    tab_img = usable_img.groupby("真实归因").apply(
        lambda d: pd.Series({"差评数": len(d), "有图占比%": round((d.has_image == "是").mean() * 100, 2)}),
        include_groups=False)
    tab_img.to_csv(os.path.join(MID, "交叉_归因x带图.csv"), encoding="utf-8-sig")

    # 月度：差评率、反讽占比
    m = rv.assign(ym=rv.date.dt.to_period("M").astype(str)).groupby("ym").apply(
        lambda d: pd.Series({
            "评价数": len(d),
            "差评数": int((d.star <= 2).sum()),
            "差评率%": round((d.star <= 2).mean() * 100, 2),
            "反讽占差评%": round((d.是否反讽[d.star <= 2] == "是").mean() * 100, 2),
        }), include_groups=False)
    m.to_csv(os.path.join(MID, "月度_差评率与反讽占比.csv"), encoding="utf-8-sig")

    # ---------- 空文本借用归因（同 SKU 同月有文本差评的分布） ----------
    empty = neg[neg.真实归因 == "信息不足"].copy()
    borrow = []
    for _, row in empty.iterrows():
        same = usable[(usable.sku == row.sku) & (usable.date.dt.to_period("M") == row.date.to_period("M"))]
        if len(same) == 0:
            borrow.append({"评价ID": row.review_id, "商品": row.sku, "同款同月差评数": 0, "主要归因": "无参照", "参照占比%": np.nan})
        else:
            vc = same.真实归因.value_counts()
            borrow.append({"评价ID": row.review_id, "商品": row.sku, "同款同月差评数": len(same),
                           "主要归因": vc.index[0], "参照占比%": round(vc.iloc[0] / len(same) * 100, 1)})
    pd.DataFrame(borrow).to_csv(os.path.join(MID, "空文本借用归因.csv"), index=False, encoding="utf-8-sig")
    stats["空文本可借参照条数"] = int(pd.DataFrame(borrow)["同款同月差评数"].gt(0).sum())

    # ---------- 刷单影响 ----------
    five = rv[rv.star == 5]
    stats["五星总数"] = len(five)
    stats["刷单标记数"] = int((rv.is_brushing == "是").sum())
    ok5 = five[five.is_brushing == "否"]
    stats["剔除刷单后五星"] = len(ok5)
    # 满意度：星级均值
    stats["星级均值_全量"] = round(rv.star.mean(), 3)
    stats["星级均值_剔除刷单"] = round(rv[rv.is_brushing == "否"].star.mean(), 3)

    pd.Series(stats).to_csv(os.path.join(MID, "归因关键指标.csv"), header=["值"], encoding="utf-8-sig")
    print(pd.Series(stats).to_string())
    print("\n归因分布：\n", pd.DataFrame({"归因": dist.index, "n": dist.values, "pct": dist_pct.values}).to_string(index=False))
    print("\n对账差异：\n", g[g.一级一致 == "不一致"][["评价ID", "人工归因", "规则归因", "差异说明"]].to_string(index=False))
    print("\n月度：\n", m.to_string())


if __name__ == "__main__":
    main()
