@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "UV_NO_ENV_FILE=1"
set "PATH=%PATH%;%USERPROFILE%\.local\bin;%APPDATA%\npm"
where uv.exe >nul 2>&1 || goto missing
echo AgentQA - Dang khoi dong...
uv run --locked python -u -m tools.start_demo %*
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" if "%~1"=="" pause
exit /b %rc%
:missing
echo Khong tim thay uv.exe. Cai uv va mo lai file nay.
popd
pause
exit /b 1
