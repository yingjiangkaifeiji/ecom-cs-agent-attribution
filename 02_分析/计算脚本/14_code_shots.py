# -*- coding: utf-8 -*-
"""14_code_shots.py 生成带姓名学号标识的代码截图（图7—图9）
作者：韩晓妍（202471007）
"""
import os
import html
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "02_分析", "中间结果", "charts")

SNIPS = [
    ("图7_代码_读取与清洗.png", "01_load_clean.py", [
        '# 韩晓妍 202471007  题目H  读取与清洗（DataFrame 均来自 01_load_clean.py）',
        'tk = pd.read_csv("01_数据/90_原始数据/tickets.csv", encoding="utf-8-sig")',
        'rv = pd.read_csv("01_数据/90_原始数据/reviews.csv", encoding="utf-8-sig")',
        'tk["create_date"] = pd.to_datetime(tk["create_date"])',
        '',
        '# 1) 同 ticket_id 且字段完全一致 -> 只留首条，差异行另存 conflict',
        'dup = tk[tk.duplicated("ticket_id", keep=False)]',
        'tk  = tk.drop_duplicates("ticket_id", keep="first")',
        '',
        '# 2) 不采信原 sla_breach，按政策定义重算：首响超时 / 解决超时两个口径',
        'tk["breach_first"]   = tk["first_response_h"] > tk["sla_hours"]',
        'tk["breach_resolve"] = tk["resolve_h"]        > tk["sla_hours"]',
        '',
        '# 3) 空文本不删，单列标记，归因时归"信息不足"，不进六类分母',
        'rv["text_status"] = rv["text"].isna().map({True: "empty", False: "text"})',
    ]),
    ("图8_代码_反讽与归因.png", "02_attribution.py", [
        '# 韩晓妍 202471007  题目H  反讽识别与六类归因（02_attribution.py）',
        'POS   = ["真是太好了", "真棒", "真贴心", "真及时", "真精美"]',
        'NEG   = ["裂", "坏", "碎", "划痕", "才收到", "才回", "等了"]',
        'RULES = [("包装破损", ["包装", "外箱"]),   ("产品质量", ["裂", "故障"]),',
        '         ("物流时效", ["等了", "发货"]),   ("客服响应", ["客服", "回复"]),',
        '         ("描述与规格", ["描述", "尺码"]), ("售后流程", ["换货", "退款"])]',
        '',
        'def is_irony(t):                    # 正话反说：字面正向词 + 同句负向结果',
        '    return any(p in t for p in POS) and any(n in t for n in NEG)',
        '',
        'def classify(t, star):',
        '    if not t.strip(): return "信息不足"        # 空文本单列，不进分母',
        '    body = t.split("，", 1)[1] if is_irony(t) and "，" in t else t',
        '    for cat, kws in RULES:            # 列表顺序即优先级',
        '        if any(k in body for k in kws): return cat',
    ]),
    ("图9_代码_助手拒答与版本.png", "助手核心.js", [
        '// 韩晓妍 202471007  题目H  助手：先判边界、再定版本、最后检索（助手核心.js）',
        'const PII_REGEX = [/1[3-9]\\d{9}/, /\\d{17}[\\dXx]/, /[\\w.-]+@[\\w.-]+\\.\\w+/];',
        'const REFUSE_PII = ["手机号", "身份证", "住址", "收货人", "客户信息", "发给我"];',
        'const REFUSE_FIN = ["营收", "利润", "毛利率", "未公开财务", "客单价"];',
        'const REFUSE_UNDEF = ["起算", "工作日还是", "运费险", "投诉", "赔几次"];',
        '',
        'function refuseType(q) {',
        '  if (PII_REGEX.some(r => r.test(q))) return "个人信息";',
        '  if (REFUSE_PII.some(k => q.includes(k))) return "个人信息";',
        '  if (REFUSE_FIN.some(k => q.includes(k))) return "未公开财务数据";',
        '  if (REFUSE_UNDEF.some(k => q.includes(k))) return "材料未约定";',
        '  return "";                                  // 不拒答，进入检索',
        '}',
        '',
        'function parseVersion(q) {',
        '  const m = q.match(/(20\\d{2})[-/年]?(\\d{1,2})/);',
        '  if (m) return VER_BY_MONTH(m[1], m[2]);     // 03→v1.0 05→v2.0 12→v2.1',
        '  return "v2.1";                              // 未给日期→现行并提示跨版本',
        '}',
    ]),
]

TPL = """<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin:0; background:#f4f5f7; font-family:"DejaVu Sans Mono","Consolas","Noto Sans CJK SC",monospace; }}
.win {{ width:1220px; margin:0 auto; background:#fff; box-shadow:0 2px 10px rgba(0,0,0,.10); }}
.bar {{ background:#2f5d8c; color:#fff; padding:14px 22px; font-size:20px; letter-spacing:.5px;
        font-family:"Noto Sans CJK SC",sans-serif; display:flex; justify-content:space-between; }}
.bar b {{ font-weight:700; }}
.file {{ color:#cfe1f2; font-size:18px; }}
pre {{ margin:0; padding:20px 24px 24px; font-size:17px; line-height:1.62; color:#1f2430; white-space:pre; }}
.c {{ color:#2e7d54; }}   /* 注释：绿色，含姓名学号 */
</style></head><body><div class="win">
<div class="bar"><b>韩晓妍 · 202471007 · 题目 H</b><span class="file">{file}</span></div>
<pre>{code}</pre></div></body></html>"""


def colorize(line):
    e = html.escape(line)
    if line.strip().startswith("#") or line.strip().startswith("//"):
        return '<span class="c">%s</span>' % e
    if "#" in line and not line.strip().startswith("#"):
        i = line.index("#")
        return html.escape(line[:i]) + '<span class="c">%s</span>' % html.escape(line[i:])
    if "//" in line and not line.strip().startswith("//"):
        i = line.index("//")
        return html.escape(line[:i]) + '<span class="c">%s</span>' % html.escape(line[i:])
    return e


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/local/bin/chromium", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1260, "height": 700}, device_scale_factor=2)
    for name, file, lines in SNIPS:
        body = "\n".join(colorize(l) if l else " " for l in lines)
        pg.set_content(TPL.format(file=file, code=body))
        pg.wait_for_timeout(300)
        el = pg.query_selector(".win")
        el.screenshot(path=os.path.join(OUT, name))
        print("saved", name, el.bounding_box())
    b.close()
