import { SearchInput, InlineSelect } from "@/components/ui";

interface UsersFiltersProps {
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  filterRole: string;
  setFilterRole: (role: string) => void;
}

const roleOptions = [
  { value: "all", label: "All Roles" },
  { value: "admin", label: "Admin" },
  { value: "head_of_department", label: "Head of Department" },
  { value: "agent", label: "Agent" },
];

export default function UsersFilters({
  searchQuery,
  setSearchQuery,
  filterRole,
  setFilterRole,
}: UsersFiltersProps) {
  return (
    <div className="flex flex-col gap-4 rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 backdrop-blur-sm md:flex-row md:items-center md:justify-between">
      <SearchInput
        value={searchQuery}
        onChange={setSearchQuery}
        placeholder="Search users by name, email, or username..."
        className="w-full md:max-w-md"
        aria-label="Search users"
      />
      <InlineSelect
        options={roleOptions}
        value={filterRole}
        onChange={setFilterRole}
        aria-label="Filter by role"
      />
    </div>
  );
}
