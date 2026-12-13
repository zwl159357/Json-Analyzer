@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python -m PyInstaller --noconfirm --onefile --windowed --name JsonAnalyzer --hidden-import openpyxl Json_GUI.py
pause
