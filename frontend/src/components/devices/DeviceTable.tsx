import { useMemo } from "react";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useDevices } from "@/hooks/useDevices";
import { useUiStore } from "@/store";
import type { Device, DeviceType } from "@/types";
import { Loader2 } from "lucide-react";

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

function formatTime(iso: string) {
  return new Date(iso).toLocaleString();
}

function DeviceRow({ d, onSelect }: { d: Device; onSelect: (d: Device) => void }) {
  return (
    <TableRow
      className="cursor-pointer"
      onClick={() => onSelect(d)}
    >
      <TableCell className="font-mono text-xs">{d.ip_address}</TableCell>
      <TableCell className="font-mono text-xs">
        {d.mac_address ?? "—"}
      </TableCell>
      <TableCell>{d.hostname ?? "—"}</TableCell>
      <TableCell>{d.vendor ?? "—"}</TableCell>
      <TableCell>
        <Badge className={TYPE_COLORS[d.device_type]} variant="secondary">
          {d.device_type}
        </Badge>
      </TableCell>
      <TableCell className="text-xs">{d.os ?? "—"}</TableCell>
      <TableCell className="text-xs text-muted-foreground">
        {formatTime(d.last_seen)}
      </TableCell>
    </TableRow>
  );
}

export function DeviceTable() {
  const { data: devices, isLoading } = useDevices();
  const { setSelectedDevice, search, deviceTypeFilter, showOnlineOnly } = useUiStore();

  const filtered = useMemo(() => {
    if (!devices) return [];
    let list = devices;
    if (deviceTypeFilter) {
      list = list.filter((d) => d.device_type === deviceTypeFilter);
    }
    if (showOnlineOnly) {
      const cutoff = Date.now() - 600_000; // 10 min
      list = list.filter((d) => new Date(d.last_seen).getTime() > cutoff);
    }
    return list;
  }, [devices, deviceTypeFilter, showOnlineOnly]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20 text-muted-foreground">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading devices…
      </div>
    );
  }

  return (
    <div>
      <div className="mb-3 text-sm text-muted-foreground">
        {filtered.length} device{filtered.length !== 1 ? "s" : ""}
        {search && ` matching "${search}"`}
      </div>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>IP</TableHead>
            <TableHead>MAC</TableHead>
            <TableHead>Hostname</TableHead>
            <TableHead>Vendor</TableHead>
            <TableHead>Type</TableHead>
            <TableHead>OS</TableHead>
            <TableHead>Last Seen</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {filtered.length === 0 && (
            <TableRow>
              <TableCell colSpan={7} className="text-center text-muted-foreground py-10">
                No devices found. Run a scan to discover your network.
              </TableCell>
            </TableRow>
          )}
          {filtered.map((d) => (
            <DeviceRow key={d.id} d={d} onSelect={setSelectedDevice} />
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
