import { useQuery } from "@tanstack/react-query";
import { fetchDevices } from "@/services/api";
import { useUiStore } from "@/store";

export function useDevices() {
  const { search, deviceTypeFilter, showOnlineOnly } = useUiStore();

  return useQuery({
    queryKey: ["devices", { search, deviceTypeFilter, showOnlineOnly }],
    queryFn: fetchDevices({
      search: search || undefined,
      device_type: deviceTypeFilter ?? undefined,
      online: showOnlineOnly || undefined,
    }),
    staleTime: 30_000,
    refetchInterval: false,
  });
}
