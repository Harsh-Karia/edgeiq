import { useState } from "react";
import { AlertTriangle, TrendingUp, RefreshCw } from "lucide-react";
import useMarkets from "../hooks/useMarkets";
import usePositions from "../hooks/usePositions";
import useAlerts from "../hooks/useAlerts";
import SignalCard from "../components/SignalCard";
import PositionCard from "../components/PositionCard";
import AlertBanner from "../components/AlertBanner";
import ConfirmTradeModal from "../components/ConfirmTradeModal";
import api from "../api";

export default function Dashboard() {
  const { signals, loading: mktsLoading, refetch: refetchMarkets } = useMarkets();
  const { open: openPositions, totalPnl, refetch: refetchPositions } = usePositions();
  const { urgent, act, markRead } = useAlerts();
  const [tradeMarket, setTradeMarket] = useState(null);
  const [scanning, setScanning] = useState(false);

  const handleScan = async () => {
    setScanning(true);
    try {
      await api.post("/trigger/scan");
      refetchMarkets();
    } catch {
      // silent
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Urgent Alerts */}
      {urgent.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle size={18} className="text-red-400" />
            <h2 className="text-base font-semibold">Action Required</h2>
            <span className="text-xs bg-red-500/15 text-red-400 px-2 py-0.5 rounded-full font-medium">
              {urgent.length}
            </span>
          </div>
          <div className="space-y-3">
            {urgent.map((a) => (
              <AlertBanner
                key={a.id}
                alert={a}
                onAct={act}
                onDismiss={markRead}
              />
            ))}
          </div>
        </section>
      )}

      {/* New Signals */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <TrendingUp size={18} className="text-brand-400" />
            <h2 className="text-base font-semibold">Signals</h2>
            <span className="text-xs bg-brand-600/15 text-brand-400 px-2 py-0.5 rounded-full font-medium">
              {signals.length}
            </span>
          </div>
          <button
            onClick={handleScan}
            disabled={scanning}
            className="flex items-center gap-2 px-3 py-1.5 bg-surface-2 hover:bg-surface-3 rounded-lg text-xs font-medium text-gray-400 transition-colors disabled:opacity-50"
          >
            <RefreshCw size={14} className={scanning ? "animate-spin" : ""} />
            {scanning ? "Scanning..." : "Scan Now"}
          </button>
        </div>

        {mktsLoading && signals.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            <RefreshCw size={24} className="animate-spin mx-auto mb-3" />
            <p className="text-sm">Loading markets...</p>
          </div>
        ) : signals.length === 0 ? (
          <div className="text-center py-12 bg-surface-1 rounded-xl border border-white/5">
            <TrendingUp size={32} className="mx-auto mb-3 text-gray-600" />
            <p className="text-sm text-gray-400">No signals yet.</p>
            <p className="text-xs text-gray-500 mt-1">
              Click "Scan Now" or wait for the next automatic scan.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {signals
              .sort((a, b) => Math.abs(b.edge) - Math.abs(a.edge))
              .map((m) => (
                <SignalCard
                  key={m.market_id}
                  market={m}
                  onBuy={setTradeMarket}
                />
              ))}
          </div>
        )}
      </section>

      {/* Open Positions */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold">Open Positions</h2>
            <span className="text-xs bg-surface-2 text-gray-400 px-2 py-0.5 rounded-full font-medium">
              {openPositions.length}
            </span>
          </div>
          {totalPnl !== 0 && (
            <span
              className={`text-sm font-semibold ${
                totalPnl >= 0 ? "text-emerald-400" : "text-red-400"
              }`}
            >
              {totalPnl >= 0 ? "+" : ""}${(totalPnl / 100).toFixed(2)}
            </span>
          )}
        </div>

        {openPositions.length === 0 ? (
          <div className="text-center py-8 bg-surface-1 rounded-xl border border-white/5">
            <p className="text-sm text-gray-500">No open positions.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {openPositions.map((p) => (
              <PositionCard key={p.id} position={p} />
            ))}
          </div>
        )}
      </section>

      {/* Trade modal */}
      {tradeMarket && (
        <ConfirmTradeModal
          market={tradeMarket}
          onClose={() => setTradeMarket(null)}
          onSuccess={() => {
            refetchPositions();
            refetchMarkets();
          }}
        />
      )}
    </div>
  );
}
