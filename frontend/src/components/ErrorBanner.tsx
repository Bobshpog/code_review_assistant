interface ErrorBannerProps {
  error: string;
  onDismiss: () => void;
}

export function ErrorBanner({ error, onDismiss }: ErrorBannerProps) {
  return (
    <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center justify-between">
      <span className="text-red-700 text-sm">{error}</span>
      <button
        onClick={onDismiss}
        className="text-red-500 hover:text-red-700 font-bold ml-4"
      >
        ✕
      </button>
    </div>
  );
}
