@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/7] 生成原始招聘样本集...
python -m src.data_generator
if errorlevel 1 goto :err

echo [2/7] 执行可追溯数据清洗管道...
python -m src.data_cleaning
if errorlevel 1 goto :err

echo [3/8] 生成单文件 Pyecharts 离线交互大屏备份...
python -m src.build_pyecharts_dashboard --no-open
if errorlevel 1 goto :err

echo [4/8] 批量导出 300DPI Matplotlib 出版级图表...
python -m src.build_static_charts --no-open
if errorlevel 1 goto :err

echo [5/8] 自动生成 12 页高清答辩汇报 PPTX...
python -m src.build_presentation
if errorlevel 1 goto :err

echo [6/8] 打包 Word 报告、Excel 总表与【01_老师阅卷_作品成品与文档】...
python -m src.build_submission_bundle
if errorlevel 1 goto :err

echo [7/8] 构建 6 页旗舰多页面交互式网站 (docs/ 与 01_完整多页面网站作品/)...
python -m src.build_web_portal --no-open
if errorlevel 1 goto :err

echo [8/8] 打包干净的一键上交平台 ZIP 压缩包...
python -m src.build_release_zip
if errorlevel 1 goto :err

echo.
echo [SUCCESS] 全流程构建完成！可直接双击「00_图形界面启动器.pyw」或「00_一键启动_作品演示启动器.bat」。
pause
exit /b 0

:err
echo [ERROR] 执行过程出现错误，请检查上方终端日志。
pause
exit /b 1
