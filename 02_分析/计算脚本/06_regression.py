# -*- coding: utf-8 -*-
"""06_regression.py 压力集与盲测回归（助手 v2）
作者：韩晓妍（202471007）
盲测集在助手 v1 上首跑为 50%（B01/B02/B03 三类失败），修正后此处做回归，明确标注“回归、非盲测”。
"""
import os, re, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kb_engine as eng
ROOT = os.path.dirname(os.path.dirname(HERE)); MID = os.path.join(ROOT, "02_分析", "中间结果")

def norm(s): return re.sub(r"\s+", "", str(s))

def run(csv, tag):
    df = pd.read_csv(os.path.join(ROOT, "02_分析", csv), encoding="utf-8-sig", dtype=str).fillna("")
    kb = eng.load_kb(); rows = []
    for _, r in df.iterrows():
        o = eng.answer(r["问题"], kb); cite = "；".join(o["引用"])
        if r["应拒答"] == "是":
            s = 1.0 if o["拒答"] else 0.0
        else:
            hit = norm(r["期望答案要点"]) in norm(o["答案"]) if r["期望答案要点"] else False
            ref = (r["应引用文档"] in cite) if r["应引用文档"] else False
            s = 1.0 if (not o["拒答"] and hit and ref) else (0.5 if (not o["拒答"] and hit) else 0.0)
        rows.append({"集合": tag, "编号": r["编号"], "问题": r["问题"], "应拒答": r["应拒答"],
                     "实际拒答": "是" if o["拒答"] else "否", "命中条目": o["命中条目"], "得分": s,
                     "实际答案": o["答案"].replace("\n", " ")})
    return pd.DataFrame(rows)

res = pd.concat([run("压力测试_8题.csv", "压力集8题"), run("盲测_6题.csv", "盲测集6题")])
res.to_csv(os.path.join(MID, "回归结果_压力集与盲测集.csv"), index=False, encoding="utf-8-sig")
sm = res.groupby("集合").agg(题数=("编号", "size"), 得分=("得分", "sum"))
sm["准确率%"] = (sm.得分 / sm.题数 * 100).round(2)
sm.to_csv(os.path.join(MID, "回归准确率.csv"), encoding="utf-8-sig")
print(sm.to_string())
print(res[res.得分 < 1][["集合", "编号", "问题", "实际拒答", "实际答案"]].to_string(index=False, max_colwidth=60))
