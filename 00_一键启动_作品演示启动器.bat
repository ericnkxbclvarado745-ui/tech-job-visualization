@echo off
chcp 65001 >nul
title 数据可视化期末作品 · 一键演示总启动器 (CC010067)
color 0B
cd /d "%~dp0"

:MENU
cls
echo ============================================================================
echo    中国互联网与 AI 软件技术岗位招聘薪资及技能图谱可视化分析系统
echo    天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化》期末作品
echo ============================================================================
echo.
echo   [0] 打开【图形界面总启动器】 (推荐：桌面卡片式按钮一键演示)
echo.
echo   --- 交互式看板演示 ---
echo   [1] 启动 Streamlit 交互式 BI 主看板 (5页联动下钻 + 专科求职模拟器)
echo   [2] 打开 6 页旗舰多页面交互式网站 (含AI主题图/9图BI大屏/18城雷达PK/模拟器)
echo.
echo   --- 老师阅卷成品直达 ---
echo   [3] 打开 12 页高清答辩汇报 PPT
echo   [4] 打开 Word 正式课程实践综合报告 (含数据清洗与设计洞察+高清配图)
echo   [5] 打开 4-Sheet 精排 Excel 数据总表 (原始 vs 清洗 vs 技能溢价)
echo   [6] 打开【01_老师阅卷_作品成品与文档】文件夹
echo.
echo   --- 工程验证与版本记录 ---
echo   [7] 查看 Git 多阶段语义化版本迭代记录
echo   [8] 一键全链路重跑 (数据生成 -^> 清洗 -^> 图表 -^> 大屏 -^> PPT/Word/Excel)
echo   [Q] 退出启动器
echo.
echo ============================================================================
set /p CHOICE=请输入对应编号并按回车 (默认直接按回车打开图形界面启动器): 

if "%CHOICE%"=="" goto :GUI
if /i "%CHOICE%"=="0" goto :GUI
if "%CHOICE%"=="1" goto :STREAMLIT
if "%CHOICE%"=="2" goto :PYECHARTS
if "%CHOICE%"=="3" goto :PPTX
if "%CHOICE%"=="4" goto :WORD
if "%CHOICE%"=="5" goto :EXCEL
if "%CHOICE%"=="6" goto :FOLDER
if "%CHOICE%"=="7" goto :GITLOG
if "%CHOICE%"=="8" goto :PIPELINE
if /i "%CHOICE%"=="Q" exit /b 0
goto :MENU

:GUI
echo 正在启动图形界面总控台...
start "" pythonw "00_图形界面启动器.pyw" 2>nul
if errorlevel 1 start "" python "00_图形界面启动器.pyw"
goto :MENU

:STREAMLIT
echo.
echo 正在启动 Streamlit 交互式 BI 主看板 (http://localhost:8501)...
echo 提示：浏览器将自动打开；关闭本窗口或按 Ctrl+C 可停止服务。
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:8501"
python -m streamlit run app/dashboard.py --server.port 8501 --server.headless true
pause
goto :MENU

:PYECHARTS
echo 正在打开 6 页旗舰多页面交互式网站...
start "" "01_老师阅卷_作品成品与文档\01_完整多页面网站作品\index.html"
goto :MENU

:PPTX
echo 正在打开 12 页高清答辩汇报 PPT...
start "" "01_老师阅卷_作品成品与文档\03_答辩汇报演示文稿.pptx"
goto :MENU

:WORD
echo 正在打开 Word 正式课程实践综合报告...
start "" "01_老师阅卷_作品成品与文档\02_课程实践综合报告（含数据清洗与设计洞察）.docx"
goto :MENU

:EXCEL
echo 正在打开 4-Sheet 精排 Excel 数据总表...
start "" "01_老师阅卷_作品成品与文档\04_数据集总表（原始vs清洗vs技能溢价）.xlsx"
goto :MENU

:FOLDER
explorer "01_老师阅卷_作品成品与文档"
goto :MENU

:GITLOG
cls
echo ===================== Git 多阶段版本迭代记录 =====================
echo.
git log --graph --date=short --pretty=format:"%%h | %%ad | %%s" -n 20
echo.
echo ==================================================================
pause
goto :MENU

:PIPELINE
call run_all_pipeline.bat
goto :MENU
