import { ChevronDown, ChevronRight, Wrench } from "lucide-react";
import { useState } from "react";

function ToolCallItem({ call, index }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border border-white/5 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-3 px-4 py-3 hover:bg-white/5 transition-colors text-left"
      >
        {expanded ? (
          <ChevronDown size={14} className="text-gray-500" />
        ) : (
          <ChevronRight size={14} className="text-gray-500" />
        )}
        <span className="text-xs font-mono bg-brand-600/15 text-brand-400 px-2 py-0.5 rounded">
          {index + 1}
        </span>
        <Wrench size={14} className="text-gray-400" />
        <span className="text-sm font-medium text-gray-200">{call.tool}</span>
        <span className="text-xs text-gray-500 ml-auto font-mono">
          {typeof call.args === "object"
            ? Object.entries(call.args)
                .map(([k, v]) => `${k}=${v}`)
                .join(", ")
            : ""}
        </span>
      </button>

      {expanded && (
        <div className="px-4 pb-3 border-t border-white/5">
          {/* Args */}
          <div className="mt-3">
            <p className="text-xs font-medium text-gray-500 mb-1">Arguments</p>
            <pre className="text-xs text-gray-300 bg-surface-0 rounded-lg p-3 overflow-x-auto">
              {JSON.stringify(call.args, null, 2)}
            </pre>
          </div>
          {/* Result */}
          <div className="mt-3">
            <p className="text-xs font-medium text-gray-500 mb-1">Result</p>
            <pre className="text-xs text-gray-300 bg-surface-0 rounded-lg p-3 overflow-x-auto max-h-48">
              {JSON.stringify(call.result, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AgentTrace({ toolCalls = [] }) {
  if (!toolCalls.length) {
    return (
      <p className="text-sm text-gray-500 italic">
        No tool calls recorded for this analysis.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      <p className="text-xs text-gray-500 mb-3">
        The agent made {toolCalls.length} tool call{toolCalls.length !== 1 && "s"} to
        research this market.
      </p>
      {toolCalls.map((call, i) => (
        <ToolCallItem key={i} call={call} index={i} />
      ))}
    </div>
  );
}
