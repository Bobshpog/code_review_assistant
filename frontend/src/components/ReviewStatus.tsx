import type { Phase, AgentStatus } from "../types/review";

interface ReviewStatusProps {
  phase: Phase;
  toolFindingCount: number;
  toolErrorCount: number;
  agents: Record<string, AgentStatus>;
  agentErrors: Record<string, string>;
}

const STATUS_ICON: Record<AgentStatus, string> = {
  pending: "○",
  running: "◌",
  complete: "✓",
  error: "✗",
};

const STATUS_COLOR: Record<AgentStatus, string> = {
  pending: "text-gray-400",
  running: "text-blue-600 animate-pulse",
  complete: "text-green-600",
  error: "text-red-500",
};

export function ReviewStatus({ phase, toolFindingCount, toolErrorCount, agents, agentErrors }: ReviewStatusProps) {
  if (phase === "idle") return null;

  return (
    <div className="space-y-2 mb-4 p-3 bg-gray-50 rounded-lg text-sm">
      {/* Tool progress */}
      <div className="flex items-center gap-2">
        {phase === "tools" ? (
          <span className="text-blue-600">⟳ Scanning with static analysis tools...</span>
        ) : (
          <span className="text-green-600">
            ✓ {toolFindingCount} findings from tools
            {toolErrorCount > 0 && <span className="text-amber-600"> ({toolErrorCount} tool errors)</span>}
          </span>
        )}
      </div>

      {/* Agent progress */}
      {(phase === "agents" || phase === "done" || phase === "error") && (
        <div className="space-y-1">
          <div className="flex gap-4">
            {Object.entries(agents).map(([name, status]) => (
              <span key={name} className="flex items-center gap-1">
                <span className={STATUS_COLOR[status]}>
                  {STATUS_ICON[status]}
                </span>
                <span className={`capitalize ${status === "error" ? "text-red-500" : ""}`}>{name}</span>
              </span>
            ))}
          </div>
          {/* Show per-agent errors */}
          {Object.entries(agentErrors).map(([name, err]) => (
            <div key={name} className="text-xs text-red-500 pl-2">
              {name}: {err}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
