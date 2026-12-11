"""中国互联网与 AI 软件技术岗位可视化分析系统 —— 桌面图形化总启动器。

特点：
    - 仅依赖 Python 标准库 tkinter（无需额外 GUI 依赖），双击 `.pyw` 无黑框直接运行；
    - 支持一键启动/停止 Streamlit 交互式 BI 主看板（自动检测端口并唤起浏览器）；
    - 支持一键直达 Pyecharts 离线交互大屏、答辩 PPT、Word 正式报告、Excel 数据总表、
      答辩逐字稿 QA、老师阅卷成品文件夹及 Git 版本迭代日志查看。
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "01_老师阅卷_作品成品与文档"

STREAMLIT_PORT = 8501
STREAMLIT_URL = f"http://localhost:{STREAMLIT_PORT}"

# 统一藏蓝/青碧色现代数据视觉主题
C_NAVY = "#0F172A"
C_DEEP = "#1E3A8A"
C_BLUE = "#2563EB"
C_TEAL = "#0D9488"
C_VIOLET = "#7C3AED"
C_AMBER = "#D97706"
C_CORAL = "#E11D48"
C_EMERALD = "#059669"
C_SLATE = "#475569"
C_BG = "#F4F7FB"
C_CARD = "#FFFFFF"
C_BORDER = "#CBD5E1"


class DashboardLauncherApp:
    """课程期末作品图形化总控台启动器。"""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("数据可视化期末作品 · 一键总启动器 (CC010067)")
        self.root.geometry("860x660")
        self.root.minsize(820, 620)
        self.root.configure(bg=C_BG)

        self.st_proc: subprocess.Popen | None = None
        self.status_var = tk.StringVar(value="就绪｜点击下方按钮一键启动交互看板或打开老师阅卷成品")

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        # 顶部深蓝英雄横幅
        header = tk.Frame(self.root, bg=C_NAVY, height=118)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        tk.Frame(header, bg=C_TEAL, height=5).pack(fill="x", side="top")

        title_wrap = tk.Frame(header, bg=C_NAVY)
        title_wrap.pack(fill="both", expand=True, padx=26, pady=14)

        tk.Label(
            title_wrap,
            text="中国互联网与 AI 软件技术岗位招聘薪资及技能图谱分析系统",
            font=("Microsoft YaHei", 16, "bold"),
            fg="#FFFFFF",
            bg=C_NAVY,
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            title_wrap,
            text="天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末实践作品总控台",
            font=("Microsoft YaHei", 10),
            fg="#CBD5E1",
            bg=C_NAVY,
            anchor="w",
        ).pack(fill="x", pady=(4, 6))

        badges = tk.Frame(title_wrap, bg=C_NAVY)
        badges.pack(fill="x")
        for text, bg in [
            ("有效样本 5,927 条 (保留率92.6%)", "#1E3A8A"),
            ("完整覆盖 7 大可视化类型", "#0F766E"),
            ("双形态交互看板 (在线+离线)", "#6D28D9"),
            ("Git 规范版本迭代", "#B45309"),
        ]:
            tk.Label(
                badges,
                text=f"  {text}  ",
                font=("Microsoft YaHei", 9, "bold"),
                fg="#F8FAFC",
                bg=bg,
                pady=2,
            ).pack(side="left", padx=(0, 8))

        # 主内容卡片网格
        body = tk.Frame(self.root, bg=C_BG)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # 分区 1：交互式仪表板演示（核心答辩区）
        tk.Label(
            body,
            text="一、交互式可视化看板启动区（现场演示首选）",
            font=("Microsoft YaHei", 11, "bold"),
            fg=C_NAVY,
            bg=C_BG,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        row1 = tk.Frame(body, bg=C_BG)
        row1.pack(fill="x", pady=(0, 14))
        row1.columnconfigure(0, weight=1)
        row1.columnconfigure(1, weight=1)

        self.btn_streamlit = self._make_card_button(
            row1,
            col=0,
            accent=C_BLUE,
            title="🚀 启动 Streamlit 交互式 BI 主看板",
            desc="5 页递进式叙事看板 · 左侧 7 维联动筛选 · 城市/技能下钻\n内置软件技术(大专)个人技能栈薪资预估模拟器与 CSV 导出",
            cmd=self.launch_streamlit,
        )
        self._make_card_button(
            row1,
            col=1,
            accent=C_TEAL,
            title="🌐 打开 Pyecharts 离线交互大屏（无网秒开）",
            desc="零 Python/网络依赖双击直出 · 本地捆绑 ECharts + 中国地图\n含全局筛选联动、省份/赛道点击下钻、三级旭日图与技能词云",
            cmd=lambda: self._open_path(BUNDLE / "01_交互式离线大屏_双击即看.html"),
        )

        # 分区 2：老师阅卷成品与汇报材料
        tk.Label(
            body,
            text="二、老师阅卷核心成品与答辩材料直达区",
            font=("Microsoft YaHei", 11, "bold"),
            fg=C_NAVY,
            bg=C_BG,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        row2 = tk.Frame(body, bg=C_BG)
        row2.pack(fill="x", pady=(0, 10))
        row2.columnconfigure(0, weight=1)
        row2.columnconfigure(1, weight=1)

        self._make_card_button(
            row2,
            col=0,
            accent=C_VIOLET,
            title="📝 打开 Word 正式课程实践综合报告",
            desc="含封面、字段字典、5 步清洗审计、7 类图表选型、5 大洞察\n已完整嵌入 6 张 300DPI 高清图表与 4 张实机看板截图",
            cmd=lambda: self._open_path(BUNDLE / "02_课程实践综合报告（含数据清洗与设计洞察）.docx"),
        )
        self._make_card_button(
            row2,
            col=1,
            accent=C_AMBER,
            title="📑 打开 12 页高清答辩汇报 PPT",
            desc="16:9 宽屏出版级配色排版（与交互看板 100% 视觉同源）\n可直接上台放映，封面上修改个人姓名学号即可使用",
            cmd=lambda: self._open_path(BUNDLE / "03_答辩汇报演示文稿.pptx"),
        )

        row3 = tk.Frame(body, bg=C_BG)
        row3.pack(fill="x", pady=(0, 14))
        row3.columnconfigure(0, weight=1)
        row3.columnconfigure(1, weight=1)

        self._make_card_button(
            row3,
            col=0,
            accent=C_EMERALD,
            title="📊 打开 4-Sheet 精排 Excel 数据总表",
            desc="清洗审计总览 / 技能溢价排行 / 5,927 条清洗全量 / 原始脏数据对照\n冻结首行带自动筛选，方便评委快速核验清洗前后对比",
            cmd=lambda: self._open_path(BUNDLE / "04_数据集总表（原始vs清洗vs技能溢价）.xlsx"),
        )
        self._make_card_button(
            row3,
            col=1,
            accent=C_CORAL,
            title="🎤 打开 5 分钟答辩逐字稿与 15 题深度 Q&A",
            desc="精确到每分钟的演示点击动线 + 15 道教师高频追问高分应答\n覆盖清洗算法、IQR 系数、中位数原理与架构选型",
            cmd=lambda: self._open_path(BUNDLE / "05_现场演示与答辩逐字稿及15题QA.docx"),
        )

        # 分区 3：快捷工具条（打开文件夹、图集、Git 记录、停止服务）
        tools = tk.Frame(body, bg=C_BG)
        tools.pack(fill="x", pady=(2, 4))

        for txt, bg, cmd in [
            ("📁 打开老师阅卷成品文件夹", "#1E293B", lambda: self._open_path(BUNDLE)),
            ("🖼️ 查看300DPI高清图集", "#334155", lambda: self._open_path(BUNDLE / "06_出版级高清图表集（300DPI）")),
            ("📸 查看实机运行效果图", "#334155", lambda: self._open_path(BUNDLE / "07_交互看板实机运行效果图")),
            ("🌿 查看Git迭代记录", "#0F766E", self.show_git_log),
            ("⏹ 停止看板服务", "#BE123C", self.stop_streamlit),
        ]:
            tk.Button(
                tools,
                text=txt,
                font=("Microsoft YaHei", 9, "bold"),
                fg="#FFFFFF",
                bg=bg,
                activebackground=C_BLUE,
                activeforeground="#FFFFFF",
                relief="flat",
                cursor="hand2",
                padx=11,
                pady=7,
                command=cmd,
            ).pack(side="left", padx=(0, 8))

        # 底部状态栏
        footer = tk.Frame(self.root, bg="#E2E8F0", height=32)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(
            footer,
            textvariable=self.status_var,
            font=("Microsoft YaHei", 9),
            fg=C_NAVY,
            bg="#E2E8F0",
            anchor="w",
            padx=16,
        ).pack(fill="both", expand=True)

    def _make_card_button(self, parent: tk.Frame, col: int, accent: str, title: str, desc: str, cmd):
        card = tk.Frame(parent, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        pad = (0, 8) if col == 0 else (8, 0)
        card.grid(row=0, column=col, sticky="nsew", padx=pad)

        tk.Frame(card, bg=accent, height=4).pack(fill="x", side="top")

        inner = tk.Frame(card, bg=C_CARD, cursor="hand2")
        inner.pack(fill="both", expand=True, padx=14, pady=11)

        lbl_t = tk.Label(inner, text=title, font=("Microsoft YaHei", 11, "bold"), fg=accent, bg=C_CARD, anchor="w")
        lbl_t.pack(fill="x")
        lbl_d = tk.Label(inner, text=desc, font=("Microsoft YaHei", 9), fg=C_SLATE, bg=C_CARD, anchor="w", justify="left")
        lbl_d.pack(fill="x", pady=(5, 0))

        for w in (card, inner, lbl_t, lbl_d):
            w.bind("<Button-1>", lambda _e: cmd())
            w.bind("<Enter>", lambda _e, c=card, a=accent: c.configure(highlightbackground=a, highlightthickness=2))
            w.bind("<Leave>", lambda _e, c=card: c.configure(highlightbackground=C_BORDER, highlightthickness=1))
        return card

    def _open_path(self, target: Path) -> None:
        if not target.exists():
            messagebox.showwarning("文件未找到", f"未找到目标路径：\n{target}\n\n请先运行 run_all_pipeline.bat 生成完整交付物。")
            return
        try:
            os.startfile(str(target))
            self.status_var.set(f"已打开：{target.name}")
        except Exception as e:
            messagebox.showerror("打开失败", f"无法打开 {target.name}：\n{e}")

    def _is_port_alive(self) -> bool:
        try:
            with urlopen(STREAMLIT_URL, timeout=1.5) as resp:
                return resp.status == 200
        except Exception:
            return False

    def launch_streamlit(self) -> None:
        if self._is_port_alive():
            webbrowser.open(STREAMLIT_URL)
            self.status_var.set(f"Streamlit 主看板已在运行，已为您打开 {STREAMLIT_URL}")
            return

        self.status_var.set("正在启动 Streamlit 交互式 BI 主看板，请稍候 3–5 秒...")

        def _worker():
            try:
                creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                self.st_proc = subprocess.Popen(
                    [
                        sys.executable, "-m", "streamlit", "run",
                        str(ROOT / "app" / "dashboard.py"),
                        "--server.port", str(STREAMLIT_PORT),
                        "--server.headless", "true",
                    ],
                    cwd=str(ROOT),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creation_flags,
                )
                for _ in range(35):
                    if self._is_port_alive():
                        webbrowser.open(STREAMLIT_URL)
                        self.root.after(0, lambda: self.status_var.set(f"✅ Streamlit 主看板运行中：{STREAMLIT_URL}（可随时点击右下角停止服务）"))
                        return
                    time.sleep(0.5)
                self.root.after(0, lambda: self.status_var.set("启动超时：请检查是否已安装 streamlit/plotly，或直接使用 Pyecharts 离线大屏"))
            except Exception as err:
                self.root.after(0, lambda: messagebox.showerror("启动失败", f"无法启动 Streamlit：\n{err}"))

        threading.Thread(target=_worker, daemon=True).start()

    def stop_streamlit(self) -> None:
        if self.st_proc and self.st_proc.poll() is None:
            self.st_proc.terminate()
            self.st_proc = None
            self.status_var.set("已停止由本启动器拉起的 Streamlit 看板服务。")
        else:
            self.status_var.set("当前没有由本启动器运行中的后台服务。")

    def show_git_log(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("Git 多阶段版本迭代记录（进阶加分项查验）")
        win.geometry("760x440")
        win.configure(bg=C_BG)

        tk.Label(
            win,
            text="  本项目规范语义化版本迭代历史（git log --stat）",
            font=("Microsoft YaHei", 11, "bold"),
            fg="#FFFFFF",
            bg=C_NAVY,
            anchor="w",
            pady=10,
        ).pack(fill="x")

        txt = scrolledtext.ScrolledText(win, font=("Consolas", 10), bg="#FFFFFF", fg=C_NAVY, padx=12, pady=10)
        txt.pack(fill="both", expand=True, padx=12, pady=12)

        try:
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                ["git", "log", "--graph", "--date=short", "--pretty=format:%h | %ad | %s", "-n", "20"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creation_flags,
            )
            output = res.stdout.strip() or res.stderr.strip() or "未检测到 Git 提交记录"
        except Exception as e:
            output = f"读取 Git 记录失败：{e}"

        txt.insert("1.0", output)
        txt.configure(state="disabled")

    def _on_close(self) -> None:
        self.stop_streamlit()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    DashboardLauncherApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
