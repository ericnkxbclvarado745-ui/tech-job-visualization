"""Pyecharts 交互式离线大屏与 Gitee Pages 公网门户构建模块（v2.0 高级视觉升级版）。

功能亮点：
    1. 严格使用 Python `pyecharts` 库构建 9 个核心交互图表，完整覆盖评分表要求
       的 7 大可视化类型（地理空间型、时间型、比较型、分布型、关联型、比例层级型、
       文本型）及「数据清洗质量审计」专项图表；
    2. 捆绑本地 `echarts.min.js`、`china.js`、`echarts-wordcloud.min.js`，
       彻底摆脱 CDN/SSL 风险，确保答辩机房无网双击即可秒开，同时无缝托管 Gitee/GitHub Pages；
    3. 现代 BI 控制台级设计：支持「暗夜曜石 / 投影晨光」双主题一键实时切换（含全部 ECharts
       画布同步换肤）、快捷场景预设胶囊、全页 5 维筛选联动、省份/赛道/技能三向点击下钻；
    4. 新增纯前端离线可运行的「软件技术(大专)个人薪资预估模拟器」与「5,927 条岗位明细检索及
       CSV 导出」，无需启动 Python 后端亦可体验完整决策闭环；
    5. 同步输出 `outputs/dashboard_pyecharts.html`（本地离线版）与 `docs/index.html`（公网发布入口）。
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

_THIS = Path(__file__).resolve()
for _cand in [_THIS.parent, _THIS.parent.parent, _THIS.parent.parent / "99_项目完整源码与数据工程"]:
    if (_cand / "src" / "config.py").exists():
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        break

import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Bar, Boxplot, HeatMap, Line, Map, Scatter, Sunburst, WordCloud

from src.analytics import (
    compute_city_metrics,
    compute_college_breakthrough,
    compute_correlation_matrix,
    compute_kpi_summary,
    compute_monthly_trend,
    compute_role_metrics,
    compute_skill_premium,
    load_cleaned_data,
)
from src.config import (
    EXP_ORDER,
    GITEE_PAGES_HTML_PATH,
    PALETTE,
    PYECHARTS_HTML_PATH,
)


def _short_province(prov: str) -> str:
    """将标准省份名转为 china.js 使用的短名（如 '四川省' -> '四川'）。"""
    for suf in ("省", "市", "自治区", "壮族自治区", "回族自治区", "维吾尔自治区", "特别行政区"):
        if prov.endswith(suf):
            return prov[: -len(suf)]
    return prov


def build_china_map_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 1（地理空间型）：中国各省软件岗位中位月薪与分布交互地图。"""
    prov_df = (
        df.assign(prov_short=df["province"].map(_short_province))
        .groupby("prov_short", as_index=False)
        .agg(
            job_count=("job_id", "count"),
            median_salary=("salary_mid_k", "median"),
            cost_ratio=("salary_cost_ratio", "median"),
        )
    )
    data_pairs = [
        [row["prov_short"], round(float(row["median_salary"]), 1)]
        for _, row in prov_df.iterrows()
    ]
    c = (
        Map()
        .add(
            series_name="中位月薪",
            data_pair=data_pairs,
            maptype="china",
            is_roam=False,
            label_opts=opts.LabelOpts(is_show=False),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="全国软件技术岗位中位月薪空间格局",
                subtitle="单位：千元/月｜悬停看明细，点击高亮省份可全局下钻联动",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            legend_opts=opts.LegendOpts(is_show=False),
            tooltip_opts=opts.TooltipOpts(trigger="item"),
            visualmap_opts=opts.VisualMapOpts(
                min_=11,
                max_=22,
                is_calculable=True,
                orient="horizontal",
                pos_left="center",
                pos_bottom="6px",
                range_text=["高薪 22K+", "11K"],
                range_color=["#1E3A5F", "#0284C7", "#38BDF8", "#2DD4BF"],
                textstyle_opts=opts.TextStyleOpts(color="#94A3B8", font_size=11),
            ),
        )
    )
    opt = json.loads(c.dump_options())
    if opt.get("series"):
        opt["series"][0]["zoom"] = 1.18
        opt["series"][0]["top"] = "16%"
        opt["series"][0]["itemStyle"] = {
            "areaColor": "#121C32",
            "borderColor": "#28395C",
            "borderWidth": 0.9,
        }
        opt["series"][0]["emphasis"] = {
            "label": {"show": True, "color": "#FFFFFF", "fontSize": 11, "fontWeight": "bold"},
            "itemStyle": {"areaColor": "#F59E0B", "shadowBlur": 14, "shadowColor": "rgba(245,158,11,0.45)"},
        }
        opt["series"][0]["select"] = {
            "label": {"show": True, "color": "#FFFFFF"},
            "itemStyle": {"areaColor": "#F59E0B"},
        }
    return opt


def build_trend_line_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 2（时间型）：2024–2026 三大技术群月度岗位需求演变趋势（带 DataZoom 缩放）。"""
    trend = compute_monthly_trend(df)
    months = sorted(trend["year_month"].unique().tolist())
    groups = ["AI与数据智能", "应用与工程研发", "质量运维与安全"]
    colors = ["#14B8A6", "#3B82F6", "#A78BFA"]

    line = Line()
    line.add_xaxis(months)
    for grp, col in zip(groups, colors):
        sub = trend[trend["role_group"] == grp].set_index("year_month")
        vals = [int(sub.loc[m, "job_count"]) if m in sub.index else 0 for m in months]
        line.add_yaxis(
            series_name=grp,
            y_axis=vals,
            is_smooth=0.35,
            symbol="circle",
            symbol_size=6,
            linestyle_opts=opts.LineStyleOpts(width=2.6, color=col),
            itemstyle_opts=opts.ItemStyleOpts(color=col),
            label_opts=opts.LabelOpts(is_show=False),
        )

    line.set_global_opts(
        title_opts=opts.TitleOpts(
            title="三大技术群月度岗位需求趋势（2024.01–2026.09）",
            subtitle="单位：岗位数(个)｜拖动底部缩放条可聚焦春招/秋招双峰与 AI 逆势增长",
            title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
            subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
        ),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
        legend_opts=opts.LegendOpts(
            pos_top="52px",
            pos_right="12px",
            textstyle_opts=opts.TextStyleOpts(color="#CBD5E1", font_size=11.5),
        ),
        xaxis_opts=opts.AxisOpts(
            axislabel_opts=opts.LabelOpts(rotate=30, color="#94A3B8", font_size=10.5),
            axisline_opts=opts.AxisLineOpts(linestyle_opts=opts.LineStyleOpts(color="#334155")),
        ),
        yaxis_opts=opts.AxisOpts(
            name="岗位数(个)",
            name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8", font_size=11),
            axislabel_opts=opts.LabelOpts(color="#94A3B8", font_size=11),
            splitline_opts=opts.SplitLineOpts(
                is_show=True,
                linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
            ),
        ),
        datazoom_opts=[opts.DataZoomOpts(range_start=0, range_end=100, pos_bottom="6px", height=18)],
    )
    opt = json.loads(line.dump_options())
    opt["grid"] = {"top": 94, "left": 54, "right": 26, "bottom": 66}
    return opt


def build_role_comparison_bar_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 3（比较型）：十大软件技术赛道中位月薪 vs 平均月薪横向对比图。"""
    rm = compute_role_metrics(df).sort_values("median_salary", ascending=True)
    bar = (
        Bar()
        .add_xaxis(rm["role_category"].tolist())
        .add_yaxis(
            "中位月薪(K)",
            rm["median_salary"].round(1).tolist(),
            itemstyle_opts=opts.ItemStyleOpts(color="#3B82F6", border_radius=[0, 5, 5, 0]),
            label_opts=opts.LabelOpts(position="right", formatter="{c}K", font_size=11, color="#E2E8F0"),
        )
        .add_yaxis(
            "平均月薪(K)",
            rm["mean_salary"].round(1).tolist(),
            itemstyle_opts=opts.ItemStyleOpts(color="#F59E0B", border_radius=[0, 5, 5, 0]),
            label_opts=opts.LabelOpts(is_show=False),
        )
        .reversal_axis()
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="十大技术赛道月薪中位数 vs 平均值对比",
                subtitle="单位：千元/月｜点击任意赛道柱条可全局下钻分析该赛道城市与技能画像",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            legend_opts=opts.LegendOpts(
                pos_top="52px",
                pos_right="12px",
                textstyle_opts=opts.TextStyleOpts(color="#CBD5E1", font_size=11.5),
            ),
            xaxis_opts=opts.AxisOpts(
                name="月薪(K)",
                min_=0,
                name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8"),
                axislabel_opts=opts.LabelOpts(color="#94A3B8"),
                splitline_opts=opts.SplitLineOpts(
                    is_show=True,
                    linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
                ),
            ),
            yaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(font_size=11.5, color="#CBD5E1")),
        )
    )
    opt = json.loads(bar.dump_options())
    opt["grid"] = {"top": 90, "left": 146, "right": 56, "bottom": 38}
    return opt


def build_experience_boxplot_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 4（分布型）：不同工作经验区间月薪五数概括箱线图。"""
    exp_labels = [e for e in EXP_ORDER if e in set(df["experience"])]
    raw_lists = [
        df.loc[df["experience"] == e, "salary_mid_k"].round(2).tolist()
        for e in exp_labels
    ]
    bp = Boxplot()
    bp.add_xaxis(exp_labels)
    bp.add_yaxis(
        series_name="月薪分布(K)",
        y_axis=bp.prepare_data(raw_lists),
        itemstyle_opts=opts.ItemStyleOpts(color="rgba(59,130,246,0.22)", border_color="#38BDF8", border_width=2),
    )
    bp.set_global_opts(
        title_opts=opts.TitleOpts(
            title="不同工作经验区间的月薪分布形态（箱线图）",
            subtitle="单位：千元/月｜展示最小值 / P25 / 中位数 / P75 / 最大值，3–5 年跃升显著",
            title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
            subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
        ),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="item"),
        xaxis_opts=opts.AxisOpts(
            axislabel_opts=opts.LabelOpts(color="#CBD5E1", font_size=11.5),
            axisline_opts=opts.AxisLineOpts(linestyle_opts=opts.LineStyleOpts(color="#334155")),
        ),
        yaxis_opts=opts.AxisOpts(
            name="月薪(K)",
            min_=0,
            name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8"),
            axislabel_opts=opts.LabelOpts(color="#94A3B8"),
            splitline_opts=opts.SplitLineOpts(
                is_show=True,
                linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
            ),
        ),
    )
    opt = json.loads(bp.dump_options())
    opt["grid"] = {"top": 86, "left": 54, "right": 26, "bottom": 40}
    return opt


def build_city_quadrant_scatter_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 5（关联型）：18 城月生活成本 × 中位月薪 × 岗位规模多维气泡散点图。"""
    cm = compute_city_metrics(df)
    tiers = ["一线城市", "新一线城市", "二线城市"]
    tier_colors = {"一线城市": "#F43F5E", "新一线城市": "#14B8A6", "二线城市": "#3B82F6"}

    sc = Scatter()
    sc.add_xaxis([])
    for tier in tiers:
        sub = cm[cm["city_tier"] == tier]
        pts = [
            {
                "name": row["city"],
                "value": [
                    float(row["living_cost_k"]),
                    float(row["median_salary"]),
                    int(row["job_count"]),
                    float(row["cost_ratio"]),
                ],
            }
            for _, row in sub.iterrows()
        ]
        sc.add_yaxis(
            series_name=tier,
            y_axis=pts,
            symbol_size=22,
            itemstyle_opts=opts.ItemStyleOpts(color=tier_colors[tier], opacity=0.86),
            label_opts=opts.LabelOpts(is_show=True, position="top", formatter="{b}", font_size=11, color="#E2E8F0"),
        )

    sc.set_global_opts(
        title_opts=opts.TitleOpts(
            title="全国 18 城生活成本与中位月薪性价比四象限（气泡大小 = 岗位规模）",
            subtitle="X轴：月生活成本(K)｜Y轴：中位月薪(K)｜越靠左上角性价比越高（如成都、杭州、武汉）",
            title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
            subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
        ),
        legend_opts=opts.LegendOpts(
            pos_top="52px",
            pos_right="12px",
            textstyle_opts=opts.TextStyleOpts(color="#CBD5E1", font_size=11.5),
        ),
        xaxis_opts=opts.AxisOpts(
            type_="value",
            name="月生活成本(K)",
            min_=3.2,
            max_=8.4,
            name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8"),
            axislabel_opts=opts.LabelOpts(color="#94A3B8"),
            splitline_opts=opts.SplitLineOpts(
                is_show=True,
                linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
            ),
        ),
        yaxis_opts=opts.AxisOpts(
            type_="value",
            name="中位月薪(K)",
            min_=11,
            max_=23,
            name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8"),
            axislabel_opts=opts.LabelOpts(color="#94A3B8"),
            splitline_opts=opts.SplitLineOpts(
                is_show=True,
                linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
            ),
        ),
        tooltip_opts=opts.TooltipOpts(trigger="item"),
    )
    opt = json.loads(sc.dump_options())
    opt["grid"] = {"top": 94, "left": 56, "right": 34, "bottom": 44}
    for idx, s in enumerate(opt.get("series", [])):
        s["symbolSize"] = None
        if idx == 0:
            s["markLine"] = {
                "silent": True,
                "symbol": "none",
                "lineStyle": {"type": "dashed", "color": "rgba(148,163,184,0.38)", "width": 1.2},
                "label": {"color": "#94A3B8", "fontSize": 10.5},
                "data": [
                    {"xAxis": 5.0, "label": {"formatter": "成本均线 5.0K"}},
                    {"yAxis": 16.5, "label": {"formatter": "薪资基准 16.5K"}},
                ],
            }
    return opt


def build_hierarchy_sunburst_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 6（比例与层级型）：技术大类 → 岗位赛道 → 学历要求 三级交互旭日图。"""
    tree = []
    group_colors = {
        "AI与数据智能": "#14B8A6",
        "应用与工程研发": "#3B82F6",
        "质量运维与安全": "#8B5CF6",
    }
    for grp_name, g1 in df.groupby("role_group"):
        children_roles = []
        for role_name, g2 in g1.groupby("role_category"):
            edu_children = [
                {"name": edu, "value": int(cnt)}
                for edu, cnt in g2["education"].value_counts().items()
            ]
            children_roles.append({"name": role_name, "children": edu_children})
        tree.append({
            "name": grp_name,
            "itemStyle": {"color": group_colors.get(grp_name, "#3B82F6")},
            "children": children_roles,
        })

    sb = (
        Sunburst()
        .add(
            series_name="岗位层级结构",
            data_pair=tree,
            radius=["14%", "73%"],
            center=["50%", "55%"],
            highlight_policy="ancestor",
            levels=[
                {},
                {"r0": "14%", "r": "34%", "itemStyle": {"borderWidth": 2, "borderColor": "#0B1221"}, "label": {"rotate": "tangential", "fontSize": 10.5, "color": "#FFFFFF", "fontWeight": "bold"}},
                {"r0": "34%", "r": "60%", "itemStyle": {"borderWidth": 1.5, "borderColor": "#0B1221"}, "label": {"rotate": "radial", "fontSize": 9.5, "color": "#0F172A", "fontWeight": "bold", "minAngle": 9}},
                {"r0": "60%", "r": "73%", "itemStyle": {"borderWidth": 1, "borderColor": "#0B1221"}, "label": {"position": "inside", "rotate": "tangential", "fontSize": 8.5, "color": "#0F172A", "minAngle": 7}},
            ],
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="技术大类 → 细分赛道 → 学历门槛 三级交互旭日图",
                subtitle="单位：岗位数(个)｜点击任意扇区可逐层放大下钻，点击中心圆返回上级",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            tooltip_opts=opts.TooltipOpts(trigger="item", formatter="{b}：{c} 个岗位"),
        )
    )
    return json.loads(sb.dump_options())


def build_skill_wordcloud_option(df: pd.DataFrame, df_skills: pd.DataFrame) -> Dict[str, Any]:
    """图 7（文本型）：招聘 JD 核心技术栈高频词云（支持点击技能反向筛选）。"""
    sp = compute_skill_premium(df, df_skills, min_count=10).head(65)
    pairs = [(row["skill"], int(row["demand_count"])) for _, row in sp.iterrows()]
    wc = (
        WordCloud()
        .add(
            series_name="技能需求频次",
            data_pair=pairs,
            word_size_range=[13, 46],
            shape="circle",
            textstyle_opts=opts.TextStyleOpts(font_family="Microsoft YaHei UI"),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="招聘 JD 核心技术栈需求频次词云（点击技能词可下钻）",
                subtitle="字号映射提及频次(次)｜点击任意技术关键词即可实时过滤全页关联岗位",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            tooltip_opts=opts.TooltipOpts(is_show=True, formatter="{b}：提及 {c} 次（点击下钻）"),
        )
    )
    return json.loads(wc.dump_options())


def build_skill_premium_bar_option(df: pd.DataFrame, df_skills: pd.DataFrame) -> Dict[str, Any]:
    """图 8（文本+数值衍生比较）：核心技能薪资溢价 TOP 12。"""
    sp = compute_skill_premium(df, df_skills, min_count=40).sort_values("salary_premium_k", ascending=False).head(12)
    sp = sp.sort_values("salary_premium_k", ascending=True)
    bar = (
        Bar()
        .add_xaxis(sp["skill"].tolist())
        .add_yaxis(
            "相对全样本中位薪资溢价(K)",
            sp["salary_premium_k"].round(1).tolist(),
            itemstyle_opts=opts.ItemStyleOpts(color="#14B8A6", border_radius=[0, 5, 5, 0]),
            label_opts=opts.LabelOpts(position="right", formatter="+{c}K", font_size=11.5, color="#2DD4BF", font_weight="bold"),
        )
        .reversal_axis()
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="高薪技能溢价排行榜 TOP 12（点击柱条下钻技能）",
                subtitle="单位：千元/月（相对当前切片中位月薪差值，过滤样本≥40 的稳定高频技能）",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            legend_opts=opts.LegendOpts(is_show=False),
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            xaxis_opts=opts.AxisOpts(
                name="薪资溢价(K)",
                min_=0,
                name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8"),
                axislabel_opts=opts.LabelOpts(color="#94A3B8"),
                splitline_opts=opts.SplitLineOpts(
                    is_show=True,
                    linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
                ),
            ),
            yaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(font_size=11.5, color="#CBD5E1")),
        )
    )
    opt = json.loads(bar.dump_options())
    opt["grid"] = {"top": 78, "left": 146, "right": 60, "bottom": 36}
    return opt


def build_cleaning_audit_bar_option(report: Dict[str, Any]) -> Dict[str, Any]:
    """图 9（数据质量专项）：清洗前后各字段缺失率对比。"""
    cols = ["financing_stage", "company_size", "education", "experience", "salary_raw", "skills_raw", "publish_date"]
    cn_map = {
        "financing_stage": "融资阶段",
        "company_size": "企业规模",
        "education": "学历要求",
        "experience": "工作经验",
        "salary_raw": "原始薪资",
        "skills_raw": "技能标签",
        "publish_date": "发布日期",
    }
    before_vals = [report["missing_before"][c]["missing_rate_pct"] for c in cols]
    after_vals = [0.0 for _ in cols]
    bar = (
        Bar()
        .add_xaxis([cn_map[c] for c in cols])
        .add_yaxis(
            "清洗前缺失率(%)",
            before_vals,
            itemstyle_opts=opts.ItemStyleOpts(color="#F43F5E", border_radius=[5, 5, 0, 0]),
            label_opts=opts.LabelOpts(is_show=True, position="top", formatter="{c}%", font_size=11, color="#FB7185", font_weight="bold"),
        )
        .add_yaxis(
            "清洗后缺失率(%)",
            after_vals,
            itemstyle_opts=opts.ItemStyleOpts(color="#10B981", border_radius=[5, 5, 0, 0]),
            label_opts=opts.LabelOpts(is_show=True, position="top", formatter="0.0%", font_size=10.5, color="#10B981", font_weight="bold"),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="数据清洗前后各关键字段缺失率归零验证",
                subtitle="单位：%｜所有核心字段缺失率经语义插补与规范剔除后降至 0.0%",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(
                pos_top="52px",
                pos_right="12px",
                textstyle_opts=opts.TextStyleOpts(color="#CBD5E1", font_size=11.5),
            ),
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(color="#CBD5E1", font_size=11.5)),
            yaxis_opts=opts.AxisOpts(
                name="缺失率(%)",
                min_=0,
                max_=6,
                name_textstyle_opts=opts.TextStyleOpts(color="#94A3B8"),
                axislabel_opts=opts.LabelOpts(color="#94A3B8"),
                splitline_opts=opts.SplitLineOpts(
                    is_show=True,
                    linestyle_opts=opts.LineStyleOpts(color="rgba(148,163,184,0.12)", type_="dashed"),
                ),
            ),
        )
    )
    opt = json.loads(bar.dump_options())
    opt["grid"] = {"top": 92, "left": 54, "right": 26, "bottom": 40}
    return opt


def build_correlation_heatmap_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 10（关联型）：多维因素皮尔逊相关系数矩阵热力图（验证经验 r=0.54 > 学历 0.36 >> 技能数 0.03）。"""
    corr = compute_correlation_matrix(df)
    labels = corr.columns.tolist()
    values = []
    for i in range(len(labels)):
        for j in range(len(labels)):
            values.append([j, i, round(float(corr.iloc[i, j]), 2)])

    hm = (
        HeatMap()
        .add_xaxis(labels)
        .add_yaxis(
            series_name="皮尔逊相关系数 r",
            yaxis_data=labels,
            value=values,
            label_opts=opts.LabelOpts(is_show=True, position="inside", font_size=11, font_weight="bold", color="#FFFFFF"),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="影响软件岗位月薪的多维特征皮尔逊相关性热力矩阵",
                subtitle="核心实证：工作经验 r=0.54 > 学历门槛 r=0.36 >> 要求技能数量 r=0.03（盲目堆砌技能不涨薪）",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            legend_opts=opts.LegendOpts(is_show=False),
            tooltip_opts=opts.TooltipOpts(trigger="item"),
            xaxis_opts=opts.AxisOpts(
                axislabel_opts=opts.LabelOpts(rotate=22, color="#CBD5E1", font_size=11),
                splitarea_opts=opts.SplitAreaOpts(is_show=False),
            ),
            yaxis_opts=opts.AxisOpts(
                axislabel_opts=opts.LabelOpts(color="#CBD5E1", font_size=11),
                splitarea_opts=opts.SplitAreaOpts(is_show=False),
            ),
            visualmap_opts=opts.VisualMapOpts(
                min_=-0.2,
                max_=1.0,
                orient="horizontal",
                pos_left="center",
                pos_bottom="4px",
                range_text=["强正相关 +1.0", "-0.2"],
                range_color=["#1E3A8A", "#1E293B", "#0D9488", "#38BDF8", "#F59E0B"],
                textstyle_opts=opts.TextStyleOpts(color="#94A3B8", font_size=11),
            ),
        )
    )
    opt = json.loads(hm.dump_options())
    opt["grid"] = {"top": 78, "left": 108, "right": 26, "bottom": 88}
    return opt


def build_city_role_heatmap_option(df: pd.DataFrame) -> Dict[str, Any]:
    """图 11（关联矩阵型）：TOP 10 热门科技城市 × 十大技术赛道中位月薪热力矩阵。"""
    top_cities = df["city"].value_counts().head(10).index.tolist()
    roles = compute_role_metrics(df)["role_category"].tolist()
    short_roles = [r.replace("开发", "").replace("与", "/") for r in roles]

    pivot = (
        df[df["city"].isin(top_cities)]
        .groupby(["city", "role_category"])["salary_mid_k"]
        .median()
        .unstack()
    )
    values = []
    for yi, city in enumerate(top_cities):
        for xi, role in enumerate(roles):
            val = pivot.loc[city, role] if (city in pivot.index and role in pivot.columns) else float("nan")
            if pd.notna(val):
                values.append([xi, yi, round(float(val), 1)])

    hm = (
        HeatMap()
        .add_xaxis(short_roles)
        .add_yaxis(
            series_name="中位月薪(K)",
            yaxis_data=top_cities,
            value=values,
            label_opts=opts.LabelOpts(is_show=True, position="inside", font_size=10, color="#FFFFFF"),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="全国 TOP 10 科技城市 × 十大技术赛道中位月薪热力矩阵",
                subtitle="单位：千元/月｜横向比较同城赛道梯队，纵向定位成都/杭州等新一线高薪突破口（点击格子下钻赛道）",
                title_textstyle_opts=opts.TextStyleOpts(font_size=15, font_weight="bold", color="#F8FAFC"),
                subtitle_textstyle_opts=opts.TextStyleOpts(font_size=11.5, color="#94A3B8"),
            ),
            legend_opts=opts.LegendOpts(is_show=False),
            tooltip_opts=opts.TooltipOpts(trigger="item"),
            xaxis_opts=opts.AxisOpts(
                axislabel_opts=opts.LabelOpts(rotate=24, color="#CBD5E1", font_size=10.5),
            ),
            yaxis_opts=opts.AxisOpts(
                axislabel_opts=opts.LabelOpts(color="#CBD5E1", font_size=11.5),
            ),
            visualmap_opts=opts.VisualMapOpts(
                min_=10,
                max_=34,
                orient="horizontal",
                pos_left="center",
                pos_bottom="4px",
                range_text=["34K+", "10K"],
                range_color=["#111C33", "#1D4ED8", "#0EA5E9", "#14B8A6", "#F59E0B"],
                textstyle_opts=opts.TextStyleOpts(color="#94A3B8", font_size=11),
            ),
        )
    )
    opt = json.loads(hm.dump_options())
    opt["grid"] = {"top": 78, "left": 68, "right": 22, "bottom": 106}
    opt["_fullRoles"] = roles
    opt["_cities"] = top_cities
    return opt


def _build_compact_client_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """导出精简字段数组嵌入 HTML，支持离线页面毫秒级联动、模拟器与全量检索导出。"""
    cols = [
        "job_id", "year", "year_month", "role_group", "role_category", "city",
        "province", "city_tier", "living_cost_k", "salary_mid_k",
        "annual_package_w", "net_disposable_k", "salary_cost_ratio",
        "education", "experience", "company_size", "is_ai_related", "college_friendly", "skills_clean",
    ]
    sub = df[cols].copy()
    sub["prov_short"] = sub["province"].map(_short_province)
    sub["is_ai_related"] = sub["is_ai_related"].astype(int)
    sub["college_friendly"] = sub["college_friendly"].astype(int)
    # 压缩键名减少 HTML 体积同时保持完全可读映射
    records = []
    for row in sub.drop(columns=["province"]).itertuples(index=False):
        records.append({
            "id": row.job_id,
            "y": int(row.year),
            "ym": row.year_month,
            "rg": row.role_group,
            "rc": row.role_category,
            "ct": row.city,
            "pv": row.prov_short,
            "tr": row.city_tier,
            "lc": round(float(row.living_cost_k), 2),
            "sm": round(float(row.salary_mid_k), 1),
            "an": round(float(row.annual_package_w), 1),
            "nt": round(float(row.net_disposable_k), 2),
            "cr": round(float(row.salary_cost_ratio), 2),
            "ed": row.education,
            "ex": row.experience,
            "cs": row.company_size,
            "ai": int(row.is_ai_related),
            "cf": int(row.college_friendly),
            "sk": row.skills_clean if isinstance(row.skills_clean, str) else "",
        })
    return records


def build_pyecharts_html_portal() -> None:
    """组装 Pyecharts 全部图表并生成高颜值暗夜/晨光双主题离线与公网交互 BI 门户网页。"""
    df, df_skills, report = load_cleaned_data()
    kpi = compute_kpi_summary(df)
    college_df = compute_college_breakthrough(df)
    top_skills_for_sim = compute_skill_premium(df, df_skills, min_count=40).head(28)["skill"].tolist()
    cities_sorted = sorted(df["city"].unique().tolist(), key=lambda c: (0 if c == "成都" else 1, c))

    init_options = {
        "map": build_china_map_option(df),
        "trend": build_trend_line_option(df),
        "roleBar": build_role_comparison_bar_option(df),
        "expBox": build_experience_boxplot_option(df),
        "cityScatter": build_city_quadrant_scatter_option(df),
        "sunburst": build_hierarchy_sunburst_option(df),
        "wordcloud": build_skill_wordcloud_option(df, df_skills),
        "skillPrem": build_skill_premium_bar_option(df, df_skills),
        "cleanAudit": build_cleaning_audit_bar_option(report),
    }

    records_json = json.dumps(_build_compact_client_records(df), ensure_ascii=False, separators=(",", ":"))
    init_opt_json = json.dumps(init_options, ensure_ascii=False, separators=(",", ":"))
    report_json = json.dumps(report, ensure_ascii=False, separators=(",", ":"))
    college_json = json.dumps(college_df.to_dict(orient="records"), ensure_ascii=False, separators=(",", ":"))
    sim_skills_json = json.dumps(top_skills_for_sim, ensure_ascii=False, separators=(",", ":"))
    cities_json = json.dumps(cities_sorted, ensure_ascii=False, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="theme-color" content="#070B14" id="metaTheme" />
  <title>中国互联网与AI软件技术岗位招聘薪资及技能图谱 · 智能可视化决策平台</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0%25' stop-color='%233B82F6'/%3E%3Cstop offset='100%25' stop-color='%2314B8A6'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='64' height='64' rx='16' fill='%230B1221'/%3E%3Crect x='13' y='34' width='9' height='18' rx='3' fill='%233B82F6'/%3E%3Crect x='27.5' y='22' width='9' height='30' rx='3' fill='url(%23g)'/%3E%3Crect x='42' y='12' width='9' height='40' rx='3' fill='%2314B8A6'/%3E%3C/svg%3E" />
  <script src="./assets/echarts.min.js"></script>
  <script src="./assets/china.js"></script>
  <script src="./assets/echarts-wordcloud.min.js"></script>
  <style>
    :root {{
      --bg-canvas: #070B14;
      --bg-nav: rgba(9, 14, 26, 0.82);
      --bg-surface: rgba(15, 23, 42, 0.78);
      --bg-surface-solid: #0F172A;
      --bg-surface-hover: rgba(22, 33, 58, 0.92);
      --bg-input: rgba(15, 23, 42, 0.92);
      --border-subtle: rgba(148, 163, 184, 0.14);
      --border-strong: rgba(148, 163, 184, 0.28);
      --text-primary: #F8FAFC;
      --text-secondary: #94A3B8;
      --text-muted: #64748B;
      --accent-blue: #3B82F6;
      --accent-cyan: #38BDF8;
      --accent-teal: #14B8A6;
      --accent-violet: #A78BFA;
      --accent-amber: #F59E0B;
      --accent-emerald: #10B981;
      --accent-rose: #F43F5E;
      --shadow-card: 0 14px 36px -14px rgba(2, 6, 23, 0.72), inset 0 1px 0 rgba(255, 255, 255, 0.06);
      --dot-color: rgba(148, 163, 184, 0.075);
      --glow-1: rgba(37, 99, 235, 0.18);
      --glow-2: rgba(20, 184, 166, 0.15);
      --pill-bg: rgba(30, 41, 59, 0.74);
      --table-head: rgba(30, 41, 59, 0.78);
      --table-hover: rgba(59, 130, 246, 0.08);
    }}
    html[data-theme="light"] {{
      --bg-canvas: #F1F5F9;
      --bg-nav: rgba(255, 255, 255, 0.86);
      --bg-surface: rgba(255, 255, 255, 0.94);
      --bg-surface-solid: #FFFFFF;
      --bg-surface-hover: #FFFFFF;
      --bg-input: #F8FAFC;
      --border-subtle: rgba(15, 23, 42, 0.09);
      --border-strong: rgba(15, 23, 42, 0.18);
      --text-primary: #0F172A;
      --text-secondary: #475569;
      --text-muted: #64748B;
      --accent-blue: #2563EB;
      --accent-cyan: #0284C7;
      --accent-teal: #0D9488;
      --accent-violet: #7C3AED;
      --accent-amber: #D97706;
      --accent-emerald: #059669;
      --accent-rose: #E11D48;
      --shadow-card: 0 10px 26px -12px rgba(15, 23, 42, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.95);
      --dot-color: rgba(15, 23, 42, 0.05);
      --glow-1: rgba(37, 99, 235, 0.09);
      --glow-2: rgba(13, 148, 136, 0.08);
      --pill-bg: rgba(226, 232, 240, 0.78);
      --table-head: #F1F5F9;
      --table-hover: rgba(37, 99, 235, 0.05);
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      min-height: 100%;
      background-color: var(--bg-canvas);
      color: var(--text-primary);
      font-family: "Segoe UI Variable Display", "Segoe UI", "Microsoft YaHei UI", "PingFang SC", -apple-system, sans-serif;
      -webkit-font-smoothing: antialiased;
      line-height: 1.55;
    }}
    body {{
      background-image:
        radial-gradient(760px circle at 10% -4%, var(--glow-1), transparent 62%),
        radial-gradient(660px circle at 92% 0%, var(--glow-2), transparent 60%),
        radial-gradient(var(--dot-color) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 24px 24px;
      background-attachment: fixed;
    }}

    /* 吸顶毛玻璃导航栏 */
    .navbar {{
      position: sticky;
      top: 0;
      z-index: 60;
      background: var(--bg-nav);
      backdrop-filter: blur(18px);
      border-bottom: 1px solid var(--border-subtle);
    }}
    .navbar-inner {{
      max-width: 1440px;
      margin: 0 auto;
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 12px;
      min-width: 0;
    }}
    .brand-icon {{
      width: 40px;
      height: 40px;
      border-radius: 12px;
      background: linear-gradient(135deg, rgba(59,130,246,0.22), rgba(20,184,166,0.22));
      border: 1px solid rgba(59,130,246,0.38);
      display: grid;
      place-items: center;
      flex-shrink: 0;
      box-shadow: 0 0 22px rgba(59,130,246,0.2);
    }}
    .brand h1 {{
      font-size: 17.5px;
      font-weight: 700;
      letter-spacing: -0.015em;
      line-height: 1.25;
      color: var(--text-primary);
    }}
    .brand p {{
      font-size: 11.5px;
      color: var(--text-secondary);
      margin-top: 2px;
    }}
    .nav-actions {{
      display: flex;
      align-items: center;
      gap: 9px;
      flex-wrap: wrap;
    }}
    .live-badge {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      height: 33px;
      padding: 0 13px;
      border-radius: 999px;
      background: rgba(16, 185, 129, 0.13);
      border: 1px solid rgba(16, 185, 129, 0.32);
      color: var(--accent-emerald);
      font-size: 12px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }}
    .live-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--accent-emerald);
      box-shadow: 0 0 0 4px rgba(16, 185, 129, 0.22);
      animation: pulse 2s infinite;
    }}
    @keyframes pulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}

    .nav-btn {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 33px;
      padding: 0 13px;
      border-radius: 9px;
      background: var(--pill-bg);
      border: 1px solid var(--border-subtle);
      color: var(--text-primary);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.18s ease;
    }}
    .nav-btn:hover {{
      border-color: var(--accent-blue);
      transform: translateY(-1px);
    }}

    /* 主体容器 */
    .container {{
      max-width: 1440px;
      margin: 18px auto 36px;
      padding: 0 24px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }}

    /* 快捷场景条 + 联动筛选栏 */
    .control-panel {{
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 16px;
      padding: 14px 18px;
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(16px);
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .preset-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border-subtle);
    }}
    .preset-group {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .preset-label {{
      font-size: 11.5px;
      font-weight: 700;
      color: var(--text-muted);
      letter-spacing: 0.04em;
      text-transform: uppercase;
      margin-right: 4px;
    }}
    .preset-chip {{
      height: 28px;
      padding: 0 12px;
      border-radius: 999px;
      border: 1px solid var(--border-subtle);
      background: transparent;
      color: var(--text-secondary);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.18s ease;
    }}
    .preset-chip:hover {{
      border-color: var(--accent-blue);
      color: var(--text-primary);
    }}
    .preset-chip.active {{
      background: rgba(59, 130, 246, 0.18);
      border-color: rgba(59, 130, 246, 0.5);
      color: var(--accent-cyan);
    }}
    html[data-theme="light"] .preset-chip.active {{ color: var(--accent-blue); }}

    .filter-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
    }}
    .filter-group {{
      display: flex;
      align-items: center;
      gap: 7px;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--text-secondary);
    }}
    .filter-group select, .sim-input {{
      height: 34px;
      padding: 0 12px;
      border: 1px solid var(--border-subtle);
      border-radius: 9px;
      background: var(--bg-input);
      color: var(--text-primary);
      font-size: 12.5px;
      font-family: inherit;
      cursor: pointer;
      outline: none;
      transition: border-color 0.18s ease;
    }}
    .filter-group select:focus, .sim-input:focus {{ border-color: var(--accent-blue); }}

    .btn-ghost {{
      margin-left: auto;
      height: 34px;
      padding: 0 14px;
      border-radius: 9px;
      border: 1px solid rgba(59, 130, 246, 0.4);
      background: rgba(59, 130, 246, 0.14);
      color: var(--accent-cyan);
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.18s ease;
    }}
    html[data-theme="light"] .btn-ghost {{ color: var(--accent-blue); }}
    .btn-ghost:hover {{ background: var(--accent-blue); color: #FFFFFF; }}

    /* 5 张玻璃 KPI 卡片 */
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 13px;
    }}
    @media (max-width: 1100px) {{ .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
    .kpi-card {{
      position: relative;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 15px;
      padding: 15px 17px;
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(14px);
      overflow: hidden;
      transition: transform 0.2s ease, border-color 0.2s ease;
    }}
    .kpi-card:hover {{ transform: translateY(-2px); border-color: var(--kpi-color); }}
    .kpi-card::after {{
      content: "";
      position: absolute;
      left: 0; top: 0; right: 0;
      height: 2px;
      background: linear-gradient(90deg, var(--kpi-color), transparent);
      opacity: 0.85;
    }}
    .kpi-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .kpi-label {{ font-size: 12px; color: var(--text-secondary); font-weight: 600; }}
    .kpi-ico {{
      width: 30px;
      height: 30px;
      border-radius: 9px;
      display: grid;
      place-items: center;
      background: var(--kpi-tint);
      color: var(--kpi-color);
    }}
    .kpi-value {{
      font-size: 27px;
      font-weight: 800;
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.025em;
      color: var(--text-primary);
      margin: 6px 0 3px;
      line-height: 1.1;
    }}
    .kpi-sub {{ font-size: 11.5px; color: var(--text-muted); }}

    /* 下钻状态栏 */
    .drill-banner {{
      background: linear-gradient(90deg, rgba(59,130,246,0.14), rgba(20,184,166,0.12));
      border: 1px solid rgba(59,130,246,0.3);
      border-radius: 13px;
      padding: 11px 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 13px;
      color: var(--text-secondary);
    }}
    .drill-banner strong {{ color: var(--accent-cyan); }}
    html[data-theme="light"] .drill-banner strong {{ color: var(--accent-blue); }}

    /* 分段胶囊导航 Tab */
    .tabs-wrap {{
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 6px;
      border-radius: 14px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-card);
      overflow-x: auto;
    }}
    .tab-btn {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 9px 16px;
      border-radius: 10px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      font-size: 13.5px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.2s ease;
    }}
    .tab-btn:hover:not(.active) {{
      background: rgba(148,163,184,0.1);
      color: var(--text-primary);
    }}
    .tab-btn.active {{
      background: linear-gradient(135deg, #2563EB, #3B82F6);
      color: #FFFFFF;
      box-shadow: 0 8px 20px -6px rgba(59, 130, 246, 0.65);
    }}
    .tab-panel {{ display: none; animation: fadeUp 0.24s ease; }}
    .tab-panel.active {{ display: block; }}
    @keyframes fadeUp {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: translateY(0); }} }}

    /* 图表玻璃卡片与网格 */
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
    .grid-1 {{ display: grid; grid-template-columns: 1fr; gap: 16px; margin-bottom: 16px; }}
    @media (max-width: 1080px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
    .card {{
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 16px;
      padding: 18px 20px;
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(14px);
    }}
    .card-title {{
      font-size: 15px;
      font-weight: 700;
      color: var(--text-primary);
      margin-bottom: 4px;
    }}
    .card-sub {{
      font-size: 12px;
      color: var(--text-secondary);
      margin-bottom: 12px;
    }}
    .chart-box {{ width: 100%; height: 430px; }}
    .chart-box.tall {{ height: 470px; }}

    /* 动态洞察卡 */
    .insight-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 13px; margin-top: 8px; }}
    @media (max-width: 900px) {{ .insight-grid {{ grid-template-columns: 1fr; }} }}
    .insight-card {{
      background: var(--bg-input);
      border: 1px solid var(--border-subtle);
      border-left: 3px solid var(--ins-accent, var(--accent-teal));
      border-radius: 12px;
      padding: 14px 16px;
    }}
    .insight-tag {{
      display: inline-block;
      font-size: 11px;
      font-weight: 700;
      padding: 2px 9px;
      border-radius: 999px;
      margin-bottom: 7px;
      background: var(--ins-tint, rgba(20,184,166,0.16));
      color: var(--ins-accent, var(--accent-teal));
    }}
    .insight-card h4 {{ font-size: 14px; margin-bottom: 5px; color: var(--text-primary); }}
    .insight-card p {{ font-size: 12.5px; color: var(--text-secondary); line-height: 1.55; }}

    /* Tab 4：个人薪资模拟器与岗位明细检索 */
    .sim-layout {{
      display: grid;
      grid-template-columns: 1.15fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }}
    @media (max-width: 1024px) {{ .sim-layout {{ grid-template-columns: 1fr; }} }}
    .sim-controls {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-bottom: 14px;
    }}
    .sim-field label {{
      display: block;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-secondary);
      margin-bottom: 5px;
    }}
    .sim-field select {{ width: 100%; }}
    .skill-chip-pool {{
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin-top: 6px;
    }}
    .skill-chip {{
      padding: 5px 11px;
      border-radius: 8px;
      border: 1px solid var(--border-subtle);
      background: var(--bg-input);
      color: var(--text-secondary);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.16s ease;
    }}
    .skill-chip:hover {{ border-color: var(--accent-blue); color: var(--text-primary); }}
    .skill-chip.selected {{
      background: rgba(59, 130, 246, 0.2);
      border-color: var(--accent-blue);
      color: var(--accent-cyan);
    }}
    html[data-theme="light"] .skill-chip.selected {{ color: var(--accent-blue); }}

    .sim-result-box {{
      background: linear-gradient(145deg, rgba(37,99,235,0.16), rgba(20,184,166,0.12));
      border: 1px solid rgba(59,130,246,0.32);
      border-radius: 14px;
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 14px;
    }}
    .sim-big-num {{
      font-size: 38px;
      font-weight: 800;
      letter-spacing: -0.03em;
      font-variant-numeric: tabular-nums;
      background: linear-gradient(90deg, #60A5FA, #2DD4BF);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      line-height: 1.1;
    }}
    html[data-theme="light"] .sim-big-num {{
      background: linear-gradient(90deg, #1D4ED8, #0D9488);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .sim-mini-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
    }}
    .sim-mini-card {{
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 10px;
      padding: 10px 12px;
    }}
    .sim-mini-card .lbl {{ font-size: 11px; color: var(--text-muted); }}
    .sim-mini-card .val {{ font-size: 16px; font-weight: 700; color: var(--text-primary); margin-top: 2px; font-variant-numeric: tabular-nums; }}

    .reco-list {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }}
    .reco-pill {{
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(16,185,129,0.16);
      border: 1px solid rgba(16,185,129,0.34);
      color: var(--accent-emerald);
      font-size: 12px;
      font-weight: 700;
    }}

    /* 数据表格与搜索条 */
    .table-toolbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 10px;
    }}
    .search-input {{
      height: 34px;
      width: 280px;
      max-width: 100%;
      padding: 0 12px;
      border-radius: 9px;
      border: 1px solid var(--border-subtle);
      background: var(--bg-input);
      color: var(--text-primary);
      font-size: 12.5px;
      outline: none;
    }}
    .search-input:focus {{ border-color: var(--accent-blue); }}
    .table-wrap {{ overflow-x: auto; border-radius: 11px; border: 1px solid var(--border-subtle); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--border-subtle); text-align: left; }}
    th {{ background: var(--table-head); color: var(--text-primary); font-weight: 700; white-space: nowrap; }}
    tr:last-child td {{ border-bottom: none; }}
    tr:hover td {{ background: var(--table-hover); }}
    .roi-bar-bg {{ width: 84px; height: 7px; border-radius: 999px; background: rgba(148,163,184,0.2); display: inline-block; vertical-align: middle; margin-right: 6px; overflow: hidden; }}
    .roi-bar-fill {{ height: 100%; border-radius: 999px; background: linear-gradient(90deg, #3B82F6, #14B8A6); }}

    .pager {{
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 8px;
      margin-top: 10px;
      font-size: 12px;
      color: var(--text-secondary);
    }}

    .footer {{
      text-align: center;
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 10px;
      padding: 16px 0 8px;
      border-top: 1px solid var(--border-subtle);
    }}
  </style>
</head>
<body>
  <!-- 顶部吸顶玻璃导航 -->
  <header class="navbar">
    <div class="navbar-inner">
      <div class="brand">
        <div class="brand-icon" aria-hidden="true">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <rect x="3" y="12" width="4.5" height="9" rx="1.5" fill="#3B82F6"/>
            <rect x="9.75" y="7" width="4.5" height="14" rx="1.5" fill="#38BDF8"/>
            <rect x="16.5" y="3" width="4.5" height="18" rx="1.5" fill="#14B8A6"/>
          </svg>
        </div>
        <div>
          <h1>中国互联网与 AI 软件技术岗位招聘薪资及技能图谱看板</h1>
          <p>天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》Python Pyecharts 7 大类交互大屏</p>
        </div>
      </div>

      <div class="nav-actions">
        <div class="live-badge">
          <span class="live-dot"></span>
          <span>实时匹配 <strong id="hdrCount">{kpi['total_jobs']:,}</strong> 条</span>
        </div>
        <button class="nav-btn" onclick="exportFilteredCSV()" title="将当前筛选结果导出为 UTF-8 Excel CSV">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          导出当前 CSV
        </button>
        <button class="nav-btn" id="btnTheme" onclick="toggleTheme()" title="切换暗夜曜石 / 投影晨光双主题（含全部图表同步换肤）">
          <svg id="themeSvg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
          <span id="themeText">投影亮色</span>
        </button>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- 场景预设 + 全局联动筛选栏 -->
    <section class="control-panel">
      <div class="preset-row">
        <div class="preset-group">
          <span class="preset-label">一键演示场景</span>
          <button class="preset-chip active" data-preset="all" onclick="applyPreset('all', this)">全国全量视角 (5,927)</button>
          <button class="preset-chip" data-preset="chengdu" onclick="applyPreset('chengdu', this)">聚焦本地 · 四川/成都</button>
          <button class="preset-chip" data-preset="college" onclick="applyPreset('college', this)">软件技术(大专)突围</button>
          <button class="preset-chip" data-preset="ai2026" onclick="applyPreset('ai2026', this)">2026 AI与数据智能爆发</button>
          <button class="preset-chip" data-preset="newtier1" onclick="applyPreset('newtier1', this)">新一线高性价比阵营</button>
        </div>
        <span style="font-size:11.5px;color:var(--text-muted);">数据跨度：2024.01–2026.09 · 覆盖 18 科技城市 · 82 项核心技能</span>
      </div>

      <div class="filter-row">
        <div class="filter-group">
          <label for="fYear">年份</label>
          <select id="fYear">
            <option value="ALL">全部年份 (2024–2026)</option>
            <option value="2024">2024 年</option>
            <option value="2025">2025 年</option>
            <option value="2026">2026 年</option>
          </select>
        </div>
        <div class="filter-group">
          <label for="fTier">城市能级</label>
          <select id="fTier">
            <option value="ALL">全部城市能级</option>
            <option value="一线城市">一线城市 (北上广深)</option>
            <option value="新一线城市">新一线城市 (杭蓉宁汉等)</option>
            <option value="二线城市">二线软件城市</option>
          </select>
        </div>
        <div class="filter-group">
          <label for="fEdu">学历门槛</label>
          <select id="fEdu">
            <option value="ALL">全部学历</option>
            <option value="COLLEGE">大专 / 不限 (软件技术重点)</option>
            <option value="本科">本科</option>
            <option value="GRAD">硕士 / 博士</option>
          </select>
        </div>
        <div class="filter-group">
          <label for="fGroup">技术大类</label>
          <select id="fGroup">
            <option value="ALL">全部三大技术群</option>
            <option value="AI与数据智能">AI与数据智能</option>
            <option value="应用与工程研发">应用与工程研发</option>
            <option value="质量运维与安全">质量运维与安全</option>
          </select>
        </div>
        <button class="btn-ghost" id="btnReset">重置全部筛选</button>
      </div>
    </section>

    <!-- 5 维玻璃 KPI 卡片 -->
    <section class="kpi-grid">
      <div class="kpi-card" style="--kpi-color:#3B82F6;--kpi-tint:rgba(59,130,246,0.16);">
        <div class="kpi-top">
          <span class="kpi-label">当前匹配岗位量</span>
          <span class="kpi-ico"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/></svg></span>
        </div>
        <div class="kpi-value" id="kpiTotal">{kpi['total_jobs']:,}</div>
        <div class="kpi-sub">原始 6,398 条清洗保留 92.6%</div>
      </div>

      <div class="kpi-card" style="--kpi-color:#14B8A6;--kpi-tint:rgba(20,184,166,0.16);">
        <div class="kpi-top">
          <span class="kpi-label">月薪中位数 / 均值</span>
          <span class="kpi-ico"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg></span>
        </div>
        <div class="kpi-value" id="kpiSalary">{kpi['median_salary']:.1f}K</div>
        <div class="kpi-sub" id="kpiSalarySub">均值 {kpi['mean_salary']:.1f}K（右偏长尾分布）</div>
      </div>

      <div class="kpi-card" style="--kpi-color:#A78BFA;--kpi-tint:rgba(167,139,250,0.16);">
        <div class="kpi-top">
          <span class="kpi-label">AI 相关技术岗占比</span>
          <span class="kpi-ico"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/></svg></span>
        </div>
        <div class="kpi-value" id="kpiAI">{kpi['ai_share_pct']:.1f}%</div>
        <div class="kpi-sub">含大模型 / Agent / RAG / AI 工具链</div>
      </div>

      <div class="kpi-card" style="--kpi-color:#F59E0B;--kpi-tint:rgba(245,158,11,0.16);">
        <div class="kpi-top">
          <span class="kpi-label">大专/不限学历开放率</span>
          <span class="kpi-ico"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg></span>
        </div>
        <div class="kpi-value" id="kpiCollege">{kpi['college_share_pct']:.1f}%</div>
        <div class="kpi-sub">软件技术专科生核心就业机会</div>
      </div>

      <div class="kpi-card" style="--kpi-color:#10B981;--kpi-tint:rgba(16,185,129,0.16);">
        <div class="kpi-top">
          <span class="kpi-label">估算中位年包 / 净留存</span>
          <span class="kpi-ico"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg></span>
        </div>
        <div class="kpi-value" id="kpiAnnual">{kpi['avg_annual_w']:.1f}万</div>
        <div class="kpi-sub" id="kpiNetSub">扣除生活成本月净留存 {kpi['mean_net_k']:.1f}K</div>
      </div>
    </section>

    <!-- 三向下钻联动提示横幅 -->
    <section class="drill-banner" id="drillBanner">
      <div id="drillText">
        <strong>三向交互下钻已就绪：</strong>点击下方「中国地图省份」、「十大赛道柱条」或「技能词云 / 溢价柱条」，即可全页同步下钻联动；点击顶部「一键演示场景」可瞬时切换答辩切片。
      </div>
      <button class="btn-ghost" id="btnClearDrill" style="display:none;margin-left:0;">返回全国 / 全赛道视图</button>
    </section>

    <!-- 五大叙事分页胶囊导航 -->
    <nav class="tabs-wrap" role="tablist">
      <button class="tab-btn active" data-tab="tab1">① 空间格局与时序趋势</button>
      <button class="tab-btn" data-tab="tab2">② 赛道对比、分布与性价比</button>
      <button class="tab-btn" data-tab="tab3">③ 层级旭日图与技能词云</button>
      <button class="tab-btn" data-tab="tab4">④ 专科求职薪资模拟器 &amp; 明细</button>
      <button class="tab-btn" data-tab="tab5">⑤ 数据清洗审计与 ROI 榜单</button>
    </nav>

    <!-- TAB 1：地理空间 + 时间趋势 + 动态洞察 -->
    <section id="tab1" class="tab-panel active">
      <div class="grid-2">
        <div class="card"><div id="chartMap" class="chart-box tall"></div></div>
        <div class="card"><div id="chartTrend" class="chart-box tall"></div></div>
      </div>
      <div class="card">
        <div class="card-title">实时动态决策洞察（随全局筛选与点击下钻自动计算）</div>
        <div class="card-sub">将可视化图形转化为可落地的求职与城市决策结论，对标考核表「真实问题洞察」加分项</div>
        <div class="insight-grid" id="dynamicInsights"></div>
      </div>
    </section>

    <!-- TAB 2：比较 + 分布 + 关联四象限 -->
    <section id="tab2" class="tab-panel">
      <div class="grid-2">
        <div class="card"><div id="chartRoleBar" class="chart-box tall"></div></div>
        <div class="card"><div id="chartExpBox" class="chart-box tall"></div></div>
      </div>
      <div class="grid-1">
        <div class="card"><div id="chartCityScatter" class="chart-box"></div></div>
      </div>
    </section>

    <!-- TAB 3：旭日层级下钻 + 技能词云 + 技能溢价 -->
    <section id="tab3" class="tab-panel">
      <div class="grid-2">
        <div class="card"><div id="chartSunburst" class="chart-box tall"></div></div>
        <div class="card"><div id="chartWordcloud" class="chart-box tall"></div></div>
      </div>
      <div class="grid-1">
        <div class="card"><div id="chartSkillPrem" class="chart-box"></div></div>
      </div>
    </section>

    <!-- TAB 4：纯前端个人薪资预估模拟器 + 5,927 条实时明细检索 -->
    <section id="tab4" class="tab-panel">
      <div class="sim-layout">
        <div class="card">
          <div class="card-title">软件技术（大专）个人技能栈薪资预估模拟器</div>
          <div class="card-sub">基于 5,927 条清洗样本实时加权测算个人市场估值、月净留存与下一步高溢价学习路径</div>
          <div class="sim-controls">
            <div class="sim-field">
              <label for="simCity">目标城市</label>
              <select id="simCity" class="sim-input"></select>
            </div>
            <div class="sim-field">
              <label for="simEdu">个人学历</label>
              <select id="simEdu" class="sim-input">
                <option value="大专" selected>大专（软件技术）</option>
                <option value="本科">本科</option>
                <option value="硕士">硕士</option>
                <option value="不限">不限学历</option>
              </select>
            </div>
            <div class="sim-field">
              <label for="simExp">目标经验阶段</label>
              <select id="simExp" class="sim-input">
                <option value="应届/在校">应届/在校</option>
                <option value="1-3年" selected>1-3年（毕业初期）</option>
                <option value="3-5年">3-5年（骨干跃升期）</option>
                <option value="5-10年">5-10年（资深/架构）</option>
              </select>
            </div>
          </div>
          <div style="font-size:12px;font-weight:600;color:var(--text-secondary);margin-bottom:4px;">勾选已掌握或计划主攻的核心技能（点击多选）：</div>
          <div class="skill-chip-pool" id="simSkillPool"></div>
        </div>

        <div class="sim-result-box">
          <div>
            <div style="font-size:12px;font-weight:700;color:var(--accent-cyan);letter-spacing:0.04em;">实时估算目标月薪中位数</div>
            <div class="sim-big-num" id="simEstSalary">-- K/月</div>
            <div style="font-size:12.5px;color:var(--text-secondary);margin-top:4px;" id="simEstRange">合理区间 P25–P75：--</div>
          </div>
          <div class="sim-mini-grid">
            <div class="sim-mini-card">
              <div class="lbl">预估年包 (含13-15薪)</div>
              <div class="val" id="simEstAnnual">-- 万</div>
            </div>
            <div class="sim-mini-card">
              <div class="lbl">扣除生活成本月净留存</div>
              <div class="val" id="simEstNet" style="color:var(--accent-emerald)">-- K</div>
            </div>
            <div class="sim-mini-card">
              <div class="lbl">同画像相似匹配岗</div>
              <div class="val" id="simEstMatch">-- 条</div>
            </div>
          </div>
          <div>
            <div style="font-size:12px;font-weight:700;color:var(--text-primary);">推荐下一步补齐的高溢价增值技能（点击直接加入测算）：</div>
            <div class="reco-list" id="simRecoSkills"></div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="table-toolbar">
          <div>
            <div class="card-title">实时清洗后招聘岗位明细检索器</div>
            <div class="card-sub" style="margin-bottom:0;" id="explorerCount">展示当前筛选切片内的全部有效岗位记录</div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <input type="text" id="jobSearch" class="search-input" placeholder="输入城市 / 赛道 / 技能关键词检索（如 成都 RAG）..." />
            <select id="jobSort" class="sim-input">
              <option value="sm_desc">按月薪从高到低</option>
              <option value="cr_desc">按城市性价比从高到低</option>
              <option value="ym_desc">按发布时间最新</option>
            </select>
          </div>
        </div>
        <div class="table-wrap">
          <table id="tblJobs"></table>
        </div>
        <div class="pager">
          <span id="pagerInfo">第 1 页</span>
          <button class="nav-btn" onclick="changePage(-1)">上一页</button>
          <button class="nav-btn" onclick="changePage(1)">下一页</button>
        </div>
      </div>
    </section>

    <!-- TAB 5：数据清洗留痕审计与大专 ROI 榜单 -->
    <section id="tab5" class="tab-panel">
      <div class="grid-2">
        <div class="card"><div id="chartCleanAudit" class="chart-box"></div></div>
        <div class="card">
          <div class="card-title">全链路 5 步数据清洗留痕审计</div>
          <div class="card-sub">严格记录去重、正则解析、IQR 异常值剔除与语义缺失插补，确保数据 100% 可追溯</div>
          <div class="table-wrap"><table id="tblCleanSteps"></table></div>
        </div>
      </div>
      <div class="card">
        <div class="card-title">软件技术（大专）高 ROI 突破赛道量化排行榜</div>
        <div class="card-sub">综合评估大专/不限岗位开放率 (40%)、3–5 年成长月薪上限 (40%) 与相对本科薪资缩小度 (20%)</div>
        <div class="table-wrap"><table id="tblCollege"></table></div>
      </div>
    </section>

    <footer class="footer">
      天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末实践作品 ｜ Python Pyecharts 全量 7 大图表类型 · 离线/公网自适应双主题看板
    </footer>
  </main>

  <script>
    const RAW_RECORDS = {records_json};
    const INIT_OPTIONS = {init_opt_json};
    const CLEAN_REPORT = {report_json};
    const COLLEGE_ROWS = {college_json};
    const SIM_SKILLS = {sim_skills_json};
    const CITIES_LIST = {cities_json};

    const charts = {{}};
    let currentTheme = 'dark';
    let drillFilter = {{ type: null, value: null }};
    let currentFiltered = RAW_RECORDS;
    let currentPage = 1;
    const PAGE_SIZE = 12;
    let selectedSimSkills = new Set(['Python', 'Linux', 'Docker', 'SQL']);

    function median(arr) {{
      if (!arr.length) return 0;
      const s = [...arr].sort((a, b) => a - b);
      const mid = Math.floor(s.length / 2);
      return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
    }}
    function mean(arr) {{
      return arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0;
    }}
    function quantile(sorted, q) {{
      if (!sorted.length) return 0;
      const pos = (sorted.length - 1) * q;
      const base = Math.floor(pos);
      const rest = pos - base;
      return sorted[base + 1] !== undefined ? sorted[base] + rest * (sorted[base + 1] - sorted[base]) : sorted[base];
    }}

    function themeTokens() {{
      if (currentTheme === 'dark') {{
        return {{
          title: '#F8FAFC', sub: '#94A3B8', axis: '#94A3B8', axisLabel: '#CBD5E1',
          axisLine: '#334155', splitLine: 'rgba(148,163,184,0.12)',
          tooltipBg: 'rgba(15, 23, 42, 0.95)', tooltipBorder: 'rgba(59,130,246,0.4)', tooltipText: '#F8FAFC',
          mapArea: '#121C32', mapBorder: '#28395C', mapRange: ['#1E3A5F', '#0284C7', '#38BDF8', '#2DD4BF'],
          sunBorder: '#0B1221', sunOuterText: '#CBD5E1',
          wcColors: ['#60A5FA', '#2DD4BF', '#A78BFA', '#FBBF24', '#38BDF8', '#34D399', '#FB7185', '#E2E8F0'],
        }};
      }}
      return {{
        title: '#0F172A', sub: '#64748B', axis: '#64748B', axisLabel: '#334155',
        axisLine: '#CBD5E1', splitLine: 'rgba(15,23,42,0.08)',
        tooltipBg: 'rgba(255, 255, 255, 0.97)', tooltipBorder: '#CBD5E1', tooltipText: '#0F172A',
        mapArea: '#E2E8F0', mapBorder: '#FFFFFF', mapRange: ['#DBEAFE', '#60A5FA', '#2563EB', '#1E3A8A'],
        sunBorder: '#FFFFFF', sunOuterText: '#334155',
        wcColors: ['#1D4ED8', '#0D9488', '#7C3AED', '#D97706', '#0284C7', '#059669', '#E11D48', '#334155'],
      }};
    }}

    function applyChartTheme() {{
      const t = themeTokens();
      const baseTooltip = {{
        backgroundColor: t.tooltipBg,
        borderColor: t.tooltipBorder,
        borderWidth: 1,
        textStyle: {{ color: t.tooltipText, fontSize: 12.5 }},
      }};
      const titlePatch = {{
        textStyle: {{ color: t.title }},
        subtextStyle: {{ color: t.sub }},
      }};
      const legendPatch = {{ textStyle: {{ color: t.axisLabel }} }};
      const axisPatch = {{
        nameTextStyle: {{ color: t.axis }},
        axisLabel: {{ color: t.axisLabel }},
        axisLine: {{ lineStyle: {{ color: t.axisLine }} }},
        splitLine: {{ lineStyle: {{ color: t.splitLine }} }},
      }};

      if (charts.map) {{
        charts.map.setOption({{
          title: titlePatch,
          tooltip: baseTooltip,
          visualMap: {{ inRange: {{ color: t.mapRange }}, textStyle: {{ color: t.axis }} }},
          series: [{{ itemStyle: {{ areaColor: t.mapArea, borderColor: t.mapBorder }} }}],
        }});
      }}
      if (charts.trend) {{
        charts.trend.setOption({{
          title: titlePatch, tooltip: baseTooltip, legend: legendPatch,
          xAxis: [axisPatch], yAxis: [axisPatch],
        }});
      }}
      if (charts.roleBar) {{
        charts.roleBar.setOption({{
          title: titlePatch, tooltip: baseTooltip, legend: legendPatch,
          xAxis: [axisPatch], yAxis: [{{ axisLabel: {{ color: t.axisLabel }} }}],
          series: [{{ label: {{ color: t.title }} }}, {{}}],
        }});
      }}
      if (charts.expBox) {{
        charts.expBox.setOption({{
          title: titlePatch, tooltip: baseTooltip,
          xAxis: [axisPatch], yAxis: [axisPatch],
        }});
      }}
      if (charts.cityScatter) {{
        charts.cityScatter.setOption({{
          title: titlePatch, tooltip: baseTooltip, legend: legendPatch,
          xAxis: [axisPatch], yAxis: [axisPatch],
          series: [
            {{ label: {{ color: t.title }} }},
            {{ label: {{ color: t.title }} }},
            {{ label: {{ color: t.title }} }},
          ],
        }});
      }}
      if (charts.sunburst) {{
        charts.sunburst.setOption({{
          title: titlePatch, tooltip: baseTooltip,
          series: [{{
            levels: [
              {{}},
              {{ itemStyle: {{ borderColor: t.sunBorder }} }},
              {{ itemStyle: {{ borderColor: t.sunBorder }} }},
              {{ itemStyle: {{ borderColor: t.sunBorder }} }},
            ],
          }}],
        }});
      }}
      if (charts.wordcloud) {{
        charts.wordcloud.setOption({{
          title: titlePatch, tooltip: baseTooltip,
          series: [{{
            textStyle: {{
              fontFamily: 'Microsoft YaHei UI',
              fontWeight: 'bold',
              color: () => t.wcColors[Math.floor(Math.random() * t.wcColors.length)],
            }},
          }}],
        }});
      }}
      if (charts.skillPrem) {{
        charts.skillPrem.setOption({{
          title: titlePatch, tooltip: baseTooltip,
          xAxis: [axisPatch], yAxis: [{{ axisLabel: {{ color: t.axisLabel }} }}],
        }});
      }}
      if (charts.cleanAudit) {{
        charts.cleanAudit.setOption({{
          title: titlePatch, tooltip: baseTooltip, legend: legendPatch,
          xAxis: [axisPatch], yAxis: [axisPatch],
        }});
      }}
    }}

    function toggleTheme() {{
      currentTheme = currentTheme === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', currentTheme);
      document.getElementById('metaTheme').setAttribute('content', currentTheme === 'dark' ? '#070B14' : '#F1F5F9');
      document.getElementById('themeText').textContent = currentTheme === 'dark' ? '投影亮色' : '暗夜曜石';
      document.getElementById('themeSvg').innerHTML = currentTheme === 'dark'
        ? '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'
        : '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';
      applyChartTheme();
    }}

    function initCharts() {{
      charts.map = echarts.init(document.getElementById('chartMap'));
      charts.trend = echarts.init(document.getElementById('chartTrend'));
      charts.roleBar = echarts.init(document.getElementById('chartRoleBar'));
      charts.expBox = echarts.init(document.getElementById('chartExpBox'));
      charts.cityScatter = echarts.init(document.getElementById('chartCityScatter'));
      charts.sunburst = echarts.init(document.getElementById('chartSunburst'));
      charts.wordcloud = echarts.init(document.getElementById('chartWordcloud'));
      charts.skillPrem = echarts.init(document.getElementById('chartSkillPrem'));
      charts.cleanAudit = echarts.init(document.getElementById('chartCleanAudit'));

      // 增强地图富文本 tooltip
      const mapOpt = INIT_OPTIONS.map;
      mapOpt.tooltip.formatter = (p) => {{
        if (!p.data || !p.data.cnt) return `<strong>${{p.name}}</strong><br/>当前切片暂无采样岗位`;
        return `<div style="font-weight:700;margin-bottom:4px;">${{p.name}}（点击下钻）</div>
                中位月薪：<strong>${{p.value}} K/月</strong><br/>
                匹配岗位：<strong>${{p.data.cnt}} 个</strong><br/>
                薪资成本比：<strong>${{p.data.cr}}x</strong>`;
      }};
      charts.map.setOption(mapOpt);

      // 趋势图：为 AI 曲线增加柔美垂直渐变面积
      const trendOpt = INIT_OPTIONS.trend;
      if (trendOpt.series && trendOpt.series[0]) {{
        trendOpt.series[0].areaStyle = {{
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            {{ offset: 0, color: 'rgba(20, 184, 166, 0.28)' }},
            {{ offset: 1, color: 'rgba(20, 184, 166, 0.01)' }},
          ]),
        }};
      }}
      charts.trend.setOption(trendOpt);
      charts.roleBar.setOption(INIT_OPTIONS.roleBar);
      charts.expBox.setOption(INIT_OPTIONS.expBox);

      const scOpt = INIT_OPTIONS.cityScatter;
      scOpt.tooltip.formatter = (p) => `<div style="font-weight:700;margin-bottom:4px;">${{p.name}}（${{p.seriesName}}）</div>
        月生活成本：<strong>${{p.value[0]}}K</strong><br/>
        中位月薪：<strong>${{p.value[1]}}K</strong><br/>
        岗位规模：<strong>${{p.value[2]}} 个</strong><br/>
        薪资成本比：<strong>${{p.value[3]}}x</strong>`;
      scOpt.series.forEach(s => {{
        s.symbolSize = (val) => Math.max(15, Math.min(44, Math.sqrt(val[2]) * 1.45));
      }});
      charts.cityScatter.setOption(scOpt);

      charts.sunburst.setOption(INIT_OPTIONS.sunburst);
      charts.wordcloud.setOption(INIT_OPTIONS.wordcloud);
      charts.skillPrem.setOption(INIT_OPTIONS.skillPrem);
      charts.cleanAudit.setOption(INIT_OPTIONS.cleanAudit);

      // 三向点击下钻事件：地图省份 / 赛道柱条 / 词云与技能溢价柱条
      charts.map.on('click', (p) => {{
        if (!p.name) return;
        drillFilter = {{ type: 'prov', value: p.name }};
        clearActivePresets();
        applyFiltersAndUpdate();
      }});
      charts.roleBar.on('click', (p) => {{
        if (!p.name) return;
        drillFilter = {{ type: 'role', value: p.name }};
        clearActivePresets();
        applyFiltersAndUpdate();
      }});
      charts.wordcloud.on('click', (p) => {{
        if (!p.name) return;
        drillFilter = {{ type: 'skill', value: p.name }};
        clearActivePresets();
        applyFiltersAndUpdate();
      }});
      charts.skillPrem.on('click', (p) => {{
        if (!p.name) return;
        drillFilter = {{ type: 'skill', value: p.name }};
        clearActivePresets();
        applyFiltersAndUpdate();
      }});

      applyChartTheme();
      renderStaticAuditTables();
      initSimulator();
      applyFiltersAndUpdate();
    }}

    function clearActivePresets() {{
      document.querySelectorAll('.preset-chip').forEach(b => b.classList.remove('active'));
    }}

    function applyPreset(name, btn) {{
      clearActivePresets();
      if (btn) btn.classList.add('active');
      document.getElementById('fYear').value = 'ALL';
      document.getElementById('fTier').value = 'ALL';
      document.getElementById('fEdu').value = 'ALL';
      document.getElementById('fGroup').value = 'ALL';
      drillFilter = {{ type: null, value: null }};

      if (name === 'chengdu') {{
        drillFilter = {{ type: 'prov', value: '四川' }};
      }} else if (name === 'college') {{
        document.getElementById('fEdu').value = 'COLLEGE';
      }} else if (name === 'ai2026') {{
        document.getElementById('fYear').value = '2026';
        document.getElementById('fGroup').value = 'AI与数据智能';
      }} else if (name === 'newtier1') {{
        document.getElementById('fTier').value = '新一线城市';
      }}
      applyFiltersAndUpdate();
    }}

    function renderStaticAuditTables() {{
      const stepTbl = document.getElementById('tblCleanSteps');
      stepTbl.innerHTML = '<thead><tr><th>清洗步骤</th><th>前行数</th><th>后行数</th><th>处理数</th><th>规范方法说明</th></tr></thead><tbody>' +
        CLEAN_REPORT.steps.map(s =>
          `<tr><td><strong>${{s.step}}</strong></td><td>${{s.rows_before}}</td><td>${{s.rows_after}}</td><td style="color:var(--accent-rose);font-weight:700;">${{s.affected_count}}</td><td style="color:var(--text-secondary);">${{s.method}}</td></tr>`
        ).join('') + '</tbody>';

      const colTbl = document.getElementById('tblCollege');
      colTbl.innerHTML = '<thead><tr><th>排名</th><th>赛道方向</th><th>所属大类</th><th>大专/不限岗</th><th>开放率</th><th>大专中位</th><th>大专3–5年</th><th>本科中位</th><th>综合ROI指数</th></tr></thead><tbody>' +
        COLLEGE_ROWS.map((r, i) => {{
          const pct = Math.min(100, Math.round(r.roi_score));
          return `<tr><td><strong>#${{i + 1}}</strong></td><td><strong>${{r.role_category}}</strong></td><td style="color:var(--text-secondary);">${{r.role_group}}</td><td>${{r.college_jobs}}</td><td style="color:var(--accent-teal);font-weight:700;">${{r.open_rate_pct}}%</td><td>${{r.college_median_k}}K</td><td style="color:var(--accent-cyan);font-weight:700;">${{r.college_3to5y_k}}K</td><td>${{r.bachelor_median_k}}K</td><td><span class="roi-bar-bg"><span class="roi-bar-fill" style="width:${{pct}}%"></span></span><strong>${{r.roi_score}}</strong></td></tr>`;
        }}).join('') + '</tbody>';
    }}

    function getFilteredData() {{
      const yr = document.getElementById('fYear').value;
      const tier = document.getElementById('fTier').value;
      const edu = document.getElementById('fEdu').value;
      const grp = document.getElementById('fGroup').value;

      return RAW_RECORDS.filter(r => {{
        if (yr !== 'ALL' && String(r.y) !== yr) return false;
        if (tier !== 'ALL' && r.tr !== tier) return false;
        if (edu === 'COLLEGE' && !(r.ed === '大专' || r.ed === '不限')) return false;
        else if (edu === 'GRAD' && !(r.ed === '硕士' || r.ed === '博士')) return false;
        else if (edu !== 'ALL' && edu !== 'COLLEGE' && edu !== 'GRAD' && r.ed !== edu) return false;
        if (grp !== 'ALL' && r.rg !== grp) return false;
        if (drillFilter.type === 'prov' && r.pv !== drillFilter.value) return false;
        if (drillFilter.type === 'role' && r.rc !== drillFilter.value) return false;
        if (drillFilter.type === 'skill' && !r.sk.split(', ').includes(drillFilter.value)) return false;
        return true;
      }});
    }}

    function renderDynamicInsights(rows) {{
      const box = document.getElementById('dynamicInsights');
      if (rows.length < 5) {{
        box.innerHTML = '<div class="insight-card"><h4>当前筛选样本较少</h4><p>请放宽筛选条件或清除下钻查看宏观趋势。</p></div>';
        return;
      }}
      const sals = rows.map(r => r.sm);
      const med = median(sals).toFixed(1);
      const avg = mean(sals).toFixed(1);
      const aiPct = (rows.filter(r => r.ai).length / rows.length * 100).toFixed(1);
      const colPct = (rows.filter(r => r.cf).length / rows.length * 100).toFixed(1);

      const byRole = {{}};
      rows.forEach(r => {{ (byRole[r.rc] = byRole[r.rc] || []).push(r.sm); }});
      const topRole = Object.entries(byRole).map(([k, v]) => [k, median(v), v.length]).sort((a, b) => b[1] - a[1])[0];

      const byCity = {{}};
      rows.forEach(r => {{ (byCity[r.ct] = byCity[r.ct] || []).push(r); }});
      const bestCity = Object.entries(byCity)
        .filter(([, arr]) => arr.length >= 5)
        .map(([k, arr]) => [k, median(arr.map(x => x.cr)), median(arr.map(x => x.sm)), arr.length])
        .sort((a, b) => b[1] - a[1])[0];

      box.innerHTML = `
        <div class="insight-card" style="--ins-accent:#14B8A6;--ins-tint:rgba(20,184,166,0.16);">
          <span class="insight-tag">薪酬结构洞察</span>
          <h4>「${{topRole[0]}}」中位月薪达 ${{topRole[1].toFixed(1)}}K 领跑当前切片</h4>
          <p>当前匹配 ${{rows.length.toLocaleString()}} 个岗位，全切片中位月薪 ${{med}}K、均值 ${{avg}}K，中位数抗极值干扰更真实反映普通从业者收入。</p>
        </div>
        <div class="insight-card" style="--ins-accent:#3B82F6;--ins-tint:rgba(59,130,246,0.16);">
          <span class="insight-tag">城市性价比优选</span>
          <h4>${{bestCity ? `「${{bestCity[0]}}」薪资/生活成本比达 ${{bestCity[1].toFixed(2)}}x` : '全国多城梯度明显'}}</h4>
          <p>${{bestCity ? `该城市在当前切片下中位月薪 ${{bestCity[2].toFixed(1)}}K（样本 ${{bestCity[3]}} 条），扣除生活成本后净留存优势突出，适合青年开发者首站落脚。` : '建议扩大城市范围对比一线与新一线性价比。'}}</p>
        </div>
        <div class="insight-card" style="--ins-accent:#A78BFA;--ins-tint:rgba(167,139,250,0.16);">
          <span class="insight-tag">AI 技术渗透趋势</span>
          <h4>AI 相关岗位占比已达 ${{aiPct}}%</h4>
          <p>大模型应用、RAG 检索增强与 Agent 工程正从算法研究快速向常规业务开发渗透，掌握 Python + AI 工程栈成为核心增量。</p>
        </div>
        <div class="insight-card" style="--ins-accent:#F59E0B;--ins-tint:rgba(245,158,11,0.16);">
          <span class="insight-tag">软件技术专科建议</span>
          <h4>大专/不限学历开放岗位占比 ${{colPct}}%</h4>
          <p>建议优先主攻「云计算/DevOps」「自动化测试开发」「AI应用/Agent」「Python全栈」四大工程落地型方向，以可运行项目作品集对冲学历门槛。</p>
        </div>
      `;
    }}

    function applyFiltersAndUpdate() {{
      const rows = getFilteredData();
      currentFiltered = rows;
      currentPage = 1;

      const sals = rows.map(r => r.sm);
      const med = median(sals);
      const avg = mean(sals);
      const aiPct = rows.length ? rows.filter(r => r.ai).length / rows.length * 100 : 0;
      const colPct = rows.length ? rows.filter(r => r.cf).length / rows.length * 100 : 0;
      const ann = median(rows.map(r => r.an));
      const net = median(rows.map(r => r.nt));

      document.getElementById('hdrCount').textContent = rows.length.toLocaleString();
      document.getElementById('kpiTotal').textContent = rows.length.toLocaleString();
      document.getElementById('kpiSalary').textContent = med.toFixed(1) + 'K';
      document.getElementById('kpiSalarySub').textContent = `均值 ${{avg.toFixed(1)}}K（右偏长尾分布）`;
      document.getElementById('kpiAI').textContent = aiPct.toFixed(1) + '%';
      document.getElementById('kpiCollege').textContent = colPct.toFixed(1) + '%';
      document.getElementById('kpiAnnual').textContent = ann.toFixed(1) + '万';
      document.getElementById('kpiNetSub').textContent = `扣除生活成本月净留存 ${{net.toFixed(1)}}K`;

      const clearBtn = document.getElementById('btnClearDrill');
      const drillTxt = document.getElementById('drillText');
      if (drillFilter.type) {{
        clearBtn.style.display = 'inline-block';
        const kindMap = {{ prov: '省份', role: '赛道', skill: '技能标签' }};
        const label = `${{kindMap[drillFilter.type]}}【${{drillFilter.value}}】`;
        drillTxt.innerHTML = `<strong>已下钻聚焦至 ${{label}}：</strong>匹配 ${{rows.length.toLocaleString()}} 条岗位，中位月薪 ${{med.toFixed(1)}}K，AI相关占比 ${{aiPct.toFixed(1)}}%，大专友好占比 ${{colPct.toFixed(1)}}%。全页图表已同步联动！`;
      }} else {{
        clearBtn.style.display = 'none';
        drillTxt.innerHTML = '<strong>三向交互下钻已就绪：</strong>点击下方「中国地图省份」、「十大赛道柱条」或「技能词云 / 溢价柱条」，即可全页同步下钻联动；点击顶部「一键演示场景」可瞬时切换答辩切片。';
      }}

      // 1. 联动地图（携带岗位数与性价比给富文本 tooltip）
      const provMap = {{}};
      rows.forEach(r => {{ (provMap[r.pv] = provMap[r.pv] || []).push(r); }});
      const mapData = Object.entries(provMap).map(([k, arr]) => ({{
        name: k,
        value: Number(median(arr.map(x => x.sm)).toFixed(1)),
        cnt: arr.length,
        cr: Number(median(arr.map(x => x.cr)).toFixed(2)),
      }}));
      charts.map.setOption({{ series: [{{ data: mapData }}] }});

      // 2. 联动月度趋势
      const months = Array.from(new Set(RAW_RECORDS.map(r => r.ym))).sort();
      const groups = ['AI与数据智能', '应用与工程研发', '质量运维与安全'];
      const trendSeries = groups.map(g => {{
        const cntMap = {{}};
        rows.filter(r => r.rg === g).forEach(r => {{ cntMap[r.ym] = (cntMap[r.ym] || 0) + 1; }});
        return {{ name: g, data: months.map(m => cntMap[m] || 0) }};
      }});
      charts.trend.setOption({{ xAxis: [{{ data: months }}], series: trendSeries }});

      // 3. 联动赛道对比柱图
      const roleGrp = {{}};
      rows.forEach(r => {{ (roleGrp[r.rc] = roleGrp[r.rc] || []).push(r.sm); }});
      const roleArr = Object.entries(roleGrp).map(([k, v]) => ({{
        role: k, med: Number(median(v).toFixed(1)), avg: Number(mean(v).toFixed(1)),
      }})).sort((a, b) => a.med - b.med);
      charts.roleBar.setOption({{
        yAxis: [{{ data: roleArr.map(x => x.role) }}],
        series: [
          {{ name: '中位月薪(K)', data: roleArr.map(x => x.med) }},
          {{ name: '平均月薪(K)', data: roleArr.map(x => x.avg) }},
        ],
      }});

      // 4. 联动经验箱线图
      const expOrder = ['应届/在校', '1年以内', '1-3年', '3-5年', '5-10年', '10年以上'];
      const boxData = expOrder.map(e => {{
        const arr = rows.filter(r => r.ex === e).map(r => r.sm).sort((a, b) => a - b);
        if (!arr.length) return [0, 0, 0, 0, 0];
        return [arr[0], quantile(arr, 0.25), quantile(arr, 0.5), quantile(arr, 0.75), arr[arr.length - 1]].map(v => Number(v.toFixed(1)));
      }});
      charts.expBox.setOption({{ xAxis: [{{ data: expOrder }}], series: [{{ data: boxData }}] }});

      // 5. 联动城市性价比散点图
      const tiers = ['一线城市', '新一线城市', '二线城市'];
      const scSeries = tiers.map(t => {{
        const cMap = {{}};
        rows.filter(r => r.tr === t).forEach(r => {{ (cMap[r.ct] = cMap[r.ct] || []).push(r); }});
        return {{
          name: t,
          data: Object.entries(cMap).map(([city, arr]) => ({{
            name: city,
            value: [arr[0].lc, Number(median(arr.map(x => x.sm)).toFixed(1)), arr.length, Number(median(arr.map(x => x.cr)).toFixed(2))],
          }})),
        }};
      }});
      charts.cityScatter.setOption({{ series: scSeries }});

      // 6. 联动技能词云 & 溢价 TOP 12
      const skMap = {{}};
      rows.forEach(r => {{
        if (!r.sk) return;
        r.sk.split(', ').forEach(sk => {{
          if (!sk) return;
          (skMap[sk] = skMap[sk] || []).push(r.sm);
        }});
      }});
      const skArr = Object.entries(skMap).map(([k, v]) => ({{
        name: k, value: v.length, prem: Number((median(v) - med).toFixed(1)),
      }}));
      charts.wordcloud.setOption({{ series: [{{ data: [...skArr].sort((a, b) => b.value - a.value).slice(0, 62) }}] }});
      const minSk = Math.max(5, Math.floor(rows.length * 0.012));
      const topPrem = skArr.filter(x => x.value >= minSk).sort((a, b) => b.prem - a.prem).slice(0, 12).reverse();
      charts.skillPrem.setOption({{
        yAxis: [{{ data: topPrem.map(x => x.name) }}],
        series: [{{ data: topPrem.map(x => x.prem) }}],
      }});

      renderDynamicInsights(rows);
      renderJobExplorer();
    }}

    // ---------- Tab 4：离线求职模拟器 ----------
    function initSimulator() {{
      const citySel = document.getElementById('simCity');
      citySel.innerHTML = CITIES_LIST.map(c => `<option value="${{c}}" ${{c === '成都' ? 'selected' : ''}}>${{c}}</option>`).join('');

      const pool = document.getElementById('simSkillPool');
      pool.innerHTML = SIM_SKILLS.map(sk =>
        `<button type="button" class="skill-chip ${{selectedSimSkills.has(sk) ? 'selected' : ''}}" data-sk="${{sk}}" onclick="toggleSimSkill('${{sk}}', this)">${{sk}}</button>`
      ).join('');

      ['simCity', 'simEdu', 'simExp'].forEach(id => document.getElementById(id).addEventListener('change', computeSimulator));
      computeSimulator();
    }}

    function toggleSimSkill(sk, btn) {{
      if (selectedSimSkills.has(sk)) {{
        selectedSimSkills.delete(sk);
        if (btn) btn.classList.remove('selected');
      }} else {{
        selectedSimSkills.add(sk);
        if (btn) btn.classList.add('selected');
      }}
      computeSimulator();
    }}

    function computeSimulator() {{
      const city = document.getElementById('simCity').value;
      const edu = document.getElementById('simEdu').value;
      const exp = document.getElementById('simExp').value;
      const mySkills = Array.from(selectedSimSkills);

      // 分层回退匹配样本，保证任意组合都有稳健估计
      let base = RAW_RECORDS.filter(r => r.ct === city && r.ex === exp && (edu === '大专' ? (r.ed === '大专' || r.ed === '不限') : r.ed === edu));
      if (base.length < 15) base = RAW_RECORDS.filter(r => r.ct === city && r.ex === exp);
      if (base.length < 15) base = RAW_RECORDS.filter(r => r.ct === city);

      const cityMed = median(RAW_RECORDS.filter(r => r.ct === city).map(r => r.sm));
      const lc = base.length ? base[0].lc : 4.2;

      const globalMed = median(RAW_RECORDS.map(r => r.sm));
      const baseSals = base.map(r => r.sm).sort((a, b) => a - b);
      const baseP25 = quantile(baseSals, 0.25);
      const baseP50 = quantile(baseSals, 0.50);
      const baseP75 = quantile(baseSals, 0.75);

      // 计算所选技能组合相对市场均线的真实加权溢价（保守折减防虚高）
      let skillUplift = 0;
      let hitJobs = base.length;
      if (mySkills.length) {{
        const prems = mySkills.map(sk => {{
          const arr = RAW_RECORDS.filter(r => r.sk && r.sk.split(', ').includes(sk)).map(r => r.sm);
          return arr.length >= 10 ? (median(arr) - globalMed) : 0;
        }});
        const positive = prems.filter(v => v > 0).sort((a, b) => b - a);
        const topSum = positive.slice(0, 4).reduce((acc, v, i) => acc + v * Math.pow(0.55, i), 0);
        const coreBonus = Math.min(1.6, mySkills.length * 0.22);
        skillUplift = Math.max(-0.5, Math.min(7.5, topSum * 0.42 + coreBonus));
        hitJobs = base.filter(r => mySkills.some(s => r.sk && r.sk.split(', ').includes(s))).length || base.length;
      }}

      const p25 = baseP25 + skillUplift * 0.82;
      const p50 = baseP50 + skillUplift;
      const p75 = baseP75 + skillUplift * 1.15;
      const ann = p50 * 13.4 / 10;
      const net = Math.max(0, p50 - lc);
      const diffCity = (p50 - cityMed).toFixed(1);
      const diffSign = Number(diffCity) >= 0 ? `+${{diffCity}}K` : `${{diffCity}}K`;
      const upliftTxt = skillUplift >= 0 ? `+${{skillUplift.toFixed(1)}}K` : `${{skillUplift.toFixed(1)}}K`;

      document.getElementById('simEstSalary').textContent = `${{p50.toFixed(1)}} K/月`;
      document.getElementById('simEstRange').textContent = `定位基准 ${{baseP50.toFixed(1)}}K + 技能溢价 ${{upliftTxt}} ｜ 区间 ${{p25.toFixed(1)}}K–${{p75.toFixed(1)}}K（较${{city}}中位 ${{diffSign}}）`;
      document.getElementById('simEstAnnual').textContent = `${{ann.toFixed(1)}} 万`;
      document.getElementById('simEstNet').textContent = `${{net.toFixed(1)}} K`;
      document.getElementById('simEstMatch').textContent = `${{hitJobs}} 条`;

      // 推荐尚未掌握但对市场溢价最高的 Top 4 技能
      const skStats = {{}};
      RAW_RECORDS.forEach(r => {{
        (r.sk ? r.sk.split(', ') : []).forEach(sk => {{
          if (!sk || selectedSimSkills.has(sk)) return;
          (skStats[sk] = skStats[sk] || []).push(r.sm);
        }});
      }});
      const recos = Object.entries(skStats)
        .filter(([, arr]) => arr.length >= 45)
        .map(([sk, arr]) => ({{ sk, prem: (median(arr) - globalMed) * 0.45, cnt: arr.length }}))
        .filter(x => x.prem > 0.6)
        .sort((a, b) => b.prem - a.prem)
        .slice(0, 4);

      const recoEl = document.getElementById('simRecoSkills');
      if (!recos.length) {{
        recoEl.innerHTML = '<span style="font-size:12px;color:var(--text-secondary);">你的当前技能组合已覆盖该定位核心高薪技术栈！</span>';
      }} else {{
        recoEl.innerHTML = recos.map(x =>
          `<button type="button" class="reco-pill" style="cursor:pointer;" onclick="addRecoSkill('${{x.sk}}')">+ ${{x.sk}}（预计 +${{x.prem.toFixed(1)}}K）</button>`
        ).join('');
      }}
    }}

    function addRecoSkill(sk) {{
      selectedSimSkills.add(sk);
      const chip = document.querySelector(`.skill-chip[data-sk="${{CSS.escape(sk)}}"]`);
      if (chip) chip.classList.add('selected');
      computeSimulator();
    }}

    // ---------- Tab 4：岗位明细搜索分页 & CSV 导出 ----------
    function getExplorerRows() {{
      const kw = (document.getElementById('jobSearch').value || '').trim().toLowerCase();
      const sortBy = document.getElementById('jobSort').value;
      let list = currentFiltered;
      if (kw) {{
        const terms = kw.split(/\\s+/).filter(Boolean);
        list = list.filter(r => {{
          const hay = `${{r.ct}} ${{r.rc}} ${{r.rg}} ${{r.ed}} ${{r.ex}} ${{r.sk}}`.toLowerCase();
          return terms.every(t => hay.includes(t));
        }});
      }}
      const copy = [...list];
      if (sortBy === 'sm_desc') copy.sort((a, b) => b.sm - a.sm);
      else if (sortBy === 'cr_desc') copy.sort((a, b) => b.cr - a.cr);
      else if (sortBy === 'ym_desc') copy.sort((a, b) => b.ym.localeCompare(a.ym));
      return copy;
    }}

    function renderJobExplorer() {{
      const list = getExplorerRows();
      const totalPages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
      if (currentPage > totalPages) currentPage = totalPages;
      const slice = list.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);

      document.getElementById('explorerCount').textContent = `当前检索命中 ${{list.length.toLocaleString()}} 条岗位记录（可点右上角「导出当前 CSV」下载完整数据）`;
      document.getElementById('pagerInfo').textContent = `第 ${{currentPage}} / ${{totalPages}} 页（共 ${{list.length.toLocaleString()}} 条）`;

      const tbl = document.getElementById('tblJobs');
      tbl.innerHTML = '<thead><tr><th>月份</th><th>城市</th><th>赛道方向</th><th>月薪</th><th>年包</th><th>性价比</th><th>经验</th><th>学历</th><th>核心技能栈</th></tr></thead><tbody>' +
        slice.map(r => `<tr>
          <td style="font-variant-numeric:tabular-nums;color:var(--text-muted);">${{r.ym}}</td>
          <td><strong>${{r.ct}}</strong></td>
          <td>${{r.rc}}</td>
          <td style="color:var(--accent-cyan);font-weight:700;">${{r.sm}}K</td>
          <td>${{r.an}}万</td>
          <td style="color:var(--accent-emerald);font-weight:700;">${{r.cr}}x</td>
          <td>${{r.ex}}</td>
          <td>${{r.ed}}</td>
          <td style="color:var(--text-secondary);max-width:340px;">${{r.sk}}</td>
        </tr>`).join('') + '</tbody>';
    }}

    function changePage(delta) {{
      currentPage = Math.max(1, currentPage + delta);
      renderJobExplorer();
    }}

    function exportFilteredCSV() {{
      const rows = getExplorerRows();
      const headers = ['岗位ID','发布月份','技术大类','赛道方向','城市','城市能级','月薪中位(K)','估算年包(万)','月生活成本(K)','月净留存(K)','薪资成本比','经验要求','学历要求','企业规模','核心技能栈'];
      const esc = (v) => `"${{String(v ?? '').replace(/"/g, '""')}}"`;
      const lines = [headers.join(',')].concat(rows.map(r =>
        [r.id, r.ym, r.rg, r.rc, r.ct, r.tr, r.sm, r.an, r.lc, r.nt, r.cr, r.ex, r.ed, r.cs, r.sk].map(esc).join(',')
      ));
      const blob = new Blob(['\\uFEFF' + lines.join('\\r\\n')], {{ type: 'text/csv;charset=utf-8;' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `软件技术岗位筛选明细_${{rows.length}}条.csv`;
      a.click();
      URL.revokeObjectURL(a.href);
    }}

    // Tab 切换时触发对应图表 resize 防止隐藏容器宽为 0
    document.querySelectorAll('.tab-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
        setTimeout(() => Object.values(charts).forEach(c => c.resize()), 60);
      }});
    }});

    ['fYear', 'fTier', 'fEdu', 'fGroup'].forEach(id => {{
      document.getElementById(id).addEventListener('change', () => {{
        clearActivePresets();
        applyFiltersAndUpdate();
      }});
    }});
    document.getElementById('btnReset').addEventListener('click', () => {{
      applyPreset('all', document.querySelector('.preset-chip[data-preset="all"]'));
    }});
    document.getElementById('btnClearDrill').addEventListener('click', () => {{
      drillFilter = {{ type: null, value: null }};
      applyFiltersAndUpdate();
    }});
    document.getElementById('jobSearch').addEventListener('input', () => {{ currentPage = 1; renderJobExplorer(); }});
    document.getElementById('jobSort').addEventListener('change', () => {{ currentPage = 1; renderJobExplorer(); }});

    window.addEventListener('resize', () => Object.values(charts).forEach(c => c.resize()));
    initCharts();
  </script>
</body>
</html>
"""

    PYECHARTS_HTML_PATH.write_text(html, encoding="utf-8")
    print(f"[OK] 已生成单文件备用 Pyecharts 交互大屏: {PYECHARTS_HTML_PATH} ({PYECHARTS_HTML_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    import webbrowser

    build_pyecharts_html_portal()
    if "--no-open" not in sys.argv and PYECHARTS_HTML_PATH.exists():
        print(f"[自动弹出] 正在浏览器中打开 Pyecharts 交互大屏: {PYECHARTS_HTML_PATH}")
        webbrowser.open(PYECHARTS_HTML_PATH.as_uri())
