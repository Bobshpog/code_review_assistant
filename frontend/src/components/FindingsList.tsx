import type { Finding, Category } from "../types/review";
import { CategoryGroup } from "./CategoryGroup";

const CATEGORY_ORDER: Category[] = ["syntax", "security", "performance", "logic", "style"];

interface FindingsListProps {
  findings: Finding[];
  onLineClick: (line: number) => void;
}

export function FindingsList({ findings, onLineClick }: FindingsListProps) {
  if (findings.length === 0) {
    return <p className="text-gray-400 text-sm italic">No findings yet</p>;
  }

  const grouped = CATEGORY_ORDER.reduce(
    (acc, cat) => {
      acc[cat] = findings.filter((f) => f.category === cat);
      return acc;
    },
    {} as Record<Category, Finding[]>
  );

  return (
    <div>
      {CATEGORY_ORDER.map((cat) => (
        <CategoryGroup
          key={cat}
          category={cat}
          findings={grouped[cat]}
          onLineClick={onLineClick}
        />
      ))}
    </div>
  );
}
