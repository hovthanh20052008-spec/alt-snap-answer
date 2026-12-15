@echo off
cd /d "%~dp0"
where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw -3 alt_snap_answer.py
) else (
    start "" pythonw alt_snap_answer.py
)
