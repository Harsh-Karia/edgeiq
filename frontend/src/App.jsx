import { Routes, Route, NavLink, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  TrendingUp,
  Briefcase,
  BarChart3,
  Settings,
  Bell,
  Zap,
} from "lucide-react";
import { useState } from "react";
import Dashboard from "./pages/Dashboard";
import Positions from "./pages/Positions";
import MarketDetail from "./pages/MarketDetail";
import Performance from "./pages/Performance";
import SettingsPage from "./pages/Settings";
import Onboarding from "./pages/Onboarding";
import useAlerts from "./hooks/useAlerts";

const NAV = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/positions", icon: Briefcase, label: "Positions" },
  { to: "/performance", icon: BarChart3, label: "Performance" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

function App() {
  const [autopilot, setAutopilot] = useState(false);
  const { alerts } = useAlerts();
  const unread = alerts.filter((a) => !a.is_read).length;
  const location = useLocation();

  if (location.pathname === "/onboarding") {
    return <Onboarding />;
  }

  return (
    <div className="min-h-screen flex">
      {/* Sidebar */}
      <aside className="w-64 bg-surface-1 border-r border-white/5 flex flex-col fixed h-screen">
        {/* Logo */}
        <div className="px-6 py-5 flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <Zap size={18} className="text-white" />
          </div>
          <span className="text-xl font-bold tracking-tight">EdgeIQ</span>
        </div>

        {/* Nav links */}
        <nav className="flex-1 px-3 space-y-1 mt-4">
          {NAV.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-brand-600/10 text-brand-400"
                    : "text-gray-400 hover:text-gray-200 hover:bg-white/5"
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Autopilot toggle */}
        <div className="px-4 py-4 border-t border-white/5">
          <button
            onClick={() => setAutopilot(!autopilot)}
            className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
              autopilot
                ? "bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30"
                : "bg-surface-2 text-gray-400 hover:text-gray-200"
            }`}
          >
            <div className="flex items-center gap-2">
              <Zap size={16} />
              Autopilot
            </div>
            <div
              className={`w-9 h-5 rounded-full relative transition-colors ${
                autopilot ? "bg-emerald-500" : "bg-surface-3"
              }`}
            >
              <div
                className={`w-3.5 h-3.5 rounded-full bg-white absolute top-0.5 transition-all ${
                  autopilot ? "left-[18px]" : "left-1"
                }`}
              />
            </div>
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 ml-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-surface-0/80 backdrop-blur-lg border-b border-white/5">
          <div className="flex items-center justify-between px-8 py-4">
            <h1 className="text-lg font-semibold">
              {NAV.find(
                (n) =>
                  n.to === location.pathname ||
                  (n.to === "/" && location.pathname === "/")
              )?.label || "Market Detail"}
            </h1>
            <div className="flex items-center gap-4">
              <button className="relative p-2 rounded-lg hover:bg-white/5 transition-colors">
                <Bell size={20} className="text-gray-400" />
                {unread > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 w-5 h-5 rounded-full bg-red-500 text-white text-xs flex items-center justify-center font-medium">
                    {unread}
                  </span>
                )}
              </button>
            </div>
          </div>
        </header>

        {/* Page content */}
        <div className="p-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/positions" element={<Positions />} />
            <Route path="/markets/:marketId" element={<MarketDetail />} />
            <Route path="/performance" element={<Performance />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/onboarding" element={<Onboarding />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

export default App;
