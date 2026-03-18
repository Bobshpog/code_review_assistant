import type { Finding, ReviewSummary, Language, Category, ReportIssue } from "../types/review";
import type { ReportData } from "../hooks/useStreamingReview";

interface ExportButtonProps {
  findings: Finding[];
  report: ReportData | null;
  summary: ReviewSummary | null;
  language: Language;
  codeSnapshot: string;
}

const CATEGORY_ORDER: Category[] = ["syntax", "security", "performance", "logic", "style"];

const CATEGORY_LABELS: Record<string, string> = {
  syntax: "Syntax Errors",
  security: "Security Issues",
  performance: "Performance",
  logic: "Logic & Bugs",
  style: "Style & Best Practices",
};

function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function escMd(text: string): string {
  return text
    .replace(/\\/g, "\\\\")
    .replace(/\*/g, "\\*")
    .replace(/_/g, "\\_")
    .replace(/`/g, "\\`")
    .replace(/\[/g, "\\[")
    .replace(/\]/g, "\\]")
    .replace(/#/g, "\\#")
    .replace(/\|/g, "\\|")
    .replace(/~/g, "\\~")
    .replace(/>/g, "\\>");
}

/**
 * Generate markdown matching the Report tab structure:
 * AI-grouped issues with inline source attribution.
 * Falls back to raw findings if report not available.
 */
function generateMarkdown(
  findings: Finding[],
  report: ReportData | null,
  summary: ReviewSummary | null,
  language: Language,
  codeSnapshot: string,
): string {
  const lines: string[] = [
    "# Code Review Report",
    "",
    `**Language:** ${capitalize(language)}`,
    `**Summary:** ${escMd(summary?.summary ?? "Review in progress")}`,
    "",
    "## Reviewed Code",
    "",
    "```" + language,
    codeSnapshot,
    "```",
    "",
  ];

  // Use AI-grouped report if available, otherwise fall back to raw findings
  if (report && report.issues.length > 0) {
    // Group for both exec summary and detail sections
    const grouped: Record<string, ReportIssue[]> = {};
    for (const issue of report.issues) {
      if (!grouped[issue.category]) grouped[issue.category] = [];
      grouped[issue.category].push(issue);
    }

    // Executive summary
    const criticalCount = report.issues.filter((i) => i.severity === "critical").length;

    lines.push("## Executive Summary", "");
    lines.push(`This review identified **${report.issues.length} distinct issues** across the submitted ${capitalize(language)} code.`);
    lines.push("");

    if (criticalCount > 0) {
      lines.push(`> ⚠️ **${criticalCount} critical issue${criticalCount > 1 ? "s" : ""} require immediate attention.**`);
      lines.push("");
    }

    lines.push("| Category | Issues | Severity |");
    lines.push("|----------|--------|----------|");
    for (const cat of CATEGORY_ORDER) {
      const issues = grouped[cat];
      if (!issues || issues.length === 0) continue;
      const severities = issues.map((i) => i.severity);
      const worst = severities.includes("critical") ? "🔴 Critical" : severities.includes("warning") ? "🟡 Warning" : "🔵 Info";
      lines.push(`| ${CATEGORY_LABELS[cat] || capitalize(cat)} | ${issues.length} | ${worst} |`);
    }
    lines.push("");

    // Top issues (critical + warning, up to 5)
    const topIssues = report.issues
      .filter((i) => i.severity === "critical" || i.severity === "warning")
      .slice(0, 5);
    if (topIssues.length > 0) {
      lines.push("**Key issues to address:**", "");
      for (const issue of topIssues) {
        const lineRef = issue.line_start ? ` (line ${issue.line_start})` : "";
        const icon = issue.severity === "critical" ? "🔴" : "🟡";
        lines.push(`${icon} **${escMd(issue.title)}**${lineRef} — ${escMd(issue.suggestion).split(".")[0]}.`);
      }
      lines.push("");
    }

    // Detail sections
    lines.push("## Detailed Findings", "");

    for (const cat of CATEGORY_ORDER) {
      const issues = grouped[cat];
      if (!issues || issues.length === 0) continue;
      lines.push(`### ${CATEGORY_LABELS[cat] || capitalize(cat)}`, "");

      for (const issue of issues) {
        const lineRef = issue.line_start ? ` (line ${issue.line_start})` : "";
        const severity = issue.severity.toUpperCase();
        lines.push(`#### ${severity}: ${escMd(issue.title)}${lineRef}`, "");

        // AI suggestion
        lines.push(escMd(issue.suggestion));

        if (issue.fixed_code) {
          lines.push("", "```" + language, issue.fixed_code, "```");
        }

        // Source attribution
        const sources = issue.source_indices
          .map((i) => findings[i])
          .filter(Boolean);
        if (sources.length > 0) {
          lines.push("");
          lines.push(`*Detected by: ${[...new Set(sources.map((s) => s.source))].join(", ")}*`);
          lines.push("");
          lines.push("<details><summary>Individual findings</summary>", "");
          for (const s of sources) {
            lines.push(`- **\\[${s.source}\\]** ${escMd(s.title)}`);
            lines.push(`  ${escMd(s.description)}`);
          }
          lines.push("", "</details>");
        }

        lines.push("", "---", "");
      }
    }
  } else {
    // Fallback: raw findings
    lines.push("## Findings", "");
    for (const cat of CATEGORY_ORDER) {
      const catFindings = findings.filter((f) => f.category === cat);
      if (catFindings.length === 0) continue;
      lines.push(`### ${CATEGORY_LABELS[cat] || capitalize(cat)}`, "");
      for (const f of catFindings) {
        const lineRef = f.line_range ? ` (line ${f.line_range.start})` : "";
        lines.push(`- **${f.severity.toUpperCase()}** \\[${f.source}\\]: ${escMd(f.title)}${lineRef}`);
        lines.push(`  ${escMd(f.description)}`);
        lines.push(`  *Suggestion:* ${escMd(f.suggestion)}`);
        if (f.fixed_code) {
          lines.push("", "  ```" + language, `  ${f.fixed_code}`, "  ```");
        }
        lines.push("");
      }
    }
  }

  return lines.join("\n");
}

export function ExportButton({ findings, report, summary, language, codeSnapshot }: ExportButtonProps) {
  const handleExport = () => {
    const md = generateMarkdown(findings, report, summary, language, codeSnapshot);
    const blob = new Blob([md], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "code-review-report.md";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <button
      onClick={handleExport}
      disabled={findings.length === 0}
      className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
    >
      📄 Export
    </button>
  );
}
