import { useQuery } from "@tanstack/react-query";
import { fetchEvents } from "@/services/api";

export function useHistory(eventType?: string, page = 1, pageSize = 50) {
  return useQuery({
    queryKey: ["history", { eventType, page, pageSize }],
    queryFn: fetchEvents({ event_type: eventType, page, page_size: pageSize }),
    staleTime: 30_000,
  });
}
