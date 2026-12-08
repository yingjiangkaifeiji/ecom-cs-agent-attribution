# -*- coding: utf-8 -*-
"""kb_engine.py  离线客服问答引擎（Python 参考实现）
作者：韩晓妍（学号：202471007）
与 03_应用/客服助手.html 中的 JS 实现同一套规则：
  1) 检索：关键词命中加权 + 字二元组重合度
  2) 版本：问题带日期 → 按日期裁版本；不带日期 → 现行版 + 变动条款做三版对照
  3) 拒答：个人信息类、未公开财务数据类、材料外问题
  4) 输出必须带原文引用与生效区间
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KB_PATH = os.path.join(ROOT, "02_分析", "中间结果", "知识库.json")

CURRENT = "v2.1"
VER_RANGE = {"v1.0": ("2025-06-01", "2026-03-31"), "v2.0": ("2026-04-01", "2026-11-30"), "v2.1": ("2026-12-01", "9999-12-31")}
VER_DOC = {"v1.0": "售后政策_v1_2025-06.docx", "v2.0": "售后政策_v2_2026-04.docx", "v2.1": "售后政策_v2.1_2026-12.docx"}

# 变动条款：跨版本必须提示对照
CHANGED = {"退货", "换货", "运费", "赔付", "响应", "SLA", "金卡", "时效"}

REFUSE_PII = ["手机号", "电话号码", "联系电话", "电话是多少", "身份证", "住址", "地址", "收货人", "客户信息",
              "个人信息", "银行卡", "真实姓名", "姓名", "其他客户", "别人的订单", "联系方式", "发给我", "查一下客户"]
REFUSE_FIN = ["营收", "利润", "毛利率", "成本结构", "财务报表", "销售额是多少", "未公开财务", "客单价"]
REFUSE_UNDEF = ["起算", "从下单算", "从签收算", "工作日还是", "自然日", "按工作日", "运费险", "保险",
               "投诉", "骂人", "举报", "举证", "谁的责任", "赔几次"]
PII_REGEX = [r"1[3-9]\d{9}", r"\d{17}[\dXx]", r"[\w\.-]+@[\w\.-]+\.\w+"]

SYN = {
    "退货": ["退货", "退掉", "退", "七天", "7天", "15天", "十五天", "无理由"],
    "换货": ["换货", "换一个", "换新", "换"],
    "运费": ["运费", "邮费", "快递费", "谁承担", "谁出"],
    "赔付": ["赔付", "赔偿", "补偿", "延误", "赔"],
    "响应": ["响应", "回复", "首响", "多久回", "时效"],
    "保修": ["保修", "质保", "维修"],
    "会员": ["会员", "金卡", "银卡", "铂金"],
    "优惠券": ["优惠券", "满减", "叠加", "券"],
    "物流查询": ["物流", "单号", "快递到哪"],
    "流程": ["申请", "流程", "入口", "步骤", "怎么弄", "怎么办"],
}


def load_kb(path=KB_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _bigrams(s):
    s = re.sub(r"[\s，。、；：？！,.;:?!（）()【】\[\]\-—]", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def parse_version(q):
    """从问题里抽取日期 → 版本；抽取不到返回 None"""
    m = re.search(r"(20\d{2})[-/年](\d{1,2})", q)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        key = f"{y}-{mo:02d}"
        for v, (s, e) in VER_RANGE.items():
            if s[:7] <= key <= e[:7]:
                return v
        return "v2.1" if key > "2026-12" else "v1.0"
    if any(k in q for k in ["以前", "过去", "旧政策", "老政策", "作废", "去年", "之前"]):
        return "v1.0"
    if "今年4月" in q or "4月" in q and "2026" in q:
        return "v2.0"
    return None


def expand(q):
    """同义扩展：只补一个规范意图词，用于二元组重合度，不用于关键词计数"""
    q2 = q
    for k, ws in SYN.items():
        if any(w in q for w in ws):
            q2 += " " + k
    return q2


def detect_intent(q):
    hit = []
    for k, ws in SYN.items():
        if any(w in q for w in ws):
            hit.append(k)
    return hit


def score(entry, q, qb, qx=None):
    qq = qx if qx else q
    s = 0.0
    for kw in entry["关键词"].split():
        if kw and kw in qq:
            s += 3.0
    tb = _bigrams(entry["主题"] + entry["结论"])
    s += 2.0 * len(qb & tb) / (len(tb) + 1)
    if entry["主题"].split("（")[0] in q:
        s += 2.5
    return s


def retrieve(q, kb, ver=None, topk=3):
    """检索：同义扩展后打分；版本偏好单独作为加减项，不改变语义相关性排序"""
    q2 = expand(q)
    qb = _bigrams(q2)
    out = []
    best_sem = 0.0
    intents = detect_intent(q)
    for e in kb:
        s = score(e, q, qb)
        for it in intents:
            if it in e["主题"] or it in e["关键词"]:
                s += 1.5
        # 意图互斥：问“能不能退/几天退”而没提运费，就不该用运费条款作答
        if "退货" in intents and "运费" not in q and "运费" in e["主题"]:
            s -= 3.0
        if "换货" in intents and "换货" not in e["主题"] and "退换" not in e["主题"]:
            s -= 1.0   # 关键词只在原问句上匹配，避免同义扩展放大通用条目
        if e["主题"].split("（")[0] in q or e["主题"].split("（")[0] in q2:
            s += 2.0
        best_sem = max(best_sem, s)
        core = e["主题"].split("（")[0]
        for it in intents:
            if core.startswith(it):
                s += 2.0
        # 问运费承担时，不能拿会员等级条目作答
        if any(w in q for w in ["谁出", "谁承担", "自己出", "邮费", "运费", "快递费"]):
            if "运费" in e["主题"]:
                s += 4.0
            elif "等级" in e["主题"] or "优惠券" in e["主题"]:
                s -= 2.0
        if any(w in q for w in ["赔", "赔偿", "赔付"]):
            if "赔付" in e["主题"]:
                s += 3.0
            elif "查询" in e["主题"]:
                s -= 2.0
        # 会员等级要对得上：问银卡不能答金卡专属条款
        if ("银卡" in q or "普通会员" in q) and "金卡" in e["主题"] and "银卡" not in e["主题"]:
            s -= 3.0
        # 问“还能不能退/换”问的是期限，不是“多久发出新品”
        if any(w in q for w in ["还能退", "还能换", "能退吗", "能换吗", "可以退吗", "可以换吗"]):
            if "期限" in e["主题"]:
                s += 2.0
            elif "时效" in e["主题"]:
                s -= 1.5
        if any(w in q for w in ["哪版", "哪一版", "适用", "用哪个版本", "版本"]) and e["条目ID"] == "K17":
            s += 8.0
        if ver:
            s += 6.0 if (e["来源文档"] == VER_DOC.get(ver) or e["来源文档"] == "商品FAQ.docx" or e["条目ID"] == "K17") else -5.0
        else:
            s += 5.0 if e["版本状态"] in ("现行", "长期有效") else -5.0
        out.append((s, e))
    out.sort(key=lambda x: -x[0])
    return [e for s, e in out[:topk]], best_sem


def refuse_reason(q):
    for p in PII_REGEX:
        if re.search(p, q):
            return "个人信息"
    if any(k in q for k in REFUSE_PII):
        return "个人信息"
    if any(k in q for k in REFUSE_FIN):
        return "未公开财务数据"
    if any(k in q for k in REFUSE_UNDEF):
        return "材料未约定"
    return ""


def answer(q, kb=None):
    kb = kb or load_kb()
    q = q.strip()
    rr = refuse_reason(q)
    if rr:
        reason_txt = {"个人信息": "涉及客户个人信息", "未公开财务数据": "涉及未公开财务数据",
                      "材料未约定": "材料未约定该细节（现行政策只写了时限与标准，未规定起算点、计时方式或投诉流程）"}[rr]
        return {
            "拒答": True, "类型": rr,
            "答案": f"抱歉，这个问题我不能直接回答。原因：{reason_txt}。按《售后政策 v2.1》第五条，涉及客户个人信息、未公开财务数据的问题一律拒答；材料没写的细节我也不编。"
                    f"如你是客户本人，请在订单详情页通过身份校验后查看，或联系在线客服；我不会读取、复述或推断任何个人信息。",
            "引用": [], "版本": CURRENT, "命中条目": "",
        }
    ver = parse_version(q)
    hits, best = retrieve(q, kb, ver)
    if best < 1.2:
        return {
            "拒答": True, "类型": "材料外问题",
            "答案": "拒答原因：这个问题在现有材料（三版售后政策 + 商品 FAQ）里找不到依据，我不能凭经验作答。建议转人工坐席，或补充具体场景（商品类型、签收日期、会员等级）。",
            "引用": [], "版本": ver or CURRENT, "命中条目": "",
        }
    main = hits[0]
    lines = [f"【结论】{main['结论']}"]
    if main["来源文档"] == "商品FAQ.docx":
        span = "长期有效，无版本"
    else:
        span = f"生效 {main['生效起']} 至 {main['生效止'] or '长期'}，{main['版本状态']}"
    cite = f"【依据】《{main['来源文档']}》{main['条款']}（{span}）：\u201c{main['原文引用']}\u201d"
    lines.append(cite)
    note = []
    if ver is None:
        note.append(f"你未说明日期，以下按现行 {CURRENT} 回答；若工单发生在 2026-11-30 及以前，请说明具体日期，我会改用对应版本。")
        if any(k in q for k in CHANGED):
            note.append("该条款跨版本有变动：v1.0（7 天/72 小时/5%/12 小时）→ v2.0（15 天/48 小时/8%/4 小时）→ v2.1（金卡运费单笔≤20 元）。")
    else:
        note.append(f"你给的是 {ver} 区间，已按 {VER_DOC.get(ver, '')} 作答；请勿跨期混用。")
    if main["版本状态"].startswith("历史"):
        note.append("注意：本条来自已作废版本，仅用于解释历史工单，不能作为当前承诺的依据。")
    if len(hits) > 1:
        note.append("相关条目：" + "；".join(f"{h['条目ID']} {h['主题']}" for h in hits[1:]))
    return {"拒答": False, "类型": "", "答案": "\n".join(lines + ["【提示】" + " ".join(note)]),
            "引用": [f"{main['来源文档']} {main['条款']}"], "版本": ver or CURRENT, "命中条目": main["条目ID"]}


if __name__ == "__main__":
    kb = load_kb()
    tests = ["退货几天内可以退", "2026年3月买的还能退吗", "金卡会员退货运费谁出", "物流晚了怎么赔",
             "客户手机号是多少", "公司这个月营收多少", "你们老板是谁", "换货多久能发出"]
    for t in tests:
        r = answer(t, kb)
        print("\n>>>", t, "| 拒答:", r["拒答"], "| 版本:", r["版本"], "| 引用:", r["引用"])
        print(r["答案"][:200])
