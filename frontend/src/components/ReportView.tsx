import { useState } from "react";
import type { Finding, Category, ReportIssue } from "../types/review";
import type { ReportData } from "../hooks/useStreamingReview";

const SEVERITY_ICONS: Record<string, string> = {
  critical: "🔴",
  warning: "🟡",
  info: "🔵",
};

const CATEGORY_ORDER: Category[] = ["syntax", "security", "performance", "logic", "style"];

const CATEGORY_LABELS: Record<string, string> = {
  syntax: "Syntax Errors",
  security: "Security Issues",
  performance: "Performance",
  logic: "Logic & Bugs",
  style: "Style & Best Practices",
};

const CATEGORY_COLORS: Record<string, string> = {
  syntax: "border-red-400",
  security: "border-orange-400",
  performance: "border-blue-400",
  logic: "border-purple-400",
  style: "border-gray-400",
};

function IssueCard({
  issue,
  findings,
  onLineClick,
}: {
  issue: ReportIssue;
  findings: Finding[];
  onLineClick: (line: number) => void;
}) {
  const [showSources, setShowSources] = useState(false);

  // Resolve source findings from indices
  const sourcedFindings = issue.source_indices
    .map((i) => findings[i])
    .filter(Boolean);

  return (
    <div className="p-3 bg-white border border-gray-200 rounded-lg shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span>{SEVERITY_ICONS[issue.severity] || "⚪"}</span>
          <span className="font-medium text-sm">{issue.title}</span>
        </div>
        <span className="text-xs text-gray-400 whitespace-nowrap">
          {sourcedFindings.length} source{sourcedFindings.length !== 1 ? "s" : ""}
        </span>
      </div>

      {/* Line reference */}
      {issue.line_start && (
        <button
          onClick={() => onLineClick(issue.line_start!)}
          className="text-xs text-blue-500 hover:text-blue-700 mt-1"
        >
          Line {issue.line_start}
        </button>
      )}

      {/* AI Suggestion */}
      <div className="mt-2 p-2 bg-blue-50 rounded text-sm">
        <p className="text-gray-700">{issue.suggestion}</p>
        {issue.fixed_code && (
          <pre className="mt-2 p-2 bg-gray-900 text-green-400 rounded text-xs overflow-x-auto">
            <code>{issue.fixed_code}</code>
          </pre>
        )}
      </div>

      {/* Collapsible source list */}
      <button
        onClick={() => setShowSources(!showSources)}
        className="mt-2 text-xs text-gray-400 hover:text-gray-600 flex items-center gap-1"
      >
        <span>{showSources ? "▼" : "▶"}</span>
        <span>
          Sources: {[...new Set(sourcedFindings.map((f) => f.source))].join(", ")}
        </span>
      </button>

      {showSources && (
        <div className="mt-1 ml-4 space-y-1.5">
          {sourcedFindings.map((f, i) => (
            <div key={i} className="text-xs border-l-2 border-gray-200 pl-2">
              <div className="flex items-center gap-1">
                <span className="font-medium text-gray-600">[{f.source}]</span>
                <span className="text-gray-500">{f.title}</span>
              </div>
              <p className="text-gray-400 mt-0.5">{f.description}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

interface ReportViewProps {
  report: ReportData | null;
  findings: Finding[];
  onLineClick: (line: number) => void;
}

export function ReportView({ report, findings, onLineClick }: ReportViewProps) {
  if (!report) {
    return (
      <div className="text-center py-8">
        <p className="text-gray-400 text-sm italic">
          Report will be available when all reviewers complete...
        </p>
      </div>
    );
  }

  if (report.issues.length === 0) {
    return <p className="text-gray-400 text-sm italic">No issues found</p>;
  }

  // Group issues by category
  const grouped: Record<string, ReportIssue[]> = {};
  for (const issue of report.issues) {
    const cat = issue.category;
    if (!grouped[cat]) grouped[cat] = [];
    grouped[cat].push(issue);
  }

  return (
    <div>
      {/* Coverage warning */}
      {report.coverage < 1.0 && (
        <div className="mb-3 p-2 bg-amber-50 border border-amber-200 rounded text-xs text-amber-700">
          ⚠ Report covers {Math.round(report.coverage * 100)}% of findings.
          Some findings were added back after AI grouping missed them.
        </div>
      )}

      {/* Grouped issues by category */}
      {CATEGORY_ORDER.map((cat) => {
        const catIssues = grouped[cat];
        if (!catIssues || catIssues.length === 0) return null;
        return (
          <div key={cat} className={`mb-6 border-l-4 pl-4 ${CATEGORY_COLORS[cat] || "border-gray-400"}`}>
            <h3 className="font-semibold text-sm text-gray-700 mb-2">
              {CATEGORY_LABELS[cat] || cat}{" "}
              <span className="text-gray-400 font-normal">({catIssues.length})</span>
            </h3>
            <div className="space-y-2">
              {catIssues.map((issue, i) => (
                <IssueCard
                  key={`${issue.title}-${i}`}
                  issue={issue}
                  findings={findings}
                  onLineClick={onLineClick}
                />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
