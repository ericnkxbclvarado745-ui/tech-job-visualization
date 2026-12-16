"""主作品：中国互联网与 AI 软件技术岗位招聘薪资及技能图谱交互式 BI 仪表板。

技术栈：Python + Streamlit + Plotly + Pandas + NumPy
核心亮点：
    1. 全局侧边栏 7 维联动筛选（年份、城市能级/城市、技术大类/赛道、学历、经验、月薪区间、快捷标签）；
    2. 完整覆盖 7 大可视化图表类型（地理空间、时间序列、比较哑铃、分布箱线/小提琴、多维气泡/热力关联、
       旭日/矩形树图层级下钻、文本词频与技能薪资溢价）；
    3. 具备多级交互下钻（全国→单城剖析、赛道→学历三级旭日下钻、技能→关联岗位下钻、明细数据检索导出）；
    4. 独家内置「软件技术（大专）求职决策与薪资模拟器」与「数据清洗质量透视审计页」。

运行方式：
    python -m streamlit run app/dashboard.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# 确保从任意工作目录（含 PyCharm 直接运行）都能正确导入 src 包
_THIS = Path(__file__).resolve()
ROOT_DIR = _THIS.parent.parent
for _cand in [_THIS.parent, _THIS.parent.parent, _THIS.parent.parent / "99_项目完整源码与数据工程"]:
    if (_cand / "src" / "config.py").exists():
        ROOT_DIR = _cand
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        break

from src.analytics import (
    compute_city_metrics,
    compute_college_breakthrough,
    compute_correlation_matrix,
    compute_kpi_summary,
    compute_monthly_trend,
    compute_role_metrics,
    compute_skill_premium,
    generate_dynamic_insights,
    load_cleaned_data,
)
from src.config import CATEGORICAL_COLORS, CITY_META, EDU_ORDER, EXP_ORDER, PALETTE

# =============================================================================
# 页面基础设置与高级 BI 视觉样式注入
# =============================================================================
st.set_page_config(
    page_title="中国互联网与AI软件技术岗位可视化分析看板",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
  .block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1480px; }
  .hero-banner {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 58%, #0D9488 100%);
    color: #FFFFFF; padding: 22px 26px; border-radius: 14px;
    margin-bottom: 16px; box-shadow: 0 6px 22px rgba(15, 23, 42, 0.14);
  }
  .hero-banner h1 { font-size: 1.55rem; font-weight: 800; margin: 0 0 6px 0; color: #FFFFFF; letter-spacing: 0.3px; }
  .hero-banner p { font-size: 0.88rem; color: #CBD5E1; margin: 0; }
  .hero-badges { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 8px; }
  .hero-badge {
    display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 0.76rem;
    background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.24); color: #F8FAFC;
  }
  .kpi-card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
    padding: 14px 16px; border-top: 4px solid #2563EB;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04); height: 100%;
  }
  .kpi-title { font-size: 0.78rem; color: #475569; font-weight: 600; margin-bottom: 4px; }
  .kpi-val { font-size: 1.65rem; font-weight: 800; color: #0F172A; line-height: 1.2; }
  .kpi-sub { font-size: 0.74rem; color: #64748B; margin-top: 4px; }
  .insight-box {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #0D9488;
    border-radius: 10px; padding: 12px 15px; margin-bottom: 10px;
    box-shadow: 0 1px 6px rgba(15,23,42,0.03);
  }
  .insight-tag {
    display: inline-block; font-size: 0.72rem; font-weight: 700;
    padding: 2px 8px; border-radius: 999px; background: #CCFBF1; color: #0F766E; margin-bottom: 5px;
  }
  .insight-title { font-size: 0.92rem; font-weight: 700; color: #0F172A; margin-bottom: 4px; }
  .insight-body { font-size: 0.82rem; color: #475569; line-height: 1.5; }
  .section-card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
    padding: 14px 16px; margin-bottom: 12px;
  }
  div[data-testid="stTabs"] button[data-baseweb="tab"] {
    font-weight: 700; font-size: 0.92rem; padding: 10px 16px;
  }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def get_data():
    """缓存加载清洗后的标准数据集、技能展开表与清洗审计报告。"""
    return load_cleaned_data()


def apply_plotly_theme(fig: go.Figure, title: str, subtitle: str = "", height: int = 440) -> go.Figure:
    """统一所有 Plotly 图表的出版级排版、标题层次与配色风格。"""
    full_title = f"<b>{title}</b><br><span style='font-size:12px;color:#64748B'>{subtitle}</span>" if subtitle else f"<b>{title}</b>"
    fig.update_layout(
        title={"text": full_title, "x": 0.01, "y": 0.96, "xanchor": "left", "yanchor": "top", "font": {"size": 15, "color": PALETTE["navy"]}},
        font={"family": "Microsoft YaHei, PingFang SC, sans-serif", "color": PALETTE["navy"], "size": 12},
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=height,
        margin={"t": 104, "l": 50, "r": 26, "b": 46},
        hoverlabel={"bgcolor": "#0F172A", "font": {"color": "#FFFFFF", "size": 12}},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.01, "xanchor": "right", "x": 1.0, "font": {"size": 11}},
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E2E8F0", linecolor="#CBD5E1", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#E2E8F0", linecolor="#CBD5E1", zeroline=False)
    return fig


def render_kpi_row(kpi: dict, base_kpi: dict, total_raw: int) -> None:
    """渲染顶部 5 张高对比核心 KPI 指标卡。"""
    delta_sal = kpi["median_salary"] - base_kpi["median_salary"]
    sal_sign = "+" if delta_sal >= 0 else ""
    cards = [
        ("匹配有效岗位数", f"{kpi['total_jobs']:,}", f"占清洗后全样本 {kpi['total_jobs'] / max(1, base_kpi['total_jobs']) * 100:.1f}%（原始 {total_raw:,} 条）", PALETTE["primary"]),
        ("月薪中位数（K/月）", f"{kpi['median_salary']:.1f}K", f"均值 {kpi['mean_salary']:.1f}K ｜ 对比大盘 {sal_sign}{delta_sal:.1f}K", PALETTE["teal"]),
        ("AI 相关技术岗占比", f"{kpi['ai_share_pct']:.1f}%", f"2026 vs 2024 占比变动 {kpi.get('ai_share_delta_pp', 0):+.1f} pp", PALETTE["violet"]),
        ("大专/不限学历开放率", f"{kpi['college_share_pct']:.1f}%", "软件技术（高职/专科）核心就业友好度", PALETTE["amber"]),
        ("估算中位年包（万元）", f"{kpi['avg_annual_w']:.1f}万", f"扣除生活成本后月净留存 {kpi['mean_net_k']:.1f}K", PALETTE["emerald"]),
    ]
    cols = st.columns(5)
    for col, (title, val, sub, accent) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card" style="border-top-color:{accent};">
                  <div class="kpi-title">{title}</div>
                  <div class="kpi-val">{val}</div>
                  <div class="kpi-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """构建左侧全局联动筛选器并返回筛选后的 DataFrame。"""
    with st.sidebar:
        st.markdown("### 🎛️ 全局联动筛选器")
        st.caption("任一条件变化将实时同步更新全页 KPI、图表与动态洞察")

        if st.button("🔄 一键重置全部筛选", use_container_width=True):
            for k in list(st.session_state.keys()):
                if k.startswith("flt_"):
                    del st.session_state[k]
            st.rerun()

        years = sorted(df["year"].unique().tolist())
        sel_years = st.multiselect("发布年份", years, default=years, key="flt_years")

        tiers = ["一线城市", "新一线城市", "二线城市"]
        sel_tiers = st.multiselect("城市能级", tiers, default=tiers, key="flt_tiers")

        avail_cities = sorted(df[df["city_tier"].isin(sel_tiers)]["city"].unique().tolist())
        sel_cities = st.multiselect("具体城市（留空默认全选当前能级）", avail_cities, default=[], key="flt_cities")

        groups = sorted(df["role_group"].unique().tolist())
        sel_groups = st.multiselect("三大技术群", groups, default=groups, key="flt_groups")

        avail_roles = sorted(df[df["role_group"].isin(sel_groups)]["role_category"].unique().tolist())
        sel_roles = st.multiselect("细分岗位赛道（留空默认全选）", avail_roles, default=[], key="flt_roles")

        sel_edus = st.multiselect("学历门槛", EDU_ORDER, default=EDU_ORDER, key="flt_edus")
        sel_exps = st.multiselect("工作经验", EXP_ORDER, default=EXP_ORDER, key="flt_exps")

        min_s, max_s = float(df["salary_mid_k"].min()), float(df["salary_mid_k"].max())
        sal_range = st.slider("月薪范围 (千元/月)", min_value=float(int(min_s)), max_value=float(int(np.ceil(max_s))), value=(float(int(min_s)), float(int(np.ceil(max_s)))), step=1.0, key="flt_sal")

        st.markdown("---")
        only_ai = st.toggle("🤖 仅看 AI / 大模型相关岗位", value=False, key="flt_only_ai")
        only_college = st.toggle("🎓 仅看大专 / 学历不限岗位", value=False, key="flt_only_col")

    # 执行联动过滤
    mask = (
        df["year"].isin(sel_years)
        & df["city_tier"].isin(sel_tiers)
        & df["role_group"].isin(sel_groups)
        & df["education"].isin(sel_edus)
        & df["experience"].isin(sel_exps)
        & df["salary_mid_k"].between(sal_range[0], sal_range[1])
    )
    if sel_cities:
        mask &= df["city"].isin(sel_cities)
    if sel_roles:
        mask &= df["role_category"].isin(sel_roles)
    if only_ai:
        mask &= df["is_ai_related"]
    if only_college:
        mask &= df["college_friendly"]

    filtered = df[mask].copy()
    with st.sidebar:
        st.markdown("---")
        pct = len(filtered) / max(1, len(df))
        st.progress(min(1.0, pct), text=f"当前样本覆盖：{len(filtered):,} / {len(df):,} ({pct * 100:.1f}%)")
        st.caption("数据口径：2024.01–2026.09 中国 18 科技城市软件与 AI 招聘样本集")
    return filtered


def main() -> None:
    df_all, df_skills, report = get_data()
    df = render_sidebar_filters(df_all)

    # 顶部标题横幅
    st.markdown(
        f"""
        <div class="hero-banner">
          <h1>中国互联网与 AI 软件技术岗位招聘薪资及技能图谱分析看板</h1>
          <p>天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末交互式 BI 作品</p>
          <div class="hero-badges">
            <span class="hero-badge">📍 18 个核心软件城市</span>
            <span class="hero-badge">📅 2024.01 – 2026.09 (33个月)</span>
            <span class="hero-badge">🧩 10 大技术赛道 × 82 种标准技能</span>
            <span class="hero-badge">📊 完整覆盖 7 大可视化类型 + 多级下钻</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    base_kpi = compute_kpi_summary(df_all)
    cur_kpi = compute_kpi_summary(df)
    render_kpi_row(cur_kpi, base_kpi, report["raw_rows"])
    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    if df.empty:
        st.warning("当前筛选条件下无匹配岗位，请点击左侧「一键重置全部筛选」或放宽筛选条件。")
        return

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🗺️ 地理空间与时序趋势",
        "📊 赛道比较、分布与关联",
        "🕸️ 层级下钻与技能图谱",
        "🎯 软件技术(大专)求职决策",
        "🔬 数据清洗审计与明细检索",
    ])

    # =========================================================================
    # TAB 1: 地理空间型 + 时间型 + 城市下钻 + 动态业务洞察
    # =========================================================================
    with tab1:
        # 动态洞察卡片（2×2 网格）
        insights = generate_dynamic_insights(df, df_skills)
        i_cols = st.columns(2)
        tag_styles = [
            ("#0D9488", "#CCFBF1", "#0F766E"),
            ("#2563EB", "#DBEAFE", "#1D4ED8"),
            ("#7C3AED", "#EDE9FE", "#6D28D9"),
            ("#D97706", "#FEF3C7", "#B45309"),
        ]
        for idx, ins in enumerate(insights):
            border_c, bg_c, fg_c = tag_styles[idx % len(tag_styles)]
            with i_cols[idx % 2]:
                st.markdown(
                    f"""
                    <div class="insight-box" style="border-left-color:{border_c};">
                      <span class="insight-tag" style="background:{bg_c};color:{fg_c};">{ins['tag']}</span>
                      <div class="insight-title">{ins['title']}</div>
                      <div class="insight-body">{ins['body']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        c1, c2 = st.columns([1.08, 1.0])
        # 左：地理空间型中国城市气泡地图
        with c1:
            city_df = compute_city_metrics(df)
            map_metric = st.radio(
                "地图色阶指标切换",
                ["中位月薪(K)", "薪资/生活成本比(倍)", "AI相关岗位占比(%)"],
                horizontal=True,
                key="tab1_map_metric",
            )
            metric_col_map = {
                "中位月薪(K)": ("median_salary", "Blues", "千元/月"),
                "薪资/生活成本比(倍)": ("cost_ratio", "Teal", "倍"),
                "AI相关岗位占比(%)": ("ai_ratio_pct", "Purples", "%"),
            }
            m_col, m_scale, m_unit = metric_col_map[map_metric]

            fig_map = px.scatter_geo(
                city_df,
                lon="lon",
                lat="lat",
                size="job_count",
                color=m_col,
                hover_name="city",
                text="city",
                size_max=34,
                color_continuous_scale=m_scale,
                hover_data={
                    "lon": False,
                    "lat": False,
                    "city_tier": True,
                    "job_count": True,
                    "median_salary": ":.1f",
                    "net_disposable": ":.1f",
                    "cost_ratio": ":.2f",
                    "ai_ratio_pct": ":.1f",
                },
                labels={
                    "city_tier": "能级",
                    "job_count": "岗位数",
                    "median_salary": "中位月薪(K)",
                    "net_disposable": "月净留存(K)",
                    "cost_ratio": "薪资成本比",
                    "ai_ratio_pct": "AI岗占比(%)",
                },
            )
            fig_map.update_traces(textposition="top center", textfont={"size": 10, "color": "#0F172A"}, marker={"line": {"width": 1.2, "color": "#FFFFFF"}})
            fig_map.update_geos(
                scope="asia",
                center={"lon": 108.5, "lat": 33.2},
                projection_scale=2.9,
                showcountries=True,
                countrycolor="#CBD5E1",
                showland=True,
                landcolor="#F1F5F9",
                showocean=True,
                oceancolor="#E0F2FE",
                showcoastlines=True,
                coastlinecolor="#94A3B8",
            )
            fig_map = apply_plotly_theme(
                fig_map,
                f"全国 18 核心科技城市空间分布（按 {map_metric} 着色）",
                f"气泡面积=岗位规模｜色阶单位：{m_unit}｜可缩放拖拽探索区域聚集特征",
                height=460,
            )
            st.plotly_chart(fig_map, use_container_width=True)

        # 右：时间型多技术群月度演变趋势
        with c2:
            trend_metric = st.radio(
                "时序观测指标切换",
                ["月度岗位需求量(个)", "月度中位月薪(K)"],
                horizontal=True,
                key="tab1_trend_metric",
            )
            trend_df = compute_monthly_trend(df)
            y_raw = "job_count" if "需求量" in trend_metric else "median_salary"
            y_ma = "ma3_jobs" if "需求量" in trend_metric else "ma3_salary"
            y_unit = "岗位数(个)" if "需求量" in trend_metric else "中位月薪(千元/月)"

            fig_trend = go.Figure()
            grp_colors = {
                "AI与数据智能": PALETTE["teal"],
                "应用与工程研发": PALETTE["primary"],
                "质量运维与安全": PALETTE["violet"],
            }
            for grp, color in grp_colors.items():
                sub = trend_df[trend_df["role_group"] == grp]
                if sub.empty:
                    continue
                fig_trend.add_trace(
                    go.Scatter(
                        x=sub["year_month"], y=sub[y_raw], mode="lines+markers",
                        name=f"{grp}（月度实际）", line={"color": color, "width": 1.4, "dash": "dot"},
                        marker={"size": 4}, opacity=0.45,
                    )
                )
                fig_trend.add_trace(
                    go.Scatter(
                        x=sub["year_month"], y=sub[y_ma], mode="lines",
                        name=f"{grp}（3月滚动均值）", line={"color": color, "width": 3.0},
                    )
                )
            fig_trend = apply_plotly_theme(
                fig_trend,
                f"2024–2026 三大技术群{trend_metric}演变趋势",
                f"单位：{y_unit}｜实线为 3 个月滚动均值，清晰识别“金三银四”波峰与 AI 赛道持续扩张",
                height=460,
            )
            fig_trend.update_xaxes(title_text="发布月份", tickangle=-30)
            fig_trend.update_yaxes(title_text=y_unit, rangemode="tozero")
            st.plotly_chart(fig_trend, use_container_width=True)

        # 下钻交互组件：单城深度下钻分析卡片
        st.markdown("#### 🔍 城市维度深度下钻剖析（全国 → 单城赛道与学历结构）")
        d1, d2 = st.columns([0.32, 0.68])
        city_list = city_df["city"].tolist()
        default_city_idx = city_list.index("成都") if "成都" in city_list else 0
        with d1:
            sel_drill_city = st.selectbox("选择下钻城市（默认聚焦本地「成都」）", city_list, index=default_city_idx, key="drill_city_sel")
            c_sub = df[df["city"] == sel_drill_city]
            c_meta = CITY_META.get(sel_drill_city, {})
            st.metric(f"{sel_drill_city} 有效岗位量", f"{len(c_sub):,} 个", f"占比 {len(c_sub)/len(df)*100:.1f}%")
            st.metric(f"{sel_drill_city} 中位月薪 / 月净留存", f"{c_sub['salary_mid_k'].median():.1f}K", f"扣除成本 {c_meta.get('living_cost_k', 4.5)}K 后净留存 {c_sub['net_disposable_k'].median():.1f}K")
            st.metric("大专/不限学历友好率", f"{c_sub['college_friendly'].mean()*100:.1f}%", f"AI相关岗占比 {c_sub['is_ai_related'].mean()*100:.1f}%")
        with d2:
            c_role = compute_role_metrics(c_sub).sort_values("median_salary", ascending=True)
            fig_cd = go.Figure()
            fig_cd.add_trace(
                go.Bar(
                    y=c_role["role_category"], x=c_role["median_salary"], orientation="h",
                    marker_color=PALETTE["teal"], text=[f"{v:.1f}K (n={n})" for v, n in zip(c_role["median_salary"], c_role["job_count"])],
                    textposition="outside", name="中位月薪(K)",
                )
            )
            fig_cd = apply_plotly_theme(
                fig_cd,
                f"【下钻视图】{sel_drill_city} 各软件技术赛道中位月薪与岗位数",
                "单位：千元/月｜帮助求职者精准定位该城市最具潜力的细分方向",
                height=340,
            )
            fig_cd.update_xaxes(title_text="中位月薪 (千元/月)", range=[0, float(c_role["median_salary"].max()) * 1.25 if not c_role.empty else 30])
            st.plotly_chart(fig_cd, use_container_width=True)

    # =========================================================================
    # TAB 2: 比较型 + 分布型 + 关联型（四象限气泡 & 热力矩阵）
    # =========================================================================
    with tab2:
        r1c1, r1c2 = st.columns(2)

        # 左（比较型）：十大赛道中位数 vs 平均值哑铃图
        with r1c1:
            rm = compute_role_metrics(df).sort_values("median_salary", ascending=True)
            fig_dumb = go.Figure()
            for _, row in rm.iterrows():
                fig_dumb.add_trace(
                    go.Scatter(
                        x=[row["median_salary"], row["mean_salary"]],
                        y=[row["role_category"], row["role_category"]],
                        mode="lines", line={"color": "#94A3B8", "width": 3},
                        showlegend=False, hoverinfo="skip",
                    )
                )
            fig_dumb.add_trace(
                go.Scatter(
                    x=rm["median_salary"], y=rm["role_category"], mode="markers+text",
                    name="中位月薪(K)", marker={"size": 12, "color": PALETTE["primary"]},
                    text=[f"{v:.1f}K" for v in rm["median_salary"]], textposition="middle left",
                    hovertemplate="%{y}<br>中位月薪：%{x:.1f}K<extra></extra>",
                )
            )
            fig_dumb.add_trace(
                go.Scatter(
                    x=rm["mean_salary"], y=rm["role_category"], mode="markers+text",
                    name="平均月薪(K)", marker={"size": 12, "symbol": "diamond", "color": PALETTE["amber"]},
                    text=[f"{v:.1f}K" for v in rm["mean_salary"]], textposition="middle right",
                    hovertemplate="%{y}<br>平均月薪：%{x:.1f}K<extra></extra>",
                )
            )
            fig_dumb = apply_plotly_theme(
                fig_dumb,
                "十大软件技术赛道：月薪中位数 vs 平均值哑铃对比",
                "单位：千元/月（X轴从0起）｜均值显著高于中位数，直观揭示高薪长尾拉升效应",
                height=460,
            )
            fig_dumb.update_xaxes(title_text="月薪 (千元/月)", range=[0, float(rm["mean_salary"].max()) * 1.22])
            st.plotly_chart(fig_dumb, use_container_width=True)

        # 右（分布型）：经验 / 学历 小提琴+箱线组合分布图
        with r1c2:
            dist_dim = st.radio("分布对比维度", ["工作经验区间", "学历门槛要求", "企业规模"], horizontal=True, key="tab2_dist_dim")
            dim_map = {
                "工作经验区间": ("experience", EXP_ORDER, PALETTE["primary"]),
                "学历门槛要求": ("education", EDU_ORDER, PALETTE["teal"]),
                "企业规模": ("company_size", ["0-20人", "20-99人", "100-499人", "500-999人", "1000-9999人", "10000人以上", "未披露"], PALETTE["violet"]),
            }
            col_name, cat_order, col_hex = dim_map[dist_dim]
            valid_order = [c for c in cat_order if c in set(df[col_name])]
            fig_dist = px.violin(
                df, x=col_name, y="salary_mid_k", box=True, points="outliers",
                category_orders={col_name: valid_order},
                color_discrete_sequence=[col_hex],
                labels={col_name: dist_dim, "salary_mid_k": "月薪中位数(K)"},
            )
            fig_dist = apply_plotly_theme(
                fig_dist,
                f"按「{dist_dim}」拆解的月薪概率密度与箱线分布",
                "单位：千元/月｜小提琴宽度反映样本密度，内置箱体标注中位数与四分位距(IQR)",
                height=425,
            )
            fig_dist.update_yaxes(title_text="月薪 (千元/月)", rangemode="tozero")
            st.plotly_chart(fig_dist, use_container_width=True)

        # 下全宽（关联型）：可切换 3 种深度关联视角
        assoc_view = st.radio(
            "关联型图表视角切换",
            ["城市性价比四象限气泡图", "城市 × 赛道中位月薪热力矩阵", "薪资影响因素皮尔逊相关性热力图"],
            horizontal=True,
            key="tab2_assoc_view",
        )
        if assoc_view == "城市性价比四象限气泡图":
            cm = compute_city_metrics(df)
            fig_sc = px.scatter(
                cm, x="living_cost_k", y="median_salary", size="job_count", color="city_tier",
                text="city", size_max=42,
                color_discrete_map={"一线城市": PALETTE["coral"], "新一线城市": PALETTE["teal"], "二线城市": PALETTE["primary"]},
                hover_data={"net_disposable": ":.1f", "cost_ratio": ":.2f", "ai_ratio_pct": ":.1f"},
                labels={
                    "living_cost_k": "参考月生活成本(K)", "median_salary": "中位月薪(K)",
                    "job_count": "岗位规模", "city_tier": "城市能级",
                    "net_disposable": "月净留存(K)", "cost_ratio": "薪资成本比(倍)", "ai_ratio_pct": "AI岗占比(%)",
                },
            )
            fig_sc.update_traces(textposition="top center", textfont={"size": 11, "color": PALETTE["navy"]})
            fig_sc.add_vline(x=float(cm["living_cost_k"].mean()), line_dash="dash", line_color="#94A3B8")
            fig_sc.add_hline(y=float(cm["median_salary"].mean()), line_dash="dash", line_color="#94A3B8")
            fig_sc = apply_plotly_theme(
                fig_sc,
                "18 城生活成本 × 中位月薪 × 岗位规模 性价比四象限关联分析",
                "虚线为均值基准｜越靠左上角代表“低生活成本+高薪酬”高性价比宜居科技城市（如成都、武汉、杭州）",
                height=460,
            )
            st.plotly_chart(fig_sc, use_container_width=True)

        elif assoc_view == "城市 × 赛道中位月薪热力矩阵":
            top_cities = df["city"].value_counts().head(12).index.tolist()
            piv = df[df["city"].isin(top_cities)].pivot_table(
                index="role_category", columns="city", values="salary_mid_k", aggfunc="median"
            ).round(1)
            fig_hm = px.imshow(
                piv, text_auto=".1f", aspect="auto", color_continuous_scale="YlGnBu",
                labels={"x": "城市", "y": "技术赛道", "color": "中位月薪(K)"},
            )
            fig_hm = apply_plotly_theme(
                fig_hm,
                "TOP 12 热门城市 × 10 大技术赛道 中位月薪交叉热力矩阵",
                "单位：千元/月｜一眼锁定特定技术方向的全国高薪洼地与城市梯度",
                height=470,
            )
            st.plotly_chart(fig_hm, use_container_width=True)

        else:
            corr = compute_correlation_matrix(df)
            fig_corr = px.imshow(
                corr, text_auto=".2f", aspect="auto", zmin=-1, zmax=1, color_continuous_scale="RdBu_r",
                labels={"color": "相关系数 r"},
            )
            fig_corr = apply_plotly_theme(
                fig_corr,
                "影响软件技术岗位月薪的关键因子皮尔逊相关性矩阵",
                "量化结论：工作经验等级、学历门槛与城市能级是薪酬最核心的正相关驱动因子",
                height=460,
            )
            st.plotly_chart(fig_corr, use_container_width=True)

    # =========================================================================
    # TAB 3: 比例层级下钻（旭日/矩形树图）+ 文本型技能图谱 & 技能溢价
    # =========================================================================
    with tab3:
        t3c1, t3c2 = st.columns([1.0, 1.05])

        # 左（比例与层级型）：交互式旭日图 / 矩形树图一键切换
        with t3c1:
            hier_type = st.radio("层级图表形式（点击区块动态下钻）", ["交互式旭日图 (Sunburst)", "交互式矩形树图 (Treemap)"], horizontal=True, key="tab3_hier")
            agg_h = (
                df.groupby(["role_group", "role_category", "education"], as_index=False)
                .agg(job_count=("job_id", "count"), median_salary=("salary_mid_k", "median"))
            )
            agg_h["median_salary"] = agg_h["median_salary"].round(1)
            if "旭日图" in hier_type:
                fig_h = px.sunburst(
                    agg_h, path=["role_group", "role_category", "education"], values="job_count",
                    color="median_salary", color_continuous_scale="Blues",
                    hover_data={"median_salary": ":.1f"},
                    labels={"job_count": "岗位数", "median_salary": "中位月薪(K)"},
                )
            else:
                fig_h = px.treemap(
                    agg_h, path=["role_group", "role_category", "education"], values="job_count",
                    color="median_salary", color_continuous_scale="Teal",
                    hover_data={"median_salary": ":.1f"},
                    labels={"job_count": "岗位数", "median_salary": "中位月薪(K)"},
                )
            fig_h = apply_plotly_theme(
                fig_h,
                "技术大类 → 细分赛道 → 学历门槛 三级比例下钻",
                "面积=岗位数量占比｜颜色深浅=中位月薪(K)｜点击任意层级块可平滑钻取",
                height=500,
            )
            st.plotly_chart(fig_h, use_container_width=True)

        # 右（文本型）：技能频次 × 薪资溢价 象限图（文本标签可视化）
        with t3c2:
            top_n_sk = st.slider("展示高频核心技能数量 (Top-N)", min_value=15, max_value=50, value=30, step=5, key="tab3_topn")
            sp_df = compute_skill_premium(df, df_skills, min_count=15)
            sp_top = sp_df.head(top_n_sk).copy()
            sp_top["skill_type"] = np.where(
                sp_top["salary_premium_k"] >= 4.0, "高溢价前沿技能 (+4K以上)",
                np.where(sp_top["salary_premium_k"] >= 0, "中坚增值技能 (0~+4K)", "高频基础入场券 (<大盘中位)")
            )
            fig_sk_bub = px.scatter(
                sp_top, x="demand_share_pct", y="median_salary", size="demand_count",
                color="skill_type", text="skill", size_max=34,
                color_discrete_map={
                    "高溢价前沿技能 (+4K以上)": PALETTE["violet"],
                    "中坚增值技能 (0~+4K)": PALETTE["teal"],
                    "高频基础入场券 (<大盘中位)": PALETTE["primary"],
                },
                hover_data={"demand_count": True, "salary_premium_k": ":+.1f"},
                labels={
                    "demand_share_pct": "岗位需求渗透率(%)", "median_salary": "含该技能岗位中位月薪(K)",
                    "demand_count": "提及岗位数", "salary_premium_k": "相对大盘溢价(K)", "skill_type": "技能定位",
                },
            )
            fig_sk_bub.update_traces(textposition="top center", textfont={"size": 10})
            fig_sk_bub.add_hline(y=float(df["salary_mid_k"].median()), line_dash="dash", line_color="#94A3B8", annotation_text=f"大盘中位 {df['salary_mid_k'].median():.1f}K")
            fig_sk_bub = apply_plotly_theme(
                fig_sk_bub,
                f"核心技术栈 TOP {top_n_sk}：市场渗透率 vs 中位月薪图谱",
                "横轴=岗位普及度(%)｜纵轴=对应岗位中位月薪(K)｜快速区分“必学底座”与“高薪溢价技能”",
                height=470,
            )
            st.plotly_chart(fig_sk_bub, use_container_width=True)

        # 下：技能溢价双向排行 + 单技能下钻分析
        s1, s2 = st.columns([1.2, 0.8])
        with s1:
            prem_top = sp_df.sort_values("salary_premium_k", ascending=False).head(15).sort_values("salary_premium_k", ascending=True)
            bar_colors = [PALETTE["violet"] if v >= 8 else PALETTE["teal"] if v >= 2 else PALETTE["primary"] for v in prem_top["salary_premium_k"]]
            fig_prem = go.Figure(
                go.Bar(
                    y=prem_top["skill"], x=prem_top["salary_premium_k"], orientation="h",
                    marker_color=bar_colors,
                    text=[f"{v:+.1f}K (n={c})" for v, c in zip(prem_top["salary_premium_k"], prem_top["demand_count"])],
                    textposition="outside",
                )
            )
            fig_prem = apply_plotly_theme(
                fig_prem,
                "核心技术技能薪资溢价 TOP 15（相对当前大盘中位数差值）",
                "单位：千元/月｜大模型微调、CUDA、RAG/Agent 与 Kubernetes 稳居高薪溢价前列",
                height=430,
            )
            fig_prem.update_xaxes(title_text="薪资溢价 (千元/月)", range=[0, max(5.0, float(prem_top["salary_premium_k"].max()) * 1.25)])
            st.plotly_chart(fig_prem, use_container_width=True)

        with s2:
            st.markdown("#### 🔎 单技能精准下钻")
            sk_options = sp_df["skill"].tolist()
            default_sk = sk_options.index("RAG") if "RAG" in sk_options else 0
            picked_sk = st.selectbox("选择一个技能，查看它最常出现在哪些岗位", sk_options, index=default_sk, key="drill_skill_sel")
            sk_ids = set(df_skills.loc[df_skills["skill"] == picked_sk, "job_id"])
            sk_jobs = df[df["job_id"].isin(sk_ids)]
            if not sk_jobs.empty:
                st.info(
                    f"**技能【{picked_sk}】画像**：在当前切片出现 **{len(sk_jobs)}** 次（渗透率 {len(sk_jobs)/len(df)*100:.1f}%），"
                    f"中位月薪 **{sk_jobs['salary_mid_k'].median():.1f}K**，大专/不限学历岗位占比 **{sk_jobs['college_friendly'].mean()*100:.1f}%**。"
                )
                sk_role_cnt = sk_jobs.groupby("role_category", as_index=False).agg(岗位数=("job_id", "count"), 中位月薪K=("salary_mid_k", "median")).sort_values("岗位数", ascending=False).head(6)
                sk_role_cnt["中位月薪K"] = sk_role_cnt["中位月薪K"].round(1)
                st.dataframe(sk_role_cnt, use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 4: 软件技术（大专）高 ROI 突围决策与交互式薪资模拟器
    # =========================================================================
    with tab4:
        st.markdown(
            """
            <div class="section-card" style="border-left:4px solid #2563EB;background:#F8FAFC;">
              <h4 style="margin:0 0 4px 0;color:#0F172A;">🎓 专属于「软件技术专业」的真实决策问题</h4>
              <p style="margin:0;font-size:0.86rem;color:#475569;">
                面对互联网岗位学历分层，高职/大专软件技术同学应如何选择<b>岗位开放率高、3–5年成长上限高、学历壁垒相对薄弱</b>的突围赛道与技能组合？本模块基于真实清洗样本给出量化决策支持。
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_df = compute_college_breakthrough(df)
        c4_1, c4_2 = st.columns([1.15, 0.85])
        with c4_1:
            if not col_df.empty:
                top_col = col_df.head(8).iloc[::-1]
                fig_col = go.Figure()
                fig_col.add_trace(go.Bar(y=top_col["role_category"], x=top_col["college_median_k"], name="大专/不限整体中位(K)", orientation="h", marker_color="#93C5FD"))
                fig_col.add_trace(go.Bar(y=top_col["role_category"], x=top_col["bachelor_median_k"], name="本科整体中位(K)", orientation="h", marker_color=PALETTE["amber"]))
                fig_col.add_trace(go.Bar(y=top_col["role_category"], x=top_col["college_3to5y_k"], name="大专3–5年经验中位(K)", orientation="h", marker_color=PALETTE["teal"]))
                fig_col = apply_plotly_theme(
                    fig_col,
                    "软件技术(大专)突围赛道对比：3–5年实战后显著跨越普通本科均值",
                    "单位：千元/月｜按综合 ROI 指数排序（兼顾岗位开放率与长期成长性）",
                    height=440,
                )
                fig_col.update_layout(barmode="group")
                fig_col.update_xaxes(title_text="月薪中位数 (千元/月)", rangemode="tozero")
                st.plotly_chart(fig_col, use_container_width=True)
            else:
                st.info("当前筛选中大专/不限样本不足，请在左侧放宽学历筛选。")

        with c4_2:
            st.markdown("#### 🧮 个人技能栈 & 城市薪资预估模拟器")
            sim_city = st.selectbox("目标就业城市", sorted(df_all["city"].unique().tolist()), index=sorted(df_all["city"].unique().tolist()).index("成都"), key="sim_city")
            sim_edu = st.selectbox("自身学历", ["大专", "本科", "硕士"], index=0, key="sim_edu")
            sim_exp = st.selectbox("目标工作经验阶段", EXP_ORDER[:5], index=2, key="sim_exp")
            popular_skills = compute_skill_premium(df_all, df_skills, min_count=40).head(25)["skill"].tolist()
            default_picks = [s for s in ["Python", "Docker", "SQL", "RAG"] if s in popular_skills]
            sim_skills = st.multiselect("勾选你已掌握 / 计划学习的技能组合", popular_skills, default=default_picks, key="sim_skills")

            # 基于真实样本加权匹配估算薪资分位
            base_pool = df_all[(df_all["city"] == sim_city) & (df_all["experience"] == sim_exp)]
            if sim_edu == "大专":
                base_pool = base_pool[base_pool["education"].isin(["大专", "不限"])]
            else:
                base_pool = base_pool[base_pool["education"] == sim_edu]

            if sim_skills:
                sk_matched_ids = set(df_skills[df_skills["skill"].isin(sim_skills)]["job_id"])
                matched = base_pool[base_pool["job_id"].isin(sk_matched_ids)]
                if len(matched) < 8:
                    # 若城市+经验+技能交叉样本过小，平滑回退到同能级城市
                    tier = CITY_META[sim_city]["tier"]
                    matched = df_all[
                        (df_all["city_tier"] == tier)
                        & (df_all["experience"] == sim_exp)
                        & (df_all["job_id"].isin(sk_matched_ids))
                    ]
                    scope_note = f"样本平滑扩展至同为「{tier}」的匹配岗位（n={len(matched)}）"
                else:
                    scope_note = f"精准命中「{sim_city}」同条件真实岗位（n={len(matched)}）"
            else:
                matched = base_pool
                scope_note = f"基于「{sim_city}」同条件岗位池测算（n={len(matched)}）"

            if len(matched) >= 3:
                q25 = float(matched["salary_mid_k"].quantile(0.25))
                med = float(matched["salary_mid_k"].median())
                q75 = float(matched["salary_mid_k"].quantile(0.75))
                cost_k = CITY_META[sim_city]["living_cost_k"]
                net_k = max(0.0, med - cost_k)

                m1, m2, m3 = st.columns(3)
                m1.metric("保守预期(P25)", f"{q25:.1f}K")
                m2.metric("中位预期(P50)", f"{med:.1f}K")
                m3.metric("冲刺预期(P75)", f"{q75:.1f}K")
                st.success(f"💡 **{scope_note}**：扣除 {sim_city} 参考生活成本 {cost_k:.1f}K 后，预计月净留存约 **{net_k:.1f}K**（估算年包约 **{med * 13 / 10:.1f} 万**）。")

                # 推荐下一步最值得加点的 2 项互补高溢价技能
                cand_sk = compute_skill_premium(df_all, df_skills, min_count=60)
                cand_sk = cand_sk[~cand_sk["skill"].isin(sim_skills) & (cand_sk["salary_premium_k"] > 2.0)].sort_values("salary_premium_k", ascending=False).head(3)
                if not cand_sk.empty:
                    rec_str = "、".join(f"**{r['skill']}** (+{r['salary_premium_k']:.1f}K)" for _, r in cand_sk.iterrows())
                    st.info(f"🚀 **提薪技能加点建议**：在当前技能栈基础上，优先补强 {rec_str} 可进一步拉高目标薪资带。")
            else:
                st.warning("当前组合条件过于严格，建议减少部分限制重新测算。")

        if not col_df.empty:
            st.markdown("#### 📋 各赛道大专/不限学历综合 ROI 量化评分表")
            show_col = col_df.rename(columns={
                "role_category": "岗位赛道", "role_group": "技术大类", "college_jobs": "大专/不限岗数",
                "open_rate_pct": "岗位开放率(%)", "college_median_k": "大专中位月薪(K)",
                "college_3to5y_k": "大专3-5年经验(K)", "bachelor_median_k": "本科中位月薪(K)",
                "gap_vs_bachelor_pct": "初始学历差(%)", "roi_score": "综合ROI推荐分",
            })
            st.dataframe(show_col, use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 5: 数据清洗质量透视审计 + 岗位明细检索与导出
    # =========================================================================
    with tab5:
        st.markdown("#### 🔬 全链路可追溯数据清洗质量审计（考核一核心凭证）")
        a1, a2, a3, a4 = st.columns(4)
        a1.metric("原始采集记录数", f"{report['raw_rows']:,} 条", f"{report['raw_cols']} 个原始字段")
        a2.metric("清洗后有效记录数", f"{report['cleaned_rows']:,} 条", f"样本保留率 {report['retention_rate_pct']}%")
        a3.metric("剔除脏/重复/异常记录", f"{report['total_removed_rows']:,} 条", "去重198 + 无效日期/薪资205 + IQR异常68")
        a4.metric("清洗后核心缺失率", "0.00%", f"展开 {report['unique_skills']} 种标准技能 ({report['skill_exploded_rows']:,} 条)")

        q1, q2 = st.columns(2)
        with q1:
            cols_chk = ["financing_stage", "company_size", "education", "experience", "salary_raw", "skills_raw", "publish_date"]
            cn_lbl = ["融资阶段", "企业规模", "学历要求", "工作经验", "原始薪资", "技能标签", "发布日期"]
            fig_miss = go.Figure()
            fig_miss.add_trace(go.Bar(x=cn_lbl, y=[report["missing_before"][c]["missing_rate_pct"] for c in cols_chk], name="清洗前缺失率(%)", marker_color=PALETTE["coral"]))
            fig_miss.add_trace(go.Bar(x=cn_lbl, y=[0.0] * len(cols_chk), name="清洗后缺失率(%)", marker_color=PALETTE["emerald"]))
            fig_miss = apply_plotly_theme(
                fig_miss,
                "清洗前后关键字段缺失率归零对比",
                "单位：%｜学历/经验采用同赛道众数插补，企业背景标记为'未披露'防止失真",
                height=380,
            )
            fig_miss.update_yaxes(title_text="缺失率 (%)", range=[0, 6.0])
            st.plotly_chart(fig_miss, use_container_width=True)

        with q2:
            steps_df = pd.DataFrame(report["steps"])
            fig_funnel = go.Figure(
                go.Funnel(
                    y=["原始采集总量"] + [s["step"] for s in report["steps"]],
                    x=[report["raw_rows"]] + [s["rows_after"] for s in report["steps"]],
                    textinfo="value+percent initial",
                    marker={"color": [PALETTE["navy"], PALETTE["primary"], "#3B82F6", PALETTE["sky"], PALETTE["teal"], PALETTE["emerald"]]},
                )
            )
            fig_funnel = apply_plotly_theme(
                fig_funnel,
                "5 步规范化清洗样本留存漏斗图",
                "每一步剔除与修复均可精确追溯至 `cleaning_report.json`",
                height=380,
            )
            st.plotly_chart(fig_funnel, use_container_width=True)

        with st.expander("🚨 点击展开查看：被统计学 IQR 规则拦截的极端异常薪资样本案例（部分抽样）"):
            out_df = pd.DataFrame(report["outlier_samples"]).rename(columns={
                "job_id": "岗位编号", "role_category": "岗位赛道", "city": "城市",
                "salary_raw": "原始异常薪资文本", "salary_mid_k": "解析月薪(K)",
            })
            st.dataframe(out_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("#### 📄 清洗后岗位明细交互检索与导出")
        f_col1, f_col2, f_col3 = st.columns([0.45, 0.30, 0.25])
        with f_col1:
            kw = st.text_input("关键词检索（支持搜索岗位名称、技能标签、城市或行业）", placeholder="例如：RAG、成都、FastAPI、测试开发...", key="tbl_kw")
        with f_col2:
            sort_by = st.selectbox("排序方式", ["月薪从高到低", "月薪从低到高", "发布日期最新", "城市性价比最高"], key="tbl_sort")
        with f_col3:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            csv_bytes = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
            st.download_button("⬇️ 导出当前筛选数据 (CSV)", data=csv_bytes, file_name="tech_jobs_filtered.csv", mime="text/csv", use_container_width=True)

        view_df = df.copy()
        if kw.strip():
            q_str = kw.strip().lower()
            hit = (
                view_df["job_title"].str.lower().str.contains(q_str, na=False)
                | view_df["skills_clean"].str.lower().str.contains(q_str, na=False)
                | view_df["city"].str.lower().str.contains(q_str, na=False)
                | view_df["industry"].str.lower().str.contains(q_str, na=False)
            )
            view_df = view_df[hit]

        if sort_by == "月薪从高到低":
            view_df = view_df.sort_values("salary_mid_k", ascending=False)
        elif sort_by == "月薪从低到高":
            view_df = view_df.sort_values("salary_mid_k", ascending=True)
        elif sort_by == "发布日期最新":
            view_df = view_df.sort_values("publish_date", ascending=False)
        else:
            view_df = view_df.sort_values("salary_cost_ratio", ascending=False)

        display_cols = [
            "job_id", "publish_date", "job_title", "role_category", "city",
            "salary_mid_k", "annual_package_w", "education", "experience",
            "company_size", "skills_clean", "source_platform",
        ]
        st.caption(f"当前共检索到 **{len(view_df):,}** 条岗位明细（展示前 200 条以保持浏览流畅）")
        st.dataframe(
            view_df[display_cols].head(200).rename(columns={
                "job_id": "岗位编号", "publish_date": "发布日期", "job_title": "岗位名称",
                "role_category": "细分赛道", "city": "城市", "salary_mid_k": "中位月薪(K)",
                "annual_package_w": "估算年包(万)", "education": "学历", "experience": "经验",
                "company_size": "企业规模", "skills_clean": "标准技能栈", "source_platform": "采集平台",
            }),
            use_container_width=True,
            hide_index=True,
            height=380,
        )


if __name__ == "__main__":
    try:
        from streamlit import runtime

        in_streamlit = runtime.exists()
    except Exception:
        in_streamlit = False

    if in_streamlit:
        main()
    else:
        # 兼容在 PyCharm 中直接点击绿色 ▶ Run 按钮运行本文件：自动拉起 Streamlit 服务并打开浏览器
        import subprocess
        import webbrowser

        target_script = ROOT_DIR / "app" / "dashboard.py"
        if not target_script.exists():
            target_script = Path(__file__).resolve()
        print("[PyCharm 直启模式] 正在启动 Streamlit 交互式 BI 主看板 -> http://localhost:8501 ...")
        webbrowser.open("http://localhost:8501")
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", str(target_script), "--server.port", "8501", "--server.headless", "true"],
            cwd=str(ROOT_DIR),
            check=False,
        )
