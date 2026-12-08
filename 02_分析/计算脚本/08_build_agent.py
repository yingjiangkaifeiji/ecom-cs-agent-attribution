# -*- coding: utf-8 -*-
"""08_build_agent.py 生成单文件离线客服助手 客服助手.html（内嵌知识库与检索逻辑，无外部依赖）
作者：韩晓妍（202471007）
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KB = os.path.join(ROOT, "02_分析", "中间结果", "知识库.json")
CORE = os.path.join(ROOT, "03_应用", "助手核心.js")
OUT = os.path.join(ROOT, "03_应用", "客服助手.html")

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>云集市客服问答助手 v2 · 韩晓妍 202471007</title>
<style>
  :root{--ink:#1d2733;--sub:#5b6b7c;--line:#e3e8ee;--bg:#f5f7fa;--brand:#2f5d8c;--warn:#b5504a;--ok:#3d7a5a;--chip:#eef3f8;}
  *{box-sizing:border-box;}
  body{margin:0;font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;background:var(--bg);color:var(--ink);}
  header{background:#fff;border-bottom:1px solid var(--line);padding:18px 28px;}
  header h1{margin:0 0 6px;font-size:19px;letter-spacing:.5px;}
  header p{margin:0;color:var(--sub);font-size:12.5px;line-height:1.7;}
  .wrap{display:grid;grid-template-columns:1.35fr .95fr;gap:18px;padding:18px 28px 40px;max-width:1500px;margin:0 auto;}
  @media (max-width:1100px){.wrap{grid-template-columns:1fr;}}
  .card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px;}
  .card h2{margin:0 0 12px;font-size:14px;color:var(--brand);letter-spacing:.5px;}
  .ask{display:flex;gap:8px;}
  .ask input{flex:1;padding:11px 13px;border:1px solid var(--line);border-radius:8px;font-size:14px;outline:none;}
  .ask input:focus{border-color:var(--brand);}
  .ask button{padding:11px 20px;border:0;border-radius:8px;background:var(--brand);color:#fff;font-size:14px;cursor:pointer;}
  .ask button:hover{opacity:.9;}
  .chips{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0 4px;}
  .chip{font-size:12px;padding:6px 10px;border:1px solid var(--line);border-radius:14px;background:var(--chip);color:var(--sub);cursor:pointer;}
  .chip:hover{border-color:var(--brand);color:var(--brand);}
  .ans{margin-top:14px;border:1px solid var(--line);border-radius:9px;padding:14px 16px;background:#fcfdfe;min-height:120px;font-size:13.5px;line-height:1.85;white-space:pre-wrap;}
  .ans.refuse{border-color:#e8cdca;background:#fdf7f6;}
  .tag{display:inline-block;font-size:11px;padding:2px 8px;border-radius:10px;margin-right:6px;vertical-align:middle;}
  .tag.ok{background:#e9f3ed;color:var(--ok);}
  .tag.no{background:#f8e9e7;color:var(--warn);}
  .tag.v{background:var(--chip);color:var(--brand);}
  .foot{margin-top:10px;font-size:11.5px;color:var(--sub);line-height:1.7;}
  .kb-list{max-height:520px;overflow:auto;}
  .kb-item{border-bottom:1px dashed var(--line);padding:9px 2px;font-size:12.5px;line-height:1.65;}
  .kb-item b{color:var(--ink);}
  .kb-item .src{color:var(--sub);font-size:11.5px;}
  .filter{display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap;}
  .filter span{font-size:11.5px;padding:4px 9px;border:1px solid var(--line);border-radius:12px;cursor:pointer;color:var(--sub);}
  .filter span.on{background:var(--brand);border-color:var(--brand);color:#fff;}
  details{margin-top:12px;font-size:12.5px;}
  summary{cursor:pointer;color:var(--brand);}
  table{border-collapse:collapse;width:100%;font-size:12px;margin-top:8px;}
  th,td{border:1px solid var(--line);padding:5px 7px;text-align:left;}
  th{background:#f2f5f9;}
</style>
</head>
<body>
<header>
  <h1>云集市客服问答助手 v2 <span style="font-weight:400;font-size:13px;color:var(--sub)">韩晓妍 · 202471007 · 题目H</span></h1>
  <p>离线单文件，不联网；知识库 = 售后政策 v1.0 / v2.0 / v2.1 + 商品 FAQ，共 <b id="kbn">0</b> 条，每条带来源、条款、生效区间与版本状态。回答必带原文引用；政策冲突先报版本；涉及个人信息、未公开财务数据、材料未约定细节，一律拒答。</p>
</header>
<div class="wrap">
  <div class="card">
    <h2>提问</h2>
    <div class="ask">
      <input id="q" placeholder="例：2026年5月的物流工单晚了两天能赔吗？" autocomplete="off">
      <button id="go">回答</button>
    </div>
    <div class="chips" id="chips"></div>
    <div id="out" class="ans">等待提问。</div>
    <div class="foot">
      判定顺序：拒答边界 → 版本识别（问题含日期则按日期裁版本，否则按现行 v2.1 并给跨版本提示）→ 检索（关键词加权 + 字二元组重合）→ 引用原文。
      材料外的细节（如赔付起算点、投诉流程）不给答案，直接转人工。
    </div>
    <details>
      <summary>评测结果（设计集 24 题 / 压力集 8 题 / 盲测集 6 题）</summary>
      <table>
        <tr><th>集合</th><th>题数</th><th>准确率</th><th>说明</th></tr>
        <tr><td>设计集</td><td>24</td><td>100%</td><td>正常 10 / 版本 6 / 冲突 4 / 拒答 4，与知识条目同源</td></tr>
        <tr><td>压力集</td><td>8</td><td>100%</td><td>口语化、组合、边界、未约定细节；v1 仅 31.3%，修正后重测</td></tr>
        <tr><td>盲测集</td><td>6</td><td>83.3%</td><td>首跑 50%，修正后回归；仍有 1 题（银卡运费）答错</td></tr>
      </table>
    </details>
  </div>
  <div class="card">
    <h2>知识库（点击可展开原文）</h2>
    <div class="filter" id="filter"></div>
    <div class="kb-list" id="kblist"></div>
  </div>
</div>
<script>
__CORE__
const KB = __KB__;
const SAMPLES = ["退货几天内可以退", "2026年3月买的还能退吗", "金卡会员退货运费谁出", "物流晚了怎么赔付",
  "换货多久能发出新品", "怎么申请退货", "客户手机号是多少", "你们老板是谁"];
const $ = id => document.getElementById(id);
document.getElementById("kbn").textContent = KB.length;
const chips = $("chips");
SAMPLES.forEach(s => {
  const d = document.createElement("span");
  d.className = "chip"; d.textContent = s;
  d.onclick = () => { $("q").value = s; run(); };
  chips.appendChild(d);
});
function run() {
  const q = $("q").value.trim();
  if (!q) return;
  const r = answer(q, KB);
  const out = $("out");
  out.className = "ans" + (r.refused ? " refuse" : "");
  const head = r.refused
    ? '<span class="tag no">已拒答 · ' + r.type + '</span>'
    : '<span class="tag ok">已引用原文</span>';
  const verTag = '<span class="tag v">版本 ' + r.version + '</span>';
  const cite = (!r.refused && r.cites.length) ? '<span class="tag v">' + r.cites.join(" ； ") + '</span>' : '';
  out.innerHTML = head + verTag + cite + "\\n\\n" + r.answer;
}
$("go").onclick = run;
$("q").addEventListener("keydown", e => { if (e.key === "Enter") run(); });

let curFilter = "全部";
const filters = ["全部", "现行", "历史（已作废）", "长期有效"];
const fbox = $("filter");
filters.forEach(f => {
  const s = document.createElement("span");
  s.textContent = f; if (f === curFilter) s.className = "on";
  s.onclick = () => { curFilter = f; renderKB(); [...fbox.children].forEach(c => c.className = c.textContent === f ? "on" : ""); };
  fbox.appendChild(s);
});
function renderKB() {
  const list = $("kblist"); list.innerHTML = "";
  KB.filter(e => curFilter === "全部" || e.版本状态 === curFilter).forEach(e => {
    const d = document.createElement("div");
    d.className = "kb-item";
    d.innerHTML = "<b>" + e.条目ID + " " + e.主题 + "</b><br>" + e.结论 +
      "<br><span class='src'>《" + e.来源文档 + "》" + e.条款 + " · " + (e.生效止 ? e.生效起 + " 至 " + e.生效止 : e.生效起) + " · " + e.版本状态 + "</span>";
    list.appendChild(d);
  });
}
renderKB();
</script>
</body>
</html>
"""


def main():
    core = open(CORE, encoding="utf-8").read()
    core = core.replace('if (typeof module !== "undefined") module.exports = { answer: answer, parseVersion: parseVersion, refuseType: refuseType };', "")
    kb = open(KB, encoding="utf-8").read()
    html = HTML.replace("__CORE__", core).replace("__KB__", kb)
    open(OUT, "w", encoding="utf-8").write(html)
    print("written", OUT, round(len(html) / 1024, 1), "KB")


if __name__ == "__main__":
    main()
