@echo off
cd /d "%~dp0"
echo Installing libraries (first run only takes a while)...
python -m pip install -r requirements.txt
echo.
echo Starting Alt Snap Answer. Tap Alt at corner 1, move, tap Alt at corner 2.
echo Esc cancels / closes answer. F10 quits. Keep this window open.
python alt_snap_answer.py
pause
