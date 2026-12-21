@echo off
rem Start Explainer Studio on http://127.0.0.1:8765 and open the browser. Ctrl+C to stop.
cd /d "%~dp0"
rem Blueprint renders need LaTeX (MiKTeX) on PATH.
set "PATH=%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64;%PATH%"
if not exist ".venv\Scripts\python.exe" (
  echo No .venv found in %~dp0. See README.md, "Explainer Studio", for setup.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m studio
if errorlevel 1 pause
