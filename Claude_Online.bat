@echo off
rem Claude Code with Anthropic's online models (your normal claude.ai login).
rem Usage: Claude_Online.bat [project folder]
setlocal
title Claude Code - ONLINE

set "ROOT=D:\@AI Tools\"
if not exist "%ROOT%AI_CLI\Claude.bat" echo ERROR: %ROOT%AI_CLI\Claude.bat not found. & pause & exit /b 1
rem Remove any local-model overrides inherited from the calling environment.
for %%V in (ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY ANTHROPIC_MODEL ANTHROPIC_SMALL_FAST_MODEL ANTHROPIC_DEFAULT_OPUS_MODEL ANTHROPIC_DEFAULT_SONNET_MODEL ANTHROPIC_DEFAULT_HAIKU_MODEL CLAUDE_CODE_MAX_CONTEXT_TOKENS CLAUDE_CODE_MAX_OUTPUT_TOKENS CLAUDE_CODE_EFFORT_LEVEL) do set "%%V="

if not "%~1"=="" (
  cd /d "%~1"
) else (
  if not exist "%~dp0Workspace" mkdir "%~dp0Workspace"
  cd /d "%~dp0Workspace"
)
call "%ROOT%AI_CLI\Claude.bat" --profile Claude_protable --new
exit /b %ERRORLEVEL%
