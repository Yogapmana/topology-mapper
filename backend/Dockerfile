# Backend image: FastAPI + discovery stack.
# ARP/ICMP scanning needs root, so this image installs nmap and runs as root.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# nmap is required by python-nmap for port scans + OS fingerprinting.
# libpcap is required by scapy for raw socket capture.
# netbase provides /etc/services & /etc/protocols.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        nmap \
        snmp \
        fping \
        libpcap-dev \
        gcc \
        netbase \
        iproute2 \
        iputils-ping \
        procps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Application code.
COPY . .

# Expose the API port. The container must run with network_mode: host +
# cap_add: [NET_RAW, NET_ADMIN] so scapy/nmap can send raw packets.
EXPOSE 8000

# Run migrations on startup, then launch uvicorn.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
