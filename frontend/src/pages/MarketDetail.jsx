import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, Clock, BarChart3, TrendingUp, Brain, Wrench, FileText } from "lucide-react";
import api from "../api";
import ProbabilityBar from "../components/ProbabilityBar";
import AgentTrace from "../components/AgentTrace";
import ConfirmTradeModal from "../components/ConfirmTradeModal";

export default function MarketDetail() {
  const { marketId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState("factors");
  const [showTrade, setShowTrade] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const { data: d } = await api.get(`/markets/${marketId}`);
        setData(d);
      } catch {
        // handle error
      } finally {
        setLoading(false);
      }
    })();
  }, [marketId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!data || !data.market) {
    return (
      <div className="text-center py-20">
        <p className="text-gray-400">Market not found.</p>
        <button
          onClick={() => navigate("/")}
          className="mt-4 text-sm text-brand-400 hover:underline"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  const { market, analysis } = data;
  const a = analysis || {};

  const TABS = [
    { id: "factors", label: "Key Factors", icon: FileText },
    { id: "trace", label: "Agent Trace", icon: Wrench },
    { id: "reasoning", label: "Reasoning", icon: Brain },
  ];

  // Build a combined object for the trade modal
  const tradeData = {
    market_id: market.id,
    question: market.question,
    yes_price: market.yes_price,
    no_price: market.no_price,
    signal: a.signal,
    edge: a.edge,
    ev: a.ev,
    key_drivers: a.key_factors,
    analysis_id: a.id,
    model_probability: a.model_probability,
    confidence: a.confidence,
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Back button */}
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-2 text-sm text-gray-400 hover:text-gray-200 transition-colors"
      >
        <ArrowLeft size={16} />
        Back
      </button>

      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          {market.sport && (
            <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-brand-600/15 text-brand-400">
              {market.sport}
            </span>
          )}
          <span className="flex items-center gap-1 text-xs text-gray-500">
            <Clock size={12} />
            Closes {market.closes_at || "N/A"}
          </span>
        </div>
        <h1 className="text-xl font-bold text-gray-100">{market.question}</h1>
      </div>

      {/* Stats row */}
      {analysis && (
        <div className="grid grid-cols-4 gap-3">
          {[
            {
              label: "Market Price",
              value: `${Math.round(market.yes_price * 100)}%`,
              icon: BarChart3,
            },
            {
              label: "Model Prob",
              value: `${Math.round(a.model_probability)}%`,
              icon: Brain,
              color: "text-brand-400",
            },
            {
              label: "Edge",
              value: `${(a.edge * 100).toFixed(1)}%`,
              icon: TrendingUp,
              color: a.edge > 0 ? "text-emerald-400" : "text-red-400",
            },
            {
              label: "EV / $1",
              value: `${(a.ev * 100).toFixed(1)}c`,
              icon: TrendingUp,
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="bg-surface-1 border border-white/5 rounded-xl p-4 text-center"
            >
              <stat.icon size={16} className="mx-auto mb-1 text-gray-500" />
              <p className={`text-lg font-bold ${stat.color || "text-gray-200"}`}>
                {stat.value}
              </p>
              <p className="text-xs text-gray-500">{stat.label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Probability bar */}
      {analysis && (
        <div className="bg-surface-1 border border-white/5 rounded-xl p-5">
          <ProbabilityBar
            marketProb={market.yes_price}
            modelProb={a.model_probability}
          />
        </div>
      )}

      {/* Tabs */}
      {analysis && (
        <div>
          <div className="flex border-b border-white/5 mb-4">
            {TABS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => setTab(id)}
                className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  tab === id
                    ? "border-brand-500 text-brand-400"
                    : "border-transparent text-gray-500 hover:text-gray-300"
                }`}
              >
                <Icon size={14} />
                {label}
              </button>
            ))}
          </div>

          <div className="bg-surface-1 border border-white/5 rounded-xl p-5">
            {tab === "factors" && (
              <div>
                {a.key_factors && a.key_factors.length > 0 ? (
                  <ul className="space-y-3">
                    {a.key_factors.map((f, i) => (
                      <li
                        key={i}
                        className="flex items-start gap-3 text-sm text-gray-300"
                      >
                        <span className="w-5 h-5 rounded-full bg-brand-600/15 text-brand-400 flex items-center justify-center text-xs font-medium flex-shrink-0 mt-0.5">
                          {i + 1}
                        </span>
                        {f}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-gray-500 italic">
                    No key factors available.
                  </p>
                )}
              </div>
            )}

            {tab === "trace" && (
              <AgentTrace toolCalls={a.agent_tool_calls || []} />
            )}

            {tab === "reasoning" && (
              <p className="text-sm text-gray-300 leading-relaxed">
                {a.reasoning || "No reasoning available."}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Buy button */}
      {analysis && a.signal && a.signal !== "NO EDGE" && (
        <button
          onClick={() => setShowTrade(true)}
          className={`w-full py-3.5 rounded-xl text-base font-semibold transition-colors ${
            a.signal === "BUY YES"
              ? "bg-emerald-500 hover:bg-emerald-600 text-white"
              : "bg-red-500 hover:bg-red-600 text-white"
          }`}
        >
          {a.signal} @ {a.signal === "BUY YES"
            ? Math.round(market.yes_price * 100)
            : Math.round(market.no_price * 100)}c
        </button>
      )}

      {showTrade && (
        <ConfirmTradeModal
          market={tradeData}
          onClose={() => setShowTrade(false)}
        />
      )}
    </div>
  );
}
