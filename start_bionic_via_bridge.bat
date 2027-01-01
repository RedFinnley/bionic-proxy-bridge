@echo off
REM ============================================================
REM  LM Studio Bionic via LOCAL HTTP proxy bridge -> SOCKS5
REM  (recommended / most reliable option)
REM
REM  The bridge (proxy_bridge.py, Python stdlib only) listens on
REM  http://127.0.0.1:<local-port> and forwards through your SOCKS5
REM  proxy (<ip>:<port>) with login/password and remote DNS.
REM  Configure the upstream proxy in proxy_bridge.py first.
REM
REM  IMPORTANT: fully close Bionic first (also from the tray).
REM  A minimized "Bionic proxy bridge" window will stay open -
REM  close it after Bionic exits.
REM ============================================================
set "SCRIPT_DIR=%~dp0"
start "Bionic proxy bridge" /min python "%SCRIPT_DIR%proxy_bridge.py"
timeout /t 2 /nobreak >nul

set "LOCAL_PROXY=http://127.0.0.1:<local-port>"
set "HTTP_PROXY=%LOCAL_PROXY%"
set "HTTPS_PROXY=%LOCAL_PROXY%"
set "ALL_PROXY=%LOCAL_PROXY%"
set "http_proxy=%LOCAL_PROXY%"
set "https_proxy=%LOCAL_PROXY%"
set "all_proxy=%LOCAL_PROXY%"
set "NO_PROXY=127.0.0.1,localhost,::1"
set "no_proxy=127.0.0.1,localhost,::1"
REM KEY FIX for remote MCP servers (e.g. api.githubcopilot.com -> 403 direct):
REM Bionic bundles Node v24, whose Undici fetch IGNORES *_PROXY by default.
REM NODE_USE_ENV_PROXY=1 makes it honour HTTP_PROXY/HTTPS_PROXY above.
REM Do NOT use socks5h:// here - Undici only accepts http:/https: proxy URLs.
set "NODE_USE_ENV_PROXY=1"

start "" "%LOCALAPPDATA%\Programs\Bionic\Bionic.exe" --proxy-server="http://127.0.0.1:<local-port>" --proxy-bypass-list="127.0.0.1;localhost;<local>"
exit /b 0
