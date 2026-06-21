import { useEffect, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { WsMessage } from "@/types";
import { useScanStore } from "@/store";

const WS_URL = `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`;

/**
 * Connects to the backend WebSocket and re-fetches queries on events.
 * Handles reconnects with exponential back-off.
 */
export function useWebSocket() {
  const qc = useQueryClient();
  const wsRef = useRef<WebSocket | null>(null);
  const retries = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const { setScanning } = useScanStore();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      retries.current = 0;
    };

    ws.onmessage = (evt) => {
      let msg: WsMessage;
      try {
        msg = JSON.parse(evt.data) as WsMessage;
      } catch {
        return;
      }

      switch (msg.type) {
        case "scan_started":
          setScanning(true, String(msg.data.scan_id));
          break;
        case "scan_completed":
          setScanning(false);
          qc.invalidateQueries({ queryKey: ["topology"] });
          qc.invalidateQueries({ queryKey: ["devices"] });
          qc.invalidateQueries({ queryKey: ["statistics"] });
          qc.invalidateQueries({ queryKey: ["history"] });
          qc.invalidateQueries({ queryKey: ["scan-history"] });
          qc.invalidateQueries({ queryKey: ["scan-status"] });
          break;
        case "device_joined":
        case "device_left":
          qc.invalidateQueries({ queryKey: ["devices"] });
          qc.invalidateQueries({ queryKey: ["statistics"] });
          break;
        case "topology_changed":
          qc.invalidateQueries({ queryKey: ["topology"] });
          break;
      }
    };

    ws.onclose = () => {
      wsRef.current = null;
      // Exponential back-off reconnect (max 30 s)
      const delay = Math.min(1000 * 2 ** retries.current, 30_000);
      retries.current += 1;
      timer.current = setTimeout(connect, delay);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [qc, setScanning]);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(timer.current);
      wsRef.current?.close();
    };
  }, [connect]);
}
