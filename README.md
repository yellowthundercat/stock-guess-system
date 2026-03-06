# stock-guess-system
An simple bot to recommend which stock should I buy

## Running with Docker

Run on any machine with Docker (no local Python/venv needed):

```bash
# Build and run fetch (same as make fetch)
docker compose up --build

# Or with plain Docker:
docker build -t stock-guess-system .
docker run --rm stock-guess-system
```

**Generate report** (same as `make report`):

```bash
docker compose run --rm app python simple/generate_report_vn.py
```

**Persist data** – `docker-compose.yml` mounts `./simple/data` so fetched/generated files stay on the host.

**With proxy** (to avoid 429 rate limits):

```bash
export HTTPS_PROXY=http://127.0.0.1:7890
docker compose up --build
```

## Bypassing API rate limits (429)

VCI/Simplize may limit requests per IP. To use another IP:

- **VPN** – Connect to a VPN, then run `make fetch` (no code change).
- **Single proxy** – Set env and run:
  ```bash
  export HTTPS_PROXY=http://127.0.0.1:7890   # or your proxy URL
  make fetch
  ```
  Or `PROXY=http://user:pass@host:port` (same effect).
- **Rotating proxies** – Comma-separated list; a random proxy is used per request:
  ```bash
  export PROXY_LIST="http://proxy1:port,http://proxy2:port"
  make fetch
  ```
