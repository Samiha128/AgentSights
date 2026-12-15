"use client";

import { Building2, Users, Phone, UserCheck, ShieldCheck } from "lucide-react";
import { PageHeader, StatsCard, ActionCard } from "@/components/ui";
import ErrorPanel from "@/components/ui/ErrorPanel";
import { callsApi, countOf } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function AdminDashboard() {
  const { data: stats, loading, error, reload } = useApi(async () => {
    const [calls, totalUsers, totalAgents, totalHeads, totalCompanies] = await Promise.all([
      callsApi.getStats(),
      countOf("/users/all/"),
      countOf("/users/all/", { role: "agent" }),
      countOf("/users/all/", { role: "head_of_department" }),
      countOf("/companies/all/"),
    ]);
    return { totalCompanies, totalUsers, totalAgents, totalHeads, totalCalls: calls.total_calls };
  });

  if (loading || !stats) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading dashboard">
        <div className="h-9 w-72 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {[0, 1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-[150px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]"
            />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          {[0, 1].map((i) => (
            <div
              key={i}
              className="h-[92px] animate-pulse rounded-2xl border border-white/[0.06] bg-white/[0.03]"
            />
          ))}
        </div>
      </div>
    );
  }

  if (error) return <ErrorPanel message={error} onRetry={reload} />;

  const isEmpty = stats !== null && stats.totalUsers <= 1 && stats.totalCalls === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Overview"
        subtitle="Manage companies, users, and system-wide analytics"
        eyebrow="Administration"
      />

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        <StatsCard
          icon={Building2}
          label="Companies"
          value={stats!.totalCompanies ?? "—"}
          accent="violet"
        />
        <StatsCard
          icon={Users}
          label="Total Users"
          value={stats!.totalUsers}
          accent="blue"
        />
        <StatsCard
          icon={UserCheck}
          label="Agents"
          value={stats!.totalAgents}
          accent="cyan"
        />
        <StatsCard
          icon={ShieldCheck}
          label="Heads"
          value={stats!.totalHeads}
          accent="emerald"
        />
        <StatsCard
          icon={Phone}
          label="Total Calls"
          value={stats!.totalCalls}
          accent="amber"
        />
      </div>

      {isEmpty ? (
        <div className="rounded-2xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-4 text-[13px] text-slate-400">
          Nothing to show yet — create a company or invite users to populate the
          system overview.
        </div>
      ) : null}

      {/* Quick Actions */}
      <section className="space-y-3">
        <h2 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Quick actions
        </h2>
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <ActionCard
            href="/dashboard/companies"
            icon={Building2}
            title="Companies"
            description="View and manage all registered companies"
            accent="violet"
          />
          <ActionCard
            href="/dashboard/users"
            icon={Users}
            title="Users"
            description="Manage system users and permissions"
            accent="blue"
          />
        </div>
      </section>
    </div>
  );
}
