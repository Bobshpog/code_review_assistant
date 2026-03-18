import type { Phase } from "../types/review";

interface ReviewButtonProps {
  onClick: () => void;
  phase: Phase;
  disabled?: boolean;
}

const PHASE_CONFIG: Record<Phase, { text: string; disabled: boolean; className: string }> = {
  idle: { text: "Review Code", disabled: false, className: "bg-blue-600 hover:bg-blue-700 text-white shadow-sm" },
  tools: { text: "Scanning...", disabled: true, className: "bg-blue-500 text-white cursor-wait" },
  agents: { text: "Analyzing...", disabled: true, className: "bg-blue-500 text-white cursor-wait" },
  done: { text: "Review Again", disabled: false, className: "bg-blue-600 hover:bg-blue-700 text-white shadow-sm" },
  error: { text: "Retry", disabled: false, className: "bg-red-600 hover:bg-red-700 text-white shadow-sm" },
};

export function ReviewButton({ onClick, phase, disabled }: ReviewButtonProps) {
  const config = PHASE_CONFIG[phase];
  const isDisabled = config.disabled || disabled;

  return (
    <button
      onClick={onClick}
      disabled={isDisabled}
      className={`px-5 py-2 rounded-lg font-medium text-sm transition-all ${config.className} disabled:opacity-50 disabled:cursor-not-allowed`}
    >
      {(phase === "tools" || phase === "agents") && (
        <span className="inline-block animate-spin mr-1.5">⟳</span>
      )}
      {config.text}
    </button>
  );
}
