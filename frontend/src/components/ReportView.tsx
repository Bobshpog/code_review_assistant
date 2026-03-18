import { useMemo, useState } from "react";
import type { Finding, Category } from "../types/review";
import { dedupFindings, type GroupedIssue } from "../utils/dedup";

const SEVERITY_ICONS: Record<string, string> = {
  critical: "🔴",
  warning: "🟡",
  info: "🔵",
};

const CATEGORY_ORDER: Category[] = ["syntax", "security", "performance", "logic", "style"];

const CATEGORY_LABELS: Record<Category, string> = {
  syntax: "Syntax Errors",
  security: "Security Issues",
  performance: "Performance",
  logic: "Logic & Bugs",
  style: "Style & Best Practices",
};

const CATEGORY_COLORS: Record<Category, string> = {
  syntax: "border-red-400",
  security: "border-orange-400",
  performance: "border-blue-400",
  logic: "border-purple-400",
  style: "border-gray-400",
};

function IssueCard({ issue, onLineClick }: { issue: GroupedIssue; onLineClick: (line: number) => void }) {
  const [showSources, setShowSources] = useState(false);

  return (
    <div className="p-3 bg-white border border-gray-200 rounded-lg shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span>{SEVERITY_ICONS[issue.severity] || "⚪"}</span>
          <span className="font-medium text-sm">{issue.title}</span>
        </div>
        <span className="text-xs text-gray-400 whitespace-nowrap">
          {issue.sources.length} source{issue.sources.length > 1 ? "s" : ""}
        </span>
      </div>

      {/* Line reference */}
      {issue.lineStart && (
        <button
          onClick={() => onLineClick(issue.lineStart!)}
          className="text-xs text-blue-500 hover:text-blue-700 mt-1"
        >
          Line {issue.lineStart}
        </button>
      )}

      {/* AI Suggestion */}
      <div className="mt-2 p-2 bg-blue-50 rounded text-sm">
        <p className="text-gray-700">{issue.suggestion}</p>
        {issue.fixedCode && (
          <pre className="mt-2 p-2 bg-gray-900 text-green-400 rounded text-xs overflow-x-auto">
            <code>{issue.fixedCode}</code>
          </pre>
        )}
      </div>

      {/* Collapsible source list */}
      <button
        onClick={() => setShowSources(!showSources)}
        className="mt-2 text-xs text-gray-400 hover:text-gray-600 flex items-center gap-1"
      >
        <span>{showSources ? "▼" : "▶"}</span>
        <span>Sources: {issue.sources.map((s) => s.source).join(", ")}</span>
      </button>

      {showSources && (
        <div className="mt-1 ml-4 space-y-1">
          {issue.sources.map((s, i) => (
            <div key={i} className="text-xs text-gray-500">
              <span className="font-medium text-gray-600">[{s.source}]</span> {s.title}
              {s.description !== s.title && (
                <p className="ml-4 text-gray-400">{s.description}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

interface ReportViewProps {
  findings: Finding[];
  onLineClick: (line: number) => void;
  isComplete: boolean;
}

export function ReportView({ findings, onLineClick, isComplete }: ReportViewProps) {
  const issues = useMemo(() => dedupFindings(findings), [findings]);

  if (!isComplete) {
    return (
      <div className="text-center py-8">
        <p className="text-gray-400 text-sm italic">
          Report will be available when all reviewers complete...
        </p>
      </div>
    );
  }

  if (issues.length === 0) {
    return <p className="text-gray-400 text-sm italic">No issues found</p>;
  }

  const grouped = CATEGORY_ORDER.reduce(
    (acc, cat) => {
      acc[cat] = issues.filter((i) => i.category === cat);
      return acc;
    },
    {} as Record<Category, GroupedIssue[]>,
  );

  return (
    <div>
      {CATEGORY_ORDER.map((cat) => {
        const catIssues = grouped[cat];
        if (!catIssues || catIssues.length === 0) return null;
        return (
          <div key={cat} className={`mb-6 border-l-4 pl-4 ${CATEGORY_COLORS[cat]}`}>
            <h3 className="font-semibold text-sm text-gray-700 mb-2">
              {CATEGORY_LABELS[cat]}{" "}
              <span className="text-gray-400 font-normal">({catIssues.length})</span>
            </h3>
            <div className="space-y-2">
              {catIssues.map((issue, i) => (
                <IssueCard key={`${issue.title}-${i}`} issue={issue} onLineClick={onLineClick} />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
