"use client";

import { ChevronDown } from "lucide-react";
import type { SelectOption } from "./CustomSelect";

export interface InlineSelectProps {
  value: string;
  onChange: (value: string) => void;
  options: SelectOption[];
  className?: string;
  disabled?: boolean;
  "aria-label"?: string;
}

export default function InlineSelect({
  value,
  onChange,
  options,
  className = "",
  disabled = false,
  "aria-label": ariaLabel,
}: InlineSelectProps) {
  return (
    <div className={`relative inline-flex ${className}`}>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        aria-label={ariaLabel ?? "Select option"}
        className="h-9 appearance-none rounded-lg border border-white/10 bg-white/[0.04] pl-3 pr-8 text-[13px] font-medium text-slate-200 transition-colors hover:border-white/20 focus:border-[#8b85ff]/70 focus:outline-none focus:ring-2 focus:ring-[#635bff]/20 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {options.map((opt) => (
          <option
            key={opt.value}
            value={opt.value}
            className="bg-[#0a0d16] text-white"
          >
            {opt.label}
          </option>
        ))}
      </select>
      <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
    </div>
  );
}
