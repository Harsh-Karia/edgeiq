import { useState, useEffect, useCallback } from "react";
import api from "../api";

export default function useAlerts() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetch = useCallback(async () => {
    try {
      setLoading(true);
      const { data } = await api.get("/alerts", {
        params: { unread_only: false },
      });
      setAlerts(data);
    } catch {
      // silent fail — alerts are non-critical
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetch();
    const interval = setInterval(fetch, 15_000);
    return () => clearInterval(interval);
  }, [fetch]);

  const act = async (alertId, action) => {
    try {
      await api.post(`/alerts/${alertId}/act`, { action });
      fetch();
    } catch {
      // silent
    }
  };

  const markRead = async (alertId) => {
    try {
      await api.post(`/alerts/${alertId}/read`);
      fetch();
    } catch {
      // silent
    }
  };

  const unread = alerts.filter((a) => !a.is_read);
  const urgent = alerts.filter((a) => a.severity === "urgent" && !a.is_acted_on);

  return { alerts, unread, urgent, loading, act, markRead, refetch: fetch };
}
