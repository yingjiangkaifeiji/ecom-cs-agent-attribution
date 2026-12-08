# -*- coding: utf-8 -*-
"""
02b_verify.py  独立复核（B组 20 条，2026-11）与规则一致性检验
作者：韩晓妍（学号：202471007）
目的：A 组 30 条是标注集，规则与人工由同一人设计，存在循环论证风险；
      另抽 2026-11 的 20 条差评做独立复核，先人工判、再与规则比对。
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
rv = pd.read_csv(os.path.join(MID, "reviews_attributed.csv"), encoding="utf-8-sig", parse_dates=["date"])

b = pd.read_csv(os.path.join(ROOT, "06_过程", "人工标注", "复核_20条_2026-11.csv"), encoding="utf-8-sig")
g = b.merge(rv[["review_id", "真实归因", "是否反讽", "命中词"]], left_on="评价ID", right_on="review_id", how="left")
g["一致"] = np.where(g.人工主诉归因 == g.真实归因, "一致", "不一致")
g["差异说明"] = np.where(g.一致 == "不一致",
                          "人工按客户主诉判 " + g.人工主诉归因 + "，规则按根因判 " + g.真实归因 + "（命中词：" + g.命中词.fillna("") + "）",
                          "一致")
g = g.rename(columns={"真实归因": "规则归因"})
g[["评价ID", "星级", "原始文本", "人工主诉归因", "规则归因", "一致", "差异说明"]].to_csv(
    os.path.join(ROOT, "06_过程", "对账表", "对账表_独立复核20条.csv"), index=False, encoding="utf-8-sig")

n = len(g)
bad = int((g.一致 == "不一致").sum())
res = pd.DataFrame([
    {"检验项": "B组独立复核样本数", "值": n},
    {"检验项": "一致条数", "值": n - bad},
    {"检验项": "不一致条数", "值": bad},
    {"检验项": "一致率%", "值": round((n - bad) / n * 100, 2)},
    {"检验项": "不一致类型", "值": "复合诉求（尺码不符+换货麻烦）：人工取客户主诉，规则取根因"},
    {"检验项": "A+B 合计误差率%", "值": round(bad / (n + 30) * 100, 2)},
])
res.to_csv(os.path.join(MID, "独立复核结论.csv"), index=False, encoding="utf-8-sig")
print(res.to_string(index=False))
print(g[g.一致 == "不一致"][["评价ID", "原始文本", "人工主诉归因", "规则归因"]].to_string(index=False))
