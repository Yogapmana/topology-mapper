import {
  Wifi,
  Monitor,
  Smartphone,
  Printer,
  Server,
  Router,
  ToggleLeft,
  CircleDot,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useStatistics } from "@/hooks/useStatistics";

const TYPE_ICONS: Record<string, React.ReactNode> = {
  router: <Router className="h-4 w-4" />,
  switch: <CircleDot className="h-4 w-4" />,
  pc: <Monitor className="h-4 w-4" />,
  laptop: <Monitor className="h-4 w-4" />,
  smartphone: <Smartphone className="h-4 w-4" />,
  printer: <Printer className="h-4 w-4" />,
  server: <Server className="h-4 w-4" />,
  iot: <ToggleLeft className="h-4 w-4" />,
  unknown: <CircleDot className="h-4 w-4" />,
};

export function StatsPanel() {
  const { data, isLoading } = useStatistics();

  if (isLoading || !data) {
    return (
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm font-medium">Statistics</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">Loading…</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm font-medium">
          <Wifi className="h-4 w-4" /> Network Overview
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Summary */}
        <div className="grid grid-cols-2 gap-3 text-center">
          <div>
            <p className="text-2xl font-bold">{data.total_devices}</p>
            <p className="text-xs text-muted-foreground">Total Devices</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-green-400">{data.online_devices}</p>
            <p className="text-xs text-muted-foreground">Online</p>
          </div>
        </div>

        {/* Last scan */}
        {data.last_scan_at && (
          <div className="border-t pt-3">
            <p className="text-xs text-muted-foreground">
              Last scan: {new Date(data.last_scan_at).toLocaleString()}
              {" — "}
              {data.last_scan_devices} devices found
            </p>
          </div>
        )}

        {/* Device breakdown */}
        {Object.keys(data.by_type).length > 0 && (
          <div className="flex flex-wrap gap-1.5 border-t pt-3">
            {Object.entries(data.by_type)
              .sort(([, a], [, b]) => b - a)
              .map(([type, count]) => (
                <Badge key={type} variant="secondary" className="gap-1">
                  {TYPE_ICONS[type]}
                  <span className="capitalize">{type}</span>
                  <span className="font-bold">{count}</span>
                </Badge>
              ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
