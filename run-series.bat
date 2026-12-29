@echo off
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
  echo Python isn't installed, or this can't find it. Get it at https://www.python.org/downloads/
  echo Tick "Add python.exe to PATH" in its installer, then open this again.
  pause
  exit /b 1
)
set /p SERIES=Series name, exactly as on start.gg: 
if "%SERIES%"=="" exit /b 1
python -m pip install -r requirements.txt
python start.py "%SERIES%"
pause
