export interface CSATBadgeProps {
  score: number;
  className?: string;
}

function toneFor(score: number): string {
  if (score >= 4.5) return "border-emerald-400/25 bg-emerald-400/[0.08] text-emerald-300";
  if (score >= 3.5) return "border-sky-400/25 bg-sky-400/[0.08] text-sky-300";
  if (score >= 2.5) return "border-amber-400/25 bg-amber-400/[0.08] text-amber-300";
  return "border-rose-400/25 bg-rose-500/[0.08] text-rose-300";
}

export default function CSATBadge({ score, className = "" }: CSATBadgeProps) {
  const safe = Number.isFinite(score) ? score : 0;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11.5px] font-semibold ${toneFor(safe)} ${className}`}
    >
      {safe.toFixed(1)}
      <span className="text-[10px] font-normal opacity-70">/ 5</span>
    </span>
  );
}
