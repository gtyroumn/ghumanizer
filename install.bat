@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
echo.
echo Done. Start the app with run.bat
pause
