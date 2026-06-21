/**
 * Typed API client for the FastAPI backend at /api/v1.
 *
 * Uses the global `fetch` — React Query calls these from hooks.
 */
import type {
  Device,
  ScanResponse,
  ScanRead,
  PaginatedEvents,
  Statistics,
  Topology,
} from "@/types";

const BASE = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

// --- Devices ---
export const fetchDevices = (params?: {
  search?: string;
  device_type?: string;
  online?: boolean;
}): (() => Promise<Device[]>) => {
  const qs = new URLSearchParams();
  if (params?.search) qs.set("search", params.search);
  if (params?.device_type) qs.set("device_type", params.device_type);
  if (params?.online !== undefined) qs.set("online", String(params.online));
  const q = qs.toString();
  return () => request<Device[]>(`/devices${q ? `?${q}` : ""}`);
};

// --- Scan ---
export const startScan = (subnet?: string | null, deep?: boolean) =>
  request<ScanResponse>("/scan", {
    method: "POST",
    body: JSON.stringify({ subnet: subnet ?? null, deep: deep ?? true }),
  });

export const fetchScanStatus = () => request<ScanResponse>("/scan/status");

export const fetchScanHistory = () => request<ScanRead[]>("/scan/history");

// --- Topology ---
export const fetchTopology = () => request<Topology>("/topology");

// --- History / Events ---
export const fetchEvents = (params?: {
  event_type?: string;
  page?: number;
  page_size?: number;
}) => {
  const qs = new URLSearchParams();
  if (params?.event_type) qs.set("event_type", params.event_type);
  if (params?.page) qs.set("page", String(params.page));
  if (params?.page_size) qs.set("page_size", String(params.page_size));
  const q = qs.toString();
  return () => request<PaginatedEvents>(`/history${q ? `?${q}` : ""}`);
};

// --- Statistics ---
export const fetchStatistics = () => request<Statistics>("/statistics");

// --- Export (JSON) ---
export const exportTopologyJson = async (): Promise<Topology> => {
  const res = await fetch(`${BASE}/export?format=json`);
  if (!res.ok) throw new Error(`Export failed: ${res.status}`);
  return res.json() as Promise<Topology>;
};

/** Download helper: trigger a browser file-download from a blob. */
export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
