"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-20 00:00:00

Creates: devices, scans, events, topology_nodes, topology_edges.
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---- enums ----
    device_type = sa.Enum(
        "router", "switch", "pc", "laptop", "smartphone",
        "printer", "server", "iot", "unknown",
        name="device_type",
    )
    scan_status = sa.Enum("running", "completed", "failed", name="scan_status")
    event_type = sa.Enum(
        "scan_started", "scan_completed", "device_joined",
        "device_left", "topology_changed",
        name="event_type",
    )
    node_type = sa.Enum("internet", "gateway", "switch", "device", name="node_type")

    # ---- devices ----
    op.create_table(
        "devices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ip_address", sa.String(length=45), nullable=False),
        sa.Column("mac_address", sa.String(length=17), nullable=True),
        sa.Column("hostname", sa.String(length=255), nullable=True),
        sa.Column("vendor", sa.String(length=255), nullable=True),
        sa.Column("os", sa.String(length=255), nullable=True),
        sa.Column("device_type", device_type, nullable=False, server_default="unknown"),
        sa.Column("confidence", sa.Float, nullable=False, server_default="0"),
        sa.Column("open_ports", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("extra", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("is_gateway", sa.Integer, nullable=False, server_default="0"),
        sa.Column("first_seen", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("mac_address", name="uq_devices_mac_address"),
    )
    op.create_index("ix_devices_ip_address", "devices", ["ip_address"])
    op.create_index("ix_devices_device_type", "devices", ["device_type"])

    # ---- scans ----
    op.create_table(
        "scans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("devices_found", sa.Integer, nullable=False, server_default="0"),
        sa.Column("devices_new", sa.Integer, nullable=False, server_default="0"),
        sa.Column("devices_lost", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", scan_status, nullable=False, server_default="running"),
        sa.Column("subnet", sa.String(length=45), nullable=True),
        sa.Column("error", sa.Text, nullable=True),
    )

    # ---- events ----
    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("type", event_type, nullable=False),
        sa.Column("payload", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "scan_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scans.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_events_created_at", "events", ["created_at"])
    op.create_index("ix_events_type", "events", ["type"])

    # ---- topology_nodes ----
    op.create_table(
        "topology_nodes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "device_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("devices.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("node_type", node_type, nullable=False, server_default="device"),
        sa.Column("label", sa.String(length=255), nullable=True),
        sa.UniqueConstraint("device_id", name="uq_topology_nodes_device_id"),
    )

    # ---- topology_edges ----
    op.create_table(
        "topology_edges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "source_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("topology_nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("topology_nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.create_index("ix_topology_edges_source", "topology_edges", ["source_id"])
    op.create_index("ix_topology_edges_target", "topology_edges", ["target_id"])


def downgrade() -> None:
    op.drop_index("ix_topology_edges_target", table_name="topology_edges")
    op.drop_index("ix_topology_edges_source", table_name="topology_edges")
    op.drop_table("topology_edges")
    op.drop_table("topology_nodes")
    op.drop_index("ix_events_type", table_name="events")
    op.drop_index("ix_events_created_at", table_name="events")
    op.drop_table("events")
    op.drop_table("scans")
    op.drop_index("ix_devices_device_type", table_name="devices")
    op.drop_index("ix_devices_ip_address", table_name="devices")
    op.drop_table("devices")

    for enum_name in ("node_type", "event_type", "scan_status", "device_type"):
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
