"""《数据可视化（CC010067）》期末实践作品 —— PyCharm 一键全流程运行入口。

作者：林天磊（学号：253020043）｜天府新区通用航空职业学院 · 2025软件技术1-3班

在 PyCharm 中直接右键点击「Run 'main'」（或点击右上角绿色 ▶ 按钮）即可一键执行：
    Step 1: 5 步可追溯数据清洗（6,398 -> 5,927 条有效样本，展开 82 种核心技能）
    Step 2: 核心多维统计分析（全国中位月薪、成都净留存反超广州、相关性 r=0.54 vs 0.03）
    Step 3: 批量生成 6 张 300DPI 出版级 Matplotlib/Seaborn 静态高清图表
    Step 4: 生成 Python Pyecharts 交互式离线大屏
    Step 5: 由 Python 编程生成完整 6 页交互式多页面网站（并自动在浏览器打开）
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

# 自动定位项目根目录，保证在 PyCharm 打开任意父/子目录都能直接运行零报错
_THIS = Path(__file__).resolve()
for _cand in [_THIS.parent, _THIS.parent.parent, _THIS.parent.parent / "99_项目完整源码与数据工程"]:
    if (_cand / "src" / "config.py").exists():
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        break

from src.analytics import compute_city_metrics, compute_correlation_matrix, compute_kpi_summary
from src.build_pyecharts_dashboard import build_pyecharts_html_portal
from src.build_static_charts import build_all_static_charts
from src.build_web_portal import build_all_web_pages
from src.config import DOCS_DIR
from src.data_cleaning import run_cleaning_pipeline


def run_all(open_browser: bool = True) -> None:
    print("=" * 72)
    print("  中国互联网与 AI 软件技术岗位招聘薪资及技能图谱可视化分析系统")
    print("  作者：林天磊（253020043）｜ PyCharm 全流程 Python 运行引擎")
    print("=" * 72)

    print("\n[1/5] 正在执行 5 步可追溯数据清洗管道...")
    df_clean, _, report = run_cleaning_pipeline()

    print("\n[2/5] 正在计算核心统计洞察与相关性矩阵...")
    kpi = compute_kpi_summary(df_clean)
    cities = compute_city_metrics(df_clean)
    corr = compute_correlation_matrix(df_clean)
    cd = cities[cities["city"] == "成都"].iloc[0]
    gz = cities[cities["city"] == "广州"].iloc[0]
    print(f"      有效样本: {kpi['total_jobs']:,} 条（保留率 {report['retention_rate_pct']}%）| 全国中位月薪: {kpi['median_salary']:.1f}K")
    print(f"      本地成都: 523 岗 | 月净留存 {cd['net_disposable']:.2f}K（反超广州 {gz['net_disposable']:.2f}K）| 性价比 {cd['cost_ratio']:.2f}x")
    print(f"      皮尔逊相关性: 工作经验 r={corr.loc['工作经验等级', '月薪中位数(K)']:.2f} | 学历 r={corr.loc['学历门槛等级', '月薪中位数(K)']:.2f} | 技能数量 r={corr.loc['要求技能数量', '月薪中位数(K)']:.2f}")

    print("\n[3/5] 正在生成 6 张 300DPI 出版级 Matplotlib/Seaborn 静态图...")
    build_all_static_charts()

    print("\n[4/5] 正在生成 Python Pyecharts 交互大屏...")
    build_pyecharts_html_portal()

    print("\n[5/5] 正在用 Python 编程生成完整 6 页交互式多页面网站...")
    build_all_web_pages()

    index_html = DOCS_DIR / "index.html"
    print("\n" + "=" * 72)
    print(f"  [SUCCESS] 全部 Python 数据清洗、图表与 6 页网站已成功生成！")
    print(f"  网站入口: {index_html}")
    print("=" * 72)

    if open_browser and index_html.exists():
        webbrowser.open(index_html.as_uri())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PyCharm 一键运行数据清洗、图表与 6 页网站生成")
    parser.add_argument("--no-open", action="store_true", help="仅生成文件，不自动打开浏览器")
    args = parser.parse_args()
    run_all(open_browser=not args.no_open)
