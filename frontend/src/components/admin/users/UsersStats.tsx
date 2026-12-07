import { Users, Shield, UserCog, Headphones, CheckCircle } from "lucide-react";
import { StatsCard } from "@/components/ui";

interface UsersStatsProps {
  total: number;
  admins: number;
  heads: number;
  agents: number;
  active: number;
}

export default function UsersStats({
  total,
  admins,
  heads,
  agents,
  active,
}: UsersStatsProps) {
  return (
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
      <StatsCard icon={Users} accent="violet" label="Total Users" value={total} />
      <StatsCard icon={Shield} accent="amber" label="Admins" value={admins} />
      <StatsCard icon={UserCog} accent="blue" label="Heads" value={heads} />
      <StatsCard icon={Headphones} accent="cyan" label="Agents" value={agents} />
      <StatsCard
        icon={CheckCircle}
        accent="emerald"
        label="Active"
        value={active}
      />
    </div>
  );
}
