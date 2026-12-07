"use client";

import { ChevronDown } from "lucide-react";

export interface SelectOption {
  value: string;
  label: string;
}

export interface CustomSelectProps {
  value: string;
  onChange: (value: string) => void;
  options: SelectOption[];
  placeholder?: string;
  className?: string;
  disabled?: boolean;
  "aria-label"?: string;
}

export default function CustomSelect({
  value,
  onChange,
  options,
  placeholder = "Select...",
  className = "",
  disabled = false,
  "aria-label": ariaLabel,
}: CustomSelectProps) {
  return (
    <div className={`relative ${className}`}>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        aria-label={ariaLabel ?? placeholder}
        className="h-11 w-full appearance-none rounded-xl border border-white/10 bg-white/[0.035] pl-4 pr-10 text-[14px] text-white transition-all duration-200 hover:border-white/20 focus:border-[#8b85ff]/70 focus:bg-white/[0.05] focus:outline-none focus:ring-4 focus:ring-[#635bff]/15 disabled:cursor-not-allowed disabled:opacity-60"
      >
        <option value="" disabled className="bg-[#0a0d16] text-slate-400">
          {placeholder}
        </option>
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
      <ChevronDown className="pointer-events-none absolute right-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
    </div>
  );
}
