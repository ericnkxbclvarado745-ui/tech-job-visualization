"""核心统计分析与动态业务洞察引擎。

提供多维度聚合指标计算、技能薪资溢价测算、城市净留存性价比评估、
软件技术（大专）高性价比突围赛道测算及随筛选条件动态生成的业务洞察结论。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

_THIS = Path(__file__).resolve()
for _cand in [_THIS.parent, _THIS.parent.parent, _THIS.parent.parent / "99_项目完整源码与数据工程"]:
    if (_cand / "src" / "config.py").exists():
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        break

import numpy as np
import pandas as pd

from src.config import (
    CITY_META,
    CLEANED_DATA_PATH,
    CLEANING_REPORT_PATH,
    EDU_ORDER,
    EXP_ORDER,
    SKILL_EXPLODED_PATH,
)


def load_cleaned_data() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """读取清洗后的标准数据集、技能展开表与清洗审计报告。"""
    df = pd.read_csv(CLEANED_DATA_PATH, encoding="utf-8-sig")
    df_skills = pd.read_csv(SKILL_EXPLODED_PATH, encoding="utf-8-sig")
    with open(CLEANING_REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)
    return df, df_skills, report


def compute_kpi_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """计算当前筛选切片下的核心 KPI 概览指标。"""
    if df.empty:
        return {
            "total_jobs": 0, "median_salary": 0.0, "mean_salary": 0.0,
            "ai_share_pct": 0.0, "college_share_pct": 0.0,
            "avg_annual_w": 0.0, "yoy_ai_growth_pct": 0.0,
        }

    # 计算 2026 vs 2024 AI 相关岗位占比变化（百分点）
    y24 = df[df["year"] == 2024]
    y26 = df[df["year"] == 2026]
    ai_24 = float(y24["is_ai_related"].mean() * 100) if len(y24) > 0 else 0.0
    ai_26 = float(y26["is_ai_related"].mean() * 100) if len(y26) > 0 else 0.0

    return {
        "total_jobs": int(len(df)),
        "median_salary": round(float(df["salary_mid_k"].median()), 1),
        "mean_salary": round(float(df["salary_mid_k"].mean()), 1),
        "ai_share_pct": round(float(df["is_ai_related"].mean() * 100), 1),
        "ai_share_delta_pp": round(ai_26 - ai_24, 1),
        "college_share_pct": round(float(df["college_friendly"].mean() * 100), 1),
        "avg_annual_w": round(float(df["annual_package_w"].median()), 1),
        "mean_net_k": round(float(df["net_disposable_k"].median()), 1),
    }


def compute_city_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """按城市聚合岗位量、薪资中位数/均值、净留存性价比与 AI 岗占比。"""
    if df.empty:
        return pd.DataFrame()
    g = (
        df.groupby(["city", "province", "city_tier", "lon", "lat", "living_cost_k"], as_index=False)
        .agg(
            job_count=("job_id", "count"),
            median_salary=("salary_mid_k", "median"),
            mean_salary=("salary_mid_k", "mean"),
            net_disposable=("net_disposable_k", "median"),
            cost_ratio=("salary_cost_ratio", "median"),
            ai_ratio=("is_ai_related", "mean"),
            college_ratio=("college_friendly", "mean"),
        )
    )
    g["median_salary"] = g["median_salary"].round(2)
    g["mean_salary"] = g["mean_salary"].round(2)
    g["net_disposable"] = g["net_disposable"].round(2)
    g["cost_ratio"] = g["cost_ratio"].round(2)
    g["ai_ratio_pct"] = (g["ai_ratio"] * 100).round(1)
    g["college_ratio_pct"] = (g["college_ratio"] * 100).round(1)
    return g.sort_values("job_count", ascending=False).reset_index(drop=True)


def compute_role_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """按十大岗位赛道聚合核心指标（含四象限散点所需的门槛/技能数维度）。"""
    if df.empty:
        return pd.DataFrame()
    g = (
        df.groupby(["role_group", "role_category"], as_index=False)
        .agg(
            job_count=("job_id", "count"),
            median_salary=("salary_mid_k", "median"),
            mean_salary=("salary_mid_k", "mean"),
            q25_salary=("salary_mid_k", lambda s: s.quantile(0.25)),
            q75_salary=("salary_mid_k", lambda s: s.quantile(0.75)),
            avg_skill_cnt=("skill_count", "mean"),
            college_ratio=("college_friendly", "mean"),
            ai_ratio=("is_ai_related", "mean"),
            median_annual_w=("annual_package_w", "median"),
        )
    )
    for c in ["median_salary", "mean_salary", "q25_salary", "q75_salary", "avg_skill_cnt", "median_annual_w"]:
        g[c] = g[c].round(2)
    g["college_ratio_pct"] = (g["college_ratio"] * 100).round(1)
    g["ai_ratio_pct"] = (g["ai_ratio"] * 100).round(1)
    return g.sort_values("median_salary", ascending=False).reset_index(drop=True)


def compute_monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """计算按月度与三大技术群的岗位数量、中位薪资及 3 个月滚动均值。"""
    if df.empty:
        return pd.DataFrame()
    g = (
        df.groupby(["year_month", "role_group"], as_index=False)
        .agg(
            job_count=("job_id", "count"),
            median_salary=("salary_mid_k", "median"),
            mean_salary=("salary_mid_k", "mean"),
        )
        .sort_values(["role_group", "year_month"])
    )
    g["ma3_jobs"] = (
        g.groupby("role_group")["job_count"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(1)
    )
    g["ma3_salary"] = (
        g.groupby("role_group")["median_salary"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(2)
    )
    g["median_salary"] = g["median_salary"].round(2)
    return g


def compute_skill_premium(df: pd.DataFrame, df_skills: pd.DataFrame, min_count: int = 35) -> pd.DataFrame:
    """量化测算每项核心技能的需求频次与独立薪资溢价（相对全样本中位薪资差值）。"""
    if df.empty or df_skills.empty:
        return pd.DataFrame()
    valid_ids = set(df["job_id"])
    sub = df_skills[df_skills["job_id"].isin(valid_ids)]
    if sub.empty:
        return pd.DataFrame()

    baseline_median = float(df["salary_mid_k"].median())
    g = (
        sub.groupby("skill", as_index=False)
        .agg(
            demand_count=("job_id", "nunique"),
            median_salary=("salary_mid_k", "median"),
            mean_salary=("salary_mid_k", "mean"),
        )
    )
    g = g[g["demand_count"] >= min(min_count, max(5, int(len(df) * 0.015)))].copy()
    g["demand_share_pct"] = (g["demand_count"] / len(df) * 100.0).round(1)
    g["salary_premium_k"] = (g["median_salary"] - baseline_median).round(2)
    g["median_salary"] = g["median_salary"].round(2)
    g["mean_salary"] = g["mean_salary"].round(2)
    return g.sort_values("demand_count", ascending=False).reset_index(drop=True)


def compute_college_breakthrough(df: pd.DataFrame) -> pd.DataFrame:
    """针对软件技术（大专）专业学生：量化对比各赛道大专岗占比、起薪与3-5年成长薪资。"""
    if df.empty:
        return pd.DataFrame()
    rows = []
    for role, grp in df.groupby("role_category"):
        col_df = grp[grp["education"].isin(["大专", "不限"])]
        bac_df = grp[grp["education"] == "本科"]
        col_mid = grp[(grp["education"].isin(["大专", "不限"])) & (grp["experience"].isin(["3-5年", "5-10年"]))]
        if len(col_df) < 10:
            continue
        col_med = float(col_df["salary_mid_k"].median())
        bac_med = float(bac_df["salary_mid_k"].median()) if len(bac_df) >= 5 else col_med
        col_exp35 = float(col_mid["salary_mid_k"].median()) if len(col_mid) >= 5 else col_med
        open_rate = float(len(col_df) / len(grp) * 100.0)
        gap_pct = float((col_med - bac_med) / bac_med * 100.0) if bac_med > 0 else 0.0
        # 综合推荐指数：兼顾岗位开放度(40%) + 3-5年成长上限(40%) + 缩小本科差距度(20%)
        roi_score = round(
            min(open_rate, 60.0) / 60.0 * 40.0
            + min(col_exp35, 32.0) / 32.0 * 40.0
            + max(0.0, 1.0 + gap_pct / 50.0) * 20.0,
            1,
        )
        rows.append({
            "role_category": role,
            "role_group": grp["role_group"].iloc[0],
            "college_jobs": int(len(col_df)),
            "open_rate_pct": round(open_rate, 1),
            "college_median_k": round(col_med, 1),
            "bachelor_median_k": round(bac_med, 1),
            "college_3to5y_k": round(col_exp35, 1),
            "gap_vs_bachelor_pct": round(gap_pct, 1),
            "roi_score": roi_score,
        })
    return pd.DataFrame(rows).sort_values("roi_score", ascending=False).reset_index(drop=True)


def compute_correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """将有序分类特征数值编码后，计算影响软件岗位月薪的皮尔逊相关系数矩阵。"""
    if df.empty:
        return pd.DataFrame()
    edu_rank = {k: i for i, k in enumerate(EDU_ORDER)}
    exp_rank = {k: i for i, k in enumerate(EXP_ORDER)}
    tier_rank = {"一线城市": 3, "新一线城市": 2, "二线城市": 1}

    num_df = pd.DataFrame({
        "月薪中位数(K)": df["salary_mid_k"],
        "估算年包(万)": df["annual_package_w"],
        "工作经验等级": df["experience"].map(exp_rank).fillna(2),
        "学历门槛等级": df["education"].map(edu_rank).fillna(1),
        "城市能级": df["city_tier"].map(tier_rank).fillna(2),
        "要求技能数量": df["skill_count"],
        "AI相关程度": df["is_ai_related"].astype(int),
    })
    return num_df.corr().round(2)


def generate_dynamic_insights(df: pd.DataFrame, df_skills: pd.DataFrame) -> List[Dict[str, str]]:
    """根据当前筛选条件下的数据切片，动态计算并输出结构化商业洞察卡片。"""
    if len(df) < 10:
        return [{
            "tag": "提示",
            "title": "当前筛选样本量较少",
            "body": f"当前条件下仅匹配 {len(df)} 条岗位记录，建议放宽左侧筛选范围以获取更具统计显著性的趋势结论。",
        }]

    role_df = compute_role_metrics(df)
    city_df = compute_city_metrics(df)
    skill_df = compute_skill_premium(df, df_skills, min_count=15)
    col_df = compute_college_breakthrough(df)

    insights: List[Dict[str, str]] = []

    # 洞察 1：高薪领跑赛道与均值/中位数偏态提醒
    top_role = role_df.iloc[0]
    med_all = float(df["salary_mid_k"].median())
    mean_all = float(df["salary_mid_k"].mean())
    insights.append({
        "tag": "赛道薪酬格局",
        "title": f"「{top_role['role_category']}」领跑薪酬榜，中位月薪达 {top_role['median_salary']:.1f}K",
        "body": (
            f"当前筛选样本共 {len(df):,} 条，全样本月薪中位数为 {med_all:.1f}K（均值 {mean_all:.1f}K，"
            f"右偏特征明显，使用中位数评估更稳健）。其中 {top_role['role_category']} 以 "
            f"{top_role['median_salary']:.1f}K 居首，年包中位数约 {top_role['median_annual_w']:.1f} 万元。"
        ),
    })

    # 洞察 2：城市性价比与新一线突围
    if not city_df.empty:
        top_salary_city = city_df.sort_values("median_salary", ascending=False).iloc[0]
        new_tier1 = city_df[city_df["city_tier"] == "新一线城市"]
        if not new_tier1.empty:
            best_value_city = new_tier1.sort_values("cost_ratio", ascending=False).iloc[0]
            cd_row = city_df[city_df["city"] == "成都"]
            cd_extra = (
                f"本地核心枢纽「成都」岗位量达 {int(cd_row.iloc[0]['job_count'])} 个，"
                f"月薪中位数 {cd_row.iloc[0]['median_salary']:.1f}K，薪资/生活成本比达 {cd_row.iloc[0]['cost_ratio']:.2f} 倍。"
                if not cd_row.empty else ""
            )
            insights.append({
                "tag": "城市性价比",
                "title": f"一线看「{top_salary_city['city']}」，新一线性价比首选「{best_value_city['city']}」",
                "body": (
                    f"{top_salary_city['city']} 绝对中位月薪最高（{top_salary_city['median_salary']:.1f}K）；"
                    f"但扣除参考月生活成本后，新一线中 {best_value_city['city']} 薪资成本比达 "
                    f"{best_value_city['cost_ratio']:.2f} 倍（月净留存 {best_value_city['net_disposable']:.1f}K）。{cd_extra}"
                ),
            })

    # 洞察 3：技能溢价与高 ROI 技术栈
    if not skill_df.empty:
        top_prem = skill_df.sort_values("salary_premium_k", ascending=False).head(3)
        top_freq = skill_df.sort_values("demand_count", ascending=False).head(3)
        prem_str = "、".join(f"{r['skill']}(+{r['salary_premium_k']:.1f}K)" for _, r in top_prem.iterrows())
        freq_str = "、".join(f"{r['skill']}({r['demand_share_pct']:.0f}%)" for _, r in top_freq.iterrows())
        insights.append({
            "tag": "技能溢价密码",
            "title": "基础通用技能保下限，AI/云原生复合技能拉满溢价",
            "body": (
                f"岗位需求最高频的“入场券”技能为 {freq_str}；"
                f"而带来最高薪资溢价（对比当前全样本中位数）的技术栈为 {prem_str}。"
                f"建议在夯实 Python/Linux/SQL 底座后优先叠加 RAG/Agent 或 Docker/K8s。"
            ),
        })

    # 洞察 4：软件技术（大专）同学就业突围策略
    if not col_df.empty:
        best_col = col_df.head(3)
        rec_names = "、".join(best_col["role_category"].tolist())
        top_c = best_col.iloc[0]
        insights.append({
            "tag": "软件技术专业突围指南",
            "title": f"高职/大专优先冲击「{top_c['role_category']}」等工程落地赛道",
            "body": (
                f"综合岗位开放率与 3–5 年成长上限，最适合软件技术专科生的三大高 ROI 赛道为：{rec_names}。"
                f"其中 {top_c['role_category']} 对大专/不限学历开放度达 {top_c['open_rate_pct']:.1f}%，"
                f"积累 3–5 年实战经验后中位月薪可跃升至 {top_c['college_3to5y_k']:.1f}K，显著削弱初始学历差距。"
            ),
        })

    return insights


if __name__ == "__main__":
    df_c, df_s, rep = load_cleaned_data()
    kpi = compute_kpi_summary(df_c)
    cities = compute_city_metrics(df_c)
    skills = compute_skill_premium(df_c, df_s, min_count=40)
    corr = compute_correlation_matrix(df_c)
    college = compute_college_breakthrough(df_c)

    print("=" * 68)
    print("  中国互联网与 AI 软件技术岗位多维数据分析引擎 · 运行结果总览")
    print("=" * 68)
    print(f"有效清洗样本: {kpi['total_jobs']:,} 条（保留率 {rep['retention_rate_pct']}%）")
    print(f"全国月薪中位: {kpi['median_salary']:.1f}K ｜ 均值: {kpi['mean_salary']:.1f}K ｜ AI占比: {kpi['ai_share_pct']:.1f}% ｜ 大专开放率: {kpi['college_share_pct']:.1f}%")
    print("\n【18 城月净留存 TOP 6（扣除生活成本）】")
    print(cities[["city", "city_tier", "job_count", "median_salary", "living_cost_k", "net_disposable", "cost_ratio"]].head(6).to_string(index=False))
    print("\n【高薪技能溢价 TOP 8（样本≥40）】")
    print(skills[["skill", "demand_count", "median_salary", "salary_premium_k"]].head(8).to_string(index=False))
    print("\n【月薪核心影响因素皮尔逊相关系数】")
    print(corr["月薪中位数(K)"].round(3).to_string())
    print("\n【软件技术（大专）高 ROI 突围赛道 TOP 4】")
    print(college[["role_category", "open_rate_pct", "college_median_k", "college_3to5y_k", "bachelor_median_k"]].head(4).to_string(index=False))
    print("\n[OK] 数据分析引擎运行成功！")
