"""6 页旗舰级多页面交互式数据可视化网站构建模块（v3.0）。

输出目录：`docs/`（兼作 Gitee Pages / GitHub Pages 公网发布根目录）
同步镜像：`01_老师阅卷_作品成品与文档/01_完整多页面网站作品/`

页面矩阵：
    1. index.html       — 旗舰项目官网首页（AI 主视觉横幅 + 6 维指标 + 4 主题图文 Bento + 5 大反常识发现 + 全站 6 页导览）
    2. dashboard.html   — 交互式 BI 数据大屏（Python Pyecharts 9 图全联动 + 5 预设场景 + 三向点击下钻 + CSV 导出）
    3. cities.html      — 18 城科技生态与十大赛道专题（成都枢纽名片 + 城市双雄 PK 雷达对比器 + 18 城交互榜 + 十大赛道百科）
    4. career.html      — 软件技术(大专)求职决策中心（个人薪资预估模拟器 + 4 大突围赛道分阶段学习路线图 + 5,927 明细检索）
    5. gallery.html     — 300DPI 出版级图表展厅 & 实机效果画廊（6 张 300DPI 图 + 7 张双大屏实机图 + 专业展签 + 全屏灯箱）
    6. methodology.html — 数据工程、5 步清洗漏斗审计、18 字段数据字典、7 大图表选型矩阵与 Git 迭代时间线
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

_THIS = Path(__file__).resolve()
for _cand in [_THIS.parent, _THIS.parent.parent, _THIS.parent.parent / "99_项目完整源码与数据工程"]:
    if (_cand / "src" / "config.py").exists():
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        break

from src.analytics import (
    compute_city_metrics,
    compute_college_breakthrough,
    compute_kpi_summary,
    compute_role_metrics,
    compute_skill_premium,
    load_cleaned_data,
)
from src.build_pyecharts_dashboard import (
    _build_compact_client_records,
    build_china_map_option,
    build_city_quadrant_scatter_option,
    build_city_role_heatmap_option,
    build_cleaning_audit_bar_option,
    build_correlation_heatmap_option,
    build_experience_boxplot_option,
    build_hierarchy_sunburst_option,
    build_role_comparison_bar_option,
    build_skill_premium_bar_option,
    build_skill_wordcloud_option,
    build_trend_line_option,
)
from src.config import CHARTS_DIR, DOCS_DIR, OUTPUTS_DIR, PROJECT_ROOT, SCREENSHOTS_DIR

FAVICON_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E"
    "%3Cstop offset='0%25' stop-color='%233B82F6'/%3E%3Cstop offset='100%25' stop-color='%2314B8A6'/%3E"
    "%3C/linearGradient%3E%3C/defs%3E%3Crect width='64' height='64' rx='16' fill='%230B1221'/%3E"
    "%3Crect x='13' y='34' width='9' height='18' rx='3' fill='%233B82F6'/%3E"
    "%3Crect x='27.5' y='22' width='9' height='30' rx='3' fill='url(%23g)'/%3E"
    "%3Crect x='42' y='12' width='9' height='40' rx='3' fill='%2314B8A6'/%3E%3C/svg%3E"
)


def _get_git_commits(limit: int = 20) -> List[Dict[str, str]]:
    try:
        res = subprocess.run(
            ["git", "log", "--date=short", "--pretty=format:%h\t%ad\t%s", "-n", str(limit)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        rows = []
        for line in res.stdout.splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3:
                sha, date, msg = parts
                m = re.match(r"^([a-zA-Z]+)(?:\(([^)]+)\))?:\s*(.+)$", msg)
                if m:
                    ctype, scope, title = m.group(1).lower(), m.group(2) or "", m.group(3)
                else:
                    ctype, scope, title = "chore", "", msg
                rows.append({"sha": sha, "date": date, "type": ctype, "scope": scope, "title": title})
        return rows
    except Exception:
        return []


def _head(title: str, include_echarts: bool = False, include_data: bool = True) -> str:
    extra = []
    if include_echarts:
        extra.append('  <script src="./assets/echarts.min.js"></script>')
        extra.append('  <script src="./assets/china.js"></script>')
        extra.append('  <script src="./assets/echarts-wordcloud.min.js"></script>')
    if include_data:
        extra.append('  <script src="./assets/portal_data.js"></script>')
    extra.append('  <script src="./assets/portal_common.js"></script>')
    extra_block = "\n".join(extra)
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="theme-color" content="#070B14" id="metaTheme" />
  <title>{title} · 中国互联网与AI软件技术岗位可视化平台</title>
  <link rel="icon" type="image/svg+xml" href="{FAVICON_DATA_URI}" />
  <link rel="stylesheet" href="./assets/portal.css" />
{extra_block}
</head>"""


def build_portal_data_js() -> Dict[str, Any]:
    """构建 6 页共享的静态数据脚本 `docs/assets/portal_data.js`。"""
    df, df_skills, report = load_cleaned_data()
    kpi = compute_kpi_summary(df)
    city_df = compute_city_metrics(df)
    role_df = compute_role_metrics(df)
    college_df = compute_college_breakthrough(df)
    skill_df = compute_skill_premium(df, df_skills, min_count=40)

    # 补充每个城市的 TOP 3 热门赛道与 TOP 5 高频技能，供 cities.html 深度名片使用
    city_extras: Dict[str, Dict[str, Any]] = {}
    for city, grp in df.groupby("city"):
        top_roles = grp["role_category"].value_counts().head(4).index.tolist()
        sk_counts: Dict[str, int] = {}
        for s in grp["skills_clean"].dropna():
            for token in str(s).split(", "):
                if token:
                    sk_counts[token] = sk_counts.get(token, 0) + 1
        top_sk = [k for k, _ in sorted(sk_counts.items(), key=lambda kv: kv[1], reverse=True)[:6]]
        city_extras[city] = {"top_roles": top_roles, "top_skills": top_sk}

    cities_payload = []
    for row in city_df.to_dict(orient="records"):
        row.update(city_extras.get(row["city"], {"top_roles": [], "top_skills": []}))
        cities_payload.append(row)

    # 补充每条赛道的 TOP 5 技能
    role_payload = []
    for row in role_df.to_dict(orient="records"):
        grp = df[df["role_category"] == row["role_category"]]
        sk_counts = {}
        for s in grp["skills_clean"].dropna():
            for token in str(s).split(", "):
                if token:
                    sk_counts[token] = sk_counts.get(token, 0) + 1
        row["top_skills"] = [k for k, _ in sorted(sk_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]]
        row["p25_salary"] = round(float(grp["salary_mid_k"].quantile(0.25)), 1)
        row["p75_salary"] = round(float(grp["salary_mid_k"].quantile(0.75)), 1)
        role_payload.append(row)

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
        "corrHeat": build_correlation_heatmap_option(df),
        "cityRoleHeat": build_city_role_heatmap_option(df),
    }

    payload = {
        "kpi": kpi,
        "records": _build_compact_client_records(df),
        "initOptions": init_options,
        "report": report,
        "cities": cities_payload,
        "roles": role_payload,
        "collegeRows": college_df.to_dict(orient="records"),
        "simSkills": skill_df.head(28)["skill"].tolist(),
        "citiesList": sorted(df["city"].unique().tolist(), key=lambda c: (0 if c == "成都" else 1, c)),
        "commits": _get_git_commits(20),
    }

    assets_dir = DOCS_DIR / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    js_path = assets_dir / "portal_data.js"
    js_content = "window.PORTAL_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js_path.write_text(js_content, encoding="utf-8")
    print(f"[OK] 已生成共享数据模块: {js_path} ({js_path.stat().st_size / 1024:.1f} KB)")
    return payload


def build_index_page(data: Dict[str, Any]) -> str:
    kpi = data["kpi"]
    return _head("项目首页", include_echarts=False, include_data=False) + f"""
<body>
  <header id="siteNav"></header>

  <main class="page-wrap">
    <!-- 沉浸式 AI 原创视觉 Hero -->
    <section class="visual-hero">
      <img class="visual-hero-bg" src="./images/hero_ai_tech_city.jpg?v=2" alt="中国现代科技商务区蓝调黄昏实景建筑摄影" />
      <div class="hero-content">
        <div class="eyebrow">天府新区通用航空职业学院 · 2025软件技术1-3班 · 林天磊（253020043）·《数据可视化 CC010067》</div>
        <h1>中国互联网与 <span>AI 软件技术岗位</span><br/>招聘薪资及技能图谱洞察平台</h1>
        <p class="hero-lead">
          基于 2024–2026 年全国 18 座核心科技城市 <strong>6,398 条原始采样 → 5,927 条高质量清洗样本</strong>，
          完整覆盖地理空间、时序演变、多维分布、成本关联、旭日层级与 82 项技能词云 7 大可视化类型，
          专为软件技术专业学生与行业研究者提供数据驱动的城市落脚与职业跃迁决策引擎。
        </p>
        <div class="hero-cta-row">
          <a class="btn-primary" href="./dashboard.html">进入交互式 BI 数据大屏 →</a>
          <a class="btn-outline-light" href="./career.html">测算我的大专求职薪资</a>
          <a class="btn-outline-light" href="./cities.html">对比成都 vs 一线城市</a>
        </div>
      </div>
    </section>

    <!-- 6 维核心量化指标一览（带入场缓动递增动画） -->
    <section class="grid-6">
      <div class="kpi-card" style="--kpi-color:#3B82F6;">
        <div class="kpi-label">有效清洗样本</div>
        <div class="kpi-value" data-countup="{kpi['total_jobs']}" data-comma="1">{kpi['total_jobs']:,}</div>
        <div class="kpi-sub">保留率 92.64% · 缺失 0%</div>
      </div>
      <div class="kpi-card" style="--kpi-color:#14B8A6;">
        <div class="kpi-label">全国中位月薪</div>
        <div class="kpi-value" data-countup="{kpi['median_salary']:.1f}" data-decimals="1" data-suffix="K">{kpi['median_salary']:.1f}K</div>
        <div class="kpi-sub">均值 {kpi['mean_salary']:.1f}K（右偏分布）</div>
      </div>
      <div class="kpi-card" style="--kpi-color:#A78BFA;">
        <div class="kpi-label">AI 相关岗位占比</div>
        <div class="kpi-value" data-countup="{kpi['ai_share_pct']:.1f}" data-decimals="1" data-suffix="%">{kpi['ai_share_pct']:.1f}%</div>
        <div class="kpi-sub">2024→2026 净增 +6.8pp</div>
      </div>
      <div class="kpi-card" style="--kpi-color:#F59E0B;">
        <div class="kpi-label">大专/不限开放率</div>
        <div class="kpi-value" data-countup="{kpi['college_share_pct']:.1f}" data-decimals="1" data-suffix="%">{kpi['college_share_pct']:.1f}%</div>
        <div class="kpi-sub">1,996 个专科友好岗位</div>
      </div>
      <div class="kpi-card" style="--kpi-color:#10B981;">
        <div class="kpi-label">成都月净留存</div>
        <div class="kpi-value" data-countup="10.3" data-decimals="1" data-suffix="K">10.3K</div>
        <div class="kpi-sub">性价比 3.45x 反超广州</div>
      </div>
      <div class="kpi-card" style="--kpi-color:#38BDF8;">
        <div class="kpi-label">经验×薪资相关性</div>
        <div class="kpi-value" data-countup="0.54" data-decimals="2" data-prefix="r = ">r = 0.54</div>
        <div class="kpi-sub">远高于学历 0.36 与堆砌 0.03</div>
      </div>
    </section>

    <!-- 4 大主题视觉探索 Bento（全部采用 AI 定制原创主题图） -->
    <section>
      <div class="sec-header">
        <div class="sec-heading">四大主题可视化探索专栏</div>
        <div class="sec-desc">从宏观全国大屏到成都本地突围、从个人薪资模拟器到 5 步清洗源码审计，6 个独立页面无缝穿梭</div>
      </div>
      <div class="grid-2">
        <a class="story-card" href="./dashboard.html">
          <div class="story-media">
            <img src="./images/scene_ai_engineer.jpg?v=2" alt="午后自然光下的现代软件工程师实景工位" />
            <span class="story-badge">核心 BI 大屏 · 9 图联动</span>
          </div>
          <div class="story-body">
            <h3>AI 工程浪潮与全国 7 大类交互式可视化大屏</h3>
            <p>内置 Python Pyecharts 构建的中国地图、三大技术群月度趋势、十大赛道对比、经验箱线图、18 城性价比散点、三级旭日图与 82 技能词云，支持 5 组一键答辩场景与省/赛道/技能三向点击下钻。</p>
            <span class="story-link">进入交互 BI 数据大屏 →</span>
          </div>
        </a>

        <a class="story-card" href="./cities.html">
          <div class="story-media">
            <img src="./images/scene_chengdu_hub.jpg?v=2" alt="成都软件园傍晚实景园区与水景建筑摄影" />
            <span class="story-badge">本地枢纽专题 · 18 城雷达 PK</span>
          </div>
          <div class="story-body">
            <h3>成都科技枢纽突围与全国 18 城双雄 PK 雷达对比</h3>
            <p>深度拆解北京/上海/深圳高薪与高房租博弈，量化揭示成都如何凭借 523 个招聘岗位、14.5K 中位月薪与 4.2K 生活成本实现 10.3K 月净留存反超广州；支持任意两座城市雷达图实时对比。</p>
            <span class="story-link">探索 18 城与十大赛道专题 →</span>
          </div>
        </a>

        <a class="story-card" href="./career.html">
          <div class="story-media">
            <img src="./images/scene_career_growth.jpg?v=2" alt="软件工程师团队日常代码研讨实景纪实摄影" />
            <span class="story-badge">求职决策引擎 · 路线图 + 5,927 明细</span>
          </div>
          <div class="story-body">
            <h3>软件技术（大专）高 ROI 破局路线图与薪资模拟器</h3>
            <p>结合自身城市、学历、工作年限与掌握的技能芯片，实时测算市场薪资估值与下一步最值得攻克的高溢价技术；附四大工程型破局赛道分阶段学习路线图与全量 5,927 条岗位检索导出。</p>
            <span class="story-link">启动个人求职决策模拟器 →</span>
          </div>
        </a>

        <a class="story-card" href="./methodology.html">
          <div class="story-media">
            <img src="./images/scene_data_pipeline.jpg?v=2" alt="现代企业数据中心机房机柜通道实景摄影" />
            <span class="story-badge">可追溯工程 · 清洗漏斗 + Git 演进</span>
          </div>
          <div class="story-body">
            <h3>5 步全链路可追溯清洗管道与 7 类图表选型方法论</h3>
            <p>完整公开 6,398 条原始脏数据如何经去重、混合薪资正则、IQR 离群剔除与语义插补达到 0.0% 缺失率；附 18 字段分类数据字典、可视化防误区规范及项目真实 Git 迭代时间线。</p>
            <span class="story-link">查阅数据工程与清洗审计 →</span>
          </div>
        </a>
      </div>
    </section>

    <!-- 5 大反常识数据发现（杂志卡片排版） -->
    <section class="card">
      <div class="sec-header" style="margin-bottom:14px;">
        <div class="sec-heading">五大核心反常识数据洞察</div>
        <a class="btn-ghost" href="./gallery.html" style="display:inline-flex;align-items:center;">查看 300DPI 高清佐证图表 →</a>
      </div>
      <div class="grid-3">
        <div class="kpi-card" style="--kpi-color:#3B82F6;">
          <div class="pill-tag" style="margin-bottom:8px;">洞察 01 · 打破“简历堆砌”幻觉</div>
          <h3 style="font-size:15px;margin-bottom:6px;">技能数量与月薪相关性仅 r = 0.03</h3>
          <p style="font-size:12.5px;color:var(--text-secondary);">相比盲目罗列十几个浅层框架，实战经验（r=0.54）与稀缺高溢价技术（RAG、K8s、PyTorch、高并发架构）才是真正拉高薪资的核心杠杆。</p>
        </div>
        <div class="kpi-card" style="--kpi-color:#14B8A6;">
          <div class="pill-tag" style="margin-bottom:8px;background:rgba(20,184,166,0.16);color:var(--accent-teal);">洞察 02 · 成都净留存反超一线广州</div>
          <h3 style="font-size:15px;margin-bottom:6px;">成都月净留存 10.3K > 广州 10.15K</h3>
          <p style="font-size:12.5px;color:var(--text-secondary);">成都以 523 个岗位居全国第 5，虽名义月薪（14.5K）低于广州（16.0K），但低生活成本使其薪资成本比达 3.45x，对川渝软件技术毕业生极具性价比。</p>
        </div>
        <div class="kpi-card" style="--kpi-color:#A78BFA;">
          <div class="pill-tag" style="margin-bottom:8px;background:rgba(167,139,250,0.16);color:var(--accent-violet);">洞察 03 · AI 从算法向工程普惠</div>
          <h3 style="font-size:15px;margin-bottom:6px;">AI 相关岗位两年跃升 +6.8 个百分点</h3>
          <p style="font-size:12.5px;color:var(--text-secondary);">2024 年 37.2% 增至 2026 年 43.9%；其中「AI 应用与 Agent 工程」大专友好率远高于纯算法岗，3–5 年中位月薪可达 23.5K。</p>
        </div>
        <div class="kpi-card" style="--kpi-color:#F59E0B;">
          <div class="pill-tag" style="margin-bottom:8px;background:rgba(245,158,11,0.16);color:var(--accent-amber);">洞察 04 · 拒绝“被平均”统计误区</div>
          <h3 style="font-size:15px;margin-bottom:6px;">均值 19.3K 显著虚高于中位 17.0K</h3>
          <p style="font-size:12.5px;color:var(--text-secondary);">招聘薪资呈典型右偏长尾分布，头部 50K–80K 架构/大模型岗大幅拉高算术平均数，全站核心分析坚持以中位数 + P25/P75 四分位衡量真实水位。</p>
        </div>
        <div class="kpi-card" style="--kpi-color:#10B981;">
          <div class="pill-tag" style="margin-bottom:8px;background:rgba(16,185,129,0.16);color:var(--accent-emerald);">洞察 05 · 专科 3–5 年薪资剪刀差收窄</div>
          <h3 style="font-size:15px;margin-bottom:6px;">DevOps 与测开成为专科高 ROI 首选</h3>
          <p style="font-size:12.5px;color:var(--text-secondary);">在云计算/DevOps、自动化测试开发、Python全栈三大工程赛道中，拥有 3–5 年完整项目经验的专科生薪资可追平甚至反超初级本科生。</p>
        </div>
        <div class="kpi-card" style="--kpi-color:#38BDF8;display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div class="pill-tag" style="margin-bottom:8px;">展厅直达 · 出版级高清视觉资产</div>
            <h3 style="font-size:15px;margin-bottom:6px;">6 张 300DPI 图表 + 7 张双引擎实机图</h3>
            <p style="font-size:12.5px;color:var(--text-secondary);">点击进入高清视觉展厅，全屏灯箱检阅 Matplotlib 出版级统计图与 Streamlit / Pyecharts 双大屏实机运行截图。</p>
          </div>
          <a class="story-link" href="./gallery.html" style="margin-top:10px;">打开高清图表与实机展厅 →</a>
        </div>
      </div>
    </section>
  </main>

  <footer id="siteFooter"></footer>
  <script>
    PortalCommon.mountChrome('index');
  </script>
</body>
</html>
"""


def build_dashboard_page(data: Dict[str, Any]) -> str:
    kpi = data["kpi"]
    return _head("交互 BI 数据大屏", include_echarts=True, include_data=True) + r"""
<style>
  .control-panel { display:flex; flex-direction:column; gap:12px; }
  .preset-row { display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; padding-bottom:10px; border-bottom:1px solid var(--border-subtle); }
  .preset-group { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
  .filter-row { display:flex; flex-wrap:wrap; align-items:center; gap:12px; }
  .filter-group { display:flex; align-items:center; gap:7px; font-size:12.5px; font-weight:600; color:var(--text-secondary); }
  .drill-banner {
    background: linear-gradient(90deg, rgba(59,130,246,0.14), rgba(20,184,166,0.12));
    border: 1px solid rgba(59,130,246,0.3);
    border-radius: 13px; padding: 11px 16px;
    display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; font-size:13px; color:var(--text-secondary);
  }
  .drill-banner strong { color: var(--accent-cyan); }
  html[data-theme="light"] .drill-banner strong { color: var(--accent-blue); }
  .tabs-wrap { display:flex; align-items:center; gap:6px; padding:6px; border-radius:14px; background:var(--bg-surface); border:1px solid var(--border-subtle); box-shadow:var(--shadow-card); overflow-x:auto; }
  .tab-btn { padding:9px 16px; border-radius:10px; border:1px solid transparent; background:transparent; color:var(--text-secondary); font-size:13.5px; font-weight:700; cursor:pointer; white-space:nowrap; transition:all 0.18s ease; }
  .tab-btn:hover:not(.active) { background:rgba(148,163,184,0.1); color:var(--text-primary); }
  .tab-btn.active { background:linear-gradient(135deg,#2563EB,#3B82F6); color:#FFF; box-shadow:0 8px 20px -6px rgba(59,130,246,0.65); }
  .tab-panel { display:none; }
  .tab-panel.active { display:block; }
  .insight-card { background:var(--bg-input); border:1px solid var(--border-subtle); border-left:3px solid var(--ins-accent,#14B8A6); border-radius:12px; padding:14px 16px; }
  .insight-tag { display:inline-block; font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px; margin-bottom:7px; background:var(--ins-tint,rgba(20,184,166,0.16)); color:var(--ins-accent,#14B8A6); }
  .insight-card h4 { font-size:14px; margin-bottom:5px; }
  .insight-card p { font-size:12.5px; color:var(--text-secondary); }
  .chart-takeaway {
    margin-top: 10px; padding: 9px 12px; border-radius: 9px;
    background: rgba(56, 189, 248, 0.08); border-left: 3px solid var(--accent-cyan);
    font-size: 12.5px; color: var(--text-secondary); line-height: 1.55;
  }
  .chart-takeaway strong { color: var(--accent-cyan); }
  html[data-theme="light"] .chart-takeaway { background: rgba(37, 99, 235, 0.06); border-left-color: var(--accent-blue); }
  html[data-theme="light"] .chart-takeaway strong { color: var(--accent-blue); }
</style>
<body>
  <header id="siteNav"></header>

  <main class="page-wrap">
    <!-- 场景预设与多维筛选 -->
    <section class="card control-panel">
      <div class="preset-row">
        <div class="preset-group">
          <span style="font-size:11.5px;font-weight:700;color:var(--text-muted);margin-right:4px;">一键演示场景</span>
          <button class="chip-btn active" data-preset="all" onclick="applyPreset('all', this)">全国全量视角 (5,927)</button>
          <button class="chip-btn" data-preset="chengdu" onclick="applyPreset('chengdu', this)">聚焦本地 · 四川/成都</button>
          <button class="chip-btn" data-preset="college" onclick="applyPreset('college', this)">软件技术(大专)突围</button>
          <button class="chip-btn" data-preset="ai2026" onclick="applyPreset('ai2026', this)">2026 AI与数据智能爆发</button>
          <button class="chip-btn" data-preset="newtier1" onclick="applyPreset('newtier1', this)">新一线高性价比阵营</button>
        </div>
        <button class="btn-ghost" onclick="PortalCommon.exportCSV(currentFiltered, 'BI大屏筛选明细_' + currentFiltered.length + '条.csv')">⬇ 导出当前筛选 CSV</button>
      </div>
      <div class="filter-row">
        <div class="filter-group"><label for="fYear">年份</label><select id="fYear" class="ctrl-select"><option value="ALL">全部年份 (2024–2026)</option><option value="2024">2024 年</option><option value="2025">2025 年</option><option value="2026">2026 年</option></select></div>
        <div class="filter-group"><label for="fTier">城市能级</label><select id="fTier" class="ctrl-select"><option value="ALL">全部城市能级</option><option value="一线城市">一线城市 (北上广深)</option><option value="新一线城市">新一线城市</option><option value="二线城市">二线软件城市</option></select></div>
        <div class="filter-group"><label for="fEdu">学历门槛</label><select id="fEdu" class="ctrl-select"><option value="ALL">全部学历</option><option value="COLLEGE">大专 / 不限 (软件技术重点)</option><option value="本科">本科</option><option value="GRAD">硕士 / 博士</option></select></div>
        <div class="filter-group"><label for="fGroup">技术大类</label><select id="fGroup" class="ctrl-select"><option value="ALL">全部三大技术群</option><option value="AI与数据智能">AI与数据智能</option><option value="应用与工程研发">应用与工程研发</option><option value="质量运维与安全">质量运维与安全</option></select></div>
        <button class="btn-ghost" id="btnReset" style="margin-left:auto;">重置全部筛选</button>
      </div>
    </section>

    <!-- 5 维动态 KPI -->
    <section class="grid-5">
      <div class="kpi-card" style="--kpi-color:#3B82F6;"><div class="kpi-label">当前匹配岗位量</div><div class="kpi-value" id="kpiTotal">""" + f"{kpi['total_jobs']:,}" + r"""</div><div class="kpi-sub">原始 6,398 条清洗保留 92.6%</div></div>
      <div class="kpi-card" style="--kpi-color:#14B8A6;"><div class="kpi-label">月薪中位数 / 均值</div><div class="kpi-value" id="kpiSalary">""" + f"{kpi['median_salary']:.1f}K" + r"""</div><div class="kpi-sub" id="kpiSalarySub">均值 """ + f"{kpi['mean_salary']:.1f}K" + r"""（右偏分布）</div></div>
      <div class="kpi-card" style="--kpi-color:#A78BFA;"><div class="kpi-label">AI 相关技术岗占比</div><div class="kpi-value" id="kpiAI">""" + f"{kpi['ai_share_pct']:.1f}%" + r"""</div><div class="kpi-sub">含大模型 / Agent / RAG 工具链</div></div>
      <div class="kpi-card" style="--kpi-color:#F59E0B;"><div class="kpi-label">大专/不限学历开放率</div><div class="kpi-value" id="kpiCollege">""" + f"{kpi['college_share_pct']:.1f}%" + r"""</div><div class="kpi-sub">软件技术专科生核心机会</div></div>
      <div class="kpi-card" style="--kpi-color:#10B981;"><div class="kpi-label">估算中位年包 / 净留存</div><div class="kpi-value" id="kpiAnnual">""" + f"{kpi['avg_annual_w']:.1f}万" + r"""</div><div class="kpi-sub" id="kpiNetSub">月净留存 """ + f"{kpi['mean_net_k']:.1f}K" + r"""</div></div>
    </section>

    <section class="drill-banner">
      <div id="drillText"><strong>三向点击下钻已就绪：</strong>点击「中国地图省份」、「十大赛道柱条」或「技能词云 / 溢价柱条」可全页联动聚焦。</div>
      <button class="btn-ghost" id="btnClearDrill" style="display:none;">返回全国 / 全赛道视图</button>
    </section>

    <nav class="tabs-wrap">
      <button class="tab-btn active" data-tab="t1">① 地理空间与时序趋势</button>
      <button class="tab-btn" data-tab="t2">② 赛道比较、经验分布与性价比四象限</button>
      <button class="tab-btn" data-tab="t3">③ 三级旭日层级、82 技能词云与溢价榜</button>
      <button class="tab-btn" data-tab="t4">④ 皮尔逊相关性与城市×赛道热力矩阵</button>
    </nav>

    <section id="t1" class="tab-panel active">
      <div class="grid-2" style="margin-bottom:16px;">
        <div class="card">
          <div id="chartMap" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>岗位与高薪高度聚集京津冀、长三角、大湾区与成渝四大枢纽；<strong>四川（成都 523 岗）</strong>位列全国第 5、西南第 1，点击任意省份可下钻聚焦。</div>
        </div>
        <div class="card">
          <div id="chartTrend" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>每年 3–4 月春招与 9–10 月秋招呈现明显双峰潮汐；<strong>AI 与数据智能</strong>曲线持续上扬，2024→2026 年岗位占比净增 <strong>+6.8 个百分点（37.2%→43.9%）</strong>。</div>
        </div>
      </div>
      <div class="card">
        <div class="card-title">实时动态决策洞察（随筛选条件与点击下钻自动计算）</div>
        <div class="card-sub">完整呼应「18 城专题」与「大专求职决策模拟器」，将图表语言翻译为可执行的行动建议</div>
        <div class="grid-2" id="dynamicInsights"></div>
      </div>
    </section>

    <section id="t2" class="tab-panel">
      <div class="grid-2" style="margin-bottom:16px;">
        <div class="card">
          <div id="chartRoleBar" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>AI 大模型算法（31.0K）居首但门槛高；<strong>AI 应用/Agent 工程（21.0K）</strong>大专开放率达 32.8% 且全部赛道均值高于中位数（右偏分布），点击柱条可按赛道下钻。</div>
        </div>
        <div class="card">
          <div id="chartExpBox" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>工作经验呈非线性跃升，<strong>3–5 年是核心分水岭</strong>（中位月薪从应届 10.5K 跃至 20.0K，5–10 年达 25.0K），经验积累对收入的拉动强于学历门槛。</div>
        </div>
      </div>
      <div class="card">
        <div id="chartCityScatter" class="chart-box"></div>
        <div class="chart-takeaway"><strong>数据解读：</strong>右上角北上深绝对薪资领跑但生活成本高达 7.0–7.8K；左下方<strong>成都（14.5K / 成本 4.2K / 性价比 3.45x）</strong>扣成本后月净留存 <strong>10.3K 反超广州（10.15K）</strong>。</div>
      </div>
    </section>

    <section id="t3" class="tab-panel">
      <div class="grid-2" style="margin-bottom:16px;">
        <div class="card">
          <div id="chartSunburst" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>从内到外依次呈现「技术大类 → 细分赛道 → 学历门槛」三层占比结构，点击任意扇区可平滑放大，直观识别大专/不限友好赛道（测开 49%、DevOps 43%、Python 全栈 42%）。</div>
        </div>
        <div class="card">
          <div id="chartWordcloud" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>词云面积反映 82 种核心技能在 5,927 条招聘中的出现热度，<strong>Linux（34%）、Python（27%）、Docker（26%）、MySQL、Git</strong> 构成软件技术通用入场底座，点击词汇可筛选该技能岗位。</div>
        </div>
      </div>
      <div class="card">
        <div id="chartSkillPrem" class="chart-box"></div>
        <div class="chart-takeaway"><strong>数据解读：</strong>高频技能决定“能不能进门”，稀缺技能决定“能拿多高薪”——<strong>LangChain/Agent（+7.0K）、RAG（+5.0K）、向量数据库（+4.5K）、Kubernetes（+3.0K）</strong> 是软件技术专科生最易切入的高溢价组合。</div>
      </div>
    </section>

    <section id="t4" class="tab-panel">
      <div class="grid-2">
        <div class="card">
          <div id="chartCorrHeat" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读（核心反常识）：</strong>与月薪相关度最高的是<strong>工作经验（r = +0.54）</strong>，其次是学历（+0.36）与城市能级；而<strong>“要求技能数量”相关系数仅 +0.03</strong>——简历盲目堆砌名词几乎不涨薪，稀缺技术深度才是关键！</div>
        </div>
        <div class="card">
          <div id="chartCityRoleHeat" class="chart-box tall"></div>
          <div class="chart-takeaway"><strong>数据解读：</strong>横向看同一城市不同赛道差距可达 2 倍以上，纵向看同一赛道北京/上海/深圳领跑、<strong>杭州/成都/武汉</strong>紧随其后，可按「目标城市 × 目标赛道」直接定位真实月薪区间。</div>
        </div>
      </div>
    </section>
  </main>

  <footer id="siteFooter"></footer>

  <script>
    const D = window.PORTAL_DATA;
    const RAW_RECORDS = D.records;
    const INIT_OPTIONS = D.initOptions;
    const charts = {};
    let drillFilter = { type: null, value: null };
    let currentFiltered = RAW_RECORDS;

    function applyChartTheme() {
      const t = PortalCommon.themeTokens();
      const baseTooltip = { backgroundColor: t.tooltipBg, borderColor: t.tooltipBorder, borderWidth: 1, textStyle: { color: t.tooltipText, fontSize: 12.5 } };
      const titlePatch = { textStyle: { color: t.title }, subtextStyle: { color: t.sub } };
      const legendPatch = { textStyle: { color: t.axisLabel } };
      const axisPatch = { nameTextStyle: { color: t.axis }, axisLabel: { color: t.axisLabel }, axisLine: { lineStyle: { color: t.axisLine } }, splitLine: { lineStyle: { color: t.splitLine } } };
      const tbPatch = { right: 10, top: 6, iconStyle: { borderColor: t.axisLabel }, feature: { saveAsImage: { pixelRatio: 2, title: '保存2倍高清PNG', backgroundColor: PortalCommon.getTheme() === 'dark' ? '#0B1221' : '#FFFFFF' } } };

      charts.map.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, visualMap: { inRange: { color: t.mapRange }, textStyle: { color: t.axis } }, series: [{ itemStyle: { areaColor: t.mapArea, borderColor: t.mapBorder } }] });
      charts.trend.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, legend: legendPatch, xAxis: [axisPatch], yAxis: [axisPatch] });
      charts.roleBar.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, legend: legendPatch, xAxis: [axisPatch], yAxis: [{ axisLabel: { color: t.axisLabel } }], series: [{ label: { color: t.title } }, {}] });
      charts.expBox.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, xAxis: [axisPatch], yAxis: [axisPatch] });
      charts.cityScatter.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, legend: legendPatch, xAxis: [axisPatch], yAxis: [axisPatch], series: [{ label: { color: t.title } }, { label: { color: t.title } }, { label: { color: t.title } }] });
      charts.sunburst.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, series: [{ levels: [{}, { itemStyle: { borderColor: t.sunBorder } }, { itemStyle: { borderColor: t.sunBorder } }, { itemStyle: { borderColor: t.sunBorder } }] }] });
      charts.wordcloud.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, series: [{ textStyle: { fontFamily: 'Microsoft YaHei UI', fontWeight: 'bold', color: () => t.wcColors[Math.floor(Math.random() * t.wcColors.length)] } }] });
      charts.skillPrem.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, xAxis: [axisPatch], yAxis: [{ axisLabel: { color: t.axisLabel } }] });
      charts.corrHeat.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, visualMap: { inRange: { color: t.corrRange }, textStyle: { color: t.axis } }, xAxis: [{ axisLabel: { color: t.axisLabel } }], yAxis: [{ axisLabel: { color: t.axisLabel } }] });
      charts.cityRoleHeat.setOption({ title: titlePatch, tooltip: baseTooltip, toolbox: tbPatch, visualMap: { inRange: { color: t.heatRange }, textStyle: { color: t.axis } }, xAxis: [{ axisLabel: { color: t.axisLabel } }], yAxis: [{ axisLabel: { color: t.axisLabel } }] });
    }

    function initDashboard() {
      charts.map = echarts.init(document.getElementById('chartMap'));
      charts.trend = echarts.init(document.getElementById('chartTrend'));
      charts.roleBar = echarts.init(document.getElementById('chartRoleBar'));
      charts.expBox = echarts.init(document.getElementById('chartExpBox'));
      charts.cityScatter = echarts.init(document.getElementById('chartCityScatter'));
      charts.sunburst = echarts.init(document.getElementById('chartSunburst'));
      charts.wordcloud = echarts.init(document.getElementById('chartWordcloud'));
      charts.skillPrem = echarts.init(document.getElementById('chartSkillPrem'));
      charts.corrHeat = echarts.init(document.getElementById('chartCorrHeat'));
      charts.cityRoleHeat = echarts.init(document.getElementById('chartCityRoleHeat'));

      const mapOpt = structuredClone(INIT_OPTIONS.map);
      mapOpt.tooltip.formatter = (p) => (!p.data || !p.data.cnt) ? `<strong>${p.name}</strong><br/>暂无采样岗位` :
        `<div style="font-weight:700;margin-bottom:4px;">${p.name}（点击下钻）</div>中位月薪：<strong>${p.value}K/月</strong><br/>匹配岗位：<strong>${p.data.cnt} 个</strong><br/>薪资成本比：<strong>${p.data.cr}x</strong>`;
      charts.map.setOption(mapOpt);

      const trendOpt = structuredClone(INIT_OPTIONS.trend);
      if (trendOpt.series && trendOpt.series[0]) {
        trendOpt.series[0].areaStyle = { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(20,184,166,0.28)' }, { offset: 1, color: 'rgba(20,184,166,0.01)' }]) };
      }
      charts.trend.setOption(trendOpt);
      charts.roleBar.setOption(structuredClone(INIT_OPTIONS.roleBar));
      charts.expBox.setOption(structuredClone(INIT_OPTIONS.expBox));

      const scOpt = structuredClone(INIT_OPTIONS.cityScatter);
      scOpt.tooltip.formatter = (p) => `<div style="font-weight:700;margin-bottom:4px;">${p.name}（${p.seriesName}）</div>月生活成本：<strong>${p.value[0]}K</strong><br/>中位月薪：<strong>${p.value[1]}K</strong><br/>岗位规模：<strong>${p.value[2]} 个</strong><br/>薪资成本比：<strong>${p.value[3]}x</strong>`;
      scOpt.series.forEach(s => { s.symbolSize = (val) => Math.max(15, Math.min(44, Math.sqrt(val[2]) * 1.45)); });
      charts.cityScatter.setOption(scOpt);

      charts.sunburst.setOption(structuredClone(INIT_OPTIONS.sunburst));
      charts.wordcloud.setOption(structuredClone(INIT_OPTIONS.wordcloud));
      charts.skillPrem.setOption(structuredClone(INIT_OPTIONS.skillPrem));

      const corrOpt = structuredClone(INIT_OPTIONS.corrHeat);
      const corrLabels = corrOpt.xAxis[0].data;
      corrOpt.tooltip.formatter = (p) => `<strong>${corrLabels[p.value[1]]} × ${corrLabels[p.value[0]]}</strong><br/>皮尔逊相关系数 r = <strong>${p.value[2]}</strong>`;
      charts.corrHeat.setOption(corrOpt);

      const crOpt = structuredClone(INIT_OPTIONS.cityRoleHeat);
      const crRoles = crOpt._fullRoles || [];
      const crCities = crOpt._cities || [];
      crOpt.tooltip.formatter = (p) => `<strong>${crCities[p.value[1]]} · ${crRoles[p.value[0]]}</strong><br/>中位月薪：<strong>${p.value[2]} K/月</strong>（点击下钻该赛道）`;
      charts.cityRoleHeat.setOption(crOpt);

      charts.map.on('click', (p) => { if (!p.name) return; drillFilter = { type: 'prov', value: p.name }; clearPresets(); updateAll(); });
      charts.roleBar.on('click', (p) => { if (!p.name) return; drillFilter = { type: 'role', value: p.name }; clearPresets(); updateAll(); });
      charts.wordcloud.on('click', (p) => { if (!p.name) return; drillFilter = { type: 'skill', value: p.name }; clearPresets(); updateAll(); });
      charts.skillPrem.on('click', (p) => { if (!p.name) return; drillFilter = { type: 'skill', value: p.name }; clearPresets(); updateAll(); });
      charts.cityRoleHeat.on('click', (p) => {
        if (!p.value || !crRoles[p.value[0]]) return;
        drillFilter = { type: 'role', value: crRoles[p.value[0]] };
        clearPresets();
        updateAll();
      });

      applyChartTheme();
      updateAll();
    }

    function clearPresets() { document.querySelectorAll('.chip-btn').forEach(b => b.classList.remove('active')); }
    function applyPreset(name, btn) {
      clearPresets();
      if (btn) btn.classList.add('active');
      ['fYear','fTier','fEdu','fGroup'].forEach(id => document.getElementById(id).value = 'ALL');
      drillFilter = { type: null, value: null };
      if (name === 'chengdu') drillFilter = { type: 'prov', value: '四川' };
      else if (name === 'college') document.getElementById('fEdu').value = 'COLLEGE';
      else if (name === 'ai2026') { document.getElementById('fYear').value = '2026'; document.getElementById('fGroup').value = 'AI与数据智能'; }
      else if (name === 'newtier1') document.getElementById('fTier').value = '新一线城市';
      updateAll();
    }

    function getFiltered() {
      const yr = document.getElementById('fYear').value;
      const tier = document.getElementById('fTier').value;
      const edu = document.getElementById('fEdu').value;
      const grp = document.getElementById('fGroup').value;
      return RAW_RECORDS.filter(r => {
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
      });
    }

    function updateAll() {
      const rows = getFiltered();
      currentFiltered = rows;
      const sals = rows.map(r => r.sm);
      const med = PortalCommon.median(sals);
      const avg = PortalCommon.mean(sals);
      const aiPct = rows.length ? rows.filter(r => r.ai).length / rows.length * 100 : 0;
      const colPct = rows.length ? rows.filter(r => r.cf).length / rows.length * 100 : 0;
      const ann = PortalCommon.median(rows.map(r => r.an));
      const net = PortalCommon.median(rows.map(r => r.nt));

      document.getElementById('kpiTotal').textContent = rows.length.toLocaleString();
      document.getElementById('kpiSalary').textContent = med.toFixed(1) + 'K';
      document.getElementById('kpiSalarySub').textContent = `均值 ${avg.toFixed(1)}K（右偏长尾分布）`;
      document.getElementById('kpiAI').textContent = aiPct.toFixed(1) + '%';
      document.getElementById('kpiCollege').textContent = colPct.toFixed(1) + '%';
      document.getElementById('kpiAnnual').textContent = ann.toFixed(1) + '万';
      document.getElementById('kpiNetSub').textContent = `扣除生活成本月净留存 ${net.toFixed(1)}K`;

      const clearBtn = document.getElementById('btnClearDrill');
      const drillTxt = document.getElementById('drillText');
      if (drillFilter.type) {
        clearBtn.style.display = 'inline-block';
        const kind = { prov: '省份', role: '赛道', skill: '技能标签' }[drillFilter.type];
        drillTxt.innerHTML = `<strong>已下钻聚焦至 ${kind}【${drillFilter.value}】：</strong>匹配 ${rows.length.toLocaleString()} 条岗位，中位月薪 ${med.toFixed(1)}K，AI占比 ${aiPct.toFixed(1)}%，大专友好占比 ${colPct.toFixed(1)}%。`;
      } else {
        clearBtn.style.display = 'none';
        drillTxt.innerHTML = '<strong>三向点击下钻已就绪：</strong>点击「中国地图省份」、「十大赛道柱条」或「技能词云 / 溢价柱条」可全页联动聚焦。';
      }

      const provMap = {};
      rows.forEach(r => { (provMap[r.pv] = provMap[r.pv] || []).push(r); });
      charts.map.setOption({ series: [{ data: Object.entries(provMap).map(([k, arr]) => ({ name: k, value: Number(PortalCommon.median(arr.map(x => x.sm)).toFixed(1)), cnt: arr.length, cr: Number(PortalCommon.median(arr.map(x => x.cr)).toFixed(2)) })) }] });

      const months = Array.from(new Set(RAW_RECORDS.map(r => r.ym))).sort();
      const groups = ['AI与数据智能', '应用与工程研发', '质量运维与安全'];
      charts.trend.setOption({ xAxis: [{ data: months }], series: groups.map(g => { const cm = {}; rows.filter(r => r.rg === g).forEach(r => { cm[r.ym] = (cm[r.ym] || 0) + 1; }); return { name: g, data: months.map(m => cm[m] || 0) }; }) });

      const rg = {};
      rows.forEach(r => { (rg[r.rc] = rg[r.rc] || []).push(r.sm); });
      const rArr = Object.entries(rg).map(([k, v]) => ({ role: k, med: Number(PortalCommon.median(v).toFixed(1)), avg: Number(PortalCommon.mean(v).toFixed(1)) })).sort((a, b) => a.med - b.med);
      charts.roleBar.setOption({ yAxis: [{ data: rArr.map(x => x.role) }], series: [{ name: '中位月薪(K)', data: rArr.map(x => x.med) }, { name: '平均月薪(K)', data: rArr.map(x => x.avg) }] });

      const expOrder = ['应届/在校', '1年以内', '1-3年', '3-5年', '5-10年', '10年以上'];
      charts.expBox.setOption({ xAxis: [{ data: expOrder }], series: [{ data: expOrder.map(e => { const arr = rows.filter(r => r.ex === e).map(r => r.sm).sort((a, b) => a - b); return arr.length ? [arr[0], PortalCommon.quantile(arr, 0.25), PortalCommon.quantile(arr, 0.5), PortalCommon.quantile(arr, 0.75), arr[arr.length - 1]].map(v => Number(v.toFixed(1))) : [0,0,0,0,0]; }) }] });

      const tiers = ['一线城市', '新一线城市', '二线城市'];
      charts.cityScatter.setOption({ series: tiers.map(t => { const cm = {}; rows.filter(r => r.tr === t).forEach(r => { (cm[r.ct] = cm[r.ct] || []).push(r); }); return { name: t, data: Object.entries(cm).map(([c, arr]) => ({ name: c, value: [arr[0].lc, Number(PortalCommon.median(arr.map(x => x.sm)).toFixed(1)), arr.length, Number(PortalCommon.median(arr.map(x => x.cr)).toFixed(2))] })) }; }) });

      const skMap = {};
      rows.forEach(r => { if (!r.sk) return; r.sk.split(', ').forEach(sk => { if (sk) (skMap[sk] = skMap[sk] || []).push(r.sm); }); });
      const skArr = Object.entries(skMap).map(([k, v]) => ({ name: k, value: v.length, prem: Number((PortalCommon.median(v) - med).toFixed(1)) }));
      charts.wordcloud.setOption({ series: [{ data: [...skArr].sort((a, b) => b.value - a.value).slice(0, 62) }] });
      const minSk = Math.max(5, Math.floor(rows.length * 0.012));
      const topPrem = skArr.filter(x => x.value >= minSk).sort((a, b) => b.prem - a.prem).slice(0, 12).reverse();
      charts.skillPrem.setOption({ yAxis: [{ data: topPrem.map(x => x.name) }], series: [{ data: topPrem.map(x => x.prem) }] });

      // 联动城市×赛道热力矩阵
      const crRoles = INIT_OPTIONS.cityRoleHeat._fullRoles || [];
      const crCities = INIT_OPTIONS.cityRoleHeat._cities || [];
      const cellMap = {};
      rows.forEach(r => {
        const key = `${r.ct}||${r.rc}`;
        (cellMap[key] = cellMap[key] || []).push(r.sm);
      });
      const crVals = [];
      crCities.forEach((city, yi) => {
        crRoles.forEach((role, xi) => {
          const arr = cellMap[`${city}||${role}`];
          if (arr && arr.length) crVals.push([xi, yi, Number(PortalCommon.median(arr).toFixed(1))]);
        });
      });
      charts.cityRoleHeat.setOption({ series: [{ data: crVals }] });

      const insBox = document.getElementById('dynamicInsights');
      if (rows.length < 5) {
        insBox.innerHTML = '<div class="insight-card"><h4>当前筛选样本较少</h4><p>请放宽筛选或重置下钻。</p></div>';
        return;
      }
      const topRole = rArr[rArr.length - 1];
      const byCity = {};
      rows.forEach(r => { (byCity[r.ct] = byCity[r.ct] || []).push(r); });
      const bestCity = Object.entries(byCity).filter(([, a]) => a.length >= 5).map(([k, a]) => [k, PortalCommon.median(a.map(x => x.cr)), PortalCommon.median(a.map(x => x.sm)), a.length]).sort((a, b) => b[1] - a[1])[0];
      insBox.innerHTML = `
        <div class="insight-card" style="--ins-accent:#14B8A6;--ins-tint:rgba(20,184,166,0.16);"><span class="insight-tag">薪酬结构洞察</span><h4>「${topRole.role}」中位月薪 ${topRole.med}K 领跑当前切片</h4><p>匹配 ${rows.length.toLocaleString()} 个岗位，全切片中位月薪 ${med.toFixed(1)}K、均值 ${avg.toFixed(1)}K，中位数更能反映真实从业者水位。</p></div>
        <div class="insight-card" style="--ins-accent:#3B82F6;--ins-tint:rgba(59,130,246,0.16);"><span class="insight-tag">城市性价比优选</span><h4>${bestCity ? `「${bestCity[0]}」薪资/成本比达 ${bestCity[1].toFixed(2)}x` : '多城梯度显著'}</h4><p>${bestCity ? `中位月薪 ${bestCity[2].toFixed(1)}K（样本 ${bestCity[3]} 条），扣除生活成本净留存优势突出。` : '建议扩大城市范围对比一线与新一线性价比。'}</p></div>
        <div class="insight-card" style="--ins-accent:#A78BFA;--ins-tint:rgba(167,139,250,0.16);"><span class="insight-tag">AI 技术渗透趋势</span><h4>AI 相关岗位占比已达 ${aiPct.toFixed(1)}%</h4><p>RAG 检索增强、Agent 编排与 Python AI 工程化正成为常规业务研发核心增量技能。</p></div>
        <div class="insight-card" style="--ins-accent:#F59E0B;--ins-tint:rgba(245,158,11,0.16);"><span class="insight-tag">软件技术专科建议</span><h4>大专/不限开放占比 ${colPct.toFixed(1)}%</h4><p>推荐结合「<a href="./career.html" style="color:var(--accent-cyan);text-decoration:underline;">大专求职模拟器</a>」精准锁定 DevOps、测试开发与 AI 应用工程赛道。</p></div>
      `;
    }

    document.querySelectorAll('.tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
        setTimeout(() => Object.values(charts).forEach(c => c.resize()), 60);
      });
    });
    ['fYear','fTier','fEdu','fGroup'].forEach(id => document.getElementById(id).addEventListener('change', () => { clearPresets(); updateAll(); }));
    document.getElementById('btnReset').addEventListener('click', () => applyPreset('all', document.querySelector('.chip-btn[data-preset="all"]')));
    document.getElementById('btnClearDrill').addEventListener('click', () => { drillFilter = { type: null, value: null }; updateAll(); });
    window.addEventListener('resize', () => Object.values(charts).forEach(c => c.resize()));

    PortalCommon.mountChrome('dashboard', () => applyChartTheme());
    initDashboard();
  </script>
</body>
</html>
"""


def build_cities_page() -> str:
    return _head("18城科技生态与十大赛道专题", include_echarts=True, include_data=True) + r"""
<style>
  .duel-bar { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:14px; }
  .vs-badge { padding:4px 12px; border-radius:999px; background:linear-gradient(135deg,#2563EB,#14B8A6); color:#FFF; font-weight:800; font-size:12px; }
  .duel-metrics { display:grid; grid-template-columns:1fr; gap:10px; }
  .duel-row { display:grid; grid-template-columns:1fr 120px 1fr; align-items:center; gap:10px; padding:10px 14px; border-radius:11px; background:var(--bg-input); border:1px solid var(--border-subtle); font-size:13px; }
  .duel-left { text-align:right; font-weight:700; font-variant-numeric:tabular-nums; }
  .duel-mid { text-align:center; font-size:11.5px; color:var(--text-muted); font-weight:600; }
  .duel-right { text-align:left; font-weight:700; font-variant-numeric:tabular-nums; }
  .win { color: var(--accent-emerald); }
  .role-card { background:var(--bg-surface); border:1px solid var(--border-subtle); border-radius:15px; padding:16px 18px; box-shadow:var(--shadow-card); display:flex; flex-direction:column; gap:8px; }
  .sk-mini { display:inline-block; padding:2px 8px; border-radius:6px; background:var(--bg-input); border:1px solid var(--border-subtle); font-size:11px; color:var(--text-secondary); margin:2px 4px 2px 0; }
</style>
<body>
  <header id="siteNav"></header>

  <main class="page-wrap">
    <!-- 成都数字枢纽主题 Hero -->
    <section class="visual-hero compact">
      <img class="visual-hero-bg" src="./images/scene_chengdu_hub.jpg?v=2" alt="成都软件园区傍晚实景摄影" />
      <div class="hero-content">
        <div class="eyebrow">空间地理与区域经济专题 · 全国 18 科技城市全景对比</div>
        <h1>18 城科技生态与 <span>成都高性价比枢纽</span> 深度榜单</h1>
        <p class="hero-lead">
          一线城市名义月薪领先，但扣除房租与通勤成本后，以成都、杭州、武汉为代表的新一线城市展现出惊人的月净留存优势。
          下方支持全国任意两城 6 维雷达实时 PK，并完整拆解十大软件技术赛道薪资带宽与核心技能栈。
        </p>
      </div>
    </section>

    <!-- 成都本地枢纽聚焦名片 -->
    <section class="grid-5" id="chengduSpotlight"></section>

    <!-- 城市双雄 PK 雷达对比器 -->
    <section class="card">
      <div class="sec-header">
        <div>
          <div class="sec-heading">城市双雄 6 维雷达 PK 对比器</div>
          <div class="sec-desc">默认对比「成都 vs 广州」，可任选全国 18 城直观评估名义月薪与扣除生活成本后的真实生活质量</div>
        </div>
        <div class="duel-bar" style="margin-bottom:0;">
          <select id="cityA" class="ctrl-select"></select>
          <span class="vs-badge">VS</span>
          <select id="cityB" class="ctrl-select"></select>
        </div>
      </div>
      <div class="grid-2" style="align-items:center;">
        <div id="radarDuel" class="chart-box short"></div>
        <div class="duel-metrics" id="duelTable"></div>
      </div>
    </section>

    <!-- 18 城全维度可排序筛选榜单 -->
    <section class="card">
      <div class="sec-header">
        <div>
          <div class="sec-heading">全国 18 座科技城市全维度排行榜</div>
          <div class="sec-desc">按城市能级筛选，支持按中位月薪、扣除成本月净留存、薪资成本比、大专开放率即时排序</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <button class="chip-btn active" onclick="filterCities('ALL', this)">全部 18 城</button>
          <button class="chip-btn" onclick="filterCities('一线城市', this)">一线 (4)</button>
          <button class="chip-btn" onclick="filterCities('新一线城市', this)">新一线 (10)</button>
          <button class="chip-btn" onclick="filterCities('二线城市', this)">二线 (4)</button>
          <select id="citySort" class="ctrl-select" onchange="renderCityTable()">
            <option value="net_disposable">按月净留存排序</option>
            <option value="cost_ratio">按薪资成本比排序</option>
            <option value="median_salary">按中位月薪排序</option>
            <option value="job_count">按招聘岗位数排序</option>
            <option value="college_ratio_pct">按大专开放率排序</option>
          </select>
        </div>
      </div>
      <div class="table-wrap"><table id="tblCities"></table></div>
    </section>

    <!-- 十大赛道全景深度百科 -->
    <section>
      <div class="sec-header">
        <div class="sec-heading">十大软件技术赛道全景深度百科</div>
        <div class="sec-desc">展示各赛道 P25–中位数–P75 真实薪资带宽、AI 属性、大专开放率与核心高频技术栈</div>
      </div>
      <div class="grid-2" id="roleCards"></div>
    </section>
  </main>

  <footer id="siteFooter"></footer>

  <script>
    const D = window.PORTAL_DATA;
    const CITIES = D.cities;
    const ROLES = D.roles;
    let activeTier = 'ALL';
    let radarChart = null;

    function renderChengduCard() {
      const cd = CITIES.find(c => c.city === '成都') || CITIES[0];
      const gz = CITIES.find(c => c.city === '广州') || CITIES[1];
      document.getElementById('chengduSpotlight').innerHTML = `
        <div class="kpi-card" style="--kpi-color:#14B8A6;"><div class="kpi-label">本地聚焦 · 成都招聘规模</div><div class="kpi-value">${cd.job_count} 岗</div><div class="kpi-sub">稳居全国第 5 · 西南第一大软件枢纽</div></div>
        <div class="kpi-card" style="--kpi-color:#3B82F6;"><div class="kpi-label">成都中位月薪 / 年包</div><div class="kpi-value">${cd.median_salary.toFixed(1)}K</div><div class="kpi-sub">预估中位年包约 ${(cd.median_salary * 13.4 / 10).toFixed(1)} 万</div></div>
        <div class="kpi-card" style="--kpi-color:#10B981;"><div class="kpi-label">成都扣除成本月净留存</div><div class="kpi-value">${cd.net_disposable.toFixed(2)}K</div><div class="kpi-sub">反超一线广州 (${gz.net_disposable.toFixed(2)}K)</div></div>
        <div class="kpi-card" style="--kpi-color:#F59E0B;"><div class="kpi-label">成都薪资 / 生活成本比</div><div class="kpi-value">${cd.cost_ratio.toFixed(2)}x</div><div class="kpi-sub">月均参考生活成本仅 ${cd.living_cost_k}K</div></div>
        <div class="kpi-card" style="--kpi-color:#A78BFA;"><div class="kpi-label">成都大专友好 / AI占比</div><div class="kpi-value">${cd.college_ratio_pct.toFixed(1)}%</div><div class="kpi-sub">AI 关联岗位占比 ${cd.ai_ratio_pct.toFixed(1)}%</div></div>
      `;
    }

    function initDuel() {
      const opts = CITIES.map(c => `<option value="${c.city}">${c.city}（${c.city_tier} · ${c.median_salary.toFixed(1)}K）</option>`).join('');
      const selA = document.getElementById('cityA');
      const selB = document.getElementById('cityB');
      selA.innerHTML = opts;
      selB.innerHTML = opts;
      selA.value = '成都';
      selB.value = '广州';
      selA.addEventListener('change', updateDuel);
      selB.addEventListener('change', updateDuel);
      radarChart = echarts.init(document.getElementById('radarDuel'));
      updateDuel();
    }

    function updateDuel() {
      const a = CITIES.find(c => c.city === document.getElementById('cityA').value);
      const b = CITIES.find(c => c.city === document.getElementById('cityB').value);
      if (!a || !b) return;
      const t = PortalCommon.themeTokens();

      radarChart.setOption({
        tooltip: { backgroundColor: t.tooltipBg, borderColor: t.tooltipBorder, textStyle: { color: t.tooltipText } },
        toolbox: { right: 8, top: 2, iconStyle: { borderColor: t.axisLabel }, feature: { saveAsImage: { pixelRatio: 2, title: '保存2倍高清PNG', backgroundColor: PortalCommon.getTheme() === 'dark' ? '#0B1221' : '#FFFFFF' } } },
        legend: { bottom: 0, textStyle: { color: t.axisLabel } },
        radar: {
          radius: '66%',
          indicator: [
            { name: '中位月薪(K)', max: 24 },
            { name: '月净留存(K)', max: 16 },
            { name: '性价比(倍)', max: 4.2 },
            { name: '岗位规模', max: 900 },
            { name: 'AI占比(%)', max: 55 },
            { name: '大专友好(%)', max: 50 },
          ],
          axisName: { color: t.axisLabel, fontSize: 11.5 },
          splitLine: { lineStyle: { color: t.splitLine } },
          splitArea: { show: false },
          axisLine: { lineStyle: { color: t.axisLine } },
        },
        series: [{
          type: 'radar',
          data: [
            { name: a.city, value: [a.median_salary, a.net_disposable, a.cost_ratio, Math.min(900, a.job_count), a.ai_ratio_pct, a.college_ratio_pct], lineStyle: { color: '#14B8A6', width: 2.5 }, itemStyle: { color: '#14B8A6' }, areaStyle: { color: 'rgba(20,184,166,0.22)' } },
            { name: b.city, value: [b.median_salary, b.net_disposable, b.cost_ratio, Math.min(900, b.job_count), b.ai_ratio_pct, b.college_ratio_pct], lineStyle: { color: '#3B82F6', width: 2.5 }, itemStyle: { color: '#3B82F6' }, areaStyle: { color: 'rgba(59,130,246,0.2)' } },
          ],
        }],
      });

      const rows = [
        ['中位月薪', a.median_salary.toFixed(1) + 'K', b.median_salary.toFixed(1) + 'K', a.median_salary >= b.median_salary],
        ['月参考生活成本 (低优)', a.living_cost_k.toFixed(2) + 'K', b.living_cost_k.toFixed(2) + 'K', a.living_cost_k <= b.living_cost_k],
        ['扣除成本月净留存', a.net_disposable.toFixed(2) + 'K', b.net_disposable.toFixed(2) + 'K', a.net_disposable >= b.net_disposable],
        ['薪资 / 成本性价比', a.cost_ratio.toFixed(2) + 'x', b.cost_ratio.toFixed(2) + 'x', a.cost_ratio >= b.cost_ratio],
        ['岗位招聘规模', a.job_count + ' 个', b.job_count + ' 个', a.job_count >= b.job_count],
        ['大专 / 不限开放率', a.college_ratio_pct.toFixed(1) + '%', b.college_ratio_pct.toFixed(1) + '%', a.college_ratio_pct >= b.college_ratio_pct],
      ];
      document.getElementById('duelTable').innerHTML =
        `<div class="duel-row" style="background:transparent;border:none;padding:2px 14px;"><div class="duel-left" style="color:#14B8A6;font-size:15px;">${a.city}</div><div class="duel-mid">核心维度</div><div class="duel-right" style="color:#3B82F6;font-size:15px;">${b.city}</div></div>` +
        rows.map(([label, va, vb, aWin]) =>
          `<div class="duel-row"><div class="duel-left ${aWin ? 'win' : ''}">${va}</div><div class="duel-mid">${label}</div><div class="duel-right ${!aWin ? 'win' : ''}">${vb}</div></div>`
        ).join('');
    }

    function filterCities(tier, btn) {
      activeTier = tier;
      document.querySelectorAll('.chip-btn').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      renderCityTable();
    }

    function renderCityTable() {
      const sortKey = document.getElementById('citySort').value;
      const list = CITIES.filter(c => activeTier === 'ALL' || c.city_tier === activeTier)
        .sort((a, b) => b[sortKey] - a[sortKey]);
      document.getElementById('tblCities').innerHTML =
        '<thead><tr><th>排名</th><th>城市</th><th>能级</th><th>岗位量</th><th>中位月薪</th><th>生活成本</th><th>月净留存</th><th>性价比</th><th>AI占比</th><th>大专开放率</th><th>高频热招技能</th></tr></thead><tbody>' +
        list.map((c, i) => `<tr>
          <td><strong>#${i + 1}</strong></td>
          <td><strong>${c.city}</strong>${c.city === '成都' ? ' <span class="pill-tag">本地枢纽</span>' : ''}</td>
          <td style="color:var(--text-secondary);">${c.city_tier}</td>
          <td>${c.job_count}</td>
          <td style="color:var(--accent-cyan);font-weight:700;">${c.median_salary.toFixed(1)}K</td>
          <td>${c.living_cost_k.toFixed(1)}K</td>
          <td style="color:var(--accent-emerald);font-weight:700;">${c.net_disposable.toFixed(2)}K</td>
          <td><strong>${c.cost_ratio.toFixed(2)}x</strong></td>
          <td>${c.ai_ratio_pct.toFixed(1)}%</td>
          <td>${c.college_ratio_pct.toFixed(1)}%</td>
          <td>${c.top_skills.slice(0, 4).map(s => `<span class="sk-mini">${s}</span>`).join('')}</td>
        </tr>`).join('') + '</tbody>';
    }

    function renderRoleCards() {
      const sorted = [...ROLES].sort((a, b) => b.median_salary - a.median_salary);
      document.getElementById('roleCards').innerHTML = sorted.map((r, idx) => `
        <div class="role-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <div>
              <span class="pill-tag" style="margin-right:6px;">#${idx + 1} · ${r.role_group}</span>
              <strong style="font-size:15.5px;">${r.role_category}</strong>
            </div>
            <strong style="font-size:18px;color:var(--accent-cyan);font-variant-numeric:tabular-nums;">${r.median_salary.toFixed(1)}K/月</strong>
          </div>
          <div style="display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--text-secondary);">
            <span>薪资四分位：<strong>${r.p25_salary}K – ${r.p75_salary}K</strong></span>
            <span>样本：<strong>${r.job_count} 岗</strong></span>
            <span>大专开放率：<strong style="color:var(--accent-emerald);">${r.college_ratio_pct.toFixed(1)}%</strong></span>
            <span>AI 相关：<strong style="color:var(--accent-violet);">${r.ai_ratio_pct.toFixed(1)}%</strong></span>
          </div>
          <div>${r.top_skills.map(s => `<span class="sk-mini">${s}</span>`).join('')}</div>
        </div>
      `).join('');
    }

    PortalCommon.mountChrome('cities', () => updateDuel());
    renderChengduCard();
    initDuel();
    renderCityTable();
    renderRoleCards();
    window.addEventListener('resize', () => radarChart && radarChart.resize());
  </script>
</body>
</html>
"""


def build_career_page() -> str:
    return _head("大专求职决策模拟器与学习路线图", include_echarts=False, include_data=True) + r"""
<style>
  .sim-layout { display:grid; grid-template-columns:1.15fr 1fr; gap:16px; }
  @media (max-width:1024px) { .sim-layout { grid-template-columns:1fr; } }
  .sim-controls { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-bottom:14px; }
  .sim-field label { display:block; font-size:11.5px; font-weight:600; color:var(--text-secondary); margin-bottom:5px; }
  .sim-field select { width:100%; }
  .skill-chip-pool { display:flex; flex-wrap:wrap; gap:7px; margin-top:6px; }
  .skill-chip { padding:5px 11px; border-radius:8px; border:1px solid var(--border-subtle); background:var(--bg-input); color:var(--text-secondary); font-size:12px; font-weight:600; cursor:pointer; transition:all 0.16s ease; }
  .skill-chip:hover { border-color:var(--accent-blue); color:var(--text-primary); }
  .skill-chip.selected { background:rgba(59,130,246,0.2); border-color:var(--accent-blue); color:var(--accent-cyan); }
  html[data-theme="light"] .skill-chip.selected { color:var(--accent-blue); }
  .sim-result-box { background:linear-gradient(145deg, rgba(37,99,235,0.16), rgba(20,184,166,0.12)); border:1px solid rgba(59,130,246,0.34); border-radius:16px; padding:20px 22px; display:flex; flex-direction:column; justify-content:space-between; gap:14px; }
  .sim-big-num { font-size:40px; font-weight:800; letter-spacing:-0.03em; font-variant-numeric:tabular-nums; background:linear-gradient(90deg,#60A5FA,#2DD4BF); -webkit-background-clip:text; -webkit-text-fill-color:transparent; line-height:1.1; }
  html[data-theme="light"] .sim-big-num { background:linear-gradient(90deg,#1D4ED8,#0D9488); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
  .sim-mini-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }
  .sim-mini-card { background:var(--bg-surface); border:1px solid var(--border-subtle); border-radius:11px; padding:11px 13px; }
  .reco-pill { padding:5px 11px; border-radius:999px; background:rgba(16,185,129,0.16); border:1px solid rgba(16,185,129,0.34); color:var(--accent-emerald); font-size:12px; font-weight:700; cursor:pointer; }
  .roadmap-step { display:flex; gap:10px; align-items:flex-start; padding:8px 10px; border-radius:9px; background:var(--bg-input); border:1px solid var(--border-subtle); font-size:12.5px; }
  .step-num { width:22px; height:22px; border-radius:6px; background:rgba(59,130,246,0.2); color:var(--accent-cyan); font-weight:800; font-size:11px; display:grid; place-items:center; flex-shrink:0; }
</style>
<body>
  <header id="siteNav"></header>

  <main class="page-wrap">
    <!-- 职业跃迁 3D 视觉 Hero -->
    <section class="visual-hero compact">
      <img class="visual-hero-bg" src="./images/scene_career_growth.jpg?v=2" alt="软件工程师日常协作实景纪实摄影" />
      <div class="hero-content">
        <div class="eyebrow">软件技术（大专）专属 · 个人估值模拟器 + 突围路线图</div>
        <h1>从 <span>技能树</span> 到 <span>高薪 Offer</span> 的量化决策中心</h1>
        <p class="hero-lead">
          勾选你的目标城市、学历、工作阶段与已掌握技能，系统将基于 5,927 条清洗样本实时测算个人市场估值、月净留存与下一步高溢价学习方向，
          并配套四大工程型突围赛道的分阶段成长路线图与全量岗位明细检索。
        </p>
      </div>
    </section>

    <!-- 个人技能栈薪资预估模拟器 -->
    <section class="sim-layout">
      <div class="card">
        <div class="card-title">交互式个人技能栈薪资预估模拟器</div>
        <div class="card-sub">改变城市、学历、经验或点选右侧高溢价推荐技能，估值与月净留存即时刷新</div>
        <div class="sim-controls">
          <div class="sim-field"><label for="simCity">目标城市</label><select id="simCity" class="ctrl-select"></select></div>
          <div class="sim-field"><label for="simEdu">个人学历</label><select id="simEdu" class="ctrl-select"><option value="大专" selected>大专（软件技术）</option><option value="本科">本科</option><option value="硕士">硕士</option><option value="不限">不限学历</option></select></div>
          <div class="sim-field"><label for="simExp">目标经验阶段</label><select id="simExp" class="ctrl-select"><option value="应届/在校">应届/在校</option><option value="1-3年" selected>1-3年（毕业初期）</option><option value="3-5年">3-5年（骨干跃升期）</option><option value="5-10年">5-10年（资深/架构）</option></select></div>
        </div>
        <div style="font-size:12px;font-weight:600;color:var(--text-secondary);margin-bottom:4px;">勾选已掌握或计划主攻的核心技能（点击多选）：</div>
        <div class="skill-chip-pool" id="simSkillPool"></div>
      </div>

      <div class="sim-result-box">
        <div>
          <div style="font-size:12px;font-weight:700;color:var(--accent-cyan);letter-spacing:0.04em;">实时估算目标月薪中位数</div>
          <div class="sim-big-num" id="simEstSalary">-- K/月</div>
          <div style="font-size:12.5px;color:var(--text-secondary);margin-top:4px;" id="simEstRange">--</div>
        </div>
        <div class="sim-mini-grid">
          <div class="sim-mini-card"><div style="font-size:11px;color:var(--text-muted);">预估年包 (含年终)</div><div style="font-size:17px;font-weight:800;margin-top:2px;" id="simEstAnnual">-- 万</div></div>
          <div class="sim-mini-card"><div style="font-size:11px;color:var(--text-muted);">扣除成本月净留存</div><div style="font-size:17px;font-weight:800;margin-top:2px;color:var(--accent-emerald);" id="simEstNet">-- K</div></div>
          <div class="sim-mini-card"><div style="font-size:11px;color:var(--text-muted);">同画像相似匹配岗</div><div style="font-size:17px;font-weight:800;margin-top:2px;" id="simEstMatch">-- 条</div></div>
        </div>
        <div>
          <div style="font-size:12px;font-weight:700;margin-bottom:6px;">推荐下一步补齐的高溢价增值技能（点击直接加入测算）：</div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;" id="simRecoSkills"></div>
        </div>
      </div>
    </section>

    <!-- 四大软件技术（大专）高 ROI 突围赛道学习路线图 -->
    <section>
      <div class="sec-header">
        <div class="sec-heading">软件技术（大专）四大高 ROI 突围赛道学习路线图</div>
        <div class="sec-desc">精选大专开放率高、工程实践导向强、3–5 年薪资跃迁幅度最大的四条主攻方向</div>
      </div>
      <div class="grid-2">
        <div class="card" style="display:flex;flex-direction:column;gap:9px;">
          <div style="display:flex;justify-content:space-between;align-items:center;"><strong style="font-size:15.5px;">路线 1 · 云计算与 DevOps 运维</strong><span class="pill-tag" style="background:rgba(16,185,129,0.16);color:var(--accent-emerald);">3–5 年中位 21.0K</span></div>
          <div class="roadmap-step"><span class="step-num">1</span><div><strong>夯实底座</strong>：Linux 系统管理、Shell/Python 运维脚本、TCP/IP 网络排错与 Nginx 反向代理</div></div>
          <div class="roadmap-step"><span class="step-num">2</span><div><strong>容器编排</strong>：Docker 镜像构建、Docker Compose 多服务编排、Kubernetes 核心部署与排障</div></div>
          <div class="roadmap-step"><span class="step-num">3</span><div><strong>自动化作品</strong>：搭建 GitLab CI/CD + Prometheus/Grafana 监控告警实战平台写入简历</div></div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:9px;">
          <div style="display:flex;justify-content:space-between;align-items:center;"><strong style="font-size:15.5px;">路线 2 · AI 应用与 Agent 工程</strong><span class="pill-tag" style="background:rgba(167,139,250,0.16);color:var(--accent-violet);">3–5 年中位 23.5K</span></div>
          <div class="roadmap-step"><span class="step-num">1</span><div><strong>工程语言</strong>：Python 异步编程、FastAPI 接口开发、PostgreSQL/Redis 与主流大模型 API 调用</div></div>
          <div class="roadmap-step"><span class="step-num">2</span><div><strong>核心框架</strong>：Prompt 工程结构化输出、向量数据库（Milvus/Chroma）与企业知识库 RAG 检索增强</div></div>
          <div class="roadmap-step"><span class="step-num">3</span><div><strong>Agent 作品</strong>：独立上线多工具调用 AI 智能体（含前端流式对话界面 + 评估日志）</div></div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:9px;">
          <div style="display:flex;justify-content:space-between;align-items:center;"><strong style="font-size:15.5px;">路线 3 · 自动化测试开发</strong><span class="pill-tag" style="background:rgba(59,130,246,0.16);color:var(--accent-cyan);">大专开放率 44%+</span></div>
          <div class="roadmap-step"><span class="step-num">1</span><div><strong>测试基础</strong>：SQL 复杂联表校验、HTTP 抓包分析、Postman/Apifox 接口自动化断言</div></div>
          <div class="roadmap-step"><span class="step-num">2</span><div><strong>代码自动化</strong>：Python + Pytest 框架封装 + Playwright 浏览器端到端 UI 自动化测试</div></div>
          <div class="roadmap-step"><span class="step-num">3</span><div><strong>质量平台</strong>：JMeter/Locust 性能压测 + 定时回归测试报告平台，从功能测试跃迁测开</div></div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:9px;">
          <div style="display:flex;justify-content:space-between;align-items:center;"><strong style="font-size:15.5px;">路线 4 · Python / Web 全栈开发</strong><span class="pill-tag" style="background:rgba(245,158,11,0.16);color:var(--accent-amber);">3–5 年中位 18.0K</span></div>
          <div class="roadmap-step"><span class="step-num">1</span><div><strong>前端交互</strong>：HTML5/CSS3、TypeScript、Vue3/React 组件化与 ECharts 数据可视化开发</div></div>
          <div class="roadmap-step"><span class="step-num">2</span><div><strong>后端服务</strong>：Python FastAPI/Django RESTful 接口、JWT 鉴权、MySQL 索引优化与 Redis 缓存</div></div>
          <div class="roadmap-step"><span class="step-num">3</span><div><strong>上线部署</strong>：完整前后端分离 SaaS/BI 系统 Docker 容器化公网部署（含 Git 规范提交）</div></div>
        </div>
      </div>
    </section>

    <!-- 全量 5,927 条招聘明细检索与导出 -->
    <section class="card">
      <div class="sec-header" style="margin-bottom:12px;">
        <div>
          <div class="sec-heading">5,927 条清洗后招聘岗位明细检索器</div>
          <div class="sec-desc" id="explorerCount">支持多关键词空格组合检索（例如：成都 大专 Python）并一键导出 CSV</div>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <input type="text" id="jobSearch" class="ctrl-input" style="width:270px;" placeholder="输入城市 / 赛道 / 学历 / 技能关键词..." />
          <select id="jobSort" class="ctrl-select">
            <option value="sm_desc">按月薪从高到低</option>
            <option value="cr_desc">按城市性价比从高到低</option>
            <option value="ym_desc">按发布时间最新</option>
          </select>
          <button class="btn-ghost" onclick="PortalCommon.exportCSV(getExplorerRows(), '岗位明细检索结果.csv')">⬇ 导出检索 CSV</button>
        </div>
      </div>
      <div class="table-wrap"><table id="tblJobs"></table></div>
      <div style="display:flex;justify-content:flex-end;align-items:center;gap:8px;margin-top:12px;font-size:12px;color:var(--text-secondary);">
        <span id="pagerInfo">第 1 页</span>
        <button class="nav-btn" onclick="changePage(-1)">上一页</button>
        <button class="nav-btn" onclick="changePage(1)">下一页</button>
      </div>
    </section>
  </main>

  <footer id="siteFooter"></footer>

  <script>
    const D = window.PORTAL_DATA;
    const RAW_RECORDS = D.records;
    let selectedSimSkills = new Set(['Python', 'Linux', 'Docker', 'SQL']);
    let currentPage = 1;
    const PAGE_SIZE = 12;

    function initSimulator() {
      document.getElementById('simCity').innerHTML = D.citiesList.map(c => `<option value="${c}" ${c === '成都' ? 'selected' : ''}>${c}</option>`).join('');
      document.getElementById('simSkillPool').innerHTML = D.simSkills.map(sk =>
        `<button type="button" class="skill-chip ${selectedSimSkills.has(sk) ? 'selected' : ''}" data-sk="${sk}" onclick="toggleSkill('${sk}', this)">${sk}</button>`
      ).join('');
      ['simCity','simEdu','simExp'].forEach(id => document.getElementById(id).addEventListener('change', computeSim));
      computeSim();
    }

    function toggleSkill(sk, btn) {
      if (selectedSimSkills.has(sk)) { selectedSimSkills.delete(sk); btn && btn.classList.remove('selected'); }
      else { selectedSimSkills.add(sk); btn && btn.classList.add('selected'); }
      computeSim();
    }

    function addRecoSkill(sk) {
      selectedSimSkills.add(sk);
      const chip = document.querySelector(`.skill-chip[data-sk="${CSS.escape(sk)}"]`);
      if (chip) chip.classList.add('selected');
      computeSim();
    }

    function computeSim() {
      const city = document.getElementById('simCity').value;
      const edu = document.getElementById('simEdu').value;
      const exp = document.getElementById('simExp').value;
      const mySkills = Array.from(selectedSimSkills);

      let base = RAW_RECORDS.filter(r => r.ct === city && r.ex === exp && (edu === '大专' ? (r.ed === '大专' || r.ed === '不限') : r.ed === edu));
      if (base.length < 15) base = RAW_RECORDS.filter(r => r.ct === city && r.ex === exp);
      if (base.length < 15) base = RAW_RECORDS.filter(r => r.ct === city);

      const cityMed = PortalCommon.median(RAW_RECORDS.filter(r => r.ct === city).map(r => r.sm));
      const globalMed = PortalCommon.median(RAW_RECORDS.map(r => r.sm));
      const lc = base.length ? base[0].lc : 4.2;
      const baseSals = base.map(r => r.sm).sort((a, b) => a - b);
      const baseP25 = PortalCommon.quantile(baseSals, 0.25);
      const baseP50 = PortalCommon.quantile(baseSals, 0.50);
      const baseP75 = PortalCommon.quantile(baseSals, 0.75);

      let skillUplift = 0;
      let hitJobs = base.length;
      if (mySkills.length) {
        const prems = mySkills.map(sk => {
          const arr = RAW_RECORDS.filter(r => r.sk && r.sk.split(', ').includes(sk)).map(r => r.sm);
          return arr.length >= 10 ? (PortalCommon.median(arr) - globalMed) : 0;
        });
        const pos = prems.filter(v => v > 0).sort((a, b) => b - a);
        const topSum = pos.slice(0, 4).reduce((acc, v, i) => acc + v * Math.pow(0.55, i), 0);
        skillUplift = Math.max(-0.5, Math.min(7.5, topSum * 0.42 + Math.min(1.6, mySkills.length * 0.22)));
        hitJobs = base.filter(r => mySkills.some(s => r.sk && r.sk.split(', ').includes(s))).length || base.length;
      }

      const p25 = baseP25 + skillUplift * 0.82;
      const p50 = baseP50 + skillUplift;
      const p75 = baseP75 + skillUplift * 1.15;
      const ann = p50 * 13.4 / 10;
      const net = Math.max(0, p50 - lc);
      const diffCity = (p50 - cityMed).toFixed(1);
      const diffSign = Number(diffCity) >= 0 ? `+${diffCity}K` : `${diffCity}K`;

      document.getElementById('simEstSalary').textContent = `${p50.toFixed(1)} K/月`;
      document.getElementById('simEstRange').textContent = `定位基准 ${baseP50.toFixed(1)}K + 技能溢价 +${skillUplift.toFixed(1)}K ｜ 区间 ${p25.toFixed(1)}K–${p75.toFixed(1)}K（较${city}中位 ${diffSign}）`;
      document.getElementById('simEstAnnual').textContent = `${ann.toFixed(1)} 万`;
      document.getElementById('simEstNet').textContent = `${net.toFixed(1)} K`;
      document.getElementById('simEstMatch').textContent = `${hitJobs} 条`;

      const skStats = {};
      RAW_RECORDS.forEach(r => { (r.sk ? r.sk.split(', ') : []).forEach(sk => { if (sk && !selectedSimSkills.has(sk)) (skStats[sk] = skStats[sk] || []).push(r.sm); }); });
      const recos = Object.entries(skStats).filter(([, a]) => a.length >= 45).map(([sk, a]) => ({ sk, prem: (PortalCommon.median(a) - globalMed) * 0.45 })).filter(x => x.prem > 0.6).sort((a, b) => b.prem - a.prem).slice(0, 4);
      document.getElementById('simRecoSkills').innerHTML = recos.length
        ? recos.map(x => `<button type="button" class="reco-pill" onclick="addRecoSkill('${x.sk}')">+ ${x.sk}（预计 +${x.prem.toFixed(1)}K）</button>`).join('')
        : '<span style="font-size:12px;color:var(--text-secondary);">当前技能组合已覆盖市场头部高溢价技能栈！</span>';
    }

    function getExplorerRows() {
      const kw = (document.getElementById('jobSearch').value || '').trim().toLowerCase();
      const sortBy = document.getElementById('jobSort').value;
      let list = RAW_RECORDS;
      if (kw) {
        const terms = kw.split(/\s+/).filter(Boolean);
        list = list.filter(r => terms.every(t => `${r.ct} ${r.rc} ${r.rg} ${r.ed} ${r.ex} ${r.sk}`.toLowerCase().includes(t)));
      }
      const copy = [...list];
      if (sortBy === 'sm_desc') copy.sort((a, b) => b.sm - a.sm);
      else if (sortBy === 'cr_desc') copy.sort((a, b) => b.cr - a.cr);
      else copy.sort((a, b) => b.ym.localeCompare(a.ym));
      return copy;
    }

    function renderExplorer() {
      const list = getExplorerRows();
      const totalPages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
      if (currentPage > totalPages) currentPage = totalPages;
      const slice = list.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);
      document.getElementById('explorerCount').textContent = `当前检索命中 ${list.length.toLocaleString()} 条有效清洗记录`;
      document.getElementById('pagerInfo').textContent = `第 ${currentPage} / ${totalPages} 页（共 ${list.length.toLocaleString()} 条）`;
      document.getElementById('tblJobs').innerHTML =
        '<thead><tr><th>月份</th><th>城市</th><th>赛道方向</th><th>月薪</th><th>年包</th><th>性价比</th><th>经验</th><th>学历</th><th>核心技能栈</th></tr></thead><tbody>' +
        slice.map(r => `<tr><td style="color:var(--text-muted);">${r.ym}</td><td><strong>${r.ct}</strong></td><td>${r.rc}</td><td style="color:var(--accent-cyan);font-weight:700;">${r.sm}K</td><td>${r.an}万</td><td style="color:var(--accent-emerald);font-weight:700;">${r.cr}x</td><td>${r.ex}</td><td>${r.ed}</td><td style="color:var(--text-secondary);max-width:340px;">${r.sk}</td></tr>`).join('') + '</tbody>';
    }

    function changePage(d) { currentPage = Math.max(1, currentPage + d); renderExplorer(); }
    document.getElementById('jobSearch').addEventListener('input', () => { currentPage = 1; renderExplorer(); });
    document.getElementById('jobSort').addEventListener('change', () => { currentPage = 1; renderExplorer(); });

    PortalCommon.mountChrome('career');
    initSimulator();
    renderExplorer();
  </script>
</body>
</html>
"""


def build_gallery_page() -> str:
    return _head("300DPI 出版级图表展厅与实机画廊", include_echarts=False, include_data=False) + r"""
<style>
  .gal-card { background:var(--bg-surface); border:1px solid var(--border-subtle); border-radius:16px; overflow:hidden; box-shadow:var(--shadow-card); display:flex; flex-direction:column; cursor:pointer; transition:transform 0.22s ease, border-color 0.22s ease; }
  .gal-card:hover { transform:translateY(-3px); border-color:rgba(59,130,246,0.52); }
  .gal-img-box { aspect-ratio:16/10; background:#0B1221; overflow:hidden; position:relative; }
  .gal-img-box.chart-frame { background:#FFFFFF; padding:6px; }
  .gal-img-box img { width:100%; height:100%; object-fit:cover; object-position:top center; display:block; transition:transform 0.35s ease; }
  .gal-img-box.chart-frame img { object-fit:contain; object-position:center; }
  .gal-card:hover .gal-img-box img { transform:scale(1.03); }
  .gal-body { padding:14px 16px 16px; display:flex; flex-direction:column; gap:6px; flex:1; }
  .gal-body h3 { font-size:14.5px; font-weight:700; }
  .gal-body p { font-size:12.5px; color:var(--text-secondary); line-height:1.55; }
</style>
<body>
  <header id="siteNav"></header>

  <main class="page-wrap">
    <section class="visual-hero compact">
      <img class="visual-hero-bg" src="./images/scene_ai_engineer.jpg?v=2" alt="自然光下的现代研发工作台实景摄影" />
      <div class="hero-content">
        <div class="eyebrow">出版级视觉资产展厅 · 点击任意图卡全屏灯箱检阅与原图下载</div>
        <h1>300DPI <span>Matplotlib 图表展厅</span> 与双引擎实机画廊</h1>
        <p class="hero-lead">
          完整收录 6 张色盲友好、零基线规范的 300DPI 出版级统计图表（每张附可视化选型依据与避免误区说明），
          以及 Streamlit + Plotly 主看板与 Pyecharts 离线大屏的 7 张高分辨率实机运行截图。
        </p>
      </div>
    </section>

    <!-- 展区一：6 张 300DPI 出版级静态图 -->
    <section>
      <div class="sec-header">
        <div class="sec-heading">展区一：6 张 Matplotlib / Seaborn 300DPI 出版级统计图表</div>
        <div class="sec-desc">点击卡片全屏放大，支持键盘 ← / → 方向键连续巡展</div>
      </div>
      <div class="grid-3" id="chartsGrid"></div>
    </section>

    <!-- 展区二：7 张双引擎实机运行截图 -->
    <section>
      <div class="sec-header">
        <div class="sec-heading">展区二：双引擎交互看板实机运行效果图（Streamlit 5 页 + Pyecharts 2 页）</div>
        <div class="sec-desc">无需本地部署 Python 即可在公网直接查验主/备双交互看板实机界面</div>
      </div>
      <div class="grid-3" id="shotsGrid"></div>
    </section>
  </main>

  <!-- 全屏高清灯箱 -->
  <div class="modal-backdrop" id="lightbox" onclick="if(event.target===this) closeLightbox()">
    <div class="modal-box">
      <div class="modal-head">
        <div>
          <strong id="lbTitle" style="font-size:15px;">--</strong>
          <span id="lbIndex" style="margin-left:10px;font-size:12px;color:var(--text-muted);">--</span>
        </div>
        <div style="display:flex;gap:8px;">
          <button class="nav-btn" onclick="stepLightbox(-1)">← 上一张</button>
          <button class="nav-btn" onclick="stepLightbox(1)">下一张 →</button>
          <a class="nav-btn" id="lbDownload" href="#" download>⬇ 下载原图</a>
          <button class="nav-btn" onclick="closeLightbox()">关闭 (Esc)</button>
        </div>
      </div>
      <div class="modal-stage">
        <img id="lbImg" src="" alt="高清预览大图" />
        <p id="lbDesc" style="font-size:13px;color:var(--text-secondary);max-width:860px;text-align:center;"></p>
      </div>
    </div>
  </div>

  <footer id="siteFooter"></footer>

  <script>
    const CHARTS = [
      { src: './images/charts/fig01_cleaning_audit.png', tag: '数据审计 · 双子图', title: '图 1 · 数据清洗缺失率归零与薪资右偏分布验证', desc: '左图量化 7 个关键字段清洗前后缺失率清零过程；右图叠加 KDE 密度曲线与中位/均值基准线，揭示 17.0K 中位数与 19.3K 均值的右偏差异。' },
      { src: './images/charts/fig02_monthly_trend.png', tag: '时间型 · 折线 + MA3', title: '图 2 · 2024–2026 三大技术群月度岗位演变趋势', desc: '叠绘原始月度波动与 3 个月滚动均值（MA3）平滑趋势，并标注历年“金三银四”春招潮汐与 AI 赛道占比逆势攀升（+6.8pp）。' },
      { src: './images/charts/fig03_role_salary_dumbbell.png', tag: '比较型 · 零基线哑铃图', title: '图 3 · 十大技术赛道中位月薪 vs 平均月薪哑铃对比', desc: '严格从 0 基线起步杜绝截断夸大误区，直观展示各赛道均值被头部高薪拉升的幅度（AI 大模型赛道拉升差值最大）。' },
      { src: './images/charts/fig04_exp_edu_boxplot.png', tag: '分布型 · 小提琴 + 箱线', title: '图 4 · 工作经验与学历维度月薪分布形态对比', desc: '同时呈现四分位盒须与概率密度分布，清晰量化工作经验（r=0.54）对薪酬跃迁的驱动力显著强于单一学历标签（r=0.36）。' },
      { src: './images/charts/fig05_city_value_quadrant.png', tag: '关联型 · 四象限气泡图', title: '图 5 · 全国 18 城月生活成本与中位月薪性价比四象限', desc: '以参考月生活成本为横轴、中位月薪为纵轴、岗位规模为气泡面积，清晰定位成都、杭州、武汉位于“低成本高回报”优选区。' },
      { src: './images/charts/fig06_skill_premium_and_college.png', tag: '文本衍生 + 比较型', title: '图 6 · 高薪技能溢价 TOP 12 与软件技术大专突围对比', desc: '过滤样本≥40 的高频技能避免小样本噪声，并量化对比专科与本科在 3–5 年经验后的薪资收敛赛道。' },
    ];

    const SHOTS = [
      { src: './images/shots/streamlit_tab1_overview.png', tag: 'Streamlit 主看板 · Tab 1', title: '实机图 1 · 左侧 7 维全局联动筛选与动态 KPI 洞察', desc: '主交互式 BI 系统首页，支持年份、城市能级、城市、大类、赛道、学历与经验 7 维联动刷新全页指标。' },
      { src: './images/shots/streamlit_tab1_charts.png', tag: 'Streamlit 主看板 · 地理与时序', title: '实机图 2 · 全国 18 城交互地图与月度趋势联动', desc: 'Plotly 交互式地图与时间折线联动视图，支持悬停精细读数与缩放聚焦。' },
      { src: './images/shots/streamlit_tab3_skills.png', tag: 'Streamlit 主看板 · 旭日与技能', title: '实机图 3 · 旭日图层级下钻与技能溢价气泡图', desc: '展示「技术大类 → 赛道 → 学历」层级占比与技能需求渗透率×薪资溢价关联矩阵。' },
      { src: './images/shots/streamlit_tab4_career_sim.png', tag: 'Streamlit 主看板 · 模拟器', title: '实机图 4 · 软件技术（大专）个人薪资预估模拟器', desc: '专为本专业学生定制的互动估值工具，实时测算目标城市+技能组合的薪酬区间与净留存。' },
      { src: './images/shots/streamlit_tab5_audit.png', tag: 'Streamlit 主看板 · 审计导出', title: '实机图 5 · 数据清洗质量审计页与 CSV 明细导出', desc: '内置 5 步清洗留痕日志展示、相关性热力矩阵及筛选结果一键下载。' },
      { src: './images/shots/pyecharts_tab1_overview.png', tag: 'Pyecharts 升级大屏 · Tab 1', title: '实机图 6 · 暗夜曜石版中国省份地图与趋势大屏', desc: '全新升级的双主题 Pyecharts 离线与公网大屏，支持一键演示场景、三向点击下钻与同步暗/亮换肤。' },
      { src: './images/shots/pyecharts_tab3_skills.png', tag: 'Pyecharts 升级大屏 · Tab 3', title: '实机图 7 · 三级旭日图与 82 种高频技能词云', desc: '点击词云内任意技术关键词即可实时过滤全页关联岗位并刷新 KPI 与城市分布。' },
      { src: './images/shots/web_v3_home.png', tag: '6 页旗舰网站 · 首页', title: '实机图 8 · 纪实实拍视觉多页面旗舰官网首页', desc: '采用纪实实拍摄影主视觉与 4 大主题图文 Bento 卡片，支持 1-6 快捷键演播切页与移动端扫码适配。' },
      { src: './images/shots/web_v3_cities_radar.png', tag: '6 页旗舰网站 · 18 城专题', title: '实机图 9 · 成都 vs 广州 6 维雷达双雄 PK 对比器', desc: '直观量化成都凭借 3.45x 性价比与 10.30K 月净留存反超一线广州（10.15K），支持全国 18 城任意两两 PK。' },
      { src: './images/shots/web_v3_heatmaps.png', tag: '6 页旗舰网站 · 关联热力矩阵', title: '实机图 10 · 皮尔逊相关性与城市×赛道双热力矩阵', desc: '一图实证工作经验 r=0.54 > 学历 0.36 >> 技能数量 0.03，并支持点击城市×赛道格子联动下钻。' },
    ];

    const ALL_ITEMS = [...CHARTS, ...SHOTS];
    let curIdx = 0;

    function renderGrid(elId, items, offset, isChartFrame) {
      document.getElementById(elId).innerHTML = items.map((it, idx) => `
        <article class="gal-card" onclick="openLightbox(${offset + idx})">
          <div class="gal-img-box ${isChartFrame ? 'chart-frame' : ''}"><img src="${it.src}" alt="${it.title}" loading="lazy" /></div>
          <div class="gal-body">
            <div><span class="pill-tag">${it.tag}</span></div>
            <h3>${it.title}</h3>
            <p>${it.desc}</p>
          </div>
        </article>
      `).join('');
    }

    function openLightbox(idx) {
      curIdx = (idx + ALL_ITEMS.length) % ALL_ITEMS.length;
      const it = ALL_ITEMS[curIdx];
      document.getElementById('lbTitle').textContent = it.title;
      document.getElementById('lbIndex').textContent = `${curIdx + 1} / ${ALL_ITEMS.length} · ${it.tag}`;
      document.getElementById('lbImg').src = it.src;
      document.getElementById('lbDesc').textContent = it.desc;
      document.getElementById('lbDownload').href = it.src;
      document.getElementById('lightbox').classList.add('open');
    }
    function stepLightbox(d) { openLightbox(curIdx + d); }
    function closeLightbox() { document.getElementById('lightbox').classList.remove('open'); }

    document.addEventListener('keydown', (e) => {
      if (!document.getElementById('lightbox').classList.contains('open')) return;
      if (e.key === 'Escape') closeLightbox();
      if (e.key === 'ArrowRight') stepLightbox(1);
      if (e.key === 'ArrowLeft') stepLightbox(-1);
    });

    PortalCommon.mountChrome('gallery');
    renderGrid('chartsGrid', CHARTS, 0, true);
    renderGrid('shotsGrid', SHOTS, CHARTS.length, false);
  </script>
</body>
</html>
"""


def build_methodology_page() -> str:
    return _head("数据工程、清洗审计与方法论", include_echarts=True, include_data=True) + r"""
<style>
  .funnel-grid { display:grid; grid-template-columns:repeat(5,1fr); gap:12px; }
  @media (max-width:1080px) { .funnel-grid { grid-template-columns:1fr; } }
  .funnel-step { position:relative; background:var(--bg-surface); border:1px solid var(--border-subtle); border-top:3px solid var(--f-col,#3B82F6); border-radius:14px; padding:15px 16px; box-shadow:var(--shadow-card); }
  .funnel-num { font-size:22px; font-weight:800; font-variant-numeric:tabular-nums; margin:6px 0 3px; }
  .commit-row { display:grid; grid-template-columns:76px 92px 136px 1fr; align-items:center; gap:12px; padding:10px 14px; border-radius:10px; background:var(--bg-input); border:1px solid var(--border-subtle); font-size:12.5px; }
  .commit-tag { justify-self:start; padding:2px 9px; border-radius:6px; font-size:11px; font-weight:700; font-family:Consolas,monospace; }
  .commit-tag.feat { background:rgba(59,130,246,0.16); color:#60A5FA; }
  .commit-tag.docs { background:rgba(139,92,246,0.16); color:#A78BFA; }
  .commit-tag.test { background:rgba(16,185,129,0.16); color:#34D399; }
  .commit-tag.perf { background:rgba(20,184,166,0.16); color:#2DD4BF; }
  .commit-tag.chore { background:rgba(245,158,11,0.16); color:#FBBF24; }
  html[data-theme="light"] .commit-tag.feat { color:#1D4ED8; }
  html[data-theme="light"] .commit-tag.docs { color:#6D28D9; }
  html[data-theme="light"] .commit-tag.test { color:#047857; }
  html[data-theme="light"] .commit-tag.perf { color:#0F766E; }
  html[data-theme="light"] .commit-tag.chore { color:#B45309; }
</style>
<body>
  <header id="siteNav"></header>

  <main class="page-wrap">
    <!-- 数据清洗棱镜 3D 视觉 Hero -->
    <section class="visual-hero compact">
      <img class="visual-hero-bg" src="./images/scene_data_pipeline.jpg?v=2" alt="现代数据中心服务器机柜走廊实景摄影" />
      <div class="hero-content">
        <div class="eyebrow">考核一 &amp; 考核二 &amp; 进阶三 · 全链路工程可追溯审计</div>
        <h1>5 步 <span>可追溯数据清洗</span> 与 7 类可视化选型规范</h1>
        <p class="hero-lead">
          所有原始数据清洗过程均由 Python 脚本自动化留痕并输出 <code style="color:#60A5FA;font-family:Consolas,monospace;">cleaning_report.json</code>，彻底杜绝手工黑盒篡改；
          同步公开 18 个核心字段字典、7 大类图表选型依据与多阶段 Git 语义化研发演进时间线。
        </p>
      </div>
    </section>

    <!-- 5 步可视化数据清洗漏斗 -->
    <section>
      <div class="sec-header">
        <div class="sec-heading">五阶段全链路数据清洗漏斗（6,398 → 5,927，保留率 92.64%）</div>
        <div class="sec-desc">从重复抓取、混合薪资文本到 IQR 离群值与语义缺失插补，每一步行数变化 100% 可复现</div>
      </div>
      <div class="funnel-grid" id="funnelGrid"></div>
    </section>

    <!-- 缺失率归零验证柱图 + 清洗审计表 -->
    <section class="grid-2">
      <div class="card"><div id="chartCleanAudit" class="chart-box"></div></div>
      <div class="card">
        <div class="card-title">清洗步骤量化留痕审计表</div>
        <div class="card-sub">完整记录每步处理前后行数、受影响记录数及具体算法口径</div>
        <div class="table-wrap"><table id="tblSteps"></table></div>
      </div>
    </section>

    <!-- 18 核心字段交互筛选数据字典 -->
    <section class="card">
      <div class="sec-header">
        <div>
          <div class="sec-heading">核心字段数据字典（18 字段全解）</div>
          <div class="sec-desc">涵盖原始采集字段、清洗规范字段与分析衍生特征字段，支持按类型筛选查阅</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button class="chip-btn active" onclick="renderDict('ALL', this)">全部字段 (18)</button>
          <button class="chip-btn" onclick="renderDict('原始', this)">原始采集字段</button>
          <button class="chip-btn" onclick="renderDict('清洗', this)">清洗标准化字段</button>
          <button class="chip-btn" onclick="renderDict('衍生', this)">特征工程衍生字段</button>
        </div>
      </div>
      <div class="table-wrap"><table id="tblDict"></table></div>
    </section>

    <!-- 7 大可视化类型选型矩阵 -->
    <section class="card">
      <div class="sec-header">
        <div class="sec-heading">7 大类可视化图表选型依据与防误区矩阵</div>
        <div class="sec-desc">严格对照考核评分表基础项 ②，每张图表均基于数据类型与业务分析目的精准匹配</div>
      </div>
      <div class="table-wrap"><table id="tblMatrix"></table></div>
    </section>

    <!-- Python 全栈源码模块对照表（老师查代码直达） -->
    <section class="card">
      <div class="sec-header">
        <div class="sec-heading">Python 全栈源码架构（本网站、全部图表与主看板均由 Python 代码自动生成）</div>
        <div class="sec-desc">所有核心源码均已单独归档至桌面「06_核心Python源码直达（老师查代码看这里）」与 GitHub 公开仓库，随时可逐行查验</div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Python 源码模块</th><th>核心技术栈</th><th>生成内容与职责</th></tr></thead>
          <tbody>
            <tr><td><code style="color:var(--accent-cyan);font-weight:700;">src/data_cleaning.py</code></td><td>Pandas / NumPy / Regex</td><td>5 步自动化清洗管道（6,398→5,927）、薪资正则解析、IQR 异常拦截、82 技能展开与审计 JSON</td></tr>
            <tr><td><code style="color:var(--accent-cyan);font-weight:700;">src/analytics.py</code></td><td>Pandas / SciPy 统计</td><td>18 城性价比、十大赛道薪酬、技能溢价 TOP 排行、皮尔逊相关性矩阵（r=0.54 vs 0.03）与大专 ROI</td></tr>
            <tr><td><code style="color:var(--accent-cyan);font-weight:700;">src/build_static_charts.py</code></td><td>Matplotlib / Seaborn</td><td>批量渲染 6 张 300DPI 出版级静态统计图（带双峰标注、中位参考线与零重叠四象限）</td></tr>
            <tr><td><code style="color:var(--accent-cyan);font-weight:700;">src/build_pyecharts_dashboard.py</code></td><td>Python Pyecharts</td><td>构建中国地图、时序趋势、哑铃/箱线、旭日图、82 技能词云、相关性与城市×赛道双热力图配置</td></tr>
            <tr><td><code style="color:var(--accent-cyan);font-weight:700;">src/build_web_portal.py</code></td><td>Python 静态站点生成器</td><td>由 Python 编程动态组装全部 6 个独立网页 HTML、数据 JSON 脚本与 18 城双雄雷达 PK 交互引擎</td></tr>
            <tr><td><code style="color:var(--accent-cyan);font-weight:700;">app/dashboard.py</code></td><td>Streamlit / Plotly</td><td>纯 Python 实时交互 BI 主看板（5 页 7 维联动筛选、下钻分析、求职模拟器与 CSV 导出）</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Git 语义化版本迭代时间线 -->
    <section class="card">
      <div class="sec-header">
        <div class="sec-heading">Git 多阶段语义化版本迭代时间线（进阶附加分查验）</div>
        <div class="sec-desc">遵循 Conventional Commits 规范按研发里程碑逐步提交，绝非期末一次性打包</div>
      </div>
      <div style="display:flex;flex-direction:column;gap:9px;" id="gitList"></div>
    </section>
  </main>

  <footer id="siteFooter"></footer>

  <script>
    const D = window.PORTAL_DATA;
    const REPORT = D.report;
    let auditChart = null;

    const DICT_ROWS = [
      ['job_id', '原始', '字符串', '岗位唯一主键，用于步骤 1 精确去重（剔除 198 条重复抓取）'],
      ['publish_date', '清洗', '日期', '统一标准化为 YYYY-MM-DD，剔除无法解析的脏日期记录'],
      ['year / year_month', '衍生', '时间维度', '拆解年份与年月字符串，驱动 2024–2026 月度需求趋势与春/秋招潮汐分析'],
      ['role_group', '原始', '分类', '三大技术群：AI与数据智能 / 应用与工程研发 / 质量运维与安全'],
      ['role_category', '原始', '分类', '十大细分技术赛道（AI大模型、AI应用/Agent、后端、DevOps、测开等）'],
      ['city / province', '清洗', '地理', '剥离“市/高新区/软件园”等后缀与商圈噪声，归一化为 18 座标准科技城市'],
      ['city_tier', '衍生', '有序分类', '映射为一线城市 / 新一线城市 / 二线城市三级能级标签'],
      ['salary_raw', '原始', '混合文本', '含 15-25K·14薪、1.5-2.2万/月、8000-12000元/月、面议等复杂文本'],
      ['salary_mid_k', '清洗', '数值(K/月)', '正则统一折算为月薪中位值（千元/月），剔除面议与 IQR 极端离群值'],
      ['months_per_year', '清洗', '数值(薪)', '提取 13–16 薪年底双薪/多薪数，未标注默认按 12 薪保守折算'],
      ['annual_package_w', '衍生', '数值(万/年)', '估算税前年包 = salary_mid_k × months_per_year / 10'],
      ['living_cost_k', '衍生', '数值(K/月)', '引入 18 城青年单人租房+通勤+餐饮参考月生活成本基准（如成都 4.2K）'],
      ['net_disposable_k', '衍生', '数值(K/月)', '扣除生活成本后的实际月净留存 = salary_mid_k - living_cost_k'],
      ['salary_cost_ratio', '衍生', '倍率(x)', '城市性价比核心指标 = salary_mid_k / living_cost_k（成都达 3.45x）'],
      ['education', '清洗', '有序分类', '归一化同义词（专科→大专、本科及以上→本科），缺失值按同赛道众数语义插补'],
      ['experience', '清洗', '有序分类', '标准化为 6 档经验区间（应届/在校 → 10年以上），用于分布与相关性分析'],
      ['is_ai_related / college_friendly', '衍生', '布尔(0/1)', '是否涉及大模型/RAG/Agent 技能标识；是否对大专/不限学历开放标识'],
      ['skills_clean', '清洗', '展开列表', '统一大小写并保护 HTML/CSS、Vite/Webpack 复合词，展开为 29,104 条（82 种标准技能）'],
    ];

    const MATRIX_ROWS = [
      ['地理空间型', '中国省份交互热力地图', '地理坐标 + 连续薪资', '直观揭示沿海与成渝/华中软件集群薪资梯度与区域落差', '拒绝无底图散点，省名精确映射 china.js 避免空洞'],
      ['时间型', '月度折线图 + MA3 滚动均值', '33 个连续月度序列', '兼顾春/秋招季节双峰识别与 AI 长期结构性增长趋势', '搭配 DataZoom 时间轴，不强行用柱状图遮挡趋势线'],
      ['比较型', '十大赛道中位 vs 均值横向柱/哑铃图', '10 分类 × 双指标', '长中文标签横向排布零旋转重叠，同步揭露均值右偏拉升', '严格保持 0 基线起步，绝不截断坐标轴制造视觉夸大'],
      ['分布型', '工作经验 / 学历箱线与小提琴图', '有序分组 × 连续薪资', '完整呈现 P25/中位数/P75 与离散跨度，对比经验与学历权重', '不以单一平均值掩盖岗位内部巨大薪资极差'],
      ['关联型', '18 城成本×薪资四象限气泡 + 相关性矩阵', '3–4 维连续数值', '同屏展示生活成本、月薪、岗位规模与四象限优选分区', '气泡按面积（sqrt）而非半径映射，避免大城视觉膨胀'],
      ['比例与层级型', '技术大类 → 赛道 → 学历三级旭日图', '3 层树状层级占比', '交互点击逐层下钻，一层顶三张静态饼图且层次清晰', '禁止使用 3D 饼图或超 7 扇区扁平饼图导致角度误读'],
      ['文本型', '82 技能高频词云 + 溢价排行 TOP 12', '非结构化 JD 技能标签', '词云展示需求热度，溢价横向条形图量化真实涨薪贡献', '溢价榜强制过滤样本≥40 技能，剔除小样本偶发高薪噪声'],
    ];

    function renderFunnel() {
      const cols = ['#F43F5E', '#F59E0B', '#A78BFA', '#3B82F6', '#10B981'];
      document.getElementById('funnelGrid').innerHTML = REPORT.steps.map((s, i) => `
        <div class="funnel-step" style="--f-col:${cols[i % cols.length]};">
          <div style="font-size:11.5px;font-weight:700;color:${cols[i % cols.length]};">${s.step}</div>
          <div class="funnel-num">${s.rows_before.toLocaleString()} → ${s.rows_after.toLocaleString()}</div>
          <div style="font-size:11.5px;color:var(--text-muted);margin-bottom:6px;">处理 / 影响 <strong style="color:var(--text-primary);">${s.affected_count}</strong> 条</div>
          <div style="font-size:12px;color:var(--text-secondary);line-height:1.5;">${s.method}</div>
        </div>
      `).join('');

      document.getElementById('tblSteps').innerHTML =
        '<thead><tr><th>清洗步骤</th><th>前行数</th><th>后行数</th><th>处理数</th><th>方法说明</th></tr></thead><tbody>' +
        REPORT.steps.map(s => `<tr><td><strong>${s.step}</strong></td><td>${s.rows_before}</td><td>${s.rows_after}</td><td style="color:var(--accent-rose);font-weight:700;">${s.affected_count}</td><td style="color:var(--text-secondary);">${s.method}</td></tr>`).join('') + '</tbody>';
    }

    function initAuditChart() {
      auditChart = echarts.init(document.getElementById('chartCleanAudit'));
      auditChart.setOption(structuredClone(D.initOptions.cleanAudit));
      applyAuditTheme();
    }

    function applyAuditTheme() {
      if (!auditChart) return;
      const t = PortalCommon.themeTokens();
      auditChart.setOption({
        title: { textStyle: { color: t.title }, subtextStyle: { color: t.sub } },
        tooltip: { backgroundColor: t.tooltipBg, borderColor: t.tooltipBorder, textStyle: { color: t.tooltipText } },
        legend: { textStyle: { color: t.axisLabel } },
        xAxis: [{ axisLabel: { color: t.axisLabel }, axisLine: { lineStyle: { color: t.axisLine } } }],
        yAxis: [{ nameTextStyle: { color: t.axis }, axisLabel: { color: t.axisLabel }, splitLine: { lineStyle: { color: t.splitLine } } }],
      });
    }

    function renderDict(kind, btn) {
      if (btn) {
        btn.parentElement.querySelectorAll('.chip-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
      }
      const rows = DICT_ROWS.filter(r => kind === 'ALL' || r[1] === kind);
      document.getElementById('tblDict').innerHTML =
        '<thead><tr><th>字段名</th><th>来源阶段</th><th>数据类型</th><th>业务含义与清洗/计算口径</th></tr></thead><tbody>' +
        rows.map(r => `<tr><td><code style="color:var(--accent-cyan);font-weight:700;">${r[0]}</code></td><td><span class="pill-tag">${r[1]}</span></td><td style="color:var(--text-secondary);">${r[2]}</td><td>${r[3]}</td></tr>`).join('') + '</tbody>';
    }

    function renderMatrix() {
      document.getElementById('tblMatrix').innerHTML =
        '<thead><tr><th>可视化大类</th><th>本项目选用图表</th><th>匹配数据结构</th><th>选型核心依据</th><th>规避的可视化误区</th></tr></thead><tbody>' +
        MATRIX_ROWS.map(r => `<tr><td><strong>${r[0]}</strong></td><td style="color:var(--accent-cyan);font-weight:700;">${r[1]}</td><td style="color:var(--text-secondary);">${r[2]}</td><td>${r[3]}</td><td style="color:var(--accent-emerald);">${r[4]}</td></tr>`).join('') + '</tbody>';
    }

    function renderGit() {
      document.getElementById('gitList').innerHTML = D.commits.map(c => {
        const cls = ['feat','docs','test','perf','chore'].includes(c.type) ? c.type : 'chore';
        const label = c.scope ? `${c.type}(${c.scope})` : c.type;
        return `<div class="commit-row">
          <span style="font-family:Consolas,monospace;font-weight:700;color:var(--accent-blue);">${c.sha}</span>
          <span style="font-variant-numeric:tabular-nums;color:var(--text-muted);">${c.date}</span>
          <span class="commit-tag ${cls}">${label}</span>
          <span style="font-weight:500;">${c.title}</span>
        </div>`;
      }).join('');
    }

    PortalCommon.mountChrome('methodology', () => applyAuditTheme());
    renderFunnel();
    initAuditChart();
    renderDict('ALL');
    renderMatrix();
    renderGit();
    window.addEventListener('resize', () => auditChart && auditChart.resize());
  </script>
</body>
</html>
"""


def build_all_web_pages() -> None:
    """构建完整 6 页多页面网站至 `docs/` 并同步镜像至老师阅卷交付包。"""
    # 确保 assets 内的 ECharts 本地文件与图表图片最新
    assets_dst = DOCS_DIR / "assets"
    assets_dst.mkdir(parents=True, exist_ok=True)
    for js in (OUTPUTS_DIR / "assets").glob("*.js"):
        shutil.copy2(js, assets_dst / js.name)

    charts_dst = DOCS_DIR / "images" / "charts"
    shots_dst = DOCS_DIR / "images" / "shots"
    charts_dst.mkdir(parents=True, exist_ok=True)
    shots_dst.mkdir(parents=True, exist_ok=True)
    for p in CHARTS_DIR.glob("*.png"):
        shutil.copy2(p, charts_dst / p.name)
    for p in SCREENSHOTS_DIR.glob("*.png"):
        shutil.copy2(p, shots_dst / p.name)

    data = build_portal_data_js()

    pages = {
        "index.html": build_index_page(data),
        "dashboard.html": build_dashboard_page(data),
        "cities.html": build_cities_page(),
        "career.html": build_career_page(),
        "gallery.html": build_gallery_page(),
        "methodology.html": build_methodology_page(),
    }
    for fname, content in pages.items():
        out = DOCS_DIR / fname
        out.write_text(content, encoding="utf-8")
        print(f"[OK] 生成独立网页: {out.name} ({out.stat().st_size / 1024:.1f} KB)")

    # 同步整个 6 页网站到对应展示目录（兼容 D 盘主工程与桌面答辩版布局）
    mirror_targets = []
    if (PROJECT_ROOT / "01_老师阅卷_作品成品与文档").exists():
        mirror_targets.append(PROJECT_ROOT / "01_老师阅卷_作品成品与文档" / "01_完整多页面网站作品")
    if (PROJECT_ROOT.parent / "01_多页面交互网站作品").exists():
        mirror_targets.append(PROJECT_ROOT.parent / "01_多页面交互网站作品")

    for target_site in mirror_targets:
        target_site.mkdir(parents=True, exist_ok=True)
        for fname in pages:
            shutil.copy2(DOCS_DIR / fname, target_site / fname)
        shutil.copytree(DOCS_DIR / "assets", target_site / "assets", dirs_exist_ok=True)
        shutil.copytree(DOCS_DIR / "images", target_site / "images", dirs_exist_ok=True)
        print(f"[OK] 已镜像完整 6 页多页面网站至: {target_site}")


if __name__ == "__main__":
    import webbrowser

    build_all_web_pages()
    index_html = DOCS_DIR / "index.html"
    if "--no-open" not in sys.argv and index_html.exists():
        print(f"[自动弹出] 正在浏览器中打开 6 页交互式旗舰网站: {index_html}")
        webbrowser.open(index_html.as_uri())
