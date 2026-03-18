import type { Finding, ReviewSummary, Language, Category } from "../types/review";

interface ExportButtonProps {
  findings: Finding[];
  summary: ReviewSummary | null;
  language: Language;
  codeSnapshot: string;
}

const CATEGORY_ORDER: Category[] = ["syntax", "security", "performance", "logic", "style"];

function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** Escape markdown control characters in text content */
function escMd(text: string): string {
  // Escape: * _ ` [ ] # | \ ~ > but NOT inside code blocks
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
    `**Summary:** ${escMd(summary?.summary ?? "Review in progress")}`,
    "",
    "## Reviewed Code",
    "",
    "```" + language,
    codeSnapshot,  // code inside code fence — no escaping needed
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
      const lineRef = f.line_range ? ` (line ${f.line_range.start})` : "";
      lines.push(`#### ${escMd(f.title)}${lineRef}`, "");
      lines.push(`- **Severity:** ${f.severity}`);
      lines.push(`- **Source:** ${f.source}`);
      lines.push("");
      lines.push(escMd(f.description));
      lines.push("");
      lines.push(`**Suggestion:** ${escMd(f.suggestion)}`);
      if (f.fixed_code) {
        lines.push("", "```" + language, f.fixed_code, "```");  // code in fence — no escaping
      }
      lines.push("", "---", "");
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
      className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
    >
      📄 Export
    </button>
  );
}
