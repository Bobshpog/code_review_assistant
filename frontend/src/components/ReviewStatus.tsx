import type { Phase, AgentStatus } from "../types/review";

interface ReviewStatusProps {
  phase: Phase;
  toolFindingCount: number;
  toolErrorCount: number;
  agents: Record<string, AgentStatus>;
  agentErrors: Record<string, string>;
}

const AGENT_LABELS: Record<string, string> = {
  security: "Security Review",
  performance: "Performance Review",
  quality: "Quality Review",
  report: "Report Aggregation",
};

function StatusBadge({ status, label, error }: { status: string; label: string; error?: string }) {
  const config: Record<string, { icon: string; bg: string; text: string; border: string }> = {
    pending: { icon: "○", bg: "bg-gray-50", text: "text-gray-400", border: "border-gray-200" },
    running: { icon: "⟳", bg: "bg-blue-50", text: "text-blue-600", border: "border-blue-200" },
    complete: { icon: "✓", bg: "bg-green-50", text: "text-green-600", border: "border-green-200" },
    error: { icon: "✗", bg: "bg-red-50", text: "text-red-500", border: "border-red-200" },
  };

  const c = config[status] || config.pending;

  return (
    <div className={`flex-1 p-2 rounded-lg border ${c.bg} ${c.border}`}>
      <div className="flex items-center gap-1.5">
        <span className={`${c.text} ${status === "running" ? "animate-spin" : ""}`}>{c.icon}</span>
        <span className={`text-xs font-medium ${c.text}`}>{label}</span>
      </div>
      {error && <p className="text-xs text-red-400 mt-1 truncate" title={error}>{error}</p>}
    </div>
  );
}

type ToolStatus = "pending" | "running" | "complete";

function getToolStatus(phase: Phase): ToolStatus {
  if (phase === "tools") return "running";
  if (phase === "idle") return "pending";
  return "complete";
}

function getPostProcessStatus(phase: Phase): string {
  if (phase === "done") return "complete";
  if (phase === "idle" || phase === "tools" || phase === "agents") return "pending";
  return "pending";
}

export function ReviewStatus({ phase, toolFindingCount, toolErrorCount, agents, agentErrors }: ReviewStatusProps) {
  if (phase === "idle") return null;

  const toolStatus = getToolStatus(phase);
  const postStatus = getPostProcessStatus(phase);

  return (
    <div className="mb-4 space-y-3">
      {/* Pipeline header */}
      <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Review Pipeline</div>

      {/* Step 1: Static Analysis Tools */}
      <div className={`p-3 rounded-lg border ${
        toolStatus === "running" ? "bg-blue-50 border-blue-200" :
        toolStatus === "complete" ? "bg-green-50 border-green-200" :
        "bg-gray-50 border-gray-200"
      }`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className={
              toolStatus === "running" ? "text-blue-600 animate-spin" :
              toolStatus === "complete" ? "text-green-600" :
              "text-gray-400"
            }>
              {toolStatus === "running" ? "⟳" : toolStatus === "complete" ? "✓" : "○"}
            </span>
            <span className="text-sm font-medium">Static Analysis</span>
          </div>
          {toolStatus === "complete" && (
            <span className="text-xs text-gray-500">
              {toolFindingCount} findings
              {toolErrorCount > 0 && <span className="text-amber-500"> · {toolErrorCount} errors</span>}
            </span>
          )}
          {toolStatus === "running" && (
            <span className="text-xs text-blue-500">Running 5 tools in parallel...</span>
          )}
        </div>
      </div>

      {/* Step 2: AI Reviewers — always visible */}
      <div className="flex gap-2">
        {Object.entries(agents).map(([name, status]) => (
          <StatusBadge
            key={name}
            status={status}
            label={AGENT_LABELS[name] || name}
            error={agentErrors[name]}
          />
        ))}
      </div>

      {/* Step 3: Post-processing */}
      <div className={`p-3 rounded-lg border ${
        postStatus === "complete" ? "bg-green-50 border-green-200" :
        "bg-gray-50 border-gray-200"
      }`}>
        <div className="flex items-center gap-2">
          <span className={postStatus === "complete" ? "text-green-600" : "text-gray-400"}>
            {postStatus === "complete" ? "✓" : "○"}
          </span>
          <span className="text-sm font-medium">Dedup, Score & Rank</span>
          {postStatus === "complete" && (
            <span className="text-xs text-gray-500 ml-auto">Complete</span>
          )}
        </div>
      </div>
    </div>
  );
}
