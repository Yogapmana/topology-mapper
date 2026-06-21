import { X, Wifi, WifiOff } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useUiStore } from "@/store";
import type { DeviceType } from "@/types";

const TYPE_COLORS: Record<DeviceType, string> = {
  router: "bg-yellow-600/30 text-yellow-300",
  switch: "bg-sky-600/30 text-sky-300",
  pc: "bg-violet-600/30 text-violet-300",
  laptop: "bg-indigo-600/30 text-indigo-300",
  smartphone: "bg-orange-600/30 text-orange-300",
  printer: "bg-red-600/30 text-red-300",
  server: "bg-green-600/30 text-green-300",
  iot: "bg-fuchsia-600/30 text-fuchsia-300",
  unknown: "bg-slate-600/30 text-slate-300",
};

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4 py-1.5 text-sm">
      <span className="text-muted-foreground shrink-0">{label}</span>
      <span className="font-mono text-right truncate max-w-[220px]">{value}</span>
    </div>
  );
}

export function DeviceDetail() {
  const { selectedDevice, setSelectedDevice } = useUiStore();

  if (!selectedDevice) return null;

  const d = selectedDevice;
  const isOnline = Date.now() - new Date(d.last_seen).getTime() < 600_000;

  return (
    <div className="fixed inset-y-0 right-0 z-50 flex">
      <div className="w-80 border-l bg-card shadow-xl flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b px-4 py-3">
          <div className="flex items-center gap-2">
            {isOnline ? (
              <Wifi className="h-4 w-4 text-green-400" />
            ) : (
              <WifiOff className="h-4 w-4 text-muted-foreground" />
            )}
            <span className="text-sm font-semibold">Device Detail</span>
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7"
            onClick={() => setSelectedDevice(null)}
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-auto px-4 py-4 space-y-4">
          {/* Type badge */}
          <div className="flex items-center gap-2">
            <Badge className={TYPE_COLORS[d.device_type]} variant="secondary">
              {d.device_type}
            </Badge>
            {d.is_gateway && (
              <Badge variant="outline" className="text-yellow-400 border-yellow-400">
                Gateway
              </Badge>
            )}
          </div>

          {/* Details */}
          <div className="divide-y rounded-md border">
            <DetailRow label="IP Address" value={d.ip_address} />
            <DetailRow label="MAC Address" value={d.mac_address ?? "—"} />
            <DetailRow label="Hostname" value={d.hostname ?? "—"} />
            <DetailRow label="Vendor" value={d.vendor ?? "—"} />
            <DetailRow label="OS" value={d.os ?? "—"} />
            <DetailRow label="Confidence" value={`${d.confidence}%`} />
          </div>

          {/* Open Ports */}
          {d.open_ports.length > 0 && (
            <div>
              <h4 className="text-xs font-medium text-muted-foreground mb-1.5">
                Open Ports ({d.open_ports.length})
              </h4>
              <div className="flex flex-wrap gap-1">
                {d.open_ports.map((port) => (
                  <Badge key={port} variant="outline" className="font-mono text-xs">
                    {port}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Timestamps */}
          <div className="divide-y rounded-md border">
            <DetailRow label="First Seen" value={new Date(d.first_seen).toLocaleString()} />
            <DetailRow label="Last Seen" value={new Date(d.last_seen).toLocaleString()} />
          </div>
        </div>
      </div>
    </div>
  );
}
