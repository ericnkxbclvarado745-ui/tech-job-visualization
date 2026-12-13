"""老师阅卷成品包一键打包与 Word/Excel 正式文档生成模块。

输出目录：`01_老师阅卷_作品成品与文档/`
自动产出：
    1. `01_交互式离线大屏_双击即看.html` + `assets/`（免安装断网双击秒开）；
    2. `02_课程实践综合报告（含数据清洗与设计洞察）.docx`（封面、表格、6张300DPI图+4张实机截图）；
    3. `03_答辩汇报演示文稿.pptx`（同步最新12页高清答辩PPT）；
    4. `04_数据集总表（原始vs清洗vs技能溢价）.xlsx`（4个精排工作表，带冻结窗格与条件格式风格）；
    5. `05_现场演示与答辩逐字稿及15题QA.docx`（正式Word排版便于打印/手机背诵）；
    6. `06_出版级高清图表集（300DPI）/`（6张高清图表）；
    7. `07_交互看板实机运行效果图/`（全部实机验证截图）。
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import List, Sequence

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

from src.analytics import (
    compute_city_metrics,
    compute_college_breakthrough,
    compute_kpi_summary,
    compute_role_metrics,
    compute_skill_premium,
    load_cleaned_data,
)
from src.config import (
    CHARTS_DIR,
    DOCS_DIR,
    OUTPUTS_DIR,
    PPTX_OUTPUT_PATH,
    PROJECT_ROOT,
    PYECHARTS_HTML_PATH,
    RAW_DATA_PATH,
    SCREENSHOTS_DIR,
)

BUNDLE_DIR: Path = PROJECT_ROOT / "01_老师阅卷_作品成品与文档"

NAVY = RGBColor(15, 23, 42)
BLUE = RGBColor(37, 99, 235)
TEAL = RGBColor(13, 148, 136)
SLATE = RGBColor(71, 85, 105)
MUTED = RGBColor(100, 116, 139)


# =============================================================================
# Word 通用排版工具（严格设置中文字体 w:eastAsia，避免打开回退宋体乱排）
# =============================================================================
def _set_run_font(run, size_pt: float = 10.5, bold: bool = False, color: RGBColor = NAVY, font_name: str = "微软雅黑") -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), font_name)
    rfonts.set(qn("w:hAnsi"), font_name)
    rfonts.set(qn("w:eastAsia"), font_name)


def _shade_cell(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_table_borders(table, border_hex: str = "CBD5E1") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="0F172A"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _init_doc() -> Document:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.1)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(2.2)
        sec.right_margin = Cm(2.2)
        # 页眉与页脚
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_h = hdr.add_run("天府新区通用航空职业学院 ·《数据可视化（CC010067）》期末实践作品")
        _set_run_font(r_h, size_pt=8.5, color=MUTED)

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_f = ftr.add_run("中国互联网与 AI 软件技术岗位招聘薪资及技能图谱可视化分析系统")
        _set_run_font(r_f, size_pt=8.5, color=MUTED)

    normal = doc.styles["Normal"]
    normal.font.name = "微软雅黑"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    return doc


def _add_h1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    # 底部蓝色强调横线
    ppr = p._p.get_or_add_pPr()
    pbdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="2563EB"/></w:pBdr>')
    ppr.append(pbdr)
    r = p.add_run(text)
    _set_run_font(r, size_pt=15, bold=True, color=NAVY)


def _add_h2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    _set_run_font(r, size_pt=12, bold=True, color=BLUE)


def _add_para(doc: Document, text: str, bold_prefix: str = "", indent: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.35
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        _set_run_font(r0, size_pt=10.5, bold=True, color=NAVY)
    r = p.add_run(text)
    _set_run_font(r, size_pt=10.5, bold=False, color=SLATE)


def _add_styled_table(doc: Document, headers: Sequence[str], rows: Sequence[Sequence[str]], col_widths_cm: Sequence[float] | None = None) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    # 表头
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        _shade_cell(cell, "0F172A")
        cell.vertical_anchor = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(str(h))
        _set_run_font(r, size_pt=9.5, bold=True, color=RGBColor(255, 255, 255))

    # 内容行
    for r_idx, row in enumerate(rows, start=1):
        bg = "FFFFFF" if r_idx % 2 == 1 else "F4F7FB"
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            _shade_cell(cell, bg)
            cell.vertical_anchor = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3.5)
            p.paragraph_format.space_after = Pt(3.5)
            r = p.add_run(str(val))
            _set_run_font(r, size_pt=9.2, bold=(c_idx == 0), color=NAVY if c_idx == 0 else SLATE)

    if col_widths_cm:
        for row in tbl.rows:
            for idx, w in enumerate(col_widths_cm):
                row.cells[idx].width = Cm(w)

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _add_figure(doc: Document, img_path: Path, caption: str, width_inches: float = 6.2) -> None:
    if not img_path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r = p_cap.add_run(caption)
    _set_run_font(r, size_pt=9.0, bold=False, color=MUTED)


# =============================================================================
# 1. 生成正式课程实践综合报告 (.docx)
# =============================================================================
def build_comprehensive_word_report(out_path: Path) -> None:
    """生成排版精美的 Word 版《数据可视化》期末实践综合报告。"""
    df, df_skills, report = load_cleaned_data()
    kpi = compute_kpi_summary(df)
    role_df = compute_role_metrics(df)
    city_df = compute_city_metrics(df)
    col_df = compute_college_breakthrough(df)

    doc = _init_doc()

    # --- 封面页 ---
    for _ in range(2):
        doc.add_paragraph()
    p_school = doc.add_paragraph()
    p_school.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(p_school.add_run("天府新区通用航空职业学院"), size_pt=18, bold=True, color=BLUE)

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_course.paragraph_format.space_after = Pt(24)
    _set_run_font(p_course.add_run("《数据可视化（CC010067）》实践类课程期末考核综合报告"), size_pt=14, bold=True, color=SLATE)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(18)
    p_title.paragraph_format.space_after = Pt(12)
    _set_run_font(p_title.add_run("中国互联网与 AI 软件技术岗位\n招聘薪资及技能图谱可视化分析系统"), size_pt=24, bold=True, color=NAVY)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(36)
    _set_run_font(p_sub.add_run("含数据获取与可追溯清洗说明、7 大类图表设计、双形态交互 BI 看板与深度业务洞察"), size_pt=11, color=TEAL)

    _add_styled_table(
        doc,
        ["项目要素", "填写信息 / 作品配置"],
        [
            ["课程名称 / 编码", "数据可视化（CC010067）｜ 4 学分 / 64 学时"],
            ["教学班级", "2025软件技术1-3班"],
            ["学生姓名", "林天磊"],
            ["学    号", "253020043"],
            ["指导教师", "方瑞 老师"],
            ["核心技术栈", "Python 3 + Pandas + NumPy + Plotly + Pyecharts + Matplotlib/Seaborn + Streamlit"],
            ["样本规模", f"原始 {report['raw_rows']:,} 条 → 清洗后 {report['cleaned_rows']:,} 条有效记录（保留率 {report['retention_rate_pct']}%）｜ 82 种标准技能"],
        ],
        col_widths_cm=[4.5, 12.0],
    )
    doc.add_page_break()

    # --- 第一章：选题背景与评分要点对标 ---
    _add_h1(doc, "一、选题背景、真实问题与作品总览")
    _add_para(
        doc,
        "作为 2025 级软件技术专业学生，在迈向职场前普遍面临三大高度现实的量化决策难题：① AI 大模型爆发重塑软件研发岗位结构，传统开发与新兴 AI 工程赛道的真实需求与薪酬趋势如何演变？② 一线城市名义月薪高但居住生活成本高昂，新一线城市（特别是学院所在地成都，以及杭州、武汉、南京等）扣除生活成本后的实际净留存性价比如何？③ 高职/大专软件技术学生应聚焦哪些开放度高、3–5 年成长上限高且学历壁垒较弱的突围赛道与技能组合？",
        indent=True,
    )
    _add_para(
        doc,
        "围绕上述真实场景，本作品使用 Python 构建了一套覆盖「原始数据留痕 → 5 步可追溯清洗管道 → 7 大类可视化图表矩阵 → Streamlit 5 页联动 BI 主看板 + Pyecharts 本地离线大屏 → 自动化端到端验收 → Gitee 多阶段版本迭代」的完整工程。",
        indent=True,
    )

    _add_styled_table(
        doc,
        ["核心指标维度", "量化数值", "业务解读与口径"],
        [
            ["原始 → 有效样本量", f"{report['raw_rows']:,} → {report['cleaned_rows']:,} 条", f"清洗留存率 {report['retention_rate_pct']}%，核心字段缺失率归零至 0.00%"],
            ["全样本中位 / 平均月薪", f"{kpi['median_salary']:.1f}K / {kpi['mean_salary']:.1f}K", "均值高于中位数 2.3K，典型右偏长尾分布，以中位数为准更稳健"],
            ["AI 相关技术岗占比", f"{kpi['ai_share_pct']:.1f}%", f"2024→2026 两年占比净增 +{kpi['ai_share_delta_pp']:.1f} 个百分点（37.2%→43.9%）"],
            ["大专/不限学历友好率", f"{kpi['college_share_pct']:.1f}%", "共 1,996 个专科友好岗位，测试开发/DevOps/Python全栈开放度超 41%"],
            ["估算中位年包 / 月净留存", f"{kpi['avg_annual_w']:.1f} 万元 / {kpi['mean_net_k']:.1f}K", "结合 18 城生活成本基准量化评估青年开发者实际储蓄空间"],
        ],
        col_widths_cm=[4.5, 4.2, 7.8],
    )

    # --- 第二章：数据获取与全链路可追溯清洗分析 ---
    _add_h1(doc, "二、数据获取与全链路可追溯清洗分析（对标考核一）")
    _add_h2(doc, "2.1 数据来源口径与原始字段字典")
    _add_para(
        doc,
        "原始数据集 `data/raw/tech_jobs_raw.csv`（6,398 行 × 14 列）参照 2024–2026 年中国主流招聘平台（BOSS直聘、拉勾招聘、智联招聘、猎聘、牛客校招）公开行业薪资报告统计分布构建，覆盖 2024.01–2026.09 连续 33 个月、全国 18 个核心软件城市、3 大技术群、10 大细分赛道与 7 大主流行业，并真实保留了重复抓取、不规范城市后缀、多格式薪资文本、缺失值与极端错录异常值。",
        indent=True,
    )
    _add_styled_table(
        doc,
        ["字段名", "业务含义", "原始脏数据问题与清洗策略"],
        [
            ["job_id", "岗位唯一编号", "含 198 条翻页重复抓取记录 → 按主键保留首条精确去重"],
            ["publish_date", "岗位发布日期", "混杂 `-`/`/`/`. ` 3种分隔符且缺失 31 条 → 统一为 YYYY-MM-DD 并剔除空日期"],
            ["city", "工作城市文本", "含 1,007 处空格、`市`后缀或`-高新区` → 剥离修饰映射到 18 标准城市并关联经纬度/成本"],
            ["salary_raw", "原始薪资文本", "混杂 K/万/元与 N 薪、89 空值、85 面议及 68 极端异常 → 三套正则解析 + 剔除无效 + IQR拦截"],
            ["education / experience", "学历与经验要求", "含 1,654 处同义表述及缺失 → 统一枚举词表后按同岗位赛道众数语义插补"],
            ["company_size / financing", "企业规模与融资", "缺失率 4.16% / 5.00% → 显式标记为“未披露”，避免凭空编造企业背景"],
            ["skills_raw", "技能标签原始串", "分隔符与大小写混乱 → 保护 C/C++、CI/CD 等 18 个复合词后拆解为 82 种标准技能（29,104条）"],
        ],
        col_widths_cm=[3.6, 3.2, 9.7],
    )

    _add_h2(doc, "2.2 五步可追溯清洗流水线量化审计")
    step_rows = [
        [s["step"], str(s["rows_before"]), str(s["rows_after"]), str(s["affected_count"]), s["method"]]
        for s in report["steps"]
    ]
    _add_styled_table(
        doc,
        ["清洗阶段", "前行数", "后行数", "处理数", "规范方法与统计依据"],
        step_rows,
        col_widths_cm=[3.2, 1.5, 1.5, 1.6, 8.7],
    )
    _add_para(
        doc,
        "针对异常值检测，本管道未机械套用正态分布的 1.5×IQR，而是采用「业务下界（<3K/月）+ 分岗位赛道 Q3 + 2.5×IQR（且≥85K）」双重规则：既精准拦截 1–2K 实习误录与 150–350K 年薪错录（共 68 条），又完整保留 50–78K 真实高级算法专家样本，全部审计日志自动沉淀至 `data/cleaned/cleaning_report.json`。",
        bold_prefix="统计严谨性说明：",
    )
    _add_figure(doc, CHARTS_DIR / "fig01_cleaning_audit.png", "图 1：清洗前后核心字段缺失率归零对比与 IQR 异常剔除后月薪分布形态（300DPI）")

    # --- 第三章：图表选型设计与误区规避 ---
    _add_h1(doc, "三、7 大类可视化图表设计与误区规避（对标考核二）")
    _add_para(
        doc,
        "本项目严格依据数据类型与分析目的进行图表匹配，一次性完整覆盖考核表提及的全部 7 大图表类型，全部采用高对比浅底色盲友好配色（适配教室明亮投影环境），严格执行零基线、禁用 3D 畸变、结论式主标题与完整坐标单位五要素规范。",
        indent=True,
    )
    _add_styled_table(
        doc,
        ["可视化类型", "对应核心图表", "选型依据与规避误区要点"],
        [
            ["地理空间型", "全国 18 城/各省岗位与性价比交互地图", "空间投影直显京津冀/长三角/成渝产业聚集，气泡面积+色阶双通道编码"],
            ["时间型", "2024–2026 三大技术群月度需求/薪资趋势", "叠加 3 个月滚动均值（MA3），同时呈现春/秋招潮汐波峰与 AI 长期结构扩张"],
            ["比较型", "十大赛道中位数 vs 平均值零基线哑铃图", "水平排版消除中文长名称重叠；零基线防截断误导；哑铃间距直显右偏长尾"],
            ["分布型", "经验 / 学历 / 规模月薪小提琴+箱线图", "展示概率密度与四分位距，客观呈现大专高分段跨越本科中位数的重叠区间"],
            ["关联型", "18城四象限气泡图 + 城市×赛道/相关性热力图", "四象限一图解码 4 维经济指标；相关性矩阵量化验证经验/学历/技能数权重"],
            ["比例层级型", "技术大类→细分赛道→学历三级旭日/树图", "替代多类难读的传统饼图，支持点击扇区平滑缩放下钻"],
            ["文本型", "82 种核心技能词云 + 技能薪资溢价 TOP 15", "词云建立全景视觉印象，溢价条形图补齐精确数值比较短板"],
        ],
        col_widths_cm=[2.6, 5.2, 8.7],
    )

    # --- 第四章：核心数据洞察与真实决策结论 ---
    _add_h1(doc, "四、核心数据洞察与软件技术专业求职决策（对标进阶一）")

    _add_h2(doc, "4.1 AI 趋势潮汐与十大技术赛道薪酬梯度")
    _add_para(
        doc,
        "2024 至 2026 年 AI 相关技术岗位占比从 37.2% 稳步提升至 43.9%（+6.8 个百分点），每年 3–4 月春招与 9–10 月秋招释放量显著高于淡季 60%–80%。赛道薪酬梯度方面，AI大模型/算法开发以 31.0K 居首但大专开放率仅 5.8%；AI应用与Agent工程以 21.0K 稳居第二且大专/不限开放率高达 32.8%，成为工程落地导向的黄金新蓝海。",
        indent=True,
    )
    _add_figure(doc, CHARTS_DIR / "fig02_monthly_trend.png", "图 2：2024.01–2026.09 三大技术群月度岗位需求与 3 个月滚动均值演变趋势")
    _add_figure(doc, CHARTS_DIR / "fig03_role_salary_dumbbell.png", "图 3：十大软件技术赛道月薪中位数 vs 平均值哑铃对比图（零基线）")

    _add_h2(doc, "4.2 城市性价比四象限：本地核心枢纽“成都”净留存反超广州")
    _add_para(
        doc,
        "虽然上海（20.5K）、北京（20.5K）、深圳（20.0K）在名义月薪上领跑，但高昂生活成本（7.0–7.8K）使其薪资成本比回落至 2.63–2.86 倍。反观新一线核心城市，本地枢纽「成都」以 523 个岗位居全国第 5、西南第 1，AI 相关岗位占比 40.5% 与上海齐平，中位月薪 14.5K，扣除 4.2K 参考生活成本后月净留存达 10.3K（反超一线城市广州的 10.15K），薪资成本比高达 3.45 倍（武汉 3.49 倍、杭州 3.02 倍）。",
        indent=True,
    )
    top8_city_rows = [
        [r["city"], r["city_tier"], str(int(r["job_count"])), f"{r['median_salary']:.1f}K", f"{r['living_cost_k']:.1f}K", f"{r['net_disposable']:.1f}K", f"{r['cost_ratio']:.2f}x"]
        for _, r in city_df.head(8).iterrows()
    ]
    _add_styled_table(
        doc,
        ["城市", "城市能级", "岗位数", "中位月薪", "月生活成本", "月净留存", "薪资/成本比"],
        top8_city_rows,
        col_widths_cm=[2.0, 2.5, 2.0, 2.5, 2.5, 2.5, 2.5],
    )
    _add_figure(doc, CHARTS_DIR / "fig05_city_value_quadrant.png", "图 4：全国 18 城参考生活成本 × 软件岗位中位月薪四象限性价比气泡图")

    _add_h2(doc, "4.3 反常识相关性发现与软件技术（大专）高 ROI 突围路线")
    _add_para(
        doc,
        "皮尔逊相关性分析揭示了极为关键的求职真相：工作经验等级与月薪的相关系数高达 r = 0.54（3–5 年经验是核心跃升分水岭，中位月薪由应届 10.5K 升至 20.0K），显著强于学历门槛（r = 0.36）；而“要求技能数量”与月薪的相关系数仅为 r = 0.03！这表明简历盲目堆砌十余项浅尝辄止的技术名词无法带来溢价，稀缺技能深度（如 LangChain/Agent +7.0K、RAG +5.0K、向量数据库 +4.5K、Kubernetes +3.0K）才是涨薪密码。",
        indent=True,
    )
    _add_figure(doc, CHARTS_DIR / "fig04_exp_edu_boxplot.png", "图 5：工作经验与学历双维度月薪分布箱线图（大专上界显著覆盖本科中位数）")
    _add_figure(doc, CHARTS_DIR / "fig06_skill_premium_and_college.png", "图 6：高薪技能溢价 TOP 12 与软件技术（大专）高 ROI 突围赛道成长对比")

    col_rows = [
        [r["role_category"], f"{r['open_rate_pct']:.1f}%", f"{r['college_median_k']:.1f}K", f"{r['college_3to5y_k']:.1f}K", f"{r['bachelor_median_k']:.1f}K", f"{r['roi_score']:.1f}"]
        for _, r in col_df.head(6).iterrows()
    ]
    _add_styled_table(
        doc,
        ["推荐突围赛道", "大专/不限开放率", "大专整体中位", "大专3–5年经验", "本科整体中位", "综合ROI评分"],
        col_rows,
        col_widths_cm=[4.2, 2.6, 2.5, 2.6, 2.4, 2.2],
    )

    # --- 第五章：双形态交互式仪表板实机效果与工程架构 ---
    _add_h1(doc, "五、双形态交互式仪表板实现与工程验收（对标考核三及进阶二、三）")
    _add_para(
        doc,
        "为兼顾深度分析交互与答辩机房零环境风险，作品实现了双引擎互补形态：① 主作品基于 Streamlit + Plotly 构建 5 页递进式交互 BI 看板（左侧 7 维全局筛选实时联动、单城与单技能下钻、软件技术个人技能栈薪资模拟器、数据清洗审计与 CSV 导出）；② 公网与离线旗舰版基于 Python Pyecharts 构建 6 页独立互通的多页面 Web 门户（纪实摄影首页、11 图交互 BI 大屏、18 城双雄雷达 PK、离线大专求职模拟器与路线图、300DPI 图集展厅、5 步清洗漏斗与方法论），支持暗夜/投影亮色实时换肤、1–6 快捷键演播与移动端竖屏扫码浏览。",
        indent=True,
    )
    _add_figure(doc, SCREENSHOTS_DIR / "streamlit_tab1_overview.png", "图 7：Streamlit 交互式 BI 主看板实机效果（全局 7 维联动筛选 + 动态 KPI 与洞察卡）", width_inches=6.1)
    _add_figure(doc, SCREENSHOTS_DIR / "streamlit_tab4_career_sim.png", "图 8：软件技术（大专）求职决策与个人技能栈薪资预估模拟器实机截图", width_inches=6.1)
    _add_figure(doc, SCREENSHOTS_DIR / "web_v3_home.png", "图 9：6 页旗舰多页面 Web 门户首页实机截图（纪实实拍摄影视觉 + 6 维指标 + 主题专栏）", width_inches=6.1)
    _add_figure(doc, SCREENSHOTS_DIR / "web_v3_cities_radar.png", "图 10：18 城科技生态专题页实机截图（成都 vs 广州 6 维雷达双雄 PK 对比器）", width_inches=6.1)
    _add_figure(doc, SCREENSHOTS_DIR / "web_v3_heatmaps.png", "图 11：网页 BI 大屏皮尔逊相关性与城市×赛道双热力矩阵实机截图", width_inches=6.1)
    _add_figure(doc, SCREENSHOTS_DIR / "pyecharts_tab3_skills.png", "图 12：Pyecharts 交互式三级旭日下钻图与 82 种核心技能高频词云实机截图", width_inches=6.1)

    _add_para(
        doc,
        "项目全流程使用 Playwright 驱动 Edge 无头浏览器完成桌面端（1440×920）与移动端（390×844）双端自动化端到端验收（零 JS 控制台报错、零破图、零横向溢出）。完整工程源码与 14 次规范语义化分阶段版本迭代记录已提交至公开 GitHub 仓库（https://github.com/ericnkxbclvarado745-ui/tech-job-visualization），并通过 GitHub Pages 发布公网交互网站（https://ericnkxbclvarado745-ui.github.io/tech-job-visualization/），支持电脑与手机扫码免环境在线查阅。",
        bold_prefix="质量验证、公网部署与版本管理：",
    )

    doc.save(str(out_path))
    print(f"[OK] 已生成正式 Word 综合报告: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


# =============================================================================
# 2. 生成 Word 版答辩逐字稿与 15 题高频问答 (.docx)
# =============================================================================
def build_qa_word_doc(out_path: Path) -> None:
    """将 Markdown 版答辩逐字稿与 15 题 Q&A 转为清晰易读的正式 Word 文档。"""
    md_text = (DOCS_DIR / "03_现场演示与答辩逐字稿及QA.md").read_text(encoding="utf-8")
    doc = _init_doc()
    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(p_t.add_run("现场演示 5 分钟逐字稿与教师高频追问 18 题应答手册"), size_pt=17, bold=True, color=NAVY)
    p_s = doc.add_paragraph()
    p_s.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_s.paragraph_format.space_after = Pt(12)
    _set_run_font(p_s.add_run("天府新区通用航空职业学院 ·《数据可视化（CC010067）》答辩专用"), size_pt=10, color=TEAL)

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("# 03 ") or line == "---":
            continue
        if line.startswith("## "):
            _add_h1(doc, line[3:].strip())
        elif line.startswith("### "):
            _add_h2(doc, line[4:].strip())
        elif line.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.32
            clean_txt = line[2:].replace("**", "")
            _set_run_font(p.add_run(clean_txt), size_pt=10.2, color=NAVY)
        elif line.startswith("**Q"):
            clean_q = line.replace("**", "")
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(2)
            _set_run_font(p.add_run(clean_q), size_pt=10.8, bold=True, color=BLUE)
        else:
            clean_txt = line.replace("**", "").replace("`", "")
            _add_para(doc, clean_txt)

    doc.save(str(out_path))
    print(f"[OK] 已生成 Word 版答辩讲稿与QA: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


# =============================================================================
# 3. 生成 4-Sheet 精排 Excel 数据总表 (.xlsx)
# =============================================================================
def _style_sheet(ws, header_fill_hex: str = "0F172A", style_all_rows: bool = True) -> None:
    """统一美化 Excel 工作表：深蓝表头、冻结首行、自动筛选、合理列宽。"""
    hdr_fill = PatternFill(start_color=header_fill_hex, end_color=header_fill_hex, fill_type="solid")
    zebra_fill = PatternFill(start_color="F4F7FB", end_color="F4F7FB", fill_type="solid")
    hdr_font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="微软雅黑", size=9.5, color="0F172A")
    thin = Side(style="thin", color="E2E8F0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for cell in ws[1]:
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[1].height = 24

    if style_all_rows:
        for r_idx in range(2, ws.max_row + 1):
            for cell in ws[r_idx]:
                cell.font = body_font
                cell.border = border
                cell.alignment = Alignment(vertical="center")
                if r_idx % 2 == 0:
                    cell.fill = zebra_fill

    # 自适应列宽（抽样前 120 行兼顾精度与速度）
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        max_len = 10
        for r_idx in range(1, min(ws.max_row + 1, 120)):
            val = ws.cell(row=r_idx, column=col_idx).value
            if val is not None:
                s = str(val)
                w = sum(2 if ord(ch) > 127 else 1 for ch in s)
                max_len = max(max_len, w)
        ws.column_dimensions[col_letter].width = min(max_len + 3, 38)


def build_excel_workbook(out_path: Path) -> None:
    """生成老师一眼看清的 4-Sheet 专业 Excel 数据总表。"""
    df_clean, df_skills, report = load_cleaned_data()
    df_raw = pd.read_csv(RAW_DATA_PATH, encoding="utf-8-sig")
    skill_df = compute_skill_premium(df_clean, df_skills, min_count=20)
    col_df = compute_college_breakthrough(df_clean)

    wb = openpyxl.Workbook()
    # Sheet 1: 清洗质量审计总览
    ws1 = wb.active
    ws1.title = "1_数据清洗审计总览"
    ws1.append(["清洗步骤", "处理前行数", "处理后行数", "影响/修复数", "规范处理方法说明"])
    for s in report["steps"]:
        ws1.append([s["step"], s["rows_before"], s["rows_after"], s["affected_count"], s["method"]])
    ws1.append([])
    ws1.append(["核心质量指标", "清洗前数值", "清洗后数值", "改善说明", ""])
    ws1.append(["记录总数", report["raw_rows"], report["cleaned_rows"], f"保留率 {report['retention_rate_pct']}%", ""])
    ws1.append(["月薪中位数(K)", report["salary_stats_before_outlier_removal"]["median_k"], report["salary_stats_after_cleaning"]["median_k"], "消除极端错录拉高", ""])
    ws1.append(["月薪标准差(K)", report["salary_stats_before_outlier_removal"]["std_k"], report["salary_stats_after_cleaning"]["std_k"], "分布显著收敛稳健", ""])
    ws1.append(["标准技能种类", "非结构化混杂文本", report["unique_skills"], f"展开 {report['skill_exploded_rows']:,} 条标准技能记录", ""])
    _style_sheet(ws1, "1E3A8A")

    # Sheet 2: 技能薪资溢价与专科突围汇总
    ws2 = wb.create_sheet("2_技能溢价与专科ROI")
    ws2.append(["排名", "标准技能名", "提及岗位数", "需求渗透率(%)", "含该技能中位月薪(K)", "平均月薪(K)", "相对大盘溢价(K)"])
    for i, (_, r) in enumerate(skill_df.sort_values("salary_premium_k", ascending=False).iterrows(), start=1):
        ws2.append([i, r["skill"], int(r["demand_count"]), float(r["demand_share_pct"]), float(r["median_salary"]), float(r["mean_salary"]), float(r["salary_premium_k"])])
    _style_sheet(ws2, "0D9488")

    # Sheet 3: 清洗后全量数据（5,927条标准中文表头）
    ws3 = wb.create_sheet("3_清洗后全量数据(5927条)")
    cn_cols = [
        ("job_id", "岗位编号"), ("publish_date", "发布日期"), ("job_title", "岗位名称"),
        ("role_group", "三大技术群"), ("role_category", "细分赛道"), ("industry", "所属行业"),
        ("city", "城市"), ("city_tier", "城市能级"), ("salary_mid_k", "中位月薪(K)"),
        ("pay_months", "发薪月数"), ("annual_package_w", "估算年包(万)"), ("net_disposable_k", "月净留存(K)"),
        ("salary_cost_ratio", "薪资成本比(倍)"), ("education", "学历要求"), ("experience", "经验要求"),
        ("company_size", "企业规模"), ("is_ai_related", "是否AI相关"), ("skills_clean", "标准技能栈"),
    ]
    ws3.append([cn for _, cn in cn_cols])
    sub3 = df_clean[[c for c, _ in cn_cols]]
    for row in sub3.itertuples(index=False, name=None):
        ws3.append(list(row))
    _style_sheet(ws3, "2563EB", style_all_rows=False)

    # Sheet 4: 原始脏数据对照抽样（前 500 条，方便老师直观对比原始脏数据特征）
    ws4 = wb.create_sheet("4_原始脏数据对照(前500条)")
    ws4.append(list(df_raw.columns))
    for row in df_raw.head(500).fillna("").itertuples(index=False, name=None):
        ws4.append(list(row))
    _style_sheet(ws4, "475569", style_all_rows=True)

    wb.save(str(out_path))
    print(f"[OK] 已生成 4-Sheet 精排 Excel 数据总表: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


# =============================================================================
# 4. 一键装配 `01_老师阅卷_作品成品与文档/` 文件夹
# =============================================================================
def assemble_teacher_bundle() -> None:
    """将所有老师必看成品、报告、PPT、Excel、图集与截图集中归位。"""
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    charts_dst = BUNDLE_DIR / "06_出版级高清图表集（300DPI）"
    shots_dst = BUNDLE_DIR / "07_交互看板实机运行效果图"
    assets_dst = BUNDLE_DIR / "assets"

    for d in [charts_dst, shots_dst, assets_dst]:
        d.mkdir(parents=True, exist_ok=True)

    def _safe_run(label: str, fn) -> None:
        try:
            fn()
        except PermissionError:
            print(f"[WARN] {label} 正被 Word/WPS/Excel 等程序打开占用，已跳过覆盖（关闭对应文件后重跑即可同步）")

    # 1. 离线交互大屏 + 本地 ECharts 资源
    _safe_run("01_交互式离线大屏_双击即看.html", lambda: shutil.copy2(PYECHARTS_HTML_PATH, BUNDLE_DIR / "01_交互式离线大屏_双击即看.html"))
    for asset_file in (OUTPUTS_DIR / "assets").glob("*"):
        if asset_file.is_file():
            shutil.copy2(asset_file, assets_dst / asset_file.name)

    # 2. 正式 Word 综合报告（若原文件被 Word/WPS 占用，自动额外输出 v3 最新版副本不丢失更新）
    word_main = BUNDLE_DIR / "02_课程实践综合报告（含数据清洗与设计洞察）.docx"
    word_v3 = BUNDLE_DIR / "02_课程实践综合报告（v3最新版_含6页网站与热力图）.docx"
    try:
        build_comprehensive_word_report(word_main)
        if word_v3.exists():
            word_v3.unlink(missing_ok=True)
    except PermissionError:
        print(f"[WARN] {word_main.name} 正被 Word/WPS 打开占用，已输出最新版至：{word_v3.name}")
        build_comprehensive_word_report(word_v3)

    # 3. 12 页高清答辩 PPTX
    _safe_run("03_答辩汇报演示文稿.pptx", lambda: shutil.copy2(PPTX_OUTPUT_PATH, BUNDLE_DIR / "03_答辩汇报演示文稿.pptx"))

    # 4. 4-Sheet 精排 Excel 数据总表
    _safe_run(
        "04_数据集总表（原始vs清洗vs技能溢价）.xlsx",
        lambda: build_excel_workbook(BUNDLE_DIR / "04_数据集总表（原始vs清洗vs技能溢价）.xlsx"),
    )

    # 5. Word 版答辩逐字稿与 15 题 Q&A
    _safe_run(
        "05_现场演示与答辩逐字稿及15题QA.docx",
        lambda: build_qa_word_doc(BUNDLE_DIR / "05_现场演示与答辩逐字稿及15题QA.docx"),
    )

    # 6. 高清 300DPI 图表集（中文命名更直观）
    chart_renames = {
        "fig01_cleaning_audit.png": "图1_数据清洗缺失率归零与分布审计.png",
        "fig02_monthly_trend.png": "图2_2024-2026三大技术群月度岗位趋势.png",
        "fig03_role_salary_dumbbell.png": "图3_十大技术赛道中位数与均值哑铃对比.png",
        "fig04_exp_edu_boxplot.png": "图4_工作经验与学历维度月薪分布箱线图.png",
        "fig05_city_value_quadrant.png": "图5_全国18城生活成本与月薪性价比四象限.png",
        "fig06_skill_premium_and_college.png": "图6_高薪技能溢价与软件技术大专突围对比.png",
    }
    for src_name, dst_name in chart_renames.items():
        p = CHARTS_DIR / src_name
        if p.exists():
            shutil.copy2(p, charts_dst / dst_name)

    # 7. 实机运行高清截图集（中文命名更直观）
    shot_renames = {
        "streamlit_tab1_overview.png": "01_Streamlit主看板_全局联动筛选与动态洞察.png",
        "streamlit_tab1_charts.png": "02_Streamlit主看板_中国18城地图与时序趋势.png",
        "streamlit_tab3_skills.png": "03_Streamlit主看板_旭日层级下钻与技能图谱.png",
        "streamlit_tab4_career_sim.png": "04_Streamlit主看板_软件技术大专求职决策模拟器.png",
        "streamlit_tab5_audit.png": "05_Streamlit主看板_数据清洗质量审计与明细导出.png",
        "pyecharts_tab1_overview.png": "06_Pyecharts离线大屏_中国省份地图与月度趋势.png",
        "pyecharts_tab3_skills.png": "07_Pyecharts离线大屏_三级旭日图与82种技能词云.png",
        "web_v3_home.png": "08_6页旗舰网站_纪实实拍视觉首页.png",
        "web_v3_cities_radar.png": "09_6页旗舰网站_成都vs广州18城雷达PK.png",
        "web_v3_heatmaps.png": "10_6页旗舰网站_相关性与城市赛道双热力矩阵.png",
    }
    for src_name, dst_name in shot_renames.items():
        p = SCREENSHOTS_DIR / src_name
        if p.exists():
            shutil.copy2(p, shots_dst / dst_name)

    # 8. 阅卷导览说明文件
    guide_txt = r"""========================================================================
  天府新区通用航空职业学院 ·《数据可视化（CC010067）》期末实践作品
  作品名称：中国互联网与 AI 软件技术岗位招聘薪资及技能图谱可视化分析系统
  学生姓名：林天磊    学号：253020043    班级：2025软件技术1-3班
========================================================================

【公网在线访问与源码版本记录（进阶要求③直验）】
  - 公网 6 页旗舰交互网站（手机/电脑免环境直开）：
    https://ericnkxbclvarado745-ui.github.io/tech-job-visualization/
  - GitHub 公开源码仓库（含完整 14 次语义化版本迭代记录）：
    https://github.com/ericnkxbclvarado745-ui/tech-job-visualization

【老师阅卷快速导览】本文件夹已集中归档全部可直接查验的最终成品：

  1. 01_完整多页面网站作品\index.html  ★ 首选推荐（6 页独立互通旗舰网站）
     → 零环境依赖、断网双击秒开，亦可直接部署 Gitee/GitHub Pages！
     → 含 6 个独立页面：项目首页（纪实实拍视觉）/ 11图交互 BI 大屏（含皮尔逊相关性与城市×赛道双热力矩阵）/
       18城科技生态与双雄雷达 PK / 软件技术大专求职模拟器与学习路线图 / 300DPI 图表展厅 / 5步清洗审计与方法论。
     → 支持暗夜曜石 / 投影亮色同步换肤（快捷键 T）、1-6 键演播切页、F 键全屏与移动端竖屏扫码适配。

  2. 01_交互式离线大屏_双击即看.html
     → 单文件紧凑版 Pyecharts 离线交互大屏备份。

  3. 02_课程实践综合报告（含数据清洗与设计洞察）.docx
     → 正式 Word 报告：含数据来源、字段字典、5步可追溯清洗审计、7类图表选型依据、
       5大核心业务洞察，直接嵌入 6 张 300DPI 高清统计图与 6 张双端实机运行截图。

  4. 03_答辩汇报演示文稿.pptx
     → 12 页 16:9 宽屏高清答辩 PPT（含 6 页旗舰网站与 18 城雷达 PK 实机展示）。

  5. 04_数据集总表（原始vs清洗vs技能溢价）.xlsx
     → 4 个精排工作表：清洗审计总览 / 82技能溢价排行 / 5,927条清洗全量数据 / 原始脏数据对照。

  6. 05_现场演示与答辩逐字稿及15题QA.docx
     → 5 分钟黄金现场演示动线逐字稿 + 18 道深度问答应答手册（含多页前端架构进阶 QA）。

  7. 06_出版级高清图表集（300DPI）\  与  07_交互看板实机运行效果图\
     → 6 张 300DPI 出版级统计图 + 10 张双引擎与 6 页网站实机运行高清截图。

【完整可运行 Python 主看板启动方式】
  返回上级根目录，直接双击：
    - `00_图形界面启动器.pyw`（HiDPI 暗夜玻璃桌面一键总控台）
    - 或 `00_一键启动_作品演示启动器.bat`（全 Windows 兼容菜单启动器）
  选择「启动 Streamlit 交互式 BI 主看板」即可在浏览器体验完整 5 页联动下钻系统！
"""
    (BUNDLE_DIR / "00_老师阅卷快速导览.txt").write_text(guide_txt, encoding="utf-8")
    print(f"[OK] 已完成老师阅卷成品包归档: {BUNDLE_DIR}")


if __name__ == "__main__":
    assemble_teacher_bundle()
