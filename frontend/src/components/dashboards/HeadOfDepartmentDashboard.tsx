"use client";

import { useEffect, useState } from "react";
import { Users, Phone, Award, Sparkles } from "lucide-react";
import { PageHeader, StatsCard, Badge, ActionCard } from "@/components/ui";
import { usersApi, callsApi } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

interface DashboardStats {
  totalTeamMembers: number;
  totalTeamCalls: number;
  avgTeamScore: number | null;
}

// Demo-only fallback shown when the API is unreachable. Never replaces live data.
const DEMO_STATS: DashboardStats = {
  totalTeamMembers: 8,
  totalTeamCalls: 642,
  avgTeamScore: 91,
};

export default function HeadOfDepartmentDashboard() {
  const { user } = useAuthStore();
  const [stats, setStats] = useState<DashboardStats>({
    totalTeamMembers: 0,
    totalTeamCalls: 0,
    avgTeamScore: null,
  });
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [subordinatesRes, callsRes] = await Promise.all([
          usersApi.getSubordinates(),
          callsApi.getMyCalls(), // For HoD, this returns all subordinates' calls
        ]);

        const subordinates = subordinatesRes.data || [];
        const calls = callsRes.data || [];

        const scoredCalls = calls.filter(
          (c: any) =>
            c.behavioral_score != null && !isNaN(Number(c.behavioral_score)),
        );
        const avgTeamScore =
          scoredCalls.length > 0
            ? Math.round(
                scoredCalls.reduce(
                  (sum: number, c: any) => sum + Number(c.behavioral_score),
                  0,
                ) / scoredCalls.length,
              )
            : null;

        setStats({
          totalTeamMembers: subordinates.length,
          totalTeamCalls: calls.length,
          avgTeamScore,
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
    !isDemo && stats.totalTeamMembers === 0 && stats.totalTeamCalls === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.first_name || user?.username || "Manager"}!`}
        subtitle="Monitor and manage your team's performance"
        eyebrow="Department overview"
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
          icon={Users}
          label="Team Members"
          value={stats.totalTeamMembers}
          accent="violet"
        />
        <StatsCard
          icon={Phone}
          label="Total Calls"
          value={stats.totalTeamCalls}
          accent="blue"
        />
        <StatsCard
          icon={Award}
          label="Avg Team Score"
          value={
            stats.avgTeamScore != null ? `${stats.avgTeamScore}/100` : "N/A"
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
