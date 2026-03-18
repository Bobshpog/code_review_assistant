import type { Phase } from "../types/review";

interface ReviewButtonProps {
  onClick: () => void;
  phase: Phase;
}

const PHASE_CONFIG: Record<Phase, { text: string; disabled: boolean; className: string }> = {
  idle: { text: "Review Code", disabled: false, className: "bg-blue-600 hover:bg-blue-700 text-white" },
  tools: { text: "Scanning...", disabled: true, className: "bg-gray-400 text-white cursor-wait" },
  agents: { text: "Analyzing...", disabled: true, className: "bg-gray-400 text-white cursor-wait" },
  done: { text: "Review Again", disabled: false, className: "bg-blue-600 hover:bg-blue-700 text-white" },
  error: { text: "Retry", disabled: false, className: "bg-red-600 hover:bg-red-700 text-white" },
};

export function ReviewButton({ onClick, phase }: ReviewButtonProps) {
  const config = PHASE_CONFIG[phase];
  return (
    <button
      onClick={onClick}
      disabled={config.disabled}
      className={`px-6 py-2 rounded-lg font-medium transition-colors ${config.className} disabled:cursor-not-allowed`}
    >
      {config.text}
    </button>
  );
}
