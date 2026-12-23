@echo off
cd /d "%~dp0"
set /p SERIES=Series name, exactly as on start.gg: 
if "%SERIES%"=="" exit /b 1
python -m pip install -r requirements.txt
python start.py "%SERIES%"
pause
