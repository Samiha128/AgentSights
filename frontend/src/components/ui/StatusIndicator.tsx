import type { ReactNode } from "react";

export type StatusTone = "success" | "warning" | "danger" | "neutral" | "info";

export interface StatusIndicatorProps {
  tone?: StatusTone;
  label?: ReactNode;
  pulse?: boolean;
  className?: string;
}

const TONES: Record<StatusTone, { dot: string; text: string }> = {
  success: { dot: "bg-emerald-400", text: "text-emerald-300" },
  warning: { dot: "bg-amber-400", text: "text-amber-300" },
  danger: { dot: "bg-rose-400", text: "text-rose-300" },
  neutral: { dot: "bg-slate-500", text: "text-slate-400" },
  info: { dot: "bg-sky-400", text: "text-sky-300" },
};

export default function StatusIndicator({
  tone = "neutral",
  label,
  pulse = false,
  className = "",
}: StatusIndicatorProps) {
  const t = TONES[tone];
  return (
    <span
      className={`inline-flex items-center gap-1.5 text-[12px] font-medium ${t.text} ${className}`}
    >
      <span className="relative flex h-2 w-2">
        {pulse ? (
          <span
            className={`absolute inline-flex h-full w-full animate-ping rounded-full opacity-70 ${t.dot}`}
          />
        ) : null}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${t.dot}`} />
      </span>
      {label}
    </span>
  );
}
