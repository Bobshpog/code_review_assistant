import type { Source } from "../types/review";

const SOURCE_COLORS: Record<Source, string> = {
  "tree-sitter": "bg-purple-100 text-purple-700",
  semgrep: "bg-orange-100 text-orange-700",
  lizard: "bg-teal-100 text-teal-700",
  ruff: "bg-blue-100 text-blue-700",
  biome: "bg-cyan-100 text-cyan-700",
  ai: "bg-indigo-100 text-indigo-700",
};

export function SourceBadge({ source }: { source: Source }) {
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${SOURCE_COLORS[source] || "bg-gray-100 text-gray-700"}`}>
      {source}
    </span>
  );
}
