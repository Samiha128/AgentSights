"use client";

import { useState, useEffect } from "react";
import {
  Building2,
  Users,
  Phone,
  UserCheck,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { PageHeader, StatsCard, Badge, ActionCard } from "@/components/ui";
import { usersApi, companiesApi, callsApi } from "@/lib/api";

interface SystemStats {
  totalCompanies: number;
  totalUsers: number;
  totalAgents: number;
  totalHeads: number;
  totalCalls: number;
}

// Demo-only fallback shown when the API is unreachable. Never replaces live data.
const DEMO_STATS: SystemStats = {
  totalCompanies: 6,
  totalUsers: 84,
  totalAgents: 61,
  totalHeads: 9,
  totalCalls: 2847,
};

export default function AdminDashboard() {
  const [stats, setStats] = useState<SystemStats>({
    totalCompanies: 0,
    totalUsers: 0,
    totalAgents: 0,
    totalHeads: 0,
    totalCalls: 0,
  });
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        setLoading(true);

        const [companiesRes, usersRes, callsRes] = await Promise.all([
          companiesApi.getAllCompanies(),
          usersApi.getAllUsers(),
          callsApi.getMyCalls(),
        ]);

        const companies = companiesRes.data;
        const users = usersRes.data;
        const calls = callsRes.data;

        const agents = users.filter((u: any) => u.role === "agent").length;
        const heads = users.filter(
          (u: any) => u.role === "head_of_department",
        ).length;

        setStats({
          totalCompanies: Array.isArray(companies) ? companies.length : 0,
          totalUsers: Array.isArray(users) ? users.length : 0,
          totalAgents: agents,
          totalHeads: heads,
          totalCalls: Array.isArray(calls) ? calls.length : 0,
        });
      } catch (error) {
        console.error("Failed to fetch stats:", error);
        setIsDemo(true);
        setStats(DEMO_STATS);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
  }, []);

  if (loading) {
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

  const isEmpty =
    !isDemo && stats.totalCompanies === 0 && stats.totalUsers === 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Overview"
        subtitle="Manage companies, users, and system-wide analytics"
        eyebrow="Administration"
        action={
          isDemo ? (
            <Badge variant="warning">
              <Sparkles className="h-3 w-3" /> Demo data
            </Badge>
          ) : undefined
        }
      />

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        <StatsCard
          icon={Building2}
          label="Companies"
          value={stats.totalCompanies}
          accent="violet"
        />
        <StatsCard
          icon={Users}
          label="Total Users"
          value={stats.totalUsers}
          accent="blue"
        />
        <StatsCard
          icon={UserCheck}
          label="Agents"
          value={stats.totalAgents}
          accent="cyan"
        />
        <StatsCard
          icon={ShieldCheck}
          label="Heads"
          value={stats.totalHeads}
          accent="emerald"
        />
        <StatsCard
          icon={Phone}
          label="Total Calls"
          value={stats.totalCalls}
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
