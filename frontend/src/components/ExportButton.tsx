import type { Finding, ReviewSummary, Language, Category } from "../types/review";

interface ExportButtonProps {
  findings: Finding[];
  summary: ReviewSummary | null;
  language: Language;
  codeSnapshot: string;  // snapshot of the code at review time
}

const CATEGORY_ORDER: Category[] = ["syntax", "security", "performance", "logic", "style"];

function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function generateMarkdown(
  findings: Finding[],
  summary: ReviewSummary | null,
  language: Language,
  codeSnapshot: string,
): string {
  const lines: string[] = [
    "# Code Review Report",
    "",
    `**Language:** ${capitalize(language)}`,
    `**Score:** ${summary?.score ?? "N/A"}/100`,
    `**Summary:** ${summary?.summary ?? "Review in progress"}`,
    "",
    "## Reviewed Code",
    "",
    "```" + language,
    codeSnapshot,
    "```",
    "",
    "## Findings",
    "",
  ];

  for (const cat of CATEGORY_ORDER) {
    const catFindings = findings.filter((f) => f.category === cat);
    if (catFindings.length === 0) continue;
    lines.push(`### ${capitalize(cat)}`, "");
    for (const f of catFindings) {
      const line = f.line_range ? ` (line ${f.line_range.start})` : "";
      lines.push(`- **${f.severity.toUpperCase()}** [${f.source}]: ${f.title}${line}`);
      lines.push(`  ${f.description}`);
      lines.push(`  *Suggestion:* ${f.suggestion}`);
      if (f.fixed_code) {
        lines.push(`  \`\`\``, `  ${f.fixed_code}`, `  \`\`\``);
      }
      lines.push("");
    }
  }

  return lines.join("\n");
}

export function ExportButton({ findings, summary, language, codeSnapshot }: ExportButtonProps) {
  const handleExport = () => {
    const md = generateMarkdown(findings, summary, language, codeSnapshot);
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
      className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      Export Report
    </button>
  );
}
