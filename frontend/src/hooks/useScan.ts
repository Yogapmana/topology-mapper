import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { startScan, fetchScanStatus, fetchScanHistory } from "@/services/api";
import { useScanStore } from "@/store";

export function useScanHistory() {
  return useQuery({
    queryKey: ["scan-history"],
    queryFn: fetchScanHistory,
    staleTime: 60_000,
  });
}

export function useScanStatus() {
  return useQuery({
    queryKey: ["scan-status"],
    queryFn: fetchScanStatus,
    staleTime: 5_000,
    refetchInterval: 5_000,
  });
}

export function useStartScan() {
  const qc = useQueryClient();
  const { setScanning } = useScanStore();

  return useMutation({
    mutationFn: (args?: { subnet?: string; deep?: boolean }) =>
      startScan(args?.subnet, args?.deep),
    onMutate: async (_vars) => {
      setScanning(true, null);
      // cancel in-flight topology/devices refreshes
      await Promise.all([
        qc.cancelQueries({ queryKey: ["topology"] }),
        qc.cancelQueries({ queryKey: ["devices"] }),
      ]);
    },
    onSuccess: (data) => {
      setScanning(true, data.scan_id);
    },
    onError: () => {
      setScanning(false);
    },
  });
}
