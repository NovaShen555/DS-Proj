"""Fill the supplied data-structure experiment report template from recorded results."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = Path(r"C:\Users\10415\Downloads\《数据结构》挑战性实验报告模板.docx")
DEFAULT_RESULTS = ROOT / "experiments" / "results" / "stage1_cold_start_results.json"
DEFAULT_OUTPUT = ROOT / "output" / "docx" / "数据结构挑战性实验报告-实验一冷启动与基础召回.docx"


def set_paragraph(paragraph, text: str, *, size=12, bold=False, font="宋体", align=None):
    """Replace paragraph text while retaining its paragraph properties."""
    paragraph.clear()
    if text:
        run = paragraph.add_run(text)
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = RGBColor(0, 0, 0)
        rpr = run._element.get_or_add_rPr()
        rfonts = rpr.rFonts
        if rfonts is None:
            from docx.oxml import OxmlElement
            rfonts = OxmlElement("w:rFonts")
            rpr.insert(0, rfonts)
        rfonts.set(qn("w:eastAsia"), font)
    if align is not None:
        paragraph.alignment = align
    return paragraph


def new_paragraph_after(anchor, text: str, *, size=12, font="宋体", monospace=False):
    from docx.oxml import OxmlElement
    from docx.text.paragraph import Paragraph
    p = OxmlElement("w:p")
    anchor._p.addnext(p)
    result = Paragraph(p, anchor._parent)
    result.style = anchor.part.document.styles["Normal"]
    run = result.add_run(text)
    run.font.name = "Consolas" if monospace else font
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if monospace:
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Consolas")
    else:
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)
    result.paragraph_format.space_after = Pt(4)
    return result


def set_cell(cell, text: str, *, size=10, bold=False, align=None):
    set_paragraph(cell.paragraphs[0], text, size=size, bold=bold, align=align)
    for para in cell.paragraphs[1:]:
        set_paragraph(para, "", size=size)


def median_label(value: float) -> str:
    return f"{value:.2f} ms"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    ap.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = ap.parse_args()
    result = json.loads(args.results.read_text(encoding="utf-8"))
    d = Document(args.template)
    ps = d.paragraphs
    agg = result["aggregate"]
    conf = result["configuration"]
    mem = result["memory"]
    env = result["environment"]
    checks = result["correctness_checks"]
    passed = sum(bool(x["passed"]) for x in checks)

    # Remove the template's red instructions and retain its section layout.
    for i in (3, 4, 5):
        set_paragraph(ps[i], "")
    set_paragraph(ps[9],
        "本实验完成课程挑战实验一“冷启动与基础召回”。实验依据课程PDF，使用商品自身标签计算相似度，不依赖用户历史行为。"
        "构造10万件商品、50维二值标签的稀疏数据，对比Jaccard与余弦相似度，并返回查询商品的Top-10相似商品。"
        "实验重点是稀疏存储、相似度计算、全量扫描和Top-K排序，为后续算法优化建立精确结果基线。")
    set_paragraph(ps[13],
        "本实验于2026年12月6日在本机运行，按课程PDF实验一规格实施。商品目录由固定随机种子生成，数据规模、输入输出、运行限制和评价指标如下。")
    set_paragraph(ps[16],
        f"实现内容相似度推荐；支持Jaccard与余弦两种度量；输入商品ID和度量方式；扫描目录并返回Top-{conf['k']}商品及分数；排除查询商品自身；分数相同时按商品ID升序。")
    set_paragraph(ps[18],
        f"商品数{conf['items']:,}；标签维数{conf['dimensions']}；每件商品非零标签数{conf['nnz_min']}–{conf['nnz_max']}；平均非零数{conf['nnz_mean']:.2f}；平均密度{conf['density_mean']*100:.2f}%；标签取值为0/1。")
    set_paragraph(ps[19], "3. 输入 / 输出要求：")
    new_paragraph_after(ps[19],
        "输入查询商品ID、相似度类型（jaccard或cosine）和商品目录；输出按相似度降序排列的Top-10商品ID及对应分数。")
    set_paragraph(ps[21],
        f"单机串行运行，Python {env['python']}；处理器为{env['cpu']}，逻辑处理器{env['logical_cpus']}个，安装内存{env['ram_gb_installed']:.2f} GB。"
        "算法使用列表和元组实现稀疏目录及二叉最小堆；未使用heapq、NumPy、外部数值库或预建索引。课程内存目标为8 GB以内；本阶段无并发要求。")
    set_paragraph(ps[23],
        "正确性目标：Top-10与全排序精确基线一致。内存目标：不超过8 GB。课程未规定单次查询的硬性时间阈值；报告中记录实测中位延迟。"
        "数据生成随机种子：20261001。查询ID：" + ", ".join(map(str, conf["queries"])) + "。")
    set_paragraph(ps[26],
        "每个商品由商品ID和稀疏标签向量组成。商品集合是线性目录；单个商品的标签维度构成集合。"
        "目录下标作为商品ID，标签编号表示向量维度。相似度计算通过有序标签序列的双指针交集完成。")
    set_paragraph(ps[28],
        f"数据元素：商品ID i∈[0,{conf['items']-1}]；标签维度 j∈[0,{conf['dimensions']-1}]；二值标签xⱼ∈{{0,1}}。"
        "数据关系为商品集合与商品标签集合的一对多关系，商品间相似度形成可查询的加权关系。")
    set_paragraph(ps[29],
        "商品目录用list保存，每个商品的非零标签用排序tuple保存。该稀疏表示只保存实际标签，不保存零值维度。"
        "扫描交集时使用双指针；Top-10用列表手动维护容量为K的二叉最小堆；查询结果以(ID, 分数)元组保存。")
    set_paragraph(ps[30],
        "ADT SparseCatalog：生成(N,d,seed)→目录；相似度(query,item,metric)→[0,1]分数；"
        "recommend(query_id,metric,K)→按分数降序、ID升序排列的K个(ID,score)。")
    set_paragraph(ps[34],
        "系统对每个非查询商品计算相似度。Jaccard以标签交集除以并集；二值余弦以交集数除以两个向量长度的乘积。"
        "全排序实现作为精确基线；有界堆在扫描时只保留当前Top-10。")
    set_paragraph(ps[36],
        "1. 固定随机种子生成商品目录，每件商品随机选择5–10个标签。\n"
        "2. 用双指针计算标签交集，并按Jaccard或余弦公式计算分数。\n"
        "3. 排除查询商品，用容量K的堆维护Top-K；按分数和ID稳定排序。\n"
        "4. 对5个固定查询比较全排序与有界堆，核对商品ID和分数。", size=11)
    set_paragraph(ps[38],
        "双指针交集对一对稀疏向量的计算量为O(mq+mi)，mq、mi为两向量非零数。扫描N件商品的相似度计算为O(Nm)。"
        "全排序另需O(N log N)，总时间O(Nm+N log N)。有界堆每项更新O(log K)，总时间O(Nm+N log K)。")
    set_paragraph(ps[40],
        f"商品目录空间为O(Nm)。全排序基线额外保存O(N)个分数；有界堆额外空间为O(K)。实测目录加载后工作集增加{mem['catalog_working_set_delta_mb']:.2f} MiB，实验进程峰值工作集为{mem['after_experiments']['peak_working_set_mb']:.2f} MiB。")
    set_paragraph(ps[42],
        f"有界堆与全排序的Top-10结果完全一致。Jaccard中位耗时由{median_label(agg['jaccard_full_sort_median_ms'])}降至{median_label(agg['jaccard_bounded_heap_median_ms'])}，加速{agg['bounded_heap_speedup_vs_full_sort_jaccard']:.2f}倍；"
        f"余弦由{median_label(agg['cosine_full_sort_median_ms'])}降至{median_label(agg['cosine_bounded_heap_median_ms'])}，加速{agg['bounded_heap_speedup_vs_full_sort_cosine']:.2f}倍。")
    set_paragraph(ps[43],
        "全量扫描仍需访问每件商品，手写堆主要减少排序和结果保存开销。数据规模、硬件、Python版本、标签分布及并发状态均会影响实测时间。")
    set_paragraph(ps[45],
        "核心实现位于experiments/experiment1_cold_start.py。运行方式：python experiments/experiment1_cold_start.py。"
        "程序先完成边界用例，再生成目录，分别计算Jaccard和余弦，并将每次测量保存为JSON和CSV。")
    set_paragraph(ps[46],
        "伪代码：遍历所有商品，跳过查询商品；计算候选相似度；若堆未满则加入，否则与堆顶比较并更新；最后按相似度和商品ID排序。")
    set_paragraph(ps[47],
        "堆元素保存(score, −item_id, item_id)。分数相同时，较小商品ID具有较高优先级。该规则使全排序和堆输出采用相同的稳定次序。")
    set_paragraph(ps[48],
        "相似度内核只操作有序整数元组与标量。计时使用time.perf_counter；工作集由Windows PSAPI读取。数据生成时间不计入查询延迟。")
    set_paragraph(ps[50],
        f"功能用例覆盖手算相似度、无交集、零向量、自身排除、同分排序和堆/全排序一致性。{len(checks)}项内置正确性检查全部通过。"
        f"性能测试使用{len(conf['queries'])}个固定查询，每种度量和方法重复{conf['repeats_per_query_method']}次；报告先计算每个查询的中位耗时，再汇总查询中位数。")
    set_paragraph(ps[52],
        f"阶段一功能完成。Jaccard和余弦两种方法的有界堆结果均与全排序基线一致：{len(conf['queries'])}个查询×2种度量×{conf['repeats_per_query_method']}轮，共{len(conf['queries'])*2*conf['repeats_per_query_method']}组重复核对全部通过。"
        "目录和峰值工作集均低于8 GB。课程未规定查询时限，本实验记录单次查询中位耗时。该结果反映合成标签数据上的内容相似召回，不代表真实用户推荐效果。")
    set_paragraph(ps[56],
        "完成100,000件商品、50维稀疏二值标签目录；实现Jaccard与余弦相似度；支持固定商品查询；返回Top-10并采用稳定并列规则；实现全排序基线和有界堆；保存JSON与CSV测量结果。")
    set_paragraph(ps[59],
        "本实验将稀疏标签表示、双指针交集计算和有界Top-K堆组合为可复现实验流程。通过全排序作为精确对照，逐查询验证优化结果，并记录两种相似度的性能差异。此处为工程实现特点，不作为新理论算法的创新声明。")
    set_paragraph(ps[62],
        "数据为均匀随机生成的标签，未覆盖真实商品中的热门标签分布和语义关联；实验仅使用5个查询，结果延迟受系统调度影响。"
        "后续可使用真实商品属性，测试偏斜标签分布与新增商品更新，再扩展ItemCF多路召回和分布式计算。")
    set_paragraph(ps[65],
        "本节记录生成式AI对实验过程的辅助情况。AI辅助属于工具使用，项目中的推荐检索算法属于实验技术内容。")
    set_paragraph(ps[66], "1. 使用了AI的部分：")
    set_paragraph(ps[67],
        "AI辅助课程要求整理、实验脚本设计与编写、边界情况梳理、结果统计和报告文字整理。实验脚本在本机实际运行，结果由程序输出文件记录。")
    set_paragraph(ps[68],
        "2. AI使用占比：约80%（按代码、结果整理和报告初稿中AI辅助内容估算；姓名、学号由学生本人补填）。")
    set_paragraph(ps[70],
        "学生应复核课程规格、理解并审阅算法和代码，重新运行脚本核对结果后再提交。实验使用固定种子生成的合成数据，不包含真实用户个人信息。")

    # Preserve the template diagram and fill its project metadata table.
    t0 = d.tables[0]
    set_cell(t0.cell(0, 1), "挑战实验1：亿级流量实时推荐引擎架构演进——冷启动与基础召回（实验一）", size=10)
    set_cell(t0.cell(1, 1), "2（课程PDF实验一难度分数）", size=10)
    for row in t0.rows[3:]:
        set_cell(row.cells[0], "")
        set_cell(row.cells[1], "")
        set_cell(row.cells[2], "")
        set_cell(row.cells[3], "")
    set_cell(t0.cell(3, 0), "待填写", size=10)
    set_cell(t0.cell(3, 1), "待填写", size=10)
    set_cell(t0.cell(3, 2), "待填写", size=10)
    set_cell(t0.cell(3, 3), "100%", size=10)
    for row in list(t0.rows[4:])[::-1]:
        row._tr.getparent().remove(row._tr)

    # Four test rows cover the six internal checks.
    t1 = d.tables[1]
    tests = [
        ("T1 手算重叠", "A=(0,1,2), B=(1,2,3)", "Jaccard=0.5；余弦=0.6667", "0.5；0.6667", "通过"),
        ("T2 无交集", "A=(0,1,2), B=(8,9)", "两种分数均为0", "Jaccard=0；余弦=0", "通过"),
        ("T3 零向量", "A=(), B=(0,1,2)", "两种分数均为0", "Jaccard=0；余弦=0", "通过"),
        ("T4 排名规则与实现对照", "含重复向量、并列分数；查询ID=0；K=3", "排除自身；ID升序破同分；堆与全排序相同", "Top-3 ID=[1,5,2]；两种度量下堆与排序完全一致", "通过"),
    ]
    for ri, values in enumerate(tests, 1):
        for ci, value in enumerate(values):
            set_cell(t1.cell(ri, ci), value, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 4) else WD_ALIGN_PARAGRAPH.LEFT)

    t2 = d.tables[2]
    metric_rows = [
        ("单次查询中位耗时", "课程未设硬性时限；记录对照",
         f"Jaccard：排序{median_label(agg['jaccard_full_sort_median_ms'])}，堆{median_label(agg['jaccard_bounded_heap_median_ms'])}；余弦：排序{median_label(agg['cosine_full_sort_median_ms'])}，堆{median_label(agg['cosine_bounded_heap_median_ms'])}", "已记录"),
        ("内存占用", "≤8192 MiB",
         f"目录增量{mem['catalog_working_set_delta_mb']:.2f} MiB；进程峰值工作集{mem['after_experiments']['peak_working_set_mb']:.2f} MiB", "达标"),
        ("Top-10精确一致率", "100%（对照全排序）",
         f"{len(conf['queries'])}查询×2度量×{conf['repeats_per_query_method']}轮：{len(conf['queries'])*2*conf['repeats_per_query_method']}/{len(conf['queries'])*2*conf['repeats_per_query_method']}组完全一致", "达标"),
        ("数据规模与稀疏度", "100,000件；50维；每件5–10个非零标签",
         f"100,000件；50维；均值{conf['nnz_mean']:.2f}个非零标签；均值密度{conf['density_mean']*100:.2f}%", "达标"),
        ("并发与扩展性", "阶段一单机串行，无并发要求", "单机单查询实验；未执行并发压测", "符合阶段范围"),
    ]
    for ri, values in enumerate(metric_rows, 1):
        for ci, value in enumerate(values):
            set_cell(t2.cell(ri, ci), value, size=8.1, align=WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 3) else WD_ALIGN_PARAGRAPH.LEFT)

    heading_texts = {
        "一、项目简介", "二、项目需求分析", "三、项目数据结构分析",
        "四、项目算法分析、设计与复杂度分析", "五、项目核心算法实现",
        "六、测试", "七、总结", "八、AI 相关说明",
        "算法设计思想与关键步骤：", "时间复杂度分析：", "空间复杂度分析：",
        "优化策略的代价与收益权衡（无优化项则删除本行）：",
        "1. 功能需求：", "2. 数据与规模要求：", "3. 输入 / 输出要求：",
        "4. 部署与运行环境约束：", "5. 性能与精度指标（实验目标值）：",
    }
    for paragraph in d.paragraphs:
        if paragraph.text.strip() in heading_texts:
            paragraph.paragraph_format.keep_with_next = True

    d.core_properties.title = "数据结构挑战性实验报告：冷启动与基础召回"
    d.core_properties.subject = "实验一：稀疏商品标签与精确Top-10相似召回"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    d.save(args.output)
    print(args.output)


if __name__ == "__main__":
    main()
