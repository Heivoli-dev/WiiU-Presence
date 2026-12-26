@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -c "import pypresence" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
ipconfig | findstr IPv4
.venv\Scripts\python.exe terminal.py %*
pause
exit /b
:failed
echo Verifie que Python 3 est installe sur ce PC.
pause
