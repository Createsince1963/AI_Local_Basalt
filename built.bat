@echo off
rem Builds LocalAIStart.exe (PyInstaller, onefile) into this folder, next to the Claude_*.bat files.
setlocal
set "SRC=%~dp0Local_AI_Start"
set "WORK=%TEMP%\LocalAIStart_build"
set "PY=%USERPROFILE%\AI_Coworker_Claude\Tools_Central\Python\python\python.exe"
if not exist "%PY%" set "PY=D:\@AI Tools\@Runtime\python\python.exe"
if not exist "%PY%" set "PY=%~dp0.venv-gui\Scripts\python.exe"
if not exist "%PY%" echo ERROR: no Python found. Run Start_Local_AI.bat once. & goto fail

"%PY%" -c "import PySide6.QtQuickWidgets, psutil" >nul 2>&1 || (echo ERROR: PySide6 or psutil missing in "%PY%". & goto fail)
"%PY%" -c "import PyInstaller" >nul 2>&1 || "%PY%" -m pip install pyinstaller || goto fail

"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name LocalAIStart ^
  --distpath "%~dp0." --workpath "%WORK%" --specpath "%WORK%" --paths "%SRC%" ^
  --add-data "%SRC%\dashboard.qml;." ^
  --add-data "%SRC%\ExpertsPage.qml;." ^
  --add-data "%SRC%\SlotCard.qml;." ^
  --add-data "%SRC%\SlotsPage.qml;." ^
  --add-data "%SRC%\SlotScene.qml;." ^
  --add-data "%SRC%\ViewBar.qml;." ^
  --add-data "%SRC%\widget.qml;." ^
  --add-data "%SRC%\bind_local.cjs;." ^
  --add-data "%SRC%\TestViews.qml;." ^
  "%SRC%\local_ai_start.py" || goto fail

echo.
echo Done: %~dp0LocalAIStart.exe
pause
exit /b 0

:fail
echo Build failed. Check the messages above.
pause
exit /b 1
