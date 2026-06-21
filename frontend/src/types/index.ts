/** Shared TypeScript types mirroring the backend Pydantic schemas. */

export type DeviceType =
  | "router"
  | "switch"
  | "pc"
  | "laptop"
  | "smartphone"
  | "printer"
  | "server"
  | "iot"
  | "unknown";

export type NodeType = "internet" | "gateway" | "switch" | "device";

export type ScanStatus = "running" | "completed" | "failed";

export type EventType =
  | "scan_started"
  | "scan_completed"
  | "device_joined"
  | "device_left"
  | "topology_changed";

export interface Device {
  id: string;
  ip_address: string;
  mac_address: string | null;
  hostname: string | null;
  vendor: string | null;
  os: string | null;
  device_type: DeviceType;
  confidence: number;
  open_ports: number[];
  is_gateway: boolean;
  first_seen: string;
  last_seen: string;
}

export interface ScanResponse {
  scan_id: string;
  status: string;
  subnet?: string | null;
}

export interface ScanRead {
  id: string;
  started_at: string;
  finished_at: string | null;
  devices_found: number;
  devices_new: number;
  devices_lost: number;
  status: ScanStatus;
  subnet: string | null;
  error: string | null;
}

export interface EventRead {
  id: string;
  type: EventType;
  payload: Record<string, unknown>;
  created_at: string;
  scan_id: string | null;
}

export interface PaginatedEvents {
  items: EventRead[];
  total: number;
  page: number;
  page_size: number;
}

export interface Statistics {
  total_devices: number;
  online_devices: number;
  by_type: Record<string, number>;
  last_scan_at: string | null;
  last_scan_devices: number | null;
}

export interface TopologyNode {
  id: string;
  device_id: string | null;
  node_type: NodeType;
  label: string;
  data: Record<string, unknown>;
}

export interface TopologyEdge {
  id: string;
  source: string;
  target: string;
  data: Record<string, unknown>;
}

export interface Topology {
  nodes: TopologyNode[];
  edges: TopologyEdge[];
  generated_at: string;
}

/** WebSocket message envelope from the backend. */
export interface WsMessage {
  type: EventType;
  data: Record<string, unknown>;
}
