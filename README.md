# Network Topology Mapper

Automatically discover and visualize devices on your local network. Scans subnets via ARP and ICMP, identifies device types through MAC OUI lookup, port scanning, and OS fingerprinting, then renders an interactive topology graph.

## Features

- **Network Discovery** — Scan your local subnet with ARP sweep + ICMP ping
- **Device Classification** — Identify routers, switches, PCs, laptops, smartphones, printers, servers, and IoT devices
- **Topology Visualization** — Interactive graph powered by Cytoscape.js with drag, zoom, pan, and auto-layout
- **OS Detection** — Fingerprint operating systems via nmap `-O` (requires root) or TTL heuristics
- **Real-Time Updates** — WebSocket-based live notifications when devices join or leave
- **SNMP Support** — Query SNMP-enabled devices for bridge MIB topology (Layer 2) and system info
- **Event Timeline** — Paginated history of scans, device joins/leaves, and topology changes
- **Export** — Download topology as JSON (server) or PNG/SVG (client)
- **Search & Filter** — Search by IP, MAC, hostname, or vendor; filter by device type or online status

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16
- Linux (required for raw socket ARP scanning)

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head

# Create backend/.env (see .env.example) then start:
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> **Note:** ARP scanning and OS fingerprinting require `CAP_NET_RAW` / `CAP_NET_ADMIN`. Run with `sudo` or set capabilities on the Python binary:
> ```bash
> sudo setcap cap_net_raw,cap_net_admin=eip .venv/bin/python3.11
> ```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server starts at `http://localhost:5173` and proxies `/api` and `/ws` to the backend.

### Docker (Production)

```bash
docker compose up --build
```

Open **http://localhost** — nginx serves the frontend and proxies API/WS to the backend.

## Configuration

All settings are exposed as environment variables in `backend/.env`. See [`.env.example`](.env.example) for the full template.

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://ntm:ntm@localhost:5432/ntm` | PostgreSQL connection string |
| `NTM_DEBUG` | `false` | Enable debug logging |
| `NTM_SCAN_SUBNET_OVERRIDE` | — | Force a specific CIDR (e.g. `10.0.0.0/24`) |
| `NTM_SCAN_INTERFACE` | — | Network interface for scanning (`eth0`, `wlan0`, …) |
| `NTM_SCAN_TIMEOUT` | `10.0` | Per-host timeout (seconds) |
| `NTM_ENRICHMENT_WORKERS` | `16` | Thread pool size for enrichment |
| `NTM_SNMP_COMMUNITY` | `public` | SNMP community string |

## Architecture

```
┌──────────┐     ┌─────────────────┐     ┌──────────────┐
│ Frontend │────▶│  FastAPI +      │────▶│  PostgreSQL  │
│ (React)  │◀────│  Uvicorn/WS     │◀────│              │
└──────────┘     └────────┬────────┘     └──────────────┘
                          │
                    ┌─────▼──────┐
                    │ Discovery  │
                    │ Pipeline   │
                    │ ─────────  │
                    │ ARP  → Ping│
                    │ Enrichment │
                    │ Classify   │
                    └────────────┘
```

The discovery pipeline runs in four phases:

1. **Liveness** — ARP broadcast sweep (with system ARP cache fallback) + ICMP ping sweep
2. **Enrichment** — MAC vendor lookup, reverse DNS, port scanning, OS fingerprinting (nmap + TTL), SNMP queries
3. **Classification** — Evidence-based device type classifier
4. **Topology Building** — Star topology (Layer 1) with optional SNMP bridge MIB (Layer 2)

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint
│   │   ├── config.py            # Pydantic settings
│   │   ├── models.py            # SQLAlchemy ORM models
│   │   ├── schemas.py           # Pydantic request/response schemas
│   │   ├── api/routers/         # REST endpoints (devices, scan, topology, ...)
│   │   ├── discovery/           # Network scanning (ARP, ping, orchestrator)
│   │   ├── classification/      # Vendor, OS, hostname, ports, classifier
│   │   ├── topology/builder.py  # Graph construction
│   │   ├── websocket/manager.py # WS connection manager
│   │   └── services/            # Scan orchestration & persistence
│   ├── alembic/                 # Database migrations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/               # Dashboard, Devices, History, Settings
│   │   ├── components/          # UI components, topology canvas
│   │   ├── hooks/               # React Query hooks
│   │   ├── services/api.ts      # API client
│   │   └── store/               # Zustand state
│   └── package.json
└── docker-compose.yml
```

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| **Frontend** | React 18, TypeScript, Vite, TailwindCSS |
| **Database** | PostgreSQL 16 |
| **Graph** | Cytoscape.js |
| **Scanning** | Scapy, nmap, netifaces, netaddr |
| **SNMP** | pysnmp |
| **Container** | Docker, Docker Compose, nginx |
