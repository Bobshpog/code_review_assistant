import type { Phase, AgentStatus } from "../types/review";

interface ReviewStatusProps {
  phase: Phase;
  toolFindingCount: number;
  toolErrorCount: number;
  agents: Record<string, AgentStatus>;
  agentErrors: Record<string, string>;
}

const AGENT_LABELS: Record<string, string> = {
  security: "Security",
  performance: "Performance",
  quality: "Quality",
  report: "Report",
};

function StatusBadge({ status, label, error }: { status: string; label: string; error?: string }) {
  const config: Record<string, { icon: string; bg: string; text: string; border: string }> = {
    pending: { icon: "○", bg: "bg-gray-50", text: "text-gray-400", border: "border-gray-200" },
    running: { icon: "⟳", bg: "bg-blue-50", text: "text-blue-600", border: "border-blue-300" },
    complete: { icon: "✓", bg: "bg-green-50", text: "text-green-600", border: "border-green-300" },
    error: { icon: "✗", bg: "bg-red-50", text: "text-red-500", border: "border-red-300" },
  };

  const c = config[status] || config.pending;

  return (
    <div className={`flex-1 px-2.5 py-1.5 rounded-md border ${c.bg} ${c.border} transition-colors`}>
      <div className="flex items-center gap-1.5">
        <span className={`text-xs ${c.text} ${status === "running" ? "animate-spin" : ""}`}>{c.icon}</span>
        <span className={`text-xs font-medium ${c.text}`}>{label}</span>
      </div>
      {error && <p className="text-[10px] text-red-400 mt-0.5 truncate" title={error}>{error}</p>}
    </div>
  );
}

type StepStatus = "pending" | "running" | "complete";

function getToolStatus(phase: Phase): StepStatus {
  if (phase === "tools") return "running";
  if (phase === "idle") return "pending";
  return "complete";
}

export function ReviewStatus({ phase, toolFindingCount, toolErrorCount, agents, agentErrors }: ReviewStatusProps) {
  if (phase === "idle") return null;

  const toolStatus = getToolStatus(phase);

  return (
    <div className="mb-3 space-y-2">
      {/* Step 1: Static Analysis */}
      <div className={`px-3 py-2 rounded-md border transition-colors ${
        toolStatus === "running" ? "bg-blue-50 border-blue-200" :
        toolStatus === "complete" ? "bg-green-50 border-green-200" :
        "bg-gray-50 border-gray-200"
      }`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className={`text-xs ${
              toolStatus === "running" ? "text-blue-600 animate-spin" :
              toolStatus === "complete" ? "text-green-600" :
              "text-gray-400"
            }`}>
              {toolStatus === "running" ? "⟳" : toolStatus === "complete" ? "✓" : "○"}
            </span>
            <span className="text-xs font-medium">Static Analysis</span>
          </div>
          {toolStatus === "complete" && (
            <span className="text-[11px] text-gray-500">
              {toolFindingCount} findings
              {toolErrorCount > 0 && <span className="text-amber-500"> · {toolErrorCount} errors</span>}
            </span>
          )}
          {toolStatus === "running" && (
            <span className="text-[11px] text-blue-500">Running tools...</span>
          )}
        </div>
      </div>

      {/* Step 2: AI Reviewers + Report — always visible */}
      <div className="flex gap-1.5">
        {Object.entries(agents).map(([name, status]) => (
          <StatusBadge
            key={name}
            status={status}
            label={AGENT_LABELS[name] || name}
            error={agentErrors[name]}
          />
        ))}
      </div>
    </div>
  );
}
