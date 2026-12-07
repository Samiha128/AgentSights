"use client";

import { useEffect, useState } from "react";
import { Phone, FileText, Clock, Upload, Sparkles } from "lucide-react";
import { PageHeader, StatsCard, Badge, ActionCard } from "@/components/ui";
import { callsApi, reportsApi } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

interface DashboardStats {
  totalCalls: number;
  avgDuration: number;
  totalReports: number;
}

// Demo-only fallback shown when the API is unreachable. Never replaces live data.
const DEMO_STATS: DashboardStats = {
  totalCalls: 128,
  avgDuration: 342,
  totalReports: 12,
};

export default function AgentDashboard() {
  const { user } = useAuthStore();
  const [stats, setStats] = useState<DashboardStats>({
    totalCalls: 0,
    avgDuration: 0,
    totalReports: 0,
  });
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [callsRes, reportsRes] = await Promise.all([
          callsApi.getMyCalls(),
          reportsApi.getMyReports(),
        ]);

        const calls = callsRes.data || [];
        const rawReports = reportsRes.data;
        const reports = Array.isArray(rawReports)
          ? rawReports
          : rawReports?.reports || [];

        const totalCalls = calls.length;
        const totalDuration = calls.reduce(
          (sum: number, c: any) => sum + (c.duration || 0),
          0,
        );
        const avgDuration =
          totalCalls > 0 ? Math.round(totalDuration / totalCalls) : 0;

        setStats({
          totalCalls,
          avgDuration,
          totalReports: reports.length,
        });
      } catch (error) {
        console.error("Failed to fetch dashboard data:", error);
        setIsDemo(true);
        setStats(DEMO_STATS);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  if (loading) {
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

  const isEmpty =
    !isDemo && stats.totalCalls === 0 && stats.totalReports === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.first_name || user?.username || "Agent"}!`}
        subtitle="Here's your performance overview"
        eyebrow="Agent workspace"
        action={
          isDemo ? (
            <Badge variant="warning">
              <Sparkles className="h-3 w-3" /> Demo data
            </Badge>
          ) : undefined
        }
      />

      {/* Stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        <StatsCard
          icon={Phone}
          label="Total Calls"
          value={stats.totalCalls}
          accent="violet"
        />
        <StatsCard
          icon={Clock}
          label="Avg Duration"
          value={formatDuration(stats.avgDuration)}
          accent="blue"
        />
        <StatsCard
          icon={FileText}
          label="Total Reports"
          value={stats.totalReports}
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
