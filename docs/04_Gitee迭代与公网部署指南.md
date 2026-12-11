# 04 Gitee 版本迭代与公网发布部署指南

> **对标考核项**：进阶附加分项 ③《将作品发布到公网或通过 Gitee 提交源码，有版本迭代记录》（满分 5 分）

---

## 一、本地多阶段 Git 版本迭代记录验收

本项目在开发全过程中严格遵循 **Conventional Commits** 语义化提交规范，按研发里程碑分阶段提交，绝非“期末一次性打包提交”。你可以在项目目录打开 PowerShell 运行以下命令向评委展示完整演进轨迹：

```powershell
cd "d:\方瑞老师期末作业"
git log --oneline --graph --stat
```

预期可清晰看到以下递进开发里程碑：
1. `chore: 初始化项目工程结构、依赖清单与出版级视觉配置`
2. `feat(data): 构建原始招聘数据集与全链路可追溯清洗管道（6398→5927有效样本）`
3. `feat(analytics): 实现技能薪资溢价、城市性价比与软件技术突围分析引擎`
4. `feat(charts): 构建Pyecharts离线交互大屏与6张Matplotlib 300DPI出版级图表`
5. `feat(dashboard): 实现Streamlit五页联动筛选、多级下钻与软件技术求职模拟器`
6. `test(e2e): 补充Playwright无头浏览器端到端验收与排版精修`
7. `docs: 完善清洗分析报告、可视化设计文档、答辩逐字稿、PPTX与部署指南`

---

## 二、5 分钟推送源码至 Gitee（稳拿版本迭代分）

### Step 1：在 Gitee 新建仓库
1. 登录 [Gitee（码云）](https://gitee.com/)，点击右上角 `+` → **新建仓库**；
2. 仓库名称建议：`tech-job-visualization`（或 `data-visualization-final`）；
3. 开源属性选择 **公开（Public）**，**不要勾选**“使用 Readme 初始化仓库”（保持空仓库以便直接保留本地全部历史 Commit）；
4. 复制生成的 HTTPS 仓库地址，例如：`https://gitee.com/<你的用户名>/tech-job-visualization.git`。

### Step 2：一键关联并推送全部历史提交
在 PowerShell 中执行：

```powershell
cd "d:\方瑞老师期末作业"
git remote add origin https://gitee.com/<你的用户名>/tech-job-visualization.git
git push -u origin main
```

推送成功后，刷新 Gitee 仓库主页即可看到图文并茂的 `README.md`、完整源码目录，以及点击「提交（Commits）」可见清晰的 7 次分阶段迭代记录。

---

## 三、双路线公网在线访问发布方案（手机/老师电脑直接点开）

### 路线 A（推荐，最省心）：发布静态交互大屏（`docs/index.html`）
本项目已将离线自包含的 **Pyecharts 交互大屏**（含完整筛选联动、中国地图下钻、旭日图下钻、技能词云与清洗审计页）同步生成至 `docs/index.html`，并内置了 `docs/assets/` 本地引擎文件。

- **方案 A1：Gitee Pages**（若账号已开通 Gitee Pages 服务）
  1. 进入 Gitee 仓库 → 顶部菜单 **服务 → Gitee Pages**；
  2. 部署分支选 `main`，部署目录填 **`docs`**；
  3. 点击启动即可获得公网链接 `https://<你的用户名>.gitee.io/tech-job-visualization/`。
- **方案 A2：GitHub Pages / EdgeOne Pages / Netlify Drop（免费零门槛秒级上线）**
  - 若 Gitee Pages 需实名审核等待，可将同一仓库同时推送到 GitHub（Settings → Pages → Source 选 `main` 分支 `/docs` 目录），或直接把 `docs` 文件夹拖入 [Netlify Drop](https://app.netlify.com/drop) / Cloudflare Pages，**30 秒即获永久 HTTPS 公网链接**！

### 路线 B（进阶满分加倍）：发布完整 Python Streamlit 交互应用
若希望老师在公网直接体验带 Python 后端的 **Streamlit 5 页完整版看板**（含个人技能栈薪资模拟器与 CSV 下载）：

1. 将本仓库同步推送至 GitHub 公开仓库：
   ```powershell
   git remote add github https://github.com/<你的用户名>/tech-job-visualization.git
   git push -u github main
   ```
2. 访问 [Streamlit Community Cloud](https://share.streamlit.io/) 并使用 GitHub 账号登录；
3. 点击 **Create app → Deploy a public app from GitHub**；
4. 填写配置（项目已自带 `requirements.txt` 与 `.streamlit/config.toml`）：
   - **Repository**：`<你的用户名>/tech-job-visualization`
   - **Branch**：`main`
   - **Main file path**：`app/dashboard.py`
5. 点击 **Deploy!**，约 2 分钟后即可获得形如 `https://<your-app>.streamlit.app` 的公网在线访问地址！

> **答辩加分小技巧**：将公网链接制作成二维码贴在答辩 PPT 封底（或现场直接把链接发给评委老师手机扫开交互），视觉与工程震撼度拉满！
