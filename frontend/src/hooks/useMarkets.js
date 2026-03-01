import { useState, useEffect, useCallback } from "react";
import api from "../api";

export default function useMarkets(sport = null) {
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetch = useCallback(async () => {
    try {
      setLoading(true);
      const params = {};
      if (sport) params.sport = sport;
      const { data } = await api.get("/markets", { params });
      setMarkets(data);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [sport]);

  useEffect(() => {
    fetch();
    const interval = setInterval(fetch, 60_000);
    return () => clearInterval(interval);
  }, [fetch]);

  const signals = markets.filter((m) => m.signal && m.signal !== "NO EDGE");
  const noEdge = markets.filter((m) => m.signal === "NO EDGE");
  const unanalyzed = markets.filter((m) => !m.signal);

  return { markets, signals, noEdge, unanalyzed, loading, error, refetch: fetch };
}
