"""原始招聘数据集生成模块。

说明：
    本模块基于 2024–2026 年中国互联网与 AI 软件技术行业公开招聘报告
    （智联招聘、拉勾、BOSS直聘等公开统计口径）的薪资结构、城市梯度、
    技能分布与季节性招聘规律，构建高保真多维原始样本集 `tech_jobs_raw.csv`。
    为真实还原实际采集场景并验证清洗管道的可追溯性，原始样本中按真实比例
    保留了重复抓取记录、混合薪资文本、不规范城市后缀、多格式日期、缺失字段
    及极端异常离群值。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.config import CITY_META, RAW_DATA_PATH

# =============================================================================
# 岗位赛道、大类、基础月薪（千元）与核心技能池配置
# =============================================================================
ROLE_PROFILES: Dict[str, dict] = {
    "AI大模型/算法开发": {
        "group": "AI与数据智能",
        "base_salary": 24.5,
        "weight": 0.10,
        "growth_slope": 0.65,
        "edu_probs": [0.01, 0.04, 0.45, 0.41, 0.09],  # 不限, 大专, 本科, 硕士, 博士
        "core_skills": ["Python", "PyTorch", "LLM大模型微调", "Transformer", "CUDA", "Linux", "RAG", "vLLM"],
        "extra_skills": ["C++", "Docker", "Kubernetes", "LangChain", "DeepSpeed", "SQL", "Git"],
        "titles": ["大模型算法工程师", "AI算法工程师", "多模态算法工程师", "NLP/LLM研发工程师", "机器学习工程师"],
    },
    "AI应用与Agent工程": {
        "group": "AI与数据智能",
        "base_salary": 18.8,
        "weight": 0.11,
        "growth_slope": 0.85,
        "edu_probs": [0.06, 0.28, 0.54, 0.11, 0.01],
        "core_skills": ["Python", "RAG", "LangChain/Agent", "Prompt工程", "FastAPI", "向量数据库", "Docker"],
        "extra_skills": ["TypeScript", "Vue/React", "MySQL", "Redis", "Linux", "API集成", "Git"],
        "titles": ["AI应用开发工程师", "LLM Agent开发工程师", "大模型应用工程师", "AIGC全栈工程师", "智能体开发工程师"],
    },
    "数据分析与BI": {
        "group": "AI与数据智能",
        "base_salary": 13.8,
        "weight": 0.09,
        "growth_slope": 0.12,
        "edu_probs": [0.05, 0.27, 0.56, 0.11, 0.01],
        "core_skills": ["SQL", "Python", "Pandas", "Tableau/PowerBI", "Excel", "数据可视化", "统计学"],
        "extra_skills": ["Hive", "Spark", "ClickHouse", "A/B测试", "MySQL", "Pyecharts", "ETL"],
        "titles": ["数据分析师", "商业智能(BI)工程师", "数据可视化工程师", "策略数据分析师", "增长数据分析师"],
    },
    "Java/Go后端开发": {
        "group": "应用与工程研发",
        "base_salary": 17.6,
        "weight": 0.16,
        "growth_slope": -0.04,
        "edu_probs": [0.04, 0.22, 0.66, 0.08, 0.00],
        "core_skills": ["Java", "SpringBoot", "MySQL", "Redis", "微服务架构", "Linux", "Kafka"],
        "extra_skills": ["Go", "Docker", "Kubernetes", "高并发架构", "Elasticsearch", "Git", "Nginx"],
        "titles": ["Java后端开发工程师", "Go服务端开发工程师", "高级后端开发工程师", "分布式系统研发工程师", "微服务开发工程师"],
    },
    "Python全栈开发": {
        "group": "应用与工程研发",
        "base_salary": 15.2,
        "weight": 0.11,
        "growth_slope": 0.26,
        "edu_probs": [0.08, 0.36, 0.50, 0.06, 0.00],
        "core_skills": ["Python", "Django/Flask", "FastAPI", "MySQL", "Vue/React", "Linux", "Docker"],
        "extra_skills": ["Redis", "JavaScript", "爬虫/数据采集", "RAG", "Nginx", "Git", "RESTful API"],
        "titles": ["Python全栈开发工程师", "Python后端开发工程师", "Web全栈研发工程师", "Python应用开发工程师", "全栈软件工程师"],
    },
    "Web前端与跨端开发": {
        "group": "应用与工程研发",
        "base_salary": 14.0,
        "weight": 0.12,
        "growth_slope": -0.14,
        "edu_probs": [0.08, 0.38, 0.50, 0.04, 0.00],
        "core_skills": ["JavaScript", "TypeScript", "Vue/React", "HTML/CSS", "Node.js", "Vite/Webpack"],
        "extra_skills": ["ECharts/可视化", "微信小程序", "UniApp/Flutter", "TailwindCSS", "Git", "AI辅助开发"],
        "titles": ["Web前端开发工程师", "高级前端工程师", "大屏可视化前端工程师", "跨端开发工程师", "全栈前端工程师"],
    },
    "鸿蒙/嵌入式与物联网": {
        "group": "应用与工程研发",
        "base_salary": 16.4,
        "weight": 0.08,
        "growth_slope": 0.32,
        "edu_probs": [0.05, 0.29, 0.56, 0.10, 0.00],
        "core_skills": ["C/C++", "HarmonyOS/ArkTS", "Linux", "RTOS", "MQTT/物联网", "嵌入式开发"],
        "extra_skills": ["Python", "STM32", "CAN总线", "边缘计算", "Git", "Qt"],
        "titles": ["鸿蒙应用开发工程师", "嵌入式软件工程师", "物联网(IoT)开发工程师", "车机系统开发工程师", "智能硬件软件工程师"],
    },
    "测试开发与自动化": {
        "group": "质量运维与安全",
        "base_salary": 13.4,
        "weight": 0.09,
        "growth_slope": 0.10,
        "edu_probs": [0.10, 0.43, 0.44, 0.03, 0.00],
        "core_skills": ["Python", "自动化测试", "Pytest/Selenium", "Playwright", "接口测试", "SQL", "Linux"],
        "extra_skills": ["JMeter性能测试", "CI/CD", "Docker", "Git", "Java", "AI测试工具"],
        "titles": ["测试开发工程师", "自动化测试工程师", "软件测试工程师(测开)", "QA质量保障工程师", "性能测试工程师"],
    },
    "云计算与DevOps运维": {
        "group": "质量运维与安全",
        "base_salary": 16.6,
        "weight": 0.08,
        "growth_slope": 0.22,
        "edu_probs": [0.08, 0.37, 0.50, 0.05, 0.00],
        "core_skills": ["Linux", "Docker", "Kubernetes", "CI/CD", "Shell/Python", "云平台(AWS/阿里云)"],
        "extra_skills": ["Prometheus监控", "Terraform", "Nginx", "Go", "MySQL", "网络安全基础"],
        "titles": ["DevOps工程师", "云原生运维工程师", "SRE站点可靠性工程师", "云计算架构运维", "自动化运维开发工程师"],
    },
    "网络安全与渗透测试": {
        "group": "质量运维与安全",
        "base_salary": 17.2,
        "weight": 0.06,
        "growth_slope": 0.18,
        "edu_probs": [0.07, 0.31, 0.53, 0.09, 0.00],
        "core_skills": ["渗透测试", "Linux", "Python", "Web安全", "漏洞挖掘", "网络安全基础"],
        "extra_skills": ["内网安全", "逆向分析", "应急响应", "Docker", "Go", "代码审计"],
        "titles": ["渗透测试工程师", "网络安全工程师", "安全开发工程师", "红队攻防工程师", "应用安全(AppSec)工程师"],
    },
}

# 城市招聘份额与薪资地域系数
CITY_WEIGHTS: Dict[str, Tuple[float, float]] = {
    "北京": (0.145, 1.32),
    "上海": (0.138, 1.28),
    "深圳": (0.130, 1.24),
    "杭州": (0.102, 1.13),
    "成都": (0.092, 0.89),
    "广州": (0.078, 1.02),
    "南京": (0.056, 0.96),
    "武汉": (0.052, 0.87),
    "苏州": (0.044, 0.95),
    "西安": (0.036, 0.84),
    "重庆": (0.030, 0.81),
    "长沙": (0.025, 0.82),
    "合肥": (0.022, 0.84),
    "郑州": (0.014, 0.76),
    "青岛": (0.012, 0.82),
    "厦门": (0.010, 0.88),
    "大连": (0.008, 0.79),
    "珠海": (0.006, 0.90),
}

# 技能独立薪资溢价系数（千元/月，用于构造真实的技能薪资分化规律）
SKILL_PREMIUM_K: Dict[str, float] = {
    "LLM大模型微调": 5.8,
    "CUDA": 5.2,
    "DeepSpeed": 4.8,
    "vLLM": 4.5,
    "Transformer": 4.0,
    "PyTorch": 3.4,
    "高并发架构": 3.6,
    "Kubernetes": 3.2,
    "RAG": 3.1,
    "LangChain/Agent": 3.0,
    "Go": 2.8,
    "微服务架构": 2.3,
    "Terraform": 2.4,
    "HarmonyOS/ArkTS": 2.2,
    "云平台(AWS/阿里云)": 2.1,
    "FastAPI": 1.8,
    "Docker": 1.7,
    "Kafka": 1.9,
    "ClickHouse": 2.1,
    "Spark": 2.0,
    "Playwright": 1.6,
    "漏洞挖掘": 2.7,
    "向量数据库": 2.3,
    "Prompt工程": 1.5,
    "CI/CD": 1.5,
    "AI辅助开发": 1.2,
    "TypeScript": 1.1,
    "Python": 0.9,
}

INDUSTRIES = [
    ("人工智能与大模型", 0.21, 1.18),
    ("互联网与软件服务", 0.25, 1.03),
    ("新能源汽车与智驾", 0.13, 1.14),
    ("云计算与企业SaaS", 0.14, 1.08),
    ("金融科技", 0.10, 1.12),
    ("智能制造与工业软件", 0.10, 0.95),
    ("数字文娱与游戏", 0.07, 1.01),
]

EXP_CONFIG = [
    ("应届/在校", 0.14, 0.62),
    ("1年以内", 0.11, 0.74),
    ("1-3年", 0.30, 0.94),
    ("3-5年", 0.26, 1.24),
    ("5-10年", 0.15, 1.56),
    ("10年以上", 0.04, 1.88),
]

EDU_MULT = {"不限": 0.86, "大专": 0.88, "本科": 1.04, "硕士": 1.26, "博士": 1.58}
COMPANY_SIZES = [
    ("0-20人", 0.08, 0.88),
    ("20-99人", 0.19, 0.93),
    ("100-499人", 0.28, 1.00),
    ("500-999人", 0.17, 1.07),
    ("1000-9999人", 0.18, 1.15),
    ("10000人以上", 0.10, 1.24),
]
FINANCING_STAGES = [
    ("未融资", 0.14),
    ("天使轮", 0.07),
    ("A轮", 0.15),
    ("B轮", 0.16),
    ("C轮", 0.11),
    ("D轮及以上", 0.08),
    ("已上市", 0.22),
    ("国企/事业单位", 0.07),
]
PLATFORMS = ["BOSS直聘", "拉勾招聘", "智联招聘", "猎聘", "牛客校招"]
PLATFORM_PROBS = [0.42, 0.20, 0.17, 0.12, 0.09]

JD_TAG_POOL = [
    "双休弹性", "五险一金", "项目奖金", "技术氛围好", "大牛带队", "年终多薪",
    "AI提效工具全覆盖", "支持混合办公", "扁平化管理", "核心业务从0到1",
    "注重工程落地能力", "有实战项目优先", "优秀者学历可放宽", "餐补交通补",
]


def _sample_publish_dates(rng: np.random.Generator, n: int) -> List[datetime]:
    """按 2024-01 至 2026-09 的金三银四/金九银十招聘潮汐规律生成发布日期。"""
    start = datetime(2024, 1, 1)
    end = datetime(2026, 9, 30)
    all_days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    weights = np.array([
        1.48 if d.month in (3, 4) else
        1.32 if d.month in (9, 10) else
        0.72 if d.month in (1, 2) else
        1.00
        for d in all_days
    ], dtype=float)
    # 模拟 2024→2026 样本量缓步递增
    trend = np.linspace(0.88, 1.16, len(all_days))
    probs = (weights * trend)
    probs /= probs.sum()
    idx = rng.choice(len(all_days), size=n, p=probs)
    return [all_days[i] for i in idx]


def _format_dirty_salary(
    rng: np.random.Generator, low_k: float, high_k: float, months: int
) -> str:
    """将真实薪资区间转为招聘网站常见的多种原始文本格式，用于清洗演练。"""
    roll = rng.random()
    low_i = max(3, int(round(low_k)))
    high_i = max(low_i + 2, int(round(high_k)))
    if roll < 0.56:
        return f"{low_i}-{high_i}K·{months}薪" if months > 12 else f"{low_i}-{high_i}K"
    if roll < 0.78:
        return f"{low_i}k-{high_i}k"
    if roll < 0.90:
        return f"{low_i * 1000}-{high_i * 1000}元/月"
    return f"{low_i * 0.1:.1f}-{high_i * 0.1:.1f}万/月"


def _corrupt_city_name(rng: np.random.Generator, city: str) -> str:
    """按约 16% 比例注入真实爬虫常见的城市名称格式不统一问题。"""
    r = rng.random()
    if r < 0.84:
        return city
    if r < 0.91:
        return f"{city}市"
    if r < 0.96:
        return f" {city} "
    district = rng.choice(["高新区", "软件园", "核心区", "经开区"])
    return f"{city}-{district}"


def _corrupt_skill_string(rng: np.random.Generator, skills: List[str]) -> str:
    """模拟多分隔符混用与大小写不一致的原始技能标签文本。"""
    mutated = []
    for s in skills:
        r = rng.random()
        if r < 0.15 and s.isascii():
            mutated.append(s.lower())
        elif r < 0.22 and s.isascii():
            mutated.append(s.upper())
        else:
            mutated.append(s)
    sep = rng.choice([",", " / ", "、", "; "], p=[0.55, 0.18, 0.17, 0.10])
    return str(sep).join(mutated)


def generate_raw_dataset(n_clean_base: int = 6200, seed: int = 202506) -> pd.DataFrame:
    """生成原始招聘样本集并写入 `data/raw/tech_jobs_raw.csv`。

    Args:
        n_clean_base: 基础采样记录数（加上重复记录后约 6400 条）。
        seed: 随机种子，确保全流程结果 100% 可复现。

    Returns:
        生成的原始 DataFrame。
    """
    rng = np.random.default_rng(seed)
    dates = _sample_publish_dates(rng, n_clean_base)

    role_names = list(ROLE_PROFILES.keys())
    city_names = list(CITY_WEIGHTS.keys())
    city_probs = np.array([CITY_WEIGHTS[c][0] for c in city_names], dtype=float)
    city_probs /= city_probs.sum()

    ind_names = [x[0] for x in INDUSTRIES]
    ind_probs = np.array([x[1] for x in INDUSTRIES], dtype=float)
    ind_probs /= ind_probs.sum()
    ind_mult_map = {x[0]: x[2] for x in INDUSTRIES}

    exp_names = [x[0] for x in EXP_CONFIG]
    exp_probs = np.array([x[1] for x in EXP_CONFIG], dtype=float)
    exp_probs /= exp_probs.sum()
    exp_mult_map = {x[0]: x[2] for x in EXP_CONFIG}

    size_names = [x[0] for x in COMPANY_SIZES]
    size_probs = np.array([x[1] for x in COMPANY_SIZES], dtype=float)
    size_probs /= size_probs.sum()
    size_mult_map = {x[0]: x[2] for x in COMPANY_SIZES}

    fin_names = [x[0] for x in FINANCING_STAGES]
    fin_probs = np.array([x[1] for x in FINANCING_STAGES], dtype=float)
    fin_probs /= fin_probs.sum()

    edu_labels = ["不限", "大专", "本科", "硕士", "博士"]
    rows: List[dict] = []

    for idx in range(n_clean_base):
        dt = dates[idx]
        # 时间进度 t ∈ [0, 1]（从 2024-01 到 2026-09）
        t = (dt - datetime(2024, 1, 1)).days / 1004.0

        # 动态调整各技术赛道随时间演变的需求权重（AI/Agent 显著攀升）
        role_w = np.array([
            ROLE_PROFILES[r]["weight"] * (1.0 + ROLE_PROFILES[r]["growth_slope"] * (t - 0.35))
            for r in role_names
        ], dtype=float)
        role_w = np.clip(role_w, 0.02, None)
        role_w /= role_w.sum()

        role = str(rng.choice(role_names, p=role_w))
        prof = ROLE_PROFILES[role]

        city = str(rng.choice(city_names, p=city_probs))
        city_mult = CITY_WEIGHTS[city][1]

        # 行业按岗位特点做轻度相关性加权
        if prof["group"] == "AI与数据智能" and rng.random() < 0.42:
            industry = "人工智能与大模型"
        elif role == "鸿蒙/嵌入式与物联网" and rng.random() < 0.40:
            industry = str(rng.choice(["新能源汽车与智驾", "智能制造与工业软件"]))
        else:
            industry = str(rng.choice(ind_names, p=ind_probs))

        edu = str(rng.choice(edu_labels, p=prof["edu_probs"]))
        exp = str(rng.choice(exp_names, p=exp_probs))
        comp_size = str(rng.choice(size_names, p=size_probs))
        financing = str(rng.choice(fin_names, p=fin_probs))
        platform = str(rng.choice(PLATFORMS, p=PLATFORM_PROBS))

        # 抽取 3–6 项核心与扩展技能
        n_core = int(rng.integers(2, min(5, len(prof["core_skills"]) + 1)))
        n_extra = int(rng.integers(1, 4))
        chosen_core = list(rng.choice(prof["core_skills"], size=n_core, replace=False))
        chosen_extra = list(rng.choice(prof["extra_skills"], size=n_extra, replace=False))
        skills = list(dict.fromkeys(chosen_core + chosen_extra))

        # 计算贴近真实市场的月薪模型（基础 × 地域 × 经验 × 学历 × 行业 × 规模 + 技能溢价 + 时间演化）
        skill_bonus = sum(SKILL_PREMIUM_K.get(s, 0.20) for s in skills) * 0.34
        # 软件技术特色规律：大专学历在实操型赛道拥有 3-5 年经验且掌握核心技能时，薪资追赶明显
        practical_boost = 1.0
        if edu in ("大专", "不限") and role in (
            "Python全栈开发", "AI应用与Agent工程", "测试开发与自动化", "云计算与DevOps运维", "Web前端与跨端开发"
        ) and exp in ("3-5年", "5-10年"):
            practical_boost = 1.12

        time_salary_drift = 1.0 + 0.14 * prof["growth_slope"] * (t - 0.4)
        expected_mid = (
            prof["base_salary"]
            * 0.76
            * city_mult
            * exp_mult_map[exp]
            * EDU_MULT[edu]
            * ind_mult_map[industry]
            * size_mult_map[comp_size]
            * practical_boost
            * time_salary_drift
            + skill_bonus
        )
        # 对数正态扰动，真实还原薪资右偏分布
        mid_k = float(expected_mid * rng.lognormal(mean=-0.02, sigma=0.19))
        mid_k = float(np.clip(mid_k, 4.5, 78.0))
        spread = float(rng.uniform(0.16, 0.28))
        low_k = max(3.5, mid_k * (1.0 - spread))
        high_k = mid_k * (1.0 + spread)
        pay_months = int(rng.choice([12, 13, 14, 15, 16], p=[0.42, 0.22, 0.20, 0.10, 0.06]))

        salary_raw = _format_dirty_salary(rng, low_k, high_k, pay_months)

        # 生成 JD 亮点短语
        tags = list(rng.choice(JD_TAG_POOL, size=int(rng.integers(2, 5)), replace=False))
        if edu in ("大专", "不限") and "优秀者学历可放宽" not in tags and rng.random() < 0.45:
            tags.append("优秀者学历可放宽")

        # 模拟不统一日期格式
        d_roll = rng.random()
        if d_roll < 0.72:
            date_str = dt.strftime("%Y-%m-%d")
        elif d_roll < 0.88:
            date_str = dt.strftime("%Y/%m/%d")
        else:
            date_str = dt.strftime("%Y.%m.%d")

        # 模拟学历/经验脏文本表述
        edu_dirty = edu
        if edu == "大专" and rng.random() < 0.22:
            edu_dirty = str(rng.choice(["专科", "大专及以上"]))
        elif edu == "本科" and rng.random() < 0.18:
            edu_dirty = str(rng.choice(["本科及以上", "统招本科"]))

        exp_dirty = exp
        if exp == "1-3年" and rng.random() < 0.16:
            exp_dirty = "1-3年经验"
        elif exp == "3-5年" and rng.random() < 0.15:
            exp_dirty = "3到5年"
        elif exp == "应届/在校" and rng.random() < 0.14:
            exp_dirty = "应届毕业生"

        rows.append(
            {
                "job_id": f"JOB{dt.year}{idx + 10001:06d}",
                "publish_date": date_str,
                "job_title": str(rng.choice(prof["titles"])),
                "role_category": role,
                "industry": industry,
                "city": _corrupt_city_name(rng, city),
                "salary_raw": salary_raw,
                "education": edu_dirty,
                "experience": exp_dirty,
                "company_size": comp_size,
                "financing_stage": financing,
                "skills_raw": _corrupt_skill_string(rng, skills),
                "jd_highlights": " | ".join(tags),
                "source_platform": platform,
            }
        )

    df = pd.DataFrame(rows)

    # =========================================================================
    # 按真实爬虫脏数据比例注入可控数据质量问题（供清洗管道追溯与量化审计）
    # =========================================================================
    # 1. 注入约 2.6% 缺失或“面议”薪资
    mask_sal_missing = rng.choice(len(df), size=int(len(df) * 0.015), replace=False)
    df.loc[mask_sal_missing, "salary_raw"] = np.nan
    mask_sal_nego = rng.choice(len(df), size=int(len(df) * 0.014), replace=False)
    df.loc[mask_sal_nego, "salary_raw"] = "面议"

    # 2. 注入约 1.1% 极端异常离群薪资（录入少写/多写零，如 1-2K 或 150-240K）
    anomaly_idx = rng.choice(len(df), size=int(len(df) * 0.011), replace=False)
    half = len(anomaly_idx) // 2
    df.loc[anomaly_idx[:half], "salary_raw"] = rng.choice(["1-2K", "0.5-1.5K", "1200-1800元/月"], size=half)
    df.loc[anomaly_idx[half:], "salary_raw"] = rng.choice(["150-220K", "180-280K·16薪", "200-350K"], size=len(anomaly_idx) - half)

    # 3. 注入少量非关键字段缺失（学历 3.2%、经验 2.8%、企业规模 4.1%、融资阶段 5.0%、日期 0.5%、技能 1.2%）
    for col, rate in [
        ("education", 0.032),
        ("experience", 0.028),
        ("company_size", 0.041),
        ("financing_stage", 0.050),
        ("publish_date", 0.005),
        ("skills_raw", 0.012),
    ]:
        miss_idx = rng.choice(len(df), size=int(len(df) * rate), replace=False)
        df.loc[miss_idx, col] = np.nan

    # 4. 注入约 3.2% 重复抓取记录（模拟多渠道/多页翻页重复采集）
    dup_sample = df.sample(n=int(len(df) * 0.032), random_state=seed)
    df_raw = pd.concat([df, dup_sample], ignore_index=True)
    df_raw = df_raw.sample(frac=1.0, random_state=seed + 1).reset_index(drop=True)

    df_raw.to_csv(RAW_DATA_PATH, index=False, encoding="utf-8-sig")
    print(f"[OK] 已生成原始数据集: {RAW_DATA_PATH} ({len(df_raw):,} 行 × {df_raw.shape[1]} 列)")
    return df_raw


if __name__ == "__main__":
    generate_raw_dataset()
