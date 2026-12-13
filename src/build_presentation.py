"""答辩汇报 PPTX 自动生成模块（16:9 宽屏出版级排版）。

功能：
    使用 `python-pptx` 自动构建 12 页结构完整、配色与仪表板高度统一的答辩汇报 PPT，
    直接嵌入 6 张 300DPI Matplotlib 出版级图表与 4 张实机运行高清截图，
    生成 `docs/互联网与AI软件技术岗位可视化分析_答辩汇报.pptx`。
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from src.analytics import compute_kpi_summary, load_cleaned_data
from src.config import CHARTS_DIR, DOCS_DIR, PPTX_OUTPUT_PATH, SCREENSHOTS_DIR

# =============================================================================
# 统一视觉色板（与 Streamlit / Pyecharts 看板 100% 保持同源）
# =============================================================================
C_NAVY = RGBColor(15, 23, 42)        # #0F172A
C_DEEP_BLUE = RGBColor(30, 58, 138)  # #1E3A8A
C_BLUE = RGBColor(37, 99, 235)       # #2563EB
C_TEAL = RGBColor(13, 148, 136)      # #0D9488
C_AMBER = RGBColor(217, 119, 6)      # #D97706
C_VIOLET = RGBColor(124, 58, 237)    # #7C3AED
C_CORAL = RGBColor(225, 29, 72)      # #E11D48
C_SLATE = RGBColor(71, 85, 105)      # #475569
C_MUTED = RGBColor(148, 163, 184)    # #94A3B8
C_BG = RGBColor(244, 247, 251)       # #F4F7FB
C_WHITE = RGBColor(255, 255, 255)
C_BORDER = RGBColor(226, 232, 240)
C_LIGHT_BLUE = RGBColor(239, 246, 255)
C_LIGHT_TEAL = RGBColor(240, 253, 250)

FONT_CN = "Microsoft YaHei"


def _set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(
    slide, left: float, top: float, width: float, height: float,
    fill_color: RGBColor, line_color: RGBColor | None = None, radius: bool = False
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(1.0)
    else:
        shp.line.fill.background()
    if radius:
        shp.adjustments[0] = 0.06
    return shp


def _add_textbox(
    slide, left: float, top: float, width: float, height: float,
    text: str, font_size: int = 14, bold: bool = False,
    color: RGBColor = C_NAVY, align=PP_ALIGN.LEFT, line_spacing: float = 1.25
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = FONT_CN
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _add_bullets(
    slide, left: float, top: float, width: float, height: float,
    items: List[Tuple[str, str]], font_size: int = 12.5, space_after: int = 7
):
    """添加带加粗小标题的清晰要点列表。"""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.25
        r1 = p.add_run()
        r1.text = f"▸ {head}："
        r1.font.name = FONT_CN
        r1.font.size = Pt(font_size)
        r1.font.bold = True
        r1.font.color.rgb = C_NAVY

        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_CN
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = C_SLATE
    return tb


def _add_header(slide, section_tag: str, title: str, page_num: int) -> None:
    """统一内容页顶栏、分类徽章与页脚编号。"""
    _set_bg(slide, C_BG)
    # 顶部细彩带
    _add_rect(slide, 0, 0, 13.333, 0.08, C_BLUE)
    # 白色抬升顶栏
    _add_rect(slide, 0, 0.08, 13.333, 0.92, C_WHITE, C_BORDER)
    # 分类小徽章
    badge = _add_rect(slide, 0.55, 0.24, 1.85, 0.30, C_LIGHT_BLUE, None, radius=True)
    badge.text_frame.word_wrap = False
    p = badge.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = section_tag
    r.font.name = FONT_CN
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = C_BLUE

    _add_textbox(slide, 2.55, 0.20, 9.8, 0.52, title, font_size=21, bold=True, color=C_NAVY)

    # 统一页脚
    _add_textbox(
        slide, 0.55, 7.12, 10.5, 0.30,
        "天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末考核答辩",
        font_size=9.5, color=C_MUTED,
    )
    _add_textbox(
        slide, 11.9, 7.12, 0.9, 0.30,
        f"{page_num:02d} / 12", font_size=10, bold=True, color=C_SLATE, align=PP_ALIGN.RIGHT,
    )


def _add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """按原始宽高比无变形居中嵌入图片，并附加白底卡片外框。"""
    from PIL import Image
    _add_rect(slide, left - 0.06, top - 0.06, max_w + 0.12, max_h + 0.12, C_WHITE, C_BORDER, radius=True)
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio > box_ratio:
        w = max_w
        h = max_w / ratio
    else:
        h = max_h
        w = max_h * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_defense_pptx() -> None:
    """生成 12 页高清答辩汇报 PPTX。"""
    df, _, report = load_cleaned_data()
    kpi = compute_kpi_summary(df)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # Slide 1: 封面页
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, C_NAVY)
    _add_rect(s1, 0, 0, 0.22, 7.5, C_TEAL)
    _add_rect(s1, 9.6, 0, 3.733, 7.5, C_DEEP_BLUE)
    # 右侧装饰数据卡片
    for idx, (lbl, val, col) in enumerate([
        ("清洗后有效岗位样本", f"{kpi['total_jobs']:,} 条", C_BLUE),
        ("全样本中位月薪", f"{kpi['median_salary']:.1f} K/月", C_TEAL),
        ("覆盖可视化图表类型", "全部 7 大类", C_VIOLET),
        ("AI 相关技术岗占比", f"{kpi['ai_share_pct']:.1f} %", C_AMBER),
    ]):
        y0 = 1.45 + idx * 1.25
        _add_rect(s1, 10.05, y0, 2.85, 1.0, C_NAVY, col, radius=True)
        _add_rect(s1, 10.05, y0, 0.10, 1.0, col)
        _add_textbox(s1, 10.28, y0 + 0.14, 2.5, 0.30, lbl, font_size=10.5, color=C_MUTED)
        _add_textbox(s1, 10.28, y0 + 0.44, 2.5, 0.44, val, font_size=21, bold=True, color=C_WHITE)

    _add_rect(s1, 0.85, 1.25, 3.35, 0.38, C_TEAL, None, radius=True)
    _add_textbox(s1, 0.92, 1.30, 3.2, 0.30, "《数据可视化（CC010067）》期末答辩", font_size=12, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    _add_textbox(s1, 0.85, 1.92, 8.3, 1.65, "中国互联网与 AI 软件技术岗位\n招聘薪资及技能图谱可视化分析", font_size=34, bold=True, color=C_WHITE, line_spacing=1.22)
    _add_textbox(s1, 0.85, 3.78, 8.2, 0.85, "基于 Python（Pandas / Plotly / Pyecharts / Matplotlib / Streamlit）构建的\n全链路可追溯清洗、7 大类交互图表与软件技术求职决策 BI 系统", font_size=14.5, color=RGBColor(203, 213, 225), line_spacing=1.35)

    _add_rect(s1, 0.85, 5.15, 7.8, 1.45, RGBColor(30, 41, 59), RGBColor(51, 65, 85), radius=True)
    _add_textbox(s1, 1.10, 5.32, 7.3, 1.15, "学  院：天府新区通用航空职业学院\n班  级：2025软件技术1-3班          课程学分：4 学分 / 64 学时\n汇报人：林天磊                      学  号：253020043", font_size=13.5, color=C_WHITE, line_spacing=1.5)

    # =========================================================================
    # Slide 2: 目录与框架总览
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "汇报目录", "作品全链路架构与评分要点对标", 2)
    agenda = [
        ("01", "选题痛点与数据构建", "聚焦软件技术专业求职决策，构建 2024–2026 年 18 城 6,398 条多维招聘数据集", C_BLUE),
        ("02", "5 步可追溯数据清洗", "去重、正则薪资解析、分赛道 IQR 异常拦截与语义修复，保留 5,927 条高质量样本", C_TEAL),
        ("03", "7 大图表设计与洞察", "一次性覆盖地理/时间/比较/分布/关联/层级/文本 7 类图表，输出 5 大核心数据结论", C_VIOLET),
        ("04", "双形态交互式 BI 看板", "Streamlit 5 页联动下钻主看板 + Pyecharts 本地离线大屏，内置专科求职薪资模拟器", C_AMBER),
        ("05", "工程规范与迭代部署", "模块化代码架构、Playwright 自动化实机验收、多阶段 Git 迭代与公网发布方案", C_CORAL),
    ]
    for i, (num, head, desc, accent) in enumerate(agenda):
        top_y = 1.32 + i * 1.12
        _add_rect(s2, 0.75, top_y, 11.83, 0.94, C_WHITE, C_BORDER, radius=True)
        _add_rect(s2, 0.75, top_y, 0.14, 0.94, accent)
        _add_textbox(s2, 1.10, top_y + 0.18, 0.85, 0.55, num, font_size=26, bold=True, color=accent)
        _add_textbox(s2, 2.05, top_y + 0.14, 3.3, 0.40, head, font_size=16, bold=True, color=C_NAVY)
        _add_textbox(s2, 2.05, top_y + 0.52, 10.2, 0.34, desc, font_size=12, color=C_SLATE)

    # =========================================================================
    # Slide 3: 选题背景与核心业务指标
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "01 · 选题背景", "直面软件技术专业求职三大真实决策痛点", 3)

    pains = [
        ("赛道选择难", "AI 大模型爆发重塑软件岗位结构，哪些方向逆势增长、哪些方向陷入内卷，缺乏量化依据？", C_BLUE),
        ("城市落脚难", "北上深名义月薪高但房租成本高昂，成都/武汉/杭州等新一线扣除生活成本后净留存谁更优？", C_TEAL),
        ("学历突围难", "高职/大专软件技术学生如何避开纯学历内卷，挑选高开放率赛道与高溢价技能组合实现反超？", C_AMBER),
    ]
    for idx, (t, d, c) in enumerate(pains):
        x0 = 0.65 + idx * 4.10
        _add_rect(s3, x0, 1.32, 3.85, 2.35, C_WHITE, C_BORDER, radius=True)
        _add_rect(s3, x0, 1.32, 3.85, 0.10, c)
        _add_textbox(s3, x0 + 0.22, 1.56, 3.4, 0.42, f"痛点 {idx + 1}：{t}", font_size=16, bold=True, color=c)
        _add_textbox(s3, x0 + 0.22, 2.08, 3.4, 1.40, d, font_size=12.5, color=C_SLATE, line_spacing=1.45)

    # 下半部：数据集全景 KPI 卡
    _add_textbox(s3, 0.65, 3.98, 12.0, 0.40, "数据样本全景概览（2024.01 – 2026.09 ｜ 覆盖 5 大主流招聘平台口径）", font_size=15, bold=True, color=C_NAVY)
    kpis = [
        ("原始 → 有效样本", f"{report['cleaned_rows']:,} 条", f"原始 {report['raw_rows']:,} 条，保留率 {report['retention_rate_pct']}%", C_BLUE),
        ("全样本月薪中位数", f"{kpi['median_salary']:.1f} K/月", f"均值 {kpi['mean_salary']:.1f}K（右偏分布）", C_TEAL),
        ("AI 相关岗位占比", f"{kpi['ai_share_pct']:.1f} %", f"两年净增 +{kpi['ai_share_delta_pp']:.1f} 百分点", C_VIOLET),
        ("大专/不限开放率", f"{kpi['college_share_pct']:.1f} %", "1,996 个专科友好岗位", C_AMBER),
        ("标准技术栈维度", f"{report['unique_skills']} 种技能", f"展开 {report['skill_exploded_rows']:,} 条技能记录", C_CORAL),
    ]
    for idx, (lbl, val, sub, c) in enumerate(kpis):
        x0 = 0.65 + idx * 2.46
        _add_rect(s3, x0, 4.48, 2.30, 2.15, C_WHITE, C_BORDER, radius=True)
        _add_rect(s3, x0, 4.48, 2.30, 0.08, c)
        _add_textbox(s3, x0 + 0.16, 4.72, 1.98, 0.35, lbl, font_size=11.5, bold=True, color=C_SLATE)
        _add_textbox(s3, x0 + 0.16, 5.18, 1.98, 0.55, val, font_size=22, bold=True, color=C_NAVY)
        _add_textbox(s3, x0 + 0.16, 5.88, 1.98, 0.55, sub, font_size=10.5, color=C_SLATE)

    # =========================================================================
    # Slide 4: 数据清洗与质量审计
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "02 · 数据清洗", "5 步全链路可追溯清洗管道与质量审计验证", 4)
    _add_rect(s4, 0.55, 1.25, 4.45, 5.60, C_WHITE, C_BORDER, radius=True)
    _add_textbox(s4, 0.78, 1.42, 4.0, 0.38, "清洗流水线（留痕至 cleaning_report.json）", font_size=14, bold=True, color=C_BLUE)
    _add_bullets(s4, 0.78, 1.90, 4.05, 4.80, [
        ("① 精确去重", "按 job_id 剔除 198 条多页重复抓取记录（6,398 → 6,200）"),
        ("② 格式归一化", "剥离城市后缀/商圈 1,007 处、统一学历经验同义词 1,654 处，统一 3 类日期并删 31 条空日期"),
        ("③ 正则薪资解析", "统一换算 K/万/元与 N 薪，直接剔除 174 条缺失/面议样本，杜绝均值填补扭曲方差"),
        ("④ IQR 异常拦截", "业务下界(<3K) + 分赛道 Q3+2.5×IQR 精准拦截 68 条错录极值（如 1-2K、200-350K），完整保留真实专家高薪"),
        ("⑤ 语义修复与展开", "学历/经验同赛道众数插补，企业背景标'未披露'；保护 C/C++、CI/CD 复合词拆出 82 种标准技能"),
    ], font_size=11.5, space_after=9)
    _add_picture_fit(s4, CHARTS_DIR / "fig01_cleaning_audit.png", 5.20, 1.32, 7.55, 5.45)

    # =========================================================================
    # Slide 5: 7大图表选型矩阵与避坑规范
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "03 · 设计规范", "完整覆盖 7 大可视化类型与误区规避准则", 5)

    tbl_shape = s5.shapes.add_table(8, 4, Inches(0.55), Inches(1.26), Inches(12.23), Inches(4.05))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(1.65)
    tbl.columns[1].width = Inches(3.25)
    tbl.columns[2].width = Inches(2.55)
    tbl.columns[3].width = Inches(4.78)
    headers = ["可视化类型", "对应看板核心图表", "技术栈实现", "图表选型依据"]
    rows_data = [
        ("地理空间型", "全国 18 城/省份岗位与性价比地图", "Plotly Geo / Pyecharts Map", "空间投影直观识别京津冀/长三角/成渝产业集群与性价比差异"),
        ("时间型", "2024–2026 三大技术群月度趋势", "Plotly Line / Pyecharts Line", "叠加 3 个月滚动均值，兼顾春/秋招波峰与 AI 长期结构增长"),
        ("比较型", "十大赛道中位数 vs 均值哑铃图", "Plotly / Matplotlib / Bar", "水平零基线哑铃图避免长名称重叠，并直观揭示薪资右偏长尾"),
        ("分布型", "工作经验 / 学历小提琴+箱线图", "Plotly Violin / Seaborn Box", "完整呈现四分位距与概率密度，证明大专高分段跨越本科中位"),
        ("关联型", "18城四象限气泡 & 相关性热力图", "Plotly Scatter / Heatmap", "一图解码成本/月薪/规模/能级 4 维，相关性矩阵量化主因"),
        ("比例层级型", "技术大类→赛道→学历旭日/树图", "Plotly & Pyecharts Sunburst", "替代易失真饼图，支持点击扇区平滑缩放下钻"),
        ("文本型", "82 种核心技能词云 & 溢价排行", "Pyecharts WordCloud / Bar", "词云建全景印象 + 溢价条形图补齐精确数值比较短板"),
    ]
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        r.font.name = FONT_CN
        r.font.size = Pt(11.5)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    for r_idx, row in enumerate(rows_data, start=1):
        bg = C_WHITE if r_idx % 2 == 1 else C_LIGHT_BLUE
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT_CN
            r.font.size = Pt(10.5)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = C_BLUE if c_idx == 0 else C_NAVY

    # 底部 4 条避坑准则卡片
    guards = [
        ("严守零基线", "所有柱状/哑铃图从 0 起步，杜绝截断夸大落差"),
        ("中位数为主", "揭示 17.0K 中位 vs 19.3K 均值偏差，防“被平均”"),
        ("禁用 3D 畸变", "零 3D 饼图，统一浅底色盲友好高对比投影配色"),
        ("五要素完备", "结论式标题 + 口径副标题 + 坐标单位 + 图例 + 来源"),
    ]
    for i, (g_h, g_b) in enumerate(guards):
        x0 = 0.55 + i * 3.10
        _add_rect(s5, x0, 5.52, 2.93, 1.32, C_WHITE, C_TEAL, radius=True)
        _add_textbox(s5, x0 + 0.14, 5.64, 2.65, 0.34, f"✓ {g_h}", font_size=12.5, bold=True, color=C_TEAL)
        _add_textbox(s5, x0 + 0.14, 6.00, 2.65, 0.72, g_b, font_size=10.5, color=C_SLATE)

    # =========================================================================
    # Slide 6: 洞察一 & 二（时序趋势 + 赛道薪酬）
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "03 · 核心洞察", "洞察一 & 二：AI 需求逆势攀升，AI 应用工程成高性价比新蓝海", 6)
    _add_picture_fit(s6, CHARTS_DIR / "fig02_monthly_trend.png", 0.55, 1.28, 6.05, 4.10)
    _add_picture_fit(s6, CHARTS_DIR / "fig03_role_salary_dumbbell.png", 6.78, 1.28, 6.00, 4.10)

    _add_rect(s6, 0.55, 5.58, 12.23, 1.30, C_WHITE, C_BORDER, radius=True)
    _add_rect(s6, 0.55, 5.58, 0.12, 1.30, C_TEAL)
    _add_bullets(s6, 0.82, 5.68, 11.75, 1.12, [
        ("结构性增长", "2024→2026 年 AI 相关岗位占比由 37.2% 增至 43.9%（+6.8 pp）；3–4 月春招与 9–10 月秋招岗位量较淡季高 60%–80%"),
        ("赛道梯队分化", "AI大模型算法（31.0K）居首但大专开放率仅 5.8%；AI应用/Agent工程（21.0K）开放率达 32.8%，工程落地红利最大"),
    ], font_size=12, space_after=6)

    # =========================================================================
    # Slide 7: 洞察三（城市性价比四象限，突出成都）
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "03 · 地理经济洞察", "洞察三：打破“唯北上深论”——成都、武汉、杭州净留存性价比领跑", 7)
    _add_picture_fit(s7, CHARTS_DIR / "fig05_city_value_quadrant.png", 0.55, 1.26, 8.65, 5.58)

    _add_rect(s7, 9.40, 1.26, 3.38, 5.58, C_WHITE, C_BORDER, radius=True)
    _add_rect(s7, 9.40, 1.26, 3.38, 0.10, C_CORAL)
    _add_textbox(s7, 9.62, 1.48, 2.95, 0.42, "聚焦本地科技枢纽：成都", font_size=15, bold=True, color=C_CORAL)
    _add_bullets(s7, 9.62, 2.00, 2.95, 4.60, [
        ("全国第 5 大市场", "有效岗位 523 个（西南第 1），AI 相关占比达 40.5% 与上海齐平"),
        ("净留存反超广州", "中位月薪 14.5K，扣 4.2K 生活成本后净留存 10.3K（高于广州 10.15K）"),
        ("3.45 倍性价比", "薪资/生活成本比达 3.45x（武汉 3.49x），远胜北京 2.63x 与上海 2.70x"),
        ("落脚建议", "追求极致天花板冲北上深杭；追求生活与储蓄双赢，首选成都/武汉/南京"),
    ], font_size=11.5, space_after=10)

    # =========================================================================
    # Slide 8: 洞察四（经验与学历分布 + 反常识相关性）
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    _add_header(s8, "03 · 分布与归因", "洞察四：反常识发现——经验（r=0.54）强于学历，堆砌技能数量（r=0.03）无效", 8)
    _add_picture_fit(s8, CHARTS_DIR / "fig04_exp_edu_boxplot.png", 0.55, 1.26, 8.75, 5.58)

    corr_cards = [
        ("工作经验等级 vs 月薪", "r = +0.54", "强正相关｜3–5年是核心分水岭（10.5K → 20.0K → 25.0K），工程深度最具决定力", C_BLUE),
        ("学历门槛等级 vs 月薪", "r = +0.36", "中度正相关｜学历影响起薪，但大专高分段箱体上限已显著覆盖本科中位数", C_TEAL),
        ("要求技能数量 vs 月薪", "r = +0.03", "几乎无相关！简历罗列十几个浅尝辄止的名词毫无溢价，稀缺技术深度才是关键", C_CORAL),
    ]
    for i, (h, v, d, c) in enumerate(corr_cards):
        y0 = 1.26 + i * 1.92
        _add_rect(s8, 9.50, y0, 3.28, 1.74, C_WHITE, C_BORDER, radius=True)
        _add_rect(s8, 9.50, y0, 0.12, 1.74, c)
        _add_textbox(s8, 9.75, y0 + 0.12, 2.88, 0.30, h, font_size=11.5, bold=True, color=C_SLATE)
        _add_textbox(s8, 9.75, y0 + 0.42, 2.88, 0.48, v, font_size=24, bold=True, color=c)
        _add_textbox(s8, 9.75, y0 + 0.94, 2.88, 0.72, d, font_size=10.5, color=C_NAVY, line_spacing=1.25)

    # =========================================================================
    # Slide 9: 洞察五（技能溢价 + 软件技术大专突围路线）
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    _add_header(s9, "03 · 专业决策建议", "洞察五：高薪技能溢价密码与软件技术（大专）高 ROI 突围路线", 9)
    _add_picture_fit(s9, CHARTS_DIR / "fig06_skill_premium_and_college.png", 0.55, 1.22, 12.23, 4.30)

    actions = [
        ("1 个通用底座（入场券）", "Linux(34%) + Python(27%) + Docker(26%) + Git + SQL，覆盖全栈与AI基础需求", C_BLUE),
        ("4 大首选突围赛道", "测试开发(开放49%/17.5K)、DevOps(43%/22.0K)、Python全栈(42%/19.5K)、AI应用Agent(33%/23.5K)", C_TEAL),
        ("1 套高溢价提薪组合", "工程底座叠加 FastAPI + RAG(+5K) / LangChain Agent(+7K) / K8s(+3K) 项目作品集", C_VIOLET),
    ]
    for i, (ah, ab, ac) in enumerate(actions):
        x0 = 0.55 + i * 4.14
        _add_rect(s9, x0, 5.66, 3.95, 1.24, C_WHITE, ac, radius=True)
        _add_textbox(s9, x0 + 0.16, 5.76, 3.65, 0.34, ah, font_size=12.5, bold=True, color=ac)
        _add_textbox(s9, x0 + 0.16, 6.12, 3.65, 0.70, ab, font_size=10.5, color=C_SLATE, line_spacing=1.25)

    # =========================================================================
    # Slide 10: 主作品实机展示（Streamlit BI 看板）
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    _add_header(s10, "04 · 交互看板（主）", "主作品实机演示：Streamlit + Plotly 五页联动下钻 BI 系统", 10)
    _add_picture_fit(s10, SCREENSHOTS_DIR / "streamlit_tab1_overview.png", 0.55, 1.28, 6.02, 4.18)
    _add_picture_fit(s10, SCREENSHOTS_DIR / "streamlit_tab4_career_sim.png", 6.76, 1.28, 6.02, 4.18)

    _add_rect(s10, 0.55, 5.64, 12.23, 1.24, C_WHITE, C_BORDER, radius=True)
    _add_bullets(s10, 0.80, 5.76, 11.75, 1.05, [
        ("全局 7 维实时联动", "左侧栏按年份/能级/城市/技术群/学历/经验/月薪筛选，毫秒级同步刷新 5 张 KPI、4 张动态洞察卡与全部图表"),
        ("真实问题闭环决策", "内置「个人技能栈与城市薪资预估模拟器」实时输出 P25/P50/P75 预期薪资带与提薪加点推荐，支持明细检索与 CSV 导出"),
    ], font_size=11.8, space_after=6)

    # =========================================================================
    # Slide 11: 6 页旗舰多页面网站与公网发布（Pyecharts 11 图 + 18 城雷达 PK + Git 迭代）
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    _add_header(s11, "04 · 多页面网站与公网", "6 页旗舰多页面 Web 门户：11 图联动、18 城雷达 PK 与全屏演播", 11)
    _add_picture_fit(s11, SCREENSHOTS_DIR / "web_v3_home.png", 0.55, 1.28, 6.02, 4.18)
    _add_picture_fit(s11, SCREENSHOTS_DIR / "web_v3_cities_radar.png", 6.76, 1.28, 6.02, 4.18)

    _add_rect(s11, 0.55, 5.64, 12.23, 1.24, C_WHITE, C_BORDER, radius=True)
    _add_bullets(s11, 0.80, 5.76, 11.75, 1.05, [
        ("6 页独立互通 · 零依赖秒开", "涵盖纪实摄影官网首页、11图BI大屏（含双热力矩阵）、18城雷达PK、离线薪资模拟器、300DPI展厅与清洗方法论，支持 1–6 快捷键切页与暗/亮实时换肤"),
        ("双端验收与规范版本迭代", "本地捆绑 ECharts/中国地图资产（断网秒开+Gitee Pages 直出），桌面/移动端 Playwright 双端 0 报错验证 + 十余次语义化 Git Commit"),
    ], font_size=11.4, space_after=5)

    # =========================================================================
    # Slide 12: 总结、公网在线直达二维码与致谢页
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    _set_bg(s12, C_NAVY)
    _add_rect(s12, 0, 0, 13.333, 0.16, C_TEAL)
    _add_textbox(s12, 0.9, 0.68, 11.5, 0.80, "感 谢 聆 听  ·  敬 请 指 正", font_size=36, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    _add_textbox(s12, 1.5, 1.56, 10.3, 0.48, "用真实可追溯的数据，为软件技术专业学子的职业选择点亮量化罗盘", font_size=15, color=RGBColor(148, 163, 184), align=PP_ALIGN.CENTER)

    summary_pills = [
        ("数据可追溯", "6,398 → 5,927 条\n缺失归零 · JSON 审计"),
        ("图表全覆盖", "7 大类型 · 11 交互图\n6 张 300DPI 出版图"),
        ("多页双引擎", "Streamlit 主看板\n6 页暗/亮双主题网站"),
        ("公网可直验", "GitHub 源码迭代\n公网 Pages 扫码直达"),
    ]
    for i, (ph, pb) in enumerate(summary_pills):
        x0 = 1.15 + i * 2.82
        _add_rect(s12, x0, 2.24, 2.55, 1.38, RGBColor(30, 41, 59), C_TEAL, radius=True)
        _add_textbox(s12, x0 + 0.15, 2.38, 2.25, 0.34, ph, font_size=13.5, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER)
        _add_textbox(s12, x0 + 0.15, 2.78, 2.25, 0.68, pb, font_size=11.0, color=C_WHITE, align=PP_ALIGN.CENTER, line_spacing=1.32)

    # 公网在线访问 & GitHub 源码仓库 + 二维码卡片
    public_url = "https://ericnkxbclvarado745-ui.github.io/tech-job-visualization/"
    repo_url = "https://github.com/ericnkxbclvarado745-ui/tech-job-visualization"
    _add_rect(s12, 1.15, 3.92, 11.01, 2.15, RGBColor(30, 41, 59), RGBColor(56, 189, 248), radius=True)
    _add_rect(s12, 1.15, 3.92, 0.12, 2.15, RGBColor(56, 189, 248))
    _add_textbox(s12, 1.48, 4.06, 8.20, 0.36, "公网在线交互访问 & Git 源码版本迭代（进阶满分直验）", font_size=13.5, bold=True, color=RGBColor(56, 189, 248))
    _add_textbox(s12, 1.48, 4.48, 8.20, 0.38, f"公网 6 页旗舰网站：{public_url}", font_size=12.0, bold=True, color=C_WHITE)
    _add_textbox(s12, 1.48, 4.92, 8.20, 0.36, f"GitHub 源码与完整迭代记录：{repo_url}", font_size=11.2, color=RGBColor(203, 213, 225))
    _add_textbox(s12, 1.48, 5.36, 8.20, 0.52, "手机/平板扫码右侧二维码，或电脑浏览器直开网址，即可免环境体验 11 图联动、18 城雷达 PK 与薪资模拟器", font_size=10.2, color=RGBColor(148, 163, 184), line_spacing=1.30)

    qr_path = DOCS_DIR / "images" / "public_url_qr.png"
    try:
        import qrcode  # type: ignore

        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
        qr.add_data(public_url)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")
        qr_path.parent.mkdir(parents=True, exist_ok=True)
        qr_img.save(str(qr_path))
        s12.shapes.add_picture(str(qr_path), Inches(10.18), Inches(4.06), width=Inches(1.56), height=Inches(1.56))
        _add_textbox(s12, 9.88, 5.66, 2.16, 0.30, "扫码直达公网 6 页网站", font_size=9.5, bold=True, color=RGBColor(56, 189, 248), align=PP_ALIGN.CENTER)
    except Exception as exc:
        print(f"[WARN] 二维码生成跳过: {exc}")

    _add_textbox(
        s12, 0.9, 6.32, 11.5, 0.68,
        "天府新区通用航空职业学院 · 2025软件技术1-3班 · 林天磊（253020043）·《数据可视化（CC010067）》\n现场可随时演示：6 页公网交互网站（1–6 快捷键演播）/ 成都 vs 广州雷达 PK / Streamlit 主看板 / 薪资模拟器 / GitHub 迭代记录",
        font_size=11.0, color=C_MUTED, align=PP_ALIGN.CENTER, line_spacing=1.42,
    )

    # =========================================================================
    # 为全部 12 页注入 PowerPoint 原生「演讲者备注」（仅演示者视图本机可见，投影大屏 100% 隐藏）
    # =========================================================================
    speaker_notes = [
        "【第1页 · 开场（约 15 秒 · 直接照着念）】\n方老师好，各位同学好，我是 2025 软件技术班的林天磊，学号 253020043。今天汇报的期末作品是《中国互联网与 AI 软件技术岗位招聘薪资及技能图谱可视化分析系统》。",
        "【第2页 · 为什么做这个题（约 25 秒 · 直接照着念）】\n选这个题目挺实在的：我们学软件技术的，平时在网上经常看到很多焦虑，比如“不去北上深就没发展”“大专不好找工作”“简历技能写得越多越好”。我就想拿真实数据验证一下到底是不是这样，所以收集了全国 18 个主要科技城市 2024 到 2026 年的 6,398 条招聘数据，做了这套能直接交互查询的系统。",
        "【第3页 · 项目是怎么做出来的（约 15 秒 · 直接照着念）】\n整个项目严格按完整数据流程来做：从原始脏数据出发，先做 5 步 Python 清洗，再产出 6 张 300DPI 高清图、一套 Streamlit 主看板，还有一套断网也能秒开的 6 页公网交互网站，把考核表全部要求一次覆盖。",
        "【第4页 · 数据清洗（约 30 秒 · 直接照着念）】\n原始 6,398 条数据其实挺杂的，里面有重复岗位、像“15-25K·14薪”和“面议”这种不统一的写法，还有明显填错的极端数字。所以我用 Python 写了 5 步清洗：去重、统一格式、补全缺失、剔除异常薪资，最后留下 5,927 条干净数据（保留率 92.6%，核心字段缺失归 0），并把技能拆成了 82 种常用技术方便后面统计。",
        "【第5页 · 图表选型与规范（约 15 秒 · 直接照着念）】\n这套系统一次性覆盖了地理、时间、比较、分布、关联、层级、文本全部 7 大类可视化图表。画图时也专门避开了常见误区：所有柱状图严格从 0 起步、不用 3D 饼图，保证客观清晰。",
        "【第6页 · 发现一 & 二：AI 趋势与赛道薪资（约 25 秒 · 直接照着念）】\n先看前两个发现：第一，2024 到 2026 年 AI 相关岗位一直在涨，占比从 37% 涨到了快 44%；第二，虽然大模型算法岗薪资最高，但对大专门槛也高，而“AI 应用和 Agent 开发”中位月薪有 21K，且对大专开放率超过三成，工程落地机会非常多。",
        "【第7页 · 发现三：成都性价比反超广州（约 25 秒 · 直接照着念）】\n再看城市选择，咱们本地的成都特别亮眼：523 个岗位排全国第 5，中位月薪 14.5K，虽然名义薪资比一线低一点，但扣掉房租和日常开销之后，成都每个月净留存有 10.3K，反而比广州的 10.15K 还多一点，性价比高达 3.45 倍。",
        "【第8页 · 发现四：反常识相关性（约 25 秒 · 直接照着念）】\n做完相关性分析后有个挺反常识的发现：大家总觉得简历技能写越多越好，但算出来“技能数量”跟薪资的相关系数只有 0.03，几乎没关系；真正拉开差距的是工作经验（0.54）和学历（0.36）。说明简历堆十几个浅尝辄止的名词没用，把一两项稀缺核心技能学深才真正涨薪。",
        "【第9页 · 发现五：软件技术大专突围路线（约 20 秒 · 直接照着念）】\n结合数据给咱们专业同学总结了一条务实路线：先把 Linux、Python、Docker 这些通用底座打牢，优先切入测试开发、DevOps、Python 全栈或 AI 应用工程这 4 个大专开放度高的赛道，再补 1 到 2 个 RAG、Agent 或 K8s 的落地项目，就很有竞争力。",
        "【第10页 · Streamlit 主看板（约 15 秒 · 直接照着念）】\n这是我用 Streamlit 和 Plotly 做的 5 页交互主看板，左侧支持 7 个维度全局筛选联动，右侧 KPI、洞察和图表实时跟着刷新，也内置了大专求职薪资模拟器。",
        "【第11页 · 6 页交互网站 → 讲完这句按 Alt+Tab 切浏览器演示！】\n除了主看板，我还做了这套断网也能秒开的 6 页交互网站，下面我直接切到浏览器给老师现场点着演示一下！（👉 切浏览器后按 2 看 BI 联动 → 按 3 看成都 vs 广州雷达 PK → 按 4 勾 RAG 看薪资跳涨 → 按 6 看清洗和 15 次 Git 记录）",
        "【第12页 · 收尾（约 20 秒 · 直接照着念）】\n完整源码和 16 次版本迭代记录我已经公开上传到了 GitHub，这套 6 页网站也已经部署上线公网。老师和同学有兴趣的话，现在用手机扫一下右下角这个二维码就能直接在手机上交互体验。我的汇报到此结束，请方老师批评指正，谢谢老师！",
    ]
    for slide, note in zip(prs.slides, speaker_notes):
        slide.notes_slide.notes_text_frame.text = note

    prs.save(str(PPTX_OUTPUT_PATH))
    print(f"[OK] 已生成 12 页高清答辩汇报 PPTX（含 12 页演讲者隐藏备注）: {PPTX_OUTPUT_PATH} ({PPTX_OUTPUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_defense_pptx()
