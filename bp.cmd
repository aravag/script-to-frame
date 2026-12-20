@echo off
rem Run the Blueprint CLI from anywhere: bp check videos/softmax
set "PATH=%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64;%PATH%"
pushd "%~dp0"
"%~dp0.venv\Scripts\blueprint.exe" %*
set "RC=%ERRORLEVEL%"
popd
exit /b %RC%
