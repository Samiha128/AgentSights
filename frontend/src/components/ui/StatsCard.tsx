"use client";

import type { LucideIcon } from "lucide-react";

export type StatsAccent = "violet" | "blue" | "cyan" | "emerald" | "amber" | "rose";

export interface StatsCardProps {
  icon: LucideIcon;
  label: string;
  value: string | number;
  hint?: string;
  trend?: string;
  accent?: StatsAccent;
  className?: string;
}

const ACCENTS: Record<StatsAccent, string> = {
  violet: "from-[#7c5cfc]/25 to-[#635bff]/5 text-[#a5b4fc]",
  blue: "from-[#3b82f6]/25 to-[#3b82f6]/5 text-[#93c5fd]",
  cyan: "from-[#22d3ee]/25 to-[#22d3ee]/5 text-[#67e8f9]",
  emerald: "from-[#10b981]/25 to-[#10b981]/5 text-[#6ee7b7]",
  amber: "from-[#f59e0b]/25 to-[#f59e0b]/5 text-[#fcd34d]",
  rose: "from-[#f43f5e]/25 to-[#f43f5e]/5 text-[#fda4af]",
};

export default function StatsCard({
  icon: Icon,
  label,
  value,
  hint,
  trend,
  accent = "violet",
  className = "",
}: StatsCardProps) {
  return (
    <div
      className={`group rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm transition-all duration-200 hover:border-white/[0.14] hover:bg-white/[0.05] ${className}`}
    >
      <div className="flex items-start justify-between gap-3">
        <span
          className={`grid h-11 w-11 place-items-center rounded-xl bg-gradient-to-br ring-1 ring-white/10 ${ACCENTS[accent]}`}
        >
          <Icon className="h-5 w-5" strokeWidth={1.8} />
        </span>
        {trend ? (
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/20 bg-emerald-400/[0.08] px-2 py-0.5 text-[11px] font-medium text-emerald-300">
            {trend}
          </span>
        ) : null}
      </div>
      <p className="mt-4 text-[13px] font-medium text-slate-400">{label}</p>
      <p className="mt-1 text-[28px] font-bold leading-tight tracking-[-0.02em] text-white">
        {value}
      </p>
      {hint ? <p className="mt-1 text-[12px] text-slate-500">{hint}</p> : null}
    </div>
  );
}
