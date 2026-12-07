import { SearchInput } from "@/components/ui";

interface CompaniesFiltersProps {
  searchQuery: string;
  setSearchQuery: (query: string) => void;
}

export default function CompaniesFilters({
  searchQuery,
  setSearchQuery,
}: CompaniesFiltersProps) {
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 backdrop-blur-sm">
      <SearchInput
        value={searchQuery}
        onChange={setSearchQuery}
        placeholder="Search companies by name or industry..."
        className="w-full md:max-w-md"
        aria-label="Search companies"
      />
    </div>
  );
}
