# -*- coding: utf-8 -*-
"""11_make_pdf.py 两遍生成目录页码并导出 PDF
作者：韩晓妍（202471007）
思路：第一遍生成无页码目录的 docx → 转 PDF → 逐页定位章节标题 → 写入静态目录 → 第二遍生成并复核页码
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REP = os.path.join(ROOT, "04_报告")
DOCX = os.path.join(REP, "202471007-韩晓妍-题目H-实训报告.docx")
PDF = DOCX.replace(".docx", ".pdf")
BUILD = os.path.join(ROOT, "02_分析", "计算脚本", "10_build_report.py")
TOC = os.path.join(REP, "_toc.json")

HEADINGS = [
    (1, "一、总体介绍"), (2, "（一）本次项目背景及目的"), (2, "（二）数据介绍"), (2, "（三）技术说明"),
    (1, "二、数据分析"), (2, "（一）数据观察"),
    (3, "1.准备数据分析环境"), (3, "2.读入数据与两版政策"), (3, "3.检查数据（人工抽取 30 条差评逐条标注，形成人工基准）"),
    (3, "3.1 重复工单与空文本评价"), (3, "3.2 疑似刷单"),
    (2, "（二）数据清洗"), (3, "1.重复工单处理"), (3, "2.空文本与非文本评价处理"), (3, "3.反讽与刷单标记"),
    (2, "（三）数据分析"), (3, "1.结构化知识条目与版本裁定"), (3, "2.问答助手、评测集与对账"),
    (1, "三、数据可视化"), (2, "（一）配置可视化环境"), (2, "（二）绘图设置与图表"),
    (1, "四、运行结果及总结分析"), (2, "（一）助手运行结果"), (2, "（二）核心发现与假设检验"),
    (2, "（三）政策版本冲突的影响"), (2, "（四）变更响应与结论稳定性"),
    (2, "（五）建议"), (2, "（六）局限与伦理边界"),
    (1, "五、感想及体会"),
    (1, "附录 A  交付清单"), (1, "附录 B  复现方式"), (1, "附录 C  口径与参数清单"),
    (1, "附录 D  30 条人工标注摘录（前 12 条）"),
]


def to_pdf():
    if os.path.exists(PDF):
        os.remove(PDF)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", DOCX, "--outdir", REP],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)


def pages_text():
    out = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True, text=True, timeout=120).stdout
    return out.split("\f")


def locate(pages, start=2):
    res, cur = [], start
    for lvl, h in HEADINGS:
        found = None
        for i in range(cur, len(pages)):
            if h.replace(" ", "") in pages[i].replace(" ", ""):
                found = i + 1
                cur = i
                break
        res.append((lvl, h, found if found else cur + 1))
    return res


def main():
    subprocess.run([sys.executable, BUILD, DOCX], check=True, stdout=subprocess.DEVNULL)
    to_pdf()
    pages = pages_text()
    entries = locate(pages)
    for _ in range(3):
        json.dump([[l, h, p] for l, h, p in entries], open(TOC, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run([sys.executable, BUILD, DOCX, TOC], check=True, stdout=subprocess.DEVNULL)
        to_pdf()
        pages2 = pages_text()
        new = locate(pages2)
        if all(a[2] == b[2] for a, b in zip(entries, new)):
            entries = new
            break
        entries = new
    json.dump([[l, h, p] for l, h, p in entries], open(TOC, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([sys.executable, BUILD, DOCX, TOC], check=True, stdout=subprocess.DEVNULL)
    to_pdf()
    print("总页数", len(pages_text()) - 1)
    for l, h, p in entries:
        print(("  " if l == 2 else "") + h, "->", p)


if __name__ == "__main__":
    main()
