export default function ProbabilityBar({ marketProb, modelProb, className = "" }) {
  const market = Math.round(marketProb * 100);
  const model = Math.round(modelProb);
  const edge = model - market;

  return (
    <div className={`space-y-2 ${className}`}>
      {/* Bar */}
      <div className="relative h-6 bg-surface-3 rounded-full overflow-hidden">
        {/* Market price */}
        <div
          className="absolute inset-y-0 left-0 bg-gray-500/40 rounded-full"
          style={{ width: `${market}%` }}
        />
        {/* Model probability */}
        <div
          className={`absolute inset-y-0 left-0 rounded-full ${
            edge > 0 ? "bg-emerald-500/60" : "bg-red-400/50"
          }`}
          style={{ width: `${model}%` }}
        />
        {/* Market marker */}
        <div
          className="absolute inset-y-0 w-0.5 bg-white/70"
          style={{ left: `${market}%` }}
        />
      </div>

      {/* Labels */}
      <div className="flex justify-between text-xs">
        <span className="text-gray-400">
          Market: <span className="text-gray-200 font-medium">{market}%</span>
        </span>
        <span className="text-gray-400">
          Model: <span className={`font-medium ${edge > 0 ? "text-emerald-400" : "text-red-400"}`}>{model}%</span>
        </span>
        <span className={`font-semibold ${edge > 0 ? "text-emerald-400" : edge < 0 ? "text-red-400" : "text-gray-400"}`}>
          {edge > 0 ? "+" : ""}{edge}% edge
        </span>
      </div>
    </div>
  );
}
