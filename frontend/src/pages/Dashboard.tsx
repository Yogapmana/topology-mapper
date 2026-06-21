import { Activity, Loader2, Play, Radio } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { SearchBar } from "@/components/search/SearchBar";
import { StatsPanel } from "@/components/statistics/StatsPanel";
import { TopologyCanvas } from "@/components/topology/TopologyCanvas";
import { DeviceTable } from "@/components/devices/DeviceTable";
import { DeviceDetail } from "@/components/devices/DeviceDetail";
import { useStartScan } from "@/hooks/useScan";
import { useScanStore } from "@/store";

export default function Dashboard() {
  const startScan = useStartScan();
  const { scanning } = useScanStore();

  return (
    <div className="flex h-full flex-col gap-4">
      {/* Header */}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-xl font-bold">Network Topology</h1>
        <Button
          size="sm"
          disabled={scanning || startScan.isPending}
          onClick={() => startScan.mutate(undefined)}
        >
          {scanning || startScan.isPending ? (
            <>
              <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" /> Scanning…
            </>
          ) : (
            <>
              <Play className="mr-1.5 h-3.5 w-3.5" /> Scan Network
            </>
          )}
        </Button>
        <div className="ml-auto flex items-center gap-2">
          <Radio className="h-3 w-3 animate-pulse text-green-400" />
          <span className="text-xs text-muted-foreground">
            {scanning ? "Scan in progress…" : "Live"}
          </span>
        </div>
      </div>

      {/* Main grid */}
      <div className="grid flex-1 gap-4 lg:grid-cols-[1fr_320px]">
        {/* Left: topology + devices */}
        <div className="flex flex-col gap-4">
          <Card className="flex flex-1 flex-col">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm font-medium">
                <Activity className="h-4 w-4" /> Topology Map
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1">
              <TopologyCanvas />
            </CardContent>
          </Card>

          {/* Device list (collapsible / below) */}
          <Card>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm font-medium">Discovered Devices</CardTitle>
                <SearchBar />
              </div>
            </CardHeader>
            <CardContent>
              <DeviceTable />
            </CardContent>
          </Card>
        </div>

        {/* Right sidebar: stats */}
        <div className="flex flex-col gap-4">
          <StatsPanel />
        </div>
      </div>
      <DeviceDetail />
    </div>
  );
}
