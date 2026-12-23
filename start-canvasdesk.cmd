@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "UV_NO_ENV_FILE=1"
set "PATH=%PATH%;%USERPROFILE%\.local\bin;%APPDATA%\npm"
where uv.exe >nul 2>&1 || goto missing
uv run --locked python tools/start_fixture_servers.py --app canvasdesk %*
set "rc=%errorlevel%"
popd
exit /b %rc%
:missing
echo Khong tim thay uv.exe. Cai uv va mo lai file nay.
popd
exit /b 1
