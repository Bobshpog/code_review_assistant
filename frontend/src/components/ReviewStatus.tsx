import type { Phase, AgentStatus } from "../types/review";

interface ReviewStatusProps {
  phase: Phase;
  toolFindingCount: number;
  toolErrorCount: number;
  agents: Record<string, AgentStatus>;
}

const STATUS_ICON: Record<AgentStatus, string> = {
  pending: "○",
  running: "◌",
  complete: "✓",
};

export function ReviewStatus({ phase, toolFindingCount, toolErrorCount, agents }: ReviewStatusProps) {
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
        <div className="flex gap-4">
          {Object.entries(agents).map(([name, status]) => (
            <span key={name} className="flex items-center gap-1">
              <span className={status === "complete" ? "text-green-600" : status === "running" ? "text-blue-600 animate-pulse" : "text-gray-400"}>
                {STATUS_ICON[status]}
              </span>
              <span className="capitalize">{name}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
