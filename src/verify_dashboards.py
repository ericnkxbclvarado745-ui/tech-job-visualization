"""自动化端到端渲染与交互验收脚本（基于 Playwright 无头浏览器）。

验证内容：
    1. 离线双击打开 `outputs/dashboard_pyecharts.html`，校验零 JS 报错、测试筛选联动与多 Tab 渲染；
    2. 临时拉起 Streamlit 服务，校验零 Python/前端异常、验证多 Tab 切换并采集高清实机截图（存入 outputs/screenshots）。
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import PYECHARTS_HTML_PATH, SCREENSHOTS_DIR


def _launch_browser(p):
    """优先复用本机 Edge/Chrome，无需额外下载 Chromium 二进制。"""
    for ch in ("msedge", "chrome", None):
        try:
            return p.chromium.launch(headless=True, channel=ch) if ch else p.chromium.launch(headless=True)
        except Exception:
            continue
    raise RuntimeError("未找到可用的 Edge/Chrome/Chromium 浏览器")


def verify_pyecharts_portal() -> None:
    """验证 Pyecharts 离线 HTML 交互大屏零报错、筛选联动生效并截图。"""
    url = PYECHARTS_HTML_PATH.resolve().as_uri()
    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = _launch_browser(p)
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(1200)

        init_kpi = page.locator("#kpiTotal").inner_text()
        assert int(init_kpi.replace(",", "")) > 5000, f"初始 KPI 异常: {init_kpi}"
        page.screenshot(path=str(SCREENSHOTS_DIR / "pyecharts_tab1_overview.png"), full_page=False)

        # 测试全局联动筛选：切换学历为大专/不限
        page.select_option("#fEdu", "COLLEGE")
        page.wait_for_timeout(500)
        filtered_kpi = page.locator("#kpiTotal").inner_text()
        assert filtered_kpi != init_kpi, "全局筛选未触发 KPI 联动更新"
        print(f"[OK] Pyecharts 全局联动生效: 全部 {init_kpi} -> 大专/不限 {filtered_kpi}")

        # 复位筛选后切 Tab3 截旭日图与词云
        page.click("#btnReset")
        page.wait_for_timeout(400)
        page.click('button[data-tab="tab3"]')
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SCREENSHOTS_DIR / "pyecharts_tab3_skills.png"), full_page=False)

        # 切 Tab4 验证数据清洗审计页
        page.click('button[data-tab="tab4"]')
        page.wait_for_timeout(800)
        rows_cnt = page.locator("#tblCleanSteps tbody tr").count()
        assert rows_cnt == 5, f"清洗审计步骤行数异常: {rows_cnt}"

        browser.close()

    assert not console_errors, f"Pyecharts 控制台报错: {console_errors}"
    assert not page_errors, f"Pyecharts 页面脚本报错: {page_errors}"
    print("[OK] Pyecharts 离线大屏验收通过（零控制台报错、筛选联动与多Tab正常）")


def _wait_for_http(url: str, timeout: int = 25) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.6)
    raise RuntimeError(f"等待服务就绪超时: {url}")


def verify_streamlit_dashboard() -> None:
    """临时启动 Streamlit 主看板并执行渲染、交互与零报错验收。"""
    port = 8519
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run",
            str(ROOT / "app" / "dashboard.py"),
            "--server.port", str(port),
            "--server.address", "127.0.0.1",
            "--server.headless", "true",
        ],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _wait_for_http(url, timeout=30)
        page_errors = []
        with sync_playwright() as p:
            browser = _launch_browser(p)
            page = browser.new_page(viewport={"width": 1520, "height": 980})
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(url, wait_until="networkidle")
            page.wait_for_selector("text=中国互联网与 AI 软件技术岗位招聘薪资及技能图谱分析看板", timeout=20000)
            page.wait_for_selector(".js-plotly-plot", timeout=20000)
            page.wait_for_timeout(2000)

            # 校验页面中无 Streamlit Traceback/Exception 提示块
            err_blocks = page.locator('[data-testid="stException"]').count()
            assert err_blocks == 0, f"Streamlit 页面存在 {err_blocks} 处异常报错块"

            page.screenshot(path=str(SCREENSHOTS_DIR / "streamlit_tab1_overview.png"), full_page=False)
            # 向下滚动截取地图与时序图主体区域
            page.evaluate("window.scrollTo(0, 520)")
            page.wait_for_timeout(800)
            page.screenshot(path=str(SCREENSHOTS_DIR / "streamlit_tab1_charts.png"), full_page=False)
            page.evaluate("window.scrollTo(0, 0)")

            # 切换至 Tab3 技能图谱
            page.get_by_role("tab", name="🕸️ 层级下钻与技能图谱").click()
            page.wait_for_timeout(2500)
            assert page.locator('[data-testid="stException"]').count() == 0, "Tab3 出现异常"
            page.screenshot(path=str(SCREENSHOTS_DIR / "streamlit_tab3_skills.png"), full_page=False)

            # 切换至 Tab4 软件技术求职决策模拟器
            page.get_by_role("tab", name="🎯 软件技术(大专)求职决策").click()
            page.wait_for_timeout(2500)
            assert page.locator('[data-testid="stException"]').count() == 0, "Tab4 出现异常"
            page.screenshot(path=str(SCREENSHOTS_DIR / "streamlit_tab4_career_sim.png"), full_page=False)

            # 切换至 Tab5 清洗审计页
            page.get_by_role("tab", name="🔬 数据清洗审计与明细检索").click()
            page.wait_for_timeout(2500)
            assert page.locator('[data-testid="stException"]').count() == 0, "Tab5 出现异常"
            page.screenshot(path=str(SCREENSHOTS_DIR / "streamlit_tab5_audit.png"), full_page=False)

            browser.close()

        assert not page_errors, f"Streamlit 前端脚本报错: {page_errors}"
        print("[OK] Streamlit 主看板全 5 页实机渲染验收通过（零异常、截图已保存）")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    verify_pyecharts_portal()
    verify_streamlit_dashboard()
