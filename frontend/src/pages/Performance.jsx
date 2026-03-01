import { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ScatterChart,
  Scatter,
  ZAxis,
} from "recharts";
import { TrendingUp, Target, Percent, DollarSign } from "lucide-react";
import api from "../api";

export default function Performance() {
  const [results, setResults] = useState(null);
  const [calibration, setCalibration] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [resData, calData] = await Promise.all([
          api.get("/backtest/results"),
          api.get("/backtest/chart"),
        ]);
        setResults(resData.data);
        setCalibration(calData.data.calibration || []);
      } catch {
        // silent
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const r = results || {};
  const trades = r.trades || [];

  // Build cumulative PnL data
  let cumPnl = 0;
  const pnlData = trades
    .filter((t) => t.pnl_cents !== 0)
    .map((t, i) => {
      cumPnl += t.pnl_cents || 0;
      return { index: i + 1, pnl: cumPnl / 100 };
    });

  const STATS = [
    {
      label: "Total Trades",
      value: r.total_trades || 0,
      icon: TrendingUp,
    },
    {
      label: "Accuracy",
      value: `${((r.accuracy || 0) * 100).toFixed(1)}%`,
      icon: Target,
      color: r.accuracy > 0.55 ? "text-emerald-400" : "text-gray-200",
    },
    {
      label: "Total P&L",
      value: `$${((r.total_pnl_cents || 0) / 100).toFixed(2)}`,
      icon: DollarSign,
      color: (r.total_pnl_cents || 0) >= 0 ? "text-emerald-400" : "text-red-400",
    },
    {
      label: "Brier Score",
      value: (r.avg_brier_score || 0).toFixed(3),
      icon: Percent,
      color: (r.avg_brier_score || 1) < 0.25 ? "text-emerald-400" : "text-gray-200",
    },
  ];

  return (
    <div className="space-y-8">
      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {STATS.map((s) => (
          <div
            key={s.label}
            className="bg-surface-1 border border-white/5 rounded-xl p-5"
          >
            <s.icon size={18} className="text-gray-500 mb-2" />
            <p className={`text-2xl font-bold ${s.color || "text-gray-200"}`}>
              {s.value}
            </p>
            <p className="text-xs text-gray-500 mt-1">{s.label}</p>
          </div>
        ))}
      </div>

      {/* P&L Chart */}
      {pnlData.length > 0 && (
        <div className="bg-surface-1 border border-white/5 rounded-xl p-5">
          <h3 className="text-sm font-semibold mb-4">Cumulative P&L</h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={pnlData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#222230" />
              <XAxis dataKey="index" stroke="#555" fontSize={12} />
              <YAxis stroke="#555" fontSize={12} tickFormatter={(v) => `$${v}`} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1a1a25",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
                formatter={(v) => [`$${v.toFixed(2)}`, "P&L"]}
              />
              <ReferenceLine y={0} stroke="#555" strokeDasharray="3 3" />
              <Line
                type="monotone"
                dataKey="pnl"
                stroke="#2aa3ff"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Calibration Chart */}
      {calibration.length > 0 && (
        <div className="bg-surface-1 border border-white/5 rounded-xl p-5">
          <h3 className="text-sm font-semibold mb-1">Calibration Chart</h3>
          <p className="text-xs text-gray-500 mb-4">
            Predicted probability vs actual win rate. Perfect calibration = diagonal
            line.
          </p>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={calibration}>
              <CartesianGrid strokeDasharray="3 3" stroke="#222230" />
              <XAxis
                dataKey="bucket"
                stroke="#555"
                fontSize={12}
                tickFormatter={(v) => `${v}-${v + 10}%`}
              />
              <YAxis
                stroke="#555"
                fontSize={12}
                domain={[0, 1]}
                tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1a1a25",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
                formatter={(v) => `${(v * 100).toFixed(1)}%`}
              />
              <Bar
                dataKey="predicted_rate"
                fill="#555"
                name="Predicted"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="actual_rate"
                fill="#2aa3ff"
                name="Actual"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Trade table */}
      {trades.length > 0 && (
        <div className="bg-surface-1 border border-white/5 rounded-xl overflow-hidden">
          <div className="px-5 py-4 border-b border-white/5">
            <h3 className="text-sm font-semibold">All Trades</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs text-gray-500 border-b border-white/5">
                  <th className="text-left px-5 py-3 font-medium">Market</th>
                  <th className="text-center px-3 py-3 font-medium">Signal</th>
                  <th className="text-center px-3 py-3 font-medium">Model</th>
                  <th className="text-center px-3 py-3 font-medium">Market</th>
                  <th className="text-center px-3 py-3 font-medium">Result</th>
                  <th className="text-right px-5 py-3 font-medium">P&L</th>
                </tr>
              </thead>
              <tbody>
                {trades
                  .filter((t) => t.signal !== "NO EDGE")
                  .map((t, i) => (
                    <tr
                      key={i}
                      className="border-b border-white/5 hover:bg-white/[0.02]"
                    >
                      <td className="px-5 py-3 text-gray-300 max-w-[200px] truncate">
                        {t.question || t.market_id}
                      </td>
                      <td className="text-center px-3 py-3">
                        <span
                          className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                            t.signal === "BUY YES"
                              ? "bg-emerald-500/15 text-emerald-400"
                              : "bg-red-500/15 text-red-400"
                          }`}
                        >
                          {t.signal}
                        </span>
                      </td>
                      <td className="text-center px-3 py-3 text-gray-300">
                        {t.model_prob}%
                      </td>
                      <td className="text-center px-3 py-3 text-gray-400">
                        {Math.round(t.market_price * 100)}%
                      </td>
                      <td className="text-center px-3 py-3">
                        <span
                          className={
                            t.was_correct ? "text-emerald-400" : "text-red-400"
                          }
                        >
                          {t.was_correct ? "Correct" : "Wrong"}
                        </span>
                      </td>
                      <td
                        className={`text-right px-5 py-3 font-medium ${
                          (t.pnl_cents || 0) >= 0
                            ? "text-emerald-400"
                            : "text-red-400"
                        }`}
                      >
                        {(t.pnl_cents || 0) >= 0 ? "+" : ""}$
                        {((t.pnl_cents || 0) / 100).toFixed(2)}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Empty state */}
      {trades.length === 0 && (
        <div className="text-center py-16 bg-surface-1 rounded-xl border border-white/5">
          <Target size={32} className="mx-auto mb-3 text-gray-600" />
          <p className="text-sm text-gray-400">No performance data yet.</p>
          <p className="text-xs text-gray-500 mt-1">
            Run a backtest or make some trades to see results here.
          </p>
        </div>
      )}
    </div>
  );
}
