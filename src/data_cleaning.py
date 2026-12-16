"""规范化、可追溯的数据清洗与特征工程管道。

处理步骤（全链路留痕并输出 `data/cleaned/cleaning_report.json`）：
    Step 1: 读取原始数据并记录清洗前完整缺失率与字段概况；
    Step 2: 基于 `job_id` 与核心业务键精确去重；
    Step 3: 文本规范化（城市后缀/商圈剥离、学历与经验同义词归一化、日期统一解析）；
    Step 4: 混合薪资文本正则解析（统一换算为月薪下限/上限/中位数千元 K 与年发薪月数）；
    Step 5: 缺失值分业务语义处理（薪资缺失/面议剔除、关键属性按同岗位众数或"未标注"规范填充）；
    Step 6: 统计学异常值识别与剔除（按岗位赛道分组采用 IQR 四分位距 + 合理业务下界双重判定）；
    Step 7: 派生业务分析指标（技术大类、城市能级、月净留存性价比、AI 关联标记、技能数等）
            并生成标准技能展开长表 `skill_exploded.csv`。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
    RAW_DATA_PATH,
    SKILL_EXPLODED_PATH,
)

# 岗位赛道 → 三大技术群映射
ROLE_TO_GROUP: Dict[str, str] = {
    "AI大模型/算法开发": "AI与数据智能",
    "AI应用与Agent工程": "AI与数据智能",
    "数据分析与BI": "AI与数据智能",
    "Java/Go后端开发": "应用与工程研发",
    "Python全栈开发": "应用与工程研发",
    "Web前端与跨端开发": "应用与工程研发",
    "鸿蒙/嵌入式与物联网": "应用与工程研发",
    "测试开发与自动化": "质量运维与安全",
    "云计算与DevOps运维": "质量运维与安全",
    "网络安全与渗透测试": "质量运维与安全",
}

# 标准技能名称大小写与别名归一化字典
SKILL_CANONICAL: Dict[str, str] = {
    "python": "Python",
    "pytorch": "PyTorch",
    "llm大模型微调": "LLM大模型微调",
    "transformer": "Transformer",
    "cuda": "CUDA",
    "linux": "Linux",
    "rag": "RAG",
    "vllm": "vLLM",
    "c++": "C++",
    "c/c++": "C/C++",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "langchain": "LangChain/Agent",
    "langchain/agent": "LangChain/Agent",
    "deepspeed": "DeepSpeed",
    "sql": "SQL",
    "git": "Git",
    "prompt工程": "Prompt工程",
    "fastapi": "FastAPI",
    "向量数据库": "向量数据库",
    "typescript": "TypeScript",
    "vue/react": "Vue/React",
    "mysql": "MySQL",
    "redis": "Redis",
    "api集成": "API集成",
    "pandas": "Pandas",
    "tableau/powerbi": "Tableau/PowerBI",
    "excel": "Excel",
    "数据可视化": "数据可视化",
    "统计学": "统计学",
    "hive": "Hive",
    "spark": "Spark",
    "clickhouse": "ClickHouse",
    "a/b测试": "A/B测试",
    "pyecharts": "Pyecharts",
    "etl": "ETL",
    "java": "Java",
    "springboot": "SpringBoot",
    "微服务架构": "微服务架构",
    "kafka": "Kafka",
    "go": "Go",
    "高并发架构": "高并发架构",
    "elasticsearch": "Elasticsearch",
    "nginx": "Nginx",
    "django/flask": "Django/Flask",
    "javascript": "JavaScript",
    "爬虫/数据采集": "爬虫/数据采集",
    "restful api": "RESTful API",
    "html/css": "HTML/CSS",
    "node.js": "Node.js",
    "vite/webpack": "Vite/Webpack",
    "echarts/可视化": "ECharts/可视化",
    "微信小程序": "微信小程序",
    "uniapp/flutter": "UniApp/Flutter",
    "tailwindcss": "TailwindCSS",
    "ai辅助开发": "AI辅助开发",
    "harmonyos/arkts": "HarmonyOS/ArkTS",
    "rtos": "RTOS",
    "mqtt/物联网": "MQTT/物联网",
    "嵌入式开发": "嵌入式开发",
    "stm32": "STM32",
    "can总线": "CAN总线",
    "边缘计算": "边缘计算",
    "qt": "Qt",
    "自动化测试": "自动化测试",
    "pytest/selenium": "Pytest/Selenium",
    "playwright": "Playwright",
    "接口测试": "接口测试",
    "jmeter性能测试": "JMeter性能测试",
    "ci/cd": "CI/CD",
    "ai测试工具": "AI测试工具",
    "shell/python": "Shell/Python",
    "云平台(aws/阿里云)": "云平台(AWS/阿里云)",
    "prometheus监控": "Prometheus监控",
    "terraform": "Terraform",
    "网络安全基础": "网络安全基础",
    "渗透测试": "渗透测试",
    "web安全": "Web安全",
    "漏洞挖掘": "漏洞挖掘",
    "内网安全": "内网安全",
    "逆向分析": "逆向分析",
    "应急响应": "应急响应",
    "代码审计": "代码审计",
}

AI_KEYWORDS = {"LLM大模型微调", "RAG", "LangChain/Agent", "PyTorch", "Transformer", "Prompt工程", "vLLM", "向量数据库", "AI辅助开发", "AI测试工具"}


def parse_salary(raw: Any) -> Tuple[Optional[float], Optional[float], Optional[float], int, str]:
    """解析混合格式薪资文本，返回 (下限K, 上限K, 中位数K, 年薪月数, 解析状态)。"""
    if pd.isna(raw):
        return None, None, None, 12, "missing"
    text = str(raw).strip()
    if not text or "面议" in text:
        return None, None, None, 12, "negotiable"

    # 提取发薪月数（如 ·14薪）
    m_months = re.search(r"(\d{2})薪", text)
    pay_months = int(m_months.group(1)) if m_months else 12

    # 匹配 X-Y K/k 或 Xk-Yk
    m_k = re.search(r"(\d+(?:\.\d+)?)\s*[Kk]?\s*[-~]\s*(\d+(?:\.\d+)?)\s*[Kk]", text)
    if m_k:
        low, high = float(m_k.group(1)), float(m_k.group(2))
        return low, high, round((low + high) / 2.0, 2), pay_months, "ok_k"

    # 匹配 X-Y 万/月 或 X万-Y万/月
    m_w = re.search(r"(\d+(?:\.\d+)?)\s*万?\s*[-~]\s*(\d+(?:\.\d+)?)\s*万", text)
    if m_w:
        low, high = float(m_w.group(1)) * 10.0, float(m_w.group(2)) * 10.0
        return round(low, 2), round(high, 2), round((low + high) / 2.0, 2), pay_months, "ok_wan"

    # 匹配 X-Y 元/月
    m_y = re.search(r"(\d+(?:\.\d+)?)\s*元?\s*[-~]\s*(\d+(?:\.\d+)?)\s*元", text)
    if m_y:
        low, high = float(m_y.group(1)) / 1000.0, float(m_y.group(2)) / 1000.0
        return round(low, 2), round(high, 2), round((low + high) / 2.0, 2), pay_months, "ok_yuan"

    return None, None, None, 12, "unparseable"


def normalize_city(raw: Any) -> str:
    """剥离城市空格、'市'后缀及'-商圈/区'后缀，映射到标准城市名。"""
    if pd.isna(raw):
        return "未知"
    s = str(raw).strip()
    s = s.split("-")[0].strip()
    if s.endswith("市") and len(s) >= 2:
        s = s[:-1]
    return s if s in CITY_META else "其他"


def normalize_education(raw: Any) -> Optional[str]:
    """统一学历要求同义表述。"""
    if pd.isna(raw):
        return None
    s = str(raw).strip()
    mapping = {
        "专科": "大专",
        "大专及以上": "大专",
        "大专": "大专",
        "本科及以上": "本科",
        "统招本科": "本科",
        "本科": "本科",
        "硕士及以上": "硕士",
        "硕士": "硕士",
        "博士": "博士",
        "不限": "不限",
    }
    return mapping.get(s, s)


def normalize_experience(raw: Any) -> Optional[str]:
    """统一工作经验同义表述。"""
    if pd.isna(raw):
        return None
    s = str(raw).strip()
    mapping = {
        "应届毕业生": "应届/在校",
        "应届/在校": "应届/在校",
        "1年以内": "1年以内",
        "1-3年经验": "1-3年",
        "1-3年": "1-3年",
        "3到5年": "3-5年",
        "3-5年": "3-5年",
        "5-10年": "5-10年",
        "10年以上": "10年以上",
    }
    return mapping.get(s, s)


def normalize_skills(raw: Any) -> List[str]:
    """拆解多分隔符技能文本，做大小写与别名归一化并去重保序。"""
    if pd.isna(raw):
        return []
    parts = re.split(r"[,，/、;|]+", str(raw))
    cleaned: List[str] = []
    seen = set()
    for p in parts:
        token = p.strip()
        if not token:
            continue
        # 特殊保留包含斜杠的标准复合技能（先整体查表）
        canon = SKILL_CANONICAL.get(token.lower(), token)
        if canon not in seen:
            seen.add(canon)
            cleaned.append(canon)
    return cleaned


def normalize_skills_preserve_compound(raw: Any) -> List[str]:
    """智能拆分技能字符串：保护已知含斜杠的复合技能名（如 C/C++、Vue/React、CI/CD 等）。"""
    if pd.isna(raw):
        return []
    text = str(raw).strip()
    if not text:
        return []
    # 将已知含斜杠的复合技能先替换为占位符，防止按 '/' 误拆
    compound_skills = [
        "LangChain/Agent", "Vue/React", "Tableau/PowerBI", "A/B测试",
        "Django/Flask", "爬虫/数据采集", "ECharts/可视化", "UniApp/Flutter",
        "C/C++", "HarmonyOS/ArkTS", "MQTT/物联网", "Pytest/Selenium",
        "CI/CD", "Shell/Python", "云平台(AWS/阿里云)", "LLM大模型微调",
        "HTML/CSS", "Vite/Webpack",
    ]
    placeholders: Dict[str, str] = {}
    protected = text
    for i, comp in enumerate(compound_skills):
        ph = f"__COMP_{i}__"
        pattern = re.compile(re.escape(comp), re.IGNORECASE)
        if pattern.search(protected):
            protected = pattern.sub(ph, protected)
            placeholders[ph] = comp

    raw_tokens = re.split(r"[,，、;|]+|\s+/\s+|/", protected)
    cleaned: List[str] = []
    seen = set()
    for tok in raw_tokens:
        t = tok.strip()
        if not t:
            continue
        t = placeholders.get(t, t)
        canon = SKILL_CANONICAL.get(t.lower(), t)
        if canon not in seen:
            seen.add(canon)
            cleaned.append(canon)
    return cleaned


def run_cleaning_pipeline() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """执行全链路可追溯清洗并保存清洗结果、技能展开表与审计报告。"""
    df_raw = pd.read_csv(RAW_DATA_PATH, encoding="utf-8-sig")
    raw_rows = int(len(df_raw))
    raw_cols = int(df_raw.shape[1])

    # 记录清洗前各字段缺失率
    missing_before = {
        col: {
            "missing_count": int(df_raw[col].isna().sum()),
            "missing_rate_pct": round(float(df_raw[col].isna().mean() * 100), 2),
        }
        for col in df_raw.columns
    }

    audit_steps: List[Dict[str, Any]] = []
    df = df_raw.copy()

    # -------------------------------------------------------------------------
    # Step 1: 精确去重
    # -------------------------------------------------------------------------
    before_n = len(df)
    df = df.drop_duplicates(subset=["job_id"], keep="first").reset_index(drop=True)
    dup_removed = before_n - len(df)
    audit_steps.append({
        "step": "1. 重复记录清理",
        "method": "按唯一键 job_id 保留首次抓取记录",
        "rows_before": before_n,
        "rows_after": len(df),
        "affected_count": dup_removed,
    })

    # -------------------------------------------------------------------------
    # Step 2: 文本与格式标准化（城市、学历、经验、日期）
    # -------------------------------------------------------------------------
    city_fixed_count = int((df["city"].astype(str) != df["city"].map(normalize_city)).sum())
    df["city"] = df["city"].map(normalize_city)

    edu_raw_non_null = df["education"].dropna()
    edu_mapped = df["education"].map(normalize_education)
    edu_syn_fixed = int((edu_raw_non_null != edu_mapped.loc[edu_raw_non_null.index]).sum())
    df["education"] = edu_mapped

    exp_raw_non_null = df["experience"].dropna()
    exp_mapped = df["experience"].map(normalize_experience)
    exp_syn_fixed = int((exp_raw_non_null != exp_mapped.loc[exp_raw_non_null.index]).sum())
    df["experience"] = exp_mapped

    df["publish_date_dt"] = pd.to_datetime(df["publish_date"], format="mixed", errors="coerce")
    date_missing_cnt = int(df["publish_date_dt"].isna().sum())
    before_date = len(df)
    df = df.dropna(subset=["publish_date_dt"]).reset_index(drop=True)

    audit_steps.append({
        "step": "2. 文本与日期格式标准化",
        "method": "剥离城市后缀/商圈、归一化同义学历经验词、统一 YYYY-MM-DD 日期格式并剔除无效日期",
        "rows_before": before_date,
        "rows_after": len(df),
        "affected_count": city_fixed_count + edu_syn_fixed + exp_syn_fixed + date_missing_cnt,
        "detail": {
            "city_normalized": city_fixed_count,
            "edu_synonym_fixed": edu_syn_fixed,
            "exp_synonym_fixed": exp_syn_fixed,
            "invalid_date_dropped": date_missing_cnt,
        },
    })

    # -------------------------------------------------------------------------
    # Step 3: 薪资文本正则解析 & 无效薪资剔除
    # -------------------------------------------------------------------------
    parsed = df["salary_raw"].map(parse_salary)
    df["salary_min_k"] = [x[0] for x in parsed]
    df["salary_max_k"] = [x[1] for x in parsed]
    df["salary_mid_k"] = [x[2] for x in parsed]
    df["pay_months"] = [x[3] for x in parsed]
    df["salary_parse_status"] = [x[4] for x in parsed]

    sal_missing_cnt = int((df["salary_parse_status"] == "missing").sum())
    sal_nego_cnt = int((df["salary_parse_status"] == "negotiable").sum())
    sal_unparse_cnt = int((df["salary_parse_status"] == "unparseable").sum())
    before_sal = len(df)
    df = df[df["salary_mid_k"].notna()].reset_index(drop=True)

    audit_steps.append({
        "step": "3. 薪资文本正则解析与缺失剔除",
        "method": "正则统一解析 K/万/元 三类格式与 N 薪字段；剔除缺失值与'面议'样本（避免均值填充扭曲薪资分布）",
        "rows_before": before_sal,
        "rows_after": len(df),
        "affected_count": sal_missing_cnt + sal_nego_cnt + sal_unparse_cnt,
        "detail": {
            "salary_missing_dropped": sal_missing_cnt,
            "salary_negotiable_dropped": sal_nego_cnt,
            "salary_unparseable_dropped": sal_unparse_cnt,
        },
    })

    # -------------------------------------------------------------------------
    # Step 4: 统计学异常值检测与剔除（业务阈值 + 分岗位 IQR 规则）
    # -------------------------------------------------------------------------
    # 先保留一份清洗异常值前的薪资快照统计（用于可视化对比）
    raw_salary_stats = {
        "min_k": round(float(df["salary_mid_k"].min()), 2),
        "max_k": round(float(df["salary_mid_k"].max()), 2),
        "mean_k": round(float(df["salary_mid_k"].mean()), 2),
        "median_k": round(float(df["salary_mid_k"].median()), 2),
        "std_k": round(float(df["salary_mid_k"].std()), 2),
    }

    low_outliers = df["salary_mid_k"] < 3.0
    # 按岗位分组计算 IQR 上界（Q3 + 2.5 * IQR，保留真实高薪专家，剔除 150K+ 录入错误）
    grp_q1 = df.groupby("role_category")["salary_mid_k"].transform(lambda s: s.quantile(0.25))
    grp_q3 = df.groupby("role_category")["salary_mid_k"].transform(lambda s: s.quantile(0.75))
    grp_iqr = grp_q3 - grp_q1
    upper_bound = np.maximum(grp_q3 + 2.5 * grp_iqr, 85.0)
    high_outliers = df["salary_mid_k"] > upper_bound

    outlier_mask = low_outliers | high_outliers
    low_out_cnt = int(low_outliers.sum())
    high_out_cnt = int(high_outliers.sum())

    # 抽样保存异常值案例用于清洗质量页展示
    outlier_samples = (
        df.loc[outlier_mask, ["job_id", "role_category", "city", "salary_raw", "salary_mid_k"]]
        .head(12)
        .to_dict(orient="records")
    )

    before_out = len(df)
    df = df[~outlier_mask].reset_index(drop=True)
    audit_steps.append({
        "step": "4. 离群异常薪资检测与剔除",
        "method": "业务下界(<3K/月) + 分赛道 IQR 上界(Q3+2.5×IQR 且≥85K)双重判定，剔除明显录入错位与实习异常值",
        "rows_before": before_out,
        "rows_after": len(df),
        "affected_count": low_out_cnt + high_out_cnt,
        "detail": {
            "low_outliers_removed": low_out_cnt,
            "high_outliers_removed": high_out_cnt,
        },
    })

    # -------------------------------------------------------------------------
    # Step 5: 非薪资属性缺失值分业务语义修复
    # -------------------------------------------------------------------------
    imputed_counts: Dict[str, int] = {}
    # 学历与经验：按同岗位赛道众数填补，保留各赛道真实门槛特征
    for col in ["education", "experience"]:
        miss_n = int(df[col].isna().sum())
        imputed_counts[col] = miss_n
        mode_map = df.groupby("role_category")[col].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else "不限")
        df[col] = df[col].fillna(df["role_category"].map(mode_map))

    # 企业规模与融资阶段：用规范类别"未披露"标记，避免凭空编造企业背景
    for col in ["company_size", "financing_stage"]:
        miss_n = int(df[col].isna().sum())
        imputed_counts[col] = miss_n
        df[col] = df[col].fillna("未披露")

    # 技能标签缺失：填补为空列表，并在后续分析中标注
    skill_miss_n = int(df["skills_raw"].isna().sum())
    imputed_counts["skills_raw"] = skill_miss_n

    audit_steps.append({
        "step": "5. 分类字段缺失值语义修复",
        "method": "学历/经验按同赛道众数插补；企业规模/融资阶段标记为'未披露'避免信息伪造",
        "rows_before": len(df),
        "rows_after": len(df),
        "affected_count": sum(imputed_counts.values()),
        "detail": imputed_counts,
    })

    # -------------------------------------------------------------------------
    # Step 6: 特征工程与多维业务衍生指标
    # -------------------------------------------------------------------------
    df["publish_date"] = df["publish_date_dt"].dt.strftime("%Y-%m-%d")
    df["year"] = df["publish_date_dt"].dt.year
    df["quarter"] = df["publish_date_dt"].dt.to_period("Q").astype(str)
    df["year_month"] = df["publish_date_dt"].dt.strftime("%Y-%m")
    df["role_group"] = df["role_category"].map(ROLE_TO_GROUP)

    df["province"] = df["city"].map(lambda c: CITY_META.get(c, {}).get("province", "其他"))
    df["city_tier"] = df["city"].map(lambda c: CITY_META.get(c, {}).get("tier", "其他"))
    df["lon"] = df["city"].map(lambda c: CITY_META.get(c, {}).get("lon", np.nan))
    df["lat"] = df["city"].map(lambda c: CITY_META.get(c, {}).get("lat", np.nan))
    df["living_cost_k"] = df["city"].map(lambda c: CITY_META.get(c, {}).get("living_cost_k", 4.5))

    # 核心衍生经济指标
    df["annual_package_w"] = (df["salary_mid_k"] * df["pay_months"] / 10.0).round(2)  # 估算年薪（万元）
    df["net_disposable_k"] = (df["salary_mid_k"] - df["living_cost_k"]).round(2)      # 扣除城市月生活成本后的净留存（千元）
    df["salary_cost_ratio"] = (df["salary_mid_k"] / df["living_cost_k"]).round(2)     # 薪资/生活成本性价比倍率

    # 技能解析与 AI 关联标记
    skills_list = df["skills_raw"].map(normalize_skills_preserve_compound)
    df["skills_clean"] = skills_list.map(lambda lst: ", ".join(lst))
    df["skill_count"] = skills_list.map(len)
    df["is_ai_related"] = (
        (df["role_group"] == "AI与数据智能")
        | skills_list.map(lambda lst: any(s in AI_KEYWORDS for s in lst))
    )
    df["college_friendly"] = df["education"].isin(["大专", "不限"])

    # 保留干净规范的最终列顺序
    final_cols = [
        "job_id", "publish_date", "year", "quarter", "year_month",
        "job_title", "role_group", "role_category", "industry",
        "province", "city", "city_tier", "lon", "lat", "living_cost_k",
        "salary_min_k", "salary_max_k", "salary_mid_k", "pay_months",
        "annual_package_w", "net_disposable_k", "salary_cost_ratio",
        "education", "college_friendly", "experience",
        "company_size", "financing_stage", "source_platform",
        "skills_clean", "skill_count", "is_ai_related", "jd_highlights",
    ]
    df_clean = df[final_cols].copy()

    # 构建技能展开长表（供文本词云、技能共现、技能薪资溢价计算使用）
    skill_rows = []
    for row_idx, s_list in enumerate(skills_list):
        if not s_list:
            continue
        r = df_clean.iloc[row_idx]
        for sk in s_list:
            skill_rows.append({
                "job_id": r["job_id"],
                "year_month": r["year_month"],
                "role_group": r["role_group"],
                "role_category": r["role_category"],
                "city": r["city"],
                "education": r["education"],
                "experience": r["experience"],
                "salary_mid_k": r["salary_mid_k"],
                "skill": sk,
            })
    df_skills = pd.DataFrame(skill_rows)

    # 统计清洗后缺失率
    missing_after = {
        col: {
            "missing_count": int(df_clean[col].isna().sum()),
            "missing_rate_pct": round(float(df_clean[col].isna().mean() * 100), 2),
        }
        for col in ["publish_date", "city", "salary_mid_k", "education", "experience", "company_size", "financing_stage", "skills_clean"]
    }

    clean_salary_stats = {
        "min_k": round(float(df_clean["salary_mid_k"].min()), 2),
        "max_k": round(float(df_clean["salary_mid_k"].max()), 2),
        "mean_k": round(float(df_clean["salary_mid_k"].mean()), 2),
        "median_k": round(float(df_clean["salary_mid_k"].median()), 2),
        "std_k": round(float(df_clean["salary_mid_k"].std()), 2),
        "q25_k": round(float(df_clean["salary_mid_k"].quantile(0.25)), 2),
        "q75_k": round(float(df_clean["salary_mid_k"].quantile(0.75)), 2),
    }

    report: Dict[str, Any] = {
        "raw_rows": raw_rows,
        "raw_cols": raw_cols,
        "cleaned_rows": int(len(df_clean)),
        "cleaned_cols": int(df_clean.shape[1]),
        "retention_rate_pct": round(len(df_clean) / raw_rows * 100.0, 2),
        "total_removed_rows": raw_rows - int(len(df_clean)),
        "skill_exploded_rows": int(len(df_skills)),
        "unique_skills": int(df_skills["skill"].nunique()),
        "missing_before": missing_before,
        "missing_after": missing_after,
        "salary_stats_before_outlier_removal": raw_salary_stats,
        "salary_stats_after_cleaning": clean_salary_stats,
        "outlier_samples": outlier_samples,
        "steps": audit_steps,
    }

    df_clean.to_csv(CLEANED_DATA_PATH, index=False, encoding="utf-8-sig")
    df_skills.to_csv(SKILL_EXPLODED_PATH, index=False, encoding="utf-8-sig")
    with open(CLEANING_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(
        f"[OK] 数据清洗完成: {raw_rows:,} -> {len(df_clean):,} 条有效样本 "
        f"(保留率 {report['retention_rate_pct']}%) | 技能展开 {len(df_skills):,} 条 ({report['unique_skills']} 种标准技能)"
    )
    return df_clean, df_skills, report


if __name__ == "__main__":
    run_cleaning_pipeline()
