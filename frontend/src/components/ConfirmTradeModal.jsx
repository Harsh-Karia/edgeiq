import { useState } from "react";
import { X, TrendingUp, Shield } from "lucide-react";
import api from "../api";

export default function ConfirmTradeModal({ market, onClose, onSuccess }) {
  const [stake, setStake] = useState(2500);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  if (!market) return null;

  const isYes = market.signal === "BUY YES";
  const side = isYes ? "YES" : "NO";
  const entryPrice = isYes ? market.yes_price : market.no_price;
  const priceCents = Math.round(entryPrice * 100);
  const numContracts = Math.max(1, Math.floor(stake / priceCents));
  const potentialPayout = numContracts * (100 - priceCents);
  const cost = numContracts * priceCents;

  const handleConfirm = async () => {
    try {
      setLoading(true);
      setError(null);
      await api.post("/positions", {
        market_id: market.market_id,
        analysis_id: market.analysis_id || market.market_id,
        side,
        stake_cents: stake,
      });
      onSuccess?.();
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-surface-1 border border-white/10 rounded-2xl w-full max-w-md mx-4 overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-white/5">
          <h2 className="text-lg font-semibold">Confirm Trade</h2>
          <button onClick={onClose} className="p-1 rounded hover:bg-white/5">
            <X size={20} className="text-gray-400" />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4">
          {/* Question */}
          <p className="text-sm text-gray-300">{market.question}</p>

          {/* Trade details */}
          <div className="bg-surface-2 rounded-xl p-4 space-y-3">
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Side</span>
              <span
                className={`font-semibold ${
                  isYes ? "text-emerald-400" : "text-red-400"
                }`}
              >
                {side}
              </span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Entry Price</span>
              <span className="text-gray-200">{priceCents}c</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Contracts</span>
              <span className="text-gray-200">{numContracts}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Cost</span>
              <span className="text-gray-200">${(cost / 100).toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-sm border-t border-white/5 pt-3">
              <span className="text-gray-400">Potential Payout</span>
              <span className="text-emerald-400 font-semibold">
                ${(potentialPayout / 100).toFixed(2)}
              </span>
            </div>
          </div>

          {/* Stake input */}
          <div>
            <label className="text-xs text-gray-400 mb-1 block">
              Stake (cents)
            </label>
            <input
              type="number"
              value={stake}
              onChange={(e) => setStake(Number(e.target.value))}
              className="w-full bg-surface-2 border border-white/10 rounded-lg px-3 py-2 text-sm text-gray-200 focus:ring-2 focus:ring-brand-500 focus:border-transparent"
            />
            <div className="flex gap-2 mt-2">
              {[1000, 2500, 5000, 10000].map((v) => (
                <button
                  key={v}
                  onClick={() => setStake(v)}
                  className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${
                    stake === v
                      ? "bg-brand-600 text-white"
                      : "bg-surface-2 text-gray-400 hover:text-gray-200"
                  }`}
                >
                  ${v / 100}
                </button>
              ))}
            </div>
          </div>

          {/* Key factors */}
          {market.key_drivers && market.key_drivers.length > 0 && (
            <div className="bg-surface-2 rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <Shield size={14} className="text-brand-400" />
                <span className="text-xs font-medium text-gray-300">
                  Key Factors
                </span>
              </div>
              <ul className="space-y-1">
                {market.key_drivers.slice(0, 3).map((f, i) => (
                  <li key={i} className="text-xs text-gray-400">
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {error && (
            <p className="text-sm text-red-400 bg-red-500/10 rounded-lg px-3 py-2">
              {error}
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="flex gap-3 p-5 border-t border-white/5">
          <button
            onClick={onClose}
            className="flex-1 py-2.5 rounded-lg bg-surface-2 text-sm font-medium text-gray-300 hover:bg-surface-3 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleConfirm}
            disabled={loading}
            className={`flex-1 py-2.5 rounded-lg text-sm font-semibold text-white transition-colors ${
              isYes
                ? "bg-emerald-500 hover:bg-emerald-600"
                : "bg-red-500 hover:bg-red-600"
            } disabled:opacity-50`}
          >
            {loading ? "Placing..." : `Confirm ${side}`}
          </button>
        </div>
      </div>
    </div>
  );
}
