"""中国互联网与 AI 软件技术岗位可视化分析系统 —— 高清 HiDPI 桌面总控启动器 (v2.0)

技术架构：
    - 零第三方 GUI 依赖（纯 Python 标准库 ThreadingHTTPServer + 原生 Edge/Chrome App 模式）；
    - 自动适配 Windows 10/11 100%~200% 高分屏缩放（Chromium DirectWrite 矢量渲染，彻底告别模糊）；
    - 自带暗夜曜石 / 投影晨光双主题一键切换、真实双看板缩略图预览、内置 300DPI 图集灯箱画廊、
      Git 语义化迭代时间线弹窗、Streamlit 实时存活探测与启停控制；
    - 运行缓存严格隔离在项目根目录 `.launcher_runtime`（D 盘），关闭窗口后后台服务自动退出不留残余进程。
"""

from __future__ import annotations

import argparse
import ctypes
import json
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "01_老师阅卷_作品成品与文档"
CHARTS_DIR = BUNDLE / "06_出版级高清图表集（300DPI）"
SHOTS_DIR = BUNDLE / "07_交互看板实机运行效果图"
PROFILE_DIR = ROOT / ".launcher_runtime"

STREAMLIT_PORT = 8501
STREAMLIT_URL = f"http://localhost:{STREAMLIT_PORT}"

DELIVERABLES: dict[str, Path] = {
    "pyecharts": BUNDLE / "01_完整多页面网站作品" / "index.html",
    "pyecharts_single": BUNDLE / "01_交互式离线大屏_双击即看.html",
    "word_report": BUNDLE / "02_课程实践综合报告（含数据清洗与设计洞察）.docx",
    "pptx": BUNDLE / "03_答辩汇报演示文稿.pptx",
    "excel": BUNDLE / "04_数据集总表（原始vs清洗vs技能溢价）.xlsx",
    "qa_script": BUNDLE / "05_现场演示与答辩逐字稿及15题QA.docx",
    "guide": BUNDLE / "00_老师阅卷快速导览.txt",
    "bundle_dir": BUNDLE,
    "charts_dir": CHARTS_DIR,
    "shots_dir": SHOTS_DIR,
}


def format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.0f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def is_streamlit_alive(timeout: float = 0.6) -> bool:
    try:
        with urlopen(STREAMLIT_URL, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def get_git_commits(limit: int = 20) -> list[dict[str, str]]:
    try:
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["git", "log", "--date=short", "--pretty=format:%h\t%ad\t%s", "-n", str(limit)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=creation_flags,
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
                rows.append({"sha": sha, "date": date, "type": ctype, "scope": scope, "title": title, "raw": msg})
        return rows
    except Exception:
        return []


def list_gallery(folder: Path, prefix: str) -> list[dict[str, str]]:
    if not folder.exists():
        return []
    items = []
    for p in sorted(folder.glob("*.png")):
        clean_title = p.stem.replace("_", " · ", 1)
        items.append(
            {
                "name": p.name,
                "title": clean_title,
                "size": format_size(p.stat().st_size),
                "url": f"/media/{prefix}/{urllib.parse.quote(p.name)}",
            }
        )
    return items


class LauncherController:
    """线程安全的本地操作控制器（负责拉起/停止看板、打开文件与状态查询）。"""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.st_proc: subprocess.Popen | None = None
        self.st_starting: bool = False
        self.last_ping: float = time.time()
        self.bye_received: bool = False

    def touch(self) -> None:
        self.last_ping = time.time()

    def get_metadata(self) -> dict:
        files_meta = {}
        for key, path in DELIVERABLES.items():
            if path.is_file():
                files_meta[key] = {"exists": True, "size": format_size(path.stat().st_size), "name": path.name}
            elif path.is_dir():
                cnt = sum(1 for _ in path.glob("*.png")) if "dir" in key and key != "bundle_dir" else sum(1 for _ in path.iterdir())
                files_meta[key] = {"exists": True, "size": f"{cnt} 项", "name": path.name}
            else:
                files_meta[key] = {"exists": False, "size": "缺失", "name": path.name}

        commits = get_git_commits(20)
        return {
            "streamlit_alive": is_streamlit_alive(0.4),
            "streamlit_starting": self.st_starting,
            "streamlit_url": STREAMLIT_URL,
            "files": files_meta,
            "commit_count": len(commits),
            "commits": commits,
            "charts": list_gallery(CHARTS_DIR, "charts"),
            "shots": list_gallery(SHOTS_DIR, "shots"),
        }

    def open_target(self, key: str) -> dict:
        target = DELIVERABLES.get(key)
        if not target or not target.exists():
            return {"ok": False, "message": f"未找到目标路径：{target}"}
        try:
            os.startfile(str(target))
            return {"ok": True, "message": f"已打开：{target.name}"}
        except Exception as exc:
            return {"ok": False, "message": f"无法打开：{exc}"}

    def start_streamlit(self) -> dict:
        if is_streamlit_alive(0.5):
            webbrowser.open(STREAMLIT_URL)
            return {"ok": True, "state": "running", "message": f"Streamlit 主看板已在运行，已为您打开 {STREAMLIT_URL}"}

        with self.lock:
            if self.st_starting:
                return {"ok": True, "state": "starting", "message": "正在启动 Streamlit 主看板，请稍候片刻..."}
            self.st_starting = True

        def _boot():
            try:
                creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "streamlit",
                        "run",
                        str(ROOT / "app" / "dashboard.py"),
                        "--server.port",
                        str(STREAMLIT_PORT),
                        "--server.headless",
                        "true",
                    ],
                    cwd=str(ROOT),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creation_flags,
                )
                with self.lock:
                    self.st_proc = proc

                for _ in range(40):
                    if is_streamlit_alive(0.6):
                        webbrowser.open(STREAMLIT_URL)
                        break
                    if proc.poll() is not None:
                        break
                    time.sleep(0.45)
            finally:
                with self.lock:
                    self.st_starting = False

        threading.Thread(target=_boot, daemon=True).start()
        return {"ok": True, "state": "starting", "message": "正在启动 Streamlit 主看板（约 3 秒后自动弹出浏览器）..."}

    def stop_streamlit(self) -> dict:
        stopped = False
        with self.lock:
            if self.st_proc and self.st_proc.poll() is None:
                try:
                    self.st_proc.terminate()
                    self.st_proc.wait(timeout=3)
                except Exception:
                    try:
                        self.st_proc.kill()
                    except Exception:
                        pass
                self.st_proc = None
                stopped = True

        # 兜底清理外部或旧实例占用的 8501 端口
        if is_streamlit_alive(0.4):
            try:
                creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                out = subprocess.check_output(
                    ["netstat", "-ano", "-p", "TCP"],
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=creation_flags,
                )
                pids = set()
                for line in out.splitlines():
                    if f":{STREAMLIT_PORT}" in line and "LISTENING" in line:
                        tokens = line.split()
                        if tokens and tokens[-1].isdigit():
                            pids.add(tokens[-1])
                for pid in pids:
                    subprocess.run(
                        ["taskkill", "/PID", pid, "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=creation_flags,
                    )
                    stopped = True
            except Exception:
                pass

        if stopped:
            return {"ok": True, "message": "已停止 Streamlit 交互看板服务（端口 8501 已释放）"}
        return {"ok": True, "message": "当前没有运行中的 Streamlit 后台服务"}

    def run_pipeline(self) -> dict:
        bat = ROOT / "run_all_pipeline.bat"
        if not bat.exists():
            return {"ok": False, "message": "未找到 run_all_pipeline.bat"}
        try:
            subprocess.Popen(["cmd", "/c", "start", "", str(bat)], cwd=str(ROOT))
            return {"ok": True, "message": "已在新终端窗口启动全链路一键重跑管道"}
        except Exception as exc:
            return {"ok": False, "message": f"启动管道失败：{exc}"}


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="theme-color" content="#070B14" id="metaThemeColor" />
  <title>数据可视化期末作品 · 演示总控台 (CC010067)</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0%25' stop-color='%233B82F6'/%3E%3Cstop offset='100%25' stop-color='%2314B8A6'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='64' height='64' rx='16' fill='%230B1221'/%3E%3Crect x='13' y='34' width='9' height='18' rx='3' fill='%233B82F6'/%3E%3Crect x='27.5' y='22' width='9' height='30' rx='3' fill='url(%23g)'/%3E%3Crect x='42' y='12' width='9' height='40' rx='3' fill='%2314B8A6'/%3E%3C/svg%3E" />
  <style>
    :root {
      --bg-canvas: #070B14;
      --bg-surface: rgba(15, 23, 42, 0.76);
      --bg-surface-hover: rgba(22, 33, 58, 0.92);
      --bg-elevated: rgba(15, 23, 42, 0.94);
      --border-subtle: rgba(148, 163, 184, 0.14);
      --border-strong: rgba(148, 163, 184, 0.26);
      --text-primary: #F8FAFC;
      --text-secondary: #94A3B8;
      --text-muted: #64748B;
      --accent-blue: #3B82F6;
      --accent-teal: #14B8A6;
      --accent-violet: #8B5CF6;
      --accent-amber: #F59E0B;
      --accent-emerald: #10B981;
      --accent-rose: #F43F5E;
      --shadow-card: 0 12px 32px -12px rgba(2, 6, 23, 0.72), inset 0 1px 0 rgba(255, 255, 255, 0.06);
      --shadow-hover: 0 20px 44px -14px rgba(2, 6, 23, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.14);
      --dot-color: rgba(148, 163, 184, 0.09);
      --glow-1: rgba(37, 99, 235, 0.18);
      --glow-2: rgba(20, 184, 166, 0.15);
      --pill-bg: rgba(30, 41, 59, 0.75);
      --dock-bg: rgba(11, 18, 33, 0.86);
    }

    html[data-theme="light"] {
      --bg-canvas: #F1F5F9;
      --bg-surface: rgba(255, 255, 255, 0.92);
      --bg-surface-hover: #FFFFFF;
      --bg-elevated: #FFFFFF;
      --border-subtle: rgba(15, 23, 42, 0.09);
      --border-strong: rgba(15, 23, 42, 0.18);
      --text-primary: #0F172A;
      --text-secondary: #475569;
      --text-muted: #64748B;
      --accent-blue: #2563EB;
      --accent-teal: #0D9488;
      --accent-violet: #7C3AED;
      --accent-amber: #D97706;
      --accent-emerald: #059669;
      --accent-rose: #E11D48;
      --shadow-card: 0 8px 24px -10px rgba(15, 23, 42, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.9);
      --shadow-hover: 0 16px 34px -10px rgba(15, 23, 42, 0.18), inset 0 1px 0 rgba(255, 255, 255, 1);
      --dot-color: rgba(15, 23, 42, 0.055);
      --glow-1: rgba(37, 99, 235, 0.09);
      --glow-2: rgba(13, 148, 136, 0.08);
      --pill-bg: rgba(226, 232, 240, 0.75);
      --dock-bg: rgba(255, 255, 255, 0.9);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    html, body {
      height: 100%;
      background-color: var(--bg-canvas);
      color: var(--text-primary);
      font-family: "Segoe UI Variable Display", "Segoe UI", "Microsoft YaHei UI", "PingFang SC", sans-serif;
      -webkit-font-smoothing: antialiased;
      text-rendering: optimizeLegibility;
      user-select: none;
      overflow-x: hidden;
    }

    body {
      background-image:
        radial-gradient(640px circle at 12% -6%, var(--glow-1), transparent 65%),
        radial-gradient(560px circle at 92% -4%, var(--glow-2), transparent 62%),
        radial-gradient(var(--dot-color) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 24px 24px;
      display: flex;
      flex-direction: column;
      min-height: 100vh;
    }

    .app-shell {
      max-width: 1140px;
      width: 100%;
      margin: 0 auto;
      padding: 20px 26px 16px;
      display: flex;
      flex-direction: column;
      gap: 15px;
      flex: 1;
    }

    /* 顶部控制栏 */
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border-subtle);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
    }

    .brand-mark {
      width: 44px;
      height: 44px;
      border-radius: 13px;
      background: linear-gradient(135deg, rgba(59, 130, 246, 0.22), rgba(20, 184, 166, 0.22));
      border: 1px solid rgba(59, 130, 246, 0.38);
      display: grid;
      place-items: center;
      flex-shrink: 0;
      box-shadow: 0 0 24px rgba(59, 130, 246, 0.2);
    }

    .brand-text h1 {
      font-size: 19px;
      font-weight: 700;
      letter-spacing: -0.015em;
      line-height: 1.25;
      color: var(--text-primary);
    }

    .brand-text p {
      margin-top: 3px;
      font-size: 12px;
      color: var(--text-secondary);
      letter-spacing: 0.01em;
    }

    .topbar-controls {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
    }

    .status-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      height: 34px;
      padding: 0 13px;
      border-radius: 999px;
      background: var(--pill-bg);
      border: 1px solid var(--border-subtle);
      font-size: 12px;
      font-weight: 600;
      color: var(--text-secondary);
      cursor: pointer;
      transition: all 0.2s ease;
    }
    .status-pill:hover { border-color: var(--border-strong); color: var(--text-primary); }

    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #64748B;
      transition: all 0.25s ease;
    }
    .status-pill.live {
      color: #10B981;
      border-color: rgba(16, 185, 129, 0.38);
      background: rgba(16, 185, 129, 0.12);
    }
    .status-pill.live .status-dot {
      background: #10B981;
      box-shadow: 0 0 0 4px rgba(16, 185, 129, 0.22);
      animation: pulse 1.8s infinite;
    }
    .status-pill.starting {
      color: #F59E0B;
      border-color: rgba(245, 158, 11, 0.38);
      background: rgba(245, 158, 11, 0.12);
    }
    .status-pill.starting .status-dot {
      background: #F59E0B;
      animation: pulse 0.9s infinite;
    }

    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.45; transform: scale(1.18); }
    }

    .icon-btn {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      background: var(--pill-bg);
      border: 1px solid var(--border-subtle);
      color: var(--text-secondary);
      display: grid;
      place-items: center;
      cursor: pointer;
      transition: all 0.2s ease;
    }
    .icon-btn:hover {
      color: var(--text-primary);
      border-color: var(--border-strong);
      transform: translateY(-1px);
    }

    /* 4 指标玻璃条 */
    .kpi-strip {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
    }

    .kpi-card {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: 13px;
      padding: 11px 15px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(14px);
    }

    .kpi-label {
      font-size: 11.5px;
      color: var(--text-secondary);
      font-weight: 500;
    }

    .kpi-value {
      font-size: 20px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.02em;
      margin-top: 2px;
      line-height: 1.15;
    }

    .kpi-sub {
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 2px;
    }

    .kpi-badge {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }

    /* 分区标题 */
    .sec-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 9px;
    }

    .sec-title {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 12.5px;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--text-secondary);
    }

    .sec-title .bar {
      width: 3px;
      height: 13px;
      border-radius: 2px;
      background: linear-gradient(180deg, var(--accent-blue), var(--accent-teal));
    }

    .sec-hint {
      font-size: 11.5px;
      color: var(--text-muted);
    }

    /* 主交互大屏双卡（带实机缩略图） */
    .hero-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 14px;
    }

    .hero-card {
      position: relative;
      display: grid;
      grid-template-columns: 196px 1fr;
      gap: 16px;
      padding: 15px;
      border-radius: 16px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(16px);
      overflow: hidden;
      cursor: pointer;
      transition: transform 0.22s cubic-bezier(.22,1,.36,1), border-color 0.22s ease, box-shadow 0.22s ease, background 0.22s ease;
    }

    .hero-card::before {
      content: "";
      position: absolute;
      inset: 0;
      opacity: 0;
      transition: opacity 0.25s ease;
      pointer-events: none;
    }
    .hero-card.blue::before {
      background: radial-gradient(420px circle at 15% 15%, rgba(59, 130, 246, 0.16), transparent 65%);
    }
    .hero-card.teal::before {
      background: radial-gradient(420px circle at 15% 15%, rgba(20, 184, 166, 0.16), transparent 65%);
    }

    .hero-card:hover {
      transform: translateY(-2px);
      background: var(--bg-surface-hover);
      box-shadow: var(--shadow-hover);
    }
    .hero-card.blue:hover { border-color: rgba(59, 130, 246, 0.55); }
    .hero-card.teal:hover { border-color: rgba(20, 184, 166, 0.55); }
    .hero-card:hover::before { opacity: 1; }

    .hero-thumb {
      position: relative;
      border-radius: 11px;
      overflow: hidden;
      border: 1px solid var(--border-subtle);
      background: #0B1221;
      aspect-ratio: 16 / 10;
      align-self: center;
    }

    .hero-thumb img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      object-position: top left;
      display: block;
      transition: transform 0.35s ease;
    }
    .hero-card:hover .hero-thumb img { transform: scale(1.045); }

    .thumb-tag {
      position: absolute;
      left: 8px;
      bottom: 8px;
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 0.04em;
      color: #F8FAFC;
      background: rgba(7, 11, 20, 0.78);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14);
    }

    .hero-body {
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      min-width: 0;
      position: relative;
      z-index: 1;
    }

    .hero-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .tag-chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
    }
    .tag-chip.blue { background: rgba(59, 130, 246, 0.16); color: #60A5FA; border: 1px solid rgba(59, 130, 246, 0.28); }
    .tag-chip.teal { background: rgba(20, 184, 166, 0.16); color: #2DD4BF; border: 1px solid rgba(20, 184, 166, 0.28); }
    html[data-theme="light"] .tag-chip.blue { color: #1D4ED8; }
    html[data-theme="light"] .tag-chip.teal { color: #0F766E; }

    .hero-title {
      font-size: 16px;
      font-weight: 700;
      margin-top: 7px;
      letter-spacing: -0.01em;
      color: var(--text-primary);
    }

    .hero-desc {
      margin-top: 5px;
      font-size: 12px;
      line-height: 1.55;
      color: var(--text-secondary);
    }

    .hero-actions {
      margin-top: 10px;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .cta-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 32px;
      padding: 0 14px;
      border-radius: 9px;
      border: none;
      font-size: 12.5px;
      font-weight: 600;
      color: #FFFFFF;
      cursor: pointer;
      transition: all 0.18s ease;
    }
    .cta-btn.blue {
      background: linear-gradient(135deg, #2563EB, #3B82F6);
      box-shadow: 0 6px 18px -6px rgba(59, 130, 246, 0.65);
    }
    .cta-btn.teal {
      background: linear-gradient(135deg, #0F766E, #14B8A6);
      box-shadow: 0 6px 18px -6px rgba(20, 184, 166, 0.65);
    }
    .cta-btn:hover { filter: brightness(1.09); transform: translateY(-1px); }

    .cta-ghost {
      height: 32px;
      padding: 0 11px;
      border-radius: 9px;
      border: 1px solid rgba(244, 63, 94, 0.35);
      background: rgba(244, 63, 94, 0.12);
      color: #FB7185;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      display: none;
      align-items: center;
      gap: 5px;
      transition: all 0.18s ease;
    }
    .cta-ghost.visible { display: inline-flex; }
    .cta-ghost:hover { background: rgba(244, 63, 94, 0.22); }
    html[data-theme="light"] .cta-ghost { color: #BE123C; }

    /* 4 张老师阅卷成品玻璃卡 */
    .doc-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;
    }

    .doc-card {
      position: relative;
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 13px 16px;
      border-radius: 14px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(14px);
      cursor: pointer;
      transition: transform 0.2s cubic-bezier(.22,1,.36,1), border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
    }

    .doc-card:hover {
      transform: translateY(-2px);
      background: var(--bg-surface-hover);
      box-shadow: var(--shadow-hover);
      border-color: var(--card-accent);
    }

    .doc-icon {
      width: 42px;
      height: 42px;
      border-radius: 11px;
      display: grid;
      place-items: center;
      flex-shrink: 0;
      background: var(--card-tint);
      color: var(--card-accent);
      border: 1px solid var(--card-ring);
    }

    .doc-info {
      flex: 1;
      min-width: 0;
    }

    .doc-head {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .doc-title {
      font-size: 14.5px;
      font-weight: 700;
      color: var(--text-primary);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .ext-badge {
      padding: 1.5px 7px;
      border-radius: 5px;
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 0.04em;
      background: var(--card-tint);
      color: var(--card-accent);
      border: 1px solid var(--card-ring);
      flex-shrink: 0;
    }

    .size-badge {
      font-size: 11px;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
      margin-left: auto;
      flex-shrink: 0;
    }

    .doc-desc {
      margin-top: 4px;
      font-size: 12px;
      color: var(--text-secondary);
      line-height: 1.45;
    }

    .doc-arrow {
      color: var(--text-muted);
      flex-shrink: 0;
      transition: transform 0.2s ease, color 0.2s ease;
    }
    .doc-card:hover .doc-arrow {
      color: var(--card-accent);
      transform: translate(2px, -2px);
    }

    /* 底部 Dock 快捷操作坞 */
    .dock {
      margin-top: auto;
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 10px;
      padding: 10px;
      border-radius: 15px;
      background: var(--dock-bg);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-card);
      backdrop-filter: blur(18px);
    }

    .dock-btn {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      height: 40px;
      padding: 0 10px;
      border-radius: 10px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.18s ease;
      white-space: nowrap;
    }

    .dock-btn:hover {
      background: rgba(148, 163, 184, 0.12);
      border-color: var(--border-subtle);
      color: var(--text-primary);
      transform: translateY(-1px);
    }
    .dock-btn.primary-dock {
      background: rgba(59, 130, 246, 0.14);
      border-color: rgba(59, 130, 246, 0.28);
      color: #60A5FA;
    }
    html[data-theme="light"] .dock-btn.primary-dock { color: #1D4ED8; }
    .dock-btn.primary-dock:hover { background: rgba(59, 130, 246, 0.22); }

    .footer-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11.5px;
      color: var(--text-muted);
      padding: 2px 4px 0;
    }

    /* 模态弹窗（图集灯箱 & Git 时间线） */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(2, 6, 23, 0.72);
      backdrop-filter: blur(10px);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 90;
      padding: 24px;
    }
    .modal-backdrop.open { display: flex; }

    .modal-panel {
      width: min(980px, 95vw);
      max-height: 86vh;
      background: var(--bg-elevated);
      border: 1px solid var(--border-strong);
      border-radius: 18px;
      box-shadow: 0 32px 72px rgba(0, 0, 0, 0.55);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }

    .modal-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 15px 20px;
      border-bottom: 1px solid var(--border-subtle);
    }

    .modal-head h2 {
      font-size: 15.5px;
      font-weight: 700;
      color: var(--text-primary);
    }

    .modal-head-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .modal-mini-btn {
      height: 30px;
      padding: 0 12px;
      border-radius: 8px;
      border: 1px solid var(--border-subtle);
      background: var(--pill-bg);
      color: var(--text-primary);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .modal-mini-btn:hover { border-color: var(--accent-blue); }

    .modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      flex: 1;
    }

    /* 灯箱画廊 */
    .lightbox-stage {
      background: #0B1221;
      border: 1px solid var(--border-subtle);
      border-radius: 13px;
      padding: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 370px;
      max-height: 460px;
      position: relative;
    }
    .lightbox-stage img {
      max-width: 100%;
      max-height: 435px;
      border-radius: 8px;
      object-fit: contain;
    }

    .lightbox-caption {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin: 12px 2px 10px;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-primary);
    }

    .thumb-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
      gap: 10px;
    }

    .thumb-item {
      border-radius: 9px;
      overflow: hidden;
      border: 2px solid transparent;
      background: #0B1221;
      cursor: pointer;
      transition: all 0.16s ease;
      aspect-ratio: 16 / 10;
    }
    .thumb-item.active { border-color: var(--accent-blue); box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.28); }
    .thumb-item img { width: 100%; height: 100%; object-fit: cover; display: block; }

    /* Git 时间线 */
    .timeline {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .commit-row {
      display: grid;
      grid-template-columns: 74px 88px 132px 1fr;
      align-items: center;
      gap: 12px;
      padding: 11px 15px;
      border-radius: 11px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      font-size: 12.5px;
    }
    .commit-sha {
      font-family: "Cascadia Code", "Consolas", monospace;
      font-weight: 700;
      color: var(--accent-blue);
    }
    .commit-date {
      font-variant-numeric: tabular-nums;
      color: var(--text-muted);
      font-size: 12px;
    }
    .commit-tag {
      justify-self: start;
      padding: 2px 9px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 700;
      font-family: "Cascadia Code", "Consolas", monospace;
      white-space: nowrap;
    }
    .commit-tag.feat { background: rgba(59,130,246,0.16); color: #60A5FA; }
    .commit-tag.docs { background: rgba(139,92,246,0.16); color: #A78BFA; }
    .commit-tag.test { background: rgba(16,185,129,0.16); color: #34D399; }
    .commit-tag.chore { background: rgba(245,158,11,0.16); color: #FBBF24; }
    html[data-theme="light"] .commit-tag.feat { color: #1D4ED8; }
    html[data-theme="light"] .commit-tag.docs { color: #6D28D9; }
    html[data-theme="light"] .commit-tag.test { color: #047857; }
    html[data-theme="light"] .commit-tag.chore { color: #B45309; }

    .commit-msg { color: var(--text-primary); font-weight: 500; }

    /* Toast */
    .toast {
      position: fixed;
      right: 26px;
      top: 68px;
      padding: 10px 16px;
      border-radius: 11px;
      background: rgba(15, 23, 42, 0.94);
      border: 1px solid rgba(59, 130, 246, 0.45);
      color: #F8FAFC;
      font-size: 12.5px;
      font-weight: 600;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.42);
      backdrop-filter: blur(12px);
      display: flex;
      align-items: center;
      gap: 9px;
      opacity: 0;
      transform: translateY(-8px);
      pointer-events: none;
      transition: all 0.24s cubic-bezier(.22,1,.36,1);
      z-index: 120;
    }
    .toast.show { opacity: 1; transform: translateY(0); }
    .toast.err { border-color: rgba(244, 63, 94, 0.6); }

    @media (max-width: 960px) {
      .hero-grid, .doc-grid { grid-template-columns: 1fr; }
      .kpi-strip { grid-template-columns: repeat(2, 1fr); }
      .dock { grid-template-columns: repeat(3, 1fr); }
    }
  </style>
</head>
<body>
  <div class="app-shell">
    <!-- 顶部品牌栏 -->
    <header class="topbar">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <rect x="3" y="12" width="4.5" height="9" rx="1.5" fill="#3B82F6"/>
            <rect x="9.75" y="7" width="4.5" height="14" rx="1.5" fill="#38BDF8"/>
            <rect x="16.5" y="3" width="4.5" height="18" rx="1.5" fill="#14B8A6"/>
          </svg>
        </div>
        <div class="brand-text">
          <h1>中国互联网与 AI 软件技术岗位可视化分析系统</h1>
          <p>天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末实践作品总控台</p>
        </div>
      </div>

      <div class="topbar-controls">
        <button class="status-pill" id="statusPill" onclick="handleStatusPill()" title="点击启动或访问 Streamlit 主看板">
          <span class="status-dot"></span>
          <span id="statusPillText">主看板待启动</span>
        </button>
        <button class="icon-btn" id="themeToggle" onclick="toggleTheme()" title="切换暗夜曜石 / 投影晨光主题">
          <svg id="themeIcon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>
          </svg>
        </button>
      </div>
    </header>

    <!-- 核心指标条 -->
    <section class="kpi-strip">
      <div class="kpi-card">
        <div>
          <div class="kpi-label">有效清洗样本量</div>
          <div class="kpi-value" style="color: var(--accent-blue)">5,927 条</div>
          <div class="kpi-sub">原始 6,398 条 · 保留率 92.6%</div>
        </div>
        <div class="kpi-badge" style="background: rgba(59,130,246,0.14); color: var(--accent-blue)">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/></svg>
        </div>
      </div>

      <div class="kpi-card">
        <div>
          <div class="kpi-label">可视化图表矩阵</div>
          <div class="kpi-value" style="color: var(--accent-teal)">7 大类全覆盖</div>
          <div class="kpi-sub">地理 / 时序 / 分布 / 关联 / 词云</div>
        </div>
        <div class="kpi-badge" style="background: rgba(20,184,166,0.14); color: var(--accent-teal)">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>
        </div>
      </div>

      <div class="kpi-card">
        <div>
          <div class="kpi-label">全国中位月薪 / 成都</div>
          <div class="kpi-value" style="color: var(--accent-violet)">17.0K / 14.5K</div>
          <div class="kpi-sub">成都净留存 10.3K 反超广州</div>
        </div>
        <div class="kpi-badge" style="background: rgba(139,92,246,0.14); color: var(--accent-violet)">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
        </div>
      </div>

      <div class="kpi-card">
        <div>
          <div class="kpi-label">Git 工程规范迭代</div>
          <div class="kpi-value" style="color: var(--accent-amber)" id="kpiCommits">8 次提交</div>
          <div class="kpi-sub">Playwright 端到端实测 0 报错</div>
        </div>
        <div class="kpi-badge" style="background: rgba(245,158,11,0.14); color: var(--accent-amber)">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><line x1="3" y1="12" x2="9" y2="12"/><line x1="15" y1="12" x2="21" y2="12"/></svg>
        </div>
      </div>
    </section>

    <!-- 分区一：交互式看板（带实机缩略图） -->
    <section>
      <div class="sec-head">
        <div class="sec-title"><span class="bar"></span>一、交互式可视化看板启动区</div>
        <div class="sec-hint">现场答辩双保险：强交互主看板 + 零依赖断网秒开大屏</div>
      </div>

      <div class="hero-grid">
        <div class="hero-card blue" onclick="launchStreamlit()">
          <div class="hero-thumb">
            <img src="/media/shots/01_Streamlit%E4%B8%BB%E7%9C%8B%E6%9D%BF_%E5%85%A8%E5%B1%80%E8%81%94%E5%8A%A8%E7%AD%9B%E9%80%89%E4%B8%8E%E5%8A%A8%E6%80%81%E6%B4%9E%E5%AF%9F.png" alt="Streamlit 主看板实机效果" />
            <span class="thumb-tag">LIVE BI · 5 页联动</span>
          </div>
          <div class="hero-body">
            <div>
              <div class="hero-top">
                <span class="tag-chip blue">答辩首选 · 主作品</span>
              </div>
              <div class="hero-title">Streamlit 交互式 BI 主看板</div>
              <div class="hero-desc">左侧 7 维全局联动筛选、多级点击下钻，内置软件技术(大专)个人技能栈薪资预估模拟器与全量明细导出。</div>
            </div>
            <div class="hero-actions">
              <button class="cta-btn blue" id="btnStreamlit" onclick="event.stopPropagation(); launchStreamlit()">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>
                <span id="btnStreamlitText">启动并打开主看板</span>
              </button>
              <button class="cta-ghost" id="btnStopInline" onclick="event.stopPropagation(); stopStreamlit()">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><rect x="5" y="5" width="14" height="14" rx="2"/></svg>
                停止服务
              </button>
            </div>
          </div>
        </div>

        <div class="hero-card teal" onclick="openDeliverable('pyecharts')">
          <div class="hero-thumb">
            <img src="/media/shots/06_Pyecharts%E7%A6%BB%E7%BA%BF%E5%A4%A7%E5%B1%8F_%E4%B8%AD%E5%9B%BD%E7%9C%81%E4%BB%BD%E5%9C%B0%E5%9B%BE%E4%B8%8E%E6%9C%88%E5%BA%A6%E8%B6%8B%E5%8A%BF.png" alt="6 页多页面交互式网站实机效果" />
            <span class="thumb-tag">6 页旗舰网站 · 离线秒开</span>
          </div>
          <div class="hero-body">
            <div>
              <div class="hero-top">
                <span class="tag-chip teal">6 独立页面 · 含 5 张原创图</span>
              </div>
              <div class="hero-title">多页面交互式 Web 门户网站</div>
              <div class="hero-desc">首页 / 9图BI大屏 / 18城雷达PK / 大专模拟器 / 300DPI展厅 / 清洗审计 6 页畅通直达。</div>
            </div>
            <div class="hero-actions">
              <button class="cta-btn teal" onclick="event.stopPropagation(); openDeliverable('pyecharts')">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
                <span>打开 6 页交互式网站</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 分区二：老师阅卷成品直达 -->
    <section>
      <div class="sec-head">
        <div class="sec-title"><span class="bar"></span>二、老师阅卷核心成品与答辩材料直达区</div>
        <div class="sec-hint">全部已统一归档至「01_老师阅卷_作品成品与文档」目录</div>
      </div>

      <div class="doc-grid">
        <div class="doc-card" style="--card-accent: var(--accent-violet); --card-tint: rgba(139,92,246,0.14); --card-ring: rgba(139,92,246,0.3);" onclick="openDeliverable('word_report')">
          <div class="doc-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          </div>
          <div class="doc-info">
            <div class="doc-head">
              <span class="doc-title">Word 正式课程实践综合报告</span>
              <span class="ext-badge">DOCX</span>
              <span class="size-badge" id="sz_word_report">--</span>
            </div>
            <div class="doc-desc">含封面、字段字典、5 步清洗审计、7 类图表选型、5 大洞察，已内嵌 10 张高清图表与实机截图</div>
          </div>
          <svg class="doc-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
        </div>

        <div class="doc-card" style="--card-accent: var(--accent-amber); --card-tint: rgba(245,158,11,0.14); --card-ring: rgba(245,158,11,0.3);" onclick="openDeliverable('pptx')">
          <div class="doc-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
          </div>
          <div class="doc-info">
            <div class="doc-head">
              <span class="doc-title">12 页高清答辩汇报演示文稿</span>
              <span class="ext-badge">PPTX</span>
              <span class="size-badge" id="sz_pptx">--</span>
            </div>
            <div class="doc-desc">16:9 宽屏出版级视觉同源排版，直接上台放映（封面改姓名学号即可使用）</div>
          </div>
          <svg class="doc-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
        </div>

        <div class="doc-card" style="--card-accent: var(--accent-emerald); --card-tint: rgba(16,185,129,0.14); --card-ring: rgba(16,185,129,0.3);" onclick="openDeliverable('excel')">
          <div class="doc-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/><line x1="9" y1="3" x2="9" y2="21"/></svg>
          </div>
          <div class="doc-info">
            <div class="doc-head">
              <span class="doc-title">4-Sheet 精排 Excel 数据集总表</span>
              <span class="ext-badge">XLSX</span>
              <span class="size-badge" id="sz_excel">--</span>
            </div>
            <div class="doc-desc">清洗审计总览 / 82 技能溢价与专科 ROI / 5,927 条清洗全量 / 原始脏数据对照（带首行筛选）</div>
          </div>
          <svg class="doc-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
        </div>

        <div class="doc-card" style="--card-accent: var(--accent-rose); --card-tint: rgba(244,63,94,0.14); --card-ring: rgba(244,63,94,0.3);" onclick="openDeliverable('qa_script')">
          <div class="doc-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
          </div>
          <div class="doc-info">
            <div class="doc-head">
              <span class="doc-title">5 分钟答辩逐字稿与 15 题深度 Q&A</span>
              <span class="ext-badge">DOCX</span>
              <span class="size-badge" id="sz_qa_script">--</span>
            </div>
            <div class="doc-desc">精确到每分钟的演示点击动线 + 15 道教师高频追问高分应答（清洗 / IQR / 中位数 / 选型）</div>
          </div>
          <svg class="doc-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
        </div>
      </div>
    </section>

    <!-- 底部控制台 Dock -->
    <nav class="dock" aria-label="快捷工具坞">
      <button class="dock-btn primary-dock" onclick="openDeliverable('bundle_dir')">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>
        打开老师阅卷文件夹
      </button>
      <button class="dock-btn" onclick="openGallery('charts')">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
        300DPI 图集预览 (6)
      </button>
      <button class="dock-btn" onclick="openGallery('shots')">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M8 20h8"/><path d="M12 16v4"/></svg>
        实机效果图预览 (7)
      </button>
      <button class="dock-btn" onclick="openGitModal()">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/></svg>
        Git 迭代时间线
      </button>
      <button class="dock-btn" onclick="runPipeline()">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
        全链路一键重跑
      </button>
    </nav>

    <footer class="footer-bar">
      <span id="footerStatus">就绪 · HiDPI 矢量渲染引擎已启用，点击任意卡片即刻演示</span>
      <span>保存路径：D:\方瑞老师期末作业\01_老师阅卷_作品成品与文档</span>
    </footer>
  </div>

  <!-- 高清图集灯箱弹窗 -->
  <div class="modal-backdrop" id="galleryModal" onclick="if(event.target===this) closeModal('galleryModal')">
    <div class="modal-panel">
      <div class="modal-head">
        <h2 id="galleryTitle">高清图集预览</h2>
        <div class="modal-head-actions">
          <button class="modal-mini-btn" id="galleryOpenFolder">在资源管理器中打开文件夹</button>
          <button class="modal-mini-btn" onclick="closeModal('galleryModal')">关闭 (Esc)</button>
        </div>
      </div>
      <div class="modal-body">
        <div class="lightbox-stage">
          <img id="lightboxImg" src="" alt="预览大图" />
        </div>
        <div class="lightbox-caption">
          <span id="lightboxName">--</span>
          <span id="lightboxMeta" style="color: var(--text-muted); font-size: 12px;">--</span>
        </div>
        <div class="thumb-strip" id="thumbStrip"></div>
      </div>
    </div>
  </div>

  <!-- Git 迭代记录时间线弹窗 -->
  <div class="modal-backdrop" id="gitModal" onclick="if(event.target===this) closeModal('gitModal')">
    <div class="modal-panel" style="width: min(840px, 94vw)">
      <div class="modal-head">
        <h2>Git 多阶段语义化版本迭代时间线（进阶加分项查验）</h2>
        <div class="modal-head-actions">
          <button class="modal-mini-btn" onclick="closeModal('gitModal')">关闭 (Esc)</button>
        </div>
      </div>
      <div class="modal-body">
        <div class="timeline" id="gitTimeline"></div>
      </div>
    </div>
  </div>

  <!-- 悬浮状态 Toast -->
  <div class="toast" id="toast">
    <span id="toastText">就绪</span>
  </div>

  <script>
    let STATE = { commits: [], charts: [], shots: [], streamlit_alive: false, streamlit_starting: false };
    let toastTimer = null;

    function showToast(msg, isErr = false) {
      const t = document.getElementById('toast');
      document.getElementById('toastText').textContent = msg;
      document.getElementById('footerStatus').textContent = msg;
      t.classList.toggle('err', isErr);
      t.classList.add('show');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => t.classList.remove('show'), 3200);
    }

    async function api(url, method = 'GET', body = null) {
      const opts = { method, headers: {} };
      if (body) {
        opts.headers['Content-Type'] = 'application/json';
        opts.body = JSON.stringify(body);
      }
      const res = await fetch(url, opts);
      return await res.json();
    }

    function applyStatusUI() {
      const pill = document.getElementById('statusPill');
      const pillTxt = document.getElementById('statusPillText');
      const btnTxt = document.getElementById('btnStreamlitText');
      const stopBtn = document.getElementById('btnStopInline');

      pill.classList.remove('live', 'starting');
      if (STATE.streamlit_alive) {
        pill.classList.add('live');
        pillTxt.textContent = '主看板运行中 :8501';
        btnTxt.textContent = '访问运行中主看板';
        stopBtn.classList.add('visible');
      } else if (STATE.streamlit_starting) {
        pill.classList.add('starting');
        pillTxt.textContent = '主看板启动中...';
        btnTxt.textContent = '正在启动中...';
        stopBtn.classList.remove('visible');
      } else {
        pillTxt.textContent = '主看板待启动';
        btnTxt.textContent = '启动并打开主看板';
        stopBtn.classList.remove('visible');
      }
    }

    async function refreshMetadata() {
      try {
        const data = await api('/api/metadata');
        STATE = data;
        document.getElementById('kpiCommits').textContent = `${data.commit_count} 次提交`;
        for (const key of ['word_report', 'pptx', 'excel', 'qa_script']) {
          const el = document.getElementById(`sz_${key}`);
          if (el && data.files[key]) el.textContent = data.files[key].size;
        }
        applyStatusUI();
      } catch (e) {}
    }

    async function pollHeartbeat() {
      try {
        const res = await api('/api/ping');
        STATE.streamlit_alive = res.streamlit_alive;
        STATE.streamlit_starting = res.streamlit_starting;
        applyStatusUI();
      } catch (e) {}
    }

    async function openDeliverable(key) {
      const res = await api('/api/open', 'POST', { key });
      showToast(res.message, !res.ok);
    }

    async function launchStreamlit() {
      STATE.streamlit_starting = !STATE.streamlit_alive;
      applyStatusUI();
      const res = await api('/api/streamlit/start', 'POST');
      showToast(res.message, !res.ok);
      setTimeout(pollHeartbeat, 1200);
    }

    async function stopStreamlit() {
      const res = await api('/api/streamlit/stop', 'POST');
      showToast(res.message, !res.ok);
      setTimeout(pollHeartbeat, 500);
    }

    function handleStatusPill() {
      launchStreamlit();
    }

    async function runPipeline() {
      const res = await api('/api/pipeline', 'POST');
      showToast(res.message, !res.ok);
    }

    let GALLERY_LIST = [];
    let GALLERY_IDX = 0;

    function selectGallery(idx) {
      if (!GALLERY_LIST.length) return;
      GALLERY_IDX = (idx + GALLERY_LIST.length) % GALLERY_LIST.length;
      const item = GALLERY_LIST[GALLERY_IDX];
      document.getElementById('lightboxImg').src = item.url;
      document.getElementById('lightboxName').textContent = item.title;
      document.getElementById('lightboxMeta').textContent = `${GALLERY_IDX + 1} / ${GALLERY_LIST.length} · ${item.size} · 支持 ← / → 方向键切换`;
      document.getElementById('thumbStrip').querySelectorAll('.thumb-item').forEach((n, i) => n.classList.toggle('active', i === GALLERY_IDX));
    }

    function openGallery(kind) {
      const list = kind === 'charts' ? STATE.charts : STATE.shots;
      if (!list || !list.length) {
        showToast('未检测到图片文件，请先运行全链路重跑', true);
        return;
      }
      GALLERY_LIST = list;
      document.getElementById('galleryTitle').textContent =
        kind === 'charts' ? `出版级 300DPI 高清统计图表集（共 ${list.length} 张）` : `双大屏实机运行高清效果图（共 ${list.length} 张）`;
      document.getElementById('galleryOpenFolder').onclick = () => openDeliverable(kind === 'charts' ? 'charts_dir' : 'shots_dir');

      const strip = document.getElementById('thumbStrip');
      strip.innerHTML = '';
      list.forEach((item, idx) => {
        const div = document.createElement('div');
        div.className = 'thumb-item';
        div.innerHTML = `<img src="${item.url}" alt="${item.title}" loading="lazy"/>`;
        div.onclick = () => selectGallery(idx);
        strip.appendChild(div);
      });
      selectGallery(0);
      document.getElementById('galleryModal').classList.add('open');
    }

    function openGitModal() {
      const box = document.getElementById('gitTimeline');
      box.innerHTML = '';
      if (!STATE.commits.length) {
        box.innerHTML = '<div style="color: var(--text-secondary)">未检测到 Git 提交记录</div>';
      } else {
        STATE.commits.forEach((c) => {
          const tagCls = ['feat', 'docs', 'test', 'chore'].includes(c.type) ? c.type : 'chore';
          const tagLabel = c.scope ? `${c.type}(${c.scope})` : c.type;
          const row = document.createElement('div');
          row.className = 'commit-row';
          row.innerHTML = `
            <span class="commit-sha">${c.sha}</span>
            <span class="commit-date">${c.date}</span>
            <span class="commit-tag ${tagCls}">${tagLabel}</span>
            <span class="commit-msg">${c.title}</span>
          `;
          box.appendChild(row);
        });
      }
      document.getElementById('gitModal').classList.add('open');
    }

    function closeModal(id) {
      document.getElementById(id).classList.remove('open');
    }

    function toggleTheme() {
      const html = document.documentElement;
      const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      html.setAttribute('data-theme', next);
      document.getElementById('metaThemeColor').setAttribute('content', next === 'dark' ? '#070B14' : '#F1F5F9');
      const icon = document.getElementById('themeIcon');
      icon.innerHTML = next === 'dark'
        ? '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'
        : '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';
      showToast(next === 'dark' ? '已切换至暗夜曜石主题' : '已切换至投影晨光主题（适合教室高亮投影）');
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeModal('galleryModal');
        closeModal('gitModal');
      } else if (document.getElementById('galleryModal').classList.contains('open')) {
        if (e.key === 'ArrowRight') selectGallery(GALLERY_IDX + 1);
        if (e.key === 'ArrowLeft') selectGallery(GALLERY_IDX - 1);
      }
    });

    window.addEventListener('beforeunload', () => {
      if (navigator.sendBeacon) navigator.sendBeacon('/api/bye');
    });

    refreshMetadata();
    setInterval(pollHeartbeat, 2000);
  </script>
</body>
</html>
"""


def make_handler(ctrl: LauncherController):
    class LauncherHTTPHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            return

        def _send_json(self, payload: dict, status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/" or path == "/index.html":
                ctrl.touch()
                raw = HTML_TEMPLATE.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if path == "/api/metadata":
                ctrl.touch()
                self._send_json(ctrl.get_metadata())
                return

            if path == "/api/ping":
                ctrl.touch()
                self._send_json(
                    {
                        "ok": True,
                        "streamlit_alive": is_streamlit_alive(0.35),
                        "streamlit_starting": ctrl.st_starting,
                    }
                )
                return

            if path.startswith("/media/"):
                parts = path.strip("/").split("/", 2)
                if len(parts) == 3:
                    folder_key, raw_name = parts[1], urllib.parse.unquote(parts[2])
                    base_dir = CHARTS_DIR if folder_key == "charts" else SHOTS_DIR if folder_key == "shots" else None
                    if base_dir:
                        candidate = (base_dir / Path(raw_name).name).resolve()
                        if candidate.is_file() and candidate.parent == base_dir.resolve():
                            data = candidate.read_bytes()
                            ctype = mimetypes.guess_type(candidate.name)[0] or "image/png"
                            self.send_response(HTTPStatus.OK)
                            self.send_header("Content-Type", ctype)
                            self.send_header("Cache-Control", "max-age=3600")
                            self.send_header("Content-Length", str(len(data)))
                            self.end_headers()
                            self.wfile.write(data)
                            return

            self.send_error(HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw_body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            except Exception:
                body = {}

            if path == "/api/open":
                ctrl.touch()
                self._send_json(ctrl.open_target(str(body.get("key", ""))))
                return

            if path == "/api/streamlit/start":
                ctrl.touch()
                self._send_json(ctrl.start_streamlit())
                return

            if path == "/api/streamlit/stop":
                ctrl.touch()
                self._send_json(ctrl.stop_streamlit())
                return

            if path == "/api/pipeline":
                ctrl.touch()
                self._send_json(ctrl.run_pipeline())
                return

            if path == "/api/bye":
                ctrl.bye_received = True
                self._send_json({"ok": True})
                return

            self.send_error(HTTPStatus.NOT_FOUND)

    return LauncherHTTPHandler


def find_chromium_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return shutil.which("msedge") or shutil.which("chrome")


def get_centered_window_geometry(target_w: int = 1160, target_h: int = 790) -> tuple[int, int, int, int]:
    """根据当前系统逻辑分辨率计算居中窗口尺寸与位置。"""
    try:
        user32 = ctypes.windll.user32
        screen_w = int(user32.GetSystemMetrics(0))
        screen_h = int(user32.GetSystemMetrics(1))
        w = min(target_w, max(920, screen_w - 60))
        h = min(target_h, max(680, screen_h - 80))
        x = max(20, (screen_w - w) // 2)
        y = max(16, (screen_h - h) // 2 - 12)
        return w, h, x, y
    except Exception:
        return target_w, target_h, 120, 60


def find_free_port(preferred: int = 0) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", preferred))
        return s.getsockname()[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="数据可视化期末作品 HiDPI 总控启动器")
    parser.add_argument("--serve-only", action="store_true", help="仅启动本地控制服务而不自动弹窗（用于自动化验收）")
    parser.add_argument("--port", type=int, default=0, help="指定监听端口（默认自动分配）")
    args = parser.parse_args()

    ctrl = LauncherController()
    port = args.port if args.port > 0 else find_free_port()
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(ctrl))
    url = f"http://127.0.0.1:{port}/"

    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()

    if args.serve_only:
        print(f"LAUNCHER_READY {url}", flush=True)
        try:
            while True:
                time.sleep(0.5)
        except KeyboardInterrupt:
            httpd.shutdown()
        return

    browser_exe = find_chromium_browser()
    if browser_exe:
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        w, h, x, y = get_centered_window_geometry(1160, 790)
        cmd = [
            browser_exe,
            f"--app={url}",
            f"--user-data-dir={PROFILE_DIR}",
            f"--window-size={w},{h}",
            f"--window-position={x},{y}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-sync",
            "--disable-extensions",
            "--disable-features=msEdgeAccountConsistency,msEdgeSidebarV2",
        ]
        proc = subprocess.Popen(cmd, cwd=str(ROOT))

        # 守护退出：一旦 App 窗口关闭或收到页面关闭信号且无心跳，立即优雅结束本地 HTTP 服务
        try:
            while True:
                if proc.poll() is not None:
                    time.sleep(0.6)
                    if time.time() - ctrl.last_ping > 2.5 or ctrl.bye_received:
                        break
                if ctrl.bye_received and time.time() - ctrl.last_ping > 2.0:
                    break
                time.sleep(0.4)
        finally:
            httpd.shutdown()
    else:
        # 兜底：无 Edge/Chrome 时使用系统默认浏览器打开，并依据心跳自动回收
        webbrowser.open(url)
        start_ts = time.time()
        try:
            while True:
                if ctrl.bye_received and time.time() - ctrl.last_ping > 2.5:
                    break
                if time.time() - start_ts > 15 and time.time() - ctrl.last_ping > 8.0:
                    break
                time.sleep(0.5)
        finally:
            httpd.shutdown()


if __name__ == "__main__":
    main()
