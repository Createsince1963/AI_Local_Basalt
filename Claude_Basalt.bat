@echo off
rem Claude Code with a local model on Basalt: starts the server if needed, then runs Claude Code against it.
rem Usage: Claude_Basalt.bat [project folder]   (a folder can also be dragged onto this file)
setlocal
title Claude Code - LOCAL (Basalt)

set "BASALT=%~dp0Basalt"
set "TOOLS=D:\@AI Tools"
set "PORT=8081"
set "URL=http://127.0.0.1:%PORT%"
set "MODEL=qwen4"
rem The start window passes the chosen model (qwen4, gemma4, inkling2, glimmer25, glimmer20).
if defined LOCALAI_MODEL set "MODEL=%LOCALAI_MODEL%"

call :healthy
if not errorlevel 1 goto ready

if not exist "%BASALT%\bin\basalt.exe" echo ERROR: Basalt is not installed. Run Basalt\Setup_Basalt.bat first. & goto fail
netstat -ano | findstr /c:"127.0.0.1:8080 " | findstr /c:"LISTENING" >nul
if not errorlevel 1 echo ERROR: Port 8080 is in use, probably by Strata. Close it first, both models do not fit on the GPU. & goto fail
netstat -ano | findstr /c:"127.0.0.1:%PORT% " | findstr /c:"LISTENING" >nul
if not errorlevel 1 goto wait
echo Starting the Basalt server in its own window ...
start "Basalt server" /d "%BASALT%" cmd /k "bin\basalt.exe serve --config basalt_config.json"

:wait
echo Waiting for the model to load (up to 10 minutes) ...
set /a TRIES=0
:loop
call :healthy
if not errorlevel 1 goto ready
set /a TRIES+=1
if %TRIES% geq 120 echo ERROR: Basalt is not ready. Check the server window. & goto fail
timeout /t 5 /nobreak >nul
goto loop

:ready
set "ANTHROPIC_BASE_URL=%URL%"
set "ANTHROPIC_AUTH_TOKEN=local-no-key-needed"
set "ANTHROPIC_API_KEY="
set "ANTHROPIC_MODEL=%MODEL%"
set "ANTHROPIC_SMALL_FAST_MODEL=%MODEL%"
set "ANTHROPIC_DEFAULT_OPUS_MODEL=%MODEL%"
set "ANTHROPIC_DEFAULT_SONNET_MODEL=%MODEL%"
set "ANTHROPIC_DEFAULT_HAIKU_MODEL=%MODEL%"
set "CLAUDE_CODE_MAX_CONTEXT_TOKENS=131072"
rem Muse Glimmer only fits the 12 GB card with a 64K context (basalt_config.json).
if /i "%MODEL:~0,7%"=="glimmer" set "CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536"
set "CLAUDE_CODE_MAX_OUTPUT_TOKENS=16384"
set "CLAUDE_CODE_EFFORT_LEVEL=medium"
set "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"
set "DISABLE_AUTOUPDATER=1"
set "DISABLE_TELEMETRY=1"

if not "%~1"=="" (
  cd /d "%~1"
) else (
  if not exist "%~dp0Workspace" mkdir "%~dp0Workspace"
  cd /d "%~dp0Workspace"
)
call "%TOOLS%\AI_CLI\Claude.bat" --profile Claude_protable --new
exit /b %ERRORLEVEL%

:healthy
powershell -NoProfile -Command "try { $h = Invoke-RestMethod -TimeoutSec 3 '%URL%/health'; if ($h.loaded) { exit 0 } } catch {}; exit 1"
exit /b %ERRORLEVEL%

:fail
pause
exit /b 1
