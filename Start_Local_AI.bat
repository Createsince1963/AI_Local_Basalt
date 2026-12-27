@echo off
rem Starts the Local AI Start GUI (needs PySide6 + psutil).
rem Order: WinPython in Tools_Central, shared runtime on D:, then a local venv in .venv-gui (created on first start).
setlocal
set "PY=%USERPROFILE%\AI_Coworker_Claude\Tools_Central\Python\python\python.exe"
set "PYW=%USERPROFILE%\AI_Coworker_Claude\Tools_Central\Python\python\pythonw.exe"
"%PY%" -c "import PySide6.QtQuickWidgets, psutil" >nul 2>&1 && goto run

set "PY=D:\@AI Tools\@Runtime\python\python.exe"
set "PYW=D:\@AI Tools\@Runtime\python\pythonw.exe"
"%PY%" -c "import PySide6, psutil" >nul 2>&1 && goto run

set "PY=%~dp0.venv-gui\Scripts\python.exe"
set "PYW=%~dp0.venv-gui\Scripts\pythonw.exe"
"%PY%" -c "import PySide6, psutil" >nul 2>&1 && goto run

echo First start: creating a local Python environment with PySide6 and psutil ...
set "BASEPY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%BASEPY%" set "BASEPY=python"
if not exist "%PY%" "%BASEPY%" -m venv "%~dp0.venv-gui" || goto fail
"%PY%" -m pip install PySide6 psutil || goto fail

:run
start "" "%PYW%" "%~dp0Local_AI_Start\local_ai_start.py"
exit /b 0

:fail
echo Setup failed. Check the messages above (Python 3.12 and internet access are required).
pause
exit /b 1
