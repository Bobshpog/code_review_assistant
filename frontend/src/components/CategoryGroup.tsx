import type { Category, Finding } from "../types/review";
import { FindingCard } from "./FindingCard";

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

interface CategoryGroupProps {
  category: Category;
  findings: Finding[];
  onLineClick: (line: number) => void;
}

export function CategoryGroup({ category, findings, onLineClick }: CategoryGroupProps) {
  if (findings.length === 0) return null;

  return (
    <div className={`mb-6 border-l-4 pl-4 ${CATEGORY_COLORS[category]}`}>
      <h3 className="font-semibold text-sm text-gray-700 mb-2">
        {CATEGORY_LABELS[category]}{" "}
        <span className="text-gray-400 font-normal">({findings.length})</span>
      </h3>
      <div className="space-y-2">
        {findings.map((finding, i) => (
          <FindingCard key={`${finding.title}-${i}`} finding={finding} onLineClick={onLineClick} />
        ))}
      </div>
    </div>
  );
}
