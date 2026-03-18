// Enums (match backend StrEnum values)
export type Language = "python" | "typescript" | "java";
export type Severity = "critical" | "warning" | "info";
export type Category = "syntax" | "security" | "performance" | "logic" | "style";
export type Source = "tree-sitter" | "semgrep" | "lizard" | "ruff" | "biome" | "ai";
export type Phase = "idle" | "tools" | "agents" | "done" | "error";
export type AgentStatus = "pending" | "running" | "complete" | "error";

// Domain models
export interface LineRange {
  start: number;
  end: number;
}

export interface Finding {
  category: Category;
  severity: Severity;
  source: Source;
  title: string;
  description: string;
  line_range: LineRange | null;
  suggestion: string;
  fixed_code: string | null;
}

export interface ReviewSummary {
  summary: string;
  score: number;
}

// AI-aggregated report issue (grouped findings)
export interface ReportIssue {
  title: string;
  category: string;
  severity: string;
  line_start: number | null;
  suggestion: string;
  fixed_code: string | null;
  source_indices: number[]; // indices into the findings array
}

// SSE events (discriminated union on `type`)
export type SSEEvent =
  | { type: "tools_start" }
  | { type: "tools_complete"; finding_count: number; error_count: number }
  | { type: "finding"; finding: Finding }
  | { type: "agent_start"; agent: string }
  | { type: "agent_complete"; agent: string; finding_count: number; error?: string }
  | { type: "summary"; summary: string; score: number }
  | { type: "report"; issues: ReportIssue[]; coverage: number }
  | { type: "error"; error: string; detail?: string };
