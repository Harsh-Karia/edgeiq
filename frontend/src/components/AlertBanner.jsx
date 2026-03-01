import { AlertTriangle, Info, AlertCircle, X } from "lucide-react";

const SEVERITY_STYLES = {
  urgent: {
    bg: "bg-red-500/10 border-red-500/30",
    icon: AlertTriangle,
    iconColor: "text-red-400",
  },
  warning: {
    bg: "bg-amber-500/10 border-amber-500/30",
    icon: AlertCircle,
    iconColor: "text-amber-400",
  },
  info: {
    bg: "bg-blue-500/10 border-blue-500/30",
    icon: Info,
    iconColor: "text-blue-400",
  },
};

export default function AlertBanner({ alert, onAct, onDismiss }) {
  const style = SEVERITY_STYLES[alert.severity] || SEVERITY_STYLES.info;
  const Icon = style.icon;

  return (
    <div className={`rounded-xl border p-4 ${style.bg}`}>
      <div className="flex items-start gap-3">
        <Icon size={20} className={`mt-0.5 flex-shrink-0 ${style.iconColor}`} />
        <div className="flex-1 min-w-0">
          <p className="text-sm text-gray-200">{alert.message}</p>

          {/* Action buttons */}
          {alert.action_options && !alert.is_acted_on && (
            <div className="flex gap-2 mt-3">
              {alert.action_options.map((opt) => (
                <button
                  key={opt.action}
                  onClick={() => onAct?.(alert.id, opt.action)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    opt.action === "sell"
                      ? "bg-red-500 hover:bg-red-600 text-white"
                      : "bg-surface-2 hover:bg-surface-3 text-gray-300"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          )}
        </div>
        <button
          onClick={() => onDismiss?.(alert.id)}
          className="p-1 rounded hover:bg-white/5 text-gray-500"
        >
          <X size={16} />
        </button>
      </div>
    </div>
  );
}
