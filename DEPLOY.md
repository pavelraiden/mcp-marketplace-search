# Deploying marketplace search

Two deployments existed. Both were read from the live servers on 2026-12-05.

| | A. MCP service (live) | B. HTTP API in Docker (retired) |
|---|---|---|
| Where | AI Core server `mcp-servers` (159.223.19.172), behind `https://claude-devcore.com/marketplace-search/` | own droplet `marketplace-search-eu` (157.230.115.65, fra1, s-2vcpu-4gb) |
| State on 2026-12-05 | running (systemd `mcp-marketplace-search`) | droplet powered off since 2026-05-16, then deleted in the 2026-12 cost cleanup if the owner agreed |
| Entry point | `server/http_main.py` — streamable-HTTP MCP on 127.0.0.1:8003 | `api.py` — FastAPI on :8000 |
| Config | `FASTMCP_HOST FASTMCP_PORT APIFY_API_TOKEN` | `APIFY_API_TOKEN MARKETPLACE_API_KEY` (+ optional cookies, see `.env.example`) |
| State | SQLite search history, `data/` was empty | Docker volume `marketplace-data` (SQLite search history, a cache) |

On the live server the folder `/opt/mcp/marketplace-search` is a plain copy, not a git checkout. Its
`server/main.py` is the HTTP variant, committed here byte-identical as `server/http_main.py`
(sha256 starts `6d99af3df1`); every other server file matched this repo at `9461b3a`. The STDIO
`server/main.py` in this repo is for running the server locally inside Claude Code.

## A. MCP service on a fresh Ubuntu server

1. `apt-get install -y python3-venv git nginx` and clone this repo to `/opt/mcp/marketplace-search`.
2. `python3 -m venv .venv && .venv/bin/pip install .` (Python 3.12 on the old server).
3. `cp .env.example .env`; set `APIFY_API_TOKEN` (Apify console → Settings → Integrations),
   `FASTMCP_HOST=127.0.0.1`, `FASTMCP_PORT=8003`.
4. systemd unit `/etc/systemd/system/mcp-marketplace-search.service`, as on the old server except
   the module name:
   ```ini
   [Unit]
   Description=MCP Marketplace Search Server
   After=network.target

   [Service]
   Type=simple
   WorkingDirectory=/opt/mcp/marketplace-search
   EnvironmentFile=/opt/mcp/marketplace-search/.env
   ExecStart=/opt/mcp/marketplace-search/.venv/bin/python -m server.http_main
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```
   `systemctl daemon-reload && systemctl enable --now mcp-marketplace-search`
5. nginx location on the HTTPS site that fronts the MCP servers (the old one is the AI Core
   project's `claude-devcore.com` config; its `$mcp_auth_ok` check comes from that config):
   ```nginx
   location /marketplace-search/ {
       if ($mcp_auth_ok = 0) { return 401 "{\"error\":\"unauthorized\"}"; }
       proxy_pass http://127.0.0.1:8003/;
       proxy_http_version 1.1;
       proxy_set_header Connection "";
       proxy_set_header Host 127.0.0.1:8003;
       proxy_buffering off;
       proxy_read_timeout 86400s;
   }
   ```
6. Check: `systemctl is-active mcp-marketplace-search` → `active`; `ss -ltn | grep 8003` shows the port.

## B. HTTP API in Docker on its own droplet

1. Ubuntu 24.04, `curl -fsSL https://get.docker.com | sh`, clone this repo to `/opt/mcp-marketplace-search`.
2. `cp .env.example .env`; set `APIFY_API_TOKEN` and a long random `MARKETPLACE_API_KEY`.
3. `docker compose -f docker-compose.prod.yml up -d --build`
4. Allow only SSH and 8000 (`ufw allow 22,8000/tcp`); the old server also ran fail2ban.
5. Check: `curl -s http://localhost:8000/health`; other endpoints need the `X-API-Key` header.
