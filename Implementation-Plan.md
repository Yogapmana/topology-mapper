# Network Topology Mapper

## Implementation Plan

### Project Overview

Network Topology Mapper adalah aplikasi web yang dapat melakukan discovery perangkat dalam jaringan lokal dan menampilkan topologi jaringan secara visual secara otomatis.

Aplikasi terdiri dari:

1. Scanner Backend
2. Web Dashboard
3. Database
4. Real-time Communication Layer

Target pengguna:

- Administrator jaringan sekolah
- Administrator kantor
- Laboratorium komputer
- Mahasiswa pembelajaran jaringan

---

# Goals

## Functional Goals

- Melakukan scan subnet lokal secara otomatis.
- Menemukan perangkat aktif dalam jaringan.
- Mengidentifikasi:
  - Router
  - Switch
  - PC
  - Laptop
  - Smartphone
  - Printer
  - Server

- Menampilkan topologi jaringan secara visual.
- Update otomatis ketika perangkat masuk atau keluar jaringan.
- Menyimpan histori perubahan topologi.

## Non-Functional Goals

- Mendukung minimal 500 perangkat.
- Scan selesai kurang dari 30 detik pada subnet /24.
- UI responsif.
- Deployment mudah menggunakan Docker.

---

# Architecture

## High-Level Architecture

User Browser
↓
React Dashboard
↓ WebSocket + REST API
FastAPI Backend
↓
Discovery Engine
↓
PostgreSQL

---

# Technology Stack

## Backend

- Python 3.12+
- FastAPI
- SQLAlchemy
- PostgreSQL
- WebSocket

### Discovery Libraries

- Scapy
- python-nmap
- pysnmp
- netaddr
- mac-vendor-lookup

---

## Frontend

- React
- TypeScript
- Vite
- Cytoscape.js
- Zustand
- React Query
- TailwindCSS

---

## Infrastructure

- Docker
- Docker Compose
- Nginx

---

# Development Phases

---

## Phase 1 – Core Discovery

### Objective

Membangun engine discovery dasar.

### Features

- Mendeteksi subnet lokal
- Ping sweep
- ARP scan
- MAC collection

### Output

{
"ip": "192.168.1.10",
"mac": "AA:BB:CC:DD:EE:FF"
}

### Acceptance Criteria

- Seluruh host aktif ditemukan.
- MAC Address berhasil diperoleh.

---

## Phase 2 – Device Identification

### Objective

Mengklasifikasikan perangkat.

### Features

- Vendor lookup
- Hostname lookup
- OS fingerprinting
- Open ports detection

### Classification Rules

Router:

- Vendor MikroTik
- Vendor Cisco
- Gateway IP

Switch:

- SNMP available
- Bridge MIB detected

Smartphone:

- Android fingerprint
- Apple mobile fingerprint

PC:

- Windows
- Linux
- macOS

Printer:

- Port 9100
- Port 515

### Acceptance Criteria

Minimal 80% perangkat teridentifikasi dengan benar.

---

## Phase 3 – Topology Engine

### Objective

Membangun representasi graf jaringan.

### Graph Model

Node:

- Device

Edge:

- Connection

### Topology Levels

#### Level 1

Semua perangkat dianggap terhubung ke gateway.

#### Level 2

Switch dikenali melalui SNMP.

#### Level 3 (Future)

LLDP/CDP support.

### Acceptance Criteria

Graf dapat dibuat dari hasil discovery.

---

## Phase 4 – REST API

### Objective

Menyediakan endpoint backend.

### Endpoints

GET /api/devices

GET /api/topology

POST /api/scan

GET /api/history

GET /api/statistics

### Acceptance Criteria

Frontend dapat mengakses seluruh data.

---

## Phase 5 – Real-Time Updates

### Objective

Update topologi secara otomatis.

### Features

- WebSocket
- Device join detection
- Device leave detection

### Events

device_joined

device_left

scan_completed

topology_changed

### Acceptance Criteria

Dashboard update tanpa refresh browser.

---

## Phase 6 – Frontend Dashboard

### Objective

Membangun UI utama.

### Pages

Dashboard

Devices

History

Settings

### Dashboard Components

- Topology Canvas
- Device List
- Statistics Panel
- Search Bar

### Acceptance Criteria

Seluruh perangkat tampil secara visual.

---

## Phase 7 – Historical Data

### Objective

Menyimpan histori perubahan.

### Data Stored

- Device first seen
- Device last seen
- Topology changes
- Scan logs

### Acceptance Criteria

Perubahan jaringan dapat dilihat kembali.

---

## Phase 8 – Export Features

### Objective

Export hasil visualisasi.

### Formats

- PNG
- SVG
- JSON

### Acceptance Criteria

Pengguna dapat menyimpan topologi.

---

# Database Design

## devices

- id
- ip_address
- mac_address
- hostname
- vendor
- os
- device_type
- first_seen
- last_seen

## scans

- id
- started_at
- finished_at
- total_devices

## topology_nodes

- id
- device_id

## topology_edges

- id
- source_node
- target_node

## events

- id
- event_type
- created_at
- payload

---

# MVP Scope

Version 1.0

Included:

- IPv4
- Ping Sweep
- ARP Discovery
- Vendor Lookup
- OS Detection
- Router Detection
- Switch Detection
- Cytoscape Visualization
- WebSocket
- PostgreSQL
- Docker

Excluded:

- IPv6
- LLDP
- CDP
- NetFlow
- Traffic Monitoring
- Multi-Tenant Support

---

# Future Roadmap

## v1.1

- IPv6 Support
- SNMP Monitoring

## v1.2

- LLDP Discovery
- CDP Discovery

## v1.3

- Traffic Monitoring

## v2.0

- Multi-user
- RBAC
- Alerting
- Email Notifications

---

# Success Metrics

- Discovery accuracy > 90%
- Scan duration < 30s per /24 subnet
- Device classification accuracy > 80%
- Dashboard render < 2s
- Support 500+ devices
