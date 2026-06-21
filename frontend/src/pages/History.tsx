import { useState } from "react";
import { History as HistoryIcon, ChevronLeft, ChevronRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useHistory } from "@/hooks/useHistory";
import type { EventType } from "@/types";

const EVENT_TYPES: EventType[] = [
  "scan_started", "scan_completed", "device_joined", "device_left", "topology_changed",
];

const EVENT_COLORS: Record<EventType, string> = {
  scan_started: "bg-blue-600/30 text-blue-300",
  scan_completed: "bg-green-600/30 text-green-300",
  device_joined: "bg-emerald-600/30 text-emerald-300",
  device_left: "bg-red-600/30 text-red-300",
  topology_changed: "bg-purple-600/30 text-purple-300",
};

function formatTime(iso: string) {
  return new Date(iso).toLocaleString();
}

export default function HistoryPage() {
  const [eventType, setEventType] = useState<EventType | undefined>();
  const [page, setPage] = useState(1);
  const { data, isLoading } = useHistory(eventType, page, 20);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-bold flex items-center gap-2">
          <HistoryIcon className="h-5 w-5" /> History
        </h1>
      </div>

      {/* Filter pills */}
      <div className="flex flex-wrap gap-1.5">
        <Badge
          variant={eventType === undefined ? "default" : "outline"}
          className="cursor-pointer"
          onClick={() => { setEventType(undefined); setPage(1); }}
        >
          All events
        </Badge>
        {EVENT_TYPES.map((t) => (
          <Badge
            key={t}
            variant={eventType === t ? "default" : "outline"}
            className="cursor-pointer"
            onClick={() => { setEventType(t); setPage(1); }}
          >
            {t}
          </Badge>
        ))}
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm font-medium">Event Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading && (
            <p className="text-sm text-muted-foreground">Loading events…</p>
          )}

          {!isLoading && data && data.items.length === 0 && (
            <p className="py-10 text-center text-sm text-muted-foreground">
              No events yet. Run a scan to generate history.
            </p>
          )}

          <div className="space-y-2">
            {data?.items.map((evt) => (
              <div
                key={evt.id}
                className="flex items-start gap-3 rounded-md border px-3 py-2 text-sm"
              >
                <Badge className={EVENT_COLORS[evt.type]} variant="secondary">
                  {evt.type}
                </Badge>
                <div className="flex-1">
                  <p className="text-muted-foreground">
                    {formatTime(evt.created_at)}
                  </p>
                  {Object.keys(evt.payload).length > 0 && (
                    <pre className="mt-1 max-h-20 overflow-auto rounded bg-muted p-2 text-xs">
                      {JSON.stringify(evt.payload, null, 2)}
                    </pre>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {data && data.total > data.page_size && (
            <div className="mt-4 flex items-center justify-between">
              <p className="text-xs text-muted-foreground">
                Page {data.page} of {Math.ceil(data.total / data.page_size)} ({data.total} total)
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage(page - 1)}
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page >= Math.ceil(data.total / data.page_size)}
                  onClick={() => setPage(page + 1)}
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
