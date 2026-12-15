export default function ErrorPanel({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="rounded-2xl border border-rose-400/20 bg-rose-500/[0.06] p-6 text-sm text-rose-200" role="alert">
      <p className={onRetry ? "mb-3" : ""}>{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="rounded-lg border border-white/15 px-3 py-1.5 text-white hover:bg-white/10">
          Try again
        </button>
      )}
    </div>
  );
}
