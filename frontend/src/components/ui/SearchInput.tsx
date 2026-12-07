"use client";

import { Search } from "lucide-react";

export interface SearchInputProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
  disabled?: boolean;
  "aria-label"?: string;
}

export default function SearchInput({
  value,
  onChange,
  placeholder = "Search...",
  className = "",
  disabled = false,
  "aria-label": ariaLabel,
}: SearchInputProps) {
  return (
    <div className={`relative ${className}`}>
      <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        aria-label={ariaLabel ?? placeholder}
        className="h-11 w-full rounded-xl border border-white/10 bg-white/[0.035] pl-10 pr-4 text-[14px] text-white transition-all duration-200 placeholder:text-slate-500 hover:border-white/20 focus:border-[#8b85ff]/70 focus:bg-white/[0.05] focus:outline-none focus:ring-4 focus:ring-[#635bff]/15 disabled:cursor-not-allowed disabled:opacity-60"
      />
    </div>
  );
}
