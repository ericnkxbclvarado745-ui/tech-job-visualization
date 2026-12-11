@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/5] 生成原始招聘样本集...
python -m src.data_generator
if errorlevel 1 goto :err

echo [2/5] 执行可追溯数据清洗管道...
python -m src.data_cleaning
if errorlevel 1 goto :err

echo [3/5] 生成 Pyecharts 离线交互大屏与 Gitee Pages 入口...
python -m src.build_pyecharts_dashboard
if errorlevel 1 goto :err

echo [4/5] 批量导出 300DPI Matplotlib 出版级图表...
python -m src.build_static_charts
if errorlevel 1 goto :err

echo [5/5] 自动生成答辩汇报 PPTX...
python -m src.build_presentation
if errorlevel 1 goto :err

echo.
echo [SUCCESS] 全流程构建完成！可运行 run_dashboard.bat 启动交互式看板，或直接双击 outputs\dashboard_pyecharts.html。
pause
exit /b 0

:err
echo [ERROR] 执行过程出现错误，请检查上方终端日志。
pause
exit /b 1
