import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { SearchBar } from "@/components/search/SearchBar";
import { DeviceTable } from "@/components/devices/DeviceTable";
import { Badge } from "@/components/ui/badge";
import { useUiStore } from "@/store";
import type { DeviceType } from "@/types";
import { Monitor } from "lucide-react";

const TYPES: DeviceType[] = [
  "router", "switch", "pc", "laptop", "smartphone", "printer", "server", "iot", "unknown",
];

export default function Devices() {
  const { deviceTypeFilter, setDeviceTypeFilter, showOnlineOnly, setShowOnlineOnly } = useUiStore();

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-xl font-bold flex items-center gap-2">
          <Monitor className="h-5 w-5" /> Devices
        </h1>
        <div className="ml-auto flex gap-2">
          <Button
            variant={showOnlineOnly ? "default" : "outline"}
            size="sm"
            onClick={() => setShowOnlineOnly(!showOnlineOnly)}
          >
            Online only
          </Button>
        </div>
      </div>

      {/* Type filter pills */}
      <div className="flex flex-wrap gap-1.5">
        <Badge
          variant={deviceTypeFilter === null ? "default" : "outline"}
          className="cursor-pointer"
          onClick={() => setDeviceTypeFilter(null)}
        >
          All
        </Badge>
        {TYPES.map((t) => (
          <Badge
            key={t}
            variant={deviceTypeFilter === t ? "default" : "outline"}
            className="cursor-pointer capitalize"
            onClick={() => setDeviceTypeFilter(deviceTypeFilter === t ? null : t)}
          >
            {t}
          </Badge>
        ))}
      </div>

      <Card>
        <CardHeader className="pb-2">
          <div className="flex items-center justify-between">
            <CardTitle className="text-sm font-medium">Device List</CardTitle>
            <SearchBar />
          </div>
        </CardHeader>
        <CardContent>
          <DeviceTable />
        </CardContent>
      </Card>
    </div>
  );
}
