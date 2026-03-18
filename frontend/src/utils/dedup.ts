import type { Finding, Category } from "../types/review";

/**
 * A grouped issue: multiple findings about the same problem,
 * collapsed into one entry with a primary AI suggestion.
 */
export interface GroupedIssue {
  /** Display title (from the best source) */
  title: string;
  category: Category;
  /** Highest severity across all sources */
  severity: "critical" | "warning" | "info";
  /** Line reference (from first finding that has one) */
  lineStart: number | null;
  /** The AI suggestion (preferred) or best tool suggestion */
  suggestion: string;
  fixedCode: string | null;
  /** All individual findings that were grouped into this issue */
  sources: { source: string; title: string; description: string }[];
}

const SEVERITY_RANK: Record<string, number> = { critical: 0, warning: 1, info: 2 };

function similarity(a: string, b: string): number {
  const aLower = a.toLowerCase();
  const bLower = b.toLowerCase();
  if (aLower === bLower) return 1;

  // Check if one contains the other
  if (aLower.includes(bLower) || bLower.includes(aLower)) return 0.8;

  // Simple word overlap
  const aWords = new Set(aLower.split(/\W+/).filter(Boolean));
  const bWords = new Set(bLower.split(/\W+/).filter(Boolean));
  const intersection = [...aWords].filter((w) => bWords.has(w));
  const union = new Set([...aWords, ...bWords]);
  return union.size > 0 ? intersection.length / union.size : 0;
}

function sameLine(a: Finding, b: Finding): boolean {
  if (!a.line_range || !b.line_range) return false;
  // Overlapping line ranges
  return a.line_range.start <= b.line_range.end && b.line_range.start <= a.line_range.end;
}

export function dedupFindings(findings: Finding[]): GroupedIssue[] {
  const groups: { findings: Finding[] }[] = [];

  for (const f of findings) {
    let matched = false;
    for (const group of groups) {
      const representative = group.findings[0];
      // Same category + (similar title OR same line)
      if (
        f.category === representative.category &&
        (similarity(f.title, representative.title) > 0.4 || sameLine(f, representative))
      ) {
        group.findings.push(f);
        matched = true;
        break;
      }
    }
    if (!matched) {
      groups.push({ findings: [f] });
    }
  }

  return groups.map((group) => {
    const sorted = [...group.findings].sort((a, b) => {
      // Prefer AI source
      if (a.source === "ai" && b.source !== "ai") return -1;
      if (b.source === "ai" && a.source !== "ai") return 1;
      // Then by severity
      return (SEVERITY_RANK[a.severity] ?? 2) - (SEVERITY_RANK[b.severity] ?? 2);
    });

    const best = sorted[0];
    const aiSource = sorted.find((f) => f.source === "ai");
    const highestSeverity = sorted.reduce(
      (max, f) => ((SEVERITY_RANK[f.severity] ?? 2) < (SEVERITY_RANK[max] ?? 2) ? f.severity : max),
      "info" as "critical" | "warning" | "info",
    );

    return {
      title: (aiSource || best).title,
      category: best.category,
      severity: highestSeverity,
      lineStart: best.line_range?.start ?? null,
      suggestion: (aiSource || best).suggestion,
      fixedCode: (aiSource || best).fixed_code,
      sources: group.findings.map((f) => ({
        source: f.source,
        title: f.title,
        description: f.description,
      })),
    };
  });
}
