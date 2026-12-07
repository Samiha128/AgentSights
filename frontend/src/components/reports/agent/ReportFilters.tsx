import { Filter } from "lucide-react";
import { SearchInput } from "@/components/ui";

interface ReportFiltersProps {
  filter: "all" | "weekly" | "monthly";
  setFilter: (filter: "all" | "weekly" | "monthly") => void;
  searchQuery: string;
  setSearchQuery: (query: string) => void;
}

const OPTIONS: { value: "all" | "weekly" | "monthly"; label: string }[] = [
  { value: "all", label: "All" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
];

export default function ReportFilters({
  filter,
  setFilter,
  searchQuery,
  setSearchQuery,
}: ReportFiltersProps) {
  return (
    <div className="flex flex-col gap-4 rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 backdrop-blur-sm md:flex-row md:items-center md:justify-between">
      <div className="flex items-center gap-3">
        <Filter className="h-4 w-4 text-slate-500" />
        <div className="flex gap-2">
          {OPTIONS.map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => setFilter(option.value)}
              className={`rounded-lg border px-4 py-2 text-[13px] font-medium transition-all ${
                filter === option.value
                  ? "border-[#8b85ff]/40 bg-[#7c5cfc]/15 text-[#c4b5fd]"
                  : "border-white/[0.08] bg-white/[0.03] text-slate-400 hover:border-white/20 hover:text-slate-200"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>
      <SearchInput
        value={searchQuery}
        onChange={setSearchQuery}
        placeholder="Search reports by period..."
        className="w-full md:max-w-xs"
        aria-label="Search reports"
      />
    </div>
  );
}
