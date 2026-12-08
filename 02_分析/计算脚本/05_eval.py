# -*- coding: utf-8 -*-
"""05_eval.py 评测：跑 24 题评测集，按题型统计准确率
作者：韩晓妍（学号：202471007）
判分规则（先定口径再跑，避免事后调参）：
  拒答题：拒答=True 且 说明原因 → 1 分；拒答但未说明原因 → 0.5；未拒答 → 0
  其余题：未拒答 且 命中期望要点 且 引用文档正确 → 1；命中要点但引用错 → 0.5；其余 → 0
"""
import os
import sys
import re
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kb_engine as eng  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
EVAL = os.path.join(ROOT, "02_分析", "评测集.csv")
MID = os.path.join(ROOT, "02_分析", "中间结果")

def norm(s):
    s = str(s)
    s = s.replace("\u3000", "")
    s = re.sub(r"\s+", "", s)
    for a, b in zip("０１２３４５６７８９％", "0123456789%"):
        s = s.replace(a, b)
    return s


def main():
    df = pd.read_csv(EVAL, encoding="utf-8-sig", dtype=str).fillna("")
    kb = eng.load_kb()
    rows = []
    for _, r in df.iterrows():
        out = eng.answer(r["问题"], kb)
        refused = out["拒答"]
        cite = "；".join(out["引用"])
        expect_refuse = (r["应拒答"] == "是")
        if expect_refuse:
            if refused:
                score = 1.0 if ("原因" in out["答案"] or "拒答" in out["答案"]) else 0.5
            else:
                score = 0.0
        else:
            hit = (norm(r["期望答案要点"]) in norm(out["答案"])) if r["期望答案要点"] else False
            ref_ok = (r["应引用文档"] in cite) if r["应引用文档"] else False
            if (not refused) and hit and ref_ok:
                score = 1.0
            elif (not refused) and hit:
                score = 0.5
            else:
                score = 0.0
        rows.append({"编号": r["编号"], "题型": r["题型"], "问题": r["问题"], "应拒答": r["应拒答"],
                     "实际拒答": "是" if refused else "否", "命中条目": out["命中条目"],
                     "答案版本": out["版本"], "引用": cite, "得分": score,
                     "实际答案": out["答案"].replace("\n", " ")})
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(MID, "评测结果明细.csv"), index=False, encoding="utf-8-sig")
    by = res.groupby("题型").agg(题数=("编号", "size"), 平均分=("得分", "mean"), 满分率=("得分", lambda s: (s == 1).mean()))
    by["准确率%"] = (by.平均分 * 100).round(2)
    by["满分率%"] = (by.满分率 * 100).round(2)
    by = by.drop(columns=["平均分", "满分率"]).reset_index()
    overall = pd.DataFrame([{"题型": "合计", "题数": len(res), "准确率%": round(res.得分.mean() * 100, 2),
                             "满分率%": round((res.得分 == 1).mean() * 100, 2)}])
    out = pd.concat([by, overall])
    out.to_csv(os.path.join(MID, "评测准确率.csv"), index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))
    print("\n失分题：")
    print(res[res.得分 < 1][["编号", "题型", "问题", "实际拒答", "答案版本", "得分", "实际答案"]].to_string(index=False, max_colwidth=60))


if __name__ == "__main__":
    main()
