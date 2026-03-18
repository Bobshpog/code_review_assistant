interface ScoreBadgeProps {
  score: number;
  summary: string;
}

function getScoreColor(score: number): string {
  if (score >= 70) return "bg-green-100 text-green-800 border-green-300";
  if (score >= 40) return "bg-yellow-100 text-yellow-800 border-yellow-300";
  return "bg-red-100 text-red-800 border-red-300";
}

export function ScoreBadge({ score, summary }: ScoreBadgeProps) {
  return (
    <div className={`mb-4 p-3 rounded-lg border ${getScoreColor(score)}`}>
      <div className="flex items-center gap-3">
        <span className="text-2xl font-bold">{score}</span>
        <span className="text-xs opacity-70">/100</span>
      </div>
      <p className="text-sm mt-1">{summary}</p>
    </div>
  );
}
