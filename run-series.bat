@echo off
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
  echo Python isn't installed, or this can't find it. Get it at https://www.python.org/downloads/
  echo If its installer has an "Add python.exe to PATH" box, tick it. Then open this again.
  pause
  exit /b 1
)
python -m pip install -q -r requirements.txt
python start.py
pause
