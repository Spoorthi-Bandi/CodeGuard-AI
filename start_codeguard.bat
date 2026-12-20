
@echo off
title CodeGuard AI Launcher

cd /d "C:\Users\abhis\OneDrive\Documents\Spoo_projects\CI-CD_pipeline_analyser"

echo Starting CodeGuard AI...

start "CodeGuard Backend" cmd /k "cd /d C:\Users\abhis\OneDrive\Documents\Spoo_projects\CI-CD_pipeline_analyser && call venv\Scripts\activate.bat && uvicorn backend.main:app --host 127.0.0.1 --port 8000"

timeout /t 5 /nobreak >nul

start "CodeGuard Frontend" cmd /k "cd /d C:\Users\abhis\OneDrive\Documents\Spoo_projects\CI-CD_pipeline_analyser && call venv\Scripts\activate.bat && streamlit run frontend\app.py"

echo.
echo CodeGuard AI is starting!
echo Frontend: http://localhost:8501
echo Backend:  http://127.0.0.1:8000
echo.
pause
