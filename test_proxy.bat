@echo off
REM Check which path actually returns the proxy IP.
REM Replace <login>, <password>, <ip>, <port> and <local-port> first.
REM Direct must print your real IP, proxied lines must print the proxy IP.
echo [1] direct:
curl -s --max-time 15 https://api.ipify.org & echo(
echo [2] socks5h (remote DNS):
curl -s --max-time 20 --socks5-hostname "<login>:<password>@<ip>:<port>" https://api.ipify.org & echo(
echo [3] via local bridge http://127.0.0.1:<local-port> (bridge must be running):
curl -s --max-time 20 -x http://127.0.0.1:<local-port> https://api.ipify.org & echo(
echo Done.
pause
