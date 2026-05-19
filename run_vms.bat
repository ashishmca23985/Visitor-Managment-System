@echo off
echo Starting Visitor Management System...
cd /d "%~dp0"

:: Start the browser in the background after a short delay
start "" http://127.0.0.1:8000

if exist venv\Scripts\python.exe (
    venv\Scripts\python.exe main.py
) else (
    python main.py
)
pause
