import type { Finding } from "../types/review";
import { SourceBadge } from "./SourceBadge";
import { SuggestionBlock } from "./SuggestionBlock";

const SEVERITY_ICONS: Record<string, string> = {
  critical: "🔴",
  warning: "🟡",
  info: "🔵",
};

interface FindingCardProps {
  finding: Finding;
  onLineClick: (line: number) => void;
}

export function FindingCard({ finding, onLineClick }: FindingCardProps) {
  return (
    <div className="p-3 bg-white border border-gray-200 rounded-lg shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span>{SEVERITY_ICONS[finding.severity] || "⚪"}</span>
          <span className="font-medium text-sm">{finding.title}</span>
        </div>
        <SourceBadge source={finding.source} />
      </div>

      {finding.line_range && (
        <button
          onClick={() => onLineClick(finding.line_range!.start)}
          className="text-xs text-blue-500 hover:text-blue-700 mt-1"
        >
          Line {finding.line_range.start}
          {finding.line_range.end !== finding.line_range.start && `–${finding.line_range.end}`}
        </button>
      )}

      <p className="text-sm text-gray-600 mt-2">{finding.description}</p>

      <SuggestionBlock suggestion={finding.suggestion} fixedCode={finding.fixed_code} />
    </div>
  );
}
