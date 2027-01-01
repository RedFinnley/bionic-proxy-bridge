#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local HTTP proxy bridge -> upstream SOCKS5 proxy (with auth, remote DNS).

Why: Bionic (Electron/Chromium) understands an HTTP proxy + CONNECT
reliably, but Chromium's --proxy-server handling of SOCKS5 credentials
is unreliable across builds, and Bionic's bundled Node (Undici) ignores
HTTP_PROXY/HTTPS_PROXY unless NODE_USE_ENV_PROXY=1 is set (see
start_bionic_via_bridge.bat). This bridge listens on 127.0.0.1 as a
plain HTTP proxy and forwards every connection through the SOCKS5
proxy, doing the SOCKS5 username/password handshake itself and asking
the proxy to resolve DNS (ATYP=domain, i.e. "socks5h" behaviour).

Stdlib only. Launch via start_bionic_via_bridge.bat, or manually:
    python proxy_bridge.py
Then check:  curl -x http://127.0.0.1:<local-port> https://api.ipify.org
It must print the proxy IP, not your real IP.
"""

import socket
import socketserver
import sys
import threading
import time
from urllib.parse import urlparse

# --- configuration ---------------------------------------------------
# <-- REPLACE with your proxy's data (see README, "Configuration"):
UPSTREAM_HOST = "<ip>"          # <-- proxy host, e.g. 203.0.113.10
UPSTREAM_PORT = <port>          # <-- proxy port, e.g. 1080
UPSTREAM_USER = "<login>"       # <-- proxy login
UPSTREAM_PASS = "<password>"    # <-- proxy password
LISTEN_HOST = "127.0.0.1"       # local only, do not change to 0.0.0.0
LISTEN_PORT = <local-port>      # <-- any free local port, e.g. 28080


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# --- SOCKS5 ----------------------------------------------------------
def _recv_exact(sock, n):
    data = b""
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("upstream closed connection")
        data += chunk
    return data


def socks5_connect(host, port):
    """Open an upstream SOCKS5 connection to host:port (remote DNS)."""
    sock = socket.create_connection((UPSTREAM_HOST, UPSTREAM_PORT), timeout=20)
    try:
        # Greeting: VER=5, exactly ONE method: 0x02 user/pass.
        # Some upstream servers silently drop a greeting offering both
        # 0x02 and 0x00 (verified against a real proxy; curl sends only
        # 0x02 when credentials are given and works).
        sock.sendall(b"\x05\x01\x02")
        ver, method = _recv_exact(sock, 2)
        if ver != 5:
            raise ConnectionError(f"bad SOCKS version: {ver}")
        if method == 0xFF:
            raise ConnectionError("upstream refused all auth methods")
        if method == 0x02:
            user = UPSTREAM_USER.encode()
            pw = UPSTREAM_PASS.encode()
            sock.sendall(bytes([1, len(user)]) + user + bytes([len(pw)]) + pw)
            ver, status = _recv_exact(sock, 2)
            if status != 0:
                raise ConnectionError(f"SOCKS5 auth failed (status {status})")
        elif method != 0x00:
            raise ConnectionError(f"unsupported SOCKS5 auth method: {method}")

        # CONNECT with domain name (remote DNS resolution)
        host_b = host.encode("idna")
        req = (bytes([5, 1, 0, 0x03, len(host_b)]) + host_b
               + port.to_bytes(2, "big"))
        sock.sendall(req)
        ver, rep, _rsv, atyp = _recv_exact(sock, 4)
        if atyp == 1:
            _recv_exact(sock, 4)          # IPv4
        elif atyp == 3:
            ln = _recv_exact(sock, 1)[0]
            _recv_exact(sock, ln)         # domain
        elif atyp == 4:
            _recv_exact(sock, 16)         # IPv6
        else:
            raise ConnectionError(f"unknown SOCKS5 ATYP: {atyp}")
        _recv_exact(sock, 2)              # bound port
        if rep != 0:
            raise ConnectionError(f"SOCKS5 connect failed (reply {rep})")
        sock.settimeout(None)
        return sock
    except Exception:
        sock.close()
        raise


# --- relay -----------------------------------------------------------
def _relay(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def _read_header(client):
    """Read until CRLFCRLF. Returns (header_bytes, leftover_bytes)."""
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = client.recv(4096)
        if not chunk:
            raise ConnectionError("client closed before sending request")
        buf += chunk
        if len(buf) > 65536:
            raise ValueError("request header too large")
    head, _, leftover = buf.partition(b"\r\n\r\n")
    return head + b"\r\n\r\n", leftover


def _split_host_port(authority, default_port):
    if authority.startswith("["):  # IPv6 literal
        host, _, rest = authority[1:].partition("]")
        port = int(rest.lstrip(":") or default_port)
        return host, port
    if ":" in authority:
        host, _, port_s = authority.rpartition(":")
        return host, int(port_s or default_port)
    return authority, default_port


class ProxyHandler(socketserver.BaseRequestHandler):
    def handle(self):
        client = self.request
        client.settimeout(60)
        try:
            header, leftover = _read_header(client)
        except Exception as exc:
            log(f"bad request: {exc}")
            return

        lines = header.decode("iso-8859-1").split("\r\n")
        if not lines or not lines[0]:
            return
        parts = lines[0].split(" ")
        if len(parts) < 3:
            return
        method, target, _version = parts[0], parts[1], parts[2]

        try:
            if method == "CONNECT":
                host, port = _split_host_port(target, 443)
                upstream = socks5_connect(host, port)
                client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                if leftover:
                    upstream.sendall(leftover)
                log(f"CONNECT {host}:{port} -> {UPSTREAM_HOST}:{UPSTREAM_PORT}")
            else:
                parsed = urlparse(target)
                if parsed.scheme:
                    host = parsed.hostname
                    port = parsed.port or (443 if parsed.scheme == "https" else 80)
                    # Rewrite absolute-form to origin-form for the server
                    path = parsed.path or "/"
                    if parsed.query:
                        path += "?" + parsed.query
                    lines[0] = f"{method} {path} {_version}"
                    header = ("\r\n".join(lines) + "\r\n").encode("iso-8859-1")
                else:  # origin-form: only sensible for local targets
                    host, port = _split_host_port(
                        lines[1].split(":", 1)[1].strip().split()[0] if len(lines) > 1 and lines[1].lower().startswith("host:") else "127.0.0.1", 80)
                upstream = socks5_connect(host, port)
                log(f"{method} {target} -> {host}:{port}")
                upstream.sendall(header)
                if leftover:
                    upstream.sendall(leftover)
        except Exception as exc:
            log(f"upstream error for {method} {target}: {exc}")
            try:
                client.sendall(
                    b"HTTP/1.1 502 Bad Gateway\r\n"
                    b"Content-Length: 0\r\n\r\n")
            except OSError:
                pass
            return

        client.settimeout(None)
        upstream.settimeout(None)
        t = threading.Thread(target=_relay, args=(client, upstream), daemon=True)
        t.start()
        try:
            _relay(upstream, client)
        finally:
            t.join(timeout=5)
            for s in (client, upstream):
                try:
                    s.close()
                except OSError:
                    pass


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    print("=" * 60)
    print(f"Proxy bridge: http://{LISTEN_HOST}:{LISTEN_PORT}")
    print(f"  -> SOCKS5 {UPSTREAM_HOST}:{UPSTREAM_PORT} (auth, remote DNS)")
    print("Keep this window open while Bionic runs.")
    print("=" * 60, flush=True)
    with Server((LISTEN_HOST, LISTEN_PORT), ProxyHandler) as srv:
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
