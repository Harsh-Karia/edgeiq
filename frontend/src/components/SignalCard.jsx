import { useNavigate } from "react-router-dom";
import { ArrowUpRight, ArrowDownRight, TrendingUp } from "lucide-react";
import ProbabilityBar from "./ProbabilityBar";

const SPORT_COLORS = {
  NBA: "bg-orange-500/15 text-orange-400",
  NFL: "bg-green-500/15 text-green-400",
  MLB: "bg-blue-500/15 text-blue-400",
  NHL: "bg-cyan-500/15 text-cyan-400",
  NCAAB: "bg-purple-500/15 text-purple-400",
};

export default function SignalCard({ market, onBuy }) {
  const navigate = useNavigate();
  const isYes = market.signal === "BUY YES";
  const edge = Math.abs(market.edge * 100).toFixed(1);
  const ev = (market.ev * 100).toFixed(1);

  return (
    <div
      className="bg-surface-1 border border-white/5 rounded-xl p-5 hover:border-white/10 transition-colors cursor-pointer"
      onClick={() => navigate(`/markets/${market.market_id}`)}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          {market.sport && (
            <span
              className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                SPORT_COLORS[market.sport] || "bg-gray-500/15 text-gray-400"
              }`}
            >
              {market.sport}
            </span>
          )}
          <span
            className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
              isYes
                ? "bg-emerald-500/15 text-emerald-400"
                : "bg-red-500/15 text-red-400"
            }`}
          >
            {market.signal}
          </span>
        </div>
        <span className="text-xs text-gray-500">
          {market.confidence} conf.
        </span>
      </div>

      {/* Question */}
      <h3 className="text-sm font-medium text-gray-100 mb-4 line-clamp-2">
        {market.question}
      </h3>

      {/* Probability bar */}
      <ProbabilityBar
        marketProb={market.yes_price}
        modelProb={market.model_probability}
      />

      {/* Stats row */}
      <div className="flex items-center gap-4 mt-4 text-xs">
        <div className="flex items-center gap-1">
          <TrendingUp size={14} className="text-brand-400" />
          <span className="text-gray-400">Edge</span>
          <span className="text-gray-200 font-semibold">{edge}%</span>
        </div>
        <div>
          <span className="text-gray-400">EV </span>
          <span className="text-gray-200 font-semibold">{ev}c/$</span>
        </div>
      </div>

      {/* Buy button */}
      <button
        onClick={(e) => {
          e.stopPropagation();
          onBuy?.(market);
        }}
        className={`w-full mt-4 py-2.5 rounded-lg text-sm font-semibold transition-colors ${
          isYes
            ? "bg-emerald-500 hover:bg-emerald-600 text-white"
            : "bg-red-500 hover:bg-red-600 text-white"
        }`}
      >
        {market.signal} @ {isYes ? Math.round(market.yes_price * 100) : Math.round(market.no_price * 100)}c
      </button>
    </div>
  );
}
