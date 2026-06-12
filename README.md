# pgweb — PostgreSQL browser via Cloudflare Tunnel

Browser-based PostgreSQL explorer. Runs `pgweb` (lightweight Go binary) behind a Python auth proxy, exposed via Cloudflare Tunnel.

**URL:** https://pg.syahril.site

## Architecture

```
Browser → HTTPS → Cloudflare Tunnel → auth proxy (:8081) → pgweb (:8082) → PostgreSQL socket
```

- `pgweb` at :8082 — read-only, connects to PostgreSQL via Unix socket
- `auth.py` at :8081 — login page, session cookie, then reverses proxy to pgweb
- `cloudflared` routes `pg.syahril.site` → :8081

## Files

| File | Purpose |
|------|---------|
| `auth.py` | Python reverse proxy with login page + session auth |
| `cloudflared.yml` | Cloudflare tunnel ingress config |
| `scripts/start.sh` | Start all services |

## Usage

```
# Start pgweb (read-only)
pgweb --bind=127.0.0.1 --listen=8082 \
  --url="postgres://aril@/contentbank?host=/path/to/socket&port=5433"

# Start auth proxy
python3 auth.py

# Start Cloudflare tunnel
cloudflared tunnel --config config/cloudflared.yml run <tunnel-id>
```

Or run `scripts/start.sh` which starts everything.

## Security

- pgweb runs in **read-only** mode — no writes, no deletes
- Auth proxy requires username/password before accessing pgweb
- Session-based auth with HttpOnly & SameSite cookies
- All traffic over HTTPS via Cloudflare
- PostgreSQL accessible only via Unix socket (not TCP)
- Safe for corporate networks — looks like normal HTTPS browsing, no SSH/TCP tunnels

## Dependencies

- `pgweb` binary (download from https://github.com/sosedoff/pgweb/releases)
- Python 3.11+
- `cloudflared` (Cloudflare Tunnel client)
