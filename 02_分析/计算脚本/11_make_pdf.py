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
    (1, "一、背景与目标"), (2, "（一）企业与问题"), (2, "（二）本次项目目标与交付边界"),
    (1, "二、数据与方法"), (2, "（一）数据概况"), (2, "（二）质量问题的处置"), (2, "（三）方法"),
    (1, "三、政策版本裁定与差评归因"), (2, "（一）三版政策的九处差异"), (2, "（二）四个真实工单的版本裁定"),
    (2, "（三）差评的真实原因"), (2, "（四）反讽不是少数"), (2, "（五）人工基准与对账"),
    (1, "四、智能体设计与评测"), (2, "（一）知识库：25 条，每条带版本"), (2, "（二）回答机制：先边界、再版本、后检索"),
    (2, "（三）评测：三个集合，三种诚实度"),
    (1, "五、洞察与建议"),
    (1, "六、变更响应与结论稳定性"), (2, "（一）v2.1 与知识库"), (2, "（二）500 条增量暴露的两处错误"),
    (2, "（三）直播带货渠道"), (2, "（四）结论稳定性"),
    (1, "七、局限与伦理边界"),
    (1, "附录 A  交付清单"), (1, "附录 B  复现方式"), (1, "附录 C  关键代码片段"), (1, "附录 D  30 条人工标注摘录（前 12 条）"),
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
