@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ====================================================================
echo   中国互联网与 AI 软件技术岗位招聘薪资及技能图谱 · 交互式 BI 看板
echo   启动成功后请在浏览器访问: http://localhost:8501
echo ====================================================================
python -m streamlit run app/dashboard.py --server.port 8501
pause
