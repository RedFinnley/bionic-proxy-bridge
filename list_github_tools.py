#!/usr/bin/env python3
"""Read-only probe: list tools of the remote GitHub MCP server.

Reads the bearer token from the LM Studio/Bionic MCP config
(%USERPROFILE%\\.lmstudio\\apps\\bionic\\.internal\\ng-mcp.json)
WITHOUT printing it, talks streamable-HTTP MCP (initialize ->
tools/list) through the local proxy bridge (HTTP_PROXY env, set when
Bionic was launched via start_bionic_via_bridge.bat), and prints only
tool names + descriptions. No GitHub API mutations, no token output.
"""
import json
import os
import sys
import urllib.error
import urllib.request

URL = "https://api.githubcopilot.com/mcp/"
CONFIG = os.path.join(os.environ["USERPROFILE"], ".lmstudio", "apps",
                      "bionic", ".internal", "ng-mcp.json")


def load_token():
    with open(CONFIG, encoding="utf-8") as fh:
        cfg = json.load(fh)
    for srv in cfg.get("servers", []):
        if srv.get("name") == "GitHub":
            return srv["connection"]["auth"]["token"]
    raise SystemExit("GitHub server not found in config")


def parse_body(raw):
    """MCP streamable-HTTP replies as JSON or as SSE 'data: ...' lines."""
    text = raw.decode("utf-8", "replace").strip()
    if text.startswith("{"):
        return json.loads(text)
    for line in text.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:].strip())
    raise ValueError(f"unparsable response: {text[:200]!r}")


def post(payload, token, session_id=None):
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
                                 method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    if session_id:
        req.add_header("Mcp-Session-Id", session_id)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            # notifications get an empty 202 response - no JSON body
            return (parse_body(raw) if raw.strip() else None), resp.headers
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code}: {exc.read().decode()[:300]}")


def main():
    token = load_token()
    init, headers = post({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                   "clientInfo": {"name": "tool-list-probe", "version": "1.0"}},
    }, token)
    session_id = headers.get("Mcp-Session-Id")
    print(f"server: {init['result']['serverInfo']['name']} "
          f"{init['result']['serverInfo']['version']}")
    post({"jsonrpc": "2.0", "method": "notifications/initialized"}, token, session_id)
    resp, _ = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list",
                    "params": {}}, token, session_id)
    tools = resp["result"]["tools"]
    print(f"\n{len(tools)} tools:\n")
    for i, t in enumerate(tools, 1):
        desc = (t.get("description") or "").split(".")[0]
        print(f"{i:2}. {t['name']} — {desc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
