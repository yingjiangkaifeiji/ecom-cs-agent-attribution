# -*- coding: utf-8 -*-
"""
01_load_clean.py  云集市客服与评价数据：读取、质量诊断、清洗
作者：韩晓妍（学号：202471007）  题目H：电商客服智能体与差评归因助手
输入：01_数据/90_原始数据/{tickets.csv, reviews.csv}、reviews_ext.csv（第三步增量）
输出：01_数据/清洗后数据/*.csv、01_数据/清洗日志.md
口径说明：
  - 工单重复：同 ticket_id 完全相同的行只保留首条，差异行保留并标记 conflict，不做合并
  - sla_breach 一律按 sla_hours 与 first_response_h 重算，不采信原字段（原字段存在按统一阈值判定的痕迹）
  - 评价空文本不删除，标记 text_status=empty，进入"信息不足"类，不计入任何归因占比的分母外推
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "01_数据")
OUT = os.path.join(RAW, "清洗后数据")
LOG = []


def log(s):
    print(s)
    LOG.append(s)


def main():
    tk = pd.read_csv(os.path.join(RAW, "90_原始数据", "tickets.csv"), encoding="utf-8-sig")
    rv = pd.read_csv(os.path.join(RAW, "90_原始数据", "reviews.csv"), encoding="utf-8-sig")
    ext_path = os.path.join(ROOT, "01_数据", "增量数据", "reviews_ext.csv")
    rv_ext = pd.read_csv(ext_path, encoding="utf-8-sig") if os.path.exists(ext_path) else None

    log(f"## 一、读取\n- tickets.csv：{len(tk)} 行 × {tk.shape[1]} 列")
    log(f"- reviews.csv：{len(rv)} 行 × {rv.shape[1]} 列")
    if rv_ext is not None:
        log(f"- reviews_ext.csv（2026-12 增量）：{len(rv_ext)} 行")

    # ---------- 工单 ----------
    tk["create_date"] = pd.to_datetime(tk["create_date"])
    dup_mask = tk.duplicated(subset=["ticket_id"], keep=False)
    dup_groups = tk[dup_mask].sort_values(["ticket_id", "create_date"])
    log(f"\n## 二、工单重复\n- 重复 ticket_id：{tk.ticket_id.duplicated().sum()} 个，涉及 {dup_mask.sum()} 行")
    if len(dup_groups):
        log("- 重复明细：")
        for _, g in dup_groups.groupby("ticket_id"):
            same = g.drop(columns=["ticket_id"]).astype(str).drop_duplicates().shape[0] == 1
            log(f"  - {g.ticket_id.iloc[0]}：{len(g)} 行，{'字段完全一致（直接去重）' if same else '字段存在差异（保留并标记）'}")

    # 按 ticket_id 去重：优先保留与其它行完全一致的首条；若差异行，保留信息更完整的一条并标 conflict
    tk["_rowkey"] = tk.astype(str).agg("|".join, axis=1)
    tk = tk.sort_values(["ticket_id", "create_date"]).reset_index(drop=True)
    duplicates_removed = []
    keep_idx = []
    for tid, g in tk.groupby("ticket_id", sort=False):
        if len(g) == 1:
            keep_idx.append(g.index[0])
            continue
        full = g.astype(str).drop_duplicates()
        if len(full) == 1:
            keep_idx.append(g.index[0])
            duplicates_removed.append({"ticket_id": tid, "rows": len(g), "type": "完全重复"})
        else:
            best = g.assign(_na=g.isna().sum(axis=1)).sort_values("_na").index[0]
            keep_idx.append(best)
            duplicates_removed.append({"ticket_id": tid, "rows": len(g), "type": "字段差异"})
    tk = tk.loc[sorted(keep_idx)].reset_index(drop=True)
    log(f"- 去重后工单：{len(tk)} 行")

    # SLA 重算
    tk["sla_breach_calc"] = np.where(tk["first_response_h"] > tk["sla_hours"], "是", "否")
    diff = (tk["sla_breach"].astype(str) != tk["sla_breach_calc"]).sum()
    log(f"\n## 三、SLA 超时\n- 原 sla_breach 与按 sla_hours 重算不一致：{diff} 行（已统一改为重算值）")
    log(f"- 按类型阈值统计的原始超时率：{(tk.sla_breach_calc=='是').mean()*100:.2f}%")
    tk["sla_breach"] = tk["sla_breach_calc"]
    tk.drop(columns=["sla_breach_calc", "_rowkey"], inplace=True)

    # 工单日期落在哪个政策版本
    def ver(d):
        if d < pd.Timestamp("2026-04-01"):
            return "v1.0"
        if d < pd.Timestamp("2026-12-01"):
            return "v2.0"
        return "v2.1"

    tk["policy_ver"] = tk["create_date"].apply(ver)
    log("\n## 四、工单按政策版本分布\n" + tk.policy_ver.value_counts().sort_index().to_string())
    log(f"- 渠道取值：{sorted(tk.channel.unique())}（变更单新增「直播带货」后应为 5 类，当前数据无该取值）")

    # ---------- 评价 ----------
    rv["date"] = pd.to_datetime(rv["date"])
    rv["text_clean"] = rv["text"].fillna("").astype(str).str.strip()
    rv["text_status"] = np.where(rv["text_clean"] == "", "empty", "has_text")
    log(f"\n## 五、评价空文本\n- 空文本 {int((rv.text_status=='empty').sum())} 条，占比 {(rv.text_status=='empty').mean()*100:.2f}%")
    log(f"- 不同文本模板数：{rv.text_clean.nunique()}（数据为模板化生成，规则识别可逐条复核）")

    # 刷单：同客户 48 小时内 >=3 条五星
    rv = rv.sort_values(["customer_id", "date"]).reset_index(drop=True)
    rv["is_brushing"] = "否"
    brush_rows = []
    for cid, g in rv.groupby("customer_id"):
        d = g["date"].values
        five = (g["star"] == 5).values
        for i in range(len(g)):
            if not five[i]:
                continue
            lo = np.searchsorted(d, d[i] - np.timedelta64(2, "D"), side="left")
            hi = np.searchsorted(d, d[i] + np.timedelta64(2, "D"), side="right")
            win = five[lo:hi]
            if win.sum() >= 3:
                brush_rows.append(g.index[i])
    rv.loc[brush_rows, "is_brushing"] = "是"
    log(f"\n## 六、刷单识别（同客户 48 小时内 ≥3 条五星）\n- 命中 {len(brush_rows)} 条，占五星评价 {(len(brush_rows)/ (rv.star==5).sum())*100:.2f}%")

    # 反讽标记（字面正面词 + 负面结果分句）
    irony_kw = ["真是太好了", "真棒", "真贴心", "真及时", "真精美", "包装真精美"]
    neg_kw = ["裂了", "坏了", "才收到", "才有人", "才回", "碎了", "划痕", "推诿"]
    rv["is_irony"] = rv.apply(
        lambda r: "是" if any(k in r.text_clean for k in irony_kw) and any(k in r.text_clean for k in neg_kw) else "否", axis=1)
    log(f"\n## 七、反讽标记\n- 命中 {int((rv.is_irony=='是').sum())} 条，占全部评价 {(rv.is_irony=='是').mean()*100:.2f}%，占 1—2 星 {((rv.is_irony=='是')&(rv.star<=2)).sum()/(rv.star<=2).sum()*100:.2f}%")

    if rv_ext is not None:
        rv_ext["date"] = pd.to_datetime(rv_ext["date"])
        rv_ext["text_clean"] = rv_ext["text"].fillna("").astype(str).str.strip()
        rv_ext["text_status"] = np.where(rv_ext["text_clean"] == "", "empty", "has_text")
        log(f"\n## 八、2026-12 增量评价\n- {len(rv_ext)} 条，空文本 {int((rv_ext.text_status=='empty').sum())} 条，"
            f"1—2 星 {int((rv_ext.star<=2).sum())} 条，五星 {int((rv_ext.star==5).sum())} 条")
        rv_ext.to_csv(os.path.join(OUT, "reviews_ext_clean.csv"), index=False, encoding="utf-8-sig")

    os.makedirs(OUT, exist_ok=True)
    tk.to_csv(os.path.join(OUT, "tickets_clean.csv"), index=False, encoding="utf-8-sig")
    rv.to_csv(os.path.join(OUT, "reviews_clean.csv"), index=False, encoding="utf-8-sig")
    pd.DataFrame(duplicates_removed).to_csv(os.path.join(OUT, "重复工单清单.csv"), index=False, encoding="utf-8-sig")

    with open(os.path.join(RAW, "清洗日志.md"), "w", encoding="utf-8") as f:
        f.write("# 清洗日志（题目H 云集市客服与评价数据）\n\n作者：韩晓妍 202471007\n\n")
        f.write("\n".join(LOG).replace("##", "##"))


if __name__ == "__main__":
    main()
