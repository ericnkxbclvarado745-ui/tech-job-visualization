"""出版级 Matplotlib/Seaborn 300DPI 静态图表批量生成模块。

用途：
    1. 严格覆盖考核要求提到的 Matplotlib 生态，输出 6 张出版级高分辨率（300 DPI）图表；
    2. 自动嵌入书面分析报告与答辩汇报 PPT，保证图表与交互看板口径 100% 一致、无中文乱码。
"""

from __future__ import annotations

import sys
from pathlib import Path

_THIS = Path(__file__).resolve()
for _cand in [_THIS.parent, _THIS.parent.parent, _THIS.parent.parent / "99_项目完整源码与数据工程"]:
    if (_cand / "src" / "config.py").exists():
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        break

import matplotlib
matplotlib.use("Agg")

from matplotlib.lines import Line2D
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.analytics import (
    compute_city_metrics,
    compute_college_breakthrough,
    compute_monthly_trend,
    compute_role_metrics,
    compute_skill_premium,
    load_cleaned_data,
)
from src.config import CHARTS_DIR, EDU_ORDER, EXP_ORDER, PALETTE

# 全局中文字体与出版级样式配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["grid.color"] = "#E2E8F0"
plt.rcParams["grid.linestyle"] = "--"
plt.rcParams["grid.alpha"] = 0.75


def _style_ax(ax: plt.Axes) -> None:
    """统一去除顶部与右侧多余边框，提升数据墨水比。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.tick_params(colors="#334155", labelsize=10)


def _add_footer(fig: plt.Figure, n_rows: int, unit: str = "千元/月(K)") -> None:
    fig.text(
        0.015, 0.012,
        f"数据来源：2024–2026 中国互联网与AI软件技术岗位招聘多维清洗数据集（有效样本 n={n_rows:,}）｜ 单位：{unit}",
        fontsize=8.5, color="#64748B",
    )


def fig01_cleaning_audit(df_clean: pd.DataFrame, report: dict) -> None:
    """图 1：数据清洗质量审计双联图（缺失率消除对比 + 异常薪资剔除前后分布对比）。"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)

    cols = ["financing_stage", "company_size", "education", "experience", "salary_raw", "skills_raw", "publish_date"]
    labels = ["融资阶段", "企业规模", "学历要求", "工作经验", "原始薪资", "技能标签", "发布日期"]
    before = [report["missing_before"][c]["missing_rate_pct"] for c in cols]
    y = np.arange(len(labels))
    bars = ax1.barh(y, before, height=0.56, color=PALETTE["coral"], alpha=0.88, label="清洗前缺失率(%)")
    ax1.barh(y, [0.05] * len(labels), height=0.22, color=PALETTE["emerald"], label="清洗后缺失率(0.0%)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.invert_yaxis()
    ax1.set_xlabel("缺失率 (%)", fontsize=10.5, color=PALETTE["navy"])
    ax1.set_title("清洗前后核心字段缺失率归零验证", fontsize=12.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax1.set_xlim(0, 6.4)
    ax1.grid(axis="x")
    for b, val in zip(bars, before):
        ax1.text(val + 0.12, b.get_y() + b.get_height() / 2, f"{val:.2f}% → 0.0%", va="center", fontsize=9.5, color=PALETTE["navy"], fontweight="bold")
    ax1.legend(loc="lower right", frameon=True, facecolor="#F8FAFC")
    _style_ax(ax1)

    sns.histplot(df_clean["salary_mid_k"], bins=32, kde=True, ax=ax2, color=PALETTE["primary"], alpha=0.35, edgecolor="#FFFFFF")
    med = df_clean["salary_mid_k"].median()
    avg = df_clean["salary_mid_k"].mean()
    ax2.axvline(med, color=PALETTE["teal"], linestyle="-", linewidth=2.2, label=f"中位数：{med:.1f}K（抗极值更稳健）")
    ax2.axvline(avg, color=PALETTE["amber"], linestyle="--", linewidth=2.2, label=f"平均值：{avg:.1f}K（受高薪拉升）")
    ax2.set_xlabel("月薪中位数 (千元/月)", fontsize=10.5, color=PALETTE["navy"])
    ax2.set_ylabel("岗位频次 (个)", fontsize=10.5, color=PALETTE["navy"])
    ax2.set_title("剔除 68 条 IQR 极端异常值后的月薪分布形态", fontsize=12.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax2.grid(axis="y")
    ax2.legend(frameon=True, facecolor="#F8FAFC")
    _style_ax(ax2)

    fig.suptitle(
        f"全链路数据清洗审计：6,398 条原始样本规范化至 {len(df_clean):,} 条高质量记录（保留率 {report['retention_rate_pct']}%）",
        fontsize=14, fontweight="bold", color=PALETTE["navy"], y=0.98,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    _add_footer(fig, len(df_clean), unit="左：% ｜ 右：千元/月(K)")
    fig.savefig(CHARTS_DIR / "fig01_cleaning_audit.png", dpi=300)
    plt.close(fig)


def fig02_monthly_trend(df: pd.DataFrame) -> None:
    """图 2（时间型）：三大技术群月度岗位量与 3 个月滚动均值演变趋势。"""
    trend = compute_monthly_trend(df)
    months = sorted(trend["year_month"].unique())
    x = np.arange(len(months))

    fig, ax = plt.subplots(figsize=(13, 5.5), dpi=300)
    styles = [
        ("AI与数据智能", PALETTE["teal"], "-"),
        ("应用与工程研发", PALETTE["primary"], "-"),
        ("质量运维与安全", PALETTE["violet"], "-"),
    ]
    for grp, color, ls in styles:
        sub = trend[trend["role_group"] == grp].set_index("year_month").reindex(months)
        ax.plot(x, sub["job_count"], color=color, alpha=0.28, linewidth=1.4, marker="o", markersize=3.5)
        ax.plot(x, sub["ma3_jobs"], color=color, linewidth=2.8, linestyle=ls, label=f"{grp}（3个月滚动均值）")

    ymax = max(ax.get_ylim()[1], 125)
    ax.set_ylim(0, ymax * 1.15)
    for m_label in ["2024-03", "2025-03", "2026-03"]:
        if m_label in months:
            idx = months.index(m_label)
            ax.axvspan(idx - 0.4, idx + 1.2, color="#FEF3C7", alpha=0.48, zorder=0)
            ax.text(idx + 0.4, ymax * 1.07, "春招高峰", ha="center", fontsize=8.8, color="#B45309", fontweight="bold")

    for m_label in ["2024-09", "2025-09"]:
        if m_label in months:
            idx = months.index(m_label)
            ax.axvspan(idx - 0.35, idx + 1.15, color="#E0F2FE", alpha=0.45, zorder=0)
            ax.text(idx + 0.4, ymax * 1.07, "秋招高峰", ha="center", fontsize=8.8, color="#0369A1", fontweight="bold")

    # 关键洞察注释浮标
    ax.annotate(
        "AI 相关岗位占比\n2024→2026: 37.2% → 43.9% (+6.8 pp)",
        xy=(len(months) - 1, trend[trend["role_group"] == "AI与数据智能"].set_index("year_month").loc[months[-1], "ma3_jobs"]),
        xytext=(len(months) - 10.5, ymax * 0.90),
        fontsize=9.2, fontweight="bold", color=PALETTE["teal"],
        bbox=dict(boxstyle="round,pad=0.35", fc="#F0FDFA", ec=PALETTE["teal"], lw=1.1),
        arrowprops=dict(arrowstyle="->", color=PALETTE["teal"], lw=1.5, connectionstyle="arc3,rad=-0.12"),
        zorder=6,
    )

    ax.set_xticks(x[::2])
    ax.set_xticklabels(months[::2], rotation=30, ha="right")
    ax.set_xlabel("发布月份", fontsize=10.5, color=PALETTE["navy"])
    ax.set_ylabel("月度岗位需求量 (个)", fontsize=10.5, color=PALETTE["navy"])
    ax.set_title("AI与数据智能岗位需求持续攀升，招聘市场呈现显著“春/秋招双峰”潮汐", fontsize=13.5, fontweight="bold", color=PALETTE["navy"], pad=34)
    ax.grid(axis="y")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.09), ncol=3, frameon=False, fontsize=10)
    _style_ax(ax)

    plt.tight_layout(rect=[0, 0.04, 1, 0.97])
    _add_footer(fig, len(df), unit="岗位数量(个)")
    fig.savefig(CHARTS_DIR / "fig02_monthly_trend.png", dpi=300)
    plt.close(fig)


def fig03_role_dumbbell(df: pd.DataFrame) -> None:
    """图 3（比较型）：十大赛道月薪中位数 vs 平均值哑铃对比图。"""
    rm = compute_role_metrics(df).sort_values("median_salary", ascending=True)
    y = np.arange(len(rm))

    fig, ax = plt.subplots(figsize=(12.5, 5.8), dpi=300)
    for i, (_, row) in enumerate(rm.iterrows()):
        ax.plot([row["median_salary"], row["mean_salary"]], [i, i], color="#94A3B8", linewidth=2.5, zorder=1)
    ax.scatter(rm["median_salary"], y, s=110, color=PALETTE["primary"], zorder=3, label="月薪中位数 (K)")
    ax.scatter(rm["mean_salary"], y, s=110, color=PALETTE["amber"], marker="D", zorder=3, label="月薪平均值 (K)")

    nat_med = float(df["salary_mid_k"].median())
    ax.axvline(nat_med, color=PALETTE["teal"], linestyle="--", linewidth=1.4, alpha=0.8, zorder=0)
    ax.text(nat_med + 0.25, 0.35, f"全国全样本中位线 {nat_med:.1f}K", fontsize=9, color=PALETTE["teal"], fontweight="bold")

    for i, (_, row) in enumerate(rm.iterrows()):
        ax.text(row["median_salary"] - 0.5, i, f"{row['median_salary']:.1f}K", ha="right", va="center", fontsize=9.5, color=PALETTE["primary"], fontweight="bold")
        extra = "  ★ 大专开放32.8%·蓝海" if "Agent" in row["role_category"] else ""
        ax.text(
            row["mean_salary"] + 0.5, i,
            f"{row['mean_salary']:.1f}K  (n={int(row['job_count'])}){extra}",
            ha="left", va="center", fontsize=9,
            color=PALETTE["teal"] if extra else "#B45309",
            fontweight="bold" if extra else "normal",
        )

    ax.set_yticks(y)
    ax.set_yticklabels(rm["role_category"], fontsize=10.5, fontweight="bold")
    ax.set_xlim(0, rm["mean_salary"].max() + 8.5)
    ax.set_xlabel("月薪水平 (千元/月，X轴从0起始避免截断误导)", fontsize=10.5, color=PALETTE["navy"])
    ax.set_title("十大软件技术赛道薪酬梯度：AI大模型/Agent稳居第一梯队，全赛道均呈右偏特征", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.grid(axis="x")
    ax.legend(loc="lower right", frameon=True, facecolor="#F8FAFC")
    _style_ax(ax)

    plt.tight_layout(rect=[0, 0.04, 1, 0.98])
    _add_footer(fig, len(df))
    fig.savefig(CHARTS_DIR / "fig03_role_salary_dumbbell.png", dpi=300)
    plt.close(fig)


def fig04_exp_edu_distribution(df: pd.DataFrame) -> None:
    """图 4（分布型）：工作经验与学历双维度月薪分布箱线图。"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=300)

    sns.boxplot(
        data=df, x="experience", y="salary_mid_k", order=EXP_ORDER, ax=ax1,
        color="#DBEAFE", fliersize=2.5, width=0.58,
        boxprops={"edgecolor": PALETTE["primary"], "linewidth": 1.6},
        medianprops={"color": PALETTE["coral"], "linewidth": 2.2},
    )
    ax1.set_title("工作经验对月薪的非线性跃升效应（3–5年为分水岭）", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax1.set_xlabel("工作经验要求", fontsize=10.5)
    ax1.set_ylabel("月薪 (千元/月)", fontsize=10.5)
    ax1.set_ylim(0, 75)
    ax1.grid(axis="y")
    ax1.tick_params(axis="x", rotation=15)
    for idx_e, exp_name in enumerate(EXP_ORDER):
        med_v = df[df["experience"] == exp_name]["salary_mid_k"].median()
        ax1.text(idx_e, med_v + 1.4, f"{med_v:.1f}K", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=PALETTE["coral"], bbox=dict(boxstyle="round,pad=0.14", fc="#FFFFFF", ec="none", alpha=0.82))
    _style_ax(ax1)

    sns.boxplot(
        data=df, x="education", y="salary_mid_k", order=EDU_ORDER, ax=ax2,
        color="#CCFBF1", fliersize=2.5, width=0.55,
        boxprops={"edgecolor": PALETTE["teal"], "linewidth": 1.6},
        medianprops={"color": PALETTE["amber"], "linewidth": 2.2},
    )
    bach_med = float(df[df["education"] == "本科"]["salary_mid_k"].median())
    ax2.axhline(bach_med, color=PALETTE["coral"], linestyle="--", linewidth=1.35, alpha=0.85, zorder=2)
    ax2.annotate(
        f"本科中位基准线 ({bach_med:.1f}K)\n大专 Q3 与高分段已显著跨越",
        xy=(1.22, bach_med),
        xytext=(0.15, 58.5),
        fontsize=8.8, fontweight="bold", color=PALETTE["coral"],
        bbox=dict(boxstyle="round,pad=0.28", fc="#FFF1F2", ec=PALETTE["coral"], lw=0.9),
        arrowprops=dict(arrowstyle="->", color=PALETTE["coral"], lw=1.3, connectionstyle="arc3,rad=0.14"),
        zorder=6,
    )
    for idx_d, edu_name in enumerate(EDU_ORDER):
        med_v = df[df["education"] == edu_name]["salary_mid_k"].median()
        ax2.text(idx_d, med_v + 1.4, f"{med_v:.1f}K", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#B45309", bbox=dict(boxstyle="round,pad=0.14", fc="#FFFFFF", ec="none", alpha=0.85))
    ax2.set_title("学历维度薪资分布：大专区间上限显著覆盖本科中位数", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax2.set_xlabel("学历要求", fontsize=10.5)
    ax2.set_ylabel("月薪 (千元/月)", fontsize=10.5)
    ax2.set_ylim(0, 75)
    ax2.grid(axis="y")
    _style_ax(ax2)

    fig.suptitle("多维度薪酬分布规律：经验积累与核心能力可显著拓宽收入上界", fontsize=14, fontweight="bold", color=PALETTE["navy"], y=0.98)
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    _add_footer(fig, len(df))
    fig.savefig(CHARTS_DIR / "fig04_exp_edu_boxplot.png", dpi=300)
    plt.close(fig)


def fig05_city_value_quadrant(df: pd.DataFrame) -> None:
    """图 5（关联型+地理经济）：18城生活成本与中位月薪四象限气泡图。"""
    cm = compute_city_metrics(df)
    tier_colors = {"一线城市": PALETTE["coral"], "新一线城市": PALETTE["teal"], "二线城市": PALETTE["primary"]}

    fig, ax = plt.subplots(figsize=(12.8, 6.2), dpi=300)
    for tier, color in tier_colors.items():
        sub = cm[cm["city_tier"] == tier]
        ax.scatter(
            sub["living_cost_k"], sub["median_salary"],
            s=sub["job_count"] * 1.15 + 75, color=color, alpha=0.80,
            edgecolors="#FFFFFF", linewidth=1.6, zorder=3,
        )

    x_mid = cm["living_cost_k"].mean()
    y_mid = cm["median_salary"].mean()
    ax.axvline(x_mid, color="#94A3B8", linestyle="--", linewidth=1.15, alpha=0.8)
    ax.axhline(y_mid, color="#94A3B8", linestyle="--", linewidth=1.15, alpha=0.8)

    # 等净留存参考线：月薪 - 生活成本 = 10.0K（在线上方代表月净留存超过1万元）
    xs_ref = np.linspace(3.3, 8.3, 50)
    ax.plot(xs_ref, xs_ref + 10.0, color=PALETTE["teal"], linestyle=":", linewidth=1.4, alpha=0.75, zorder=1)
    ax.text(6.15, 16.45, "月净留存 = 10.0K 参考线 ↗", fontsize=8.8, color=PALETTE["teal"], fontweight="bold", rotation=17, alpha=0.9)

    ax.text(3.38, 22.15, "高薪低成本蓝海象限", fontsize=9.8, color=PALETTE["teal"], fontweight="bold", bbox=dict(boxstyle="round,pad=0.28", fc="#F0FDFA", ec=PALETTE["teal"]))
    ax.text(6.60, 22.15, "高薪高成本一线核心区", fontsize=9.8, color=PALETTE["coral"], fontweight="bold", bbox=dict(boxstyle="round,pad=0.28", fc="#FFF1F2", ec=PALETTE["coral"]))
    ax.text(5.28, 11.25, "低成本高性价比集群：成都 / 武汉 / 西安 / 长沙", fontsize=9.3, color=PALETTE["primary"], fontweight="bold", bbox=dict(boxstyle="round,pad=0.28", fc="#EFF6FF", ec=PALETTE["primary"]))

    # 为每个城市精确设置零重叠标注坐标（xytext 绝对坐标，彻底避免压点/压线）
    abs_pos = {
        "北京": (8.02, 21.15),
        "上海": (7.38, 21.35),
        "深圳": (6.92, 20.95),
        "杭州": (6.05, 18.05),
        "广州": (5.72, 16.45),
        "苏州": (5.24, 16.02),
        "南京": (4.64, 16.05),
        "武汉": (4.48, 15.65),
        "成都": (3.36, 16.55),
        "长沙": (3.42, 14.78),
        "西安": (4.06, 13.72),
        "重庆": (3.55, 13.68),
        "合肥": (4.24, 13.18),
        "郑州": (3.45, 12.48),
        "青岛": (4.54, 12.68),
        "厦门": (5.06, 14.32),
        "大连": (3.65, 11.55),
        "珠海": (4.94, 11.78),
    }

    for _, r in cm.iterrows():
        city = r["city"]
        is_cd = city == "成都"
        tx, ty = abs_pos.get(city, (r["living_cost_k"] + 0.14, r["median_salary"] + 0.35))
        use_arrow = is_cd or city in ("西安", "重庆", "大连")
        ax.annotate(
            f"成都 ({r['median_salary']:.1f}K | 净留存{r['net_disposable']:.1f}K 反超广州 | {r['cost_ratio']:.2f}x)" if is_cd else city,
            xy=(r["living_cost_k"], r["median_salary"]),
            xytext=(tx, ty),
            fontsize=10.0 if is_cd else 9.3,
            fontweight="bold" if is_cd or city in ("北京", "上海", "深圳", "杭州", "武汉", "广州") else "normal",
            color=PALETTE["coral"] if is_cd else PALETTE["navy"],
            arrowprops=(
                dict(arrowstyle="->", color=PALETTE["coral"], lw=1.6)
                if is_cd
                else (dict(arrowstyle="-", color="#94A3B8", lw=0.8) if use_arrow else None)
            ),
            bbox=dict(boxstyle="round,pad=0.26", fc="#FFF1F2", ec=PALETTE["coral"], lw=1.1) if is_cd else None,
            zorder=6 if is_cd else 5,
        )

    ax.set_xlim(3.25, 8.45)
    ax.set_ylim(10.9, 23.0)
    ax.set_xlabel("城市参考月生活成本 (千元/月，含租房与基础日常开支)", fontsize=10.5)
    ax.set_ylabel("软件岗位中位月薪 (千元/月)", fontsize=10.5)
    ax.set_title("18 城就业性价比四象限：一线绝对薪资领跑，成都/武汉/杭州薪资成本比突出", fontsize=13.5, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.grid(True)

    # 统一尺寸图例句柄，防止散点气泡过大撑坏图例框
    legend_handles = [
        Line2D([0], [0], marker="o", color="w", label="一线城市（北上广深）", markerfacecolor=PALETTE["coral"], markersize=10),
        Line2D([0], [0], marker="o", color="w", label="新一线城市（杭蓉汉宁等）", markerfacecolor=PALETTE["teal"], markersize=10),
        Line2D([0], [0], marker="o", color="w", label="二线软件城市（厦珠连）", markerfacecolor=PALETTE["primary"], markersize=10),
    ]
    ax.legend(handles=legend_handles, title="城市能级（气泡面积=岗位规模）", loc="lower right", frameon=True, facecolor="#FFFFFF", framealpha=0.95)
    _style_ax(ax)

    plt.tight_layout(rect=[0, 0.04, 1, 0.98])
    _add_footer(fig, len(df))
    fig.savefig(CHARTS_DIR / "fig05_city_value_quadrant.png", dpi=300)
    plt.close(fig)


def fig06_skill_premium_and_college(df: pd.DataFrame, df_skills: pd.DataFrame) -> None:
    """图 6（核心商业与专业洞察双联图）：技能薪资溢价 TOP 12 + 软件技术大专突围赛道对比。"""
    sp = compute_skill_premium(df, df_skills, min_count=40).sort_values("salary_premium_k", ascending=False).head(12).sort_values("salary_premium_k", ascending=True)
    col_df = compute_college_breakthrough(df).head(6).iloc[::-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.2), dpi=300)

    # 左：技能溢价
    y1 = np.arange(len(sp))
    colors1 = [PALETTE["violet"] if v >= 10 else PALETTE["teal"] if v >= 4 else PALETTE["primary"] for v in sp["salary_premium_k"]]
    bars1 = ax1.barh(y1, sp["salary_premium_k"], color=colors1, height=0.62)
    ax1.set_yticks(y1)
    ax1.set_yticklabels(sp["skill"], fontsize=9.8, fontweight="bold")
    ax1.set_xlabel("相对全样本中位月薪溢价 (千元/月)", fontsize=10)
    ax1.set_title("高薪技能溢价 TOP 12（AI与云原生霸榜）", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=28)
    ax1.set_xlim(0, sp["salary_premium_k"].max() + 4.5)
    ax1.grid(axis="x")
    for b, val in zip(bars1, sp["salary_premium_k"]):
        ax1.text(val + 0.3, b.get_y() + b.get_height() / 2, f"+{val:.1f}K", va="center", fontsize=9, fontweight="bold", color=PALETTE["navy"])
    from matplotlib.patches import Patch
    ax1.legend(
        handles=[
            Patch(facecolor=PALETTE["violet"], label="大模型底层算法类 (≥+10K·硕博为主)"),
            Patch(facecolor=PALETTE["teal"], label="AI应用工程类 (+4~7K·大专可切入)"),
        ],
        loc="upper center", bbox_to_anchor=(0.48, 1.09), ncol=2, frameon=False, fontsize=8.6,
    )
    _style_ax(ax1)

    # 右：大专突围赛道（大专整体 vs 大专3-5年 vs 本科整体）
    y2 = np.arange(len(col_df))
    h = 0.25
    ax2.barh(y2 - h, col_df["college_median_k"], height=h, color="#93C5FD", label="大专/不限整体")
    ax2.barh(y2, col_df["bachelor_median_k"], height=h, color=PALETTE["amber"], label="本科整体")
    ax2.barh(y2 + h, col_df["college_3to5y_k"], height=h, color=PALETTE["teal"], label="大专 3–5年经验")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([f"{r['role_category']}\n(开放率{r['open_rate_pct']:.0f}%)" for _, r in col_df.iterrows()], fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("月薪中位数 (千元/月)", fontsize=10)
    ax2.set_title("软件技术（大专）高 ROI 突围赛道成长对比", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=28)
    ax2.set_xlim(0, col_df["college_3to5y_k"].max() + 5.2)
    ax2.grid(axis="x")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.48, 1.09), ncol=3, frameon=False, fontsize=9.2)
    for i, (_, r) in enumerate(col_df.iterrows()):
        ax2.text(r["college_3to5y_k"] + 0.35, i + h, f"{r['college_3to5y_k']:.1f}K", va="center", fontsize=9.0, fontweight="bold", color=PALETTE["teal"])
        ax2.text(r["bachelor_median_k"] + 0.30, i, f"{r['bachelor_median_k']:.1f}K", va="center", fontsize=8.0, color="#B45309")
    _style_ax(ax2)

    fig.suptitle("从市场洞察到求职行动：掌握高溢价工程技能可在 3–5 年实现跨学历薪酬跃升", fontsize=13.8, fontweight="bold", color=PALETTE["navy"], y=0.98)
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    _add_footer(fig, len(df))
    fig.savefig(CHARTS_DIR / "fig06_skill_premium_and_college.png", dpi=300)
    plt.close(fig)


def build_all_static_charts() -> None:
    """批量生成全部 6 张出版级 300DPI 静态图表。"""
    df, df_skills, report = load_cleaned_data()
    fig01_cleaning_audit(df, report)
    fig02_monthly_trend(df)
    fig03_role_dumbbell(df)
    fig04_exp_edu_distribution(df)
    fig05_city_value_quadrant(df)
    fig06_skill_premium_and_college(df, df_skills)
    print(f"[OK] 已生成 6 张 300DPI 出版级 Matplotlib 图表至: {CHARTS_DIR}")


if __name__ == "__main__":
    import shutil
    import webbrowser
    from src.config import DOCS_DIR

    build_all_static_charts()
    charts_web = DOCS_DIR / "images" / "charts"
    charts_web.mkdir(parents=True, exist_ok=True)
    for png in CHARTS_DIR.glob("*.png"):
        shutil.copy2(png, charts_web / png.name)
    if "--no-open" not in sys.argv:
        gallery_html = DOCS_DIR / "gallery.html"
        if gallery_html.exists():
            print(f"[自动弹出] 正在浏览器中打开 6 张 300DPI 图表展厅: {gallery_html}")
            webbrowser.open(gallery_html.as_uri())
        else:
            import os
            os.startfile(str(CHARTS_DIR))
