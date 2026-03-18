import { useState } from "react";

interface SuggestionBlockProps {
  suggestion: string;
  fixedCode: string | null;
}

export function SuggestionBlock({ suggestion, fixedCode }: SuggestionBlockProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="mt-2">
      <button
        onClick={() => setExpanded(!expanded)}
        className="text-sm text-blue-600 hover:text-blue-800 flex items-center gap-1"
      >
        <span>{expanded ? "▼" : "▶"}</span>
        <span>Suggestion</span>
      </button>
      {expanded && (
        <div className="mt-2 p-3 bg-blue-50 rounded-lg text-sm">
          <p>{suggestion}</p>
          {fixedCode && (
            <pre className="mt-2 p-2 bg-gray-900 text-green-400 rounded text-xs overflow-x-auto">
              <code>{fixedCode}</code>
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
