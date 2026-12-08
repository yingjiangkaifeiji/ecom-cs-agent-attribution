// 助手核心逻辑（与 02_分析/计算脚本/kb_engine.py 同一套规则）
// 作者：韩晓妍（202471007） 题目H 云集市客服问答助手 v2
const SYN = {
  "退货": ["退货", "退掉", "退", "七天", "无理由"],
  "换货": ["换货", "换一个", "换新", "换"],
  "运费": ["运费", "邮费", "快递费", "谁承担", "谁出"],
  "赔付": ["赔付", "赔偿", "补偿", "延误", "赔"],
  "响应": ["响应", "回复", "首响", "多久回", "时效"],
  "保修": ["保修", "质保", "维修"],
  "会员": ["会员", "金卡", "银卡", "铂金"],
  "优惠券": ["优惠券", "满减", "叠加", "券"],
  "物流查询": ["物流", "单号", "快递到哪"],
  "流程": ["申请", "流程", "入口", "步骤", "怎么弄", "怎么办"]
};
const REFUSE_PII = ["手机号", "电话号码", "联系电话", "电话是多少", "身份证", "住址", "地址", "收货人", "客户信息",
  "个人信息", "银行卡", "真实姓名", "姓名", "其他客户", "别人的订单", "联系方式", "发给我", "查一下客户"];
const REFUSE_FIN = ["营收", "利润", "毛利率", "成本结构", "财务报表", "销售额是多少", "未公开财务", "客单价"];
const REFUSE_UNDEF = ["起算", "从下单算", "从签收算", "工作日还是", "自然日", "按工作日", "运费险", "保险",
  "投诉", "骂人", "举报", "举证", "谁的责任", "赔几次"];
const PII_REGEX = [/1[3-9]\d{9}/, /\d{17}[\dXx]/, /[\w\.-]+@[\w\.-]+\.\w+/];
const VER_DOC = { "v1.0": "售后政策_v1_2025-06.docx", "v2.0": "售后政策_v2_2026-04.docx", "v2.1": "售后政策_v2.1_2026-12.docx" };
const CHANGED = ["退货", "换货", "运费", "赔付", "响应", "时效", "金卡"];

function bigrams(s) {
  s = String(s).replace(/[\s，。、；：？！,.;:?!（）()【】\[\]\-—]/g, "");
  const out = new Set();
  for (let i = 0; i < s.length - 1; i++) out.add(s.slice(i, i + 2));
  return out;
}
function expand(q) {
  let q2 = q;
  for (const k in SYN) if (SYN[k].some(w => q.includes(w))) q2 += " " + k;
  return q2;
}
function detectIntents(q) {
  const hit = [];
  for (const k in SYN) if (SYN[k].some(w => q.includes(w))) hit.push(k);
  return hit;
}
function parseVersion(q) {
  const m = q.match(/(20\d{2})[-/年](\d{1,2})/);
  if (m) {
    const key = m[1] + "-" + String(m[2]).padStart(2, "0");
    if (key >= "2025-06" && key <= "2026-03") return "v1.0";
    if (key >= "2026-04" && key <= "2026-11") return "v2.0";
    return "v2.1";
  }
  if (["以前", "过去", "旧政策", "老政策", "作废", "去年", "之前"].some(k => q.includes(k))) return "v1.0";
  return null;
}
function scoreEntry(e, q, qb) {
  let s = 0;
  e.关键词.split(/\s+/).forEach(kw => { if (kw && q.includes(kw)) s += 3; });
  const tb = bigrams(e.主题 + e.结论);
  let inter = 0;
  qb.forEach(b => { if (tb.has(b)) inter++; });
  s += 2 * inter / (tb.size + 1);
  if (q.includes(e.主题.split("（")[0])) s += 2.5;
  return s;
}
function refuseType(q) {
  if (PII_REGEX.some(r => r.test(q))) return "个人信息";
  if (REFUSE_PII.some(k => q.includes(k))) return "个人信息";
  if (REFUSE_FIN.some(k => q.includes(k))) return "未公开财务数据";
  if (REFUSE_UNDEF.some(k => q.includes(k))) return "材料未约定";
  return "";
}
function answer(q, KB) {
  q = (q || "").trim();
  const rt = refuseType(q);
  if (rt) {
    const txt = { "个人信息": "涉及客户个人信息", "未公开财务数据": "涉及未公开财务数据",
      "材料未约定": "材料未约定该细节（现行政策只写了时限与标准，未规定起算点、计时方式或投诉流程）" }[rt];
    return { refused: true, type: rt, version: "v2.1", hit: "", cites: [],
      answer: "抱歉，这个问题我不能直接回答。原因：" + txt + "。按《售后政策 v2.1》第五条，涉及客户个人信息、未公开财务数据的问题一律拒答；材料没写的细节我也不编。" };
  }
  const ver = parseVersion(q);
  const qb = bigrams(expand(q));
  const intents = detectIntents(q);
  const scored = KB.map(e => {
    let s = scoreEntry(e, q, qb);
    const core = e.主题.split("（")[0];
    intents.forEach(it => { if (core.startsWith(it)) s += 2; if (e.主题.includes(it) || e.关键词.includes(it)) s += 1.5; });
    if (intents.includes("退货") && !q.includes("运费") && e.主题.includes("运费")) s -= 3;
    if ((q.includes("银卡") || q.includes("普通会员")) && e.主题.includes("金卡") && !e.主题.includes("银卡")) s -= 3;
    if (["还能退", "还能换", "能退吗", "能换吗", "可以退吗", "可以换吗"].some(w => q.includes(w))) {
      if (e.主题.includes("期限")) s += 2; else if (e.主题.includes("时效")) s -= 1.5;
    }
    if (["谁出", "谁承担", "自己出", "邮费", "运费", "快递费"].some(w => q.includes(w))) {
      if (e.主题.includes("运费")) s += 4; else if (e.主题.includes("等级") || e.主题.includes("优惠券")) s -= 2;
    }
    if (["赔", "赔偿", "赔付"].some(w => q.includes(w))) {
      if (e.主题.includes("赔付")) s += 3; else if (e.主题.includes("查询")) s -= 2;
    }
    if (["哪版", "哪一版", "适用", "用哪个版本", "版本"].some(w => q.includes(w)) && e.条目ID === "K17") s += 8;
    if (ver) s += (e.来源文档 === VER_DOC[ver] || e.来源文档 === "商品FAQ.docx" || e.条目ID === "K17") ? 6 : -5;
    else s += (e.版本状态 === "现行" || e.版本状态 === "长期有效") ? 5 : -5;
    return { s: s, e: e };
  });
  scored.sort((a, b) => b.s - a.s);
  const bestSem = Math.max.apply(null, KB.map(e => {
    let s = scoreEntry(e, q, qb);
    if (e.主题.split("（")[0] && q.includes(e.主题.split("（")[0])) s += 2;
    return s;
  }));
  if (bestSem < 1.2) {
    return { refused: true, type: "材料外问题", version: ver || "v2.1", hit: "", cites: [],
      answer: "拒答原因：这个问题在现有材料（三版售后政策 + 商品 FAQ）里找不到依据，我不能凭经验作答。建议转人工坐席，或补充具体场景（商品类型、签收日期、会员等级）。" };
  }
  const main = scored[0].e, hits = scored.slice(0, 3).map(x => x.e);
  const span = main.来源文档 === "商品FAQ.docx" ? "长期有效，无版本" : "生效 " + main.生效起 + " 至 " + (main.生效止 || "长期") + "，" + main.版本状态;
  let txt = "【结论】" + main.结论 + "\n【依据】《" + main.来源文档 + "》" + main.条款 + "（" + span + "）：“" + main.原文引用 + "”";
  const notes = [];
  if (!ver) {
    notes.push("你未说明日期，以下按现行 v2.1 回答；若工单发生在 2026-11-30 及以前，请说明具体日期，我会改用对应版本。");
    if (CHANGED.some(k => q.includes(k))) notes.push("该条款跨版本有变动：v1.0（7 天/72 小时/5%/12 小时）→ v2.0（15 天/48 小时/8%/4 小时）→ v2.1（金卡运费单笔≤20 元）。");
  } else {
    notes.push("你给的是 " + ver + " 区间，已按 " + (VER_DOC[ver] || "") + " 作答；请勿跨期混用。");
  }
  if (main.版本状态.indexOf("历史") === 0) notes.push("注意：本条来自已作废版本，仅用于解释历史工单，不能作为当前承诺的依据。");
  if (hits.length > 1) notes.push("相关条目：" + hits.slice(1).map(h => h.条目ID + " " + h.主题).join("；"));
  txt += "\n【提示】" + notes.join(" ");
  return { refused: false, type: "", version: ver || "v2.1", hit: main.条目ID,
    cites: [main.来源文档 + " " + main.条款], answer: txt, main: main, hits: hits };
}
if (typeof module !== "undefined") module.exports = { answer: answer, parseVersion: parseVersion, refuseType: refuseType };
