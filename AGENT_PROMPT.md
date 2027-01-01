# AGENT PROMPT — create the public `bionic-proxy-bridge` GitHub project

> **If you are picking this task up after a context reset: STOP and read this
> whole file first. Do not improvise names, structure, or credentials.**
> Execute exactly the steps below, in order. The goal is a *sanitized,
> reusable, public* template of the proxy setup that was built for one
> user, published as a new GitHub repository via the GitHub MCP server.

## 1. Goal

Publish a new **public** GitHub repository named **`bionic-proxy-bridge`**
owned by the authenticated user (verify with `get_me` first) containing
the LM Studio Bionic SOCKS5 proxy-bypass kit, with **all personal data
removed**. A human should be able to clone it, fill in their own proxy
credentials in exactly two places, and run it.

## 2. Hard rules — sanitization (no exceptions)

- **Never** include any of the original user's real values in any file,
  tool call, commit message, or description:
  - proxy IP, proxy port, proxy login, proxy password;
  - Windows username, absolute user-specific paths
    (`C:\Users\<name>\...` → use `%LOCALAPPDATA%` / `%USERPROFILE%`);
  - GitHub PATs, tokens, avatar URLs, or account IDs.
  - The original local bridge port is also replaced by a placeholder
    (it was one arbitrary choice, not a constant).
- Use placeholders, each explained where it appears:
  - `<ip>` — proxy host, `<port>` — proxy port, `<login>`, `<password>`
  - `<ip>:<port>` — combined host:port
  - `<local-port>` — port of the local HTTP bridge (pick any free
    local port when *you* deploy it locally; in published files keep
    the placeholder)
  - `<path-to-Bionic.exe>` where a literal path is unavoidable
    (prefer `%LOCALAPPDATA%\Programs\Bionic\Bionic.exe` instead)
  - `<your-name>`, `YOUR_TOKEN_HERE`, `owner/repo` for examples
- Before every upload, grep the local staging folder for the forbidden
  strings from the original setup: the proxy IP/login/password, the
  Windows username, the GitHub login, and any PAT-looking token.
  If anything matches, fix it first.
- The only token-like text allowed is the literal placeholder
  `YOUR_TOKEN_HERE` (in `github-mcp-local.example.json`).

## 3. Technical facts (already proven — do not re-litigate)

1. The upstream proxy is **SOCKS5 only** with username/password auth.
   `http://<login>:<password>@<ip>:<port>` does **not** work.
2. Bionic is Electron; its bundled Node is **v24** (Undici fetch).
   Undici **ignores `HTTP_PROXY`/`HTTPS_PROXY` by default** and
   **crashes at startup** on `socks5h://` proxy URLs
   (`UND_ERR_INVALID_ARG` — only `http:`/`https:` proxy URLs allowed).
   Fix: `NODE_USE_ENV_PROXY=1` + HTTP proxy env vars.
3. `api.githubcopilot.com/mcp/` returns **403** from a region-blocked
   (Russian) IP and **401** (normal) via the proxy. `api.github.com`
   works either way. This is why the bridge matters for remote MCP.
4. The upstream SOCKS5 server **silently drops a greeting offering both
   auth methods** (`0x02` + `0x00`); send exactly one method: `0x02`.
   Request remote DNS (ATYP=domain, i.e. `socks5h` behaviour).
5. Local bridge = Python 3 stdlib only, listens on
   `127.0.0.1:<local-port>` as an HTTP proxy, handles `CONNECT` and
   plain HTTP, forwards via SOCKS5 with auth. Verified end-to-end.
6. `127.0.0.1` / `localhost` must bypass the proxy (`NO_PROXY`,
   `--proxy-bypass-list`) so the local model server is unaffected.

## 4. Deliverables (local staging folder `bionic-proxy-github/`)

| File | Content |
|---|---|
| `README.md` | Project title, one-paragraph description, badges-free, sections: Problem, How it works, Quick start (bridge = recommended), Direct variant (with Undici warning), GitHub MCP 403 fix, Files, Security, License. All placeholders. |
| `proxy_bridge.py` | Stdlib-only HTTP→SOCKS5 bridge. Config block at the top with placeholders + `# <-- replace` comments. Single-method `0x02` greeting, remote DNS, CONNECT + plain HTTP, threaded relay. |
| `start_bionic_via_bridge.bat` | Starts bridge minimized, sets `HTTP(S)_PROXY=http://127.0.0.1:<local-port>`, `NO_PROXY`, **`NODE_USE_ENV_PROXY=1`**, launches `%LOCALAPPDATA%\Programs\Bionic\Bionic.exe` with `--proxy-server="http://127.0.0.1:<local-port>"`. |
| `start_bionic_proxy.bat` | Direct variant: `--proxy-server="socks5h://<ip>:<port>"`, **no** `socks5h://` in `*_PROXY` env vars (Undici crash), prominent warning that remote MCP will still go direct. |
| `test_proxy.bat` | `curl` checks: direct vs `socks5h` vs local bridge, placeholders only. |
| `github-mcp-local.example.json` | stdio MCP config for local GitHub server via `npx`, token `YOUR_TOKEN_HERE`, proxy env placeholders. |
| `list_github_tools.py` | Read-only probe: reads token from `%USERPROFILE%\.lmstudio\apps\bionic\.internal\ng-mcp.json` without printing it, lists MCP tools. |
| `LICENSE` | MIT template, `Copyright (c) 2026 <your-name>`. |
| `.gitignore` | `__pycache__/`, `*.pyc`, `*.log`, `.venv/`. |
| `AGENT_PROMPT.md` | This file. |

## 5. Execution steps (via GitHub MCP tools only)

1. `get_me` — confirm the authenticated user.
2. `search_repositories` for `user:<login> bionic-proxy-bridge` — if a
   repo with that name already exists, **stop and report**; do not
   overwrite someone's repo.
3. `create_repository`: `name="bionic-proxy-bridge"`, `private=false`,
   `autoInit=true`, description:
   *"Route LM Studio Bionic (Electron/Node) through an authenticated SOCKS5 proxy via a local HTTP bridge — fixes 403s from region-blocked APIs (e.g. api.githubcopilot.com). No Proxifier needed."*
4. Upload the staging files with `push_files` (one commit, message
   `"Initial release: SOCKS5 proxy bridge for LM Studio Bionic"`).
   If `push_files` rejects the file set (size/type), fall back to
   `create_or_update_file` per file, fetching `sha` first for updates.
   **Never upload a file that has not passed the sanitization grep.**
5. Verify: `get_file_contents` on the repo root and `list_commits`
   (1 commit). Report the repo URL, file list, and the fact that no
   secrets were uploaded.
6. Do **not** create branches, PRs, issues, or delete anything. Do
   **not** test-write with a real commit to the user's existing repos.

## 6. If something fails

- `create_repository` → 403 (verified 2027-01-01): fine-grained PATs
  (`github_pat_...`) **cannot create repositories at all** — this is
  a GitHub platform limitation, not a missing permission, and it
  cannot be fixed by editing the token. Do not retry with a different
  tool and do not ask the user to "grant" it. Instead ask the user to
  create an **empty** repository named `bionic-proxy-bridge` manually
  in the GitHub web UI (public, **no** README / .gitignore / license
  ticked), then continue at step 4 (`push_files`).
- `push_files` → 403 `Resource not accessible by personal access
  token` on `PUT .../contents/...` (verified 2027-01-01): fine-grained
  PATs are bound to a *selected list of repositories*. A repo created
  manually after the token was issued is not in that list. Ask the user
  to add this repo to the token (Developer settings → Personal access
  tokens → the token → Resource access → Repositories) and set
  **Contents: Write**. Then retry `push_files` once. Do not retry
  blindly, do not test-write to the user's other repos, and do not
  fall back to local `git push`.
- Never fall back to `git push` from the local machine, and never paste
  the user's real proxy credentials into a public file "temporarily".
