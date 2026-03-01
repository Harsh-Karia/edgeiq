import { TrendingUp, TrendingDown, Clock } from "lucide-react";

export default function PositionCard({ position, onSell }) {
  const pnl = position.unrealized_pnl_cents || position.realized_pnl_cents || 0;
  const pnlDollars = (pnl / 100).toFixed(2);
  const isProfit = pnl >= 0;
  const isOpen = position.status === "open";

  const currentPrice = position.current_price || position.entry_price;
  const priceChange = currentPrice - position.entry_price;

  return (
    <div className="bg-surface-1 border border-white/5 rounded-xl p-4 hover:border-white/10 transition-colors">
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          {/* Side badge */}
          <div className="flex items-center gap-2 mb-2">
            <span
              className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                position.side === "YES"
                  ? "bg-emerald-500/15 text-emerald-400"
                  : "bg-red-500/15 text-red-400"
              }`}
            >
              {position.side}
            </span>
            <span
              className={`text-xs px-2 py-0.5 rounded-full ${
                isOpen
                  ? "bg-blue-500/15 text-blue-400"
                  : "bg-gray-500/15 text-gray-400"
              }`}
            >
              {position.status}
            </span>
          </div>

          {/* Market ID */}
          <p className="text-sm font-medium text-gray-200 truncate">
            {position.market_id}
          </p>

          {/* Price info */}
          <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
            <span>
              Entry: <span className="text-gray-200">{Math.round(position.entry_price * 100)}c</span>
            </span>
            {isOpen && (
              <span>
                Current: <span className="text-gray-200">{Math.round(currentPrice * 100)}c</span>
              </span>
            )}
            <span>
              Contracts: <span className="text-gray-200">{position.num_contracts}</span>
            </span>
          </div>
        </div>

        {/* P&L */}
        <div className="text-right ml-4">
          <div
            className={`flex items-center gap-1 text-lg font-bold ${
              isProfit ? "text-emerald-400" : "text-red-400"
            }`}
          >
            {isProfit ? <TrendingUp size={18} /> : <TrendingDown size={18} />}
            {isProfit ? "+" : ""}${pnlDollars}
          </div>
          <p className="text-xs text-gray-500 mt-1">
            {isOpen ? "unrealized" : "realized"}
          </p>
        </div>
      </div>

      {/* Sell button for open positions */}
      {isOpen && onSell && (
        <button
          onClick={() => onSell(position)}
          className="mt-3 w-full py-2 bg-surface-2 hover:bg-surface-3 rounded-lg text-xs font-medium text-gray-300 transition-colors"
        >
          Sell Position
        </button>
      )}
    </div>
  );
}
