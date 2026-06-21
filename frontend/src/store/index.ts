/**
 * Zustand stores for client-side UI state (filters, selection, scan interval).
 * Server state is handled by React Query.
 */
import { create } from "zustand";
import type { Device, DeviceType } from "@/types";

// --- UI / Filter State ---
interface UiState {
  search: string;
  setSearch: (s: string) => void;
  selectedDevice: Device | null;
  setSelectedDevice: (d: Device | null) => void;
  deviceTypeFilter: DeviceType | null;
  setDeviceTypeFilter: (t: DeviceType | null) => void;
  showOnlineOnly: boolean;
  setShowOnlineOnly: (v: boolean) => void;
  sidebarOpen: boolean;
  setSidebarOpen: (v: boolean) => void;
}

export const useUiStore = create<UiState>((set) => ({
  search: "",
  setSearch: (search) => set({ search }),
  selectedDevice: null,
  setSelectedDevice: (selectedDevice) => set({ selectedDevice }),
  deviceTypeFilter: null,
  setDeviceTypeFilter: (deviceTypeFilter) => set({ deviceTypeFilter }),
  showOnlineOnly: false,
  setShowOnlineOnly: (showOnlineOnly) => set({ showOnlineOnly }),
  sidebarOpen: true,
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
}));

// --- Scan State (lightweight client-side tracking of running scan) ---
interface ScanState {
  scanning: boolean;
  scanId: string | null;
  setScanning: (scanning: boolean, scanId?: string | null) => void;
}

export const useScanStore = create<ScanState>((set) => ({
  scanning: false,
  scanId: null,
  setScanning: (scanning, scanId = null) => set({ scanning, scanId }),
}));
