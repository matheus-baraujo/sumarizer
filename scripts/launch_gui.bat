@echo off
setlocal EnableDelayedExpansion

REM Resolve project root (parent of scripts/)
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
cd /d "%ROOT%"

set "VENV_PY=%ROOT%\.venv\Scripts\python.exe"
set "EXITCODE=0"

if exist "%VENV_PY%" (
  "%VENV_PY%" -m sumarizer.main
  set "EXITCODE=!ERRORLEVEL!"
  goto :after_run
)

where py >nul 2>&1
if !ERRORLEVEL! equ 0 (
  py -3.12 -m sumarizer.main
  set "EXITCODE=!ERRORLEVEL!"
  goto :after_run
)

where python >nul 2>&1
if !ERRORLEVEL! equ 0 (
  python -m sumarizer.main
  set "EXITCODE=!ERRORLEVEL!"
  goto :after_run
)

echo [Sumarizer] No Python found.
echo Create a venv first:
echo   py -3.12 -m venv .venv
echo   .venv\Scripts\activate
echo   pip install -e .
set "EXITCODE=1"

:after_run
if not "!EXITCODE!"=="0" (
  echo.
  echo [Sumarizer] Launch failed ^(exit !EXITCODE!^).
  pause
  exit /b !EXITCODE!
)
exit /b 0
