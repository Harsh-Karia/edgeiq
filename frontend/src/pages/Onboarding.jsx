import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Zap, ChevronRight, Link as LinkIcon } from "lucide-react";
import api from "../api";

const SPORTS = ["NBA", "NFL", "MLB", "NHL", "NCAAB"];
const STAKES = [
  { label: "$10", value: 1000 },
  { label: "$25", value: 2500 },
  { label: "$50", value: 5000 },
  { label: "$100", value: 10000 },
];

export default function Onboarding() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [sports, setSports] = useState([]);
  const [stake, setStake] = useState(2500);
  const [kalshiEmail, setKalshiEmail] = useState("");
  const [kalshiPassword, setKalshiPassword] = useState("");
  const [connecting, setConnecting] = useState(false);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState(null);

  const toggleSport = (s) =>
    setSports((prev) =>
      prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]
    );

  const connectKalshi = async () => {
    setConnecting(true);
    setError(null);
    try {
      await api.post("/auth/kalshi/connect", {
        kalshi_email: kalshiEmail,
        kalshi_password: kalshiPassword,
      });
      setConnected(true);
    } catch (err) {
      setError(err.response?.data?.detail || "Connection failed");
    } finally {
      setConnecting(false);
    }
  };

  const finish = async () => {
    try {
      await api.put("/settings", {
        sports_preferences: sports,
        default_stake_cents: stake,
      });
    } catch {
      // continue anyway
    }
    navigate("/");
  };

  return (
    <div className="min-h-screen bg-surface-0 flex items-center justify-center p-4">
      <div className="w-full max-w-lg">
        {/* Logo */}
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-10 h-10 rounded-xl bg-brand-600 flex items-center justify-center">
            <Zap size={22} className="text-white" />
          </div>
          <span className="text-2xl font-bold tracking-tight">EdgeIQ</span>
        </div>

        {/* Progress dots */}
        <div className="flex items-center justify-center gap-2 mb-8">
          {[0, 1, 2].map((s) => (
            <div
              key={s}
              className={`w-2 h-2 rounded-full transition-colors ${
                s === step ? "bg-brand-500" : s < step ? "bg-brand-500/50" : "bg-surface-3"
              }`}
            />
          ))}
        </div>

        <div className="bg-surface-1 border border-white/5 rounded-2xl p-8">
          {/* Step 0: Select sports */}
          {step === 0 && (
            <div>
              <h2 className="text-xl font-bold mb-2">What sports do you follow?</h2>
              <p className="text-sm text-gray-400 mb-6">
                We'll find prediction market edges for these sports.
              </p>
              <div className="flex flex-wrap gap-3 mb-8">
                {SPORTS.map((s) => (
                  <button
                    key={s}
                    onClick={() => toggleSport(s)}
                    className={`px-5 py-3 rounded-xl text-sm font-semibold transition-all ${
                      sports.includes(s)
                        ? "bg-brand-600 text-white ring-2 ring-brand-400/50"
                        : "bg-surface-2 text-gray-400 hover:text-gray-200"
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <button
                onClick={() => setStep(1)}
                disabled={sports.length === 0}
                className="w-full py-3 bg-brand-600 hover:bg-brand-700 rounded-xl text-sm font-semibold text-white transition-colors disabled:opacity-30 flex items-center justify-center gap-2"
              >
                Continue
                <ChevronRight size={16} />
              </button>
            </div>
          )}

          {/* Step 1: Stake size */}
          {step === 1 && (
            <div>
              <h2 className="text-xl font-bold mb-2">Default stake size</h2>
              <p className="text-sm text-gray-400 mb-6">
                How much do you want to wager per trade?
              </p>
              <div className="grid grid-cols-2 gap-3 mb-8">
                {STAKES.map(({ label, value }) => (
                  <button
                    key={value}
                    onClick={() => setStake(value)}
                    className={`py-4 rounded-xl text-lg font-bold transition-all ${
                      stake === value
                        ? "bg-brand-600 text-white ring-2 ring-brand-400/50"
                        : "bg-surface-2 text-gray-400 hover:text-gray-200"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <div className="flex gap-3">
                <button
                  onClick={() => setStep(0)}
                  className="flex-1 py-3 bg-surface-2 rounded-xl text-sm font-medium text-gray-400"
                >
                  Back
                </button>
                <button
                  onClick={() => setStep(2)}
                  className="flex-1 py-3 bg-brand-600 hover:bg-brand-700 rounded-xl text-sm font-semibold text-white transition-colors flex items-center justify-center gap-2"
                >
                  Continue
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>
          )}

          {/* Step 2: Connect Kalshi */}
          {step === 2 && (
            <div>
              <h2 className="text-xl font-bold mb-2">Connect Kalshi</h2>
              <p className="text-sm text-gray-400 mb-6">
                Link your Kalshi account to enable trading.
              </p>

              {connected ? (
                <div className="text-center py-6">
                  <div className="w-12 h-12 rounded-full bg-emerald-500/15 flex items-center justify-center mx-auto mb-3">
                    <LinkIcon size={24} className="text-emerald-400" />
                  </div>
                  <p className="text-sm font-medium text-emerald-400">
                    Kalshi account connected!
                  </p>
                </div>
              ) : (
                <div className="space-y-3 mb-6">
                  <input
                    type="email"
                    placeholder="Kalshi email"
                    value={kalshiEmail}
                    onChange={(e) => setKalshiEmail(e.target.value)}
                    className="w-full bg-surface-2 border border-white/10 rounded-lg px-4 py-3 text-sm text-gray-200 placeholder-gray-500 focus:ring-2 focus:ring-brand-500"
                  />
                  <input
                    type="password"
                    placeholder="Kalshi password"
                    value={kalshiPassword}
                    onChange={(e) => setKalshiPassword(e.target.value)}
                    className="w-full bg-surface-2 border border-white/10 rounded-lg px-4 py-3 text-sm text-gray-200 placeholder-gray-500 focus:ring-2 focus:ring-brand-500"
                  />
                  {error && (
                    <p className="text-xs text-red-400">{error}</p>
                  )}
                  <button
                    onClick={connectKalshi}
                    disabled={connecting || !kalshiEmail || !kalshiPassword}
                    className="w-full py-3 bg-surface-2 hover:bg-surface-3 border border-white/10 rounded-lg text-sm font-medium text-gray-200 transition-colors disabled:opacity-30"
                  >
                    {connecting ? "Connecting..." : "Connect Account"}
                  </button>
                </div>
              )}

              <div className="flex gap-3 mt-6">
                <button
                  onClick={() => setStep(1)}
                  className="flex-1 py-3 bg-surface-2 rounded-xl text-sm font-medium text-gray-400"
                >
                  Back
                </button>
                <button
                  onClick={finish}
                  className="flex-1 py-3 bg-brand-600 hover:bg-brand-700 rounded-xl text-sm font-semibold text-white transition-colors flex items-center justify-center gap-2"
                >
                  Get Started
                  <Zap size={16} />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
