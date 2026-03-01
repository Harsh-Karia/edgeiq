import { useState } from "react";
import usePositions from "../hooks/usePositions";
import PositionCard from "../components/PositionCard";
import api from "../api";

export default function Positions() {
  const { open, closed, totalPnl, loading, refetch } = usePositions();
  const [tab, setTab] = useState("open");
  const [selling, setSelling] = useState(null);

  const handleSell = async (position) => {
    setSelling(position.id);
    try {
      await api.post(`/positions/${position.id}/sell`);
      refetch();
    } catch {
      // silent
    } finally {
      setSelling(null);
    }
  };

  const positions = tab === "open" ? open : closed;

  return (
    <div className="space-y-6">
      {/* Tabs + summary */}
      <div className="flex items-center justify-between">
        <div className="flex bg-surface-1 rounded-lg p-1">
          {["open", "closed"].map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors capitalize ${
                tab === t
                  ? "bg-surface-3 text-gray-100"
                  : "text-gray-500 hover:text-gray-300"
              }`}
            >
              {t} ({t === "open" ? open.length : closed.length})
            </button>
          ))}
        </div>

        <div className="text-right">
          <p className="text-xs text-gray-500">Total P&L</p>
          <p
            className={`text-lg font-bold ${
              totalPnl >= 0 ? "text-emerald-400" : "text-red-400"
            }`}
          >
            {totalPnl >= 0 ? "+" : ""}${(totalPnl / 100).toFixed(2)}
          </p>
        </div>
      </div>

      {/* Position list */}
      {loading ? (
        <div className="text-center py-12">
          <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto" />
        </div>
      ) : positions.length === 0 ? (
        <div className="text-center py-16 bg-surface-1 rounded-xl border border-white/5">
          <p className="text-gray-500">
            {tab === "open" ? "No open positions." : "No closed positions yet."}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {positions.map((p) => (
            <PositionCard
              key={p.id}
              position={p}
              onSell={tab === "open" ? handleSell : undefined}
            />
          ))}
        </div>
      )}
    </div>
  );
}
