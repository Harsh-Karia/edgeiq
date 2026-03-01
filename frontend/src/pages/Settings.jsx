import { useState, useEffect } from "react";
import { Save, Check, Link as LinkIcon } from "lucide-react";
import api from "../api";

const SPORTS = ["NBA", "NFL", "MLB", "NHL", "NCAAB"];

export default function SettingsPage() {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get("/settings");
        setSettings(data);
      } catch {
        // silent
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put("/settings", {
        sports_preferences: settings.sports_preferences,
        default_stake_cents: settings.default_stake_cents,
        min_edge_threshold: settings.min_edge_threshold,
        autopilot_enabled: settings.autopilot_enabled,
        autopilot_min_confidence: settings.autopilot_min_confidence,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch {
      // silent
    } finally {
      setSaving(false);
    }
  };

  const toggleSport = (sport) => {
    const prefs = settings.sports_preferences || [];
    setSettings({
      ...settings,
      sports_preferences: prefs.includes(sport)
        ? prefs.filter((s) => s !== sport)
        : [...prefs, sport],
    });
  };

  if (loading || !settings) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-2xl space-y-8">
      {/* Sports preferences */}
      <section className="bg-surface-1 border border-white/5 rounded-xl p-6">
        <h3 className="text-sm font-semibold mb-1">Sports Preferences</h3>
        <p className="text-xs text-gray-500 mb-4">
          Select the sports you want to track signals for.
        </p>
        <div className="flex flex-wrap gap-2">
          {SPORTS.map((sport) => {
            const active = (settings.sports_preferences || []).includes(sport);
            return (
              <button
                key={sport}
                onClick={() => toggleSport(sport)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-brand-600 text-white"
                    : "bg-surface-2 text-gray-400 hover:text-gray-200"
                }`}
              >
                {sport}
              </button>
            );
          })}
        </div>
      </section>

      {/* Stake size */}
      <section className="bg-surface-1 border border-white/5 rounded-xl p-6">
        <h3 className="text-sm font-semibold mb-1">Default Stake</h3>
        <p className="text-xs text-gray-500 mb-4">
          Amount to wager per trade (in cents).
        </p>
        <div className="flex gap-2">
          {[1000, 2500, 5000, 10000].map((v) => (
            <button
              key={v}
              onClick={() =>
                setSettings({ ...settings, default_stake_cents: v })
              }
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                settings.default_stake_cents === v
                  ? "bg-brand-600 text-white"
                  : "bg-surface-2 text-gray-400 hover:text-gray-200"
              }`}
            >
              ${v / 100}
            </button>
          ))}
        </div>
      </section>

      {/* Edge threshold */}
      <section className="bg-surface-1 border border-white/5 rounded-xl p-6">
        <h3 className="text-sm font-semibold mb-1">Minimum Edge Threshold</h3>
        <p className="text-xs text-gray-500 mb-4">
          Only show signals with at least this much edge.
        </p>
        <div className="flex items-center gap-4">
          <input
            type="range"
            min={0.03}
            max={0.2}
            step={0.01}
            value={settings.min_edge_threshold}
            onChange={(e) =>
              setSettings({
                ...settings,
                min_edge_threshold: parseFloat(e.target.value),
              })
            }
            className="flex-1 accent-brand-500"
          />
          <span className="text-sm font-semibold text-gray-200 w-12 text-right">
            {(settings.min_edge_threshold * 100).toFixed(0)}%
          </span>
        </div>
      </section>

      {/* Autopilot */}
      <section className="bg-surface-1 border border-white/5 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-semibold">Autopilot</h3>
            <p className="text-xs text-gray-500">
              Automatically place trades when signals meet criteria.
            </p>
          </div>
          <button
            onClick={() =>
              setSettings({
                ...settings,
                autopilot_enabled: !settings.autopilot_enabled,
              })
            }
            className={`w-11 h-6 rounded-full relative transition-colors ${
              settings.autopilot_enabled ? "bg-emerald-500" : "bg-surface-3"
            }`}
          >
            <div
              className={`w-4 h-4 rounded-full bg-white absolute top-1 transition-all ${
                settings.autopilot_enabled ? "left-6" : "left-1"
              }`}
            />
          </button>
        </div>

        {settings.autopilot_enabled && (
          <div>
            <label className="text-xs text-gray-400 mb-2 block">
              Minimum Confidence
            </label>
            <div className="flex gap-2">
              {["low", "medium", "high"].map((c) => (
                <button
                  key={c}
                  onClick={() =>
                    setSettings({
                      ...settings,
                      autopilot_min_confidence: c,
                    })
                  }
                  className={`px-4 py-2 rounded-lg text-sm font-medium capitalize transition-colors ${
                    settings.autopilot_min_confidence === c
                      ? "bg-brand-600 text-white"
                      : "bg-surface-2 text-gray-400 hover:text-gray-200"
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Kalshi connection */}
      <section className="bg-surface-1 border border-white/5 rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold">Kalshi Account</h3>
            <p className="text-xs text-gray-500">
              {settings.kalshi_connected
                ? "Connected"
                : "Not connected — connect to enable trading."}
            </p>
          </div>
          <span
            className={`flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full ${
              settings.kalshi_connected
                ? "bg-emerald-500/15 text-emerald-400"
                : "bg-gray-500/15 text-gray-400"
            }`}
          >
            <LinkIcon size={12} />
            {settings.kalshi_connected ? "Connected" : "Not Connected"}
          </span>
        </div>
      </section>

      {/* Save button */}
      <button
        onClick={handleSave}
        disabled={saving}
        className="w-full py-3 bg-brand-600 hover:bg-brand-700 rounded-xl text-sm font-semibold text-white transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
      >
        {saved ? (
          <>
            <Check size={16} />
            Saved
          </>
        ) : saving ? (
          "Saving..."
        ) : (
          <>
            <Save size={16} />
            Save Settings
          </>
        )}
      </button>
    </div>
  );
}
