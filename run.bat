@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py -3"
) else (
    set "PY=python"
)
echo Installing libraries (first run only takes a while)...
%PY% -m pip install -r requirements.txt
echo.
echo Starting Alt Snap Answer. Tap Alt at corner 1, move, tap Alt at corner 2.
echo Esc cancels / closes answer. F10 quits. Keep this window open.
%PY% alt_snap_answer.py
pause
