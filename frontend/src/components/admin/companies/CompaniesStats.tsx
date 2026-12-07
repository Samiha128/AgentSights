import { Building2, Users } from "lucide-react";
import { StatsCard } from "@/components/ui";

interface CompaniesStatsProps {
  total: number;
  totalEmployees: number;
}

export default function CompaniesStats({
  total,
  totalEmployees,
}: CompaniesStatsProps) {
  return (
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
      <StatsCard
        icon={Building2}
        accent="violet"
        label="Total Companies"
        value={total}
      />
      <StatsCard
        icon={Users}
        accent="cyan"
        label="Total Employees"
        value={totalEmployees}
      />
    </div>
  );
}
