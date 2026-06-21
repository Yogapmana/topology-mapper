import { useState } from "react";
import { Settings as SettingsIcon, Play } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useStartScan } from "@/hooks/useScan";

export default function SettingsPage() {
  const [subnet, setSubnet] = useState("");
  const [deep, setDeep] = useState(false);
  const startScan = useStartScan();

  const handleScan = () => {
    startScan.mutate({
      subnet: subnet.trim() || undefined,
      deep,
    });
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-bold flex items-center gap-2">
          <SettingsIcon className="h-5 w-5" /> Settings
        </h1>
      </div>

      {/* Scan config */}
      <Card>
        <CardHeader>
          <CardTitle>Scan Configuration</CardTitle>
          <CardDescription>
            Configure scan parameters and trigger a manual scan.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Subnet Override</label>
            <Input
              placeholder="e.g. 192.168.1.0/24 (leave empty for auto-detect)"
              value={subnet}
              onChange={(e) => setSubnet(e.target.value)}
            />
            <p className="text-xs text-muted-foreground">
              If left empty, the system auto-detects the local subnet.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <label className="text-sm font-medium">Deep Scan</label>
            <button
              type="button"
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                deep ? "bg-primary" : "bg-muted"
              }`}
              onClick={() => setDeep(!deep)}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  deep ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
            <p className="text-xs text-muted-foreground">
              Enables OS fingerprinting and SNMP queries (slower but more accurate).
            </p>
          </div>

          <Button onClick={handleScan} disabled={startScan.isPending}>
            <Play className="mr-1.5 h-3.5 w-3.5" />
            {startScan.isPending ? "Scanning…" : "Start Scan"}
          </Button>
        </CardContent>
      </Card>

      {/* Info */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">About</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            <strong>Network Topology Mapper</strong> v1.0
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            Discovers and classifies devices on your local network using ARP, ping, nmap port scans,
            vendor OUI lookup, and SNMP. Results are visualized as an interactive topology graph.
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            Requires root / CAP_NET_RAW privileges for network scanning.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
