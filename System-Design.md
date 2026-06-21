# SYSTEM-DESIGN.md

# System Design

## Overview

Network Topology Mapper terdiri dari:

1. Discovery Service
2. Classification Service
3. Topology Service
4. API Service
5. Frontend Dashboard
6. PostgreSQL Database

---

# High Level Architecture

┌───────────────────┐
│ React Dashboard │
└─────────┬─────────┘
│
REST/WebSocket
│
┌─────────▼─────────┐
│ FastAPI Backend │
└─────────┬─────────┘
│
├──────── Discovery
├──────── Classification
├──────── SNMP
├──────── Topology
│
└──────── PostgreSQL

---

# Backend Modules

## Discovery Module

### Responsibilities

- Detect subnet
- Ping sweep
- ARP discovery

### Input

Network interface

### Output

Device list

Example:

{
"ip": "192.168.1.20",
"mac": "AA:BB:CC:DD:EE:FF"
}

---

## Classification Module

### Responsibilities

Mengidentifikasi perangkat.

### Sources

- Vendor OUI
- Open Ports
- Hostname
- OS Fingerprint

### Output

{
"device_type": "printer",
"confidence": 87
}

---

## SNMP Module

### Responsibilities

Mengambil informasi perangkat managed.

### Queries

- sysName
- sysDescr
- ifTable
- Bridge MIB

---

## Topology Module

### Responsibilities

Membangun graf jaringan.

### Inputs

- Discovery Results
- Classification Results
- SNMP Results

### Outputs

Graph JSON

{
"nodes": [],
"edges": []
}

---

# Frontend Architecture

src/

├── app/

├── pages/

├── components/

├── features/

├── services/

├── hooks/

├── store/

└── types/

---

# Component Structure

## Dashboard

Contains:

- Topology Canvas
- Device List
- Statistics Panel

---

## Device Table

Displays:

- IP
- MAC
- Hostname
- Type
- Vendor

---

## Topology Canvas

Powered by Cytoscape.js

Supports:

- Drag node
- Zoom
- Pan
- Auto layout

---

# Database Design

## devices

| Field       | Type      |
| ----------- | --------- |
| id          | UUID      |
| ip_address  | VARCHAR   |
| mac_address | VARCHAR   |
| hostname    | VARCHAR   |
| vendor      | VARCHAR   |
| os          | VARCHAR   |
| device_type | VARCHAR   |
| confidence  | INTEGER   |
| first_seen  | TIMESTAMP |
| last_seen   | TIMESTAMP |

---

## scans

| Field         | Type      |
| ------------- | --------- |
| id            | UUID      |
| started_at    | TIMESTAMP |
| finished_at   | TIMESTAMP |
| devices_found | INTEGER   |

---

## events

| Field      | Type      |
| ---------- | --------- |
| id         | UUID      |
| type       | VARCHAR   |
| payload    | JSONB     |
| created_at | TIMESTAMP |

---

## topology_nodes

| Field     | Type |
| --------- | ---- |
| id        | UUID |
| device_id | UUID |

---

## topology_edges

| Field     | Type |
| --------- | ---- |
| id        | UUID |
| source_id | UUID |
| target_id | UUID |

---

# API Design

## Scan

POST /api/v1/scan

Response:

{
"status": "started"
}

---

## Devices

GET /api/v1/devices

Response:

[
{
"ip": "192.168.1.10",
"type": "pc"
}
]

---

## Topology

GET /api/v1/topology

Response:

{
"nodes": [],
"edges": []
}

---

## History

GET /api/v1/history

Response:

[
{
"event": "device_joined"
}
]

---

# WebSocket Events

## device_joined

{
"device_id": "..."
}

## device_left

{
"device_id": "..."
}

## topology_changed

{
"timestamp": "..."
}

## scan_completed

{
"devices": 45
}

---

# Discovery Workflow

1. Detect subnet
2. Ping sweep
3. ARP scan
4. Vendor lookup
5. Hostname lookup
6. OS fingerprinting
7. SNMP discovery
8. Classification
9. Topology generation
10. Database update
11. WebSocket broadcast

---

# Suggested Repository Structure

network-topology-mapper/

├── backend/

│ ├── api/

│ ├── core/

│ ├── discovery/

│ ├── classification/

│ ├── topology/

│ ├── snmp/

│ ├── websocket/

│ ├── database/

│ └── tests/

│

├── frontend/

│ ├── src/

│ ├── public/

│ └── tests/

│

├── docs/

│ ├── PRD.md

│ ├── AGENTS.md

│ ├── SYSTEM-DESIGN.md

│ └── IMPLEMENTATION-PLAN.md

│

├── docker/

├── docker-compose.yml

├── README.md

└── .env.example

---

# Future Extensions

- IPv6 Discovery
- LLDP
- CDP
- Traffic Monitoring
- Alerting
- Multi-user Access
- RBAC
- Network Inventory Management
