#!/usr/bin/env python3
"""Reverse proxy: pgweb di 8082, tapi wajib auth dulu. Login sekali = session cookie."""
import os, secrets, hashlib, base64
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import urllib.request, urllib.error

PROXY_TARGET = "http://127.0.0.1:8082"
LISTEN_PORT = 8081
COOKIE_NAME = "pgbank_session"
SESSIONS = {}

# Credentials (hardcoded; for personal use only)
USERS = {
    "aril": hashlib.sha256("aril123".encode()).hexdigest(),
}

def check_creds(u, p):
    if u not in USERS:
        return False
    return USERS[u] == hashlib.sha256(p.encode()).hexdigest()


def login_page(msg=""):
    return f"""<!DOCTYPE html><html><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ContentBank DB — Login</title>
<style>
body{{background:#06060f;color:#fff;font-family:system-ui;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}}
.box{{background:#0c0c1d;padding:40px;border-radius:12px;border:1px solid #1a1a35;width:340px;box-shadow:0 20px 60px rgba(0,0,0,0.5)}}
h1{{margin:0 0 8px;font-size:22px}}
p{{color:#888;margin:0 0 24px;font-size:13px}}
input{{width:100%;padding:12px;margin-bottom:12px;background:#06060f;border:1px solid #1a1a35;color:#fff;border-radius:6px;box-sizing:border-box;font-size:14px}}
input:focus{{outline:none;border-color:#3b82f6}}
button{{width:100%;padding:12px;background:#3b82f6;color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:14px;font-weight:600}}
button:hover{{background:#2563eb}}
.err{{color:#ef4444;font-size:12px;margin-bottom:12px}}
</style></head><body>
<div class="box">
<h1>🐯 ContentBank DB</h1>
<p>PostgreSQL Browser — login dulu</p>
{"<div class='err'>" + msg + "</div>" if msg else ""}
<form method="POST" action="/login">
<input name="user" placeholder="Username" autofocus required>
<input name="pass" type="password" placeholder="Password" required>
<button>Login</button>
</form>
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a, **k): pass

    def is_authed(self):
        cookie = self.headers.get("Cookie", "")
        for part in cookie.split(";"):
            if part.strip().startswith(COOKIE_NAME + "="):
                tok = part.split("=", 1)[1].strip()
                return tok in SESSIONS
        return False

    def proxy_request(self):
        """Forward to pgweb. Strip cookies that don't belong to us."""
        url = PROXY_TARGET + self.path
        body = None
        clen = self.headers.get("Content-Length")
        if clen:
            body = self.rfile.read(int(clen))
        req = urllib.request.Request(url, data=body, method=self.command)
        # Forward select headers
        for h in ("Accept", "Content-Type", "X-Requested-With"):
            if h in self.headers:
                req.add_header(h, self.headers[h])
        try:
            resp = urllib.request.urlopen(req, timeout=30)
            data = resp.read()
            self.send_response(resp.status)
            for h, v in resp.headers.items():
                if h.lower() in ("transfer-encoding", "connection"):
                    continue
                self.send_header(h, v)
            self.end_headers()
            self.wfile.write(data)
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            for h, v in e.headers.items():
                if h.lower() in ("transfer-encoding", "connection"):
                    continue
                self.send_header(h, v)
            self.end_headers()
            self.wfile.write(e.read())
        except Exception as e:
            self.send_error(502, f"Proxy error: {e}")

    def do_HEAD(self):
        if self.is_authed():
            return self.proxy_request()
        self.send_response(401)
        self.end_headers()

    def do_GET(self):
        if self.path == "/logout":
            cookie = self.headers.get("Cookie", "")
            for part in cookie.split(";"):
                if part.strip().startswith(COOKIE_NAME + "="):
                    tok = part.split("=", 1)[1].strip()
                    SESSIONS.pop(tok, None)
            self.send_response(302)
            self.send_header("Location", "/login")
            self.send_header("Set-Cookie", f"{COOKIE_NAME}=; Path=/; Max-Age=0")
            self.end_headers()
            return
        if self.is_authed():
            return self.proxy_request()
        if self.path == "/login":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(login_page().encode())
            return
        self.send_response(302)
        self.send_header("Location", "/login")
        self.end_headers()

    def do_POST(self):
        if self.path == "/login":
            clen = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(clen).decode()
            from urllib.parse import parse_qs
            form = parse_qs(body)
            user = form.get("user", [""])[0]
            pw = form.get("pass", [""])[0]
            if check_creds(user, pw):
                tok = secrets.token_urlsafe(32)
                SESSIONS[tok] = user
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Set-Cookie", f"{COOKIE_NAME}={tok}; Path=/; HttpOnly; SameSite=Strict")
                self.end_headers()
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(login_page("Login gagal, coba lagi").encode())
            return
        if self.is_authed():
            return self.proxy_request()
        self.send_response(401)
        self.end_headers()

    def do_PUT(self):
        if self.is_authed():
            return self.proxy_request()
        self.send_response(401)
        self.end_headers()

    def do_DELETE(self):
        if self.is_authed():
            return self.proxy_request()
        self.send_response(401)
        self.end_headers()


if __name__ == "__main__":
    print(f"🔒 Auth proxy @ :{LISTEN_PORT} → pgweb :8082")
    print(f"   user: aril  pass: aril123")
    HTTPServer(("0.0.0.0", LISTEN_PORT), Handler).serve_forever()
