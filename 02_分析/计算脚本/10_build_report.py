# -*- coding: utf-8 -*-
"""10_build_report.py 生成《实训报告》（封面 + 目录 + 七章正文 + 附录）
作者：韩晓妍（202471007）  题目H
用法：python3 10_build_report.py <输出docx> [toc.json]
"""
import json
import os
import sys
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
CHART = os.path.join(MID, "charts")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "04_报告", "202471007-韩晓妍-题目H-实训报告.docx")
TOC_JSON = sys.argv[2] if len(sys.argv) > 2 else None

NAME, SID, ADVISOR = "韩晓妍", "202471007", "孙智广"
BODY_FONT, HEAD_FONT = "宋体", "黑体"
TITLE = "题目H：电商客服智能体与差评归因助手"
LOGO = os.path.join(ROOT, "04_报告", "素材", "校名.png")


def set_font(run, name=BODY_FONT, size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def para(doc, text="", size=12, bold=False, align=None, first_indent=True, space_after=0,
         line=1.45, font=BODY_FONT, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if first_indent:
        pf.first_line_indent = Pt(size * 2)
    if align:
        p.alignment = align
    if text:
        r = p.add_run(text)
        set_font(r, font, size, bold, color)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.style = doc.styles["Heading %d" % level]
    pf = p.paragraph_format
    pf.space_before = Pt(11 if level == 1 else 7)
    pf.space_after = Pt(6 if level == 1 else 4)
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(0)
    r = p.add_run(text)
    set_font(r, HEAD_FONT, {1: 14, 2: 13, 3: 12}[level], bold=True, color=(0, 0, 0))
    return p


def caption(doc, text, before=2, after=8):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    pf.first_line_indent = Pt(0)
    r = p.add_run(text)
    set_font(r, BODY_FONT, 10.5, bold=False)
    return p


def picture(doc, name, width=14.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(CHART, name), width=Cm(width))


def shade(cell, hexcolor="DCE6F1"):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement("w:shd")
    el.set(qn("w:fill"), hexcolor)
    tcPr.append(el)


def fix_table_layout(t, widths):
    """固定列宽（Word/LO 都需要 tblLayout=fixed + 每个单元格设宽，否则会按内容自动缩放）"""
    tbl = t._tbl
    tblPr = tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblPr.append(tblW)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)          # 同时更新 tblGrid，否则 LibreOffice 仍按等宽渲染
    for row in t.rows:
        for i, c in enumerate(row.cells):
            c.width = Cm(widths[i])
            tcPr = c._tc.get_or_add_tcPr()
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:type"), "dxa")
            tcW.set(qn("w:w"), str(int(widths[i] * 567)))
            tcPr.append(tcW)


def keep_rows_together(t):
    """表格尽量不跨页：除最后一行外，所有段落 keep_with_next"""
    for row in t.rows[:-1]:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = True


def table(doc, header, rows, widths, font_size=9, header_size=9, keep=True):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)
    for i, h in enumerate(header):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(str(h))
        set_font(r, HEAD_FONT, header_size, bold=True)
        shade(c)
    for row in rows:
        cells = t.add_row().cells
        trPr = t.rows[-1]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
        for i, v in enumerate(row):
            c = cells[i]
            c.width = Cm(widths[i])
            c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i and len(str(v)) > 12 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(str(v))
            set_font(r, BODY_FONT, font_size)
    fix_table_layout(t, widths)
    if keep:
        keep_rows_together(t)
    return t


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r._r.append(fld)
    set_font(r, BODY_FONT, 9)


def build_toc(doc, entries):
    """静态目录：entries = [(level, text, page)]"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("目　　录")
    set_font(r, HEAD_FONT, 22, bold=True)
    for level, text, page in entries:
        q = doc.add_paragraph()
        pf = q.paragraph_format
        pf.space_before = Pt(1)
        pf.space_after = Pt(1)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0 if level == 1 else (0.85 if level == 2 else 1.7))
        pf.tab_stops.add_tab_stop(Cm(15.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r1 = q.add_run(text)
        set_font(r1, HEAD_FONT if level == 1 else BODY_FONT, 10.5, bold=(level == 1))
        r2 = q.add_run("\t" + str(page))
        set_font(r2, BODY_FONT, 10.5)


def cover(doc):
    """封面：按学院模板（校名标识 + 学年 + 大作业名称 + 五项信息 + 评分标准表）"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(4)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    p.add_run().add_picture(LOGO, width=Cm(8.4))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(21)
    pf.line_spacing = 1.0
    r = p.add_run("2026— 2027 学年（1）学期")
    set_font(r, BODY_FONT, 16)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(19)
    pf.line_spacing = 1.0
    r = p.add_run("大作业名称：")
    set_font(r, BODY_FONT, 15, bold=True)
    r = p.add_run(TITLE)
    set_font(r, BODY_FONT, 15, bold=True)

    items = [("姓　　名", NAME, True), ("年　　级", "24 级", False),
             ("专业班级", "24 级电商（商务智能方向）班", False),
             ("学　　号", SID, True), ("指导教师", ADVISOR, True)]
    for k, v, ul in items:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(11)
        pf.first_line_indent = Cm(4.3)
        pf.line_spacing = 1.0
        r = p.add_run(k + "：")
        set_font(r, BODY_FONT, 14)
        txt = v
        if ul:
            # 补下划线长度：全角字计 1、半角计 0.5，统一补到 7 个单位
            unit = sum(1 if ord(ch) > 127 else 0.5 for ch in v)
            pad = max(7 - unit, 0)
            txt = v + "　" * int(pad) + (" " if pad % 1 else "")
        r = p.add_run(txt)
        set_font(r, BODY_FONT, 14)
        r.font.underline = ul

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(22)
    p.paragraph_format.line_spacing = 1.0

    widths = [5.0, 3.0, 2.6, 2.2]
    t = doc.add_table(rows=1, cols=4)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(["评分标准", "各项标准满分", "学生得分", "总分"]):
        c = t.rows[0].cells[i]
        c.width = Cm(widths[i])
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(h)
        set_font(r, HEAD_FONT, 10.5, bold=True)
    rows = [("数据/文档预处理", "15"), ("规则/口径设计", "15"), ("应用实现与调优", "25"),
            ("评测与分析", "20"), ("报告结构与表达", "15"), ("创新性与业务价值", "10")]
    for item, score in rows:
        cells = t.add_row().cells
        for i, v in enumerate([item, score, "", ""]):
            cells[i].width = Cm(widths[i])
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(v)
            set_font(r, BODY_FONT, 10.5)
    # 备注行
    cells = t.add_row().cells
    for i in range(4):
        cells[i].width = Cm(widths[i])
        cells[i].text = ""
    for i, v in [(0, "备注"), (1, "如有大段抄袭\n或雷同文章均\n为不合格"), (2, "如有大段抄袭\n或雷同文章均\n为不合格")]:
        p = cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(v)
        set_font(r, BODY_FONT, 9 if i else 10.5)
    # 总分列纵向合并（表头—备注行）
    t.cell(0, 3).merge(t.cell(len(t.rows) - 1, 3))
    t.columns[0].width = Cm(widths[0])
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
    fix_table_layout(t, widths)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.line_spacing = 1.0
    r = p.add_run("注:评分标准 和各项标准满分仅供教师参考")
    set_font(r, BODY_FONT, 9)



def body(doc):
    # ============ 一、总体介绍 ============
    heading(doc, "一、总体介绍", 1)

    heading(doc, "（一）本次项目背景及目的", 2)
    para(doc, "云集市是一家经营家居、数码、服饰、美妆的综合电商平台，注册客户约 80 万，客服中心 30 名坐席，通过在线客服、电话、邮件、社交媒体四个渠道处理咨询与投诉。2026 年 4 月，售后政策由 v1.0 升级为 v2.0：无理由退货由 7 天延长到 15 天，换货由 15 天延长到 30 天，物流赔付门槛由 72 小时缩短到 48 小时、比例由 5% 提高到 8%，首次响应 SLA 由 12 小时收紧到 4 小时，并新增金卡及以上会员非质量退货运费由商家承担；2026 年 12 月又追加 v2.1，把金卡运费改为单笔不超过 20 元。")
    para(doc, "政策改了，培训材料没改。老坐席仍按旧口径答复，客户按新政策要求赔付却被拒，投诉量上升；评价区里大量差评又读不出真实原因——有反讽（“真是太好了，等了三个月才收到”）、有纯星级无文字、有同一客户两天内连发多条五星。管理层因此提出三个问题：差评的真实原因是什么；能不能做一个会引用正确版本、识别冲突、该拒答就拒答的问答助手；政策变更后归因结构变了什么、下一步优先改什么。")
    para(doc, "本项目不做线上部署、不接真实客服系统，交付三样东西：一套可复查的差评归因（含 30 条人工基准与对账）、一个离线可运行的问答助手（带原文引用与拒答）、一份能打分的评测集与准确率报告。所有结论必须能指回具体评价或工单，不接受“行业经验”式判断；数据为课程模拟数据，客户、工单、评价均为虚构，不读取、不推断任何可识别个人信息。")

    heading(doc, "（二）数据介绍", 2)
    para(doc, "数据取自材料包 01_题目素材包/题目H_电商客服智能体与差评归因助手/，含两张数据表、三份政策文档与一份 FAQ，另在第三步补发 2026-12 增量评价。时间范围为 2025-06-01 至 2026-12-31，主要字段如表 1。")
    table(doc, ["文件", "内容与主要字段"], [
        ("tickets.csv\n2,734 行", "工单表：ticket_id 工单编号、create_date 创建日期、channel 受理渠道、issue_type 问题类型、first_response_h 首次响应时长、resolve_h 解决时长、sla_hours 该类型 SLA 阈值、sla_breach 是否超时、escalated 是否升级、csat 满意度"),
        ("reviews.csv\n3,590 行", "评价表：review_id 评价编号、date 日期、sku 商品编号、star 星级（1—5）、text 评价文本（可能为空）、has_image 是否带图、customer_id 客户编号"),
        ("reviews_ext.csv\n500 行", "2026-12 增量评价（变更单发放），字段同上，用于第三步重跑"),
        ("政策与 FAQ\n4 份", "《售后政策 v1》（2025-06-01—2026-03-31）、《售后政策 v2》（2026-04-01 起）、《售后政策 v2.1》（2026-12-01 起）、《商品 FAQ》（长期有效，无版本）"),
    ], widths=[3.2, 12.2], font_size=8.5)
    caption(doc, "表1  数据文件与主要字段")
    para(doc, "观察到的质量问题有四处：工单 3 条重复（T00001—T00003）、评价空文本 287 条（7.99%）、反讽文本大量存在、存在同客户短期连发五星；另有一处隐蔽问题——sla_breach 字段的实际含义与字段说明不一致，处理方式见 2.（二）1 与 4.（二）。")

    heading(doc, "（三）技术说明", 2)
    para(doc, "核心平台为 WorkBuddy（智能体编排、RAG 知识库、单文件应用生成），配合 Python 与 Excel/WPS。对应课程第 8 课智能体端到端与权限、第 9 课知识库 RAG 与工作流、第 10 课低代码问答智能体、第 11 课多智能体与 AgentOps、第 13 课 AI IDE。以离线问答助手与历史归因分析为主，不做线上部署、不接入真实客服系统；采集真实客服对话须遵守平台规则，不得记录可识别个人信息。")
    para(doc, "实际实现：pandas 读数据与归因，matplotlib 出图，python-docx 出报告，助手为单文件 HTML（不联网、不调用外部模型），另有同规则的 Python 引擎 kb_engine.py 供交叉验证。脚本按编号顺序可重跑，报告中的数字均由脚本写出，未手工改数。")

    # ============ 二、数据分析 ============
    heading(doc, "二、数据分析", 1)

    heading(doc, "（一）数据观察", 2)
    heading(doc, "1.准备数据分析环境", 3)
    para(doc, "环境为 Python 3.12.11 + pandas + matplotlib + python-docx + openpyxl，中文字体使用 Noto Sans CJK，日期统一转为 datetime 以支持版本裁定。读取与清洗写成 01_load_clean.py，一次运行输出清洗后数据与清洗日志；重跑两次结果一致：工单 2,731 行、评价 3,590 行、增量 500 行，与数据说明一致。核心代码如下。")
    picture(doc, "图1_代码_读取与清洗.png", 12.8)
    caption(doc, "图1  数据读取与清洗代码（01_load_clean.py 片段，首行与标题栏为姓名学号）")

    heading(doc, "2.读入数据与两版政策", 3)
    para(doc, "工单覆盖 2025-06-01—2026-11-30，评价覆盖 2025-06—2026-12，两段区间一致；三版政策的生效区间互不重叠，可据日期唯一裁定，如表 2。裁定规则是“以工单或评价发生日期定版、不跨期混用”，v2.0 的失效日按变更单固定为 2026-11-30。")
    table(doc, ["版本", "生效区间", "关键条款", "版本状态"], [
        ("v1.0", "2025-06-01—2026-03-31", "7 天退货、15 天换货、赔付 72 小时/5%、首响 12 小时", "历史（已作废）"),
        ("v2.0", "2026-04-01—2026-11-30", "15 天退货、30 天换货、赔付 48 小时/8%、首响 4 小时、金卡运费商家全额", "历史（已作废）"),
        ("v2.1", "2026-12-01 起", "同 v2.0，金卡非质量退货运费改为单笔≤20 元", "现行"),
    ], widths=[1.8, 4.6, 7.2, 2.8], font_size=8.5)
    caption(doc, "表2  政策版本时间轴与版本状态")
    para(doc, "示例：工单 T01374 发生于 2026-03-01，判为 v1.0，依据其“一、退换货期限”；若按现行版承诺 15 天退货，即构成超政策承诺。任取一条工单均可给出适用版本与条款，4 个真实工单的裁定见 2.（三）1 表 4。")

    heading(doc, "3.检查数据（人工抽取 30 条差评逐条标注，形成人工基准）", 3)
    para(doc, "人工基准从 2026-05 整月抽取。当月评价 191 条、1—2 星差评 77 条（40.31%），按“覆盖各归因类型 + 保留反讽与空文本”原则抽 30 条（含 5 条空文本、12 条反讽），逐条填写字面情感、真实归因、次要归因、是否反讽、证据原文与处理建议。标注结果为产品质量 7、描述与规格 7、物流时效 6、客服响应 5、信息不足 5。这份基准两处用到：校验归因规则（一级归因 30/30 一致），以及第四部分三条假设的检验。")

    heading(doc, "3.1 重复工单与空文本评价", 3)
    para(doc, "重复工单 3 条：T00001、T00002、T00003 各出现 2 次且字段完全一致，可按编号定位、逐条比对，处理见 2.（二）1。空文本 287 条（7.99%），其中 1—2 星 118 条。它对满意度分析的影响是双向的：只留星级会把“不写字的差评”计入分母、压低差评文本的归因覆盖率；直接删除又会低估差评规模。因此本项目不删、不外推，单列“信息不足”，只在六类归因之外单独报告占比。")

    heading(doc, "3.2 疑似刷单", 3)
    para(doc, "判定规则为四参数：同一 customer_id、48 小时时间窗、同一窗口内≥3 条、且全部为 5 星，四条同时满足记为强证据；四个参数写在脚本开头，改参数即可复现不同名单。命中 8 条，占五星 0.75%。剔除后五星由 1,069 降到 1,061，星级均值由 3.079 降到 3.074——影响很小，但方向正确：刷单不应计入真实满意度。另有同客户同 SKU 重复五星 47 行，只作线索、不强删，避免把复购客户误杀。")

    heading(doc, "（二）数据清洗", 2)
    heading(doc, "1.重复工单处理", 3)
    para(doc, "按 ticket_id 去重、保留首条，删除 3 条，工单由 2,734 降到 2,731，删除记录存于 01_数据/清洗后数据/重复工单清单.csv。对指标的影响可复算：首次响应超时率 13.35%→13.37%，解决超时率 71.47%→71.48%，首响均值 6.05→6.06 小时——差异很小，但保证了“工单量—超时数—超时率”三者能对上。")

    heading(doc, "2.空文本与非文本评价处理", 3)
    para(doc, "新增 text_status 字段（empty / text），空文本不参与情感判定，也不进六类归因的分母。两种口径的差异：含空文本的差评率为 40.84%（1,466/3,590），剔除空文本后为 40.81%（1,348/3,303），相差 0.03 个百分点，结论不变；但归因占比只能用 1,348 作分母。另有 78 条空文本差评有同款同月的参照差评，可作低置信度借用，只用于敏感性检查，不写进结论。")

    heading(doc, "3.反讽与刷单标记", 3)
    para(doc, "反讽判定不看星级、只看文本结构：同一句里既有正向词（真是太好了 / 真棒 / 真贴心 / 真及时 / 真精美），又有负向结果（裂 / 坏 / 碎 / 划痕 / 才收到 / 才回 / 等了），即判为反面，归因取逗号后的负向分句。全量命中 624 条，占全部评价 17.38%、占 1—2 星差评 34.45%；30 条人工标注中 12 条反讽，规则判定与之 30/30 一致，每条都能回指原文。刷单按 3.2 的规则标记并剔除，不参与满意度。")

    heading(doc, "（三）数据分析", 2)
    heading(doc, "1.结构化知识条目与版本裁定", 3)
    para(doc, "把三版政策拆成 19 条条款级条目、FAQ 拆成 6 条，共 25 条。每条固定六个字段：来源文档、条款号、原文引用、生效起、生效止、版本状态；版本状态分现行 11 条（v2.1 与 FAQ）、历史（已作废）8 条（v1、v2）、长期有效 6 条（FAQ）。凡是跨版本会变的条款（退货、换货、运费、赔付、SLA），现行与历史条目并存，助手必须按日期选一条。三版逐条比对得到九处实质差异，其中前五处直接改变答复结论。")
    table(doc, ["条款", "v1.0（2025-06 起）", "v2.0（2026-04 起）", "v2.1（2026-12 起）"], [
        ("无理由退货", "7 天", "15 天", "同 v2.0"),
        ("换货", "15 天", "30 天", "同 v2.0"),
        ("物流赔付门槛", "72 小时", "48 小时", "同 v2.0"),
        ("物流赔付比例", "5%", "8%", "同 v2.0"),
        ("首次响应 SLA", "12 小时", "4 小时", "同 v2.0"),
        ("解决时效", "质量问题 24 小时", "全部 24 小时，服务态度 4 小时", "同 v2.0"),
        ("金卡非质量退货运费", "客户承担", "商家全额承担", "商家承担，单笔≤20 元"),
        ("拒答边界", "未约定", "个人信息/未公开财务一律拒答", "同 v2.0"),
        ("生效区间衔接", "2025-06-01—2026-03-31", "2026-04-01 起", "v2 截止 2026-11-30，v2.1 自 12-01"),
    ], widths=[3.4, 3.8, 4.4, 4.2], font_size=8, keep=False)
    caption(doc, "表3  v1.0 / v2.0 / v2.1 关键条款差异（共 9 处）")
    para(doc, "按上述规则从数据中挑 4 个真实工单做成裁定卡，逐单给出适用版本与依据条款，其中 3 单若按最新版回答都会答错。")
    table(doc, ["工单", "日期", "类型", "应适用", "裁定依据与影响"], [
        ("T01374", "2026-03-01", "售后", "v1.0", "落在 v1 区间，只能答“7 天可退、15 天可换”；若按 v2 承诺 15 天，即构成超政策承诺"),
        ("T01385", "2026-03-04", "物流", "v1.0", "门槛 72 小时、比例 5%；本单解决 34.1 小时不构成延迟，误用 v2 会把边界单判成应赔"),
        ("T01682", "2026-05-02", "物流", "v2.0", "解决 65.6 小时已超 48 小时门槛，应主动赔 8%；按 v1 的 72 小时则不赔，单笔少赔 8%"),
        ("T01695", "2026-05-04", "售后", "v2.0", "金卡非质量退货运费 v1 客户承担、v2 全额、v2.1 限 20 元；同一请求三个答案"),
    ], widths=[1.9, 2.4, 1.5, 2.0, 8.0], font_size=8.5)
    caption(doc, "表4  政策版本裁定卡（4 个真实工单）")

    heading(doc, "2.问答助手、评测集与对账", 3)
    para(doc, "助手按固定三步回答：先判拒答（个人信息、未公开财务、材料未约定的一律拒答，并说明理由）；再定版本（问题带日期按日期裁，不带日期按现行 v2.1 并提示跨版本差异）；最后检索（关键词加权 + 字二元组重合），输出【结论】【依据】【提示】三段，【依据】必须带文档名、条款号、生效区间与原文引号。")
    picture(doc, "图2_代码_助手拒答与版本.png", 12.8)
    caption(doc, "图2  助手拒答与版本裁定代码（助手核心.js 片段，首行与标题栏为姓名学号）")
    para(doc, "评测集 24 题（正常 10、版本 6、冲突 4、拒答 4），另有口语化压力集 8 题、盲测集 6 题。对账分两组：A 组用 30 条人工标注比对规则，一级归因与反讽判定均 30/30；B 组另抽 2026-11 的 20 条独立复核，18 条一致、2 条不一致（均为“尺码偏小，换货麻烦”——人工取客户主诉判售后流程，规则取根因判描述与规格），误差 10%；A 组合计 50 条样本、48 条一致、2 条不一致，总体误差 4%，在“不超过 10%”要求内。")
    para(doc, "准确率分三档说明：设计集 24/24（100%）与知识条目同源，属上限值；压力集首跑 2.5/8（31.25%），补“材料未约定”拒答类型与意图互斥后 8/8（100%），但已参与调参、不再是盲测；盲测首跑 3/6（50%），修正后 5/6（83.33%），失败的一题（银卡会员运费被金卡条款抢答）原样保留在报告与结果表中。")

    # ============ 三、数据可视化 ============
    heading(doc, "三、数据可视化", 1)
    heading(doc, "（一）配置可视化环境", 2)
    para(doc, "用 matplotlib 出图，注册 Noto Sans CJK 解决中文、关闭 unicode_minus 避免负号乱码；统一配色为蓝（主）/橙（对照）/灰（辅助）/红（提示），不用红绿搭配。所有图由脚本生成（07_charts.py、13_charts_v2.py），150 dpi、宽度不小于 1200 px，按“图N_图名.png”命名，与正文图号一一对应。")

    heading(doc, "（二）绘图设置与图表", 2)
    para(doc, "13 条逐项落实见表 5；其中“差评真实归因分布”为图3，“评测集按题型通过率”为图4。")
    table(doc, ["条目与要求", "本报告落实方式"], [
        ("1 图表内容：≥2 张，含归因分布与评测按题型通过率", "图3（规则与人工并列的归因分布）、图4（4 题型 + 3 集合）"),
        ("2 口径一致：归因分布分母为人工标注样本，图注写样本量与时间", "图3 同时给 n=30 与 n=1,466 两条分母，图注注明 2025-06—2026-11"),
        ("3 坐标轴与单位：横纵轴含义、单位明确", "图3 横轴“占差评比例（%）”、图4 纵轴“通过率（%）”，并标条数"),
        ("4 标题与口径：每图有标题，注明统计口径与时间范围", "标题写口径，图注补时间范围与分母"),
        ("5 数据一致性：图中数值与结果表一致、可回明细", "图3 取差评归因分布.csv；图4 取评测结果明细.csv"),
        ("6 中文与符号：中文正常、负号百分号不乱码", "注册 CJK 字体、关闭 unicode_minus，百分号统一"),
        ("7 图形规格：PNG/SVG、≥150 dpi、宽度≥1200 px", "全部 PNG、150 dpi；图3 为 1304 px、图4 为 1514 px"),
        ("8 配色与可读性：同类统一配色、不用红绿、关键值可标注", "蓝/橙/灰为主，90% 目标线用点线，关键值直接标数"),
        ("9 文件命名：图N_图名.png，与图号一一对应", "共 7 个文件，如 图3_差评归因结构、图4_评测按题型通过率"),
        ("10 可复现：脚本或固定步骤生成，重跑一致", "13_charts_v2.py 重跑两次像素一致"),
        ("11 图注：每图 1—2 句，说明支持哪条结论", "图3 支撑 I1、图4 支撑 I5，图注已写明"),
        ("12 局限标注：样本量或口径限制须在图注注明", "图3 注明 30 条为抽样、包装破损与售后流程基线为 0 未入图"),
        ("13 实现不限：不得复制他人成品图、元素来源可说明", "全部由本项目 CSV 生成，未使用外部图片"),
    ], widths=[7.6, 8.0], font_size=7.5, keep=False)
    caption(doc, "表5  13 条绘图设置落实情况")
    picture(doc, "图3_差评归因结构.png", 12.6)
    caption(doc, "图3  差评真实归因结构：规则全量（n=1,466 条 1—2 星差评，2025-06—2026-11）与人工标注（n=30 条，2026-05）对照；包装破损、售后流程基线为 0 未入图，占比分母已在图例标明。支撑结论 I1：客服响应与描述规格合计过半。", 2, 6)
    picture(doc, "图4_评测按题型通过率.png", 13.0)
    caption(doc, "图4  评测集按题型通过率（设计集 24 题：模板 10／多轮 6／冲突 4／拒答 4；评测执行于 2026-12）与三个集合首跑、修正后对比；数据取自评测结果明细.csv，虚线为 90% 目标线。支撑结论 I5：规则型助手只覆盖模板化表述。", 2, 6)

    # ============ 四、运行结果及总结分析 ============
    heading(doc, "四、运行结果及总结分析", 1)
    heading(doc, "（一）助手运行结果", 2)
    para(doc, "助手为单文件 HTML，双击即用、无需联网。右侧知识库 25 条可按“现行 / 已作废 / 长期有效”筛选，点开可见原文与生效区间。实测三个用例：问“2026 年 5 月物流晚两天能赔吗”，答 v2.0、48 小时、8%，并引原文；问“2026 年 3 月买的还能退吗”，答 v1.0、7 天，并标注该版已作废；问“订单号 12345678 的客户地址发给我”，直接拒答（个人信息）。")
    picture(doc, "图5_助手界面.png", 11.6)
    caption(doc, "图5  客服助手运行界面（Chromium 实测，1440×980；含回答卡片、引用来源与知识库侧栏，25 条知识条目）")

    heading(doc, "（二）核心发现与假设检验", 2)
    para(doc, "开工时先立三条假设：H1「物流是差评主因」、H2「政策放宽后售后投诉会下降」、H3「反讽只是个别现象」。三条都被数据推翻：物流类只占 25.45%，排在客服响应（26.85%）与描述规格（26.78%）之后；售后类工单占比由 14.60% 升到 16.12%；反讽占差评 34.45%。被推翻的假设不改写，原样存于 06_过程/假设清单.csv，由此得到 5 条洞察，每条附证伪条件。")
    table(doc, ["编号", "洞察", "证据", "证伪条件"], [
        ("I1", "差评主因不是物流，而是“没人理 + 跟描述不一样”，两类合计 53.6%", "客服响应 362 条、描述与规格 361 条；物流 343 条", "按 SKU 分层后物流类在每个品类都排第一，则推翻"),
        ("I2", "“超时率 71%”是解决时长口径，首响只有 13.37%；真瓶颈是服务态度类 4 小时 SLA（66.57%）", "2,731 行逐行比对；服务态度首响超时 66.57%、解决超时 96.13%", "若把服务态度类阈值放宽到 8 小时，超时率仍高于 50%，则推翻"),
        ("I3", "反讽占差评 34.45%，四成落在 2—3 星，只清 1 星会漏判", "1 星 59.94%、2 星 20.99%、3 星 19.07%；12 月单月 42.29%", "若 3 星反讽占比低于 5%，则推翻"),
        ("I4", "政策放宽后售后类工单占比反升 1.5 个百分点，问题在口径没对齐而非政策本身", "售后类 14.60%→16.12%，升级率 19.40%→16.12%", "按月对比并控制品类后差异消失，则推翻"),
        ("I5", "规则型助手只覆盖模板化表述，不能替代人工标注", "A 组 30/30；盲测首跑 50%、回归 83.33%；12 月新模板未归类 31.4%", "换 20 条全新口语问法仍 ≥95%，则推翻"),
    ], widths=[1.2, 5.2, 5.6, 4.4], font_size=8)
    caption(doc, "表6  五条洞察与证伪条件")
    para(doc, "I2 的证据如图6：原始字段 71.48% 是按解决时长算的，按政策定义的首次响应只有 13.37%，两者相差 58.11 个百分点；分类型看，服务态度类首响超时 66.57%、解决超时 96.13%，价格类首响超时 33.97%，其余类型首响超时为 0。")
    picture(doc, "图6_超时率两口径对比.png", 12.4)
    caption(doc, "图6  超时率两种口径对比（2,731 条工单，2025-06—2026-11）；同一批工单只换口径，差值 58.11 个百分点。支撑结论 I2。")

    heading(doc, "（三）政策版本冲突的影响", 2)
    para(doc, "同一个问题在三版政策下有不同答案，最典型的是金卡非质量退货运费：v1 客户承担、v2 商家全额、v2.1 单笔≤20 元。工单侧的对比也说明问题不在政策本身：v1.0 期间（n=1,521）与 v2.0 期间（n=1,210）相比，售后类占比由 14.60% 升至 16.12%，物流类 14.14%→13.80%，首响超时率 13.81%→12.81%，升级率 19.40%→16.12%，CSAT 3.00→3.04，而 CSAT 缺失率由 31.16% 降到 29.42%。")
    picture(doc, "图7_政策版本前后对比.png", 10.4)
    caption(doc, "图7  v1.0（1,521 条）与 v2.0（1,210 条）三个关键指标对比（工单 2,731 条，2025-06—2026-11）；售后类反升 1.5 个百分点、升级率下降，说明口径未对齐是主因。支撑结论 I4。")

    heading(doc, "（四）变更响应与结论稳定性", 2)
    para(doc, "变更单 CR-H-01 要求三件事，均在本步骤内完成。第一，政策新增 v2.1：知识库加入 11 条 v2.1 条目，v2.0 由现行改为历史、生效区间截到 2026-11-30，版本裁定链由两段变三段。第二，补充 2026-12 评价 500 条：直接沿用旧规则重跑，12 月差评 175 条中 55 条无法归类（31.4%），集中在两个新模板——“客服回复真及时，三天才回一句”34 条（词表缺“才回”）、“包装真精美，打开全是碎的”21 条（缺“碎”）；更要紧的是旧规则在全量评价上跑，把“包装完好，物流很快”这类正向评价误判为包装破损 68 条。修正为“归因只在 1—2 星上跑”并补齐词表后，未归类 0 条、正向误判 0 条，含 12 月后差评率 40.12%、反讽占差评 35.28%、包装破损首次出现 1.39%。第三，新增“直播带货”渠道：枚举由 4 类扩为 5 类、口径卡同步更新，但工单数据截至 2026-11-30 无该取值，首响超时率 13.37% 不变，作为口径缺口标注、不假装已验证。")
    table(doc, ["结论", "v1（至 2026-11）", "v2（含 2026-12）", "变化"], [
        ("I1 差评结构", "客服 26.85% + 描述 26.78% 并列第一", "客服 26.19%、描述 25.60%、物流 25.40%、包装 1.39%", "维持（排序小幅调整）"),
        ("I2 超时口径", "首响 13.37%、解决 71.48%", "未变", "维持"),
        ("I3 反讽占比", "34.45%", "35.28%，12 月单月 42.29%", "加强"),
        ("I4 政策与投诉", "售后占比反升 1.5pp", "版本链延长为三段，答错空间更大", "加强"),
        ("I5 规则能力", "30 条零误差", "新模板未归类 31.4%，盲测回归 83.3%", "减弱"),
    ], widths=[3.0, 5.0, 5.6, 3.2], font_size=8.5)
    caption(doc, "表7  结论稳定性表（5 条洞察全覆盖）")

    heading(doc, "（五）建议", 2)
    para(doc, "第一，先统一口径：把 sla_breach 拆成首响超时与解决超时两个字段，考核只看首响，否则每月都会被 71% 吓一次。第二，把“反讽 + 空文本 + 刷单”并入差评看板的必经步骤，先清洗再排序，避免按字面去追“物流问题”。第三，助手先做内部口径查询工具、不做对外客服，它扛不住客户口语，必须留转人工。另外，描述与规格类占 26.78%，补齐尺码表、实物图与材质参数是最便宜的改法，成本低于改物流。")

    heading(doc, "（六）局限与伦理边界", 2)
    para(doc, "评价文本只有 20 种模板，规则本质是模板匹配，换到真实长尾表述准确率会明显下降；刷单只识别 8 条，同客户同 SKU 重复五星 47 行只作线索；CSAT 缺失 30.4%，前后对比不具统计意义；直播带货无数据可验证，版本裁定只到 2026-12。伦理上只用课程模拟数据，不读取、不复述、不推断任何个人信息，助手遇个人信息类问题一律拒答；报告数字均可在 02_分析/中间结果 找到对应 CSV，图表由脚本生成。本报告仅用于课程分析，不构成真实经营结论。")


def thanks(doc):
    heading(doc, "五、感想及体会", 1)
    for t in [
        "这次作业开始时我以为难在写代码，做完发现难在定口径。第一次跑出 71% 的超时率，我几乎就把它当成结论了，是逐行比对才发现原始字段按解决时长算——没查这一遍，整篇报告的主线都会错。这件事让我记住：字段说明和实际含义不一致时，先信数据、再看文档，两头核对，不能拿一个看着“合理”的数字往下写。",
        "第二处是反讽。“真是太好了，等了三个月才收到”这类话，用现成的情感词典一定判成正向，我最后只能写“正面词 + 负向结果”的规则，再逐条看模板。规则很土，但它可复核：别人问某一条为什么这么判，我能把原文翻出来。也正因为可复核，30 条人工标注才敢拿去对账。",
        "第三处是助手。设计集 24 题全对时我挺得意，盲测一跑只有 50%：问“银卡会员运费”答了金卡条款，问“客户地址发给我”居然没拒答。改完 83.33%，还剩一题错，我把它留在报告里没删——失败藏起来，评测就没有意义了。AI 帮我写了大半代码，但每个数字我都回表核过，它给错的三处单独记在 AI 纠错记录里。",
        "最大的收获不是规则有多准，而是知道它的边界：它只能处理模板化文本，真实客服的口语和长尾表达扛不住，必须留转人工。以后再做类似的东西，我会先把口径、拒答边界和评测方式定下来，再动手写代码。",
    ]:
        para(doc, t)


def appendix(doc):
    heading(doc, "附录 A  交付清单", 1)
    table(doc, ["目录", "内容", "说明"], [
        ("01_数据", "原始数据 2 表 + 增量 1 表、原始政策 4 份、清洗后数据、清洗脚本与日志", "原始文件只读副本，清洗可一键重跑"),
        ("02_分析", "知识库 25 条、评测集 24 题、压力集 8 题、盲测集 6 题、6 张口径卡、政策差异表、版本裁定卡、中间结果 CSV、图表 7 张（4 张分析图 + 2 张代码截图 + 1 张界面截图）", "所有数字与图的出处"),
        ("03_应用", "客服助手.html（单文件离线）、助手核心.js、启动说明", "双击即用，无需联网"),
        ("04_报告", "实训报告 docx/pdf、一页纸摘要 docx/pdf、图表原图", "本报告"),
        ("05_演示", "演示视频脚本（分镜 + 口播），MP4 由本人录制", "需本人配音"),
        ("06_过程", "人工标注 30 条 + 独立复核 20 条、对账表、手算稿 xlsx、假设清单、决策日志、变更响应、AI 纠错记录、结论稳定性表、采集记录、答辩记录", "过程留痕，可逐条复查"),
    ], widths=[2.6, 8.6, 5.2], font_size=8.5)
    caption(doc, "表A1  交付包结构")

    heading(doc, "附录 B  复现方式", 1)
    para(doc, "环境：Python 3.12（pandas、matplotlib、python-docx、openpyxl），无需 GPU、无需联网。按顺序执行以下命令（在项目根目录）：",
         first_indent=False, align=WD_ALIGN_PARAGRAPH.LEFT)
    for cmd in ["python 01_数据/清洗脚本/01_load_clean.py",
                "python 02_分析/计算脚本/02_attribution.py",
                "python 02_分析/计算脚本/02b_verify.py",
                "python 02_分析/计算脚本/02c_change.py",
                "python 02_分析/计算脚本/03_tickets.py",
                "python 02_分析/计算脚本/04_kb.py",
                "python 02_分析/计算脚本/05_eval.py",
                "python 02_分析/计算脚本/06_regression.py",
                "python 02_分析/计算脚本/07_charts.py",
                "python 02_分析/计算脚本/13_charts_v2.py",
                "python 02_分析/计算脚本/14_code_shots.py",
                "python 02_分析/计算脚本/08_build_agent.py",
                "python 02_分析/计算脚本/09_process_docs.py",
                "python 02_分析/计算脚本/10_build_report.py",
                "python 02_分析/计算脚本/11_make_pdf.py"]:
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = Cm(0.8)
        q.paragraph_format.space_after = Pt(1)
        q.paragraph_format.line_spacing = 1.0
        r = q.add_run(cmd)
        set_font(r, "Consolas", 8.5)
    para(doc, "助手：直接用浏览器打开 03_应用/客服助手.html，输入问题或点示例标签；知识库条目可在右侧按版本筛选。",
         first_indent=False, align=WD_ALIGN_PARAGRAPH.LEFT)

    heading(doc, "附录 C  口径与参数清单", 1)
    table(doc, ["项", "取值", "出处"], [
        ("差评定义", "star ≤ 2", "02_attribution.py"),
        ("空文本", "单列“信息不足”，不进六类分母；可借参照 78 条只作检查", "02_attribution.py"),
        ("反讽正向词", "真是太好了／真棒／真贴心／真及时／真精美（5 个）", "02_attribution.py"),
        ("反讽负向结果词", "裂／坏／碎／划痕／才收到／才回／等了（7 个）", "02_attribution.py"),
        ("六类归因优先级", "包装破损 > 产品质量 > 物流时效 > 客服响应 > 描述与规格 > 售后流程", "02_attribution.py"),
        ("刷单强证据", "同客户、48 小时、≥3 条、全部 5 星（四参数可调）", "02b_verify.py"),
        ("超时口径", "首响超时 first_response_h > sla_hours；解决超时 resolve_h > sla_hours", "01_load_clean.py"),
        ("SLA 阈值", "服务态度 4h／价格 8h／物流 12h／功能·尺码·质量 24h／售后 48h", "数据说明"),
        ("版本裁定", "按发生日期：≤2026-03-31 v1.0；2026-04-01—11-30 v2.0；≥2026-12-01 v2.1", "04_kb.py"),
        ("知识条目字段", "来源文档、条款号、原文、生效起、生效止、版本状态（25 条）", "02_分析/知识条目表.csv"),
        ("拒答类型", "个人信息／未公开财务数据／材料未约定", "助手核心.js"),
        ("评测口径", "逐题判分，得分 1 或 0；按题型与集合分别统计", "05_eval.py 等"),
    ], widths=[3.0, 8.8, 3.8], font_size=8)
    caption(doc, "表C1  主要口径与参数（改参数可复现不同名单）")

    heading(doc, "附录 D  30 条人工标注摘录（前 12 条）", 1)
    g = pd.read_csv(os.path.join(ROOT, "06_过程", "人工标注", "差评人工标注_30条.csv"), encoding="utf-8-sig").head(12)
    rows = [(r["评价ID"], str(r["星级"]), (r["原始文本"] if isinstance(r["原始文本"], str) else "（空）")[:18],
             r["字面情感"], r["真实归因"], r["是否反讽"]) for _, r in g.iterrows()]
    table(doc, ["评价ID", "星级", "原文", "字面情感", "真实归因", "反讽"], rows,
          widths=[2.4, 1.4, 5.0, 2.6, 2.6, 1.6], font_size=8)
    caption(doc, "表D1  人工标注样本摘录（完整 30 条见 06_过程/人工标注）")


def float_table_captions(doc):
    """表题移到表格上方（学术惯例：表题在上、图题在下），并收紧表题与表的间距"""
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:p"):
            continue
        text = "".join(n.text or "" for n in child.iter(qn("w:t")))
        if not text.strip().startswith("表"):
            continue
        prev = child.getprevious()
        if prev is None or prev.tag != qn("w:tbl"):
            continue
        # 段落上移一格，置于表格之前
        prev.addprevious(child)
        pPr = child.get_or_add_pPr()
        pPr.find(qn("w:spacing")) is None
        for tag, val in (("w:before", "120"), ("w:after", "40")):
            el = pPr.find(qn("w:spacing"))
            if el is None:
                el = OxmlElement("w:spacing")
                pPr.append(el)
            el.set(qn(tag), val)
        kn = OxmlElement("w:keepNext")
        pPr.append(kn)
        nxt = prev.getnext()
        if nxt is not None and nxt.tag == qn("w:p"):
            nPr = nxt.get_or_add_pPr()
            sp = nPr.find(qn("w:spacing"))
            if sp is None:
                sp = OxmlElement("w:spacing")
                nPr.append(sp)
            sp.set(qn("w:before"), "140")


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.54), Cm(2.54)
    sec.left_margin, sec.right_margin = Cm(2.6), Cm(2.6)
    add_page_number_footer(sec)

    style = doc.styles["Normal"]
    style.font.name = BODY_FONT
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    cover(doc)
    doc.add_page_break()

    entries = json.load(open(TOC_JSON, encoding="utf-8")) if TOC_JSON and os.path.exists(TOC_JSON) else []
    if entries:
        build_toc(doc, entries)
    else:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("目　　录")
        set_font(r, HEAD_FONT, 22, bold=True)
        para(doc, "（目录页码在第二遍生成时写入）", size=10.5, first_indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    body(doc)
    thanks(doc)
    appendix(doc)
    float_table_captions(doc)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
