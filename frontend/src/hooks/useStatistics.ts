import { useQuery } from "@tanstack/react-query";
import { fetchStatistics } from "@/services/api";

export function useStatistics() {
  return useQuery({
    queryKey: ["statistics"],
    queryFn: fetchStatistics,
    staleTime: 30_000,
  });
}
