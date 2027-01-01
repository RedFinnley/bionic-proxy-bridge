# bionic-proxy-bridge

Route [LM Studio Bionic](https://lmstudio.ai) (Electron / Node.js) through an
**authenticated SOCKS5 proxy** — including its Node-side MCP clients — via a
small local HTTP proxy bridge. No Proxifier, no system-wide proxy changes.

Built for the common case where Bionic has no built-in proxy setting, and
remote MCP servers such as `https://api.githubcopilot.com/mcp/` answer
**403** from your direct (e.g. region-blocked) IP but work fine through a
proxy.

## How it works

```
Bionic (Chromium + Node/Undici)
        |  HTTP proxy, http://127.0.0.1:<local-port>
        v
proxy_bridge.py  (Python 3, stdlib only)
        |  SOCKS5 with username/password, remote DNS
        v
<ip>:<port>  ->  the internet
```

Two quirks this kit handles, both verified against a real SOCKS5 proxy:

- Bionic's bundled **Node v24 (Undici) ignores `HTTP_PROXY`/`HTTPS_PROXY`
  by default** — the launchers set `NODE_USE_ENV_PROXY=1` so MCP traffic
  actually goes through the bridge.
- Undici **crashes on `socks5h://` proxy URLs** (only `http:`/`https:`
  proxy URLs are accepted). The bridge exists precisely to present an
  HTTP proxy to Bionic while speaking SOCKS5 upstream.

## Requirements

- Windows 10/11, LM Studio Bionic installed (default path
  `%LOCALAPPDATA%\Programs\Bionic\Bionic.exe`)
- Python 3.10+ (`python` on PATH) — only for the bridge launcher
- A SOCKS5 proxy with username/password (an HTTP-only proxy needs no
  bridge: use `--proxy-server="http://<ip>:<port>"` directly)

## Configuration — what goes where

Replace every placeholder; there are only two places that matter:

| Placeholder | Where | What to put |
|---|---|---|
| `<ip>` / `<port>` | `proxy_bridge.py` → `UPSTREAM_HOST` / `UPSTREAM_PORT` | Your proxy host and port |
| `<login>` / `<password>` | `proxy_bridge.py` → `UPSTREAM_USER` / `UPSTREAM_PASS` | Your proxy credentials |
| `<local-port>` | `proxy_bridge.py` → `LISTEN_PORT`, both `*.bat`, `github-mcp-local.example.json` | Any free local port, e.g. `28080`. **Use the same value everywhere.** |
| `<ip>` / `<port>` | `start_bionic_proxy.bat` (direct variant only) | Your proxy host and port |

> **Security:** the bridge file contains your proxy password in plain text.
> Keep the repo clone private to your machine, never commit a filled-in
> copy, and rotate the password if a screenshot or archive of it leaked.

## Quick start (recommended: bridge)

1. Edit `proxy_bridge.py` — fill in `UPSTREAM_*` and `LISTEN_PORT`.
2. **Fully close Bionic**, including the tray icon. Launching while an
   instance is already running just focuses it and the new proxy
   settings are ignored.
3. Double-click **`start_bionic_via_bridge.bat`**. A minimized
   "Bionic proxy bridge" window stays open — don't close it while
   Bionic runs; close it afterwards.
4. Test: `test_proxy.bat` — lines `[2]` and `[3]` must print your
   proxy's IP. In the bridge window, a successful GitHub MCP reconnect
   shows `CONNECT api.githubcopilot.com:443`.

## Direct variant (no Python)

`start_bionic_proxy.bat` forces Chromium through
`socks5h://<ip>:<port>`. It does **not** cover Node/MCP traffic (see
above), so remote MCP servers still go direct. Use it only if you don't
need MCP servers behind the proxy.

## GitHub MCP returning 403?

With the bridge launcher, the fix is already in place
(`NODE_USE_ENV_PROXY=1`). If you still get 403, check that the bridge
window is open and that Bionic was fully closed before launching.
If you get **401** instead, that's not a proxy problem — your GitHub
token is invalid or expired.

Fallback (verified): a local GitHub MCP server talking to
`api.github.com` instead of `api.githubcopilot.com` — see
`github-mcp-local.example.json`.

## Files

| File | Purpose |
|---|---|
| `proxy_bridge.py` | HTTP → SOCKS5 bridge (stdlib only) |
| `start_bionic_via_bridge.bat` | Recommended launcher |
| `start_bionic_proxy.bat` | Direct `--proxy-server` launcher |
| `test_proxy.bat` | Verify direct vs proxied egress IP |
| `github-mcp-local.example.json` | Local GitHub MCP server fallback config |
| `list_github_tools.py` | Read-only probe listing remote MCP tools |
| `AGENT_PROMPT.md` | Prompt used to create this project from a working setup |

## License

MIT — see [LICENSE](LICENSE).
