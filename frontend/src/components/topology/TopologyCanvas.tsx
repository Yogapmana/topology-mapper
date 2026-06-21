import { useEffect, useRef, useCallback } from "react";
import cytoscape, { type Core } from "cytoscape";
import svg from "cytoscape-svg";
import { Download, FileJson, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useTopology } from "@/hooks/useTopology";
import { useUiStore } from "@/store";
import type { Device } from "@/types";
import { exportTopologyJson, downloadBlob } from "@/services/api";
import { useQueryClient } from "@tanstack/react-query";

cytoscape.use(svg);

/** Visual style per device_type. */
const TYPE_COLORS: Record<string, string> = {
  router: "#facc15",
  switch: "#38bdf8",
  pc: "#a78bfa",
  laptop: "#818cf8",
  smartphone: "#fb923c",
  printer: "#f87171",
  server: "#4ade80",
  iot: "#e879f9",
  unknown: "#94a3b8",
  internet: "#22d3ee",
  gateway: "#facc15",
};

function _deviceType(data: Record<string, unknown>): string {
  return (data.kind === "internet" ? "internet" : data.kind === "gateway" ? "gateway" : String(data.device_type ?? "unknown"));
}

export function TopologyCanvas() {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<Core | null>(null);
  const { data, isLoading } = useTopology();
  const { setSelectedDevice } = useUiStore();

  // Build Cytoscape instance once.
  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      elements: [],
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            "font-size": "10px",
            "text-valign": "center",
            "text-halign": "center",
            color: "#e2e8f0",
            "text-outline-width": 2,
            "text-outline-color": "#0f172a",
            "background-color": "#94a3b8",
            width: 32,
            height: 32,
          },
        },
        {
          selector: "node[kind = 'internet']",
          style: {
            shape: "cloud" as any,
            width: 48,
            height: 32,
            "background-color": "#22d3ee",
          },
        },
        {
          selector: "node[kind = 'gateway']",
          style: {
            shape: "diamond",
            width: 36,
            height: 36,
            "background-color": "#facc15",
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.5,
            "line-color": "#475569",
            "curve-style": "bezier",
            "target-arrow-shape": "none",
          },
        },
      ],
      layout: { name: "cose", animate: true, animationDuration: 500 },
      userZoomingEnabled: true,
      userPanningEnabled: true,
      boxSelectionEnabled: false,
    });

    cyRef.current = cy;

    // When a node is tapped/clicked, select the device.
    cy.on("tap", "node", (evt) => {
      const node = evt.target;
      const deviceId = node.data("device_id");
      if (deviceId) {
        // Dispatch a custom event so hooks can pick it up.
        window.dispatchEvent(
          new CustomEvent("ntm:select-device", { detail: { id: deviceId } })
        );
      }
    });

    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, []);

  // Update elements when topology data changes.
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !data) return;

    const elements = [
      ...data.nodes.map((n) => ({
        data: {
          id: n.id,
          label: n.label,
          device_id: n.device_id,
          kind: n.data.kind ?? "device",
          device_type: n.data.device_type,
        },
      })),
      ...data.edges.map((e) => ({
        data: { id: e.id, source: e.source, target: e.target },
      })),
    ];

    cy.elements().remove();
    cy.add(elements);

    // Apply per-node coloring.
    cy.nodes().forEach((node) => {
      const d = node.data();
      const t = _deviceType(d);
      const color = TYPE_COLORS[t] || TYPE_COLORS.unknown;
      node.style({ "background-color": color });
    });

    cy.layout({ name: "cose", animate: true, animationDuration: 500 }).run();
  }, [data]);

  // Look up the device from the React Query cache when tapped on the topology.
  const queryClient = useQueryClient();
  useEffect(() => {
    const handler = (e: Event) => {
      const detail = (e as CustomEvent).detail as { id: string } | undefined;
      if (!detail?.id) return;
      const devices = queryClient.getQueryData<Device[]>(["devices"]);
      const device = devices?.find((d) => d.id === detail.id) ?? null;
      setSelectedDevice(device);
    };
    window.addEventListener("ntm:select-device", handler);
    return () => window.removeEventListener("ntm:select-device", handler);
  }, [setSelectedDevice, queryClient]);

  // Export helpers.
  const exportPng = useCallback(() => {
    const cy = cyRef.current;
    if (!cy) return;
    const blob = new Blob([(cy as any).png({ scale: 2, full: true, bg: "#0f172a" }) as BlobPart], {
      type: "image/png",
    });
    downloadBlob(blob, "topology.png");
  }, []);

  const exportSvg = useCallback(() => {
    const cy = cyRef.current;
    if (!cy) return;
    const svgStr = (cy as any).svg({ full: true, bg: "#0f172a" });
    const blob = new Blob([svgStr], { type: "image/svg+xml" });
    downloadBlob(blob, "topology.svg");
  }, []);

  const exportJson = useCallback(async () => {
    try {
      const topo = await exportTopologyJson();
      const blob = new Blob([JSON.stringify(topo, null, 2)], { type: "application/json" });
      downloadBlob(blob, "topology.json");
    } catch {
      // silently ignore
    }
  }, []);

  if (isLoading) {
    return (
      <div className="flex h-full items-center justify-center text-muted-foreground">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading topology…
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col gap-2">
      {/* Toolbar */}
      <div className="flex items-center gap-2">
        <span className="text-xs text-muted-foreground">
          {data ? `${data.nodes.length} nodes, ${data.edges.length} edges` : "—"}
        </span>
        <div className="ml-auto flex gap-1">
          <Button variant="outline" size="sm" onClick={exportPng} title="Export PNG">
            <Download className="mr-1 h-3.5 w-3.5" /> PNG
          </Button>
          <Button variant="outline" size="sm" onClick={exportSvg} title="Export SVG">
            <Download className="mr-1 h-3.5 w-3.5" /> SVG
          </Button>
          <Button variant="outline" size="sm" onClick={exportJson} title="Export JSON">
            <FileJson className="mr-1 h-3.5 w-3.5" /> JSON
          </Button>
        </div>
      </div>

      {/* Canvas */}
      <div ref={containerRef} className="min-h-[400px] flex-1 rounded-lg border bg-[#0f172a]" />
    </div>
  );
}
