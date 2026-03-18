import { useState, useCallback, useRef } from "react";
import type { Finding, Language, Phase, AgentStatus, ReviewSummary, ReportIssue, SSEEvent } from "../types/review";

export interface ReportData {
  issues: ReportIssue[];
  coverage: number;
}

export function useStreamingReview() {
  const [findings, setFindings] = useState<Finding[]>([]);
  const [agents, setAgents] = useState<Record<string, AgentStatus>>({
    security: "pending",
    performance: "pending",
    quality: "pending",
    report: "pending",
  });
  const [summary, setSummary] = useState<ReviewSummary | null>(null);
  const [report, setReport] = useState<ReportData | null>(null);
  const [toolStats, setToolStats] = useState<{ findings: number; errors: number } | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState<string | null>(null);
  const [agentErrors, setAgentErrors] = useState<Record<string, string>>({});
  const abortRef = useRef<AbortController | null>(null);

  const startReview = useCallback(async (code: string, language: Language) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setFindings([]);
    setSummary(null);
    setReport(null);
    setToolStats(null);
    setError(null);
    setAgentErrors({});
    setPhase("tools");
    setAgents({ security: "pending", performance: "pending", quality: "pending", report: "pending" });

    try {
      const response = await fetch("/api/review", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, language }),
        signal: controller.signal,
      });

      if (!response.ok) {
        const err = await response.json();
        setError(err.error || `HTTP ${response.status}`);
        setPhase("error");
        return;
      }

      if (!response.body) {
        setError("Response body is empty");
        setPhase("error");
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6);
          if (!data) continue;

          let event: SSEEvent;
          try {
            event = JSON.parse(data);
          } catch {
            console.warn("Malformed SSE event:", data);
            continue;
          }

          switch (event.type) {
            case "finding":
              setFindings((prev) => [...prev, event.finding]);
              break;
            case "tools_complete":
              setToolStats({ findings: event.finding_count, errors: event.error_count });
              setPhase("agents");
              break;
            case "agent_start":
              setAgents((prev) => ({ ...prev, [event.agent]: "running" }));
              break;
            case "agent_complete":
              setAgents((prev) => ({ ...prev, [event.agent]: event.error ? "error" : "complete" }));
              if (event.error) {
                setAgentErrors((prev) => ({ ...prev, [event.agent]: event.error! }));
              }
              break;
            case "summary":
              setSummary({ summary: event.summary, score: event.score });
              break;
            case "report":
              setReport({ issues: event.issues, coverage: event.coverage });
              setPhase("done");
              break;
            case "error":
              setError(event.error);
              setPhase("error");
              break;
          }
        }
      }

      setPhase((prev) => (prev === "agents" ? "done" : prev));
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof Error ? err.message : "Connection failed");
      setPhase("error");
    }
  }, []);

  const cancelReview = useCallback(() => {
    abortRef.current?.abort();
    setPhase("idle");
  }, []);

  return { findings, agents, agentErrors, summary, report, toolStats, phase, error, startReview, cancelReview };
}
