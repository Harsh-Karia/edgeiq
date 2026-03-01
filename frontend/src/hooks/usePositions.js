import { useState, useEffect, useCallback } from "react";
import api from "../api";

export default function usePositions(status = null) {
  const [positions, setPositions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetch = useCallback(async () => {
    try {
      setLoading(true);
      const params = {};
      if (status) params.status = status;
      const { data } = await api.get("/positions", { params });
      setPositions(data);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [status]);

  useEffect(() => {
    fetch();
    const interval = setInterval(fetch, 30_000);
    return () => clearInterval(interval);
  }, [fetch]);

  const open = positions.filter((p) => p.status === "open");
  const closed = positions.filter((p) => p.status !== "open");
  const totalPnl = positions.reduce(
    (sum, p) => sum + (p.realized_pnl_cents || p.unrealized_pnl_cents || 0),
    0
  );

  return { positions, open, closed, totalPnl, loading, error, refetch: fetch };
}
