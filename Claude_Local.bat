@echo off
rem Claude Code with the local model: starts Strata if needed, then runs Claude Code against it.
rem Usage: Claude_Local.bat [project folder]   (a folder can also be dragged onto this file)
setlocal
title Claude Code - LOCAL (Strata)

set "ROOT=D:\@AI Tools\"
if not exist "%ROOT%AI_CLI\Claude.bat" echo ERROR: %ROOT%AI_CLI\Claude.bat not found. & pause & exit /b 1
set "PORT=8080"
set "URL=http://127.0.0.1:%PORT%"
set "MODEL=qwen4-35b-a3b-compact"
rem The start window passes the model name from the Strata run config.
if defined LOCALAI_MODEL set "MODEL=%LOCALAI_MODEL%"

call :healthy
if not errorlevel 1 goto ready

netstat -ano | findstr /c:"127.0.0.1:%PORT% " | findstr /c:"LISTENING" >nul
if not errorlevel 1 goto wait
if not exist "%ROOT%Strata\start_strata_server.bat" echo ERROR: Strata\start_strata_server.bat not found. & goto fail
echo Starting the Strata server in its own window ...
start "Strata server" cmd /c ""%ROOT%Strata\start_strata_server.bat""

:wait
echo Waiting for the model to load (up to 10 minutes) ...
set /a TRIES=0
:loop
call :healthy
if not errorlevel 1 goto ready
set /a TRIES+=1
if %TRIES% geq 120 echo ERROR: Strata is not ready. Check the server window. & goto fail
timeout /t 5 /nobreak >nul
goto loop

:ready
rem Values as Strata's own "connect claude-code" adapter sets them; context matches --max-context in the run config.
set "ANTHROPIC_BASE_URL=%URL%"
set "ANTHROPIC_AUTH_TOKEN=local-no-key-needed"
set "ANTHROPIC_API_KEY="
set "ANTHROPIC_MODEL=%MODEL%"
set "ANTHROPIC_SMALL_FAST_MODEL=%MODEL%"
set "ANTHROPIC_DEFAULT_OPUS_MODEL=%MODEL%"
set "ANTHROPIC_DEFAULT_SONNET_MODEL=%MODEL%"
set "ANTHROPIC_DEFAULT_HAIKU_MODEL=%MODEL%"
set "CLAUDE_CODE_MAX_CONTEXT_TOKENS=131072"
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
call "%ROOT%AI_CLI\Claude.bat" --profile Claude_protable --new
exit /b %ERRORLEVEL%

:healthy
powershell -NoProfile -Command "try { $h = Invoke-RestMethod -TimeoutSec 3 '%URL%/health'; if ($h.service -eq 'strata' -and $h.loaded) { exit 0 } } catch {}; exit 1"
exit /b %ERRORLEVEL%

:fail
pause
exit /b 1
