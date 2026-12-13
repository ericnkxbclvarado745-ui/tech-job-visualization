# 📊 中国互联网与 AI 软件技术岗位招聘薪资及技能图谱可视化分析系统

> **天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末实践作品**  
> **作者**：林天磊（学号：`253020043`）｜**指导教师**：方瑞老师  
> 完整覆盖「原始数据采集口径 → 5 步可追溯清洗管道 → 7 大类可视化图表 → 双形态交互式 BI 仪表板 → 全套设计/答辩文档与 PPT → 自动化验收与公网发布」。
>
> - 🌐 **公网在线交互 6 页旗舰网站**：[https://ericnkxbclvarado745-ui.github.io/tech-job-visualization/](https://ericnkxbclvarado745-ui.github.io/tech-job-visualization/)
> - 📦 **公开源码与多阶段版本迭代仓库**：[https://github.com/ericnkxbclvarado745-ui/tech-job-visualization](https://github.com/ericnkxbclvarado745-ui/tech-job-visualization)

---

## 🎯 老师阅卷与一键演示入口（根目录双击直达）

- **`00_图形界面启动器.pyw`**（推荐）：桌面图形控制中心，一键启动 Streamlit 交互大屏、秒开离线大屏、打开阅卷成品文件夹、打开 Word 综合报告 / PPT / Excel 总表，或一键全链路重跑。
- **`00_一键启动_作品演示启动器.bat`**：Windows 通用数字菜单启动器，兼容任意无 `.pyw` 关联的电脑环境。
- **`01_老师阅卷_作品成品与文档\`**：已将老师批改所需的全部可视化成果与规范文档统一整理至该文件夹，双击即可逐项检阅：
  - `00_老师阅卷快速导览.txt` — 阅卷顺序与核心指标速查
  - `01_完整多页面网站作品\index.html`（6 独立页面 + 5 张原创主题视觉图）— 项目首页 / 9图交互BI大屏 / 18城雷达PK / 大专求职模拟器与路线图 / 300DPI图集展厅 / 5步清洗审计与方法论
  - `01_交互式离线大屏_双击即看.html`（含 `assets/` 本地依赖）— 单文件离线秒开大屏备份
  - `02_课程实践综合报告（含数据清洗与设计洞察）.docx` — 完整排版 Word 综合报告（内嵌 6 张 300DPI 高清图 + 4 张实机截图）
  - `03_答辩汇报演示文稿.pptx` — 12 页 16:9 宽屏答辩汇报 PPT
  - `04_数据集总表（原始vs清洗vs技能溢价）.xlsx` — 4 工作表带样式总表（清洗审计 / 原始数据 / 清洗结果 / 技能溢价与城市性价比）
  - `05_现场演示与答辩逐字稿及15题QA.docx` — 5 分钟演示脚本与 15 题高频答辩 QA
  - `06_出版级高清图表集（300DPI）\` — 6 张独立 300DPI 中文命名高清统计图
  - `07_交互看板实机运行效果图\` — 7 张双大屏多页面实机运行截图

---

## ✨ 作品核心亮点（对标考核表基础 100 分 + 进阶 15 分）

1. **全链路可追溯数据清洗（6,398 → 5,927 条有效样本，保留率 92.64%）**
   - 保留原始脏数据 `data/raw/tech_jobs_raw.csv`，模拟真实招聘采集中的重复抓取、城市后缀/商圈、混合薪资文本（`15-25K·14薪` / `1.5-2.2万/月` / `面议`）、多格式日期、分类缺失及极端异常值；
   - 通过 `src/data_cleaning.py` 实现 5 步规范化清洗与特征工程，输出审计日志 `cleaning_report.json` 与 **29,104 条（82 种标准技能）**展开表，并在看板内专设 **「🔬 数据清洗质量审计页」** 可视化验证。
2. **一次性覆盖全部 7 大可视化类型 + 出版级视觉规范**
   - **地理空间型**：全国 18 城/省份岗位规模、月薪与薪资成本比交互地图；
   - **时间型**：2024.01–2026.09 三大技术群月度需求/薪资趋势 + 3 个月滚动均值（MA3）；
   - **比较型**：十大技术赛道中位月薪 vs 平均月薪零基线哑铃图 & 分组条形图；
   - **分布型**：工作经验 / 学历 / 企业规模月薪小提琴 + 箱线组合分布图；
   - **关联型**：18 城性价比四象限气泡图 + 城市×赛道薪资热力矩阵 + 皮尔逊相关性矩阵；
   - **比例与层级型**：`技术大类 → 细分赛道 → 学历门槛` 交互式旭日图 / 矩形树图下钻；
   - **文本型**：82 种核心技术栈高频词云 + 技能渗透率×溢价气泡图 + 薪资溢价 TOP 15。
3. **双保险交互式 BI 架构（强交互联动 + 离线防翻车 + 公网直出）**
   - **主作品（Streamlit + Plotly）**：5 页递进式叙事 BI 看板，支持左侧 7 维全局联动筛选、4 处深度下钻、明细搜索导出，以及专为本专业定制的 **「🎯 软件技术(大专)求职决策与薪资预估模拟器」**；
   - **备用与静态公网版（Pyecharts）**：本地离线捆绑 `echarts.min.js` + `china.js` + `echarts-wordcloud.min.js`，彻底杜绝 CDN/SSL 故障，双击 `outputs/dashboard_pyecharts.html` 无网秒开，且同步生成 `docs/index.html` 支持 Gitee Pages 托管。
4. **硬核反常识数据洞察**
   - 工作经验与月薪相关系数 **`r = 0.54`** 远高于学历 **`r = 0.36`**，而“要求技能数量”相关性仅 **`r = 0.03`**（简历堆砌技能数量不涨薪，稀缺高溢价技能才是王道）；
   - 本地枢纽**成都**以 523 岗居全国第 5，扣除生活成本后**月净留存 10.3K 反超广州（10.15K）**，薪资成本比达 **3.45 倍**；
   - 2024→2026 年 AI 相关岗位占比增长 **+6.8 个百分点（37.2% → 43.9%）**，软件技术专科生主攻「测试开发、DevOps、Python全栈、AI应用/Agent」3–5 年中位月薪可达 **17.5K–23.5K**。

---

## 🖼️ 实机运行效果预览

| Streamlit 主看板（联动筛选与动态洞察） | Pyecharts 离线大屏（地理地图与时序趋势） |
| :---: | :---: |
| ![Streamlit 主看板](outputs/screenshots/streamlit_tab1_overview.png) | ![Pyecharts 大屏](outputs/screenshots/pyecharts_tab1_overview.png) |

| Pyecharts 旭日下钻与技能词云 | Streamlit 软件技术(大专)求职决策模拟器 |
| :---: | :---: |
| ![技能图谱](outputs/screenshots/pyecharts_tab3_skills.png) | ![求职模拟器](outputs/screenshots/streamlit_tab4_career_sim.png) |

---

## 🚀 快速运行指南

### 方式一：一键启动主交互式 BI 看板（Streamlit）
```powershell
# 1. 安装依赖（首次运行）
pip install -r requirements.txt

# 2. 启动主仪表板（或直接双击 run_dashboard.bat）
python -m streamlit run app/dashboard.py
```
启动后浏览器访问：`http://localhost:8501`

### 方式二：零依赖双击查看 Pyecharts 离线交互大屏
直接双击打开：`outputs/dashboard_pyecharts.html`（或 `docs/index.html`），无需启动任何后端服务，断网环境下亦可流畅交互、筛选联动与点击下钻。

### 方式三：全链路一键重跑（数据生成 → 清洗 → 图表 → 离线大屏 → PPT → 阅卷交付包）
直接双击 `run_all_pipeline.bat`，或在终端执行：
```powershell
python -m src.data_generator
python -m src.data_cleaning
python -m src.build_pyecharts_dashboard
python -m src.build_static_charts
python -m src.build_presentation
python -m src.build_submission_bundle
python -m src.verify_dashboards
```

---

## 📁 工程目录结构

```text
d:\方瑞老师期末作业\
├── 00_图形界面启动器.pyw                # 【推荐】桌面图形控制台（一键启动大屏/打开报告/PPT/阅卷包）
├── 00_一键启动_作品演示启动器.bat       # 【通用】Windows 交互式数字菜单启动器
├── 01_老师阅卷_作品成品与文档/          # 【核心交付包】全部老师要看的效果与Word/PPT/Excel成品汇总
│   ├── 00_老师阅卷快速导览.txt
│   ├── 01_交互式离线大屏_双击即看.html  # 绑定同目录 assets/ 本地 JS，离线零依赖秒开
│   ├── 02_课程实践综合报告（含数据清洗与设计洞察）.docx
│   ├── 03_答辩汇报演示文稿.pptx
│   ├── 04_数据集总表（原始vs清洗vs技能溢价）.xlsx
│   ├── 05_现场演示与答辩逐字稿及15题QA.docx
│   ├── 06_出版级高清图表集（300DPI）/
│   └── 07_交互看板实机运行效果图/
├── app/
│   └── dashboard.py                    # 主作品：Streamlit + Plotly 五页交互式 BI 看板
├── src/
│   ├── config.py                       # 全局路径、出版级色盲友好配色与 18 城元数据配置
│   ├── data_generator.py               # 原始招聘样本集生成器（保留真实脏数据特征）
│   ├── data_cleaning.py                # 5 步可追溯清洗管道与特征工程（输出审计 JSON）
│   ├── analytics.py                    # KPI、技能薪资溢价、城市性价比与专科突围分析引擎
│   ├── build_pyecharts_dashboard.py    # Pyecharts 7 大类图表离线交互大屏生成器
│   ├── build_static_charts.py          # Matplotlib/Seaborn 6 张 300DPI 出版级图表导出
│   ├── build_presentation.py           # python-pptx 12 页答辩汇报 PPT 自动构建脚本
│   ├── build_submission_bundle.py      # 一键生成 Word 报告/Excel 总表并归档老师阅卷成品包
│   └── verify_dashboards.py            # Playwright 无头浏览器自动化端到端验收脚本
├── data/
│   ├── raw/tech_jobs_raw.csv           # 原始采集样本集（6,398 行 × 14 列）
│   └── cleaned/                        # 清洗后标准数据集、技能展开表与 cleaning_report.json
├── outputs/
│   ├── dashboard_pyecharts.html        # Pyecharts 独立离线交互大屏（捆绑本地 assets）
│   ├── charts/                         # 6 张 300DPI 高清 Matplotlib 图表
│   └── screenshots/                    # 实机运行高清验证截图
├── docs/
│   ├── index.html                      # Gitee Pages / GitHub Pages 公网静态入口
│   ├── 00_满分级需求与定制提示词.md     # 评分表 115 分池逐项对标自查表
│   ├── 01_数据获取与清洗分析说明.md     # 考核一书面报告（字段字典 + 清洗审计）
│   ├── 02_可视化设计与业务洞察文档.md   # 考核二/三书面报告（7大图表选型 + 5大洞察）
│   ├── 03_现场演示与答辩逐字稿及QA.md   # 考核四答辩弹药包（5分钟逐字稿 + 15题QA）
│   ├── 04_Gitee迭代与公网部署指南.md    # 进阶三部署操作手册
│   └── 互联网与AI软件技术岗位可视化分析_答辩汇报.pptx
├── requirements.txt
├── run_dashboard.bat
└── run_all_pipeline.bat
```
