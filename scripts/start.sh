#!/bin/bash
# Start pgweb + auth proxy + cloudflared tunnel
set -e

DIR="$(cd "$(dirname "$0")/.." && pwd)"
PGWEB_BIN="${PGWEB_BIN:-/tmp/pgweb-bin/pgweb_linux_amd64}"
AUTH_SCRIPT="...cleanup() {
    kill $(jobs -p) 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting pgweb stack..."

# 1. Start pgweb (read-only) on :8082
$PGWEB_BIN \
    --bind=127.0.0.1 --listen=8082 \
    --url="postgres://${PG_USER}@/${PG_DB}?host=${PG_HOST}&port=${PG_PORT}&sslmode=disable" \
    --readonly &

# 2. Start auth proxy on :8081
python3 "$AUTH_SCRIPT" &

# 3. Start cloudflared (if config exists)
if [ -f "$CONFIG" ]; then
    cloudflared tunnel --config "$CONFIG" run &
fi

echo "pgweb -> localhost:8082"
echo "auth  -> localhost:8081"
echo "public -> https://pg.syahril.site"

wait
