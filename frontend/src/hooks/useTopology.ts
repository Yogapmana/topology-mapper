import { useQuery } from "@tanstack/react-query";
import { fetchTopology } from "@/services/api";

export function useTopology() {
  return useQuery({
    queryKey: ["topology"],
    queryFn: fetchTopology,
    staleTime: 30_000,
  });
}
