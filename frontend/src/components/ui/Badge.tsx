import type { ReactNode } from "react";

export type BadgeVariant =
  | "neutral"
  | "accent"
  | "success"
  | "warning"
  | "danger"
  | "info";

export interface BadgeProps {
  children: ReactNode;
  variant?: BadgeVariant;
  className?: string;
}

const VARIANTS: Record<BadgeVariant, string> = {
  neutral: "border-white/10 bg-white/[0.05] text-slate-300",
  accent: "border-[#7c5cfc]/30 bg-[#7c5cfc]/15 text-[#c4b5fd]",
  success: "border-emerald-400/20 bg-emerald-400/[0.08] text-emerald-300",
  warning: "border-amber-400/25 bg-amber-400/[0.08] text-amber-300",
  danger: "border-rose-400/25 bg-rose-500/[0.08] text-rose-300",
  info: "border-sky-400/25 bg-sky-400/[0.08] text-sky-300",
};

export default function Badge({
  children,
  variant = "neutral",
  className = "",
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11.5px] font-medium ${VARIANTS[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
