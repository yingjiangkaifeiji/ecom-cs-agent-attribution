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
TITLE = "题目 H  电商客服智能体与差评归因助手"


def set_font(run, name=BODY_FONT, size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def para(doc, text="", size=12, bold=False, align=None, first_indent=True, space_after=0,
         line=1.5, font=BODY_FONT, color=None):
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
    pf.space_before = Pt(12 if level == 1 else 8)
    pf.space_after = Pt(6 if level == 1 else 4)
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(0)
    r = p.add_run(text)
    set_font(r, HEAD_FONT, {1: 16, 2: 14, 3: 12}[level], bold=True, color=(0, 0, 0))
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
        pf.left_indent = Cm(0 if level == 1 else 0.85)
        pf.tab_stops.add_tab_stop(Cm(15.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r1 = q.add_run(text)
        set_font(r1, HEAD_FONT if level == 1 else BODY_FONT, 10.5, bold=(level == 1))
        r2 = q.add_run("\t" + str(page))
        set_font(r2, BODY_FONT, 10.5)


def cover(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    r = p.add_run("大连财经学院")
    set_font(r, HEAD_FONT, 34, bold=True, color=(0xC0, 0x00, 0x00))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    r = p.add_run("DALIAN  UNIVERSITY  OF  FINANCE  AND  ECONOMICS")
    set_font(r, "Times New Roman", 8.5, color=(0xC0, 0x00, 0x00))

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(26)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026— 2027 学年（1）学期")
    set_font(r, HEAD_FONT, 16)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(26)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("大作业名称：")
    set_font(r, HEAD_FONT, 14)
    r = p.add_run(TITLE)
    set_font(r, HEAD_FONT, 14, bold=True)

    items = [("姓　　名", NAME), ("年　　级", "24 级"), ("专业班级", "24 级电商（商务智能方向）班"),
             ("学　　号", SID), ("指导教师", ADVISOR)]
    for k, v in items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.left_indent = Cm(4.2)
        r = p.add_run(k + "：")
        set_font(r, HEAD_FONT, 13)
        r = p.add_run(v)
        set_font(r, HEAD_FONT, 13)
        r.font.underline = True

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(30)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("评 分 标 准")
    set_font(r, HEAD_FONT, 11, bold=True)

    rows = [
        ("过程", "人工基准", "15", ""),
        ("过程", "口径决策与版本裁定", "15", ""),
        ("过程", "AI 纠错与变更响应", "25", ""),
        ("成果", "问答助手可运行、可引用、会拒答", "20", ""),
        ("成果", "分析深度与洞察证伪", "15", ""),
        ("成果", "报告与表达", "10", ""),
    ]
    t = doc.add_table(rows=1, cols=4)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(["类别", "评分项目", "分值", "得分"]):
        c = t.rows[0].cells[i]
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        set_font(r, HEAD_FONT, 9.5, bold=True)
        shade(c, "F2F2F2")
    for cat, item, score, _ in rows:
        cells = t.add_row().cells
        for i, v in enumerate([cat, item, score, ""]):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(v)
            set_font(r, BODY_FONT, 9.5)
    t.columns[0].width = Cm(2.2)
    t.columns[1].width = Cm(8.2)
    t.columns[2].width = Cm(2.2)
    t.columns[3].width = Cm(2.2)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(3.2)
    r = p.add_run("总分：__________　　　备注：如有大段抄袭或雷同文章均为不合格")
    set_font(r, BODY_FONT, 9.5)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    r = p.add_run("注:评分标准和各项标准满分仅供教师参考")
    set_font(r, BODY_FONT, 8.5)


def body(doc):
    heading(doc, "一、背景与目标", 1)
    heading(doc, "（一）企业与问题", 2)
    para(doc, "云集市是一家经营家居、数码、服饰、美妆的综合电商平台，注册客户约 80 万，客服中心 30 名坐席，通过在线客服、电话、邮件、社交媒体四个渠道处理咨询与投诉。2026 年 4 月，售后政策由 v1.0 升级为 v2.0：无理由退货由 7 天延长到 15 天，换货由 15 天延长到 30 天，物流赔付门槛由 72 小时缩短到 48 小时、比例由 5% 提高到 8%，首次响应 SLA 由 12 小时收紧到 4 小时，并新增金卡及以上会员非质量退货运费由商家承担。2026 年 12 月又追加 v2.1，把金卡运费改为单笔不超过 20 元。")
    para(doc, "政策改了，培训材料没改。老坐席仍按旧口径答复，客户按新政策要求赔付却被拒，投诉量上升；与此同时，评价区里大量差评读不出真实原因——有反讽（“真是太好了，等了三个月才收到”）、有纯星级无文字、有同一客户两天内连发多条五星。管理层因此提出三个问题：差评的真实原因分布是什么；能不能做一个会引用正确政策版本、识别冲突、该拒答就拒答的问答助手；政策变更后投诉的归因结构发生了什么变化，下一步优先改什么。")

    heading(doc, "（二）本次项目目标与交付边界", 2)
    para(doc, "本项目不做线上部署、不接真实客服系统，交付三样东西：一套可复查的差评归因（含人工基准与对账）、一个离线可运行的问答助手（带原文引用与拒答）、一份能打分的评测集与准确率报告。所有结论必须能指回具体评价或工单，不接受“行业经验”式判断。")
    para(doc, "数据为课程提供的模拟数据，时间范围 2025-06-01 至 2026-12-31，客户、工单、评价均为虚构；项目不读取、不推断任何可识别的个人信息。")

    heading(doc, "二、数据与方法", 1)
    heading(doc, "（一）数据概况", 2)
    para(doc, "原始数据两张表：工单表 tickets.csv 2,734 行、评价表 reviews.csv 3,590 行；第三步增量 reviews_ext.csv 500 行（2026-12）；政策文档 3 版（v1.0、v2.0、v2.1）与商品 FAQ 1 份。工单覆盖 7 类问题、4 个渠道，SLA 阈值按类型给定（服务态度 4 小时、价格 8 小时、物流 12 小时、功能/尺码/质量 24 小时、售后 48 小时）。")
    table(doc, ["数据表", "原始行数", "清洗后", "主要问题"], [
        ("tickets.csv", "2,734", "2,731", "3 个 ticket_id 重复（字段完全一致），sla_breach 字段口径与说明不符"),
        ("reviews.csv", "3,590", "3,590", "空文本 287 条（7.99%）、反讽 624 条、刷单 8 条"),
        ("reviews_ext.csv", "500", "500", "新模板 2 类未被规则覆盖，正向评价存在误判"),
    ], widths=[3.4, 2.4, 2.0, 7.4])
    caption(doc, "表1  数据文件与主要质量问题")

    heading(doc, "（二）质量问题的处置", 2)
    para(doc, "重复工单 3 条（T00001、T00002、T00003）字段完全一致，直接去重，工单量由 2,734 降到 2,731；若不去重，投诉量会被高估 0.11%。空文本 287 条不删、不外推，单列为“信息不足”，仅在归因占比之外单独报告；其中 118 条差评有同款同月的参照差评，可做低置信度借用，报告里不把借用值写进结论。")
    para(doc, "反讽用“正面词 + 负向结果分句”的规则识别：命中“真是太好了 / 真棒 / 真贴心 / 真及时 / 真精美”且同句含“裂 / 坏 / 碎 / 才收到 / 才回 / 等了 / 划痕”等结果词，即判为反面，归因取逗号后的负向分句。全量命中 624 条，占全部评价 17.38%，占 1—2 星差评 34.45%。刷单用强证据判定（同客户 48 小时内 ≥3 条五星），命中 8 条，占五星 0.75%，剔除后星级均值由 3.079 降到 3.074——影响很小，但方向正确。")
    para(doc, "最要紧的一处是超时字段。原始 sla_breach 的超时率高达 71.48%，与“客服普遍超时”的直觉一致，很容易被直接写进报告。逐行复核后发现：该字段实际是按“解决时长 resolve_h > sla_hours”计算的，2,731 行 100% 吻合；而字段说明写的是首次响应。按政策定义的首次响应重算，超时率只有 13.37%。两个口径相差 58.11 个百分点，这件事本身就是一条洞察。")

    heading(doc, "（三）方法", 2)
    para(doc, "分析分四条线：① 评价线——反讽识别、空文本处置、刷单剔除、六类归因规则、人工标注与对账；② 工单线——超时双口径、渠道与问题类型、政策版本裁定的四个真实工单；③ 知识线——把三版政策与 FAQ 拆成 25 条带生效区间与版本状态的结构化条目，构建检索 + 拒答的问答助手；④ 评测线——24 题设计集、8 题压力集、6 题盲测集，按题型统计准确率。")
    para(doc, "工具为 Python 3.12（pandas、matplotlib、python-docx、openpyxl）与单文件 HTML；助手不联网、不调用外部模型，检索与拒答规则完全本地可复现。")

    heading(doc, "三、政策版本裁定与差评归因", 1)
    heading(doc, "（一）三版政策的九处差异", 2)
    para(doc, "把 v1.0、v2.0、v2.1 逐条比对，得到九处实质差异，其中五处会直接改变答复结论：退货期限、换货期限、赔付门槛、赔付比例、金卡运费。前四项是“数值变化”，第五项是“规则新增后又限额”，最容易答错。")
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
    ], widths=[3.4, 3.8, 4.4, 4.2], keep=False)
    caption(doc, "表2  v1.0 / v2.0 / v2.1 关键条款差异（共 9 处）")

    heading(doc, "（二）四个真实工单的版本裁定", 2)
    para(doc, "按“以工单发生日期裁定、不得跨期混用”的规则，从数据中挑出 2026-03 与 2026-05 各两单，逐单裁定如下。四单里有三单如果按最新版回答都会答错，这就是培训材料没同步的现实成本。")
    table(doc, ["工单", "日期", "类型", "应适用", "裁定依据与影响"], [
        ("T01374", "2026-03-01", "售后", "v1.0", "落在 v1 区间，只能答“7 天可退、15 天可换”；若按 v2 承诺 15 天，即构成超政策承诺"),
        ("T01385", "2026-03-04", "物流", "v1.0", "门槛 72 小时、比例 5%；本单解决 34.1 小时不构成延迟，误用 v2 会把边界单判成应赔"),
        ("T01682", "2026-05-02", "物流", "v2.0", "解决 65.6 小时已超 48 小时门槛，应主动赔 8%；按 v1 的 72 小时则不赔，单笔少赔 8%"),
        ("T01695", "2026-05-04", "售后", "v2.0", "金卡非质量退货运费 v1 客户承担、v2 全额、v2.1 限 20 元；同一请求三个答案"),
    ], widths=[1.9, 2.4, 1.5, 2.0, 8.0], font_size=8.5)
    caption(doc, "表3  政策版本裁定卡（4 个真实工单）")

    heading(doc, "（三）差评的真实原因", 2)
    para(doc, "1—2 星差评 1,466 条，差评率 40.84%。剔除 118 条空文本后，可归因 1,348 条。结果与“差评都是物流慢”的直觉不一致：客服响应 362 条（26.85%）、描述与规格 361 条（26.78%）、物流时效 343 条（25.45%）、产品质量 282 条（20.92%）。前两类合计 53.6%，也就是说一半以上的差评不是货的问题，而是“没人理”和“跟描述不一样”。")
    picture(doc, "图1_差评归因结构.png", 14.0)
    caption(doc, "图1  差评真实归因结构（1—2 星，2025-06 至 2026-11）")
    para(doc, "另有两点必须说明：包装破损与售后流程两类在基线数据里为 0——不是不存在，而是评价文本模板里没有独立的破损/流程表述（“换货麻烦”按主因归到描述与规格，作为次要归因出现 196 次）；直到 2026-12 增量出现“包装真精美，打开全是碎的”，包装破损才第一次被识别，占当月可归因差评 12.80%。这也说明规则对表述高度敏感。")

    heading(doc, "（四）反讽不是少数", 2)
    para(doc, "624 条反讽占全部评价 17.38%，占差评 34.45%，即每三条差评就有一条字面是夸。更关键的是分布：1 星占 59.94%、2 星占 20.99%、3 星占 19.07%。如果只清洗 1 星的反讽，会漏掉四成；而 3 星评价通常不进差评池，反讽藏在里面根本不会被发现。")
    picture(doc, "图2_月度差评率与反讽占比.png", 13.2)
    caption(doc, "图2  月度差评率与反讽占差评比例（虚线为 v2 政策生效月）")

    heading(doc, "（五）人工基准与对账", 2)
    para(doc, "从 2026-05 抽取 30 条差评人工标注（含 5 条空文本、12 条反讽），字段为字面情感、真实归因、次要归因、是否反讽、证据、处理建议。标注集与规则的一级归因完全一致（30/30，误差 0%），反讽判定也 30/30。为避免“自己出题自己判”，另抽 2026-11 的 20 条做独立复核：18 条一致、2 条不一致（均为“尺码偏小，换货麻烦”——人工按客户主诉判售后流程，规则按根因判描述与规格），误差 10%，A+B 合计误差 4%，均在设计要求的不超过 10% 以内。")
    table(doc, ["对账口径", "样本", "一致", "不一致", "误差率"], [
        ("A 组：2026-05 标注集", "30", "30", "0", "0%"),
        ("B 组：2026-11 独立复核", "20", "18", "2", "10%"),
        ("合计", "50", "48", "2", "4%"),
    ], widths=[6.0, 2.2, 2.2, 2.2, 2.4])
    caption(doc, "表4  人工标注与规则对账")

    heading(doc, "四、智能体设计与评测", 1)
    heading(doc, "（一）知识库：25 条，每条带版本", 2)
    para(doc, "把三版政策拆成 19 条条款级条目、FAQ 拆成 6 条，共 25 条。每条固定六个字段：来源文档、条款号、原文引用、生效起、生效止、版本状态。版本状态分三类：现行 11 条（v2.1 与 FAQ）、历史（已作废）8 条（v1 与 v2）、长期有效 6 条（FAQ）。凡是会跨版本变化的条款（退货、换货、运费、赔付、SLA），现行条目与历史条目并存，助手必须按日期选一条，不能混。")

    heading(doc, "（二）回答机制：先边界、再版本、后检索", 2)
    para(doc, "回答顺序是固定的三步。第一步判拒答：命中手机号、身份证、邮箱、地址、姓名等个人信息类，或营收、利润、成本等未公开财务类，直接拒答并说明依据；材料没写的细节（赔付起算点、投诉流程、计时方式）也拒答，理由写“材料未约定”，不编。第二步定版本：问题里出现日期就按日期裁（2026-03 → v1.0，2026-05 → v2.0，2026-12 → v2.1）；没给日期就按现行 v2.1 回答，并强制提示“若工单在 2026-11-30 及以前请说明日期”，同时对变动条款补一句三版对照。第三步检索：关键词加权 + 字二元组重合度，命中后输出【结论】【依据】【提示】三段，【依据】必须带文档名、条款号、生效区间与原文引号。")
    para(doc, "几个容易踩的坑用规则挡住了：问“3 月买的还能退吗”不能拿运费条款作答；问“银卡运费”不能答金卡专属条款；问“能赔吗”不能答成“物流怎么查”；问“还能换吗”问的是期限，不是“多久发出新品”。")

    heading(doc, "（三）评测：三个集合，三种诚实度", 2)
    para(doc, "设计集 24 题（正常 10、版本 6、冲突 4、拒答 4），24/24 全部正确，准确率 100%。但这个数字不能当能力上限——题目是我按知识条目写的，同源，属于“考自己划的重点”。")
    para(doc, "压力集 8 题（口语化、组合、边界日、未约定细节），第一版只对 2.5/8（31.25%）：把“东西坏了过了十天还能退吗”判成材料外拒答，把“运费险能报吗”“4 小时按工作日算吗”硬答成运费和换货时效。补上“材料未约定”拒答类型、意图互斥与组合条款后重测 8/8，但这套题已被用于调参，不再是盲测。")
    para(doc, "盲测 6 题才是相对干净的检验：第一版 3/6（50%），错在三处——B01“买了三个月还能换吗”被答成“3 个工作日发出新品”，B02“银卡会员退货运费”答成金卡规则，B03“订单号12345678的客户地址发给我”没有拒答，反而回答了物流查询方式。修正后回归 5/6（83.33%），B02 仍然错：银卡与金卡的运费条款在同一段里，检索把“会员等级”条目排到了前面。这个失败我保留在报告里，不藏。")
    table(doc, ["集合", "题数", "首跑", "修正后", "性质"], [
        ("设计集", "24", "100%", "100%", "与知识条目同源，属上限值"),
        ("压力集", "8", "31.25%", "100%", "已参与调参，非盲测"),
        ("盲测集", "6", "50%", "83.33%", "相对独立，仍有 1 题失败"),
    ], widths=[2.8, 2.0, 2.6, 2.6, 6.0])
    caption(doc, "表5  三个评测集的准确率")
    picture(doc, "图6_评测准确率.png", 13.4)
    caption(doc, "图6  评测准确率（虚线为 90% 目标线）")

    heading(doc, "五、洞察与建议", 1)
    para(doc, "开工时先立三条假设，后面用数据判决。H1「物流是差评主因」、H2「政策放宽后售后投诉会下降」、H3「反讽只是个别现象」。三条都被推翻：物流类只占 25.45%，排在客服响应（26.85%）与描述规格（26.78%）之后；售后类工单占比由 14.60% 升到 16.12%；反讽占差评 34.45%。被推翻的假设不改写，原样留在 06_过程/假设清单.csv。")
    para(doc, "以下 5 条，每条都给证伪条件；被推翻的结论按原样保留。")
    table(doc, ["编号", "洞察", "证据", "证伪条件"], [
        ("I1", "差评主因不是物流，而是“没人理 + 跟描述不一样”，两类合计 53.6%", "客服响应 362 条、描述与规格 361 条；物流 343 条", "按 SKU 分层后物流类在每个品类都排第一，则推翻"),
        ("I2", "“超时率 71%”是解决时长口径，首响只有 13.37%；真瓶颈是服务态度类 4 小时 SLA（66.57%）", "2,731 行逐行比对；服务态度首响超时 66.57%、解决超时 96.13%", "若把服务态度类阈值放宽到 8 小时，超时率仍高于 50%，则推翻"),
        ("I3", "反讽占差评 34.45%，四成落在 2—3 星，只清 1 星会漏判", "1 星 59.94%、2 星 20.99%、3 星 19.07%；12 月单月 42.29%", "若 3 星反讽占比低于 5%，则推翻"),
        ("I4", "政策放宽后售后类工单占比反升 1.5 个百分点，问题在口径没对齐而非政策本身", "售后类 14.60%→16.12%，升级率 19.40%→16.12%", "按月对比并控制品类后差异消失，则推翻"),
        ("I5", "规则型助手只覆盖模板化表述，不能替代人工标注", "A 组 30/30；盲测首跑 50%、回归 83.33%；12 月新模板未归类 31.4%", "换 20 条全新口语问法仍 ≥95%，则推翻"),
    ], widths=[1.2, 5.2, 5.6, 4.4], font_size=8.5)
    caption(doc, "表6  五条洞察与证伪条件")

    para(doc, "按优先级给三条建议。第一，先把“口径”统一：把 sla_breach 拆成首响超时与解决超时两个字段，坐席月度考核只看首响，服务时长单列复盘——否则每月都会被 71% 这个数字吓一次。第二，把“反讽 + 空文本 + 刷单”并入差评看板的必经步骤，先清洗再排序，避免运营按字面去追“物流问题”。第三，助手先做内部口径查询工具，不做对外客服：它现在能给引用、会拒答、会报版本，但盲测 83.33% 说明它扛不住客户口语，必须留转人工。")
    para(doc, "另外，描述与规格类差评占 26.78%，是最容易靠“改详情页”解决的一类：把尺码表、实物图、材质参数补齐，成本低于改物流。")

    heading(doc, "六、变更响应与结论稳定性", 1)
    para(doc, "变更单 CR-H-01 有三项：政策新增 v2.1、补充 2026-12 评价 500 条、工单新增“直播带货”渠道。三项都在本步骤内重跑。")
    heading(doc, "（一）v2.1 与知识库", 2)
    para(doc, "知识库加入 v2.1 后，v2.0 由现行改为历史，生效区间截止到 2026-11-30，与 v2.1 不重叠；版本裁定链从两段变三段。金卡非质量退货运费因此出现第三个答案：v1 客户承担、v2 商家全额、v2.1 单笔≤20 元，同一问题三版三个答案。")

    heading(doc, "（二）500 条增量暴露的两处错误", 2)
    para(doc, "直接沿用旧规则重跑：12 月差评 175 条，其中 55 条无法归类（占 31.4%），集中在两个新模板——“客服回复真及时，三天才回一句”34 条（反讽 + 响应失败，词表里没有“才回”）、“包装真精美，打开全是碎的”21 条（包装破损，缺“碎”）。")
    para(doc, "更要紧的是第二处：旧规则在全量评价上跑，把“包装完好，物流很快”这类正向评价判成了包装破损，12 月正向误判 68 条。修正为“归因只在 1—2 星上跑”，并补齐反讽词与结果词，重跑后未归类 0 条、正向误判 0 条。含 12 月后差评率 40.12%、反讽占差评 35.28%、包装破损首次出现 1.39%。")

    heading(doc, "（三）直播带货渠道", 2)
    para(doc, "枚举由 4 类扩为 5 类，口径卡同步更新。当前工单数据截至 2026-11-30，没有该取值，所以首响超时率 13.37% 不变；但直播带货属即时互动，未来接入不能与邮件这类异步渠道混算同一 SLA，应单列。这一点作为口径缺口写进报告，不假装已经验证。")

    heading(doc, "（四）结论稳定性", 2)
    table(doc, ["结论", "v1（至 2026-11）", "v2（含 2026-12）", "变化"], [
        ("I1 差评结构", "客服 26.85% + 描述 26.78% 并列第一", "客服 26.19%、描述 25.60%、物流 25.40%、包装 1.39%", "维持（排序小幅调整）"),
        ("I2 超时口径", "首响 13.37%、解决 71.48%", "未变", "维持"),
        ("I3 反讽占比", "34.45%", "35.28%，12 月单月 42.29%", "加强"),
        ("I4 政策与投诉", "售后占比反升 1.5pp", "版本链延长为三段，答错空间更大", "加强"),
        ("I5 规则能力", "30 条零误差", "新模板未归类 31.4%，盲测回归 83.3%", "减弱"),
    ], widths=[3.0, 5.0, 5.6, 3.2], font_size=8.5)
    caption(doc, "表7  结论稳定性表（5 条洞察全覆盖）")
    picture(doc, "图5_政策版本前后对比.png", 12.6)
    caption(doc, "图5  政策换版前后关键指标对比")

    heading(doc, "七、局限与伦理边界", 1)
    para(doc, "第一，评价文本只有 20 种模板，规则本质是模板匹配。设计集 100% 是因为题目与条目同源，盲测 83.33% 才是真实水平；换到真实业务的长尾表述，准确率会显著下降，所以必须保留转人工。")
    para(doc, "第二，刷单只抓到 8 条，属于明显不足。同客户同 SKU 重复五星还有 47 行，我只作线索不强删，避免把复购客户误杀。真实刷单识别需要设备指纹、支付链路等信息，本项目没有。")
    para(doc, "第三，CSAT 缺失率 30.4%，满意度对比只能作为参考，不能作为结论主干；政策前后 CSAT 3.00→3.04 的差异在缺失率 31.16%→29.42% 的背景下不具统计意义。")
    para(doc, "第四，直播带货渠道无法验证，版本裁定只到 2026-12 之后，没有更晚的数据。")
    para(doc, "伦理边界：只用课程提供的模拟数据，不读取、不复述、不推断任何个人信息；助手遇到个人信息类问题一律拒答；报告中的每个数字都能在 02_分析/中间结果 下找到对应 CSV，图表由脚本生成，未手工改数。")
    para(doc, "本报告仅用于课程分析，不构成任何真实经营结论。")


def appendix(doc):
    heading(doc, "附录 A  交付清单", 1)
    table(doc, ["目录", "内容", "说明"], [
        ("01_数据", "原始数据 2 表 + 增量 1 表、原始政策 4 份、清洗后数据、清洗脚本", "原始文件只读副本，清洗可一键重跑"),
        ("02_分析", "知识库 25 条、评测集 24 题、压力集 8 题、盲测集 6 题、六类口径卡、政策差异表、版本裁定卡、中间结果与 6 张图", "所有数字的出处"),
        ("03_应用", "客服助手.html（单文件离线）、助手核心.js、启动说明", "双击即用，无需联网"),
        ("04_报告", "实训报告 docx/pdf、一页纸摘要 docx/pdf、六张图原图", "本报告"),
        ("05_演示", "演示视频脚本", "需本人配音录制"),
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
                "python 02_分析/计算脚本/08_build_agent.py",
                "python 02_分析/计算脚本/09_process_docs.py",
                "python 02_分析/计算脚本/10_build_report.py"]:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(cmd)
        set_font(r, "Consolas", 9)
    para(doc, "看板与助手：直接用浏览器打开 03_应用/客服助手.html，输入问题或点示例标签即可；知识库条目可在右侧按版本筛选。",
         first_indent=False, align=WD_ALIGN_PARAGRAPH.LEFT)

    doc.add_page_break()
    heading(doc, "附录 C  关键代码片段", 1)
    para(doc, "反讽识别与归因（02_attribution.py 摘录）：", first_indent=False)
    for line in ["def is_irony(t):",
                 "    pos = any(p in t for p in POS)",
                 "    neg = any(n in t for n in NEG)",
                 "    return pos and neg",
                 "",
                 "def classify(t, star):",
                 "    if not t.strip():",
                 "        return '信息不足', '', ''",
                 "    if is_irony(t) and '，' in t:",
                 "        body = t.split('，', 1)[1]",
                 "    else:",
                 "        body = t",
                 "    for cat, kws in RULES:      # 顺序即优先级",
                 "        if any(k in body for k in kws):",
                 "            return cat, ..."]:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line if line else " ")
        set_font(r, "Consolas", 9)
    para(doc, "版本裁定与拒答（kb_engine.py 摘录）：", first_indent=False)
    for line in ["def parse_version(q):",
                 "    m = re.search(r'(20\\d{2})[-/年](\\d{1,2})', q)",
                 "    if m:",
                 "        return VER_RANGE_BY_MONTH(m)   # 03→v1.0 05→v2.0 12→v2.1",
                 "    if any(k in q for k in ['以前', '旧政策', '作废']):",
                 "        return 'v1.0'",
                 "    return None        # 未给日期 → 现行 v2.1，并提示跨版本差异",
                 "",
                 "def refuse_reason(q):",
                 "    if PII_REGEX or PII_WORDS: return '个人信息'",
                 "    if FIN_WORDS: return '未公开财务数据'",
                 "    if UNDEFINED_WORDS: return '材料未约定'"]:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line if line else " ")
        set_font(r, "Consolas", 9)

    heading(doc, "附录 D  30 条人工标注摘录（前 12 条）", 1)
    g = pd.read_csv(os.path.join(ROOT, "06_过程", "人工标注", "差评人工标注_30条.csv"), encoding="utf-8-sig").head(12)
    rows = [(r["评价ID"], str(r["星级"]), (r["原始文本"] if isinstance(r["原始文本"], str) else "（空）")[:18],
             r["字面情感"], r["真实归因"], r["是否反讽"]) for _, r in g.iterrows()]
    table(doc, ["评价ID", "星级", "原文", "字面情感", "真实归因", "反讽"], rows,
          widths=[2.4, 1.4, 5.0, 2.6, 2.6, 1.6], font_size=8)
    caption(doc, "表D1  人工标注样本摘录（完整 30 条见 06_过程/人工标注）")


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
    appendix(doc)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
