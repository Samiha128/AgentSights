"use client";

import { Phone, FileText, Clock, Upload } from "lucide-react";
import { PageHeader, StatsCard, ActionCard } from "@/components/ui";
import ErrorPanel from "@/components/ui/ErrorPanel";
import { callsApi, countOf } from "@/lib/api";
import { formatDuration } from "@/lib/mappers";
import { useApi } from "@/lib/useApi";
import { useAuthStore } from "@/store/authStore";

export default function AgentDashboard() {
  const { user } = useAuthStore();
  // Numbers come from the server: one small query each, not "download every call and count".
  const { data: stats, loading, error, reload } = useApi(async () => {
    const [calls, totalReports] = await Promise.all([callsApi.getStats(), countOf("/reports/my-reports/")]);
    return { totalCalls: calls.total_calls, avgDuration: calls.avg_duration, totalReports };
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

  const isEmpty = stats !== null && stats.totalCalls === 0 && stats.totalReports === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.first_name || user?.username || "Agent"}!`}
        subtitle="Here's your performance overview"
        eyebrow="Agent workspace"
      />

      {/* Stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        <StatsCard
          icon={Phone}
          label="Total Calls"
          value={stats!.totalCalls}
          accent="violet"
        />
        <StatsCard
          icon={Clock}
          label="Avg Duration"
          value={formatDuration(stats!.avgDuration)}
          accent="blue"
        />
        <StatsCard
          icon={FileText}
          label="Total Reports"
          value={stats!.totalReports}
          accent="cyan"
        />
      </div>

      {isEmpty ? (
        <div className="rounded-2xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-4 text-[13px] text-slate-400">
          No calls or reports yet — upload your first call recording to start
          seeing insights.
        </div>
      ) : null}

      {/* Quick Actions */}
      <section className="space-y-3">
        <h2 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Quick actions
        </h2>
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <ActionCard
            href="/dashboard/upload-call"
            icon={Upload}
            title="Upload New Call"
            description="Upload and analyze a new call recording"
            accent="violet"
          />
          <ActionCard
            href="/dashboard/my-reports"
            icon={FileText}
            title="My Reports"
            description="View and analyze all your performance reports"
            accent="cyan"
          />
        </div>
      </section>
    </div>
  );
}
