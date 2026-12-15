"use client";

import { Users, Phone, Award } from "lucide-react";
import { PageHeader, StatsCard, ActionCard } from "@/components/ui";
import ErrorPanel from "@/components/ui/ErrorPanel";
import { callsApi, countOf } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import { useAuthStore } from "@/store/authStore";

export default function HeadOfDepartmentDashboard() {
  const { user } = useAuthStore();
  const { data: stats, loading, error, reload } = useApi(async () => {
    const [calls, totalTeamMembers] = await Promise.all([callsApi.getStats(), countOf("/users/subordinates/")]);
    return { totalTeamMembers, totalTeamCalls: calls.total_calls, avgTeamScore: calls.avg_score };
  });

  if (loading || !stats) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading dashboard">
        <div className="h-9 w-72 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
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

  const isEmpty = stats !== null && stats.totalTeamMembers === 0 && stats.totalTeamCalls === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.first_name || user?.username || "Manager"}!`}
        subtitle="Monitor and manage your team's performance"
        eyebrow="Department overview"
      />

      {/* Stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        <StatsCard
          icon={Users}
          label="Team Members"
          value={stats!.totalTeamMembers}
          accent="violet"
        />
        <StatsCard
          icon={Phone}
          label="Total Calls"
          value={stats!.totalTeamCalls}
          accent="blue"
        />
        <StatsCard
          icon={Award}
          label="Avg Team Score"
          value={
            stats!.avgTeamScore != null ? `${stats!.avgTeamScore}/100` : "N/A"
          }
          accent="emerald"
        />
      </div>

      {isEmpty ? (
        <div className="rounded-2xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-4 text-[13px] text-slate-400">
          No team activity yet — once your team uploads calls, their performance
          will appear here.
        </div>
      ) : null}

      {/* Quick Actions */}
      <section className="space-y-3">
        <h2 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Quick actions
        </h2>
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <ActionCard
            href="/dashboard/team"
            icon={Users}
            title="My Team"
            description="View and manage team members"
            accent="violet"
          />
          <ActionCard
            href="/dashboard/calls"
            icon={Phone}
            title="Team Calls"
            description="Review all team call recordings"
            accent="blue"
          />
        </div>
      </section>
    </div>
  );
}
