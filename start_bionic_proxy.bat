@echo off
REM ============================================================
REM  LM Studio Bionic via SOCKS5 proxy (direct, no extra tools)
REM  WARNING: this only forces Chromium via --proxy-server.
REM  Remote MCP servers (Node/Undici) will still go DIRECT,
REM  because Undici does not accept socks5h:// in *_PROXY
REM  (it crashes at startup with UND_ERR_INVALID_ARG).
REM  For GitHub MCP / remote MCP use start_bionic_via_bridge.bat.
REM
REM  IMPORTANT: fully close Bionic first (also from the tray).
REM  Replace <ip> and <port> below with your proxy's data.
REM ============================================================
set "NO_PROXY=127.0.0.1,localhost,::1"
set "no_proxy=127.0.0.1,localhost,::1"

start "" "%LOCALAPPDATA%\Programs\Bionic\Bionic.exe" --proxy-server="socks5h://<ip>:<port>" --proxy-bypass-list="127.0.0.1;localhost;<local>"
exit /b 0
